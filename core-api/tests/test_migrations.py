"""Интеграционный тест миграций Alembic (зона Ильи: миграции — ТЗ 6.1, НФТ-6).

Запускается ТОЛЬКО при заданной переменной окружения MIGRATION_TEST_DSN —
DSN администратора **изолированного** сервера PostgreSQL (к служебной базе
`postgres`), например:

    MIGRATION_TEST_DSN=postgresql://app:app@127.0.0.1:5432/postgres

Требуется именно изолированный сервер (одноразовый `docker run postgres:16`
или services-контейнер CI): роли per-service глобальны для кластера, и на
общем дев-инстансе их DROP на шаге downgrade заблокируют гранты из других
баз. На каждом прогоне тест создаёт одноразовую базу, гоняет миграции
в обе стороны (upgrade head / downgrade base / upgrade head) и проверяет
результат: состав схемы core, версию (сверяется с фактическим head),
роли per-service, изоляцию схем, дефолтные права ALTER DEFAULT PRIVILEGES
в обе стороны и компенсационные GRANT (0004). Без переменной окружения — skip.

Отдельно проверяется экспорт DDL без подключения к базе (`--sql`): база для
него не нужна, поэтому он выполняется всегда.
"""

import asyncio
from pathlib import Path

import asyncpg
from sqlalchemy.engine import make_url

CORE_API_DIR = Path(__file__).resolve().parents[1]

# Тест адаптивен к составу миграций в текущем checkout: на ветке с одной
# 0001 head = "0001" (роли не проверяются), в стеке с 0002 — полная проверка.
HAS_0002 = (
    CORE_API_DIR / "alembic" / "versions" / "0002_roles_per_service.py"
).exists()

HAS_0003 = (
    CORE_API_DIR / "alembic" / "versions" / "0003_fk_indexes_checks.py"
).exists()

HAS_0004 = (
    CORE_API_DIR / "alembic" / "versions" / "0004_roles_notifier_ddl.py"
).exists()

# Стенд-заглушка для 0004: объект в схеме notifier, созданный общей ролью
# до миграций (на реальном стенде его создаёт раннер под app). 0004 обязан
# перенести его владение роли notifier; identity-последовательность проверяет,
# что перенос доходит и до принадлежащих таблице последовательностей.
PROBE_TABLE = "notifier.migration_probe_ownership"

# SQL-миграции notifier применяет раннер под сервисной ролью — фактический
# путь деплоя per-service; тест гоняет те же файлы после alembic head
# (issue #144 п.3)
NOTIFIER_MIGRATIONS = CORE_API_DIR.parent / "notifier" / "migrations"

# Заглушка для офлайн-режима (--sql): подключение не открывается, URL нужен
# только env.py для конфигурации контекста Alembic
OFFLINE_DATABASE_URL = "postgresql+asyncpg://app:app@127.0.0.1:5432/realestate"


async def _create_probe(conn: asyncpg.Connection) -> None:
    await conn.execute("CREATE SCHEMA IF NOT EXISTS notifier")
    await conn.execute(
        "CREATE TABLE notifier.migration_probe_ownership ("
        " id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY)"
    )


async def _apply_notifier_sql(dsn: str) -> None:
    """Фактический путь деплоя: раннер применяет SQL-миграции notifier
    под ролью notifier уже после alembic head (issue #144 п.3)."""
    files = sorted(NOTIFIER_MIGRATIONS.glob("*.sql"))
    assert files, "SQL-миграции notifier не найдены"
    conn = await asyncpg.connect(dsn)
    try:
        await conn.execute("SET ROLE notifier")
        for path in files:
            await conn.execute(path.read_text(encoding="utf-8"))
    finally:
        await conn.close()
    # объекты, созданные под ролью notifier, принадлежат ей (0004)
    conn = await asyncpg.connect(dsn)
    try:
        for table in ("users", "subscriptions", "notifications_log"):
            owner = await conn.fetchval(
                "SELECT pg_get_userbyid(c.relowner) FROM pg_class c"
                " JOIN pg_namespace n ON n.oid = c.relnamespace"
                " WHERE n.nspname = 'notifier' AND c.relname = $1",
                table,
            )
            assert owner == "notifier", (
                f"notifier.{table}, созданная под ролью notifier,"
                f" получила владельца {owner}"
            )
    finally:
        await conn.close()


