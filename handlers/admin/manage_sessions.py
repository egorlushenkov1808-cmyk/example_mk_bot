from aiogram import Bot, F, Router
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from database.requests import (
    cancel_session_db,
    count_active_registrations_for_session,
    get_all_sessions,
    get_session,
)
from filters import IsAdmin
from keyboards.admin_kb import (
    admin_cancel_session_confirm_kb,
    admin_panel_kb,
    admin_session_detail_kb,
    admin_sessions_kb,
)
from keyboards.callbacks import AdminSessionCb
from utils.helpers import format_date_ru, format_duration, format_price, format_time

router = Router()
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.callback_query(F.data == "admin_sessions")
async def show_sessions(callback: CallbackQuery, session: AsyncSession) -> None:
    sessions = await get_all_sessions(session)
    if not sessions:
        await callback.message.edit_text(
            "Сеансов пока нет. Добавьте первый через «➕ Добавить сеанс».",
            reply_markup=admin_panel_kb(),
        )
        await callback.answer()
        return

    await callback.message.edit_text(
        f"📋 <b>Все сеансы</b> ({len(sessions)} шт.):\n\n"
        "✅ — активный  ❌ — отменённый\n\n"
        "Выберите сеанс для управления:",
        reply_markup=admin_sessions_kb(sessions),
    )
    await callback.answer()


@router.callback_query(AdminSessionCb.filter(F.action == "view"))
async def session_detail(
    callback: CallbackQuery, callback_data: AdminSessionCb, session: AsyncSession
) -> None:
    ses = await get_session(session, callback_data.id)
    if not ses:
        await callback.answer("Сеанс не найден.", show_alert=True)
        return

    booked = await count_active_registrations_for_session(session, ses.id)
    free = max(0, ses.max_participants - booked)
    wsh = ses.workshop
    status_label = {
        "active": "✅ Активен",
        "cancelled": "❌ Отменён",
        "completed": "🏁 Завершён",
    }.get(ses.status, ses.status)

    text = (
        f"📋 <b>Сеанс #{ses.id}</b>\n\n"
        f"🎭 {wsh.title}\n"
        f"👨‍🎨 Мастер: {wsh.master_name or 'не указан'}\n"
        f"💰 Стоимость: {format_price(wsh.price)}\n"
        f"⏱ Длительность: {format_duration(wsh.duration_minutes)}\n\n"
        f"📅 Дата: <b>{format_date_ru(ses.date)}</b>\n"
        f"🕐 Время: <b>{format_time(ses.time)}</b>\n"
        f"📍 Место: <b>{ses.location or 'не указано'}</b>\n"
        f"👥 Записано: <b>{booked}</b> / {ses.max_participants} (свободно: {free})\n"
        f"📌 Статус: {status_label}"
    )

    await callback.message.edit_text(
        text, reply_markup=admin_session_detail_kb(ses.id, ses.status)
    )
    await callback.answer()


@router.callback_query(AdminSessionCb.filter(F.action == "cancel"))
async def ask_cancel_session(
    callback: CallbackQuery, callback_data: AdminSessionCb, session: AsyncSession
) -> None:
    ses = await get_session(session, callback_data.id)
    if not ses:
        await callback.answer("Сеанс не найден.", show_alert=True)
        return

    booked = await count_active_registrations_for_session(session, ses.id)
    warning = (
        f"\n\n⚠️ Записано <b>{booked} чел.</b> — они получат уведомление об отмене."
        if booked > 0
        else ""
    )

    await callback.message.edit_text(
        f"❓ Вы уверены, что хотите <b>отменить сеанс</b>?\n\n"
        f"🎭 {ses.workshop.title}\n"
        f"📅 {format_date_ru(ses.date)} в {format_time(ses.time)}"
        f"{warning}",
        reply_markup=admin_cancel_session_confirm_kb(ses.id),
    )
    await callback.answer()


@router.callback_query(AdminSessionCb.filter(F.action == "confirm_cancel"))
async def do_cancel_session(
    callback: CallbackQuery,
    callback_data: AdminSessionCb,
    session: AsyncSession,
    bot: Bot,
) -> None:
    ses = await get_session(session, callback_data.id)
    if not ses:
        await callback.answer("Сеанс не найден.", show_alert=True)
        return

    wsh_title = ses.workshop.title
    session_info = f"{format_date_ru(ses.date)} в {format_time(ses.time)}"

    telegram_ids = await cancel_session_db(session, ses.id)

    # Уведомляем записавшихся клиентов
    notified = 0
    for tg_id in telegram_ids:
        try:
            await bot.send_message(
                tg_id,
                f"❌ <b>Сеанс отменён</b>\n\n"
                f"К сожалению, мастер-класс «{wsh_title}» "
                f"{session_info} отменяется.\n\n"
                f"Приносим извинения за неудобства. "
                f"Запишитесь на другой удобный сеанс в боте.",
            )
            notified += 1
        except Exception:
            pass

    note = f"\nУведомлено клиентов: {notified}" if telegram_ids else ""

    await callback.message.edit_text(
        f"✅ Сеанс успешно отменён.\n"
        f"🎭 {wsh_title} — {session_info}{note}",
        reply_markup=admin_panel_kb(),
    )
    await callback.answer()
