import re

from playwright.sync_api import Page, expect, TimeoutError as PlaywrightTimeoutError

from constants import (
    ADMIN_PATH,
    DIRECTORY_PATH,
    ERR_DUPLICATE_EMAIL_PATTERN,
    HR_COLUMN_HEADER,
    LOGIN_PATH,
    PARTNER_API,
    STATUS_ACTIVE,
    STATUS_BLOCKED,
    USER_EMAIL_KEYS,
    USER_SEARCH_API,
    USERS_KEY,
    USERS_PATH,
)
from models.base_page import BasePage

SEARCH_TIMEOUT_MS = 10_000
DIALOG_SHOW_TIMEOUT_MS = 3_000
DIALOG_TIMEOUT_MS = 5_000
DIRECTORY_LOAD_PAUSE_MS = 1_500
DELETE_RETRIES = 3
ACCESS_CHECK_TIMEOUT_MS = 5_000
DATE_TYPING_DELAY_MS = 30
ERROR_BODY_LIMIT = 1_500


# ---------------------------------------------------------------------------
# Вход
# ---------------------------------------------------------------------------
class StaffLoginPage(BasePage):
    """Страница входа"""

    def __init__(self, page: Page):
        super().__init__(page)
        self.url = f"{self.home_url}{LOGIN_PATH}"

        self.email_input = "input[name='email']"
        self.password_input = "input[name='password']"
        self.login_button = "form button[type='submit']"

    def open(self):
        self.open_url(self.url)

    def login(self, email: str, password: str):
        """Ввод учётных данных и ожидание ухода со страницы логина"""
        self.action.enter_text_to_element(self.email_input, email, secret=True)
        self.action.enter_text_to_element(self.password_input, password, secret=True)
        self.action.click_element(self.login_button)
        self.page.wait_for_url(lambda url: LOGIN_PATH not in url)


# ---------------------------------------------------------------------------
# Администрирование
# ---------------------------------------------------------------------------
class StaffAdminPage(BasePage):
    """Вкладки модуля «Администрирование»"""

    def open(self, section: str = ""):
        path = f"{ADMIN_PATH}/{section}" if section else ADMIN_PATH
        self.open_url(f"{self.home_url}{path}")

    def assert_section_opened(self, section: str, title: str):
        self.action.wait_url_contains(section)
        expect(self.page.get_by_role("heading", name=title)).to_be_visible()

    def assert_access_denied(self):
        """Сотрудник не должен видеть содержимое админки"""
        # .first: если текст встретится дважды, это не должно давать strict-mode ошибку вместо AssertionError
        section_title = self.page.get_by_text("Пользователи и роли").first
        try:
            # Если раздел всё-таки отрисуется, проверки ниже упадут
            section_title.wait_for(timeout=ACCESS_CHECK_TIMEOUT_MS)
        except PlaywrightTimeoutError:
            pass

        expect(section_title).not_to_be_visible()
        expect(self.page.get_by_role("button", name="Новый пользователь").first).not_to_be_visible()
        expect(self.page.get_by_role("button", name="Применить").first).not_to_be_visible()
        expect(self.page.locator("table")).to_have_count(0)


# ---------------------------------------------------------------------------
# Форма пользователя (общая для «Пользователей» и «Партнёров»)
# ---------------------------------------------------------------------------
class UserForm:
    """Поля формы пользователя или администратора партнёра"""

    def __init__(self, action):
        self.action = action
        self.last_name_input = "input[name='lastName']"
        self.first_name_input = "input[name='firstName']"
        self.email_input = "input[name='email']"
        self.password_input = "input[name='password']"
        self.repeat_password_input = "input[name='repeatPassword']"

    def fill(self, last_name, first_name, email, password, repeat_password):
        self.action.enter_text_to_element(self.last_name_input, last_name)
        self.action.enter_text_to_element(self.first_name_input, first_name)
        self.action.enter_text_to_element(self.email_input, email)
        self.action.enter_text_to_element(self.password_input, password)
        self.action.enter_text_to_element(self.repeat_password_input, repeat_password)


