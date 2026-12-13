import os

from dotenv import load_dotenv

load_dotenv()


def _required_env(name: str) -> str:
    """Вернуть переменную окружения или остановить запуск с понятной ошибкой"""
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Не задана переменная окружения {name} (проверьте файл .env)")
    return value


class OwnerCreds:
    """Владелец системы: есть доступ к «Администрированию»"""
    EMAIL = _required_env("OWNER_EMAIL")
    PASSWORD = _required_env("OWNER_PASSWORD")


class EmployeeCreds:
    """Сотрудник: доступа к «Администрированию» нет"""
    EMAIL = _required_env("EMPLOYEE_EMAIL")
    PASSWORD = _required_env("EMPLOYEE_PASSWORD")
