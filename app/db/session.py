from sqlalchemy import URL, create_engine, text
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

database_url = URL.create(
drivername="postgresql+psycopg",
username=settings.db_user,
password=settings.db_password,
host=settings.db_host,
port=settings.db_port,
database=settings.db_name,
)

engine = create_engine(database_url, pool_pre_ping=True)

SessionLocal = sessionmaker(
bind=engine,
autoflush=False,
autocommit=False,
)

def test_connection() -> str:
  with engine.connect() as connection:
    connection.execute(text("SELECT 1"))
    return "Database connection successful!"  