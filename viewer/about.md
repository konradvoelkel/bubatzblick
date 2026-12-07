# Über BubatzBlick

Die Karte zeigt die **Verbotszonen**: wo in Deutschland der öffentliche Konsum von Cannabis nach
§ 5 Abs. 2 des Konsumcannabisgesetzes (KCanG) verboten ist, weil eine
Schule, ein Kinderspielplatz, eine Kinder- oder Jugendeinrichtung, eine
öffentlich zugängliche Sportstätte oder eine Anbauvereinigung **in
Sichtweite** liegt. Rot ist die Fläche, von der aus eine solche Einrichtung
zu sehen sein kann — höchstens 100 m weit, und nur dort, wo kein Gebäude
die Sicht verdeckt.

**Die roten Zonen sind nicht die einzigen Orte, an denen Konsum verboten
ist.** Unabhängig vom Ort gilt § 5 Abs. 1 KCanG: Der Konsum in
unmittelbarer Gegenwart von Minderjährigen ist verboten — auf einer
weißen Fläche genauso wie auf einer roten. Dazu kommen Fußgängerzonen
zwischen 7 und 20 Uhr und militärische Bereiche (siehe unten).

Die Karte ist eine Orientierungshilfe, keine Rechtsauskunft. Sie beruht
auf freiwillig gesammelten Daten (OpenStreetMap) und einem Rechenmodell;
beides kann im Einzelfall falsch sein. Verantwortlich für das eigene
Verhalten bleibt jede und jeder selbst.

