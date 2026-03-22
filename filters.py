from aiogram.filters import BaseFilter
from aiogram.types import Message, CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings


class IsAdmin(BaseFilter):
    """Проверяет, является ли пользователь администратором."""

    async def __call__(
        self,
        event: Message | CallbackQuery,
        session: AsyncSession,
    ) -> bool:
        user_id = event.from_user.id

        # Быстрая проверка по конфигу (без обращения к БД)
        if user_id in settings.admin_ids_list:
            return True

        # Проверка в таблице admins
        from sqlalchemy import select
        from database.models import Admin

        result = await session.execute(
            select(Admin).where(Admin.telegram_id == user_id)
        )
        return result.scalar_one_or_none() is not None
