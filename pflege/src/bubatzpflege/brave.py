"""Die Brave Web Search API. Antworten werden nirgends abgelegt oder protokolliert."""

from __future__ import annotations

import http.client
import re
import urllib.error
import urllib.request
from html import unescape
from typing import IO
from urllib.parse import urlencode

from pydantic import BaseModel, ValidationError

from bubatzpflege.modelle import Treffer
from bubatzpflege.suche import SuchFehler

ADRESSE = "https://api.search.brave.com/res/v1/web/search"
ZEITGRENZE_S = 30.0
_GROESSE_MAX = 2 * 1024 * 1024


class _Ergebnis(BaseModel):
    url: str
    title: str = ""
    description: str = ""


class _Web(BaseModel):
    results: list[_Ergebnis] = []


class _Antwort(BaseModel):
    web: _Web = _Web()


class _Nirgendwohin(urllib.request.HTTPRedirectHandler):
    """Der Schluessel geht an keine andere Adresse."""

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: IO[bytes],
        code: int,
        msg: str,
        headers: http.client.HTTPMessage,
        newurl: str,
    ) -> None:
        return None


def _klartext(text: str) -> str:
    return unescape(re.sub(r"<[^>]*>", "", text))


def treffer_aus(inhalt: bytes) -> list[Treffer]:
    """Die Webtreffer einer Antwort. Raises SuchFehler."""
    try:
        antwort = _Antwort.model_validate_json(inhalt)
    except ValidationError:
        raise SuchFehler("Antwort nicht lesbar") from None  # ohne den Inhalt
    return [
        Treffer(r.url, _klartext(r.title), _klartext(r.description))
        for r in antwort.web.results
        if r.url.startswith(("https://", "http://"))
    ]


def frage_brave(frage: str, spanne: str, schluessel: str) -> list[Treffer]:
    """Eine Suche auf deutschen Seiten im Zeitraum `spanne`. Raises SuchFehler."""
    parameter = urlencode(
        {"q": frage, "freshness": spanne, "country": "DE", "search_lang": "de", "count": 10}
    )
    anfrage = urllib.request.Request(
        f"{ADRESSE}?{parameter}",
        headers={"X-Subscription-Token": schluessel, "Accept": "application/json"},
    )
    try:
        oeffner = urllib.request.build_opener(_Nirgendwohin)
        with oeffner.open(anfrage, timeout=ZEITGRENZE_S) as antwort:
            return treffer_aus(antwort.read(_GROESSE_MAX))
    except urllib.error.HTTPError as fehler:
        raise SuchFehler(f"HTTP {fehler.code}") from None
    except (OSError, http.client.HTTPException) as fehler:
        raise SuchFehler(type(fehler).__name__) from None
