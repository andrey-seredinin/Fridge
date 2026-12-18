from uuid import UUID

from sqlalchemy import select, func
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


async def get_all_users_db(
        session: AsyncSession,
        limit: int,
        offset: int,
        is_active: bool | None = None
) -> list[User]:
    """Функция получения всех пользователей из БД с возможностью фильтрации"""
    # Базовый запрос к которому будем достраивать фильтрацию, если она нужна
    query = select(User).where(User.is_deleted.is_(False))

    # Если запросили фильтрацию
    if is_active is not None:
        query = query.where(User.is_active.is_(is_active))

    # Итоговый результат
    result = await session.execute(
        query
        # Сортировка, новые пользователи раньше
        .order_by(User.created_at.desc(), User.id.desc())
        .limit(limit)
        .offset(offset)
    )

    return result.scalars().all()


async def get_users_count(
        session: AsyncSession,
        is_active: bool | None = None
) -> int:
    """Функция подсчёта всех активных пользователей в БД с возможностью фильтрации"""
    # Базовый запрос к которому будем добавлять фильтрацию, если она нужна
    query = select(func.count(User.id)).where(User.is_deleted.is_(False))

    # Если запросили фильтрацию
    if is_active is not None:
        query = query.where(User.is_active.is_(is_active))

    result = await session.execute(query)

    return result.scalar_one()
