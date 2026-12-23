"""SQLite connection. The database is a single local file: backend/data/glowlab.db"""

from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATA_DIR.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "glowlab.db"

engine = create_engine(
    f"sqlite:///{DB_PATH}",
    connect_args={"check_same_thread": False},  # FastAPI serves requests from several threads
)


@event.listens_for(engine, "connect")
def _enforce_foreign_keys(dbapi_connection, _record):
    """SQLite ignores foreign keys unless asked, on every connection."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA journal_mode=WAL")   # readers and one writer no longer block each other
    cursor.execute("PRAGMA busy_timeout=5000")  # wait up to 5 s for a lock instead of failing at once
    cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    """All future models inherit from this."""


def get_db():
    """FastAPI dependency: one DB session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def utcnow():
    """Naive UTC timestamp (SQLite has no timezone type)."""
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).replace(tzinfo=None)


def ensure_schema() -> None:
    """Create missing tables AND add missing columns, so a database made by an older version keeps working.

    SQLAlchemy's create_all() only creates whole tables. This adds columns that models gained later
    (they must be nullable or have a default). It never drops or changes anything."""
    from sqlalchemy import inspect, text
    from sqlalchemy.schema import CreateColumn

    Base.metadata.create_all(bind=engine)
    inspector = inspect(engine)
    with engine.begin() as conn:
        for table in Base.metadata.sorted_tables:
            have = {c["name"] for c in inspector.get_columns(table.name)}
            for column in table.columns:
                if column.name not in have:
                    ddl = str(CreateColumn(column).compile(dialect=engine.dialect))
                    conn.execute(text(f'ALTER TABLE "{table.name}" ADD COLUMN {ddl}'))
