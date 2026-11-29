// PgQueue — очередь отложенных уведомлений в notifier.notifications_log:
// строка со статусом 'deferred' одновременно является записью журнала для
// своей пары (chat_id, listing_id) — UNIQUE дедуплицирует и журнал, и очередь
// (ТЗ 3.6, contracts.md §2).
package notify

import (
	"context"
	"encoding/json"
	"fmt"
	"log/slog"
	"sync"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"

	"notifier/internal/model"
)

// PgQueue — очередь отложенных заданий. Транзакция PopBatch держит блокировки
// FOR UPDATE до Mark: параллельный PopBatch (SKIP LOCKED) уже занятые строки
// не видит и берёт следующие — батчи не пересекаются. Внутри сервиса флешер
// один, поэтому транзакция одна на структуру и защищена мьютексом.
type PgQueue struct {
	pool *pgxpool.Pool

	mu sync.Mutex
	tx pgx.Tx // транзакция последнего PopBatch, коммитится в Mark
}

// retryBackoff — фиксированная отсрочка повторного задания после Mark(retry):
// available_at сдвигается на now() + retryBackoff (миграция 0002_available_at,
// см. её комментарий о семантике backoff). Значение — компромисс: больше, чем
// проход флешера (flushInterval = 30s в main.go), чтобы deferred-строка не
// перекручивалась каждым проходом до освобождения окна лимитера, и меньше
// минуты, чтобы повтор оставался быстрым. ТЗ 3.6: отложенные задания не
// отбрасываются — retry остаётся deferred навсегда, пока не уйдёт sent.
const retryBackoff = 60 * time.Second

// quarantineRow — строка с битым payload и текстом причины: UPDATE карантина
// идёт после закрытия rows, поэтому причина запоминается вместе с id.
type quarantineRow struct {
	id     int64
	reason string
}

func NewPgQueue(pool *pgxpool.Pool) *PgQueue {
	return &PgQueue{pool: pool}
}

// Postpone кладёт событие в очередь строкой 'deferred'. ON CONFLICT DO
// NOTHING: пара (chat_id, listing_id) уникальна, повторная публикация того же
// события не создаёт второе задание, а существующая строка (deferred или уже
// доставленная) остаётся как есть.
func (q *PgQueue) Postpone(ctx context.Context, chatID int64, e model.Event, mode string) error {
	// Payload в контрактной форме (contracts.md §2): его кодирует
	// Event.MarshalJSON — тот же вид, который ParseEvent читает в PopBatch.
	payload, err := json.Marshal(e)
	if err != nil {
		return fmt.Errorf("queue payload: %w", err)
	}
	if _, err := q.pool.Exec(ctx, `
		INSERT INTO notifier.notifications_log
			(chat_id, listing_id, event_id, status, mode, payload)
		VALUES ($1, $2, $3, 'deferred', $4, $5)
		ON CONFLICT (chat_id, listing_id) DO NOTHING`,
		chatID, e.ID, e.EventID, mode, payload); err != nil {
		return fmt.Errorf("queue postpone: %w", err)
	}
	return nil
}

