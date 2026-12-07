"""Das Tor: was an einem Vorschlag durchgeht und was nicht."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pytest

from bubatzpflege.modelle import (
    Art,
    Befund,
    Bericht,
    Ersetzung,
    Kandidat,
    Meldung,
    Offene,
    PruefErgebnis,
)
from bubatzpflege.tor import (
    MAX_ZEILEN,
    beanstandungen,
    erledigt,
    inhaltsdatei,
    muss_melden,
    sonderzonen_json,
    text_fuer_github,
)

HEUTE = dt.date(2026, 11, 5)
AMTLICH = frozenset({"stadt.de"})
REGELN = 'stand = 2026-10-01\ntext = "50 Euro"\nquelle = "https://stadt.de/a"\n'
ZONEN = '[[zone]]\nid = "a"\nbbox = [1, 2, 3, 4]\ngueltig_bis = 2027-01-14\n'
SEITE = "Das Bussgeld ist 50 Euro, siehe [Stadt](https://stadt.de/a).\n"
REPO = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(
    "pfad",
    [
        "staedte/bonn.md",
        "staedte/staedte.toml",
        "regeln/regeln.toml",
        "config/sonderzonen.toml",
        "config/fussgaengerzonen.toml",
        "seiten/hilfe.toml",
        "seiten/technik.md",
    ],
)
def test_inhaltsdateien_sind_erlaubt(pfad: str) -> None:
    assert inhaltsdatei(pfad)


@pytest.mark.parametrize(
    "pfad",
    [
        "viewer/app.js",
        "deploy/bin/build_about.py",
        ".github/workflows/tests.yml",
        "config/tags.json",
        "staedte/unter/x.md",
        "staedte/../Makefile",
        "pflege/src/bubatzpflege/tor.py",
    ],
)
def test_alles_andere_ist_gesperrt(pfad: str) -> None:
    assert not inhaltsdatei(pfad)


def _grund(datei: str, vorher: str, nachher: str) -> str:
    return " ".join(beanstandungen({datei: vorher}, {datei: nachher}, AMTLICH, HEUTE))


def test_eine_schlichte_korrektur_geht_durch() -> None:
    assert _grund("staedte/a.md", SEITE, SEITE.replace("50 Euro", "100 Euro")) == ""


def test_neues_stand_datum_des_laufs_geht_durch() -> None:
    nachher = REGELN.replace("2026-10-01", "2026-11-05").replace("50", "100")
    assert _grund("regeln/regeln.toml", REGELN, nachher) == ""


@pytest.mark.parametrize(
    ("datei", "vorher", "nachher", "grund"),
    [
        ("viewer/app.js", "a\n", "b\n", "Keine Inhaltsdatei"),
        ("staedte/a.md", SEITE, SEITE + "<script>x</script>\n", "HTML"),
        ("staedte/a.md", SEITE, SEITE + "[x](javascript:alert(1))\n", "ausfuehrbare"),
        ("staedte/a.md", SEITE, SEITE + "![x](https://fremd.de/p.png)\n", "Bild"),
        ("staedte/a.md", SEITE, SEITE + "https://fremd.de/b\n", "Adresse"),
        ("staedte/a.md", SEITE, SEITE + "[x](//fremd.de/b)\n", "Linkziel"),
        ("regeln/regeln.toml", REGELN, REGELN + "kaputt = \n", "TOML"),
        ("regeln/regeln.toml", REGELN, REGELN.replace("2026-10-01", "2030-01-01"), "stand"),
        ("config/sonderzonen.toml", ZONEN, ZONEN.replace("[1, 2, 3, 4]", "[9, 2, 3, 4]"), "Zone"),
        ("staedte/a.md", SEITE, SEITE + "x\n" * (MAX_ZEILEN + 1), "Zeilen"),
    ],
)
def test_verstoesse_werden_benannt(datei: str, vorher: str, nachher: str, grund: str) -> None:
    assert grund in _grund(datei, vorher, nachher)


def test_laufzeit_einer_zone_darf_sich_aendern() -> None:
    nachher = ZONEN.replace("2027-01-14", "2029-12-31")
    assert _grund("config/sonderzonen.toml", ZONEN, nachher) == ""


def test_neue_amtliche_adresse_geht_durch() -> None:
    assert _grund("staedte/a.md", SEITE, SEITE + "https://www.stadt.de/neu\n") == ""


def test_neue_oder_fehlende_dateien_werden_abgelehnt() -> None:
    assert beanstandungen({}, {"staedte/a.md": "x"}, AMTLICH, HEUTE)
    assert beanstandungen({"staedte/a.md": "x"}, {}, AMTLICH, HEUTE)


def test_sonderzonen_ohne_aenderung_bleiben_bytegleich() -> None:
    toml = (REPO / "config/sonderzonen.toml").read_text(encoding="utf-8")
    alt = (REPO / "viewer/sonderzonen.json").read_text(encoding="utf-8")
    assert sonderzonen_json(toml, alt, HEUTE) == alt


def test_sonderzonen_uebernehmen_die_laufzeit_und_behalten_die_flaeche() -> None:
    toml = (REPO / "config/sonderzonen.toml").read_text(encoding="utf-8")
    alt = (REPO / "viewer/sonderzonen.json").read_text(encoding="utf-8")
    ziel = json.loads(alt)["features"][0]
    bis = ziel["properties"]["gueltig_bis"]
    neu = json.loads(
        sonderzonen_json(
            toml.replace(f"gueltig_bis = {bis}", "gueltig_bis = 2031-02-03"), alt, HEUTE
        )
    )
    assert neu["stand"] == "2026-11-05"
    assert neu["features"][0]["properties"]["gueltig_bis"] == "2031-02-03"
    assert neu["features"][0]["geometry"] == ziel["geometry"]


def _bericht(
    befunde: list[Befund] | None = None,
    meldungen: list[Meldung] | None = None,
    ungeprueft: list[str] | None = None,
) -> Bericht:
    return Bericht(
        datum=HEUTE,
        anzahl_quellen=3,
        neu_aufgenommen=0,
        ohne_stand=[],
        meldungen=meldungen or [],
        fristen=[],
        pruefung=PruefErgebnis(befunde=befunde or [], ungeprueft=ungeprueft or [], kosten_usd=1.25),
    )


def _befund(url: str = "https://stadt.de/a", **felder: object) -> Befund:
    werte: dict[str, object] = {
        "url": url,
        "ersetzungen": [],
        "meldungen": [],
        "abbruch": "",
        "kosten_usd": 0.1,
    }
    return Befund.model_validate(werte | felder)


def test_ohne_befund_wird_nichts_gemeldet() -> None:
    dauerhaft = Meldung(art=Art.NICHT_ERREICHBAR, url="https://stadt.de/x", fundstellen=())
    assert not muss_melden(_bericht([_befund()], [dauerhaft]), diff="")


@pytest.mark.parametrize(
    "bericht",
    [
        _bericht([_befund(meldungen=["ansehen"])]),
        _bericht([_befund(abbruch="Kostengrenze erreicht")]),
        _bericht(ungeprueft=["https://stadt.de/b"]),
        _bericht(meldungen=[Meldung(art=Art.VERSCHWUNDEN, url="https://x.de", fundstellen=())]),
    ],
)
def test_offene_punkte_werden_gemeldet(bericht: Bericht) -> None:
    assert muss_melden(bericht, diff="")


def test_text_haelt_fremden_text_in_codebloecken() -> None:
    boese = "``` @jemand closes #1 ![x](https://fremd.de/p) <img src=x>"
    ersetzung = Ersetzung(
        datei="staedte/a.md", alt="50", neu=boese, quelle="https://stadt.de/a", zitat=boese
    )
    text = text_fuer_github(_bericht([_befund(ersetzungen=[ersetzung], meldungen=[boese])]), [])
    ausserhalb: list[str] = []
    zaun = ""
    for zeile in text.splitlines():
        if not zaun and zeile.startswith("```"):
            zaun = zeile[: len(zeile) - len(zeile.lstrip("`"))]
        elif zaun and zeile == zaun:
            zaun = ""
        elif not zaun:
            ausserhalb.append(zeile)
    assert not zaun
    assert not [z for z in ausserhalb if "@jemand" in z or "fremd.de" in z or "<img" in z]
    assert "https://stadt.de/a" in "\n".join(ausserhalb)
    assert "1.25 $" in text


def test_text_bleibt_unter_der_grenze_von_github() -> None:
    lang = _befund(meldungen=["x" * 5000] * 40)
    assert len(text_fuer_github(_bericht([lang]), [])) <= 65_000


def _kandidat(url: str) -> Kandidat:
    return Kandidat(url=url, fundstellen=(), alt="a", neu="b", seit=HEUTE)


def test_nur_zu_ende_gepruefte_kandidaten_sind_erledigt() -> None:
    offen = Offene(kandidaten={u: _kandidat(u) for u in ("https://a", "https://b", "https://c")})
    bericht = _bericht([_befund("https://a"), _befund("https://b", abbruch="Fehler")])
    assert set(erledigt(offen, bericht).kandidaten) == {"https://b", "https://c"}


def test_lange_meldungen_bleiben_ganz_und_werden_umbrochen() -> None:
    lang = "Wort " * 600 + "Ende."
    text = text_fuer_github(_bericht([_befund(meldungen=[lang])]), [])
    assert "Ende." in text
    assert max(len(zeile) for zeile in text.splitlines()) <= 120
