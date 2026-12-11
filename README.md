# Marine Nature Mapping (Marint Naturkart)

This repository contains code for the marine nature mapping project "Marint Naturkart" (2025–2027).

Predictive modelling based on environmental variables, drone and satellite data, together with directly mapped datasets, is used to classify marine nature types at the main type level according to [NiN 3.0](https://artsdatabanken.no/naturtyper/natur-i-norge/NIN-3.0-T-C-PE-NA-MB-NA-M).

### Related repositories

- **[github.com/naturkart-miljodir/nkm-seabee-ai](https://github.com/Naturkart-miljodir/nkm-seabee-ai)**: AI-based semantic segmentation of drone imagery to produce habitat maps used as training data for satellite-based habitat mapping.
- **[github.com/naturkart-miljodir/nk-fieldgeo](https://github.com/naturkart-miljodir/nk-fieldgeo)**: Satellite-based habitat mapping using drone-derived training data. The resulting habitat maps are used as input to the marine nature type models in this repository to classify marine nature types according to the NiN 3.0 main type typology.

### Releases

#### v1.0.0 – Marint Naturkart 2026

- **Delivery date:** December 2026
- **Code delivery:** [GitHub Release v1.0.0](https://github.com/Naturkart-miljodir/nkm-niva/releases/tag/v1.0.0)
- **Report and Data delivery:** [Report and the marine nature map (Marint Naturkart)](https://dataleveranser.miljodirektoratet.no/nedlasting/c1a365bf-ddfd-49ed-af75-a6f9da8ad011/)

## Resulting Products

Delivered by [`scripts/deliver_to_mdir.sh`](./scripts/deliver_to_mdir.sh), all in EPSG:25833. The GeoPackages are made in [`06_final_datasets`](./notebooks/06_final_datasets.ipynb); the GeoTIFFs are the input rasters of the niche model (03a/03b).

| Product | Description | Produced by |
| ------- | ----------- | --- |
| `nkm-nin-hovedtyper_norge_2026_25833.gpkg` | NiN 3.0 main types, split along the EEA 1 km grid, with classification method and uncertainty attributes; QGIS styles in `tegneregler/` | [`06_final_datasets.ipynb`](./notebooks/06_final_datasets.ipynb) |
| `nkm-utbredelsesmodell_norge_2026_25833.gpkg` | Niche (distribution) model with a `statistikk` table of substrate model quality | [`06_final_datasets.ipynb`](./notebooks/06_final_datasets.ipynb) |
| `nkm-miljoevariabler_norge_2026_25833.gpkg` | Environmental variables (light, salinity, substrate, tørrfall, algae) with their uncertainty, method and source; one layer with the same rows, `nk_fid` and `nk_fragment_id` as `nkm-nin-hovedtyper`, but with the variables also where a direct dataset sets the main type; QGIS styles in `tegneregler/` | [`06_final_datasets.ipynb`](./notebooks/06_final_datasets.ipynb) |
| `nkm-direkte-datasett_norge_2026_25833.gpkg` | Source datasets of the directly mapped types, one layer per main type code | [`06_final_datasets.ipynb`](./notebooks/06_final_datasets.ipynb) |
| `nkm-utbredelsesmodell-bunntype_norge_2026_25833.tif` | Bottom type (hard/soft) from the substrate model | [`04_postprocess.ipynb`](./notebooks/01_substrat/04_postprocess.ipynb) |
| `nkm-utbredelsesmodell-bunntype-sannsynlighet_norge_2026_25833.tif` | Calibrated probability per bottom type class (soft, mixed, hard), one band each | [`03_predict.ipynb`](./notebooks/01_substrat/03_predict.ipynb) |
| `nkm-utbredelsesmodell-salinitet-overflate_norge_2026_25833.tif` | Mean surface salinity, 50 m grid | [`sources.py`](./mnk/sources.py) |
| `nkm-utbredelsesmodell-brakkvann_norge_2026_25833.tif` | Brackish water mask from mean surface salinity | [`sources.py`](./mnk/sources.py) |
| `nkm-utbredelsesmodell-lyssone_norge_2026_25833.tif` | Light zone (euphotic/aphotic) from KD490 2020–2025 and depth | [`02_light_attenuation.ipynb`](./notebooks/02_light_attenuation.ipynb) |
| `nkm-utbredelsesmodell-lyssvekking-kd490_norge_2026_25833.tif` | Light attenuation, mean KD490 2020–2025 | [`02_light_attenuation.ipynb`](./notebooks/02_light_attenuation.ipynb) |
| `nkm-utbredelsesmodell-dybde_norge_2026_25833.tif` | Depth (m), 50 m depth model with gaps filled | [`03_predict.ipynb`](./notebooks/01_substrat/03_predict.ipynb) |

### Visualization

Preliminary results at [terriamap.p.niva.no](https://terriamap.p.niva.no/#share=g-229f04a9b2a27b860cd97ef09deca052).

## Repository Structure

```text
nkm-niva/
├── figures/                 # Classification rule diagram and substrate model figures
├── geoserver-access/        # Examples for downloading rasters from GeoServer WCS (Python, R)
├── mnk/                     # Python package used by the notebooks
│   ├── rules.py             # Classification rules for the NiN main types
│   └── substrat/            # Substrate model: labelling, features, training, evaluation
├── model/                   # Trained substrate classifier and calibrators
├── notebooks/
│   ├── 01_substrat/         # Substrate model: labelling, training, prediction, validation
│   ├── 02_light_attenuation.ipynb       # Photic zone from KD490
│   ├── 03a_nisjemodell_raster.ipynb     # Niche model raster
│   ├── 03b_nisjemodell_vector.ipynb     # Niche model polygons (nkm-utbredelsesmodell)
│   ├── 04_combine_remote_sensing_habitat.ipynb  # Combines satellite habitat maps with the niche model
│   ├── 05_combine_direct.ipynb          # Applies directly mapped datasets (ungridded map)
│   ├── 06_final_datasets.ipynb          # Delivered datasets
│   └── scratch/             # Exploratory notebooks, not part of the pipeline
├── scripts/                 # Diagram, style, PMTiles and delivery scripts
├── stylesheets/             # QGIS styles (.qml) for the products
├── tests/                   # pytest tests
├── pyproject.toml           # Package and pixi environment definition
├── pixi.lock
├── LICENSE
└── README.md
```

Each notebook has a pixi task that runs it with papermill (see `[tool.pixi.tasks]` in `pyproject.toml`); `pixi run rerun-from-raster` runs 03a through 06. 04 and 06 read the results of 03b and 05 from `gs://niva-geodata/MarintNaturKart/results/`; upload them with `pixi run upload-results <file>...`, which adds the repository and commit as object metadata. `pixi run rerun-03b-to-05` runs 03b–05 and uploads their results; on a server, `nohup pixi run rerun-03b-to-05 > rerun_03b-05.log 2>&1 &`. `pixi run classify-rules` renders the rules in [`mnk/rules.py`](./mnk/rules.py) to [`figures/classify_rules.md`](./figures/classify_rules.md).

## Prerequisites

The notebooks read inputs from and write results to `gs://niva-geodata/MarintNaturKart/`, so they can be run from any machine with access to the bucket. The bucket is private: log in with `gcloud auth login` (or `gcloud auth application-default login`) before running; [`mnk/gcs.py`](./mnk/gcs.py) passes the credentials to GDAL and pyarrow on `import mnk`. On a Google Cloud VM the VM's service account is used. The results in the bucket are work in progress; the delivered datasets are listed under [Resulting Products](#resulting-products).

- **Hardware:**
  - **OS:** Linux, Windows or macOS (pixi platforms `linux-64`, `win-64`, `osx-64`, `osx-arm64`); developed on Linux
  - **Memory (RAM):** ~240 GB for substrate training (`01_substrat/02_modelling`); up to ~60 GB for `04_combine_remote_sensing_habitat`; 32 GB for the other notebooks
  - **CPU:** 8 cores are usually sufficient
  - **GPU:** Not required
- **Runtime environment:**
  - **Local PC or JupyterHub:** run notebooks with `pixi run <task>`, or install a Jupyter kernel with the pixi PROJ/GDAL paths using `pixi run install-kernel`.
- **Software:**
  - [pixi](https://pixi.prefix.dev/latest/installation/)
  - GDAL ≥ 3.12.2 with Parquet support, and GRASS ≥ 8 (installed by pixi from conda-forge)
  - QGIS for the styled GeoPackages (optional)
- **AI tools:**
  - Claude Opus 4.8 and Claude Opus 5.5 via [goose](https://github.com/block/goose), used for code generation and documentation in the later parts of the project.
- **Programming languages:**
  - Python (≥ 3.10, < 3.15)
- **Analysis environment definition:**
  - `pyproject.toml` and `pixi.lock` define the full environment:

    ```bash
    pixi install
    pixi run pytest
    ```

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
