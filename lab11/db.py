import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR / "university.db"
SCHEMA_PATH = BASE_DIR / "schema.sql"
SEED_PATH = BASE_DIR / "seed.sql"


def connect(db_path: str | Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Открыть соединение с SQLite и включить внешние ключи."""
    connection = sqlite3.connect(str(db_path), timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def _table_exists(connection: sqlite3.Connection, table: str) -> bool:
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table,),
    ).fetchone()
    return row is not None


def init_db(
    db_path: str | Path = DEFAULT_DB_PATH,
    *,
    seed: bool = True,
) -> None:
    """Создать схему и при необходимости заполнить БД демонстрационными данными."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    connection = connect(path)
    try:
        if not _table_exists(connection, "students"):
            connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

        students_count = connection.execute(
            "SELECT COUNT(*) AS count FROM students"
        ).fetchone()["count"]

        if seed and students_count == 0:
            connection.executescript(SEED_PATH.read_text(encoding="utf-8"))

        connection.commit()
    finally:
        connection.close()
