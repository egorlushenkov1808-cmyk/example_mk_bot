from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from database.requests import (
    create_category,
    delete_category,
    get_categories,
    get_category,
    update_category,
)
from filters import IsAdmin
from keyboards.admin_kb import (
    admin_panel_kb,
    categories_mgmt_kb,
    category_detail_kb,
    confirm_delete_category_kb,
)
from keyboards.callbacks import CategoryMgmtCb
from states.states import CategoryStates

router = Router()
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


# ─── Список категорий ─────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_categories")
async def show_categories(callback: CallbackQuery, session: AsyncSession) -> None:
    categories = await get_categories(session)
    text = f"📂 <b>Категории мастер-классов</b> ({len(categories)} шт.)\n\nВыберите категорию для редактирования:"
    await callback.message.edit_text(text, reply_markup=categories_mgmt_kb(categories))
    await callback.answer()


# ─── Просмотр / редактирование категории ──────────────────────────────────────

@router.callback_query(CategoryMgmtCb.filter(F.action == "edit"))
async def category_detail(
    callback: CallbackQuery, callback_data: CategoryMgmtCb, session: AsyncSession
) -> None:
    cat = await get_category(session, callback_data.id)
    if not cat:
        await callback.answer("Категория не найдена.", show_alert=True)
        return
    await callback.message.edit_text(
        f"📂 <b>Категория:</b> {cat.emoji} {cat.name}\n\nЧто изменить?",
        reply_markup=category_detail_kb(cat.id),
    )
    await callback.answer()


# ─── Изменить название ────────────────────────────────────────────────────────

@router.callback_query(CategoryMgmtCb.filter(F.action == "edit_name"))
async def ask_new_name(
    callback: CallbackQuery, callback_data: CategoryMgmtCb, state: FSMContext
) -> None:
    await state.update_data(category_id=callback_data.id)
    await state.set_state(CategoryStates.editing_name)
    await callback.message.edit_text(
        "Введите <b>новое название</b> категории:"
    )
    await callback.answer()


@router.message(CategoryStates.editing_name)
async def do_edit_name(
    message: Message, state: FSMContext, session: AsyncSession
) -> None:
    name = (message.text or "").strip()
    if len(name) < 2:
        await message.answer("Название слишком короткое. Попробуйте снова:")
        return
    data = await state.get_data()
    cat = await get_category(session, data["category_id"])
    await update_category(session, data["category_id"], name=name, emoji=cat.emoji)
    await state.clear()
    categories = await get_categories(session)
    await message.answer(
        f"✅ Название изменено на <b>«{name}»</b>",
        reply_markup=categories_mgmt_kb(categories),
    )


# ─── Изменить эмодзи ──────────────────────────────────────────────────────────

@router.callback_query(CategoryMgmtCb.filter(F.action == "edit_emoji"))
async def ask_new_emoji(
    callback: CallbackQuery, callback_data: CategoryMgmtCb, state: FSMContext
) -> None:
    await state.update_data(category_id=callback_data.id)
    await state.set_state(CategoryStates.editing_emoji)
    await callback.message.edit_text(
        "Отправьте <b>новый эмодзи</b> для категории (один символ):\n\n"
        "Примеры: 🏺 🎨 🧵 🕯️ 🖌 ✂️ 🪡"
    )
    await callback.answer()


@router.message(CategoryStates.editing_emoji)
async def do_edit_emoji(
    message: Message, state: FSMContext, session: AsyncSession
) -> None:
    emoji = (message.text or "").strip()
    if not emoji:
        await message.answer("Введите эмодзи:")
        return
    data = await state.get_data()
    cat = await get_category(session, data["category_id"])
    await update_category(session, data["category_id"], name=cat.name, emoji=emoji)
    await state.clear()
    categories = await get_categories(session)
    await message.answer(
        f"✅ Эмодзи изменён: <b>{emoji} {cat.name}</b>",
        reply_markup=categories_mgmt_kb(categories),
    )


# ─── Удалить категорию ────────────────────────────────────────────────────────

@router.callback_query(CategoryMgmtCb.filter(F.action == "delete"))
async def ask_delete_category(
    callback: CallbackQuery, callback_data: CategoryMgmtCb, session: AsyncSession
) -> None:
    cat = await get_category(session, callback_data.id)
    await callback.message.edit_text(
        f"❓ Удалить категорию <b>{cat.emoji} {cat.name}</b>?\n\n"
        "⚠️ Удаление возможно только если к ней не привязаны мастер-классы.",
        reply_markup=confirm_delete_category_kb(cat.id),
    )
    await callback.answer()


@router.callback_query(CategoryMgmtCb.filter(F.action == "confirm_delete"))
async def do_delete_category(
    callback: CallbackQuery, callback_data: CategoryMgmtCb, session: AsyncSession
) -> None:
    success = await delete_category(session, callback_data.id)
    if not success:
        await callback.answer(
            "❌ Нельзя удалить: к этой категории привязаны мастер-классы. "
            "Сначала удалите или перенесите МК.",
            show_alert=True,
        )
        return
    categories = await get_categories(session)
    await callback.message.edit_text(
        "✅ Категория удалена.",
        reply_markup=categories_mgmt_kb(categories),
    )
    await callback.answer()


# ─── Добавить категорию ───────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_add_category")
async def add_category_start(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(CategoryStates.waiting_name)
    await callback.message.edit_text(
        "➕ <b>Новая категория</b>\n\nВведите <b>название</b>:"
    )
    await callback.answer()


@router.message(CategoryStates.waiting_name)
async def add_category_name(message: Message, state: FSMContext) -> None:
    name = (message.text or "").strip()
    if len(name) < 2:
        await message.answer("Название слишком короткое. Попробуйте снова:")
        return
    await state.update_data(new_cat_name=name)
    await state.set_state(CategoryStates.waiting_emoji)
    await message.answer(
        f"Название: <b>{name}</b>\n\n"
        "Введите <b>эмодзи</b> для категории:\n\n"
        "Примеры: 🏺 🎨 🧵 🕯️ 🖌 ✂️ 🪡"
    )


@router.message(CategoryStates.waiting_emoji)
async def add_category_emoji(
    message: Message, state: FSMContext, session: AsyncSession
) -> None:
    emoji = (message.text or "").strip()
    if not emoji:
        await message.answer("Введите эмодзи:")
        return
    data = await state.get_data()
    await state.clear()
    cat = await create_category(session, name=data["new_cat_name"], emoji=emoji)
    categories = await get_categories(session)
    await message.answer(
        f"✅ Категория <b>{cat.emoji} {cat.name}</b> создана!",
        reply_markup=categories_mgmt_kb(categories),
    )
