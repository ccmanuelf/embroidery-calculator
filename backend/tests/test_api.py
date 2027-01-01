"""The API through the real app: database, roles, saved results and exports.

Each test gets a fresh database file, so tests never share settings or results.
"""

import csv
import io
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from pdftext import pdf_text
from sqlalchemy import select

from app.db import Result
from app.main import create_app

JOB = {"stitches": 10000, "colors": 5, "trims": 6, "logos": 1, "pieces_per_hoop": 1, "quantity": 1500,
       "hoop_id": "hoop-1", "layers": 1, "machine_id": "machine-2", "bobbin_id": "L"}
PASSWORD = "a-long-test-password"


def local(app, **kwargs) -> TestClient:
    """A browser on the computer the app runs on, as solo mode requires."""
    return TestClient(app, base_url="http://127.0.0.1:8712", client=("127.0.0.1", 50000), **kwargs)


@pytest.fixture
def solo(app):
    return local(app)


def team(app, roles=("reader", "creator", "poweruser")) -> dict:
    """Switch to team mode with one Admin and one account per role; return a signed-in client each."""
    admin = local(app)
    r = admin.post("/api/mode", json={"mode": "team", "username": "Admin 1", "password": PASSWORD})
    assert r.status_code == 200, r.text
    clients = {"admin": admin}
    for role in roles:
        assert admin.post("/api/users", json={"username": f"{role} 1", "password": PASSWORD, "role": role}).status_code == 200
        c = local(app)
        assert c.post("/api/session", json={"username": f"{role} 1", "password": PASSWORD}).status_code == 200
        clients[role] = c
    return clients


def has_cost_words(text: str) -> bool:
    """A cost setting, a cost row or a cost word, in English or Spanish ("shows_costs" is a flag, not a cost)."""
    return re.search(r"cone_price|cone price|precio del cono|\bcost(o|os|s)?\b", text, re.IGNORECASE) is not None


# ------------------------------------------------------------------ solo mode

def test_solo_mode_needs_no_sign_in_and_the_one_person_is_admin(solo):
    assert solo.get("/api/me").json() == {"mode": "solo", "signed_in": True, "username": "solo", "role": "admin"}


def test_a_run_reproduces_the_worked_example_and_is_saved_with_its_settings(solo):
    r = solo.post("/api/calculate", json={"name": "Example order 1", "inputs": JOB})
    assert r.status_code == 200, r.text
    view = r.json()
    assert view["output"]["needle"]["cones_up"] == 22
    assert view["output"]["cost"]["thread_per_order_up"] == pytest.approx(220.0)
    assert view["settings_version"] == 1
    names = {s["name"] for s in view["settings"]}
    assert {"needle_mm_per_stitch", "cone_price", "machine_hours_per_week"} <= names
    saved = solo.get(f"/api/results/{view['id']}").json()
    assert saved["output"] == view["output"]


def test_a_missing_required_input_stops_with_its_name(solo):
    job = dict(JOB)
    del job["quantity"]
    r = solo.post("/api/calculate", json={"inputs": job})
    assert r.status_code == 422
    assert r.json()["detail"] == {"error": "required", "field": "quantity", "params": {}}
    assert solo.get("/api/results").json() == []


def test_the_last_inputs_are_kept_for_the_next_run(solo):
    assert solo.get("/api/last-inputs").json() == {"inputs": None, "picture_outdated": False}
    solo.post("/api/calculate", json={"inputs": JOB})
    assert solo.get("/api/last-inputs").json()["inputs"] == JOB


def test_a_saved_change_makes_a_new_settings_version_with_who_and_when(solo):
    r = solo.put("/api/settings", json={"settings": {"needle_mm_per_stitch": 5}, "note": "try 5 mm"})
    assert r.json() == {"version": 2, "changed": True}
    s = solo.get("/api/settings").json()
    assert s["version"] == 2
    assert s["settings"]["needle_mm_per_stitch"]["value"] == 5
    assert s["settings"]["needle_mm_per_stitch"]["source"] == "entered"
    versions = solo.get("/api/settings/versions").json()
    assert [v["version"] for v in versions] == [2, 1]
    assert versions[0]["saved_by"] == "solo" and versions[0]["note"] == "try 5 mm"
    view = solo.post("/api/calculate", json={"inputs": JOB}).json()
    assert view["settings_version"] == 2
    # 10,000 x 0.005 x 1.2 = 60 m
    assert view["output"]["needle"]["per_piece_m"] == pytest.approx(60)


def test_saving_nothing_new_makes_no_version(solo):
    assert solo.put("/api/settings", json={"settings": {"needle_mm_per_stitch": 6}}).json() == {
        "version": 1, "changed": False}


@pytest.mark.parametrize("settings,field", [
    ({"needle_mm_per_stitch": -1}, "needle_mm_per_stitch"),
    ({"bobbin_waste_percent": "lots"}, "bobbin_waste_percent"),
    ({"thread_waste_percent": 20}, "thread_waste_percent"),
    ({"cone_length_m": 5000}, "cone_length_m"),
    ({"bobbin_change_every_st": 30000}, "bobbin_change_every_st"),
    ({"stabilizer_supply": "box"}, "stabilizer_supply"),
    ({"machine_hours_per_week": 47}, "machine_hours_per_week"),
    ({"no_such_setting": 1}, "no_such_setting"),
])
def test_a_bad_setting_is_refused_by_name(solo, settings, field):
    r = solo.put("/api/settings", json={"settings": settings})
    assert r.status_code == 422
    assert r.json()["detail"]["field"] == field
    assert solo.get("/api/settings").json()["version"] == 1


def test_machine_hours_follow_the_plan_year(solo):
    assert solo.get("/api/settings").json()["legal_max_hours"] == 46
    assert solo.put("/api/settings", json={"settings": {"plan_year": 2028}}).status_code == 200
    view = solo.post("/api/calculate", json={"inputs": JOB}).json()
    assert view["output"]["capacity"]["machine_hours_per_week"] == 44


