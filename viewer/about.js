// Von deploy/bin/build_about.py erzeugt -- nicht von Hand aendern.
(async () => {
  // Alte Anker der Ueber-Seite, die jetzt auf einer eigenen Seite stehen. Nur auf der
  // Ueber-Seite selbst (body[data-seite=ueber]) und nur, wenn der Anker dort fehlt.
  const umzug = {
  "wie-die-zonen-berechnet-werden": "technik/#wie-die-zonen-berechnet-werden",
  "fur-informatikerinnen-und-informatiker-die-algorithmen": "technik/#fur-informatikerinnen-und-informatiker-die-algorithmen",
  "zahlen": "technik/#zahlen",
  "zonenflache-je-bundesland": "technik/#zonenflache-je-bundesland",
  "datenschutz": "datenschutz/",
  "was-der-eigene-server-protokolliert": "datenschutz/#was-der-eigene-server-protokolliert",
  "kontakt-und-impressum": "impressum/"
};
  if (document.body.dataset.seite === "ueber") {
    const anker = decodeURIComponent(location.hash.slice(1));
    if (anker && umzug[anker] && !document.getElementById(anker)) {
      location.replace(umzug[anker]);
      return;
    }
  }
  const cfg = Object.assign({ stand: "stand.json" }, window.BUBATZ_CONFIG || {});
  const el = document.getElementById("stand");
  if (el) {
    try { const r = await fetch(cfg.stand); const j = await r.json();
      el.textContent = (j.pbf_timestamp || "").slice(0, 10)
        + " (veröffentlicht " + (j.published || "").slice(0, 10) + ")"; }
    catch (e) { el.textContent = "unbekannt"; }
  }
  // Der Ausschnitt reist als #karte=<hash> mit und geht so zurueck: vorher
  // stand man nach "Zur Karte" wieder im Anfangsausschnitt. Im Fragment, nie in
  // der Query: das Fragment schickt der Browser nicht an den Server.
  const karte = new URLSearchParams(location.hash.slice(1)).get("karte");
  if (karte) {
    for (const a of document.querySelectorAll("a.zur-karte")) {
      a.href = a.getAttribute("href").split("#")[0] + "#" + karte;
    }
  }
  const m = document.getElementById("mail"), u = "kontakt",
        d = ["bubatzblick", "de"].join(".");
  if (m) {
    const a = document.createElement("a"); a.href = "mailto:" + u + "@" + d;
    a.textContent = u + "@" + d; m.replaceWith(a);
  }
})();
