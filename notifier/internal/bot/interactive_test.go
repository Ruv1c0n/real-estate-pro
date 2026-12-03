package bot

import (
	"context"
	"errors"
	"strings"
	"testing"

	"notifier/internal/model"
	"notifier/internal/telegram"
)

func clickCallback(b *Bot, chatID int64, data string) {
	message := &telegram.Message{}
	message.Chat.ID = chatID
	b.handleCallback(context.Background(), telegram.CallbackQuery{ID: "query:" + data, Data: data, Message: message})
}

func hasCallback(keyboard *telegram.InlineKeyboardMarkup, data string) bool {
	if keyboard == nil {
		return false
	}
	for _, row := range keyboard.InlineKeyboard {
		for _, button := range row {
			if button.CallbackData == data {
				return true
			}
		}
	}
	return false
}

func TestInteractiveSubscriptionScenario(t *testing.T) {
	b, api, subs := newTestBot(stubValidator{country: "BY", city: "Minsk"})
	ctx := context.Background()
	chatID := int64(10)

	b.handle(ctx, chatID, "/start")
	if !hasCallback(api.lastKeyboard(), "sub:new") || !hasCallback(api.lastKeyboard(), "sub:list") {
		t.Fatalf("главное меню без основных кнопок: %+v", api.lastKeyboard())
	}

	b.handle(ctx, chatID, "/subscribe")
	if !strings.Contains(api.last(), "Шаг 1 из 4") || !hasCallback(api.lastKeyboard(), "wiz:deal:rent") {
		t.Fatalf("первый шаг: %q %+v", api.last(), api.lastKeyboard())
	}
	clickCallback(b, chatID, "wiz:deal:rent")
	if !strings.Contains(api.last(), "Шаг 2 из 4") {
		t.Fatalf("после типа сделки: %q", api.last())
	}
	b.handle(ctx, chatID, "Минск")
	if !strings.Contains(api.last(), "Шаг 3 из 4") {
		t.Fatalf("после города: %q", api.last())
	}
	clickCallback(b, chatID, "wiz:rooms:1")
	if !strings.Contains(api.last(), "Шаг 4 из 4") || !hasCallback(api.lastKeyboard(), "wiz:price:300:600") {
		t.Fatalf("шаг бюджета: %q %+v", api.last(), api.lastKeyboard())
	}
	b.handle(ctx, chatID, "300-600")
	for _, want := range []string{"аренда", "Минск", "1-к", "от $300", "до $600"} {
		if !strings.Contains(api.last(), want) {
			t.Errorf("в подтверждении нет %q: %q", want, api.last())
		}
	}
	clickCallback(b, chatID, "wiz:confirm")
	if !strings.Contains(api.last(), "Подписка #1 создана") {
		t.Fatalf("создание: %q", api.last())
	}

	got, err := subs.ByChat(ctx, chatID)
	if err != nil {
		t.Fatal(err)
	}
	if len(got) != 1 {
		t.Fatalf("подписок %d, want 1", len(got))
	}
	s := got[0]
	if s.DealType != model.DealRent || s.Country != "BY" || s.City != "Minsk" || s.Rooms == nil || *s.Rooms != 1 || s.MinPriceUSD == nil || *s.MinPriceUSD != 300 || s.MaxPriceUSD == nil || *s.MaxPriceUSD != 600 {
		t.Fatalf("сохранённый фильтр: %+v", s)
	}
	if _, ok := b.getWizard(chatID); ok {
		t.Fatal("черновик не удалён после создания")
	}
	if len(api.answeredQueries) != 3 {
		t.Fatalf("подтверждено callback-запросов %d, want 3", len(api.answeredQueries))
	}
}

