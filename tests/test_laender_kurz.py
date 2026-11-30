"""Die Kurztexte zum Landesrecht (staedte/laender.toml) widersprechen den Landesseiten nicht.

Die Staedteseiten ziehen ihren Landessatz aus laender.toml, die Landesseiten aus regeln/regeln.toml.
Jeder Betrag im Kurztext muss in den Landesregeln desselben Landes vorkommen; das Gesetzes-
hoechstmass (30.000 Euro) ist ausgenommen.
"""

from __future__ import annotations

import pathlib
import re
import tomllib

ROOT = pathlib.Path(__file__).resolve().parents[1]
LAENDER = tomllib.loads((ROOT / "staedte" / "laender.toml").read_text(encoding="utf-8"))
REGELN = tomllib.loads((ROOT / "regeln" / "regeln.toml").read_text(encoding="utf-8"))["regel"]
BETRAG = re.compile(r"(\d+(?:\.\d{3})*(?: bis \d+(?:\.\d{3})*)?) Euro")


def test_betraege_stehen_in_den_landesregeln() -> None:
    for slug, eintrag in LAENDER.items():
        texte = " ".join(r["text"] for r in REGELN if r["ort"] == f"land:{slug}")
        for betrag in BETRAG.findall(eintrag["kurz"]):
            if betrag == "30.000":
                continue
            assert f"{betrag} Euro" in texte, f"{slug}: {betrag} Euro fehlt in regeln.toml"


def test_staedteseiten_mit_platzhalter_haben_einen_kurztext() -> None:
    staedte = {
        s["slug"]: s["land"]
        for s in tomllib.loads((ROOT / "staedte" / "staedte.toml").read_text(encoding="utf-8"))[
            "stadt"
        ]
    }
    land_slug = {
        "Nordrhein-Westfalen": "nordrhein-westfalen",
        "Bayern": "bayern",
        "Hessen": "hessen",
        "Niedersachsen": "niedersachsen",
        "Sachsen": "sachsen",
        "Baden-Württemberg": "baden-wuerttemberg",
    }
    for datei in (ROOT / "staedte").glob("*.md"):
        if "[[landesrecht]]" in datei.read_text(encoding="utf-8"):
            assert land_slug[staedte[datei.stem]] in LAENDER, datei.name
