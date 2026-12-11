import geopandas as gpd
import pyogrio
import pytest
import shapely

import mnk.styles


@pytest.fixture
def gpkg(tmp_path):
    path = tmp_path / "x.gpkg"
    gdf = gpd.GeoDataFrame({"v": ["a"]}, geometry=[shapely.box(0, 0, 1, 1)], crs="EPSG:25833")
    for layer in ("a", "b"):
        pyogrio.write_dataframe(gdf, path, layer=layer)
    return path


def qmls(tmp_path, *names):
    out = []
    for name in names:
        p = tmp_path / f"prod_{name}.qml"
        p.write_text(f"<qgis>{name}</qgis>")
        out.append(p)
    return out


def test_embed_styles_replaces_own_layer_and_keeps_others(gpkg, tmp_path):
    mnk.styles.embed_styles(gpkg, "a", qmls(tmp_path, "v", "w"), "v")
    mnk.styles.embed_styles(gpkg, "b", qmls(tmp_path, "v"), "v")
    assert mnk.styles.embed_styles(gpkg, "a", qmls(tmp_path, "w"), "w") == 1

    s = pyogrio.read_dataframe(gpkg, layer="layer_styles")
    assert sorted(zip(s.f_table_name, s.styleName, s.useAsDefault)) == [("a", "w", True), ("b", "v", True)]
    assert set(s.f_geometry_column) == {"geom"}


def test_embed_styles_needs_the_default_style(gpkg, tmp_path):
    with pytest.raises(ValueError, match="default style"):
        mnk.styles.embed_styles(gpkg, "a", qmls(tmp_path, "v"), "nope")
