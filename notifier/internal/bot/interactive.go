package bot

import (
	"context"
	"errors"
	"fmt"
	"log"
	"strconv"
	"strings"
	"time"

	"notifier/internal/dicts"
	"notifier/internal/model"
	"notifier/internal/telegram"
)

type wizardStep string

const (
	stepDeal    wizardStep = "deal"
	stepCity    wizardStep = "city"
	stepRooms   wizardStep = "rooms"
	stepPrice   wizardStep = "price"
	stepConfirm wizardStep = "confirm"
	wizardTTL              = 30 * time.Minute
)

type subscriptionWizard struct {
	step      wizardStep
	draft     model.Subscription
	updatedAt time.Time
}

type createFailure int

const (
	createOK createFailure = iota
	createLimit
	createValidation
	createUnavailable
)

func inlineButton(text, data string) telegram.InlineKeyboardButton {
	return telegram.InlineKeyboardButton{Text: text, CallbackData: data}
}

func inlineKeyboard(rows ...[]telegram.InlineKeyboardButton) *telegram.InlineKeyboardMarkup {
	return &telegram.InlineKeyboardMarkup{InlineKeyboard: rows}
}

func mainMenuKeyboard() *telegram.InlineKeyboardMarkup {
	return inlineKeyboard(
		[]telegram.InlineKeyboardButton{inlineButton("Новая подписка", "sub:new"), inlineButton("Мои подписки", "sub:list")},
		[]telegram.InlineKeyboardButton{inlineButton("Помощь", "menu:help")},
	)
}

func subscriptionActionsKeyboard() *telegram.InlineKeyboardMarkup {
	return inlineKeyboard(
		[]telegram.InlineKeyboardButton{inlineButton("Новая подписка", "sub:new"), inlineButton("Мои подписки", "sub:list")},
		[]telegram.InlineKeyboardButton{inlineButton("Главное меню", "menu:main")},
	)
}

func cancelRow() []telegram.InlineKeyboardButton {
	return []telegram.InlineKeyboardButton{inlineButton("Отмена", "wiz:cancel")}
}

func backCancelRow() []telegram.InlineKeyboardButton {
	return []telegram.InlineKeyboardButton{inlineButton("Назад", "wiz:back"), inlineButton("Отмена", "wiz:cancel")}
}

func wizardKeyboard(w subscriptionWizard) *telegram.InlineKeyboardMarkup {
	switch w.step {
	case stepDeal:
		return inlineKeyboard(
			[]telegram.InlineKeyboardButton{inlineButton("Аренда", "wiz:deal:rent"), inlineButton("Покупка", "wiz:deal:sale")},
			[]telegram.InlineKeyboardButton{inlineButton("Любой вариант", "wiz:deal:any")},
			cancelRow(),
		)
	case stepCity:
		return inlineKeyboard(
			[]telegram.InlineKeyboardButton{inlineButton("Пропустить", "wiz:city:skip")},
			backCancelRow(),
		)
	case stepRooms:
		return inlineKeyboard(
			[]telegram.InlineKeyboardButton{inlineButton("Студия", "wiz:rooms:0"), inlineButton("1", "wiz:rooms:1"), inlineButton("2", "wiz:rooms:2")},
			[]telegram.InlineKeyboardButton{inlineButton("3", "wiz:rooms:3"), inlineButton("4", "wiz:rooms:4"), inlineButton("Любое", "wiz:rooms:any")},
			backCancelRow(),
		)
	case stepPrice:
		presets := pricePresets(w.draft.DealType)
		rows := make([][]telegram.InlineKeyboardButton, 0, 4)
		for i := 0; i < len(presets); i += 2 {
			row := []telegram.InlineKeyboardButton{inlineButton(presets[i].label, priceCallback(presets[i]))}
			if i+1 < len(presets) {
				row = append(row, inlineButton(presets[i+1].label, priceCallback(presets[i+1])))
			}
			rows = append(rows, row)
		}
		rows = append(rows,
			[]telegram.InlineKeyboardButton{inlineButton("Любой бюджет", "wiz:price:any")},
			backCancelRow(),
		)
		return inlineKeyboard(rows...)
	case stepConfirm:
		return inlineKeyboard(
			[]telegram.InlineKeyboardButton{inlineButton("Подтвердить", "wiz:confirm")},
			[]telegram.InlineKeyboardButton{inlineButton("Заполнить заново", "wiz:restart")},
			backCancelRow(),
		)
	default:
		return mainMenuKeyboard()
	}
}

