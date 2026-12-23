"""The seed file: the defaults a first run loads into the settings store."""

import copy
import json
from functools import lru_cache
from pathlib import Path

SEED_FILE = Path(__file__).resolve().parent / "seed" / "settings.json"


@lru_cache(maxsize=1)
def _seed() -> dict:
    return json.loads(SEED_FILE.read_text(encoding="utf-8"))


def seed_settings() -> dict:
    """name -> setting description (value, unit, source tag and limits)."""
    return copy.deepcopy(_seed()["settings"])


def seed_lists() -> dict:
    return copy.deepcopy(_seed()["lists"])


def default_values() -> dict:
    """Each setting's seed value by name: the tests build a run from it (the app reads stored settings instead)."""
    return {name: s["value"] for name, s in _seed()["settings"].items()}


def cost_settings() -> set[str]:
    return {name for name, s in _seed()["settings"].items() if s.get("cost")}
