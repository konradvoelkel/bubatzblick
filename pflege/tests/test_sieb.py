from __future__ import annotations

import datetime as dt
import json
from collections.abc import Mapping

import pytest

from bubatzpflege.modelle import Anfrage, Antwort, Kandidat, Offene, Relevanz
from bubatzpflege.sieb import (
    DIFF_ZEICHEN,
    MAX_KANDIDATEN,
    anfrage,
    eintraege,
    siebe,
    urteil_aus,
)

URL = "https://example.org/a"


def kandidat(url: str = URL, alt: str = "gilt bis 2027", neu: str = "gilt bis 2029") -> Kandidat:
    return Kandidat(url=url, fundstellen=("x.toml",), alt=alt, neu=neu, seit=dt.date(2027, 1, 5))


def antwort(relevant: str = "ja", beleg: str = "gilt bis 2029", **mehr: object) -> Antwort:
    daten = {"relevant": relevant, "betrifft": ["r"], "beleg": beleg, "grund": "g"} | mehr
    return Antwort(json.dumps(daten), tokens_ein=1_000_000, tokens_aus=100_000)


def test_eintrag_ist_der_toml_block_mit_der_adresse() -> None:
    bloecke = ['id = "eins"', f'id = "zwei"\nquelle = "{URL}"', 'id = "drei"']
    toml = "\n".join(f"[[regel]]\n{block}" for block in bloecke)
    gefunden = eintraege(URL, {"x.toml": toml}, ("x.toml",))
    assert 'id = "zwei"' in gefunden
    assert "eins" not in gefunden and "drei" not in gefunden


def test_eintrag_ist_der_absatz_mit_der_adresse() -> None:
    md = f"Erster.\n\nZweiter ([Stadt]({URL})).\n\nDritter."
    gefunden = eintraege(URL, {"x.md": md}, ("x.md",))
    assert "Zweiter" in gefunden and "Erster" not in gefunden and "Dritter" not in gefunden


def test_anfrage_nennt_eintrag_und_diff() -> None:
    frage = anfrage(kandidat(), "EINTRAG")
    assert "EINTRAG" in frage.nutzer
    assert "-gilt bis 2027" in frage.nutzer and "+gilt bis 2029" in frage.nutzer


def test_riesiger_diff_wird_gedeckelt() -> None:
    gross = "\n".join("x" * 400 for _ in range(100))
    assert len(anfrage(kandidat(neu=gross), "").nutzer) < DIFF_ZEICHEN + 1000


@pytest.mark.parametrize(
    ("relevant", "beleg", "erwartet"),
    [
        ("ja", "gilt bis 2029", Relevanz.JA),
        ("ja", "gilt  bis\n2029", Relevanz.JA),
        ("ja", "+gilt bis 2029", Relevanz.JA),
        ("ja", "gilt bis 2027", Relevanz.JA),
        ("ja", "gilt bis 2031", Relevanz.UNKLAR),
        ("ja", "", Relevanz.UNKLAR),
        ("nein", "", Relevanz.NEIN),
        ("nein", "erfunden", Relevanz.UNKLAR),
    ],
)
def test_zitat_muss_woertlich_im_text_stehen(relevant: str, beleg: str, erwartet: Relevanz) -> None:
    urteil = urteil_aus(antwort(relevant, beleg), kandidat())
    assert urteil is not None and urteil.relevant is erwartet


@pytest.mark.parametrize(
    "kaputt",
    [
        Antwort('{"relevant": "vielleicht"}'),
        Antwort("kein JSON"),
        Antwort("", abbruch="refusal"),
        antwort(extra="x"),
    ],
)
def test_unbrauchbare_antwort_ist_unklar(kaputt: Antwort) -> None:
    urteil = urteil_aus(kaputt, kandidat())
    assert urteil is not None and urteil.relevant is Relevanz.UNKLAR


def test_gescheiterter_aufruf_gibt_kein_urteil() -> None:
    assert urteil_aus(Antwort(None), kandidat()) is None


class Skript:
    def __init__(self, nach_url: dict[str, Antwort]) -> None:
        self.nach_url = nach_url
        self.gefragt = 0

    def __call__(self, anfragen: Mapping[str, Anfrage]) -> dict[str, Antwort]:
        self.gefragt += len(anfragen)
        return {
            k: a for k, f in anfragen.items() for u, a in self.nach_url.items() if u in f.nutzer
        }


def offene(*urls: str) -> Offene:
    return Offene(kandidaten={url: kandidat(url) for url in urls})


def test_nein_erledigt_ja_bleibt_fehler_bleibt_offen() -> None:
    ja, nein, weg = "https://e.org/ja", "https://e.org/nein", "https://e.org/fehlt"
    skript = Skript({ja: antwort("ja"), nein: antwort("nein", "")})
    offen, ergebnis = siebe(offene(ja, nein, weg), {}, skript)
    assert sorted(offen.kandidaten) == sorted([ja, weg])
    assert [k.url for k in ergebnis.weiter] == [ja]
    assert (ergebnis.nein, ergebnis.unbeurteilt) == (1, 1)
    # Batch-Preis: 1 $ je Mio. Token ein, 5 $ je Mio. aus; zwei Antworten.
    assert ergebnis.kosten_usd == pytest.approx(2 * (1.0 + 0.5))


def test_beurteilte_werden_nicht_noch_einmal_gefragt() -> None:
    skript = Skript({URL: antwort()})
    offen, _ = siebe(offene(URL), {}, skript)
    _, ergebnis = siebe(offen, {}, skript)
    assert skript.gefragt == 1
    assert [k.url for k in ergebnis.weiter] == [URL]


def test_mehr_als_die_obergrenze_bleibt_fuer_spaeter() -> None:
    skript = Skript({})
    _, ergebnis = siebe(
        offene(*(f"https://e.org/{i}" for i in range(MAX_KANDIDATEN + 3))), {}, skript
    )
    assert skript.gefragt == MAX_KANDIDATEN
    assert ergebnis.unbeurteilt == MAX_KANDIDATEN + 3


def test_ohne_kandidaten_wird_nicht_gefragt() -> None:
    def verboten(anfragen: Mapping[str, Anfrage]) -> dict[str, Antwort]:
        raise AssertionError("kein Aufruf erwartet")

    _, ergebnis = siebe(Offene(), {}, verboten)
    assert (ergebnis.weiter, ergebnis.kosten_usd) == ([], 0.0)
