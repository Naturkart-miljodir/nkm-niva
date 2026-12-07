# Marine Nature Mapping (Marint Naturkart)

This repository contains code for the marine nature mapping project "Marint Naturkart" (2025–2027).

Predictive modelling based on environmental variables, drone and satellite data, together with directly mapped datasets, is used to classify marine nature types at the main type level according to [NiN 3.0](https://artsdatabanken.no/naturtyper/natur-i-norge/NIN-3.0-T-C-PE-NA-MB-NA-M).

### Related repositories

- **[github.com/naturkart-miljodir/nkm-seabee-ai](https://github.com/Naturkart-miljodir/nkm-seabee-ai)**: AI-based semantic segmentation of drone imagery to produce habitat maps used as training data for satellite-based habitat mapping.
- **[github.com/naturkart-miljodir/nkm-fieldgeo](https://github.com/naturkart-miljodir/fieldgeo)**: Satellite-based habitat mapping using drone-derived training data. The resulting habitat maps are used as input to the marine nature type models in this repository to classify marine nature types according to the NiN 3.0 main type typology.

### Releases

#### v1.0.0 – Marint Naturkart 2026

- **Delivery date:** December 2026
- **Code delivery:** [GitHub Release v1.0.0](https://github.com/Naturkart-miljodir/nkm-niva/releases/tag/v1.0.0)
- **Report and Data delivery:** [Report and the marine nature map (Marint Naturkart)](https://dataleveranser.miljodirektoratet.no/nedlasting/c1a365bf-ddfd-49ed-af75-a6f9da8ad011/)

## Resulting Products

_List the main resulting datasetts, applications, or other products resulting from this project._

| Product | Description | URL |
| ------- | ----------- | --- |
|         |             |     |

### Visualization

Results at [terriamap.p.niva.no](https://terriamap.p.niva.no/#share=g-229f04a9b2a27b860cd97ef09deca052).

## Repository Structure

_Provide an overview of the repository structure here._

```text
nk-template/
├── src/
├── LICENSE
└── README.md
```

## Prerequisites

_Document all prerequisites needed to run the analysis and reproduce the results. Complete the relevant sections below and remove any sections that do not apply._

- **Hardware:**
  - **OS:** [name, version/build]
  - **Memory (RAM):** [total GB, speed]
  - **CPU:** [model, total cores/threads]
  - **GPU:** [model, VRAM, driver/CUDA]
  - **Storage:** [type, size]
  - **Performance:** _Preferably specify expected runtime or benchmark tests for the analyses._
- **Runtime environment:**
  - **Container:** _Dockerfile, docker compose, and other relevant config files._
  - **Local PC:** _OS and version/build, key system dependencies (e.g., GDAL), and any other dependencies required by Python/R packages._
  - **Databricks:** _Databricks Runtime version, any cluster init scripts, or policy requirements._
  - **Other runtime environments:** _Describe relevant configurations and system requirements._
- **Software:**
  - [Software (version ≥ x.x)]
  - _Document all required software dependencies and versions (QGIS, ArcGIS Pro, E-cognition, FME, etc.)._
- **AI tools:**
  - [AI tool (model + version ≥ x.x)]
  - _Document all AI tools and versions used (ChatGPT, Claude, etc.)._
  - _Include all relevant instruction files (e.g., `AGENTS.md` or `CLAUDE.md`) in the repository._
  - _Briefly describe how the AI tools were used (e.g., documentation, analysis, code generation)._
- **Programming languages:**
  - [Programming language (version ≥ x.x)]
  - _Document all programming languages and versions used (Python, R, SQL, etc.)._
- **Analysis environment definition:**
  - All required packages, dependencies, and versions must be specified in an environment file stored in the repository.
  - The environment file must be sufficient to recreate the analysis environment without manual installation or manual package/version specification.
  - `renv.lock` (_recommended for R_), `pyproject.toml` (_recommended for Python_), `environment.yml`, `pixi.toml`, or `requirements.txt`.

  **R environment:**
  - We recommend using `renv` to manage packages and dependencies.
  - Any system dependencies required to build or run packages (e.g., GDAL, PROJ, and GEOS for geospatial packages) must be documented.
  - If installing system dependencies requires dedicated commands, we recommend including a script (e.g., `.sh`) that documents the installation steps.
  - R version must be >4.4.

  **Python environment:**
  - We recommend using `uv` as the package manager and defining the environment in `pyproject.toml`.
  - If conda support is required, we recommend using `pixi`.
  - See the [uv-demo](https://github.com/miljodirektoratet/uv-demo) repository for recommended practices for Python development and reproducible environments.
  - Python version must be >3.11.

  **ArcPy environment:**
  - For analyses using ArcPy, ArcGIS Pro's conda environment is recommended.
  - The environment should be exported to an `environment.yml` file stored in the repository.
  - See [gis-utils-public](https://github.com/miljodirektoratet/gis-utils-public) for recommended practices for ArcPy development and reproducible environments.

## Setup

Install the environment with [pixi](https://pixi.prefix.dev/latest/installation/) and log in to
Google Cloud; inputs and results are on `gs://niva-geodata/MarintNaturKart/`.

```bash
pixi install
pixi run install-kernel   # Jupyter kernel with the pixi PROJ/GDAL paths (JupyterHub)
```

## Pipeline

Each notebook has a pixi task that runs it with papermill.

| Step | Notebook | Task | Output |
| --- | --- | --- | --- |
| 01 | [`01_substrat/`](./notebooks/01_substrat/) | `labelling`, `modelling`, `predict`, `postprocess`, `validate` | Substrate (bunntype) raster and probabilities |
| 02 | [`02_light_attenuation`](./notebooks/02_light_attenuation.ipynb) | – | Photic zone from KD490 |
| 03a | [`03a_nisjemodell_raster`](./notebooks/03a_nisjemodell_raster.ipynb) | `nisjemodell-raster` | Niche model polygons |
| 03b | [`03b_nisjemodell_vector`](./notebooks/03b_nisjemodell_vector.ipynb) | `nisjemodell-vector` | `nkm-utbredelsesmodell` |
| 04 | [`04_combine_remote_sensing_habitat`](./notebooks/04_combine_remote_sensing_habitat.ipynb) | `combine-remote-sensing` | Marint naturkart where SeaBee habitat classes modelled by FieldGeo from satellite imagery are combined with nkm-utbredeksemodell|
| 05 | [`05_combine_direct`](./notebooks/05_combine_direct.ipynb) | `combine-direct` | `marint-naturkart-ungridded` |
| 06 | [`06_final_datasets`](./notebooks/06_final_datasets.ipynb) | `final-datasets` | `nkm-nin-hovedtyper` (EEA 1 km grid), GeoPackages |

`rerun-from-raster` and `rerun-from-vector` run 03a/03b through 06.

## Classification rules

The rules are defined in [`mnk/rules.py`](./mnk/rules.py). `pixi run classify-rules` draws them as a
decision tree in [`figures/classify_rules.md`](./figures/classify_rules.md) (Mermaid, with a table of the
direct datasets) and [`figures/classify_rules_samlet.png`](./figures/classify_rules_samlet.png).

## Tests

```bash
pixi run pytest
```



## Documentation

_Provide details about documentation here or refer to the /docs directory._

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
