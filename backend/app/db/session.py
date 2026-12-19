from collections.abc import Callable

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

_AFTER_COMMIT = "image_callbacks_after_commit"
_AFTER_ROLLBACK = "image_callbacks_after_rollback"


def apres_commit(session: Session, callback: Callable[[], None]) -> None:
    session.info.setdefault(_AFTER_COMMIT, []).append(callback)


def apres_rollback(session: Session, callback: Callable[[], None]) -> None:
    session.info.setdefault(_AFTER_ROLLBACK, []).append(callback)


@event.listens_for(Session, "after_commit")
def _executer_callbacks_commit(session: Session) -> None:
    callbacks = session.info.pop(_AFTER_COMMIT, [])
    session.info.pop(_AFTER_ROLLBACK, None)
    for callback in callbacks:
        callback()


@event.listens_for(Session, "after_rollback")
def _executer_callbacks_rollback(session: Session) -> None:
    session.info.pop(_AFTER_COMMIT, None)
    callbacks = session.info.pop(_AFTER_ROLLBACK, [])
    for callback in callbacks:
        callback()


engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    echo=settings.sql_echo,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)