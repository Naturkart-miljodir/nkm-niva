import geopandas as gpd
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from shapely.geometry import box

import mnk.attributes as A
import mnk.miljoevariabler as M
import mnk.rules as R

CRS = "EPSG:25833"
SEABEE = A.SOURCE_LYS_SEABEE + A.SOURCE_SEP + A.SOURCE_SALINITET_HI + A.SOURCE_SEP + A.SOURCE_SUBSTRAT_SEABEE
MODEL = A.build_datakilde(A.SOURCE_SUBSTRAT_NIVA, [R.NKM_TOERFALL["innenfor"]])[0]


def _fragments():
    """Three fragments: two neighbours in cell a (same light), one in cell b."""
    return gpd.GeoDataFrame({
        "rute_fkid": ["a", "a", "b"],
        R.COL_LYS: ["0abcde", "0abcde", "y"],
        R.COL_SALINITET: ["fgh", "fgh", "fgh"],
        R.COL_SUBSTRAT: ["EFGH", "0ABCD", "EFGH"],
        R.COL_TOERFALL: ["LM-TV_abcdefgh", "LM-TV_abcdefgh", "LM-TV_0"],
        R.COL_SA_FA: ["ABC", None, None],
        "nkm_usikkerhet_lm-dl": ["lav", "lav", "høy"],
        "nkm_usikkerhet_lm-sa": ["lav", "lav", "lav"],
        "nkm_usikkerhet_lm-dk": ["lav", "medium", "lav"],
        "datakilde": [SEABEE, MODEL, MODEL],
        "nkm_seabee_klasse": ["ALGAE", None, None],
    }, geometry=[box(0, 0, 1, 1), box(1, 0, 2, 1), box(2, 0, 3, 1)], crs=CRS)


def test_layer_attributes_keep_only_the_variable_and_its_source():
    gdf = _fragments()
    lys = M.layer_attributes(gdf, M.LAYERS[R.COL_LYS])
    assert list(lys.columns) == [*M.layer_columns(M.LAYERS[R.COL_LYS]), "geometry"]
    assert lys["datakilde"].tolist() == [A.SOURCE_LYS_SEABEE, A.SOURCE_LYS_NIVA, A.SOURCE_LYS_NIVA]
    assert lys["metode_usikkerhet"].tolist() == [A.METODE_USIKKERHET_HABITAT, *[A.METODE_USIKKERHET_UTBREDELSESMODELL] * 2]
    assert lys["nkm_usikkerhet_lm-dl"].tolist() == [1, 1, 3]

    tv = M.layer_attributes(gdf, M.LAYERS[R.COL_TOERFALL])
    assert set(tv["datakilde"]) == {A.SOURCE_TOERFALL_KARTVERKET}
    assert "nkm_usikkerhet_lm-dl" not in tv

    sa_fa = M.layer_attributes(gdf, M.LAYERS[R.COL_SA_FA])
    assert sa_fa["nkm_seabee_klasse"].tolist() == ["ALGAE"]


def test_dissolve_cells_merges_equal_neighbours_within_a_cell_only():
    gdf = _fragments()
    gdf[R.COL_LYS] = "0abcde"
    gdf["nkm_usikkerhet_lm-dl"] = "lav"
    gdf["datakilde"] = MODEL
    out = M.dissolve_cells(M.layer_attributes(gdf, M.LAYERS[R.COL_LYS]))
    assert sorted(zip(out["rute_fkid"], out.area)) == [("a", 2.0), ("b", 1.0)]


def test_dissolve_parts_writes_one_sorted_parquet_per_layer(tmp_path):
    gdf = _fragments()
    part = tmp_path / "part.parquet"
    table = pa.table(gdf.to_arrow(geometry_encoding="WKB"))
    with pq.ParquetWriter(part, table.schema) as w:
        w.write_table(table.slice(0, 2))
        w.write_table(table.slice(2))
    parts = [{"path": str(part), "rows": 3, "blocks": {"a": 0, "b": 1}}]
    paths = M.dissolve_parts(parts, tmp_path / "out", grid_bounds=(0, 0, 3, 1), progress=False)
    assert set(paths) == set(M.LAYERS)
    dk = gpd.read_parquet(paths[R.COL_SUBSTRAT])
    assert dk.crs.to_epsg() == 25833
    assert dk["rute_fkid"].tolist() == ["a", "a", "b"]
    assert pd.api.types.is_integer_dtype(dk["nkm_usikkerhet_lm-dk"])
    assert len(gpd.read_parquet(paths[R.COL_SA_FA])) == 1
