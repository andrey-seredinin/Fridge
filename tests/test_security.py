from fridge.core.security import hash_password, verify_password


def test_hash_password():
    """тестирование функции hash_password"""
    # Хэшируем пароль
    password = "StrongPassword123"
    hashed_password = hash_password(password)

    # пароль хэшируется
    assert hashed_password != password
    # Пароль соответствует захэшированному
    assert verify_password(plain_password=password, hashed_password=hashed_password)
    # Неправильный пароль не соответствует захэшированному
    assert not verify_password(plain_password="WrongPassword", hashed_password=hashed_password)
