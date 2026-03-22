from aiogram.types import (
    InlineKeyboardMarkup, ReplyKeyboardMarkup, ReplyKeyboardRemove,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

from database.models import Category, Registration, Session, Workshop
from keyboards.callbacks import (
    BookCb, CategoryCb, CancelRegCb, MyRegCb, SessionCb, WorkshopCb,
)
from utils.helpers import format_date_short, format_time, format_price


def main_menu_kb(is_admin: bool = False) -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.button(text="📅 Записаться на мастер-класс")
    builder.button(text="📋 Мои записи")
    builder.button(text="ℹ️ О нас")
    builder.button(text="📞 Контакты")
    if is_admin:
        builder.button(text="🔧 Панель администратора")
        builder.adjust(2, 2, 1)
    else:
        builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)


def remove_kb() -> ReplyKeyboardRemove:
    return ReplyKeyboardRemove()


def catalog_kb(catalog: list[dict]) -> InlineKeyboardMarkup:
    """Список МК с ближайшими датами — главный экран каталога."""
    builder = InlineKeyboardBuilder()
    for item in catalog:
        wsh = item["workshop"]
        ses = item["nearest_session"]
        free = item["free"]
        total = item["total_sessions"]
        date_str = format_date_short(ses.date)
        time_str = format_time(ses.time)
        free_label = f"{free} мест" if free > 1 else ("1 место" if free == 1 else "мест нет")
        sessions_label = f" (+{total - 1} ещё)" if total > 1 else ""
        label = f"{wsh.category.emoji} {wsh.title}  ·  {date_str} {time_str}  ·  {free_label}{sessions_label}"
        builder.button(text=label, callback_data=WorkshopCb(id=wsh.id))
    builder.button(text="📂 Фильтр по категориям", callback_data="show_categories")
    builder.adjust(1)
    return builder.as_markup()


def categories_kb(categories: list[Category]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.button(text=f"{cat.emoji} {cat.name}", callback_data=CategoryCb(id=cat.id))
    builder.button(text="↩️ Назад к списку МК", callback_data="show_catalog")
    builder.adjust(1)
    return builder.as_markup()


def workshops_kb(workshops: list[Workshop]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for wsh in workshops:
        builder.button(text=f"🎭 {wsh.title}", callback_data=WorkshopCb(id=wsh.id))
    builder.button(text="↩️ Назад к категориям", callback_data="back_to_categories")
    builder.button(text="🏠 Все мастер-классы", callback_data="show_catalog")
    builder.adjust(1)
    return builder.as_markup()


def sessions_kb(
    sessions: list[Session], workshop_id: int, free_counts: dict[int, int]
) -> InlineKeyboardMarkup:
    """Кнопки сеансов — показываются прямо на карточке МК. Назад → в каталог."""
    builder = InlineKeyboardBuilder()
    for ses in sessions:
        free = free_counts.get(ses.id, 0)
        icon = "✅" if free > 0 else "🔴"
        label = f"{icon} {format_date_short(ses.date)} в {format_time(ses.time)} — мест: {free}"
        builder.button(text=label, callback_data=SessionCb(id=ses.id))
    builder.button(text="↩️ Все мастер-классы", callback_data="show_catalog")
    builder.adjust(1)
    return builder.as_markup()


def session_detail_kb(
    session_id: int, workshop_id: int, can_book: bool
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if can_book:
        builder.button(text="✅ Записаться", callback_data=BookCb(session_id=session_id))
    else:
        builder.button(text="❌ Мест нет", callback_data="no_spots")
    builder.button(
        text="↩️ Назад к мастер-классу",
        callback_data=f"back_to_wsh:{workshop_id}",
    )
    builder.adjust(1)
    return builder.as_markup()


def share_phone_kb() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.button(text="📱 Поделиться номером", request_contact=True)
    builder.button(text="❌ Отмена")
    builder.adjust(1)
    return builder.as_markup(resize_keyboard=True, one_time_keyboard=True)


def my_registrations_kb(registrations: list[Registration]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for reg in registrations:
        ses = reg.session
        wsh = ses.workshop
        label = f"📌 {wsh.title[:28]} — {format_date_short(ses.date)}"
        builder.button(text=label, callback_data=MyRegCb(id=reg.id))
    builder.adjust(1)
    return builder.as_markup()


def registration_detail_kb(registration_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(
        text="❌ Отменить запись",
        callback_data=CancelRegCb(id=registration_id, confirmed=0),
    )
    builder.button(text="↩️ Мои записи", callback_data="my_registrations")
    builder.adjust(1)
    return builder.as_markup()


def cancel_reg_confirm_kb(registration_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(
        text="✅ Да, отменить",
        callback_data=CancelRegCb(id=registration_id, confirmed=1),
    )
    builder.button(text="↩️ Не отменять", callback_data=MyRegCb(id=registration_id))
    builder.adjust(1)
    return builder.as_markup()


def about_menu_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🏺 О студии", callback_data="about_studio")
    builder.button(text="👨‍🎨 Наши мастера", callback_data="about_masters")
    builder.button(text="❓ Частые вопросы", callback_data="about_faq")
    builder.adjust(1)
    return builder.as_markup()


def back_to_about_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="↩️ Назад", callback_data="about_menu")
    builder.adjust(1)
    return builder.as_markup()


def no_sessions_kb(category_id: int) -> InlineKeyboardMarkup:
    """Кнопки когда у МК нет доступных сеансов."""
    builder = InlineKeyboardBuilder()
    builder.button(text="↩️ Назад к мастер-классам", callback_data=CategoryCb(id=category_id))
    builder.button(text="↩️ К категориям", callback_data="back_to_categories")
    builder.adjust(1)
    return builder.as_markup()


def no_workshops_kb() -> InlineKeyboardMarkup:
    """Кнопка когда в категории нет мастер-классов."""
    builder = InlineKeyboardBuilder()
    builder.button(text="↩️ К категориям", callback_data="back_to_categories")
    builder.button(text="🏠 Все мастер-классы", callback_data="show_catalog")
    builder.adjust(1)
    return builder.as_markup()
