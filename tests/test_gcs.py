import json
import subprocess

import pytest

from mnk import gcs

GCS_VARS = ["GOOGLE_APPLICATION_CREDENTIALS", "GS_OAUTH2_REFRESH_TOKEN", "GS_OAUTH2_CLIENT_ID", "GS_OAUTH2_CLIENT_SECRET"]


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for var in GCS_VARS:
        monkeypatch.delenv(var, raising=False)


@pytest.mark.parametrize(
    "content",
    [None, "{", json.dumps({"type": "authorized_user"}), "[]"],
    ids=["missing", "corrupt", "missing-key", "not-object"],
)
def test_configure_warns_on_bad_credentials(tmp_path, monkeypatch, content):
    path = tmp_path / "creds.json"
    if content is not None:
        path.write_text(content)
    monkeypatch.setenv("GOOGLE_APPLICATION_CREDENTIALS", str(path))
    with pytest.warns(UserWarning, match="gcloud auth login"):
        assert gcs.configure() is None
    assert "GS_OAUTH2_REFRESH_TOKEN" not in gcs.os.environ


def test_configure_sets_oauth2_from_authorized_user(tmp_path, monkeypatch):
    path = tmp_path / "creds.json"
    path.write_text(json.dumps({"type": "authorized_user", "refresh_token": "r", "client_id": "i", "client_secret": "s"}))
    monkeypatch.setenv("GOOGLE_APPLICATION_CREDENTIALS", str(path))
    assert gcs.configure() == path
    assert gcs.os.environ["GS_OAUTH2_REFRESH_TOKEN"] == "r"


def test_gcloud_account_survives_hanging_gcloud(monkeypatch):
    monkeypatch.setattr(gcs.shutil, "which", lambda _: "/usr/bin/gcloud")

    def hang(*args, **kwargs):
        raise subprocess.TimeoutExpired(args[0], kwargs["timeout"])

    monkeypatch.setattr(gcs.subprocess, "run", hang)
    assert gcs.gcloud_account() is None
