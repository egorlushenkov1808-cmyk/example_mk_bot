"""
Сценарий добавления нового сеанса администратором.

Два пути:
  A) Выбрать существующий МК → опционально обновить цену/мастера → ввести данные сеанса
  B) Создать новый МК → ввести все данные МК → ввести данные сеанса
"""
import datetime as dt
from datetime import date

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from database.requests import (
    create_session,
    create_workshop,
    get_all_workshops,
    get_categories,
    get_workshop,
    update_workshop_photo,
)
from filters import IsAdmin
from keyboards.admin_kb import (
    admin_categories_kb,
    admin_panel_kb,
    cancel_admin_kb,
    confirm_session_kb,
    skip_kb,
    workshops_select_kb,
)
from keyboards.callbacks import AdminCategoryCb, WorkshopSelectCb
from states.states import AddSessionStates, NewWorkshopStates
from utils.helpers import format_date_ru, format_duration, format_price, format_time, parse_date, parse_time

router = Router()
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


# ─── Точка входа ──────────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_add_session")
async def add_session_start(callback: CallbackQuery, session: AsyncSession) -> None:
    workshops = await get_all_workshops(session)
    await callback.message.edit_text(
        "➕ <b>Добавить сеанс</b>\n\n"
        "Выберите существующий мастер-класс или создайте новый:",
        reply_markup=workshops_select_kb(workshops),
    )
    await callback.answer()


# ─── Выбор МК ─────────────────────────────────────────────────────────────────

@router.callback_query(WorkshopSelectCb.filter())
async def workshop_selected(
    callback: CallbackQuery,
    callback_data: WorkshopSelectCb,
    state: FSMContext,
    session: AsyncSession,
) -> None:
    if callback_data.id == 0:
        await state.set_state(NewWorkshopStates.waiting_title)
        await callback.message.edit_text(
            "✨ <b>Новый мастер-класс</b>\n\n"
            "Введите <b>название</b> мастер-класса:",
            reply_markup=cancel_admin_kb(),
        )
    else:
        workshop = await get_workshop(session, callback_data.id)
        await state.update_data(workshop_id=workshop.id, workshop_title=workshop.title)
        await state.set_state(AddSessionStates.waiting_master_update)
        await callback.message.edit_text(
            f"📌 МК: <b>{workshop.title}</b>\n"
            f"👨‍🎨 Текущий мастер: <b>{workshop.master_name or 'не указан'}</b>\n"
            f"💰 Текущая цена: <b>{format_price(workshop.price)}</b>\n\n"
            "Введите <b>новое имя мастера</b> или пропустите:",
            reply_markup=skip_kb(),
        )
    await callback.answer()


# ─── Обновление данных существующего МК ──────────────────────────────────────

@router.message(AddSessionStates.waiting_master_update)
async def update_master(message: Message, state: FSMContext, session: AsyncSession) -> None:
    master = (message.text or "").strip()
    data = await state.get_data()
    if master:
        from sqlalchemy import update as sql_update
        from database.models import Workshop
        await session.execute(
            sql_update(Workshop)
            .where(Workshop.id == data["workshop_id"])
            .values(master_name=master)
        )
        await session.commit()
    await state.set_state(AddSessionStates.waiting_price_update)
    await message.answer(
        "Введите <b>новую стоимость</b> в рублях или пропустите:",
        reply_markup=skip_kb(),
    )


@router.callback_query(F.data == "admin_skip", AddSessionStates.waiting_master_update)
async def skip_master_update(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AddSessionStates.waiting_price_update)
    await callback.message.edit_text(
        "Введите <b>новую стоимость</b> в рублях или пропустите:",
        reply_markup=skip_kb(),
    )
    await callback.answer()


@router.message(AddSessionStates.waiting_price_update)
async def update_price(message: Message, state: FSMContext, session: AsyncSession) -> None:
    text = (message.text or "").strip().replace(",", ".").replace(" ", "")
    data = await state.get_data()
    try:
        price = float(text)
        if price < 0:
            raise ValueError
        from sqlalchemy import update as sql_update
        from database.models import Workshop
        await session.execute(
            sql_update(Workshop)
            .where(Workshop.id == data["workshop_id"])
            .values(price=price)
        )
        await session.commit()
    except ValueError:
        await message.answer("Введите корректную сумму или нажмите «Пропустить»:")
        return
    await state.set_state(AddSessionStates.waiting_date)
    await message.answer(
        "Введите <b>дату</b> сеанса в формате <code>ДД.ММ.ГГГГ</code>:"
    )


@router.callback_query(F.data == "admin_skip", AddSessionStates.waiting_price_update)
async def skip_price_update(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AddSessionStates.waiting_date)
    await callback.message.edit_text(
        "Введите <b>дату</b> сеанса в формате <code>ДД.ММ.ГГГГ</code>:"
    )
    await callback.answer()


# ─── Новый МК: ввод данных ────────────────────────────────────────────────────

