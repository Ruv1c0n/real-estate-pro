package notify

import (
	"context"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/prometheus/client_golang/prometheus/testutil"

	"notifier/internal/metrics"
	"notifier/internal/model"
	"notifier/internal/store"
	"notifier/internal/telegram"
)

const testUUID = "550e8400-e29b-41d4-a716-446655440000"

func testEvent(id int64) model.Event {
	return model.Event{
		EventID:   fmt.Sprintf("550e8400-e29b-41d4-a716-44665544%04x", id),
		ID:        id,
		Source:    "mock",
		DealType:  model.DealRent,
		Country:   "BY",
		City:      "Minsk",
		Rooms:     1,
		Price:     380,
		Currency:  "USD",
		PriceUSD:  380,
		URL:       fmt.Sprintf("https://example.com/%d", id),
		CreatedAt: time.Date(2026, 10, 28, 10, 0, 0, 0, time.UTC),
	}
}

// recordingSender — отправитель, который записывает вызовы (потокобезопасно).
type recordingSender struct {
	mu    sync.Mutex
	calls []string // "chatID:listingID"
	err   error
}

func (s *recordingSender) send(_ context.Context, chatID int64, e model.Event) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	s.calls = append(s.calls, fmt.Sprintf("%d:%d", chatID, e.ID))
	return s.err
}

func (s *recordingSender) sent() []string {
	s.mu.Lock()
	defer s.mu.Unlock()
	return append([]string(nil), s.calls...)
}

func newTestDispatcher(limit int) (*Dispatcher, *recordingSender, *store.Memory, *MemoryLimiter, *MemoryQueue) {
	sender := &recordingSender{}
	subs := store.NewMemory()
	journal := NewMemoryJournal()
	limiter := NewMemoryLimiter(limit, time.Hour)
	queue := NewMemoryQueue()
	return NewDispatcher(subs, journal, limiter, queue, ModeLog, sender.send), sender, subs, limiter, queue
}

func TestHandleSendsOncePerChat(t *testing.T) {
	d, sender, subs, _, _ := newTestDispatcher(1000)
	subs.Add(context.Background(), model.Subscription{ChatID: 10, City: "Minsk"})
	subs.Add(context.Background(), model.Subscription{ChatID: 10, Rooms: model.IntPtr(1)}) // тот же чат
	subs.Add(context.Background(), model.Subscription{ChatID: 20, City: "Brest"})          // не совпал

	d.Handle(context.Background(), testEvent(1))

	got := sender.sent()
	if len(got) != 1 || got[0] != "10:1" {
		t.Fatalf("sent = %v, want single delivery [10:1]", got)
	}
}

func TestHandleRedeliveryDeduplicated(t *testing.T) {
	d, sender, subs, _, _ := newTestDispatcher(1000)
	subs.Add(context.Background(), model.Subscription{ChatID: 10})

	e := testEvent(1)
	d.Handle(context.Background(), e)
	d.Handle(context.Background(), e) // повторная доставка того же события

	if got := sender.sent(); len(got) != 1 {
		t.Fatalf("sent = %v, want 1 (повторная доставка не дублируется)", got)
	}
}

func TestHandleDeferWhenLimitReached(t *testing.T) {
	base := time.Date(2026, 10, 28, 12, 0, 0, 0, time.UTC)
	d, sender, subs, limiter, _ := newTestDispatcher(2)
	limiter.nowFunc = func() time.Time { return base }
	subs.Add(context.Background(), model.Subscription{ChatID: 10})

	d.Handle(context.Background(), testEvent(1))
	d.Handle(context.Background(), testEvent(2))
	d.Handle(context.Background(), testEvent(3)) // сверх лимита — в очередь отложенных

	if got := sender.sent(); len(got) != 2 {
		t.Fatalf("sent = %v, want 2 немедленных", got)
	}

	// Окно освобождается — флешер доставляет отложенное.
	limiter.nowFunc = func() time.Time { return base.Add(61 * time.Minute) }
	d.Flush(context.Background())

	if got := sender.sent(); len(got) != 3 || got[2] != "10:3" {
		t.Fatalf("sent = %v, want отложенное 10:3 после освобождения окна", got)
	}
}

func TestHandleRepublishedDeferredDeliveredOnce(t *testing.T) {
	// Отложенное по лимиту событие публикуется повторно до доставки
	// (ТЗ 4.3, at-least-once): журнал дубль не отсечёт (доставка ещё не
	// была), поэтому дедуп должен давать сама очередь — иначе Flush
	// доставит объявление дважды (ФТ-3.5, паритет с db-режимом).
	base := time.Date(2026, 10, 28, 12, 0, 0, 0, time.UTC)
	d, sender, subs, limiter, _ := newTestDispatcher(2)
	limiter.nowFunc = func() time.Time { return base }
	subs.Add(context.Background(), model.Subscription{ChatID: 10})

	d.Handle(context.Background(), testEvent(1))
	d.Handle(context.Background(), testEvent(2))
	deferred := testEvent(3)
	d.Handle(context.Background(), deferred) // сверх лимита — в очередь
	d.Handle(context.Background(), deferred) // повторная публикация до доставки

	if got := sender.sent(); len(got) != 2 {
		t.Fatalf("sent = %v, want 2 немедленных", got)
	}

	// Окно освобождается — освобождённых слотов хватает на обе копии,
	// так что без дедупа дубль уехал бы в этой же доставке.
	limiter.nowFunc = func() time.Time { return base.Add(61 * time.Minute) }
	d.Flush(context.Background())

	got := sender.sent()
	if len(got) != 3 || got[2] != "10:3" {
		t.Fatalf("sent = %v, want 3 доставки: повторная публикация отложенного не дублирует", got)
	}
}

func TestHandleDifferentChatsHaveOwnLimits(t *testing.T) {
	d, sender, subs, _, _ := newTestDispatcher(1)
	subs.Add(context.Background(), model.Subscription{ChatID: 10})
	subs.Add(context.Background(), model.Subscription{ChatID: 20})

	d.Handle(context.Background(), testEvent(1))
	d.Handle(context.Background(), testEvent(2))

	if got := sender.sent(); len(got) != 2 {
		t.Fatalf("sent = %v, want по одному уведомлению каждому чату", got)
	}
}

