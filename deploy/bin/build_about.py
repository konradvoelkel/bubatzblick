#!/usr/bin/env -S uv run --with markdown --script
"""viewer/about.md -> viewer/about.html (Ueber-Seite).

Redaktionelle Hinweise (HTML-Kommentar am Anfang, kursive ⚠-Anmerkungen)
werden entfernt, die Platzhalter fuer Datenstand und E-Mail durch JavaScript
gefuellt. Die Liste der Verbotsobjekt-Kategorien wird NICHT von Hand
gepflegt: `[KATEGORIEN AUS tags.json EINBLENDEN]` wird aus genau der Tag-Datei
gerendert, die das Makefile (`TAGS_SPEC`) der Pipeline gibt -- Titel,
Beschreibung und Regelkommentare stehen in der JSON-Datei selbst.
`tests/test_about_tags.py` prueft, dass about.html dazu passt.

Aufruf: deploy/bin/build_about.py  (im Repo-Wurzelverzeichnis)
"""

from __future__ import annotations

import json
import pathlib
import re
import tomllib
from dataclasses import dataclass

ROOT = pathlib.Path(__file__).resolve().parents[2]


def version(cargo_toml: pathlib.Path = ROOT / "rust/Cargo.toml") -> str:
    """Versionsnummer des Projekts; einzige Quelle ist der Cargo-Workspace."""
    with cargo_toml.open("rb") as f:
        return tomllib.load(f)["workspace"]["package"]["version"]


PLACEHOLDER_CATEGORIES = "[KATEGORIEN AUS tags.json EINBLENDEN]"
PLACEHOLDER_TAGS_FILE = "[TAGS-DATEI EINBLENDEN]"
PLACEHOLDER_STAND = "[STAND AUS stand.json EINBLENDEN]"
KCANG = {
    1: "§ 5 Abs. 2 Nr. 1",
    2: "§ 5 Abs. 2 Nr. 2",
    3: "§ 5 Abs. 2 Nr. 3",
    4: "§ 5 Abs. 2 Nr. 4",
    6: "§ 5 Abs. 2 Nr. 6",
}


def tags_spec_path(makefile: pathlib.Path = ROOT / "Makefile") -> pathlib.Path:
    """Die Tag-Datei, die `make` tatsaechlich benutzt (`TAGS_SPEC := ...`)."""
    m = re.search(r"^TAGS_SPEC\s*:=\s*(\S+)", makefile.read_text(encoding="utf-8"), re.M)
    if not m:
        raise SystemExit("TAGS_SPEC nicht im Makefile gefunden")
    return ROOT / m.group(1)


def load_spec(path: pathlib.Path | None = None) -> tuple[pathlib.Path, dict]:
    path = path or tags_spec_path()
    return path, json.loads(path.read_text(encoding="utf-8"))


def _rule_md(rule: dict) -> str:
    values = " | ".join(rule["values"])  # mit Leerzeichen: lange Listen brechen an den Trennern um
    text = f"`{rule['key']}={values}`"
    if rule.get("split"):
        text += " (auch als Teil einer Liste)"
    if rule.get("comment"):
        text += f" — {rule['comment']}"
    return text


def render_categories(spec: dict) -> str:
    """Markdown-Liste der Kategorien in Gesetzesreihenfolge, dann Dateireihenfolge."""
    cats = list(spec["categories"].items())
    cats.sort(key=lambda kv: kv[1].get("kcang_nr", 99))
    out: list[str] = []
    for name, c in cats:
        nr = KCANG.get(c.get("kcang_nr"), "")
        head = f"- **{c['title']}**" + (f" ({nr})" if nr else "") + f" — {c['description']}"
        out.append(head)
        out.extend(f"    - {_rule_md(rule)}" for rule in c["osm_tags"])
        out.extend(f"    - {nm['comment']}" for nm in c.get("name_match", []))
        out.extend(f"    - Ausgenommen: {ex['comment']}" for ex in c.get("exclude", []))
        out.extend(f"    - Zugang: {po['comment']}" for po in c.get("public_only", []))
        out.append(f"    - Kategorie im Kartenpopup: `{name}`")
    return "\n".join(out)


