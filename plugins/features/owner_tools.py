"""/users /top_search /logs /restart /leave /invite"""
import io
import logging
import os
import sys
from collections import deque

from pyrogram import Client, filters

from core.feature import coll, command, logger
from database import db_registry

_lines: deque = deque(maxlen=1000)


class _Buffer(logging.Handler):
    def emit(self, record):
        _lines.append(self.format(record))


_buffer = _Buffer()
_buffer.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
logging.getLogger().addHandler(_buffer)


# Counts private searches, then lets the search handlers run as usual.
@Client.on_message(filters.private & filters.text & ~filters.regex(r"^/"), group=-600)
async def count_search(client, message):
    query = " ".join(message.text.lower().split())
    if 2 <= len(query) <= 60 and "http" not in query:
        try:
            await coll("top_searches").update_one({"_id": query}, {"$inc": {"n": 1}}, upsert=True)
        except Exception:
            logger.debug("search count failed", exc_info=True)


@command("top_search", help="Most searched titles")
async def top_search(client, message):
    # only queries seen 3+ times, so one person's typing is never shown
    rows = await coll("top_searches").find({"n": {"$gte": 3}}).sort("n", -1).limit(15).to_list(15)
    text = "\n".join(f"{i}. <code>{r['_id'].replace('<', '')}</code>" for i, r in enumerate(rows, 1))
    await message.reply_text(text or "Not enough searches yet.")


@command("users", help="How many users", admin=True)
async def users(client, message):
    db = db_registry.get_user_db()
    total = await db["users"].estimated_document_count()
    blocked = await db["users"].count_documents({"blocked_bot": True})
    await message.reply_text(f"Users: {total}\nBlocked the bot: {blocked}")


@command("logs", help="Recent log file", admin=True, private=True)
async def logs(client, message):
    data = io.BytesIO("\n".join(_lines).encode() or b"empty")
    data.name = "bot.log"
    await message.reply_document(data)


@command("restart", help="Restart the bot", admin=True, private=True)
async def restart(client, message):
    # remember the update so a redelivered /restart cannot loop
    marker = coll("restart_marker")
    key = {"_id": f"{message.chat.id}:{message.id}"}
    if await marker.find_one(key):
        return
    await marker.insert_one(key)
    await message.reply_text("Restarting…")
    os.execv(sys.executable, [sys.executable, *sys.argv])


@command("leave", help="Leave a chat: /leave chat_id", admin=True, private=True)
async def leave(client, message):
    await client.leave_chat(int(message.command[1]))
    await message.reply_text("Left the chat.")


@command("invite", help="Invite link: /invite chat_id", admin=True, private=True)
async def invite(client, message):
    link = await client.create_chat_invite_link(int(message.command[1]))
    await message.reply_text(link.invite_link)