func TestMemoryLimiterSlidingWindow(t *testing.T) {
	base := time.Date(2026, 10, 28, 12, 0, 0, 0, time.UTC)
	l := NewMemoryLimiter(2, time.Hour)
	l.nowFunc = func() time.Time { return base }
	ctx := context.Background()

	if ok, err := l.Allow(ctx, 1, ModeLog); err != nil || !ok {
		t.Fatalf("первое уведомление: %v, %v; want true", ok, err)
	}
	if ok, _ := l.Allow(ctx, 1, ModeLog); !ok {
		t.Fatal("второе уведомление должно пройти")
	}
	if ok, _ := l.Allow(ctx, 1, ModeLog); ok {
		t.Fatal("третье за час не должно пройти")
	}

	// Режимы доставки считаются раздельно (contracts.md §2).
	if ok, _ := l.Allow(ctx, 1, ModeTelegram); !ok {
		t.Fatal("окно telegram не должно затрагиваться окном log")
	}

	l.nowFunc = func() time.Time { return base.Add(61 * time.Minute) }
	if ok, _ := l.Allow(ctx, 1, ModeLog); !ok {
		t.Fatal("после истечения окна слот должен освободиться")
	}
}

func TestMemoryJournalTTL(t *testing.T) {
	base := time.Date(2026, 10, 28, 12, 0, 0, 0, time.UTC)
	j := NewMemoryJournal()
	j.nowFunc = func() time.Time { return base }

	if err := j.Record(context.Background(), 10, 1, testUUID, testEvent(1), StatusSent, ModeLog, ""); err != nil {
		t.Fatalf("Record: %v", err)
	}
	if sent, err := j.Sent(context.Background(), 1, 10); err != nil || !sent {
		t.Fatalf("Sent = %v, %v; want true, nil (запись видна сразу)", sent, err)
	}
	if sent, _ := j.Sent(context.Background(), 2, 10); sent {
		t.Fatal("другое объявление не должно считаться отправленным")
	}

	// In-memory журнал чистится по TTL, чтобы не рос бесконечно; постоянный
	// дедуп даёт только таблица notifications_log (UNIQUE без TTL).
	j.nowFunc = func() time.Time { return base.Add(25 * time.Hour) }
	if sent, _ := j.Sent(context.Background(), 1, 10); sent {
		t.Fatal("после TTL запись удаляется")
	}
}

func TestMemoryQueuePostponeDeduplicates(t *testing.T) {
	// Повторное Postpone той же пары (чат, объявление) не создаёт дубль —
	// паритет с UNIQUE (chat_id, listing_id) db-режима (PgQueue, ON CONFLICT).
	q := NewMemoryQueue()
	ctx := context.Background()
	e := testEvent(1)

	if err := q.Postpone(ctx, 10, e, ModeLog); err != nil {
		t.Fatalf("Postpone: %v", err)
	}
	if err := q.Postpone(ctx, 10, e, ModeLog); err != nil {
		t.Fatalf("повторное Postpone: %v", err)
	}
	// Тот же листинг другому чату и другой листинг тому же чату — не дубли.
	if err := q.Postpone(ctx, 20, e, ModeLog); err != nil {
		t.Fatalf("Postpone другому чату: %v", err)
	}
	if err := q.Postpone(ctx, 10, testEvent(2), ModeLog); err != nil {
		t.Fatalf("Postpone другого листинга: %v", err)
	}

	jobs, err := q.PopBatch(ctx, 10)
	if err != nil {
		t.Fatalf("PopBatch: %v", err)
	}
	if len(jobs) != 3 {
		t.Fatalf("заданий в очереди = %d, want 3 (дубль 10:1 не добавлен)", len(jobs))
	}
}

// mockJournal — Journal для проверки поведения Dispatcher при отказе БД.
type mockJournal struct {
	mu        sync.Mutex
	sentErr   error // ошибка, которую возвращает Sent
	recordErr error // ошибка, которую возвращает Record
	records   map[string]int
}

func newMockJournal() *mockJournal {
	return &mockJournal{records: make(map[string]int)}
}

func (m *mockJournal) Sent(_ context.Context, listingID, chatID int64) (bool, error) {
	m.mu.Lock()
	defer m.mu.Unlock()
	return m.records[fmt.Sprintf("%d:%d", chatID, listingID)] > 0, m.sentErr
}

func (m *mockJournal) Record(_ context.Context, chatID, listingID int64, _ string, _ model.Event, status, mode, reason string) error {
	m.mu.Lock()
	defer m.mu.Unlock()
	if m.recordErr != nil {
		return m.recordErr
	}
	m.records[fmt.Sprintf("%d:%d", chatID, listingID)]++
	m.records[status+"/"+mode]++
	if reason != "" {
		m.records["reason"]++
	}
	return nil
}

// mockLimiter — Limiter с управляемым ответом и ошибкой.
type mockLimiter struct {
	allowed bool
	err     error
}

func (m *mockLimiter) Allow(context.Context, int64, string) (bool, error) {
	return m.allowed, m.err
}

// mockQueue — DeferredQueue, записывающий вызовы.
type mockQueue struct {
	postponed   []DeferredJob
	marks       []string // "chatID:listingID=status"
	postponeErr error
	popErr      error
	markErr     error
	popResult   []DeferredJob
}

func (m *mockQueue) Postpone(_ context.Context, chatID int64, e model.Event, _ string) error {
	if m.postponeErr != nil {
		return m.postponeErr
	}
	m.postponed = append(m.postponed, DeferredJob{ChatID: chatID, Event: e})
	return nil
}

func (m *mockQueue) PopBatch(context.Context, int) ([]DeferredJob, error) {
	if m.popErr != nil {
		return nil, m.popErr
	}
	return m.popResult, nil
}

func (m *mockQueue) Mark(_ context.Context, job DeferredJob, _, status, _ string) error {
	if m.markErr != nil {
		return m.markErr
	}
	m.marks = append(m.marks, fmt.Sprintf("%d:%d=%s", job.ChatID, job.Event.ID, status))
	return nil
}

