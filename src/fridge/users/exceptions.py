class EmailAlreadyExistsError(Exception):
    """Ошибка email уже существует"""
    pass


class EmailOrPasswordNotCorrectError(Exception):
    """Неправильно указана почта или пароль"""
    pass


class InactiveUserError(Exception):
    """Пользователь не активен"""
    pass
