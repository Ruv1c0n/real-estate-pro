#Requires -Version 5.1
# Тесты вспомогательных функций scripts/demo/demo-auto.ps1.
# Скрипт целиком не выполняется: функции извлекаются через AST и определяются
# в scope теста. Внешние зависимости подменяются: Invoke-WebRequest и
# Invoke-RestMethod — моками Pester, docker — заглушкой-функцией в scope теста
# (Pester 3 не умеет мокать внешние исполняемые файлы).
# Запуск: powershell -Command "Invoke-Pester -Path .\tests"

$scriptPath = Join-Path $PSScriptRoot '..\scripts\demo\demo-auto.ps1'

# --- извлечение функций без выполнения скрипта ---
$ast = [System.Management.Automation.Language.Parser]::ParseFile(
    (Resolve-Path $scriptPath).Path, [ref]$null, [ref]$null)
$functionAsts = $ast.FindAll(
    { param($a) $a -is [System.Management.Automation.Language.FunctionDefinitionAst] }, $false)
foreach ($f in $functionAsts) { Invoke-Expression $f.Extent.Text }

# --- переменные окружения, на которые ссылаются функции ---
$Project  = 'real-estate-demo'
$core     = 'http://127.0.0.1:8000'
$collector = 'http://127.0.0.1:8001'
$mock     = 'http://127.0.0.1:8002'
$notifier = 'http://127.0.0.1:8080'
$listings = "$core/api/v1/listings"
$statePath = Join-Path $env:TEMP ('re-demo-state-test-{0}.json' -f $PID)

# --- заглушка docker: поведение управляется переменными теста ---
# $script:DockerExitCode — код возврата; $script:DockerOutput — строки stdout;
# $script:DockerArgs — последние полученные аргументы.
function docker {
    $script:DockerArgs = @($args)
    if ($script:DockerOutput) { $script:DockerOutput }
    $global:LASTEXITCODE = $script:DockerExitCode
}

Describe 'Assert' {
    It 'проходит при истинном условии' {
        { Assert $true 'условие' } | Should Not Throw
    }
    It 'падает с сообщением ПРОВЕРКА НЕ ПРОЙДЕНА при ложном условии' {
        { Assert $false 'условие' } | Should Throw 'ПРОВЕРКА НЕ ПРОЙДЕНА: условие'
    }
}

Describe 'Invoke-Http' {

    BeforeEach {
        $script:DockerExitCode = 0
        $script:DockerOutput = $null
        $script:DockerArgs = $null
    }
    It 'возвращает статус и содержимое при успешном запросе' {
        Mock Invoke-WebRequest {
            param($Method, $Uri, $Body, $ContentType)
            New-Object psobject -Property @{ StatusCode = 200; Content = '{"id":1}' }
        }
        $r = Invoke-Http -Method Get -Uri 'http://example.com'
        $r.Status | Should Be 200
        $r.Content | Should Be '{"id":1}'
        Assert-MockCalled Invoke-WebRequest -Exactly 1
    }

    It 'передаёт метод, URI, тело и content-type' {
        $script:captured = @{}
        Mock Invoke-WebRequest {
            param($Method, $Uri, $Body, $ContentType)
            $script:captured = @{ Method = $Method; Uri = $Uri; Body = $Body; ContentType = $ContentType }
            New-Object psobject -Property @{ StatusCode = 201; Content = '' }
        }
        Invoke-Http -Method Post -Uri 'http://example.com' -Body 'data' -ContentType 'application/json' | Out-Null
        $script:captured.Method | Should Be 'Post'
        $script:captured.Uri | Should Be 'http://example.com/'
        $script:captured.Body | Should Be 'data'
        $script:captured.ContentType | Should Be 'application/json'
    }

    It 'пробрасывает исключение, если ответа нет (сеть недоступна)' {
        Mock Invoke-WebRequest { throw [System.Net.WebException]::new('connection refused') }
        { Invoke-Http -Method Get -Uri 'http://example.com' } | Should Throw
    }
}

