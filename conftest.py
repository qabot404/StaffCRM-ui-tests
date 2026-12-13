from datetime import date, timedelta

import pytest
from playwright.sync_api import sync_playwright

from models.page_object_models import (
    StaffDirectoryPage,
    StaffLoginPage,
    StaffPartnersBlock,
    StaffUsersPage,
)
from resources.user_creds import EmployeeCreds, OwnerCreds
from utils.data_generator import DataGenerator


@pytest.fixture(scope="function")
def browser():
    """Браузер Chromium на каждый тест, закрывается после теста"""
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        yield browser
        browser.close()


@pytest.fixture(scope="function")
def page(browser):
    """Чистая вкладка без сессии, закрывается после теста"""
    page = browser.new_page()
    yield page
    page.close()


@pytest.fixture
def owner_page(page):
    """Вкладка с входом под владельцем системы"""
    login_page = StaffLoginPage(page)
    login_page.open()
    login_page.login(OwnerCreds.EMAIL, OwnerCreds.PASSWORD)
    return page


@pytest.fixture
def employee_page(page):
    """Вкладка с входом под сотрудником без доступа к админке"""
    login_page = StaffLoginPage(page)
    login_page.open()
    login_page.login(EmployeeCreds.EMAIL, EmployeeCreds.PASSWORD)
    return page


@pytest.fixture
def test_user():
    """Случайные данные нового пользователя, в системе не создаётся"""
    return {
        "last_name": DataGenerator.generate_random_last_name(),
        "first_name": DataGenerator.generate_random_first_name(),
        "email": DataGenerator.generate_random_email(),
        "password": DataGenerator.generate_random_password(),
    }


@pytest.fixture
def created_user(owner_page, test_user):
    """Пользователь, созданный через UI; удаляется после теста"""
    users_page = StaffUsersPage(owner_page)
    users_page.open()
    response = users_page.create_user(
        test_user["last_name"], test_user["first_name"],
        test_user["email"], test_user["password"],
    )
    assert response.status == 200, f"Пользователь не создан: {response.status}"

    yield test_user

    users_page.open()
    users_page.delete_user(test_user["email"])


@pytest.fixture
def created_partner(owner_page, test_user):
    """Партнёр с 3 лицензиями на 30 дней; после теста не удаляется"""
    partners = StaffPartnersBlock(owner_page)
    partners.open()
    company = DataGenerator.generate_company_name()
    today = date.today()
    date_from = today.strftime("%d.%m.%Y")
    date_to = (today + timedelta(days=30)).strftime("%d.%m.%Y")
    response = partners.create_partner(
        company=company,
        licenses=3,
        date_from=date_from,
        date_to=date_to,
        admin=test_user,
    )
    assert response.status == 200, f"Партнёр не создан: {response.status}"

    yield {
        "company": company,
        "admin": test_user,
        "date_from": date_from,
        "date_to": date_to,
    }


@pytest.fixture
def created_customer(owner_page):
    """Заказчик в справочнике; удаляется после теста"""
    directory = StaffDirectoryPage(owner_page)
    directory.open()
    name = DataGenerator.generate_customer_name()
    directory.add_customer(name)
    holder = {"name": name}

    yield holder

    directory.open()
    directory.delete_customer(holder["name"])