# ---------------------------------------------------------------------------
# Пользователи
# ---------------------------------------------------------------------------
class StaffUsersPage(BasePage):
    """Раздел «Пользователи»: список, форма, статус, права, удаление"""

    def __init__(self, page: Page):
        super().__init__(page)
        self.url = f"{self.home_url}{USERS_PATH}"
        self.users_api = "/api/v1/user"
        self.form = UserForm(self.action)

        # Список
        self.create_user_button = "button:has-text('Новый пользователь')"
        self.search_input = "input[placeholder*='Найти пользователя']"
        self.table_rows = "table tbody tr"

        # Форма пользователя
        self.submit_button = ".modal button:has-text('Создать')"
        self.save_button = ".modal button:has-text('Сохранить')"

        # Статус, права, удаление
        self.apply_button = "button:has-text('Применить')"

    # ----- Навигация и вспомогательные методы -----
    def open(self):
        self.open_url(self.url)
        self.action.wait_for_element(self.table_rows)

    def open_and_get_list_info(self) -> dict:
        """Открыть список и вернуть JSON ответа со списком (там totalItems, perPage и т. п.)"""
        with self.page.expect_response(
                lambda r: r.request.method == "GET" and "/api/v1/user/?" in r.url
        ) as list_response:
            self.open_url(self.url)
        self.action.wait_for_element(self.table_rows)
        return list_response.value.json()

    def select_page_size(self, size: int) -> dict:
        """Переключить размер страницы и вернуть ответ сервера списком"""
        with self.page.expect_response(
                lambda r: r.request.method == "GET" and "/api/v1/user/?" in r.url
        ) as list_response:
            self.page.get_by_role("button", name=str(size), exact=True).click()
        self.action.wait_for_element(self.table_rows)
        return list_response.value.json()

    def go_to_page(self, number: int):
        """Перейти на страницу списка с указанным номером"""
        with self.page.expect_response(
                lambda r: r.request.method == "GET" and "/api/v1/user/?" in r.url
        ):
            # Кнопки размера страницы (10, 20, 50, 100) тоже названы числами, поэтому берём последнюю найденную: это кнопка страницы
            self.page.get_by_role("button", name=str(number), exact=True).last.click()
        self.action.wait_for_element(self.table_rows)

    def _row(self, email: str):
        return self.page.locator(self.table_rows, has_text=email).first

    def _apply(self):
        """Нажать «Применить» и дождаться PATCH и обновления списка"""
        with self.page.expect_response(
                lambda r: r.request.method == "PATCH" and r.url.rstrip("/").endswith(self.users_api)
        ) as patch, self.page.expect_response(
            lambda r: r.request.method == "GET" and "/api/v1/user/?" in r.url
        ):
            self.page.locator(self.apply_button).first.click()
        assert patch.value.ok, f"Изменения не сохранены: {patch.value.status}"

    # ----- Создание и редактирование -----
    def open_create_form(self):
        self.action.click_element(self.create_user_button)
        self.action.wait_for_element(self.modal)

    def fill_user_form(self, last_name, first_name, email, password, repeat_password):
        self.form.fill(last_name, first_name, email, password, repeat_password)

    def submit_create_form(self):
        """Нажать «Создать» в открытой форме"""
        self.action.click_element(self.submit_button)

    def double_click_submit(self):
        """Дважды кликнуть «Создать» и дождаться ответа регистрации"""
        with self.page.expect_response("**/api/v1/auth/reg"):
            self.page.locator(self.submit_button).dblclick()

    def create_user(self, last_name, first_name, email, password):
        """Создать пользователя через форму и вернуть ответ регистрации"""
        self.open_create_form()
        self.fill_user_form(last_name, first_name, email, password, password)
        with self.page.expect_response("**/api/v1/auth/reg") as response_info:
            self.submit_create_form()
        return response_info.value

    def open_user(self, email: str):
        self._row(email).locator("svg.pen").click()
        self.action.wait_for_element(self.modal)

    def change_first_name(self, email: str, new_name: str):
        self.open_user(email)
        self.action.enter_text_to_element(self.form.first_name_input, new_name)
        self.action.click_element(self.save_button)
        self.action.wait_for_element(self.modal, state="hidden")

    # ----- Поиск -----
    def _search(self, email: str):
        """Выполнить поиск, дождаться ответа сервера и вернуть его"""
        self.action.enter_text_to_element(self.search_input, email)
        with self.page.expect_response(
                lambda r: r.request.method == "POST" and USER_SEARCH_API in r.url
        ) as response_info:
            self._click_search(self.search_input)
        return response_info.value

    def search_by_email(self, email: str):
        """Найти пользователя по email; если строки нет, тест падает по таймауту"""
        self._search(email)
        expect(self._row(email)).to_be_visible(timeout=SEARCH_TIMEOUT_MS)

    @staticmethod
    def _response_has_user(response, email: str) -> bool:
        """True, если в ответе поиска есть пользователь с точно таким e-mail"""
        users = response.json().get(USERS_KEY, [])
        return any(user.get(key) == email for user in users for key in USER_EMAIL_KEYS)

    def find_user(self, email: str) -> bool:
        """
        True, если сервер вернул пользователя с точно таким e-mail: без ожидания таймаута при промахе.
        В сыром ответе API e-mail лежит в поле userEmail (фронт сам мапит его в email), поэтому сверяем оба ключа.
        """
        return self._response_has_user(self._search(email), email)

    def assert_user_findable(self, email: str):
        """Предохранитель уборки: если пользователь не находится, delete_user_if_exists молча ничего не удалит"""
        response = self._search(email)
        assert self._response_has_user(response, email), (
            f"Пользователь {email} не находится через find_user: уборка за ним не сработает "
            f"(ключи {USER_EMAIL_KEYS}).\n"
            f"Ответ поиска ({response.status}): {response.text()[:ERROR_BODY_LIMIT]}"
        )

    # ----- Статус и права -----
    def block_user(self, email: str):
        """Перевести пользователя из «Активен» в «Заблокирован» (если он активен)"""
        row = self._row(email)
        if row.get_by_text(STATUS_ACTIVE, exact=True).count() == 0:
            return
        row.get_by_text(STATUS_ACTIVE, exact=True).click()
        self.page.get_by_text(STATUS_BLOCKED, exact=True).last.click()
        self._apply()

    def _hr_checkbox(self, email: str):
        """Чекбокс HR-доступа: колонку ищем по тексту заголовка, а не по номеру"""
        headers = [" ".join(text.split()) for text in self.page.locator("table thead th").all_inner_texts()]
        index = next((i for i, text in enumerate(headers) if HR_COLUMN_HEADER in text), None)
        assert index is not None, f"В таблице нет колонки «{HR_COLUMN_HEADER}»: {headers}"
        return self._row(email).locator("td").nth(index).locator("input[type='checkbox']")

    def set_hr_access(self, email: str, enabled: bool = True):
        checkbox = self._hr_checkbox(email)
        if checkbox.is_checked() != enabled:
            checkbox.click()
        self._expect_checked(checkbox, enabled)
        self._apply()

    @staticmethod
    def _expect_checked(checkbox, enabled: bool):
        if enabled:
            expect(checkbox).to_be_checked()
        else:
            expect(checkbox).not_to_be_checked()

    # ----- Удаление -----
    def delete_user(self, email: str):
        """
        Удалить пользователя: сначала блокировка (активного удалить нельзя, DELETE вернёт 409),
        затем чекбокс удаления, «Подтвердить» и «Применить»
        """
        self.search_by_email(email)
        self.block_user(email)
        self._confirm_delete(email)

        with self.page.expect_response(
                lambda r: r.request.method == "DELETE" and r.url.rstrip("/").endswith(self.users_api),
                timeout=SEARCH_TIMEOUT_MS,
        ) as delete_info:
            self.page.locator(self.apply_button).first.click()
        assert delete_info.value.status == 204, (
            f"Пользователь не удалён: {delete_info.value.status} {delete_info.value.text()}"
        )

    def _confirm_delete(self, email: str):
        """
        Отметить чекбокс удаления (последний в строке) и подтвердить диалог.
        После поиска страница ещё догружает справочники и перерисовывает таблицу, поэтому
        перед кликом пауза, а при неудаче вся цепочка повторяется на свежей странице.
        """
        dialog = self.page.locator("div[role='dialog']").first
        for _ in range(DELETE_RETRIES):
            self.search_by_email(email)  # после «Применить» таблица сбрасывается
            self.page.wait_for_timeout(DIRECTORY_LOAD_PAUSE_MS)
            self._row(email).locator("input[type='checkbox']").last.click()
            try:
                expect(dialog).to_be_visible(timeout=DIALOG_SHOW_TIMEOUT_MS)
                dialog.get_by_role("button", name="Подтвердить").click(timeout=DIALOG_TIMEOUT_MS)
                expect(dialog).to_be_hidden(timeout=DIALOG_TIMEOUT_MS)
                return
            except (PlaywrightTimeoutError, AssertionError):
                self.open()  # свежая страница: убирает зависший диалог и устаревшую таблицу
        raise AssertionError("Не удалось подтвердить удаление пользователя")

    # ----- Проверки -----
    def assert_rows_count(self, expected: int):
        expect(self.page.locator(self.table_rows)).to_have_count(expected)

    def assert_user_in_list(self, email: str):
        expect(self.page.locator(self.table_rows, has_text=email)).to_have_count(1)

    def assert_user_not_in_list(self, email: str):
        expect(self.page.locator(self.table_rows, has_text=email)).to_have_count(0)

    def assert_duplicate_email_error(self):
        """Пользователю показано сообщение, что такой e-mail уже занят"""
        expect(
            self.page.get_by_text(re.compile(ERR_DUPLICATE_EMAIL_PATTERN, re.I)).first
        ).to_be_visible()

    def assert_user_deleted(self, email: str):
        """Выполнить поиск и убедиться, что пользователя в списке нет"""
        self._search(email)
        self.assert_user_not_in_list(email)

    def assert_first_name(self, email: str, name: str):
        expect(self.page.locator(self.table_rows, has_text=email)).to_contain_text(name)

    def assert_hr_access(self, email: str, enabled: bool = True):
        self.search_by_email(email)
        self._expect_checked(self._hr_checkbox(email), enabled)

    def email_blocked_by_browser(self) -> bool:
        """True, если e-mail не проходит нативную валидацию браузера (форму остановил браузер, а не приложение)"""
        return self.page.locator(self.form.email_input).evaluate("el => !el.validity.valid")

    def assert_password_autocomplete(self):
        """Оба поля пароля имеют autocomplete=new-password"""
        expect(self.page.locator(self.form.password_input)).to_have_attribute(
            "autocomplete", "new-password"
        )
        expect(self.page.locator(self.form.repeat_password_input)).to_have_attribute(
            "autocomplete", "new-password"
        )


