#!/usr/bin/env python3
"""Anvaya-Bridge — Telegram or Discord bot with user whitelist.

Set ANVAYA_BRIDGE_MODE=telegram or discord. Tunnel: cloudflared tunnel --url http://127.0.0.1:8080
"""

from __future__ import annotations

import logging
import os
import sys

import httpx

logging.basicConfig(level=logging.INFO, format="%(asctime)s [bridge] %(levelname)s: %(message)s")
logger = logging.getLogger("anvaya.bridge")

API = os.environ.get("ANVAYA_BRIDGE_API", "http://127.0.0.1:8080").rstrip("/")
TOKEN = os.environ.get("ANVAYA_BRIDGE_TOKEN", "")


def _headers() -> dict[str, str]:
    h = {"Accept": "application/json"}
    if TOKEN:
        h["Authorization"] = f"Bearer {TOKEN}"
    return h


async def api_search(q: str) -> str:
    async with httpx.AsyncClient(timeout=120.0) as client:
        r = await client.get(f"{API}/api/v1/search", params={"q": q, "mode": "hybrid"}, headers=_headers())
        r.raise_for_status()
        data = r.json()
        lines = []
        for item in data.get("results", [])[:8]:
            n = item.get("note", {})
            lines.append(f"- **{n.get('title', '')}** ({n.get('id', '')})")
        return "\n".join(lines) if lines else "No notes found."


async def api_create_note(title: str, content: str) -> str:
    async with httpx.AsyncClient(timeout=120.0) as client:
        r = await client.post(
            f"{API}/api/v1/notes",
            json={"title": title, "content": content, "type": "note"},
            headers={**_headers(), "Content-Type": "application/json"},
        )
        r.raise_for_status()
        data = r.json()
        return str(data.get("id", "ok"))


async def api_transcribe_audio(content: bytes, filename: str = "audio.ogg") -> dict:
    """POST multipart audio to local STT; creates a meeting note on the server."""
    async with httpx.AsyncClient(timeout=httpx.Timeout(600.0)) as client:
        r = await client.post(
            f"{API}/api/v1/meeting/transcribe",
            files={"file": (filename, content)},
            headers=_headers(),
        )
        r.raise_for_status()
        return r.json()


def _user_facing_error(exc: Exception) -> str:
    """Avoid echoing raw exceptions (URLs, stack hints) to Telegram/Discord users."""
    if os.environ.get("ANVAYA_BRIDGE_VERBOSE_ERRORS", "").strip() == "1":
        return str(exc)
    return "Request failed. See bridge logs or try again."


def _is_audio_attachment(filename: str, content_type: str | None) -> bool:
    ct = (content_type or "").lower()
    fn = (filename or "").lower()
    if ct.startswith("audio/"):
        return True
    return any(fn.endswith(ext) for ext in (".ogg", ".opus", ".oga", ".wav", ".webm", ".mp3", ".m4a", ".flac"))