func TestHandlePostponesWhenLimitReached(t *testing.T) {
	sender := &recordingSender{}
	subs := store.NewMemory()
	subs.Add(context.Background(), model.Subscription{ChatID: 10})
	queue := &mockQueue{}
	d := NewDispatcher(subs, newMockJournal(), &mockLimiter{allowed: false}, queue, ModeLog, sender.send)

	d.Handle(context.Background(), testEvent(1))

	if got := sender.sent(); len(got) != 0 {
		t.Fatalf("sent = %v, want 0 (лимит исчерпан)", got)
	}
	if len(queue.postponed) != 1 || queue.postponed[0].ChatID != 10 || queue.postponed[0].Event.ID != 1 {
		t.Fatalf("postponed = %+v, want одно задание 10:1", queue.postponed)
	}
}

func TestHandleLimiterErrorReturnsEventError(t *testing.T) {
	// Ошибка лимитера — окно не подтверждено: трактовать как «слот занят»
	// нельзя, потому что Postpone пишет в ту же БД и, скорее всего, тоже
	// упадёт, потеряв задание. Ошибка уходит консьюмеру: событие остаётся
	// в pending и будет повторено (issue #53, ТЗ 4.3).
	sender := &recordingSender{}
	subs := store.NewMemory()
	subs.Add(context.Background(), model.Subscription{ChatID: 10})
	queue := &mockQueue{}
	d := NewDispatcher(subs, newMockJournal(), &mockLimiter{err: errors.New("db down")}, queue, ModeLog, sender.send)

	err := d.Handle(context.Background(), testEvent(1))
	if err == nil {
		t.Fatal("ошибка лимитера должна становиться ошибкой события (без XACK)")
	}
	if got := sender.sent(); len(got) != 0 {
		t.Fatalf("sent = %v, want 0", got)
	}
	if len(queue.postponed) != 0 {
		t.Fatalf("postponed = %+v, want пусто (Postpone в упавшую БД не вызывается)", queue.postponed)
	}
}

func TestHandlePostponeErrorReturnsEventError(t *testing.T) {
	// Ошибка Postpone — задание не записано: ни журнала, ни очереди,
	// уведомление было бы потеряно после XACK. Ошибка уходит консьюмеру:
	// событие остаётся в pending (issue #53, ТЗ 4.3).
	sender := &recordingSender{}
	subs := store.NewMemory()
	subs.Add(context.Background(), model.Subscription{ChatID: 10})
	queue := &mockQueue{postponeErr: errors.New("db down")}
	d := NewDispatcher(subs, newMockJournal(), &mockLimiter{allowed: false}, queue, ModeLog, sender.send)

	err := d.Handle(context.Background(), testEvent(1))
	if err == nil {
		t.Fatal("ошибка Postpone должна становиться ошибкой события (без XACK)")
	}
	if got := sender.sent(); len(got) != 0 {
		t.Fatalf("sent = %v, want 0", got)
	}
}

func TestFlushDeliversAndMarksSent(t *testing.T) {
	e := testEvent(1)
	queue := &mockQueue{popResult: []DeferredJob{{ChatID: 10, Event: e}}}
	journal := newMockJournal()
	sender := &recordingSender{}
	subs := store.NewMemory()
	// ТЗ 4.2: flushJob проверяет существование пользователя — чат 10 должен
	// существовать (в живом режиме задание в очередь попадает только после
	// прошедшей проверки в deliverRecipient).
	subs.EnsureUser(context.Background(), 10)
	d := NewDispatcher(subs, journal, &mockLimiter{allowed: true}, queue, ModeTelegram, sender.send)

	d.Flush(context.Background())

	if got := sender.sent(); len(got) != 1 || got[0] != "10:1" {
		t.Fatalf("sent = %v, want 10:1", got)
	}
	if len(queue.marks) != 1 || queue.marks[0] != "10:1=sent" {
		t.Fatalf("marks = %v, want [10:1=sent]", queue.marks)
	}
	if n := journal.records["sent/telegram"]; n != 1 {
		t.Fatalf("записей журнала sent/telegram = %d, want 1", n)
	}
	// Телеметрия доставки (п.7c ревью #125): успешный flush создаёт серию
	// outcome=sent в гистограмме DeliveryDuration. Проверяем по экспозиции
	// /metrics: Observer от WithLabelValues — не Collector, testutil-счётчик
	// на него не вешается.
	rec := httptest.NewRecorder()
	metrics.Handler().ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/metrics", nil))
	if !strings.Contains(rec.Body.String(), `notifier_delivery_duration_seconds_bucket{outcome="sent"`) {
		t.Fatalf("серия outcome=sent в DeliveryDuration не собрана в /metrics: %s", rec.Body.String())
	}
}

func TestFlushRetriesWhenLimitReached(t *testing.T) {
	e := testEvent(1)
	queue := &mockQueue{popResult: []DeferredJob{{ChatID: 10, Event: e}}}
	sender := &recordingSender{}
	subs := store.NewMemory()
	subs.EnsureUser(context.Background(), 10) // ТЗ 4.2: пользователь должен существовать
	d := NewDispatcher(subs, newMockJournal(), &mockLimiter{allowed: false}, queue, ModeLog, sender.send)

	d.Flush(context.Background())

	if got := sender.sent(); len(got) != 0 {
		t.Fatalf("sent = %v, want 0 (окно всё ещё полно)", got)
	}
	if len(queue.marks) != 1 || queue.marks[0] != "10:1=retry" {
		t.Fatalf("marks = %v, want [10:1=retry]", queue.marks)
	}
}

func TestFlushPopErrorNoPanic(t *testing.T) {
	// Очередь недоступна: логируем и выходим, доставки и пометок нет.
	queue := &mockQueue{popErr: errors.New("db down")}
	sender := &recordingSender{}
	subs := store.NewMemory()
	d := NewDispatcher(subs, newMockJournal(), &mockLimiter{allowed: true}, queue, ModeLog, sender.send)

	d.Flush(context.Background())

	if got := sender.sent(); len(got) != 0 {
		t.Fatalf("sent = %v, want 0", got)
	}
	if len(queue.marks) != 0 {
		t.Fatalf("marks = %v, want пусто", queue.marks)
	}
}

