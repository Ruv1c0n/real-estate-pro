"""Redis-дедуп (ФТ-1.5): быстрая проверка дублей до отправки; окончательную
уникальность обеспечивают Core API и PostgreSQL.

Хранится в SET dedup:urls — хэши успешно принятых записей (ТЗ 3.3). Хэш —
url_hash по contracts.md, раздел «Дедупликация объявлений»:
sha256(source|external_id); эталонная реализация — core-api/app/listing_hashes.py.
Хэш добавляется в набор только после успешного ответа Core API (200/201).

Набор можно восстановить или очистить без потери объявлений: утраченный
хэш приводит лишь к повторному POST, на который Core API отвечает дублем.
При недоступности Redis отправка продолжается через идемпотентный API
(НФТ-7): processed() отвечает «не видели», mark_processed() молчит; смена
состояния логируется один раз, без спама на каждой записи.
"""

import hashlib
import logging

logger = logging.getLogger(__name__)

DEDUP_SET_KEY = "dedup:urls"


def url_hash(source: str, external_id: str) -> str:
    """url_hash = SHA-256 от строки «source|external_id» (contracts.md, ТЗ 3.3)."""
    return hashlib.sha256(f"{source}|{external_id}".encode()).hexdigest()


class RedisDedup:
    def __init__(self, redis_client) -> None:
        # redis.asyncio.Redis; используются только sismember/sadd, поэтому
        # в тестах подставляется любой объект с теми же методами.
        self._redis = redis_client
        self._down = False

    @staticmethod
    def _member(source: str, external_id: str) -> str:
        return url_hash(source, external_id)

    async def processed(self, source: str, external_id: str) -> bool:
        try:
            known = await self._redis.sismember(
                DEDUP_SET_KEY, self._member(source, external_id)
            )
        except Exception as exc:  # любая ошибка Redis = деградация, не падение
            logger.debug("Redis dedup check failed", exc_info=True)
            self._log_state(down=True, exc=exc)
            return False
        self._log_state(down=False)
        return bool(known)

    async def mark_processed(self, source: str, external_id: str) -> None:
        try:
            await self._redis.sadd(DEDUP_SET_KEY, self._member(source, external_id))
        except Exception as exc:  # см. processed()
            logger.debug("Redis dedup mark failed", exc_info=True)
            self._log_state(down=True, exc=exc)

    def _log_state(self, down: bool, exc: Exception | None = None) -> None:
        if down and not self._down:
            logger.warning("Redis недоступен — дедуп пропускается: %s", exc)
        elif not down and self._down:
            logger.info("Redis снова доступен — дедуп работает")
        self._down = down
