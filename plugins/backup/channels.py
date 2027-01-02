"""Backup channel manager: view and change the backup and storage channels."""
from __future__ import annotations

import time
from typing import Optional

from pyrogram import Client
from pyrogram.types import (
    CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message,
)

from core import config
from database import db_registry

_WAIT_SECONDS = 180
_waiting: dict[int, tuple[str, float]] = {}   # admin id -> (field, deadline)


def _coll():
    db = db_registry.get_system_db()
    return None if db is None else db["backup_channels"]


async def _saved() -> dict:
    c = _coll()
    return (await c.find_one({"_id": "channels"}) or {}) if c is not None else {}


async def primary_backup_id() -> Optional[int]:
    return (await _saved()).get("backup") or config.BACKUP_CHANNEL_ID


async def primary_storage_id() -> Optional[int]:
    return (await _saved()).get("storage") or config.BACKUP_STORAGE_CHANNEL_ID


async def open_channels_panel(client: Client, q: CallbackQuery) -> None:
    parts = str(q.data).split(":")
    if len(parts) > 2:
        _waiting[q.from_user.id] = (parts[2], time.time() + _WAIT_SECONDS)
        await q.message.reply_text("Send the channel ID (like -1001234567890) or /cancel.")
        return await q.answer()
    text = (
        "<b>Backup channels</b>\n\n"
        f"Backup: <code>{await primary_backup_id() or 'not set'}</code>\n"
        f"Storage: <code>{await primary_storage_id() or 'not set'}</code>"
    )
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("Set backup", callback_data="dtvb:channels:backup"),
         InlineKeyboardButton("Set storage", callback_data="dtvb:channels:storage")],
        [InlineKeyboardButton("Back", callback_data="dtvb:back")],
    ])
    await q.message.edit_text(text, reply_markup=kb)
    await q.answer()


async def text_handler(client: Client, message: Message) -> bool:
    """Handle the reply to a 'Set ...' button. True when consumed."""
    pending = _waiting.pop(message.from_user.id, None)
    if not pending or pending[1] < time.time():
        return False
    text = (message.text or "").strip()
    if text.startswith("/"):
        await message.reply_text("Cancelled.")
        return True
    try:
        chat = await client.get_chat(int(text))
    except Exception as e:
        await message.reply_text(f"I can't open that channel: {e}\nAdd me there as admin first.")
        return True
    c = _coll()
    if c is None:
        await message.reply_text("Database is not available.")
        return True
    await c.update_one({"_id": "channels"}, {"$set": {pending[0]: chat.id}}, upsert=True)
    await message.reply_text(f"Saved {pending[0]} channel: <code>{chat.id}</code>")
    return True