async def _verify_schema(dsn: str, head: str, *, expect_seeded: bool) -> None:
    conn = await asyncpg.connect(dsn)
    try:
        tables = await conn.fetch(
            "SELECT table_name FROM information_schema.tables"
            " WHERE table_schema = 'core'"
        )
        assert len(tables) == 9, f"ожидались 9 таблиц core, получено {len(tables)}"
        version = await conn.fetchval("SELECT version_num FROM public.alembic_version")
        assert version == head, f"версия {version}, ожидался head {head}"
        if HAS_0002:
            roles = await conn.fetch(
                "SELECT rolname FROM pg_roles WHERE rolname IN ('core_api', 'notifier')"
            )
            assert len(roles) == 2, "роли per-service не созданы"
            assert await conn.fetchval(
                "SELECT has_table_privilege('core_api', 'core.listings', 'SELECT')"
            )
            assert await conn.fetchval(
                "SELECT has_schema_privilege('notifier', 'notifier', 'USAGE')"
            )
            assert not await conn.fetchval(
                "SELECT has_schema_privilege('notifier', 'core', 'USAGE')"
            )
            assert not await conn.fetchval(
                "SELECT has_schema_privilege('core_api', 'notifier', 'USAGE')"
            )
        if HAS_0003:
            indexes = await conn.fetch(
                "SELECT indexname FROM pg_indexes WHERE schemaname = 'core'"
                " AND indexname IN ('listing_photos_listing_id_idx',"
                " 'listing_duplicates_listing_b_id_idx',"
                " 'outbox_events_listing_id_idx',"
                " 'city_name_aliases_city_id_idx')"
            )
            assert len(indexes) == 4, "индексы FK-колонок не созданы"
            checks = await conn.fetch(
                "SELECT conname FROM pg_constraint WHERE conname IN"
                " ('outbox_events_kind_listing_chk',"
                " 'city_name_aliases_alias_norm_chk',"
                " 'countries_code_upper_chk', 'currencies_code_upper_chk',"
                " 'listings_url_hash_len_chk', 'listings_content_hash_len_chk',"
                " 'listing_duplicates_content_hash_len_chk')"
            )
            assert len(checks) == 7, "CHECK-доки 0003 не созданы"
        if HAS_0004:
            # 0004: DDL-право роли notifier на свою схему (issue #135)
            assert await conn.fetchval(
                "SELECT has_schema_privilege('notifier', 'notifier', 'CREATE')"
            )
            # CREATE на уровне БД не выдаётся (шире пределов ТЗ 6.5)
            assert not await conn.fetchval(
                "SELECT has_database_privilege('notifier', current_database(), 'CREATE')"
            )
            # владение самой схемой остаётся у bootstrap-роли
            schema_owner = await conn.fetchval(
                "SELECT pg_get_userbyid(n.nspowner) FROM pg_namespace n"
                " WHERE n.nspname = 'notifier'"
            )
            assert schema_owner != "notifier", (
                "владение схемой notifier не должно уходить роли notifier"
            )
            # владение существующими объектами перенесено роли notifier
            probe_owner = await conn.fetchval(
                "SELECT pg_get_userbyid(c.relowner) FROM pg_class c"
                f" WHERE c.oid = '{PROBE_TABLE}'::regclass"
            )
            assert probe_owner == "notifier", (
                f"владение probe-таблицей не перенесено (получено: {probe_owner})"
            )
            assert (
                await conn.fetchval(
                    "SELECT pg_get_userbyid(c.relowner) FROM pg_class c"
                    " WHERE c.oid = 'notifier.migration_probe_ownership_id_seq'::regclass"
                )
                == "notifier"
            ), "владение identity-последовательностью не перенесено"
            # компенсационный GRANT прежнему владельцу (п.4 докстринга 0004):
            # выпавший GRANT молча оставит роль запуска без DML на её бывшей
            # таблице. Прежний владелец probe-таблицы — роль запуска (probe
            # создаётся под DSN-ролью), app — superuser в CI/compose, поэтому
            # has_table_privilege был бы true всегда — проверяем ACL напрямую
            assert await conn.fetchval(
                "SELECT EXISTS ("
                " SELECT 1 FROM aclexplode(c.relacl) a"
                " WHERE a.grantee::regrole::text = current_user::text"
                " AND a.privilege_type = 'INSERT')"
                f" FROM pg_class c WHERE c.oid = '{PROBE_TABLE}'::regclass"
            ), "компенсационный GRANT прежнему владельцу probe-таблицы не выдан"
            # эмуляция раннера notifier под сервисной ролью: создаёт и удаляет
            # таблицу своей схемы (на 0002 без 0004 падало с permission denied)
            probe_conn = await asyncpg.connect(dsn)
            try:
                await probe_conn.execute("SET ROLE notifier")
                await probe_conn.execute(
                    "CREATE TABLE notifier.migration_probe_ddl (id INT)"
                )
                await probe_conn.execute("DROP TABLE notifier.migration_probe_ddl")
                # дефолтные права FOR ROLE notifier -> app (п.3 докстринга
                # 0004): объект, созданный сервисной ролью в per-service
                # режиме, остаётся доступен общей роли на DML. app —
                # superuser в CI/compose (POSTGRES_USER), has_table_privilege
                # для него всегда true — проверяем ACL таблицы напрямую
                await probe_conn.execute(
                    "CREATE TABLE notifier.migration_probe_default_notifier (id INT)"
                )
                assert await conn.fetchval(
                    "SELECT EXISTS ("
                    " SELECT 1 FROM aclexplode(c.relacl) a"
                    " WHERE a.grantee::regrole::text = 'app'"
                    " AND a.privilege_type = 'INSERT')"
                    " FROM pg_class c WHERE c.oid ="
                    " 'notifier.migration_probe_default_notifier'::regclass"
                ), "таблица, созданная под notifier, недоступна app на INSERT"
                await probe_conn.execute(
                    "DROP TABLE notifier.migration_probe_default_notifier"
                )
                # дефолтные права FOR ROLE app -> notifier: объект, созданный
                # bootstrap-ролью app (как раннер в дефолтном режиме), доступен
                # notifier на DML — ALTER-миграции 0002/0003 под ролью notifier
                # не ломаются. Явный SET ROLE app: контракт 0004 привязан к
                # роли app, а не к роли запуска Alembic (п.3 докстринга 0004)
                await probe_conn.execute("RESET ROLE")
                await probe_conn.execute("SET ROLE app")
                await probe_conn.execute(
                    "CREATE TABLE notifier.migration_probe_default_app (id INT)"
                )
                assert await conn.fetchval(
                    "SELECT has_table_privilege('notifier',"
                    " 'notifier.migration_probe_default_app', 'INSERT')"
                ), "таблица, созданная под app, недоступна notifier на INSERT"
                await probe_conn.execute(
                    "DROP TABLE notifier.migration_probe_default_app"
                )
            finally:
                await probe_conn.close()
        if expect_seeded:
            assert await conn.fetchval("SELECT count(*) FROM core.countries") == 5
            assert (
                await conn.fetchval("SELECT count(*) FROM core.city_name_aliases") == 14
            )
    finally:
        await conn.close()


