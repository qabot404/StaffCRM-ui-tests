import allure
import pytest

from constants import ADMIN_SECTIONS
from models.page_object_models import StaffAdminPage


@allure.epic("Тестирование UI")
@allure.feature("Навигация по модулю «Администрирование»")
@pytest.mark.ui
class TestAdminNavigation:
    """Навигация по вкладкам модуля «Администрирование» и доступ к ним"""

    @pytest.mark.smoke
    @pytest.mark.parametrize("section, title", ADMIN_SECTIONS.items(), ids=ADMIN_SECTIONS.keys())
    @allure.title("Владелец открывает вкладку «{section}»")
    def test_section_opens(self, owner_page, section, title):
        """Каждая вкладка администрирования открывается и показывает свой заголовок"""
        admin_page = StaffAdminPage(owner_page)

        with allure.step(f"Открытие вкладки {section}"):
            admin_page.open(section)

        with allure.step(f"Проверка заголовка вкладки: «{title}»"):
            admin_page.assert_section_opened(section, title)

    @pytest.mark.smoke
    @pytest.mark.xfail(reason="BUG: сотрудник видит раздел «Пользователи и роли»",
                       strict=True, raises=AssertionError)
    @allure.title("Сотрудник не может открыть администрирование")
    def test_employee_has_no_access(self, employee_page):
        """Сотрудник без доступа к админке не видит содержимое раздела «Пользователи»"""
        admin_page = StaffAdminPage(employee_page)

        with allure.step("Попытка открыть раздел «Пользователи»"):
            admin_page.open("users")

        with allure.step("Проверка отказа в доступе"):
            admin_page.assert_access_denied()
            admin_page.make_screenshot_and_attach_to_allure()