func TestHandleSentErrorAbortsDelivery(t *testing.T) {
	// Журнал дедупа недоступен (Sent падает): доставку не начинаем —
	// без проверки Sent она могла бы задвоиться (ФТ-3.5), а пропуск
	// получателя потерял бы уведомление после XACK. Ошибка уходит
	// консьюмеру: событие остаётся в pending (issue #53, ТЗ 4.3).
	sender := &recordingSender{}
	subs := store.NewMemory()
	journal := newMockJournal()
	journal.sentErr = errors.New("db down")
	d := NewDispatcher(subs, journal, &mockLimiter{allowed: true}, NewMemoryQueue(), ModeLog, sender.send)
	subs.Add(context.Background(), model.Subscription{ChatID: 10})

	err := d.Handle(context.Background(), testEvent(1))
	if err == nil {
		t.Fatal("ошибка journal.Sent должна становиться ошибкой события (без XACK)")
	}
	if got := sender.sent(); len(got) != 0 {
		t.Fatalf("sent = %v, want 0 (доставка без дедупа не начинается)", got)
	}
}

func TestHandleRecordErrorDoesNotFailEvent(t *testing.T) {
	// Record падает (БД недоступна) после успешной отправки: Dispatcher
	// логирует и НЕ возвращает ошибку события — возврат ошибки заставил бы
	// консьюмер повторить событие, а Sent-проверка не отсекла бы повторную
	// отправку (записи в журнале нет): автоповтор unknown запрещён
	// (ФТ-3.5, ТЗ 4.3, contracts.md §2). Решение issue #53.
	sender := &recordingSender{}
	subs := store.NewMemory()
	journal := newMockJournal()
	journal.recordErr = errors.New("db down")
	d := NewDispatcher(subs, journal, &mockLimiter{allowed: true}, NewMemoryQueue(), ModeLog, sender.send)
	subs.Add(context.Background(), model.Subscription{ChatID: 10})

	if err := d.Handle(context.Background(), testEvent(1)); err != nil {
		t.Fatalf("ошибка Record после отправки не должна становиться ошибкой события: %v", err)
	}
	d.Flush(context.Background())

	if got := sender.sent(); len(got) != 1 {
		t.Fatalf("sent = %v, want 1 (ошибка Record не должна ломать доставку)", got)
	}
}

func TestHandleRecordsStatusAndMode(t *testing.T) {
	// Успешная отправка записывается со статусом sent, ошибка — unknown;
	// режим доставки берётся из Dispatcher.
	sender := &recordingSender{}
	subs := store.NewMemory()
	journal := newMockJournal()
	d := NewDispatcher(subs, journal, &mockLimiter{allowed: true}, NewMemoryQueue(), ModeTelegram, sender.send)
	subs.Add(context.Background(), model.Subscription{ChatID: 10})

	d.Handle(context.Background(), testEvent(1))

	if n := journal.records["sent/telegram"]; n != 1 {
		t.Fatalf("записей sent/telegram = %d, want 1", n)
	}

	sender.mu.Lock()
	sender.err = errors.New("telegram unavailable")
	sender.mu.Unlock()
	d.Handle(context.Background(), testEvent(2))

	if n := journal.records["unknown/telegram"]; n != 1 {
		t.Fatalf("записей unknown/telegram = %d, want 1", n)
	}
}

// failingStore — Store, у которого All возвращает ошибку: хранилище подписок
// недоступно в момент обработки события.
type failingStore struct {
	store.Store
	err error
}

func (f *failingStore) All(context.Context) ([]model.Subscription, error) {
	return nil, f.err
}

// userGateStore — Store поверх Memory с управляемым UserExists: имитирует
// результат проверки существования пользователя (ТЗ 4.2) независимо от
// подписок. Так тесты закрывают гонку «/stop между subs.All и отправкой»:
// подписка ещё видна в All, а записи пользователя уже нет.
type userGateStore struct {
	store.Store
	exists bool
	err    error
}

func (g *userGateStore) UserExists(context.Context, int64) (bool, error) {
	return g.exists, g.err
}

// TestHandleSkipsDeliveryForDeletedUser — ТЗ 4.2: пользователь удалён
// (/stop) уже после subs.All (окно гонки) — отправки нет, задание в очередь
// отложенных не возвращается (в db-режиме каскад /stop уже снял бы его),
// ошибки события нет — доставка получателю просто не нужна.
func TestHandleSkipsDeliveryForDeletedUser(t *testing.T) {
	mem := store.NewMemory()
	mem.Add(context.Background(), model.Subscription{ChatID: 10})
	sender := &recordingSender{}
	queue := &mockQueue{}
	d := NewDispatcher(&userGateStore{Store: mem, exists: false}, newMockJournal(),
		&mockLimiter{allowed: true}, queue, ModeLog, sender.send)

	if err := d.Handle(context.Background(), testEvent(1)); err != nil {
		t.Fatalf("Handle: %v", err)
	}
	if got := sender.sent(); len(got) != 0 {
		t.Fatalf("sent = %v, want 0 (пользователь удалён — отправки нет)", got)
	}
	if len(queue.postponed) != 0 {
		t.Fatalf("postponed = %+v, want пусто (задание удалённому пользователю не нужно)", queue.postponed)
	}
}

// TestHandleUserCheckErrorReturnsEventError — ошибка проверки существования
// пользователя (БД недоступна) — временный инфраструктурный сбой: доставка
// без неё запрещена (ТЗ 4.2), ошибка уходит консьюмеру, событие остаётся
// в pending и повторится (issue #53, ТЗ 4.3).
func TestHandleUserCheckErrorReturnsEventError(t *testing.T) {
	mem := store.NewMemory()
	mem.Add(context.Background(), model.Subscription{ChatID: 10})
	sender := &recordingSender{}
	queue := &mockQueue{}
	d := NewDispatcher(&userGateStore{Store: mem, err: errors.New("db down")}, newMockJournal(),
		&mockLimiter{allowed: true}, queue, ModeLog, sender.send)

	if err := d.Handle(context.Background(), testEvent(1)); err == nil {
		t.Fatal("ошибка UserExists должна становиться ошибкой события (без XACK)")
	}
	if got := sender.sent(); len(got) != 0 {
		t.Fatalf("sent = %v, want 0 (отправка без проверки не начинается)", got)
	}
	if len(queue.postponed) != 0 {
		t.Fatalf("postponed = %+v, want пусто", queue.postponed)
	}
}

