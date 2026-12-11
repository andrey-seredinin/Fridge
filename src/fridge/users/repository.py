from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from fridge.users.models import User


async def get_user_by_email(
        session: AsyncSession,
        email: str
) -> User | None:
    """ Функция проверки пользователя в БД по email"""
    result = await session.execute(
        select(User).where(
            User.email == email,
            User.is_deleted.is_(False)
        )
    )

    return result.scalar_one_or_none()


async def get_user_by_id(session: AsyncSession, user_id: UUID) -> User | None:
    """Функция поиска пользователя в БД по id"""
    result = await session.execute(
        select(User).where(
            User.id == user_id,
            # is_False явная проверка для SQL IS FALSE
            User.is_deleted.is_(False)
        )
    )

    return result.scalar_one_or_none()


async def get_all_users_db(session: AsyncSession) -> list[User]:
    """Функция получения всех пользователей из БД"""
    result = await session.execute(select(User).where(User.is_deleted.is_(False)))

    return result.scalars().all()
