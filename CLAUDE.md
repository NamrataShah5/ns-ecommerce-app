# ns-ecommerce-app

An e-commerce app built as a modular monolith: one deployable backend, split into modules with clear boundaries.

## Stack

- Backend: Python 3.13 + FastAPI, with uv for packages. Do not use pip.
- Database: PostgreSQL (Aurora on AWS later)
- Redis
- Later: OpenSearch
- Later: frontend in React/Next.js, in plain JavaScript. Do not use TypeScript.

## Layout

- `backend/app/main.py`: the FastAPI app and `GET /health`
- `backend/app/modules/`: one folder per module
- `backend/app/db.py`: SQLAlchemy engine, `Base` and the `get_session` dependency (`DATABASE_URL`)
- `backend/app/auth.py`: `get_current_user`, the one place login is checked (fake header login for now; Cognito later)
- `backend/migrations/`: Alembic migrations
- `backend/tests/`: pytest tests
- `backend/pyproject.toml` and `backend/uv.lock`: dependencies (commit both)
- `docker-compose.yml`: local PostgreSQL (port 5433) and Redis (port 6379)
- `.github/workflows/tests.yml`: runs the tests on every push

Modules: stores, products, users, cart, orders, inventory, payments, search, notifications.

## Current state

The stores module works (`POST /stores`, `GET /stores/{id}`, `PATCH /stores/{id}`, `GET /me/stores`, `GET /stores/search`) and uses PostgreSQL. Search is PostgreSQL full-text plus `pg_trgm` typo matching, in `backend/app/modules/stores/search.py`; it only returns verified stores, and can move to OpenSearch later without changing the endpoint. Check who may manage a store with `get_managed_store` / `can_manage_store` in `backend/app/modules/stores/access.py`, not by hand. The other modules are empty, and the app does not use Redis yet.

Each store has a `status` (`pending_verification`, `verified`, `rejected`; a database CHECK constraint). It defaults to `verified` until business verification exists, and the API does not let anyone change it yet.

Login is fake: `X-User-Id` and `X-User-Role` headers (`customer`, `business_owner`, `platform_admin`), disabled when `APP_ENV=production`.

## Commands

Run from `backend/`:

- Install dependencies: `uv sync`
- Add a package: `uv add <name>` (`--dev` for development only)
- Run the app: `uv run uvicorn app.main:app --reload`
- Run the tests: `uv run pytest` (needs PostgreSQL running; uses the `ecommerce_test` database)
- Apply migrations: `uv run alembic upgrade head`
- New migration: `uv run alembic revision --autogenerate -m "<what changed>"`, then read and fix the file

Run from the repo root:

- Start PostgreSQL and Redis: `docker compose up -d --wait`
- Stop them: `docker compose down`
