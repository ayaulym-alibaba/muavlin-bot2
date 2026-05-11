from aiogram import Router, Bot, F
from aiogram.types import Message

from config import ADMIN_CHAT_ID
from db.sqlite import get_user_id_by_message, set_last_message_id, set_banned, get_user

router = Router()


@router.message(F.chat.id == ADMIN_CHAT_ID, F.text == "/ban", F.reply_to_message.as_("replied"))
async def cmd_ban(message: Message, bot: Bot, replied: Message):
    user_id = await get_user_id_by_message(replied.message_id)
    if user_id is None:
        await message.reply("Не удалось найти пользователя.")
        return
    await set_banned(user_id, True)
    user = await get_user(user_id)
    name = f"@{user['username']}" if user and user["username"] else str(user_id)
    await message.reply(f"🚫 {name} заблокирован.")
    try:
        await bot.send_message(user_id, "Вы были заблокированы администратором.")
    except Exception:
        pass


@router.message(F.chat.id == ADMIN_CHAT_ID, F.text == "/unban", F.reply_to_message.as_("replied"))
async def cmd_unban(message: Message, bot: Bot, replied: Message):
    user_id = await get_user_id_by_message(replied.message_id)
    if user_id is None:
        await message.reply("Не удалось найти пользователя.")
        return
    await set_banned(user_id, False)
    user = await get_user(user_id)
    name = f"@{user['username']}" if user and user["username"] else str(user_id)
    await message.reply(f"✅ {name} разблокирован.")
    try:
        await bot.send_message(user_id, "Вы были разблокированы.")
    except Exception:
        pass


@router.message(F.chat.id == ADMIN_CHAT_ID, F.reply_to_message.as_("replied"))
async def handle_admin_reply(message: Message, bot: Bot, replied: Message):
    if message.from_user.is_bot:
        return

    user_id = await get_user_id_by_message(replied.message_id)
    if user_id is None:
        return

    try:
        await bot.copy_message(
            chat_id=user_id,
            from_chat_id=ADMIN_CHAT_ID,
            message_id=message.message_id,
        )
        await set_last_message_id(user_id, message.message_id)
    except Exception as e:
        await message.reply(f"Отправка не состоялась: {e}")