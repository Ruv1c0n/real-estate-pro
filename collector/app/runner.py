"""Оркестрация сбора: запуски с реестром run-ов, пакетное расписание,
stream-режим и подмена источника (ФТ-1.2, 1.4, 1.5, 1.6, 1.8).

Источник выбирается по конфигурации (ФТ-1.2):
- MOCK_MODE=false — внешний API (SOURCE_API_URL/SOURCE_API_TOKEN). Без
  реквизитов сервис сообщает об ошибке и переходит на mock;
- MOCK_MODE=true (по умолчанию) — mock-сервер mock-avito (MOCK_SOURCE_URL,
  compose-профиль `mock`, contracts.md §4).
При отказе API, таймауте или блокировке подмена идёт по цепочке
«внешний API → mock-сервер → встроенный дамп» и отражается в логах и в
поле source=mock: реквизиты реального источника синтетике не присваиваются.

Параллельные циклы одного источника не допускаются (ФТ-1.4): активный
запуск блокирует start_cycle (409 у POST /collect/run); тик расписания и
итерация stream в это время пропускаются.

Недоставленное в stream-режиме (повторы исчерпаны) остаётся в очереди до
следующих итераций: отметка чтения источника уже сдвинута, и повторно он
эту запись не отдаст. Если Core API в отказе передал Retry-After, очередь
не трогается до его истечения: повтор раньше срока стал бы отправкой,
которую Core API просил не делать. Очередь живёт в памяти до доставки или
перезапуска сервиса.
"""

import asyncio
import logging
import random
import uuid
from datetime import UTC, datetime, timedelta
from typing import Literal

import httpx
from pydantic import BaseModel, Field

from app.adapters.avito import AvitoApiAdapter
from app.adapters.base import AdapterError, ListingAdapter, SourceConfigError
from app.adapters.mock import MockAdapter
from app.config import Settings
from app.dedup import RedisDedup
from app.dicts import DictsService, DictsSnapshot
from app.normalize import NormalizeError, normalize
from app.publisher import CoreApiPublisher, DeliveryResult
from app.rate_limit import AsyncTokenBucketRateLimiter
from app.schemas import RawListing

logger = logging.getLogger(__name__)

_KEEP_RUNS = 20
_MAX_REASONS = 100
_SHUTDOWN_GRACE_SEC = 5.0

# created/duplicate — доставлено; skipped_invalid — отброшена нормализацией;
# skipped_dedup — уже обработана; failed — повторы доставки исчерпаны
# (запись доступна для повторного запуска); rejected — Core API ответил 4xx.
Outcome = Literal[
    "created",
    "duplicate",
    "skipped_invalid",
    "skipped_dedup",
    "failed",
    "rejected",
]


class RunInProgressError(RuntimeError):
    """Активный запуск уже идёт — POST /collect/run отвечает 409 (ФТ-1.4)."""


class RunInfo(BaseModel):
    """Статус запуска; выдаётся GET /collect/runs/{run_id} (ФТ-1.4)."""

    run_id: str
    trigger: str  # manual | schedule
    status: Literal["running", "completed", "failed"] = "running"
    source_used: str = ""
    fallback_used: bool = False  # источник заменён mock-ом (ФТ-1.2)
    started_at: str = ""
    finished_at: str | None = None
    fetched: int = 0
    created: int = 0
    duplicates: int = 0
    skipped_invalid: int = 0
    skipped_dedup: int = 0
    failed_delivery: int = 0
    rejected: int = 0
    not_processed: int = 0  # не дошли руки: цикл остановлен после отказа Core API
    reasons: list[str] = Field(default_factory=list)
    error: str | None = None

    def add_reason(self, reason: str) -> None:
        if len(self.reasons) < _MAX_REASONS:
            self.reasons.append(reason)


class StreamStats(BaseModel):
    """Счётчики stream-режима (ФТ-1.8) между импортами набора."""

    sent: int = 0
    skipped: int = 0
    failed: int = 0
    last_sent_at: str | None = None
    last_source: str = ""


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


