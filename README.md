# Sanic Payment API

[![CI](https://github.com/skislyakow/sanic_payment_api/actions/workflows/ci.yml/badge.svg)](https://github.com/skislyakow/sanic_payment_api/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white)
![Sanic](https://img.shields.io/badge/Sanic-25.3-00B2A9)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-4169E1?logo=postgresql&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-E6671E?logo=sqlalchemy&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Code style](https://img.shields.io/badge/code%20style-ruff-D7FF64)

Асинхронное REST API для управления пользователями, счетами и платежами.
Авторизация по JWT, обработка подписанных платёжных вебхуков, миграции и
запуск одним кликом через Docker Compose.

## Возможности

- Авторизация по email/password, выдача JWT-токена.
- Профиль пользователя, список его счетов и платежей.
- Административные CRUD-операции с пользователями (с пагинацией списка).
- Приём платёжного вебхука с проверкой **HMAC-SHA256** подписи и идемпотентностью
  по `transaction_id`.
- Атомарное зачисление средств на счёт (SQL-level `balance = balance + amount`).

## Стек технологий

| Слой | Технология |
| --- | --- |
| Язык | Python 3.12 |
| Веб-фреймворк | Sanic 25.3 (ASGI через uvicorn) |
| База данных | PostgreSQL 15 |
| ORM | SQLAlchemy 2.0 (async, asyncpg) |
| Миграции | Alembic (psycopg2) |
| Валидация / настройки | Pydantic 2, pydantic-settings |
| Авторизация | JWT (python-jose), bcrypt |
| Инфраструктура | Docker, Docker Compose, uv |
| Разработка | pytest, ruff, GitHub Actions |

## Быстрый старт (Docker Compose)

```bash
git clone https://github.com/skislyakow/sanic_payment_api.git
cd sanic_payment_api
cp example.env .env
docker compose up --build
```

API будет доступно по адресу `http://127.0.0.1:8000`, база данных — на порту
из `POSTGRES_PORT`. Миграции применяются автоматически при старте контейнера.

> Для Docker Compose в `.env` можно оставить `POSTGRES_HOST=localhost` — сервис
> `api` переопределяет его на `db` внутри сети compose.

## Локальный запуск

Требуется Python 3.12 и запущенный PostgreSQL.

```bash
uv venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux / macOS
uv pip install -r requirements-dev.txt
cp example.env .env            # при необходимости поправьте POSTGRES_*
alembic upgrade head
python -m src.main
```

Для продакшена достаточно `uv pip install -r requirements.txt`.
Флаги `DEBUG` и `SQL_ECHO` по умолчанию выключены и включаются через `.env`.

## Переменные окружения

| Переменная | Назначение | По умолчанию |
| --- | --- | --- |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Подключение к БД | — |
| `POSTGRES_HOST` | Хост БД (`localhost` локально, `db` в Docker) | — |
| `POSTGRES_PORT` | Порт БД | — |
| `SECRET_KEY` | Секрет для HMAC-подписи вебхуков | — |
| `JWT_SECRET_KEY` | Секрет подписи JWT | — |
| `JWT_ALGORITHM` | Алгоритм JWT | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Время жизни токена | `30` |
| `DEBUG`, `SQL_ECHO` | Режим отладки и лог SQL | `false` |

`.env` не хранится в репозитории — используйте `example.env` как шаблон.

## API

| Метод | Путь | Доступ | Описание |
| --- | --- | --- | --- |
| `GET` | `/` | публичный | Health-check |
| `POST` | `/users/login` | публичный | Получить JWT |
| `GET` | `/users/me` | пользователь | Профиль |
| `GET` | `/users/me/accounts` | пользователь | Счета и балансы |
| `GET` | `/users/me/payments` | пользователь | Платежи пользователя |
| `GET` | `/users/?limit=100&offset=0` | администратор | Список пользователей |
| `POST` | `/users/` | администратор | Создать пользователя |
| `PATCH` | `/users/{user_id}` | администратор | Обновить пользователя |
| `DELETE` | `/users/{user_id}` | администратор | Удалить пользователя |
| `POST` | `/webhooks/payment` | подпись HMAC | Принять платёж |

Авторизационные эндпоинты ожидают заголовок `Authorization: Bearer <token>`.

### Пример входа

```bash
curl -X POST http://127.0.0.1:8000/users/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"testuser@example.com","password":"password"}'
```

### Подпись вебхука

Подпись считается по **каноническому JSON** тела запроса без поля `signature`
(ключи отсортированы, разделители без пробелов):

```python
import hashlib
import hmac
import json

payload = {
    "transaction_id": "txn_1001",
    "user_id": 1,
    "account_id": 1,
    "amount": 100.00,
}
message = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
payload["signature"] = hmac.new(
    SECRET_KEY.encode(), message, hashlib.sha256
).hexdigest()
```

Тело отправляется как есть; сервер вычисляет подпись по тем же правилам и
сравнивает её в constant-time. Повторная доставка того же `transaction_id`
не приведёт к двойному зачислению.

## Тесты и линтер

```bash
uv pip install -r requirements-dev.txt
pytest -q
ruff check src tests
```

## Структура проекта

```text
src/
├── main.py              # приложение Sanic, middleware сессий, health-check
├── api/                 # blueprint'ы: схемы, зависимости, users, webhooks
├── core/                # config, database, security
├── models/tables.py     # User, Account, Payment
├── services/            # repository, users, payments
└── migrations/          # Alembic env.py и ревизии
tests/                   # pytest-тесты
```

## Данные для входа (демо)

Начальная миграция создаёт двух тестовых пользователей:

- `testuser@example.com` / `password` (счёт с балансом `1000.00`)
- `admin@example.com` / `admin_password` (администратор)

**Для production эти аккаунты следует удалить или сменить пароли**, а секреты
из `example.env` заменить на собственные.
