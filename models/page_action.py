import allure
from playwright.sync_api import Page

SECRET_MARKERS = ("password", "pass", "pwd")


class PageAction:
    """Базовые действия над страницей; каждое действие отображается шагом в Allure"""

    def __init__(self, page: Page):
        self.page = page

    # ----- Навигация и ожидание URL -----
    @allure.step("Переход на страницу: {url}")
    def open_url(self, url: str):
        """Открыть страницу по полному адресу"""
        self.page.goto(url)

    @allure.step("Ожидание текста в URL: {part}")
    def wait_url_contains(self, part: str):
        """Дождаться, что адрес содержит указанную часть"""
        self.page.wait_for_url(f"**{part}**")

    # ----- Действия с элементами -----
    def enter_text_to_element(self, locator: str, text: str, secret: bool | None = None):
        """Заполнить поле ввода; значения паролей в отчёт не попадают"""
        if secret is None:
            secret = any(marker in locator.lower() for marker in SECRET_MARKERS)
        shown = "***" if secret else text
        with allure.step(f"Ввод текста в поле '{locator}': {shown}"):
            self.page.fill(locator, text)

    @allure.step("Клик по элементу '{locator}'")
    def click_element(self, locator: str):
        """Кликнуть по элементу по локатору"""
        self.page.click(locator)

    # ----- Ожидания -----
    @allure.step("Ожидание состояния элемента '{locator}' = {state}")
    def wait_for_element(self, locator: str, state: str = "visible"):
        """Дождаться состояния первого элемента (visible, hidden, attached, detached)"""
        self.page.locator(locator).first.wait_for(state=state)

    # ----- Отчётность -----
    @allure.step("Скриншот страницы")
    def make_screenshot_and_attach_to_allure(self):
        """Сделать скриншот всей страницы и прикрепить его к отчёту Allure"""
        screenshot = self.page.screenshot(full_page=True)
        allure.attach(
            screenshot,
            name="Screenshot",
            attachment_type=allure.attachment_type.PNG,
        )
