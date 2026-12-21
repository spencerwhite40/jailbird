"""Vault: import classifies verified / mismatch (truncated) / unknown against the index, stores by sha256,
fetch re-verifies, verify finds corruption; API + MCP."""
import hashlib
import json

import pytest
from fastapi.testclient import TestClient

from jailbird_server import knowledge, security, vault
from jailbird_server.app import create_app
from jailbird_server.cli import _new_token


@pytest.fixture
def setup(settings, tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    (repo / "toolbox" / "vault").mkdir(parents=True)
    good, trunc = b"good tool bytes" * 100, b"chimera full" * 1000
    idx = [{"asset": "gh2__goodtool.ipa", "bytes": len(good), "sha256": hashlib.sha256(good).hexdigest(), "from": "https://x/good"},
           {"asset": "gh2__chimera.ipa", "bytes": len(trunc), "sha256": hashlib.sha256(trunc).hexdigest(), "from": "https://x/c"},
           {"asset": "g3__pub.tar.gz", "bytes": 3, "sha256": None, "sha384": hashlib.sha384(b"pub").hexdigest(), "from": "https://sep"}]
    (repo / "toolbox" / "vault" / "vault_index.json").write_text(json.dumps(idx))
    monkeypatch.setattr(knowledge, "repo_root", lambda: repo)
    up = tmp_path / "vault-upload"
    up.mkdir()
    (up / "gh2__goodtool.ipa").write_bytes(good)
    (up / "gh2__chimera.ipa").write_bytes(trunc[:1000])        # truncated download
    (up / "g3__pub.tar.gz").write_bytes(b"pub")                # publisher sha384 only
    (up / "mystery.bin").write_bytes(b"???")
    return up, good


def test_import_classify_store_fetch(settings, setup, tmp_path):
    up, good = setup
    dry = vault.import_folder(settings, str(up), dry_run=True)
    assert dry["counts"] == {"verified": 2, "mismatch": 1, "unknown": 1, "already": 0} and vault.catalog(settings) == {}
    out = vault.import_folder(settings, str(up))
    assert out["mismatch"][0]["file"] == "gh2__chimera.ipa" and out["mismatch"][0]["bytes"] == 1000
    assert len(vault.catalog(settings)) == 2
    again = vault.import_folder(settings, str(up))
    assert again["counts"]["already"] == 2
    sha = hashlib.sha256(good).hexdigest()
    assert vault.search(settings, "goodtool")[0]["status"] == "verified"
    got = vault.fetch(settings, sha, str(tmp_path))
    assert open(got["path"], "rb").read() == good
    vault.import_folder(settings, str(up), accept_unknown=True)
    assert any(r["status"] == "unknown" for r in vault.catalog(settings).values())
    (settings.data_dir / "vault" / "blobs" / sha).write_bytes(b"rot")
    assert sha in vault.verify(settings)["corrupt_or_missing_blobs"]
    with pytest.raises(vault.VaultError):
        vault.fetch(settings, sha)


def test_api_and_mcp(settings, setup, tmp_path):
    from jailbird_server import mcp_server as m
    up, good = setup
    security.load_or_create_master_key(settings)
    c = TestClient(create_app(settings, "https"), client=("127.0.0.1", 1))
    c.headers["Authorization"] = f"Bearer {_new_token(settings, 't')}"
    m.backend._client = c
    assert m.vault_import(str(up))["dry_run"] is True
    assert m.vault_import(str(up), dry_run=False)["counts"]["verified"] == 2
    sha = hashlib.sha256(good).hexdigest()
    assert m.vault_stored("goodtool")[0]["sha256"] == sha
    got = m.vault_fetch(sha, str(tmp_path))
    assert got["path"].endswith("gh2__goodtool.ipa") and open(got["path"], "rb").read() == good
    assert m.vault_verify()["stored"] == 2
    assert c.get("/v1/admin/vault/blob/" + "0" * 64).status_code == 404
