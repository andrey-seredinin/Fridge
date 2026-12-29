import pytest
from pydantic import ValidationError

from fridge.users.schemas import UserCreate


def test_user_create():
    """Успешное тестирование схемы UserCreate"""
    user = UserCreate(email="test_email@yandex.ru", password="StrongPassword")

    # Пользователь успешно создался
    assert user.email == "test_email@yandex.ru"
    assert user.password == "StrongPassword"


def test_invalid_user_create_email():
    """Тест почта указано неправильно UserCreate"""
    with pytest.raises(ValidationError):
        UserCreate(email="invalid_email", password="StrongPassword")


def test_missing_user_create_email():
    """Не указана почта UserCreate"""
    with pytest.raises(ValidationError):
        UserCreate(passord="StrongPassword")


def test_missing_user_create_password():
    """Не указан пароль UserCreate"""
    with pytest.raises(ValidationError):
        UserCreate(email="test_email@yandex.ru")


def test_empty_user_create_password():
    """Тест пароль указан пустой строкой UserCreate"""
    with pytest.raises(ValidationError):
        UserCreate(email="test_email@yandex.ru", password="")


def test_invalid_user_create_password():
    """Тест пароль указан неверно"""
    with pytest.raises(ValidationError):
        UserCreate(email="test_email@yandex.ru", password="1234567")
