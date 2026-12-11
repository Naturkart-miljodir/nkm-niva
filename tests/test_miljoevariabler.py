import geopandas as gpd
import pandas as pd
import pyarrow.parquet as pq
from shapely.geometry import box

import mnk.attributes as A
import mnk.direct as D
import mnk.miljoevariabler as M
import mnk.rules as R

CRS = "EPSG:25833"
MODEL = A.build_datakilde(A.SOURCE_SUBSTRAT_NIVA, [R.NKM_TOERFALL["innenfor"]])[0]
KELP = MODEL + A.SOURCE_SEP + A.SOURCE_TARETRALING_NIVA
HOVEDTYPER_COLS = ["nk_fid", "nk_fragment_id", "rute_fkid", "nin_kode_fkid", *D.DIRECT_NA_COLS,
                   "metode_klassifisering", "datakilde"]


def _gridded(path):
    """A model row and a taretråling row, as 06 §2 writes them (axes kept under the direct dataset)."""
    gdf = gpd.GeoDataFrame({
        "nk_fid": ["NKM-1", "NKM-2"], "nk_fragment_id": ["NKM-1-0001", "NKM-2-0001"], "opphav_kode": "NKM",
        "rute_fkid": ["a", "a"], "rute_grense": [None, None], "nin_kode_fkid": ["NA-MA02", "NA-MJ01"],
        R.COL_LYS: "0abcde", R.COL_SALINITET: "fgh", R.COL_SUBSTRAT: "EFGH", R.COL_TOERFALL: "LM-TV_abcdefgh",
        R.COL_SA_FA: [None, None], "nkm_usikkerhet_lm-dl": 1, "nkm_usikkerhet_lm-sa": 1, "nkm_usikkerhet_lm-dk": 2,
        "metode_klassifisering": A.metode_from_datakilde([MODEL, KELP]),
        "metode_usikkerhet": A.METODE_USIKKERHET_UTBREDELSESMODELL,
        "datakilde": [MODEL, KELP], "nkm_seabee_klasse": [None, None],
    }, geometry=[box(0, 0, 1, 1), box(1, 0, 2, 1)], crs=CRS)
    gdf.to_parquet(path)
    return path


def test_products_have_the_same_rows_and_miljoevariabler_keeps_axes_under_direct(tmp_path):
    src = _gridded(tmp_path / "g.parquet")
    n = M.write_products(src, tmp_path / "h.parquet", tmp_path / "m.parquet", HOVEDTYPER_COLS)
    h, m = gpd.read_parquet(tmp_path / "h.parquet"), gpd.read_parquet(tmp_path / "m.parquet")

    assert n == 2 and list(m.columns) == [*M.COLUMNS, "geometry"]
    assert h["nk_fragment_id"].tolist() == m["nk_fragment_id"].tolist()
    assert h.geometry.geom_equals(m.geometry).all()
    assert h.loc[1, D.DIRECT_NA_COLS].isna().all()
    assert h.loc[0, R.COL_SUBSTRAT] == "EFGH"
    assert m[[R.COL_SUBSTRAT, "nkm_usikkerhet_lm-dk", "metode_usikkerhet"]].notna().all().all()
    assert m["datakilde"].tolist() == [MODEL, MODEL]
    assert m.loc[1, "metode_klassifisering"] == m.loc[0, "metode_klassifisering"]
    assert "NKM_direkte" not in m.loc[1, "metode_klassifisering"]


def test_without_direct_drops_only_direct_tokens():
    out = M.without_direct(pd.Series([KELP, A.SOURCE_KORALLREV_FDIR, None]))
    assert out.iloc[0] == MODEL
    assert out.iloc[1:].isna().all()
