#!/usr/bin/env python3
"""Seiten /kategorie/, /kategorie/spielplatz/, /kategorie/schule/ und /fussgaengerzonen/.

Quellen: die 42 Staedte-JSON (staedte/<slug>.json), staedte/staedte.toml und
config/fussgaengerzonen.toml. Die Zahlen gelten also fuer die 42 Staedte mit eigener Seite, nicht
fuer ganz Deutschland. Gebaut wird mit `make seiten` (build_regeln.alle() ruft alle() hier auf).
"""

from __future__ import annotations

import json
import pathlib
import sys
import tomllib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_staedte import KATEGORIEN, zahl

ROOT = pathlib.Path(__file__).resolve().parents[2]
STAEDTE = ROOT / "staedte"
FUSS = ROOT / "config" / "fussgaengerzonen.toml"

NUMMER = {
    "school": "§ 5 Abs. 2 Nr. 1",
    "playground": "§ 5 Abs. 2 Nr. 2",
    "kindergarten": "§ 5 Abs. 2 Nr. 3",
    "childcare": "§ 5 Abs. 2 Nr. 3",
    "youth": "§ 5 Abs. 2 Nr. 3",
    "sports": "§ 5 Abs. 2 Nr. 4",
}
HINWEIS = (
    "Zahlen für die 42 Städte mit eigener Seite (Stand der jeweiligen Städteseite), nicht für ganz "
    "Deutschland. Jede Art ist für sich gezählt, Überlappungen zählen mehrfach."
)


def staedte() -> list[dict]:
    liste = tomllib.loads((STAEDTE / "staedte.toml").read_text(encoding="utf-8"))["stadt"]
    out = []
    for s in liste:
        if not s.get("fertig"):
            continue
        d = json.loads((STAEDTE / f"{s['slug']}.json").read_text(encoding="utf-8"))
        out.append({"slug": s["slug"], "name": s["name"], "land": s["land"], **d})
    return out


def _esc(t: str) -> str:
    import html

    return html.escape(t, quote=True)


def uebersicht(rows: list[dict]) -> str:
    zeilen = []
    for kat, name in KATEGORIEN.items():
        n = sum(r["kategorien"].get(kat, {}).get("objekte", 0) for r in rows)
        km2 = sum(r["kategorien"].get(kat, {}).get("zonen_km2", 0) for r in rows)
        if not n:
            continue
        eigene = {"playground": "spielplatz/", "school": "schule/"}.get(kat)
        titel = f'<a href="{eigene}">{_esc(name)}</a>' if eigene else _esc(name)
        zeilen.append(
            f"<tr><td>{titel}</td><td>{NUMMER.get(kat, '')}</td>"
            f'<td class="zahl">{zahl(n)}</td><td class="zahl">{zahl(km2)}&nbsp;km²</td></tr>'
        )
    kopf = "<tr><th>Einrichtung</th><th>Norm</th><th>Anzahl</th><th>Zonenfläche (Summe)</th></tr>"
    return (
        "<p>Nach § 5 Abs. 2 KCanG ist Konsum in Sichtweite von Schulen, Kinderspielplätzen, "
        "Kinder- und Jugendeinrichtungen und öffentlich zugänglichen Sportstätten verboten. Die "
        "Tabelle zeigt, wie viele solcher Einrichtungen es in unseren 42 Städten gibt und wie viel "
        "Fläche sie jeweils für das Verbot belegen.</p>\n"
        f'<p class="hinweis">{HINWEIS}</p>\n'
        f'<div class="tabellen"><table><thead>{kopf}</thead><tbody>\n'
        + "\n".join(zeilen)
        + "\n</tbody></table></div>\n"
        '<p><a href="spielplatz/" class="knopf">Spielplätze →</a> '
        '<a href="schule/" class="knopf">Schulen →</a> '
        '<a href="../erklaerung/" class="knopf">Wie die Zone entsteht →</a></p>'
    )


