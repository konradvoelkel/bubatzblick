from __future__ import annotations

import json

import pytest

from bubatzpflege.brave import treffer_aus
from bubatzpflege.suche import SuchFehler


def test_treffer_aus_der_antwort() -> None:
    antwort = {
        "web": {
            "results": [
                {"url": "https://e.example/a", "title": "A <strong>x</strong>", "age": "1"},
                {"url": "ftp://e.example/b", "title": "B", "description": "d"},
            ]
        }
    }
    (treffer,) = treffer_aus(json.dumps(antwort).encode())
    assert (treffer.url, treffer.titel, treffer.auszug) == ("https://e.example/a", "A x", "")


def test_ohne_webtreffer_ist_die_liste_leer() -> None:
    assert treffer_aus(b'{"type": "search"}') == []


def test_unlesbare_antwort_nennt_keinen_inhalt() -> None:
    with pytest.raises(SuchFehler) as fehler:
        treffer_aus(b"<html>geheimer Inhalt</html>")
    assert "geheim" not in str(fehler.value)
