#!/usr/bin/env python3
"""Seiten aus regeln/regeln.toml: /zusatzverbote/, /hochschulen/, /stadion/ (und /erklaerung/).

    make seiten        # schreibt viewer/<pfad>/index.html; die CI prueft: Neubau ergibt kein Diff

Die Seiten stehen in seiten/seiten.toml mit `aktiv = true` (der Stub-Generator fasst sie nicht
mehr an). Solange `online` dort nicht `true` ist, sind sie ein Entwurf: noindex, kein canonical,
nicht in der Sitemap, von keiner Seite verlinkt (tests/test_seiten.py).
"""

from __future__ import annotations

import datetime as dt
import html
import pathlib
import sys
import tomllib
from urllib.parse import urlparse

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_seiten import LAENDER, QUELLE, ziel
from build_staedte import MONATE, STADT_STYLE

ROOT = pathlib.Path(__file__).resolve().parents[2]
REGELN = ROOT / "regeln" / "regeln.toml"
STAEDTE = ROOT / "staedte" / "staedte.toml"

VERBOT = {
    "konsum": "Konsum",
    "mitfuehren": "Mitführen",
    "rauchen": "Rauchen",
    "aufenthalt": "Aufenthalt",
    "keine": "Cannabis nicht genannt",
}
HAFTUNG = (
    "Diese Liste erhebt keinen Anspruch auf Vollständigkeit oder Aktualität. Sie fasst zusammen, "
    "was wir bei der Recherche zu den Städteseiten gefunden haben; Satzungen und Hausordnungen "
    "ändern sich. Maßgeblich ist immer die verlinkte Quelle, und keine Rechtsauskunft."
)

# Abschnitte von /zusatzverbote/: (Anker, Ueberschrift, Arten, Einleitung)
ABSCHNITTE = [
    ("volksfeste", "Volksfeste und Kirmes", {"volksfest"}, ""),
    ("weihnachtsmaerkte", "Weihnachtsmärkte", {"weihnachtsmarkt"}, ""),
    ("stadien", "Stadien", {"stadion"}, "Mehr dazu unter [Kiffen im Stadion](../stadion/)."),
    (
        "hochschulen",
        "Hochschulen",
        {"hochschule"},
        "Mehr dazu unter [Kiffen an Hochschulen](../hochschulen/).",
    ),
    ("parks-und-spielplaetze", "Parks, Plätze und Spielplätze", {"park", "spielplatz"}, ""),
    ("sondergebiete", "Sondergebiete und Verkehr", {"sondergebiet"}, ""),
    ("landesrecht", "Landesrecht", {"landesrecht"}, ""),
]
ZUSTAENDIGKEIT = {"bussgeld", "zustaendigkeit"}

ERKLAERUNG = (ROOT / "seiten" / "erklaerung.html").read_text(encoding="utf-8")


def laden() -> tuple[list[dict], dict[str, str], dict[str, str]]:
    regeln = tomllib.loads(REGELN.read_text(encoding="utf-8"))["regel"]
    staedte = tomllib.loads(STAEDTE.read_text(encoding="utf-8"))["stadt"]
    namen = {s["slug"]: s["name"] for s in staedte}
    laender = {slug: name for name, slug in LAENDER.items()}
    return regeln, namen, laender


def esc(t: str) -> str:
    return html.escape(t, quote=True)


def monat(d: dt.date) -> str:
    return f"{MONATE[d.month - 1]} {d.year}"


def ort_html(r: dict, namen: dict[str, str], laender: dict[str, str]) -> str:
    if r["ort"].startswith("land:"):
        return esc(laender[r["ort"][5:]])
    name = esc(namen[r["ort"]])
    # Verweis in den Abschnitt der Staedteseite, in dem die Regel steht
    return f'<a href="../stadt/{r["ort"]}#{r["anker"]}">{name}</a>'


def zeile(r: dict, namen: dict[str, str], laender: dict[str, str]) -> str:
    quelle = urlparse(r["quelle"]).hostname or "Quelle"
    unsicher = (
        ' <strong class="unsicher">(unsicher)</strong>' if r["sicherheit"] == "niedrig" else ""
    )
    verbot = ", ".join(VERBOT[v] for v in r["verbot"])
    return (
        f"<tr><td>{ort_html(r, namen, laender)}</td>"
        f"<td><strong>{esc(r['titel'])}</strong>{unsicher}<br>{esc(r['text'])}</td>"
        f"<td>{esc(verbot)}<br>{esc(r['wann'])}</td>"
        f"<td>{esc(r['rechtsgrundlage'])}<br>"
        f'<a href="{esc(r["quelle"])}" rel="noopener">{esc(quelle)}</a>, '
        f"{esc(r['sicherheit'])}, Stand {monat(r['stand'])}</td></tr>"
    )