// TestFlushDropsJobForDeletedUser — ТЗ 4.2: пользователь удалён, пока задание
// лежало в очереди отложенных — флешер не отправляет и снимает задание
// с очереди пометкой drop (в Pg это DELETE deferred-строки, паритет с каскадом
// /stop), не возвращая его в очередь.
func TestFlushDropsJobForDeletedUser(t *testing.T) {
	e := testEvent(1)
	queue := &mockQueue{popResult: []DeferredJob{{ChatID: 10, Event: e}}}
	sender := &recordingSender{}
	d := NewDispatcher(&userGateStore{Store: store.NewMemory(), exists: false}, newMockJournal(),
		&mockLimiter{allowed: true}, queue, ModeLog, sender.send)

	d.Flush(context.Background())

	if got := sender.sent(); len(got) != 0 {
		t.Fatalf("sent = %v, want 0 (пользователь удалён)", got)
	}
	if len(queue.marks) != 1 || queue.marks[0] != "10:1=drop" {
		t.Fatalf("marks = %v, want [10:1=drop]", queue.marks)
	}
}

// TestFlushUserCheckErrorRetriesJob — ошибка проверки существования при
// флеше: задание остаётся в очереди (retry), повтор следующим проходом
// флешера (ТЗ 3.6: отложенные не отбрасываются).
func TestFlushUserCheckErrorRetriesJob(t *testing.T) {
	e := testEvent(1)
	queue := &mockQueue{popResult: []DeferredJob{{ChatID: 10, Event: e}}}
	sender := &recordingSender{}
	d := NewDispatcher(&userGateStore{Store: store.NewMemory(), err: errors.New("db down")},
		newMockJournal(), &mockLimiter{allowed: true}, queue, ModeLog, sender.send)

	d.Flush(context.Background())

	if got := sender.sent(); len(got) != 0 {
		t.Fatalf("sent = %v, want 0", got)
	}
	if len(queue.marks) != 1 || queue.marks[0] != "10:1=retry" {
		t.Fatalf("marks = %v, want [10:1=retry]", queue.marks)
	}
}

// TestMemoryQueueMarkDropRemovesJob — Mark(drop) убирает задание из memory-
// очереди и снимает пометку «в полёте»: паритет с DELETE deferred-строки
// в PgQueue (ТЗ 4.2).
func TestMemoryQueueMarkDropRemovesJob(t *testing.T) {
	q := NewMemoryQueue()
	ctx := context.Background()
	e := testEvent(1)
	if err := q.Postpone(ctx, 10, e, ModeLog); err != nil {
		t.Fatalf("Postpone: %v", err)
	}
	jobs, err := q.PopBatch(ctx, 5)
	if err != nil || len(jobs) != 1 {
		t.Fatalf("PopBatch: %v, %d заданий", err, len(jobs))
	}
	if err := q.Mark(ctx, jobs[0], ModeLog, StatusDropped, ""); err != nil {
		t.Fatalf("Mark(drop): %v", err)
	}
	if n := queueLen(q); n != 0 {
		t.Fatalf("заданий в очереди после drop = %d, want 0", n)
	}
	// Задание снято, а не «в полёте»: дедуп Postpone видит пару свободной.
	if err := q.Postpone(ctx, 10, e, ModeLog); err != nil {
		t.Fatalf("Postpone после drop: %v", err)
	}
	if n := queueLen(q); n != 1 {
		t.Fatalf("заданий в очереди после повторного Postpone = %d, want 1", n)
	}
}

func TestHandleStoreErrorNoDelivery(t *testing.T) {
	// Хранилище подписок недоступно: ошибку All нельзя трактовать как
	// «получателей нет» — доставка не выполняется вовсе (sender не вызван,
	// в очередь отложенных ничего не попадает). Ошибка возвращается
	// консьюмеру: событие остаётся в pending до XAUTOCLAIM (issue #53).
	mem := store.NewMemory()
	mem.Add(context.Background(), model.Subscription{ChatID: 10})
	sender := &recordingSender{}
	queue := &mockQueue{}
	d := NewDispatcher(&failingStore{Store: mem, err: errors.New("db down")},
		newMockJournal(), &mockLimiter{allowed: true}, queue, ModeLog, sender.send)

	err := d.Handle(context.Background(), testEvent(1))
	if err == nil {
		t.Fatal("ошибка subs.All должна становиться ошибкой события (без XACK)")
	}
	if got := sender.sent(); len(got) != 0 {
		t.Fatalf("sent = %v, want 0 (ошибка хранилища отменяет доставку)", got)
	}
	if len(queue.postponed) != 0 {
		t.Fatalf("postponed = %+v, want пусто", queue.postponed)
	}
}

// slowSender — отправитель, который «работает» дольше пер-получательского
// бюджета и уважает контекст (как реальный HTTP-вызов Telegram).
type slowSender struct {
	delay time.Duration

	mu    sync.Mutex
	calls []string
}

func (s *slowSender) send(ctx context.Context, chatID int64, e model.Event) error {
	s.mu.Lock()
	s.calls = append(s.calls, fmt.Sprintf("%d:%d", chatID, e.ID))
	s.mu.Unlock()
	select {
	case <-time.After(s.delay):
		return nil
	case <-ctx.Done():
		return ctx.Err()
	}
}

func (s *slowSender) sent() []string {
	s.mu.Lock()
	defer s.mu.Unlock()
	return append([]string(nil), s.calls...)
}

