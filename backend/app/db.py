import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

# Defaults to the local PostgreSQL from docker-compose.yml.
DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+psycopg://ecommerce:ecommerce@localhost:5433/ecommerce",
)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_session():
    """FastAPI dependency: one database session per request."""
    with SessionLocal() as session:
        yield session
