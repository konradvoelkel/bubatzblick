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
from build_about import OG_ALT
from build_seiten import LAENDER, QUELLE, STADTSTAATEN, ziel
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
HILFE = ROOT / "seiten" / "hilfe.toml"
HAFTUNG = (
    "Diese Liste erhebt keinen Anspruch auf Vollständigkeit oder Aktualität. Sie fasst zusammen, "
    "was wir bei der Recherche zu den Städteseiten gefunden haben; Satzungen und Hausordnungen "
    "ändern sich. Maßgeblich ist immer die verlinkte Quelle, und keine Rechtsauskunft."
)

# Abschnitte von /zusatzverbote/: (Anker, Ueberschrift, Arten, Einleitung)
ABSCHNITTE = [
    ("volksfeste", "Volksfeste und Kirmes", {"volksfest"}, ""),
    ("weihnachtsmaerkte", "Weihnachtsmärkte", {"weihnachtsmarkt"}, ""),
    ("parks-und-spielplaetze", "Parks, Plätze und Spielplätze", {"park", "spielplatz"}, ""),
    ("sondergebiete", "Sondergebiete und Verkehr", {"sondergebiet"}, ""),
    ("landesrecht", "Landesrecht", {"landesrecht"}, ""),
]
ZUSTAENDIGKEIT = {"bussgeld", "zustaendigkeit"}
ART_NAME = {
    "volksfest": "Volksfeste",
    "weihnachtsmarkt": "Weihnachtsmärkte",
    "stadion": "Stadien",
    "hochschule": "Hochschulen",
    "park": "Parks",
    "spielplatz": "Spielplätze",
    "landesrecht": "Landesrecht",
    "sondergebiet": "Sondergebiete",
}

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


def ort_html(r: dict, namen: dict[str, str], laender: dict[str, str], v: str = "../") -> str:
    if r["ort"].startswith("land:"):
        return esc(laender[r["ort"][5:]])
    name = esc(namen[r["ort"]])
    # Verweis in den Abschnitt der Staedteseite, in dem die Regel steht
    return f'<a href="{v}stadt/{r["ort"]}#{r["anker"]}">{name}</a>'


