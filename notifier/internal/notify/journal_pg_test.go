// Тесты реализации Journal на PostgreSQL. Запускаются только при заданном
// NOTIFIER_TEST_DSN: в CI (job notifier) Postgres нет — там все тесты
// скипаются, это норма, а не ошибка.
//
// Локально: docker compose up -d postgres, затем
// NOTIFIER_TEST_DSN='host=127.0.0.1 user=app password=app dbname=realestate' go test ./internal/notify/ -race
package notify

import (
	"context"
	"fmt"
	"os"
	"path/filepath"
	"sort"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"

	"notifier/internal/model"
	"notifier/internal/store"
)

var (
	testPool *pgxpool.Pool
	hasDB    bool
	testDSN  string // сохраняется для тестов, открывающих свой пул (см. dispatcher_pg_test.go)
)

func TestMain(m *testing.M) {
	dsn := os.Getenv("NOTIFIER_TEST_DSN")
	if dsn == "" {
		// БД не сконфигурирована — тесты ниже скипнутся по hasDB.
		os.Exit(m.Run())
	}

	ctx := context.Background()
	pool, err := pgxpool.New(ctx, dsn)
	if err != nil {
		fmt.Fprintf(os.Stderr, "pg tests: connect: %v\n", err)
		os.Exit(1)
	}
	if err := pool.Ping(ctx); err != nil {
		fmt.Fprintf(os.Stderr, "pg tests: ping: %v\n", err)
		pool.Close()
		os.Exit(1)
	}

	applyMigration(ctx, pool)

	testDSN = dsn
	testPool = pool
	hasDB = true
	code := m.Run()
	pool.Close()
	os.Exit(code)
}

// applyMigration применяет все SQL-миграции notifier/migrations/*.sql по
// алфавитному порядку имён (0001→0003), каждую одним Exec (внутри файлов
// собственные BEGIN/COMMIT). Повторный запуск для тестов не фатален:
// «already exists» означает, что объект уже применён.
//
// Только 0001 недостаточно: PopBatch/Mark(retry) требуют available_at из
// 0002, а колонку reason использует Record — на чистой БД прогон пакета
// падал с «column "available_at" does not exist» (issue #109). Зелёный CI
// до этого держался на случайности алфавитного порядка пакетов
// (internal/migrate шёл раньше и накатывал всё).
//
// Параллельные пакеты go test (notify, store) накатывают миграции в одну
// БД одновременно; даже с IF NOT EXISTS конкурентный CREATE TABLE даёт
// pg_type duplicate key, который проверкой «already exists» не ловится.
// Сериализуем через advisory-лок на одном соединении из пула.
func applyMigration(ctx context.Context, pool *pgxpool.Pool) {
	files, err := filepath.Glob("../../migrations/*.sql")
	if err != nil {
		fmt.Fprintf(os.Stderr, "pg tests: list migrations: %v\n", err)
		pool.Close()
		os.Exit(1)
	}
	sort.Strings(files)
	conn, err := pool.Acquire(ctx)
	if err != nil {
		fmt.Fprintf(os.Stderr, "pg tests: acquire: %v\n", err)
		pool.Close()
		os.Exit(1)
	}
	defer conn.Release()
	const migrationLock = 0x6e6f7469 // произвольный ключ: "noti"
	if _, err := conn.Exec(ctx, "SELECT pg_advisory_lock($1)", migrationLock); err != nil {
		fmt.Fprintf(os.Stderr, "pg tests: advisory lock: %v\n", err)
		pool.Close()
		os.Exit(1)
	}
	defer func() {
		if _, err := conn.Exec(context.Background(), "SELECT pg_advisory_unlock($1)", migrationLock); err != nil {
			fmt.Fprintf(os.Stderr, "pg tests: advisory unlock: %v\n", err)
		}
	}()
	for _, path := range files {
		sql, err := os.ReadFile(path)
		if err != nil {
			fmt.Fprintf(os.Stderr, "pg tests: read migration %s: %v\n", path, err)
			pool.Close()
			os.Exit(1)
		}
		if _, err := conn.Exec(ctx, string(sql)); err != nil &&
			!strings.Contains(err.Error(), "already exists") {
			fmt.Fprintf(os.Stderr, "pg tests: apply migration %s: %v\n", path, err)
			pool.Close()
			os.Exit(1)
		}
	}
}