def stadttabelle(rows: list[dict], kat: str, v: str, wort: str) -> str:
    daten = []
    for r in rows:
        k = r["kategorien"].get(kat, {"objekte": 0, "zonen_km2": 0})
        flaeche = r["stadtflaeche_osm_km2"]
        daten.append(
            (r, k["objekte"], k["objekte"] / flaeche, k["zonen_km2"], k["zonen_km2"] / flaeche)
        )
    daten.sort(key=lambda x: -x[2])
    kopf = (
        f"<tr><th>Stadt</th><th>{wort}</th><th>je km²</th><th>Zonenfläche</th>"
        "<th>Anteil Stadtfläche</th></tr>"
    )
    zeilen = "\n".join(
        f'<tr><td><a href="{v}stadt/{r["slug"]}">{_esc(r["name"])}</a></td>'
        f'<td class="zahl">{zahl(n)}</td><td class="zahl">{zahl(je, 1)}</td>'
        f'<td class="zahl">{zahl(km, 1)}&nbsp;km²</td>'
        f'<td class="zahl">{zahl(100 * an, 1)}&nbsp;%</td></tr>'
        for r, n, je, km, an in daten
    )
    return (
        f'<div class="tabellen"><table><thead>{kopf}</thead><tbody>\n{zeilen}\n'
        "</tbody></table></div>"
    )


def spielplatz(rows: list[dict]) -> str:
    return (
        "<p>Kinderspielplätze sind nach § 5 Abs. 2 Nr. 2 KCanG Verbotsorte. Weil sie klein und "
        "zahlreich sind, verteilen sie die Zonen über die ganze Stadt. Die Tabelle ordnet unsere "
        "42 Städte nach Spielplätzen je Quadratkilometer.</p>\n"
        f'<p class="hinweis">{HINWEIS}</p>\n'
        + stadttabelle(rows, "playground", "../../", "Spielplätze")
        + '\n<h2 id="rauchverbote">Rauchverbote auf Spielplätzen</h2>\n'
        "<p>Neben § 5 KCanG verbieten viele Länder und Städte das Rauchen auf Spielplätzen, was "
        "auch Joints mit Tabak trifft. Was wir dazu gefunden haben, steht bei den "
        '<a href="../../zusatzverbote/#parks-und-spielplaetze">Zusatzregeln für Parks und '
        'Spielplätze</a> und auf den <a href="../../land/">Landesseiten</a>.</p>'
    )


def schule(rows: list[dict]) -> str:
    return (
        "<p>Schulen sind nach § 5 Abs. 2 Nr. 1 KCanG Verbotsorte, in Sichtweite und bis 100 Meter "
        "vom Eingang. Die Tabelle ordnet unsere 42 Städte nach Schulen je Quadratkilometer.</p>\n"
        f'<p class="hinweis">{HINWEIS}</p>\n'
        + stadttabelle(rows, "school", "../../", "Schulen")
        + '\n<h2 id="schulgelaende">Schulgelände und Rauchverbote</h2>\n'
        "<p>Auf dem Schulgelände selbst gelten Schul- und Nichtraucherschutzgesetze der Länder, "
        "teils mit Verbot auch für gerauchtes Cannabis. Die Landesseiten sagen, was wir dazu "
        'gefunden haben: <a href="../../land/">Die Bundesländer</a>.</p>'
    )


