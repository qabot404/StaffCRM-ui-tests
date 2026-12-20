import allure
import pytest
import math
from constants import DEFAULT_PAGE_SIZE, PAGE_SIZES, PER_PAGE_KEY, TOTAL_KEY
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


def track_page_errors(page) -> list:
    """Список JS-ошибок страницы: пополняется по ходу теста, в конце теста должен быть пустым"""
    errors = []

    def _collect(error):
        errors.append(error)

    page.on("pageerror", _collect)
    return errors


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
    @allure.title("По умолчанию на странице 10 пользователей")
    def test_default_page_size(self, owner_page):
        """Размер страницы равен 10, а строк в таблице столько, сколько отдал сервер (не больше total)"""
        users_page = StaffUsersPage(owner_page)

        with allure.step("Открытие списка и чтение ответа сервера"):
            info = users_page.open_and_get_list_info()
            assert TOTAL_KEY in info and PER_PAGE_KEY in info, (
                f"В ответе нет полей «{TOTAL_KEY}» и «{PER_PAGE_KEY}», есть: {list(info)}"
            )
            total, per_page = info[TOTAL_KEY], info[PER_PAGE_KEY]

        with allure.step(f"Проверка: размер страницы {DEFAULT_PAGE_SIZE}, строк min({total}, {per_page})"):
            assert per_page == DEFAULT_PAGE_SIZE, f"Размер страницы {per_page}, ожидался {DEFAULT_PAGE_SIZE}"
            users_page.assert_rows_count(min(total, per_page))

    @pytest.mark.regression
    @pytest.mark.parametrize("size", PAGE_SIZES, ids=[f"size-{s}" for s in PAGE_SIZES])
    @allure.title("Размер страницы {size}: переключение с последней страницы и возврат на 10")
    def test_page_size_switch(self, owner_page, size):
        """Размер страницы применяется при смене со старшей страницы, после возврата на 10 список показывает по 10 строк"""
        users_page = StaffUsersPage(owner_page)

        with allure.step("Открытие списка и чтение ответа сервера"):
            info = users_page.open_and_get_list_info()
            total = info[TOTAL_KEY]

        if total <= DEFAULT_PAGE_SIZE:
            pytest.skip(f"Пользователей {total}: переключение размера нечем проверить")

        with allure.step("Переход на последнюю страницу"):
            users_page.go_to_page(math.ceil(total / DEFAULT_PAGE_SIZE))

        with allure.step(f"Выбор размера страницы {size}"):
            info = users_page.select_page_size(size)

        with allure.step(f"Проверка: perPage {size}, строк min({total}, {size})"):
            assert info[PER_PAGE_KEY] == size, (
                f"Размер страницы {info[PER_PAGE_KEY]}, ожидался {size}"
            )
            users_page.assert_rows_count(min(total, size))

        with allure.step(f"Возврат на размер {DEFAULT_PAGE_SIZE}"):
            info = users_page.select_page_size(DEFAULT_PAGE_SIZE)

        with allure.step(f"Проверка: perPage {DEFAULT_PAGE_SIZE}, строк min({total}, {DEFAULT_PAGE_SIZE})"):
            assert info[PER_PAGE_KEY] == DEFAULT_PAGE_SIZE, (
                f"Размер страницы {info[PER_PAGE_KEY]}, ожидался {DEFAULT_PAGE_SIZE}"
            )
            users_page.assert_rows_count(min(total, DEFAULT_PAGE_SIZE))

    # ------------------------------------------------------------------
    # Негативные сценарии
    # ------------------------------------------------------------------
    @pytest.mark.negative
    @allure.title("Дубль e-mail: пользователь видит сообщение, второй не создаётся")
    def test_duplicate_email(self, owner_page, created_user, test_user):
        """При занятом e-mail появляется сообщение об ошибке, а в списке остаётся один такой пользователь"""
        users_page = StaffUsersPage(owner_page)

        with allure.step("Повторная попытка создать пользователя с тем же e-mail"):
            fill_create_form(
                users_page,
                {**test_user, "last_name": "Дубликатов", "first_name": "Дубль"},
                email=created_user["email"],
            )
            users_page.submit_create_form()

        with allure.step("Проверка: показано сообщение об ошибке"):
            users_page.assert_duplicate_email_error()

        with allure.step("Проверка: в списке по-прежнему один такой пользователь"):
            users_page.open()
            users_page.search_by_email(created_user["email"])
            users_page.assert_user_in_list(created_user["email"])

    @pytest.mark.negative
    @pytest.mark.parametrize(
        "email",
        ["ab", "a b@example.com", "a@example", "@example.com"],
        ids=["no-at", "space", "no-domain-zone", "no-local-part"],
    )
    @allure.title("Невалидный e-mail «{email}» не отправляет форму")
    def test_invalid_email(self, owner_page, test_user, email):
        """Форма с невалидным e-mail остаётся открытой, запрос не уходит, JS-ошибок нет"""
        users_page = StaffUsersPage(owner_page)
        requests_sent = track_registration_requests(owner_page)
        page_errors = track_page_errors(owner_page)

        with allure.step(f"Заполнение формы с e-mail «{email}»"):
            fill_create_form(users_page, test_user, email=email)

        with allure.step("Нажатие «Создать»"):
            users_page.submit_create_form()

        with allure.step("Проверка: форма открыта, запрос не отправлен, ошибок страницы нет"):
            allure.attach(
                str(users_page.email_blocked_by_browser()),
                name="Форму остановила нативная валидация браузера",
                attachment_type=allure.attachment_type.TEXT,
            )
            users_page.attach_form_text()
            users_page.wait_requests_settled()
            users_page.assert_form_is_open()
            assert not requests_sent, "Форма с невалидным e-mail ушла на сервер"
            assert not page_errors, f"JS-ошибки на странице: {page_errors}"

    @pytest.mark.negative
    @allure.title("Несовпадающие пароли не отправляют форму")
    def test_passwords_mismatch(self, owner_page, test_user):
        """Форма с разными паролями остаётся открытой, запрос не уходит, JS-ошибок нет"""
        users_page = StaffUsersPage(owner_page)
        requests_sent = track_registration_requests(owner_page)
        page_errors = track_page_errors(owner_page)

        with allure.step("Заполнение формы с разными паролями"):
            fill_create_form(users_page, test_user, repeat_password="Other123!")

        with allure.step("Нажатие «Создать»"):
            users_page.submit_create_form()

        with allure.step("Проверка: форма открыта, запрос не отправлен, ошибок страницы нет"):
            users_page.attach_form_text()
            users_page.wait_requests_settled()
            users_page.assert_form_is_open()
            assert not requests_sent, "Форма с разными паролями ушла на сервер"
            assert not page_errors, f"JS-ошибки на странице: {page_errors}"

    # ------------------------------------------------------------------
    # Известные дефекты (xfail), список в README
    # ------------------------------------------------------------------
    @pytest.mark.regression
    @pytest.mark.xfail(reason="BUG-ADM-16: двойной клик отправляет второй запрос",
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
    @pytest.mark.xfail(reason="KAD-647: у поля пароля нет autocomplete=new-password",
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