def build(src_md: str, spec_path: pathlib.Path, spec: dict, alle: bool = True) -> str:
    """Markdown mit Platzhaltern -> Markdown, wie es die Seite zeigt."""
    src = re.sub(r"<!--.*?-->\s*", "", src_md, count=1, flags=re.S)  # Redaktionskommentar
    src = re.sub(r"\s*⚠\s*\*.*?\*", "", src, flags=re.S)  # ⚠ *Anmerkung*
    if PLACEHOLDER_CATEGORIES in src_md:
        src = src.replace(PLACEHOLDER_CATEGORIES, render_categories(spec))
    elif alle:
        raise SystemExit(f"{PLACEHOLDER_CATEGORIES} fehlt in about.md")
    src = src.replace(
        PLACEHOLDER_TAGS_FILE,
        f"`{spec_path.relative_to(ROOT).as_posix()}` (Version {spec['version']})",
    )
    src = src.replace(PLACEHOLDER_STAND, '<span id="stand">wird geladen</span>')
    return src.replace(
        "kontakt [at] bubatzblick [punkt] de",
        # Ohne JavaScript bleibt die entstellte, aber lesbare Form stehen (vorher
        # "(JavaScript nötig)"); about.js ersetzt sie durch den mailto-Link.
        '<span id="mail">kontakt [at] bubatzblick [punkt] de</span>',
    )


# Titel und Beschreibung der Ueber-Seite, eigenstaendig statt von der Karte kopiert: die Seite
# beantwortet die Rechtsfrage (was heisst Sichtweite, warum 100 m nur die Obergrenze sind), und
# eine Suchmaschine liest Titel und Beschreibung vor der Ueberschrift. Die sichtbare Ueberschrift
# bleibt die H1 aus about.md. tests/test_og_tags.py haelt beides von der Karte verschieden und kurz.
TITLE = "Sichtweite nach § 5 KCanG: wie BubatzBlick rechnet"
DESCRIPTION = (
    "Was Sichtweite in § 5 KCanG heißt, warum 100 m nur die Obergrenze sind und wie BubatzBlick "
    "die Verbotszonen berechnet: Gesetzestext, Grenzen, Fragen."
)

# Markenfarbe des Projekts: oklch(0.52 0.12 150) = #287c42.
# Abgeleitet, nicht erfunden -- Hover oklch(0.44 0.12 150) = #03642b (Weiss darauf 7,3:1),
# heller Grund oklch(0.95 0.03 150) = #e1f5e4. Nicht das Zonenrot: das ist die
# Datenfarbe der Karte und ausdruecklich KEINE Markenfarbe.
STYLE = """
  /* Farben nur als Tokens, wie auf der Kartenseite (viewer/index.html). */
  :root { color-scheme: light;
          --marke: #287c42; --marke-dunkel: #03642b; --marke-hell: #e1f5e4;
          --text: #222; --text-schwach: #555; --text-leise: #666;
          --grund: #fff; --papier: #f2efe9; --code: #f3f3f3;
          --linie: #ddd; --linie-hell: #eee; --linie-tabelle: #e5e5e5; }
  body { margin: 0; font: 1rem/1.55 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
         color: var(--text); background: var(--papier); overflow-wrap: break-word; }
  header { background: var(--grund); border-bottom: 1px solid var(--linie); }
  header .inner { max-width: 42em; margin: 0 auto; padding: 24px 20px 12px; display: flex;
                  gap: 24px; align-items: center; flex-wrap: wrap; }
  header img { width: 200px; height: 200px; flex: none; }
  /* Darf bis 20em schrumpfen, bevor es unter das Bild umbricht: bei 42em Spalte
     stehen Bild und Titel so weiter nebeneinander, auf dem Telefon untereinander. */
  header .inner > div { flex: 1 1 20em; }
  header h1 { font-size: 1.9em; line-height: 1.2; margin: 0 0 8px; color: var(--marke); }
  header p { margin: 0 0 8px; color: var(--text-schwach); }
  /* Nur im Kopf: ein blosses "nav a" machte auch Links mitten im Satz zu Kloetzen. */
  header nav a { display: inline-block; padding: 6px 12px; border-radius: 6px;
                 background: var(--marke); color: var(--grund); text-decoration: none;
                 font-weight: 600; }
  header nav a:hover { background: var(--marke-dunkel); }
  main { max-width: 42em; margin: 0 auto; padding: 8px 20px 60px; background: var(--grund); }
  main h2 { margin-top: 2em; padding-top: .5em; border-top: 1px solid var(--linie-hell); }
  main h3 { margin-top: 1.5em; }
  h1, h2, h3 { text-wrap: balance; }
  blockquote { margin: 1em 0; padding: .6em 1em; border-inline-start: 4px solid var(--marke);
               background: var(--marke-hell); }
  blockquote ol { padding-inline-start: 1.4em; }
  /* Zitat mit Quelle: die Quelle gehoert zum Zitat (figcaption), nicht in den Fliesstext. */
  figure { margin: 1em 0; }
  figure blockquote { margin: 0; }
  figcaption { margin-top: .4em; font-size: .9em; color: var(--text-schwach); }
  table { border-collapse: collapse; width: 100%; }
  th, td { text-align: start; padding: 6px 10px; border-bottom: 1px solid var(--linie-tabelle);
           vertical-align: top; overflow-wrap: anywhere; }
  th { overflow-wrap: normal; }
  code { font-size: .9em; background: var(--code); padding: 1px 4px; border-radius: 3px;
         overflow-wrap: anywhere; }
  pre { overflow-x: auto; background: var(--code); padding: 10px; border-radius: 6px; }
  a { color: var(--marke); }
  footer { max-width: 42em; margin: 0 auto; padding: 16px 20px; color: var(--text-leise);
           font-size: .9em; }
"""

