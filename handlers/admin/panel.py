from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from filters import IsAdmin
from keyboards.admin_kb import admin_panel_kb
from utils.message_tracker import remember

router = Router()
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.message(Command("admin"))
async def cmd_admin(message: Message) -> None:
    msg = await message.answer(
        "🔧 <b>Панель администратора</b>\n\nВыберите раздел:",
        reply_markup=admin_panel_kb(),
    )
    remember(message.from_user.id, msg.message_id)


@router.message(F.text == "🔧 Панель администратора")
async def btn_admin(message: Message) -> None:
    msg = await message.answer(
        "🔧 <b>Панель администратора</b>\n\nВыберите раздел:",
        reply_markup=admin_panel_kb(),
    )
    remember(message.from_user.id, msg.message_id)


@router.callback_query(F.data == "admin_panel")
async def admin_panel(callback: CallbackQuery, state: FSMContext) -> None:
    # Сбрасываем любое активное FSM-состояние при возврате в панель
    await state.clear()
    await callback.message.edit_text(
        "🔧 <b>Панель администратора</b>\n\nВыберите раздел:",
        reply_markup=admin_panel_kb(),
    )
    await callback.answer()
