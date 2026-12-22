"""The pre-push scan finds a listed word or figure wherever it stands in a line.

Every entry here is a word or figure already public in this repository (the backend port, a hoop). The real list is
private and never enters this repository.
"""

import importlib.util
import os
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "prepush_scan.py"


def load_scan():
    sys.dont_write_bytecode = True  # no scripts/__pycache__ left beside the script
    spec = importlib.util.spec_from_file_location("prepush_scan", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


scan = load_scan()


def word_list(tmp_path: Path, *entries: str) -> Path:
    path = tmp_path / "words.txt"
    path.write_text("\n".join(entries) + "\n")
    return path


def hits(tmp_path: Path, entry: str, line: str) -> bool:
    return any(pattern.search(line) for _, pattern in scan.patterns(word_list(tmp_path, entry)))


@pytest.mark.parametrize(
    "line",
    [
        "8712",
        "total 8712",
        "total 8712.",
        "x,8712",
        "x, 8712",
        "8712,x",
        "a.8712",
        "(8712)",
        "[8712]",
        "x;8712",
        "3,8712",
        "3,8712,5",
        "1,8712",
        "x:8712",
        "x/8712",
        "x-8712",
        '"8712"',
        "width=8712",
    ],
)
def test_a_listed_figure_is_found_after_punctuation_and_at_line_start_and_end(tmp_path: Path, line: str) -> None:
    assert hits(tmp_path, "8712", line)


@pytest.mark.parametrize(
    "line",
    [
        "x,hoop",
        "x, hoop",
        "hoop,",
        "(Hoop)",
        "hoop",
    ],
)
def test_a_listed_word_is_found_after_punctuation_and_at_line_start_and_end(tmp_path: Path, line: str) -> None:
    assert hits(tmp_path, "hoop", line)


@pytest.mark.parametrize(
    "line",
    [
        "18712",
        "87129",
        "7.8712",
    ],
)
def test_a_listed_figure_is_not_found_inside_a_longer_number(tmp_path: Path, line: str) -> None:
    assert not hits(tmp_path, "8712", line)


def test_a_comma_ends_a_field_so_a_three_digit_figure_matches_after_a_thousands_comma(tmp_path: Path) -> None:
    # The cost of reading a comma as a field boundary: a possible false alarm, never a figure the old pattern caught.
    assert hits(tmp_path, "712", "21,712")
    assert not hits(tmp_path, "712", "21712")


def test_a_decimal_entry_is_not_found_inside_a_longer_decimal(tmp_path: Path) -> None:
    assert not hits(tmp_path, "12.5", "112.55")
    assert hits(tmp_path, "12.5", "rate,12.5 per piece")


def test_the_whole_scan_stops_a_pull_request_text_with_a_figure_in_a_csv_row(tmp_path: Path) -> None:
    # Built at run time, so the figure is in no file this repository tracks.
    figure = "9" + str(uuid.uuid4().int)[:11]
    words = word_list(tmp_path, figure)
    text = tmp_path / "pr.md"
    run = [sys.executable, str(SCRIPT), "--base", "HEAD", "--pr-text", str(text)]
    env = {**os.environ, "EMBROIDERY_PRIVATE_WORDS": str(words)}

    text.write_text("Nothing private here.\n")
    clean = subprocess.run(run, env=env, capture_output=True, text=True)
    assert clean.returncode == 0, clean.stdout

    text.write_text(f"order,3,{figure},pieces\n")
    caught = subprocess.run(run, env=env, capture_output=True, text=True)
    assert caught.returncode == 1, caught.stdout
    assert "pull-request text:1: matches list line 1" in caught.stdout
    assert figure not in caught.stdout
