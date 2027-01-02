"""/plan /myplan /redeem /gencode"""
import secrets
import time
from datetime import datetime

from core import config
from core.feature import coll, command
from plugins.premium import state as premium


@command("plan", help="Premium plans")
async def plan(client, message):
    await message.reply_text(
        f"To get premium, contact the owner: {config.OWNER_LNK}\n"
        "Already have a code? Send /redeem CODE")


@command("myplan", help="Your premium status")
async def my_plan(client, message):
    if not await premium.is_premium(message.from_user.id):
        return await message.reply_text("You have no active plan. See /plan")
    doc = await premium.get_user(message.from_user.id)
    until = datetime.fromtimestamp(doc["expires_at"]).strftime("%d %b %Y")
    await message.reply_text(f"Premium is active until <b>{until}</b>.")


@command("gencode", help="Make redeem codes: /gencode months [count]", admin=True)
async def gencode(client, message):
    try:
        months = int(message.command[1])
        count = int(message.command[2]) if len(message.command) > 2 else 1
        assert 1 <= months <= 36 and 1 <= count <= 50
    except (IndexError, ValueError, AssertionError):
        return await message.reply_text("Use: /gencode MONTHS [COUNT] (max 36 months, 50 codes)")
    codes = [f"DTV-{secrets.token_hex(6).upper()}" for _ in range(count)]
    await coll("redeem_codes").insert_many(
        [{"_id": c, "months": months, "used_by": None} for c in codes])
    await message.reply_text("\n".join(f"<code>{c}</code>" for c in codes))


@command("redeem", help="Use a premium code", private=True)
async def redeem(client, message):
    if len(message.command) < 2:
        return await message.reply_text("Use: /redeem CODE")
    user = message.from_user
    codes = coll("redeem_codes")
    code = message.command[1].strip().upper()
    # one atomic update, so a code can never be used twice
    doc = await codes.find_one_and_update(
        {"_id": code, "used_by": None}, {"$set": {"used_by": user.id, "used_at": time.time()}})
    if not doc:
        return await message.reply_text("That code is wrong or already used.")
    if not await premium.add_premium_user(user.id, user.username or "", doc["months"], 0, f"code {code}"):
        await codes.update_one({"_id": code}, {"$set": {"used_by": None}})
        return await message.reply_text("Could not activate right now. Try again later.")
    await message.reply_text(f"Premium added: {doc['months']} month(s). See /myplan")
