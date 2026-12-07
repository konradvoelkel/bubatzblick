"""Der Ablauf des Tors an einem echten kleinen Git-Repository, GitHub als Attrappe."""

from __future__ import annotations

import datetime as dt
import difflib
import subprocess
from pathlib import Path

import pytest

from bubatzpflege.ablage import schreibe
from bubatzpflege.modelle import Befund, Bericht, Kandidat, Offene, PruefErgebnis
from bubatzpflege.torlauf import TorFehler, torlauf

HEUTE = dt.date(2026, 11, 5)
SEITE = "Bussgeld 50 Euro.\n"
# Statt der echten Generatoren: schreibt die Seite als HTML unter viewer/.
BAU = (
    "import pathlib\n"
    "r = pathlib.Path(__file__).resolve().parents[2]\n"
    "t = (r / 'staedte/a.md').read_text()\n"
    "(r / 'viewer/a.html').write_text('<p>' + t.strip() + '</p>\\n')\n"
)


def git(wo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(wo), *args], check=True, capture_output=True, text=True
    ).stdout


class GitHubAttrappe:
    def __init__(self) -> None:
        self.prs: list[tuple[str, str, str]] = []
        self.issues: list[tuple[str, str]] = []

    def umgebung(self) -> dict[str, str]:
        return {}

    def pull_request(self, zweig: str, titel: str, text: str) -> str:
        self.prs.append((zweig, titel, text))
        return "https://github.test/pr/1"

    def issue(self, titel: str, text: str) -> str:
        self.issues.append((titel, text))
        return "https://github.test/issues/2"


@pytest.fixture
def fern(tmp_path: Path) -> Path:
    quelle = tmp_path / "quelle"
    for pfad, inhalt in {
        "staedte/a.md": SEITE,
        "viewer/a.html": "<p>Bussgeld 50 Euro.</p>\n",
        "deploy/bin/build_staedte.py": BAU,
    }.items():
        schreibe(quelle / pfad, inhalt)
    git(quelle, "init", "-q", "-b", "master")
    git(quelle, "add", "-A")
    git(quelle, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "start")
    fern = tmp_path / "fern.git"
    git(tmp_path, "clone", "-q", "--bare", str(quelle), str(fern))
    return fern


def diff(datei: str, vorher: str, nachher: str) -> str:
    return "".join(
        difflib.unified_diff(
            vorher.splitlines(True), nachher.splitlines(True), f"a/{datei}", f"b/{datei}"
        )
    )


def ausgabe(tmp_path: Path, aenderungen: str, meldungen: list[str]) -> Path:
    ziel = tmp_path / "aus"
    befund = Befund(
        url="https://stadt.de/a", ersetzungen=[], meldungen=meldungen, abbruch="", kosten_usd=0
    )
    bericht = Bericht(
        datum=HEUTE,
        anzahl_quellen=1,
        neu_aufgenommen=0,
        ohne_stand=[],
        meldungen=[],
        fristen=[],
        pruefung=PruefErgebnis(befunde=[befund], ungeprueft=[], kosten_usd=0),
    )
    kandidat = Kandidat(url="https://stadt.de/a", fundstellen=(), alt="a", neu="b", seit=HEUTE)
    schreibe(ziel / "bericht.json", bericht.model_dump_json())
    schreibe(ziel / "aenderungen.diff", aenderungen)
    schreibe(ziel / "offen.json", Offene(kandidaten={kandidat.url: kandidat}).model_dump_json())
    return ziel


def offene(aus: Path) -> int:
    return len(Offene.model_validate_json((aus / "offen.json").read_bytes()).kandidaten)


def test_diff_wird_gebaut_gepusht_und_als_pr_angelegt(tmp_path: Path, fern: Path) -> None:
    aus = ausgabe(tmp_path, diff("staedte/a.md", SEITE, "Bussgeld 100 Euro.\n"), [])
    github = GitHubAttrappe()
    url = torlauf(str(fern), aus, tmp_path / "arbeit", github, frozenset())
    assert url == "https://github.test/pr/1"
    zweig = github.prs[0][0]
    assert zweig == "pflege/2026-11-05"
    assert git(fern, "show", f"{zweig}:viewer/a.html") == "<p>Bussgeld 100 Euro.</p>\n"
    assert git(fern, "show", "master:staedte/a.md") == SEITE
    assert offene(aus) == 0


def test_zweiter_lauf_am_selben_tag_nimmt_einen_neuen_zweig(tmp_path: Path, fern: Path) -> None:
    github = GitHubAttrappe()
    for nr, neu in enumerate(("Bussgeld 100 Euro.\n", "Bussgeld 200 Euro.\n")):
        aus = ausgabe(tmp_path, diff("staedte/a.md", SEITE, neu), [])
        torlauf(str(fern), aus, tmp_path / f"arbeit{nr}", github, frozenset())
    assert [p[0] for p in github.prs] == ["pflege/2026-11-05", "pflege/2026-11-05-2"]


def test_nur_meldungen_ergeben_ein_issue(tmp_path: Path, fern: Path) -> None:
    aus = ausgabe(tmp_path, "", ["Bitte ansehen"])
    github = GitHubAttrappe()
    assert torlauf(str(fern), aus, tmp_path / "arbeit", github, frozenset())
    assert not github.prs and "Bitte ansehen" in github.issues[0][1]
    assert offene(aus) == 0


def test_ohne_befund_passiert_nichts(tmp_path: Path, fern: Path) -> None:
    aus = ausgabe(tmp_path, "", [])
    github = GitHubAttrappe()
    assert torlauf(str(fern), aus, tmp_path / "arbeit", github, frozenset()) == ""
    assert not github.prs and not github.issues
    assert offene(aus) == 0


@pytest.mark.parametrize(
    "boese",
    [
        diff("deploy/bin/build_staedte.py", BAU, BAU + "raise SystemExit('gekapert')\n"),
        diff("staedte/a.md", SEITE, "<script>x</script>\n"),
        "--- /dev/null\n+++ b/staedte/neu.md\n@@ -0,0 +1 @@\n+x\n",
    ],
)
def test_verbotenes_diff_ergibt_nur_ein_issue(tmp_path: Path, fern: Path, boese: str) -> None:
    aus = ausgabe(tmp_path, boese, [])
    github = GitHubAttrappe()
    with pytest.raises(TorFehler):
        torlauf(str(fern), aus, tmp_path / "arbeit", github, frozenset())
    assert not github.prs and len(github.issues) == 1
    assert "pflege/" not in git(fern, "branch", "--list")
    assert offene(aus) == 1


def test_untergeschobener_symlink_wird_nicht_gelesen(tmp_path: Path, fern: Path) -> None:
    # Der Lauf darf in ausgabe/ schreiben, das Tor hat dort Geheimnisse in Reichweite.
    aus = ausgabe(tmp_path, "", [])
    geheim = tmp_path / "geheim"
    geheim.write_text("PRIVATE KEY")
    (aus / "aenderungen.diff").unlink()
    (aus / "aenderungen.diff").symlink_to(geheim)
    github = GitHubAttrappe()
    with pytest.raises(TorFehler, match="Verweis"):
        torlauf(str(fern), aus, tmp_path / "arbeit", github, frozenset())
    assert not github.issues
