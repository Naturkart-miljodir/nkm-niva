"""Embed QGIS styles in a GeoPackage's ``layer_styles`` table, the table QGIS saves styles to.

QGIS applies a layer's default style when the layer is added; the others are under
Layer Properties → Symbology → Style → Load Style → From Database.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pyogrio


def embed_styles(gpkg, layer: str, qmls: list[Path], default: str) -> int:
    """Add one ``layer_styles`` row per qml in *qmls* for *layer*; returns the number added.

    The style name is the qml stem after its first ``_`` (the styled field or layer).
    Rows already stored for *layer* are replaced; other layers' styles are kept.
    """
    geom_col = pyogrio.read_info(gpkg, layer=layer)["geometry_name"]
    rows = []
    for qml in sorted(qmls):
        name = qml.stem.split("_", 1)[1]
        rows.append({
            "f_table_catalog": "", "f_table_schema": "", "f_table_name": layer, "f_geometry_column": geom_col,
            "styleName": name, "styleQML": qml.read_text(encoding="utf-8"), "styleSLD": "",
            "useAsDefault": name == default, "description": f"Kategorisert på {name} ({qml.name})",
            "owner": "", "update_time": pd.Timestamp.now(tz="UTC"),
        })
    styles = pd.DataFrame(rows)
    if styles["useAsDefault"].sum() != 1:
        raise ValueError(f"default style {default!r} not among {sorted(styles['styleName'])}")
    if "layer_styles" in pyogrio.list_layers(gpkg)[:, 0]:
        old = pyogrio.read_dataframe(gpkg, layer="layer_styles")
        styles = pd.concat([old[old["f_table_name"] != layer], styles], ignore_index=True)
    pyogrio.write_dataframe(styles, gpkg, layer="layer_styles", layer_options={"FID": "id"})
    return len(rows)
