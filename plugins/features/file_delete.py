"""/delete (reply to a file) and /deletefiles words (with confirmation)."""
import re
import secrets

from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from core.feature import button, command
from database import db_registry
from media_search import instant_cache

_pending: dict[str, dict] = {}


async def _delete(query: dict) -> int:
    result = await db_registry.delete_across_shards("media", "media_files", query)
    instant_cache.clear()
    return result["total"]


@command("delete", help="Reply to a file to remove it from the database", admin=True)
async def delete_one(client, message):
    reply = message.reply_to_message
    media = getattr(reply, reply.media.value, None) if reply and reply.media else None
    unique = getattr(media, "file_unique_id", None)
    if not unique:
        return await message.reply_text("Reply to a file.")
    query = [{"file_unique_id": unique}]
    name = getattr(media, "file_name", None)
    if name:
        query.append({"file_name": name, "file_size": media.file_size})
    await message.reply_text(f"Removed {await _delete({'$or': query})} record(s).")


@command("deletefiles", help="Remove files whose name contains the words", admin=True)
async def delete_many(client, message):
    words = message.command[1:]
    if not words or len("".join(words)) < 3:
        return await message.reply_text("Use: /deletefiles words (at least 3 letters)")
    pattern = "".join(f"(?=.*{re.escape(w)})" for w in words)
    query = {"file_name": {"$regex": pattern, "$options": "i"}}
    total = 0
    for entry in db_registry.media_entries():
        if entry.is_ready():
            total += await entry.db["media_files"].count_documents(query)
    if not total:
        return await message.reply_text("No matching files.")
    token = secrets.token_hex(4)
    _pending[token] = query
    await message.reply_text(
        f"<b>{total}</b> files match. This cannot be undone.",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("Delete", callback_data=f"fdel:{token}:yes"),
            InlineKeyboardButton("Cancel", callback_data=f"fdel:{token}:no")]]))


@button("fdel", admin=True)
async def confirm(client, q):
    _, token, choice = q.data.split(":")
    query = _pending.pop(token, None)
    if query is None:
        return await q.answer("Expired", show_alert=True)
    if choice != "yes":
        return await q.message.edit_text("Cancelled.")
    await q.answer("Deleting…")
    await q.message.edit_text(f"Deleted {await _delete(query)} files.")
