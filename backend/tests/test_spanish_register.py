"""The Spanish words the backend writes into exports speak to the reader as usted, as the page does (Mac check, Dec 21)."""

import re

from app import labels

INFORMAL = re.compile(r"\b(eres|tienes|puedes|quieres|necesitas|tu|tus|haz|resuelve primero|cambia un dato)\b", re.IGNORECASE)


def spanish(value, under_es=False):
    """Every string kept under an "es" key, at any depth of the label tables."""
    if isinstance(value, dict):
        for key, inner in value.items():
            yield from spanish(inner, under_es or key == "es")
    elif isinstance(value, (list, tuple)):
        for inner in value:
            yield from spanish(inner, under_es)
    elif isinstance(value, str) and under_es:
        yield value


def all_spanish():
    return [text for name in dir(labels) if name.isupper() for text in spanish(getattr(labels, name))]


def test_the_export_labels_hold_spanish_text():
    texts = all_spanish()
    assert len(texts) > 100
    assert any("Cambie un dato en la columna D" in text for text in texts)
    assert any("Resuelva primero los paréntesis" in text for text in texts)


def test_the_export_labels_speak_to_the_reader_as_usted():
    assert [text for text in all_spanish() if INFORMAL.search(text)] == []
