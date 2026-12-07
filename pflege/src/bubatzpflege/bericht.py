"""Den Bericht als Markdown schreiben."""

from __future__ import annotations

from bubatzpflege.modelle import Art, Bericht

_UEBERSCHRIFT = {
    Art.GEAENDERT: "Geändert",
    Art.VERSCHWUNDEN: "Verschwunden",
    Art.NICHT_ERREICHBAR: "Nicht erreichbar",
    Art.OHNE_TEXT: "Ohne Text",
}


def _zeile(text: str) -> str:
    # Modelltext bleibt eine Zeile und kann so keine Ueberschriften vortaeuschen.
    return " ".join(text.split())


def als_markdown(bericht: Bericht) -> str:
    """Fristen zuerst, dann die Meldungen nach Art."""
    zeilen = [
        f"# Pflegelauf {bericht.datum.isoformat()}",
        "",
        f"{bericht.anzahl_quellen} Quellen, davon {bericht.neu_aufgenommen} neu in der Basislinie.",
        "",
        "## Fristen",
        "",
    ]
    for frist in bericht.fristen:
        was = "gültig bis" if frist.ablauf else "Wiedervorlage"
        zeilen.append(
            f"- {frist.datum.isoformat()} ({was}): {frist.titel} [{frist.kennung}] <{frist.quelle}>"
        )
    if not bericht.fristen:
        zeilen.append("Keine fällig.")
    for art, ueberschrift in _UEBERSCHRIFT.items():
        meldungen = [m for m in bericht.meldungen if m.art is art]
        if not meldungen:
            continue
        zeilen += ["", f"## {ueberschrift} ({len(meldungen)})"]
        for meldung in meldungen:
            zeilen += ["", f"### <{meldung.url}>", "", f"In: {', '.join(meldung.fundstellen)}", ""]
            if art is Art.GEAENDERT:
                # Diff-Zeilen beginnen mit +, - oder Leerzeichen: sie schliessen den Zaun nicht.
                zeilen += ["~~~~diff", meldung.einzelheit, "~~~~"]
            else:
                zeilen.append(meldung.einzelheit)
    if bericht.sieb:
        sieb = bericht.sieb
        zeilen += [
            "",
            f"## Sieb: {len(sieb.weiter)} weiter zu prüfen",
            "",
            f"{sieb.nein} verworfen, {sieb.unbeurteilt} ohne Urteil, {sieb.kosten_usd:.2f} $.",
        ]
        for kandidat in sieb.weiter:
            urteil = kandidat.urteil
            if urteil is None:
                continue
            zeilen += [
                "",
                f"### {urteil.relevant}: <{kandidat.url}>",
                "",
                f"{_zeile(urteil.grund)} (offen seit {kandidat.seit.isoformat()})",
            ]
            if urteil.beleg:
                zeilen += ["", f"> {_zeile(urteil.beleg)}"]
    if bericht.ohne_stand:
        zeilen += ["", f"## Nie gelesen, also nicht überwacht ({len(bericht.ohne_stand)})", ""]
        zeilen += [f"- <{url}>" for url in bericht.ohne_stand]
    return "\n".join(zeilen) + "\n"
