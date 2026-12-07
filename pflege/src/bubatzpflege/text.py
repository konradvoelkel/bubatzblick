"""Vergleichbaren Text aus HTML und PDF ziehen."""

from __future__ import annotations

import io
import json
import logging
import re
from html.parser import HTMLParser
from urllib.parse import urldefrag, urljoin

from pypdf import PdfReader

# Ohne `header` und `form`: manche Stadtportale legen Ueberschrift oder die ganze Seite hinein.
_AUSLASSEN = frozenset({"script", "style", "noscript", "svg", "nav", "footer", "aside", "template"})
_BLOCK_TAGS = """address article blockquote br caption dd div dl dt figcaption h1 h2 h3 h4 h5 h6
header hr li main ol p pre section table td th title tr ul"""
_BLOCK = frozenset(_BLOCK_TAGS.split())
_ZEICHENSATZ = re.compile(rb"""charset\s*=\s*["']?([A-Za-z0-9_-]+)""")

logging.getLogger("pypdf").setLevel(logging.ERROR)


class TextFehler(Exception):
    """Der Inhalt laesst sich nicht als Text lesen."""


def text_aus(inhalt: bytes, inhaltstyp: str) -> str:
    """Normalisierter Text: eine Zeile je Absatz, ohne Leerzeilen. Raises TextFehler."""
    typ = inhaltstyp.split(";")[0].strip().lower()
    if inhalt.startswith(b"%PDF"):
        roh = _aus_pdf(inhalt)
    elif "html" in typ:
        roh = _aus_html(_dekodiert(inhalt, inhaltstyp))
    elif typ.endswith("json"):
        roh = _aus_json(_dekodiert(inhalt, inhaltstyp))
    elif typ.startswith("text/") or typ.endswith("xml"):
        roh = _dekodiert(inhalt, inhaltstyp)
    else:
        raise TextFehler(f"Inhaltstyp {typ or 'unbekannt'}")
    zeilen = (" ".join(zeile.split()) for zeile in roh.split("\n"))
    text = "\n".join(zeile for zeile in zeilen if zeile)
    if not text:
        raise TextFehler("PDF ohne Text" if inhalt.startswith(b"%PDF") else "kein Text")
    return text


def _dekodiert(inhalt: bytes, inhaltstyp: str) -> str:
    treffer = _ZEICHENSATZ.search(inhaltstyp.encode()) or _ZEICHENSATZ.search(inhalt[:4096])
    zeichensatz = treffer.group(1).decode() if treffer else "utf-8"
    try:
        return inhalt.decode(zeichensatz, errors="replace")
    except LookupError:
        return inhalt.decode("utf-8", errors="replace")


def _aus_json(roh: str) -> str:
    # Ein Wert je Zeile: sonst ist die ganze Antwort eine Zeile und der Diff sagt nichts.
    try:
        return json.dumps(json.loads(roh), indent=1, sort_keys=True, ensure_ascii=False)
    except (ValueError, RecursionError):
        return roh


def _aus_pdf(inhalt: bytes) -> str:
    try:
        return "\n".join(seite.extract_text() for seite in PdfReader(io.BytesIO(inhalt)).pages)
    except Exception as fehler:  # pypdf wirft bei kaputten Dateien sehr Verschiedenes
        raise TextFehler(f"PDF nicht lesbar: {fehler}") from fehler


class _Sammler(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.teile: list[str] = []
        self.ausgelassen: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _AUSLASSEN:
            self.ausgelassen.append(tag)
        elif tag in _BLOCK:
            self.teile.append("\n")

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _BLOCK:
            self.teile.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in self.ausgelassen:
            while self.ausgelassen.pop() != tag:
                pass
        elif tag in _BLOCK:
            self.teile.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.ausgelassen:
            # Zeilenumbrueche im Quelltext trennen keine Absaetze.
            self.teile.append(re.sub(r"\s+", " ", data))


def _aus_html(seite: str) -> str:
    sammler = _Sammler()
    sammler.feed(seite)
    sammler.close()
    return "".join(sammler.teile)


class _Verweise(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ziele: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.ziele += [wert for name, wert in attrs if name == "href" and wert]


def links_in(inhalt: bytes, inhaltstyp: str, basis: str) -> list[str]:
    """Die http-Ziele der Links einer HTML-Seite, ohne Sprungmarken."""
    if "html" not in inhaltstyp.lower():
        return []
    sammler = _Verweise()
    sammler.feed(_dekodiert(inhalt, inhaltstyp))
    sammler.close()
    ziele = (urldefrag(urljoin(basis, ziel.strip())).url for ziel in sammler.ziele)
    return [ziel for ziel in ziele if ziel.startswith(("http://", "https://"))]
