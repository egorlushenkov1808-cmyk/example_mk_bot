from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from database.models import Category, Session, Workshop
from keyboards.callbacks import (
    AdminCategoryCb, AdminSessionCb, AttendCb,
    BroadcastTargetCb, CategoryMgmtCb, WorkshopSelectCb,
)
from utils.helpers import format_date_short, format_time


def admin_panel_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="➕ Добавить сеанс", callback_data="admin_add_session")
    builder.button(text="📋 Расписание сеансов", callback_data="admin_sessions")
    builder.button(text="👥 Записи клиентов", callback_data="admin_clients")
    builder.button(text="📂 Категории МК", callback_data="admin_categories")
    builder.button(text="📊 Статистика", callback_data="admin_stats")
    builder.button(text="📢 Рассылка", callback_data="admin_broadcast")
    builder.adjust(1)
    return builder.as_markup()


def categories_mgmt_kb(categories: list) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.button(
            text=f"{cat.emoji} {cat.name}",
            callback_data=CategoryMgmtCb(id=cat.id, action="edit"),
        )
    builder.button(text="➕ Добавить категорию", callback_data="admin_add_category")
    builder.button(text="↩️ Назад", callback_data="admin_panel")
    builder.adjust(1)
    return builder.as_markup()


def category_detail_kb(category_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(
        text="✏️ Изменить название",
        callback_data=CategoryMgmtCb(id=category_id, action="edit_name"),
    )
    builder.button(
        text="🎭 Изменить эмодзи",
        callback_data=CategoryMgmtCb(id=category_id, action="edit_emoji"),
    )
    builder.button(
        text="🗑 Удалить",
        callback_data=CategoryMgmtCb(id=category_id, action="delete"),
    )
    builder.button(text="↩️ К категориям", callback_data="admin_categories")
    builder.adjust(1)
    return builder.as_markup()


def confirm_delete_category_kb(category_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(
        text="✅ Да, удалить",
        callback_data=CategoryMgmtCb(id=category_id, action="confirm_delete"),
    )
    builder.button(
        text="↩️ Отмена",
        callback_data=CategoryMgmtCb(id=category_id, action="edit"),
    )
    builder.adjust(1)
    return builder.as_markup()


def workshops_select_kb(workshops: list[Workshop]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✨ Создать новый мастер-класс", callback_data=WorkshopSelectCb(id=0))
    for wsh in workshops:
        builder.button(text=f"📌 {wsh.title}", callback_data=WorkshopSelectCb(id=wsh.id))
    builder.button(text="↩️ Назад", callback_data="admin_panel")
    builder.adjust(1)
    return builder.as_markup()


def admin_categories_kb(categories: list[Category]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.button(
            text=f"{cat.emoji} {cat.name}",
            callback_data=AdminCategoryCb(id=cat.id),
        )
    builder.adjust(2)
    return builder.as_markup()


def admin_sessions_kb(sessions: list[Session]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for ses in sessions:
        status_icon = "✅" if ses.status == "active" else "❌"
        label = (
            f"{status_icon} {ses.workshop.title[:20]} "
            f"— {format_date_short(ses.date)} {format_time(ses.time)}"
        )
        builder.button(text=label, callback_data=AdminSessionCb(id=ses.id, action="view"))
    builder.button(text="↩️ Назад", callback_data="admin_panel")
    builder.adjust(1)
    return builder.as_markup()


def admin_session_detail_kb(session_id: int, status: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(
        text="👥 Список участников",
        callback_data=AdminSessionCb(id=session_id, action="clients"),
    )
    if status == "active":
        builder.button(
            text="❌ Отменить сеанс",
            callback_data=AdminSessionCb(id=session_id, action="cancel"),
        )
    builder.button(text="↩️ К расписанию", callback_data="admin_sessions")
    builder.adjust(1)
    return builder.as_markup()


def admin_cancel_session_confirm_kb(session_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(
        text="✅ Да, отменить сеанс",
        callback_data=AdminSessionCb(id=session_id, action="confirm_cancel"),
    )
    builder.button(
        text="↩️ Не отменять",
        callback_data=AdminSessionCb(id=session_id, action="view"),
    )
    builder.adjust(1)
    return builder.as_markup()


def admin_clients_sessions_kb(sessions: list[Session]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for ses in sessions:
        label = (
            f"📅 {ses.workshop.title[:22]} "
            f"— {format_date_short(ses.date)} {format_time(ses.time)}"
        )
        builder.button(
            text=label, callback_data=AdminSessionCb(id=ses.id, action="clients")
        )
    builder.button(text="↩️ Назад", callback_data="admin_panel")
    builder.adjust(1)
    return builder.as_markup()


def attend_kb(reg_id: int, attended: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if attended:
        builder.button(text="✅ Присутствовал", callback_data=AttendCb(reg_id=reg_id, value=0))
    else:
        builder.button(text="☑️ Отметить как пришедшего", callback_data=AttendCb(reg_id=reg_id, value=1))
    builder.adjust(1)
    return builder.as_markup()


def broadcast_target_kb(sessions: list[Session]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(
        text="📢 Всем клиентам",
        callback_data=BroadcastTargetCb(target="all", session_id=0),
    )
    for ses in sessions:
        label = f"📌 {ses.workshop.title[:22]} ({format_date_short(ses.date)})"
        builder.button(
            text=label,
            callback_data=BroadcastTargetCb(target="session", session_id=ses.id),
        )
    builder.button(text="↩️ Назад", callback_data="admin_panel")
    builder.adjust(1)
    return builder.as_markup()


def broadcast_confirm_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Отправить", callback_data="broadcast_send")
    builder.button(text="✏️ Изменить текст", callback_data="broadcast_edit")
    builder.button(text="❌ Отмена", callback_data="admin_panel")
    builder.adjust(1)
    return builder.as_markup()


def back_to_admin_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="↩️ Админ-панель", callback_data="admin_panel")
    builder.adjust(1)
    return builder.as_markup()


def skip_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="⏭ Пропустить", callback_data="admin_skip")
    builder.button(text="❌ Отмена", callback_data="admin_panel")
    builder.adjust(1)
    return builder.as_markup()


def cancel_admin_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="❌ Отмена", callback_data="admin_panel")
    builder.adjust(1)
    return builder.as_markup()


def confirm_session_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Создать сеанс", callback_data="admin_confirm_session")
    builder.button(text="❌ Отмена", callback_data="admin_panel")
    builder.adjust(1)
    return builder.as_markup()
