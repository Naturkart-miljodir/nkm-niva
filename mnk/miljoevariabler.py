"""nkm-nin-hovedtyper and nkm-miljoevariabler from the gridded map of notebook 06.

Both have the same rows (geometry, ``nk_fid``, ``nk_fragment_id``, ``rute_fkid``), so
they join 1:1. nkm-miljoevariabler has no hovedtype and keeps the environmental
variables also where a direct dataset set the hovedtype; there, nkm-nin-hovedtyper has
them NA (:func:`mnk.direct.clear_direct`).
"""

from __future__ import annotations

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

import mnk.attributes as A
import mnk.direct as D
import mnk.rules as R

COLUMNS: list[str] = [
    "nk_fid", "nk_fragment_id", "opphav_kode", "rute_fkid", "rute_grense",
    *(col for col, _ in R.NKM.values()),
    "metode_klassifisering", *A.USIKKERHET_AXIS_COLS, "metode_usikkerhet", "datakilde", "nkm_seabee_klasse",
]
"""nkm-miljoevariabler columns, in output order (``geometry`` last)."""


def without_direct(datakilde: pd.Series) -> pd.Series:
    """``datakilde`` without the tokens of the direct datasets (:data:`mnk.attributes.DIRECT_KILDER`)."""
    def one(dk):
        if pd.isna(dk):
            return pd.NA
        kept = [t for t in dk.split(A.SOURCE_SEP) if t not in A.DIRECT_KILDER]
        return A.SOURCE_SEP.join(kept) if kept else pd.NA

    return datakilde.map(one).astype("string")


def miljoevariabler(df: pd.DataFrame) -> pd.DataFrame:
    """The :data:`COLUMNS` of *df*: ``datakilde`` without direct datasets and its ``metode_klassifisering``."""
    out = df.copy()
    out["datakilde"] = without_direct(out["datakilde"])
    out["metode_klassifisering"] = pd.Series(A.metode_from_datakilde(out["datakilde"]), index=out.index, dtype="string")
    return out[[*COLUMNS, "geometry"]]


def _cast(df: pd.DataFrame, schema: pa.Schema) -> pa.Table:
    return pa.Table.from_pandas(df, preserve_index=False).cast(schema)


def write_products(src, hovedtyper_path, miljoevariabler_path, hovedtyper_columns: list[str],
                   batch_rows: int = 500_000) -> int:
    """Stream the gridded map *src* into nkm-nin-hovedtyper and nkm-miljoevariabler GeoParquet, in the same row order.

    Returns the row count.
    """
    pf = pq.ParquetFile(src)
    full = pf.schema_arrow
    meta = full.metadata

    def schema(cols):
        return pa.schema([full.field(c) for c in [*cols, "geometry"]], metadata=meta)

    h_schema, m_schema = schema(hovedtyper_columns), schema(COLUMNS)
    rows = 0
    with pq.ParquetWriter(hovedtyper_path, h_schema, compression="snappy") as hw, \
            pq.ParquetWriter(miljoevariabler_path, m_schema, compression="snappy") as mw:
        for batch in pf.iter_batches(batch_size=batch_rows):
            df = batch.to_pandas()
            hw.write_table(_cast(D.clear_direct(df)[[*hovedtyper_columns, "geometry"]], h_schema))
            mw.write_table(_cast(miljoevariabler(df), m_schema))
            rows += len(df)
    return rows
