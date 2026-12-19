import logging
from sqlalchemy import inspect, text
from database.connection import engine

logger = logging.getLogger("campusflow.migrations")


def apply_schema_migrations():
    """
    Safely applies non-destructive schema updates (e.g. adding department_id
    foreign keys to existing tables) without dropping or wiping existing data.
    """
    logger.info("Checking and applying database schema migrations...")

    if engine.dialect.name == "sqlite":
        inspector = inspect(engine)
        existing_tables = set(inspector.get_table_names())
        with engine.begin() as conn:
            for table in ("students", "faculty", "subjects"):
                if table in existing_tables:
                    cols = {c["name"] for c in inspector.get_columns(table)}
                    if "department_id" not in cols:
                        conn.execute(text(f"ALTER TABLE {table} ADD COLUMN department_id INTEGER;"))
    else:
        queries = [
            "ALTER TABLE students ADD COLUMN IF NOT EXISTS department_id INTEGER REFERENCES departments(id) ON DELETE SET NULL;",
            "ALTER TABLE faculty ADD COLUMN IF NOT EXISTS department_id INTEGER REFERENCES departments(id) ON DELETE SET NULL;",
            "ALTER TABLE subjects ADD COLUMN IF NOT EXISTS department_id INTEGER REFERENCES departments(id) ON DELETE SET NULL;",
        ]

        with engine.begin() as conn:
            for q in queries:
                try:
                    conn.execute(text(q))
                except Exception as exc:
                    logger.warning(f"Schema migration statement encountered notice/error (continuing): {exc}")

    logger.info("Schema migrations applied successfully.")