class CollectRunner:
    def __init__(
        self,
        config: Settings,
        client: httpx.AsyncClient,
        dicts: DictsService,
        dedup: RedisDedup,
        publisher: CoreApiPublisher,
        mock_adapter: MockAdapter,
        rng: random.Random | None = None,
        rate_limiter: AsyncTokenBucketRateLimiter | None = None,
    ) -> None:
        self._config = config
        self._client = client
        self._dicts = dicts
        self._dedup = dedup
        self._publisher = publisher
        self._mock = mock_adapter  # встроенный дамп: последняя инстанция подмены
        self._rng = rng or random.Random()
        self._limiter = rate_limiter
        self._active = False
        self._runs: dict[str, RunInfo] = {}
        self._tasks: set[asyncio.Task] = set()
        self._cycle_lock = asyncio.Lock()
        self._down: set[int] = set()  # источники, по которым уже сказали «недоступен»
        self.stream_stats = StreamStats()
        self._pending: list[RawListing] = []  # недоставленное stream, старые вперёд
        # Окно из Retry-After Core API: до этого момента stream-доставку не
        # начинаем (None — окна нет).
        self._retry_after_at: datetime | None = None
        self._mock_server, self._external = None, None
        self._external_unconfigured = False  # внешний API ожидался, но не задан
        self._configure_sources()

    # --- Источники (ФТ-1.2) ------------------------------------------------

    def _http_adapter(
        self, base_url: str, *, source: str, token=None
    ) -> ListingAdapter:
        return AvitoApiAdapter(
            base_url,
            token,
            self._client,
            source=source,
            rate_limiter=self._limiter,
        )

    def _configure_sources(self) -> None:
        config = self._config
        if config.mock_source_url:
            self._mock_server = self._http_adapter(
                config.mock_source_url, source="mock"
            )
        if config.mock_mode:
            return
        try:
            self._external = self._http_adapter(
                config.source_api_url or "",
                source="avito",
                token=config.source_api_token,
            )
        except SourceConfigError as exc:
            # Сервис явно сообщает об ошибке и переходит на mock.
            self._external_unconfigured = True
            logger.error(
                "MOCK_MODE=false, но внешний источник не настроен (%s) — "
                "сбор идёт из mock (ФТ-1.2)",
                exc,
            )

    def _source_chain(self) -> list[ListingAdapter]:
        """Порядок подмены: внешний API → mock-сервер → встроенный дамп."""
        chain = [
            adapter
            for adapter in (self._external, self._mock_server)
            if adapter is not None
        ]
        chain.append(self._mock)
        return chain

    def build_adapter(self) -> ListingAdapter:
        """Первый источник цепочки — тот, с которого начинается сбор."""
        return self._source_chain()[0]

    def _note_down(self, adapter: ListingAdapter, exc: Exception) -> None:
        if id(adapter) not in self._down:
            logger.warning(
                "Источник «%s» недоступен (%s) — подмена на mock (ФТ-1.2)",
                adapter.code,
                exc,
            )
        self._down.add(id(adapter))

    def _note_up(self, adapter: ListingAdapter) -> None:
        if id(adapter) in self._down:
            logger.info("Источник «%s» снова доступен", adapter.code)
        self._down.discard(id(adapter))

    # --- Реестр запусков и пакетный цикл (ФТ-1.4) ---------------------------

    def run_info(self, run_id: str) -> RunInfo | None:
        return self._runs.get(run_id)

    async def start_cycle(self, trigger: str = "manual") -> str:
        """Ставит пакетный цикл в фон и возвращает run_id (ФТ-1.4)."""
        if self._active:
            raise RunInProgressError("Сбор уже выполняется")
        run = RunInfo(run_id=uuid.uuid4().hex, trigger=trigger, started_at=_now_iso())
        self._runs[run.run_id] = run
        while len(self._runs) > _KEEP_RUNS:
            self._runs.pop(next(iter(self._runs)))
        self._active = True
        try:
            task = asyncio.create_task(self._run_cycle(run))
        except Exception:
            self._active = False
            raise
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return run.run_id

    async def _run_cycle(self, run: RunInfo) -> None:
        try:
            async with self._cycle_lock:
                await self._collect(run)
        except asyncio.CancelledError:
            run.status = "failed"
            run.error = "остановлен при завершении сервиса"
            logger.warning("Цикл %s остановлен при завершении сервиса", run.run_id)
            raise
        except Exception as exc:  # неожиданная ошибка не должна молчать
            run.status = "failed"
            run.error = f"внутренняя ошибка: {exc}"
            logger.exception("Цикл %s упал", run.run_id)
        finally:
            run.finished_at = _now_iso()
            self._active = False

    async def shutdown(
        self, grace: float | None = None, background: asyncio.Task | None = None
    ) -> None:
        """Завершение сервиса (НФТ-9): фоновая задача (расписание или stream)
        и активный цикл получают общий grace секунд, затем отменяются —
        зависшая итерация не мешает остановке. Недоставленное не помечается
        в дедупе и будет обработано повторным запуском; идемпотентный API
        не даст дубля."""
        grace = _SHUTDOWN_GRACE_SEC if grace is None else grace
        pending = {task for task in self._tasks if not task.done()}
        if background is not None and not background.done():
            pending.add(background)
        if not pending:
            return
        _done, still_running = await asyncio.wait(pending, timeout=grace)
        for task in still_running:
            task.cancel()
        await asyncio.gather(*still_running, return_exceptions=True)

    async def _collect(self, run: RunInfo) -> None:
        adapter, raws = await self._fetch_with_fallback(run)
        if run.status == "failed":
            return
        run.source_used = adapter.code
        run.fetched = len(raws)
        snapshot = await self._dicts.refresh()
        if snapshot is None:
            logger.warning(
                "Справочники недоступны — нормализация в режиме деградации: "
                "проходят только записи в USD"
            )
        for index, raw in enumerate(raws):
            outcome, reason, _retry_after = await self._deliver(raw, snapshot)
            self._count(run, raw, outcome, reason)
            if run.status == "failed":  # Core API недоступен — остаток не шлём
                run.not_processed = len(raws) - index - 1
                break
        if run.status == "failed":
            logger.error(
                "Цикл %s остановлен: %s (не обработано %d записей)",
                run.run_id,
                run.error,
                run.not_processed,
            )
            return
        run.status = "completed"
        logger.info(
            "Цикл %s завершён: источник=%s, получено=%d, создано=%d, дублей=%d, "
            "некорректные=%d, дедуп=%d, отклонено Core API=%d",
            run.run_id,
            run.source_used,
            run.fetched,
            run.created,
            run.duplicates,
            run.skipped_invalid,
            run.skipped_dedup,
            run.rejected,
        )

    async def _fetch_with_fallback(
        self, run: RunInfo
    ) -> tuple[ListingAdapter, list[RawListing]]:
        """Первый доступный источник цепочки; подмена отражается в run и логах."""
        errors: list[str] = []
        chain = self._source_chain()
        for position, adapter in enumerate(chain):
            try:
                raws = await adapter.fetch()
            except AdapterError as exc:
                errors.append(f"{adapter.code}: {exc}")
                self._note_down(adapter, exc)
                continue
            self._note_up(adapter)
            # Подмена — и когда выбранный настройками внешний API не задан:
            # тогда mock оказывается первым в цепочке.
            run.fallback_used = position > 0 or self._external_unconfigured
            return adapter, raws
        run.status = "failed"
        run.error = "все источники недоступны: " + "; ".join(errors)
        return chain[-1], []

    def _count(self, run: RunInfo, raw: RawListing, outcome: Outcome, reason) -> None:
        if outcome == "created":
            run.created += 1
        elif outcome == "duplicate":
            run.duplicates += 1
        elif outcome == "skipped_dedup":
            run.skipped_dedup += 1
        elif outcome == "rejected":
            run.rejected += 1
            run.add_reason(f"{raw.external_id}: {reason}")
        elif outcome == "skipped_invalid":
            run.skipped_invalid += 1
            run.add_reason(f"{raw.external_id}: {reason}")
        else:
            run.failed_delivery += 1
            run.add_reason(f"{raw.external_id}: {reason}")
            # После исчерпания повторов запись остаётся доступной для повторного
            # запуска (ФТ-1.6); слать остаток в недоступный API нет смысла.
            run.status = "failed"
            run.error = f"Core API недоступен после повторов ({reason})"

    # --- Доставка (ФТ-1.3, 1.5, 1.6) ---------------------------------------

    async def _deliver(
        self, raw: RawListing, snapshot: DictsSnapshot | None
    ) -> tuple[Outcome, str | None, float | None]:
        """Доставляет запись; Retry-After — из отказа Core API, если был."""
        try:
            payload = normalize(raw, snapshot)
        except NormalizeError as exc:
            logger.info("Пропуск %s: %s", raw.external_id, exc)
            return "skipped_invalid", str(exc), None
        if await self._dedup.processed(payload.source, payload.external_id):
            logger.debug(
                "Дедуп: %s/%s уже обработано", payload.source, payload.external_id
            )
            return "skipped_dedup", None, None
        result, message, retry_after = await self._publisher.send(payload.to_dict())
        if result in (DeliveryResult.CREATED, DeliveryResult.DUPLICATE):
            # Хэш помечается обработанным только после 200/201 (ФТ-1.5).
            await self._dedup.mark_processed(payload.source, payload.external_id)
            if result is DeliveryResult.CREATED:
                return "created", None, None
            return "duplicate", None, None
        if result is DeliveryResult.VALIDATION_ERROR:
            # Прочий 4xx повтором не исправится: причина — в логе и реестре.
            logger.warning(
                "Отклонено Core API %s/%s: %s",
                payload.source,
                payload.external_id,
                message,
            )
            return "rejected", message, None
        logger.warning(
            "Не доставлено %s/%s: %s", payload.source, payload.external_id, message
        )
        return "failed", message, retry_after

    # --- Расписание (ФТ-1.4) -----------------------------------------------

    async def schedule_loop(self, stop: asyncio.Event) -> None:
        """Пакетный сбор по расписанию (ФТ-1.4; интервал — конфигурация)."""
        logger.info(
            "Расписание пакетного сбора: каждые %d с",
            self._config.collect_interval_sec,
        )
        while not stop.is_set():
            try:
                await self.start_cycle("schedule")
            except RunInProgressError:
                logger.info("Тик расписания пропущен: предыдущий цикл ещё выполняется")
            except Exception:
                logger.exception("Цикл расписания завершился ошибкой")
            try:
                await asyncio.wait_for(
                    stop.wait(), timeout=self._config.collect_interval_sec
                )
                break  # стоп установлен — выходим
            except TimeoutError:
                pass  # интервал прошёл — следующий тик

    # --- Stream-режим (ФТ-1.8) ---------------------------------------------

    async def stream_loop(self, stop: asyncio.Event) -> None:
        """Новая запись раз в 5–30 с; планировщик пакетного сбора отключён,
        ручная загрузка всего набора (POST /collect/run) остаётся доступной."""
        low = self._config.mock_stream_min_sec
        high = self._config.mock_stream_max_sec
        logger.info("Stream-режим: новая запись раз в %d–%d с", low, high)
        while not stop.is_set():
            try:
                await self.stream_tick()
            except asyncio.CancelledError:
                logger.warning("Stream-итерация остановлена при завершении сервиса")
                raise
            except Exception:
                logger.exception("Stream-итерация завершилась ошибкой")
            interval = self._rng.uniform(low, high)
            try:
                await asyncio.wait_for(stop.wait(), timeout=interval)
                break  # стоп установлен — выходим
            except TimeoutError:
                pass  # интервал прошёл — следующая запись

    async def stream_tick(self) -> list[RawListing]:
        """Одна итерация потока: забирает у источника новое и доставляет.

        Недоставленное прошлых итераций идёт первым и повторяется на каждом
        тике, пока не будет доставлено или отклонено: отметка чтения
        источника уже сдвинута, повторно он эту запись не отдаст.
        Отказ с Retry-After откладывает доставку очереди до его истечения:
        окно может быть длиннее интервала тиков.
        """
        if self._cycle_lock.locked():
            logger.debug("Stream-итерация пропущена: идёт пакетный цикл")
            return []
        async with self._cycle_lock:
            raws, source = await self._fetch_stream()
            self.stream_stats.last_source = source.code
            now = datetime.now(UTC)
            if self._retry_after_at is not None and now < self._retry_after_at:
                # Core API просил подождать (Retry-After): до истечения окна
                # доставку не начинаем, и новое у источника встаёт в очередь.
                logger.debug(
                    "Stream-доставка отложена: Retry-After Core API до %s",
                    self._retry_after_at.isoformat(timespec="seconds"),
                )
                self._pending = [*self._pending, *raws]
                return raws
            snapshot = await self._dicts.refresh()
            queue = [*self._pending, *raws]
            for index, raw in enumerate(queue):
                # Пока запись не обработана, очередь начинается с неё: при любом
                # исходе (отказ Core API, неожиданная ошибка, отмена) она и
                # остаток остаются недоставленными.
                self._pending = queue[index:]
                outcome, reason, retry_after = await self._deliver(raw, snapshot)
                self._count_stream(raw, outcome, reason)
                if outcome == "failed":
                    if retry_after is not None:
                        self._retry_after_at = datetime.now(UTC) + timedelta(
                            seconds=retry_after
                        )
                        logger.info(
                            "Core API просил подождать %g с (Retry-After) — "
                            "stream-доставка возобновится не раньше %s",
                            retry_after,
                            self._retry_after_at.isoformat(timespec="seconds"),
                        )
                    break  # Core API недоступен — остаток ждёт следующего тика
                self._pending = queue[index + 1 :]
            return raws

    async def _fetch_stream(self) -> tuple[list[RawListing], ListingAdapter]:
        """Новое у источника, который публикует сам; при его недоступности
        новую запись генерирует встроенный mock по образцам дампа."""
        for adapter in (self._external, self._mock_server):
            if adapter is None:
                continue
            try:
                fresh = await adapter.fetch_new()
            except AdapterError as exc:
                self._note_down(adapter, exc)
                continue
            self._note_up(adapter)
            return fresh, adapter
        try:
            return [await self._mock.fetch_stream_one()], self._mock
        except AdapterError as exc:
            logger.warning("Stream-генератор недоступен: %s", exc)
            return [], self._mock

    def _count_stream(self, raw: RawListing, outcome: Outcome, reason) -> None:
        stats = self.stream_stats
        if outcome in ("created", "duplicate"):
            stats.sent += 1
            stats.last_sent_at = _now_iso()
        elif outcome == "skipped_dedup":
            return  # то же объявление повторно источником — не в счёт
        elif outcome == "skipped_invalid":
            stats.skipped += 1
            logger.info("Stream-пропуск %s: %s", raw.external_id, reason)
        else:
            stats.failed += 1
            logger.warning("Stream-недоставка %s: %s", raw.external_id, reason)
