from aiogram import F, Router
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from database.requests import (
    count_active_registrations,
    count_users,
    get_popular_workshops,
    get_upcoming_sessions,
)
from filters import IsAdmin
from keyboards.admin_kb import back_to_admin_kb
from utils.helpers import format_date_short, format_time

router = Router()
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.callback_query(F.data == "admin_stats")
async def show_stats(callback: CallbackQuery, session: AsyncSession) -> None:
    total_users = await count_users(session)
    active_registrations = await count_active_registrations(session)
    upcoming = await get_upcoming_sessions(session)
    popular = await get_popular_workshops(session, limit=5)

    popular_lines = ""
    if popular:
        popular_lines = "\n\n🏆 <b>Популярные МК:</b>\n"
        for i, (title, cnt) in enumerate(popular, 1):
            popular_lines += f"{i}. {title} — {cnt} зап.\n"

    upcoming_lines = ""
    if upcoming:
        upcoming_lines = "\n\n📅 <b>Ближайшие сеансы:</b>\n"
        for ses in upcoming[:5]:
            from database.requests import count_active_registrations_for_session
            booked = await count_active_registrations_for_session(session, ses.id)
            upcoming_lines += (
                f"• {ses.workshop.title[:25]} — "
                f"{format_date_short(ses.date)} {format_time(ses.time)} "
                f"({booked}/{ses.max_participants})\n"
            )

    text = (
        "📊 <b>Статистика бота</b>\n\n"
        f"👤 Всего пользователей: <b>{total_users}</b>\n"
        f"📋 Активных записей: <b>{active_registrations}</b>\n"
        f"📅 Предстоящих сеансов: <b>{len(upcoming)}</b>"
        f"{popular_lines}"
        f"{upcoming_lines}"
    )

    await callback.message.edit_text(text, reply_markup=back_to_admin_kb())
    await callback.answer()
