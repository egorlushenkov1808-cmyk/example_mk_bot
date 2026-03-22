from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from database.requests import (
    check_existing_registration,
    count_active_registrations_for_session,
    create_registration,
    get_or_create_user,
    get_session,
    update_user_phone,
)
from keyboards.callbacks import BookCb
from keyboards.client_kb import main_menu_kb, share_phone_kb
from states.states import BookingStates
from utils.helpers import format_date_ru, format_time, normalize_phone
from utils.message_tracker import remember, try_edit

router = Router()


# ─── Шаг 1: нажал «Записаться» ────────────────────────────────────────────────

@router.callback_query(BookCb.filter())
async def start_booking(
    callback: CallbackQuery,
    callback_data: BookCb,
    state: FSMContext,
    session: AsyncSession,
) -> None:
    ses = await get_session(session, callback_data.session_id)
    if not ses:
        await callback.answer("Сеанс не найден.", show_alert=True)
        return

    booked = await count_active_registrations_for_session(session, ses.id)
    if booked >= ses.max_participants:
        await callback.answer("Места закончились!", show_alert=True)
        return

    user = await get_or_create_user(
        db=session,
        telegram_id=callback.from_user.id,
        first_name=callback.from_user.first_name,
        last_name=callback.from_user.last_name,
        username=callback.from_user.username,
    )

    if await check_existing_registration(session, user.id, ses.id):
        await callback.answer("Вы уже записаны на этот сеанс! 😊", show_alert=True)
        return

    await state.update_data(
        session_id=ses.id,
        user_db_id=user.id,
        workshop_title=ses.workshop.title,
        session_date=format_date_ru(ses.date),
        session_time=format_time(ses.time),
        session_location=ses.location or "уточняется",
        price=str(ses.workshop.price),
        # Запоминаем ID этого сообщения, чтобы редактировать его на шаге 2
        step1_message_id=callback.message.message_id,
    )
    await state.set_state(BookingStates.waiting_name)

    await callback.message.edit_text(
        f"📋 <b>Запись на мастер-класс</b>\n\n"
        f"🎭 {ses.workshop.title}\n"
        f"📅 {format_date_ru(ses.date)} в {format_time(ses.time)}\n\n"
        f"<b>Шаг 1/2.</b> Введите ваше <b>имя и фамилию</b>:",
    )
    remember(callback.from_user.id, callback.message.message_id)
    await callback.answer()


# ─── Шаг 2: пользователь ввёл имя ────────────────────────────────────────────

@router.message(BookingStates.waiting_name)
async def process_name(message: Message, state: FSMContext) -> None:
    # Удаляем сообщение пользователя с именем
    try:
        await message.delete()
    except Exception:
        pass

    name = message.text.strip() if message.text else ""
    data = await state.get_data()
    step1_mid = data.get("step1_message_id")

    if len(name) < 2 or len(name) > 100:
        error = "слишком короткое" if len(name) < 2 else "слишком длинное"
        prompt = (
            f"📋 <b>Запись на мастер-класс</b>\n\n"
            f"🎭 {data.get('workshop_title', '')}\n"
            f"📅 {data.get('session_date', '')} в {data.get('session_time', '')}\n\n"
            f"<b>Шаг 1/2.</b> Введите ваше <b>имя и фамилию</b>:\n\n"
            f"⚠️ Имя {error}. Попробуйте ещё раз:"
        )
        if step1_mid:
            await try_edit(message.bot, message.chat.id, message.from_user.id, prompt)
        else:
            msg = await message.answer(prompt)
            remember(message.from_user.id, msg.message_id)
        return

    await state.update_data(client_name=name)
    await state.set_state(BookingStates.waiting_phone)

    step2_text = (
        f"📋 <b>Запись на мастер-класс</b>\n\n"
        f"🎭 {data.get('workshop_title', '')}\n"
        f"📅 {data.get('session_date', '')} в {data.get('session_time', '')}\n\n"
        f"<b>Шаг 2/2.</b> Введите ваш <b>номер телефона</b>\n"
        f"или нажмите кнопку ниже:"
    )

    # Редактируем сообщение шага 1 → показываем инструкцию шага 2 (без reply-kbd)
    if step1_mid:
        await try_edit(message.bot, message.chat.id, message.from_user.id, step2_text)

    # Отправляем отдельное сообщение с кнопкой «Поделиться номером» / «Отмена»
    kb_msg = await message.answer("👇", reply_markup=share_phone_kb())
    await state.update_data(step2_message_id=kb_msg.message_id)
    remember(message.from_user.id, kb_msg.message_id)