def test_lists_can_be_changed_and_a_job_picks_from_them(solo):
    lists = solo.get("/api/settings").json()["lists"]
    lists["hoops"].append({"id": "hoop-2", "name": "Hoop 2", "length_in": 8, "width_in": 8})
    assert solo.put("/api/settings", json={"lists": lists}).status_code == 200
    r = solo.post("/api/calculate", json={"inputs": {**JOB, "hoop_id": "hoop-2"}})
    # 8 + 2 = 10 x 10 in cut does not fit a 10 x 12 sheet? It does: 10 <= 10 and 10 <= 12
    assert r.status_code == 200
    r = solo.post("/api/calculate", json={"inputs": {**JOB, "hoop_id": "hoop-9"}})
    assert r.json()["detail"]["error"] == "not_on_list"


def test_a_list_with_a_bad_row_is_refused_by_row(solo):
    lists = solo.get("/api/settings").json()["lists"]
    lists["machines"][0]["heads"] = 25
    r = solo.put("/api/settings", json={"lists": lists})
    assert r.status_code == 422
    assert r.json()["detail"]["field"] == "machines.1.heads"
    assert r.json()["detail"]["params"] == {"maximum": 24}


@pytest.mark.parametrize("change,code,params", [
    (lambda rows: rows.append({**rows[0], "name": "Hoop copy"}), "duplicate_id", {"row": "Hoop copy"}),
    (lambda rows: rows[0].update(id=" "), "missing_id", {"row": "Hoop 1"}),
    (lambda rows: rows[0].update(id="h" * 81), "id_too_long", {"row": "Hoop 1", "maximum": 80}),
])
def test_a_fault_in_a_rows_code_names_the_row_by_its_name_not_the_code_column(solo, change, code, params):
    # The lists show no id column (sweep, Dec 23), so a fault in the code points at the row and carries its name
    lists = solo.get("/api/settings").json()["lists"]
    change(lists["hoops"])
    r = solo.put("/api/settings", json={"lists": lists})
    assert r.status_code == 422
    row = len(lists["hoops"]) if code == "duplicate_id" else 1
    assert r.json()["detail"] == {"error": code, "field": f"hoops.{row}", "params": params}


def test_a_machine_of_up_to_24_heads_is_accepted_and_divides_the_cycle(solo):
    # Owner, Dec 17: a machine may have up to 24 heads; a 21-head machine runs like any other
    lists = solo.get("/api/settings").json()["lists"]
    lists["machines"].append({"id": "machine-21", "name": "Machine 21", "heads": 21, "speed_spm": 800})
    lists["machines"].append({"id": "machine-24", "name": "Machine 24", "heads": 24, "speed_spm": 800})
    assert solo.put("/api/settings", json={"lists": lists}).status_code == 200
    six = solo.post("/api/calculate", json={"inputs": JOB}).json()["output"]["machine"]
    big = solo.post("/api/calculate", json={"inputs": {**JOB, "machine_id": "machine-21"}}).json()["output"]["machine"]
    assert big["heads"] == 21 and big["cycle_min"] == pytest.approx(six["cycle_min"])
    # 13.667 min per cycle / 21 heads = 0.6508 min per piece
    assert big["min_per_piece"] == pytest.approx(six["cycle_min"] / 21)
    assert solo.post("/api/calculate", json={"inputs": {**JOB, "machine_id": "machine-24"}}).status_code == 200


def test_the_heads_table_follows_the_machine_or_the_persons_pick_and_is_saved_with_the_run(solo):
    lists = solo.get("/api/settings").json()["lists"]
    lists["machines"].append({"id": "machine-21", "name": "Machine 21", "heads": 21, "speed_spm": 800})
    assert solo.put("/api/settings", json={"lists": lists}).status_code == 200
    # left empty, the table goes to the picked machine's 21 heads, and its last row is the machine's own result
    view = solo.post("/api/calculate", json={"inputs": {**JOB, "machine_id": "machine-21", "compare_heads": ""}}).json()
    rows = view["output"]["head_comparison"]
    assert [r["heads"] for r in rows] == list(range(1, 22))
    assert rows[-1]["min_per_piece"] == pytest.approx(view["output"]["machine"]["min_per_piece"])
    assert view["inputs"]["compare_heads"] == 21
    # a person who thinks in 1 to 4 heads picks 4; the saved run, its screen and its exports all show 4 rows
    view = solo.post("/api/calculate", json={"inputs": {**JOB, "machine_id": "machine-21", "compare_heads": "4"}}).json()
    assert view["inputs"]["compare_heads"] == 4
    again = solo.get(f"/api/results/{view['id']}").json()
    assert [r[0] for r in again["shown"]["heads"]] == ["1", "2", "3", "4"]
    text = solo.get(f"/api/results/{view['id']}/export/csv").content.decode("utf-8-sig")
    out = list(csv.reader(io.StringIO(text)))
    start = out.index(["Heads compared"]) + 2
    assert [r[0] for r in out[start:start + 4]] == ["1", "2", "3", "4"]
    assert out[start + 4] == []
    sheet = load_workbook(io.BytesIO(solo.get(f"/api/results/{view['id']}/export/xlsx").content))["Heads compared"]
    assert [c.value for c in sheet["A"]] == ["Heads", 1, 2, 3, 4]
    # the pick comes back for the next job as typed
    assert solo.get("/api/last-inputs").json()["inputs"]["compare_heads"] == "4"
    # 25 is refused
    r = solo.post("/api/calculate", json={"inputs": {**JOB, "compare_heads": 25}})
    assert r.status_code == 422
    assert r.json()["detail"]["field"] == "compare_heads"
    assert r.json()["detail"]["params"] == {"maximum": 24}


def test_a_one_run_change_is_marked_and_leaves_the_saved_settings_alone(solo):
    view = solo.post("/api/calculate", json={"inputs": JOB, "one_run": {"bobbin_waste_percent": 10}}).json()
    # 10,000 x 0.003 x 1.1 = 33 m
    assert view["output"]["bobbin"]["per_piece_m"] == pytest.approx(33)
    assert view["one_run_changes"] == {"bobbin_waste_percent": 10}
    waste = next(s for s in view["settings"] if s["name"] == "bobbin_waste_percent")
    assert waste["one_run"]
    assert solo.get("/api/settings").json()["settings"]["bobbin_waste_percent"]["value"] == 20


