#Requires -Version 5.1
<#
.SYNOPSIS
Автоматический прогон демонстрации Real Estate Pro (шаги 0-15 минут из demo-windows.md).

.DESCRIPTION
Выполняет тот же сценарий, что и ручной план: запуск стенда, подписка, объявление,
дедупликация, связка outbox -> Redis Stream -> журнал notifier, аварийный сценарий
с остановленным Redis, ответы на ошибки. На каждом шаге проверяет ожидаемый результат
и падает с понятным сообщением при расхождении.

Режимы:
  .\demo-auto.ps1                 # показ: пауза Enter между шагами, открывает браузер
  .\demo-auto.ps1 -Fast           # репетиция: без пауз, только проверки
  .\demo-auto.ps1 -Resume 6      # продолжить с шага 6 после сбоя
  .\demo-auto.ps1 -Project real-estate-demo   # имя compose-проекта (по умолчанию как в плане)

Скрипт использует текущую папку как контекст compose; запускать из корня репозитория.
#>
param(
    [string]$Project = 'real-estate-demo',
    [switch]$Fast,
    [int]$Resume = 1,
    [switch]$NoBrowser
)

$ErrorActionPreference = 'Stop'
# локальный/системный прокси не должен перехватывать запросы к 127.0.0.1
[System.Net.WebRequest]::DefaultWebProxy = $null

$core      = 'http://127.0.0.1:8000'
$collector = 'http://127.0.0.1:8001'
$mock      = 'http://127.0.0.1:8002'
$notifier  = 'http://127.0.0.1:8080'
$listings  = "$core/api/v1/listings"
$statePath = Join-Path $env:TEMP 're-demo-state.json'

# ---------------------------------------------------------------- helpers

function Compose {
    docker compose -p $Project --profile mock @args
    if ($LASTEXITCODE -ne 0) { throw "docker compose $args failed" }
}

function Invoke-Http([string]$Method, [string]$Uri, $Body = $null, [string]$ContentType) {
    $p = @{ UseBasicParsing = $true; Uri = $Uri; Method = $Method; TimeoutSec = 25; ErrorAction = 'Stop' }
    if ($Body)       { $p.Body = $Body }
    if ($ContentType){ $p.ContentType = $ContentType }
    try {
        $r = Invoke-WebRequest @p
        return [pscustomobject]@{ Status = [int]$r.StatusCode; Content = $r.Content }
    } catch {
        $resp = $_.Exception.Response
        if ($resp) {
            $reader = New-Object System.IO.StreamReader($resp.GetResponseStream())
            return [pscustomobject]@{ Status = [int]$resp.StatusCode; Content = $reader.ReadToEnd() }
        }
        throw
    }
}

function Wait-Ready([string]$Url, [int]$Seconds = 90) {
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ($true) {
        try { return Invoke-RestMethod -Uri $Url -TimeoutSec 5 } catch { }
        if ((Get-Date) -gt $deadline) { throw "Не дождались готовности: $Url" }
        Start-Sleep -Seconds 2
    }
}

function Demo-Sql([string]$Query) {
    Compose exec -T --interactive=false postgres psql -X -w -U app -d realestate -v ON_ERROR_STOP=1 -P pager=off -c $Query
    if ($LASTEXITCODE -ne 0) { throw "SQL failed: $Query" }
}

function Demo-SqlScalar([string]$Query) {
    $out = docker compose -p $Project --profile mock exec -T --interactive=false postgres psql -X -w -t -A -U app -d realestate -v ON_ERROR_STOP=1 -c $Query
    if ($LASTEXITCODE -ne 0) { throw "SQL failed: $Query" }
    return ($out | Where-Object { $_ -ne '' } | Select-Object -First 1)
}

function Assert([bool]$Condition, [string]$Message) {
    if (-not $Condition) { throw "ПРОВЕРКА НЕ ПРОЙДЕНА: $Message" }
    Write-Host "  ok: $Message" -ForegroundColor Green
}

function Redis-Cli { docker compose -p $Project exec -T redis redis-cli @args; if ($LASTEXITCODE -ne 0) { throw "redis-cli $args failed" } }

function Send-DemoListing($Payload) {
    $json  = $Payload | ConvertTo-Json -Depth 8 -Compress
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($json)
    return Invoke-Http -Method Post -Uri $listings -Body $bytes -ContentType 'application/json; charset=utf-8'
}

# ---------------------------------------------------------------- state (для -Resume)