type pricePreset struct {
	label    string
	min, max int64
}

func pricePresets(dealType string) []pricePreset {
	if dealType == model.DealSale {
		return []pricePreset{
			{label: "До $50 000", max: 50000},
			{label: "$50 000–100 000", min: 50000, max: 100000},
			{label: "$100 000–200 000", min: 100000, max: 200000},
			{label: "От $200 000", min: 200000},
		}
	}
	return []pricePreset{
		{label: "До $300", max: 300},
		{label: "$300–600", min: 300, max: 600},
		{label: "$600–1000", min: 600, max: 1000},
		{label: "От $1000", min: 1000},
	}
}

func priceCallback(p pricePreset) string {
	return fmt.Sprintf("wiz:price:%d:%d", p.min, p.max)
}

func wizardPrompt(w subscriptionWizard) string {
	switch w.step {
	case stepDeal:
		return "Шаг 1 из 4. Что вас интересует?"
	case stepCity:
		return "Шаг 2 из 4. Укажите город.\n\nНапишите название, например «Минск», или пропустите этот фильтр."
	case stepRooms:
		return "Шаг 3 из 4. Сколько комнат нужно?"
	case stepPrice:
		return "Шаг 4 из 4. Выберите бюджет в USD.\n\nМожно отправить одно число (максимум), диапазон «300-600», «от 300» или «до 600»."
	case stepConfirm:
		return "Проверьте фильтры:\n\n" + Describe(w.draft) + "\n\nСоздать подписку?"
	default:
		return helpText
	}
}

func (b *Bot) showWizard(ctx context.Context, chatID int64, w subscriptionWizard, prefix string) {
	text := wizardPrompt(w)
	if prefix != "" {
		text = prefix + "\n\n" + text
	}
	b.sendKeyboard(ctx, chatID, text, wizardKeyboard(w))
}

func (b *Bot) startWizard(ctx context.Context, chatID int64) {
	n, err := b.subs.CountForChat(ctx, chatID)
	if err != nil {
		log.Printf("bot: count subscriptions (chat %d): %v", chatID, err)
		b.send(ctx, chatID, msgUnavailable)
		return
	}
	if n >= MaxSubscriptionsPerUser {
		b.sendKeyboard(ctx, chatID, fmt.Sprintf("У вас уже %d подписок — это максимум. Удалите лишнюю перед созданием новой.", MaxSubscriptionsPerUser), subscriptionActionsKeyboard())
		return
	}
	w := subscriptionWizard{step: stepDeal, updatedAt: time.Now()}
	b.putWizard(chatID, w)
	b.showWizard(ctx, chatID, w, "")
}

func (b *Bot) putWizard(chatID int64, w subscriptionWizard) {
	w.updatedAt = time.Now()
	b.wizardMu.Lock()
	if b.wizards == nil {
		b.wizards = make(map[int64]*subscriptionWizard)
	}
	b.wizards[chatID] = &w
	b.wizardMu.Unlock()
}

func (b *Bot) getWizard(chatID int64) (subscriptionWizard, bool) {
	b.wizardMu.Lock()
	defer b.wizardMu.Unlock()
	w, ok := b.wizards[chatID]
	if !ok {
		return subscriptionWizard{}, false
	}
	if time.Since(w.updatedAt) > wizardTTL {
		delete(b.wizards, chatID)
		return subscriptionWizard{}, false
	}
	return *w, true
}

