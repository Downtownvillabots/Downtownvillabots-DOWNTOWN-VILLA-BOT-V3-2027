"""Posts new files to MOVIE_UPDATE_CHANNEL. /movie_update on|off · /post (reply)."""
import asyncio
import html

from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from core.config import env_int
from core.feature import coll, command, on_event

CHANNEL = env_int("MOVIE_UPDATE_CHANNEL", 0)
BATCH_SECONDS = 60
_batches: dict[str, list] = {}


def _keyboard(username: str):
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("Get it in the bot", url=f"https://t.me/{username}")]])


@command("movie_update", help="New-file posts: /movie_update on|off", admin=True)
async def toggle(client, message):
    settings = coll("feature_settings")
    if len(message.command) > 1 and message.command[1] in ("on", "off"):
        await settings.update_one({"_id": "movie_update"},
                                  {"$set": {"on": message.command[1] == "on"}}, upsert=True)
    on = (await settings.find_one({"_id": "movie_update"}) or {}).get("on", False)
    note = "" if CHANNEL else "\nSet MOVIE_UPDATE_CHANNEL first."
    await message.reply_text(f"New-file posts are <b>{'on' if on else 'off'}</b>.{note}")


@command("post", help="Reply to a message to publish it to the update channel", admin=True)
async def post(client, message):
    if not CHANNEL or not message.reply_to_message:
        return await message.reply_text("Set MOVIE_UPDATE_CHANNEL and reply to a message.")
    await message.reply_to_message.copy(CHANNEL, reply_markup=_keyboard(client.me.username))
    await message.reply_text("Posted.")


@on_event("file_saved")
async def collect(record, client):
    """Group files of one title for a minute, then post a single message."""
    title = record.get("series_title") or record.get("title")
    if not CHANNEL or not title:
        return
    key = f"{title}|{record.get('year') or ''}|{record.get('season') or ''}"
    if key in _batches:
        _batches[key].append(record)
        return
    _batches[key] = [record]
    await asyncio.sleep(BATCH_SECONDS)
    files = _batches.pop(key)
    if not (await coll("feature_settings").find_one({"_id": "movie_update"}) or {}).get("on"):
        return
    qualities = sorted({str(f["quality"]) for f in files if f.get("quality")})
    first = files[0]
    head = f"<b>{html.escape(str(title))}</b>"
    if first.get("year"):
        head += f" ({first['year']})"
    if first.get("season"):
        head += f" · Season {first['season']}"
    await client.send_message(
        CHANNEL,
        f"New: {head}\nFiles: {len(files)}"
        + (f"\nQuality: {', '.join(qualities)}" if qualities else ""),
        reply_markup=_keyboard(client.me.username))
