"""One SQLite file: mode, accounts, settings versions, saved results, last inputs.

Written with SQLAlchemy and plain column types only (no SQLite-only features),
so the same models run on another database later.
"""

from __future__ import annotations

import copy
import os
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import (JSON, Boolean, DateTime, ForeignKey, Integer, String, create_engine, event, false, inspect,
                        select, text)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from app.defaults import seed_lists, seed_settings

DEFAULT_DB = Path(__file__).resolve().parents[1] / "data" / "embroidery.sqlite"


def now() -> datetime:
    return datetime.now(UTC)


def stamp(when: datetime) -> str:
    """ISO 8601 with its UTC offset. SQLite hands back times without one; they were stored in UTC."""
    return (when if when.tzinfo else when.replace(tzinfo=UTC)).isoformat()


# Who saved a settings version the app made itself, and why, stored as a code and read in the page's language; such a
# version is marked `by_app`. A version the app saved before the codes and the mark holds the English words, and reads
# as its codes only when its saved-by and note are exactly a pair the app shipped (APP_WORDS).
SEED_BY, UPGRADE_BY = "code:seed", "code:upgrade"
VERSION_CODES = {
    "seed": "code:seed",
    "thread_items": "code:upgrade_thread_items",
    "bobbin_change": "code:upgrade_bobbin_change",
    "operator_model": "code:upgrade_operator_model",
    "shift_hours": "code:upgrade_shift_hours",
    "picture_estimate": "code:upgrade_picture_estimate",
    "picture_seed": "code:upgrade_picture_seed",
    "running_speed": "code:upgrade_running_speed",
}
APP_BY = {SEED_BY: "seed", UPGRADE_BY: "upgrade"}
APP_NOTES = {code: code[5:] for code in VERSION_CODES.values()}
# The (saved by, note) pairs earlier versions of the app stored in English, by the codes they mean: every wording the
# app shipped (git history of this file), the picture estimate's in two.
APP_WORDS = {
    ("seed file", "defaults from the seed file"): ("seed", "seed"),
    ("upgrade", "thread waste and cone length moved onto each thread item"): ("upgrade", "upgrade_thread_items"),
    ("upgrade", "bobbin changes now counted when a bobbin runs out"): ("upgrade", "upgrade_bobbin_change"),
    ("upgrade", "operator model added: handling time and heads per operator"): ("upgrade", "upgrade_operator_model"),
    ("upgrade", "shift length added: rate per shift and shifts for the order"): ("upgrade", "upgrade_shift_hours"),
    ("upgrade", "picture estimate added: stitch densities and stroke widths"): ("upgrade", "upgrade_picture_estimate"),
    ("upgrade", "picture estimate added: stitch densities, stroke widths and blend"):
        ("upgrade", "upgrade_picture_estimate"),
}


def version_codes(saved_by: str, note: str, by_app: bool) -> tuple[str | None, str | None]:
    """The codes a version's saved-by and note mean, or None for words a person wrote. Only a version the app saved
    reads as codes: one marked `by_app` with a code the app stores, or an unmarked one whose saved-by and note are
    exactly a pair the app shipped. A person named "upgrade", or a note typed as "code:...", stays as written."""
    if by_app:
        return APP_BY.get(saved_by), APP_NOTES.get(note or "")
    return APP_WORDS.get((saved_by, note or ""), (None, None))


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
    # True on a version the app saved itself (the seed file, an upgrade); a person's save is False. Added Dec 23: a
    # database made before then gets the column at start, False on every row it holds (APP_WORDS reads those).
    by_app: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())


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
    # The public demo's visitor who ran it (never shown); None for a run outside the demo. Added Dec 24: a database
    # made before then gets the column at start, None on every row it holds.
    visitor: Mapped[str | None] = mapped_column(String(64), nullable=True, default=None, index=True)