func (b *Bot) updateWizard(chatID int64, expected wizardStep, update func(*subscriptionWizard)) (subscriptionWizard, bool) {
	b.wizardMu.Lock()
	defer b.wizardMu.Unlock()
	w, ok := b.wizards[chatID]
	if !ok {
		return subscriptionWizard{}, false
	}
	if time.Since(w.updatedAt) > wizardTTL {
		delete(b.wizards, chatID)
		return subscriptionWizard{}, false
	}
	if w.step != expected {
		return subscriptionWizard{}, false
	}
	update(w)
	w.updatedAt = time.Now()
	return *w, true
}

func (b *Bot) clearWizard(chatID int64) {
	b.wizardMu.Lock()
	delete(b.wizards, chatID)
	b.wizardMu.Unlock()
}

func (b *Bot) resumeWizard(ctx context.Context, chatID int64) {
	w, ok := b.getWizard(chatID)
	if !ok {
		b.clearWizard(chatID)
		b.sendKeyboard(ctx, chatID, "Создание подписки не активно. Начните заново.", mainMenuKeyboard())
		return
	}
	b.showWizard(ctx, chatID, w, "Этот шаг уже не актуален. Продолжите с текущего шага.")
}

func (b *Bot) handleWizardText(ctx context.Context, chatID int64, text string) {
	w, ok := b.getWizard(chatID)
	if !ok {
		b.sendKeyboard(ctx, chatID, "Выберите действие.", mainMenuKeyboard())
		return
	}
	switch w.step {
	case stepCity:
		city := strings.TrimSpace(text)
		if city == "" {
			b.showWizard(ctx, chatID, w, "Название города не должно быть пустым.")
			return
		}
		updated, ok := b.updateWizard(chatID, stepCity, func(w *subscriptionWizard) {
			w.draft.City = city
			w.draft.Country = ""
			w.step = stepRooms
		})
		if !ok {
			b.resumeWizard(ctx, chatID)
			return
		}
		b.showWizard(ctx, chatID, updated, "")
	case stepPrice:
		minPrice, maxPrice, err := parseBudget(text)
		if err != nil {
			b.showWizard(ctx, chatID, w, err.Error())
			return
		}
		updated, ok := b.updateWizard(chatID, stepPrice, func(w *subscriptionWizard) {
			w.draft.MinPriceUSD = minPrice
			w.draft.MaxPriceUSD = maxPrice
			w.step = stepConfirm
		})
		if !ok {
			b.resumeWizard(ctx, chatID)
			return
		}
		b.showWizard(ctx, chatID, updated, "")
	default:
		b.showWizard(ctx, chatID, w, "Выберите вариант кнопкой ниже.")
	}
}

func parseBudget(text string) (*int64, *int64, error) {
	normalized := strings.ToLower(strings.TrimSpace(text))
	switch normalized {
	case "любой", "любой бюджет", "пропустить", "any":
		return nil, nil, nil
	}
	normalized = strings.NewReplacer(" ", "", "\u00a0", "", "$", "", "—", "-", "–", "-").Replace(normalized)
	if normalized == "" {
		return nil, nil, errors.New("Укажите бюджет числом или выберите вариант кнопкой.")
	}
	if value, ok := strings.CutPrefix(normalized, "от"); ok {
		minPrice, err := positivePrice(value)
		if err != nil {
			return nil, nil, err
		}
		return model.Int64Ptr(minPrice), nil, nil
	}
	if value, ok := strings.CutPrefix(normalized, "до"); ok {
		maxPrice, err := positivePrice(value)
		if err != nil {
			return nil, nil, err
		}
		return nil, model.Int64Ptr(maxPrice), nil
	}
	if strings.Contains(normalized, "-") {
		parts := strings.Split(normalized, "-")
		if len(parts) != 2 {
			return nil, nil, errors.New("Не понял диапазон. Пример: 300-600.")
		}
		minPrice, err := positivePrice(parts[0])
		if err != nil {
			return nil, nil, err
		}
		maxPrice, err := positivePrice(parts[1])
		if err != nil {
			return nil, nil, err
		}
		if minPrice > maxPrice {
			return nil, nil, errors.New("Минимальная цена больше максимальной. Пример: 300-600.")
		}
		return model.Int64Ptr(minPrice), model.Int64Ptr(maxPrice), nil
	}
	maxPrice, err := positivePrice(normalized)
	if err != nil {
		return nil, nil, err
	}
	return nil, model.Int64Ptr(maxPrice), nil
}