# ---------------------------------------------------------------------------
# Партнёры
# ---------------------------------------------------------------------------
class StaffPartnersBlock(BasePage):
    """Блок «Партнёры» в разделе «Пользователи»"""

    def __init__(self, page: Page):
        super().__init__(page)
        self.url = f"{self.home_url}{USERS_PATH}"
        self.form = UserForm(self.action)

        self.add_partner_button = "button:has-text('Добавить партнера')"
        self.partner_search_input = "input[placeholder='Найти партнера']"
        self.partner_submit_button = ".modal button:has-text('Создать')"
        self.save_button = ".modal button:has-text('Сохранить')"

        self.company_input = "input[name='label']"
        self.licenses_input = "input[name='maxLicenses']"
        self.date_from_input = "input[name='startDate']"
        self.date_to_input = "input[name='expirationDate']"

    # ----- Вспомогательные методы -----
    def open(self):
        self.open_url(self.url)
        self.action.wait_for_element(self.add_partner_button)

    def _set_date(self, locator: str, value: str, delay: int = DATE_TYPING_DELAY_MS):
        """Ввести дату в календарное поле посимвольно и закрыть календарь"""
        field = self.page.locator(locator)
        field.click()
        field.press_sequentially(value, delay=delay)
        self.page.keyboard.press("Escape")

    def _set_period(self, date_from: str, date_to: str, end_first: bool = False,
                    delay: int = DATE_TYPING_DELAY_MS):
        """Ввести период; end_first=True: сначала дата окончания, потом начала"""
        if end_first:
            self._set_date(self.date_to_input, date_to, delay)
            self._set_date(self.date_from_input, date_from, delay)
        else:
            self._set_date(self.date_from_input, date_from, delay)
            self._set_date(self.date_to_input, date_to, delay)

    def _partner_row(self, company: str):
        return self.page.get_by_text(company, exact=True).locator(
            "xpath=ancestor::*[.//button[contains(., 'Настроить')]][1]"
        )

    # ----- Действия -----
    def open_create_form(self):
        self.action.click_element(self.add_partner_button)
        self.action.wait_for_element(self.modal)

    def type_licenses(self, value: str):
        """Ввести значение в поле лицензий по символам, как с клавиатуры"""
        field = self.page.locator(self.licenses_input)
        field.click()
        field.press_sequentially(value)

    def enter_period(self, date_from: str, date_to: str, end_first: bool = False,
                     delay: int = DATE_TYPING_DELAY_MS):
        """Ввести период в форму (без отправки)"""
        self._set_period(date_from, date_to, end_first=end_first, delay=delay)

    def fill_partner_form(self, company, licenses, date_from, date_to, admin, end_first=False):
        """Заполнить форму партнёра вместе с администратором (без отправки)"""
        self.action.enter_text_to_element(self.company_input, company)
        self.action.enter_text_to_element(self.licenses_input, str(licenses))
        self._set_period(date_from, date_to, end_first=end_first)

        # Обязательно выбрать хотя бы один раздел, иначе форма не отправляется
        self.page.get_by_text("Работа с персоналом", exact=True).click()

        self.form.fill(
            admin["last_name"], admin["first_name"], admin["email"], admin["password"], admin["password"]
        )

    def submit_partner_form(self):
        self.action.click_element(self.partner_submit_button)

    def create_partner(self, company, licenses, date_from, date_to, admin):
        """Создать партнёра с администратором и вернуть ответ сервера"""
        self.open_create_form()
        self.fill_partner_form(company, licenses, date_from, date_to, admin)
        with self.page.expect_response(f"**{PARTNER_API}") as response_info:
            self.submit_partner_form()
        return response_info.value

    def search_partner(self, company: str):
        self.action.enter_text_to_element(self.partner_search_input, company)
        self._click_search(self.partner_search_input)
        self._partner_row(company).wait_for()

    def change_licenses(self, company: str, licenses: int, date_from: str, date_to: str):
        """Изменить число лицензий и период действия партнёра"""
        self._partner_row(company).get_by_role("button", name="Настроить").click()
        self.action.wait_for_element(self.modal)
        self.page.locator(self.modal).locator(self.licenses_input).fill(str(licenses))
        self._set_period(date_from, date_to)

        with self.page.expect_response(
                lambda r: r.request.method in ("PUT", "PATCH", "POST") and PARTNER_API in r.url
        ) as info:
            self.action.click_element(self.save_button)
        assert info.value.ok, f"Лицензии не сохранены: {info.value.status}"
        self.action.wait_for_element(self.modal, state="hidden")

    def get_period(self) -> tuple[str, str]:
        """Текущие значения полей периода: календарь мог поправить введённые даты"""
        return (
            self.page.locator(self.date_from_input).input_value(),
            self.page.locator(self.date_to_input).input_value(),
        )

    # ----- Администратор партнёра -----
    def _partner_user_row(self, email: str):
        return self.page.locator("table tbody tr", has_text=email).first

    def _expand_partner(self, company: str, email: str):
        """Раскрыть партнёра (стрелка справа в строке), если список пользователей ещё не виден"""
        row = self._partner_user_row(email)
        try:
            row.wait_for(timeout=DIALOG_SHOW_TIMEOUT_MS)
        except PlaywrightTimeoutError:
            self._partner_row(company).get_by_role("button").last.click()
        expect(row).to_be_visible(timeout=SEARCH_TIMEOUT_MS)

    def _apply_partner_changes(self, company: str, method: str):
        """
        Нажать «Применить» в строке партнёра (на странице есть и другая кнопка «Применить», из блока
        «Пользователи») и вернуть ответ сервера на запрос с указанным методом
        """
        seen = []

        def on_request(request):
            if request.method != "GET":
                seen.append(f"{request.method} {request.url}")

        self.page.on("request", on_request)
        try:
            with self.page.expect_response(
                    lambda r: r.request.method == method and "/api/" in r.url,
                    timeout=SEARCH_TIMEOUT_MS,
            ) as response_info:
                self._partner_row(company).get_by_role("button", name="Применить").click()
        except PlaywrightTimeoutError:
            raise AssertionError(
                f"После «Применить» нет запроса {method}. Отправленные не-GET запросы: {seen}"
            ) from None
        finally:
            self.page.remove_listener("request", on_request)
        return response_info.value

    def _block_partner_admin(self, company: str, email: str):
        """Перевести администратора из «Активен» в «Заблокирован» (активного удалить нельзя)"""
        row = self._partner_user_row(email)
        if row.get_by_text(STATUS_ACTIVE, exact=True).count() == 0:
            return
        row.get_by_text(STATUS_ACTIVE, exact=True).click()
        self.page.get_by_text(STATUS_BLOCKED, exact=True).last.click()
        response = self._apply_partner_changes(company, "PATCH")
        assert response.ok, f"Администратор не заблокирован: {response.status}"

    def delete_partner_admin(self, company: str, email: str):
        """Удалить администратора партнёра: блокировка, корзина, «Подтвердить», «Применить»"""
        self.open()
        self.search_partner(company)
        self._expand_partner(company, email)
        self._block_partner_admin(company, email)

        dialog = self.page.locator("div[role='dialog']").first
        for _ in range(DELETE_RETRIES):
            self.open()
            self.search_partner(company)
            self._expand_partner(company, email)
            self._partner_user_row(email).locator("input[type='checkbox']").last.click()
            try:
                expect(dialog).to_be_visible(timeout=DIALOG_SHOW_TIMEOUT_MS)
                dialog.get_by_role("button", name="Подтвердить").click(timeout=DIALOG_TIMEOUT_MS)
                expect(dialog).to_be_hidden(timeout=DIALOG_TIMEOUT_MS)
                break
            except (PlaywrightTimeoutError, AssertionError):
                continue
        else:
            raise AssertionError("Не удалось подтвердить удаление администратора партнёра")

        response = self._apply_partner_changes(company, "DELETE")
        assert response.status == 204, (
            f"Администратор не удалён: {response.status} {response.text()}"
        )

    # ----- Проверки -----
    def assert_licenses_input_value(self, expected: str):
        expect(self.page.locator(self.licenses_input)).to_have_value(expected)

    def assert_error_text(self, text: str):
        """Текст ошибки виден; при провале в сообщение попадает весь текст формы"""
        try:
            expect(self.page.get_by_text(text).first).to_be_visible()
        except AssertionError as error:
            raise AssertionError(f"{error}\nТекст формы:\n{self.form_text()}") from None

    def assert_partner_in_list(self, company: str):
        expect(self.page.get_by_text(company, exact=True)).to_have_count(1)

    def assert_licenses(self, company: str, licenses: int):
        expect(self._partner_row(company)).to_contain_text(
            re.compile(rf"/\s*{licenses}\s*лиценз")
        )


