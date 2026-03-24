from aiogram import F, Router
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from database.requests import (
    cancel_registration,
    get_or_create_user,
    get_registration,
    get_user_registrations,
)
from filters import IsAdmin
from keyboards.callbacks import CancelRegCb, MyRegCb
from keyboards.client_kb import (
    cancel_reg_confirm_kb,
    main_menu_kb,
    my_registrations_kb,
    registration_detail_kb,
)
from utils.helpers import format_date_ru, format_price, format_time
from utils.message_tracker import remember, send_or_edit

router = Router()


@router.message(F.text == "📋 Мои записи")
async def my_bookings(message: Message, session: AsyncSession) -> None:
    user = await get_or_create_user(
        db=session,
        telegram_id=message.from_user.id,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name,
        username=message.from_user.username,
    )
    registrations = await get_user_registrations(session, user.id)

    if not registrations:
        await send_or_edit(
            message,
            "У вас пока нет активных записей.\n"
            "Запишитесь на мастер-класс через раздел <b>«📅 Записаться»</b>!",
        )
        return

    await send_or_edit(
        message,
        f"📋 <b>Ваши записи</b> ({len(registrations)} шт.):\n\nВыберите запись для деталей:",
        reply_markup=my_registrations_kb(registrations),
    )


@router.callback_query(F.data == "my_registrations")
async def my_bookings_callback(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(
        db=session,
        telegram_id=callback.from_user.id,
        first_name=callback.from_user.first_name,
        last_name=callback.from_user.last_name,
        username=callback.from_user.username,
    )
    registrations = await get_user_registrations(session, user.id)

    if not registrations:
        await callback.message.edit_text(
            "У вас пока нет активных записей.\n"
            "Запишитесь на мастер-класс через раздел <b>«📅 Записаться»</b>!"
        )
        await callback.answer()
        return

    await callback.message.edit_text(
        f"📋 <b>Ваши записи</b> ({len(registrations)} шт.):\n\nВыберите запись:",
        reply_markup=my_registrations_kb(registrations),
    )
    await callback.answer()


@router.callback_query(MyRegCb.filter())
async def view_registration(
    callback: CallbackQuery, callback_data: MyRegCb, session: AsyncSession
) -> None:
    reg = await get_registration(session, callback_data.id)
    if not reg or reg.status != "active":
        await callback.answer("Запись не найдена или уже отменена.", show_alert=True)
        return

    ses = reg.session
    wsh = ses.workshop

    text = (
        f"📌 <b>Детали записи</b>\n\n"
        f"🎭 {wsh.title}\n"
        f"👨‍🎨 Мастер: {wsh.master_name or 'уточняется'}\n"
        f"📅 Дата: <b>{format_date_ru(ses.date)}</b>\n"
        f"🕐 Время: <b>{format_time(ses.time)}</b>\n"
        f"📍 Место: <b>{ses.location or 'уточняется'}</b>\n"
        f"💰 Стоимость: <b>{format_price(wsh.price)}</b>\n\n"
        f"👤 Имя: {reg.client_name}\n"
        f"📱 Телефон: {reg.phone}"
    )

    await callback.message.edit_text(text, reply_markup=registration_detail_kb(reg.id))
    await callback.answer()


@router.callback_query(CancelRegCb.filter())
async def cancel_registration_handler(
    callback: CallbackQuery, callback_data: CancelRegCb, session: AsyncSession
) -> None:
    reg = await get_registration(session, callback_data.id)
    if not reg or reg.status != "active":
        await callback.answer("Запись уже отменена.", show_alert=True)
        return

    if callback_data.confirmed == 0:
        ses = reg.session
        wsh = ses.workshop
        await callback.message.edit_text(
            f"❓ Вы уверены, что хотите отменить запись?\n\n"
            f"🎭 {wsh.title}\n"
            f"📅 {format_date_ru(ses.date)} в {format_time(ses.time)}",
            reply_markup=cancel_reg_confirm_kb(reg.id),
        )
    else:
        await cancel_registration(session, reg.id)
        is_admin = await IsAdmin()(callback, session=session)
        try:
            await callback.message.delete()
        except Exception:
            pass
        msg = await callback.message.answer(
            "✅ Запись успешно отменена.\n\n"
            "Если хотите записаться снова — раздел <b>«📅 Записаться»</b>.",
            reply_markup=main_menu_kb(is_admin=is_admin),
        )
        remember(callback.from_user.id, msg.message_id)

    await callback.answer()
