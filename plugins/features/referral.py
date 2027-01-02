"""/refer: invite friends, earn premium. REFERRALS_PER_REWARD=0 turns rewards off."""
from pymongo.errors import DuplicateKeyError
from pyrogram import Client, filters

from core.config import env_int
from core.feature import coll, command, logger
from database import db_registry
from plugins.premium import state as premium

NEEDED = env_int("REFERRALS_PER_REWARD", 10)


@command("refer", help="Your invite link", private=True)
async def refer(client, message):
    uid = message.from_user.id
    total = await coll("referrals").count_documents({"by": uid})
    goal = f"\nEvery {NEEDED} friends = 1 month premium." if NEEDED else ""
    await message.reply_text(
        f"Your link: https://t.me/{client.me.username}?start=ref_{uid}\n"
        f"Friends joined: <b>{total}</b>{goal}")


# Runs before the normal /start handlers and lets them continue afterwards.
@Client.on_message(filters.private & filters.regex(r"^/start ref_(\d+)$"), group=-20000)
async def referred_start(client, message):
    try:
        referrer, uid = int(message.matches[0].group(1)), message.from_user.id
        users = db_registry.get_user_db()
        if referrer == uid or users is None:
            return
        if await users["users"].find_one({"$or": [{"user_id": uid}, {"id": uid}]}):
            return  # only brand new users count
        if not await users["users"].find_one({"$or": [{"user_id": referrer}, {"id": referrer}]}):
            return
        try:
            await coll("referrals").insert_one({"_id": uid, "by": referrer})
        except DuplicateKeyError:
            return
        total = await coll("referrals").count_documents({"by": referrer})
        if NEEDED and total % NEEDED == 0:
            await premium.add_premium_user(referrer, months=1, notes="referral reward")
            await client.send_message(referrer, "You earned 1 month of premium. Thank you!")
    except Exception:
        logger.exception("referral failed")