func positivePrice(value string) (int64, error) {
	n, err := strconv.ParseInt(value, 10, 64)
	if err != nil || n <= 0 {
		return 0, errors.New("Цена должна быть положительным целым числом в USD. Пример: 600.")
	}
	return n, nil
}

func (b *Bot) handleCallback(ctx context.Context, query telegram.CallbackQuery) {
	if query.ID != "" {
		if err := b.api.AnswerCallbackQuery(ctx, query.ID, ""); err != nil {
			log.Printf("telegram answer callback %s: %v", query.ID, err)
		}
	}
	if query.Message == nil {
		return
	}
	chatID := query.Message.Chat.ID
	data := query.Data

	switch data {
	case "menu:main":
		b.clearWizard(chatID)
		b.sendKeyboard(ctx, chatID, helpText, mainMenuKeyboard())
		return
	case "menu:help":
		b.clearWizard(chatID)
		b.sendKeyboard(ctx, chatID, helpText, mainMenuKeyboard())
		return
	case "sub:new":
		b.clearWizard(chatID)
		b.startWizard(ctx, chatID)
		return
	case "sub:list":
		b.clearWizard(chatID)
		b.sendList(ctx, chatID)
		return
	}

	if id, ok := callbackSubscriptionID(data, "sub:del:"); ok {
		b.clearWizard(chatID)
		b.sendKeyboard(ctx, chatID, fmt.Sprintf("Удалить подписку #%d?", id), inlineKeyboard(
			[]telegram.InlineKeyboardButton{inlineButton("Да, удалить", fmt.Sprintf("sub:delok:%d", id))},
			[]telegram.InlineKeyboardButton{inlineButton("Оставить", "sub:list")},
		))
		return
	}
	if id, ok := callbackSubscriptionID(data, "sub:delok:"); ok {
		b.clearWizard(chatID)
		reply := b.unsubscribe(ctx, chatID, []string{strconv.FormatInt(id, 10)})
		listText, keyboard := b.listView(ctx, chatID)
		b.sendKeyboard(ctx, chatID, reply+"\n\n"+listText, keyboard)
		return
	}
	if strings.HasPrefix(data, "wiz:") {
		b.handleWizardCallback(ctx, chatID, data)
		return
	}
	b.sendKeyboard(ctx, chatID, "Эта кнопка устарела. Выберите действие заново.", mainMenuKeyboard())
}

func callbackSubscriptionID(data, prefix string) (int64, bool) {
	if !strings.HasPrefix(data, prefix) {
		return 0, false
	}
	id, err := strconv.ParseInt(strings.TrimPrefix(data, prefix), 10, 64)
	return id, err == nil && id > 0
}

