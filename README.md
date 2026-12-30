# ns-ecommerce-app

An e-commerce app built as a modular monolith with Python and FastAPI.

## What you need

- [uv](https://docs.astral.sh/uv/getting-started/installation/) (check with `uv --version`). It downloads Python 3.13 if you don't have it.
- Docker Desktop, open and running

## Set up (once)

From the repo root:

```bash
cd backend
uv sync
```

This creates `.venv` and installs the exact versions in `uv.lock`.

## Add a package

From `backend/`:

```bash
uv add redis            # needed by the app
uv add --dev some-tool  # only for development and tests
```

Commit both `pyproject.toml` and `uv.lock`. Don't use `pip install`: the next `uv sync` removes anything that isn't recorded.

## Run the tests

From `backend/`:

```bash
uv run pytest
```

The tests need PostgreSQL running (see below). They use a separate database, `ecommerce_test`, which they create and empty themselves, so they never touch your local data.

## Run the app

From `backend/`:

Start PostgreSQL first (see below), then bring the database up to date and start the app:

```bash
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

Then open:

- http://localhost:8000/health, which should show `{"status":"ok"}`
- http://localhost:8000/docs for the interactive API docs

Press Ctrl+C to stop the app.

## Change the database

The tables are created by Alembic migrations in `backend/migrations/versions/`. After changing a model, from `backend/`:

```bash
uv run alembic revision --autogenerate -m "describe the change"   # then read the new file
uv run alembic upgrade head
```

## Log in (fake, for now)

Until AWS Cognito is added, you say who you are with two headers:

- `X-User-Id`: any id, such as `alice`
- `X-User-Role`: `customer`, `business_owner` or `platform_admin`

For example:

```bash
curl -X POST localhost:8000/stores \
  -H "X-User-Id: alice" -H "X-User-Role: business_owner" \
  -H "Content-Type: application/json" -d '{"name": "Corner Shop"}'
```

This is turned off when `APP_ENV=production`. All of it lives in `get_current_user` in `backend/app/auth.py`, so moving to Cognito means changing that one function.

## Run PostgreSQL and Redis

The app uses PostgreSQL; Redis isn't used yet. From the repo root:

```bash
docker compose up -d --wait   # start
docker compose ps             # check status
docker compose down           # stop, keeping your data
```

PostgreSQL uses port 5433 instead of the usual 5432, so it can run alongside another PostgreSQL on your Mac.

| Service    | Address          | Login                                                   |
| ---------- | ---------------- | ------------------------------------------------------- |
| PostgreSQL | `localhost:5433` | user, password and database name are all `ecommerce`    |
| Redis      | `localhost:6379` | none                                                    |
