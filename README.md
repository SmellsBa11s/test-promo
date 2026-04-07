# test-promo

В одном репозитории лежат **два независимых тестовых задания** (общий Django-проект, разные домены). Они **не связаны** по бизнес-логике и не требуют друг друга для проверки.

## Задание 1 — заказы и промокоды

Django-проект с API для создания заказов и применения промокодов.(для теста добавил csrf_exempt, чтобы руками через postman проверить)

- Логика в сервисном слое: `src/service/impl/order_service.py`, вход: `src/service/service.py`
- REST endpoint: `POST /api/orders/`
- Контракты и приложение: `src/orders/`

## Задание 2 — импорт рассылок из XLSX

- Логика: `src/service/impl/mailing_service.py`, вход: `service.mailing_service`
- Модели и команда: `src/mailing/`
- Команда: `python manage.py import_mailings path/to/file.xlsx`

Колонки в первой строке файла: `external_id`, `user_id`, `email`, `subject`, `message`.  

Пример файла: `examples/mailings_sample_5rows.xlsx` (в колонке `user_id` значения 1–5 для ручной проверки).

После импорта команда печатает на английском: `Rows processed`, `Records created`, `Records skipped`, `Rows with errors`.

---

## Запуск

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate

pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

API заказов: `http://127.0.0.1:8000/api/orders/`.

## Проверки качества

Если есть `make`:

```bash
make ci
```

Это запустит:

- проверку форматирования (`ruff format --check .`) — упадет, если код не отформатирован;
- линтер (`ruff check .`);
- тесты (`python manage.py test`).

Если `make` нет, можно запустить напрямую:

```bash
python -m ruff format --check .
python -m ruff check .
python manage.py test
```

## CI

В репозитории есть GitHub Actions workflow, который на каждый `push` и `pull_request` запускает те же проверки.