# ---------------------------------------------------------------------------
# Справочник
# ---------------------------------------------------------------------------
class StaffDirectoryPage(BasePage):
    """Справочник заказчиков"""

    def __init__(self, page: Page):
        super().__init__(page)
        self.url = f"{self.home_url}{DIRECTORY_PATH}"

        self.customer_name_input = "input[placeholder='Введите наименование']"
        self.add_customer_button = "button:has-text('Добавить')"
        self.customer_icons = "[role=dialog] svg.bin"
        self.rename_input = "[role=dialog] input:not([placeholder])"

    def open(self):
        self.open_url(self.url)

    def open_customers(self):
        """Открыть окно «Заказчики», если оно ещё не открыто"""
        dialog = self.page.locator("[role=dialog].modal.show")
        if dialog.count() == 0:
            self.page.get_by_text(re.compile(r"^\s*Заказчики")).first.click()
        expect(self.page.locator(self.customer_name_input)).to_be_visible()

    def _customer_row(self, name: str):
        return self.page.get_by_text(name, exact=True).locator(
            "xpath=ancestor::*[.//*[local-name()='svg' and contains(@class,'bin')]][1]"
        )

    # ----- Действия -----
    def add_customer(self, name: str):
        self.open_customers()
        self.action.enter_text_to_element(self.customer_name_input, name)
        self.action.click_element(self.add_customer_button)

    def rename_customer(self, old_name: str, new_name: str):
        self.open_customers()
        self._customer_row(old_name).locator("svg.pen").click()
        self.page.locator(self.rename_input).fill(new_name)
        self.page.locator("button.btn-success:has(svg.save)").click()

    def delete_customer(self, name: str):
        self.open_customers()
        self._customer_row(name).locator("svg.bin").click()
        self.page.get_by_role("button", name="Подтвердить").click()
        expect(self.page.get_by_text(name, exact=True)).to_have_count(0)

    # ----- Проверки -----
    def assert_customer_visible(self, name: str):
        self.open_customers()
        expect(self.page.get_by_text(name, exact=True)).to_have_count(1)

    def assert_customer_absent(self, name: str):
        self.open_customers()
        expect(self.page.get_by_text(name, exact=True)).to_have_count(0)

    def customers_count(self) -> int:
        self.open_customers()
        expect(self.page.locator(self.customer_icons).first).to_be_visible()
        return self.page.locator(self.customer_icons).count()
