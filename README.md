# test-promo

Django-проект с API для создания заказов и применения промокодов.(для теста добавил csrf_exempt, чтобы руками через postman проверить)

## Что внутри

- Django 5
- Логика заказов и промо в сервисном слое
- REST endpoint: `POST /api/orders/`
- Тесты для схем, сервиса и API

## Запуск

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate

pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

После запуска API будет доступен на `http://127.0.0.1:8000/api/orders/`.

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
