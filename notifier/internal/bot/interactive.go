package bot

import (
	"context"
	"errors"
	"fmt"
	"log"
	"math"
	"math/rand/v2"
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

// subscriptionWizard — черновик подписки, который пользователь заполняет по
// шагам. id — случайный номер черновика, version растёт с каждым переходом на
// шаг: вместе они идентифицируют сообщение, для которого была показана
// клавиатура (см. callback).
type subscriptionWizard struct {
	id        int64
	version   int64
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

// callback собирает callback_data кнопки мастера: действие привязано к
// черновику и версии шага, для которых показана клавиатура. Кнопка из старого
// сообщения (черновик уже отменён или заменён, мастер ушёл с шага) не должна
// менять текущий черновик, поэтому привязка сверяется в handleWizardCallback
// до изменения состояния.
func (w subscriptionWizard) callback(action string) string {
	return fmt.Sprintf("wiz:%d:%d:%s", w.id, w.version, action)
}

func wizardKeyboard(w subscriptionWizard) *telegram.InlineKeyboardMarkup {
	button := func(text, action string) telegram.InlineKeyboardButton {
		return inlineButton(text, w.callback(action))
	}
	cancelRow := func() []telegram.InlineKeyboardButton {
		return []telegram.InlineKeyboardButton{button("Отмена", "cancel")}
	}
	backCancelRow := func() []telegram.InlineKeyboardButton {
		return []telegram.InlineKeyboardButton{button("Назад", "back"), button("Отмена", "cancel")}
	}
	switch w.step {
	case stepDeal:
		return inlineKeyboard(
			[]telegram.InlineKeyboardButton{button("Аренда", "deal:rent"), button("Покупка", "deal:sale")},
			[]telegram.InlineKeyboardButton{button("Любой вариант", "deal:any")},
			cancelRow(),
		)
	case stepCity:
		return inlineKeyboard(
			[]telegram.InlineKeyboardButton{button("Пропустить", "city:skip")},
			backCancelRow(),
		)
	case stepRooms:
		return inlineKeyboard(
			[]telegram.InlineKeyboardButton{button("Студия", "rooms:0"), button("1", "rooms:1"), button("2", "rooms:2")},
			[]telegram.InlineKeyboardButton{button("3", "rooms:3"), button("4", "rooms:4"), button("Любое", "rooms:any")},
			backCancelRow(),
		)
	case stepPrice:
		presets := pricePresets(w.draft.DealType)
		rows := make([][]telegram.InlineKeyboardButton, 0, 4)
		for i := 0; i < len(presets); i += 2 {
			row := []telegram.InlineKeyboardButton{button(presets[i].label, priceAction(presets[i]))}
			if i+1 < len(presets) {
				row = append(row, button(presets[i+1].label, priceAction(presets[i+1])))
			}
			rows = append(rows, row)
		}
		rows = append(rows,
			[]telegram.InlineKeyboardButton{button("Любой бюджет", "price:any")},
			backCancelRow(),
		)
		return inlineKeyboard(rows...)
	case stepConfirm:
		return inlineKeyboard(
			[]telegram.InlineKeyboardButton{button("Подтвердить", "confirm")},
			[]telegram.InlineKeyboardButton{button("Заполнить заново", "restart")},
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

func priceAction(p pricePreset) string {
	return fmt.Sprintf("price:%d:%d", p.min, p.max)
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
	b.showWizard(ctx, chatID, b.newWizard(chatID), "")
}

// newWizard заменяет черновик chatID новым пустым (первый шаг). Номер черновика
// случайный: кнопки в старых сообщениях переживают отмену мастера и перезапуск
// сервиса, а состояние мастера — нет, поэтому номер не должен повторяться
// ни в этом процессе, ни в следующем. Секретом номер не является — нажатие
// приходит только из чата, которому была показана кнопка.
func (b *Bot) newWizard(chatID int64) subscriptionWizard {
	b.wizardMu.Lock()
	defer b.wizardMu.Unlock()
	w := &subscriptionWizard{id: rand.Int64N(math.MaxInt64) + 1, version: 1, step: stepDeal, updatedAt: time.Now()}
	b.wizards[chatID] = w
	return *w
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

// currentWizard — черновик chatID, к которому относится нажатая кнопка, и её
// действие: у кнопки тот же номер черновика и та же версия шага. ok=false —
// кнопка устарела или прислана в прежнем формате, без привязки; состояние она
// не меняет.
func (b *Bot) currentWizard(chatID int64, data string) (subscriptionWizard, wizardCallback, bool) {
	a, ok := parseWizardCallback(data)
	if !ok {
		return subscriptionWizard{}, wizardCallback{}, false
	}
	w, ok := b.getWizard(chatID)
	if !ok || w.id != a.draftID || w.version != a.version {
		return subscriptionWizard{}, wizardCallback{}, false
	}
	return w, a, true
}

// updateWizard применяет update к черновику chatID, если это тот же черновик
// (draftID) на той же версии шага (version), и переводит черновик на новую
// версию. Иначе ничего не меняет.
func (b *Bot) updateWizard(chatID, draftID, version int64, update func(*subscriptionWizard)) (subscriptionWizard, bool) {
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
	if w.id != draftID || w.version != version {
		return subscriptionWizard{}, false
	}
	update(w)
	w.version++
	w.updatedAt = time.Now()
	return *w, true
}

func (b *Bot) clearWizard(chatID int64) {
	b.wizardMu.Lock()
	delete(b.wizards, chatID)
	b.wizardMu.Unlock()
}

// dropWizard удаляет черновик chatID, только если это черновик draftID:
// завершение мастера по кнопке отменяет именно тот черновик, к которому
// кнопка привязана, а не любой текущий.
func (b *Bot) dropWizard(chatID, draftID int64) {
	b.wizardMu.Lock()
	if w := b.wizards[chatID]; w != nil && w.id == draftID {
		delete(b.wizards, chatID)
	}
	b.wizardMu.Unlock()
}

// resumeWizard отвечает на нажатие, не относящееся к текущему шагу черновика:
// показывает, на каком шаге мастер сейчас. Если черновика нет — предлагает
// начать заново.
func (b *Bot) resumeWizard(ctx context.Context, chatID int64) {
	w, ok := b.getWizard(chatID)
	if !ok {
		b.clearWizard(chatID)
		b.sendKeyboard(ctx, chatID, "Создание подписки не активно. Начните заново.", mainMenuKeyboard())
		return
	}
	b.showWizard(ctx, chatID, w, "Кнопка из старого сообщения уже не действует. Продолжите с текущего шага.")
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
		updated, ok := b.updateWizard(chatID, w.id, w.version, func(w *subscriptionWizard) {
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
		updated, ok := b.updateWizard(chatID, w.id, w.version, func(w *subscriptionWizard) {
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

// answerCallback закрывает нажатие кнопки; text — всплывающая подсказка
// пользователю (пустой текст только снимает «часики» на кнопке).
func (b *Bot) answerCallback(ctx context.Context, id, text string) {
	if id == "" {
		return
	}
	if err := b.api.AnswerCallbackQuery(ctx, id, text); err != nil {
		log.Printf("telegram answer callback %s: %v", id, err)
	}
}

// handleCallback обрабатывает нажатие inline-кнопки. Как и команды, кнопки
// меняют подписки и черновик мастера, поэтому работают только в личном чате:
// нажатие в группе закрывается подсказкой, состояние не меняется.
func (b *Bot) handleCallback(ctx context.Context, query telegram.CallbackQuery) {
	if query.Message == nil {
		b.answerCallback(ctx, query.ID, "")
		return
	}
	if query.Message.Chat.Type != telegram.ChatPrivate {
		b.answerCallback(ctx, query.ID, msgNonPrivateChat)
		return
	}
	b.answerCallback(ctx, query.ID, "")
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

// wizardCallback — разобранный callback_data кнопки мастера:
// wiz:<номер черновика>:<версия шага>:<действие>.
type wizardCallback struct {
	draftID, version int64
	action           string
}

func parseWizardCallback(data string) (wizardCallback, bool) {
	rest, ok := strings.CutPrefix(data, "wiz:")
	if !ok {
		return wizardCallback{}, false
	}
	id, rest, ok := strings.Cut(rest, ":")
	if !ok {
		return wizardCallback{}, false
	}
	version, action, ok := strings.Cut(rest, ":")
	if !ok || action == "" {
		return wizardCallback{}, false
	}
	draftID, idErr := strconv.ParseInt(id, 10, 64)
	ver, versionErr := strconv.ParseInt(version, 10, 64)
	if idErr != nil || versionErr != nil || draftID <= 0 || ver <= 0 {
		return wizardCallback{}, false
	}
	return wizardCallback{draftID: draftID, version: ver, action: action}, true
}

// handleWizardCallback обрабатывает нажатие кнопки мастера. Кнопка относится
// к конкретному черновику и версии шага (subscriptionWizard.callback), поэтому
// если текущий черновик другой или уже ушёл с этого шага, состояние не
// меняется, а пользователь получает текущий шаг.
func (b *Bot) handleWizardCallback(ctx context.Context, chatID int64, data string) {
	w, a, ok := b.currentWizard(chatID, data)
	if !ok {
		b.resumeWizard(ctx, chatID)
		return
	}
	switch a.action {
	case "cancel":
		b.dropWizard(chatID, w.id)
		b.sendKeyboard(ctx, chatID, "Создание подписки отменено.", mainMenuKeyboard())
	case "back":
		b.stepBack(ctx, chatID, w)
	case "restart":
		b.showWizard(ctx, chatID, b.newWizard(chatID), "")
	default:
		b.chooseWizardOption(ctx, chatID, w, a.action)
	}
}

// wizardPrev — шаг, на который ведёт «Назад»; для первого шага записи нет.
var wizardPrev = map[wizardStep]wizardStep{
	stepCity: stepDeal, stepRooms: stepCity, stepPrice: stepRooms, stepConfirm: stepPrice,
}

func (b *Bot) stepBack(ctx context.Context, chatID int64, w subscriptionWizard) {
	previous, ok := wizardPrev[w.step]
	if !ok {
		b.showWizard(ctx, chatID, w, "Это первый шаг.")
		return
	}
	updated, ok := b.updateWizard(chatID, w.id, w.version, func(w *subscriptionWizard) { w.step = previous })
	if !ok {
		b.resumeWizard(ctx, chatID)
		return
	}
	b.showWizard(ctx, chatID, updated, "")
}

// chooseWizardOption применяет выбор на текущем шаге черновика w и показывает
// следующий шаг. Действие обязано соответствовать шагу: «Назад» возвращает
// черновик на прежний шаг с новой версией, и кнопки из прежнего сообщения
// этого шага больше не действуют.
func (b *Bot) chooseWizardOption(ctx context.Context, chatID int64, w subscriptionWizard, action string) {
	var update func(*subscriptionWizard)
	switch w.step {
	case stepDeal:
		dealType, ok := dealChoice(action)
		if !ok {
			b.resumeWizard(ctx, chatID)
			return
		}
		update = func(w *subscriptionWizard) {
			w.draft.DealType = dealType
			w.step = stepCity
		}
	case stepCity:
		if action != "city:skip" {
			b.resumeWizard(ctx, chatID)
			return
		}
		update = func(w *subscriptionWizard) {
			w.draft.Country = ""
			w.draft.City = ""
			w.step = stepRooms
		}
	case stepRooms:
		rooms, ok := roomsChoice(action)
		if !ok {
			b.resumeWizard(ctx, chatID)
			return
		}
		update = func(w *subscriptionWizard) {
			w.draft.Rooms = rooms
			w.step = stepPrice
		}
	case stepPrice:
		minPrice, maxPrice, ok := priceChoice(action)
		if !ok {
			b.resumeWizard(ctx, chatID)
			return
		}
		update = func(w *subscriptionWizard) {
			w.draft.MinPriceUSD = minPrice
			w.draft.MaxPriceUSD = maxPrice
			w.step = stepConfirm
		}
	default:
		if action != "confirm" {
			b.resumeWizard(ctx, chatID)
			return
		}
		b.confirmWizard(ctx, chatID, w)
		return
	}
	updated, ok := b.updateWizard(chatID, w.id, w.version, update)
	if !ok {
		b.resumeWizard(ctx, chatID)
		return
	}
	b.showWizard(ctx, chatID, updated, "")
}

// dealChoice: deal:rent / deal:sale / deal:any → тип сделки черновика.
func dealChoice(action string) (string, bool) {
	switch action {
	case "deal:rent":
		return model.DealRent, true
	case "deal:sale":
		return model.DealSale, true
	case "deal:any":
		return "", true
	}
	return "", false
}

// roomsChoice: rooms:<0..4> / rooms:any → комнатность черновика.
func roomsChoice(action string) (*int, bool) {
	value, ok := strings.CutPrefix(action, "rooms:")
	if !ok {
		return nil, false
	}
	if value == "any" {
		return nil, true
	}
	n, err := strconv.Atoi(value)
	if err != nil || n < 0 || n > 4 {
		return nil, false
	}
	return model.IntPtr(n), true
}

// priceChoice: price:<min>:<max> / price:any → бюджет черновика. Ноль в
// действии — границы нет; хотя бы одна граница нужна, и min ≤ max.
func priceChoice(action string) (*int64, *int64, bool) {
	if action == "price:any" {
		return nil, nil, true
	}
	value, ok := strings.CutPrefix(action, "price:")
	if !ok {
		return nil, nil, false
	}
	minValue, maxValue, ok := strings.Cut(value, ":")
	if !ok {
		return nil, nil, false
	}
	minPrice, minErr := strconv.ParseInt(minValue, 10, 64)
	maxPrice, maxErr := strconv.ParseInt(maxValue, 10, 64)
	if minErr != nil || maxErr != nil || minPrice < 0 || maxPrice < 0 || minPrice > 0 && maxPrice > 0 && minPrice > maxPrice || minPrice == 0 && maxPrice == 0 {
		return nil, nil, false
	}
	var minPricePtr, maxPricePtr *int64
	if minPrice > 0 {
		minPricePtr = model.Int64Ptr(minPrice)
	}
	if maxPrice > 0 {
		maxPricePtr = model.Int64Ptr(maxPrice)
	}
	return minPricePtr, maxPricePtr, true
}

// confirmWizard создаёт подписку из черновика w, подтверждённого пользователем.
func (b *Bot) confirmWizard(ctx context.Context, chatID int64, w subscriptionWizard) {
	if Describe(w.draft) == "" {
		updated, ok := b.updateWizard(chatID, w.id, w.version, func(w *subscriptionWizard) { w.step = stepDeal })
		if !ok {
			b.resumeWizard(ctx, chatID)
			return
		}
		b.showWizard(ctx, chatID, updated, "Нужен хотя бы один фильтр. Выберите тип сделки или заполните следующие шаги.")
		return
	}
	reply, failure := b.createSubscription(ctx, chatID, w.draft)
	switch failure {
	case createValidation:
		updated, ok := b.updateWizard(chatID, w.id, w.version, func(w *subscriptionWizard) { w.step = stepCity })
		if !ok {
			b.resumeWizard(ctx, chatID)
			return
		}
		b.showWizard(ctx, chatID, updated, reply+"\nУкажите другой город.")
	case createLimit:
		b.dropWizard(chatID, w.id)
		listText, keyboard := b.listView(ctx, chatID)
		b.sendKeyboard(ctx, chatID, reply+"\n\n"+listText, keyboard)
	case createUnavailable:
		b.showWizard(ctx, chatID, w, reply+"\nЧерновик сохранён — можно повторить попытку.")
	case createOK:
		b.dropWizard(chatID, w.id)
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
