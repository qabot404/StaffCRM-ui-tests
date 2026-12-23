import logging
import re
from datetime import date, timedelta
from pathlib import Path

import allure
import pytest
from playwright.sync_api import sync_playwright

from models.page_object_models import (
    StaffDirectoryPage,
    StaffLoginPage,
    StaffPartnersBlock,
    StaffUsersPage,
)
from resources.user_creds import employee_creds, owner_creds
from utils.data_generator import DataGenerator

log = logging.getLogger(__name__)

TRACE_DIR = Path("artifacts/traces")


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    """Сохраняет отчёт каждой стадии в тест, чтобы фикстура page могла проверить, упал ли он"""
    report = yield
    setattr(item, f"rep_{report.when}", report)
    return report


@pytest.fixture(scope="session")
def browser():
    """Один браузер Chromium на весь запуск"""
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        yield browser
        browser.close()


@pytest.fixture
def page(browser, request):
    """Чистая вкладка; при падении к отчёту прикладывается скриншот, trace сохраняется локально"""
    context = browser.new_context()
    context.tracing.start(screenshots=True, snapshots=True)
    page = context.new_page()
    yield page

    reports = [getattr(request.node, f"rep_{stage}", None) for stage in ("setup", "call")]
    failed = any(report is not None and report.failed for report in reports)

    if failed:
        try:
            allure.attach(
                page.screenshot(full_page=True),
                name="Скриншот при падении",
                attachment_type=allure.attachment_type.PNG,
            )
        except Exception:
            log.warning("Не удалось сделать скриншот", exc_info=True)

    try:
        if failed:
            TRACE_DIR.mkdir(parents=True, exist_ok=True)
            safe_name = re.sub(r"[^\w.-]+", "_", request.node.nodeid)[:80]
            trace_path = TRACE_DIR / f"{safe_name}_{abs(hash(request.node.nodeid)) % 10_000}.zip"
            context.tracing.stop(path=str(trace_path))
        else:
            context.tracing.stop()
    except Exception:
        log.warning("Не удалось сохранить trace", exc_info=True)
    finally:
        context.close()


@pytest.fixture
def owner_page(page):
    """Вкладка с входом под владельцем системы"""
    creds = owner_creds()
    login_page = StaffLoginPage(page)
    login_page.open()
    login_page.login(creds.email, creds.password)
    return page


@pytest.fixture
def employee_page(page):
    """Вкладка с входом под сотрудником без доступа к админке"""
    creds = employee_creds()
    login_page = StaffLoginPage(page)
    login_page.open()
    login_page.login(creds.email, creds.password)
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


def delete_user_if_exists(owner_page, email: str):
    """Удалить пользователя, если он ещё есть (тест мог удалить его сам)"""
    users_page = StaffUsersPage(owner_page)
    users_page.open()
    if users_page.find_user(email):
        users_page.delete_user(email)


def assert_cleanup_possible(owner_page, email: str):
    """
    Предохранитель уборки: только что созданный пользователь обязан находиться через find_user.
    Иначе delete_user_if_exists молча ничего не удалит, а тесты останутся зелёными.
    """
    users_page = StaffUsersPage(owner_page)
    users_page.open()
    users_page.assert_user_findable(email)


@pytest.fixture
def created_user(owner_page, test_user):
    """Пользователь, созданный через UI; удаляется после теста, если тест не удалил его сам"""
    users_page = StaffUsersPage(owner_page)
    users_page.open()
    response = users_page.create_user(
        test_user["last_name"], test_user["first_name"],
        test_user["email"], test_user["password"],
    )
    assert response.status == 200, f"Пользователь не создан: {response.status}"
    assert_cleanup_possible(owner_page, test_user["email"])

    yield test_user

    delete_user_if_exists(owner_page, test_user["email"])


@pytest.fixture
def cleanup_test_user(owner_page, test_user):
    """Данные пользователя, которого тест мог создать на стенде; после теста он удаляется"""
    yield test_user

    try:
        delete_user_if_exists(owner_page, test_user["email"])
    except Exception:  # уборка не должна ронять тест
        log.warning("Не удалось удалить пользователя %s", test_user["email"], exc_info=True)


@pytest.fixture
def created_partner(owner_page, test_user):
    """Партнёр с 3 лицензиями на 30 дней; после теста удаляется его администратор (партнёра удалить нельзя)"""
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

    try:
        StaffPartnersBlock(owner_page).delete_partner_admin(company, test_user["email"])
    except Exception:  # уборка не должна ронять тест
        log.warning("Не удалось удалить администратора партнёра %s", test_user["email"], exc_info=True)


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
