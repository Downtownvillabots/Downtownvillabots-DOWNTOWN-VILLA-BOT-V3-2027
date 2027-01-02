"""/features /id /info /ping /alive /system /stickerid"""
import time

import psutil

from core.feature import COMMANDS, command, is_admin

_STARTED = time.time()


@command("features", help="List extra commands")
async def features(client, message):
    admin = is_admin(message.from_user)
    lines = [f"/{n} - {h}" for n, (h, only_admin) in sorted(COMMANDS.items())
             if admin or not only_admin]
    await message.reply_text("<b>Commands</b>\n" + "\n".join(lines).replace("<", "&lt;"))


@command("id", help="Show chat and user IDs")
async def show_id(client, message):
    target = message.reply_to_message or message
    user = target.from_user.id if target.from_user else "-"
    await message.reply_text(f"Chat: <code>{message.chat.id}</code>\nUser: <code>{user}</code>")


@command("info", help="Details about a user (reply or yourself)")
async def info(client, message):
    user = (message.reply_to_message or message).from_user
    if not user:
        return await message.reply_text("No user found.")
    await message.reply_text(
        f"Name: {user.mention}\nID: <code>{user.id}</code>\n"
        f"Username: @{user.username or '-'}\nData centre: {user.dc_id or '-'}")


@command("ping", help="Response time")
async def ping(client, message):
    start = time.perf_counter()
    reply = await message.reply_text("Pong…")
    await reply.edit_text(f"Pong: {(time.perf_counter() - start) * 1000:.0f} ms")


@command("alive", help="Check the bot is running")
async def alive(client, message):
    await message.reply_text("DownTownVilla V3 2027 is running.")


@command("system", help="Server usage", admin=True)
async def system(client, message):
    hours, rest = divmod(int(time.time() - _STARTED), 3600)
    await message.reply_text(
        f"Uptime: {hours}h {rest // 60}m\nCPU: {psutil.cpu_percent()}%\n"
        f"RAM: {psutil.virtual_memory().percent}%\nDisk: {psutil.disk_usage('/').percent}%")


@command("stickerid", help="Reply to a sticker to get its ID")
async def sticker_id(client, message):
    sticker = getattr(message.reply_to_message, "sticker", None)
    await message.reply_text(
        f"<code>{sticker.file_id}</code>" if sticker else "Reply to a sticker.")
