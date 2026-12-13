from constants import BASE_URL
from models.page_action import PageAction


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

    # ----- Отчётность -----
    def make_screenshot_and_attach_to_allure(self):
        """Сделать скриншот и прикрепить его к отчёту Allure"""
        self.action.make_screenshot_and_attach_to_allure()