def test_no_response_or_export_tags_a_setting_as_differing_from_the_default(solo):
    # A changed setting is the user's setting: nothing marks it against the default (owner, D5, Dec 23).
    tag = re.compile(r"differs?_from_default|today's default|differs from|inicial de hoy|distinto del", re.I)
    assert solo.put("/api/settings", json={"settings": {"needle_mm_per_stitch": 5}}).json()["changed"] is True
    settings = solo.get("/api/settings")
    assert not tag.search(settings.text)
    view = solo.post("/api/calculate", json={"inputs": JOB, "one_run": {"bobbin_waste_percent": 10}}).json()
    assert not tag.search(json.dumps(view))
    n = view["id"]
    for lang in ("en", "es"):
        shown = solo.get(f"/api/results/{n}?lang={lang}&units=us")
        assert not tag.search(shown.text)
        assert not tag.search(solo.get(f"/api/results/{n}/export/csv?lang={lang}").content.decode("utf-8-sig"))
        book = load_workbook(io.BytesIO(solo.get(f"/api/results/{n}/export/xlsx?lang={lang}").content))
        assert not any(tag.search(str(cell.value)) for ws in book.worksheets for row in ws.iter_rows() for cell in row
                       if cell.value)
        assert not tag.search(pdf_text(solo.get(f"/api/results/{n}/export/pdf?lang={lang}").content))
        # The settings it used still carry their other flags: the one-run change reads exactly as changed for this run
        # only, in the page's language, and nothing else
        flags = {row[0]: row[-1] for row in shown.json()["shown"]["settings"]}
        waste = {"en": "Bobbin thread waste", "es": "Desperdicio de hilo de bobina"}[lang]
        assert flags[waste] == {"en": "changed for this run only", "es": "cambiado solo para este cálculo"}[lang]
    for purpose in ("bom", "crp"):
        assert not tag.search(solo.get(f"/api/results/{n}/export/json?purpose={purpose}").text)


def test_a_saved_result_is_never_edited_or_deleted(app, solo):
    view = solo.post("/api/calculate", json={"inputs": JOB}).json()
    with app.state.sessionmaker() as db:
        row = db.scalar(select(Result).where(Result.id == view["id"]))
        row.name = "changed"
        with pytest.raises(Exception, match="never edited"):
            db.commit()
        db.rollback()
        row = db.get(Result, view["id"])
        db.delete(row)
        with pytest.raises(Exception, match="never deleted"):
            db.commit()
    assert solo.get(f"/api/results/{view['id']}").json()["name"] == view["name"]


def test_a_rerun_makes_a_new_result(solo):
    first = solo.post("/api/calculate", json={"inputs": JOB}).json()
    second = solo.post("/api/calculate", json={"inputs": JOB}).json()
    assert second["id"] != first["id"]
    assert [r["id"] for r in solo.get("/api/results").json()] == [second["id"], first["id"]]


# ------------------------------------------------------------------ exports

def test_every_export_is_a_copy_of_the_saved_result(solo):
    view = solo.post("/api/calculate", json={"name": "Example order 1", "inputs": JOB}).json()
    base = f"/api/results/{view['id']}/export"
    text = solo.get(f"{base}/csv").content.decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(text)))
    assert ["Result", "Example order 1"] in rows
    # 5 colors and no per-color rows: 22 cones by length, and at least one per color, so 22 to buy (Jan 1)
    assert any(r[1] == "Cones by length" and r[3] == "22" for r in rows if len(r) > 3)
    assert any(r[1] == "Cones to buy, at least one per color" and r[3] == "22" for r in rows if len(r) > 3)
    assert any(r[1] == "Needle thread cost on cones to buy" and r[3] == "220.00" for r in rows if len(r) > 3)
    book = load_workbook(io.BytesIO(solo.get(f"{base}/xlsx").content))
    assert book.sheetnames == ["Summary", "Rate", "Time to finish", "People and heads", "Logo and order", "Materials",
                               "Cost", "Math", "Inputs", "Result", "Heads compared", "Settings used", "Warnings"]
    pdf = solo.get(f"{base}/pdf")
    assert pdf.headers["content-type"] == "application/pdf"
    assert "Cones to buy" in pdf_text(pdf.content).splitlines()
    es = solo.get(f"{base}/csv?lang=es").content.decode("utf-8-sig")
    assert "Conos a comprar" in es
    # the head comparison stops at the machine's own 6 heads, and that last row matches the result's machine hours
    heads = rows[rows.index(["Heads compared"]) + 2: rows.index(["Heads compared"]) + 8]
    assert [r[0] for r in heads] == [str(n) for n in range(1, 7)]
    assert rows[rows.index(["Heads compared"]) + 8] == []
    hours = next(r for r in rows if len(r) > 3 and r[1] == "Machine hours")[3]
    assert heads[5][4] == hours
    assert [c.value for c in book["Heads compared"][1]][0] == "Heads"
    assert "Heads compared" in pdf_text(pdf.content).splitlines()
    # each thread item used carries its own waste and cone length into the settings used
    assert ["Thread item 1 (Color 1): Thread waste", "20", "%", "default", ""] in rows
    assert ["Thread item 1 (Color 1): Cone length", "5,000", "m", "default", ""] in rows
    shown = solo.get(f"/api/results/{view['id']}").json()["shown"]
    assert shown["head_columns"][0] == "Heads" and len(shown["heads"]) == 6


