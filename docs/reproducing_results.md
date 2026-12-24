# Reproducing the Results

This guide explains what can be reproduced from a fresh clone of this repository, which input files are required, and how the analysis outputs are used by the dashboard.

## 1. What is included in GitHub?

The repository includes:

- Streamlit application source code.
- Precomputed dashboard data in `app_data/`.
- Data processing and modelling scripts.
- Data acquisition and analysis notebooks.
- Documentation, configuration and automated tests.
- The approximate study-area boundary.

The original satellite rasters, population rasters, intermediate datasets and some OpenStreetMap acquisition files are not included.

Therefore, the dashboard can be run directly, but the complete research pipeline cannot be rebuilt from the repository alone.

## 2. Run the dashboard

Clone the repository:

```bash
git clone https://github.com/meenakshi2776/urban-heat-risk-intelligence.git
cd urban-heat-risk-intelligence
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\\Scripts\\Activate.ps1
```

Install application dependencies:

```bash
pip install -r requirements.txt
```

Start the application:

```bash
streamlit run app/streamlit_app.py
```

The application reads its prepared datasets from `app_data/`.

## 3. Inputs required for full reproduction

The processing scripts expect source files under `data/raw/`, including:

- Landsat yearly cell composites and grid metadata.
- ESA WorldCover 2021 cell data.
- Copernicus DEM elevation data.
- WorldPop population cell data.
- OpenStreetMap parks, roads and facilities.

The expected input structure is documented in the acquisition and processing scripts and notebooks.

The original source files must be acquired and processed before the full pipeline can run.

## 4. Analysis workflow

The analysis is built in stages:

1. Acquire Landsat observations and prepare yearly composites using the Landsat notebooks.
2. Acquire land-cover and elevation layers.
3. Prepare population data for the study grid.
4. Prepare seasonal temperature and greenness datasets using the seasonal notebooks and processing workflow.
5. Combine the prepared source layers into `data/processed/cells.parquet` using `scripts/build_cells.py`.
6. Create seasonal analysis outputs using `scripts/seasons_analysis.py`.
7. Generate neighbourhood features using `scripts/build_features.py`, then add OpenStreetMap features using `scripts/add_osm_features.py`.
8. Train and evaluate models using `scripts/run_models.py`.
9. Generate model explanations and figures using `scripts/model_explain.py`.
10. Calculate the vulnerability index using `scripts/build_vulnerability.py`.
11. Package the prepared outputs for the dashboard using `scripts/build_app_data.py`.

Some stages depend on notebook-based acquisition or intermediate files that are not committed. The scripts should not be treated as a single-command, end-to-end pipeline. Run each stage only after its required inputs and preceding outputs are available.

## 5. Model reproduction

After the required processed datasets and feature files are available, run:

```bash
python scripts/run_models.py
```

This generates model evaluation results and out-of-fold predictions under `data/processed/`.

Then run:

```bash
python scripts/model_explain.py
```

This generates SHAP explanations and model figures.

The model evaluation uses five spatial folds, with 12 km blocks and a 3 km training buffer around held-out blocks.

## 6. Vulnerability and dashboard data

After the required model and feature outputs are available, run:

```bash
python scripts/build_vulnerability.py
python scripts/build_app_data.py
```

The dashboard package is written to `app_data/`.

The build scripts expect the intermediate files produced by earlier stages. Running these commands without those files will fail.

## 7. Verification

The repository includes automated tests and a GitHub Actions workflow.

Run the checks locally:

```bash
pip install -r requirements-pipeline.txt
pip install ruff
ruff check app src scripts tests
pytest -q
```

The workflow checks code quality and tests. It does not download the original datasets or rebuild the complete research pipeline.

For the published model metrics, refer to `app_data/model_results.json` and `docs/phase7_models.md`.

## 8. Reproducibility limitations

- Raw and intermediate research datasets are not committed.
- Some acquisition and preparation steps are notebook-based.
- The approximate study boundary is not an official combined Hyderabad corporation boundary.
- WorldPop population values are modelled estimates.
- The dashboard uses precomputed outputs rather than live satellite observations.
- Rebuilding the complete analysis requires obtaining the original inputs and following the documented processing stages.

These limitations are stated to make the distinction between running the dashboard and reproducing the underlying research clear.
