from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from database.requests import get_or_create_user
from filters import IsAdmin
from keyboards.client_kb import main_menu_kb
from utils.message_tracker import get_menu_anchor, remember, remember_menu_anchor

router = Router()

WELCOME_TEXT = (
    "👋 Добро пожаловать в <b>Студию «Глиняные руки»</b>!\n\n"
    "Мы проводим творческие мастер-классы по лепке, росписи, вышивке "
    "и созданию декора. 🎨\n\n"
    "Здесь каждый найдёт занятие для души — от новичков до опытных мастеров. "
    "Выберите раздел ниже 👇"
)


@router.message(CommandStart())
async def cmd_start(message: Message, session: AsyncSession) -> None:
    await get_or_create_user(
        db=session,
        telegram_id=message.from_user.id,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name,
        username=message.from_user.username,
    )
    admin = await IsAdmin()(message, session=session)
    user_id = message.from_user.id

    old_anchor_id = get_menu_anchor(user_id)
    if old_anchor_id:
        try:
            await message.bot.delete_message(chat_id=message.chat.id, message_id=old_anchor_id)
        except Exception:
            pass

    msg = await message.answer(WELCOME_TEXT)
    remember(user_id, msg.message_id)

    anchor = await message.answer(
        "⬇️ Главное меню",
        reply_markup=main_menu_kb(is_admin=admin),
    )
    remember_menu_anchor(user_id, anchor.message_id)


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    text = (
        "📋 <b>Доступные разделы:</b>\n\n"
        "📅 <b>Записаться на мастер-класс</b> — каталог МК с расписанием\n"
        "📋 <b>Мои записи</b> — ваши активные записи\n"
        "ℹ️ <b>О нас</b> — информация о студии, мастерах, FAQ\n"
        "📞 <b>Контакты</b> — адрес, телефон, соцсети\n\n"
        "По любым вопросам пишите нам: @glinyanye_ruki_support"
    )
    await message.answer(text)
