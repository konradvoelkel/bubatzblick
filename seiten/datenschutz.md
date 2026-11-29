# Datenschutz

Was die Seite protokolliert, wozu, und wie lange.

Die Seite setzt keine Cookies, verwendet kein Tracking und keine
Werbung. Die Seite selbst kommt von einem eigenen Server bei Hetzner
(Deutschland), Kartendaten und Hintergrundkarte kommen aus einem Speicher
bei Cloudflare (R2, Rechenzentrum EU); beide verarbeiten dabei als
Auftragsverarbeiter Ihre IP-Adresse, wie jeder Hoster
([Hetzner](https://www.hetzner.com/de/legal/privacy-policy/),
[Cloudflare](https://www.cloudflare.com/privacypolicy/)). Für die Kartendaten bei Cloudflare wird kein Protokoll
ausgewertet.

## Was der eigene Server protokolliert

Der Server schreibt ein Zugriffsprotokoll. Eine Zeile darin enthält den
Zeitpunkt, Methode, Host und Protokoll der Anfrage, die angefragte Adresse samt
allem hinter einem „?“, TLS-Version und Verschlüsselung, Antwortcode, Größe
und Dauer der Antwort sowie die Kopfzeilen der Anfrage, darunter die
Browserkennung (User-Agent) und die Seite, von der Sie gekommen sind
(Referer). Cookies, Anmeldedaten und die Sprachwahl des Browsers werden vor
dem Schreiben entfernt. Vollständige IP-Adressen enthält das Protokoll
nicht: die Adresse wird schon beim Schreiben gekürzt (IPv4 auf die ersten drei
Blöcke, IPv6 auf die ersten 48 Bit), lässt sich also keinem Anschluss mehr
zuordnen.

Einmal am Tag wird dieses Protokoll zu Tageszahlen verdichtet und dabei
geleert — eine Protokollzeile liegt damit höchstens bis zum nächsten Lauf auf
dem Server, in der Regel weniger als 48 Stunden.

Die Tageszahlen enthalten **keine** Adressen und keine Browserkennungen, und
von den Seitenpfaden nur die der Städteseiten. Je Tag bleibt stehen: Zahl der
Anfragen, Aufrufe der Karte, der Über-Seite und je Stadt der Städteseiten, für
die Städte ohne eigene Seite die Zahl der Stimmen (je Stadt die
unterschiedlichen gekürzten Adressen, die über „Welche Stadt sollen wir noch
ausführlicher beschreiben?“ kamen), Zahl der unterschiedlichen gekürzten
Adressen als Näherung für „Besucher", Zahl der erkannten Bots, übertragene Bytes, die
Anzahl der Antworten je Statusklasse und die zehn häufigsten fremden Websites,
von denen Besucher kamen. Diese Tageszahlen werden nach **400 Tagen** gelöscht,
damit ein Jahresvergleich möglich bleibt und nicht mehr.

Daraus entsteht eine kleine Statistikseite für den Betrieb — Laufzeiten der
Berechnung, Größe des Kartenarchivs, die Tageszahlen von oben. Sie ist nicht
verlinkt und enthält nichts, was über diese Zahlen hinausgeht.

Es gibt keine Analysedienste, keine Zählpixel und keine Weitergabe dieser
Zahlen an Dritte. Beim Laden und Bewegen der Karte wird **nichts** von anderen
Servern nachgeladen — auch die Hintergrundkarte kommt aus einer eigenen Kopie
(Protomaps), nicht von openstreetmap.org. Die einzige Ausnahme ist die
Ortssuche: Wenn Sie einen Suchbegriff eingeben und absenden, geht er zusammen
mit Ihrer IP-Adresse an den Geocoder Nominatim der OpenStreetMap Foundation
(nominatim.openstreetmap.org, Vereinigtes Königreich;
[Datenschutzerklärung der OSMF](https://wiki.osmfoundation.org/wiki/Privacy_Policy)).
Mehr als den Suchbegriff bekommt der Dienst nicht, beim Tippen wird nichts
gesendet, und wer die Suche nicht benutzt, löst diesen Aufruf nie aus. Der
Link „In OpenStreetMap ansehen“ im Popup einer Zone ist ein gewöhnlicher Link:
Er lädt nichts nach, sondern führt erst, wenn Sie ihn anklicken, zu
openstreetmap.org. Der
aktuelle Kartenausschnitt steht in der Adresszeile (nach dem `#`) und wird nur
übertragen, wenn Sie die Adresse selbst weitergeben. „Mein Standort“ fragt die
Position nach Ihrer Freigabe über den Browser ab; die Seite sendet sie nirgendwohin.
Die Karte springt dorthin und lädt die Kacheln für diesen Ausschnitt wie für
jeden anderen.