// newTestJournal даёт PgJournal на чистой схеме: TRUNCATE notifier.users
// CASCADE каскадом чистит подписки и журнал (ФК ON DELETE CASCADE).
func newTestJournal(t *testing.T) *PgJournal {
	t.Helper()
	resetTestDB(t)
	return NewPgJournal(testPool)
}

// resetTestDB очищает схему notifier между тестами и скипает тест,
// если БД не сконфигурирована (в CI это норма).
func resetTestDB(t *testing.T) {
	t.Helper()
	if !hasDB {
		t.Skip("NOTIFIER_TEST_DSN не задан — тесты PostgreSQL пропущены (в CI это норма)")
	}
	if _, err := testPool.Exec(context.Background(), "TRUNCATE notifier.users CASCADE"); err != nil {
		t.Fatalf("truncate: %v", err)
	}
}

// mustAddUser вставляет пользователя: chat_id в notifications_log ссылается
// на notifier.users (FK), поэтому без него Record вернёт ошибку.
func mustAddUser(t *testing.T, chatID int64) {
	t.Helper()
	if _, err := testPool.Exec(context.Background(),
		"INSERT INTO notifier.users (chat_id) VALUES ($1) ON CONFLICT DO NOTHING", chatID); err != nil {
		t.Fatalf("insert user %d: %v", chatID, err)
	}
}

// logRowCount возвращает число записей журнала по паре (пользователь, объявление).
func logRowCount(t *testing.T, chatID, listingID int64) int {
	t.Helper()
	var n int
	if err := testPool.QueryRow(context.Background(),
		"SELECT count(*) FROM notifier.notifications_log WHERE chat_id = $1 AND listing_id = $2",
		chatID, listingID).Scan(&n); err != nil {
		t.Fatalf("count rows: %v", err)
	}
	return n
}

func TestPgJournalRecordTwiceSingleRow(t *testing.T) {
	j := newTestJournal(t)
	mustAddUser(t, 100)

	ctx := context.Background()
	e := testEvent(1)
	if err := j.Record(ctx, 100, e.ID, e.EventID, e, StatusSent, ModeTelegram); err != nil {
		t.Fatalf("Record: %v", err)
	}
	// Повторная запись (перепубликация события, at-least-once) обновляет
	// строку, а не добавляет новую — UNIQUE (chat_id, listing_id).
	if err := j.Record(ctx, 100, e.ID, e.EventID, e, StatusUnknown, ModeTelegram); err != nil {
		t.Fatalf("повторный Record: %v", err)
	}

	if n := logRowCount(t, 100, e.ID); n != 1 {
		t.Fatalf("строк в журнале = %d, want 1", n)
	}
	var status string
	if err := testPool.QueryRow(ctx,
		"SELECT status FROM notifier.notifications_log WHERE chat_id = $1 AND listing_id = $2",
		100, e.ID).Scan(&status); err != nil {
		t.Fatalf("select status: %v", err)
	}
	if status != StatusUnknown {
		t.Errorf("status = %q, want %q (последняя запись обновляет статус)", status, StatusUnknown)
	}
}

func TestPgJournalSent(t *testing.T) {
	j := newTestJournal(t)
	mustAddUser(t, 100)

	ctx := context.Background()
	e := testEvent(1)
	if sent, err := j.Sent(ctx, e.ID, 100); err != nil || sent {
		t.Fatalf("Sent до Record = %v, %v; want false, nil", sent, err)
	}

	if err := j.Record(ctx, 100, e.ID, e.EventID, e, StatusSent, ModeLog); err != nil {
		t.Fatalf("Record: %v", err)
	}
	if sent, err := j.Sent(ctx, e.ID, 100); err != nil || !sent {
		t.Fatalf("Sent после Record = %v, %v; want true, nil", sent, err)
	}
}

