class EmailAlreadyExistsError(Exception):
    """Ошибка email уже существует"""
    pass


class EmailOrPasswordNotCorrectError(Exception):
    """Неправильно указана почта или пароль"""
    pass


class InactiveUserError(Exception):
    """Пользователь не активен"""
    pass


class UserNotFoundError(Exception):
    """Пользователь не найден"""
    pass


class PermissionDeniedError(Exception):
    """Недостаточно прав"""
    pass


class EmptyUpdateError(Exception):
    """Необходимо передать хотя бы 1 поле для изменения"""
    pass
