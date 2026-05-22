from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from config import get_settings

settings = get_settings()

engine = create_engine(
    settings.database_url,
    # Keep a pool of connections open rather than opening/closing on every request
    pool_pre_ping=True,     # test connections before using them
    pool_size=10,           # number of connections to keep open
    max_overflow=20,        # extra connections allowed beyond pool_size under load
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


class Base(DeclarativeBase):
    """
    Base class for all SQLAlchemy ORM entities.
    All entity classes in domain/entities/ inherit from this.
    """
    pass
