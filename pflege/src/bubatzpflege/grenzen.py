"""Was an Inhaltsdateien niemals dazukommen darf; fuer die Werkzeuge und fuer das Tor."""

from __future__ import annotations

import re

# In config/*.toml darf sich nur das aendern; Zonen, Namen und Geometrie bleiben.
CONFIG_FREI = frozenset(
    {"gueltig_ab", "gueltig_bis", "rechtsgrundlage", "quelle", "karte", "zeit", "hinweis"}
)
DATUMSZEILE = re.compile(r"(?m)^[ \t]*(?:stand|recherche)[ \t]*=.*$")

# Die Staedteseiten werden mit attr_list und md_in_html gebaut: HTML geht durch, und eine
# Klammer wie {: onclick=...} setzt Attribute. {{name}} ist dagegen ein Platzhalter fuer Zahlen.
_ZAEHLBAR = (
    ("HTML", re.compile(r"<[A-Za-z!/]")),
    ("Bild", re.compile(r"!\[")),
    ("Attributliste", re.compile(r"(?<!\{)\{(?!\{)")),
    ("ausfuehrbare Adresse", re.compile(r"(?i)(?:javascript|vbscript|data):")),
)
_LINKZIEL = re.compile(r"\]\(\s*([^)\s]*)|(?m:^[ \t]*\[[^\]]+\]:[ \t]*(\S+))")


def neues_markup(alt: str, neu: str) -> str:
    """Der erste Grund, aus dem `neu` gegenueber `alt` nicht durchgeht, sonst leer.

    >>> neues_markup("a", "a <b>")
    'Kein neues HTML'
    >>> neues_markup("<br> a", "<br> b")
    ''
    """
    for name, muster in _ZAEHLBAR:
        if len(muster.findall(neu)) > len(muster.findall(alt)):
            return f"Kein neues {name}" if name == "HTML" else f"Neu und nicht erlaubt: {name}"
    bisher = {a or b for a, b in _LINKZIEL.findall(alt)}
    for ziel in sorted({a or b for a, b in _LINKZIEL.findall(neu)} - bisher):
        if not ziel.startswith(("https://", "http://", "#")):
            return f"Neues Linkziel ist keine vollstaendige Webadresse: {ziel[:80]}"
    return ""


def ohne_freie(wert: object) -> object:
    """Eine TOML-Struktur ohne die Felder, die sich aendern duerfen."""
    if isinstance(wert, dict):
        return {k: ohne_freie(v) for k, v in wert.items() if k not in CONFIG_FREI}
    if isinstance(wert, list):
        return [ohne_freie(v) for v in wert]
    return wert
