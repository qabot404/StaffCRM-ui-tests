import allure
import pytest

from constants import DEFAULT_PAGE_SIZE
from models.page_object_models import StaffUsersPage
from utils.data_generator import DataGenerator

REGISTRATION_URL_PART = "/auth/reg"


def track_registration_requests(page, only_post: bool = False) -> list:
    """Начать собирать запросы регистрации; возвращает список, который пополняется по ходу теста"""
    sent = []

    def _collect(request):
        if REGISTRATION_URL_PART in request.url and (not only_post or request.method == "POST"):
            sent.append(request)

    page.on("request", _collect)
    return sent


def fill_create_form(users_page: StaffUsersPage, user: dict, email=None, repeat_password=None):
    """Открыть форму создания и заполнить её данными пользователя (email и повтор пароля можно подменить)"""
    users_page.open()
    users_page.open_create_form()
    users_page.fill_user_form(
        user["last_name"],
        user["first_name"],
        email if email is not None else user["email"],
        user["password"],
        repeat_password if repeat_password is not None else user["password"],
    )


@allure.epic("Тестирование UI")
@allure.feature("Администрирование. Пользователи")
@pytest.mark.ui
class TestUsersPage:
    """Раздел «Пользователи»: создание, редактирование, права, удаление, валидация формы"""

    # ------------------------------------------------------------------
    # Основные сценарии
    # ------------------------------------------------------------------
    @pytest.mark.smoke
    @allure.title("Создание пользователя и поиск по e-mail")
    def test_create_and_find_user(self, owner_page, created_user):
        """Созданный пользователь находится поиском по e-mail"""
        users_page = StaffUsersPage(owner_page)
        email = created_user["email"]

        with allure.step("Поиск созданного пользователя"):
            users_page.open()
            users_page.search_by_email(email)

        with allure.step("Проверка, что пользователь в списке"):
            users_page.assert_user_in_list(email)
            users_page.make_screenshot_and_attach_to_allure()

    @pytest.mark.regression
    @allure.title("Изменение имени сохраняется после обновления страницы")
    def test_edit_first_name(self, owner_page, created_user):
        """Новое имя отображается в списке после перезагрузки"""
        users_page = StaffUsersPage(owner_page)
        email = created_user["email"]
        new_name = DataGenerator.generate_random_first_name()

        with allure.step(f"Изменение имени на «{new_name}»"):
            users_page.open()
            users_page.search_by_email(email)
            users_page.change_first_name(email, new_name)

        with allure.step("Проверка после перезагрузки"):
            users_page.reload()
            users_page.search_by_email(email)
            users_page.assert_first_name(email, new_name)

    @pytest.mark.regression
    @allure.title("HR-доступ сохраняется после обновления страницы")
    def test_enable_hr_access(self, owner_page, created_user):
        """Включённый HR-доступ остаётся включённым после перезагрузки"""
        users_page = StaffUsersPage(owner_page)
        email = created_user["email"]

        with allure.step("Включение HR-доступа"):
            users_page.open()
            users_page.search_by_email(email)
            users_page.set_hr_access(email, enabled=True)

        with allure.step("Проверка после перезагрузки"):
            users_page.reload()
            users_page.search_by_email(email)
            users_page.assert_hr_access(email, enabled=True)

    @pytest.mark.regression
    @allure.title("Удаление пользователя")
    def test_delete_user(self, owner_page, created_user):
        """Созданный пользователь удаляется и пропадает из списка"""
        users_page = StaffUsersPage(owner_page)
        email = created_user["email"]

        with allure.step("Удаление пользователя"):
            users_page.open()
            users_page.delete_user(email)

        with allure.step("Проверка, что пользователя нет в списке"):
            users_page.open()
            users_page.assert_user_deleted(email)

    @pytest.mark.smoke
    @allure.title("На странице списка не больше 10 пользователей")
    def test_default_page_size(self, owner_page):
        """Размер страницы не превышает значение по умолчанию"""
        users_page = StaffUsersPage(owner_page)

        with allure.step("Открытие списка пользователей"):
            users_page.open()

        with allure.step("Проверка количества строк"):
            rows = users_page.rows_count()
            assert 1 <= rows <= DEFAULT_PAGE_SIZE, f"На странице {rows} строк"

    # ------------------------------------------------------------------
    # Негативные сценарии формы
    # ------------------------------------------------------------------
    @pytest.mark.negative
    @pytest.mark.parametrize(
        "email",
        ["ab", "a b@example.com", "a@example", "@example.com"],
        ids=["no-at", "space", "no-domain-zone", "no-local-part"],
    )
    @allure.title("Невалидный e-mail «{email}» не отправляет форму")
    def test_invalid_email(self, owner_page, test_user, email):
        """Форма с невалидным e-mail остаётся открытой, запрос регистрации не уходит"""
        users_page = StaffUsersPage(owner_page)
        requests_sent = track_registration_requests(owner_page)

        with allure.step(f"Заполнение формы с e-mail «{email}»"):
            fill_create_form(users_page, test_user, email=email)

        with allure.step("Нажатие «Создать»"):
            users_page.submit_create_form()

        with allure.step("Проверка: форма открыта, запрос не отправлен"):
            users_page.assert_form_is_open()
            assert not requests_sent, "Форма с невалидным e-mail ушла на сервер"

    @pytest.mark.negative
    @allure.title("Несовпадающие пароли не отправляют форму")
    def test_passwords_mismatch(self, owner_page, test_user):
        """Форма с разными паролями остаётся открытой, запрос регистрации не уходит"""
        users_page = StaffUsersPage(owner_page)
        requests_sent = track_registration_requests(owner_page)

        with allure.step("Заполнение формы с разными паролями"):
            fill_create_form(users_page, test_user, repeat_password="Other123!")

        with allure.step("Нажатие «Создать»"):
            users_page.submit_create_form()

        with allure.step("Проверка: форма открыта, запрос не отправлен"):
            users_page.assert_form_is_open()
            assert not requests_sent, "Форма с разными паролями ушла на сервер"

    # ------------------------------------------------------------------
    # Известные дефекты (xfail)
    # ------------------------------------------------------------------
    @pytest.mark.regression
    @pytest.mark.xfail(reason="BUG: двойной клик отправляет второй запрос",
                       strict=True, raises=AssertionError)
    @allure.title("Двойной клик по «Создать» отправляет один запрос")
    def test_double_click_create(self, owner_page, test_user):
        """Двойной клик по «Создать» должен отправлять ровно один POST-запрос"""
        users_page = StaffUsersPage(owner_page)
        posts = track_registration_requests(owner_page, only_post=True)

        with allure.step("Заполнение формы"):
            fill_create_form(users_page, test_user)

        with allure.step("Двойной клик по «Создать»"):
            users_page.double_click_submit()

        with allure.step("Проверка количества запросов"):
            assert len(posts) == 1, f"Отправлено запросов: {len(posts)}"

    @pytest.mark.regression
    @pytest.mark.xfail(reason="BUG: у поля пароля нет autocomplete=new-password",
                       strict=True, raises=AssertionError)
    @allure.title("KAD-647: поля пароля размечены autocomplete=new-password")
    def test_password_autocomplete(self, owner_page):
        """Оба поля пароля в форме создания имеют autocomplete=new-password"""
        users_page = StaffUsersPage(owner_page)

        with allure.step("Открытие формы создания пользователя"):
            users_page.open()
            users_page.open_create_form()

        with allure.step("Проверка атрибута autocomplete у обоих полей пароля"):
            users_page.assert_password_autocomplete()