// PopBatch возвращает до limit самых старых доступных отложенных заданий.
// Порядок и фильтр — по available_at (индекс notifications_log_available_idx
// из миграции 0002_available_at): забираются только строки с
// available_at <= now(), задание после Mark(retry) недоступно retryBackoff.
// Строки блокируются за этим воркером до Mark. Строка с битым payload батч
// не откатывает: она карантинится (status='failed', причина в логе) и
// пропускается — из-за одной битой строки доставка для всех вставать не
// должна. Из-за карантина батч может вернуться меньше limit (недобранные
// строки флешер заберёт следующим проходом).
func (q *PgQueue) PopBatch(ctx context.Context, limit int) ([]DeferredJob, error) {
	q.mu.Lock()
	defer q.mu.Unlock()
	if q.tx == nil {
		tx, err := q.pool.Begin(ctx)
		if err != nil {
			return nil, fmt.Errorf("queue begin: %w", err)
		}
		q.tx = tx
	}
	rows, err := q.tx.Query(ctx, `
		SELECT id, chat_id, payload FROM notifier.notifications_log
		WHERE status = 'deferred' AND available_at <= now()
		ORDER BY available_at, id
		LIMIT $1
		FOR UPDATE SKIP LOCKED`, limit)
	if err != nil {
		q.rollbackTx(ctx)
		return nil, fmt.Errorf("queue pop: %w", err)
	}
	defer rows.Close()

	var jobs []DeferredJob
	var badIDs []quarantineRow // строки с битым payload — карантин после закрытия rows
	for rows.Next() {
		var id, chatID int64
		var payload []byte
		if err := rows.Scan(&id, &chatID, &payload); err != nil {
			q.rollbackTx(ctx)
			return nil, fmt.Errorf("queue pop scan: %w", err)
		}
		e, err := model.ParseEvent(payload)
		if err != nil {
			// Битую строку нельзя откатывать вместе с батчем: она осталась
			// бы головой ORDER BY available_at, и флушер зациклился на ней.
			// Запоминаем id с причиной и карантиним после закрытия rows
			// (Exec в той же tx, пока rows открыты, не выполняется),
			// разбор остальных строк продолжаем.
			badIDs = append(badIDs, quarantineRow{id: id, reason: err.Error()})
			slog.Warn("queue: bad payload quarantined", "queue_row_id", id, "error", err)
			continue
		}
		jobs = append(jobs, DeferredJob{ChatID: chatID, Event: e})
	}
	if err := rows.Err(); err != nil {
		q.rollbackTx(ctx)
		return nil, fmt.Errorf("queue pop rows: %w", err)
	}
	rows.Close()

	// Карантин битых строк: в той же транзакции, которая держит на них
	// FOR UPDATE, — автономный UPDATE из другого соединения упёрся бы в
	// собственную блокировку (самодедлок). Коммит произойдёт вместе с
	// батчем при первом Mark. sent_at для 'failed' может быть NULL (CHECK
	// требует его только для sent/unknown), но задаём now() сразу: статус
	// финальный, sent_at служит меткой времени карантина. reason — текст
	// ошибки разбора payload (ТЗ 4.3 «постоянные ошибки сохраняются
	// с причиной», колонка reason из миграции 0003).
	for _, bad := range badIDs {
		if _, err := q.tx.Exec(ctx, `
			UPDATE notifier.notifications_log
			SET status = 'failed', sent_at = now(), reason = $2
			WHERE id = $1`, bad.id, bad.reason); err != nil {
			q.rollbackTx(ctx)
			return nil, fmt.Errorf("queue quarantine: %w", err)
		}
	}
	// Батч без валидных заданий Mark не дождётся никогда — коммитим
	// карантинную транзакцию сразу: иначе она с блокировками строк осталась
	// бы открытой (idle-in-transaction) до ближайшего Mark.
	if len(jobs) == 0 {
		if err := q.tx.Commit(ctx); err != nil {
			q.tx = nil
			return nil, fmt.Errorf("queue commit: %w", err)
		}
		q.tx = nil
	}
	return jobs, nil
}