# Eigene Datei viewer/about.js (kein Inline-Skript: CSP script-src 'self'). Sie laeuft auf der
# Ueber-Seite und den drei abgespaltenen Seiten (Technik, Datenschutz, Impressum); was eine Seite
# nicht hat, uebergeht sie. UMGEZOGEN wird unten als JSON eingesetzt.
SCRIPT_VORLAGE = """// Von deploy/bin/build_about.py erzeugt -- nicht von Hand aendern.
(async () => {
  // Alte Anker der Ueber-Seite, die jetzt auf einer eigenen Seite stehen. Nur auf der
  // Ueber-Seite selbst (body[data-seite=ueber]) und nur, wenn der Anker dort fehlt.
  const umzug = __UMZUG__;
  if (document.body.dataset.seite === "ueber") {
    const anker = decodeURIComponent(location.hash.slice(1));
    if (anker && umzug[anker] && !document.getElementById(anker)) {
      location.replace(umzug[anker]);
      return;
    }
  }
  const cfg = Object.assign({ stand: "stand.json" }, window.BUBATZ_CONFIG || {});
  const el = document.getElementById("stand");
  if (el) {
    try { const r = await fetch(cfg.stand); const j = await r.json();
      el.textContent = (j.pbf_timestamp || "").slice(0, 10)
        + " (veröffentlicht " + (j.published || "").slice(0, 10) + ")"; }
    catch (e) { el.textContent = "unbekannt"; }
  }
  // Der Ausschnitt reist als #karte=<hash> mit und geht so zurueck: vorher
  // stand man nach "Zur Karte" wieder im Anfangsausschnitt. Im Fragment, nie in
  // der Query: das Fragment schickt der Browser nicht an den Server.
  const karte = new URLSearchParams(location.hash.slice(1)).get("karte");
  if (karte) {
    for (const a of document.querySelectorAll("a.zur-karte")) {
      a.href = a.getAttribute("href").split("#")[0] + "#" + karte;
    }
  }
  const m = document.getElementById("mail"), u = "kontakt",
        d = ["bubatzblick", "de"].join(".");
  if (m) {
    const a = document.createElement("a"); a.href = "mailto:" + u + "@" + d;
    a.textContent = u + "@" + d; m.replaceWith(a);
  }
})();
"""

# Beschreibung der Teilerkarte img/og.png (deploy/img/og.py); dieselbe Zeile steht in
# viewer/index.html, tests/test_og_tags.py haelt beide gleich.
OG_ALT = (
    "Vorschaukarte: ein Spielplatz, dessen rote Sichtweitenzone zwischen den Häuserblöcken "
    "die Form eines Hanfblatts hat, daneben der Schriftzug BubatzBlick – Bubatzkarte 2.0, "
    "wo Kiffen in Sichtweite verboten ist"
)

ALT = (
    "Schematische Karte: ein Spielplatz in der Mitte, die rote Sichtweitenzone zwischen "
    "den Häuserblöcken hat die Form eines Hanfblatts"
)


