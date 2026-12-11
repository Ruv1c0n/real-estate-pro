package bot

import (
	"context"
	"errors"
	"math"
	"strings"
	"testing"

	"notifier/internal/model"
	"notifier/internal/store"
	"notifier/internal/telegram"
)

// maxCallbackDataLen — предел Telegram на callback_data одной кнопки (байты).
const maxCallbackDataLen = 64

// clickCallback присылает боту нажатие кнопки в личном чате chatID.
func clickCallback(b *Bot, chatID int64, data string) {
	b.handleCallback(context.Background(), telegram.CallbackQuery{
		ID:      "query:" + data,
		Data:    data,
		Message: &telegram.Message{Chat: telegram.Chat{ID: chatID, Type: telegram.ChatPrivate}},
	})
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

func hasButton(keyboard *telegram.InlineKeyboardMarkup, text string) bool {
	if keyboard == nil {
		return false
	}
	for _, row := range keyboard.InlineKeyboard {
		for _, button := range row {
			if button.Text == text {
				return true
			}
		}
	}
	return false
}

// buttonFrom находит в клавиатуре кнопку с данным текстом.
func buttonFrom(t *testing.T, keyboard *telegram.InlineKeyboardMarkup, text string) telegram.InlineKeyboardButton {
	t.Helper()
	if keyboard != nil {
		for _, row := range keyboard.InlineKeyboard {
			for _, button := range row {
				if button.Text == text {
					return button
				}
			}
		}
	}
	t.Fatalf("в клавиатуре нет кнопки %q: %+v", text, keyboard)
	return telegram.InlineKeyboardButton{}
}

// clickOn нажимает кнопку с данным текстом в заданной клавиатуре:
// callback_data берётся из самой кнопки, как при нажатии в Telegram.
func clickOn(t *testing.T, b *Bot, chatID int64, keyboard *telegram.InlineKeyboardMarkup, text string) {
	t.Helper()
	clickCallback(b, chatID, buttonFrom(t, keyboard, text).CallbackData)
}

// click нажимает кнопку в последней показанной клавиатуре.
func click(t *testing.T, b *Bot, api *fakeAPI, chatID int64, text string) {
	t.Helper()
	clickOn(t, b, chatID, api.lastKeyboard(), text)
}

// reachConfirm проходит от /subscribe до подтверждения: тип сделки deal,
// остальные фильтры пропущены.
func reachConfirm(t *testing.T, b *Bot, api *fakeAPI, chatID int64, deal string) {
	t.Helper()
	b.handle(context.Background(), chatID, "/subscribe")
	click(t, b, api, chatID, deal)
	click(t, b, api, chatID, "Пропустить")
	click(t, b, api, chatID, "Любое")
	click(t, b, api, chatID, "Любой бюджет")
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
	if !strings.Contains(api.last(), "Шаг 1 из 4") || !hasButton(api.lastKeyboard(), "Аренда") {
		t.Fatalf("первый шаг: %q %+v", api.last(), api.lastKeyboard())
	}
	click(t, b, api, chatID, "Аренда")
	if !strings.Contains(api.last(), "Шаг 2 из 4") {
		t.Fatalf("после типа сделки: %q", api.last())
	}
	b.handle(ctx, chatID, "Минск")
	if !strings.Contains(api.last(), "Шаг 3 из 4") {
		t.Fatalf("после города: %q", api.last())
	}
	click(t, b, api, chatID, "1")
	if !strings.Contains(api.last(), "Шаг 4 из 4") || !hasButton(api.lastKeyboard(), "$300–600") {
		t.Fatalf("шаг бюджета: %q %+v", api.last(), api.lastKeyboard())
	}
	b.handle(ctx, chatID, "300-600")
	for _, want := range []string{"аренда", "Минск", "1-к", "от $300", "до $600"} {
		if !strings.Contains(api.last(), want) {
			t.Errorf("в подтверждении нет %q: %q", want, api.last())
		}
	}
	click(t, b, api, chatID, "Подтвердить")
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
	if len(api.answers) != 3 {
		t.Fatalf("подтверждено callback-запросов %d, want 3", len(api.answers))
	}
}

func TestWizardBackRestartAndCancel(t *testing.T) {
	b, api, subs := newTestBot(stubValidator{})
	ctx := context.Background()
	chatID := int64(10)

	b.handle(ctx, chatID, "/subscribe")
	click(t, b, api, chatID, "Покупка")
	click(t, b, api, chatID, "Назад")
	if !strings.Contains(api.last(), "Шаг 1 из 4") {
		t.Fatalf("возврат к типу сделки: %q", api.last())
	}
	click(t, b, api, chatID, "Аренда")
	b.handle(ctx, chatID, "Minsk")
	click(t, b, api, chatID, "Студия")
	click(t, b, api, chatID, "Назад")
	if !strings.Contains(api.last(), "Шаг 3 из 4") {
		t.Fatalf("возврат к комнатам: %q", api.last())
	}
	click(t, b, api, chatID, "2")
	click(t, b, api, chatID, "$300–600")
	click(t, b, api, chatID, "Заполнить заново")
	w, ok := b.getWizard(chatID)
	if !ok || w.step != stepDeal || Describe(w.draft) != "" {
		t.Fatalf("сброс мастера: %+v, %v", w, ok)
	}
	click(t, b, api, chatID, "Отмена")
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
	click(t, b, api, chatID, "Аренда")
	click(t, b, api, chatID, "Пропустить")
	click(t, b, api, chatID, "Любое")
	for _, input := range []string{"abc", "-5", "600-300"} {
		b.handle(ctx, chatID, input)
		w, ok := b.getWizard(chatID)
		if !ok || w.step != stepPrice || w.draft.DealType != model.DealRent {
			t.Fatalf("%q потерял состояние: %+v, %v", input, w, ok)
		}
	}
	b.handle(ctx, chatID, "от 300")
	if !strings.Contains(api.last(), "от $300") || !hasButton(api.lastKeyboard(), "Подтвердить") {
		t.Fatalf("ручной бюджет: %q", api.last())
	}
}

func TestWizardRequiresAtLeastOneFilter(t *testing.T) {
	b, api, subs := newTestBot(stubValidator{})
	ctx := context.Background()
	chatID := int64(10)

	b.handle(ctx, chatID, "/subscribe")
	click(t, b, api, chatID, "Любой вариант")
	click(t, b, api, chatID, "Пропустить")
	click(t, b, api, chatID, "Любое")
	click(t, b, api, chatID, "Любой бюджет")
	click(t, b, api, chatID, "Подтвердить")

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
	dealKeyboard := api.lastKeyboard()
	clickOn(t, b, chatID, dealKeyboard, "Аренда")
	clickOn(t, b, chatID, dealKeyboard, "Покупка")
	if !strings.Contains(api.last(), "Шаг 2 из 4") {
		t.Fatalf("устаревшая кнопка: %q", api.last())
	}
	b.handle(ctx, chatID, "Minsk")
	if !strings.Contains(api.last(), "Шаг 3 из 4") {
		t.Fatalf("текущий черновик потерян: %q", api.last())
	}
}

// TestStaleConfirmDoesNotSubmitAnotherDraft — сценарий из ревью #178: черновик
// аренды доведён до подтверждения, мастер отменён, начат черновик покупки.
// «Подтвердить» в старом сообщении не должен создавать подписку и менять
// текущий черновик.
func TestStaleConfirmDoesNotSubmitAnotherDraft(t *testing.T) {
	b, api, subs := newTestBot(stubValidator{})
	ctx := context.Background()
	chatID := int64(10)

	reachConfirm(t, b, api, chatID, "Аренда")
	staleConfirm := api.lastKeyboard()
	b.handle(ctx, chatID, "/cancel")

	reachConfirm(t, b, api, chatID, "Покупка")
	clickOn(t, b, chatID, staleConfirm, "Подтвердить")

	if n, _ := subs.CountForChat(ctx, chatID); n != 0 {
		t.Fatalf("устаревшая кнопка создала подписку: %d", n)
	}
	w, ok := b.getWizard(chatID)
	if !ok || w.step != stepConfirm || w.draft.DealType != model.DealSale {
		t.Fatalf("текущий черновик потерян: %+v, %v", w, ok)
	}
	if !strings.Contains(api.last(), "Продолжите с текущего шага") {
		t.Fatalf("ответ на устаревшую кнопку: %q", api.last())
	}

	click(t, b, api, chatID, "Подтвердить")
	got, err := subs.ByChat(ctx, chatID)
	if err != nil || len(got) != 1 || got[0].DealType != model.DealSale {
		t.Fatalf("после подтверждения текущего черновика: %+v, %v", got, err)
	}
}

// TestStaleCancelDoesNotCancelAnotherDraft — «Отмена» из сообщения прежнего
// черновика не отменяет текущий.
func TestStaleCancelDoesNotCancelAnotherDraft(t *testing.T) {
	b, api, _ := newTestBot(stubValidator{})
	ctx := context.Background()
	chatID := int64(10)

	b.handle(ctx, chatID, "/subscribe")
	staleDeal := api.lastKeyboard()
	b.handle(ctx, chatID, "/subscribe")
	click(t, b, api, chatID, "Покупка")

	clickOn(t, b, chatID, staleDeal, "Отмена")

	w, ok := b.getWizard(chatID)
	if !ok || w.step != stepCity || w.draft.DealType != model.DealSale {
		t.Fatalf("прошлый черновик отменил текущий: %+v, %v", w, ok)
	}
}

// TestStaleRestartDoesNotResetAnotherDraft — «Заполнить заново» из сообщения
// прежнего черновика не сбрасывает текущий.
func TestStaleRestartDoesNotResetAnotherDraft(t *testing.T) {
	b, api, _ := newTestBot(stubValidator{})
	ctx := context.Background()
	chatID := int64(10)

	reachConfirm(t, b, api, chatID, "Покупка")
	staleConfirm := api.lastKeyboard()
	b.handle(ctx, chatID, "/cancel")

	reachConfirm(t, b, api, chatID, "Аренда")
	clickOn(t, b, chatID, staleConfirm, "Заполнить заново")

	w, ok := b.getWizard(chatID)
	if !ok || w.step != stepConfirm || w.draft.DealType != model.DealRent {
		t.Fatalf("прошлый черновик сбросил текущий: %+v, %v", w, ok)
	}
}

// TestButtonsOfLeftStepAreStale — «Назад» возвращает черновик на прежний шаг,
// но это новая версия шага: кнопки из прежнего сообщения этого шага больше
// не действуют.
func TestButtonsOfLeftStepAreStale(t *testing.T) {
	b, api, _ := newTestBot(stubValidator{})
	ctx := context.Background()
	chatID := int64(10)

	b.handle(ctx, chatID, "/subscribe")
	click(t, b, api, chatID, "Аренда")
	click(t, b, api, chatID, "Пропустить")
	click(t, b, api, chatID, "Любое")
	leftPrice := api.lastKeyboard()
	clickOn(t, b, chatID, leftPrice, "$300–600")
	click(t, b, api, chatID, "Назад")
	if !strings.Contains(api.last(), "Шаг 4 из 4") {
		t.Fatalf("возврат к бюджету: %q", api.last())
	}

	clickOn(t, b, chatID, leftPrice, "$600–1000")

	w, ok := b.getWizard(chatID)
	if !ok || w.step != stepPrice || w.draft.MinPriceUSD == nil || *w.draft.MinPriceUSD != 300 || w.draft.MaxPriceUSD == nil || *w.draft.MaxPriceUSD != 600 {
		t.Fatalf("кнопка из прежнего сообщения шага изменила черновик: %+v, %v", w, ok)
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
	if !hasButton(api.lastKeyboard(), "Удалить #1") || !hasButton(api.lastKeyboard(), "Удалить #2") {
		t.Fatalf("в списке нет кнопок удаления: %+v", api.lastKeyboard())
	}
	click(t, b, api, chatID, "Удалить #1")
	if !strings.Contains(api.last(), "Удалить подписку #1?") {
		t.Fatalf("нет подтверждения: %q", api.last())
	}
	if n, _ := subs.CountForChat(ctx, chatID); n != 2 {
		t.Fatalf("подписка удалена до подтверждения: %d", n)
	}
	click(t, b, api, chatID, "Да, удалить")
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
	click(t, b, api, chatID, "Аренда")
	b.handle(ctx, chatID, "Unknown")
	click(t, b, api, chatID, "1")
	click(t, b, api, chatID, "$300–600")
	click(t, b, api, chatID, "Подтвердить")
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

// messageUpdate и callbackUpdate собирают обновление из чата chat — то, что
// Bot.Run получает от getUpdates.
func messageUpdate(chat telegram.Chat, text string) telegram.Update {
	return telegram.Update{Message: &telegram.Message{Chat: chat, Text: text}}
}

func callbackUpdate(chat telegram.Chat, data string) telegram.Update {
	return telegram.Update{CallbackQuery: &telegram.CallbackQuery{
		ID:      "query:" + data,
		Data:    data,
		Message: &telegram.Message{Chat: chat},
	}}
}

// TestPrivateChatUpdateIsHandled — обновления из личного чата проходят гейт
// целиком: и команды, и нажатия кнопок.
func TestPrivateChatUpdateIsHandled(t *testing.T) {
	b, api, _ := newTestBot(stubValidator{})
	chat := telegram.Chat{ID: 10, Type: telegram.ChatPrivate}

	b.handleUpdate(context.Background(), messageUpdate(chat, "/subscribe"))
	rent := buttonFrom(t, api.lastKeyboard(), "Аренда")
	b.handleUpdate(context.Background(), callbackUpdate(chat, rent.CallbackData))
	if !strings.Contains(api.last(), "Шаг 2 из 4") {
		t.Fatalf("кнопка из личного чата: %q", api.last())
	}
	b.handleUpdate(context.Background(), messageUpdate(chat, "Minsk"))
	if !strings.Contains(api.last(), "Шаг 3 из 4") {
		t.Fatalf("сообщение из личного чата: %q", api.last())
	}
}

// TestNonPrivateChatCannotChangeState — подписки и черновик мастера привязаны
// к chat_id, в группе они общие для всех участников. Команды и нажатия кнопок
// не из личного чата (group, supergroup, channel, неизвестный тип) не меняют
// состояние: на команду бота бот отвечает подсказкой, на нажатие кнопки —
// всплывающей подсказкой, остальное игнорирует.
func TestNonPrivateChatCannotChangeState(t *testing.T) {
	chats := []struct{ name, chatType string }{
		{name: "group", chatType: "group"},
		{name: "supergroup", chatType: "supergroup"},
		{name: "channel", chatType: "channel"},
		{name: "unknown type", chatType: ""},
	}
	for _, tt := range chats {
		t.Run(tt.name, func(t *testing.T) {
			api := &fakeAPI{}
			rec := &recordingStore{Store: store.NewMemory()}
			b := New(api, rec, stubValidator{})
			ctx := context.Background()
			chat := telegram.Chat{ID: -10020, Type: tt.chatType}
			// Состояние чата с тем же id, каким оно могло стать до запрета групп:
			// подписка и мастер на шаге города, где его меняют и текст, и кнопки.
			b.handle(ctx, chat.ID, "/subscribe city=Minsk")
			b.handle(ctx, chat.ID, "/subscribe")
			click(t, b, api, chat.ID, "Аренда")
			before, _ := b.getWizard(chat.ID)
			cityKeyboard := api.lastKeyboard()
			sentBefore, answeredBefore := len(api.messages()), len(api.callbackTexts())

			commands := []string{"/start", "/help", "/menu", "/subscribe", "/list", "/unsubscribe 1", "/stop", "/cancel"}
			buttons := []string{"sub:new", "sub:list", "sub:del:1", "sub:delok:1", "menu:main", "wiz:cancel",
				buttonFrom(t, cityKeyboard, "Пропустить").CallbackData,
				buttonFrom(t, cityKeyboard, "Назад").CallbackData,
				buttonFrom(t, cityKeyboard, "Отмена").CallbackData}
			for _, cmd := range commands {
				b.handleUpdate(ctx, messageUpdate(chat, cmd))
			}
			// «Minsk» в личном чате заполнил бы город; остальное — не команды бота.
			for _, text := range []string{"Minsk", "Привет", "/poll", "/weather@other_bot"} {
				b.handleUpdate(ctx, messageUpdate(chat, text))
			}
			for _, data := range buttons {
				b.handleUpdate(ctx, callbackUpdate(chat, data))
			}

			if n, _ := rec.CountForChat(ctx, chat.ID); n != 1 {
				t.Errorf("подписки чата изменены: %d, want 1", n)
			}
			if len(rec.ensured) != 0 || len(rec.deleted) != 0 {
				t.Errorf("пользователь чата затронут: ensured %v, deleted %v", rec.ensured, rec.deleted)
			}
			if w, ok := b.getWizard(chat.ID); !ok || w.id != before.id || w.version != before.version || w.step != stepCity || w.draft.City != "" {
				t.Errorf("черновик чата изменён: %+v, %v (было %+v)", w, ok, before)
			}
			replies := api.messages()[sentBefore:]
			if len(replies) != len(commands) {
				t.Errorf("ответов %d, want %d (по одному на команду бота): %q", len(replies), len(commands), replies)
			}
			for _, reply := range replies {
				if reply != msgNonPrivateChat {
					t.Errorf("ответ в не-личный чат: %q", reply)
				}
			}
			answers := api.callbackTexts()[answeredBefore:]
			if len(answers) != len(buttons) {
				t.Errorf("ответов на кнопки %d, want %d: %q", len(answers), len(buttons), answers)
			}
			for _, answer := range answers {
				if answer != msgNonPrivateChat {
					t.Errorf("ответ на кнопку из не-личного чата: %q", answer)
				}
			}
		})
	}
}

// TestBotCommandsAreHandled — список команд для подсказки вне личного чата не
// расходится с обработчиком: каждую команду из него бот понимает в личном чате.
func TestBotCommandsAreHandled(t *testing.T) {
	b, api, _ := newTestBot(stubValidator{})
	for cmd := range botCommands {
		b.handle(context.Background(), 10, cmd)
		if strings.Contains(api.last(), "Не знаю такую команду") {
			t.Errorf("команда %s из botCommands не обрабатывается", cmd)
		}
	}
}

// TestCallbackWithoutMessageIsIgnored — по нажатию кнопки без сообщения не
// определить чат: бот только закрывает нажатие, состояние не меняет.
func TestCallbackWithoutMessageIsIgnored(t *testing.T) {
	b, api, _ := newTestBot(stubValidator{})

	b.handleUpdate(context.Background(), telegram.Update{CallbackQuery: &telegram.CallbackQuery{ID: "query-1", Data: "sub:new"}})

	if len(api.messages()) != 0 {
		t.Errorf("бот отправил сообщения по нажатию без чата: %q", api.messages())
	}
	if _, ok := b.getWizard(10); ok {
		t.Error("нажатие без чата создало черновик")
	}
	if answers := api.callbackTexts(); len(answers) != 1 || answers[0] != "" {
		t.Errorf("ответы на нажатие: %q, want один пустой", answers)
	}
}

// TestUnboundWizardButtonsAreStale — кнопки прежнего формата (без привязки к
// черновику; могли остаться в сообщениях до обновления бота) ничего не меняют.
func TestUnboundWizardButtonsAreStale(t *testing.T) {
	b, api, subs := newTestBot(stubValidator{})
	ctx := context.Background()
	chatID := int64(10)

	reachConfirm(t, b, api, chatID, "Аренда")
	clickCallback(b, chatID, "wiz:confirm")
	clickCallback(b, chatID, "wiz:cancel")
	clickCallback(b, chatID, "wiz:deal:sale")

	if n, _ := subs.CountForChat(ctx, chatID); n != 0 {
		t.Fatalf("кнопка без привязки создала подписку: %d", n)
	}
	if w, ok := b.getWizard(chatID); !ok || w.step != stepConfirm || w.draft.DealType != model.DealRent {
		t.Fatalf("кнопка без привязки изменила черновик: %+v, %v", w, ok)
	}
}

// TestWizardIDsDoNotRepeatAfterRestart — кнопки переживают перезапуск сервиса
// (они остаются в сообщениях), а состояние мастера — нет. Если новый экземпляр
// бота выдаёт черновику тот же номер, «Подтвердить» из сообщения до
// перезапуска подтверждает уже другой черновик.
func TestWizardIDsDoNotRepeatAfterRestart(t *testing.T) {
	b, api, subs := newTestBot(stubValidator{})
	ctx := context.Background()
	chatID := int64(10)

	reachConfirm(t, b, api, chatID, "Аренда")
	oldConfirm := api.lastKeyboard()

	restartedAPI := &fakeAPI{}
	restarted := New(restartedAPI, subs, stubValidator{})
	reachConfirm(t, restarted, restartedAPI, chatID, "Покупка")
	clickOn(t, restarted, chatID, oldConfirm, "Подтвердить")

	if n, _ := subs.CountForChat(ctx, chatID); n != 0 {
		t.Fatalf("кнопка до перезапуска создала подписку: %d", n)
	}
	if w, ok := restarted.getWizard(chatID); !ok || w.step != stepConfirm || w.draft.DealType != model.DealSale {
		t.Fatalf("текущий черновик потерян: %+v, %v", w, ok)
	}
}

// TestNewWizardIDsArePositiveAndUnique — номера черновиков не повторяются
// внутри процесса и между экземплярами бота.
func TestNewWizardIDsArePositiveAndUnique(t *testing.T) {
	b1, _, _ := newTestBot(stubValidator{})
	b2, _, _ := newTestBot(stubValidator{})
	seen := make(map[int64]bool)
	for i := 0; i < 100; i++ {
		for _, chatID := range []int64{10, 20} {
			for _, b := range []*Bot{b1, b2} {
				id := b.newWizard(chatID).id
				if id <= 0 {
					t.Fatalf("номер черновика %d неположителен", id)
				}
				if seen[id] {
					t.Fatalf("номер черновика %d повторился", id)
				}
				seen[id] = true
			}
		}
	}
}

func TestParseWizardCallback(t *testing.T) {
	tests := []struct {
		data string
		want wizardCallback
	}{
		{data: "wiz:7:3:deal:rent", want: wizardCallback{draftID: 7, version: 3, action: "deal:rent"}},
		{data: "wiz:1:1:cancel", want: wizardCallback{draftID: 1, version: 1, action: "cancel"}},
		{data: "wiz:12:4:price:300:600", want: wizardCallback{draftID: 12, version: 4, action: "price:300:600"}},
		// Прежний формат без привязки и мусор не разбираются.
		{data: "wiz:confirm"},
		{data: "wiz:deal:rent"},
		{data: "wiz:7"},
		{data: "wiz:7:1"},
		{data: "wiz:7:x:cancel"},
		{data: "wiz:-1:1:cancel"},
		{data: "wiz:99999999999999999999:1:cancel"},
		{data: "wiz:0:1:cancel"},
		{data: "wiz:7:0:cancel"},
		{data: "wiz:7:1:"},
		{data: "sub:list"},
		{data: ""},
	}
	for _, tt := range tests {
		t.Run(tt.data, func(t *testing.T) {
			got, ok := parseWizardCallback(tt.data)
			if ok != (tt.want != wizardCallback{}) || ok && got != tt.want {
				t.Errorf("parseWizardCallback(%q) = %+v, %v", tt.data, got, ok)
			}
		})
	}
}

// TestWizardButtonsAreBoundToDraftAndStep — callback_data каждой кнопки мастера
// несёт номер черновика и версию шага и влезает в лимит Telegram.
func TestWizardButtonsAreBoundToDraftAndStep(t *testing.T) {
	// Максимальный номер черновика и четырёхзначная версия шага — худший случай
	// по длине callback_data.
	w := subscriptionWizard{id: math.MaxInt64, version: 9999}
	for _, step := range []wizardStep{stepDeal, stepCity, stepRooms, stepPrice, stepConfirm} {
		w.step = step
		for _, dealType := range []string{model.DealRent, model.DealSale, ""} {
			w.draft.DealType = dealType
			keyboard := wizardKeyboard(w)
			if len(keyboard.InlineKeyboard) == 0 {
				t.Fatalf("шаг %s: пустая клавиатура", step)
			}
			for _, row := range keyboard.InlineKeyboard {
				for _, button := range row {
					a, ok := parseWizardCallback(button.CallbackData)
					if !ok || a.draftID != w.id || a.version != w.version {
						t.Errorf("шаг %s: кнопка %q не привязана к черновику: %q", step, button.Text, button.CallbackData)
					}
					if len(button.CallbackData) > maxCallbackDataLen {
						t.Errorf("шаг %s: callback_data кнопки %q длиннее %d байт: %q", step, button.Text, maxCallbackDataLen, button.CallbackData)
					}
				}
			}
		}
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
