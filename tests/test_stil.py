"""Knopfstil nur dort, wo ein Knopf gemeint ist."""

import re
from pathlib import Path

VIEWER = Path(__file__).resolve().parent.parent / "viewer"


def test_kein_globaler_stil_auf_nav_links() -> None:
    """Ein Selektor "nav a" ohne Bereich faerbte auch die Links der Nachbarstaedte, die mitten
    im Satz stehen."""
    treffer = [
        str(seite.relative_to(VIEWER))
        for seite in VIEWER.rglob("*.html")
        for stil in re.findall(r"<style>(.*?)</style>", seite.read_text(encoding="utf-8"), re.S)
        if re.search(r"(?:^|[{},])\s*nav a\b", re.sub(r"/\*.*?\*/", "", stil, flags=re.S))
    ]
    assert not treffer
