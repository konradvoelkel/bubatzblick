"""Den Bericht als Markdown schreiben."""

from __future__ import annotations

from bubatzpflege.modelle import Art, Bericht, PruefErgebnis

_UEBERSCHRIFT = {
    Art.GEAENDERT: "Geändert",
    Art.VERSCHWUNDEN: "Verschwunden",
    Art.NICHT_ERREICHBAR: "Nicht erreichbar",
    Art.OHNE_TEXT: "Ohne Text",
}


def _zeile(text: str) -> str:
    # Modelltext bleibt eine Zeile und kann so keine Ueberschriften vortaeuschen.
    return " ".join(text.split())


def _pruefung(pruefung: PruefErgebnis) -> list[str]:
    zeilen = [
        "",
        "## Prüfung (Vorschläge in aenderungen.diff, nichts geändert)",
        "",
        f"{len(pruefung.befunde)} Quellen geprüft, {pruefung.kosten_usd:.2f} $.",
    ]
    for befund in pruefung.befunde:
        name = f"<{befund.url}>" if befund.url.startswith("http") else befund.url
        zeilen += ["", f"### {name} ({befund.kosten_usd:.2f} $)"]
        for e in befund.ersetzungen:
            zeilen += [
                "",
                f"**{e.datei}**, Quelle <{e.quelle}>",
                "",
                f"- alt: {_zeile(e.alt)}",
                f"- neu: {_zeile(e.neu)}",
                f"- Zitat: {_zeile(e.zitat)}",
            ]
        zeilen += [""] + [f"- Meldung: {_zeile(text)}" for text in befund.meldungen]
        if befund.abbruch:
            zeilen.append(f"- **Nicht zu Ende geprüft:** {_zeile(befund.abbruch)}")
        if not (befund.ersetzungen or befund.meldungen or befund.abbruch):
            zeilen.append("Nichts zu ändern.")
    if pruefung.ungeprueft:
        zeilen += ["", "Nicht geprüft:", ""] + [f"- {name}" for name in pruefung.ungeprueft]
    return zeilen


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
    if bericht.suche:
        s = bericht.suche
        zeilen += [
            "",
            "## Websuche (Brave)",
            "",
            f"{s.anfragen} Anfragen, {s.fehlgeschlagen} gescheitert; {s.treffer} neue Treffer, "
            f"{s.ausgewaehlt} ausgewählt, {s.kosten_usd:.2f} $.",
            f"Geprüft wegen der Suche: {', '.join(s.orte) or 'nichts'}.",
        ]
    if bericht.pruefung:
        zeilen += _pruefung(bericht.pruefung)
    if bericht.ohne_stand:
        zeilen += ["", f"## Nie gelesen, also nicht überwacht ({len(bericht.ohne_stand)})", ""]
        zeilen += [f"- <{url}>" for url in bericht.ohne_stand]
    return "\n".join(zeilen) + "\n"