func TestWizardBackRestartAndCancel(t *testing.T) {
	b, api, subs := newTestBot(stubValidator{})
	ctx := context.Background()
	chatID := int64(10)

	b.handle(ctx, chatID, "/subscribe")
	clickCallback(b, chatID, "wiz:deal:sale")
	clickCallback(b, chatID, "wiz:back")
	if !strings.Contains(api.last(), "Шаг 1 из 4") {
		t.Fatalf("возврат к типу сделки: %q", api.last())
	}
	clickCallback(b, chatID, "wiz:deal:rent")
	b.handle(ctx, chatID, "Minsk")
	clickCallback(b, chatID, "wiz:rooms:0")
	clickCallback(b, chatID, "wiz:back")
	if !strings.Contains(api.last(), "Шаг 3 из 4") {
		t.Fatalf("возврат к комнатам: %q", api.last())
	}
	clickCallback(b, chatID, "wiz:rooms:2")
	clickCallback(b, chatID, "wiz:price:300:600")
	clickCallback(b, chatID, "wiz:restart")
	w, ok := b.getWizard(chatID)
	if !ok || w.step != stepDeal || Describe(w.draft) != "" {
		t.Fatalf("сброс мастера: %+v, %v", w, ok)
	}
	clickCallback(b, chatID, "wiz:cancel")
	if _, ok := b.getWizard(chatID); ok {
		t.Fatal("отмена не удалила черновик")
	}
	if n, _ := subs.CountForChat(ctx, chatID); n != 0 {
		t.Fatalf("после отмены подписок %d, want 0", n)
	}
}

func TestWizardRejectsInvalidBudgetWithoutLosingState(t *testing.T) {
	b, api, _ := newTestBot(stubValidator{})
	ctx := context.Background()
	chatID := int64(10)

	b.handle(ctx, chatID, "/subscribe")
	clickCallback(b, chatID, "wiz:deal:rent")
	clickCallback(b, chatID, "wiz:city:skip")
	clickCallback(b, chatID, "wiz:rooms:any")
	for _, input := range []string{"abc", "-5", "600-300"} {
		b.handle(ctx, chatID, input)
		w, ok := b.getWizard(chatID)
		if !ok || w.step != stepPrice || w.draft.DealType != model.DealRent {
			t.Fatalf("%q потерял состояние: %+v, %v", input, w, ok)
		}
	}
	b.handle(ctx, chatID, "от 300")
	if !strings.Contains(api.last(), "от $300") || !hasCallback(api.lastKeyboard(), "wiz:confirm") {
		t.Fatalf("ручной бюджет: %q", api.last())
	}
}

func TestWizardRequiresAtLeastOneFilter(t *testing.T) {
	b, api, subs := newTestBot(stubValidator{})
	ctx := context.Background()
	chatID := int64(10)

	b.handle(ctx, chatID, "/subscribe")
	clickCallback(b, chatID, "wiz:deal:any")
	clickCallback(b, chatID, "wiz:city:skip")
	clickCallback(b, chatID, "wiz:rooms:any")
	clickCallback(b, chatID, "wiz:price:any")
	clickCallback(b, chatID, "wiz:confirm")

	if !strings.Contains(api.last(), "Нужен хотя бы один фильтр") {
		t.Fatalf("пустой фильтр: %q", api.last())
	}
	if n, _ := subs.CountForChat(ctx, chatID); n != 0 {
		t.Fatalf("пустая подписка сохранена: %d", n)
	}
	if w, ok := b.getWizard(chatID); !ok || w.step != stepDeal {
		t.Fatalf("мастер не вернулся на первый шаг: %+v, %v", w, ok)
	}
}

func TestStaleWizardButtonDoesNotEraseCurrentStep(t *testing.T) {
	b, api, _ := newTestBot(stubValidator{})
	ctx := context.Background()
	chatID := int64(10)

	b.handle(ctx, chatID, "/subscribe")
	clickCallback(b, chatID, "wiz:deal:rent")
	clickCallback(b, chatID, "wiz:deal:sale")
	if !strings.Contains(api.last(), "Шаг 2 из 4") {
		t.Fatalf("устаревшая кнопка: %q", api.last())
	}
	b.handle(ctx, chatID, "Minsk")
	if !strings.Contains(api.last(), "Шаг 3 из 4") {
		t.Fatalf("текущий черновик потерян: %q", api.last())
	}
}

