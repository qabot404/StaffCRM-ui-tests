import allure
import pytest

from models.page_object_models import StaffDirectoryPage
from utils.data_generator import DataGenerator


@allure.epic("Тестирование UI")
@allure.feature("Администрирование. Справочник заказчиков")
@pytest.mark.ui
class TestDirectoryPage:
    """Справочник заказчиков: создание, переименование, валидация названия"""

    @pytest.mark.smoke
    @allure.title("Создание заказчика")
    def test_create_customer(self, owner_page, created_customer):
        """Созданный заказчик отображается в справочнике после перезагрузки страницы"""
        directory = StaffDirectoryPage(owner_page)

        with allure.step("Перезагрузка страницы"):
            directory.reload()

        with allure.step("Проверка, что заказчик есть в списке"):
            directory.assert_customer_visible(created_customer["name"])

    @pytest.mark.regression
    @allure.title("Переименование заказчика сохраняется")
    def test_rename_customer(self, owner_page, created_customer):
        """После переименования и перезагрузки виден новый заказчик, старого нет"""
        directory = StaffDirectoryPage(owner_page)
        old_name = created_customer["name"]
        new_name = DataGenerator.generate_customer_name()

        with allure.step(f"Переименование заказчика: «{old_name}» → «{new_name}»"):
            directory.rename_customer(old_name, new_name)
            created_customer["name"] = new_name  #  фикстура удаляет запись с новым именем

        with allure.step("Перезагрузка страницы"):
            directory.reload()

        with allure.step("Проверка, что новое название сохранилось, а старого нет"):
            directory.assert_customer_visible(new_name)
            directory.assert_customer_absent(old_name)

    @pytest.mark.negative
    @pytest.mark.xfail(
        reason="BUG: сохраняется название из пробелов",
        strict=True,
        raises=AssertionError,
    )
    @allure.title("Название из пробелов не сохраняется")
    def test_blank_name_rejected(self, owner_page):
        """Заказчик с названием из пробелов не должен создаваться"""
        directory = StaffDirectoryPage(owner_page)

        with allure.step("Открытие справочника и подсчёт заказчиков"):
            directory.open()
            before = directory.customers_count()

        with allure.step("Добавление заказчика с названием из пробелов"):
            directory.add_customer("   ")

        with allure.step("Перезагрузка страницы и повторный подсчёт"):
            directory.reload()
            after = directory.customers_count()

        with allure.step("Проверка, что количество заказчиков не изменилось"):
            assert after == before, "Создана запись с названием из пробелов"
