import os

from sqlalchemy import URL, Engine, create_engine, text


def database_url() -> URL | None:
    password = os.getenv("POSTGRES_PASSWORD")
    if not password:
        return None

    return URL.create(
        "postgresql+psycopg",
        username=os.getenv("POSTGRES_USER", "vietshield"),
        password=password,
        host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        database=os.getenv("POSTGRES_DB", "vietshield"),
    )


def create_database_engine(url: URL) -> Engine:
    return create_engine(
        url,
        connect_args={"connect_timeout": 3, "options": "-c statement_timeout=3000"},
        pool_pre_ping=True,
        pool_timeout=3,
    )


def check_database(engine: Engine) -> None:
    with engine.connect() as connection:
        connection.execute(text("SELECT 1")).scalar_one()
