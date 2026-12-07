"""Offene Kandidaten fortschreiben, damit keine Aenderung verloren geht."""

from __future__ import annotations

import datetime as dt
from collections.abc import Collection, Iterable

from bubatzpflege.modelle import Aenderung, Kandidat, Offene


def nimm_auf(
    offen: Offene, aenderungen: Iterable[Aenderung], bekannt: Collection[str], heute: dt.date
) -> Offene:
    """Neue Aenderungen einarbeiten; Quellen, die nicht mehr im Repo stehen, fallen weg."""
    kandidaten = {url: k for url, k in offen.kandidaten.items() if url in bekannt}
    for aenderung in aenderungen:
        url = aenderung.quelle.url
        vorher = kandidaten.pop(url, None)
        alt = vorher.alt if vorher else aenderung.alt
        if alt == aenderung.neu:
            continue
        kandidaten[url] = Kandidat(
            url=url,
            fundstellen=aenderung.quelle.fundstellen,
            alt=alt,
            neu=aenderung.neu,
            seit=vorher.seit if vorher else heute,
        )
    return Offene(kandidaten=kandidaten)
