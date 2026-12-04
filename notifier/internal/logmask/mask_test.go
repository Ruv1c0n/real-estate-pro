package logmask

import (
	"bytes"
	"log/slog"
	"strings"
	"testing"
)

func TestMaskChatID(t *testing.T) {
	t.Parallel()
	cases := []struct {
		in   int64
		want string
	}{
		{1001234567890, "chat_100***90"},  // длинный положительный
		{-1001234567890, "chat_-10***90"}, // групповой чат (отрицательный)
		{100123456789, "chat_100***89"},   // 12 знаков
		{12345, "chat_***45"},             // короткий (5 знаков)
		{57, "chat_***57"},                // совсем короткий
		{-7, "chat_***-7"},                // короткий отрицательный
	}
	for _, c := range cases {
		if got := MaskChatID(c.in); got != c.want {
			t.Errorf("MaskChatID(%d) = %q, хочу %q", c.in, got, c.want)
		}
	}
}

// INFO-запись не содержит полного chat_id; DEBUG содержит. Проверяется через
// реальный JSON-хендлер: slog.SetDefault подменяется, t.Cleanup возвращает.
func TestChatIDAttrLevelSensitive(t *testing.T) {
	render := func(t *testing.T, level slog.Level) string {
		t.Helper()
		var buf bytes.Buffer
		prev := slog.Default()
		slog.SetDefault(slog.New(slog.NewJSONHandler(&buf, &slog.HandlerOptions{Level: level})))
		t.Cleanup(func() { slog.SetDefault(prev) })

		slog.Info("test record", "chat_id", ChatID(1001234567890), "event_id", "e-1")
		return buf.String()
	}

	info := render(t, slog.LevelInfo)
	if !strings.Contains(info, "chat_100***90") {
		t.Errorf("INFO: маскированный chat_id не найден: %s", info)
	}
	if strings.Contains(info, "1001234567890") {
		t.Errorf("INFO: полный chat_id утёк в лог: %s", info)
	}

	debug := render(t, slog.LevelDebug)
	if !strings.Contains(debug, "1001234567890") {
		t.Errorf("DEBUG: полный chat_id не найден: %s", debug)
	}
}
