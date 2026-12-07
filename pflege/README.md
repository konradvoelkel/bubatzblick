# bubatzpflege

Haelt die handrecherchierten Inhalte (Staedteseiten, Regeln, Verbotszonen, Hilfeseite) aktuell.
Vier Stufen: Sammeln ohne Modell, ein Sieb (Sonnet), das geaenderte Quellen beurteilt, eine
Pruefung (Opus), die Aenderungen vorschlaegt, und ein Tor ohne Modell, das daraus einen Pull
Request macht. Uebernommen wird nur, was ein Mensch merged.

    cd pflege
    uv run bubatzpflege --repo .. --ausgabe ~/.local/state/bubatzpflege
    uv run bubatzpflege --repo .. --sieben    # kostet: ruft die Claude API auf
    uv run bubatzpflege --repo .. --sieben --pruefen --suchen

## Was ein Lauf tut

1. Alle Quell-URLs aus den Inhaltsdateien sammeln.
2. Jede einmal abrufen (nacheinander, mit Pause je Domain), den Text aus HTML oder PDF ziehen
   und mit dem letzten Lauf vergleichen. Der erste Lauf legt nur die Basislinie an.
3. Befristungen pruefen: `gueltig_bis` in `config/sonderzonen.toml` und das optionale Feld
   `wiedervorlage = JJJJ-MM-TT` in `regeln/regeln.toml`.

Ergebnis im Ausgabeverzeichnis: `bericht.md` zum Lesen, `bericht.json` fuer die naechste Stufe,
`zustand.json` als Vergleichsbasis, `offen.json` mit den noch nicht erledigten Aenderungen.

## Sieb (`--sieben`)

Je geaenderter Quelle eine Frage an Sonnet (Message Batches API, ohne Werkzeuge): der Eintrag
aus dem Repo und der Textdiff, Antwort nach festem Schema. Ein Zitat, das nicht woertlich im
Text steht, macht das Urteil zu "unklar". "nein" erledigt den Kandidaten; "ja" und "unklar"
bleiben offen, ebenso gescheiterte Aufrufe. Hoechstens 200 Kandidaten je Lauf. Der Schluessel
steht in `~/.config/bubatzpflege/anthropic-key` (`--schluessel`).

## Meldungen

| Art | Wann |
|---|---|
| geaendert | der Text weicht vom letzten Lauf ab |
| verschwunden | 404 oder 410 |
| nicht erreichbar | anderer Fehler in zwei Laeufen nacheinander |
| ohne Text | in zwei Laeufen nacheinander kein lesbarer Text (Scan-PDF, reine Skriptseite; unter 100 Zeichen) |

Quellen, die noch nie gelesen werden konnten, listet der Bericht gesondert: sie sind nicht
ueberwacht.

## Pruefung (`--pruefen`)

Je Quelle mit Urteil "ja"/"unklar" oder faelliger Frist ein Auftrag an Opus. Ergebnis ist
`aenderungen.diff` und ein Abschnitt im Bericht mit alt, neu, Quelle und Zitat; uebernehmen
muss es ein Mensch (`git apply`). Die Kandidaten bleiben bis dahin offen.

Das Modell hat vier Werkzeuge, ihre Grenzen stehen in `werkzeuge.py`: nur Inhaltsdateien; nur
Adressen aus dem Repository, aus dem Auftrag und Links derselben Domain; jede Aenderung mit
woertlichem Zitat aus einer geholten Quelle; kein neues HTML, keine ungelesenen Adressen; in
`config/` nur Laufzeit und Begleittext, keine Zonen oder Geometrie; `stand` setzt der Code.
Grenzen je Lauf: 20 Auftraege, 1,50 $ je Auftrag, 15 $ insgesamt.

## Websuche (`--pruefen --suchen`)

105 feste Anfragen an die Brave Search API (je Stadt zwei, je Land eine, fuenf allgemeine),
begrenzt auf die Zeit seit dem letzten vollstaendigen Suchlauf. Sonnet waehlt je Ort die
Treffer aus, die auf Neues hindeuten; je Ort mit Auswahl prueft Opus. Der Schluessel steht in
`~/.config/bubatzpflege/brave-key` (`--brave-schluessel`).

Die Bedingungen von Brave erlauben kein Aufbewahren: Adressen, Titel und Auszuege leben nur im
Speicher; in Dateien stehen Anzahlen, Ortsnamen und das Datum (`suche.json`). Als Beleg einer
Aenderung gilt eine neue Adresse nur auf einer Domain aus `amtlich.txt`; andere werden auch aus
Meldungen entfernt.

## Tor (`bubatzpflege-tor`)

Ruft kein Modell auf und nimmt die Ausgabe des Laufs als ungepruefte Eingabe. In einem frischen
Klon von master: das Diff darf nur vorhandene Inhaltsdateien aendern, kein neues HTML, Bild oder
Attribut, neue Adressen nur auf amtlichen Domains, in `config/` nur Laufzeit und Begleittext,
hoechstens 300 Zeilen. Dann Seiten bauen, Zweig `pflege/JJJJ-MM-TT`, Pull Request. Ohne Diff,
aber mit offenen Punkten: ein Issue. Ohne Anlass: nichts. Faellt das Diff durch: nur ein Issue.
Erst danach gelten die geprueften Kandidaten als erledigt. Pull Requests und Issues sind
oeffentlich; Text aus Quellen und Modell steht darin nur in Codebloecken.

    uv run bubatzpflege-tor --trocken /tmp/probe             # bauen und Text zeigen, nichts senden
    uv run bubatzpflege-tor --app-id N --installation-id M   # Betrieb

## Betrieb

Zwei Dienste unter zwei Benutzern, nacheinander; keiner kennt die Geheimnisse des anderen, sie
teilen nur das Ausgabeverzeichnis (setgid, Gruppe schreibt). Einheiten und Timer baut das
Infrastruktur-Repo:

1. Lauf: `git pull` in einem eigenen Klon, dann
   `bubatzpflege --repo KLON --ausgabe ZUSTAND --sieben --pruefen --suchen
   --schluessel ... --brave-schluessel ...`. Kein Zugang zu GitHub.
2. Tor, nur wenn 1 gelang: `bubatzpflege-tor --ausgabe ZUSTAND --app-id ... --installation-id ...`.
   Der Schluessel der App heisst `github-app.pem` und wird in `$CREDENTIALS_DIRECTORY` gesucht.
   Klon und Bau liegen in einem privaten temporaeren Verzeichnis. Der Code des Tors gehoert root
   und ist fuer den Dienst nur lesbar.

Die GitHub App braucht nur dieses Repository mit Schreibrecht auf Contents, Pull requests und
Issues. Ein Ruleset auf `master` laesst nur Admins pushen und sperrt damit die App aus. Ein
Zweig namens `pflege` darf auf GitHub nicht existieren, sonst lassen sich keine Zweige
`pflege/...` anlegen.

## Aufbau

Logik ohne Ein- und Ausgabe: `quellen`, `text`, `vergleich`, `fristen`, `kandidaten`,
`sieb`, `grenzen`, `werkzeuge`, `pruefung`, `suche`, `bericht`, `tor`. Netz in `abruf`,
`brave`, `modell` und `github`, Dateien und Kommandozeile in `ablage`, `__main__` und
`torlauf`. Datum, Uhr und Warten werden uebergeben.

    uv run pytest -q
    uv run mypy src tests
    uv run ruff check . && uv run ruff format --check .
