"""Die Pruefschleife: je Quelle ein Auftrag an das grosse Modell, mit Kostengrenzen."""

from __future__ import annotations

import datetime as dt
from collections.abc import Collection, Mapping, Sequence
from typing import Protocol

from anthropic.types import MessageParam, ToolResultBlockParam
from pydantic import ValidationError

from bubatzpflege.abruf import Holer
from bubatzpflege.modell import ModellFehler
from bubatzpflege.modelle import (
    Aufruf,
    Auftrag,
    Befund,
    Frist,
    Offene,
    PruefErgebnis,
    Zug,
)
from bubatzpflege.quellen import sammle
from bubatzpflege.sieb import DIFF_ZEICHEN, eintraege
from bubatzpflege.vergleich import textdiff
from bubatzpflege.werkzeuge import EINGABEN, Abgelehnt, Werkbank

MAX_AUFTRAEGE = 20
MAX_ZUEGE = 15
OBERGRENZE_AUFTRAG_USD = 1.5
OBERGRENZE_LAUF_USD = 15.0
# Seiten bis zu dieser Groesse stehen ganz im Auftrag.
SEITE_MAX = 30_000


class Modell(Protocol):
    """Beantwortet den Verlauf mit dem naechsten Zug."""

    def __call__(self, verlauf: list[MessageParam]) -> Zug: ...


def auftraege(offen: Offene, fristen: Sequence[Frist], inhalte: Mapping[str, str]) -> list[Auftrag]:
    """Je Quelle ein Auftrag: aus Urteilen "ja"/"unklar" und aus faelligen Fristen."""
    fundstellen: dict[str, tuple[str, ...]] = {}
    anlaesse: dict[str, list[str]] = {}
    for url, kandidat in sorted(offen.kandidaten.items()):
        if kandidat.urteil is None:
            continue
        fundstellen[url] = kandidat.fundstellen
        diff = textdiff(kandidat.alt, kandidat.neu)[:DIFF_ZEICHEN]
        anlaesse[url] = [
            f"Die Quelle hat sich geaendert. Vorpruefung: {kandidat.urteil.grund}\n"
            f"<diff>\n{diff}\n</diff>"
        ]
    for frist in fristen:
        if frist.quelle not in fundstellen:
            fundstellen[frist.quelle] = tuple(
                name for name, inhalt in sorted(inhalte.items()) if frist.quelle in inhalt
            )
        was = "laeuft ab am" if frist.ablauf else "steht zur Wiedervorlage am"
        anlaesse.setdefault(frist.quelle, []).append(
            f"{frist.titel} ({frist.kennung}) {was} {frist.datum.isoformat()}."
        )
    return [Auftrag(url, tuple(texte), fundstellen[url]) for url, texte in anlaesse.items()]


def _kontext(auftrag: Auftrag, inhalte: Mapping[str, str]) -> str:
    # Eine Angabe steht oft nicht in dem Absatz, der ihre Quelle nennt: Seiten daher ganz,
    # von den grossen TOML-Dateien nur die Bloecke mit der Adresse.
    ganz = [
        name
        for name in auftrag.fundstellen
        if name.endswith(".md") and len(inhalte.get(name, "")) <= SEITE_MAX
    ]
    rest = tuple(name for name in auftrag.fundstellen if name not in ganz)
    teile = [f"{name} (ganze Datei):\n{inhalte[name]}" for name in ganz]
    if auftrag.url:
        teile.append(eintraege(auftrag.url, inhalte, rest))
    return "\n\n".join(teile).strip()


def _text(auftrag: Auftrag, inhalte: Mapping[str, str], heute: dt.date) -> str:
    return "\n\n".join(
        [
            f"Heute ist der {heute.isoformat()}. Auftrag: {auftrag.name}",
            *auftrag.anlaesse,
            f"<eintraege>\n{_kontext(auftrag, inhalte)}\n</eintraege>",
            "Inhaltsdateien, alle mit `lies` lesbar (Regeln zu den Staedteseiten stehen in "
            f"regeln/regeln.toml): {' '.join(sorted(inhalte))}",
        ]
    )


def _ausfuehren(werkbank: Werkbank, aufruf: Aufruf) -> ToolResultBlockParam:
    try:
        if aufruf.name not in EINGABEN:
            raise Abgelehnt(f"Unbekanntes Werkzeug {aufruf.name}")
        eingabe = EINGABEN[aufruf.name].model_validate(aufruf.eingabe)
        antwort, fehler = getattr(werkbank, aufruf.name)(**eingabe.model_dump()), False
    except (Abgelehnt, ValidationError) as grund:
        antwort, fehler = str(grund), True
    return {
        "type": "tool_result",
        "tool_use_id": aufruf.kennung,
        "content": antwort,
        "is_error": fehler,
    }


def pruefe(
    liste: Sequence[Auftrag],
    inhalte: Mapping[str, str],
    modell: Modell,
    holer: Holer,
    heute: dt.date,
    amtlich: Collection[str],
) -> tuple[PruefErgebnis, str]:
    """Die Auftraege abarbeiten, bis eine Grenze greift. Gibt Befunde und Diff zurueck."""
    erlaubt = {quelle.url for quelle in sammle(inhalte)} | {a.url for a in liste if a.url}
    erlaubt.update(link for a in liste for link in a.links)
    werkbank = Werkbank(inhalte, erlaubt, holer, amtlich)
    befunde: list[Befund] = []
    gesamt = 0.0
    api_weg = False
    for auftrag in liste[:MAX_AUFTRAEGE]:
        if api_weg or gesamt >= OBERGRENZE_LAUF_USD:
            break
        ab_ersetzung, ab_meldung = len(werkbank.ersetzungen), len(werkbank.meldungen)
        verlauf: list[MessageParam] = [
            {"role": "user", "content": _text(auftrag, werkbank.dateien, heute)}
        ]
        kosten = 0.0
        abbruch = f"nach {MAX_ZUEGE} Zügen abgebrochen"
        for _ in range(MAX_ZUEGE):
            try:
                zug = modell(verlauf)
            except ModellFehler as fehler:
                abbruch, api_weg = str(fehler), True
                break
            kosten += zug.kosten_usd
            gesamt += zug.kosten_usd
            if zug.ende != "tool_use":
                abbruch = "" if zug.ende == "end_turn" else f"Antwort endete mit {zug.ende}"
                break
            verlauf.append({"role": "assistant", "content": zug.inhalt})
            verlauf.append(
                {"role": "user", "content": [_ausfuehren(werkbank, a) for a in zug.aufrufe]}
            )
            if kosten >= OBERGRENZE_AUFTRAG_USD or gesamt >= OBERGRENZE_LAUF_USD:
                abbruch = "Kostengrenze erreicht"
                break
        befunde.append(
            Befund(
                url=auftrag.name,
                ersetzungen=werkbank.ersetzungen[ab_ersetzung:],
                meldungen=werkbank.meldungen[ab_meldung:],
                abbruch=abbruch,
                kosten_usd=kosten,
            )
        )
    werkbank.setze_stand(heute)
    ergebnis = PruefErgebnis(
        befunde=befunde,
        ungeprueft=[a.name for a in liste[len(befunde) :]],
        kosten_usd=gesamt,
    )
    return ergebnis, werkbank.diff()
