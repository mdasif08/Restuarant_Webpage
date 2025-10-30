from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from pathlib import Path

# Always place the SQLite file in the project root (same folder as log_viewer.html)
BASE_DIR = Path(__file__).resolve().parent.parent
# Use the DB that was seeded under the backend directory
DB_FILE = (BASE_DIR / "backend" / "restaurant_logs.sqlite")
# Normalize path for SQLAlchemy (forward slashes)
DB_URI_PATH = DB_FILE.as_posix()
DATABASE_URL = f"sqlite:///{DB_URI_PATH}"

engine = create_engine(DATABASE_URL, future=True, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