func TestHandlePerRecipientBudgetKeepsAllRecipients(t *testing.T) {
	// 20 получателей, каждая отправка дольше пер-получательского бюджета:
	// бюджет одного получателя не должен ограничивать остальных. Все 20
	// обрабатываются и фиксируются в журнале — никто не теряется по бюджету.
	// Раньше общий бюджет события (5 с) кончался на середине списка: у хвоста
	// отменялись Allow/Postpone, и после XACK уведомления терялись молча.
	subs := store.NewMemory()
	for i := int64(1); i <= 20; i++ {
		subs.Add(context.Background(), model.Subscription{ChatID: i})
	}
	journal := newMockJournal()
	slow := &slowSender{delay: 100 * time.Millisecond}
	d := NewDispatcher(subs, journal, NewMemoryLimiter(1000, time.Hour), NewMemoryQueue(), ModeLog, slow.send)
	d.perRecipient = 50 * time.Millisecond

	start := time.Now()
	d.Handle(context.Background(), testEvent(1))
	elapsed := time.Since(start)

	// Каждый получатель обработан в своём бюджете: отправка срезана дедлайном
	// (50 мс < 100 мс) и зафиксирована как unknown — ни один не пропущен.
	if n := journal.records["unknown/log"]; n != 20 {
		t.Fatalf("unknown/log = %d, want 20 (каждый получатель получил свой бюджет)", n)
	}
	if n := journal.records["sent/log"]; n != 0 {
		t.Fatalf("sent/log = %d, want 0", n)
	}
	if elapsed > 3*time.Second {
		t.Fatalf("Handle занял %s, want ~20 × 50 мс (дедлайн срезает каждый вызов)", elapsed)
	}
}

// hangingSender — отправитель, зависающий на одном чате до отмены контекста:
// имитация зависшего HTTP-вызова, который сам не завершается.
type hangingSender struct {
	hangChat int64

	mu    sync.Mutex
	calls []string
}

func (s *hangingSender) send(ctx context.Context, chatID int64, e model.Event) error {
	s.mu.Lock()
	s.calls = append(s.calls, fmt.Sprintf("%d:%d", chatID, e.ID))
	s.mu.Unlock()
	if chatID == s.hangChat {
		select {
		case <-ctx.Done():
			return ctx.Err()
		case <-time.After(5 * time.Second): // страховка: без пер-получательского бюджета тест упадёт по времени
			return errors.New("sender: hang budget exceeded")
		}
	}
	return nil
}

func (s *hangingSender) sent() []string {
	s.mu.Lock()
	defer s.mu.Unlock()
	return append([]string(nil), s.calls...)
}

// blockingSender — отправитель, «зависающий» в отправке, чтобы смоделировать
// конкурентную доставку того же задания другим путём.
type blockingSender struct {
	once    sync.Once
	entered chan struct{}
	release chan struct{}
	mu      sync.Mutex
	calls   []string
}

func newBlockingSender() *blockingSender {
	return &blockingSender{entered: make(chan struct{}), release: make(chan struct{})}
}

func (s *blockingSender) send(_ context.Context, chatID int64, e model.Event) error {
	s.mu.Lock()
	s.calls = append(s.calls, fmt.Sprintf("%d:%d", chatID, e.ID))
	s.mu.Unlock()
	s.once.Do(func() { close(s.entered) })
	<-s.release
	return nil
}

func (s *blockingSender) sent() []string {
	s.mu.Lock()
	defer s.mu.Unlock()
	return append([]string(nil), s.calls...)
}

func TestHandleRecipientTimeoutDoesNotAffectOthers(t *testing.T) {
	// Зависший отправитель первого чата срезается его пер-получательским
	// бюджетом (unknown), второй чат получает свой полный бюджет и
	// доставляется — таймаут одного получателя не валит остальных.
	subs := store.NewMemory()
	subs.Add(context.Background(), model.Subscription{ChatID: 10})
	subs.Add(context.Background(), model.Subscription{ChatID: 20})
	journal := newMockJournal()
	hanging := &hangingSender{hangChat: 10}
	d := NewDispatcher(subs, journal, NewMemoryLimiter(1000, time.Hour), NewMemoryQueue(), ModeLog, hanging.send)
	d.perRecipient = 50 * time.Millisecond

	start := time.Now()
	d.Handle(context.Background(), testEvent(1))
	elapsed := time.Since(start)

	if n := journal.records["unknown/log"]; n != 1 {
		t.Fatalf("unknown/log = %d, want 1 (зависший чат срезан бюджетом)", n)
	}
	if n := journal.records["sent/log"]; n != 1 {
		t.Fatalf("sent/log = %d, want 1 (второй чат доставлен после таймаута первого)", n)
	}
	if elapsed > 2*time.Second {
		t.Fatalf("Handle занял %s, want <2с (пер-получательский дедлайн срезает зависшего)", elapsed)
	}
}

func TestHandleRateLimitedReturnsToQueue(t *testing.T) {
	// 429 — явный отказ Telegram (ТЗ 4.3), а не неопределённый исход:
	// терминального unknown в журнале быть не должно, уведомление
	// возвращается в очередь отложенных и будет повторено флешером.
	sender := &recordingSender{}
	sender.mu.Lock()
	sender.err = fmt.Errorf("telegram sendMessage: %w", &telegram.RateLimitError{RetryAfter: 3 * time.Second})
	sender.mu.Unlock()
	subs := store.NewMemory()
	subs.Add(context.Background(), model.Subscription{ChatID: 10})
	journal := newMockJournal()
	queue := &mockQueue{}
	d := NewDispatcher(subs, journal, &mockLimiter{allowed: true}, queue, ModeLog, sender.send)

	d.Handle(context.Background(), testEvent(1))

	if got := sender.sent(); len(got) != 1 {
		t.Fatalf("send вызовов = %v, want 1", got)
	}
	if n := journal.records["unknown/log"]; n != 0 {
		t.Fatalf("unknown/log = %d, want 0 (429 — не терминальный исход)", n)
	}
	if n := journal.records["sent/log"]; n != 0 {
		t.Fatalf("sent/log = %d, want 0", n)
	}
	if len(queue.postponed) != 1 || queue.postponed[0].ChatID != 10 || queue.postponed[0].Event.ID != 1 {
		t.Fatalf("postponed = %+v, want задание 10:1 в очереди отложенных", queue.postponed)
	}
	// Телеметрия 429 (п.7b ревью #125): счётчик Retry-After растёт на отказе.
	if got := testutil.ToFloat64(metrics.TelegramRetryAfter); got < 1 {
		t.Fatalf("TelegramRetryAfter = %v, want > 0 (429 зафиксирован в телеметрии)", got)
	}
}

