"""Copy this file to plugins/features/my_feature.py, edit it, restart the bot."""
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from core.feature import button, coll, command


@command("hello", help="Say hello")          # add admin=True for owners only
async def hello(client, message):
    await coll("hello_counts").update_one(
        {"_id": message.from_user.id}, {"$inc": {"n": 1}}, upsert=True)
    await message.reply_text("Hello!", reply_markup=InlineKeyboardMarkup(
        [[InlineKeyboardButton("Tap me", callback_data="hello:tap")]]))


@button("hello")
async def tapped(client, query):
    await query.answer("You tapped it")