def test_settings_saved_before_the_per_item_thread_catalog_are_moved_onto_each_item(tmp_path):
    from sqlalchemy import select

    from app import db as store
    from app.defaults import seed_lists, seed_settings

    factory = store.make_sessionmaker(f"sqlite:///{tmp_path / 'old.sqlite'}")
    with factory() as s:
        settings = seed_settings()
        bobbin = settings.pop("bobbin_waste_percent")
        settings["thread_waste_percent"] = {**bobbin, "value": 25, "source": "entered"}
        settings["cone_length_m"] = {"group": "thread", "value": 4000, "unit": "m", "kind": "number", "min": 1,
                                     "source": "default", "estimated": False}
        lists = seed_lists()
        for item in lists["thread_items"]:
            del item["waste_percent"], item["cone_length_m"]
        s.add(store.SettingsVersion(version=2, settings=settings, lists=lists, saved_by="Admin 1", note="old"))
        s.commit()
    factory = store.make_sessionmaker(f"sqlite:///{tmp_path / 'old.sqlite'}")
    with factory() as s:
        latest = store.latest_settings(s)
        assert latest.version == 3 and latest.saved_by == "code:upgrade"
        assert "thread_waste_percent" not in latest.settings and "cone_length_m" not in latest.settings
        assert latest.settings["bobbin_waste_percent"]["value"] == 25
        assert latest.settings["bobbin_waste_percent"]["source"] == "entered"
        assert {(i["waste_percent"], i["cone_length_m"]) for i in latest.lists["thread_items"]} == {(25, 4000)}
        assert len(s.scalars(select(store.SettingsVersion)).all()) == 3
    store.make_sessionmaker(f"sqlite:///{tmp_path / 'old.sqlite'}")
    with factory() as s:
        assert store.latest_settings(s).version == 3


def test_a_saved_bobbin_change_interval_is_dropped_because_changes_follow_the_bobbin(tmp_path):
    from app import db as store
    from app.defaults import seed_lists, seed_settings

    factory = store.make_sessionmaker(f"sqlite:///{tmp_path / 'old.sqlite'}")
    with factory() as s:
        settings = seed_settings()
        settings["bobbin_change_every_st"] = {"group": "machine", "value": 30000, "unit": "stitches", "kind": "number",
                                              "min": 1, "source": "default", "estimated": False}
        s.add(store.SettingsVersion(version=2, settings=settings, lists=seed_lists(), saved_by="Admin 1", note="old"))
        s.commit()
    factory = store.make_sessionmaker(f"sqlite:///{tmp_path / 'old.sqlite'}")
    with factory() as s:
        latest = store.latest_settings(s)
        assert latest.version == 3 and latest.saved_by == "code:upgrade"
        assert "bobbin_change_every_st" not in latest.settings
        assert latest.settings["bobbin_change_s"]["value"] == 60


def test_settings_saved_before_the_operator_model_get_its_settings_in_one_new_version(tmp_path):
    from app import db as store
    from app.defaults import seed_lists, seed_settings

    factory = store.make_sessionmaker(f"sqlite:///{tmp_path / 'old.sqlite'}")
    with factory() as s:
        settings = seed_settings()
        for name in store.OPERATOR_SETTINGS:
            settings.pop(name)
        settings["hoop_change_s"] = {**settings["hoop_change_s"], "value": 20}
        s.add(store.SettingsVersion(version=2, settings=settings, lists=seed_lists(), saved_by="Admin 1", note="old"))
        s.commit()
    factory = store.make_sessionmaker(f"sqlite:///{tmp_path / 'old.sqlite'}")
    with factory() as s:
        latest = store.latest_settings(s)
        assert latest.version == 3 and latest.saved_by == "code:upgrade"
        assert {name: latest.settings[name]["value"] for name in store.OPERATOR_SETTINGS} == {
            "operator_model_on": True, "handling_min_per_piece": 2.5, "heads_per_operator": 4,
            "single_head_hooping": "machine"}
        # what the shop had set stays as it was
        assert latest.settings["hoop_change_s"]["value"] == 20
    factory = store.make_sessionmaker(f"sqlite:///{tmp_path / 'old.sqlite'}")
    with factory() as s:
        assert store.latest_settings(s).version == 3


def test_heads_per_operator_is_an_everyday_input_named_when_it_takes_its_default(solo):
    single = {"stitches": 2000, "colors": 3, "quantity": 1000, "machine_id": "machine-1"}
    view = solo.post("/api/calculate", json={"inputs": single}).json()
    assert "heads_per_operator" in view["output"]["defaults_used"]
    assert view["output"]["operator"]["heads_per_operator"] == 4
    six = solo.post("/api/calculate", json={"inputs": {**single, "heads_per_operator": "6"}}).json()["output"]
    assert "heads_per_operator" not in six["defaults_used"]
    assert six["operator"]["head_min_per_piece"] == pytest.approx(15)
    # the people the machine needs and the heads table's operators reach the page as the backend works them out
    shown = solo.get(f"/api/results/{view['id']}?lang=en&units=us").json()["shown"]
    assert shown["head_columns"][-1] == "Operators" and shown["heads"][-1][-1] == "0.25"
    assert ["Capacity planning", "People needed", "", "1", "", ""] in shown["rows"]
    # (1,000 x 10 min + 15 min setup) / 60 x 0.25 operators = 41.73 h
    assert ["Capacity planning", "Operator hours", "", "41.73", "", "h"] in shown["rows"]
    assert any(r[1] == "Hooping: on the machine, the head stands still while each piece is handled" for r in shown["rows"])
    bad = solo.post("/api/calculate", json={"inputs": {**single, "heads_per_operator": "0"}})
    assert bad.status_code == 422 and bad.json()["detail"]["field"] == "heads_per_operator"


