from __future__ import annotations

from types import SimpleNamespace as N
from typing import Any, cast

import anthropic
import pytest

from bubatzpflege.modell import MODELL, WARTEN_MAX_S, ModellFehler, frage_opus, frage_sonnet
from bubatzpflege.modelle import Anfrage


class Batches:
    def __init__(self, ergebnisse: list[Any], runden: int = 1) -> None:
        self.ergebnisse = ergebnisse
        self.runden = runden
        self.requests: list[Any] = []
        self.abgebrochen = False

    def create(self, requests: list[Any]) -> Any:
        self.requests = requests
        return N(id="b1")

    def retrieve(self, batch_id: str) -> Any:
        self.runden -= 1
        return N(processing_status="ended" if self.runden <= 0 else "in_progress")

    def results(self, batch_id: str) -> list[Any]:
        return self.ergebnisse

    def cancel(self, batch_id: str) -> None:
        self.abgebrochen = True


def client(batches: Batches) -> anthropic.Anthropic:
    return cast(anthropic.Anthropic, N(messages=N(batches=batches)))


def gelungen(nr: str, text: str, grund: str = "end_turn") -> Any:
    message = N(
        content=[N(type="thinking"), N(type="text", text=text)],
        stop_reason=grund,
        usage=N(input_tokens=10, output_tokens=2),
    )
    return N(custom_id=nr, result=N(type="succeeded", message=message))


def frage(batches: Batches, zeit: list[float] | None = None) -> dict[str, Any]:
    uhr = zeit if zeit is not None else [0.0]

    def warte(sekunden: float) -> None:
        uhr[0] += sekunden

    anfragen = {"https://e.org/a": Anfrage("s", "a"), "https://e.org/b": Anfrage("s", "b")}
    return frage_sonnet(anfragen, client(batches), lambda: uhr[0], warte)


def test_antworten_kommen_unter_den_alten_schluesseln() -> None:
    batches = Batches(
        [gelungen("k1", "{}", "refusal"), N(custom_id="k0", result=N(type="errored"))], runden=3
    )
    antworten = frage(batches)
    assert antworten["https://e.org/a"].text is None
    b = antworten["https://e.org/b"]
    assert (b.text, b.abbruch, b.tokens_ein, b.tokens_aus) == ("{}", "refusal", 10, 2)
    params = batches.requests[0]["params"]
    assert params["model"] == MODELL
    assert params["output_config"]["effort"] == "low"
    assert params["output_config"]["format"]["schema"]["additionalProperties"] is False
    assert "tools" not in params


def test_zu_langes_warten_bricht_den_batch_ab() -> None:
    batches = Batches([], runden=10**9)
    zeit = [0.0]
    with pytest.raises(ModellFehler):
        frage(batches, zeit)
    assert batches.abgebrochen and zeit[0] >= WARTEN_MAX_S


def test_api_fehler_wird_zum_modellfehler() -> None:
    class Kaputt(Batches):
        def create(self, requests: list[Any]) -> Any:
            raise anthropic.APIConnectionError(request=cast(Any, N()))

    with pytest.raises(ModellFehler):
        frage(Kaputt([]))


def test_opus_zug_mit_kosten_und_werkzeugaufrufen() -> None:
    usage = N(
        input_tokens=1_000_000,
        output_tokens=100_000,
        cache_creation_input_tokens=1_000_000,
        cache_read_input_tokens=1_000_000,
    )
    block = N(type="tool_use", id="t1", name="lies", input={"datei": "x"})
    gesehen: dict[str, Any] = {}

    def create(**params: Any) -> Any:
        gesehen.update(params)
        return N(content=[N(type="thinking"), block], stop_reason="tool_use", usage=usage)

    opus = cast(anthropic.Anthropic, N(messages=N(create=create)))
    zug = frage_opus([{"role": "user", "content": "x"}], opus)
    assert [(a.kennung, a.name, a.eingabe) for a in zug.aufrufe] == [("t1", "lies", {"datei": "x"})]
    assert zug.ende == "tool_use" and len(zug.inhalt) == 2
    assert zug.kosten_usd == pytest.approx(4 + 2 + 5 + 0.2)
    assert gesehen["model"] == "claude-opus-5-5"
    assert gesehen["output_config"] == {"effort": "high"}
    assert {t["name"] for t in gesehen["tools"]} == {"lies", "hole_quelle", "ersetze", "melde"}
