from __future__ import annotations

import asyncio
import logging
from typing import Any, Iterable

try:
    from twitchio.ext import commands
except ImportError:  # pragma: no cover - exercised only when optional dependency is absent.
    commands = None

from src.config import Settings

logger = logging.getLogger(__name__)


class _UnavailableBot:
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self.nick = kwargs.get("nick", "")

    async def start(self) -> None:
        raise RuntimeError("twitchio is required to connect to Twitch chat")

    async def close(self) -> None:
        return None


BotBase = commands.Bot if commands is not None else _UnavailableBot


class ChatMonitor(BotBase):
    def __init__(self, settings: Settings, known_viewers: Iterable[str] | None = None) -> None:
        self.settings = settings
        self.bot_username = settings.TWITCH_BOT_USERNAME
        self.message_queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        self.avatar_name = settings.AVATAR_NAME
        self.known_viewers = {viewer.lower() for viewer in (known_viewers or [])}

        if commands is None:
            super().__init__(nick=settings.TWITCH_BOT_USERNAME)
        else:
            super().__init__(
                token=settings.TWITCH_BOT_TOKEN,
                prefix="!",
                initial_channels=[settings.TWITCH_CHANNEL],
            )

    def is_interesting(self, content: str, author_name: str | None = None) -> bool:
        text = content.strip()
        if not text:
            return False

        if "?" in text:
            return True

        if f"@{self.avatar_name.lower()}" in text.lower():
            return True

        return bool(author_name and author_name.lower() in self.known_viewers)

    async def event_ready(self) -> None:
        logger.info("Connected to Twitch chat", extra={"bot": self.bot_username})

    async def event_message(self, message: Any) -> None:
        if getattr(message, "echo", False):
            return

        author = getattr(getattr(message, "author", None), "name", None)
        content = getattr(message, "content", "")
        if not self.is_interesting(content, author):
            return

        await self.message_queue.put(
            {
                "type": "chat",
                "author": author or "unknown",
                "message": content,
            }
        )

    async def event_usernotice_subscription(self, metadata: Any) -> None:
        await self._push_channel_event("subscription", metadata)

    async def event_usernotice_raid(self, metadata: Any) -> None:
        await self._push_channel_event("raid", metadata)

    async def event_follow(self, follower: Any) -> None:
        await self._push_channel_event("follow", follower)

    async def _push_channel_event(self, event_type: str, payload: Any) -> None:
        logger.info("Twitch channel event", extra={"event_type": event_type})
        await self.message_queue.put(
            {
                "type": "event",
                "event": event_type,
                "payload": self._serialize_payload(payload),
            }
        )

    def _serialize_payload(self, payload: Any) -> dict[str, Any] | str:
        if isinstance(payload, dict):
            return payload

        data = {
            key: value
            for key, value in vars(payload).items()
            if isinstance(value, str | int | float | bool | None)
        }
        return data or str(payload)
