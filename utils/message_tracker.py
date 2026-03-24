"""
Хранит ID последнего бот-сообщения для каждого пользователя.
Стратегия «чистого чата»:
  1. Входящее сообщение пользователя (нажатие кнопки меню) удаляется.
  2. Предыдущее бот-сообщение удаляется.
  3. Новое сообщение отправляется внизу чата.
"""
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import Message

_last: dict[int, int] = {}  # telegram_id → message_id
_menu_anchor: dict[int, int] = {}  # telegram_id → message_id c постоянной reply-клавиатурой


def remember(user_id: int, msg_id: int) -> None:
    _last[user_id] = msg_id


def get_last(user_id: int) -> int | None:
    return _last.get(user_id)


def forget(user_id: int) -> None:
    _last.pop(user_id, None)


def remember_menu_anchor(user_id: int, msg_id: int) -> None:
    _menu_anchor[user_id] = msg_id


def get_menu_anchor(user_id: int) -> int | None:
    return _menu_anchor.get(user_id)


async def try_edit(bot, chat_id: int, user_id: int, text: str, reply_markup=None) -> bool:
    """
    Редактирует последнее сохранённое сообщение бота.
    Возвращает True при успехе (в т.ч. если текст не изменился).
    """
    last_id = _last.get(user_id)
    if not last_id:
        return False
    try:
        await bot.edit_message_text(
            text=text,
            chat_id=chat_id,
            message_id=last_id,
            reply_markup=reply_markup,
        )
        return True
    except TelegramBadRequest as e:
        if "message is not modified" in str(e).lower():
            return True  # текст не изменился — всё ок
        return False
    except Exception:
        return False


async def send_or_edit(
    message: Message,
    text: str,
    reply_markup=None,
) -> None:
    """
    Главный помощник для кнопок reply-клавиатуры.
    Удаляет сообщение пользователя и предыдущее бот-сообщение,
    затем отправляет новое внизу чата.
    """
    user_id = message.from_user.id

    # Удаляем сообщение пользователя (нажатую кнопку)
    try:
        await message.delete()
    except Exception:
        pass

    # Удаляем предыдущее бот-сообщение (в т.ч. приветственное)
    last_id = get_last(user_id)
    if last_id:
        try:
            await message.bot.delete_message(chat_id=message.chat.id, message_id=last_id)
        except Exception:
            pass

    # Всегда отправляем новое сообщение внизу чата
    msg = await message.answer(text, reply_markup=reply_markup)
    remember(user_id, msg.message_id)
