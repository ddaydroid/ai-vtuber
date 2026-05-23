from __future__ import annotations

import asyncio
import logging
import shutil
import tempfile
from pathlib import Path
from typing import Any

from src.config import Settings

logger = logging.getLogger(__name__)


class VoiceSpeaker:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.queue: asyncio.Queue[tuple[str, asyncio.Future[None]] | None] = asyncio.Queue()
        self._worker_task: asyncio.Task[None] | None = None

    async def speak(self, text: str) -> None:
        if not text.strip():
            return

        loop = asyncio.get_running_loop()
        done = loop.create_future()
        await self.queue.put((text, done))
        self._ensure_worker()
        await done

    async def shutdown(self) -> None:
        if self._worker_task is None:
            return
        await self.queue.put(None)
        await self._worker_task
        self._worker_task = None

    def _ensure_worker(self) -> None:
        if self._worker_task is None or self._worker_task.done():
            self._worker_task = asyncio.create_task(self._worker())

    async def _worker(self) -> None:
        while True:
            item = await self.queue.get()
            if item is None:
                self.queue.task_done()
                return

            text, done = item
            try:
                await self._speak_once(text)
                done.set_result(None)
            except Exception as exc:  # noqa: BLE001 - TTS failures should not stop the app.
                logger.exception("TTS playback failed", exc_info=exc)
                done.set_result(None)
            finally:
                self.queue.task_done()

    async def _speak_once(self, text: str) -> None:
        audio_path = await self._synthesize(text)
        try:
            await self._play(audio_path)
        finally:
            audio_path.unlink(missing_ok=True)

    async def _synthesize(self, text: str) -> Path:
        try:
            import edge_tts
        except ImportError as exc:
            raise RuntimeError("edge-tts is required for TTS; install voice dependencies") from exc

        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as temp_file:
            audio_path = Path(temp_file.name)

        communicate: Any = edge_tts.Communicate(text, voice=self.settings.TTS_VOICE)
        await communicate.save(str(audio_path))
        return audio_path

    async def _play(self, audio_path: Path) -> None:
        command = self._player_command(audio_path)
        process = await asyncio.create_subprocess_exec(
            *command,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        return_code = await process.wait()
        if return_code != 0:
            raise RuntimeError(f"Audio player exited with status {return_code}")

    def _player_command(self, audio_path: Path) -> list[str]:
        if ffplay := shutil.which("ffplay"):
            return [ffplay, "-nodisp", "-autoexit", "-loglevel", "quiet", str(audio_path)]
        if aplay := shutil.which("aplay"):
            return [aplay, str(audio_path)]
        raise RuntimeError("No supported audio player found; install ffplay or aplay")