def test_a_due_date_reaches_the_answer_the_tables_and_the_report(solo):
    from datetime import date, timedelta
    single = {"stitches": 2000, "colors": 3, "quantity": 1000, "machine_id": "machine-1"}
    due = (date.today() + timedelta(days=14)).isoformat()
    view = solo.post("/api/calculate", json={"inputs": {**single, "due_date": due}}).json()
    out = view["output"]
    # 14 days at 46 h a week: 92 machine hours, against 166.92 for the order (15 min setup): 74.92 h short; 2 heads,
    # 1 person
    assert out["due"]["due_date"] == due and out["due"]["from_date"] == date.today().isoformat()
    assert out["due"]["hours_available"] == pytest.approx(92) and out["due"]["fits"] is False
    assert out["due"]["heads_needed"] == 2 and out["due"]["people_needed"] == 1
    assert out["inputs_used"]["due_date"] == due
    rows = solo.get(f"/api/results/{view['id']}?lang=en&units=us").json()["shown"]["rows"]
    assert ["Capacity planning", f"Due date: {due}", "", "", "", ""] in rows
    assert ["Capacity planning", "Hours to spare (short when below 0)", "", "-74.92", "", "h"] in rows
    assert ["Capacity planning", "Heads to finish by the due date", "", "2", "", "heads"] in rows
    assert ["Capacity planning", "Pieces per shift, per head", "", "", "48.0", "pieces"] in rows
    assert ["Capacity planning", "Pieces per shift, per operator", "", "", "192.0", "pieces"] in rows
    assert ["Capacity planning", "Head waiting per piece", "3.93", "", "", "min"] in rows
    steps = {s["key"]: s for s in view["math"]}
    assert steps["due"]["result"] == "1 person" and steps["rate"]["result"] == "6 pieces per hour"
    # the last inputs keep the due date, so a returning person finds it
    assert solo.get("/api/last-inputs").json()["inputs"]["due_date"] == due
    for value, code in (("2020-01-01", "due_after_today"), ("someday", "not_a_date")):
        bad = solo.post("/api/preview", json={"inputs": {**single, "due_date": value}})
        assert bad.status_code == 422 and bad.json()["detail"] == {
            "error": code, "field": "due_date", "params": bad.json()["detail"]["params"]}


def test_a_result_saved_before_the_rate_existed_still_opens_and_exports(solo, app):
    from app import db as store
    view = solo.post("/api/calculate", json={"inputs": JOB}).json()
    with app.state.sessionmaker() as s:
        row = s.get(store.Result, view["id"])
        old = {k: v for k, v in row.output.items() if k not in ("rate", "due")}
        used = {part: {k: v for k, v in row.settings_used[part].items() if k != "shift_hours"}
                for part in ("values", "metas")}
        s.execute(store.Result.__table__.update().where(store.Result.id == view["id"]).values(
            output=old, settings_used={**row.settings_used, **used}))
        s.commit()
    again = solo.get(f"/api/results/{view['id']}?lang=en&units=us").json()
    # its rate per hour comes from its own stored numbers; it recorded no shift length, so nothing per shift is made up
    rate = again["output"]["rate"]
    assert rate["per_job_hour"] == pytest.approx(view["output"]["capacity"]["pieces_per_machine_hour"])
    assert rate["shift_hours"] is None and rate["per_job_shift"] is None and rate["shifts_for_order"] is None
    for kind in ("csv", "xlsx", "pdf"):
        assert solo.get(f"/api/results/{view['id']}/export/{kind}").status_code == 200, kind


def test_settings_saved_before_the_shift_length_get_it_in_one_new_version(tmp_path):
    from app import db as store
    from app.defaults import seed_lists, seed_settings

    factory = store.make_sessionmaker(f"sqlite:///{tmp_path / 'old.sqlite'}")
    with factory() as s:
        settings = seed_settings()
        settings.pop("shift_hours")
        settings["hoop_change_s"] = {**settings["hoop_change_s"], "value": 20}
        s.add(store.SettingsVersion(version=2, settings=settings, lists=seed_lists(), saved_by="Admin 1", note="old"))
        s.commit()
    factory = store.make_sessionmaker(f"sqlite:///{tmp_path / 'old.sqlite'}")
    with factory() as s:
        latest = store.latest_settings(s)
        assert latest.version == 3 and latest.saved_by == "code:upgrade"
        assert latest.settings["shift_hours"]["value"] == 8
        assert latest.settings["hoop_change_s"]["value"] == 20
    factory = store.make_sessionmaker(f"sqlite:///{tmp_path / 'old.sqlite'}")
    with factory() as s:
        assert store.latest_settings(s).version == 3


def test_the_metric_switch_shows_meters(solo):
    view = solo.post("/api/calculate", json={"inputs": JOB}).json()
    rows = list(csv.reader(io.StringIO(
        solo.get(f"/api/results/{view['id']}/export/csv?units=metric").content.decode("utf-8-sig"))))
    needle = next(r for r in rows if len(r) > 4 and r[1].endswith("length") and r[1].startswith("Needle"))
    assert needle[2:] == ["72.00", "108,000.0", "", "m"]
    rows = list(csv.reader(io.StringIO(
        solo.get(f"/api/results/{view['id']}/export/csv").content.decode("utf-8-sig"))))
    needle = next(r for r in rows if len(r) > 4 and r[1].endswith("length") and r[1].startswith("Needle"))
    assert needle[2:] == ["78.74", "118,110.2", "", "yd"]


def test_the_hand_off_file_carries_quantities_and_minutes_never_a_rate_or_cost(solo):
    view = solo.post("/api/calculate", json={"name": "Example order 1", "inputs": JOB}).json()
    for purpose in ("bom", "crp"):
        r = solo.get(f"/api/results/{view['id']}/export/json?purpose={purpose}")
        body = r.json()
        assert body["format_version"] == 1
        assert body["conventions_version"] == "1.3"
        assert body["calculator"] == "embroidery-calculator"
        assert body["purpose"] == purpose
        assert body["order"] == {"name": "Example order 1", "quantity": 1500, "unit": "pieces"}
        work = body["work_lines"][0]
        # 250 cycles x 17.833 min (Jan 1: 75% average running speed), and the 15 min setup on a line of its own
        assert work["minutes"] == pytest.approx(4458.33, abs=0.01)
        assert all(w["minutes"] == pytest.approx(w["count"] * w["minutes_per_unit"]) for w in body["work_lines"])
        setup = [w for w in body["work_lines"] if w["step"] == "Set up"]
        assert [(w["resource"], w["minutes"]) for w in setup] == [("Machine 2", 15), ("Operator", 22.5)]
        machine_total = sum(w["minutes"] for w in body["work_lines"] if w["resource"] == "Machine 2")
        assert machine_total == pytest.approx(view["output"]["machine"]["min_per_order"])
        assert {m["unit"] for m in body["material_lines"]} >= {"lb", "cones", "each"}
        assert not has_cost_words(r.text)
        assert "10.0" not in r.text.replace("10.00", "")  # the cone price placeholder appears nowhere


