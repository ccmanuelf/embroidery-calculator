"""The HTTP API. Every route here has a caller in the page (no orphans)."""

from __future__ import annotations

import math

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import auth, calc, designfile, exports, limits, mathview, picture, record
from app.labels import screen_labels
from app.auth import Caller, current_caller, get_db, not_on_demo, require
from app.db import (AppState, LastInputs, Result, SettingsVersion, User, latest_settings, now, stamp,
                    version_codes)
from app.defaults import cost_settings, seed_settings
from app.rules import SOURCE_TAGS, RuleError, check_lists, check_settings, check_value

router = APIRouter(prefix="/api")

INPUT_KEYS = ("stitches", "stitches_per_color", "colors", "trims", "logos", "pieces_per_hoop", "quantity",
              "thread_item_id", "bobbin_id", "hoop_id", "layers", "topping", "machine_id",
              "compare_heads", "bobbin_stitches", "heads_per_operator", "due_date", "design_file",
              "picture", "product", "description")


# A setting's description keys a later seed file added; one missing from an older store is read from the seed. Its
# limits (min, max, integer, choices, optional) are left as the store has them, so a stored value is never refused.
SEED_KEYS = ("group", "unit", "kind", "source", "estimated", "note", "range", "warn_below", "warn_above", "cost")


def _latest(db: Session) -> SettingsVersion:
    """The latest settings version, read with any setting description key it lacks filled from the seed file; never
    a changed value, and nothing written (the next saved version carries them)."""
    current = latest_settings(db)
    seed = seed_settings()
    settings = {name: {**{k: seed[name][k] for k in SEED_KEYS if name in seed and k in seed[name] and k not in meta},
                       **meta} for name, meta in current.settings.items()}
    return SettingsVersion(version=current.version, settings=settings, lists=current.lists,
                           saved_by=current.saved_by, saved_at=current.saved_at, note=current.note,
                           by_app=current.by_app)


def _bad(code: str, where: str, **params):
    raise HTTPException(422, detail={"error": code, "field": where, "params": params})


def _visible_settings(metas: dict, caller: Caller) -> dict:
    hidden = set() if caller.sees_costs else cost_settings()
    return {n: m for n, m in metas.items() if n not in hidden}


def _all_finite(value) -> bool:
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, dict):
        return all(_all_finite(v) for v in value.values())
    if isinstance(value, (list, tuple)):
        return all(_all_finite(v) for v in value)
    return True


def _redact_output(output: dict, caller: Caller) -> dict:
    if caller.sees_costs:
        return output
    return {k: v for k, v in output.items() if k not in calc.COST_KEYS}


def result_view(r: Result, caller: Caller) -> dict:
    hidden = set() if caller.sees_costs else cost_settings()
    output, values = record.with_record(r.output, r.settings_used["values"])
    settings_rows = []
    # The picture's densities and widths are settings this result used only when its logo came from a picture.
    used_picture = bool(r.output.get("picture"))
    for name, meta in r.settings_used["metas"].items():
        if name in hidden or (meta["group"] == "picture" and not used_picture):
            continue
        settings_rows.append({
            "name": name, "value": values.get(name), "unit": meta["unit"],
            "group": meta["group"], "source": meta["source"], "estimated": meta.get("estimated", False),
            "note": meta.get("note", ""),
            "one_run": name in r.one_run_changes,
        })
    return {
        "id": r.id, "name": exports.stored_name(r.id, r.name), "run_by": r.run_by, "run_at": stamp(r.run_at),
        "settings_version": r.settings_version, "inputs": r.inputs,
        # A result saved before the shift length existed (Dec 20) recorded none: its shift length and per-shift
        # figures come back None, and the page and every export read "not recorded" (calc.with_face).
        "output": _redact_output(calc.with_face(output, values), caller),
        "settings": settings_rows,
        "lists": r.settings_used["lists"],
        "settings_values": {k: v for k, v in values.items() if k not in hidden},
        "one_run_changes": {k: v for k, v in r.one_run_changes.items() if k not in hidden},
        "shows_costs": caller.sees_costs,
        # A run a public demo visitor made says so in the page and the reports, not "this computer" (exports.run_by):
        # the row's own visitor tells it, whoever reads it.
        **({"on_demo": True} if r.visitor else {}),
    }


