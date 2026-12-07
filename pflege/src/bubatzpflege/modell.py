"""Der Aufruf von Sonnet ueber die Message Batches API."""

from __future__ import annotations

from collections.abc import Callable, Mapping

import anthropic
from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
from anthropic.types.messages import MessageBatchIndividualResponse
from anthropic.types.messages.batch_create_params import Request

from bubatzpflege.modelle import Anfrage, Antwort, Urteil

MODELL = "claude-sonnet-5-5"
MAX_TOKENS = 4000
TAKT_S = 30.0
WARTEN_MAX_S = 2 * 3600.0


class ModellFehler(Exception):
    """Die API war nicht benutzbar; die Kandidaten bleiben offen."""


def frage_sonnet(
    anfragen: Mapping[str, Anfrage],
    client: anthropic.Anthropic,
    uhr: Callable[[], float],
    warte: Callable[[float], None],
) -> dict[str, Antwort]:
    """Alle Anfragen als ein Batch; {Schluessel: Antwort}. Raises ModellFehler."""
    schluessel = list(anfragen)
    try:
        batch = client.messages.batches.create(
            requests=[_auftrag(f"k{nr}", anfragen[name]) for nr, name in enumerate(schluessel)]
        )
        ende = uhr() + WARTEN_MAX_S
        while client.messages.batches.retrieve(batch.id).processing_status != "ended":
            if uhr() >= ende:
                client.messages.batches.cancel(batch.id)
                raise ModellFehler(f"Batch {batch.id} nach {WARTEN_MAX_S:.0f} s abgebrochen")
            warte(TAKT_S)
        return {
            schluessel[int(zeile.custom_id[1:])]: _antwort(zeile)
            for zeile in client.messages.batches.results(batch.id)
        }
    except anthropic.AnthropicError as fehler:
        raise ModellFehler(f"{type(fehler).__name__}: {fehler}") from fehler


def _auftrag(nr: str, anfrage: Anfrage) -> Request:
    return Request(
        custom_id=nr,
        params=MessageCreateParamsNonStreaming(
            model=MODELL,
            max_tokens=MAX_TOKENS,
            system=anfrage.system,
            messages=[{"role": "user", "content": anfrage.nutzer}],
            output_config={
                "effort": "low",
                "format": {"type": "json_schema", "schema": anthropic.transform_schema(Urteil)},
            },
        ),
    )


def _antwort(zeile: MessageBatchIndividualResponse) -> Antwort:
    if zeile.result.type != "succeeded":
        return Antwort(None)
    nachricht = zeile.result.message
    grund = nachricht.stop_reason or ""
    return Antwort(
        text="".join(block.text for block in nachricht.content if block.type == "text"),
        abbruch="" if grund == "end_turn" else grund,
        tokens_ein=nachricht.usage.input_tokens,
        tokens_aus=nachricht.usage.output_tokens,
    )
