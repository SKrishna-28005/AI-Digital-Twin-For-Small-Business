"""SQLAlchemy engine/session setup + table creation."""
from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    pass


_connect_args = (
    {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
)

engine = create_engine(settings.database_url, connect_args=_connect_args, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create tables if they do not exist. Safe to call on every startup."""
    from app import models  # noqa: F401  (register mappers)

    Base.metadata.create_all(bind=engine)
    _migrate()


def _migrate() -> None:
    """Very small additive migrations for columns added after the first release."""
    with engine.begin() as conn:
        _add_column_if_missing(
            conn, "payment_methods", "kind", "kind VARCHAR(16) NOT NULL DEFAULT 'card'"
        )
        _add_column_if_missing(
            conn, "payment_methods", "details", "details VARCHAR(200) NOT NULL DEFAULT ''"
        )
        _add_column_if_missing(
            conn, "invoices", "payment_method", "payment_method VARCHAR(64) NOT NULL DEFAULT ''"
        )
        _add_column_if_missing(
            conn, "users", "password_hash", "password_hash VARCHAR(255) NOT NULL DEFAULT ''"
        )
        _add_column_if_missing(
            conn, "users", "is_admin", "is_admin BOOLEAN NOT NULL DEFAULT 0"
        )


def _add_column_if_missing(conn, table: str, column: str, ddl: str) -> None:
    cols = {row[1] for row in conn.exec_driver_sql(f"PRAGMA table_info({table})")}
    if column not in cols:
        conn.exec_driver_sql(f"ALTER TABLE {table} ADD COLUMN {ddl}")
