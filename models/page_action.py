import allure
from playwright.sync_api import Page


class PageAction:
    """Базовые действия над страницей; каждое действие отображается шагом в Allure"""

    def __init__(self, page: Page):
        self.page = page

    # ----- Навигация и ожидание URL -----
    @allure.step("Переход на страницу: {url}")
    def open_url(self, url: str):
        """Открыть страницу по полному адресу"""
        self.page.goto(url)

    @allure.step("Ожидание редиректа на {url}")
    def wait_redirect_for_url(self, url: str):
        """Дождаться перехода на точный адрес и проверить его"""
        self.page.wait_for_url(url)
        assert self.page.url == url, "Редирект не произошёл"

    @allure.step("Ожидание текста в URL: {part}")
    def wait_url_contains(self, part: str):
        """Дождаться, что адрес содержит указанную часть"""
        self.page.wait_for_url(f"**{part}**")

    # ----- Действия с элементами -----
    @allure.step("Ввод текста '{text}' в поле '{locator}'")
    def enter_text_to_element(self, locator: str, text: str):
        """Заполнить поле ввода"""
        self.page.fill(locator, text)

    @allure.step("Клик по элементу '{locator}'")
    def click_element(self, locator: str):
        """Кликнуть по элементу по локатору"""
        self.page.click(locator)

    @allure.step("Клик по элементу с ролью '{role}' и именем '{name}'")
    def click_by_role(self, role: str, name: str):
        """Кликнуть по элементу по роли и имени"""
        self.page.get_by_role(role, name=name).click()

    # ----- Ожидания и проверки видимости -----
    @allure.step("Ожидание состояния элемента '{locator}' = {state}")
    def wait_for_element(self, locator: str, state: str = "visible"):
        """Дождаться состояния первого элемента (visible, hidden, attached, detached)"""
        self.page.locator(locator).first.wait_for(state=state)

    @allure.step("Ожидание появления текста: '{text}'")
    def wait_text_visible(self, text: str):
        """Дождаться появления текста на странице"""
        self.page.get_by_text(text).wait_for(state="visible")

    @allure.step("Проверка видимости текста: '{text}'")
    def is_text_visible(self, text: str) -> bool:
        """Вернуть True, если текст сейчас виден на странице"""
        return self.page.get_by_text(text).is_visible()

    @allure.step("Проверка всплывающего сообщения: '{text}'")
    def check_pop_up_element_with_text(self, text: str):
        """Проверить, что уведомление с текстом появилось и затем исчезло"""
        locator = self.page.get_by_text(text)

        locator.wait_for(state="visible")
        assert locator.is_visible(), "Уведомление не появилось"

        locator.wait_for(state="hidden")
        assert not locator.is_visible(), "Уведомление не исчезло"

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