def test_the_example_hand_off_file_in_the_readme_folder_matches_what_the_app_writes(solo):
    example = json.loads((Path(__file__).resolve().parents[2] / "examples" / "handoff-example.json").read_text())
    view = solo.post("/api/calculate", json={"name": "Example order 1", "inputs": JOB}).json()
    body = solo.get(f"/api/results/{view['id']}/export/json?purpose=bom").json()
    for key in ("created_at",):
        body.pop(key)
        example.pop(key)
    assert body == example


# ------------------------------------------------------------------ team mode and roles

def test_team_mode_needs_a_sign_in(app):
    clients = team(app, roles=())
    stranger = local(app)
    assert stranger.get("/api/me").json() == {"mode": "team", "signed_in": False}
    for path in ("/api/settings", "/api/results", "/api/last-inputs"):
        assert stranger.get(path).status_code == 401
    assert stranger.post("/api/calculate", json={"inputs": JOB}).status_code == 401
    assert clients["admin"].get("/api/me").json()["role"] == "admin"


@pytest.mark.parametrize("role", ["reader", "creator"])
def test_creator_and_reader_never_see_a_rate_or_a_cost(app, role):
    clients = team(app)
    view = clients["admin"].post("/api/calculate", json={"inputs": JOB}).json()
    c = clients[role]
    s = c.get("/api/settings").json()
    assert s["read_only"] is True and s["shows_costs"] is False
    assert "cone_price" not in s["settings"]
    assert "needle_mm_per_stitch" in s["settings"]
    assert not has_cost_words(c.get("/api/settings").text)
    assert set(s["labels"]["es"]["settings"]) == set(s["settings"])
    seen = c.get(f"/api/results/{view['id']}")
    assert "cost" not in seen.json()["output"]
    assert not has_cost_words(seen.text)
    for fmt in ("csv", "json"):
        assert not has_cost_words(c.get(f"/api/results/{view['id']}/export/{fmt}").content.decode("utf-8-sig"))
    assert not has_cost_words(c.get(f"/api/results/{view['id']}/export/csv?lang=es").content.decode("utf-8-sig"))
    sheet_text = " ".join(str(cell.value) for ws in load_workbook(io.BytesIO(
        c.get(f"/api/results/{view['id']}/export/xlsx").content)).worksheets for row in ws.iter_rows() for cell in row)
    assert not has_cost_words(sheet_text)
    assert not has_cost_words(pdf_text(c.get(f"/api/results/{view['id']}/export/pdf").content))
    # The same checks find costs where the Admin sees them, so they are not passing by accident.
    admin = clients["admin"]
    assert has_cost_words(admin.get("/api/settings").text)
    assert has_cost_words(admin.get(f"/api/results/{view['id']}").text)
    assert has_cost_words(admin.get(f"/api/results/{view['id']}/export/csv?lang=es").content.decode("utf-8-sig"))
    assert has_cost_words(pdf_text(admin.get(f"/api/results/{view['id']}/export/pdf").content))


@pytest.mark.parametrize("role", ["reader", "creator"])
def test_creator_and_reader_cannot_change_a_setting(app, role):
    c = team(app)[role]
    assert c.put("/api/settings", json={"settings": {"needle_mm_per_stitch": 5}}).status_code == 403
    assert c.put("/api/settings", json={"settings": {"cone_price": 1}}).status_code == 403


def test_a_creator_runs_with_everyday_inputs_only(app):
    c = team(app)["creator"]
    assert c.post("/api/calculate", json={"inputs": JOB}).status_code == 200
    # how far the heads table goes only changes what is shown, so a Creator picks it like any input
    picked = c.post("/api/calculate", json={"inputs": {**JOB, "compare_heads": 3}}).json()
    assert len(picked["output"]["head_comparison"]) == 3
    assert c.post("/api/calculate", json={"inputs": JOB, "one_run": {"bobbin_waste_percent": 10}}).status_code == 403


def test_a_reader_views_results_but_cannot_run(app):
    clients = team(app)
    view = clients["admin"].post("/api/calculate", json={"inputs": JOB}).json()
    r = clients["reader"]
    assert r.post("/api/calculate", json={"inputs": JOB}).status_code == 403
    assert r.get(f"/api/results/{view['id']}").status_code == 200


@pytest.mark.parametrize("role", ["poweruser", "admin"])
def test_power_user_and_admin_see_and_change_costs(app, role):
    c = team(app)[role]
    s = c.get("/api/settings").json()
    assert s["read_only"] is False and s["settings"]["cone_price"]["value"] == 10.0
    assert c.put("/api/settings", json={"settings": {"cone_price": 12}}).status_code == 200
    view = c.post("/api/calculate", json={"inputs": JOB}).json()
    assert view["output"]["cost"]["thread_per_order_up"] == pytest.approx(264.0)


def test_only_admin_manages_accounts(app):
    clients = team(app)
    assert clients["poweruser"].get("/api/users").status_code == 403
    assert clients["poweruser"].post("/api/users", json={"username": "x", "password": PASSWORD, "role": "admin"}).status_code == 403
    names = [u["username"] for u in clients["admin"].get("/api/users").json()]
    assert names == ["Admin 1", "creator 1", "poweruser 1", "reader 1"]


def test_the_last_admin_cannot_be_removed(app):
    admin = team(app, roles=())["admin"]
    me = admin.get("/api/users").json()[0]
    r = admin.patch(f"/api/users/{me['id']}", json={"role": "creator"})
    assert r.json()["detail"]["error"] == "last_admin"


def test_a_role_change_ends_that_persons_sign_ins(app):
    clients = team(app)
    users = {u["username"]: u for u in clients["admin"].get("/api/users").json()}
    clients["admin"].patch(f"/api/users/{users['creator 1']['id']}", json={"role": "reader"})
    assert clients["creator"].get("/api/settings").status_code == 401


