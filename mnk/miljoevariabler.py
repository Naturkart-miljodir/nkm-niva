"""nkm-miljoevariabler: one layer per ``nkm_*`` variable, split by the EEA 1 km grid.

Built in notebook 06 from the output of 04 (before the direct datasets of 05), so
the layers have no holes where a direct dataset set the type. The 04 output is split
with :func:`mnk.gridsplit.split_chunked`; :func:`dissolve_parts` then, one block of
grid cells at a time, keeps each layer's :data:`LAYERS` attributes and dissolves the
fragments with equal attributes within each cell (``rute_fkid``).
"""

from __future__ import annotations

from pathlib import Path
from typing import NamedTuple

import geopandas as gpd
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import shapely

import mnk.attributes as A
import mnk.direct as D
import mnk.gridsplit as G
import mnk.rules as R


class Layer(NamedTuple):
    column: str
    usikkerhet: str | None
    kilde_prefix: str | None
    """``datakilde`` token prefix of the variable (``<akse>_``); ``None`` keeps no datakilde."""


LAYERS: dict[str, Layer] = {
    R.COL_LYS: Layer(R.COL_LYS, "nkm_usikkerhet_lm-dl", "lys_"),
    R.COL_SALINITET: Layer(R.COL_SALINITET, "nkm_usikkerhet_lm-sa", "salinitet_"),
    R.COL_SUBSTRAT: Layer(R.COL_SUBSTRAT, "nkm_usikkerhet_lm-dk", "substrat_"),
    R.COL_TOERFALL: Layer(R.COL_TOERFALL, None, None),
    R.COL_SA_FA: Layer(R.COL_SA_FA, None, None),
}
"""Layer name -> variable column, its usikkerhet column and its datakilde token prefix."""

SEABEE_KILDER: frozenset[str] = frozenset(A.SEABEE_KILDE.values())


def layer_columns(layer: Layer) -> list[str]:
    """Attribute columns of *layer*, in output order (``rute_fkid`` first)."""
    cols = ["rute_fkid", layer.column]
    if layer.usikkerhet:
        cols += [layer.usikkerhet, "metode_usikkerhet"]
    if layer.column == R.COL_SA_FA:
        return [*cols, "metode_klassifisering", "nkm_seabee_klasse"]
    return [*cols, "metode_klassifisering", "datakilde"]


def _kilde(datakilde: pd.Series, prefix: str) -> pd.Series:
    """The ``datakilde`` token starting with *prefix* (NA when none)."""
    def one(dk):
        if pd.isna(dk):
            return pd.NA
        return next((t for t in dk.split(A.SOURCE_SEP) if t.startswith(prefix)), pd.NA)

    return datakilde.map(one).astype("string")


def layer_attributes(df: pd.DataFrame, layer: Layer) -> pd.DataFrame:
    """The :func:`layer_columns` of *layer* for the rows of *df* where the variable is set.

    ``datakilde`` is reduced to the variable's own token and ``metode_klassifisering``
    is that token's method; ``metode_usikkerhet`` is the SeaBee method where SeaBee set
    the variable, else the utbredelsesmodell's. Tørrfall comes from the Kartverket
    tørrfall on both sides of its boundary; ``nkm_sa-fa`` only from SeaBee.
    """
    if layer.column not in df:
        df = df.iloc[:0].assign(**{layer.column: pd.Series(dtype="string")})
    out = df[df[layer.column].notna()].copy()
    if layer.kilde_prefix:
        out["datakilde"] = _kilde(out["datakilde"], layer.kilde_prefix)
    elif layer.column == R.COL_TOERFALL:
        out["datakilde"] = A.SOURCE_TOERFALL_KARTVERKET
    out["metode_klassifisering"] = (
        A.METODE_FROM_KILDE[A.SOURCE_LYS_SEABEE] if layer.column == R.COL_SA_FA
        else out["datakilde"].map(A.METODE_FROM_KILDE)
    )
    if layer.usikkerhet:
        seabee = out["datakilde"].isin(SEABEE_KILDER).to_numpy()
        out["metode_usikkerhet"] = np.where(seabee, A.METODE_USIKKERHET_HABITAT, A.METODE_USIKKERHET_UTBREDELSESMODELL)
        out[layer.usikkerhet] = out[layer.usikkerhet].map(D.USIKKERHET_KODE).astype("Int64")
    cols = layer_columns(layer)
    for c in cols:
        if c not in out:
            out[c] = pd.NA
    return out[[*cols, out.geometry.name]]


