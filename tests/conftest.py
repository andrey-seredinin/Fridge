from dotenv import load_dotenv
from sqlalchemy import make_url
from sqlalchemy.ext.asyncio import create_async_engine

load_dotenv()

import os
import pytest

from fridge.core.config import settings


# Асинхронная фикстура, которую pytest использует в асинхронных тестах
@pytest.fixture
async def test_engine():
    """Тестовый движок"""
    test_url = settings.TEST_DATABASE_URL

    if not test_url:
        raise RuntimeError("TEST_DATABASE_URL не задан")

    # Защита от случайного подключения к основой базе данных
    if make_url(test_url).database != os.getenv("TEST_DATABASE_NAME"):
        raise RuntimeError("Тесты должны использовать тестовую базу данных")

    engine = create_async_engine(test_url, echo=False)

    yield engine

    await engine.dispose()
