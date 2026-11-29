// Package testpg — общая обвязка Pg-тестов notifier: подключение к тестовой
// БД и накат всех миграций. Используется TestMain пакетов internal/notify и
// internal/store (issue #109: раньше каждый пакет тащил собственную копию
// applyMigration, а накатывался только 0001).
package testpg

import (
	"context"
	"fmt"
	"io/fs"
	"os"
	"strings"

	"github.com/jackc/pgx/v5/pgxpool"

	"notifier/migrations"
)

// Setup подключается к БД по dsn, проверяет связь и применяет все SQL-миграции
// из встроенного notifier/migrations по алфавитному порядку имён (0001→0003),
// каждую одним Exec (внутри файлов собственные BEGIN/COMMIT). Повторный
// запуск не фатален: «already exists» означает, что объект уже применён
// (0002/0003 идемпотентны — IF NOT EXISTS и DO-блоки).
//
// Только 0001 недостаточно: очередь и журнал требуют available_at/reason из
// 0002/0003 — на чистой БД прогон пакета падал с «column "available_at" does
// not exist». Параллельные пакеты go test (notify, store) накатывают
// миграции в одну БД одновременно; даже с IF NOT EXISTS конкурентный CREATE
// TABLE даёт pg_type duplicate key, который проверкой «already exists» не
// ловится, поэтому применение сериализовано advisory-локом на одном
// соединении из пула. Сам прогон пакетов тоже запускайте с -p 1: их данные
// в одной БД TRUNCATE'ом друг друга не защищены.
//
// Возвращает готовый пул; закрывает его вызывающий (TestMain) после m.Run.
// При ошибке Setup закрывает пул сам и возвращает nil и ошибку.
func Setup(ctx context.Context, dsn string) (*pgxpool.Pool, error) {
	pool, err := pgxpool.New(ctx, dsn)
	if err != nil {
		return nil, fmt.Errorf("pg tests: connect: %w", err)
	}
	if err := pool.Ping(ctx); err != nil {
		pool.Close()
		return nil, fmt.Errorf("pg tests: ping: %w", err)
	}
	if err := applyMigration(ctx, pool); err != nil {
		pool.Close()
		return nil, err
	}
	return pool, nil
}

// applyMigration применяет все встроенные SQL-миграции под advisory-локом
// (ключ "noti") — сериализация параллельных пакетов на общей БД.
func applyMigration(ctx context.Context, pool *pgxpool.Pool) error {
	conn, err := pool.Acquire(ctx)
	if err != nil {
		return fmt.Errorf("pg tests: acquire: %w", err)
	}
	defer conn.Release()

	const migrationLock = 0x6e6f7469 // произвольный ключ: "noti"
	if _, err := conn.Exec(ctx, "SELECT pg_advisory_lock($1)", migrationLock); err != nil {
		return fmt.Errorf("pg tests: advisory lock: %w", err)
	}
	defer func() {
		if _, err := conn.Exec(context.Background(), "SELECT pg_advisory_unlock($1)", migrationLock); err != nil {
			fmt.Fprintf(os.Stderr, "pg tests: advisory unlock: %v\n", err)
		}
	}()

	entries, err := fs.ReadDir(migrations.FS(), ".") // ReadDir сортирует по имени
	if err != nil {
		return fmt.Errorf("pg tests: list migrations: %w", err)
	}
	for _, e := range entries {
		sql, err := fs.ReadFile(migrations.FS(), e.Name())
		if err != nil {
			return fmt.Errorf("pg tests: read migration %s: %w", e.Name(), err)
		}
		if _, err := conn.Exec(ctx, string(sql)); err != nil &&
			!strings.Contains(err.Error(), "already exists") {
			return fmt.Errorf("pg tests: apply migration %s: %w", e.Name(), err)
		}
	}
	return nil
}
