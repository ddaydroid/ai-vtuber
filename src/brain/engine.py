from __future__ import annotations

import json
import logging
import asyncio
from collections import deque
from pathlib import Path
from typing import Any, AsyncIterator

import aiohttp

from src.config import Settings

logger = logging.getLogger(__name__)


class BrainEngine:
    def __init__(self, settings: Settings, soul_path: str | Path = "config/SOUL.md") -> None:
        self.settings = settings
        self.soul_path = Path(soul_path)
        self.soul_metadata, self.soul_body = self.load_soul()
        self.system_prompt = self.build_system_prompt(self.soul_body)
        self.history: deque[dict[str, str]] = deque(maxlen=10)

    def load_soul(self) -> tuple[dict[str, str], str]:
        try:
            raw = self.soul_path.read_text(encoding="utf-8")
        except FileNotFoundError:
            logger.warning("SOUL.md not found", extra={"path": str(self.soul_path)})
            return {}, ""

        if not raw.startswith("---"):
            return {}, raw.strip()

        parts = raw.split("---", 2)
        if len(parts) < 3:
            return {}, raw.strip()

        metadata = self._parse_frontmatter(parts[1])
        return metadata, parts[2].strip()

    def _parse_frontmatter(self, frontmatter: str) -> dict[str, str]:
        metadata: dict[str, str] = {}
        for line in frontmatter.splitlines():
            if ":" not in line:
                continue
            key, value = line.split(":", 1)
            metadata[key.strip()] = value.strip().strip('"\'')
        return metadata

    def build_system_prompt(self, soul_body: str) -> str:
        personality = soul_body.strip() or f"You are {self.settings.AVATAR_NAME}."
        return (
            f"System: {personality}\n\n"
            "You are streaming on Twitch. Keep responses SHORT (1-3 sentences). "
            "Be conversational."
        )

    def build_messages(self, item: dict[str, Any]) -> list[dict[str, str]]:
        messages = [{"role": "system", "content": self.system_prompt}]
        messages.extend(self.history)
        messages.append({"role": "user", "content": self._format_chat_item(item)})
        return messages

    async def generate_response(self, item: dict[str, Any], stream: bool = True) -> str | None:
        messages = self.build_messages(item)
        payload = {
            "model": self.settings.LLM_MODEL,
            "messages": messages,
            "stream": stream,
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(self._chat_url(), json=payload, timeout=60) as response:
                    response.raise_for_status()
                    if stream:
                        text = await self._read_stream(response)
                    else:
                        data = await response.json()
                        text = data["choices"][0]["message"]["content"]
        except (aiohttp.ClientError, asyncio.TimeoutError, KeyError, IndexError, json.JSONDecodeError) as exc:
            logger.exception("LLM request failed", exc_info=exc)
            return None

        text = text.strip()
        if not text:
            return None

        self.history.append({"role": "user", "content": self._format_chat_item(item)})
        self.history.append({"role": "assistant", "content": text})
        return text

    async def stream_response(self, item: dict[str, Any]) -> AsyncIterator[str]:
        response = await self.generate_response(item, stream=True)
        if response:
            yield response

    async def _read_stream(self, response: aiohttp.ClientResponse) -> str:
        chunks: list[str] = []
        async for raw_line in response.content:
            line = raw_line.decode("utf-8").strip()
            if not line or not line.startswith("data:"):
                continue
            data = line.removeprefix("data:").strip()
            if data == "[DONE]":
                break
            chunk = json.loads(data)
            delta = chunk.get("choices", [{}])[0].get("delta", {})
            content = delta.get("content")
            if content:
                chunks.append(content)
        return "".join(chunks)

    def _chat_url(self) -> str:
        return f"{self.settings.LLM_BASE_URL.rstrip('/')}/v1/chat/completions"

    def _format_chat_item(self, item: dict[str, Any]) -> str:
        if item.get("type") == "event":
            return f"Twitch event: {item.get('event', 'unknown')} {item.get('payload', '')}"
        return f"{item.get('author', 'viewer')}: {item.get('message', '')}"
