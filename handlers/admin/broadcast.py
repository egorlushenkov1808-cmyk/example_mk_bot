import asyncio

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from database.requests import (
    get_all_users,
    get_session,
    get_session_registrations,
    get_upcoming_sessions,
)
from filters import IsAdmin
from keyboards.admin_kb import admin_panel_kb, back_to_admin_kb, broadcast_confirm_kb, broadcast_target_kb
from keyboards.callbacks import BroadcastTargetCb
from states.states import BroadcastStates

router = Router()
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.callback_query(F.data == "admin_broadcast")
async def broadcast_start(callback: CallbackQuery, session: AsyncSession) -> None:
    sessions = await get_upcoming_sessions(session)
    await callback.message.edit_text(
        "📢 <b>Рассылка</b>\n\nВыберите аудиторию:",
        reply_markup=broadcast_target_kb(sessions),
    )
    await callback.answer()


@router.callback_query(BroadcastTargetCb.filter())
async def broadcast_target(
    callback: CallbackQuery,
    callback_data: BroadcastTargetCb,
    state: FSMContext,
) -> None:
    await state.update_data(
        broadcast_target=callback_data.target,
        broadcast_session_id=callback_data.session_id,
    )
    await state.set_state(BroadcastStates.waiting_message)

    if callback_data.target == "all":
        target_label = "всем клиентам"
    else:
        target_label = "участникам выбранного сеанса"

    await callback.message.edit_text(
        f"📢 Рассылка → <b>{target_label}</b>\n\n"
        "Введите текст сообщения (поддерживается HTML-разметка):\n\n"
        "<i>Пример: <b>жирный</b>, <i>курсив</i>, <a href='https://...'>ссылка</a></i>"
    )
    await callback.answer()


@router.message(BroadcastStates.waiting_message)
async def broadcast_message_entered(message: Message, state: FSMContext) -> None:
    text = message.text or message.caption or ""
    if not text.strip():
        await message.answer("Сообщение не может быть пустым. Введите текст:")
        return

    await state.update_data(broadcast_text=text)
    await state.set_state(BroadcastStates.confirming)

    await message.answer(
        f"📋 <b>Предпросмотр сообщения:</b>\n\n"
        f"───────────────────\n"
        f"{text}\n"
        f"───────────────────\n\n"
        "Отправить?",
        reply_markup=broadcast_confirm_kb(),
    )


@router.callback_query(F.data == "broadcast_edit", BroadcastStates.confirming)
async def broadcast_edit(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(BroadcastStates.waiting_message)
    await callback.message.edit_text(
        "Введите новый текст сообщения:"
    )
    await callback.answer()


@router.callback_query(F.data == "broadcast_send", BroadcastStates.confirming)
async def broadcast_send(
    callback: CallbackQuery,
    state: FSMContext,
    session: AsyncSession,
    bot: Bot,
) -> None:
    data = await state.get_data()
    await state.clear()

    text = data["broadcast_text"]
    target = data["broadcast_target"]
    session_id = data.get("broadcast_session_id", 0)

    # Собираем список получателей
    if target == "all":
        users = await get_all_users(session)
        telegram_ids = [u.telegram_id for u in users]
    else:
        registrations = await get_session_registrations(session, session_id)
        telegram_ids = [
            reg.user.telegram_id for reg in registrations if reg.user
        ]

    if not telegram_ids:
        await callback.message.edit_text(
            "❌ Нет получателей для рассылки.",
            reply_markup=back_to_admin_kb(),
        )
        await callback.answer()
        return

    await callback.message.edit_text(
        f"⏳ Отправляю сообщения ({len(telegram_ids)} получателей)..."
    )

    sent = 0
    failed = 0
    for tg_id in telegram_ids:
        try:
            await bot.send_message(tg_id, text)
            sent += 1
        except Exception:
            failed += 1
        await asyncio.sleep(0.05)  # защита от флуда Telegram

    await callback.message.edit_text(
        f"✅ <b>Рассылка завершена</b>\n\n"
        f"📨 Отправлено: {sent}\n"
        f"❌ Не доставлено: {failed}",
        reply_markup=admin_panel_kb(),
    )
    await callback.answer()


@router.callback_query(F.data == "admin_panel", BroadcastStates())
async def cancel_broadcast(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text(
        "🔧 <b>Панель администратора</b>\n\nВыберите раздел:",
        reply_markup=admin_panel_kb(),
    )
    await callback.answer()
