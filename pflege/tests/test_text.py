from __future__ import annotations

import io

import pytest
from pypdf import PdfWriter

from bubatzpflege.text import TextFehler, text_aus


def test_html_ohne_skripte_und_rahmen() -> None:
    seite = b"""<html><head><title>T</title><style>p{}</style></head><body>
    <nav><ul><li>Menue</li></ul></nav><script>var token = 1;</script>
    <main><h1>Verordnung</h1><p>Gilt   bis
    <b>Ende</b> 2028.</p></main><footer>Stand heute</footer></body></html>"""
    assert text_aus(seite, "text/html") == "T\nVerordnung\nGilt bis Ende 2028."


def test_zeichensatz_aus_der_seite() -> None:
    seite = '<meta charset="iso-8859-1"><p>Straße</p>'.encode("iso-8859-1")
    assert text_aus(seite, "text/html") == "Straße"


def test_nicht_geschlossenes_rahmenelement_im_inneren() -> None:
    assert text_aus(b"<nav><form>x</nav><p>Text</p>", "text/html") == "Text"


def test_pdf_ohne_text_ist_ein_fehler() -> None:
    puffer = io.BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    writer.write(puffer)
    with pytest.raises(TextFehler):
        text_aus(puffer.getvalue(), "application/pdf")


@pytest.mark.parametrize(
    ("inhalt", "typ"),
    [
        (b"%PDF-1.7 kaputt", "application/pdf"),
        (b"<html><script>app()</script></html>", "text/html"),
        (b"", "text/html"),
        (b"\x89PNG", "image/png"),
    ],
)
def test_unlesbares_ist_ein_fehler(inhalt: bytes, typ: str) -> None:
    with pytest.raises(TextFehler):
        text_aus(inhalt, typ)


def test_pdf_wird_am_inhalt_erkannt() -> None:
    with pytest.raises(TextFehler, match="PDF"):
        text_aus(b"%PDF-1.7 kaputt", "application/octet-stream")


def test_json_wird_zeilenweise_und_mit_festen_schluesseln() -> None:
    eins = text_aus(b'{"b": 2, "a": "\\u00e4"}', "application/json")
    assert eins == text_aus(b'{"a":"\\u00e4","b":2}', "application/geo+json")
    assert eins.splitlines() == ["{", '"a": "ä",', '"b": 2', "}"]


def test_kaputtes_json_bleibt_wie_es_ist() -> None:
    assert text_aus(b"{halb", "application/json") == "{halb"
