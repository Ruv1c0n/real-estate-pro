// Package logmask — маскирование персональных данных в логах notifier
// (карточка 05 prod-10of10). chat_id — идентификатор пользователя Telegram:
// на INFO/WARN/ERROR он пишется маскированным (первые 3 и последние 2 знака,
// остальное «***»), полный вид — только на уровне DEBUG для отладки.
//
// Использование в slog-вызовах: атрибут-значение реализует slog.LogValuer,
// поэтому хендлер разворачивает его в момент записи:
//
//	slog.Info("flush: sent", "chat_id", logmask.ChatID(chatID), ...)
package logmask

import (
	"context"
	"log/slog"
	"strconv"
)

// ChatID — значение атрибута chat_id для slog: маскируется на всех уровнях,
// кроме DEBUG. Ноль-значение допустим: memory-пути notifier бывают без чата.
type ChatID int64

// LogValue возвращает полный chat_id на DEBUG и маску на INFO и выше.
// Уровень берётся у дефолтного хендлера slog — все вызовы логирования в
// notifier идут через slog.Info/Warn/Error (slog.SetDefault в main.go),
// поэтому проверка совпадает с тем, куда реально попадёт запись.
func (c ChatID) LogValue() slog.Value {
	if slog.Default().Handler().Enabled(context.Background(), slog.LevelDebug) {
		return slog.Int64Value(int64(c))
	}
	return slog.StringValue(MaskChatID(int64(c)))
}

// MaskChatID возвращает строку «chat_<первые 3><***><последние 2>»
// (например, chat_100***57). Знак сохраняется: групповые чаты Telegram
// имеют отрицательные id. Для коротких id (≤5 знаков) видимых частей не
// хватает, остаётся «chat_***<последние 2>» — полного id в логе всё равно нет.
func MaskChatID(chatID int64) string {
	s := strconv.FormatInt(chatID, 10)
	if len(s) <= 5 {
		return "chat_***" + s[len(s)-2:]
	}
	return "chat_" + s[:3] + "***" + s[len(s)-2:]
}
