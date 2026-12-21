from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import event
from sqlmodel import Session, SQLModel, create_engine

from .config import Settings

_engines: dict[str, object] = {}


def get_engine(settings: Settings):
    key = str(settings.db_path)
    if key not in _engines:
        settings.data_dir.mkdir(parents=True, exist_ok=True)
        engine = create_engine(f"sqlite:///{settings.db_path}", connect_args={"check_same_thread": False})

        @event.listens_for(engine, "connect")
        def _pragmas(dbapi_conn, _):  # WAL: readers never block the check-in writer
            cur = dbapi_conn.cursor()
            cur.execute("PRAGMA journal_mode=WAL")
            cur.execute("PRAGMA foreign_keys=ON")
            cur.execute("PRAGMA busy_timeout=5000")
            cur.close()

        from . import models  # noqa: F401  (register tables)
        SQLModel.metadata.create_all(engine)
        _engines[key] = engine
    return _engines[key]


@contextmanager
def session(settings: Settings) -> Iterator[Session]:
    with Session(get_engine(settings)) as s:
        yield s
