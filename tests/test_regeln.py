"""regeln/regeln.toml: Schema, Orte und Anker der Regeln (Plan: lokaler Seitenplan, Abschnitt 1)."""

from __future__ import annotations

import datetime as dt
import pathlib
import re
import sys
import tomllib
import unicodedata

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "deploy" / "bin"))
import build_seiten  # noqa: E402
import build_staedte  # noqa: E402

ARTEN = {
    "volksfest",
    "weihnachtsmarkt",
    "stadion",
    "hochschule",
    "park",
    "spielplatz",
    "landesrecht",
    "sondergebiet",
    "bussgeld",
    "zustaendigkeit",
}
VERBOTE = {"konsum", "mitfuehren", "rauchen", "aufenthalt", "keine"}
PFLICHT = [
    "id",
    "ort",
    "art",
    "titel",
    "verbot",
    "wann",
    "rechtsgrundlage",
    "quelle",
    "stand",
    "sicherheit",
    "text",
]


def _anker(text: str) -> str:
    """Wie markdown.extensions.toc.slugify; hier nachgebaut, damit der Test ohne markdown laeuft
    (build_staedte.anker braucht es, die Tests laufen ohne)."""
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    t = re.sub(r"[^\w\s-]", "", t).strip().lower()
    return re.sub(r"[-\s]+", "-", t)


def _regeln() -> list[dict]:
    return tomllib.loads((ROOT / "regeln" / "regeln.toml").read_text(encoding="utf-8"))["regel"]


def test_pflichtfelder_und_werte() -> None:
    ids = [r["id"] for r in _regeln()]
    assert len(ids) == len(set(ids)), "doppelte id"
    for r in _regeln():
        fehlt = [f for f in PFLICHT if f not in r]
        assert not fehlt, f"{r.get('id')}: fehlt {fehlt}"
        assert r["art"] in ARTEN, r["id"]
        assert r["verbot"] and set(r["verbot"]) <= VERBOTE, r["id"]
        assert ("keine" in r["verbot"]) <= (r["verbot"] == ["keine"]), r["id"]
        assert r["sicherheit"] in {"hoch", "mittel", "niedrig"}, r["id"]
        assert r["quelle"].startswith("https://"), r["id"]
        assert isinstance(r["stand"], dt.date) and r["stand"] <= dt.date.today(), r["id"]
        assert not re.search(r"\d{1,2}\.\d{1,2}\.\d{4}", r["text"] + r["titel"]), r["id"]


def test_ort_und_anker_existieren() -> None:
    staedte = {st["slug"]: st for st, _, _ in build_staedte.alle_staedte()}
    laender = set(build_seiten.LAENDER.values())
    for r in _regeln():
        if r["ort"].startswith("land:"):
            assert r["ort"][5:] in laender, f"{r['id']}: unbekanntes Land"
            assert "anker" not in r, f"{r['id']}: Landesrecht hat keine Staedteseite"
            continue
        assert r["ort"] in staedte, f"{r['id']}: unbekannte Stadt {r['ort']}"
        md = (ROOT / "staedte" / f"{r['ort']}.md").read_text(encoding="utf-8")
        ankers = {_anker(h) for h, _ in build_staedte.ueberschriften(md)}
        assert r.get("anker") in ankers, f"{r['id']}: Anker {r.get('anker')} fehlt auf der Seite"
