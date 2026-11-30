#!/usr/bin/env python3
"""Meldet Adressen aus viewer/sitemap.xml per IndexNow (Bing, Yandex u. a.).

Der Schluessel ist keine Zugangsdatei: IndexNow verlangt, dass er oeffentlich unter
https://<Domain>/<Schluessel>.txt liegt (viewer/<Schluessel>.txt, Inhalt = Schluessel). Er
beweist nur, dass die Seite der Domain gehoert.

    scripts/indexnow.py            # zeigt nur, was gesendet wuerde
    scripts/indexnow.py --senden   # sendet (erst, wenn die Schluesseldatei live ist)
"""

from __future__ import annotations

import json
import pathlib
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[1]
VIEWER = ROOT / "viewer"
HOST = "bubatzblick.de"
ENDPUNKT = "https://api.indexnow.org/indexnow"


def schluessel() -> str:
    dateien = [p for p in VIEWER.glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}", p.stem)]
    if len(dateien) != 1:
        raise SystemExit("genau eine viewer/<32 Hexzeichen>.txt erwartet")
    key = dateien[0].stem
    if dateien[0].read_text(encoding="utf-8").strip() != key:
        raise SystemExit("Inhalt der Schluesseldatei weicht vom Dateinamen ab")
    return key


def adressen() -> list[str]:
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    wurzel = ET.parse(VIEWER / "sitemap.xml").getroot()
    return [(e.text or "").strip() for e in wurzel.findall("sm:url/sm:loc", ns)]


def main() -> None:
    key = schluessel()
    urls = adressen()
    body = {
        "host": HOST,
        "key": key,
        "keyLocation": f"https://{HOST}/{key}.txt",
        "urlList": urls,
    }
    print(f"{len(urls)} Adressen, Schluessel {key[:6]}..., Datei {body['keyLocation']}")
    if "--senden" not in sys.argv:
        print("Trockenlauf; mit --senden senden.")
        return
    req = urllib.request.Request(
        ENDPUNKT,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print("Antwort", r.status)
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, e.read().decode()[:200])


if __name__ == "__main__":
    main()
