# Technik: Rechnung, Zahlen und Betrieb

Wie BubatzBlick die Verbotszonen aus OpenStreetMap berechnet, mit welchen Zahlen und wie die Seite läuft.
Was die Zonen rechtlich bedeuten, steht auf der [Über-Seite](../about.html); Datenschutz und Kontakt haben
eigene Seiten ([Datenschutz](../datenschutz/), [Impressum](../impressum/)).

## Wie die Zonen berechnet werden

Das Gesetz spricht von **Sichtweite**, nicht von Abstand. Die 100 m sind
eine Obergrenze: Weiter als 100 m vom Eingangsbereich entfernt gilt
nichts mehr als Sichtweite — näher dran kommt es darauf an, ob man die
Einrichtung tatsächlich sehen kann. Die Bubatzkarte 2.0 rechnet genau das:

1. Aus OpenStreetMap werden alle Einrichtungen der genannten Arten und alle
   **Gebäudegrundrisse** Deutschlands geladen (rund 500 000 Einrichtungen,
   knapp 40 Millionen Gebäude).
2. Entlang der gesamten Umrisslinie jeder Einrichtung werden alle 0,5 m
   Beobachterpunkte gesetzt. Weil OpenStreetMap den „Eingangsbereich“
   meist nicht kennt, gilt die **ganze Kontur** als Eingangsbereich — das
   macht die Zone eher größer als kleiner.
3. Für jeden Punkt wird exakt berechnet, welche Fläche im Umkreis von 100 m
   von dort aus sichtbar ist, wenn Gebäude die Sicht verdecken. Bäume,
   Mauern, Zäune, Hecken und Geländeformen werden **nicht** als
   Sichthindernis gewertet — auch das vergrößert die Zone.
4. Die Sichtfelder aller Punkte werden vereinigt, um eine kleine
   Sicherheitsmarge (0,5 m) nach außen erweitert und mit 2 m Zuschlag für
   die Lagegenauigkeit der OSM-Daten versehen.

Das Ergebnis ist bewusst **konservativ**: Wo die Karte weiß ist, ist man
nach diesem Modell sicher außerhalb der Sichtweite. Wo sie rot ist, *kann*
ein Verbot gelten — die Karte kann kein Gebüsch und keinen Bauzaun kennen,
der die Sicht in Wirklichkeit versperrt.

Ab Zoomstufe 14 sind die Gebäude selbst aus dem Rot herausgeschnitten:
Rot endet an der Hauswand. In kleineren Maßstäben sind die Flächen für die
Darstellung vergröbert (immer nach außen, nie nach innen).

Das Verfahren folgt der Bachelorarbeit von **Oliver Kleisch**, <cite>2D-Sichtbarkeit
anhand von Gebäudekonturen aus Openstreetmaps</cite> (Heinrich-Heine-Universität
Düsseldorf, Juni 2025), [als PDF, 3 MB](../kleisch-2025-2d-sichtbarkeit-osm.pdf).

## Für Informatikerinnen und Informatiker: die Algorithmen