class LastInputs(Base):
    __tablename__ = "last_inputs"
    username: Mapped[str] = mapped_column(String(64), primary_key=True)
    inputs: Mapped[dict] = mapped_column(JSON)
    # When these inputs were last saved, so the public demo can let the oldest go first (app.limits). Added Dec 25: a
    # database made before then gets the column at start, empty on every row it holds.
    saved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, default=None)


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
    add_by_app_column(engine)
    add_visitor_column(engine)
    add_demo_limit_columns(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    with factory() as db:
        first_run(db)
    return factory


def add_by_app_column(engine) -> None:
    """A database made before Dec 23 gets settings_versions.by_app, False on every row; no stored value changes."""
    if "by_app" in {c["name"] for c in inspect(engine).get_columns("settings_versions")}:
        return
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE settings_versions ADD COLUMN by_app BOOLEAN NOT NULL DEFAULT FALSE"))


def add_visitor_column(engine) -> None:
    """A database made before Dec 24 gets results.visitor, empty on every row; no stored value changes."""
    if "visitor" in {c["name"] for c in inspect(engine).get_columns("results")}:
        return
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE results ADD COLUMN visitor VARCHAR(64)"))


def add_demo_limit_columns(engine) -> None:
    """A database made before Dec 25 gets last_inputs.saved_at, empty on every row, and the index on results.visitor
    the demo's caps read by; no stored value changes."""
    found = inspect(engine)
    with engine.begin() as conn:
        if "saved_at" not in {c["name"] for c in found.get_columns("last_inputs")}:
            conn.execute(text("ALTER TABLE last_inputs ADD COLUMN saved_at DATETIME"))
        if not any(ix["column_names"] == ["visitor"] for ix in found.get_indexes("results")):
            conn.execute(text("CREATE INDEX ix_results_visitor ON results (visitor)"))


def first_run(db: Session) -> None:
    """Load the seed file into the settings store once; start in solo mode."""
    if db.get(AppState, 1) is None:
        db.add(AppState(id=1, mode="solo"))
    if db.scalar(select(SettingsVersion).limit(1)) is None:
        db.add(SettingsVersion(version=1, settings=seed_settings(), lists=seed_lists(),
                               saved_by=SEED_BY, note=VERSION_CODES["seed"], by_app=True))
    db.commit()
    upgrade_thread_items(db)
    upgrade_bobbin_change(db)
    upgrade_operator_model(db)
    upgrade_shift_hours(db)
    upgrade_picture_estimate(db)
    upgrade_picture_seed(db)
    upgrade_running_speed(db)


def upgrade_thread_items(db: Session) -> None:
    """Settings saved before waste and cone length moved onto each thread item get one new version that moves them.

    Each item takes the old shared values, and the bobbin keeps the old shared waste, so no result changes.
    """
    current = latest_settings(db)
    items = current.lists.get("thread_items", [])
    if "bobbin_waste_percent" in current.settings and all("waste_percent" in i and "cone_length_m" in i for i in items):
        return
    settings = copy.deepcopy(current.settings)
    seed = seed_settings()
    old_waste = settings.pop("thread_waste_percent", seed["bobbin_waste_percent"])
    old_cone = settings.pop("cone_length_m", {"value": 5000})
    if "bobbin_waste_percent" not in settings:
        settings["bobbin_waste_percent"] = {**seed["bobbin_waste_percent"], "value": old_waste["value"],
                                            "source": old_waste.get("source", "default")}
    lists = copy.deepcopy(current.lists)
    for item in lists.get("thread_items", []):
        item.setdefault("waste_percent", old_waste["value"])
        item.setdefault("cone_length_m", old_cone["value"])
    db.add(SettingsVersion(version=current.version + 1, settings=settings, lists=lists, saved_by=UPGRADE_BY,
                           note=VERSION_CODES["thread_items"], by_app=True))
    db.commit()


def upgrade_bobbin_change(db: Session) -> None:
    """Settings saved with a separate bobbin change interval get one new version without it.

    The machine time now counts a bobbin change each time a bobbin runs out, so the old interval is no longer used.
    """
    current = latest_settings(db)
    if "bobbin_change_every_st" not in current.settings:
        return
    settings = copy.deepcopy(current.settings)
    settings.pop("bobbin_change_every_st")
    db.add(SettingsVersion(version=current.version + 1, settings=settings, lists=copy.deepcopy(current.lists),
                           saved_by=UPGRADE_BY, note=VERSION_CODES["bobbin_change"], by_app=True))
    db.commit()


OPERATOR_SETTINGS = ("operator_model_on", "handling_min_per_piece", "heads_per_operator", "single_head_hooping")


def upgrade_operator_model(db: Session) -> None:
    """Settings saved before the operator model get one new version that adds its settings from the seed file.

    From that version on, capacity counts the operator; results saved earlier keep the settings they used.
    """
    current = latest_settings(db)
    missing = [name for name in OPERATOR_SETTINGS if name not in current.settings]
    if not missing:
        return
    settings = copy.deepcopy(current.settings)
    seed = seed_settings()
    for name in missing:
        settings[name] = seed[name]
    db.add(SettingsVersion(version=current.version + 1, settings=settings, lists=copy.deepcopy(current.lists),
                           saved_by=UPGRADE_BY, note=VERSION_CODES["operator_model"], by_app=True))
    db.commit()


RUNNING_SETTINGS = ("running_speed_percent", "setup_min_per_order")


def upgrade_running_speed(db: Session) -> None:
    """Settings saved before the average running speed and the setup per order get one new version that adds both
    from the seed file (owner, Jan 1: 75% and 15 min). From that version on, machine time plans on the average speed
    and adds the setup once per order; results saved earlier keep the settings they used."""
    current = latest_settings(db)
    missing = [name for name in RUNNING_SETTINGS if name not in current.settings]
    if not missing:
        return
    settings = copy.deepcopy(current.settings)
    seed = seed_settings()
    for name in missing:
        settings[name] = seed[name]
    db.add(SettingsVersion(version=current.version + 1, settings=settings, lists=copy.deepcopy(current.lists),
                           saved_by=UPGRADE_BY, note=VERSION_CODES["running_speed"], by_app=True))
    db.commit()


def upgrade_shift_hours(db: Session) -> None:
    """Settings saved before the shift length existed get one new version that adds it from the seed file. It only
    adds the per-shift rates and the shifts for the order; no earlier number changes."""
    current = latest_settings(db)
    if "shift_hours" in current.settings:
        return
    settings = copy.deepcopy(current.settings)
    settings["shift_hours"] = seed_settings()["shift_hours"]
    db.add(SettingsVersion(version=current.version + 1, settings=settings, lists=copy.deepcopy(current.lists),
                           saved_by=UPGRADE_BY, note=VERSION_CODES["shift_hours"], by_app=True))
    db.commit()


PICTURE_SETTINGS = ("picture_fill_low", "picture_fill_high", "picture_satin_low", "picture_satin_high",
                    "picture_line_low", "picture_line_high", "picture_line_max_mm", "picture_satin_max_mm",
                    "picture_blend_percent")


def upgrade_picture_estimate(db: Session) -> None:
    """Settings saved before the picture estimate existed get one new version that adds its densities and widths
    from the seed file. They are read only when a run uses a picture, so no earlier number changes."""
    current = latest_settings(db)
    missing = [name for name in PICTURE_SETTINGS if name not in current.settings]
    if not missing:
        return
    settings = copy.deepcopy(current.settings)
    seed = seed_settings()
    for name in missing:
        settings[name] = seed[name]
    db.add(SettingsVersion(version=current.version + 1, settings=settings, lists=copy.deepcopy(current.lists),
                           saved_by=UPGRADE_BY, note=VERSION_CODES["picture_estimate"], by_app=True))
    db.commit()


# The picture settings the Dec 21 seed shipped before dfb6d80, which raised the satin's high density to 90 and lowered
# the blend's ceiling to 80 (owner, D5, Dec 23). OLD_SATIN is the satin entry's value, source and note as that seed
# wrote them (git show 185894c:backend/app/seed/settings.json).
OLD_SATIN = {"value": 60, "source": "estimated", "note": "published high"}
OLD_BLEND_MAX = 90


def upgrade_picture_seed(db: Session) -> None:
    """A store made from the Dec 21 seed before dfb6d80 gets today's satin high density and blend ceiling, once.

    The one change to stored values the owner approved (D5, Dec 23), for exactly these two settings. The satin's high
    density becomes today's seed entry (90 and its note) only while it is untouched: every settings version that holds
    it, from the first, has the Dec 21 seed's entry (value 60, source "estimated", note "published high"), so no person
    ever changed its value, source or note, not even to change it back. A 60 a person typed, marked or noted, at any
    time, before or after this upgrade, stays. The blend's ceiling of 90 becomes 80 unless the blend's value is above 80
    (it would no longer fit; the entry stays as it is), so on a store where its value was above 80 it moves at the
    first start that finds the value at 80 or less; a person cannot change a ceiling, and the blend's value is never
    changed. The change is one settings version the app saves; once it is saved the upgrade never runs again, and a
    store where nothing matches gets no version.
    """
    code = VERSION_CODES["picture_seed"]
    done = select(SettingsVersion).where(SettingsVersion.note == code, SettingsVersion.by_app.is_(True)).limit(1)
    if db.scalar(done) is not None:
        return
    current = latest_settings(db)
    settings = copy.deepcopy(current.settings)
    seed = seed_settings()
    changed = False
    if _untouched_since_seed(db, "picture_satin_high", OLD_SATIN):
        settings["picture_satin_high"] = copy.deepcopy(seed["picture_satin_high"])
        changed = True
    blend = settings.get("picture_blend_percent")
    if (blend and blend.get("max") == OLD_BLEND_MAX and isinstance(blend.get("value"), (int, float))
            and blend["value"] <= seed["picture_blend_percent"]["max"]):
        settings["picture_blend_percent"] = {**blend, "max": seed["picture_blend_percent"]["max"]}
        changed = True
    if not changed:
        return
    db.add(SettingsVersion(version=current.version + 1, settings=settings, lists=copy.deepcopy(current.lists),
                           saved_by=UPGRADE_BY, note=code, by_app=True))
    db.commit()


def _untouched_since_seed(db: Session, name: str, entry: dict) -> bool:
    """True when `name` is in the latest settings version and every version that holds it has `entry`'s keys exactly
    as `entry` gives them: the app put it there and no saved version, a person's or the app's, ever changed it."""
    held = False
    for version in db.scalars(select(SettingsVersion).order_by(SettingsVersion.version)):
        meta = version.settings.get(name)
        if meta is None:
            continue
        if any(meta.get(key) != want for key, want in entry.items()):
            return False
        held = True
    return held and name in latest_settings(db).settings


def latest_settings(db: Session) -> SettingsVersion:
    return db.scalar(select(SettingsVersion).order_by(SettingsVersion.version.desc()).limit(1))