// Mark фиксирует исход задания: sent/unknown — строка получает статус,
// sent_at и reason одним UPDATE (reason — причина unknown, ТЗ 4.3; пустая
// строка пишется NULL — CHECK 0003 допускает reason только для
// unknown/failed; после Mark строка журнала полна, упавший позже Record
// уже не оставит unknown с NULL-причиной — задание вне очереди); retry —
// остаётся deferred, но его available_at сдвигается на
// now() + retryBackoff (миграция 0002_available_at): задание не отбрасывается
// (ТЗ 3.6), а вернётся в выборку PopBatch, когда backoff истечёт; drop —
// deferred-строка удаляется без отправки (получатель удалён, ТЗ 4.2;
// отдельного статуса журнала для этого нет — набор статусов задан CHECK 0001,
// а каскад /stop удалил бы строку тем же путём).
// Любой Mark завершает транзакцию PopBatch: блокировки сняты, следующий
// проход откроет её заново. Внутри сервиса флешер один, поэтому досрочное
// снятие блокировок с неотмеченных заданий батча безопасно.
func (q *PgQueue) Mark(ctx context.Context, job DeferredJob, _ string, status, reason string) error {
	q.mu.Lock()
	defer q.mu.Unlock()
	if q.tx == nil {
		// Mark без активного PopBatch — короткая автономная транзакция.
		tx, err := q.pool.Begin(ctx)
		if err != nil {
			return fmt.Errorf("queue begin: %w", err)
		}
		q.tx = tx
	}
	switch status {
	case StatusRetry:
		// Строка остаётся deferred, но её available_at уходит вперёд: без
		// этого повтор перекручивался бы каждым проходом флешера (каждые
		// 30 с) до освобождения окна лимитера — «тугая петля» из 0002.
		// make_interval из секунд: скалярный параметр вместо конкатенации
		// строкового интервала.
		if _, err := q.tx.Exec(ctx, `
			UPDATE notifier.notifications_log
			SET available_at = now() + make_interval(secs => $3)
			WHERE chat_id = $1 AND listing_id = $2 AND status = 'deferred'`,
			job.ChatID, job.Event.ID, retryBackoff.Seconds()); err != nil {
			q.rollbackTx(ctx)
			return fmt.Errorf("queue mark retry: %w", err)
		}
	case StatusDropped:
		// Снять с очереди без отправки: DELETE deferred-строки в той же
		// транзакции, что держит на ней FOR UPDATE (отдельным соединением
		// упёрлись бы в собственную блокировку — самодедлок, как и карантин
		// в PopBatch). ТЗ 4.2: пользователь удалён — доставка ему не нужна.
		if _, err := q.tx.Exec(ctx, `
			DELETE FROM notifier.notifications_log
			WHERE chat_id = $1 AND listing_id = $2 AND status = 'deferred'`,
			job.ChatID, job.Event.ID); err != nil {
			q.rollbackTx(ctx)
			return fmt.Errorf("queue drop: %w", err)
		}
	case StatusSent, StatusUnknown:
		// Статус и reason одним UPDATE: строка журнала полна сразу после
		// Mark. NULLIF: пустая причина (sent) пишется NULL, чтобы не нарушить
		// CHECK 0003 (reason допустим только для unknown/failed).
		if _, err := q.tx.Exec(ctx, `
			UPDATE notifier.notifications_log
			SET status = $3, sent_at = now(), reason = NULLIF($4, '')
			WHERE chat_id = $1 AND listing_id = $2 AND status = 'deferred'`,
			job.ChatID, job.Event.ID, status, reason); err != nil {
			q.rollbackTx(ctx)
			return fmt.Errorf("queue mark: %w", err)
		}
	default:
		q.rollbackTx(ctx)
		return fmt.Errorf("queue mark: неизвестный статус %q", status)
	}
	if err := q.tx.Commit(ctx); err != nil {
		q.tx = nil
		return fmt.Errorf("queue commit: %w", err)
	}
	q.tx = nil
	return nil
}

// DropChatJobs удаляет отложенные задания чата (ТЗ 4.2: «/stop удаляет и
// отложенные задания») — паритет с memory-очередью и идемпотентность:
// чат без deferred-строк — тоже успех. В db-режиме /stop удаляет запись
// users каскадом (ON DELETE CASCADE), что чистит и её deferred-строки;
// явный DELETE закрывает окно между удалением пользователя и строкой,
// забранной PopBatch «в полёте», — если флешер держит FOR UPDATE на строке
// чата, DELETE дождётся снятия блокировки (Mark завершает транзакцию),
// и строка уйдёт до записи sent. Автономный Exec, как в Postpone.
func (q *PgQueue) DropChatJobs(ctx context.Context, chatID int64) error {
	if _, err := q.pool.Exec(ctx, `
		DELETE FROM notifier.notifications_log
		WHERE chat_id = $1 AND status = 'deferred'`, chatID); err != nil {
		return fmt.Errorf("queue drop chat jobs: %w", err)
	}
	return nil
}

// rollbackTx откатывает незавершённую транзакцию PopBatch: строки остаются
// deferred и будут забраны следующим проходом.
func (q *PgQueue) rollbackTx(ctx context.Context) {
	if q.tx != nil {
		_ = q.tx.Rollback(ctx)
		q.tx = nil
	}
}