def fussgaengerzonen(rows: list[dict]) -> str:
    zonen = tomllib.loads(FUSS.read_text(encoding="utf-8"))["zone"]
    namen = {r["name"]: r for r in rows}
    kopf = "<tr><th>Stadt</th><th>Quelle</th><th>Abschnitte</th></tr>"
    zeilen = []
    for z in sorted(zonen, key=lambda z: (z["ort"], z["name"])):
        stadt = namen.get(z["ort"])
        ort = (
            f'<a href="../stadt/{stadt["slug"]}">{_esc(z["ort"])}</a>' if stadt else _esc(z["ort"])
        )
        zeilen.append(
            f"<tr><td>{ort}</td><td><strong>{_esc(z['name'])}</strong><br>"
            f"{_esc(z['beleg'])}<br>"
            f'<a href="{_esc(z["quelle"])}" rel="noopener">Quelle</a></td>'
            f'<td class="zahl">{len(z["teil"])}</td></tr>'
        )
    return (
        "<p>Nach § 5 Abs. 2 Nr. 5 KCanG ist Konsum in Fußgängerzonen zwischen 7 und 20 Uhr "
        "verboten. Die Karte nimmt dafür die Wege, die OpenStreetMap als Fußgängerzone "
        "(<code>highway=pedestrian</code>) kennt. Manche Städte nennen amtlich mehr, als dort "
        "steht; diese Abschnitte haben wir aus der Quelle ergänzt.</p>\n"
        '<h2 id="amtlich-ergaenzt">Amtlich genannt, in OpenStreetMap ergänzt</h2>\n'
        f"<p>{len(zonen)} Quellen in {len({z['ort'] for z in zonen})} Städten. Aufgenommen wird "
        "nur, was eine amtliche Quelle ausdrücklich als Fußgängerzone nennt: Satzung, Verordnung, "
        "Straßenverzeichnis mit eigener Spalte, Widmung oder amtlicher Stadtplan. Nicht "
        "aufgenommen: Presse allein, verkehrsberuhigte Bereiche und Gebührenzonen.</p>\n"
        f'<div class="tabellen"><table><thead>{kopf}</thead><tbody>\n'
        + "\n".join(zeilen)
        + "\n</tbody></table></div>\n"
        '<h2 id="in-osm-eintragen">In OpenStreetMap eintragen</h2>\n'
        "<p>Schöner wäre es, wenn die Abschnitte in OpenStreetMap stehen: Dann zeigt sie die Karte "
        "am Tag darauf, und der Eintrag hier fällt weg. <strong>Bitte nur eintragen, was vor Ort "
        "gilt</strong> (Beschilderung als Fußgängerzone, Zeichen 242.1), nicht allein, weil eine "
        "Liste es nennt. Die Quelle ersetzt den Blick vor Ort nicht.</p>"
    )


def alle(online: dict[str, bool], seite) -> dict[str, str]:
    rows = staedte()
    stand = max(r["stand"]["datum"] for r in rows)
    jahr, monat = stand.split("-")[:2]
    from build_staedte import MONATE

    stand_text = f"{MONATE[int(monat) - 1]} {jahr}"
    out: dict[str, str] = {}
    if "kategorie/" in online:
        out["kategorie/"] = seite(
            "kategorie/",
            "Verbotszonen nach Einrichtung: Spielplätze, Schulen, Sportstätten",
            "Wie viele Schulen, Spielplätze und Sportstätten es in 42 Städten gibt und wie viel "
            "Fläche sie für das Kiffverbot belegen.",
            "Kategorien: wovon die Verbotszonen kommen",
            "Spielplätze, Schulen, Sportstätten, Kitas und Jugendeinrichtungen im Vergleich.",
            uebersicht(rows),
            stand_text,
            online["kategorie/"],
        )
    if "kategorie/spielplatz/" in online:
        out["kategorie/spielplatz/"] = seite(
            "kategorie/spielplatz/",
            "Spielplätze und die Verbotszonen",
            "Spielplätze je Quadratkilometer in 42 Städten und die Fläche, die sie für das "
            "Kiffverbot belegen.",
            "Spielplätze und die Verbotszonen",
            "Wie viele Spielplätze es gibt und wie viel Fläche sie für das Kiffverbot belegen.",
            spielplatz(rows),
            stand_text,
            online["kategorie/spielplatz/"],
        )
    if "kategorie/schule/" in online:
        out["kategorie/schule/"] = seite(
            "kategorie/schule/",
            "Schulen und die Verbotszonen",
            "Schulen je Quadratkilometer in 42 Städten und die Fläche, die sie für das "
            "Kiffverbot belegen.",
            "Schulen und die Verbotszonen",
            "Wie viele Schulen es gibt und wie viel Fläche sie für das Kiffverbot belegen.",
            schule(rows),
            stand_text,
            online["kategorie/schule/"],
        )
    if "fussgaengerzonen/" in online:
        out["fussgaengerzonen/"] = seite(
            "fussgaengerzonen/",
            "Fußgängerzonen: amtlich gegen OpenStreetMap",
            "Welche Fußgängerzonen Städte amtlich nennen und welche OpenStreetMap kennt, mit "
            "Quellen.",
            "Fußgängerzonen: amtlich gegen OpenStreetMap",
            "Welche Fußgängerzonen Städte nennen und welche OpenStreetMap kennt.",
            fussgaengerzonen(rows),
            stand_text,
            online["fussgaengerzonen/"],
        )
    return out