@router.message(NewWorkshopStates.waiting_title)
async def nw_title(message: Message, state: FSMContext) -> None:
    title = (message.text or "").strip()
    if len(title) < 3:
        await message.answer("Название слишком короткое. Попробуйте снова:")
        return
    await state.update_data(title=title)
    await state.set_state(NewWorkshopStates.waiting_description)
    await message.answer(
        "Введите <b>описание</b> мастер-класса или пропустите:",
        reply_markup=skip_kb(),
    )


@router.message(NewWorkshopStates.waiting_description)
async def nw_description(message: Message, state: FSMContext, session: AsyncSession) -> None:
    await state.update_data(description=(message.text or "").strip())
    await state.set_state(NewWorkshopStates.waiting_category)
    categories = await get_categories(session)
    await message.answer("Выберите <b>категорию</b>:", reply_markup=admin_categories_kb(categories))


@router.callback_query(F.data == "admin_skip", NewWorkshopStates.waiting_description)
async def nw_skip_description(
    callback: CallbackQuery, state: FSMContext, session: AsyncSession
) -> None:
    await state.update_data(description="")
    await state.set_state(NewWorkshopStates.waiting_category)
    categories = await get_categories(session)
    await callback.message.edit_text(
        "Выберите <b>категорию</b>:", reply_markup=admin_categories_kb(categories)
    )
    await callback.answer()


@router.callback_query(AdminCategoryCb.filter(), NewWorkshopStates.waiting_category)
async def nw_category(
    callback: CallbackQuery, callback_data: AdminCategoryCb, state: FSMContext
) -> None:
    await state.update_data(category_id=callback_data.id)
    await state.set_state(NewWorkshopStates.waiting_master)
    await callback.message.edit_text(
        "Введите <b>имя мастера</b> или пропустите:", reply_markup=skip_kb()
    )
    await callback.answer()


@router.message(NewWorkshopStates.waiting_master)
async def nw_master(message: Message, state: FSMContext) -> None:
    await state.update_data(master_name=(message.text or "").strip())
    await state.set_state(NewWorkshopStates.waiting_price)
    await message.answer(
        "Введите <b>стоимость</b> в рублях (например: <code>1500</code>).\n"
        "Для бесплатного введите <code>0</code>:"
    )


@router.callback_query(F.data == "admin_skip", NewWorkshopStates.waiting_master)
async def nw_skip_master(callback: CallbackQuery, state: FSMContext) -> None:
    await state.update_data(master_name="")
    await state.set_state(NewWorkshopStates.waiting_price)
    await callback.message.edit_text(
        "Введите <b>стоимость</b> в рублях (например: <code>1500</code>).\n"
        "Для бесплатного введите <code>0</code>:"
    )
    await callback.answer()


