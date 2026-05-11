import asyncio
import logging

from aiogram import Router, Bot, F
from aiogram.types import Message

from config import ADMIN_CHAT_ID
from services.user_service import get_or_create_user
from db.sqlite import get_last_message_id, set_last_message_id, save_message_map

router = Router()


def build_footer(user: dict) -> str:
    uid  = user["user_id"]
    code = user["internal_code"]
    link = f"tg://openmessage?user_id={uid}"
    if user["username"]:
        plain  = f"@{user['username']}"
        linked = f'<a href="{link}">{user["username"]}</a>'
    else:
        plain  = "no username"
        linked = f'<a href="{link}">no username</a>'
    return f"{plain} · {linked} · {code}"


async def forward_to_admin(bot: Bot, user: dict, message: Message):
    footer  = build_footer(user)
    last_id = await get_last_message_id(user["user_id"])
    sent_msg = None

    def with_footer(caption: str | None = None) -> str:
        base = (caption.strip() + "\n\n") if caption and caption.strip() else ""
        return base + footer

    if message.text:
        sent_msg = await bot.send_message(
            chat_id=ADMIN_CHAT_ID,
            text=f"{message.text}\n\n{footer}",
            reply_to_message_id=last_id,
            parse_mode="HTML",
        )
    elif message.photo:
        sent_msg = await bot.send_photo(
            chat_id=ADMIN_CHAT_ID, photo=message.photo[-1].file_id,
            caption=with_footer(message.caption),
            reply_to_message_id=last_id, parse_mode="HTML",
        )
    elif message.video:
        sent_msg = await bot.send_video(
            chat_id=ADMIN_CHAT_ID, video=message.video.file_id,
            caption=with_footer(message.caption),
            reply_to_message_id=last_id, parse_mode="HTML",
        )
    elif message.voice:
        sent_msg = await bot.send_voice(
            chat_id=ADMIN_CHAT_ID, voice=message.voice.file_id,
            caption=footer, reply_to_message_id=last_id, parse_mode="HTML",
        )
    elif message.document:
        sent_msg = await bot.send_document(
            chat_id=ADMIN_CHAT_ID, document=message.document.file_id,
            caption=with_footer(message.caption),
            reply_to_message_id=last_id, parse_mode="HTML",
        )
    elif message.animation:
        sent_msg = await bot.send_animation(
            chat_id=ADMIN_CHAT_ID, animation=message.animation.file_id,
            caption=with_footer(message.caption),
            reply_to_message_id=last_id, parse_mode="HTML",
        )
    elif message.sticker:
        sticker_msg = await bot.send_sticker(
            chat_id=ADMIN_CHAT_ID, sticker=message.sticker.file_id,
            reply_to_message_id=last_id,
        )
        await save_message_map(sticker_msg.message_id, user["user_id"])
        sent_msg = await bot.send_message(
            chat_id=ADMIN_CHAT_ID, text=f"🗒 {footer}",
            reply_to_message_id=sticker_msg.message_id, parse_mode="HTML",
        )

    if sent_msg:
        await save_message_map(sent_msg.message_id, user["user_id"])
        await set_last_message_id(user["user_id"], sent_msg.message_id)


async def delete_later(msg: Message, delay: int = 3):
    await asyncio.sleep(delay)
    try:
        await msg.delete()
    except Exception:
        pass


# Только приватные чаты, только НЕ команды (/start и т.д.)
@router.message(
    F.chat.type == "private",
    ~F.text.startswith("/"),
    F.text | F.photo | F.video | F.voice | F.document | F.animation | F.sticker,
)
async def handle_any_message(message: Message, bot: Bot):
    user = await get_or_create_user(
        user_id=message.from_user.id,
        username=message.from_user.username,
    )

    if user.get("banned"):
        await message.answer("Вы заблокированы и не можете отправлять сообщения.")
        return

    await forward_to_admin(bot, user, message)
    conf = await message.answer("Спасибо за ваше обращение! Ожидайте ответа.")
    asyncio.create_task(delete_later(conf, delay=3))


@router.message(F.chat.type == "private", F.text == "/start")
async def cmd_start(message: Message, bot: Bot):
    await message.answer(
        "ㅤㅤhihii! 언제 ；ваше сообщение обязательно должно содержать :\n"
        "О1. ссылку на гс & юз для гс & есть ли оппонент\n"
        "О2. валюту и желаемую услугу\n\n"
        "ㅤㅤответ придёт в течение 3х часов, график работы шопа : 10:00–20:00 по мск. "
        "можете писать по заказам в любое время, но принимать мы будем около этого времени."
    )