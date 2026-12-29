import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DATA_DIR = os.environ.get("DATA_DIR", os.path.join(os.path.dirname(os.path.dirname(__file__)), "data"))
os.makedirs(DATA_DIR, exist_ok=True)
DATABASE_URL = f"sqlite:///{os.path.join(DATA_DIR, 'openworld.db')}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(on=None):
    Base.metadata.create_all(bind=on or engine)
    _migrate(on or engine)


def will_change():
    """Would init_db change the tables that are there? It is tried on an empty copy of them. When that cannot be done: yes."""
    def tables(eng):
        with eng.connect() as conn:
            return [row[0] for row in conn.exec_driver_sql(
                "SELECT sql FROM sqlite_master WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%' ORDER BY rowid")]
    try:
        now, trial = tables(engine), create_engine('sqlite://')
        with trial.begin() as conn:
            for statement in now:
                conn.exec_driver_sql(statement)
        init_db(trial)
        return tables(trial) != now
    except Exception as error:
        print('[Recovery] Tables not compared:', type(error).__name__)
        return True


def _migrate(eng):
    """Add columns that may be missing from older schemas."""
    from sqlalchemy import text, inspect
    insp = inspect(eng)

    # Map of table -> list of (column_name, column_ddl)
    migrations = {
        "contact_messages": [
            ("notification_key", "VARCHAR"),
            ("notification_status", "VARCHAR NOT NULL DEFAULT 'legacy'"),
            ("notification_attempts", "INTEGER NOT NULL DEFAULT 0"),
            ("notification_next_at", "DATETIME"),
            ("notification_last_at", "DATETIME"),
            ("notification_error", "VARCHAR"),
            ("notification_reference", "VARCHAR"),
        ],
        "chat_sessions": [
            ("guest_access_hash", "VARCHAR"),
        ],
        "users": [
            ("is_admin", "BOOLEAN DEFAULT 0"),
            ("auth_revision", "INTEGER NOT NULL DEFAULT 0"),
        ],
        "game_versions": [
            ("parent_version_id", "VARCHAR"),
            ("is_suggested", "BOOLEAN DEFAULT 0"),
            ("suggestion_status", "VARCHAR"),
            ("suggested_at", "DATETIME"),
            ("reviewed_at", "DATETIME"),
            ("reviewed_by", "VARCHAR"),
            ("user_prompt", "TEXT"),
            ("is_published", "BOOLEAN DEFAULT 0"),
            ("published_at", "DATETIME"),
            ("publish_title", "VARCHAR"),
        ],
    }

    with eng.connect() as conn:
        for table, columns in migrations.items():
            existing = {c["name"] for c in insp.get_columns(table)}
            for col_name, col_ddl in columns:
                if col_name not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_ddl}"))
        conn.commit()
        conn.execute(text('CREATE UNIQUE INDEX IF NOT EXISTS ix_contact_notification_key ON contact_messages(notification_key)'))
        conn.commit()
