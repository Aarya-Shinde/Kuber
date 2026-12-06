from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker
from models import Base
from utils.paths import DB_PATH

db_url_path = DB_PATH.replace("\\", "/")
DB_URL = f"sqlite:///{db_url_path}"
engine = create_engine(DB_URL, echo=False)
SessionLocal = sessionmaker(bind=engine)


def init_db():
    # Create any missing tables (e.g. shortcut_presets, recurring_bills)
    Base.metadata.create_all(bind=engine)

    # Auto-migrate SQLite schema for missing columns on existing tables
    inspector = inspect(engine)
    if "debts" in inspector.get_table_names():
        with engine.begin() as conn:
            conn.execute(text("DROP TABLE debts"))

    if "financial_events" in inspector.get_table_names():
        columns = [c["name"] for c in inspector.get_columns("financial_events")]
        if "tags" not in columns:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE financial_events ADD COLUMN tags VARCHAR;"))

    if "assets" in inspector.get_table_names():
        asset_cols = [c["name"] for c in inspector.get_columns("assets")]
        if "is_liquidated" not in asset_cols:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE assets ADD COLUMN is_liquidated BOOLEAN DEFAULT 0;"))


def get_session():
    return SessionLocal()
