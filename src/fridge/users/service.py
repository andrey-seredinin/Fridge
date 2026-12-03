from typing import Any, Coroutine, Annotated
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from fridge.core.security import hash_password, verify_password, create_access_token, oauth2_scheme, decode_access_token
from fridge.db.session import get_db
from fridge.users.exceptions import EmailAlreadyExistsError, EmailOrPasswordNotCorrectError, InactiveUserError
from fridge.users.models import User
from fridge.users.repository import get_user_by_email, get_user_by_id
from fridge.users.schemas import UserCreate, UserLogin


async def create_user_service(
        user_data: UserCreate,
        session: AsyncSession,
) -> User:
    """Создание пользователя в сервисном слое"""
    # хеширование пароля
    hashed_password = hash_password(user_data.password)

    # создание пользователя
    user = User(email=user_data.email, hashed_password=hashed_password)

    # добавление объекта в сессию
    session.add(user)

    try:
        # сохранение изменений
        await session.commit()

    # Обработка ошибок
    except IntegrityError as exc:
        # Возврат сессии в рабочее состояние
        await session.rollback()

        # Проверка, что почта не занята
        constraint_name = getattr(exc.orig.__cause__, "constraint_name", None)
        if constraint_name == "uq_users_email":
            raise EmailAlreadyExistsError() from exc

        # Остальные ошибки
        raise

    # обновление объекта
    await session.refresh(user)

    return user


async def user_login_service(
        user_data: UserLogin,
        session: AsyncSession
) -> str:
    """Авторизация пользователя в сервисном слое"""
    # Проверка Есть ли пользователь в БД
    user = await get_user_by_email(session, user_data.email)
    if user is None:
        raise EmailOrPasswordNotCorrectError

    # Проверка пароля
    if not verify_password(user_data.password, user.hashed_password):
        raise EmailOrPasswordNotCorrectError

    # Проверка активности пользователя
    if not user.is_active:
        raise InactiveUserError

    # Создание access токена для пользователя
    access_token = create_access_token(str(user.id))

    return access_token


async def get_current_user(
        token: Annotated[str, Depends(oauth2_scheme)],
        session: Annotated[AsyncSession, Depends(get_db)]
) -> User:
    """Проверка токена и получение пользователя"""
    # Попытка получить id пользователя
    try:
        payload = decode_access_token(token)
        user_id = UUID(payload["sub"])

    # Если токен невалидный или истёк
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Не удалось проверить токен",
            # Обязательно для 401
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Попытка найти пользователя по айди
    user = await get_user_by_id(session, user_id)

    # Пользователь не найден
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь не найден",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Пользователь не активен
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Пользователь не активен"
        )

    return user
