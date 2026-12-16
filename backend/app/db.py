"""One SQLite file: mode, accounts, settings versions, saved results, last inputs.

Written with SQLAlchemy and plain column types only (no SQLite-only features),
so the same models run on another database later.
"""

from __future__ import annotations

import os
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, create_engine, event, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from app.defaults import seed_lists, seed_settings

DEFAULT_DB = Path(__file__).resolve().parents[1] / "data" / "embroidery.sqlite"


def now() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class AppState(Base):
    __tablename__ = "app_state"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    mode: Mapped[str] = mapped_column(String(10), default="solo")


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(16))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class SessionToken(Base):
    __tablename__ = "sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SettingsVersion(Base):
    """Each saved change makes a new version: the full snapshot, who and when."""

    __tablename__ = "settings_versions"
    version: Mapped[int] = mapped_column(Integer, primary_key=True)
    settings: Mapped[dict] = mapped_column(JSON)
    lists: Mapped[dict] = mapped_column(JSON)
    saved_by: Mapped[str] = mapped_column(String(64))
    saved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    note: Mapped[str] = mapped_column(String(200), default="")


class Result(Base):
    """A saved run. Add-only: never updated, never deleted."""

    __tablename__ = "results"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    inputs: Mapped[dict] = mapped_column(JSON)
    output: Mapped[dict] = mapped_column(JSON)
    settings_version: Mapped[int] = mapped_column(ForeignKey("settings_versions.version"))
    settings_used: Mapped[dict] = mapped_column(JSON)
    one_run_changes: Mapped[dict] = mapped_column(JSON)
    run_by: Mapped[str] = mapped_column(String(64))
    run_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class LastInputs(Base):
    __tablename__ = "last_inputs"
    username: Mapped[str] = mapped_column(String(64), primary_key=True)
    inputs: Mapped[dict] = mapped_column(JSON)


class ResultIsAddOnly(RuntimeError):
    pass


@event.listens_for(Result, "before_update")
def _no_update(mapper, connection, target):
    raise ResultIsAddOnly("a saved result is never edited; rerun to make a new one")


@event.listens_for(Result, "before_delete")
def _no_delete(mapper, connection, target):
    raise ResultIsAddOnly("a saved result is never deleted")


def make_sessionmaker(url: str | None = None) -> sessionmaker:
    if url is None:
        path = Path(os.environ.get("EMBROIDERY_DB", DEFAULT_DB))
        path.parent.mkdir(parents=True, exist_ok=True)
        url = f"sqlite:///{path}"
    engine = create_engine(url, connect_args={"check_same_thread": False} if url.startswith("sqlite") else {})
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    with factory() as db:
        first_run(db)
    return factory


def first_run(db: Session) -> None:
    """Load the seed file into the settings store once; start in solo mode."""
    if db.get(AppState, 1) is None:
        db.add(AppState(id=1, mode="solo"))
    if db.scalar(select(SettingsVersion).limit(1)) is None:
        db.add(SettingsVersion(version=1, settings=seed_settings(), lists=seed_lists(),
                               saved_by="seed file", note="defaults from the seed file"))
    db.commit()


def latest_settings(db: Session) -> SettingsVersion:
    return db.scalar(select(SettingsVersion).order_by(SettingsVersion.version.desc()).limit(1))