$script:State = @{ chatId = ''; runTag = ''; payload = $null; listingId = ''; offlineId = '' }
if ($Resume -gt 1 -and (Test-Path $statePath)) {
    $loaded = Get-Content $statePath -Raw | ConvertFrom-Json
    foreach ($k in 'chatId', 'runTag', 'listingId', 'offlineId') { $script:State[$k] = $loaded.$k }
    $script:State.payload = $loaded.payload
    Write-Host "Состояние восстановлено из $statePath" -ForegroundColor DarkGray
}
function Save-State { $script:State | ConvertTo-Json -Depth 8 | Set-Content -Encoding UTF8 $statePath }

# ---------------------------------------------------------------- step engine

$script:N = 0
function Step([string]$Title, [string]$Say, [scriptblock]$Body) {
    $script:N++
    if ($script:N -lt $Resume) {
        Write-Host ("шаг {0} пропущен (-Resume {1})" -f $script:N, $Resume) -ForegroundColor DarkGray
        return
    }
    Write-Host ""
    Write-Host ("=== Шаг {0}. {1} ===" -f $script:N, $Title) -ForegroundColor Cyan
    if ($Say) { Write-Host ("  say: $Say") -ForegroundColor Yellow }
    & $Body
    Save-State
    if (-not $Fast -and $script:N -lt 7) {
        Read-Host "  Enter — следующий шаг, Ctrl+C — выход" | Out-Null
    }
}

# ================================================================ ШАГИ

Step 'Стенд и готовность' 'Три основных сервиса, PostgreSQL и Redis. Миграции прошли, справочники на месте.' {

    Compose up -d
    $readyCore = Wait-Ready "$core/health/ready"
    Assert ($readyCore.status -eq 'ready') 'core-api /health/ready'

    $readyColl = Wait-Ready "$collector/health/ready"
    Assert ($readyColl.status -eq 'ready') 'collector /health/ready'

    $readyNotif = Wait-Ready "$notifier/health/ready"
    Assert ($readyNotif.status -eq 'ok') 'notifier /health/ready'
    Write-Host ("  notifier mode: {0} (log = без Telegram, ожидаемо для показа)" -f $readyNotif.mode) -ForegroundColor DarkGray

    $services = @(Compose config --services)
    $script:HasMock = ($services -contains 'mock-avito')
    if ($script:HasMock) {
        $mockHealth = Wait-Ready "$mock/health" -Seconds 60
        Write-Host '  mock-avito: поднят (профиль mock)' -ForegroundColor DarkGray
    } else {
        Write-Host '  mock-avito отсутствует в compose — объявление собирается синтетически' -ForegroundColor DarkGray
    }

    $countries = Invoke-RestMethod "$core/api/v1/countries"
    Assert ($countries.Count -eq 5) ("справочник стран: {0} из 5" -f $countries.Count)
}

Step 'Тестовая подписка' 'Две пересекающиеся подписки одного вымышленного пользователя: аренда в Минске и просто Минск.' {

    $chatId = Get-Random -Minimum 910000000 -Maximum 990000000
    $runTag = [guid]::NewGuid().ToString('N').Substring(0, 8)
    $script:State.chatId = $chatId
    $script:State.runTag = $runTag

    $sql = @(
        'BEGIN;'
        "INSERT INTO notifier.users (chat_id) VALUES ($chatId);"
        "INSERT INTO notifier.subscriptions (chat_id, deal_type, country, city) VALUES ($chatId, 'rent', 'BY', 'Minsk');"
        "INSERT INTO notifier.subscriptions (chat_id, city) VALUES ($chatId, 'Minsk');"
        'COMMIT;'
    ) -join ' '
    Demo-Sql $sql | Out-Null

    $count = [int](Demo-SqlScalar "SELECT count(*) FROM notifier.subscriptions WHERE chat_id=$chatId;")
    Assert ($count -eq 2) ("создано подписок: {0} из 2" -f $count)
}

