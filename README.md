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

The tests don't need Docker.

## Run the app

From `backend/`:

```bash
uv run uvicorn app.main:app --reload
```

Then open:

- http://localhost:8000/health, which should show `{"status":"ok"}`
- http://localhost:8000/docs for the interactive API docs

Press Ctrl+C to stop the app.

## Run PostgreSQL and Redis

The app doesn't use these yet, so this step is optional for now. From the repo root:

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