func TestListDeleteButtonsRequireConfirmation(t *testing.T) {
	b, api, subs := newTestBot(stubValidator{})
	ctx := context.Background()
	chatID := int64(10)
	if _, err := subs.Add(ctx, model.Subscription{ChatID: chatID, City: "Minsk"}); err != nil {
		t.Fatal(err)
	}
	if _, err := subs.Add(ctx, model.Subscription{ChatID: chatID, City: "Brest"}); err != nil {
		t.Fatal(err)
	}

	b.handle(ctx, chatID, "/list")
	if !hasCallback(api.lastKeyboard(), "sub:del:1") || !hasCallback(api.lastKeyboard(), "sub:del:2") {
		t.Fatalf("в списке нет кнопок удаления: %+v", api.lastKeyboard())
	}
	clickCallback(b, chatID, "sub:del:1")
	if !strings.Contains(api.last(), "Удалить подписку #1?") {
		t.Fatalf("нет подтверждения: %q", api.last())
	}
	if n, _ := subs.CountForChat(ctx, chatID); n != 2 {
		t.Fatalf("подписка удалена до подтверждения: %d", n)
	}
	clickCallback(b, chatID, "sub:delok:1")
	if n, _ := subs.CountForChat(ctx, chatID); n != 1 {
		t.Fatalf("после подтверждения подписок %d, want 1", n)
	}
	if strings.Contains(api.last(), "#1:") || !strings.Contains(api.last(), "#2:") {
		t.Fatalf("обновлённый список: %q", api.last())
	}
}

type mutableValidator struct {
	country, city string
	err           error
}

func (v *mutableValidator) Validate(context.Context, string, string) (string, string, error) {
	return v.country, v.city, v.err
}

func TestWizardValidationErrorReturnsToCity(t *testing.T) {
	validator := &mutableValidator{err: errors.New("неизвестный город")}
	b, api, subs := newTestBot(validator)
	ctx := context.Background()
	chatID := int64(10)

	b.handle(ctx, chatID, "/subscribe")
	clickCallback(b, chatID, "wiz:deal:rent")
	b.handle(ctx, chatID, "Unknown")
	clickCallback(b, chatID, "wiz:rooms:1")
	clickCallback(b, chatID, "wiz:price:300:600")
	clickCallback(b, chatID, "wiz:confirm")
	if !strings.Contains(api.last(), "неизвестный город") || !strings.Contains(api.last(), "Шаг 2 из 4") {
		t.Fatalf("исправление города: %q", api.last())
	}
	w, ok := b.getWizard(chatID)
	if !ok || w.step != stepCity || w.draft.DealType != model.DealRent || w.draft.Rooms == nil || *w.draft.Rooms != 1 {
		t.Fatalf("потерян черновик: %+v, %v", w, ok)
	}
	if n, _ := subs.CountForChat(ctx, chatID); n != 0 {
		t.Fatalf("невалидная подписка сохранена: %d", n)
	}
}

func TestParseBudget(t *testing.T) {
	tests := []struct {
		input     string
		min, max  int64
		wantError bool
	}{
		{input: "400", max: 400},
		{input: "300-600", min: 300, max: 600},
		{input: " 300 — 600 ", min: 300, max: 600},
		{input: "от $1 000", min: 1000},
		{input: "до 600", max: 600},
		{input: "любой"},
		{input: "0", wantError: true},
		{input: "600-300", wantError: true},
		{input: "abc", wantError: true},
		{input: "", wantError: true},
	}
	for _, tt := range tests {
		t.Run(tt.input, func(t *testing.T) {
			minPrice, maxPrice, err := parseBudget(tt.input)
			if (err != nil) != tt.wantError {
				t.Fatalf("err = %v, wantError %v", err, tt.wantError)
			}
			if err != nil {
				return
			}
			if tt.min == 0 && minPrice != nil || tt.min != 0 && (minPrice == nil || *minPrice != tt.min) {
				t.Errorf("min = %v, want %d", minPrice, tt.min)
			}
			if tt.max == 0 && maxPrice != nil || tt.max != 0 && (maxPrice == nil || *maxPrice != tt.max) {
				t.Errorf("max = %v, want %d", maxPrice, tt.max)
			}
		})
	}
}
