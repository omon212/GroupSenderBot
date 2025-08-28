import asyncio
from typing import List, Dict

from aiogram import types
from aiogram.utils.exceptions import BadRequest

from loader import dp, bot
from data.config import ADMINS as RAW_ADMINS


def normalize_admins_list(raw_list) -> set[int]:
    ids: set[int] = set()
    if not raw_list:
        return ids
    for v in raw_list:
        try:
            v = (v or "").strip()
            if not v:
                continue
            ids.add(int(v))
        except Exception:
            continue
    return ids


ADMINS: set[int] = normalize_admins_list(RAW_ADMINS)

BATCH_SIZE = 25


def display_name(u: dict) -> str:
    if u.get("username"):
        return f"@{u['username']}"
    full_name = " ".join(
        [p for p in [u.get("first_name"), u.get("last_name")] if p]
    ).strip() or "User"
    return f'<a href="tg://user?id={u["id"]}">{full_name}</a>'


def chunked(seq: List[str], size: int) -> List[List[str]]:
    return [seq[i: i + size] for i in range(0, len(seq), size)]


@dp.message_handler(commands=["all"])
async def mention_all(message: types.Message):
    if message.from_user.id not in ADMINS:
        return await message.reply("Sizda ruxsat yo'q. Bu komanda faqat adminlar uchun.")
    if message.chat.type not in ("group", "supergroup"):
        return await message.reply("Bu komanda faqat guruhda ishlaydi.")
    chat_id = message.chat.id
    users: Dict[int, dict] = {}
    try:
        for a in await bot.get_chat_administrators(chat_id):
            u = a.user
            users[u.id] = {
                "id": u.id,
                "username": u.username,
                "first_name": u.first_name,
                "last_name": u.last_name,
            }
    except Exception:
        pass
    try:
        async for m in bot.iter_history(chat_id, limit=200):
            if m.from_user:
                u = m.from_user
                users[u.id] = {
                    "id": u.id,
                    "username": u.username,
                    "first_name": u.first_name,
                    "last_name": u.last_name,
                }
            if m.reply_to_message and m.reply_to_message.from_user:
                u = m.reply_to_message.from_user
                users[u.id] = {
                    "id": u.id,
                    "username": u.username,
                    "first_name": u.first_name,
                    "last_name": u.last_name,
                }
    except Exception:
        pass

    me = await bot.get_me()
    users.pop(me.id, None)

    if not users:
        return await message.reply("A'zolar ro'yxati topilmadi. Bir ozdan keyin yana urinib ko'ring.")

    mentions = [display_name(u) for u in users.values()]
    if not mentions:
        return await message.reply("Mention uchun username yoki ism topilmadi.")
    groups = chunked(mentions, BATCH_SIZE)
    sent = 0
    for group in groups:
        text = " ".join(group)
        try:
            await bot.send_message(
                chat_id,
                text,
                parse_mode="HTML",
                disable_web_page_preview=True,
            )
            sent += 1
            await asyncio.sleep(1.0)
        except BadRequest:
            await asyncio.sleep(0.7)
        except Exception:
            await asyncio.sleep(1.2)

    await message.reply(f"/all bajarildi. Yuborilgan bloklar: {sent}/{len(groups)}")
