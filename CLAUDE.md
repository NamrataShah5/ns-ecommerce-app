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
- `backend/tests/`: pytest tests
- `backend/pyproject.toml` and `backend/uv.lock`: dependencies (commit both)
- `docker-compose.yml`: local PostgreSQL (port 5433) and Redis (port 6379)
- `.github/workflows/tests.yml`: runs the tests on every push

Modules: stores, products, users, cart, orders, inventory, payments, search, notifications.

## Current state

Skeleton only. The modules are empty, and the app does not connect to PostgreSQL or Redis yet.

## Commands

Run from `backend/`:

- Install dependencies: `uv sync`
- Add a package: `uv add <name>` (`--dev` for development only)
- Run the app: `uv run uvicorn app.main:app --reload`
- Run the tests: `uv run pytest`

Run from the repo root:

- Start PostgreSQL and Redis: `docker compose up -d --wait`
- Stop them: `docker compose down`