def run_telegram_sync() -> None:
    token = os.environ.get("ANVAYA_TELEGRAM_BOT", "")
    allow = {int(x.strip()) for x in os.environ.get("ANVAYA_TELEGRAM_IDS", "").split(",") if x.strip().isdigit()}
    if not token or not allow:
        logger.error("Need ANVAYA_TELEGRAM_BOT and ANVAYA_TELEGRAM_IDS")
        sys.exit(1)

    from telegram import Update  # noqa: TC002
    from telegram.ext import Application, ContextTypes, MessageHandler, filters

    async def handle(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        uid = update.effective_user.id if update.effective_user else 0
        if uid not in allow:
            logger.warning("Rejected Telegram user %s", uid)
            return
        text = (update.message.text or "").strip()
        if text.startswith("/ask"):
            q = text[4:].strip()
            if not q:
                await update.message.reply_text("Usage: /ask <question>")
                return
            try:
                out = await api_search(q)
                await update.message.reply_text(out[:4000])
            except Exception as e:
                logger.exception("Telegram /ask failed")
                await update.message.reply_text(f"Search failed: {_user_facing_error(e)}")
            return
        if update.message.voice:
            try:
                tg_file = await context.bot.get_file(update.message.voice.file_id)
                raw = await tg_file.download_as_bytearray()
                result = await api_transcribe_audio(bytes(raw), "telegram_voice.ogg")
                preview = str(result.get("text_preview", ""))[:3500]
                title = result.get("title", "Meeting")
                nid = result.get("note_id", "")
                await update.message.reply_text(
                    f"Transcribed: {title} ({nid})\n\n{preview}"[:4000],
                )
            except Exception as e:
                logger.exception("Telegram voice transcribe failed")
                await update.message.reply_text(
                    "Voice transcription failed (check API URL and that the server has STT; Docker images include it): "
                    f"{_user_facing_error(e)}",
                )
            return
        if text:
            try:
                nid = await api_create_note("Inbox from Telegram", text)
                await update.message.reply_text(f"Saved note {nid}")
            except Exception as e:
                logger.exception("Telegram create note failed")
                await update.message.reply_text(f"Failed: {_user_facing_error(e)}")

    app = Application.builder().token(token).build()
    app.add_handler(MessageHandler(filters.TEXT | filters.VOICE, handle))
    logger.info("Telegram bridge polling…")
    app.run_polling()


def run_discord_sync() -> None:
    import discord

    tok = os.environ.get("ANVAYA_DISCORD_BOT", "")
    allow = {int(x.strip()) for x in os.environ.get("ANVAYA_DISCORD_IDS", "").split(",") if x.strip().isdigit()}
    if not tok or not allow:
        logger.error("Need ANVAYA_DISCORD_BOT and ANVAYA_DISCORD_IDS")
        sys.exit(1)

    intents = discord.Intents.default()
    intents.message_content = True
    client = discord.Client(intents=intents)

    @client.event
    async def on_message(message: discord.Message) -> None:
        if message.author.bot:
            return
        if message.author.id not in allow:
            logger.warning("Rejected Discord user %s", message.author.id)
            return
        if message.attachments:
            for att in message.attachments:
                if not _is_audio_attachment(att.filename or "", att.content_type):
                    continue
                try:
                    data = await att.read()
                    fn = att.filename or "discord_audio.ogg"
                    result = await api_transcribe_audio(data, fn)
                    preview = str(result.get("text_preview", ""))[:1900]
                    title = result.get("title", "Meeting")
                    nid = result.get("note_id", "")
                    await message.reply(f"Transcribed: {title} ({nid})\n\n{preview}"[:2000])
                except Exception as e:
                    logger.exception("Discord audio transcribe failed")
                    await message.reply(f"Transcription failed: {_user_facing_error(e)}"[:2000])
                return

        text = (message.content or "").strip()
        if text.startswith("/ask"):
            q = text[4:].strip()
            if not q:
                await message.reply("Usage: /ask <question>")
                return
            try:
                out = await api_search(q)
                await message.reply(out[:2000])
            except Exception as e:
                logger.exception("Discord /ask failed")
                await message.reply(f"Search failed: {_user_facing_error(e)}")
            return
        if text:
            try:
                nid = await api_create_note("Inbox from Discord", text)
                await message.reply(f"Saved note {nid}")
            except Exception as e:
                logger.exception("Discord create note failed")
                await message.reply(f"Failed: {_user_facing_error(e)}")

    client.run(tok)


def main() -> None:
    mode = os.environ.get("ANVAYA_BRIDGE_MODE", "telegram").lower()
    if mode == "telegram":
        run_telegram_sync()
    elif mode == "discord":
        run_discord_sync()
    else:
        logger.error("ANVAYA_BRIDGE_MODE must be telegram or discord")
        sys.exit(1)


if __name__ == "__main__":
    main()
