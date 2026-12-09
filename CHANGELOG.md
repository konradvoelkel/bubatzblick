# Änderungen

Format nach [Keep a Changelog](https://keepachangelog.com/de/1.1.0/),
Versionierung nach [SemVer](https://semver.org/lang/de/).

Hier steht, was sich an der Software ändert. Dass die Karte täglich neue
OpenStreetMap-Daten bekommt, ist kein Eintrag — der Datenstand steht auf der
Karte selbst.

## [Unveröffentlicht]

### Behoben

- Nach einem Anwendertest auf dem Telefon: Städteseiten nennen oben die Nachbarstädte mit Anteil; die
  Karte zeigt auch bei zugeklapptem Menü, was rot heißt; Tabellenköpfe brechen nicht mehr im Wort um; der
  Satz zu eigenen Verbotszonen der Stadt nennt § 5 KCanG als Bezug.
- Textseiten: Links bei den Nachbarstädten sind wieder normale, unterstrichene Links statt aneinanderstoßender
  grüner Blöcke; die Knöpfe zu verwandten Seiten haben einen grünen Rand und sind so als klickbar erkennbar.

### Hinzugefügt

- Pflegelauf (`pflege/`): prüft Quellen, Befristungen und neue Meldungen zu den Städteseiten, Regeln und
  Verbotszonen und schlägt Änderungen als Pull Request vor; übernommen wird nur, was ein Mensch merged.
  Noch nicht im Betrieb.
- Städteseiten: „Wo kann man in X ungestört kiffen?“ auf allen 42 Seiten; Orte wie Friedhöfe, Messen,
  Kliniken und Naturschutzgebiete schließt der Bau nach dem Namen aus, weitere von Hand
  (`staedte/ungestoert.toml`). „Häufige Fragen“ sprachlich vereinheitlicht; die Antwort auf „Wie genau ist
  das?“ kommt aus dem Bau (`[[genauigkeit]]`).
- Karte: Das Fenster zu „Mein Standort“ nennt jetzt „Hier liegt eine Verbotszone / keine Zone (nach unserer
  Rechnung)“ und die Genauigkeit des Standorts; „Ausschnitt teilen“ öffnet das Teilen-Menü des Geräts, wo es
  eines gibt; auf dem Telefon ist das Menü zugeklappt eine einzelne Zeile (Suche und „Menü“), das bisherige
  Bedienfeld ist kürzer.
- Lizenz der Inhalte: Texte und Recherche stehen unter CC BY-NC-SA 4.0 (`LICENSE-INHALTE.md`), der Code
  bleibt AGPL-3.0-or-later; „Über“ nennt die Nutzungsbedingungen für die Kacheln.
- Seiten neben `/stadt/`: `/erklaerung/` (100-Meter-Regel), `/zusatzverbote/`, `/hochschulen/` und
  `/stadion/` aus `regeln/regeln.toml` (174 Regeln mit Quelle, Stand und Sicherheit), `/land/` mit 13
  Landesseiten (Zuständigkeit, Bußgeldkataloge, Rauchverbote) und `/hilfe/` (Beratungsangebote öffentlicher
  Stellen, Nummern an der Originalseite gelesen). Bau durch `deploy/bin/build_regeln.py`, alle in
  Sitemap und Fußzeilen; die Kurztexte zum Landesrecht auf 32 Städteseiten stehen in
  `staedte/laender.toml` (`[[landesrecht]]`), ein Test hält sie zu den Landesregeln konsistent.
- Städteseiten: Abschnitt „Wo kann man in X ungestört kiffen?“ (Parks und Wälder ab 2 ha mit höchstens
  15 % Zone, Veto-Liste `ungestoert_veto` in der Stadt-JSON), zunächst Magdeburg, Freiburg, Düsseldorf.
- Bilder der 16 Städte mit amtlich ergänzten Fußgängerzonen neu gerendert (Ebene sichtbar, Stand der
  Ergänzungen vom November 2026).
- Über-Seite geteilt: `/technik/` (Rechnung, Zahlen, Betrieb; in der Sitemap), `/datenschutz/` und
  `/impressum/` (beide `noindex, nofollow, noai, noimageai`, ohne canonical). Quellen in
  `seiten/*.md`, Bau durch `deploy/bin/build_about.py`. Alte Anker auf `about.html` leitet
  `about.js` auf die neuen Seiten weiter; Fuß der Städteseiten, `security.txt` und `SECURITY.md`
  zeigen auf `/impressum/`.
- Städteseiten unter `/stadt/<name>` für 42 Städte: die 23 größten (Berlin, Hamburg, München,
  Köln, Frankfurt am Main, Stuttgart, Düsseldorf, Leipzig, Dortmund, Essen, Bremen, Dresden,
  Nürnberg, Hannover, Duisburg, Wuppertal, Bochum, Bielefeld, Bonn, Münster, Mannheim, Karlsruhe,
  Augsburg), alle übrigen Landeshauptstädte (Wiesbaden, Mainz, Saarbrücken, Erfurt, Magdeburg,
  Potsdam, Schwerin, Kiel) und die Hochschulstädte Aachen, Braunschweig, Chemnitz, Freiburg im
  Breisgau, Kassel, Darmstadt, Osnabrück, Heidelberg, Regensburg, Würzburg und Göttingen. Je
  Stadt: Anteil der Stadtfläche in Sichtweite einer Einrichtung (jede Stelle einmal gezählt),
  Tabelle je Art von Einrichtung, vorgerenderte Karten der Stadt, großer Parks, Plätze,
  Fußgängerzonen und Hochschulen, dazu die örtlichen und landesrechtlichen Regeln mit Quellen.
  Text in `staedte/<name>.md`, Zahlen in `staedte/<name>.json`, Seiten erzeugt von
  `deploy/bin/build_staedte.py` (`make staedte`); die CI prüft, dass ein Neubau kein Diff ergibt.
  Die Seiten stehen in der Sitemap. Oben steht, von wann die Zahlen sind und wann die Regeln vor
  Ort zuletzt recherchiert wurden (`recherche` in `staedte/staedte.toml`). Unten verweist ein
  Abschnitt „Nachbarstädte im Vergleich“ auf die drei nächsten Städte, bis in deren Abschnitte zu
  Fußgängerzonen und Landesregeln, und auf alle Städte im selben Land; Verweise innerhalb einer
  Seite sind Anker-Links, und der Bau bricht ab, wenn ein Anker ins Leere zeigt.
- Örtliche Verbote (lila Ebene): Augsburg, Cannabisverbot auf dem Oberhauser Friedensplatz
  (Satzung für das Forum St. Johannes, seit Mai 2026), und Darmstadt, Cannabisverbot im Gebiet
  um das Stadion am Böllenfalltor anlässlich von Veranstaltungen (Gefahrenabwehrverordnung,
  seit November 2026; Grenze näherungsweise). `scripts/sonderzonen.py` kennt dafür Teile mit
  `ausschnitt` (Straße zuschneiden) und `linie` (Verbindung von Hand, wo OSM eine Grenze nicht
  führt).
- Fußgängerzonen, die eine Stadt amtlich nennt (Satzung, Straßenverzeichnis, Widmung,
  Teileinziehung, amtlicher Stadtplan), die OpenStreetMap aber nicht als `highway=pedestrian`
  führt, stehen jetzt in derselben blauen Ebene: von Hand in `config/fussgaengerzonen.toml`,
  `scripts/fussgaengerzonen.py` holt die Abschnitte per Overpass und schreibt nur, was OSM nicht
  schon führt, nach `config/fussgaengerzonen.geojsonl`; `bubatz pedestrian --extra-geojson`
  hängt sie vor tippecanoe an. Anfangs 127 Wege aus 19 Quellen in 15 Städten. Das Popup nennt
  die Quelle. Die Ebene schreibt keine Attributstatistik mehr in die Metadaten.
- Übersicht `/stadt/` mit Liste und klickbarer Deutschlandkarte (SVG ohne JavaScript, Grenzen aus
  der Grundkarte; in dichten Gegenden wie dem Ruhrgebiet stehen die Namen in einer Spalte mit
  Strichen zu den Punkten, auf dem Handy nur die Namen und dort, wo es zu eng wird, nur die
  Punkte). Darunter alle übrigen Großstädte grau unter „Welche Stadt sollen wir
  noch ausführlicher beschreiben?“: Ein Klick führt über einen Platzhalter `/stadt/<name>` (nicht
  indexiert) auf die Karte der Stadt mit einem kurzen Hinweis und zählt als Stimme. Karte und
  Über-Seite verlinken auf die Übersicht.
- Die tägliche Verdichtung des Zugriffsprotokolls zählt je Stadt die Aufrufe von `/stadt/<name>`
  und die Stimmen (verschiedene gekürzte Adressen je Tag); die Statistikseite zeigt sie als
  Balkendiagramme. Der Datenschutzabschnitt der Über-Seite nennt das.
- `bubatz report --areas-pbf` (und `make report-laender`) misst die Zonenfläche je
  Verwaltungsgebiet, etwa je Bundesland: die Vereinigung aller Bänder bis 100 m, in der
  sich überlappende Zonen einmal zählen, geschnitten mit den Grenzen aus der PBF. Die
  Ebene ist wählbar (`--areas-admin-level`). Gerechnet wird blockweise (20 km), damit die
  rund eine Milliarde Punkte der Bundesbänder nicht auf einmal im Speicher liegen. Für die
  Stadt Düsseldorf: 40,1 km² Zonen auf 217 km² Stadtfläche, auf den Quadratmeter gleich mit
  einer Gegenrechnung in shapely.
- Die Über-Seite zeigt unter „Zahlen“ die Zonenfläche je Bundesland, jede Stelle einmal
  gezählt, mit dem Anteil an der amtlichen Landesfläche (Statistisches Bundesamt). Die
  Landesgrenzen aus OpenStreetMap schließen das Küstenmeer ein und taugen deshalb nicht als
  Bezug. Berlin liegt bei 23 %, Mecklenburg-Vorpommern bei 1,2 %, ganz Deutschland bei 3,2 %.
- Kinder- und Jugendpsychiatrien (Klinik, Tagesklinik, Ambulanz, Praxis; OSM
  `healthcare:speciality=child_psychiatry`, auch in Listen wie `psychiatry;child_psychiatry`;
  bundesweit rund 610 Objekte) zählen als Kinder- und Jugendeinrichtung (§ 5 Abs. 2 Nr. 3
  KCanG). Im Regierungsbezirk Düsseldorf sind das 35 Objekte mehr; die bisherigen Zonen
  bleiben byte-gleich. Eine Klinik, die die Fachrichtung neben anderen führt, zählt mit dem
  ganzen Gelände, weil OpenStreetMap die Abteilung meist nicht eigens verzeichnet; im Zweifel
  eher zu groß. Bundesweit betrifft das elf große Klinikgelände. Das größte, die LVR-Klinik
  Bedburg-Hau mit 82 ha, liegt über der harten Größengrenze des Veröffentlichens und braucht
  dort eine geprüfte Ausnahme (`OVERSIZE_OK`).
- Die Kartenseite baut die Verbindung zum Kachel-Host früh auf (`<link rel="preconnect">`).
  Die Adresse kommt beim Ausliefern über den neuen Platzhalter `__TILES_ORIGIN__`, den der
  Server-Hook und `deploy/bin/deploy_vps.sh` ersetzen; ein Test hält jeden Platzhalter der
  Seiten gegen das Deploy-Skript.
- `deploy/bin/check_tiles.sh` prüft von außen, ob `tiles.bubatzblick.de` antwortet
  (Range-Anfragen auf beide Archive, `stand.json` jünger als 36 h, Zertifikat
  noch 14 Tage), mit Ausgängen 0/1/2 und optionalem Healthcheck; gedacht für
  einen Timer auf dem Server.
- `deploy/bin/basemap-refresh.sh` erneuert die Grundkarte: neuester
  Protomaps-Build, Schnitt auf Deutschland, Prüfungen (Größe, `pmtiles verify`,
  Kachelfassung 4.x, Grenzen), dann Upload nach R2 mit dem Vorgänger als
  `basemap.prev.pmtiles`; `DRY_RUN=1` lädt nichts hoch. Gedacht für einen
  Monats-Timer auf dem Server; bisher von Hand.
- Über-Seite: eine erste Frage „Wo ist Kiffen in Deutschland verboten?“, deren
  Antwort für sich steht (nur aus dem gebaut, was die Seite schon sagt), und
  Sprungziele für alle Überschriften. Die Kartenseite trägt einen
  `WebSite`-Block als JSON-LD (Name, „Bubatzkarte 2.0“, Herausgeber).
- Wächter gegen ein mitgeliefertes Arbeitsdokument: `tests/test_viewer_dateien.py`
  erlaubt unter `viewer/` nur bekannte Dateiarten und keine Namen wie
  „Entwurf“ oder „Kopie“; der Rückfall-Deploy `deploy/bin/deploy_vps.sh`
  bricht ab, wenn unter `viewer/` etwas Uncommittetes oder Unversioniertes liegt.
- „Kartenmitte“: Enter auf der Karte, und nach Ortssuche und „Mein Standort“
  von selbst, nennt in einem Popup und für Screenreader, was in der Mitte der
  Karte liegt: rote Zone mit den Einrichtungen in Sichtweite, Fußgängerzone,
  örtliches Verbot oder keine Zone. Bisher gab es diese Antwort nur per
  Mausklick auf eine Fläche.
- `sitemap.xml` mit den beiden Seiten der Karte, dazu der Verweis darauf in
  `robots.txt`. Ein Test hält die Liste, die Seiten und `robots.txt` zusammen.

### Geändert

- Die Tagesdiffs kommen von Geofabriks heutiger Adresse `europe/germany/updates` (Vorgabe
  `GERMANY_REPLICATION_URL`); die alte `europe/germany-updates` leitet nur noch per 301 um.
  Weil die Adresse dann vom Kopf der PBF abweicht, steigt `update-pbf` beim ersten Lauf einmal
  um: Es findet die Folge per Zeitstempel wieder (lokal gegen Geofabrik geprobt: 4980 → 4980)
  und schreibt danach die neue Adresse in den Kopf.
- Der Datenschutzabschnitt der Über-Seite sagt jetzt, was eine Zeile im Zugriffsprotokoll
  enthält: Zeitpunkt, Methode, Host, Protokoll, angefragte Adresse samt Query, TLS-Version und
  Verschlüsselung, Antwortcode, Größe, Dauer und die Kopfzeilen der Anfrage mit User-Agent und
  Referer, ohne Cookies, Anmeldedaten und Sprachwahl, mit gekürzter IP. Bisher nannte er nur, was fehlt. Query und Referer bleiben im Protokoll.
- MapLibre GL JS 6.19.0 statt 5.24.1. MapLibre 6 gibt es nur als ES-Modul: `app.js` lädt
  `vendor/maplibre-gl.mjs` per `import()`, nachdem die Trusted-Types-Policy steht, der Kopf
  holt es per `modulepreload` vorab; der Worker ist ein Modul-Worker aus der eigenen Datei
  (`worker-src 'self'` genügt weiter). MapLibre 6 braucht **WebGL 2**; ohne sagt die Seite
  das. Listen in GeoJSON-Eigenschaften kommen jetzt als echte Arrays: das Popup der
  örtlichen Verbote nimmt beide Formen an (sonst fehlte dort das Mitführverbot).
  Geteilte Adressen (`#zoom/breite/länge`) bleiben gültig. Unverändert aus dem npm-Paket,
  Integrität gegen die Registry geprüft.
- `bubatz serve` (lokale Vorschau) liest die Archive mit positionierten Lesezugriffen statt
  über ein Speicherabbild: ein Seitenfehler blockiert keinen Tokio-Worker mehr, und ein
  während der Vorschau neu geschriebenes Archiv kann den Prozess nicht mehr beenden.
  Kacheln und Range-Antworten sind byte-gleich; `memmap2` 0.9 fällt aus dem Lock.
- Die Einleitung im Bedienfeld ist kürzer und ohne Paragrafen: wo Kiffen verboten ist,
  Beispiele statt der Gesetzesaufzählung, der Hinweis auf die gerechnete Sicht statt
  100-m-Kreisen. Die Rechtsgrundlage nennt weiter die Farblegende direkt darüber.
- Über-Seite: das Gesetzeszitat ist eine `<figure>` mit der Quelle als Bildunterschrift
  (`cite`-Attribut am Zitat), Werktitel stehen in `<cite>` (englische mit `lang="en"`), der
  Fachbegriff „triangular expansion“ als englisch ausgezeichnet. Farben als Tokens wie auf
  der Kartenseite.
- Kartenseite: alle Farben als CSS-Tokens; die Kartenebenen lesen ihre Datenfarben
  aus denselben Tokens wie die Farblegende. Ein- und Ausklappen des Bedienfelds und
  die blaue und lila Legendenzeile folgen per `:has()` dem Knopf bzw. dem Haken statt
  eigener Zustandsklassen. Der Ladehinweis ist von Anfang an eine Alarm-Region, damit
  Screenreader einen Startfehler zuverlässig ansagen; das Bedienfeld hält den Platz der
  Scrollleiste frei; die Archivauswahl der lokalen Vorschau lädt erst auf „Anzeigen“.
- MapLibre GL JS 5.24.1 statt 4.7.1, als CSP-Build: der Worker kommt aus
  einer eigenen Datei (`vendor/maplibre-gl-csp-worker.js`) statt aus einer
  `blob:`-Adresse, damit die CSP ohne `worker-src blob:` auskommt. Dazu eine
  enge Trusted-Types-Policy in `viewer/app.js` (Quellenangaben über
  `DOMParser`, das Schließen-Zeichen der Popups, die eigene Worker-Datei).
  Unverändert aus dem npm-Paket, Integrität gegen die Registry geprüft.
  Ausspielen erst, wenn die CSP des Servers `worker-src 'self'` erlaubt.
- Karte und Über-Seite erklären sich als nur hell (`color-scheme: light`), damit
  Browser im Dunkelmodus keine dunklen Bedienelemente auf das weiße Feld
  zeichnen. Bedienelemente sind mindestens 24 px hoch, „Ausblenden“ und die
  Werkzeugknöpfe mit dem Finger 44 px. `CONTRIBUTING.md` nennt die
  Browser-Untergrenze: Baseline Widely available plus WebGL, Neueres nur als
  Verbesserung, keine Polyfills.
- Bedienfeld und Datenschutzabschnitt sagen, dass „Mein Standort“ die Position
  nur im Browser abfragt und die Seite sie nicht sendet.
- Karte und Über-Seite tragen je einen eigenen Titel und eine eigene
  Beschreibung, beide kurz genug für ein Suchergebnis; bisher stand auf beiden
  Seiten dieselbe Beschreibung, und der Titel der Karte nannte nur den Namen.
  Die Einleitung im Bedienfeld sagt jetzt „Cannabis-Konsumverbot“ und nennt den
  Unterschied zu 100-m-Kreisen. Die Über-Seite spricht durchgehend von
  BubatzBlick und grenzt sich gleich oben von der Bubatzkarte von 2023 ab.
- Abhängigkeiten: `osmium` und `joblib` gestrichen, beide nirgends importiert;
  mit ihnen fallen requests, urllib3, idna, charset-normalizer und
  cloudpickle aus `uv.lock`. Die Kachelprüfung im Tageszyklus
  (`scripts/rollout_check_tiles.py`) nutzt `shapely.transform` statt des seit
  shapely 2.2 veralteten `shapely.ops.transform`, mit gleicher Ausgabe. Der
  pre-push-Hook prüft zusätzlich mit `cargo deny`, wenn es installiert ist.
- Abhängigkeiten: 73 kompatible Rust-Updates (`cargo update`), darunter arrow
  und parquet 60.2.0, zstd 0.14.4, rustls-webpki 0.103.17 und rustix 1.1.6
  (RUSTSEC-2026-0486). Zonengeometrie und Kacheln bleiben gleich:
  Düsseldorf-Zonen byte-identisch (`bubatz verify identical`, 2 715 Bänder),
  `zonen.pmtiles` sha256-gleich; die Zellendateien unterscheiden sich nur im
  Versionsstempel von parquet, ihr Inhalt ist gleich.
- Abhängigkeiten: ureq 3.5.2 statt 2.12.1 für den täglichen PBF-Download
  (`bubatz update-pbf`). TLS bleibt rustls mit ring und webpki-roots, die
  Frist 180 s für den ganzen Abruf, gelesen wird ohne Größengrenze. Damit
  entfallen `url` samt idna und ICU aus den Abhängigkeiten. Ein Test, der
  nur auf Wunsch läuft, ruft `state.txt` bei Geofabrik echt ab.
- Abhängigkeiten: pyo3 0.30.1 und numpy 0.30.0 für die Python-Bindung des
  Geometriekerns (nur Tests und Orakel; das Binary `bubatz` bleibt davon
  unberührt). Der Code brauchte keine Änderung.
- Abhängigkeiten: i_overlay 9.2.0. Zonengeometrie und Kacheln bleiben gleich:
  Düsseldorf-Zonen aus altem und neuem Lock byte-identisch
  (`bubatz verify identical`, 2 715 Bänder), Zellendateien und `zonen.pmtiles`
  sha256-gleich.
- Abhängigkeiten: url 2.5.9 (mit form_urlencoded 1.2.3) nach RUSTSEC-2026-0592
  (Stapelüberlauf in `Url::origin()` bei verschachtelten `blob:`-Adressen);
  `url` kommt nur über ureq in den täglichen PBF-Download.
- Abhängigkeiten: toml 1.2.1, ruff 0.17.5, hypothesis 6.170.15,
  pydantic-settings 2.16.3, types-geopandas. Zonengeometrie und Kacheln
  bleiben gleich (Düsseldorf-Zonen byte-identisch, `zonen.pmtiles`
  sha256-gleich).
- Abhängigkeiten: numpy 2.5.5, mypy 2.4.1, pandas-stubs 3.1.0, hypothesis
  6.170.16, ruff 0.17.6; in der CI astral-sh/setup-uv 10.4.0. numpy ist das
  einzige davon, das im Tageszyklus läuft (Kachelprüfung): deren Ausgabe ist
  mit beiden Fassungen gleich.
- Rust 1.100 statt 1.97 (`rust/rust-toolchain.toml` und `rust-version`).
  Zonengeometrie und Kacheln bleiben gleich: die Düsseldorf-Zonen aus beiden
  Binaries sind byte-identisch (`bubatz verify identical`, 2 715 Bänder),
  `zonen.pmtiles` ist sha256-gleich. `rust-version` gilt jetzt für jedes
  Crate; bisher erbte es keines, und cargo 1.100 warnt davor. Deshalb baut
  maturin die Python-Bindung aus `rust/` heraus (Makefile, pre-push-Hook,
  CI): nur dort gilt die gepinnte Toolchain, sonst nahm rustup die
  Standard-Toolchain.

### Behoben

- Die Über-Seite und das README nannten als Fläche aller Zonen rund 20 000 km²: die
  Summe der Zonen je Einrichtung, in der sich überlappende Zonen mehrfach zählen. Die
  Vereinigung, jede Stelle einmal gezählt, ergibt rund 11 400 km², 3,2 % der Fläche
  Deutschlands (`make report-laender`, Lauf vom 23. November 2026). Die Summe steht in Klammern
  daneben.
- Rathäuser auf der Grundkarte hatten kein Symbol, und die Konsole meldete bei
  jedem Laden ein fehlendes Bild „townhall“: der Stil @protomaps/basemaps
  5.7.2 verlangt es, das Sprite von basemaps-assets hat es nie enthalten. Sie
  bekommen jetzt das Gebäudesymbol aus derselben Farbgruppe; ein Test hält
  Stil, Sprite und die Ergänzung in `viewer/app.js` zusammen.
- Die Karte nannte im Betrieb nur MapLibre und die Grundkarte als Quelle: das
  Zonenarchiv trägt keine Quellenangabe in seinen Metadaten. Jetzt steht
  „© OpenStreetMap-Mitwirkende (ODbL)“ für die Zonen dabei. Die Mailadresse im
  Impressum ist auch ohne JavaScript lesbar (vorher „JavaScript nötig“).
- Start der Karte: Die Prüfabfragen an den Kachelspeicher hatten keine Frist;
  hing eine Antwort, blieb „Karte lädt …“ ohne Meldung stehen. Jetzt nach 10 s
  eine Meldung, ebenso wenn Kartendaten oder Grundkarte fehlen; der
  OSM-Rasterersatz greift nur noch in der lokalen Vorschau. Die drei Abfragen
  laufen gleichzeitig, und Suche, Standort und Teilen warten nicht mehr auf die
  örtlichen Verbote. Enter in der Suche lud vor dem Kartenaufbau die Seite neu.
- Bedienung mit Tastatur und Hilfstechnik (Prüfung gegen Googles „Modern Web
  Guidance“): Popups schließen mit Esc und geben den Fokus an die Karte zurück;
  Karte und Kartenknöpfe zeigen einen sichtbaren Fokus, auch bei erzwungenen
  Farben; Suchergebnisse und „Adresse kopiert“ werden angesagt, nach der
  Trefferwahl bleibt der Fokus im Suchfeld; eine IME-Eingabe löst keine Suche
  mehr aus; die letzte aktive Kategorie bleibt erreichbar und sagt, warum sie
  sich nicht abwählen lässt; Kategorien als Gruppe, Seite mit `main` und
  `search`.
- Darstellung: Schriftgrößen in rem und die Umbruchgrenze in em, damit die
  Schriftgröße des Browsers wirkt; Ränder von Suchfeld und Farbfeldern mit
  genug Kontrast; die Farbfelder der Legende behalten bei erzwungenen Farben
  ihre Farbe; die Kategoriezeilen stehen wie gedacht (eine allgemeinere
  CSS-Regel hatte sie überschrieben); der Standortpunkt pulsiert nicht, wenn
  weniger Bewegung eingestellt ist.
- Über-Seite: Das Gesetzeszitat zeigt § 5 Abs. 2 wieder als nummerierte Liste
  (lief als ein Absatz durch), die Tabelle hat einen Kopf, die häufigen Fragen
  sind Überschriften, die Anschrift steht zeilenweise, die Textspalte ist auf
  etwa 80 Zeichen begrenzt und lange Wörter brechen um.
- Der Link „Über diese Karte“ trug den Kartenausschnitt in der Abfragezeile
  (`about.html?karte=…`). Damit stand er im Zugriffsprotokoll des Servers,
  nach „Mein Standort“ also die eigene Position, entgegen der Zusage auf der
  Über-Seite. Jetzt reist er im Fragment (`about.html#karte=…`), das der
  Browser nicht an den Server schickt.
- `deploy/bin/check_access_log.sh` zeigte mit seinen Vorgaben auf alte Pfade
  und prüfte die Aufbewahrungsfrist in der Datei im Repo statt in der Kopie,
  die der Server ausführt. Die Betriebsskripte nennen die beiden Einheiten
  der Zugriffsverdichtung jetzt richtig.

## [2.1.0] - 2026-11-17

Eine weitere Ebene, Pflege der Abhängigkeiten und eine Fehlermeldung, wo die
Seite bisher schwieg. Verfahren, Zonengeometrie und Kachelvertrag sind
gegenüber 2.0.0 unverändert.

### Hinzugefügt

- Ebene „Örtliche Verbote“ (lila): kommunale Konsumverbote außerhalb von
  § 5 KCanG mit Fläche und Laufzeit, von Hand gepflegt in
  `config/sonderzonen.toml`, gezeichnet von `scripts/sonderzonen.py` aus den im
  Rechtsakt genannten Straßen (Overpass) nach `viewer/sonderzonen.json`. Zum
  Start: Nürnberg Hauptbahnhof (CanVVO, Art. 30 LStVG) und München Alter
  Botanischer Garten (ACVV). Der Viewer zeigt nur, was am heutigen Tag gilt.
  Auf der Karte seit dem 13. Oktober 2026.

### Geändert

- Abhängigkeiten: i_overlay 9.0.1, shapely 2.2.0, pyarrow 26.0.0, pyproj 3.8.0,
  ruff 0.17.0, hypothesis, types-geopandas, toml-Crates, setup-uv 10.3.0. Die
  Zonengeometrie bleibt gleich: die Düsseldorf-Zonen aus i_overlay 9.0.0 und
  9.0.1 sind byte-identisch (`bubatz verify identical`, 2 715 Bänder).
- Abhängigkeiten nach den Sicherheitsmeldungen vom Oktober 2026: certifi
  2026.10.23 und webpki-roots 1.0.11 (ohne die emSign-Wurzeln, deren
  Zwischenzertifikate beim eMudhra-Vorfall kompromittiert wurden),
  rustls-webpki 0.103.16 (misstraut diesen Zwischenzertifikaten), rustls
  0.23.46, arrow-data 60.1.0 (mit arrow-buffer und arrow-schema), ctutils
  0.4.8, zstd 0.14.3 (mit zstd-safe 8.2.0 und zstd-sys 2.1.2, Parquet-
  Kompression). Betroffen war der tägliche PBF-Download über HTTPS. Die
  Zonengeometrie bleibt gleich: Düsseldorf-Zonen aus altem und neuem Lock
  sind byte-identisch (`bubatz verify identical`, 2 715 Bänder).
- Abhängigkeiten: i_overlay 9.1.0, pmtiles 0.25.0, serde_json 1.0.154,
  proptest 1.12.0, hypothesis 6.170.0, pydantic-settings 2.16.0, ruff 0.17.1,
  numpy 2.5.4, types-geopandas, setup-uv 10.3.3, rust-cache 2.9.3; dazu tokio
  1.54.1 (RUSTSEC-2026-0386, `AsyncFd`-Konstruktoren). pmtiles 0.25 hat
  `add_raw_tile` gestrichen, betroffen war nur ein Testhelfer. Zonengeometrie
  und Kacheln bleiben gleich: Düsseldorf-Zonen aus altem und neuem Lock sind
  byte-identisch (`bubatz verify identical`, 2 715 Bänder), das daraus gebaute
  `zonen.pmtiles` ist sha256-gleich.
- Tests laufen auf Ubuntu 26.04 (glibc 2.43), im Workflow als Fassung genannt
  statt `ubuntu-latest`. Die neue glibc rundet `asinh` korrekt; dadurch
  verschieben sich 731 von 9 998 Referenzpunkten der Projektion im Rechtswert
  um höchstens 2 ULP (2,3e-10 m). Der Code ist unverändert, die neuen Bits
  sind der Maßstab: `tests/data/proj_points.json` trägt jetzt pyproj unter
  glibc 2.43 und daneben die bisherige Generation (glibc 2.39 bis 2.41), der
  Test verlangt höchstens 10 nm Abstand zu pyproj und 90 % Bitgleichheit mit
  einer der Generationen. Der Extrakt-Test (`tests/extract_tiny.rs`)
  vergleicht das Gerüst der WKB exakt und jede Koordinate bis 10 nm statt
  byte-gleich. Neu: `scripts/proj_reference.py` erzeugt und prüft die
  Referenz. Die Karte ändert sich dadurch nicht.
- Abhängigkeiten: pmtiles 0.28.1, arrow und parquet 60.1.0, toml 1.2.0,
  flate2 1.1.11, pyarrow 26.0.1, hypothesis 6.170.14, pydantic-settings
  2.16.2, ruff 0.17.4, types-geopandas. pmtiles liest lokale Archive seit 0.27
  mit positionierten Lesezugriffen statt über ein Speicherabbild;
  `bubatz serve` bleibt beim Speicherabbild (`new_with_mmap_path`), sein
  Verhalten ändert sich nicht. Zonengeometrie und Kacheln bleiben gleich:
  Düsseldorf-Zonen aus altem und neuem Lock sind byte-identisch
  (`bubatz verify identical`, 2 715 Bänder), das daraus gebaute
  `zonen.pmtiles` ist sha256-gleich. Die Zellendateien unterscheiden sich
  nur im Fuß der Parquet-Datei (Versionsstempel der Bibliothek), ihr Inhalt
  ist gleich.
- Über-Seite und README nennen die Zahlen des Laufs vom 17. November 2026
  (496 217 Einrichtungen, 39,6 Millionen Gebäude, Archiv 372 MB) statt dreier
  verschiedener Stände; die Zonenfläche steht als runder Wert da. Der Absatz
  zur Hindernissuche beschreibt den Gebäudespeicher auf der Platte statt des
  früheren R-Baums.

### Behoben

- Ohne WebGL blieb die Karte stumm bei „Karte lädt …“ stehen, der Fehler stand
  nur in der Konsole. Jetzt sagt die Seite, woran es liegt und was hilft; dasselbe
  gilt für jeden anderen Abbruch beim Start und für abgeschaltetes JavaScript.

## [2.0.0] - 2026-10-13

Erste Veröffentlichung. Was sie kann, steht in `README.md`.

Die Zählung beginnt bei 2: die 1 war die Python-Fassung des Verfahrens aus
der Bachelorarbeit, die nie veröffentlicht wurde; 2.0.0 ist der Rust-Port.
Die Nummer steht in `rust/Cargo.toml`; `bubatz --version`, `stand.json`
(`pipeline_version`) und die Fußzeile der Über-Seite zeigen sie.
