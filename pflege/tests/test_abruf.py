from __future__ import annotations

import pytest

from bubatzpflege.abruf import ABSTAND_S, erlaubt, hole_alle, hole_aus_dem_netz, reihenfolge
from bubatzpflege.modelle import Abruf


def test_reihum_ueber_die_domains() -> None:
    urls = ["https://a.de/1", "https://a.de/2", "https://b.de/1"]
    assert reihenfolge(urls) == ["https://a.de/1", "https://b.de/1", "https://a.de/2"]


def test_wartet_nur_vor_derselben_domain() -> None:
    zeit = [100.0]
    pausen: list[float] = []

    def warte(sekunden: float) -> None:
        pausen.append(sekunden)
        zeit[0] += sekunden

    def holer(url: str) -> Abruf:
        zeit[0] += 1.0
        return Abruf(200, url.encode())

    urls = ["https://a.de/1", "https://a.de/2", "https://b.de/1"]
    ergebnis = dict(hole_alle(urls, holer, lambda: zeit[0], warte))
    assert set(ergebnis) == set(urls)
    # zwischen den beiden a.de lag eine Sekunde fuer b.de
    assert pausen == [ABSTAND_S - 1.0]


@pytest.mark.parametrize("url", ["file:///etc/passwd", "ftp://example.org/x", "https://", "x"])
def test_nur_http_und_https(url: str) -> None:
    abruf = hole_aus_dem_netz(url)
    assert abruf.status is None and abruf.fehler


@pytest.mark.parametrize(
    ("adresse", "offen"),
    [
        ("93.184.215.14", True),
        ("127.0.0.1", False),
        ("10.0.0.7", False),
        ("169.254.169.254", False),
        ("192.168.1.1", False),
        ("::1", False),
        ("fd00::1", False),
    ],
)
def test_nur_oeffentliche_ziele(adresse: str, offen: bool) -> None:
    assert erlaubt("https://irgendwas.example/", lambda host: [adresse]) is offen


def test_ein_privates_unter_mehreren_zielen_sperrt() -> None:
    assert not erlaubt("https://x.example/", lambda host: ["93.184.215.14", "127.0.0.1"])


def test_nicht_aufloesbar_ist_gesperrt() -> None:
    def kaputt(host: str) -> list[str]:
        raise OSError("unbekannt")

    assert not erlaubt("https://x.example/", kaputt)