@dataclass(frozen=True)
class Seite:
    """Eine aus Markdown erzeugte Seite: die Ueber-Seite oder eine ihrer Abspaltungen."""

    quelle: str  # Markdown-Quelle, relativ zum Repo
    ziel: str  # Datei unter viewer/
    kanonisch: str | None  # Pfad fuer canonical/og:url; None = kein canonical (noindex)
    titel: str  # <title>
    beschreibung: str
    unterzeile: str
    robots: str | None = None  # None = indexierbar

    @property
    def vorsatz(self) -> str:
        """Relativer Vorsatz zu viewer/ ("" fuer about.html, "../" fuer <pfad>/index.html)."""
        return "../" * self.ziel.count("/")


ABOUT = Seite(
    quelle="viewer/about.md",
    ziel="about.html",
    kanonisch="about.html",
    titel=TITLE,
    beschreibung=DESCRIPTION,
    unterzeile="Konsumverbot in Sichtweite nach § 5 Abs. 2 KCanG, berechnet aus OpenStreetMap.",
)
TECHNIK = Seite(
    quelle="seiten/technik.md",
    ziel="technik/index.html",
    kanonisch="technik/",
    titel="Technik: wie BubatzBlick die Verbotszonen berechnet",
    beschreibung=(
        "Verfahren, Zahlen und Betrieb: wie BubatzBlick aus OpenStreetMap die Sichtweitenzonen "
        "nach § 5 KCanG rechnet, mit Rechenzeiten und Zonenfläche je Land."
    ),
    unterzeile="Rechnung, Zahlen und Betrieb: wie die Zonen aus OpenStreetMap entstehen.",
)
DATENSCHUTZ = Seite(
    quelle="seiten/datenschutz.md",
    ziel="datenschutz/index.html",
    kanonisch=None,
    titel="Datenschutz | BubatzBlick",
    beschreibung="Was der Server von BubatzBlick protokolliert, wozu und wie lange.",
    unterzeile="Was die Seite protokolliert, wozu, und wie lange.",
    robots="noindex, nofollow, noai, noimageai",
)
IMPRESSUM = Seite(
    quelle="seiten/impressum.md",
    ziel="impressum/index.html",
    kanonisch=None,
    titel="Impressum und Kontakt | BubatzBlick",
    beschreibung="Wer BubatzBlick betreibt und wie man den Betreiber erreicht.",
    unterzeile="Wer diese Seite betreibt und wie man ihn erreicht.",
    robots="noindex, nofollow, noai, noimageai",
)
SEITEN = (ABOUT, TECHNIK, DATENSCHUTZ, IMPRESSUM)

# Alte Anker der Ueber-Seite, die auf eine eigene Seite gewandert sind. about.js leitet sie weiter
# (ein Anker erreicht den Server nie, eine Weiterleitung dort ist nicht moeglich).
UMGEZOGEN = {
    "wie-die-zonen-berechnet-werden": "technik/#wie-die-zonen-berechnet-werden",
    "fur-informatikerinnen-und-informatiker-die-algorithmen": (
        "technik/#fur-informatikerinnen-und-informatiker-die-algorithmen"
    ),
    "zahlen": "technik/#zahlen",
    "zonenflache-je-bundesland": "technik/#zonenflache-je-bundesland",
    "datenschutz": "datenschutz/",
    "was-der-eigene-server-protokolliert": "datenschutz/#was-der-eigene-server-protokolliert",
    "kontakt-und-impressum": "impressum/",
}
SCRIPT = SCRIPT_VORLAGE.replace("__UMZUG__", json.dumps(UMGEZOGEN, indent=2))


