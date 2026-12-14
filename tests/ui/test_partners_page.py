from datetime import date, timedelta

import allure
import pytest

from models.page_object_models import StaffPartnersBlock
from utils.data_generator import DataGenerator

PARTNER_URL_PART = "/api/v1/user/partner"


def track_partner_requests(page) -> list:
    """Собирать POST-запросы создания партнёра; список пополняется по ходу теста"""
    sent = []

    def _collect(request):
        if PARTNER_URL_PART in request.url and request.method == "POST":
            sent.append(request)

    page.on("request", _collect)
    return sent


@allure.epic("Тестирование UI")
@allure.feature("Администрирование. Партнёры")
@pytest.mark.ui
class TestPartnersPage:
    """Блок «Партнёры»: создание, изменение лицензий, валидация формы"""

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

    # ------------------------------------------------------------------
    # Негативные сценарии формы
    # ------------------------------------------------------------------
    @pytest.mark.negative
    @pytest.mark.parametrize("licenses", [0], ids=["zero"])
    @allure.title("Число лицензий {licenses} не отправляет форму партнёра")
    def test_invalid_licenses(self, owner_page, cleanup_test_user, licenses):
        """Форма с недопустимым числом лицензий остаётся открытой, запрос не уходит"""
        partners = StaffPartnersBlock(owner_page)
        requests_sent = track_partner_requests(owner_page)
        today = date.today()

        with allure.step(f"Заполнение формы партнёра с лицензиями: {licenses}"):
            partners.open()
            partners.open_create_form()
            partners.fill_partner_form(
                company=DataGenerator.generate_company_name(),
                licenses=licenses,
                date_from=today.strftime("%d.%m.%Y"),
                date_to=(today + timedelta(days=30)).strftime("%d.%m.%Y"),
                admin=cleanup_test_user,
            )

        with allure.step("Нажатие «Создать»"):
            partners.submit_partner_form()

        with allure.step("Проверка: форма открыта, запрос не отправлен"):
            partners.assert_form_is_open()
            assert not requests_sent, f"Партнёр с {licenses} лицензиями ушёл на сервер"

    @pytest.mark.negative
    @allure.title("Поле «Количество лицензий» не принимает знак минус")
    def test_licenses_field_rejects_minus(self, owner_page):
        """Знак минус не остаётся в поле лицензий при вводе с клавиатуры"""
        partners = StaffPartnersBlock(owner_page)

        with allure.step("Открытие формы партнёра"):
            partners.open()
            partners.open_create_form()

        with allure.step("Ввод «-1» в поле лицензий"):
            partners.type_licenses("-1")

        with allure.step("Проверка: в поле нет отрицательного значения"):
            partners.assert_licenses_input_not_negative()

    @pytest.mark.negative
    @allure.title("Дата окончания раньше даты начала не отправляет форму партнёра")
    def test_period_end_before_start(self, owner_page, cleanup_test_user):
        """Форма с перевёрнутым периодом остаётся открытой, запрос не уходит"""
        partners = StaffPartnersBlock(owner_page)
        requests_sent = track_partner_requests(owner_page)
        today = date.today()

        with allure.step("Заполнение формы: окончание раньше начала"):
            partners.open()
            partners.open_create_form()
            partners.fill_partner_form(
                company=DataGenerator.generate_company_name(),
                licenses=3,
                date_from=(today + timedelta(days=30)).strftime("%d.%m.%Y"),
                date_to=today.strftime("%d.%m.%Y"),
                admin=cleanup_test_user,
            )

        with allure.step("Нажатие «Создать»"):
            partners.submit_partner_form()

        with allure.step("Проверка: форма открыта, запрос не отправлен"):
            partners.assert_form_is_open()
            assert not requests_sent, "Партнёр с перевёрнутым периодом ушёл на сервер"
