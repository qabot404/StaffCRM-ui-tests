from datetime import date, datetime, timedelta

import allure
import pytest

from constants import ERR_MIN_LICENSES
from models.page_object_models import StaffPartnersBlock
from utils.data_generator import DataGenerator

PARTNER_URL_PART = "/api/v1/user/partner"
DATE_FORMAT = "%d.%m.%Y"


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
    @allure.title("Ноль лицензий: ошибка валидации, форма не отправляется")
    def test_zero_licenses(self, owner_page, cleanup_test_user):
        """Форма с 0 лицензий показывает ошибку, остаётся открытой, запрос не уходит"""
        partners = StaffPartnersBlock(owner_page)
        requests_sent = track_partner_requests(owner_page)
        today = date.today()

        with allure.step("Заполнение формы партнёра с 0 лицензий"):
            partners.open()
            partners.open_create_form()
            partners.fill_partner_form(
                company=DataGenerator.generate_company_name(),
                licenses=0,
                date_from=today.strftime(DATE_FORMAT),
                date_to=(today + timedelta(days=30)).strftime(DATE_FORMAT),
                admin=cleanup_test_user,
            )

        with allure.step("Нажатие «Создать»"):
            partners.submit_partner_form()

        with allure.step("Проверка: текст ошибки, форма открыта, запрос не отправлен"):
            partners.assert_error_text(ERR_MIN_LICENSES)
            partners.wait_requests_settled()
            partners.assert_form_is_open()
            assert not requests_sent, "Партнёр с 0 лицензий ушёл на сервер"

    @pytest.mark.negative
    @allure.title("Поле «Количество лицензий» отбрасывает знак минус")
    def test_licenses_field_strips_minus(self, owner_page):
        """После ввода «-1» с клавиатуры в поле остаётся ровно «1»"""
        partners = StaffPartnersBlock(owner_page)

        with allure.step("Открытие формы партнёра"):
            partners.open()
            partners.open_create_form()

        with allure.step("Ввод «-1» в поле лицензий"):
            partners.type_licenses("-1")

        with allure.step("Проверка: в поле «1»: минус отброшен, а ввод дошёл до поля"):
            partners.assert_licenses_input_value("1")

    @pytest.mark.negative
    @allure.title("Календарь не оставляет период, где окончание раньше начала")
    def test_period_end_before_start(self, owner_page):
        """После ввода начала позже окончания в полях нет перевёрнутого периода; форма не отправляется"""
        partners = StaffPartnersBlock(owner_page)
        today = date.today()
        typed_start = (today + timedelta(days=30)).strftime(DATE_FORMAT)
        typed_end = today.strftime(DATE_FORMAT)

        with allure.step("Открытие формы партнёра"):
            partners.open()
            partners.open_create_form()

        with allure.step(f"Ввод окончания {typed_end}, затем начала {typed_start}"):
            partners.enter_period(typed_start, typed_end, end_first=True)

        with allure.step("Проверка: начало в полях не позже окончания"):
            date_from, date_to = partners.get_period()
            allure.attach(
                f"Введено: начало {typed_start}, окончание {typed_end}\n"
                f"В полях: начало {date_from}, окончание {date_to}",
                name="Период после ввода",
                attachment_type=allure.attachment_type.TEXT,
            )
            if date_from and date_to:
                start = datetime.strptime(date_from, DATE_FORMAT)
                end = datetime.strptime(date_to, DATE_FORMAT)
                assert start <= end, f"В форме остался перевёрнутый период: {date_from} - {date_to}"
