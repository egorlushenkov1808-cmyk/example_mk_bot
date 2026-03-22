from datetime import date, time
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from config import settings
from database.models import Base, Category, Workshop

engine = create_async_engine(settings.db_url, echo=False)
async_session = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await _seed_demo_data()


async def _seed_demo_data() -> None:
    """Заполняет БД демо-данными при первом запуске (только если БД пустая)."""
    async with async_session() as db:
        result = await db.execute(select(Category))
        if result.scalars().first():
            return  # данные уже есть

        categories = [
            Category(name="Лепка из глины", emoji="🏺"),
            Category(name="Роспись", emoji="🎨"),
            Category(name="Вышивка", emoji="🧵"),
            Category(name="Свечи и декор", emoji="🕯️"),
        ]
        for cat in categories:
            db.add(cat)
        await db.flush()

        workshops = [
            Workshop(
                title="Лепка из глины для начинающих",
                description=(
                    "Погрузитесь в мир гончарного искусства! Вы освоите основные "
                    "техники ручной лепки из глины и создадите небольшую вазочку или "
                    "кружку по своему замыслу. Все материалы и инструменты включены. "
                    "Готовое изделие можно забрать после обжига (3–5 дней)."
                ),
                category_id=categories[0].id,
                master_name="Анна Соколова",
                price=Decimal("1800.00"),
                duration_minutes=120,
            ),
            Workshop(
                title="Авторская керамика: продвинутый курс",
                description=(
                    "Освойте техники конструирования, фактурирования и декорирования "
                    "керамических изделий. Вы создадите авторский предмет декора с "
                    "уникальной текстурой. Подходит для тех, кто уже лепил из глины."
                ),
                category_id=categories[0].id,
                master_name="Дмитрий Орлов",
                price=Decimal("2500.00"),
                duration_minutes=150,
            ),
            Workshop(
                title="Роспись акрилом: цветочный натюрморт",
                description=(
                    "Научитесь рисовать нежный цветочный натюрморт акриловыми "
                    "красками. Мастер покажет техники мазка, смешивания цветов и "
                    "создания объёма. Все материалы и холст включены в стоимость."
                ),
                category_id=categories[1].id,
                master_name="Мария Белова",
                price=Decimal("2000.00"),
                duration_minutes=120,
            ),
            Workshop(
                title="Роспись по дереву: народные мотивы",
                description=(
                    "Создайте уникальные расписные изделия из дерева: разделочные "
                    "доски или обереги в стиле хохломы или городецкой росписи. "
                    "Все заготовки и краски предоставляются."
                ),
                category_id=categories[1].id,
                master_name="Наталья Кузнецова",
                price=Decimal("1500.00"),
                duration_minutes=90,
            ),
            Workshop(
                title="Вышивка гладью для начинающих",
                description=(
                    "Освойте базовые техники вышивки гладью: прямую и косую гладь, "
                    "стебельчатый шов, контурный шов. Вышьете небольшую цветочную "
                    "композицию на льняной ткани. Все материалы включены."
                ),
                category_id=categories[2].id,
                master_name="Елена Морозова",
                price=Decimal("1200.00"),
                duration_minutes=120,
            ),
            Workshop(
                title="Ароматические соевые свечи",
                description=(
                    "Научитесь делать красивые ароматические свечи из соевого воска. "
                    "Вы создадите 2–3 свечи с уникальными ароматами и декором. "
                    "Все материалы включены, готовые свечи забираете с собой."
                ),
                category_id=categories[3].id,
                master_name="Ольга Тихонова",
                price=Decimal("1600.00"),
                duration_minutes=90,
            ),
        ]
        for wsh in workshops:
            db.add(wsh)

        await db.commit()
