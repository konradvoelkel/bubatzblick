#!/usr/bin/env python3
"""Stubs fuer die geplanten Seiten neben /stadt/ aus seiten/seiten.toml.

Jeder Stub ist ein Geruest: `noindex`, nicht in der Sitemap, von keiner Seite
verlinkt (tests/test_seiten.py haelt das fest). Er sagt nur, wofuer die Seite gedacht ist und
was sie enthalten soll. Die 13 Landesseiten /land/<land> entstehen aus der Liste der
Flaechenlaender und staedte/staedte.toml.

    make seiten        # schreibt viewer/<pfad>; die CI prueft, dass ein Neubau kein Diff ergibt

Eine fertige Seite bekommt `aktiv = true` in seiten.toml und einen eigenen Bau (PLAN.md,
Abschnitt Aktivierung); dieses Skript fasst sie dann nicht mehr an.
"""

from __future__ import annotations

import html
import pathlib
import sys
import tomllib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_staedte import STADT_STYLE

ROOT = pathlib.Path(__file__).resolve().parents[2]
QUELLE = ROOT / "seiten" / "seiten.toml"
STAEDTE = ROOT / "staedte" / "staedte.toml"
VIEWER = ROOT / "viewer"

# Flaechenlaender (Name wie in staedte.toml, Adresse). Berlin, Hamburg und Bremen sind
# Stadtstaaten und haben ihre Staedteseite.
LAENDER = {
    "Baden-Württemberg": "baden-wuerttemberg",
    "Bayern": "bayern",
    "Brandenburg": "brandenburg",
    "Hessen": "hessen",
    "Mecklenburg-Vorpommern": "mecklenburg-vorpommern",
    "Niedersachsen": "niedersachsen",
    "Nordrhein-Westfalen": "nordrhein-westfalen",
    "Rheinland-Pfalz": "rheinland-pfalz",
    "Saarland": "saarland",
    "Sachsen": "sachsen",
    "Sachsen-Anhalt": "sachsen-anhalt",
    "Schleswig-Holstein": "schleswig-holstein",
    "Thüringen": "thueringen",
}
STADTSTAATEN = {"Berlin", "Hamburg", "Bremen"}


def ziel(pfad: str) -> tuple[pathlib.Path, str]:
    """Datei unter viewer/ und Vorsatz fuer relative Adressen (../ je Ebene)."""
    if pfad.endswith("/"):
        datei = VIEWER / pfad / "index.html"
        tiefe = pfad.rstrip("/").count("/") + 1
    else:
        datei = VIEWER / f"{pfad}.html"
        tiefe = pfad.count("/")
    return datei, "../" * tiefe


def stub(
    pfad: str,
    titel: str,
    unterzeile: str,
    zielgruppe: str,
    inhalt: list[str],
    extra: str = "",
    robots: str = "noindex",
) -> str:
    _, v = ziel(pfad)
    punkte = "\n".join(f"<li>{html.escape(z)}</li>" for z in inhalt)
    beschreibung = f"{unterzeile} (in Vorbereitung)"
    return f"""<!doctype html>
<!-- Erzeugt aus seiten/seiten.toml durch deploy/bin/build_seiten.py (`make seiten`).
     Geruest einer geplanten Seite: noindex, nicht verlinkt. Nicht von Hand aendern. -->
<html lang="de">
<head>
<meta charset="utf-8">
<title>{html.escape(titel)} (in Vorbereitung) | BubatzBlick</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<meta name="robots" content="{html.escape(robots)}">
<meta name="description" content="{html.escape(beschreibung)}">
<link rel="icon" href="{v}img/favicon.svg" type="image/svg+xml">
<link rel="icon" href="{v}img/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="{v}img/apple-touch-icon.png">
<style>{STADT_STYLE}</style>
</head>
<body>
<header><div class="inner">
  <div>
    <h1>{html.escape(titel)}</h1>
    <p>{html.escape(unterzeile)}</p>
  </div>
</div></header>
<main>
<p class="hinweis"><strong>In Vorbereitung.</strong> Diese Seite ist noch nicht fertig.</p>
<h2>Für wen</h2>
<p>{html.escape(zielgruppe)}</p>
<h2>Geplanter Inhalt</h2>
<ul>
{punkte}
</ul>
{extra}</main>
<footer>BubatzBlick · <a href="{v}">Zur Karte</a> · <a href="{v}stadt/">Alle Städte</a></footer>
</body>
</html>
"""


def seiten() -> list[tuple[str, str]]:
    daten = tomllib.loads(QUELLE.read_text(encoding="utf-8"))["seite"]
    staedte = tomllib.loads(STAEDTE.read_text(encoding="utf-8"))["stadt"]
    out: list[tuple[str, str]] = []
    land_aktiv = any(s.get("aktiv") and s["pfad"] == "land/" for s in daten)
    for s in daten:
        if s.get("aktiv"):
            continue
        out.append(
            (
                s["pfad"],
                stub(
                    s["pfad"],
                    s["titel"],
                    s["unterzeile"],
                    s["zielgruppe"],
                    s["inhalt"],
                    robots=s.get("robots", "noindex"),
                ),
            )
        )
    unbekannt = {st["land"] for st in staedte if st.get("fertig")} - set(LAENDER) - STADTSTAATEN
    if unbekannt:
        raise SystemExit(f"staedte.toml: Land ohne Landesseite: {sorted(unbekannt)}")
    for land, slug in LAENDER.items():
        if land_aktiv:
            break
        mit = [st for st in staedte if st.get("fertig") and st["land"] == land]
        v = ziel(f"land/{slug}/")[1]
        liste = "\n".join(
            f'<li><a href="{v}stadt/{st["slug"]}">{html.escape(st["name"])}</a></li>' for st in mit
        )
        extra = f"<h2>Städte mit Seite</h2>\n<ul>\n{liste}\n</ul>\n" if mit else ""
        out.append(
            (
                f"land/{slug}/",
                stub(
                    f"land/{slug}/",
                    f"Cannabis in {land}: Landesrecht",
                    f"Bußgelder, Zuständigkeit und Rauchverbote nach Landesrecht in {land}.",
                    f"Alle in {land}; ergänzt die Städteseiten um das, was im ganzen Land gilt.",
                    [
                        "Bußgeldrahmen und zuständige Stelle, mit Quelle",
                        "Rauchverbote nach Landesrecht (Spielplätze, Schulen, Haltestellen)",
                        "Volksfest-Erlasse und Zusatzverbote, Zonenanteil des Landes",
                        "Hilfe und Beratung im Land",
                    ],
                    extra,
                ),
            )
        )
    return out


def main() -> None:
    for pfad, text in seiten():
        datei, _ = ziel(pfad)
        datei.parent.mkdir(parents=True, exist_ok=True)
        datei.write_text(text, encoding="utf-8")
        print(datei.relative_to(ROOT))


if __name__ == "__main__":
    main()
