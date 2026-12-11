package telegram

import (
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"
)

// newTestClient — клиент поверх httptest-сервера, отвечающего handler'ом.
func newTestClient(t *testing.T, handler http.HandlerFunc) *Client {
	t.Helper()
	srv := httptest.NewServer(handler)
	t.Cleanup(srv.Close)
	return &Client{token: "test-token", base: srv.URL, http: srv.Client()}
}

func TestRateLimitedCarriesRetryAfter(t *testing.T) {
	// 429 с parameters.retry_after: типизированная ошибка с паузой из ответа.
	c := newTestClient(t, func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		w.WriteHeader(http.StatusTooManyRequests)
		_, _ = w.Write([]byte(`{"ok":false,"error_code":429,"description":"Too Many Requests: retry after 5","parameters":{"retry_after":5}}`))
	})

	err := c.SendMessage(context.Background(), 10, "привет")

	if !errors.Is(err, ErrRateLimited) {
		t.Fatalf("err = %v, want ErrRateLimited", err)
	}
	var rle *RateLimitError
	if !errors.As(err, &rle) {
		t.Fatalf("err = %v, want *RateLimitError", err)
	}
	if rle.RetryAfter != 5*time.Second {
		t.Fatalf("RetryAfter = %s, want 5s", rle.RetryAfter)
	}
}

func TestRateLimitedWithoutParametersUsesDefault(t *testing.T) {
	// Поле parameters.retry_after отсутствует — берётся defaultRetryAfter.
	c := newTestClient(t, func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(http.StatusTooManyRequests)
		_, _ = w.Write([]byte(`{"ok":false,"error_code":429,"description":"Too Many Requests"}`))
	})

	err := c.SendMessage(context.Background(), 10, "привет")

	var rle *RateLimitError
	if !errors.As(err, &rle) {
		t.Fatalf("err = %v, want *RateLimitError", err)
	}
	if rle.RetryAfter != defaultRetryAfter {
		t.Fatalf("RetryAfter = %s, want %s (дефолт)", rle.RetryAfter, defaultRetryAfter)
	}
}

func TestOtherAPIErrorsNotRateLimited(t *testing.T) {
	// Не-429 ответ — обычная ошибка: в доставке остаётся терминальный
	// unknown без повтора (contracts.md §2).
	c := newTestClient(t, func(w http.ResponseWriter, r *http.Request) {
		_, _ = w.Write([]byte(`{"ok":false,"error_code":400,"description":"Bad Request: chat not found"}`))
	})

	err := c.SendMessage(context.Background(), 10, "привет")

	if err == nil {
		t.Fatal("want error")
	}
	if errors.Is(err, ErrRateLimited) {
		t.Fatalf("err = %v, want НЕ ErrRateLimited (400 — не rate limit)", err)
	}
}

func TestSendMessageOK(t *testing.T) {
	c := newTestClient(t, func(w http.ResponseWriter, r *http.Request) {
		_, _ = w.Write([]byte(`{"ok":true,"result":true}`))
	})

	if err := c.SendMessage(context.Background(), 10, "привет"); err != nil {
		t.Fatalf("SendMessage: %v", err)
	}
}

func TestSendMessageWithKeyboard(t *testing.T) {
	c := newTestClient(t, func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/bottest-token/sendMessage" {
			t.Errorf("path = %q", r.URL.Path)
		}
		var payload struct {
			ChatID      int64                `json:"chat_id"`
			Text        string               `json:"text"`
			ReplyMarkup InlineKeyboardMarkup `json:"reply_markup"`
		}
		if err := json.NewDecoder(r.Body).Decode(&payload); err != nil {
			t.Errorf("decode: %v", err)
		}
		if payload.ChatID != 10 || payload.Text != "Выберите" || len(payload.ReplyMarkup.InlineKeyboard) != 1 || payload.ReplyMarkup.InlineKeyboard[0][0].CallbackData != "sub:new" {
			t.Errorf("payload = %+v", payload)
		}
		_, _ = w.Write([]byte(`{"ok":true,"result":{}}`))
	})
	keyboard := &InlineKeyboardMarkup{InlineKeyboard: [][]InlineKeyboardButton{{{Text: "Новая", CallbackData: "sub:new"}}}}

	if err := c.SendMessageWithKeyboard(context.Background(), 10, "Выберите", keyboard); err != nil {
		t.Fatalf("SendMessageWithKeyboard: %v", err)
	}
}

func TestAnswerCallbackQuery(t *testing.T) {
	c := newTestClient(t, func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/bottest-token/answerCallbackQuery" {
			t.Errorf("path = %q", r.URL.Path)
		}
		var payload map[string]string
		if err := json.NewDecoder(r.Body).Decode(&payload); err != nil {
			t.Errorf("decode: %v", err)
		}
		if payload["callback_query_id"] != "query-1" || payload["text"] != "Готово" {
			t.Errorf("payload = %+v", payload)
		}
		_, _ = w.Write([]byte(`{"ok":true,"result":true}`))
	})

	if err := c.AnswerCallbackQuery(context.Background(), "query-1", "Готово"); err != nil {
		t.Fatalf("AnswerCallbackQuery: %v", err)
	}
}

func TestGetUpdatesReceivesCallbackQuery(t *testing.T) {
	c := newTestClient(t, func(w http.ResponseWriter, r *http.Request) {
		var payload struct {
			AllowedUpdates []string `json:"allowed_updates"`
		}
		if err := json.NewDecoder(r.Body).Decode(&payload); err != nil {
			t.Errorf("decode: %v", err)
		}
		if len(payload.AllowedUpdates) != 2 || payload.AllowedUpdates[0] != "message" || payload.AllowedUpdates[1] != "callback_query" {
			t.Errorf("allowed_updates = %v", payload.AllowedUpdates)
		}
		_, _ = w.Write([]byte(`{"ok":true,"result":[{"update_id":7,"callback_query":{"id":"query-1","data":"sub:list","message":{"text":"Меню","chat":{"id":10,"type":"private"}}}},{"update_id":8,"message":{"text":"/start","chat":{"id":-10020,"type":"supergroup"}}}]}`))
	})

	updates, err := c.GetUpdates(context.Background(), 3)
	if err != nil {
		t.Fatalf("GetUpdates: %v", err)
	}
	if len(updates) != 2 || updates[0].CallbackQuery == nil || updates[0].CallbackQuery.Data != "sub:list" || updates[0].CallbackQuery.Message.Chat.ID != 10 {
		t.Fatalf("updates = %+v", updates)
	}
	// По типу чата бот решает, можно ли менять подписки (он персональный) —
	// поле обязано разбираться для сообщений и для нажатых кнопок.
	if got := updates[0].CallbackQuery.Message.Chat.Type; got != "private" {
		t.Errorf("тип чата нажатой кнопки = %q, want private", got)
	}
	if got := updates[1].Message.Chat.Type; got != "supergroup" {
		t.Errorf("тип чата сообщения = %q, want supergroup", got)
	}
}
