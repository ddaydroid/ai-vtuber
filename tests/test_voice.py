from pathlib import Path

import pytest

from src.config import Settings
from src.voice.speaker import VoiceSpeaker


def make_settings() -> Settings:
    return Settings(
        TWITCH_BOT_TOKEN="oauth:test",
        TWITCH_CHANNEL="test_channel",
        TWITCH_BOT_USERNAME="test_bot",
    )


@pytest.mark.asyncio
async def test_voice_speaks_test_phrase(monkeypatch, tmp_path):
    speaker = VoiceSpeaker(make_settings())
    spoken: list[str] = []

    async def fake_synthesize(text: str) -> Path:
        spoken.append(text)
        audio_path = tmp_path / "voice.mp3"
        audio_path.write_bytes(b"audio")
        return audio_path

    async def fake_play(audio_path: Path) -> None:
        assert audio_path.exists()

    monkeypatch.setattr(speaker, "_synthesize", fake_synthesize)
    monkeypatch.setattr(speaker, "_play", fake_play)

    await speaker.speak("This is a test phrase.")
    await speaker.shutdown()

    assert spoken == ["This is a test phrase."]