def tabelle(regeln: list[dict], namen: dict[str, str], laender: dict[str, str]) -> str:
    # nach Ort sortiert, Stadt vor Land, innerhalb nach Titel
    regeln = sorted(
        regeln,
        key=lambda r: (r["ort"].startswith("land:"), namen.get(r["ort"], r["ort"]), r["titel"]),
    )
    kopf = "<tr><th>Ort</th><th>Regel</th><th>Was, wann</th><th>Grundlage, Quelle</th></tr>"
    zeilen = "\n".join(zeile(r, namen, laender) for r in regeln)
    return f"<table><thead>{kopf}</thead><tbody>\n{zeilen}\n</tbody></table>"


def md_link(text: str) -> str:
    """Die Einleitungen nutzen genau einen [Text](Adresse)-Verweis."""
    if "](" not in text:
        return esc(text)
    a, rest = text.split("[", 1)
    t, rest = rest.split("](", 1)
    u, z = rest.split(")", 1)
    return f'{esc(a)}<a href="{esc(u)}">{esc(t)}</a>{esc(z)}'


def seite(
    pfad: str,
    titel: str,
    beschreibung: str,
    h1: str,
    unterzeile: str,
    body: str,
    stand: str,
    online: bool,
) -> str:
    v = ziel(pfad)[1]
    kopf_robots = "" if online else '<meta name="robots" content="noindex">\n'
    kanon = f'<link rel="canonical" href="__SITE_URL__/{pfad}">\n' if online else ""
    return f"""<!doctype html>
<!-- Erzeugt aus regeln/regeln.toml durch deploy/bin/build_regeln.py (`make seiten`).
     Nicht von Hand aendern. -->
<html lang="de">
<head>
<meta charset="utf-8">
<title>{esc(titel)} | BubatzBlick</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
{kopf_robots}<meta name="description" content="{esc(beschreibung)}">
{kanon}<link rel="icon" href="{v}img/favicon.svg" type="image/svg+xml">
<link rel="icon" href="{v}img/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="{v}img/apple-touch-icon.png">
<style>{STADT_STYLE}
  td {{ vertical-align: top; }}
  .unsicher {{ color: #8e2a20; }}
  .tabellen {{ overflow-x: auto; }}
</style>
</head>
<body>
<header><div class="inner">
  <div>
    <h1>{esc(h1)}</h1>
    <p>{esc(unterzeile)}</p>
    <p class="stand">Stand der Recherche: {stand}</p>
  </div>
</div></header>
<main>
{body}
</main>
<footer>BubatzBlick · <a href="{v}">Zur Karte</a> · <a href="{v}stadt/">Alle Städte</a></footer>
</body>
</html>
"""


def stand_text(regeln: list[dict]) -> str:
    return monat(max(r["stand"] for r in regeln))


def zusatzverbote(regeln, namen, laender, online):
    bans = [r for r in regeln if r["verbot"] != ["keine"] and r["art"] not in ZUSTAENDIGKEIT]
    ohne = [r for r in regeln if r["verbot"] == ["keine"] and r["art"] not in ZUSTAENDIGKEIT]
    zust = [r for r in regeln if r["art"] in ZUSTAENDIGKEIT]
    inhalt = [f'<p class="hinweis"><strong>Hinweis:</strong> {esc(HAFTUNG)}</p>']
    sprung = []
    teile = []
    for anker_, titel, arten, einl in ABSCHNITTE:
        sel = [r for r in bans if r["art"] in arten]
        if not sel:
            continue
        sprung.append(f'<a href="#{anker_}" class="knopf">{esc(titel)} ({len(sel)})</a>')
        e = f"<p>{md_link(einl)}</p>\n" if einl else ""
        teile.append(
            f'<h2 id="{anker_}">{esc(titel)}</h2>\n{e}<div class="tabellen">'
            f"{tabelle(sel, namen, laender)}</div>"
        )
    sprung.append('<a href="#bussgeld" class="knopf">Bußgeld und Zuständigkeit</a>')
    sprung.append('<a href="#ohne-verbot" class="knopf">Geprüft, ohne Verbot</a>')
    inhalt.append(
        "<p>Neben § 5 KCanG gibt es Regeln von Ländern, Städten, Veranstaltern und Hausherren. "
        "Hier stehen die, die wir bei der Recherche zu den Städteseiten belegen konnten, "
        "nach Art geordnet; jede Zeile führt in den Abschnitt der Städteseite, in dem die Regel "
        "erklärt ist.</p>"
    )
    inhalt.append("<p>" + " ".join(sprung) + "</p>")
    inhalt += teile
    inhalt.append(
        '<h2 id="bussgeld">Bußgeld und Zuständigkeit nach Land</h2>\n'
        "<p>Wer Verstöße gegen das Konsumverbot ahndet und mit welchem Betrag, regeln die "
        'Länder unterschiedlich.</p>\n<div class="tabellen">'
        + tabelle(zust, namen, laender)
        + "</div>"
    )
    inhalt.append(
        '<h2 id="ohne-verbot">Geprüft, ohne Cannabisverbot</h2>\n'
        "<p>Diese Satzungen und Ordnungen haben wir gelesen; sie nennen Cannabis nicht oder regeln "
        "nur Alkohol und anderes. Das heißt nicht, dass dort alles erlaubt ist: § 5 KCanG gilt "
        'weiter.</p>\n<div class="tabellen">' + tabelle(ohne, namen, laender) + "</div>"
    )
    return seite(
        "zusatzverbote/",
        "Zusätzliche Verbote: Kirmes, Oktoberfest, Stadion und mehr",
        f"{len(bans)} Zusatzregeln neben § 5 KCanG aus 42 Städten und den Ländern: Volksfeste, "
        "Märkte, Stadien, Hochschulen, Parks. Ohne Gewähr, mit Quellen.",
        "Zusätzliche Verbote neben § 5 KCanG",
        "Kirmes, Oktoberfest, Stadion, Hochschule, Park und Landesrecht, mit Quellen.",
        "\n".join(inhalt),
        stand_text(regeln),
        online,
    )


