import allure
from playwright.sync_api import expect, TimeoutError as PlaywrightTimeoutError

from constants import BASE_URL
from models.page_action import PageAction

# Окно, в котором мог бы уйти запоздавший запрос; для проверок «запрос не отправлен»
REQUEST_SETTLE_MS = 1_000


class BasePage:
    """Базовый класс страниц: общие действия и локаторы для всех Page Object"""

    def __init__(self, page):
        self.page = page
        self.action = PageAction(page)
        self.home_url = BASE_URL

        # Общие локаторы
        self.modal = ".modal"

    # ----- Навигация -----
    def open_url(self, url: str):
        """Открыть страницу по полному адресу"""
        self.action.open_url(url)

    def reload(self):
        """Обновить текущую страницу"""
        self.page.reload()

    # ----- Общие элементы -----
    def _click_search(self, input_selector: str):
        """Нажать кнопку «Поиск», расположенную после поля ввода"""
        self.page.locator(input_selector).locator(
            "xpath=following::button[normalize-space()='Поиск'][1]"
        ).click()

    # ----- Общие проверки и ожидания -----
    def assert_form_is_open(self):
        """Модальная форма всё ещё открыта"""
        expect(self.page.locator(self.modal)).to_be_visible()

    def wait_requests_settled(self):
        """
        Дать запоздавшему запросу время уйти, чтобы проверка «запрос не отправлен» его не пропустила.
        Отсутствие события дождаться нельзя, поэтому окно ограничено константой REQUEST_SETTLE_MS.
        """
        self.page.evaluate(
            "() => new Promise(resolve => requestAnimationFrame(() => setTimeout(resolve, 0)))"
        )
        self.page.wait_for_timeout(REQUEST_SETTLE_MS)

    def attach_form_text(self):
        """Прикрепить к отчёту текст открытой формы: видно, что именно показал интерфейс"""
        try:
            text = self.page.locator(self.modal).inner_text(timeout=1_000)
        except PlaywrightTimeoutError:
            text = "<форма не открыта>"
        allure.attach(text, name="Текст формы", attachment_type=allure.attachment_type.TEXT)

    # ----- Отчётность -----
    def make_screenshot_and_attach_to_allure(self):
        """Сделать скриншот и прикрепить его к отчёту Allure"""
        self.action.make_screenshot_and_attach_to_allure()
