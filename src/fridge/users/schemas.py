import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr


class UsersRead(BaseModel):
    """Схема для получения всех пользователей"""
    id: uuid.UUID
    email: str
    is_active: bool
    is_superuser: bool
    created_at: datetime
    updated_at: datetime

    # pydantic читает данные непосредственно из объекта SQLAlchemy
    model_config = ConfigDict(from_attributes=True)


class UserCreate(BaseModel):
    """Схема для создания пользователя"""
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    """Схема для авторизации пользователя"""
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    """Возвращение токена пользователю при авторизации"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserUpdate(BaseModel):
    """Изменение профиля пользователя"""
    email: EmailStr | None = None


class UserPagination(BaseModel):
    """Схема вывода ответа для пагинации пользователей"""
    users: list[UsersRead]
    total: int
    limit: int
    offset: int