def page(body: str, title: str, s: Seite = ABOUT) -> str:
    v = s.vorsatz
    karte = v or "./"
    if s.kanonisch is not None:
        url = f"__SITE_URL__/{s.kanonisch}"
        kopf_url = (
            f'<link rel="canonical" href="{url}">\n'
            '<meta property="og:type" content="website">\n'
            '<meta property="og:site_name" content="BubatzBlick">\n'
            '<meta property="og:locale" content="de_DE">\n'
            f'<meta property="og:url" content="{url}">\n'
            f'<meta property="og:title" content="{s.titel}">\n'
            f'<meta property="og:description" content="{s.beschreibung}">\n'
            '<meta property="og:image" content="__SITE_URL__/img/og.png">\n'
            '<meta property="og:image:type" content="image/png">\n'
            '<meta property="og:image:width" content="1200">'
            '<meta property="og:image:height" content="630">\n'
            f'<meta property="og:image:alt" content="{OG_ALT}">\n'
            '<meta name="twitter:card" content="summary_large_image">\n'
        )
    else:
        kopf_url = ""
    koerper = ' data-seite="ueber"' if s is ABOUT else ""
    robots = f'<meta name="robots" content="{s.robots}">\n' if s.robots else ""
    bild = (
        f'<img src="{v}img/sichtfeld-blatt.svg" width="200" height="200" alt="{ALT}">\n  '
        if s is ABOUT
        else ""
    )
    return f"""<!doctype html>
<!-- Erzeugt aus {s.quelle} durch deploy/bin/build_about.py (`make about`).
     Nicht von Hand aendern: die CI prueft, dass ein Neubau kein Diff ergibt. -->
<html lang="de">
<head>
<meta charset="utf-8">
<title>{s.titel}</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
{robots}<meta name="description" content="{s.beschreibung}">
{kopf_url}<link rel="icon" href="{v}img/favicon.svg" type="image/svg+xml">
<link rel="icon" href="{v}img/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="{v}img/apple-touch-icon.png">
<style>{STYLE}</style>
</head>
<body{koerper}>
<header><div class="inner">
  {bild}<div>
    <h1>{title}</h1>
    <p>{s.unterzeile}</p>
    <nav><a href="{karte}" class="zur-karte"><span aria-hidden="true">←</span> Zur Karte</a></nav>
  </div>
</div></header>
<main>
{body}
</main>
<footer>BubatzBlick \u2013 Bubatzkarte 2.0 · Version {version()} ·
Daten © OpenStreetMap-Mitwirkende (ODbL) · <a href="{karte}" class="zur-karte">Zur Karte</a> ·
<a href="{v}about.html">Über</a> · <a href="{v}stadt/">Städte</a> ·
<a href="{v}erklaerung/">100-Meter-Regel</a> · <a href="{v}zusatzverbote/">Zusatzverbote</a> ·
<a href="{v}land/">Bundesländer</a> · <a href="{v}hilfe/">Hilfe</a> ·
<a href="{v}technik/">Technik</a> · <a href="{v}datenschutz/">Datenschutz</a> ·
<a href="{v}impressum/">Impressum</a></footer>
<script src="{v}config.js"></script>
<script src="{v}about.js"></script>
</body>
</html>
"""


def zitate_als_figur(body: str) -> str:
    """Ein Zitat, auf das ein Absatz "Quelle: ..." mit Link folgt, wird eine <figure>:
    die Quelle steht in <figcaption>, ihr Link zusaetzlich als cite-Attribut am
    <blockquote>. Markdown kennt beides nicht."""
    muster = re.compile(
        r"<blockquote>\n((?:(?!</?blockquote>).)*)</blockquote>\n<p>(Quelle: (?:(?!</p>).)*)</p>",
        re.S,
    )

    def ersetze(m: re.Match[str]) -> str:
        link = re.search(r'href="([^"]+)"', m.group(2))
        if not link:
            return m.group(0)
        return (
            f'<figure>\n<blockquote cite="{link.group(1)}">\n{m.group(1)}</blockquote>\n'
            f"<figcaption>{m.group(2)}</figcaption>\n</figure>"
        )

    return muster.sub(ersetze, body)


def main() -> None:
    import markdown

    spec_path, spec = load_spec()
    for s in SEITEN:
        quelle = (ROOT / s.quelle).read_text(encoding="utf-8")
        src = build(quelle, spec_path, spec, alle=s is ABOUT)
        body = markdown.markdown(src, extensions=["tables", "footnotes", "sane_lists", "toc"])
        # Die H1 wandert in den Kopf der Vorlage; toc gibt ihr eine id, die entfaellt mit.
        m = re.search(r"<h1(?: id=\"[^\"]*\")?>(.*?)</h1>", body)
        if not m:
            raise SystemExit(f"{s.quelle} ohne H1")
        body = zitate_als_figur(body.replace(m.group(0), "", 1))
        out = ROOT / "viewer" / s.ziel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page(body, m.group(1), s), encoding="utf-8")
        print(out.relative_to(ROOT))
    (ROOT / "viewer/about.js").write_text(SCRIPT, encoding="utf-8")


if __name__ == "__main__":
    main()
