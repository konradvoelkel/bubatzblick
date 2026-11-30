"""Stubs der geplanten Seiten (seiten/seiten.toml): noindex, nicht in der Sitemap, unverlinkt.

Solange eine Seite ein Geruest ist, darf sie nirgends stehen: keine Verlinkung aus anderen
Seiten oder dem Viewer, kein Eintrag in der Sitemap. Wer eine Seite aktiviert, setzt
`aktiv = true` in seiten.toml (dann prueft dieser Test sie nicht mehr).
"""

from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "deploy" / "bin"))
import tomllib  # noqa: E402

import build_regeln  # noqa: E402
import build_seiten  # noqa: E402


def _entwuerfe() -> list[str]:
    """Pfade aller Seiten aus seiten.toml, die noch nicht freigegeben sind (online = false)."""
    daten = tomllib.loads(build_seiten.QUELLE.read_text(encoding="utf-8"))["seite"]
    return [s["pfad"] for s in daten if not s.get("online")]


def _stubs() -> list[tuple[str, pathlib.Path]]:
    pfade = [p for p, _ in build_seiten.seiten()]
    pfade += [p for p in _entwuerfe() if p not in pfade]
    entwuerfe = set(_entwuerfe())
    pfade += [p for p in build_regeln.alle() if p not in pfade and p in entwuerfe]
    return [(pfad, build_seiten.ziel(pfad)[0]) for pfad in pfade]


def test_stubs_sind_aktuell_und_noindex() -> None:
    for pfad, text in build_seiten.seiten():
        datei, _ = build_seiten.ziel(pfad)
        assert datei.read_text(encoding="utf-8") == text, f"{pfad}: make seiten ausfuehren"
        assert re.search(r'<meta name="robots" content="noindex[",]', text), pfad
        assert pfad.endswith("/"), pfad
        if pfad in {"datenschutz/", "impressum/"}:
            assert "nofollow, noai, noimageai" in text, pfad
        assert "In Vorbereitung" in text, pfad


def test_dreizehn_landesseiten_ohne_stadtstaaten() -> None:
    pfade = {p for p in build_regeln.alle() if p.startswith("land/") and p != "land/"}
    assert len(pfade) == 13
    assert not pfade & {"land/berlin/", "land/hamburg/", "land/bremen/"}


def test_stubs_stehen_nicht_in_der_sitemap() -> None:
    sitemap = (ROOT / "viewer" / "sitemap.xml").read_text(encoding="utf-8")
    for pfad, _ in _stubs():
        assert f"/{pfad}</loc>" not in sitemap, pfad


def test_stubs_sind_von_keiner_seite_verlinkt() -> None:
    eigene = {datei for _, datei in _stubs()}
    muster = {
        pfad: re.compile(
            r"""(?:(?:href|src)\s*=\s*|fetch\()["'`](?:(?:\.\./)+|\./|/|__SITE_URL__/)?"""
            + re.escape(pfad.rstrip("/"))
            + r"""(?:/|\.html|["'`#?])"""
        )
        for pfad, _ in _stubs()
    }
    for datei in [*ROOT.joinpath("viewer").rglob("*.html"), ROOT / "viewer" / "app.js"]:
        if datei in eigene:
            continue
        text = datei.read_text(encoding="utf-8")
        for pfad, rx in muster.items():
            # /stadt/<slug> kommt in Landesseiten vor, nicht umgekehrt; hier zaehlen nur Treffer
            # auf die Pfade der Stubs selbst
            assert not rx.search(text), f"{datei.relative_to(ROOT)} verlinkt {pfad}"


def test_regelseiten_sind_aktuell_und_entwurf() -> None:
    seiten = build_regeln.alle()
    erwartet = {
        "zusatzverbote/",
        "hochschulen/",
        "stadion/",
        "erklaerung/",
        "hilfe/",
        "land/",
        "kategorie/",
        "kategorie/spielplatz/",
        "kategorie/schule/",
        "fussgaengerzonen/",
    }
    erwartet |= {f"land/{slug}/" for slug in build_seiten.LAENDER.values()}
    assert set(seiten) == erwartet
    for pfad, text in seiten.items():
        datei, _ = build_seiten.ziel(pfad)
        assert datei.read_text(encoding="utf-8") == text, f"{pfad}: make seiten ausfuehren"
        if pfad in _entwuerfe():
            assert 'content="noindex"' in text and "canonical" not in text, pfad
        if pfad not in {"erklaerung/", "hilfe/"} and not pfad.startswith(
            ("kategorie/", "fussgaengerzonen/")
        ):
            assert "keinen Anspruch auf Vollständigkeit oder Aktualität" in text, pfad
