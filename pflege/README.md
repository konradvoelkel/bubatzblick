# bubatzpflege

Haelt die handrecherchierten Inhalte (Staedteseiten, Regeln, Verbotszonen, Hilfeseite) aktuell.
Diese erste Stufe arbeitet ohne Modell: sie meldet, was sich zu pruefen lohnt, und aendert
nichts im Repository.

    cd pflege
    uv run bubatzpflege --repo .. --ausgabe ~/.local/state/bubatzpflege

## Was ein Lauf tut

1. Alle Quell-URLs aus den Inhaltsdateien sammeln.
2. Jede einmal abrufen (nacheinander, mit Pause je Domain), den Text aus HTML oder PDF ziehen
   und mit dem letzten Lauf vergleichen. Der erste Lauf legt nur die Basislinie an.
3. Befristungen pruefen: `gueltig_bis` in `config/sonderzonen.toml` und das optionale Feld
   `wiedervorlage = JJJJ-MM-TT` in `regeln/regeln.toml`.

Ergebnis im Ausgabeverzeichnis: `bericht.md` zum Lesen, `bericht.json` fuer die naechste Stufe,
`zustand.json` als Vergleichsbasis.

## Meldungen

| Art | Wann |
|---|---|
| geaendert | der Text weicht vom letzten Lauf ab |
| verschwunden | 404 oder 410 |
| nicht erreichbar | anderer Fehler in zwei Laeufen nacheinander |
| ohne Text | in zwei Laeufen nacheinander kein lesbarer Text (Scan-PDF, reine Skriptseite; unter 100 Zeichen) |

Quellen, die noch nie gelesen werden konnten, listet der Bericht gesondert: sie sind nicht
ueberwacht.

## Aufbau

Logik ohne Ein- und Ausgabe: `quellen`, `text`, `vergleich`, `fristen`, `bericht`.
Netz in `abruf`, Dateien und Kommandozeile in `ablage` und `__main__`. Datum, Uhr und Warten
werden uebergeben.

    uv run pytest -q
    uv run mypy src tests
    uv run ruff check . && uv run ruff format --check .
