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
