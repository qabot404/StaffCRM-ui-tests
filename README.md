# StaffCRM UI tests

UI-автотесты модуля «Администрирование» Staff CRM на **Python**, **Pytest** и **Playwright**.
Отчёты формирует **Allure**.

## Что покрыто

| Раздел        | Проверки                                                          |
|:--------------|:------------------------------------------------------------------|
| **Навигация** | Открытие вкладок администрирования, отказ в доступе сотруднику    |
| **Пользователи** | Создание, поиск, редактирование, HR-доступ, удаление, валидация |
| **Партнёры**  | Создание, изменение числа лицензий                                |
| **Справочник** | Создание и переименование заказчика, валидация названия           |


## Структура проекта

```
StaffCRM/
├── constants.py # адрес стенда, пути страниц, вкладки админки
├── conftest.py # фикстуры: браузер, вход, тестовые данные
├── resources/
│ └── user_creds.py # учётки владельца и сотрудника (из .env)
├── utils/
│ └── data_generator.py # генерация уникальных данных
├── models/
│ ├── page_action.py # базовые действия (клик, ввод, скриншот)
│ ├── base_page.py # базовая страница
│ └── page_object_models.py # страницы: вход, админка, пользователи, партнёры, справочник
└── tests/
└── ui/ # тесты
```

## Фикстуры

| Фикстура | Назначение |
|---|---|
| `browser`, `page` | Браузер и чистая вкладка на каждый тест |
| `owner_page` | Вкладка с входом под владельцем системы |
| `employee_page` | Вкладка с входом под сотрудником без доступа к админке |
| `test_user` | Случайные данные пользователя |
| `created_user` | Пользователь, созданный через UI, удаляется после теста |
| `created_partner` | Партнёр с 3 лицензиями на 30 дней |
| `created_customer` | Заказчик в справочнике, удаляется после теста |

## Установка

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env
```

Заполните в `.env` учётные данные:

```
OWNER_EMAIL=
OWNER_PASSWORD=
EMPLOYEE_EMAIL=
EMPLOYEE_PASSWORD=
```


Файл `.env` не попадает в репозиторий. Пароли храните только локально.

## Запуск тестов

```bash
pytest tests/ui                    # все UI-тесты
pytest tests/ui -m smoke           # только smoke
pytest tests/ui -m regression      # регрессия
pytest tests/ui -m negative        # негативные сценарии
```

Маркеры: `ui`, `smoke`, `regression`, `negative`.

## Отчёт Allure

Для просмотра нужен Allure CLI (`brew install allure`).

```bash
pytest tests/ui --alluredir=allure-results --clean-alluredir
allure serve allure-results
```

Если `--alluredir` уже указан в `pytest.ini`, достаточно `pytest tests/ui`.

## Примечания

- Для удаления пользователя его сначала нужно заблокировать, затем подтвердить удаление и нажать «Применить».