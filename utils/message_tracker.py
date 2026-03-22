"""
Хранит ID последнего бот-сообщения для каждого пользователя.
Позволяет редактировать его вместо отправки нового.
"""
from aiogram.types import Message

_last: dict[int, int] = {}  # telegram_id → message_id


def remember(user_id: int, msg_id: int) -> None:
    _last[user_id] = msg_id


def forget(user_id: int) -> None:
    _last.pop(user_id, None)


async def send_or_edit(
    message: Message,
    text: str,
    reply_markup=None,
) -> None:
    """
    Пытается отредактировать предыдущее сообщение бота.
    Если не получается (устарело, содержит фото и т.д.) — отправляет новое.
    Всегда обновляет трекер.
    """
    user_id = message.from_user.id
    last_id = _last.get(user_id)

    if last_id:
        try:
            await message.bot.edit_message_text(
                text=text,
                chat_id=message.chat.id,
                message_id=last_id,
                reply_markup=reply_markup,
            )
            return
        except Exception:
            pass  # Сообщение устарело или нельзя редактировать

    msg = await message.answer(text, reply_markup=reply_markup)
    remember(user_id, msg.message_id)
