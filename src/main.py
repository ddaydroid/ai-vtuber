from __future__ import annotations

import asyncio
import logging
import signal
from contextlib import suppress

from src.brain.engine import BrainEngine
from src.chat.monitor import ChatMonitor
from src.config import load_settings
from src.voice.speaker import VoiceSpeaker

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


async def run() -> None:
    settings = load_settings()
    chat = ChatMonitor(settings)
    brain = BrainEngine(settings)
    voice = VoiceSpeaker(settings)
    stop = asyncio.Event()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        with suppress(NotImplementedError):
            loop.add_signal_handler(sig, stop.set)

    chat_task = asyncio.create_task(chat.start())
    orchestrator_task = asyncio.create_task(_orchestrate(chat, brain, voice, settings.RESPONSE_COOLDOWN, stop))

    try:
        await stop.wait()
    finally:
        logger.info("Shutting down")
        orchestrator_task.cancel()
        await chat.close()
        chat_task.cancel()
        await voice.shutdown()
        with suppress(asyncio.CancelledError):
            await orchestrator_task
        with suppress(asyncio.CancelledError):
            await chat_task


async def _orchestrate(
    chat: ChatMonitor,
    brain: BrainEngine,
    voice: VoiceSpeaker,
    cooldown_seconds: float,
    stop: asyncio.Event,
) -> None:
    while not stop.is_set():
        item = await chat.message_queue.get()
        try:
            response = await brain.generate_response(item)
            if not response:
                continue
            await voice.speak(response)
            await asyncio.sleep(cooldown_seconds)
        except Exception as exc:  # noqa: BLE001 - keep the stream process alive on one bad message.
            logger.exception("Failed to process chat item", exc_info=exc)
        finally:
            chat.message_queue.task_done()


def main() -> None:
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        logger.info("Interrupted")


if __name__ == "__main__":
    main()
