"""Als GitHub App anmelden und Pull Requests oder Issues anlegen."""

from __future__ import annotations

import base64
import json
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

API = "https://api.github.com"
_RECHTE = {"contents": "write", "pull_requests": "write", "issues": "write"}

Netz = Callable[[str, str, dict[str, str], bytes], tuple[int, bytes]]


class GitHubFehler(Exception):
    """Anmeldung oder API-Aufruf gescheitert."""


def _b64(daten: bytes) -> str:
    return base64.urlsafe_b64encode(daten).rstrip(b"=").decode()


def jwt(app_id: str, pem: bytes, jetzt: int) -> str:
    """Das kurzlebige Token, mit dem sich die App selbst ausweist. Raises GitHubFehler."""
    try:
        schluessel = serialization.load_pem_private_key(pem, password=None)
    except ValueError as fehler:
        raise GitHubFehler("Schluessel der App ist nicht lesbar") from fehler
    if not isinstance(schluessel, rsa.RSAPrivateKey):
        raise GitHubFehler("Schluessel der App ist kein RSA-Schluessel")
    # Etwas rueckdatiert gegen Uhrenabweichung; GitHub erlaubt hoechstens zehn Minuten.
    teile = ({"alg": "RS256", "typ": "JWT"}, {"iat": jetzt - 60, "exp": jetzt + 480, "iss": app_id})
    kopf_und_last = ".".join(_b64(json.dumps(t).encode()) for t in teile)
    signatur = schluessel.sign(kopf_und_last.encode(), padding.PKCS1v15(), hashes.SHA256())
    return f"{kopf_und_last}.{_b64(signatur)}"


class _OhneUmleitung(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args: object, **kwargs: object) -> None:
        return None


def _netz(methode: str, url: str, kopf: dict[str, str], daten: bytes) -> tuple[int, bytes]:
    anfrage = urllib.request.Request(url, data=daten, headers=kopf, method=methode)
    try:
        with urllib.request.build_opener(_OhneUmleitung).open(anfrage, timeout=60) as antwort:
            return antwort.status, antwort.read()
    except urllib.error.HTTPError as fehler:
        return fehler.code, fehler.read()
    except OSError as fehler:
        raise GitHubFehler(f"GitHub nicht erreichbar: {fehler}") from fehler


def _post(netz: Netz, pfad: str, ausweis: str, daten: object) -> dict[str, object]:
    kopf = {
        "Authorization": f"Bearer {ausweis}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "bubatzpflege",
        "Content-Type": "application/json",
    }
    status, antwort = netz("POST", API + pfad, kopf, json.dumps(daten).encode())
    if status != 201:
        raise GitHubFehler(f"{pfad}: HTTP {status}: {antwort[:300]!r}")
    ergebnis = json.loads(antwort)
    if not isinstance(ergebnis, dict):
        raise GitHubFehler(f"{pfad}: unerwartete Antwort")
    return ergebnis


@dataclass(frozen=True)
class GitHub:
    """Ein angemeldeter Zugang zu genau einem Repository."""

    repo: str  # "besitzer/name"
    token: str
    netz: Netz = _netz

    @classmethod
    def anmelden(
        cls,
        repo: str,
        app_id: str,
        installation_id: str,
        pem: bytes,
        jetzt: int,
        netz: Netz = _netz,
    ) -> GitHub:
        """Ein Installationstoken holen, beschraenkt auf dieses Repository."""
        antwort = _post(
            netz,
            f"/app/installations/{installation_id}/access_tokens",
            jwt(app_id, pem, jetzt),
            {"repositories": [repo.split("/")[1]], "permissions": _RECHTE},
        )
        return cls(repo, str(antwort["token"]), netz)

    def umgebung(self) -> dict[str, str]:
        """Zugang fuer git ueber die Umgebung, damit er in keiner Prozessliste steht."""
        basic = base64.b64encode(f"x-access-token:{self.token}".encode()).decode()
        return {
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": "http.https://github.com/.extraheader",
            "GIT_CONFIG_VALUE_0": f"AUTHORIZATION: basic {basic}",
        }

    def pull_request(self, zweig: str, titel: str, text: str) -> str:
        """Pull Request gegen master anlegen; gibt seine Adresse zurueck."""
        daten = {"head": zweig, "base": "master", "title": titel, "body": text}
        return str(_post(self.netz, f"/repos/{self.repo}/pulls", self.token, daten)["html_url"])

    def issue(self, titel: str, text: str) -> str:
        """Issue anlegen; gibt seine Adresse zurueck."""
        daten = {"title": titel, "body": text}
        return str(_post(self.netz, f"/repos/{self.repo}/issues", self.token, daten)["html_url"])
