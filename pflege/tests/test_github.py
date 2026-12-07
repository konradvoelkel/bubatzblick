"""Anmeldung als GitHub App und die wenigen API-Aufrufe."""

from __future__ import annotations

import base64
import json

import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from bubatzpflege.github import GitHub, GitHubFehler, jwt

SCHLUESSEL = rsa.generate_private_key(public_exponent=65537, key_size=2048)
PEM = SCHLUESSEL.private_bytes(
    serialization.Encoding.PEM,
    serialization.PrivateFormat.PKCS8,
    serialization.NoEncryption(),
)


def teil(wert: str) -> bytes:
    return base64.urlsafe_b64decode(wert + "=" * (-len(wert) % 4))


def test_jwt_ist_signiert_und_kurz_gueltig() -> None:
    kopf, last, signatur = jwt("123", PEM, jetzt=1_000_000).split(".")
    SCHLUESSEL.public_key().verify(
        teil(signatur), f"{kopf}.{last}".encode(), padding.PKCS1v15(), hashes.SHA256()
    )
    assert json.loads(teil(kopf))["alg"] == "RS256"
    daten = json.loads(teil(last))
    assert daten["iss"] == "123"
    assert daten["iat"] < 1_000_000 < daten["exp"] <= 1_000_000 + 600


class Netz:
    def __init__(self, status: int = 201) -> None:
        self.aufrufe: list[tuple[str, str, dict[str, str], object]] = []
        self.status = status

    def __call__(
        self, methode: str, url: str, kopf: dict[str, str], daten: bytes
    ) -> tuple[int, bytes]:
        self.aufrufe.append((methode, url, kopf, json.loads(daten)))
        if url.endswith("/access_tokens"):
            return 201, b'{"token": "geheim"}'
        return self.status, b'{"html_url": "https://github.test/1"}'


def github(netz: Netz) -> GitHub:
    return GitHub.anmelden("o/r", "123", "456", PEM, jetzt=1_000_000, netz=netz)


def test_token_gilt_nur_fuer_dieses_repo_und_zwei_rechte_plus_issues() -> None:
    netz = Netz()
    github(netz)
    _, url, _, daten = netz.aufrufe[0]
    assert url == "https://api.github.com/app/installations/456/access_tokens"
    assert daten == {
        "repositories": ["r"],
        "permissions": {"contents": "write", "pull_requests": "write", "issues": "write"},
    }


def test_pull_request_gegen_master() -> None:
    netz = Netz()
    assert github(netz).pull_request("pflege/x", "T", "B") == "https://github.test/1"
    methode, url, kopf, daten = netz.aufrufe[-1]
    assert (methode, url) == ("POST", "https://api.github.com/repos/o/r/pulls")
    assert kopf["Authorization"] == "Bearer geheim"
    assert daten == {"head": "pflege/x", "base": "master", "title": "T", "body": "B"}


def test_issue() -> None:
    netz = Netz()
    github(netz).issue("T", "B")
    assert netz.aufrufe[-1][1] == "https://api.github.com/repos/o/r/issues"


def test_token_fuer_git_steht_nur_in_der_umgebung() -> None:
    umgebung = github(Netz()).umgebung()
    assert umgebung["GIT_CONFIG_KEY_0"] == "http.https://github.com/.extraheader"
    kodiert = umgebung["GIT_CONFIG_VALUE_0"].removeprefix("AUTHORIZATION: basic ")
    assert base64.b64decode(kodiert) == b"x-access-token:geheim"


def test_fehler_nennt_den_status_ohne_geheimnis() -> None:
    with pytest.raises(GitHubFehler) as fehler:
        github(Netz(status=422)).issue("T", "B")
    assert "422" in str(fehler.value) and "geheim" not in str(fehler.value)
