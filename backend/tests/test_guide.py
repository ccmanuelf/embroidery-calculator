"""The guide's worked examples are run through the calculator: every number in the guide is a checked number.

frontend/src/guide/{en,es}.md hold ```example blocks of "Label: value" inputs and "=> Item, Column: value unit"
expectations. Labels are the page's own words (frontend/src/locales), items and columns the result table's.
"""
import json
from datetime import date, timedelta
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
GUIDE = ROOT / "frontend" / "src" / "guide"
LOCALES = ROOT / "frontend" / "src" / "locales"

INPUT_LABELS = {
    "stitches": "stitches", "colors": "colors", "trims": "trims", "logos": "logos",
    "piecesPerHoop": "pieces_per_hoop", "quantity": "quantity", "layers": "layers",
    "hoop": "hoop_id", "machine": "machine_id", "bobbin": "bobbin_id", "threadItem": "thread_item_id",
    "dueDate": "due_date", "headsPerOperator": "heads_per_operator",
}
# A due date in a worked example is written as days from today ("in 14 days"), since a fixed date would pass.
DAYS_FROM_TODAY = re.compile(r"^(?:in|en) (\d+) (?:days|días)$")
LIST_FOR = {"hoop_id": "hoops", "machine_id": "machines", "bobbin_id": "bobbins", "thread_item_id": "thread_items"}


def examples(lang: str) -> list[dict]:
    text = (GUIDE / f"{lang}.md").read_text(encoding="utf-8")
    found = []
    for block in re.findall(r"```example\n(.*?)```", text, flags=re.S):
        inputs, expects = [], []
        for line in block.strip().splitlines():
            expect = line.startswith("=> ")
            body = line[3:] if expect else line
            label, _, value = body.rpartition(": ")
            (expects if expect else inputs).append((label, value))
        found.append({"inputs": inputs, "expects": expects})
    return found


@pytest.mark.parametrize("lang", ["en", "es"])
def test_the_guide_has_worked_examples(lang):
    assert len(examples(lang)) == 3
    assert len(examples("en")) == len(examples("es"))


@pytest.mark.parametrize("lang", ["en", "es"])
def test_every_worked_example_matches_the_calculator(app, lang):
    from fastapi.testclient import TestClient
    client = TestClient(app, base_url="http://127.0.0.1:8712", client=("127.0.0.1", 50000),
                        headers={"Origin": "http://127.0.0.1:8712"})
    job_words = json.loads((LOCALES / f"{lang}.json").read_text(encoding="utf-8"))["job"]
    by_label = {job_words[key]: field for key, field in INPUT_LABELS.items()}
    settings = client.get("/api/settings").json()
    lists = settings["lists"]
    # A shipped name reads in the page's language (the Spanish page names Machine 2 "Máquina 2")
    shipped = settings["labels"][lang]["lists"]
    for example in examples(lang):
        inputs = {}
        for label, value in example["inputs"]:
            assert label in by_label, f"{lang}: '{label}' is not a label on the Calculate tab"
            field = by_label[label]
            if field in LIST_FOR:
                rows = [r for r in lists[LIST_FOR[field]] if shipped.get(r["name"], r["name"]) == value]
                assert rows, f"{lang}: no {LIST_FOR[field]} row named '{value}'"
                inputs[field] = rows[0]["id"]
            elif field == "due_date":
                days = DAYS_FROM_TODAY.match(value)
                assert days, f"{lang}: a due date is written as 'in N days' ('en N días'), not '{value}'"
                inputs[field] = (date.today() + timedelta(days=int(days.group(1)))).isoformat()
            else:
                inputs[field] = value
        run = client.post("/api/calculate", json={"inputs": inputs})
        assert run.status_code == 200, run.text
        shown = client.get(f"/api/results/{run.json()['id']}?lang={lang}&units=us").json()["shown"]
        columns = shown["columns"]
        for label, value in example["expects"]:
            item, _, column = label.rpartition(", ")
            assert column in columns, f"{lang}: '{column}' is not a column of the result table"
            rows = [r for r in shown["rows"] if r[1] == item]
            assert len(rows) == 1, f"{lang}: '{item}' is not one row of the result table"
            row = rows[0]
            assert f"{row[columns.index(column)]} {row[-1]}" == value, f"{lang}: {label}"


