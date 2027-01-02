"""/font text · /img (reply to a photo; needs IMGBB_API_KEY)."""
import base64
import html

import aiohttp

from core.config import env_str
from core.feature import command

_UPPER, _LOWER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz"


def _style(upper_start: int, lower_start: int):
    table = {c: chr(upper_start + i) for i, c in enumerate(_UPPER)}
    table.update({c: chr(lower_start + i) for i, c in enumerate(_LOWER)})
    return str.maketrans(table)


STYLES = {
    "Bold": _style(0x1D5D4, 0x1D5EE),
    "Italic": _style(0x1D608, 0x1D622),
    "Mono": _style(0x1D670, 0x1D68A),
    "Wide": _style(0xFF21, 0xFF41),
    "Circled": _style(0x24B6, 0x24D0),
    "Small caps": str.maketrans(_LOWER, "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢ"),
}


@command("font", help="Stylish text: /font your words")
async def font(client, message):
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        return await message.reply_text("Use: /font your words")
    text = parts[1][:200]
    await message.reply_text("\n".join(
        f"{name}: <code>{html.escape(text.translate(t))}</code>" for name, t in STYLES.items()))


@command("img", help="Reply to a photo to get a web link", private=True)
async def image_link(client, message):
    key = env_str("IMGBB_API_KEY")
    photo = getattr(message.reply_to_message, "photo", None)
    if not key:
        return await message.reply_text("Image links are off (IMGBB_API_KEY is not set).")
    if not photo:
        return await message.reply_text("Reply to a photo.")
    data = await client.download_media(photo.file_id, in_memory=True)
    form = {"key": key, "image": base64.b64encode(data.getvalue()).decode()}
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as http:
        async with http.post("https://api.imgbb.com/1/upload", data=form) as response:
            payload = await response.json()
    url = (payload.get("data") or {}).get("url")
    await message.reply_text(url or "Upload failed.")
