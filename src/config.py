from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    TWITCH_BOT_TOKEN: str = Field(..., min_length=1)
    TWITCH_CHANNEL: str = Field(..., min_length=1)
    TWITCH_BOT_USERNAME: str = Field(..., min_length=1)
    LLM_PROVIDER: str = "ollama"
    LLM_MODEL: str = "qwen3:14b"
    LLM_BASE_URL: str = "http://localhost:11434"
    TTS_PROVIDER: str = "edge"
    TTS_VOICE: str = "en-US-AriaNeural"
    AVATAR_NAME: str = "Ava"
    INTEREST_THRESHOLD: float = 0.5
    RESPONSE_COOLDOWN: float = 5.0


def load_settings() -> Settings:
    return Settings()
