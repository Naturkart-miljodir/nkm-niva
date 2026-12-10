"""Google Cloud Storage credentials for pyarrow and GDAL.

pyarrow reads ``GOOGLE_APPLICATION_CREDENTIALS``; GDAL's ``/vsigs/`` reads the
``GS_OAUTH2_*`` refresh-token options. Both are set from the first of:

1. ``GOOGLE_APPLICATION_CREDENTIALS``, if already set;
2. the application default credentials from ``gcloud auth application-default login``;
3. the account of ``gcloud auth login``.

With none of these (e.g. on a Google Compute Engine VM), both libraries use the
metadata server.
"""

import json
import os
import shutil
import subprocess
from pathlib import Path


def gcloud_config_dir() -> Path:
    if "CLOUDSDK_CONFIG" in os.environ:
        return Path(os.environ["CLOUDSDK_CONFIG"])
    if os.name == "nt":
        return Path(os.environ["APPDATA"]) / "gcloud"
    return Path.home() / ".config" / "gcloud"


def gcloud_account() -> str | None:
    gcloud = shutil.which("gcloud")
    if gcloud is None:
        return None
    result = subprocess.run([gcloud, "config", "get", "account"], capture_output=True, text=True)
    return result.stdout.strip() or None


def credentials_file() -> Path | None:
    if "GOOGLE_APPLICATION_CREDENTIALS" in os.environ:
        return Path(os.environ["GOOGLE_APPLICATION_CREDENTIALS"])
    config = gcloud_config_dir()
    adc = config / "application_default_credentials.json"
    if adc.exists():
        return adc
    account = gcloud_account()
    if account:
        login = config / "legacy_credentials" / account / "adc.json"
        if login.exists():
            return login
    return None


def configure() -> Path | None:
    """Set the credential environment variables; return the credentials file used, if any."""
    path = credentials_file()
    if path is None:
        return None
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(path)
    creds = json.loads(path.read_text())
    if creds.get("type") == "authorized_user":
        os.environ.setdefault("GS_OAUTH2_REFRESH_TOKEN", creds["refresh_token"])
        os.environ.setdefault("GS_OAUTH2_CLIENT_ID", creds["client_id"])
        os.environ.setdefault("GS_OAUTH2_CLIENT_SECRET", creds["client_secret"])
    return path


def read_bytes(url: str) -> bytes:
    """Read a whole ``gs://`` object through GDAL's ``/vsigs/``.

    pyarrow's GCS client fails on some non-Parquet objects (curl error 81), GDAL does not.
    """
    from osgeo import gdal

    path = url.replace("gs://", "/vsigs/", 1)
    size = gdal.VSIStatL(path).size
    f = gdal.VSIFOpenL(path, "rb")
    if f is None:
        raise FileNotFoundError(url)
    try:
        return gdal.VSIFReadL(1, size, f)
    finally:
        gdal.VSIFCloseL(f)
