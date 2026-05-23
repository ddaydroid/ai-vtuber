from src.config import Settings


def test_config_loads_settings_from_env_file(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "TWITCH_BOT_TOKEN=oauth:test\n"
        "TWITCH_CHANNEL=test_channel\n"
        "TWITCH_BOT_USERNAME=test_bot\n",
        encoding="utf-8",
    )

    settings = Settings(_env_file=env_file)

    assert settings.TWITCH_BOT_TOKEN == "oauth:test"
    assert settings.TWITCH_CHANNEL == "test_channel"
    assert settings.TWITCH_BOT_USERNAME == "test_bot"
    assert settings.LLM_PROVIDER == "ollama"
    assert settings.LLM_MODEL == "qwen3:14b"
    assert settings.TTS_VOICE == "en-US-AriaNeural"
