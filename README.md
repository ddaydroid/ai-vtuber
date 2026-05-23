# AI VTuber Core POC

Proof-of-concept core for an AI VTuber that watches Twitch chat, sends interesting messages to an LLM, and speaks short responses with TTS.

## Setup

1. Install Python 3.11+.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Copy `.env.example` to `.env` and fill in Twitch credentials. Do not commit `.env`.
4. Start an OpenAI-compatible local LLM endpoint, such as Ollama at `http://localhost:11434`.
5. Ensure an audio player is available:

```bash
ffplay -version
```

or install `aplay` on Linux.

## Configuration

Required environment variables:

- `TWITCH_BOT_TOKEN`
- `TWITCH_CHANNEL`
- `TWITCH_BOT_USERNAME`

Optional defaults are shown in `.env.example`, including `LLM_MODEL`, `LLM_BASE_URL`, `TTS_VOICE`, `AVATAR_NAME`, and response cooldown settings.

## Run

```bash
python -m src.main
```

The app connects to Twitch chat, queues messages that contain `?`, mention `@AVATAR_NAME`, or come from known viewers, asks the LLM for a 1-3 sentence response, and plays the result through Edge TTS.

## Tests

```bash
pytest
```

The voice test uses monkeypatched synthesis and playback so it does not require network or speaker output.
