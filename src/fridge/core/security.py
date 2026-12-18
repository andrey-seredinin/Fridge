from datetime import timedelta, datetime, timezone

import jwt
from fastapi.security import OAuth2PasswordBearer
from pwdlib import PasswordHash

from fridge.core.config import settings

# экземпляр пароля для хеширования
password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Хэширует пароль."""
    return password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Проверяет соответствие пароля сохранённому хэшу."""
    return password_hash.verify(plain_password, hashed_password)


ALGORITHM = "HS256"


def create_access_token(
        subject: str,
        expires_delta: timedelta | None = None
) -> str:
    """Создание access токена"""
    now = datetime.now(timezone.utc)

    # Момент истечения access токена
    expire = now + (expires_delta or timedelta(minutes=15))

    # Создание PAYLOAD части access токена
    payload = {
        "sub": subject,
        # Время создания токена
        "iat": now,
        # Время окончания токена
        "exp": expire,
        "token_type": "access"
    }

    return jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=ALGORITHM
    )


def decode_access_token(token: str) -> dict:
    """Проверка access токена"""
    payload = jwt.decode(
        token,
        settings.SECRET_KEY,
        algorithms=[ALGORITHM],
    )
    # Проверка, что нам пришёл именно access токен
    if payload.get("token_type") != "access":
        raise jwt.InvalidTokenError("Invalid token type")
    return payload


# Механизм извлечения Bearer токена из заголовка Authorization
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/users/login_user/")


def create_refresh_token(
        subject: str,
        expires_delta: timedelta | None = None
) -> str:
    """Функция создания refresh токена"""
    # Начало и конец жизни токена
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(days=7))

    # Создание PAYLOAD части refresh токена
    payload = {
        "sub": subject,
        # Время создания токена
        "iat": now,
        # Время окончания токена
        "exp": expire,
        "token_type": "refresh"
    }

    return jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=ALGORITHM
    )


def decode_refresh_token(token: str) -> dict:
    """Проверка refresh токена"""
    payload = jwt.decode(
        token,
        settings.SECRET_KEY,
        algorithms=[ALGORITHM],
    )
    # Проверка, что нам пришёл именно refresh токен
    if payload.get("token_type") != "refresh":
        raise jwt.InvalidTokenError("Invalid token type")
    return payload
