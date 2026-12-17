import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Creds:
    email: str
    password: str = field(repr=False)


def _required_env(name: str) -> str:
    """Вернуть переменную окружения или остановить тест с понятной ошибкой"""
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Не задана переменная окружения {name} (проверьте файл .env)")
    return value


def owner_creds() -> Creds:
    """Владелец системы: есть доступ к «Администрированию»"""
    return Creds(_required_env("OWNER_EMAIL"), _required_env("OWNER_PASSWORD"))


def employee_creds() -> Creds:
    """Сотрудник: доступа к «Администрированию» нет"""
    return Creds(_required_env("EMPLOYEE_EMAIL"), _required_env("EMPLOYEE_PASSWORD"))
