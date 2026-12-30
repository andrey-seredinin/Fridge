from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from fridge.users.models import User
from fridge.users.repository import get_user_by_id


async def test_get_user_by_id(db_session: AsyncSession):
    """Проверка get_user_by_id с ожидаемыми данными"""
    # Создаём тестового пользователя
    user = User(
        email="test_email@yandex.ru",
        hashed_password="hashed_password"
    )

    # Сохраняем в тестовую БД
    db_session.add(user)
    await db_session.commit()

    # Ищем пользователя через Repository
    result = await get_user_by_id(
        session=db_session,
        user_id=user.id
    )

    # Проверяем результат
    assert result is not None
    assert result.id == user.id
    assert result.email == user.email


async def test_get_user_by_id_not_found(db_session: AsyncSession):
    """Проверка get_user_by_id с несоответствующим id"""
    user_id = uuid4()
    result = await get_user_by_id(session=db_session, user_id=user_id)

    assert result is None


async def test_get_user_by_id_deleted(db_session: AsyncSession):
    """Проверка get_user_by_id с удалённым пользователем"""
    user = User(email="test_email@yandex.ru", hashed_password="hashed_password", is_deleted=True)
    db_session.add(user)
    await db_session.commit()

    result = await get_user_by_id(session=db_session, user_id=user.id)

    assert result is None
