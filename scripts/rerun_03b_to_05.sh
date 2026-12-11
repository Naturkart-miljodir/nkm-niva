#!/usr/bin/env bash
# Rerun 03b-05 and upload the results 04 and 06 read from GCS. Usage in README.md.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

pixi run nisjemodell-vector
pixi run upload-results nkm-utbredelsesmodell_norge_2026_25833.geo.parquet
pixi run combine-remote-sensing
pixi run combine-direct
pixi run upload-results \
    marint-naturkart-ungridded_norge_2026_25833.geo.parquet \
    nisjemodel-remote-sensing_norge_2026_25833.geo.parquet
