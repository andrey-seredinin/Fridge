from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from fridge.core.security import oauth2_scheme, decode_access_token
from fridge.db.session import get_db
from fridge.users.models import User
from fridge.users.repository import get_user_by_id


async def get_current_user(
        token: Annotated[str, Depends(oauth2_scheme)],
        session: Annotated[AsyncSession, Depends(get_db)]
) -> User:
    """Проверка access токена и получение пользователя"""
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

    # Пользователь удалён
    if user.is_deleted:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Аккаунт удалён",
            headers={"WWW-Authenticate": "Bearer"}
        )

    return user


async def get_current_superuser(
        current_superuser: Annotated[User, Depends(get_current_user)]
) -> User:
    """Проверка, что пользователь администратор"""
    # Если пользователь не администратор запрещает доступ
    if not current_superuser.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав для выполнения операции"
        )

    return current_superuser
