import os
import pytest_asyncio

from dotenv import load_dotenv
from httpx import ASGITransport, AsyncClient
from sqlalchemy import make_url
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from fridge.core.config import settings
from fridge.db.base import Base
from fridge.db.session import get_db
from fridge.main import app
# Не удалять, регистрирует модель в Base.metadata
from fridge.users.models import User

load_dotenv()


# Асинхронная фикстура, которую pytest использует в асинхронных тестах
@pytest_asyncio.fixture
async def test_engine():
    """Тестовый движок"""
    test_url = settings.TEST_DATABASE_URL

    if not test_url:
        raise RuntimeError("TEST_DATABASE_URL не задан")

    # Защита от случайного подключения к основой базе данных
    if make_url(test_url).database != os.getenv("TEST_DATABASE_NAME"):
        raise RuntimeError("Тесты должны использовать тестовую базу данных")

    engine = create_async_engine(test_url, echo=False)

    # Переменная для закрытия таблиц
    tables_created = False
    try:
        # Создание тестовых таблиц
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
            tables_created = True

        yield engine

    finally:

        try:
            # Удаление тестовых таблиц
            if tables_created:
                async with engine.begin() as connection:
                    await connection.run_sync(Base.metadata.drop_all)

        finally:
            await engine.dispose()


@pytest_asyncio.fixture
async def db_session(test_engine):
    """Фабрика тестовых сессий"""
    test_session_factory = async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        # После commit() есть возможность дальше работать с объектом
        expire_on_commit=False
    )

    async with test_session_factory() as session:
        yield session


@pytest_asyncio.fixture
async def client():
    """Клиент для работы с приложением"""
    # Позволяет HTTPX взаимодействовать с приложением напрямую
    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        # Условный адрес приложения
        base_url="http://test"
    ) as client:
        yield client


@pytest_asyncio.fixture
async def override_dependency(client, db_session):
    """Подмена обычной сессии на тестовую"""
    # Возвращает тестовую сессию, без создания новой
    async def override_get_db():
        yield db_session

    # Регистрация подмены
    app.dependency_overrides[get_db] = override_get_db

    yield

    # Удаление подмен
    app.dependency_overrides.clear()