def einzel(regeln, namen, laender, online, pfad, art, titel, h1, unterzeile, einleitung, beschr):
    sel = [r for r in regeln if r["art"] == art]
    gefunden = [r for r in sel if r["verbot"] != ["keine"]]
    body = [
        f"<p>{esc(einleitung)}</p>",
        f'<p class="hinweis"><strong>Hinweis:</strong> {esc(HAFTUNG)}</p>',
        f"<p>{len(sel)} Einträge aus 42 Städten, davon {len(gefunden)} mit einem belegten "
        "Cannabisverbot; die übrigen nennen Cannabis nicht.</p>",
        '<div class="tabellen">' + tabelle(sel, namen, laender) + "</div>",
        '<p>Alle Regeln: <a href="../zusatzverbote/">Zusätzliche Verbote</a>.</p>',
    ]
    return seite(pfad, titel, beschr, h1, unterzeile, "\n".join(body), stand_text(regeln), online)


def alle() -> dict[str, str]:
    regeln, namen, laender = laden()
    cfg = {
        s["pfad"]: s
        for s in tomllib.loads(QUELLE.read_text(encoding="utf-8"))["seite"]
        if s.get("aktiv")
    }
    out: dict[str, str] = {}
    on = lambda p: bool(cfg[p].get("online"))  # noqa: E731
    if "zusatzverbote/" in cfg:
        out["zusatzverbote/"] = zusatzverbote(regeln, namen, laender, on("zusatzverbote/"))
    if "hochschulen/" in cfg:
        out["hochschulen/"] = einzel(
            regeln,
            namen,
            laender,
            on("hochschulen/"),
            "hochschulen/",
            "hochschule",
            "Kiffen an Hochschulen: Hausordnungen",
            "Kiffen an Hochschulen",
            "Hausordnungen von Universitäten und Hochschulen zu Cannabis.",
            "Hochschulen sind nach § 5 KCanG keine Verbotsorte. Das Hausrecht kann trotzdem mehr "
            "verbieten, und viele Hausordnungen tun das.",
            "Hausordnungen von Hochschulen in 42 Städten zu Cannabis, mit Quellen. Ohne Gewähr.",
        )
    if "stadion/" in cfg:
        out["stadion/"] = einzel(
            regeln,
            namen,
            laender,
            on("stadion/"),
            "stadion/",
            "stadion",
            "Kiffen im Stadion: Stadionordnungen",
            "Kiffen im Stadion",
            "Was Stadionordnungen und Sportstättenregeln zu Cannabis sagen.",
            "Sportstätten sind nach § 5 KCanG Verbotsorte. Stadionordnungen gehen oft darüber "
            "hinaus und verbieten schon das Mitführen.",
            "Stadionordnungen zu Cannabis in 42 Städten, mit Quellen. Ohne Gewähr.",
        )
    if "erklaerung/" in cfg:
        out["erklaerung/"] = seite(
            "erklaerung/",
            "Die 100-Meter-Regel erklärt: Wo Kiffen verboten ist",
            "Wo Kiffen nach § 5 KCanG verboten ist: Sichtweite, 100 Meter, Gebäude, "
            "Fußgängerzone, mit Karten. Einfach erklärt, keine Rechtsauskunft.",
            "Die 100-Meter-Regel erklärt",
            "Wo Kiffen nach § 5 KCanG verboten ist, einfach und mit Bildern.",
            ERKLAERUNG,
            stand_text(regeln),
            on("erklaerung/"),
        )
    return out


def main() -> None:
    for pfad, text in alle().items():
        datei, _ = ziel(pfad)
        datei.parent.mkdir(parents=True, exist_ok=True)
        datei.write_text(text, encoding="utf-8")
        print(datei.relative_to(ROOT))


if __name__ == "__main__":
    main()