func (b *Bot) handleWizardCallback(ctx context.Context, chatID int64, data string) {
	if data == "wiz:cancel" {
		b.clearWizard(chatID)
		b.sendKeyboard(ctx, chatID, "Создание подписки отменено.", mainMenuKeyboard())
		return
	}
	if data == "wiz:restart" {
		w := subscriptionWizard{step: stepDeal}
		b.putWizard(chatID, w)
		b.showWizard(ctx, chatID, w, "")
		return
	}
	if data == "wiz:back" {
		w, ok := b.getWizard(chatID)
		if !ok {
			b.resumeWizard(ctx, chatID)
			return
		}
		previous := map[wizardStep]wizardStep{
			stepCity: stepDeal, stepRooms: stepCity, stepPrice: stepRooms, stepConfirm: stepPrice,
		}[w.step]
		if previous == "" {
			b.showWizard(ctx, chatID, w, "Это первый шаг.")
			return
		}
		updated, ok := b.updateWizard(chatID, w.step, func(w *subscriptionWizard) { w.step = previous })
		if !ok {
			b.resumeWizard(ctx, chatID)
			return
		}
		b.showWizard(ctx, chatID, updated, "")
		return
	}
	if data == "wiz:confirm" {
		b.confirmWizard(ctx, chatID)
		return
	}

	if value, ok := strings.CutPrefix(data, "wiz:deal:"); ok {
		dealType := ""
		switch value {
		case "rent":
			dealType = model.DealRent
		case "sale":
			dealType = model.DealSale
		case "any":
		default:
			b.resumeWizard(ctx, chatID)
			return
		}
		updated, ok := b.updateWizard(chatID, stepDeal, func(w *subscriptionWizard) {
			w.draft.DealType = dealType
			w.step = stepCity
		})
		if !ok {
			b.resumeWizard(ctx, chatID)
			return
		}
		b.showWizard(ctx, chatID, updated, "")
		return
	}

	if data == "wiz:city:skip" {
		updated, ok := b.updateWizard(chatID, stepCity, func(w *subscriptionWizard) {
			w.draft.Country = ""
			w.draft.City = ""
			w.step = stepRooms
		})
		if !ok {
			b.resumeWizard(ctx, chatID)
			return
		}
		b.showWizard(ctx, chatID, updated, "")
		return
	}

	if value, ok := strings.CutPrefix(data, "wiz:rooms:"); ok {
		var rooms *int
		if value != "any" {
			n, err := strconv.Atoi(value)
			if err != nil || n < 0 || n > 4 {
				b.resumeWizard(ctx, chatID)
				return
			}
			rooms = model.IntPtr(n)
		}
		updated, ok := b.updateWizard(chatID, stepRooms, func(w *subscriptionWizard) {
			w.draft.Rooms = rooms
			w.step = stepPrice
		})
		if !ok {
			b.resumeWizard(ctx, chatID)
			return
		}
		b.showWizard(ctx, chatID, updated, "")
		return
	}

	if data == "wiz:price:any" {
		updated, ok := b.updateWizard(chatID, stepPrice, func(w *subscriptionWizard) {
			w.draft.MinPriceUSD = nil
			w.draft.MaxPriceUSD = nil
			w.step = stepConfirm
		})
		if !ok {
			b.resumeWizard(ctx, chatID)
			return
		}
		b.showWizard(ctx, chatID, updated, "")
		return
	}

	if value, ok := strings.CutPrefix(data, "wiz:price:"); ok {
		parts := strings.Split(value, ":")
		if len(parts) != 2 {
			b.resumeWizard(ctx, chatID)
			return
		}
		minPrice, minErr := strconv.ParseInt(parts[0], 10, 64)
		maxPrice, maxErr := strconv.ParseInt(parts[1], 10, 64)
		if minErr != nil || maxErr != nil || minPrice < 0 || maxPrice < 0 || minPrice > 0 && maxPrice > 0 && minPrice > maxPrice || minPrice == 0 && maxPrice == 0 {
			b.resumeWizard(ctx, chatID)
			return
		}
		updated, ok := b.updateWizard(chatID, stepPrice, func(w *subscriptionWizard) {
			w.draft.MinPriceUSD = nil
			w.draft.MaxPriceUSD = nil
			if minPrice > 0 {
				w.draft.MinPriceUSD = model.Int64Ptr(minPrice)
			}
			if maxPrice > 0 {
				w.draft.MaxPriceUSD = model.Int64Ptr(maxPrice)
			}
			w.step = stepConfirm
		})
		if !ok {
			b.resumeWizard(ctx, chatID)
			return
		}
		b.showWizard(ctx, chatID, updated, "")
		return
	}

	b.resumeWizard(ctx, chatID)
}