Step 'Исходное объявление и payload' 'Берём объявление из mock-источника и показываем преобразования: id -> external_id, area -> area_m2, расчёт price_usd по справочнику.' {

    if ($script:HasMock) {
        $batch = Invoke-RestMethod "$mock/search/listings?deal_type=rent&country=BY&city=Minsk&size=1"
        Assert ($batch.total -ge 1) 'mock-источник вернул подходящее объявление'
        $row = $batch.items[0]

        $currencies = Invoke-RestMethod "$core/api/v1/currencies"
        $rate = $currencies | Where-Object { $_.code -eq $row.currency } | Select-Object -First 1
        Assert ($null -ne $rate) ("курс валюты {0} найден" -f $row.currency)
        $priceUsd = [decimal]$row.price * [decimal]$rate.rate_to_usd

        $payload = @{
            source      = 'mock'
            external_id = "demo-$($script:State.runTag)-$($row.id)"
            url         = "$mock/item/$($row.id)"
            deal_type   = $row.deal_type
            country     = $row.country
            city        = $row.city
            price       = [decimal]$row.price
            currency    = $row.currency
            price_usd   = [long]([Math]::Round($priceUsd, 0, [MidpointRounding]::AwayFromZero))
            rooms       = [int]$row.rooms
            title       = $row.title
            address     = $row.address
            description = ($row.description -replace '<[^>]*>', '')
            floor       = [int]$row.floor
            photos      = @($row.images | ForEach-Object { $_ -replace '^http://mock-avito:8002', $mock })
        }

        $area = 0d
        $areaText = ([string]$row.area).Replace(',', '.')
        $culture = [System.Globalization.CultureInfo]::InvariantCulture
        $parsed = [decimal]::TryParse($areaText, [System.Globalization.NumberStyles]::Float, $culture, [ref]$area)
        if ($parsed) {
            $area = [Math]::Round($area, 2, [MidpointRounding]::AwayFromZero)
            if ($area -gt 0 -and $area -lt 1000000) { $payload.area_m2 = $area }
        }
    } else {
        Write-Host '  mock-профиля нет — payload собирается вручную (вариант B из demo.md)' -ForegroundColor DarkGray
        $payload = @{
            source      = 'mock'
            external_id = "demo-$($script:State.runTag)"
            url         = "https://example.com/demo/$($script:State.runTag)"
            deal_type   = 'rent'
            country     = 'BY'
            city        = 'Minsk'
            rooms       = 1
            price       = 380
            currency    = 'USD'
            price_usd   = 380
            area_m2     = 38.5
            title       = '1-комнатная квартира (demo)'
            address     = 'ул. Демонстрационная, 1'
        }
    }

    $script:State.payload = $payload
    Write-Host ("  external_id: {0}" -f $payload.external_id) -ForegroundColor DarkGray
}

Step 'Создание и дедупликация' 'Первый POST даёт 201 created:true, повтор с тем же source+external_id — 200 и тот же ID.' {

    $payload = $script:State.payload
    $first = Send-DemoListing $payload
    $again = Send-DemoListing $payload

    Assert ($first.Status -eq 201) ("первый POST -> {0}" -f $first.Status)
    Assert ($again.Status -eq 200) ("повторный POST -> {0}" -f $again.Status)

    $listingId = ($first.Content | ConvertFrom-Json).id
    $againId   = ($again.Content | ConvertFrom-Json).id
    Assert ($againId -eq $listingId) ("дедупликация: тот же id = {0}" -f $listingId)

    $script:State.listingId = $listingId
    if (-not $Fast -and -not $NoBrowser) { Start-Process "$collector/item/$listingId" }
}

Step 'Outbox -> Redis Stream -> журнал' 'Для одного ID: событие опубликовано из outbox, в стриме виден event_id, в журнале ровно одна запись, хотя подошли обе подписки.' {

    $chatId    = $script:State.chatId
    $listingId = $script:State.listingId
    Assert ($chatId -and $listingId) 'шаги 2 и 4 выполнены'

    Demo-Sql "SELECT listing_id, kind, event_id, published_at FROM core.outbox_events WHERE listing_id=$listingId ORDER BY kind;"

    # публикация из outbox и запись в журнал происходят асинхронно — ждём до 30 c
    $deadline = (Get-Date).AddSeconds(30)
    while ($true) {
        $published = [int](Demo-SqlScalar "SELECT count(*) FROM core.outbox_events WHERE listing_id=$listingId AND kind='listing_new' AND published_at IS NOT NULL;")
        $stream    = (Redis-Cli XREVRANGE listings.new + - COUNT 20) -join ' '
        $logRows   = [int](Demo-SqlScalar "SELECT count(*) FROM notifier.notifications_log WHERE chat_id=$chatId AND listing_id=$listingId;")
        if ($published -eq 1 -and $logRows -eq 1 -and ($stream -match [string]$listingId)) { break }
        if ((Get-Date) -gt $deadline) { throw 'событие не дошло до стрима или журнала за 30 c (см. logs core-api notifier)' }
        Start-Sleep -Seconds 2
    }
    Assert ($published -eq 1) 'outbox: published_at заполнен'
    Assert ($stream -match [string]$listingId) 'Redis: событие найдено в listings.new'
    Assert ($logRows -eq 1) 'журнал: ровно одна запись по (chat_id, listing_id)'
    $status = Demo-SqlScalar "SELECT status || '/' || mode FROM notifier.notifications_log WHERE chat_id=$chatId AND listing_id=$listingId;"
    if ($status -match '^(sent|log)/') {
        Write-Host ("  ok: статус записи: {0}" -f $status) -ForegroundColor Green
    } else {
        Write-Host ("  внимание: статус '{0}' — в log-режиме (без токена) ожидается sent/log" -f $status) -ForegroundColor Yellow
    }
}