Describe 'Wait-Ready' {

    BeforeEach {
        $script:DockerExitCode = 0
        $script:DockerOutput = $null
        $script:DockerArgs = $null
    }
    It 'возвращает ответ сразу, когда сервис готов' {
        Mock Invoke-RestMethod { New-Object psobject -Property @{ status = 'ready' } }
        $r = Wait-Ready 'http://example.com/health/ready' -Seconds 5
        $r.status | Should Be 'ready'
    }

    It 'падает по таймауту, если сервис так и не ответил' {
        Mock Invoke-RestMethod { throw [System.Net.WebException]::new('timeout') }
        { Wait-Ready 'http://example.com/health/ready' -Seconds 2 } | Should Throw 'Не дождались готовности'
    }

    It 'дожидается готовности после неудачных попыток' {
        $script:attempts = 0
        Mock Invoke-RestMethod {
            $script:attempts++
            if ($script:attempts -lt 2) { throw [System.Net.WebException]::new('not yet') }
            New-Object psobject -Property @{ status = 'ok' }
        }
        $r = Wait-Ready 'http://example.com/health/ready' -Seconds 10
        $r.status | Should Be 'ok'
        $script:attempts | Should Be 2
    }
}

Describe 'Send-DemoListing' {

    BeforeEach {
        $script:DockerExitCode = 0
        $script:DockerOutput = $null
        $script:DockerArgs = $null
    }
    It 'отправляет payload как UTF-8 JSON с корректным content-type' {
        $script:captured = @{}
        Mock Invoke-WebRequest {
            param($Method, $Uri, $Body, $ContentType)
            $script:captured = @{ Method = $Method; Uri = $Uri; Body = $Body; ContentType = $ContentType }
            New-Object psobject -Property @{ StatusCode = 201; Content = '{"id":42}' }
        }
        $payload = @{ source = 'mock'; external_id = 'demo-abc'; price_usd = 380 }
        $r = Send-DemoListing $payload
        $r.Status | Should Be 201

        $script:captured.Uri | Should Be $listings
        $script:captured.ContentType | Should Be 'application/json; charset=utf-8'

        $sent = [System.Text.Encoding]::UTF8.GetString($script:captured.Body) | ConvertFrom-Json
        $sent.source | Should Be 'mock'
        $sent.external_id | Should Be 'demo-abc'
        $sent.price_usd | Should Be 380
    }
}

Describe 'Demo-SqlScalar' {

    BeforeEach {
        $script:DockerExitCode = 0
        $script:DockerOutput = $null
        $script:DockerArgs = $null
    }
    It 'возвращает первую непустую строку вывода psql' {
        $script:DockerOutput = @('', '3', '')
        Demo-SqlScalar 'SELECT count(*)' | Should Be '3'
    }

    It 'падает при ненулевом коде возврата docker' {
        $script:DockerExitCode = 1
        { Demo-SqlScalar 'SELECT bad' } | Should Throw 'SQL failed'
    }

    It 'формирует команду с -t -A для скалярного вывода' {
        $script:DockerOutput = @('1')
        Demo-SqlScalar 'SELECT 1' | Out-Null
        ($script:DockerArgs -join ' ') | Should Match '-t -A'
    }
}

Describe 'Demo-Sql' {

    BeforeEach {
        $script:DockerExitCode = 0
        $script:DockerOutput = $null
        $script:DockerArgs = $null
    }
    It 'падает при ненулевом коде возврата docker' {
        $script:DockerExitCode = 1
        $err = $null
        try { Demo-Sql 'SELECT bad' } catch { $err = $_.Exception.Message }
        $err | Should Match 'docker compose .* failed'
    }

    It 'формирует команду с ON_ERROR_STOP' {
        Demo-Sql 'SELECT 1;'
        ($script:DockerArgs -join ' ') | Should Match 'ON_ERROR_STOP=1'
    }
}

Describe 'Compose' {

    BeforeEach {
        $script:DockerExitCode = 0
        $script:DockerOutput = $null
        $script:DockerArgs = $null
    }
    It 'подставляет имя проекта и профиль mock' {
        Compose up -d
        $joined = $script:DockerArgs -join ' '
        $joined | Should Match '-p real-estate-demo'
        $joined | Should Match '--profile mock'
    }

    It 'падает при ошибке docker compose' {
        $script:DockerExitCode = 1
        { Compose up -d } | Should Throw 'failed'
    }
}

Describe 'Redis-Cli' {

    BeforeEach {
        $script:DockerExitCode = 0
        $script:DockerOutput = $null
        $script:DockerArgs = $null
    }
    It 'пробрасывает исключение при ошибке redis-cli' {
        $script:DockerExitCode = 1
        { Redis-Cli XREVRANGE listings.new + - } | Should Throw 'redis-cli'
    }

    It 'формирует команду exec -T redis redis-cli' {
        Redis-Cli PING | Out-Null
        $joined = $script:DockerArgs -join ' '
        $joined | Should Match 'exec -T redis redis-cli'
    }
}

# --- очистка ---
$stateFile = Get-Item $statePath -ErrorAction SilentlyContinue
if ($stateFile) { Remove-Item $stateFile -Force }