func TestHandleRateLimitedSentinelWithoutWrapper(t *testing.T) {
	// Сырая дозорная telegram.ErrRateLimited без обёртки с паузой
	// распознаётся так же: задание откладывается, unknown не пишется.
	sender := &recordingSender{}
	sender.mu.Lock()
	sender.err = telegram.ErrRateLimited
	sender.mu.Unlock()
	subs := store.NewMemory()
	subs.Add(context.Background(), model.Subscription{ChatID: 10})
	journal := newMockJournal()
	queue := &mockQueue{}
	d := NewDispatcher(subs, journal, &mockLimiter{allowed: true}, queue, ModeLog, sender.send)

	d.Handle(context.Background(), testEvent(1))

	if n := journal.records["unknown/log"]; n != 0 {
		t.Fatalf("unknown/log = %d, want 0", n)
	}
	if len(queue.postponed) != 1 {
		t.Fatalf("postponed = %+v, want одно задание в очереди", queue.postponed)
	}
}

func TestFlushRateLimitedRetries(t *testing.T) {
	// 429 при доставке отложенного задания возвращает его в очередь (retry):
	// терминальный unknown прервал бы цепочку повторов (ТЗ 4.3).
	e := testEvent(1)
	queue := &mockQueue{popResult: []DeferredJob{{ChatID: 10, Event: e}}}
	journal := newMockJournal()
	sender := &recordingSender{}
	sender.mu.Lock()
	// RetryAfter крошечный: Flush выдерживает паузу Retry-After, не надо
	// делать тест пяти­секундным (потолок паузы проверяется отдельно).
	sender.err = &telegram.RateLimitError{RetryAfter: 10 * time.Millisecond}
	sender.mu.Unlock()
	subs := store.NewMemory()
	subs.EnsureUser(context.Background(), 10) // ТЗ 4.2: пользователь должен существовать
	d := NewDispatcher(subs, journal, &mockLimiter{allowed: true}, queue, ModeTelegram, sender.send)

	d.Flush(context.Background())

	if got := sender.sent(); len(got) != 1 {
		t.Fatalf("send вызовов = %v, want 1", got)
	}
	if len(queue.marks) != 1 || queue.marks[0] != "10:1=retry" {
		t.Fatalf("marks = %v, want [10:1=retry]", queue.marks)
	}
	if n := journal.records["unknown/telegram"]; n != 0 {
		t.Fatalf("unknown/telegram = %d, want 0", n)
	}
}

func queueLen(q *MemoryQueue) int {
	q.mu.Lock()
	defer q.mu.Unlock()
	return len(q.jobs)
}

func TestClaimRelease(t *testing.T) {
	d, _, _, _, _ := newTestDispatcher(10)
	key := journalKey{listingID: 1, chatID: 10}

	if !d.claim(key) {
		t.Fatal("первый клейм должен пройти")
	}
	if d.claim(key) {
		t.Fatal("повторный клейм той же пары должен быть отклонён")
	}
	d.release(key)
	if !d.claim(key) {
		t.Fatal("после release клейм должен пройти снова")
	}
	d.release(key)
}

func TestHandleConcurrentDeliveryNotDuplicated(t *testing.T) {
	// Гонка двух путей (consumer ∥ flusher): оба успевают прочитать
	// journal.Sent == false до записи результата. Клейм «в полёте»
	// должен оставить ровно одну отправку (ревью #46).
	sender := newBlockingSender()
	subs := store.NewMemory()
	d := NewDispatcher(subs, NewMemoryJournal(), NewMemoryLimiter(10, time.Hour), NewMemoryQueue(), ModeLog, sender.send)
	subs.Add(context.Background(), model.Subscription{ChatID: 10})

	e := testEvent(1)
	var wg sync.WaitGroup
	wg.Add(1)
	go func() {
		defer wg.Done()
		d.Handle(context.Background(), e)
	}()
	<-sender.entered                  // первый путь завис в отправке, клейм удерживается
	d.Handle(context.Background(), e) // второй путь — пропускает по клейму
	close(sender.release)
	wg.Wait()

	if got := sender.sent(); len(got) != 1 {
		t.Fatalf("sent = %v, want 1 (параллельная доставка не дублируется)", got)
	}
}

func TestFlushRequeuesClaimedJob(t *testing.T) {
	// Задание, занятое параллельной доставкой, возвращается в очередь
	// пометкой retry, а не отбрасывается (ТЗ 3.6: отложенные не теряются).
	base := time.Date(2026, 10, 28, 12, 0, 0, 0, time.UTC)
	d, sender, subs, limiter, queue := newTestDispatcher(1)
	limiter.nowFunc = func() time.Time { return base }
	subs.Add(context.Background(), model.Subscription{ChatID: 10})

	d.Handle(context.Background(), testEvent(1))
	d.Handle(context.Background(), testEvent(2)) // отложено

	key := journalKey{listingID: 2, chatID: 10}
	if !d.claim(key) {
		t.Fatal("клейм должен пройти до Flush")
	}

	limiter.nowFunc = func() time.Time { return base.Add(61 * time.Minute) }
	d.Flush(context.Background())

	if got := sender.sent(); len(got) != 1 {
		t.Fatalf("sent = %v, want 1 (занятое клеймом задание не отправляется)", got)
	}
	if n := queueLen(queue); n != 1 {
		t.Fatalf("заданий в очереди после Flush = %d, want 1 (задание вернулось по retry)", n)
	}

	d.release(key)
	d.Flush(context.Background())

	if got := sender.sent(); len(got) != 2 || got[1] != "10:2" {
		t.Fatalf("sent = %v, want [10:1 10:2] (после release задание доставлено)", got)
	}
	if n := queueLen(queue); n != 0 {
		t.Fatalf("заданий в очереди после доставки = %d, want 0", n)
	}
}

// serialLimiter — Limiter, фиксирующий параллельные вызовы Allow: если
// второй Allow начался, пока первый не завершился, сериализация доставок
// одного чата нарушена (ревью #49).
type serialLimiter struct {
	mu       sync.Mutex
	active   int
	overflow bool
}

