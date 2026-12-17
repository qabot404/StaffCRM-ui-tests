import random
import string
from datetime import datetime

from faker import Faker

faker = Faker("ru_RU")


class SecretStr(str):
    """Строка, чей repr скрыт: пароль не попадает в трейсбек pytest и отчёт Allure"""

    def __repr__(self) -> str:
        return "'***'"


class DataGenerator:
    """Генератор тестовых данных: пользователи, партнёры, заказчики"""

    # ----- Пользователь -----
    @staticmethod
    def generate_random_email() -> str:
        """Уникальный email вида qa.<дата-время><4 буквы>@example.com"""
        stamp = datetime.now().strftime("%y%m%d%H%M%S")
        suffix = "".join(random.choices(string.ascii_lowercase, k=4))
        return f"qa.{stamp}{suffix}@example.com"

    @staticmethod
    def generate_random_first_name() -> str:
        """Случайное русское имя"""
        return faker.first_name()

    @staticmethod
    def generate_random_last_name() -> str:
        """Случайная русская фамилия"""
        return faker.last_name()

    @staticmethod
    def generate_random_password() -> str:
        """Пароль: заглавная + 6 строчных букв, 3 цифры и спецсимвол «!»; repr скрыт"""
        letters = random.choice(string.ascii_uppercase) + "".join(
            random.choices(string.ascii_lowercase, k=6)
        )
        digits = "".join(random.choices(string.digits, k=3))
        return SecretStr(f"{letters}{digits}!")

    # ----- Партнёр и заказчик -----
    @staticmethod
    def generate_company_name() -> str:
        """Название партнёра с меткой «QA» и временем (ЧЧММСС)"""
        return f"QA Партнёр {datetime.now().strftime('%H%M%S')}"

    @staticmethod
    def generate_customer_name() -> str:
        """Название заказчика с меткой «QA» и временем с долями секунды"""
        return f"QA Заказчик {datetime.now().strftime('%H%M%S%f')[:9]}"
