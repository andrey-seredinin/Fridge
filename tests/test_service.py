import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from fridge.core.security import verify_password
from fridge.users.exceptions import EmailAlreadyExistsError
from fridge.users.models import User
from fridge.users.schemas import UserCreate
from fridge.users.service import create_user_service


async def test_create_user_service(db_session: AsyncSession):
    """Тест create_user_service с ожидаемыми данными"""
    user_data = UserCreate(
        email="test_email@yandex.ru",
        password="StrongPassword123")

    user = await create_user_service(user_data=user_data, session=db_session)

    result = await db_session.execute(
        select(User).where(User.id == user.id)
    )

    user_from_db = result.scalar_one_or_none()

    # Проверка что объект относится к типу User
    assert isinstance(user, User)
    # Тест почта у пользователя создалась такая же, как была передана
    assert user.email == user_data.email
    # Тест пароль захэшировался
    assert user.hashed_password != user_data.password
    # Тест пароль захэшировался правильно
    assert verify_password(plain_password=user_data.password, hashed_password=user.hashed_password)

    # Тест пользователь создался в БД
    assert user_from_db is not None
    assert user_from_db.email == user_data.email


async def test_create_user_service_duplicate_email(db_session: AsyncSession):
    """Проверка создания пользователей с одинаковой почтой"""
    user_data = UserCreate(
        email="test_email@yandex.ru", password="strongPassword123"
    )
    user = await create_user_service(user_data=user_data, session=db_session)

    with pytest.raises(EmailAlreadyExistsError):
        await create_user_service(user_data=user_data, session=db_session)

        # Тест, что после ошибки выполнился rollback()
        result = await db_session.execute(
            select(User).where(User.email == user_data.email)
        )
        user_from_db = result.scalar_one_or_none()

        assert user_from_db is not None