func (m *serialLimiter) Allow(_ context.Context, _ int64, _ string) (bool, error) {
	m.mu.Lock()
	m.active++
	if m.active > 1 {
		m.overflow = true
	}
	m.mu.Unlock()
	time.Sleep(20 * time.Millisecond) // окно для пересечения без блокировки
	m.mu.Lock()
	m.active--
	m.mu.Unlock()
	return true, nil
}

func TestChatLockSerializesAllow(t *testing.T) {
	// Сериализация доставок одного чата: параллельные Handle разных событий
	// одного чата не должны одновременно быть внутри Allow → send → Record,
	// иначе лимитер дважды увидит один свободный слот.
	sender := &recordingSender{}
	subs := store.NewMemory()
	lim := &serialLimiter{}
	d := NewDispatcher(subs, NewMemoryJournal(), lim, NewMemoryQueue(), ModeLog, sender.send)
	subs.Add(context.Background(), model.Subscription{ChatID: 10})

	start := make(chan struct{})
	var wg sync.WaitGroup
	for _, e := range []model.Event{testEvent(1), testEvent(2)} {
		wg.Add(1)
		go func(e model.Event) {
			defer wg.Done()
			<-start
			d.Handle(context.Background(), e)
		}(e)
	}
	close(start)
	wg.Wait()

	if lim.overflow {
		t.Fatal("Allow вызывался параллельно для одного чата — чат-лок не сериализует")
	}
	if got := sender.sent(); len(got) != 2 {
		t.Fatalf("sent = %v, want 2 (оба события доставлены)", got)
	}
}

// TestMemoryQueuePostponeInflightVisible — повторная публикация события,
// пока задание «в полёте» (PopBatch без Mark), не создаёт вторую копию:
// окно PopBatch→Mark невидимо для скана очереди (находка гейт-ревью R8).
func TestMemoryQueuePostponeInflightVisible(t *testing.T) {
	q := NewMemoryQueue()
	ctx := context.Background()
	e := testEvent(10)
	if err := q.Postpone(ctx, 100, e, ModeLog); err != nil {
		t.Fatalf("postpone: %v", err)
	}
	jobs, err := q.PopBatch(ctx, 5)
	if err != nil || len(jobs) != 1 {
		t.Fatalf("popbatch: %v, %d заданий", err, len(jobs))
	}
	if err := q.Postpone(ctx, 100, e, ModeLog); err != nil {
		t.Fatalf("postpone inflight: %v", err)
	}
	if err := q.Mark(ctx, jobs[0], ModeLog, StatusSent, ""); err != nil {
		t.Fatalf("mark: %v", err)
	}
	if err := q.Postpone(ctx, 100, e, ModeLog); err != nil {
		t.Fatalf("postpone после mark: %v", err)
	}
	jobs, err = q.PopBatch(ctx, 5)
	if err != nil || len(jobs) != 1 {
		t.Fatalf("popbatch после mark: %v, %d заданий", err, len(jobs))
	}
}

// TestMemoryQueueDropChatJobs — ТЗ 4.2 «/stop удаляет и отложенные задания»:
// DropChatJobs убирает deferred-задания чата и снимает пометку «в полёте»
// с его пар, задания других чатов остаются.
func TestMemoryQueueDropChatJobs(t *testing.T) {
	q := NewMemoryQueue()
	ctx := context.Background()
	if err := q.Postpone(ctx, 10, testEvent(1), ModeLog); err != nil {
		t.Fatalf("postpone chat 10: %v", err)
	}
	if err := q.Postpone(ctx, 10, testEvent(2), ModeLog); err != nil {
		t.Fatalf("postpone chat 10: %v", err)
	}
	if err := q.Postpone(ctx, 20, testEvent(3), ModeLog); err != nil {
		t.Fatalf("postpone chat 20: %v", err)
	}
	// Одно задание чата 10 «в полёте»: тоже должно исчезнуть после /stop.
	jobs, err := q.PopBatch(ctx, 1)
	if err != nil || len(jobs) != 1 {
		t.Fatalf("popbatch: %v, %d заданий", err, len(jobs))
	}
	if jobs[0].ChatID != 10 {
		t.Fatalf("в полёте задание чата %d, want 10", jobs[0].ChatID)
	}

	if err := q.DropChatJobs(ctx, 10); err != nil {
		t.Fatalf("drop chat jobs: %v", err)
	}

	// После /stop в очереди остаётся только задание чата 20; повторная
	// публикация пары чата 10 снова видна — пометка «в полёте» снята.
	jobs, err = q.PopBatch(ctx, 10)
	if err != nil {
		t.Fatalf("popbatch после drop: %v", err)
	}
	if len(jobs) != 1 || jobs[0].ChatID != 20 {
		t.Fatalf("после drop в очереди %v, want одно задание чата 20", jobs)
	}
	// DropChatJobs идемпотентен.
	if err := q.DropChatJobs(ctx, 10); err != nil {
		t.Fatalf("повторный drop: %v", err)
	}
}

// TestFlushSkipsAlreadySent — ТЗ 4.3 «Уже записанное состояние sent не
// отправляется повторно»: задание лежит в очереди, событие уже доставлено
// другим путём — Flush не отправляет второй раз и закрывает задание как sent.
func TestFlushSkipsAlreadySent(t *testing.T) {
	subs := store.NewMemory()
	if _, err := subs.Add(context.Background(), model.Subscription{ChatID: 100}); err != nil {
		t.Fatalf("add subscription: %v", err)
	}
	j := NewMemoryJournal()
	q := NewMemoryQueue()
	l := NewMemoryLimiter(30, time.Hour)
	sender := &recordingSender{}
	d := NewDispatcher(subs, j, l, q, ModeLog, sender.send)
	ctx := context.Background()

	e := testEvent(10)
	if err := q.Postpone(ctx, 100, e, ModeLog); err != nil {
		t.Fatalf("postpone: %v", err)
	}
	// Событие уже доставлено другим путём (повтор публикации, гонка воркеров).
	if err := j.Record(ctx, 100, e.ID, e.EventID, e, StatusSent, ModeLog, ""); err != nil {
		t.Fatalf("record: %v", err)
	}

	d.Flush(ctx)
	if got := sender.sent(); len(got) != 0 {
		t.Fatalf("sent = %v, want пусто — повторная доставка уже sent-события", got)
	}
}