# ─── Шаг 3а: пользователь поделился контактом ────────────────────────────────

@router.message(BookingStates.waiting_phone, F.contact)
async def process_phone_contact(
    message: Message, state: FSMContext, session: AsyncSession
) -> None:
    phone = message.contact.phone_number
    if not phone.startswith("+"):
        phone = normalize_phone(phone) or phone
    await _finish_booking(message, state, session, phone)


# ─── Шаг 3б: пользователь нажал «Отмена» ─────────────────────────────────────

@router.message(BookingStates.waiting_phone, F.text == "❌ Отмена")
async def cancel_booking(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    await state.clear()
    await _delete_booking_messages(message, data)
    msg = await message.answer("Запись отменена.", reply_markup=main_menu_kb())
    remember(message.from_user.id, msg.message_id)


# ─── Шаг 3в: пользователь ввёл телефон текстом ───────────────────────────────

@router.message(BookingStates.waiting_phone, F.text)
async def process_phone_text(
    message: Message, state: FSMContext, session: AsyncSession
) -> None:
    raw = message.text.strip()
    phone = normalize_phone(raw)

    # Удаляем введённое сообщение
    try:
        await message.delete()
    except Exception:
        pass

    if not phone:
        data = await state.get_data()
        error_text = (
            f"📋 <b>Запись на мастер-класс</b>\n\n"
            f"🎭 {data.get('workshop_title', '')}\n"
            f"📅 {data.get('session_date', '')} в {data.get('session_time', '')}\n\n"
            f"<b>Шаг 2/2.</b> Введите ваш <b>номер телефона</b>\n"
            f"или нажмите кнопку ниже:\n\n"
            f"⚠️ Неверный формат. Введите номер в виде <b>+7XXXXXXXXXX</b> или <b>8XXXXXXXXXX</b>:"
        )
        await try_edit(
            message.bot, message.chat.id, message.from_user.id, error_text
        ) or await message.answer(error_text)
        return

    await _finish_booking(message, state, session, phone)


# ─── Завершение записи ────────────────────────────────────────────────────────

async def _finish_booking(
    message: Message, state: FSMContext, session: AsyncSession, phone: str
) -> None:
    data = await state.get_data()
    await state.clear()

    await update_user_phone(session, message.from_user.id, phone)
    await create_registration(
        db=session,
        user_id=data["user_db_id"],
        session_id=data["session_id"],
        client_name=data["client_name"],
        phone=phone,
    )

    # Удаляем сообщение пользователя (контакт или телефон)
    try:
        await message.delete()
    except Exception:
        pass

    # Удаляем промежуточные бот-сообщения шага 1 и шага 2
    await _delete_booking_messages(message, data)

    # Отправляем итоговое подтверждение (оно же становится новым «главным» сообщением)
    msg = await message.answer(
        f"✅ <b>Вы успешно записаны!</b>\n\n"
        f"🎭 {data['workshop_title']}\n"
        f"📅 {data['session_date']} в {data['session_time']}\n"
        f"📍 {data['session_location']}\n\n"
        f"👤 Имя: {data['client_name']}\n"
        f"📱 Телефон: {phone}\n\n"
        f"Ждём вас! Посмотреть запись: раздел <b>«📋 Мои записи»</b>.",
        reply_markup=main_menu_kb(),
    )
    remember(message.from_user.id, msg.message_id)


async def _delete_booking_messages(message: Message, data: dict) -> None:
    """Удаляет промежуточные сообщения бота, созданные в ходе FSM-записи."""
    for key in ("step1_message_id", "step2_message_id"):
        mid = data.get(key)
        if mid:
            try:
                await message.bot.delete_message(message.chat.id, mid)
            except Exception:
                pass
