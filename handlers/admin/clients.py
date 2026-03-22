from aiogram import F, Router
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from database.requests import get_session, get_session_registrations, get_upcoming_sessions
from filters import IsAdmin
from keyboards.admin_kb import admin_clients_sessions_kb, admin_panel_kb, back_to_admin_kb
from keyboards.callbacks import AdminSessionCb
from utils.helpers import format_date_ru, format_time

router = Router()
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.callback_query(F.data == "admin_clients")
async def choose_session_for_clients(
    callback: CallbackQuery, session: AsyncSession
) -> None:
    sessions = await get_upcoming_sessions(session)
    if not sessions:
        await callback.message.edit_text(
            "Нет предстоящих сеансов с записями.",
            reply_markup=back_to_admin_kb(),
        )
        await callback.answer()
        return

    await callback.message.edit_text(
        "👥 <b>Записи клиентов</b>\n\nВыберите сеанс:",
        reply_markup=admin_clients_sessions_kb(sessions),
    )
    await callback.answer()


@router.callback_query(AdminSessionCb.filter(F.action == "clients"))
async def show_session_clients(
    callback: CallbackQuery, callback_data: AdminSessionCb, session: AsyncSession
) -> None:
    ses = await get_session(session, callback_data.id)
    if not ses:
        await callback.answer("Сеанс не найден.", show_alert=True)
        return

    registrations = await get_session_registrations(session, ses.id)
    wsh = ses.workshop

    header = (
        f"👥 <b>Участники сеанса</b>\n\n"
        f"🎭 {wsh.title}\n"
        f"📅 {format_date_ru(ses.date)} в {format_time(ses.time)}\n"
        f"📍 {ses.location or 'уточняется'}\n\n"
        f"Записано: <b>{len(registrations)}</b> / {ses.max_participants}\n"
    )

    if not registrations:
        await callback.message.edit_text(
            header + "\n<i>Записей пока нет.</i>",
            reply_markup=back_to_admin_kb(),
        )
        await callback.answer()
        return

    lines = []
    for i, reg in enumerate(registrations, 1):
        username = f"@{reg.user.username}" if reg.user and reg.user.username else "—"
        attended_mark = " ✅" if reg.attended else ""
        lines.append(
            f"{i}. <b>{reg.client_name}</b>{attended_mark}\n"
            f"   📱 {reg.phone}  |  TG: {username}"
        )

    body = "\n".join(lines)
    full_text = header + "\n" + body

    # Если текст слишком длинный, отправляем как отдельное сообщение
    if len(full_text) > 4000:
        await callback.message.edit_text(header, reply_markup=back_to_admin_kb())
        # Дробим участников на части по 20
        chunk_size = 20
        for chunk_start in range(0, len(lines), chunk_size):
            chunk = lines[chunk_start : chunk_start + chunk_size]
            await callback.message.answer("\n".join(chunk))
    else:
        await callback.message.edit_text(full_text, reply_markup=back_to_admin_kb())

    await callback.answer()
