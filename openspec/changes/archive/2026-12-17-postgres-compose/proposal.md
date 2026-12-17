# Proposal

## Why

Интервальные повторения добавляют долгоживущие таблицы и связи между ними, а текущая
схема создаётся `create_all` при старте и не умеет меняться без удаления файла SQLite.
Перед этой функцией нужны управляемые миграции и предсказуемая база, совпадающая с
заявленной целевой СУБД. Поэтому локальная разработка переезжает на PostgreSQL в Docker,
а схема начинает жить в миграциях.

## What Changes

- В корне появляется `compose.yaml` с сервисом PostgreSQL, именованным volume и
  healthcheck. Backend по-прежнему запускается локально через `uv`.
- Зависимость `psycopg` и `DATABASE_URL` на compose-базу; `.env.example` описывает запуск
  с PostgreSQL. Значением по умолчанию для приложения становится PostgreSQL.
- Alembic: базовая миграция текущей схемы и явная команда `alembic upgrade head`.
  Приложение больше не создаёт таблицы при старте; жизненный цикл отвечает только за
  каталог файлового хранилища.
- Тесты по умолчанию остаются быстрыми на SQLite. Добавляется путь запуска того же
  набора против PostgreSQL из compose, а также проверка накатывания миграций на чистую
  базу.
- Документация (`README.md`, `backend/README.md`, `docs/stack.md`, `AGENTS.md`,
  `.env.example`) описывает PostgreSQL и миграции вместо SQLite и `create_all`.
- **BREAKING** локальный запуск: перед первым стартом нужны `docker compose up -d` и
  `alembic upgrade head`; приложение без базы больше не поднимает схему само. Локальная
  SQLite-база не переносится — PostgreSQL начинается с чистой схемы.

## Capabilities

### New Capabilities

Нет. Изменение инфраструктурное: пользовательское поведение и HTTP-контракт не меняются,
поэтому `specs` намеренно пропущены (`skip_specs: true`).

### Modified Capabilities

Нет.

## Impact

- `compose.yaml` в корне, `backend/.env.example`, `backend/pyproject.toml` и `uv.lock`.
- `backend/app/core/config.py`, `backend/app/core/db.py`, `backend/app/main.py`.
- `backend/tests/conftest.py` и способ запуска тестов против PostgreSQL.
- `README.md`, `backend/README.md`, `docs/stack.md`, `AGENTS.md`.
- HTTP API, frontend и пользовательские сценарии не затрагиваются.
