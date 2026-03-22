from aiogram import F, Router
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from database.requests import (
    count_active_registrations_for_session,
    get_categories,
    get_category,
    get_session,
    get_sessions_by_workshop,
    get_workshop,
    get_workshops_by_category,
)
from keyboards.callbacks import CategoryCb, SessionCb, WorkshopCb
from keyboards.client_kb import (
    categories_kb,
    session_detail_kb,
    sessions_kb,
    workshops_kb,
    main_menu_kb,
)
from utils.helpers import format_date_ru, format_price, format_duration, format_time

router = Router()


@router.message(F.text == "📅 Записаться на мастер-класс")
async def show_categories(message: Message, session: AsyncSession) -> None:
    categories = await get_categories(session)
    if not categories:
        await message.answer("К сожалению, сейчас нет доступных мастер-классов. Загляните позже!")
        return
    await message.answer("Выберите категорию мастер-класса:", reply_markup=categories_kb(categories))


@router.callback_query(F.data == "main_menu")
async def back_to_main_menu(callback: CallbackQuery) -> None:
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer("Главное меню:", reply_markup=main_menu_kb())
    await callback.answer()


@router.callback_query(F.data == "back_to_categories")
async def back_to_categories(callback: CallbackQuery, session: AsyncSession) -> None:
    categories = await get_categories(session)
    await callback.message.edit_text(
        "Выберите категорию мастер-класса:",
        reply_markup=categories_kb(categories),
    )
    await callback.answer()


@router.callback_query(CategoryCb.filter())
async def show_workshops(
    callback: CallbackQuery, callback_data: CategoryCb, session: AsyncSession
) -> None:
    category = await get_category(session, callback_data.id)
    workshops = await get_workshops_by_category(session, callback_data.id)

    if not workshops:
        await callback.answer("В этой категории пока нет мастер-классов.", show_alert=True)
        return

    await callback.message.edit_text(
        f"{category.emoji} <b>{category.name}</b>\n\nВыберите мастер-класс:",
        reply_markup=workshops_kb(workshops),
    )
    await callback.answer()


@router.callback_query(WorkshopCb.filter())
async def show_workshop_detail(
    callback: CallbackQuery, callback_data: WorkshopCb, session: AsyncSession
) -> None:
    workshop = await get_workshop(session, callback_data.id)
    if not workshop:
        await callback.answer("Мастер-класс не найден.", show_alert=True)
        return

    sessions = await get_sessions_by_workshop(session, workshop.id)

    text = (
        f"🎭 <b>{workshop.title}</b>\n\n"
        f"📝 {workshop.description}\n\n"
        f"👨‍🎨 Мастер: <b>{workshop.master_name or 'уточняется'}</b>\n"
        f"💰 Стоимость: <b>{format_price(workshop.price)}</b>\n"
        f"⏱ Длительность: <b>{format_duration(workshop.duration_minutes)}</b>\n"
    )

    if not sessions:
        text += "\n⚠️ Ближайших сеансов пока нет. Следите за обновлениями!"
        kb = None
    else:
        free_counts: dict[int, int] = {}
        for ses in sessions:
            booked = await count_active_registrations_for_session(session, ses.id)
            free_counts[ses.id] = max(0, ses.max_participants - booked)
        available = sum(1 for v in free_counts.values() if v > 0)
        text += f"\n📅 Доступных сеансов: <b>{available} из {len(sessions)}</b>"
        kb = sessions_kb(sessions, workshop.id, free_counts)

    if workshop.photo_file_id:
        try:
            await callback.message.delete()
            await callback.message.answer_photo(
                photo=workshop.photo_file_id,
                caption=text,
                reply_markup=kb,
            )
        except Exception:
            await callback.message.edit_text(text, reply_markup=kb)
    else:
        await callback.message.edit_text(text, reply_markup=kb)

    await callback.answer()


@router.callback_query(F.data.startswith("back_to_wsh:"))
async def back_to_workshop(callback: CallbackQuery, session: AsyncSession) -> None:
    workshop_id = int(callback.data.split(":")[1])
    workshop = await get_workshop(session, workshop_id)
    sessions = await get_sessions_by_workshop(session, workshop_id)

    free_counts: dict[int, int] = {}
    for ses in sessions:
        booked = await count_active_registrations_for_session(session, ses.id)
        free_counts[ses.id] = max(0, ses.max_participants - booked)

    text = (
        f"🎭 <b>{workshop.title}</b>\n\n"
        f"📝 {workshop.description}\n\n"
        f"👨‍🎨 Мастер: <b>{workshop.master_name or 'уточняется'}</b>\n"
        f"💰 Стоимость: <b>{format_price(workshop.price)}</b>\n"
        f"⏱ Длительность: <b>{format_duration(workshop.duration_minutes)}</b>\n"
    )

    kb = sessions_kb(sessions, workshop.id, free_counts) if sessions else None
    if not sessions:
        text += "\n⚠️ Ближайших сеансов нет."

    await callback.message.edit_text(text, reply_markup=kb)
    await callback.answer()


@router.callback_query(SessionCb.filter())
async def show_session_detail(
    callback: CallbackQuery, callback_data: SessionCb, session: AsyncSession
) -> None:
    ses = await get_session(session, callback_data.id)
    if not ses:
        await callback.answer("Сеанс не найден.", show_alert=True)
        return

    booked = await count_active_registrations_for_session(session, ses.id)
    free = max(0, ses.max_participants - booked)

    text = (
        f"📅 <b>{ses.workshop.title}</b>\n\n"
        f"📆 Дата: <b>{format_date_ru(ses.date)}</b>\n"
        f"🕐 Время: <b>{format_time(ses.time)}</b>\n"
        f"📍 Место: <b>{ses.location or 'уточняется'}</b>\n"
        f"👥 Свободных мест: <b>{free}</b> из {ses.max_participants}\n\n"
    )

    if free > 0:
        text += "Нажмите <b>«Записаться»</b>, чтобы забронировать место."
    else:
        text += "⚠️ К сожалению, <b>все места заняты</b>."

    await callback.message.edit_text(
        text,
        reply_markup=session_detail_kb(ses.id, ses.workshop_id, free > 0),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("back_to_ses:"))
async def back_to_sessions(callback: CallbackQuery, session: AsyncSession) -> None:
    workshop_id = int(callback.data.split(":")[1])
    workshop = await get_workshop(session, workshop_id)
    sessions = await get_sessions_by_workshop(session, workshop_id)

    free_counts: dict[int, int] = {}
    for ses in sessions:
        booked = await count_active_registrations_for_session(session, ses.id)
        free_counts[ses.id] = max(0, ses.max_participants - booked)

    text = f"🎭 <b>{workshop.title}</b>\n\nВыберите удобный сеанс:"
    await callback.message.edit_text(
        text, reply_markup=sessions_kb(sessions, workshop_id, free_counts)
    )
    await callback.answer()


@router.callback_query(F.data == "no_spots")
async def no_spots(callback: CallbackQuery) -> None:
    await callback.answer("Места на этот сеанс закончились.", show_alert=True)
