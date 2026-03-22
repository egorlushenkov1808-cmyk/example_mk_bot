from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from filters import IsAdmin
from keyboards.admin_kb import admin_panel_kb
from utils.message_tracker import send_or_edit

router = Router()
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())

_PANEL_TEXT = "🔧 <b>Панель администратора</b>\n\nВыберите раздел:"


@router.message(Command("admin"))
async def cmd_admin(message: Message) -> None:
    await send_or_edit(message, _PANEL_TEXT, reply_markup=admin_panel_kb())


@router.message(F.text == "🔧 Панель администратора")
async def btn_admin(message: Message) -> None:
    await send_or_edit(message, _PANEL_TEXT, reply_markup=admin_panel_kb())


@router.callback_query(F.data == "admin_panel")
async def admin_panel(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text(_PANEL_TEXT, reply_markup=admin_panel_kb())
    await callback.answer()
