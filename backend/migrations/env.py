from alembic import context
from sqlalchemy import MetaData

from app.database import create_database_engine, database_url

target_metadata = MetaData()


def run_migrations() -> None:
    url = database_url()
    if url is None:
        raise RuntimeError("Cần cấu hình POSTGRES_PASSWORD trước khi chạy Alembic.")

    if context.is_offline_mode():
        context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
        with context.begin_transaction():
            context.run_migrations()
        return

    engine = create_database_engine(url)
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=target_metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


run_migrations()