def zeile(r: dict, namen: dict[str, str], laender: dict[str, str], v: str = "../") -> str:
    quelle = urlparse(r["quelle"]).hostname or "Quelle"
    unsicher = (
        ' <strong class="unsicher">(unsicher)</strong>' if r["sicherheit"] == "niedrig" else ""
    )
    verbot = ", ".join(VERBOT[v] for v in r["verbot"])
    return (
        f"<tr><td>{ort_html(r, namen, laender, v)}</td>"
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


# Elternseite fuer die Kopfzeile: (Adresse ab viewer/, Text)
ELTERN = {
    "stadion/": ("zusatzverbote/", "Zusätzliche Verbote"),
    "hochschulen/": ("zusatzverbote/", "Zusätzliche Verbote"),
    "land/*": ("land/", "Bundesländer"),
    "hilfe/": ("land/", "Bundesländer"),
    "kategorie/spielplatz/": ("kategorie/", "Kategorien"),
    "kategorie/schule/": ("kategorie/", "Kategorien"),
}
SEITENNAMEN = {
    "erklaerung/": "100-Meter-Regel erklärt",
    "zusatzverbote/": "Zusätzliche Verbote",
    "stadion/": "Kiffen im Stadion",
    "hochschulen/": "Kiffen an Hochschulen",
    "land/": "Die Bundesländer",
    "hilfe/": "Hilfe bei Cannabiskonsum",
    "kategorie/": "Kategorien",
    "kategorie/spielplatz/": "Spielplätze",
    "kategorie/schule/": "Schulen",
    "fussgaengerzonen/": "Fußgängerzonen",
}
# Querverweise am Ende einer Seite
VERWANDT = {
    "erklaerung/": ["zusatzverbote/", "land/", "hilfe/"],
    "zusatzverbote/": ["stadion/", "hochschulen/", "land/", "erklaerung/"],
    "stadion/": ["zusatzverbote/", "hochschulen/", "land/"],
    "hochschulen/": ["zusatzverbote/", "stadion/", "land/"],
    "land/": ["zusatzverbote/", "erklaerung/", "hilfe/"],
    "hilfe/": ["land/", "erklaerung/"],
    "kategorie/": ["fussgaengerzonen/", "erklaerung/", "land/"],
    "kategorie/spielplatz/": ["kategorie/", "fussgaengerzonen/", "land/"],
    "kategorie/schule/": ["kategorie/", "fussgaengerzonen/", "land/"],
    "fussgaengerzonen/": ["kategorie/", "erklaerung/", "land/"],
}


def weiter(pfad: str, v: str) -> str:
    """Block am Seitenende: verwandte Seiten, auf Landesseiten dazu die anderen Länder."""
    teile = []
    if pfad.startswith("land/") and pfad != "land/":
        links = " ".join(
            f'<a href="{v}land/{slug}/" class="knopf">{esc(name)}</a>'
            for name, slug in LAENDER.items()
            if f"land/{slug}/" != pfad
        )
        teile.append(f'<h2 id="andere-laender">Andere Länder</h2>\n<p>{links}</p>')
        namen = ["zusatzverbote/", "erklaerung/", "hilfe/"]
    else:
        namen = VERWANDT.get(pfad, [])
    if namen:
        links = " ".join(f'<a href="{v}{n}" class="knopf">{esc(SEITENNAMEN[n])}</a>' for n in namen)
        teile.append(f'<h2 id="mehr">Mehr dazu</h2>\n<p>{links}</p>')
    return "\n" + "\n".join(teile) if teile else ""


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
    knoepfe = [(v, "Zur Karte"), (f"{v}stadt/", "Alle Städte")]
    eltern = ELTERN.get(pfad)
    if eltern is None and pfad.startswith("land/") and pfad != "land/":
        eltern = ELTERN["land/*"]
    if eltern:
        knoepfe.append((v + eltern[0], eltern[1]))
    nav = "\n      ".join(f'<a href="{h}" class="knopf">{esc(x)}</a>' for h, x in knoepfe)
    body += weiter(pfad, v)
    kopf_robots = "" if online else '<meta name="robots" content="noindex">\n'
    kanon = ""
    if online:
        url = f"__SITE_URL__/{pfad}"
        kanon = (
            f'<link rel="canonical" href="{url}">\n'
            '<meta property="og:type" content="website">\n'
            '<meta property="og:site_name" content="BubatzBlick">\n'
            '<meta property="og:locale" content="de_DE">\n'
            f'<meta property="og:url" content="{url}">\n'
            f'<meta property="og:title" content="{esc(titel)} | BubatzBlick">\n'
            f'<meta property="og:description" content="{esc(beschreibung)}">\n'
            '<meta property="og:image" content="__SITE_URL__/img/og.png">\n'
            '<meta property="og:image:type" content="image/png">\n'
            '<meta property="og:image:width" content="1200">'
            '<meta property="og:image:height" content="630">\n'
            f'<meta property="og:image:alt" content="{esc(OG_ALT)}">\n'
            '<meta name="twitter:card" content="summary_large_image">\n'
        )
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
  td {{ vertical-align: top; overflow-wrap: anywhere; }}
  .unsicher {{ color: #8e2a20; }}
  .tabellen table {{ font-size: .92em; }}
  /* Tabellenseiten breiter als Textseiten; der Fliesstext bleibt bei 42em. */
  header .inner, main, footer {{ max-width: 64em; }}
  main > p, main > h2, main > h3, main > ul, main > blockquote, main > details > p,
  main > details > summary {{ max-width: 42em; }}
  main a.knopf {{ border: 1px solid var(--linie); border-radius: 999px; padding: .2em .8em;
                 text-decoration: none; background: var(--papier); }}
  main a.knopf:hover {{ border-color: var(--marke); }}
  details {{ margin: 1em 0; }}
  summary {{ cursor: pointer; font-weight: 600; }}
  /* Scrollbalken nur, wo die Tabelle wirklich nicht passt (schmale Bildschirme). */
  @media (max-width: 40em) {{ .tabellen {{ overflow-x: auto; }} }}
</style>
</head>
<body>
<header><div class="inner">
  <div>
    <h1>{esc(h1)}</h1>
    <p>{esc(unterzeile)}</p>
    <p class="stand">Stand der Recherche: {stand}</p>
    <nav>{nav}</nav>
  </div>
</div></header>
<main>
{body}
</main>
<footer>BubatzBlick · <a href="{v}">Zur Karte</a> · <a href="{v}stadt/">Alle Städte</a> ·
<a href="{v}erklaerung/">100-Meter-Regel</a> · <a href="{v}zusatzverbote/">Zusatzverbote</a> ·
<a href="{v}land/">Bundesländer</a> · <a href="{v}hilfe/">Hilfe</a> ·
<a href="{v}about.html">Über</a> · <a href="{v}impressum/">Impressum</a></footer>
</body>
</html>
"""


def stand_text(regeln: list[dict]) -> str:
    return monat(max(r["stand"] for r in regeln))


def zusatzverbote(regeln, namen, laender, online):
    bans = [r for r in regeln if r["verbot"] != ["keine"] and r["art"] not in ZUSTAENDIGKEIT]
    ohne = [r for r in regeln if r["verbot"] == ["keine"] and r["art"] not in ZUSTAENDIGKEIT]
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
    inhalt.append(
        "<p>Neben § 5 KCanG gibt es Regeln von Ländern, Städten, Veranstaltern und Hausherren. "
        "Hier stehen die, die wir bei der Recherche zu den Städteseiten belegen konnten, "
        "nach Art geordnet; jede Zeile führt in den Abschnitt der Städteseite, in dem die Regel "
        "erklärt ist. Stadien, Hochschulen und das Landesrecht haben eigene Seiten.</p>"
    )
    stadien = sum(1 for r in bans if r["art"] == "stadion")
    hochschulen = sum(1 for r in bans if r["art"] == "hochschule")
    eigene = [
        f'<a href="../stadion/" class="knopf">Stadien ({stadien}) →</a>',
        f'<a href="../hochschulen/" class="knopf">Hochschulen ({hochschulen}) →</a>',
        '<a href="../land/" class="knopf">Bußgeld und Zuständigkeit je Land →</a>',
    ]
    sprung.append('<a href="#ohne-verbot" class="knopf">Geprüft, ohne Verbot</a>')
    inhalt.append("<p>" + " ".join(eigene) + "</p>")
    inhalt.append("<p>" + " ".join(sprung) + "</p>")
    inhalt += teile
    ohne = [r for r in ohne if r["art"] not in {"stadion", "hochschule"}]
    inhalt.append(
        '<h2 id="ohne-verbot">Geprüft, ohne Cannabisverbot</h2>\n'
        "<p>Diese Satzungen und Ordnungen haben wir gelesen; sie nennen Cannabis nicht oder regeln "
        "nur Alkohol und anderes. Das heißt nicht, dass dort alles erlaubt ist: § 5 KCanG gilt "
        f"weiter.</p>\n<details><summary>{len(ohne)} Einträge anzeigen</summary>\n"
        '<div class="tabellen">' + tabelle(ohne, namen, laender) + "</div></details>"
    )
    return seite(
        "zusatzverbote/",
        "Zusätzliche Verbote: Kirmes, Stadion und mehr",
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


LAND_ARTEN = {"zustaendigkeit": "Zuständigkeit", "bussgeld": "Bußgeld"}
MAX_BUSSGELD = "das Gesetz erlaubt bis zu 30.000 Euro"


def quelle_html(r: dict) -> str:
    host = urlparse(r["quelle"]).hostname or "Quelle"
    return (
        f"Grundlage: {esc(r['rechtsgrundlage'])}. "
        f'Quelle: <a href="{esc(r["quelle"])}" rel="noopener">{esc(host)}</a>, '
        f"Sicherheit {esc(r['sicherheit'])}, Stand {monat(r['stand'])}."
    )


def regel_block(r: dict) -> str:
    unsicher = (
        ' <strong class="unsicher">(unsicher)</strong>' if r["sicherheit"] == "niedrig" else ""
    )
    return (
        f"<h3>{esc(r['titel'])}{unsicher}</h3>\n<p>{esc(r['text'])}</p>\n"
        f'<p class="stand">{quelle_html(r)}</p>'
    )


def landesseite(land, slug, regeln, namen, staedte, hilfe, online):
    fuer = esc("das Saarland" if land == "Saarland" else land)
    im = esc("im Saarland" if land == "Saarland" else f"in {land}")
    mein = [r for r in regeln if r["ort"] == f"land:{slug}"]
    zust = [r for r in mein if r["art"] in ZUSTAENDIGKEIT]
    recht = [r for r in mein if r["art"] not in ZUSTAENDIGKEIT]
    mit = [s for s in staedte if s.get("fertig") and s["land"] == land]
    orte = {s["slug"] for s in mit}
    stadtregeln = [r for r in regeln if r["ort"] in orte and r["verbot"] != ["keine"]]
    body = [
        f"<p>Neben § 5 KCanG, der bundesweit gilt, regeln die Länder, wer Verstöße ahndet, "
        f"mit welchem Betrag, und wo zusätzlich das Rauchen verboten ist. Hier steht, was wir "
        f"für {fuer} belegen konnten.</p>",
        f'<p class="hinweis"><strong>Hinweis:</strong> {esc(HAFTUNG)}</p>',
        '<h2 id="zustaendigkeit-und-bussgeld">Zuständigkeit und Bußgeld</h2>',
    ]
    body += [regel_block(r) for r in sorted(zust, key=lambda r: r["art"], reverse=True)]
    if not any(r["art"] == "bussgeld" or "30.000" in r["text"] for r in zust):
        body.append(
            f"<p>Einen Bußgeldkatalog mit Beträgen konnten wir für {fuer} nicht belegen; "
            f"{MAX_BUSSGELD}.</p>"
        )
    if not zust:
        body.insert(-1, f"<p>Wer zuständig ist, haben wir für {fuer} nicht belegen können.</p>")
    body.append('<h2 id="rauchverbote-und-landesrecht">Rauchverbote und weiteres Landesrecht</h2>')
    if recht:
        body += [regel_block(r) for r in recht]
    else:
        body.append(
            f"<p>Besondere Rauchverbote oder Erlasse für Cannabis {im} haben wir "
            "nicht gefunden. Das heißt nicht, dass es keine gibt.</p>"
        )
    body.append('<h2 id="staedte">Städte mit Seite</h2>')
    if mit:
        liste = "\n".join(
            f'<li><a href="../../stadt/{s["slug"]}">{esc(s["name"])}</a></li>' for s in mit
        )
        body.append(f"<ul>\n{liste}\n</ul>")
        if stadtregeln:
            arten: dict[str, int] = {}
            for r in stadtregeln:
                arten[r["art"]] = arten.get(r["art"], 0) + 1
            teile = ", ".join(f"{n} {ART_NAME[a]}" for a, n in sorted(arten.items()))
            body.append(
                f"<p>In diesen Städten haben wir {len(stadtregeln)} Zusatzregeln gefunden "
                f"({teile}), "
                'zu lesen unter <a href="../../zusatzverbote/">Zusätzliche Verbote</a>.</p>'
            )
    else:
        body.append(f"<p>Für {fuer} gibt es noch keine Städteseite.</p>")
    stelle = hilfe["landesstellen"].get(slug)
    body.append('<h2 id="hilfe">Hilfe im Land</h2>')
    if stelle:
        body.append(
            f"<p>Die Landesstelle für Suchtfragen ist Anlaufstelle und Dachverband der Suchthilfe "
            f'in {esc(land)}: <a href="{esc(stelle)}" rel="noopener">Webseite</a>. '
            'Bundesweite Angebote stehen unter <a href="../../hilfe/">Hilfe</a>.</p>'
        )
    else:
        body.append(
            f"<p>Für {fuer} nennt die Deutsche Hauptstelle für Suchtfragen keine Webseite "
            'der Landesstelle; <a href="../../hilfe/">Hilfe</a> nennt bundesweite Angebote und '
            "das Suchthilfeverzeichnis für Beratungsstellen vor Ort.</p>"
        )
    belegt = len(zust) + len(recht)
    return seite(
        f"land/{slug}/",
        f"Cannabis {im}: Landesrecht",
        f"Landesrecht zum Kiffen {im}: Zuständigkeit, Bußgeld, Rauchverbote und Hilfe. "
        "Mit Quellen, ohne Gewähr.",
        f"Cannabis {im}: Landesrecht",
        f"Bußgelder, Zuständigkeit und Rauchverbote nach Landesrecht {im}.",
        "\n".join(body),
        stand_text(mein) if belegt else stand_text(regeln),
        online,
    )


def landuebersicht(regeln, staedte, online):
    kopf = (
        "<tr><th>Land</th><th>Zuständig</th><th>Bußgeld</th>"
        "<th>Landesrecht</th><th>Städte</th></tr>"
    )
    zeilen = []
    for land, slug in LAENDER.items():
        mein = [r for r in regeln if r["ort"] == f"land:{slug}"]
        z = "ja" if any(r["art"] == "zustaendigkeit" for r in mein) else "nein"
        b = "ja" if any(r["art"] == "bussgeld" for r in mein) else "nein"
        lr = "ja" if any(r["art"] == "landesrecht" for r in mein) else "nein"
        n = sum(1 for s in staedte if s.get("fertig") and s["land"] == land)
        zeilen.append(
            f'<tr><td><a href="{slug}/">{esc(land)}</a></td>'
            f"<td>{z}</td><td>{b}</td><td>{lr}</td><td>{n}</td></tr>"
        )
    stadtstaaten = [s for s in staedte if s.get("fertig") and s["land"] in STADTSTAATEN]
    liste = ", ".join(f'<a href="../stadt/{s["slug"]}">{esc(s["name"])}</a>' for s in stadtstaaten)
    body = [
        "<p>Das Konsumcannabisgesetz gilt bundesweit; wer Verstöße verfolgt, mit welchem Betrag "
        "und welche zusätzlichen Rauchverbote gelten, regeln die Länder. Die Tabelle zeigt, "
        "wofür wir eine Quelle gefunden haben. „Nein“ heißt: nicht als eigener Eintrag; "
        "manche Bußgeldeinträge nennen die zuständige Stelle mit.</p>",
        f'<p class="hinweis"><strong>Hinweis:</strong> {esc(HAFTUNG)}</p>',
        '<div class="tabellen"><table><thead>'
        + kopf
        + "</thead><tbody>\n"
        + "\n".join(zeilen)
        + "\n</tbody></table></div>",
        f"<p>Die Stadtstaaten haben keine eigene Landesseite; ihre Regeln stehen auf der "
        f"Städteseite: {liste}.</p>",
    ]
    return seite(
        "land/",
        "Cannabis in den Bundesländern: Landesrecht",
        "Zuständigkeit, Bußgeld und Rauchverbote nach Landesrecht in den 13 Flächenländern, "
        "mit Quellen. Ohne Gewähr.",
        "Die Bundesländer",
        "Landesrecht zum Cannabiskonsum: Bußgelder, Zuständigkeit, Rauchverbote.",
        "\n".join(body),
        stand_text(regeln),
        online,
    )


def hilfeseite(hilfe, laender, online):
    teile = []
    for a in hilfe["angebot"]:
        zeilen = []
        if a.get("telefon"):
            tel = a["telefon"]
            zeilen.append(f'Telefon: <a href="tel:{tel.replace(" ", "")}">{esc(tel)}</a>')
        if a.get("adresse"):
            zeilen.append(
                f'Im Netz: <a href="{esc(a["adresse"])}" rel="noopener">{esc(a["adresse"])}</a>'
            )
        if a.get("zeiten"):
            zeilen.append(f"Zeiten: {esc(a['zeiten'])}")
        if a.get("kosten"):
            zeilen.append(f"Kosten: {esc(a['kosten'])}")
        zeilen.append(f"Träger: {esc(a['traeger'])}")
        teile.append(
            f'<h3 id="{a["id"]}">{esc(a["name"])}</h3>\n<p>{esc(a["text"])}</p>\n<ul>\n'
            + "\n".join(f"<li>{z}</li>" for z in zeilen)
            + f'\n</ul>\n<p class="stand">Quelle: <a href="{esc(a["quelle"])}" rel="noopener">'
            f"{esc(urlparse(a['quelle']).hostname or '')}</a></p>"
        )
    stellen = hilfe["landesstellen"]
    zeilen = []
    for slug, name in sorted(((s, n) for s, n in laender.items()), key=lambda x: x[1]):
        if slug in stellen:
            zeilen.append(f'<li><a href="{esc(stellen[slug])}" rel="noopener">{esc(name)}</a></li>')
    zeilen += [
        f'<li>{esc(n)}: <a href="{esc(stellen[s])}" rel="noopener">Landesstelle</a></li>'
        for s, n in (("berlin", "Berlin"), ("bremen", "Bremen"), ("hamburg", "Hamburg"))
    ]
    stand = dt.date.fromisoformat(str(hilfe["stand"]))
    body = [
        "<p>Wer weniger oder nichts mehr konsumieren will, oder sich um jemanden sorgt, "
        "findet hier Angebote öffentlicher Stellen. Wir haben jede Nummer und jede Zeit an der "
        "Seite des Trägers gelesen; vor einem Anruf lohnt ein Blick auf die verlinkte Quelle, "
        "denn Zeiten ändern sich.</p>",
        '<p class="hinweis"><strong>In akuter Gefahr</strong> wählen Sie den Notruf 112. '
        "BubatzBlick ist ein privates Projekt, keine Beratungsstelle und keine Rechtsauskunft.</p>",
        '<h2 id="bundesweit">Bundesweite Angebote</h2>',
        *teile,
        '<h2 id="im-land">Landesstellen für Suchtfragen</h2>',
        "<p>Die Landesstellen sind Anlaufstellen und Dachverbände der Suchthilfe in den Ländern. "
        'Die Liste folgt der <a href="'
        + esc(stellen["quelle"])
        + '" rel="noopener">Übersicht der Deutschen Hauptstelle für Suchtfragen</a>; '
        "für das Saarland nennt sie keine Webseite.</p>",
        "<ul>\n" + "\n".join(zeilen) + "\n</ul>",
        '<p>Die Landesseiten verweisen darauf: <a href="../land/">Die Bundesländer</a>.</p>',
    ]
    return seite(
        "hilfe/",
        "Hilfe bei Cannabiskonsum und Rauchstopp",
        "Beratung, Telefon und Rauchentwöhnung bei Cannabiskonsum: bundesweite Angebote "
        "öffentlicher Stellen und Landesstellen für Suchtfragen.",
        "Hilfe bei Cannabiskonsum und Rauchstopp",
        "Beratung, Telefon und Rauchentwöhnung, bundesweit und im Land.",
        "\n".join(body),
        monat(stand),
        online,
    )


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
            "100-Meter-Regel erklärt: Wo Kiffen verboten ist",
            "Wo Kiffen nach § 5 KCanG verboten ist: Sichtweite, 100 Meter, Gebäude, "
            "Fußgängerzone, mit Karten. Einfach erklärt, keine Rechtsauskunft.",
            "Die 100-Meter-Regel erklärt",
            "Wo Kiffen nach § 5 KCanG verboten ist, einfach und mit Bildern.",
            ERKLAERUNG,
            stand_text(regeln),
            on("erklaerung/"),
        )
    staedte = tomllib.loads(STAEDTE.read_text(encoding="utf-8"))["stadt"]
    hilfe = tomllib.loads(HILFE.read_text(encoding="utf-8"))
    if "land/" in cfg:
        o = on("land/")
        out["land/"] = landuebersicht(regeln, staedte, o)
        for land, slug in LAENDER.items():
            out[f"land/{slug}/"] = landesseite(land, slug, regeln, namen, staedte, hilfe, o)
    if "hilfe/" in cfg:
        out["hilfe/"] = hilfeseite(hilfe, laender, on("hilfe/"))
    aktiv = {
        pfad: on(pfad)
        for pfad in (
            "kategorie/",
            "kategorie/spielplatz/",
            "kategorie/schule/",
            "fussgaengerzonen/",
        )
        if pfad in cfg
    }
    if aktiv:
        from build_kategorien import alle as kategorien_alle

        out.update(kategorien_alle(aktiv, seite))
    return out


def main() -> None:
    for pfad, text in alle().items():
        datei, _ = ziel(pfad)
        datei.parent.mkdir(parents=True, exist_ok=True)
        datei.write_text(text, encoding="utf-8")
        print(datei.relative_to(ROOT))


if __name__ == "__main__":
    main()
