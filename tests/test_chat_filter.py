from src.chat.monitor import ChatMonitor
from src.config import Settings


def make_settings() -> Settings:
    return Settings(
        TWITCH_BOT_TOKEN="oauth:test",
        TWITCH_CHANNEL="test_channel",
        TWITCH_BOT_USERNAME="test_bot",
    )


def test_chat_filter_detects_interesting_messages():
    monitor = ChatMonitor(make_settings(), known_viewers={"regular_viewer"})

    assert monitor.is_interesting("how are you?")
    assert monitor.is_interesting("hey @Ava look at this")
    assert monitor.is_interesting("hello again", "regular_viewer")
    assert not monitor.is_interesting("just lurking", "new_viewer")
