"""
Хранит ID последнего бот-сообщения для каждого пользователя.
При ответе на кнопку главного меню:
  1. Удаляет сообщение пользователя (нажатие кнопки)
  2. Редактирует предыдущее бот-сообщение вместо отправки нового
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
    user_id = message.from_user.id

    # Удаляем сообщение пользователя (кнопку которую он нажал)
    try:
        await message.delete()
    except Exception:
        pass

    # Пробуем отредактировать предыдущее бот-сообщение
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
            pass  # Сообщение устарело или удалено — отправим новое

    msg = await message.answer(text, reply_markup=reply_markup)
    remember(user_id, msg.message_id)
