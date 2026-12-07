from __future__ import annotations

import pytest

from bubatzpflege.quellen import sammle, urls_in


@pytest.mark.parametrize(
    ("text", "urls"),
    [
        ("([LGL](https://lgl.example/a.htm)).", ["https://lgl.example/a.htm"]),
        ("siehe https://example.org/x, dann", ["https://example.org/x"]),
        ('quelle = "https://example.org/a.pdf?__blob=1"', ["https://example.org/a.pdf?__blob=1"]),
        ("[W](https://de.wikipedia.org/wiki/B_(Hash))", ["https://de.wikipedia.org/wiki/B_(Hash)"]),
        ('<a href="https://example.org/">x</a>', ["https://example.org/"]),
        ("eine [PMTiles](https://example.org/PMTiles)-Datei", ["https://example.org/PMTiles"]),
        ("ohne Adresse", []),
        ("", []),
    ],
)
def test_adressen_ohne_satzzeichen(text: str, urls: list[str]) -> None:
    assert urls_in(text) == urls


def test_eine_quelle_nennt_alle_fundstellen() -> None:
    quellen = sammle(
        {"b.md": "https://example.org/x https://example.org/x", "a.md": "https://example.org/x"}
    )
    assert [(q.url, q.fundstellen) for q in quellen] == [
        ("https://example.org/x", ("a.md", "b.md"))
    ]


def test_eigene_seiten_sind_keine_quellen() -> None:
    assert sammle({"a.md": "https://bubatzblick.de/stadt/x https://tiles.bubatzblick.de/y"}) == []


def test_fremde_domain_mit_aehnlichem_namen_bleibt() -> None:
    assert len(sammle({"a.md": "https://nichtbubatzblick.de/"})) == 1
