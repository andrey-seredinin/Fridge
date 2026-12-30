import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_user_api(
        client: AsyncClient,
        override_dependency
):
    """Тест create_user с ожидаемыми данными"""
    # Ответ пользователю
    response = await client.post(
        "/api/v1/users/create_user",
        json={
            "email": "test_email@yandex.ru",
            "password": "StrongPassword123"
        }
    )

    # Проверка статус кода ответа
    assert response.status_code == 201

    # Данные для сравнения
    data = response.json()

    # Тест ответа с переданными данными
    assert data["email"] == "test_email@yandex.ru"
    assert "id" in data
    assert "hashed_password" not in data


@pytest.mark.asyncio
async def test_create_user_api_duplicate_email(
        client: AsyncClient,
        override_dependency
):
    """Тест регистрации пользователя с уже существующей почтой"""
    response = await client.post(
        "/api/v1/users/create_user",
        json={
            "email": "test_email@yandex.ru",
            "password": "StrongPassword123"
        }
    )
    response_duplicate = await client.post(
        "/api/v1/users/create_user",
        json={
            "email": "test_email@yandex.ru",
            "password": "StrongPassword123"
        }
    )

    assert response.status_code == 201
    assert response_duplicate.status_code == 409
    assert response_duplicate.json()["detail"] == "Пользователь с такой почтой уже существует"


@pytest.mark.asyncio
async def test_create_user_api_incorrect_email(
        client: AsyncClient,
        override_dependency
):
    """Тест некорректная почта при регистрации пользователя"""
    response = await client.post(
        "/api/v1/users/create_user",
        json={
            "email": "incorrect_email",
            "password": "StrongPassword123"
        }
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "email"]
    assert response.json()["detail"][0]["type"] == "value_error"


@pytest.mark.asyncio
async def test_create_user_api_incorrect_password(
        client: AsyncClient,
        override_dependency
):
    """Тест некорректный пароль при регистрации пользователя"""
    response = await client.post(
        "/api/v1/users/create_user",
        json={
            "email": "test_email@yandex.ru",
            "password": "12"
        }
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "password"]
    assert response.json()["detail"][0]["type"] == "string_too_short"
