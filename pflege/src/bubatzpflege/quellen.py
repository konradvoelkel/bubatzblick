"""Quell-URLs aus den Inhaltsdateien lesen."""

from __future__ import annotations

import re
from collections.abc import Mapping
from urllib.parse import urlsplit

from bubatzpflege.modelle import Quelle

EIGENE_DOMAIN = "bubatzblick.de"
_ADRESSE = re.compile(r"""https?://[^\s"'<>\]`]+""")


def urls_in(text: str) -> list[str]:
    """Alle http(s)-Adressen eines Textes, ohne Satzzeichen und fremde Klammern.

    >>> urls_in("(siehe https://example.org/a_(b)).")
    ['https://example.org/a_(b)']
    """
    return [_gestutzt(treffer) for treffer in _ADRESSE.findall(text)]


def _gestutzt(url: str) -> str:
    # Eine Klammer, die in der Adresse nie aufging, beendet sie (Markdown-Link).
    offen = 0
    for stelle, zeichen in enumerate(url):
        offen += (zeichen == "(") - (zeichen == ")")
        if offen < 0:
            url = url[:stelle]
            break
    return url.rstrip(".,;:*")


def _eigene(url: str) -> bool:
    host = urlsplit(url).hostname or ""
    return host == EIGENE_DOMAIN or host.endswith("." + EIGENE_DOMAIN)


def sammle(dateien: Mapping[str, str]) -> list[Quelle]:
    """Aus {Dateiname: Inhalt} je Adresse eine Quelle, sortiert; eigene Seiten fehlen."""
    fundstellen: dict[str, set[str]] = {}
    for name, inhalt in dateien.items():
        for url in urls_in(inhalt):
            if not _eigene(url):
                fundstellen.setdefault(url, set()).add(name)
    return [Quelle(url, tuple(sorted(namen))) for url, namen in sorted(fundstellen.items())]
