from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from epic_events.core.settings import get_settings


class Base(DeclarativeBase):
    pass


def get_engine():
    settings = get_settings()
    # pool_pre_ping=True évite certains "stale connections" en prod ; sans effet néfaste en SQLite
    return create_engine(settings.DATABASE_URL, echo=False, future=True, pool_pre_ping=True)


Engine = get_engine()

# 👇 clé du fix : expire_on_commit=False => les attributs restent accessibles après commit/close
SessionLocal = sessionmaker(
    bind=Engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,  # <<< important
    future=True,
)


@contextmanager
def session_scope():
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
