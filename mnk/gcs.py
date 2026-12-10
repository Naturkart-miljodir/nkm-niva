"""Google Cloud Storage credentials for pyarrow and GDAL.

pyarrow reads ``GOOGLE_APPLICATION_CREDENTIALS``; GDAL's ``/vsigs/`` reads the
``GS_OAUTH2_*`` refresh-token options. Both are set from the first of:

1. ``GOOGLE_APPLICATION_CREDENTIALS``, if already set;
2. the application default credentials from ``gcloud auth application-default login``;
3. the account of ``gcloud auth login``.

With none of these (e.g. on a Google Compute Engine VM), both libraries use the
metadata server. A missing or unreadable credentials file only gives a warning, so
``import mnk`` always works; reads of private data then fail with 401/403.
"""

import json
import os
import shutil
import subprocess
import warnings
from pathlib import Path


GCLOUD_TIMEOUT: float = 10.0


def gcloud_config_dir() -> Path:
    if "CLOUDSDK_CONFIG" in os.environ:
        return Path(os.environ["CLOUDSDK_CONFIG"])
    if os.name == "nt":
        return Path(os.environ.get("APPDATA", Path.home())) / "gcloud"
    return Path.home() / ".config" / "gcloud"


def gcloud_account() -> str | None:
    gcloud = shutil.which("gcloud")
    if gcloud is None:
        return None
    try:
        result = subprocess.run(
            [gcloud, "config", "get", "account"], capture_output=True, text=True, timeout=GCLOUD_TIMEOUT
        )
    except (OSError, subprocess.SubprocessError):
        return None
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
    try:
        creds = json.loads(path.read_text())
        oauth2 = (
            {
                "GS_OAUTH2_REFRESH_TOKEN": creds["refresh_token"],
                "GS_OAUTH2_CLIENT_ID": creds["client_id"],
                "GS_OAUTH2_CLIENT_SECRET": creds["client_secret"],
            }
            if creds.get("type") == "authorized_user"
            else {}
        )
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        warnings.warn(f"GCS credentials not used, {path}: {e!r}. Run `gcloud auth login`.", stacklevel=2)
        return None
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(path)
    for key, value in oauth2.items():
        os.environ.setdefault(key, value)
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