def test_a_wrong_password_is_refused_and_tries_are_limited(app):
    team(app, roles=())
    c = local(app)
    for _ in range(5):
        assert c.post("/api/session", json={"username": "Admin 1", "password": "wrong-password"}).status_code == 401
    assert c.post("/api/session", json={"username": "Admin 1", "password": PASSWORD}).status_code == 429


def test_passwords_shorter_than_ten_characters_are_refused(app):
    admin = team(app, roles=())["admin"]
    r = admin.post("/api/users", json={"username": "u", "password": "short", "role": "creator"})
    assert r.json()["detail"]["error"] == "password_short"


def test_switching_to_team_with_an_admin_already_there_signs_no_one_in(app):
    clients = team(app, roles=())
    clients["admin"].post("/api/mode", json={"mode": "solo"})
    c = local(app)
    c.post("/api/mode", json={"mode": "team", "username": "Admin 1", "password": "anything-at-all"})
    assert c.get("/api/me").json() == {"mode": "team", "signed_in": False}


def test_sign_out_ends_the_session(app):
    c = team(app, roles=())["admin"]
    assert c.delete("/api/session").status_code == 200
    assert c.get("/api/settings").status_code == 401


def test_a_change_from_another_site_is_refused(solo):
    r = solo.put("/api/settings", json={"settings": {"needle_mm_per_stitch": 5}},
                 headers={"Origin": "https://elsewhere.example"})
    assert r.status_code == 403
    assert solo.get("/api/settings").json()["version"] == 1


def test_the_page_shows_the_same_rows_the_exports_write(solo):
    view = solo.post("/api/calculate", json={"inputs": JOB}).json()
    for lang in ("en", "es"):
        for units in ("us", "metric"):
            shown = solo.get(f"/api/results/{view['id']}?lang={lang}&units={units}").json()["shown"]
            text = solo.get(f"/api/results/{view['id']}/export/csv?lang={lang}&units={units}").content.decode("utf-8-sig")
            rows = list(csv.reader(io.StringIO(text)))
            for row in shown["rows"] + shown["settings"]:
                assert row in rows
    es = solo.get(f"/api/results/{view['id']}?lang=es").json()["shown"]
    assert ["Planeación de capacidad", "Ciclo (Máquina 2, 6 cabezas)", "", "", "17.83", "min"] in es["rows"]
    assert any(r[5] == "conos" for r in es["rows"])


def test_a_reader_sees_the_result_rows_without_cost(app):
    clients = team(app)
    view = clients["admin"].post("/api/calculate", json={"inputs": JOB}).json()
    shown = clients["reader"].get(f"/api/results/{view['id']}").text
    assert not has_cost_words(shown)
    assert has_cost_words(clients["admin"].get(f"/api/results/{view['id']}").text)


# ---------------------------------------------------------------- security audit fixes

def test_a_host_name_the_app_does_not_know_is_refused(app):
    # A site that points its own name at this computer (DNS rebinding) gets nothing, not even the page.
    c = TestClient(app, base_url="http://evil.example:8712", client=("127.0.0.1", 50000))
    assert c.get("/api/settings").status_code == 400
    assert c.put("/api/settings", json={"settings": {}}, headers={"Origin": "http://evil.example:8712"}).status_code == 400


def test_a_host_name_added_for_a_team_is_accepted(app, monkeypatch, tmp_path):
    from app.main import create_app
    monkeypatch.setenv("EMBROIDERY_ALLOWED_HOSTS", "calc.example")
    dist = tmp_path / "d"
    dist.mkdir()
    (dist / "index.html").write_text("<!doctype html>")
    named = create_app(dist, db_url=f"sqlite:///{tmp_path / 'named.sqlite'}")
    c = TestClient(named, base_url="http://calc.example", client=("127.0.0.1", 50000))
    # The name is known, but solo mode still answers only the computer it runs on.
    assert c.get("/api/settings").json()["detail"]["error"] == "solo_this_computer"


def test_solo_mode_answers_only_this_computer(app):
    other = TestClient(app, base_url="http://127.0.0.1:8712", client=("192.0.2.10", 50000))
    r = other.post("/api/mode", json={"mode": "team", "username": "Intruder", "password": PASSWORD})
    assert r.status_code == 403
    assert r.json()["detail"]["error"] == "solo_this_computer"
    assert local(app).get("/api/me").json()["mode"] == "solo"


def test_team_mode_still_serves_other_computers(app):
    team(app, roles=())
    other = TestClient(app, base_url="http://127.0.0.1:8712", client=("192.0.2.10", 50000))
    assert other.post("/api/session", json={"username": "Admin 1", "password": PASSWORD}).status_code == 200


def test_a_name_that_looks_like_a_formula_is_written_as_text(solo):
    view = solo.post("/api/calculate", json={"name": '=HYPERLINK("http://x.example","open")', "inputs": JOB}).json()
    text = solo.get(f"/api/results/{view['id']}/export/csv").content.decode("utf-8-sig")
    first = next(csv.reader(io.StringIO(text)))
    assert first[1] == "'=HYPERLINK(\"http://x.example\",\"open\")"
    data = solo.get(f"/api/results/{view['id']}/export/xlsx").content
    cell = load_workbook(io.BytesIO(data))["Result"]["B1"]
    assert cell.value is None or not str(cell.value).startswith("=")
    for ws in load_workbook(io.BytesIO(data)).worksheets:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and "HYPERLINK" in c.value:
                    assert c.data_type == "s" and not c.value.startswith("=")


def test_an_input_too_large_to_calculate_is_refused(solo):
    r = solo.post("/api/calculate", json={"inputs": {**JOB, "stitches": 10**20}})
    assert r.status_code == 422
    assert r.json()["detail"]["error"] == "at_most"
    assert solo.get("/api/results").json() == []