@router.message(NewWorkshopStates.waiting_price)
async def nw_price(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip().replace(",", ".").replace(" ", "")
    try:
        price = float(text)
        if price < 0:
            raise ValueError
    except ValueError:
        await message.answer("Введите корректную сумму (например: <code>1500</code> или <code>0</code>):")
        return
    await state.update_data(price=price)
    await state.set_state(NewWorkshopStates.waiting_duration)
    await message.answer("Введите <b>длительность</b> в минутах (например: <code>90</code>):")


@router.message(NewWorkshopStates.waiting_duration)
async def nw_duration(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    try:
        minutes = int(text)
        if minutes <= 0:
            raise ValueError
    except ValueError:
        await message.answer("Введите целое положительное число минут (например: <code>90</code>):")
        return
    await state.update_data(duration_minutes=minutes)
    await state.set_state(NewWorkshopStates.waiting_photo)
    await message.answer(
        "Отправьте <b>фотографию</b> для мастер-класса или пропустите:",
        reply_markup=skip_kb(),
    )


@router.message(NewWorkshopStates.waiting_photo, F.photo)
async def nw_photo(message: Message, state: FSMContext, session: AsyncSession) -> None:
    await state.update_data(photo_file_id=message.photo[-1].file_id)
    await _create_workshop_and_proceed(message, state, session)


@router.callback_query(F.data == "admin_skip", NewWorkshopStates.waiting_photo)
async def nw_skip_photo(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    await state.update_data(photo_file_id=None)
    data = await state.get_data()
    workshop = await create_workshop(
        db=session,
        title=data["title"],
        description=data.get("description", ""),
        category_id=data["category_id"],
        master_name=data.get("master_name", ""),
        price=data.get("price", 0),
        duration_minutes=data.get("duration_minutes", 90),
        photo_file_id=None,
    )
    await state.update_data(workshop_id=workshop.id, workshop_title=workshop.title)
    await state.set_state(AddSessionStates.waiting_date)
    await callback.message.edit_text(
        f"✅ МК <b>«{workshop.title}»</b> создан!\n\n"
        "Теперь добавим сеанс.\n\n"
        "Введите <b>дату</b> в формате <code>ДД.ММ.ГГГГ</code>:",
        reply_markup=cancel_admin_kb(),
    )
    await callback.answer()


@router.message(NewWorkshopStates.waiting_photo)
async def nw_photo_wrong(message: Message) -> None:
    await message.answer("Пожалуйста, отправьте фото или нажмите «Пропустить».")


async def _create_workshop_and_proceed(
    message: Message, state: FSMContext, session: AsyncSession
) -> None:
    data = await state.get_data()
    workshop = await create_workshop(
        db=session,
        title=data["title"],
        description=data.get("description", ""),
        category_id=data["category_id"],
        master_name=data.get("master_name", ""),
        price=data.get("price", 0),
        duration_minutes=data.get("duration_minutes", 90),
        photo_file_id=data.get("photo_file_id"),
    )
    await state.update_data(workshop_id=workshop.id, workshop_title=workshop.title)
    await state.set_state(AddSessionStates.waiting_date)
    await message.answer(
        f"✅ МК <b>«{workshop.title}»</b> создан!\n\n"
        "Теперь добавим сеанс.\n\n"
        "Введите <b>дату</b> в формате <code>ДД.ММ.ГГГГ</code>:",
        reply_markup=cancel_admin_kb(),
    )


# ─── Добавление сеанса: ввод данных ──────────────────────────────────────────

@router.message(AddSessionStates.waiting_date)
async def session_date(message: Message, state: FSMContext) -> None:
    d = parse_date(message.text or "")
    if not d:
        await message.answer("Неверный формат. Введите дату в формате <code>ДД.ММ.ГГГГ</code>:")
        return
    if d < date.today():
        await message.answer("Дата не может быть в прошлом. Введите актуальную дату:")
        return
    await state.update_data(session_date=d.isoformat())
    await state.set_state(AddSessionStates.waiting_time)
    await message.answer(
        f"📅 Дата: <b>{format_date_ru(d)}</b>\n\n"
        "Введите <b>время начала</b> в формате <code>ЧЧ:ММ</code>:"
    )


@router.message(AddSessionStates.waiting_time)
async def session_time(message: Message, state: FSMContext) -> None:
    t = parse_time(message.text or "")
    if not t:
        await message.answer("Неверный формат. Введите время в формате <code>ЧЧ:ММ</code>:")
        return
    await state.update_data(session_time=t.isoformat())
    await state.set_state(AddSessionStates.waiting_location)
    await message.answer(f"🕐 Время: <b>{format_time(t)}</b>\n\nВведите <b>адрес/место</b> проведения:")


@router.message(AddSessionStates.waiting_location)
async def session_location(message: Message, state: FSMContext) -> None:
    location = (message.text or "").strip()
    if len(location) < 3:
        await message.answer("Слишком короткий адрес. Введите полный адрес:")
        return
    await state.update_data(location=location)
    await state.set_state(AddSessionStates.waiting_max_participants)
    await message.answer(
        f"📍 Место: <b>{location}</b>\n\n"
        "Введите <b>максимальное количество участников</b> (например: <code>10</code>):"
    )


@router.message(AddSessionStates.waiting_max_participants)
async def session_max(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    try:
        max_p = int(text)
        if max_p <= 0 or max_p > 200:
            raise ValueError
    except ValueError:
        await message.answer("Введите целое число от 1 до 200:")
        return

    data = await state.get_data()
    await state.update_data(max_participants=max_p)
    await state.set_state(AddSessionStates.confirming)

    session_date = date.fromisoformat(data["session_date"])
    session_time = dt.time.fromisoformat(data["session_time"])

    await message.answer(
        "📋 <b>Проверьте данные сеанса:</b>\n\n"
        f"🎭 МК: <b>{data['workshop_title']}</b>\n"
        f"📅 Дата: <b>{format_date_ru(session_date)}</b>\n"
        f"🕐 Время: <b>{format_time(session_time)}</b>\n"
        f"📍 Место: <b>{data['location']}</b>\n"
        f"👥 Мест: <b>{max_p}</b>\n\n"
        "Всё верно?",
        reply_markup=confirm_session_kb(),
    )


@router.callback_query(F.data == "admin_confirm_session", AddSessionStates.confirming)
async def confirm_session(
    callback: CallbackQuery, state: FSMContext, session: AsyncSession
) -> None:
    data = await state.get_data()
    await state.clear()

    session_date = date.fromisoformat(data["session_date"])
    session_time = dt.time.fromisoformat(data["session_time"])

    await create_session(
        db=session,
        workshop_id=data["workshop_id"],
        session_date=session_date,
        session_time=session_time,
        location=data["location"],
        max_participants=data["max_participants"],
    )

    await callback.message.edit_text(
        f"✅ <b>Сеанс успешно создан!</b>\n\n"
        f"🎭 {data['workshop_title']}\n"
        f"📅 {format_date_ru(session_date)} в {format_time(session_time)}\n"
        f"📍 {data['location']}\n"
        f"👥 Мест: {data['max_participants']}",
        reply_markup=admin_panel_kb(),
    )
    await callback.answer()
