// Package telegram — минимальный клиент Telegram Bot API поверх net/http.
// Внешние библиотеки не нужны: нам достаточно getUpdates и sendMessage.
package telegram

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"net/url"
	"time"
)

// ErrRateLimited — дозорная ошибка: Telegram ответил 429. Проверять через
// errors.Is; конкретную рекомендованную паузу несёт *RateLimitError
// (errors.As). Доставка возвращает задание в очередь отложенных вместо
// терминального unknown — см. notify.deliver.
var ErrRateLimited = errors.New("telegram: rate limited")

// RateLimitError — отказ 429 от Telegram: явный отказ с рекомендованной
// паузой, а не неопределённый исход (ТЗ 4.3: «Для 429 учитывается
// Retry-After»), поэтому доставку можно повторить через очередь отложенных.
type RateLimitError struct {
	RetryAfter time.Duration
}

func (e *RateLimitError) Error() string {
	return fmt.Sprintf("telegram: rate limited (retry after %s)", e.RetryAfter)
}

// Unwrap связывает ошибку с дозорной ErrRateLimited для errors.Is.
func (e *RateLimitError) Unwrap() error { return ErrRateLimited }

// defaultRetryAfter — пауза по умолчанию, когда Telegram не прислал
// parameters.retry_after (поле ответа необязательное).
const defaultRetryAfter = 2 * time.Second

type Client struct {
	token string
	base  string
	http  *http.Client
}

func NewClient(token string) *Client {
	return &Client{
		token: token,
		base:  "https://api.telegram.org",
		// Больше, чем long polling timeout (30 с) в GetUpdates.
		http: &http.Client{Timeout: 70 * time.Second},
	}
}

type Update struct {
	UpdateID      int64          `json:"update_id"`
	Message       *Message       `json:"message"`
	CallbackQuery *CallbackQuery `json:"callback_query"`
}

type Message struct {
	Text string `json:"text"`
	Chat Chat   `json:"chat"`
}

// Chat — диалог, в который пришло сообщение или нажатие кнопки.
type Chat struct {
	ID   int64  `json:"id"`
	Type string `json:"type"`
}

// ChatPrivate — type личного чата (Bot API: private, group, supergroup,
// channel). Бот персональный: подписки привязаны к chat_id пользователя.
const ChatPrivate = "private"

type CallbackQuery struct {
	ID      string   `json:"id"`
	Data    string   `json:"data"`
	Message *Message `json:"message"`
}

type InlineKeyboardMarkup struct {
	InlineKeyboard [][]InlineKeyboardButton `json:"inline_keyboard"`
}

type InlineKeyboardButton struct {
	Text         string `json:"text"`
	CallbackData string `json:"callback_data"`
}

type apiResponse struct {
	OK          bool                   `json:"ok"`
	Result      json.RawMessage        `json:"result"`
	Description string                 `json:"description"`
	Parameters  *apiResponseParameters `json:"parameters"`
}

// apiResponseParameters — дополнительные параметры ошибки (Telegram Bot API):
// при 429 содержит retry_after в секундах.
type apiResponseParameters struct {
	RetryAfter int `json:"retry_after"`
}

// retryAfterOf извлекает parameters.retry_after (секунды); если поле
// отсутствует или нулевое — defaultRetryAfter. Значение ограничено сверху
// maxRetryAfter: гигантское значение от прокси не должно замораживать
// доставку на дни.
func retryAfterOf(r *apiResponse) time.Duration {
	if r.Parameters != nil && r.Parameters.RetryAfter > 0 {
		return min(time.Duration(r.Parameters.RetryAfter)*time.Second, maxRetryAfter)
	}
	return defaultRetryAfter
}

// maxRetryAfter — потолок доверия Retry-After от Telegram (он не присылает
// больше часа); всё, что больше, — артефакт промежуточного прокси.
const maxRetryAfter = time.Hour

func (c *Client) call(ctx context.Context, method string, payload, out any) error {
	body, err := json.Marshal(payload)
	if err != nil {
		return err
	}
	endpoint := fmt.Sprintf("%s/bot%s/%s", c.base, c.token, method)
	req, err := http.NewRequestWithContext(ctx, http.MethodPost, endpoint, bytes.NewReader(body))
	if err != nil {
		return fmt.Errorf("telegram %s: build request", method)
	}
	req.Header.Set("Content-Type", "application/json")

	resp, err := c.http.Do(req)
	if err != nil {
		// url.Error содержит полный URL вместе с токеном — в лог его пускать нельзя.
		var ue *url.Error
		if errors.As(err, &ue) {
			err = ue.Err
		}
		return fmt.Errorf("telegram %s: %w", method, err)
	}
	defer resp.Body.Close()

	var r apiResponse
	decodeErr := json.NewDecoder(resp.Body).Decode(&r)
	// 429 — явный отказ с Retry-After (ТЗ 4.3) независимо от разбираемости
	// тела: прокси/CDN могут вернуть HTML или пустое тело, и тогда без этой
	// ветки отказ ушёл бы в терминальный unknown вместо повторной очереди.
	// retry_after достаём, если тело разобралось, иначе — дефолт.
	if resp.StatusCode == http.StatusTooManyRequests {
		if decodeErr == nil {
			return &RateLimitError{RetryAfter: retryAfterOf(&r)}
		}
		return &RateLimitError{RetryAfter: defaultRetryAfter}
	}
	if decodeErr != nil {
		return fmt.Errorf("telegram %s: bad response (HTTP %d)", method, resp.StatusCode)
	}
	if !r.OK {
		return fmt.Errorf("telegram %s: %s", method, r.Description)
	}
	if out != nil {
		return json.Unmarshal(r.Result, out)
	}
	return nil
}

// SendMessage отправляет обычное текстовое сообщение.
func (c *Client) SendMessage(ctx context.Context, chatID int64, text string) error {
	return c.sendMessage(ctx, chatID, text, nil)
}

func (c *Client) SendMessageWithKeyboard(ctx context.Context, chatID int64, text string, keyboard *InlineKeyboardMarkup) error {
	return c.sendMessage(ctx, chatID, text, keyboard)
}

func (c *Client) sendMessage(ctx context.Context, chatID int64, text string, keyboard *InlineKeyboardMarkup) error {
	payload := map[string]any{
		"chat_id": chatID,
		"text":    text,
	}
	if keyboard != nil {
		payload["reply_markup"] = keyboard
	}
	return c.call(ctx, "sendMessage", payload, nil)
}

func (c *Client) AnswerCallbackQuery(ctx context.Context, callbackQueryID, text string) error {
	payload := map[string]any{"callback_query_id": callbackQueryID}
	if text != "" {
		payload["text"] = text
	}
	return c.call(ctx, "answerCallbackQuery", payload, nil)
}

// GetUpdates — long polling: ждёт новые сообщения до 30 секунд.
func (c *Client) GetUpdates(ctx context.Context, offset int64) ([]Update, error) {
	var updates []Update
	err := c.call(ctx, "getUpdates", map[string]any{
		"offset":          offset,
		"timeout":         30,
		"allowed_updates": []string{"message", "callback_query"},
	}, &updates)
	return updates, err
}