# The quick answer's worked example (SPEC S12): a ```simple-example block, its inputs in the quick answer's own words
# (the job screen's labels, the sample's machine, which the screen has no field for, and the due-date button it presses),
# its expectations in the words the answer shows them with. Run through the API with the inputs the screen sends;
# tests/unit/simple.test.ts shows the screen sends exactly those, and the e2e quick answer test reads the same lines off
# the screen.
SIMPLE_INPUTS = {"stitches": "stitches", "colors": "colors", "quantity": "quantity"}


def simple_examples(lang: str) -> list[dict]:
    text = (GUIDE / f"{lang}.md").read_text(encoding="utf-8")
    found = []
    for block in re.findall(r"```simple-example\n(.*?)```", text, flags=re.S):
        inputs, expects = [], []
        for line in block.strip().splitlines():
            expect = line.startswith("=> ")
            body = line[3:] if expect else line
            label, _, value = body.rpartition(": ")
            (expects if expect else inputs).append((label, value))
        found.append({"inputs": inputs, "expects": expects})
    return found


def plural(message: str, n: float) -> str:
    """vue-i18n's choice between "one | many": 1 takes the first, any other count the second."""
    one, _, many = (part.strip() for part in message.partition("|"))
    return one if n == 1 else many


def page_number(value: float, decimals: int) -> str:
    """As the page writes a number (numberFormat): rounded as every shown number rounds, a comma between thousands."""
    from app.mathview import rounded
    return f"{rounded(value, decimals):,.{decimals}f}"


@pytest.mark.parametrize("lang", ["en", "es"])
def test_the_quick_answer_example_matches_the_calculator(app, lang):
    from fastapi.testclient import TestClient
    client = TestClient(app, base_url="http://127.0.0.1:8712", client=("127.0.0.1", 50000),
                        headers={"Origin": "http://127.0.0.1:8712"})
    words = json.loads((LOCALES / f"{lang}.json").read_text(encoding="utf-8"))
    job, simple, answer = words["job"], words["simple"], words["answer"]
    by_label = {job[key]: field for key, field in SIMPLE_INPUTS.items()} | {simple["sampleMachine"]: "machine_id"}
    due_by_label = {text: int(days) for days, text in simple["dueIn"].items()}
    settings = client.get("/api/settings").json()
    shipped = settings["labels"][lang]["lists"]
    examples_found = simple_examples(lang)
    assert len(examples_found) == 1
    for example in examples_found:
        inputs = {}
        for label, value in example["inputs"]:
            if label == simple["dueStep"]:
                assert value in due_by_label, f"{lang}: '{value}' is not a due-date button"
                inputs["due_date"] = (date.today() + timedelta(days=due_by_label[value])).isoformat()
                continue
            assert label in by_label, f"{lang}: '{label}' is not a label of the quick answer"
            field = by_label[label]
            if field == "machine_id":
                rows = [r for r in settings["lists"]["machines"] if shipped.get(r["name"], r["name"]) == value]
                assert rows, f"{lang}: no machine named '{value}'"
                inputs[field] = rows[0]["id"]
            else:
                inputs[field] = value
        run = client.post(f"/api/preview?lang={lang}&units=us", json={"name": "", "inputs": inputs, "one_run": {}})
        assert run.status_code == 200, run.text
        out = run.json()["output"]
        due, rate, heads = out["due"], out["rate"], out["due"]["heads_needed"]
        people = simple["people"].format(people=due["people_needed"],
                                         peopleWord=plural(answer["personWord"], due["people_needed"]))
        shown = {
            simple["label"]: f'{page_number(heads, 0)} {plural(simple["unit"], heads)} {people}',
            simple["tileHead"]: page_number(rate["per_head_shift"], 1),
            simple["tileJob"]: page_number(rate["per_job_shift"], 1),
            simple["takes"]: simple["takesValue"].format(hours=page_number(out["machine"]["hours_per_order"], 2)),
            simple["available"]: simple["availableValue"].format(hours=page_number(due["hours_available"], 2)),
        }
        assert [label for label, _ in example["expects"]] == list(shown), f"{lang}: the example's answer lines"
        for label, value in example["expects"]:
            assert shown[label] == value, f"{lang}: {label}"
