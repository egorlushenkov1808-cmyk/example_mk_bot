from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from keyboards.client_kb import about_menu_kb, back_to_about_kb

router = Router()

STUDIO_TEXT = (
    "🏺 <b>Студия «Глиняные руки»</b>\n\n"
    "Мы открылись в 2018 году как небольшое творческое пространство для всех, "
    "кто хочет работать руками и создавать что-то красивое.\n\n"
    "За эти годы мы провели <b>более 700 мастер-классов</b> и выпустили "
    "тысячи счастливых учеников с готовыми изделиями.\n\n"
    "🎯 <b>Наши направления:</b>\n"
    "• Лепка из глины и керамика\n"
    "• Роспись (акрил, по дереву)\n"
    "• Вышивка и рукоделие\n"
    "• Свечи и декор\n\n"
    "👨‍👩‍👧 Принимаем взрослых и детей от 6 лет. "
    "Организуем корпоративные и частные мероприятия."
)

MASTERS_TEXT = (
    "👨‍🎨 <b>Наши мастера</b>\n\n"
    "━━━━━━━━━━━━━━━━━━━\n"
    "🏺 <b>Анна Соколова</b>\n"
    "Керамист, преподаватель лепки. Опыт 10 лет. "
    "Работает в технике ручной лепки и на гончарном круге.\n\n"
    "━━━━━━━━━━━━━━━━━━━\n"
    "🎨 <b>Дмитрий Орлов</b>\n"
    "Художник-керамист. Специализируется на авторской "
    "декоративной керамике и фигуративной скульптуре.\n\n"
    "━━━━━━━━━━━━━━━━━━━\n"
    "🖌 <b>Мария Белова</b>\n"
    "Художник, преподаватель живописи. Ведёт мастер-классы "
    "по акриловой росписи и акварели.\n\n"
    "━━━━━━━━━━━━━━━━━━━\n"
    "🧵 <b>Елена Морозова</b>\n"
    "Мастер вышивки и текстильного дизайна. "
    "Обучает технике глади, гобелена и свободной вышивки.\n\n"
    "━━━━━━━━━━━━━━━━━━━\n"
    "🕯️ <b>Ольга Тихонова</b>\n"
    "Мастер декора и флористики. "
    "Проводит мастер-классы по созданию свечей, мыла и декоративных украшений."
)

FAQ_TEXT = (
    "❓ <b>Часто задаваемые вопросы</b>\n\n"
    "<b>— Нужно ли брать что-то с собой?</b>\n"
    "Нет, всё необходимое уже включено в стоимость: "
    "материалы, инструменты, фартук.\n\n"
    "<b>— Нужен ли опыт?</b>\n"
    "Большинство наших мастер-классов рассчитаны на новичков. "
    "В описании каждого МК указан уровень сложности.\n\n"
    "<b>— Можно ли записать ребёнка?</b>\n"
    "Да, принимаем детей от 6 лет. До 12 лет — в сопровождении взрослого.\n\n"
    "<b>— Что делать с готовым изделием из глины?</b>\n"
    "Изделия из глины проходят обжиг (3–5 рабочих дней). "
    "Затем можно забрать или мы доставим.\n\n"
    "<b>— Можно ли провести корпоратив?</b>\n"
    "Да! Организуем мероприятия для компаний от 5 до 30 человек. "
    "Пишите нам для обсуждения деталей.\n\n"
    "<b>— Можно ли перенести запись?</b>\n"
    "Да, не позднее чем за 24 часа до начала. "
    "Напишите нам в поддержку или отмените запись в боте и запишитесь снова."
)

CONTACTS_TEXT = (
    "📞 <b>Контакты студии «Глиняные руки»</b>\n\n"
    "📍 <b>Адрес:</b> г. Москва, ул. Мастеров, 15, 2 этаж\n"
    "🕐 <b>Режим работы:</b> ежедневно 10:00 – 20:00\n\n"
    "📱 <b>Телефон:</b> +7 (495) 123-45-67\n"
    "📧 <b>Email:</b> hello@glinyanye-ruki.ru\n\n"
    "🌐 <b>Сайт:</b> glinyanye-ruki.ru\n"
    "📸 <b>Instagram:</b> @glinyanye_ruki\n"
    "💬 <b>ВКонтакте:</b> vk.com/glinyanye_ruki\n\n"
    "🚇 <b>Метро:</b> Парк культуры (5 мин. пешком)\n\n"
    "По любым вопросам пишите нам: @glinyanye_ruki_support"
)


@router.message(F.text == "ℹ️ О нас")
async def show_about(message: Message) -> None:
    await message.answer(
        "Выберите интересующий раздел:", reply_markup=about_menu_kb()
    )


@router.callback_query(F.data == "about_menu")
async def about_menu(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "Выберите интересующий раздел:", reply_markup=about_menu_kb()
    )
    await callback.answer()


@router.callback_query(F.data == "about_studio")
async def about_studio(callback: CallbackQuery) -> None:
    await callback.message.edit_text(STUDIO_TEXT, reply_markup=back_to_about_kb())
    await callback.answer()


@router.callback_query(F.data == "about_masters")
async def about_masters(callback: CallbackQuery) -> None:
    await callback.message.edit_text(MASTERS_TEXT, reply_markup=back_to_about_kb())
    await callback.answer()


@router.callback_query(F.data == "about_faq")
async def about_faq(callback: CallbackQuery) -> None:
    await callback.message.edit_text(FAQ_TEXT, reply_markup=back_to_about_kb())
    await callback.answer()


@router.message(F.text == "📞 Контакты")
async def show_contacts(message: Message) -> None:
    await message.answer(CONTACTS_TEXT)