def dissolve_cells(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Union the polygons with equal attributes (``rute_fkid`` included), as single polygons.

    The fragments of one cell form a coverage (no overlaps), so the fast coverage union is used.
    """
    keys = [c for c in gdf.columns if c != gdf.geometry.name]
    out = gdf.dissolve(by=keys, method="coverage", dropna=False, as_index=False)
    out["geometry"] = shapely.make_valid(out.geometry.values)
    out = out.explode(index_parts=False)
    out = out[(out.geom_type == "Polygon") & (out.area >= D.MIN_AREA)]
    return out[[*keys, out.geometry.name]].reset_index(drop=True)


def _schema(layer: Layer, crs) -> pa.Schema:
    fields = [pa.field(c, pa.int64() if c == layer.usikkerhet else pa.string()) for c in layer_columns(layer)]
    return pa.schema([*fields, pa.field("geometry", pa.binary())], metadata={b"geo": G._geo_metadata(crs)})


def dissolve_parts(parts: list[dict], out_dir, *, grid_bounds, crs: str = "EPSG:25833",
                   layers: dict[str, Layer] = LAYERS, progress: bool = True) -> dict[str, Path]:
    """Write one GeoParquet per layer to *out_dir* from the split *parts*.

    Reads one block (see :data:`mnk.gridsplit.BLOCK_PREFIX`) at a time, dissolves each
    layer per cell (:func:`dissolve_cells`) and sorts by ``(rute_fkid, Hilbert)``.
    Returns ``{layer name: path}``.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    blocks: dict[str, list[tuple[str, int]]] = {}
    for p in parts:
        for b, rg in p["blocks"].items():
            blocks.setdefault(b, []).append((p["path"], rg))

    paths = {name: out_dir / f"{name}.geo.parquet" for name in layers}
    schemas = {name: _schema(layer, crs) for name, layer in layers.items()}
    writers = {name: pq.ParquetWriter(paths[name], schemas[name], compression="snappy") for name in layers}
    rows = dict.fromkeys(layers, 0)
    try:
        for bi, b in enumerate(sorted(blocks)):
            tb = pa.concat_tables(pq.ParquetFile(p).read_row_group(rg) for p, rg in blocks[b])
            geom = shapely.from_wkb(tb.column("geometry").to_numpy(zero_copy_only=False))
            gdf = gpd.GeoDataFrame(tb.drop_columns(["geometry"]).to_pandas(), geometry=geom, crs=crs)
            for name, layer in layers.items():
                out = dissolve_cells(layer_attributes(gdf, layer))
                if not len(out):
                    continue
                out["_hilbert"] = out.geometry.hilbert_distance(total_bounds=grid_bounds)
                out = out.sort_values(["rute_fkid", "_hilbert"], kind="stable").drop(columns="_hilbert")
                table = pa.table(out.to_arrow(geometry_encoding="WKB")).select(schemas[name].names)
                writers[name].write_table(table.cast(schemas[name]))
                rows[name] += len(out)
            if progress:
                print(f"\r  dissolve: {bi + 1:,}/{len(blocks):,} blocks", end="", flush=True)
    finally:
        for w in writers.values():
            w.close()
    if progress:
        print()
        for name, n in rows.items():
            print(f"  {name}: {n:,} polygons")
    return paths