func (b *Bot) confirmWizard(ctx context.Context, chatID int64) {
	w, ok := b.getWizard(chatID)
	if !ok || w.step != stepConfirm {
		b.resumeWizard(ctx, chatID)
		return
	}
	if Describe(w.draft) == "" {
		updated, _ := b.updateWizard(chatID, stepConfirm, func(w *subscriptionWizard) { w.step = stepDeal })
		b.showWizard(ctx, chatID, updated, "Нужен хотя бы один фильтр. Выберите тип сделки или заполните следующие шаги.")
		return
	}
	reply, failure := b.createSubscription(ctx, chatID, w.draft)
	switch failure {
	case createValidation:
		updated, ok := b.updateWizard(chatID, stepConfirm, func(w *subscriptionWizard) { w.step = stepCity })
		if !ok {
			b.resumeWizard(ctx, chatID)
			return
		}
		b.showWizard(ctx, chatID, updated, reply+"\nУкажите другой город.")
	case createLimit:
		b.clearWizard(chatID)
		listText, keyboard := b.listView(ctx, chatID)
		b.sendKeyboard(ctx, chatID, reply+"\n\n"+listText, keyboard)
	case createUnavailable:
		b.showWizard(ctx, chatID, w, reply+"\nЧерновик сохранён — можно повторить попытку.")
	case createOK:
		b.clearWizard(chatID)
		b.sendKeyboard(ctx, chatID, reply, subscriptionActionsKeyboard())
	}
}

func (b *Bot) createSubscription(ctx context.Context, chatID int64, s model.Subscription) (string, createFailure) {
	n, err := b.subs.CountForChat(ctx, chatID)
	if err != nil {
		log.Printf("bot: count subscriptions (chat %d): %v", chatID, err)
		return msgUnavailable, createUnavailable
	}
	if n >= MaxSubscriptionsPerUser {
		return fmt.Sprintf("У вас уже %d подписок — это максимум. /list покажет ваши подписки, /unsubscribe удалит лишнюю.", MaxSubscriptionsPerUser), createLimit
	}
	s.Country, s.City, err = b.dicts.Validate(ctx, s.Country, s.City)
	if err != nil {
		if errors.Is(err, dicts.ErrUnavailable) {
			log.Printf("bot: validate subscription (chat %d): %v", chatID, err)
			return msgUnavailable, createUnavailable
		}
		return "Не получилось: " + err.Error(), createValidation
	}
	s.ChatID = chatID
	s, err = b.subs.Add(ctx, s)
	if err != nil {
		log.Printf("bot: add subscription (chat %d): %v", chatID, err)
		return msgUnavailable, createUnavailable
	}
	return fmt.Sprintf("Подписка #%d создана: %s", s.ID, Describe(s)), createOK
}

func (b *Bot) listView(ctx context.Context, chatID int64) (string, *telegram.InlineKeyboardMarkup) {
	subs, err := b.subs.ByChat(ctx, chatID)
	if err != nil {
		log.Printf("bot: list subscriptions (chat %d): %v", chatID, err)
		return msgUnavailable, mainMenuKeyboard()
	}
	if len(subs) == 0 {
		return "Подписок пока нет. Нажмите «Новая подписка», чтобы настроить фильтр кнопками.", subscriptionActionsKeyboard()
	}
	var sb strings.Builder
	sb.WriteString("Ваши подписки:\n")
	rows := make([][]telegram.InlineKeyboardButton, 0, len(subs)+1)
	for _, s := range subs {
		fmt.Fprintf(&sb, "\n#%d: %s\n", s.ID, Describe(s))
		rows = append(rows, []telegram.InlineKeyboardButton{inlineButton(fmt.Sprintf("Удалить #%d", s.ID), fmt.Sprintf("sub:del:%d", s.ID))})
	}
	rows = append(rows, []telegram.InlineKeyboardButton{inlineButton("Новая подписка", "sub:new"), inlineButton("Главное меню", "menu:main")})
	return strings.TrimSpace(sb.String()), inlineKeyboard(rows...)
}

func (b *Bot) sendList(ctx context.Context, chatID int64) {
	text, keyboard := b.listView(ctx, chatID)
	b.sendKeyboard(ctx, chatID, text, keyboard)
}

func (b *Bot) sendKeyboard(ctx context.Context, chatID int64, text string, keyboard *telegram.InlineKeyboardMarkup) {
	if err := b.api.SendMessageWithKeyboard(ctx, chatID, text, keyboard); err != nil {
		log.Printf("telegram send to %d: %v", chatID, err)
	}
}