Step 'Аварийный сценарий: Redis остановлен' 'Запись продолжается: PostgreSQL сохраняет объявление и задачу outbox (pending), после возврата Redis событие доходит до notifier.' {

    $payload   = $script:State.payload
    $chatId    = $script:State.chatId
    $listingId = $script:State.listingId

    Invoke-Http -Method Get -Uri "$listings`?size=10" | Out-Null   # прогрев кэша
    $verBefore = [string](Redis-Cli GET cache:version)
    if (-not $verBefore) { $verBefore = '0' }

    Compose stop redis

    Assert ((Invoke-Http -Method Get -Uri "$core/health/live").Status  -eq 200) 'liveness при остановленном Redis: 200'
    Assert ((Invoke-Http -Method Get -Uri "$core/health/ready").Status -eq 503) 'readiness при остановленном Redis: 503'
    Assert ((Invoke-Http -Method Get -Uri "$listings`?size=10").Status -eq 200) 'чтение каталога: 200'

    $offline = $payload | ConvertTo-Json -Depth 8 | ConvertFrom-Json
    $offline.external_id = "demo-$($script:State.runTag)-redis-off"
    $offline.title       = 'Demo: Redis offline'
    $resp = Send-DemoListing $offline
    Assert ($resp.Status -eq 201) 'запись без Redis: 201'

    $offlineId = ($resp.Content | ConvertFrom-Json).id
    $script:State.offlineId = $offlineId

    $pending = [int](Demo-SqlScalar "SELECT count(*) FROM core.outbox_events WHERE listing_id=$offlineId AND kind='listing_new' AND published_at IS NULL;")
    Assert ($pending -eq 1) 'outbox: событие ждёт публикации (pending = t)'

    Compose start redis

    $deadline = (Get-Date).AddSeconds(60)
    while ($true) {
        $readyOk  = (Invoke-Http -Method Get -Uri "$core/health/ready").Status -eq 200
        $pubOk    = [int](Demo-SqlScalar "SELECT count(*) FROM core.outbox_events WHERE listing_id=$offlineId AND kind='listing_new' AND published_at IS NOT NULL;") -eq 1
        $logOk    = [int](Demo-SqlScalar "SELECT count(*) FROM notifier.notifications_log WHERE chat_id=$chatId AND listing_id=$offlineId;") -eq 1
        if ($readyOk -and $pubOk -and $logOk) { break }
        if ((Get-Date) -gt $deadline) { throw 'восстановление не завершилось за 60 c (см. logs core-api notifier)' }
        Start-Sleep -Seconds 2
    }
    Assert $true 'после возврата Redis: readiness 200, outbox опубликован, журнал получил запись'

    $deadline2 = (Get-Date).AddSeconds(15)
    do {
        $verAfter = [string](Redis-Cli GET cache:version)
        if ($verAfter -and ([long]$verAfter -gt [long]$verBefore)) { break }
        if ((Get-Date) -gt $deadline2) { break }
        Start-Sleep -Seconds 2
    } while ($false)
    if ($verAfter) { Assert ([long]$verAfter -gt [long]$verBefore) ("версия кэша выросла: {0} -> {1}" -f $verBefore, $verAfter) }
    else { Write-Host '  внимание: cache:version пуст — инвалидация кэша не дошла до Redis' -ForegroundColor Yellow }
}

Step 'Ответы на ошибки' '422 на некорректный фильтр и 404 на отсутствующую карточку — ошибки обработаны, без traceback.' {

    Assert ((Invoke-Http -Method Get -Uri "$listings`?rooms=-1").Status -eq 422)        'некорректный фильтр -> 422'
    Assert ((Invoke-Http -Method Get -Uri "$listings/99999999").Status  -eq 404)       'несуществующее объявление -> 404'
}

# ---------------------------------------------------------------- итог

Write-Host ""
Write-Host "=== Прогон завершён ===" -ForegroundColor Cyan
Write-Host ("chat_id={0}  runTag={1}  listingId={2}  offlineId={3}" -f `
    $script:State.chatId, $script:State.runTag, $script:State.listingId, $script:State.offlineId)
Write-Host "Повторный показ: запустите скрипт снова (новые runTag и chat_id) или -Resume <шаг> для продолжения."
