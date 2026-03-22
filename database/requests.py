"""Все запросы к БД собраны здесь для единого доступа."""
from datetime import date
from typing import Optional

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import Admin, Category, Registration, Session, User, Workshop


# ─── ПОЛЬЗОВАТЕЛИ ─────────────────────────────────────────────────────────────

async def get_or_create_user(
    db: AsyncSession,
    telegram_id: int,
    first_name: str,
    last_name: Optional[str] = None,
    username: Optional[str] = None,
) -> User:
    result = await db.execute(select(User).where(User.telegram_id == telegram_id))
    user = result.scalar_one_or_none()
    if user:
        user.first_name = first_name
        user.last_name = last_name
        user.username = username
        await db.commit()
        return user
    user = User(
        telegram_id=telegram_id,
        first_name=first_name,
        last_name=last_name,
        username=username,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


async def get_user_by_telegram_id(db: AsyncSession, telegram_id: int) -> Optional[User]:
    result = await db.execute(select(User).where(User.telegram_id == telegram_id))
    return result.scalar_one_or_none()


async def update_user_phone(db: AsyncSession, telegram_id: int, phone: str) -> None:
    await db.execute(
        update(User).where(User.telegram_id == telegram_id).values(phone=phone)
    )
    await db.commit()


async def get_all_users(db: AsyncSession) -> list[User]:
    result = await db.execute(select(User))
    return list(result.scalars().all())


async def count_users(db: AsyncSession) -> int:
    result = await db.execute(select(func.count(User.id)))
    return result.scalar() or 0


# ─── КАТЕГОРИИ ────────────────────────────────────────────────────────────────

async def get_categories(db: AsyncSession) -> list[Category]:
    result = await db.execute(select(Category).order_by(Category.id))
    return list(result.scalars().all())


async def get_category(db: AsyncSession, category_id: int) -> Optional[Category]:
    result = await db.execute(select(Category).where(Category.id == category_id))
    return result.scalar_one_or_none()


async def create_category(db: AsyncSession, name: str, emoji: str) -> Category:
    cat = Category(name=name, emoji=emoji)
    db.add(cat)
    await db.commit()
    await db.refresh(cat)
    return cat


async def update_category(
    db: AsyncSession, category_id: int, name: str, emoji: str
) -> None:
    await db.execute(
        update(Category)
        .where(Category.id == category_id)
        .values(name=name, emoji=emoji)
    )
    await db.commit()


async def delete_category(db: AsyncSession, category_id: int) -> bool:
    """Удаляет категорию. Возвращает False если есть привязанные МК."""
    result = await db.execute(
        select(func.count(Workshop.id)).where(Workshop.category_id == category_id)
    )
    count = result.scalar() or 0
    if count > 0:
        return False
    await db.execute(delete(Category).where(Category.id == category_id))
    await db.commit()
    return True


# ─── МАСТЕР-КЛАССЫ ────────────────────────────────────────────────────────────

async def get_workshops_by_category(db: AsyncSession, category_id: int) -> list[Workshop]:
    result = await db.execute(
        select(Workshop).where(
            Workshop.category_id == category_id,
            Workshop.is_active.is_(True),
        ).order_by(Workshop.id)
    )
    return list(result.scalars().all())


async def get_workshop(db: AsyncSession, workshop_id: int) -> Optional[Workshop]:
    result = await db.execute(select(Workshop).where(Workshop.id == workshop_id))
    return result.scalar_one_or_none()


async def get_all_workshops(db: AsyncSession) -> list[Workshop]:
    result = await db.execute(
        select(Workshop).where(Workshop.is_active.is_(True)).order_by(Workshop.title)
    )
    return list(result.scalars().all())


async def create_workshop(
    db: AsyncSession,
    title: str,
    description: str,
    category_id: int,
    master_name: str,
    price: float,
    duration_minutes: int,
    photo_file_id: Optional[str] = None,
) -> Workshop:
    workshop = Workshop(
        title=title,
        description=description,
        category_id=category_id,
        master_name=master_name,
        price=price,
        duration_minutes=duration_minutes,
        photo_file_id=photo_file_id,
    )
    db.add(workshop)
    await db.commit()
    await db.refresh(workshop)
    return workshop


async def update_workshop_photo(
    db: AsyncSession, workshop_id: int, photo_file_id: str
) -> None:
    await db.execute(
        update(Workshop)
        .where(Workshop.id == workshop_id)
        .values(photo_file_id=photo_file_id)
    )
    await db.commit()


# ─── СЕАНСЫ ───────────────────────────────────────────────────────────────────

async def get_catalog(db: AsyncSession) -> list[dict]:
    """
    Возвращает список МК у которых есть предстоящие сеансы.
    Для каждого МК — ближайший сеанс и количество свободных мест.
    Отсортировано по дате ближайшего сеанса.
    """
    sessions = await get_upcoming_sessions(db)
    seen: dict[int, dict] = {}
    for ses in sessions:
        wsh_id = ses.workshop_id
        if wsh_id not in seen:
            booked = await count_active_registrations_for_session(db, ses.id)
            free = max(0, ses.max_participants - booked)
            seen[wsh_id] = {
                "workshop": ses.workshop,
                "nearest_session": ses,
                "free": free,
                "total_sessions": 1,
            }
        else:
            seen[wsh_id]["total_sessions"] += 1
    return list(seen.values())


async def get_upcoming_sessions(db: AsyncSession) -> list[Session]:
    result = await db.execute(
        select(Session).where(
            Session.date >= date.today(),
            Session.status == "active",
        ).order_by(Session.date, Session.time)
    )
    return list(result.scalars().all())


async def get_sessions_by_workshop(
    db: AsyncSession, workshop_id: int
) -> list[Session]:
    result = await db.execute(
        select(Session).where(
            Session.workshop_id == workshop_id,
            Session.date >= date.today(),
            Session.status == "active",
        ).order_by(Session.date, Session.time)
    )
    return list(result.scalars().all())


async def get_session(db: AsyncSession, session_id: int) -> Optional[Session]:
    result = await db.execute(select(Session).where(Session.id == session_id))
    return result.scalar_one_or_none()


async def get_all_sessions(db: AsyncSession) -> list[Session]:
    result = await db.execute(
        select(Session).order_by(Session.date.desc(), Session.time.desc())
    )
    return list(result.scalars().all())


async def create_session(
    db: AsyncSession,
    workshop_id: int,
    session_date: date,
    session_time,
    location: str,
    max_participants: int,
) -> Session:
    session_obj = Session(
        workshop_id=workshop_id,
        date=session_date,
        time=session_time,
        location=location,
        max_participants=max_participants,
    )
    db.add(session_obj)
    await db.commit()
    await db.refresh(session_obj)
    return session_obj


async def cancel_session_db(db: AsyncSession, session_id: int) -> list[int]:
    """Отменяет сеанс и все записи. Возвращает telegram_id записавшихся."""
    regs = await get_session_registrations(db, session_id)
    telegram_ids = [reg.user.telegram_id for reg in regs if reg.user]

    await db.execute(
        update(Registration)
        .where(
            Registration.session_id == session_id,
            Registration.status == "active",
        )
        .values(status="cancelled")
    )
    await db.execute(
        update(Session).where(Session.id == session_id).values(status="cancelled")
    )
    await db.commit()
    return telegram_ids


async def count_active_registrations_for_session(
    db: AsyncSession, session_id: int
) -> int:
    result = await db.execute(
        select(func.count(Registration.id)).where(
            Registration.session_id == session_id,
            Registration.status == "active",
        )
    )
    return result.scalar() or 0


# ─── ЗАПИСИ ───────────────────────────────────────────────────────────────────

async def check_existing_registration(
    db: AsyncSession, user_id: int, session_id: int
) -> bool:
    result = await db.execute(
        select(Registration).where(
            Registration.user_id == user_id,
            Registration.session_id == session_id,
            Registration.status == "active",
        )
    )
    return result.scalar_one_or_none() is not None


async def create_registration(
    db: AsyncSession,
    user_id: int,
    session_id: int,
    client_name: str,
    phone: str,
) -> Registration:
    reg = Registration(
        user_id=user_id,
        session_id=session_id,
        client_name=client_name,
        phone=phone,
    )
    db.add(reg)
    await db.commit()
    await db.refresh(reg)
    return reg


async def get_user_registrations(
    db: AsyncSession, user_id: int
) -> list[Registration]:
    result = await db.execute(
        select(Registration).where(
            Registration.user_id == user_id,
            Registration.status == "active",
        ).order_by(Registration.created_at.desc())
    )
    return list(result.scalars().all())


async def get_registration(
    db: AsyncSession, registration_id: int
) -> Optional[Registration]:
    result = await db.execute(
        select(Registration).where(Registration.id == registration_id)
    )
    return result.scalar_one_or_none()


async def cancel_registration(db: AsyncSession, registration_id: int) -> None:
    await db.execute(
        update(Registration)
        .where(Registration.id == registration_id)
        .values(status="cancelled")
    )
    await db.commit()


async def get_session_registrations(
    db: AsyncSession, session_id: int
) -> list[Registration]:
    result = await db.execute(
        select(Registration).where(
            Registration.session_id == session_id,
            Registration.status == "active",
        ).order_by(Registration.created_at)
    )
    return list(result.scalars().all())


async def mark_attended(
    db: AsyncSession, registration_id: int, attended: bool
) -> None:
    await db.execute(
        update(Registration)
        .where(Registration.id == registration_id)
        .values(attended=attended)
    )
    await db.commit()


async def count_active_registrations(db: AsyncSession) -> int:
    result = await db.execute(
        select(func.count(Registration.id)).where(Registration.status == "active")
    )
    return result.scalar() or 0


async def get_popular_workshops(db: AsyncSession, limit: int = 5):
    result = await db.execute(
        select(Workshop.title, func.count(Registration.id).label("cnt"))
        .join(Session, Session.workshop_id == Workshop.id)
        .join(Registration, Registration.session_id == Session.id)
        .where(Registration.status == "active")
        .group_by(Workshop.id)
        .order_by(func.count(Registration.id).desc())
        .limit(limit)
    )
    return result.all()