BubatzBlick, die „Bubatzkarte 2.0“, ist ein privates, nicht-kommerzielles
Projekt und unabhängig von der [Bubatzkarte](https://bubatzkarte.de) von
2023; was die beiden unterscheidet, steht weiter unten.

## Was rot ist — und was nicht

**Rot:** Konsumverbot in Sichtweite (§ 5 Abs. 2 Satz 1 Nr. 1–4 und 6 KCanG)
von den folgenden Einrichtungen. Die Liste wird beim Bauen dieser Seite aus
genau der Tag-Datei erzeugt, mit der die Karte gerechnet wird
([TAGS-DATEI EINBLENDEN]); sie kann daher nicht von der Karte abweichen.

[KATEGORIEN AUS tags.json EINBLENDEN]

**Nicht auf der Karte**, obwohl ebenfalls verboten:

- Konsum **in unmittelbarer Gegenwart von Minderjährigen** (§ 5 Abs. 1) —
  das hängt von Menschen ab, nicht von Orten, und gilt überall.
- Konsum in **Fußgängerzonen zwischen 7 und 20 Uhr** (§ 5 Abs. 2 Nr. 5) —
  keine Sichtweite, sondern eine Fläche mit Uhrzeit. Dafür gibt es eine
  eigene, zuschaltbare Ebene in Blau; sie zeigt `highway=pedestrian` aus
  OpenStreetMap unverändert, Flächen als Fläche und Wege als Linie, ohne
  Puffer. Das erfasst mehr, als das Gesetz meint — auch Parkwege und
  Bahnhofsvorplätze tragen dieses Merkmal —, denn das Verkehrszeichen
  „Fußgängerzone" ist nur bei 3,8 % der Objekte eingetragen. Fußgängerzonen,
  die in OpenStreetMap aus mehreren Teilen zusammengesetzt sind
  (Multipolygon-Relationen), sind ebenfalls erfasst: nach Stückzahl rund 5 %,
  nach Fläche fast die Hälfte dessen, was die einfachen Flächen ausmachen —
  es sind die großen Plätze. Umgekehrt fehlen in OpenStreetMap manche
  Fußgängerzonen, die eine Stadt amtlich nennt (in einer Satzung, einem
  Straßenverzeichnis, einer Widmung). Solche Abschnitte tragen wir von Hand nach
  (`config/fussgaengerzonen.toml`); sie stehen in derselben blauen Ebene, und ihr
  Popup nennt die Quelle. Sobald OpenStreetMap sie führt, fallen sie hier weg.
- **Örtliche Verbote außerhalb des KCanG.** Städte können auf eigener
  Rechtsgrundlage weitere Flächen belegen — in Bayern per Verordnung nach
  Art. 30 LStVG (Konsum und meist auch das Mitführen zum Konsum, befristet
  auf höchstens vier Jahre), anderswo per Allgemeinverfügung. Dafür gibt es
  eine eigene Ebene in **Lila**: eine von Hand gepflegte Liste der Rechtsakte
  mit Fläche und Laufzeit, derzeit die Cannabisverbotszone rund um den
  Nürnberger Hauptbahnhof und der Alte Botanische Garten in München. Die
  Grenzen sind aus den im Rechtsakt genannten Straßen und Plätzen
  näherungsweise gezeichnet; maßgeblich ist die amtliche Karte, die im Popup
  verlinkt ist. Gezeigt wird nur, was am heutigen Tag gilt. Verfügungen für
  ein Volksfest oder Stadtfest über wenige Tage nimmt die Karte nicht auf.
  Fehlt ein Rechtsakt, bitte mit Quelle melden (siehe „Fehler melden“).
- **Militärische Bereiche der Bundeswehr** (§ 5 Abs. 3).
- Alles, was in OpenStreetMap fehlt oder falsch eingetragen ist (siehe
  „Fehler melden“).

## Der Gesetzestext

> **§ 5 KCanG – Konsumverbot**
>
> (1) Der Konsum von Cannabis in unmittelbarer Gegenwart von Personen, die
> das 18. Lebensjahr noch nicht vollendet haben, ist verboten.
>
> (2) Der öffentliche Konsum von Cannabis ist verboten:
>
> 1. in Schulen und in deren Sichtweite,
> 2. auf Kinderspielplätzen und in deren Sichtweite,
> 3. in Kinder- und Jugendeinrichtungen und in deren Sichtweite,
> 4. in öffentlich zugänglichen Sportstätten und in deren Sichtweite,
> 5. in Fußgängerzonen zwischen 7 und 20 Uhr und
> 6. innerhalb des befriedeten Besitztums von Anbauvereinigungen und in
>    deren Sichtweite.
>
> Im Sinne von Satz 1 ist eine Sichtweite bei einem Abstand von mehr als
> 100 Metern von dem Eingangsbereich der in Satz 1 Nummer 1 bis 4 und 6
> genannten Einrichtungen nicht mehr gegeben.
>
> (3) In militärischen Bereichen der Bundeswehr ist der Konsum von Cannabis
> verboten.

Quelle: <cite>Konsumcannabisgesetz (KCanG)</cite>, § 5,
[gesetze-im-internet.de/kcang/__5.html](https://www.gesetze-im-internet.de/kcang/__5.html).

## Unterschied zur Bubatzkarte (2023)

Die [Bubatzkarte](https://bubatzkarte.de) (seit Juni 2023) war die
Inspiration für dieses Projekt; darüber hinaus gibt es keine Verbindung.
Sie zeichnet um jede Einrichtung einen Kreis mit einstellbarem Abstand
(Voreinstellung 100 m). Die Bubatzkarte 2.0 rechnet stattdessen die
tatsächliche Sichtweite durch die Bebauung. In Innenstädten sind die
Zonen dadurch deutlich kleiner — oft nur die Straßenzüge, von denen aus
man die Einrichtung sieht — und es gibt keinen Abstandsregler: Es gilt
allein die gesetzliche Sichtweite.

## Daten, Aktualität, Genauigkeit

- **Datenquelle:** [OpenStreetMap](https://www.openstreetmap.org), der
  Deutschland-Auszug von [Geofabrik](https://download.geofabrik.de). Die
  Karte wird **täglich** mit den Änderungen des Vortags neu berechnet;
  eine Korrektur in OpenStreetMap ist in der Regel nach ein bis zwei Tagen
  zu sehen. Stand der Daten: [STAND AUS stand.json EINBLENDEN].
- **Einrichtungen** werden über ihre OSM-Tags erkannt; welche, steht oben
  unter „Was rot ist“ — erzeugt aus [TAGS-DATEI EINBLENDEN] im Quellcode.
- **Grenznähe:** Einrichtungen im Ausland werden nicht berücksichtigt;
  Gebäude jenseits der Grenze verdecken in der Rechnung keine Sicht.
- **Fehlerquellen:** fehlende oder falsch getaggte Einrichtungen, fehlende
  Gebäude, Einrichtungen, die geschlossen sind, aber noch in OSM stehen,
  private Sportanlagen, die in OSM nicht als privat markiert sind.

## Fehler melden

- **Etwas fehlt oder ist falsch eingezeichnet?** Ein Klick auf eine rote
  Fläche nennt die Einrichtung, die sie verursacht, und führt mit „In
  OpenStreetMap ansehen“ direkt zu diesem Objekt. Das ist fast immer eine
  Frage der OpenStreetMap-Daten — und die kann jede und jeder selbst
  korrigieren, zum Beispiel mit den Apps
  [StreetComplete](https://streetcomplete.app) und
  [MapComplete](https://mapcomplete.org), und bitte nur, was es vor Ort
  gibt. BubatzBlick übernimmt die Änderung beim nächsten täglichen Lauf
  automatisch.
- **Die Karte selbst funktioniert nicht richtig?** E-Mail an die Adresse
  im [Impressum](impressum/).
- **Fehler in der Hintergrundkarte** (Straßen, Namen): ebenfalls
  OpenStreetMap.

## KI-Einsatz bei diesem Projekt

BubatzBlick ist mit Claude (Anthropic) gebaut, und der Quelltext weist das aus: Jeder Commit im
Repository trägt den Hinweis. Die KI hat geholfen, eine bestehende Rechnung in anderer Form
nachzubauen, etwa in Rust oder für wenig Arbeitsspeicher, und die Regeln zu 42 Städten und 13
Ländern mit Quelle und Stand zusammenzutragen. Nicht geleistet hat sie die Wahl des Verfahrens, das
Genauigkeit und Geschwindigkeit abwägt, und die Gestaltung der Karte; beides stammt vom Betreiber.

Auch beim Nachprüfen hilft KI: Ein Programm vergleicht die Quellen, sucht im Web nach Neuem und
schlägt Änderungen vor. Übernommen wird nur, was ein Mensch geprüft hat.

<p>POWERED BY BRAVE <img src="img/brave-logo-dark.svg" width="97" height="30" alt="Brave" style="vertical-align: middle"></p>

Die Recherche hat Lücken. Was als Datei vorliegt, ist schnell erfasst. Was nur gedruckt im Amtsblatt
verkündet wurde, musste von Hand gesucht werden, und das ist nicht überall geschehen. Wo das so ist,
steht bei der Angabe auf den Landesseiten „Sicherheit mittel“.

## Lizenzen und Weiterverwendung

- Kartendaten © [OpenStreetMap-Mitwirkende](https://www.openstreetmap.org/copyright),
  [ODbL 1.0](https://opendatacommons.org/licenses/odbl/). Die berechneten
  Verbotszonen sind eine daraus abgeleitete Datenbank und stehen ebenfalls
  unter der ODbL; das vollständige Kachelarchiv gibt es auf Anfrage
  (E-Mail an die Adresse im [Impressum](impressum/)).
- Die Texte und die Recherche (Regeln mit Quellen, Städte- und Landesseiten) stehen unter
  [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.de): Namensnennung
  „BubatzBlick“, nicht kommerziell, Weitergabe unter gleichen Bedingungen. Eine kommerzielle
  Nutzung der Texte ist nicht erlaubt. Gesetzestexte, Zitate und die OSM-Daten sind davon ausgenommen.
- Die Software (Berechnung und diese Seite) ist freie Software unter der
  [AGPL-3.0-or-later](https://www.gnu.org/licenses/agpl-3.0.de.html); der
  Quellcode liegt auf [GitHub](https://github.com/konradvoelkel/bubatzblick).
- Screenshots dürfen mit Quellenangabe „BubatzBlick / © OpenStreetMap-
  Mitwirkende“ frei verwendet werden.
- Hintergrundkarte: [Protomaps](https://protomaps.com) Basemap aus
  OpenStreetMap-Daten (ODbL), Stil `@protomaps/basemaps` (BSD-3-Clause),
  Schrift Noto Sans (SIL Open Font License); als eigene Kopie gehostet.

### Nutzung der Kacheln

Die Kartenkacheln unter `tiles.bubatzblick.de` sind für diese Seite da. Fremde Webseiten und
Apps sollen sie nicht direkt einbinden, und automatisierte Massenabrufe werden gesperrt; das
Projekt trägt die Abrufkosten selbst und kann sie für Dritte nicht tragen. Wer die Zonen
nachnutzen will, bekommt das vollständige Kachelarchiv (ODbL, mit Namensnennung und
Weitergabe unter gleichen Bedingungen) auf Anfrage (E-Mail an die Adresse im
[Impressum](impressum/)) und kann es selbst ausliefern.

## Häufige Fragen

### Wo ist Kiffen in Deutschland verboten?

Nach § 5 KCanG überall in unmittelbarer Gegenwart von Minderjährigen und in
militärischen Bereichen der Bundeswehr. Öffentlich verboten ist der Konsum
außerdem in Schulen, auf Kinderspielplätzen, in Kinder- und
Jugendeinrichtungen, in öffentlich zugänglichen Sportstätten und in
Anbauvereinigungen, jeweils auch in deren Sichtweite (höchstens 100 m vom
Eingangsbereich), sowie in Fußgängerzonen zwischen 7 und 20 Uhr. Einzelne
Städte verbieten weitere Flächen, etwa rund um den Nürnberger Hauptbahnhof.
BubatzBlick zeigt die Sichtweiten-Zonen und diese örtlichen Verbote; es ist
eine Orientierungshilfe, keine Rechtsauskunft.

### Ist das eine amtliche Karte?

Nein. Es ist ein privates,
nicht-kommerzielles Projekt einer Einzelperson auf Basis offener Daten;
keine Behörde und keine Hochschule stehen dahinter.

### Warum ist meine Straße rot, obwohl ich von dort keine Schule sehe?

Weil die Karte nur Gebäude als Sichthindernis kennt. Bäume, Mauern oder
ein Bahndamm dazwischen fehlen im Modell — die Karte irrt hier zur
sicheren Seite. Oder es liegt eine Einrichtung in der Nähe, die man
nicht als solche erkennt (eine Kita im Wohnhaus, ein Bolzplatz).

### Warum ist ein Ort weiß, an dem eine Kita ist?

Dann fehlt die Kita in
OpenStreetMap oder ist dort anders getaggt. Eintragen — nach ein bis zwei
Tagen ist sie auf der Karte.

### Auf einer weißen Fläche darf ich also konsumieren?

Nicht, wenn
Minderjährige in unmittelbarer Nähe sind (§ 5 Abs. 1), nicht in einer
Fußgängerzone zwischen 7 und 20 Uhr, nicht in militärischen Bereichen,
nicht in einer lila Zone — und nicht, wenn ein Hausrecht oder eine
örtliche Regel es verbietet, die die Karte nicht kennt.

### Warum gibt es keinen Abstandsregler?

Weil das Gesetz keinen Abstand
vorgibt, sondern die Sichtweite mit 100 m Obergrenze — und genau die wird
berechnet.

### Kann ich die Zonen für eigene Zwecke nutzen?

Ja, unter der ODbL (siehe
Lizenzen); das Archiv gibt es auf Anfrage.

## Weitere Seiten

- [Die 100-Meter-Regel erklärt](erklaerung/): Sichtweite, Gebäude, Fußgängerzone, mit Bildern.
- [Kiffen in deutschen Städten](stadt/): 42 Städteseiten mit den Regeln vor Ort.
- [Zusätzliche Verbote](zusatzverbote/): Kirmes, Weihnachtsmärkte, Parks und mehr;
  dazu [Stadien](stadion/) und [Hochschulen](hochschulen/).
- [Kategorien](kategorie/): wie viel Fläche Spielplätze und Schulen belegen; dazu
  [Fußgängerzonen: amtlich gegen OpenStreetMap](fussgaengerzonen/).
- [Die Bundesländer](land/): Zuständigkeit, Bußgeld und Rauchverbote nach Landesrecht.
- [Hilfe bei Cannabiskonsum](hilfe/): Beratung, Telefon und Rauchstopp.
- [Technik](technik/): wie die Zonen berechnet werden, Zahlen und Betrieb.
- [Blogbeitrag „Wo man nicht kiffen darf“](https://www.konradvoelkel.com/posts/bubatzblick-karte): wie die
  Karte entstanden ist, was sie nicht weiß und wie viel davon KI ist. Dazu
  die [Projektseite](https://www.konradvoelkel.com/pages/projects#bubatzblick) des Betreibers.
- [Datenschutz](datenschutz/) und [Impressum und Kontakt](impressum/).
