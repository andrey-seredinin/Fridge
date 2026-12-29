from typing import Annotated
from uuid import UUID

import jwt
from fastapi import APIRouter, Depends, status, Query
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.status import HTTP_202_ACCEPTED

from fridge.core.celery import celery_app
from fridge.db.session import get_db
from fridge.tasks.demo import demo_task, demo_fail_task, retry_fail_task, demo_auto_retry_fail
from fridge.users.dependencies import get_current_user, get_current_superuser
from fridge.users.exceptions import EmailAlreadyExistsError, EmailOrPasswordNotCorrectError, InactiveUserError, \
    UserNotFoundError, PermissionDeniedError, EmptyUpdateError
from fridge.users.models import User
from fridge.users.schemas import UsersRead, UserCreate, UserLogin, TokenResponse, UserUpdate, UserPagination, \
    AccessTokenResponse, RefreshTokenRequest
from fridge.users.service import create_user_service, user_login_service, user_update_service, user_delete_service, \
    get_all_users_admin_service, refresh_access_token_service, get_user_profile_service


router = APIRouter(
    # общий префикс URL для всех эндпоинтов этого роутера
    prefix="/users",
    # группировка эндпоинтов в Swagger документации
    tags=["Users"],
)


@router.get("/", response_model=list[UsersRead])
async def get_users(
    session: Annotated[AsyncSession, Depends(get_db)],
):
    """Получение всех пользователей"""
    # запрос к БД
    result = await session.execute(select(User))

    # излечение из запроса к БД информации
    users = result.scalars().all()

    return users


@router.post("/create_user", response_model=UsersRead, status_code=status.HTTP_201_CREATED)
async def create_user(
        user_data: UserCreate,
        session: Annotated[AsyncSession, Depends(get_db)],
):
    """Создание пользователя"""
    try:
        # функция создания пользователя в сервисном слое
        return await create_user_service(user_data, session)

    # Обработка ошибки создания пользователя с одинаковой почтой
    except EmailAlreadyExistsError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail='Пользователь с такой почтой уже существует'
        )


@router.post("/login_user", response_model=TokenResponse)
async def login_user(
        user_data: UserLogin,
        session: Annotated[AsyncSession, Depends(get_db)],
):
    """Авторизация пользователя"""
    try:
        # Попытка найти пользователя и вернуть ему access и refresh токены
        access_refresh_token = await user_login_service(user_data, session)

        return access_refresh_token

    except EmailOrPasswordNotCorrectError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Почта или пароль указаны неверно"
        )

    except InactiveUserError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Пользователь не активен'
        )


@router.get("/me", response_model=UsersRead)
async def user_profile(
        user: Annotated[User, Depends(get_current_user)]
):
    """Просмотр своего профиля пользователя"""
    return user


@router.get("/all_users_admin", response_model=UserPagination)
async def get_all_users_admin(
        session: Annotated[AsyncSession, Depends(get_db)],
        _super_user: Annotated[User, Depends(get_current_superuser)],
        # Выбор сколько пользователей вернуть за раз и сколько пропустить
        limit: int = Query(default=10, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        # фильтрация
        is_active: bool | None = Query(default=None, description="Фильтрация по активности")
):
    """Просмотр всех пользователей для администратора с пагинацией"""
    users = await get_all_users_admin_service(
        session=session,
        limit=limit,
        offset=offset,
        is_active=is_active
    )

    return users


@router.get("/{user_id}", response_model=UsersRead)
async def get_user_profile(
        user_id: UUID,
        session: Annotated[AsyncSession, Depends(get_db)],
        current_user: Annotated[User, Depends(get_current_user)]
):
    """Получение профиля пользователя по id"""
    user = await get_user_profile_service(session=session, user_id=user_id)

    # Если пользователь не найден
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )

    return user


@router.patch('/user_update/{user_id}', response_model=UsersRead)
async def user_update(
        user_data: UserUpdate,
        user_id: UUID,
        session: Annotated[AsyncSession, Depends(get_db)],
        current_user: Annotated[User, Depends(get_current_user)],
):
    """Изменение профиля пользователя"""
    # Изменение пользователя через функцию в сервисном слое
    try:
        target_user = await user_update_service(user_data, session, user_id, current_user)

        return target_user

    # Пользователь не найден
    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )

    # Почта для изменения занята
    except EmailAlreadyExistsError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Пользователь с такой почтой уже существует"
        )

    # Недостаточно прав
    except PermissionDeniedError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Доступ запрещён"
        )

    except EmptyUpdateError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Передайте хотя бы 1 поле для изменения"
        )


@router.delete("/delete/{user_id}/", status_code=status.HTTP_200_OK)
async def user_delete(
        user_id: UUID,
        session: Annotated[AsyncSession, Depends(get_db)],
        current_user: Annotated[User, Depends(get_current_user)]
):
    """Удаление пользователя"""
    # Попытка удалить пользователя
    try:
        await user_delete_service(session, user_id, current_user)
        return {"detail": "Пользователь успешно удалён"}

    # Пользователь не найден
    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )

    # У пользователя недостаточно прав на удаление
    except PermissionDeniedError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Доступ запрещён"
        )


@router.post("/refresh", response_model=AccessTokenResponse)
async def refresh_access_token(
        user_data: RefreshTokenRequest,
        session: Annotated[AsyncSession, Depends(get_db)]
):
    """Обновление access токена"""
    try:
        new_access_token = await refresh_access_token_service(
            user_data=user_data,
            session=session
        )

        return {
            "access_token": new_access_token,
            "token_type": "bearer"
        }

    # Пользователь не найден
    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Попробуйте снова авторизоваться"
        )

    # Пользователь не активен
    except InactiveUserError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Доступ запрещён"
        )

    # Если токен невалидный или истёк
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Не удалось проверить токен",
            # Обязательно для 401
            headers={"WWW-Authenticate": "Bearer"}
        )


@router.post("/demo", status_code=HTTP_202_ACCEPTED)
def demo_celery():
    result = demo_task.delay()
    return {
        "Message": "Сообщение отправлено",
        "ID": result.id
    }


@router.get("tasks/{task_id}/")
def get_task_id(
        task_id: str
):
    task_result = celery_app.AsyncResult(task_id)
    response = {
        "task_id": task_id,
        "status": task_result.state
    }
    if task_result.successful():
        response["result"] = task_result.result

    return response


@router.post("/demo_fail", status_code=HTTP_202_ACCEPTED)
def demo_fail():
    print("Задача начата ошибочная")
    result = demo_fail_task.delay()
    return {
        "Message": "Task started",
        "ID": result.id
    }


@router.post("demo_fail_retry", status_code=HTTP_202_ACCEPTED)
def demo_retry_task():
    print("Задача началась")
    result = retry_fail_task.delay()
    return {
        "Message": "Задача началась",
        "ID": result.id
    }


@router.post("auto_retry", status_code=HTTP_202_ACCEPTED)
def auto_retry():
    print("Задача началась")
    result = demo_auto_retry_fail.delay()
    return {
        "Message": "Task start",
        "ID": result.id
    }
