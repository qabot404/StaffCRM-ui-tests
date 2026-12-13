import allure
import pytest

from models.page_object_models import StaffPartnersBlock


@allure.epic("Тестирование UI")
@allure.feature("Администрирование. Партнёры")
@pytest.mark.ui
class TestPartnersPage:
    """Блок «Партнёры»: создание и изменение лицензий"""

    @pytest.mark.smoke
    @allure.title("Создание партнёра")
    def test_create_partner(self, owner_page, created_partner):
        """Созданный партнёр находится поиском и отображается в списке"""
        partners = StaffPartnersBlock(owner_page)
        company = created_partner["company"]

        with allure.step("Открытие блока «Партнёры»"):
            partners.open()

        with allure.step(f"Поиск партнёра «{company}»"):
            partners.search_partner(company)

        with allure.step("Проверка, что партнёр есть в списке"):
            partners.assert_partner_in_list(company)

    @pytest.mark.regression
    @allure.title("Изменение числа лицензий с 3 на 5")
    def test_change_licenses(self, owner_page, created_partner):
        """Новое число лицензий сохраняется и отображается после перезагрузки"""
        partners = StaffPartnersBlock(owner_page)
        company = created_partner["company"]
        new_licenses = 5

        with allure.step(f"Изменение лицензий партнёра «{company}»: 3 → {new_licenses}"):
            partners.open()
            partners.search_partner(company)
            partners.change_licenses(
                company,
                new_licenses,
                created_partner["date_from"],
                created_partner["date_to"],
            )

        with allure.step("Перезагрузка страницы и повторный поиск партнёра"):
            partners.reload()
            partners.search_partner(company)

        with allure.step(f"Проверка, что лицензий стало {new_licenses}"):
            partners.assert_licenses(company, new_licenses)