# ---------------------------------------------------------------- who and mode

# On the public demo nobody can lock the app or sign in, and no visitor saves what every visitor shares.
NO_ACCOUNTS = [Depends(not_on_demo("demo_no_accounts"))]
SHARED_READ_ONLY = [Depends(not_on_demo("demo_read_only"))]
# On the public demo a client makes at most 60 of these a minute: calculate, preview, read a file or picture, export.
RATE_LIMITED = [Depends(limits.rate_limited)]
PREVIEW_LIMITED = [Depends(limits.preview_rate_limited)]

@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.get("/me")
def me(request: Request, db: Session = Depends(get_db)) -> dict:
    current_mode = auth.mode(db)
    try:
        caller = current_caller(request, db)
    except HTTPException:
        return {"mode": current_mode, "signed_in": False}
    if caller.visitor:
        # The public demo is solo for everyone, whatever mode the store holds; the page shows the demo line.
        return {"mode": "solo", "signed_in": True, "username": caller.username, "role": caller.role, "demo": True}
    return {"mode": current_mode, "signed_in": True, "username": caller.username, "role": caller.role}


class SignIn(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


def _set_cookie(response: Response, request: Request, token: str) -> None:
    response.set_cookie(auth.COOKIE, token, httponly=True, samesite="strict",
                        secure=auth.cookie_is_secure(request), max_age=auth.SESSION_HOURS * 3600, path="/")


@router.post("/session", dependencies=NO_ACCOUNTS)
def sign_in(body: SignIn, request: Request, response: Response, db: Session = Depends(get_db)) -> dict:
    if auth.mode(db) != "team":
        _bad("solo_mode", "mode")
    limiter: auth.SignInLimiter = request.app.state.limiter
    name, address = body.username.lower(), request.client.host if request.client else ""
    if not limiter.reserve(name, address):
        raise HTTPException(429, detail={"error": "too_many_tries"})
    user = db.scalar(select(User).where(func.lower(User.username) == name))
    stored = user.password_hash if user is not None and user.active else auth._DUMMY_HASH
    if not auth.check_password(body.password, stored) or user is None or not user.active:
        raise HTTPException(401, detail={"error": "wrong_sign_in"})
    limiter.cleared(name, address)
    token = auth.start_session(db, user)
    _set_cookie(response, request, token)
    return {"username": user.username, "role": user.role}


@router.delete("/session", dependencies=NO_ACCOUNTS)
def sign_out(request: Request, response: Response, db: Session = Depends(get_db)) -> dict:
    auth.end_session(db, request.cookies.get(auth.COOKIE))
    response.delete_cookie(auth.COOKIE, path="/")
    return {"signed_in": False}


class ModeChange(BaseModel):
    mode: str
    username: str | None = Field(default=None, max_length=64)
    password: str | None = Field(default=None, max_length=256)


@router.post("/mode", dependencies=NO_ACCOUNTS)
def change_mode(body: ModeChange, response: Response, request: Request, db: Session = Depends(get_db),
                caller: Caller = Depends(require("admin"))) -> dict:
    state = db.get(AppState, 1)
    if body.mode not in ("solo", "team"):
        _bad("not_a_choice", "mode", choices=["solo", "team"])
    if body.mode == state.mode:
        return {"mode": state.mode}
    if body.mode == "team":
        created = None
        admins = db.scalars(select(User).where(User.role == "admin", User.active.is_(True))).all()
        if not admins:
            username = (body.username or "").strip()
            if not username:
                _bad("required", "username")
            if len(body.password or "") < auth.MIN_PASSWORD:
                _bad("password_short", "password", minimum=auth.MIN_PASSWORD)
            if db.scalar(select(User).where(func.lower(User.username) == username.lower())):
                _bad("name_taken", "username")
            admin = User(username=username, password_hash=auth.hash_password(body.password), role="admin")
            db.add(admin)
            db.flush()
            created = admin
        state.mode = "team"
        db.commit()
        # Only the account just made here is signed in; an existing account signs in with its password.
        if created is not None:
            token = auth.start_session(db, created)
            _set_cookie(response, request, token)
        return {"mode": "team"}
    state.mode = "solo"
    db.commit()
    auth.end_all_sessions(db)
    response.delete_cookie(auth.COOKIE, path="/")
    return {"mode": "solo"}


# ---------------------------------------------------------------- settings

@router.get("/settings")
def get_settings(db: Session = Depends(get_db), caller: Caller = Depends(current_caller)) -> dict:
    current = _latest(db)
    metas = _visible_settings(current.settings, caller)
    return {
        "version": current.version, **{k: v for k, v in _saved(current).items() if k.startswith("saved_by")},
        "saved_at": stamp(current.saved_at),
        "settings": metas, "lists": current.lists,
        # On the public demo every value reads, and changes for one run only: nothing shared is saved.
        "read_only": bool(caller.visitor) or not caller.at_least("poweruser"),
        "shows_costs": caller.sees_costs, "source_tags": list(SOURCE_TAGS),
        "legal_max_hours": calc.legal_weekly_hours(current.settings["plan_year"]["value"]),
        "labels": screen_labels(caller.sees_costs, set() if caller.sees_costs else cost_settings()),
    }


class SettingsSave(BaseModel):
    settings: dict = Field(default_factory=dict)
    sources: dict = Field(default_factory=dict)
    notes: dict = Field(default_factory=dict)
    lists: dict | None = None
    note: str = Field(default="", max_length=200)


@router.put("/settings", dependencies=SHARED_READ_ONLY)
def save_settings(body: SettingsSave, db: Session = Depends(get_db),
                  caller: Caller = Depends(require("poweruser"))) -> dict:
    current = _latest(db)
    metas = {n: dict(m) for n, m in current.settings.items()}
    values = {n: m["value"] for n, m in metas.items()}
    for name in body.settings:
        if name not in metas:
            _bad("unknown_setting", name)
        values[name] = body.settings[name]
    try:
        cleaned = check_settings(values, metas)
        lists = check_lists(body.lists) if body.lists is not None else current.lists
    except RuleError as err:
        _bad(err.code, err.where, **err.params)
    changed = False
    for name, value in cleaned.items():
        meta = metas[name]
        tag = body.sources.get(name)
        if tag is not None and tag not in SOURCE_TAGS:
            _bad("not_a_choice", f"sources.{name}", choices=list(SOURCE_TAGS))
        if value != meta["value"]:
            meta["value"] = value
            meta["source"] = tag or "entered"
            meta["estimated"] = (tag or "entered") == "estimated"
            changed = True
        elif tag and tag != meta["source"]:
            meta["source"] = tag
            meta["estimated"] = tag == "estimated"
            changed = True
        if name in body.notes:
            note = str(body.notes[name])[:200]
            if note != meta.get("note", ""):
                meta["note"] = note
                changed = True
    if lists != current.lists:
        changed = True
    if not changed:
        return {"version": current.version, "changed": False}
    version = SettingsVersion(version=current.version + 1, settings=metas, lists=lists,
                              saved_by=caller.username, note=body.note)
    db.add(version)
    db.commit()
    return {"version": version.version, "changed": True}


@router.get("/settings/versions")
def settings_versions(db: Session = Depends(get_db), caller: Caller = Depends(current_caller)) -> list[dict]:
    rows = db.scalars(select(SettingsVersion).order_by(SettingsVersion.version.desc()).limit(100))
    out = []
    for v in rows:
        row = {"version": v.version, **_saved(v), "saved_at": stamp(v.saved_at)}
        # A note a person wrote is free text and may name a rate, so only the roles that see costs read it; the
        # app's own notes are codes the page reads in its language, for everyone.
        if row["note_code"] is None and not caller.sees_costs:
            row["note"] = ""
        out.append(row)
    return out


def _saved(v: SettingsVersion) -> dict:
    """Who saved a version and its note: a person's name and words as written, or the app's own as codes."""
    by_code, note_code = version_codes(v.saved_by, v.note or "", bool(v.by_app))
    return {"saved_by": "" if by_code else v.saved_by, "saved_by_code": by_code,
            "note": "" if note_code else v.note, "note_code": note_code}


# ---------------------------------------------------------------- the logo's design file

@router.post("/design-file", dependencies=RATE_LIMITED)
async def read_design_file(request: Request, name: str = Query("", max_length=255),
                           caller: Caller = Depends(require("creator"))) -> dict:
    """Reads a DST file the page sends as the request body and answers the logo's inputs. The bytes are read in memory
    and this route writes no file and no database row; the file name comes back as text. A body that states a length
    over the limit is refused before this route (app.main); one that does not is counted here as it arrives."""
    # On the demo two at a time, the body read only once this request has its place (app.limits); a large file takes
    # a moment to decode, so it runs off the event loop and the page's other calls go on.
    async with limits.heavy_slot(auth.on_demo(request)) as run:
        chunks, total = [], 0
        async for chunk in request.stream():
            total += len(chunk)
            if total > designfile.MAX_BYTES:
                raise HTTPException(413, detail=designfile.too_large())
            chunks.append(chunk)
        try:
            return await run(designfile.read_dst, b"".join(chunks), name)
        except designfile.DesignFileError as err:
            _bad(err.code, "design_file", **err.params)


# ---------------------------------------------------------------- the logo's picture

@router.post("/picture", dependencies=RATE_LIMITED)
async def read_logo_picture(request: Request, name: str = Query("", max_length=255),
                            caller: Caller = Depends(require("creator"))) -> dict:
    """Reads a JPEG or PNG picture of the logo, sent as the request body, and answers its color regions in pixels. The
    bytes are read in memory and this route writes no file and no database row; the file name comes back as text."""
    # Decoding and measuring a large picture takes a moment; it runs off the event loop, and on the demo two at a time,
    # the body read only once this request has its place (app.limits), each at most DEMO_MAX_PIXELS (refused past
    # that, never shrunk).
    demo = auth.on_demo(request)
    most = picture.DEMO_MAX_PIXELS if demo else picture.MAX_PIXELS
    async with limits.heavy_slot(demo) as run:
        chunks, total = [], 0
        async for chunk in request.stream():
            total += len(chunk)
            if total > picture.MAX_BYTES:
                raise HTTPException(413, detail=picture.too_large())
            chunks.append(chunk)
        try:
            return await run(picture.read_picture, b"".join(chunks), name, most)
        except picture.PictureError as err:
            _bad(err.code, "picture", **err.params)


class PictureEstimate(BaseModel):
    picture: dict
    one_run: dict = Field(default_factory=dict)


@router.post("/picture/estimate", dependencies=RATE_LIMITED)
def estimate_picture(body: PictureEstimate, db: Session = Depends(get_db),
                     caller: Caller = Depends(require("creator"))) -> dict:
    """The stitch range for a picture already read, at the size and region types the page sends, with the settings a
    run would use (one-run changes included, for PowerUser and Admin). The run itself works it out again the same
    way, so the numbers the page fills in are the ones the result compares."""
    values = _run_values(db, caller, body.one_run)
    try:
        return picture.estimate(picture.check_picture(body.picture), values)
    except picture.PictureError as err:
        _bad(err.code, "picture", **err.params)


# ---------------------------------------------------------------- runs

class Run(BaseModel):
    name: str = Field(default="", max_length=120)
    inputs: dict
    one_run: dict = Field(default_factory=dict)


def _with_one_run(metas: dict, changes: dict) -> tuple[dict, dict]:
    """The saved settings' values with this run's one-run changes on top, each change checked by its own rule."""
    values = {n: m["value"] for n, m in metas.items()}
    one_run = {}
    for name, value in changes.items():
        if name not in metas:
            _bad("unknown_setting", name)
        try:
            one_run[name] = check_value(name, metas[name], value)
        except RuleError as err:
            _bad(err.code, err.where, **err.params)
    values.update(one_run)
    return values, one_run


def _run_values(db: Session, caller: Caller, changes: dict) -> dict:
    """The settings a run would use, for an answer that comes before the run (the picture's estimate)."""
    if changes and not caller.at_least("poweruser"):
        raise HTTPException(403, detail={"error": "role_needed", "role": "poweruser"})
    metas = _latest(db).settings
    values, _ = _with_one_run(metas, changes)
    try:
        return check_settings(values, metas)
    except RuleError as err:
        _bad(err.code, err.where, **err.params)


def _run(body: Run, db: Session, caller: Caller) -> Result:
    """Checks the job and works it out. The result is not saved here; /calculate saves it, /preview does not."""
    unknown = set(body.inputs) - set(INPUT_KEYS)
    if unknown:
        _bad("unknown_input", sorted(unknown)[0])
    if body.one_run and not caller.at_least("poweruser"):
        raise HTTPException(403, detail={"error": "role_needed", "role": "poweruser"})
    per_color = body.inputs.get("stitches_per_color")
    if per_color is not None and (not isinstance(per_color, list) or len(per_color) > 100
                                  or not all(isinstance(row, dict) for row in per_color)):
        _bad("not_a_list", "stitches_per_color")
    if "topping" in body.inputs and not isinstance(body.inputs["topping"], bool):
        _bad("not_a_choice", "topping", choices=[True, False])
    current = _latest(db)
    metas = current.settings
    values, one_run = _with_one_run(metas, body.one_run)
    try:
        check_settings(values, metas)
        output = calc.calculate(body.inputs, values, current.lists)
    except RuleError as err:
        _bad(err.code, err.where, **err.params)
    except calc.InputError as err:
        _bad(err.code, err.field, **err.params)
    if not _all_finite(output):
        # Settings at the edge of what the rules allow can still overflow; nothing unreadable is saved.
        _bad("too_large", "inputs")
    return Result(
        name=body.name.strip(),
        inputs=output["inputs_used"], output=output, settings_version=current.version,
        settings_used={"values": values, "metas": metas, "lists": current.lists},
        one_run_changes=one_run, run_by=caller.username, run_at=now(), visitor=caller.visitor)


def _shown(view: dict, lang: str, units: str) -> dict:
    """The tables and the math the page shows, built from the same view the exports use."""
    view = exports.in_language(view, lang)
    view["name"] = exports.shown_name(view["name"], lang, view["id"])
    view["shown"] = exports.screen_tables(view, lang, units)
    view["math"] = mathview.steps(view, lang, units)
    return view


@router.post("/preview", dependencies=PREVIEW_LIMITED)
def preview(body: Run, lang: str = Query("en", pattern="^(en|es)$"),
            units: str = Query("us", pattern="^(us|metric)$"),
            db: Session = Depends(get_db), caller: Caller = Depends(require("creator"))) -> dict:
    """The answer while the person types: the same calculation as /calculate, nothing saved."""
    return _shown(result_view(_run(body, db, caller), caller), lang, units)


@router.post("/calculate", dependencies=RATE_LIMITED)
def run_calculation(body: Run, lang: str = Query("en", pattern="^(en|es)$"),
                    units: str = Query("us", pattern="^(us|metric)$"),
                    db: Session = Depends(get_db), caller: Caller = Depends(require("creator"))) -> dict:
    result = _run(body, db, caller)
    # An unnamed result keeps no name: the page and the reports read it as "Order <its number>" in their language.
    db.add(result)
    kept = _kept_inputs(body.inputs, result.output)
    last = db.get(LastInputs, caller.owner)
    if last is None:
        last = LastInputs(username=caller.owner, inputs=kept)
        db.add(last)
    else:
        last.inputs = kept
    limits.touch(last)
    if caller.visitor:
        # The demo keeps each visitor's newest runs and a bounded store (app.limits); off the demo this route deletes nothing.
        db.flush()
        limits.prune_demo_store(db, caller.visitor)
    db.commit()
    return _shown(result_view(result, caller), lang, units)


# The parts of a job the run reads as a whole (the color rows, the design file, the picture): kept as the run used them.
WHOLE_INPUTS = ("stitches_per_color", "design_file", "picture")


def _kept_inputs(sent: dict, output: dict) -> dict:
    """The inputs kept for the next job: the keys the person sent, each as the run read it (security audit, Dec 25),
    so nothing the run did not read is stored. A value typed as text stays text ("4" comes back "4", as typed); an
    empty one stays empty, so its default is still named as one. A value the run did not use (heads per operator
    with the operator model off) is kept only as the whole number it would be read as."""
    used = output["inputs_used"]
    kept = {}
    for key, value in sent.items():
        if value is None or value == "":
            kept[key] = value
        elif key in WHOLE_INPUTS or isinstance(value, bool):
            kept[key] = used[key]
        elif used.get(key) is not None:
            kept[key] = str(used[key]) if isinstance(value, str) else used[key]
        else:
            try:
                number = calc._require_int({key: value}, key, 1)
            except calc.InputError:
                continue
            kept[key] = str(number) if isinstance(value, str) else number
    return kept


@router.get("/last-inputs")
def last_inputs(db: Session = Depends(get_db), caller: Caller = Depends(current_caller)) -> dict:
    last = db.get(LastInputs, caller.owner)
    inputs = dict(last.inputs) if last else None
    outdated = False
    if inputs and inputs.get("picture"):
        # A picture an earlier reader measured (before Dec 21) lacks what today's estimate needs; the page is told,
        # so it asks for the picture again instead of failing on it. The numbers it filled stay as typed values.
        try:
            picture.check_picture(inputs["picture"])
        except picture.PictureError as err:
            if err.code == "not_a_picture_estimate":
                inputs.pop("picture")
                outdated = True
    return {"inputs": inputs, "picture_outdated": outdated}


@router.get("/results")
def list_results(db: Session = Depends(get_db), caller: Caller = Depends(current_caller)) -> list[dict]:
    query = select(Result)
    if caller.visitor:
        # On the public demo each visitor lists only their own runs.
        query = query.where(Result.visitor == caller.visitor)
    rows = db.scalars(query.order_by(Result.id.desc()).limit(500))
    return [{"id": r.id, "name": exports.stored_name(r.id, r.name), "run_by": r.run_by, "run_at": stamp(r.run_at),
             "settings_version": r.settings_version, "quantity": r.inputs["quantity"],
             "stitches": r.inputs["stitches"], "one_run": bool(r.one_run_changes)} for r in rows]


def _get_result(db: Session, result_id: int, caller: Caller) -> Result:
    r = db.get(Result, result_id)
    # On the public demo another visitor's run is answered as no such result.
    if r is None or (caller.visitor and r.visitor != caller.visitor):
        raise HTTPException(404, detail={"error": "no_such_result"})
    return r


@router.get("/results/{result_id}")
def get_result(result_id: int, lang: str = Query("en", pattern="^(en|es)$"),
               units: str = Query("us", pattern="^(us|metric)$"),
               db: Session = Depends(get_db), caller: Caller = Depends(current_caller)) -> dict:
    return _shown(result_view(_get_result(db, result_id, caller), caller), lang, units)


@router.get("/results/{result_id}/export/{fmt}", dependencies=RATE_LIMITED)
async def export_result(request: Request, result_id: int, fmt: str, lang: str = Query("en", pattern="^(en|es)$"),
                        units: str = Query("us", pattern="^(us|metric)$"),
                        purpose: str = Query("bom", pattern="^(bom|crp)$"),
                        db: Session = Depends(get_db), caller: Caller = Depends(current_caller)) -> Response:
    # A PDF or XLSX takes memory and a moment to build: on the demo two at a time (app.limits). Every export is built
    # off the event loop, as before.
    async with limits.heavy_slot(auth.on_demo(request) and fmt in ("pdf", "xlsx")) as run:
        return await run(_export, result_id, fmt, lang, units, purpose, db, caller)


def _export(result_id: int, fmt: str, lang: str, units: str, purpose: str, db: Session, caller: Caller) -> Response:
    view = result_view(_get_result(db, result_id, caller), caller)
    if fmt == "json":
        body = exports.handoff(view, purpose)
        return Response(exports.json_bytes(body), media_type="application/json",
                        headers={"Content-Disposition": f'attachment; filename="result-{result_id}-handoff.json"'})
    makers = {"csv": (exports.to_csv, "text/csv; charset=utf-8"),
              "xlsx": (exports.to_xlsx, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
              "pdf": (exports.to_pdf, "application/pdf")}
    if fmt not in makers:
        raise HTTPException(404, detail={"error": "no_such_format"})
    maker, media = makers[fmt]
    view = exports.in_language(view, lang)
    view["name"] = exports.shown_name(view["name"], lang, view["id"])
    # The file's name in the export's language; the hand-off file above keeps its English name by design.
    stem = "resultado" if lang == "es" else "result"
    return Response(maker(view, lang, units), media_type=media,
                    headers={"Content-Disposition": f'attachment; filename="{stem}-{result_id}.{fmt}"'})


# ---------------------------------------------------------------- accounts

class NewUser(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(max_length=256)
    role: str


class UserChange(BaseModel):
    role: str | None = None
    active: bool | None = None
    password: str | None = Field(default=None, max_length=256)


def _user_row(u: User) -> dict:
    return {"id": u.id, "username": u.username, "role": u.role, "active": u.active}


@router.get("/users", dependencies=NO_ACCOUNTS)
def list_users(db: Session = Depends(get_db), caller: Caller = Depends(require("admin"))) -> list[dict]:
    return [_user_row(u) for u in db.scalars(select(User).order_by(User.username))]


@router.post("/users", dependencies=NO_ACCOUNTS)
def add_user(body: NewUser, db: Session = Depends(get_db), caller: Caller = Depends(require("admin"))) -> dict:
    if body.role not in auth.ROLES:
        _bad("not_a_choice", "role", choices=list(auth.ROLES))
    if len(body.password) < auth.MIN_PASSWORD:
        _bad("password_short", "password", minimum=auth.MIN_PASSWORD)
    name = body.username.strip()
    if not name:
        _bad("required", "username")
    if db.scalar(select(User).where(func.lower(User.username) == name.lower())):
        _bad("name_taken", "username")
    user = User(username=name, password_hash=auth.hash_password(body.password), role=body.role)
    db.add(user)
    db.commit()
    return _user_row(user)


@router.patch("/users/{user_id}", dependencies=NO_ACCOUNTS)
def change_user(user_id: int, body: UserChange, db: Session = Depends(get_db),
                caller: Caller = Depends(require("admin"))) -> dict:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(404, detail={"error": "no_such_user"})
    if body.role is not None and body.role not in auth.ROLES:
        _bad("not_a_choice", "role", choices=list(auth.ROLES))
    losing_admin = user.role == "admin" and user.active and (
        (body.role is not None and body.role != "admin") or body.active is False)
    if losing_admin:
        others = db.scalar(select(func.count()).select_from(User).where(
            User.role == "admin", User.active.is_(True), User.id != user.id))
        if not others:
            _bad("last_admin", "role")
    if body.password is not None:
        if len(body.password) < auth.MIN_PASSWORD:
            _bad("password_short", "password", minimum=auth.MIN_PASSWORD)
        user.password_hash = auth.hash_password(body.password)
    if body.role is not None:
        user.role = body.role
    if body.active is not None:
        user.active = body.active
    db.commit()
    if body.password is not None or body.active is False or body.role is not None:
        auth.end_all_sessions(db, user.id)
    return _user_row(user)
