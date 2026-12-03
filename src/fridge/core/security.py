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
        "exp": expire
    }

    return jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=ALGORITHM
    )


def decode_access_token(token: str) -> dict:
    """Проверка JWT токена"""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[ALGORITHM],
        )
        return payload

    except jwt.InvalidTokenError:
        raise


# Механизм извлечения Bearer токена из заголовка Authorization
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/users/login_user/")