def test_migrations_full_cycle(temporary_database, run_alembic) -> None:
    asyncio.run(_lifecycle(temporary_database, run_alembic))


async def _lifecycle(temporary_database, run_alembic) -> None:
    async with temporary_database() as url:
        dsn = url.render_as_string(hide_password=False)
        heads = await run_alembic(url, "heads")
        head = heads.strip().split()[0]

        if HAS_0004:
            # объект общей роли в схеме notifier до миграций — как на стенде,
            # где раннер уже создал таблицы под app (issue #135)
            conn = await asyncpg.connect(dsn)
            try:
                await _create_probe(conn)
            finally:
                await conn.close()

        await run_alembic(url, "upgrade", "head")
        await _verify_schema(dsn, head, expect_seeded=True)
        if HAS_0004:
            await _apply_notifier_sql(dsn)

        await run_alembic(url, "downgrade", "base")
        conn = await asyncpg.connect(dsn)
        try:
            leftover = await conn.fetchval(
                "SELECT count(*) FROM information_schema.tables"
                " WHERE table_schema = 'core'"
            )
            assert leftover == 0, "после downgrade base остались таблицы core"
            if HAS_0002:
                roles_left = await conn.fetchval(
                    "SELECT count(*) FROM pg_roles"
                    " WHERE rolname IN ('core_api', 'notifier')"
                )
                assert roles_left == 0, (
                    "роли per-service не удалены после downgrade base"
                )
                if HAS_0004:
                    probe_owner = await conn.fetchval(
                        "SELECT pg_get_userbyid(c.relowner) FROM pg_class c"
                        f" WHERE c.oid = '{PROBE_TABLE}'::regclass"
                    )
                    assert probe_owner != "notifier", (
                        "после downgrade владение probe-таблицей не вернулось "
                        f"от notifier (получено: {probe_owner}) — DROP ROLE "
                        "notifier в downgrade 0002 на таком состоянии упадёт"
                    )
        finally:
            await conn.close()

        await run_alembic(url, "upgrade", "head")
        await _verify_schema(dsn, head, expect_seeded=True)

        # Повторный upgrade на текущей версии должен быть безопасен.
        await run_alembic(url, "upgrade", "head")
        await _verify_schema(dsn, head, expect_seeded=True)


def test_migrations_offline_sql_export(run_alembic) -> None:
    """Экспорт DDL без подключения к базе (`--sql`) — им собирается SQL для
    ER-диаграммы (docs/er-diagram.md). В офлайн-режиме у execute() нет
    результата: запрос ради логирования ронял экспорт на .scalar()
    (ревью PR #179), а полный цикл выше гоняет миграции только с живой базой.
    Downgrade проверяется всем диапазоном head:base — в офлайме он требует
    явного диапазона ревизий."""
    url = make_url(OFFLINE_DATABASE_URL)
    upgrade_sql = asyncio.run(run_alembic(url, "upgrade", "head", "--sql"))
    downgrade_sql = asyncio.run(run_alembic(url, "downgrade", "head:base", "--sql"))
    assert "CREATE TABLE core.listings" in upgrade_sql, (
        "экспорт upgrade не содержит DDL схемы core"
    )
    assert "DROP TABLE core.listings" in downgrade_sql, (
        "экспорт downgrade не содержит DDL схемы core"
    )
    if HAS_0004:
        assert "GRANT CREATE ON SCHEMA notifier TO notifier" in upgrade_sql
        assert "REVOKE CREATE ON SCHEMA notifier FROM notifier" in downgrade_sql