func TestPgJournalSentIgnoresDeferred(t *testing.T) {
	j := newTestJournal(t)
	mustAddUser(t, 100)

	ctx := context.Background()
	// Строка со статусом deferred (уведомление ещё в очереди, T5) доставкой
	// не считается — Sent должен вернуть false.
	_, err := testPool.Exec(ctx, `
		INSERT INTO notifier.notifications_log (chat_id, listing_id, event_id, status, mode, payload)
		VALUES ($1, $2, $3, 'deferred', $4, '{}')`,
		100, int64(1), testUUID, ModeLog)
	if err != nil {
		t.Fatalf("insert deferred: %v", err)
	}

	if sent, err := j.Sent(ctx, 1, 100); err != nil || sent {
		t.Fatalf("Sent для deferred = %v, %v; want false, nil", sent, err)
	}
}

// TestPgJournalPayloadRoundTrip — снимок события в payload сохраняется без
// потерь и читается model.ParseEvent. Форма payload — контрактная
// (contracts.md §2, snake_case), её обеспечивает Event.MarshalJSON; конкретные
// имена ключей здесь не проверяем — важен round-trip по полям события.
func TestPgJournalPayloadRoundTrip(t *testing.T) {
	j := newTestJournal(t)
	mustAddUser(t, 100)

	ctx := context.Background()
	addr := "ул. Притыцкого 10"
	want := model.Event{
		EventID:   testUUID,
		ID:        1,
		Source:    "mock",
		DealType:  model.DealRent,
		Country:   "BY",
		City:      "Minsk",
		Rooms:     1,
		Price:     380.5,
		Currency:  "USD",
		PriceUSD:  380,
		Address:   &addr,
		URL:       "https://example.com/1",
		CreatedAt: time.Date(2026, 10, 28, 10, 0, 0, 0, time.UTC),
	}
	if err := j.Record(ctx, 100, want.ID, want.EventID, want, StatusSent, ModeTelegram); err != nil {
		t.Fatalf("Record: %v", err)
	}

	var raw []byte
	if err := testPool.QueryRow(ctx,
		"SELECT payload FROM notifier.notifications_log WHERE chat_id = $1 AND listing_id = $2",
		100, want.ID).Scan(&raw); err != nil {
		t.Fatalf("select payload: %v", err)
	}
	got, err := model.ParseEvent(raw)
	if err != nil {
		t.Fatalf("ParseEvent(payload): %v", err)
	}

	// Сравнение по полям события: time — через Equal (после JSON round-trip
	// возможна другая метка таймзоны при том же моменте), Address — по
	// разыменованному указателю (nil = «любое значение» не допускаем: в want
	// адрес задан).
	if got.EventID != want.EventID || got.ID != want.ID || got.Source != want.Source ||
		got.DealType != want.DealType || got.Country != want.Country || got.City != want.City ||
		got.Rooms != want.Rooms || got.Price != want.Price || got.Currency != want.Currency ||
		got.PriceUSD != want.PriceUSD || got.URL != want.URL || !got.CreatedAt.Equal(want.CreatedAt) {
		t.Errorf("payload round-trip потерял поля:\n got  %+v\n want %+v", got, want)
	}
	if got.Address == nil || *got.Address != addr {
		t.Errorf("Address = %v, want %q", got.Address, addr)
	}
}

// TestPgDispatcherDoubleDelivery — критерий приёмки T4: двойная доставка
// того же события не даёт дубля ни в отправке, ни в журнале.
func TestPgDispatcherDoubleDelivery(t *testing.T) {
	j := newTestJournal(t)
	mustAddUser(t, 100)

	sender := &recordingSender{}
	subs := store.NewMemory()
	subs.Add(context.Background(), model.Subscription{ChatID: 100})
	d := NewDispatcher(subs, j, NewMemoryLimiter(10, time.Hour), NewMemoryQueue(), ModeLog, sender.send)

	e := testEvent(1)
	d.Handle(context.Background(), e)
	d.Handle(context.Background(), e) // повторная доставка (XAdd того же события)

	if got := sender.sent(); len(got) != 1 {
		t.Fatalf("sent = %v, want 1", got)
	}
	if n := logRowCount(t, 100, e.ID); n != 1 {
		t.Fatalf("строк в журнале = %d, want 1", n)
	}
}
