import logging
from uuid import UUID

from redis import RedisError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from fridge.core.redis import redis_client
from fridge.core.security import hash_password, verify_password, create_access_token, create_refresh_token, \
    decode_refresh_token
from fridge.users.exceptions import EmailAlreadyExistsError, EmailOrPasswordNotCorrectError, InactiveUserError, \
    UserNotFoundError, PermissionDeniedError, EmptyUpdateError
from fridge.users.models import User
from fridge.users.repository import get_user_by_email, get_user_by_id, get_all_users_db, get_users_count
from fridge.users.schemas import UserCreate, UserLogin, UserUpdate, RefreshTokenRequest, UsersRead


# Логирование
logger = logging.getLogger(__name__)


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
) -> dict[str, str]:
    """Авторизация пользователя в сервисном слое"""
    # Проверка Есть ли пользователь в БД
    user = await get_user_by_email(session, user_data.email)
    if user is None:
        raise EmailOrPasswordNotCorrectError()

    # Проверка пароля
    if not verify_password(user_data.password, user.hashed_password):
        raise EmailOrPasswordNotCorrectError()

    # Проверка активности пользователя
    if not user.is_active:
        raise InactiveUserError()

    # Создание access и refresh токена для пользователя
    access_token = create_access_token(str(user.id))
    refresh_token = create_refresh_token(str(user.id))

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }


async def user_update_service(
        user_data: UserUpdate,
        session: AsyncSession,
        user_id: UUID,
        current_user: User,
) -> User:
    """Изменение профиля пользователя в сервисном слое"""
    # Получение изменяемого пользователя
    target_user = await get_user_by_id(session, user_id)

    # Пользователь не найден
    if target_user is None:
        raise UserNotFoundError()

    # Проверка, что пользователь изменяющий профиль либо администратор, либо владелец профиля
    if current_user.id == target_user.id or current_user.is_superuser:
        # Меняем почту. model_dump преобразовывает Pydantic-модель в dict, а exclude_unset=True отсеивает поля которые
        # пользователь не передал
        update_data = user_data.model_dump(exclude_unset=True)

        # Проверка, что пользователь передал данные для изменения
        if not update_data:
            raise EmptyUpdateError()

        for field, value in update_data.items():
            # Изменение полей пользователя со всеми переданными аргументами
            setattr(target_user, field, value)

        # Попытка сохранить изменения в БД
        try:
            await session.commit()
            await session.refresh(target_user)

        # Ошибка сохранения пользователя
        except IntegrityError as exc:
            await session.rollback()

            # Ошибка если пользователь меняет почту на уже существующую в БД
            constraint_name = getattr(exc.orig.__cause__, "constraint_name", None)
            if constraint_name == "uq_users_email":
                raise EmailAlreadyExistsError() from exc
            raise

        return target_user

    # У пользователя недостаточно прав
    raise PermissionDeniedError()


async def user_delete_service(
        session: AsyncSession,
        user_id: UUID,
        current_user: User,
) -> None:
    """Удаление пользователя в сервисном слое"""
    # Получение пользователя
    target_user = await get_user_by_id(session, user_id)

    # Не нашли пользователя или он уже удалён
    if target_user is None:
        raise UserNotFoundError()

    # Удалить аккаунт может только владелец или администратор
    if current_user.id == target_user.id or current_user.is_superuser:
        target_user.is_deleted = True
        target_user.is_active = False

        try:
            await session.commit()
        except Exception:
            await session.rollback()
            raise

        return None

    # У пользователя недостаточно прав
    raise PermissionDeniedError()


async def get_all_users_admin_service(
        session: AsyncSession,
        limit: int,
        offset: int,
        is_active: bool | None = None
):
    """Сервисная функция для вывода всех пользователей с пагинацией и доп информацией об оставшихся пользователях в
    БД с возможностью фильтрации"""
    # Получение всех пользователей
    users = await get_all_users_db(session=session, limit=limit, offset=offset, is_active=is_active)

    # Получение общего количества пользователей
    total = await get_users_count(session=session, is_active=is_active)

    return {
        "users": users,
        "total": total,
        "limit": limit,
        "offset": offset
    }


async def refresh_access_token_service(
        user_data: RefreshTokenRequest,
        session: AsyncSession,
) -> str:
    """Обновление access токена за счёт refresh"""
    # Извлечение из refresh токена айди пользователя и его поиск в БД
    payload = decode_refresh_token(user_data.refresh_token)
    user_id = UUID(payload["sub"])
    user = await get_user_by_id(session=session, user_id=user_id)

    # Если пользователь не найден
    if user is None:
        raise UserNotFoundError()

    # Если пользователь не активен
    if not user.is_active:
        raise InactiveUserError()

    # Если с пользователем всё хорошо, возвращаем новый access токен
    new_access_token = create_access_token(str(user_id))
    return new_access_token


async def get_user_profile_service(
        user_id: UUID,
        session: AsyncSession,
) -> UsersRead | None:
    """Получение профиля пользователя с использованием кэша"""
    # Запрос в Redis с обработкой ошибки чтения из Redis
    user_id_cache = f"user:{user_id}"
    try:
        user_cache = await redis_client.get(user_id_cache)
    except RedisError:
        # Логирование ошибки чтения из Redis
        logger.warning(
            "Redis недоступен при чтении get_user_profile_service",
            # Записываем информацию об исключении, чтобы при диагностике понять что произошло
            exc_info=True
        )
        user_cache = None

    # Проверка на получение пользователя из Redis
    if user_cache is not None:
        return UsersRead.model_validate_json(user_cache)

    # Обращение в БД и поиск пользователя
    user_db = await get_user_by_id(session=session, user_id=user_id)

    # Пользователь не найден
    if user_db is None:
        return None

    # Пользователь найден, добавляем в кэш с обработкой ошибки записи в Redis
    new_user_cache_schema = UsersRead.model_validate(user_db)
    try:
        await redis_client.set(user_id_cache, new_user_cache_schema.model_dump_json(), ex=300)
    except RedisError:
        # Логирование ошибки записи в Redis
        logger.warning(
            "Redis недоступен при записи get_user_profile_service",
            exc_info=True
        )

    return new_user_cache_schema