Wer es genauer wissen will — die Berechnung ist freie Software (siehe
[Lizenzen](../about.html#lizenzen-und-weiterverwendung)), hier die Bausteine:

- **Sichtbarkeitspolygon.** Für jeden Beobachterpunkt wird das
  [Sichtbarkeitspolygon](https://de.wikipedia.org/wiki/Sichtbarkeitspolygon)
  gegenüber den Gebäudekanten in Reichweite mit einem **Rotationssweep**
  berechnet (Winkelsortierung der Kanten-Endpunkte, Sweep über den
  Vollkreis mit einer nach Entfernung geordneten Menge aktiver Kanten,
  O(n log n) je Punkt). Klassische Referenzen: D. T. Lee, <cite lang="en">Visibility of a
  simple polygon</cite>, Computer Vision, Graphics, and Image Processing 22
  (1983); T. Asano, <cite lang="en">An efficient algorithm for finding the visibility
  polygon for a polygonal region with holes</cite>, IEICE Transactions E68
  (1985); P. J. Heffernan, J. S. B. Mitchell, <cite lang="en">An optimal algorithm for
  computing visibility in the plane</cite>, SIAM Journal on Computing 24 (1995).
  Die Bachelorarbeit verwendet die <i lang="en">triangular expansion</i> (F. Bungiu,
  M. Hemmer, J. Hershberger, K. Huang, A. Kröller, <cite lang="en">Efficient computation
  of visibility polygons</cite>, [arXiv:1403.3905](https://arxiv.org/abs/1403.3905),
  2014, in CGAL implementiert); der Sweep war für viele Punkte in
  derselben Szene die einfachere, exakt nachrechenbare Wahl.
- **Hindernissuche.** Die knapp 40 Millionen Gebäude liegen nach
  1-km-Kacheln sortiert auf der Platte; je Rechenzelle wird nur gelesen, was
  in ihrem Suchkasten liegt. Je Einrichtung werden alle Grundrisse im Umkreis
  von 102 m geholt und verschmolzen. So kommt die Rechnung für ganz
  Deutschland mit 8 GB Arbeitsspeicher aus.
- **Vereinigung und Marge.** Die Punktpolygone werden mit exakter
  Ganzzahlarithmetik vereinigt
  ([Boolesche Operationen auf Polygonen](https://en.wikipedia.org/wiki/Boolean_operations_on_polygons),
  Rust-Bibliothek [iOverlay](https://github.com/iShape-Rust/iOverlay)); die
  Sicherheitsmarge ist eine
  [Minkowski-Summe](https://de.wikipedia.org/wiki/Minkowski-Summe) mit
  einem 200-Eck als Kreis. Fließkomma-Rundung, die Löcher „zuschmiert“
  oder Flächen verliert, gibt es dadurch nicht.
- **Konservativität als Test.** Die Zusicherungen — Zone enthält die
  Quelle und den gebäudefreien Kreis, deckt eine vierfach dichtere
  Abtastung ab, wird durch zusätzliche Hindernisse nie größer, ist
  deterministisch bis aufs Byte und invariant unter Drehung/Verschiebung —
  sind automatisierte Tests an eingefrorenen realen Objekten. Ein
  Ankerobjekt in Düsseldorf muss bei jeder Veröffentlichung dieselbe
  Fläche ergeben.
- **Inkrementell.** Jede Zone trägt einen Inhaltsschlüssel
  ([BLAKE2b](https://de.wikipedia.org/wiki/BLAKE_(Hashfunktion)) über
  Kontur, Hindernisse in Reichweite und Parameterversion). Beim täglichen
  Lauf wird nur neu gerechnet, was sich in OpenStreetMap geändert hat —
  typisch 0,1 % der Objekte; ganze 2-km-Zellen werden per Fingerabdruck
  übernommen.
- **Kacheln.** Die Zonen werden je Zoomstufe *einseitig* vereinfacht
  ([Douglas-Peucker](https://de.wikipedia.org/wiki/Douglas-Peucker-Algorithmus)
  plus Puffer, sodass jede Vereinfachung eine Obermenge bleibt), mit
  [tippecanoe](https://github.com/felt/tippecanoe) zu
  [Vektorkacheln](https://github.com/mapbox/vector-tile-spec) gerendert
  und als eine einzige [PMTiles](https://github.com/protomaps/PMTiles)-Datei
  ausgeliefert, aus der der Browser per HTTP-Range-Anfragen nur die
  sichtbaren Kacheln liest. Anzeige mit
  [MapLibre GL JS](https://maplibre.org); die Hintergrundkarte ist ein
  [Protomaps](https://docs.protomaps.com)-Ausschnitt für Deutschland
  (5,7 GB, Zoom 0–15), ebenfalls eine PMTiles-Datei. Gerechnet wird in ETRS89 / UTM
  32N ([EPSG:25832](https://epsg.io/25832)), metrisch und bundesweit
  einheitlich.

## Zahlen

| Kennzahl | Wert |
|---|---|
| Einrichtungen (Verbotsobjekte) | 496 217 |
| Gebäudegrundrisse als Hindernisse | 39,6 Millionen |
| Beobachterpunkte insgesamt | rund 190 Millionen (Median 235 je Einrichtung, Kontur rund 96 000 km; gemessen im September 2026) |
| Rechenzellen | 52 955 à 2 km × 2 km |
| Fläche aller Zonen | rund 11 400 km², 3,2 % der Fläche Deutschlands (jede Stelle einmal gezählt; je Einrichtung einzeln gezählt, Überlappungen mehrfach, rund 20 000 km²) |
| Vollständige Neuberechnung | 4 h 45 min auf dem Server (4 vCPU, 8 GB; zuletzt im Oktober 2026), ~2 h auf 16 Threads |
| Tägliche Aktualisierung | 22 min auf dem Server, davon 12 min Rechnen |
| Arbeitsspeicher, Spitze | ~5 GB |
| Kachelarchiv | 372 MB, Zoom 8–14 |
| Stand | täglicher Lauf auf dem Server am 17. November 2026; der heutige Datenstand steht auf der [Über-Seite](../about.html#daten-aktualitat-genauigkeit) |

### Zonenfläche je Bundesland

Wie viel Fläche je Land in Sichtweite einer Einrichtung liegt, jede Stelle
einmal gezählt, auch wo sich mehrere Zonen überlappen. Fußgängerzonen und
örtliche Verbote sind nicht enthalten. Die Landesgrenzen stammen aus
OpenStreetMap, der Anteil bezieht sich auf die amtliche Fläche des Landes
([Statistisches Bundesamt, Tabelle 33111-0008](https://www-genesis.destatis.de/datenbank/online/statistic/33111/table/33111-0008)).
Die Stadtstaaten liegen vorn: viele Einrichtungen auf wenig Fläche. Stand:
Lauf vom 24. November 2026.

| Land | Zonen | Anteil an der Landesfläche |
|---|--:|--:|
| Berlin | 205 km² | 23,0 % |
| Hamburg | 125 km² | 16,5 % |
| Bremen | 55 km² | 13,2 % |
| Nordrhein-Westfalen | 2 046 km² | 6,0 % |
| Saarland | 127 km² | 4,9 % |
| Baden-Württemberg | 1 563 km² | 4,4 % |
| Hessen | 804 km² | 3,8 % |
| Rheinland-Pfalz | 645 km² | 3,3 % |
| Schleswig-Holstein | 501 km² | 3,2 % |
| Sachsen | 552 km² | 3,0 % |
| Bayern | 2 039 km² | 2,9 % |
| Niedersachsen | 1 377 km² | 2,9 % |
| Thüringen | 343 km² | 2,1 % |
| Sachsen-Anhalt | 321 km² | 1,6 % |
| Brandenburg | 431 km² | 1,5 % |
| Mecklenburg-Vorpommern | 285 km² | 1,2 % |
| **Deutschland** | **11 425 km²** | **3,2 %** |

Für einzelne Städte gibt es eigene Seiten mit Karte, Parks, Plätzen und den Regeln vor Ort:
[Kiffen in deutschen Städten](../stadt/).