def test_a_setting_too_large_to_calculate_is_refused(solo):
    r = solo.put("/api/settings", json={"settings": {"stabilizer_sheet_length_in": 1e200}})
    assert r.status_code == 422
    assert r.json()["detail"]["error"] == "at_most"


def test_a_list_number_too_large_to_calculate_is_refused(solo):
    lists = solo.get("/api/settings").json()["lists"]
    lists["thread_items"][0]["cone_length_m"] = 1e200
    r = solo.put("/api/settings", json={"lists": lists})
    assert r.status_code == 422
    assert r.json()["detail"] == {**r.json()["detail"], "error": "at_most", "field": "thread_items.1.cone_length_m"}


def test_a_mistyped_machine_speed_is_refused_with_the_field_and_the_ceiling(solo):
    lists = solo.get("/api/settings").json()["lists"]
    lists["machines"][2]["speed_spm"] = 650450
    r = solo.put("/api/settings", json={"lists": lists})
    assert r.status_code == 422
    assert r.json()["detail"] == {"error": "at_most", "field": "machines.3.speed_spm", "params": {"maximum": 2000}}
    lists["machines"][2]["speed_spm"] = 650
    assert solo.put("/api/settings", json={"lists": lists}).status_code == 200


def test_a_colour_row_that_is_not_a_row_is_refused(solo):
    r = solo.post("/api/calculate", json={"inputs": {**JOB, "stitches_per_color": [5]}})
    assert r.status_code == 422
    assert r.json()["detail"]["field"] == "stitches_per_color"


def test_topping_must_be_yes_or_no(solo):
    r = solo.post("/api/calculate", json={"inputs": {**JOB, "topping": {"big": "x" * 1000}}})
    assert r.status_code == 422
    assert r.json()["detail"]["field"] == "topping"


def test_a_body_over_the_size_limit_is_refused(solo):
    r = solo.post("/api/calculate", content=b"{" + b" " * 1_000_001 + b"}",
                  headers={"Content-Type": "application/json"})
    assert r.status_code == 413


def test_only_the_cost_roles_read_version_notes(app):
    clients = team(app)
    clients["poweruser"].put("/api/settings", json={"settings": {"needle_mm_per_stitch": 5}, "note": "a private note"})
    assert clients["poweruser"].get("/api/settings/versions").json()[0]["note"] == "a private note"
    for role in ("reader", "creator"):
        assert clients[role].get("/api/settings/versions").json()[0]["note"] == ""


def test_a_person_named_like_the_app_with_a_note_typed_as_a_code_is_a_person_and_their_note_stays_private(app):
    # A person can be named "code:upgrade" or "upgrade" and type a note that looks like one of the app's codes; only a
    # version the app itself saved reads as the app's, so the note stays private to the roles that see costs.
    clients = team(app, roles=("reader",))
    admin = clients["admin"]
    for name in ("code:upgrade", "upgrade"):
        assert admin.post("/api/users", json={"username": name, "password": PASSWORD, "role": "poweruser"}).status_code == 200
        c = local(app)
        assert c.post("/api/session", json={"username": name, "password": PASSWORD}).status_code == 200
        assert c.put("/api/settings", json={"settings": {"needle_mm_per_stitch": 5 if name == "upgrade" else 4.5},
                                            "note": "code:upgrade_shift_hours"}).status_code == 200
        latest = c.get("/api/settings/versions").json()[0]
        assert (latest["saved_by"], latest["saved_by_code"]) == (name, None)
        assert (latest["note"], latest["note_code"]) == ("code:upgrade_shift_hours", None)
        reader = clients["reader"].get("/api/settings/versions").json()[0]
        assert (reader["saved_by"], reader["note"], reader["note_code"]) == (name, "", None)
    # The app's own seed version still reads as the app's, for every role
    first = clients["reader"].get("/api/settings/versions").json()[-1]
    assert (first["saved_by_code"], first["note_code"]) == ("seed", "seed")


def test_tries_from_one_address_are_limited_across_names(app):
    team(app, roles=())
    c = local(app)
    codes = [c.post("/api/session", json={"username": f"name {i}", "password": "wrong-password"}).status_code
             for i in range(31)]
    assert codes[:30] == [401] * 30
    assert codes[30] == 429


def test_a_right_password_gives_its_try_back(app):
    team(app, roles=())
    c = local(app)
    for _ in range(4):
        c.post("/api/session", json={"username": "Admin 1", "password": "wrong-password"})
    assert c.post("/api/session", json={"username": "Admin 1", "password": PASSWORD}).status_code == 200
    for _ in range(4):
        assert c.post("/api/session", json={"username": "Admin 1", "password": "wrong-password"}).status_code == 401


def test_the_secure_cookie_setting_marks_the_cookie_and_sends_hsts(monkeypatch, tmp_path):
    from app.main import create_app
    monkeypatch.setenv("EMBROIDERY_COOKIE_SECURE", "1")
    dist = tmp_path / "d"
    dist.mkdir()
    (dist / "index.html").write_text("<!doctype html>")
    secure = create_app(dist, db_url=f"sqlite:///{tmp_path / 's.sqlite'}")
    c = local(secure)
    r = c.post("/api/mode", json={"mode": "team", "username": "Admin 1", "password": PASSWORD})
    assert "secure" in r.headers["set-cookie"].lower()
    assert r.headers["strict-transport-security"].startswith("max-age=")


def test_expired_sign_ins_are_cleared_on_the_next_sign_in(app):
    from datetime import timedelta
    from app.db import SessionToken, now
    team(app, roles=())
    with app.state.sessionmaker() as db:
        for row in db.scalars(select(SessionToken)):
            row.expires_at = now() - timedelta(hours=1)
        db.commit()
    local(app).post("/api/session", json={"username": "Admin 1", "password": PASSWORD})
    with app.state.sessionmaker() as db:
        assert len(db.scalars(select(SessionToken)).all()) == 1


def test_settings_carry_no_default_line_for_the_screen(solo):
    # Dec 23, the owner: a setting shows its value, source and estimate flag; no "Default N" line under it
    for meta in solo.get("/api/settings").json()["settings"].values():
        assert "default" not in meta
