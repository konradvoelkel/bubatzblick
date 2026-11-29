"""Die Ueber-Seite und ihre drei Abspaltungen (Technik, Datenschutz, Impressum).

Impressum und Datenschutz tragen `noindex, nofollow, noai, noimageai` und kein canonical; Technik
ist indexierbar. Anker, die auf eine andere Seite gewandert sind, leitet about.js weiter; dieser
Test haelt fest, dass jedes Ziel der Weiterleitung existiert und keiner der alten Anker auf der
Ueber-Seite zurueckkehrt.
"""

from __future__ import annotations

import importlib.util
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
VIEWER = ROOT / "viewer"


def _build_about():
    spec = importlib.util.spec_from_file_location(
        "build_about", ROOT / "deploy" / "bin" / "build_about.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _ids(datei: pathlib.Path) -> set[str]:
    return set(re.findall(r'\bid="([^"]+)"', datei.read_text(encoding="utf-8")))


def test_pflichtseiten_sind_noindex_und_ohne_canonical() -> None:
    for pfad in ("datenschutz", "impressum"):
        text = (VIEWER / pfad / "index.html").read_text(encoding="utf-8")
        assert '<meta name="robots" content="noindex, nofollow, noai, noimageai">' in text, pfad
        assert "canonical" not in text, pfad


def test_technik_ist_indexierbar() -> None:
    text = (VIEWER / "technik" / "index.html").read_text(encoding="utf-8")
    assert 'name="robots"' not in text
    assert '<link rel="canonical" href="__SITE_URL__/technik/">' in text


def test_ziele_der_weiterleitung_existieren_und_alte_anker_sind_weg() -> None:
    ba = _build_about()
    about = _ids(VIEWER / "about.html")
    for alt, ziel in ba.UMGEZOGEN.items():
        assert alt not in about, f"{alt} steht noch auf der Ueber-Seite"
        pfad, _, anker = ziel.partition("#")
        datei = VIEWER / pfad / "index.html"
        assert datei.is_file(), ziel
        if anker:
            assert anker in _ids(datei), ziel
    js = (VIEWER / "about.js").read_text(encoding="utf-8")
    for alt in ba.UMGEZOGEN:
        assert f'"{alt}"' in js, alt


def test_kein_link_auf_umgezogene_anker_der_ueberseite() -> None:
    ba = _build_about()
    muster = re.compile(r"about\.html#(" + "|".join(map(re.escape, ba.UMGEZOGEN)) + r")\b")
    for datei in [*VIEWER.rglob("*.html"), *(ROOT / "seiten").glob("*.html")]:
        text = datei.read_text(encoding="utf-8")
        assert not muster.search(text), f"{datei.relative_to(ROOT)} nutzt einen alten Anker"


def test_jede_abgespaltene_seite_verlinkt_die_anderen() -> None:
    for pfad in ("technik", "datenschutz", "impressum"):
        text = (VIEWER / pfad / "index.html").read_text(encoding="utf-8")
        for ziel in ("../about.html", "../technik/", "../datenschutz/", "../impressum/"):
            assert f'href="{ziel}"' in text, (pfad, ziel)
