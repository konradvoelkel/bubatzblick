"""Quellen aus dem Netz holen, hoeflich: nacheinander und mit Pause je Domain."""

from __future__ import annotations

import http.client
import ipaddress
import socket
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator
from itertools import zip_longest
from typing import IO, Protocol
from urllib.parse import quote, urlsplit

from bubatzpflege.modelle import Abruf

ABSTAND_S = 5.0
ZEITGRENZE_S = 30.0
GROESSE_MAX = 25 * 1024 * 1024
KENNUNG = "Mozilla/5.0 (compatible; linkcheck)"


class Holer(Protocol):
    """Holt eine Adresse; Fehler stehen im Ergebnis, nicht in einer Exception."""

    def __call__(self, url: str) -> Abruf: ...


def reihenfolge(urls: list[str]) -> list[str]:
    """Reihum ueber die Domains, damit selten gewartet werden muss.

    >>> reihenfolge(["https://a/1", "https://a/2", "https://b/1"])
    ['https://a/1', 'https://b/1', 'https://a/2']
    """
    je_domain: dict[str, list[str]] = {}
    for url in urls:
        je_domain.setdefault(urlsplit(url).netloc, []).append(url)
    return [url for runde in zip_longest(*je_domain.values()) for url in runde if url]


def hole_alle(
    urls: list[str],
    holer: Holer,
    uhr: Callable[[], float],
    warte: Callable[[float], None],
) -> Iterator[tuple[str, Abruf]]:
    """Jede Adresse einmal; zwischen zwei Abrufen derselben Domain liegen ABSTAND_S."""
    zuletzt: dict[str, float] = {}
    for url in reihenfolge(urls):
        domain = urlsplit(url).netloc
        if domain in zuletzt and (pause := zuletzt[domain] + ABSTAND_S - uhr()) > 0:
            warte(pause)
        abruf = holer(url)
        zuletzt[domain] = uhr()
        yield url, abruf


def _adressen(host: str) -> list[str]:
    return [str(eintrag[4][0]) for eintrag in socket.getaddrinfo(host, None)]


def erlaubt(url: str, aufloesen: Callable[[str], list[str]] = _adressen) -> bool:
    """Nur http(s) und nur zu oeffentlichen Adressen, nie ins eigene oder ein internes Netz."""
    teile = urlsplit(url)
    if teile.scheme not in ("http", "https") or not teile.hostname:
        return False
    try:
        ziele = aufloesen(teile.hostname)
        return bool(ziele) and all(ipaddress.ip_address(ziel).is_global for ziel in ziele)
    except (OSError, ValueError):
        return False


class _NurWeb(urllib.request.HTTPRedirectHandler):
    """Auch eine Weiterleitung fuehrt nur zu http oder https."""

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: IO[bytes],
        code: int,
        msg: str,
        headers: http.client.HTTPMessage,
        newurl: str,
    ) -> urllib.request.Request | None:
        if not erlaubt(newurl):
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def hole_aus_dem_netz(url: str) -> Abruf:
    """Der echte Holer (nur oeffentliche Webadressen, mit Zeit- und Groessengrenze)."""
    try:
        if not erlaubt(url):
            return Abruf(None, fehler="keine oeffentliche http-Adresse")
        anfrage = urllib.request.Request(
            quote(url, safe=":/?#[]@!$&'()*+,;=%~"),
            headers={"User-Agent": KENNUNG, "Accept-Language": "de"},
        )
        oeffner = urllib.request.build_opener(_NurWeb)
        with oeffner.open(anfrage, timeout=ZEITGRENZE_S) as antwort:
            inhalt = antwort.read(GROESSE_MAX + 1)
            if len(inhalt) > GROESSE_MAX:
                return Abruf(None, fehler="zu gross")
            return Abruf(antwort.status, inhalt, antwort.headers.get("Content-Type", ""))
    except urllib.error.HTTPError as fehler:
        return Abruf(fehler.code)
    except (OSError, http.client.HTTPException, ValueError) as fehler:
        return Abruf(None, fehler=f"{type(fehler).__name__}: {fehler}")
