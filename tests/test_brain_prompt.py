from src.brain.engine import BrainEngine
from src.config import Settings


def make_settings() -> Settings:
    return Settings(
        TWITCH_BOT_TOKEN="oauth:test",
        TWITCH_CHANNEL="test_channel",
        TWITCH_BOT_USERNAME="test_bot",
    )


def test_brain_parses_soul_and_builds_short_twitch_prompt(tmp_path):
    soul_path = tmp_path / "SOUL.md"
    soul_path.write_text(
        "---\nname: \"TestAva\"\nversion: \"1\"\n---\n\n"
        "# Personality Traits\n"
        "- Curious and playful\n",
        encoding="utf-8",
    )

    brain = BrainEngine(make_settings(), soul_path=soul_path)
    messages = brain.build_messages({"type": "chat", "author": "viewer", "message": "hello?"})

    assert brain.soul_metadata["name"] == "TestAva"
    assert "Curious and playful" in messages[0]["content"]
    assert "Keep responses SHORT (1-3 sentences)" in messages[0]["content"]
    assert messages[-1] == {"role": "user", "content": "viewer: hello?"}
