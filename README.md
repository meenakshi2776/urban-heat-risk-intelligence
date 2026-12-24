# Urban Heat Risk and Cooling Access Intelligence: Hyderabad

An open-data geospatial analytics project exploring how mid-morning land surface heat, population exposure and access to mapped green spaces vary across the Hyderabad study area. The project combines satellite observations, open geospatial datasets, spatial validation and an interactive Streamlit dashboard.

**Live app:** https://hyderabad-heat-risk.streamlit.app/

**Repository:** https://github.com/meenakshi2776/urban-heat-risk-intelligence

> The dashboard presents a precomputed analysis, not a live monitoring system. The free hosting service may take a moment to wake up.

## Project overview

Urban heat is not distributed evenly across a city. This project examines seasonal land-surface temperature patterns alongside population, land cover, built-up areas and mapped green spaces. It provides an exploratory screening view to help identify locations that may merit closer investigation.

The analysis uses a regular 300 m grid over an approximate Hyderabad core urban study area. Grid cells are analytical units; they are not official administrative wards.

### Project objectives

- Map seasonal land surface temperature patterns using Landsat 8/9 observations.
- Explore how land cover, built-up intensity, population and green features relate to surface heat.
- Compare machine-learning models using spatially separated validation.
- Create a transparent, season-specific heat-vulnerability screening index.
- Explore mapped green-cover and park accessibility through an interactive dashboard.

## Dashboard features

| Section | What it covers |
|---|---|
| Overview Dashboard | Summary indicators and seasonal patterns |
| Hyderabad Heat Map | Spatial distribution of surface heat |
| Neighbourhood Analysis | Comparison of grid-based local patterns |
| Green Cover Analysis | Land-cover and mapped green-space patterns |
| Heat Vulnerability | Season-specific screening index |
| Cooling Intervention Priorities | Exploratory locations for further assessment |
| Model Performance | Model comparison and validation results |
| Data Sources and Methodology | Dataset descriptions and project methods |

## Selected model results

The project compared Linear Regression, Random Forest, Gradient Boosting and XGBoost. The figures below are selected results from the spatially validated feature set that excludes satellite greenness derived from the same Landsat observations as the target.

| Season | Selected model | Spatial validation R² |
|---|---|---:|
| Pre-monsoon (March–May) | XGBoost | 0.52 |
| Monsoon | Random Forest | 0.35 |
| Winter | XGBoost | 0.53 |
| Post-monsoon | XGBoost | 0.61 |

Validation holds out spatial blocks and applies a buffer between training and test areas. This is a more demanding test of geographic generalisation than a random split, which can produce optimistic scores when nearby locations appear in both sets. See `docs/phase7_models.md` for model comparisons, error metrics and validation details.

## Selected observations

- The relationship between built-up land and surface temperature changes by season. In the March–May analysis, built-up cells were not hotter than open land in the mid-morning observations; after the monsoon, they were about 2°C warmer.
- Tree cover and nearby greenness show strong associations with cooler land surface patterns. Mapped parks are relatively small and uncommon at this grid resolution, so their effect is difficult to distinguish.
- The spatially validated models explain different amounts of the seasonal surface-temperature pattern; performance is lower in the monsoon than in the other reported seasons.
- The screening analysis places approximately 36% of the study-area population (about 3.1 million people) in the highest-scoring fifth of cells during March–May. This is an index-based screening result, not an official population-risk estimate.

These are exploratory spatial associations. They do not establish that a particular intervention will cause a measured cooling effect.

## Data sources

The project uses open datasets; raw source datasets are not stored in this repository.

| Data | Source |
|---|---|
| Land surface temperature and NDVI | Landsat 8/9 Collection 2 Level-2 via Microsoft Planetary Computer |
| Land cover | ESA WorldCover 2021 |
| Population | WorldPop R2025A |
| Elevation | Copernicus DEM GLO-30 |
| Parks, roads, clinics, civic buildings and mapped features | OpenStreetMap |

See [Data Sources](docs/data_sources.md) for dataset details, attribution and licence information. The dashboard basemap uses CARTO and OpenStreetMap contributors.

## Methodology

1. **Data collection:** obtain satellite, land-cover, population, elevation and OpenStreetMap layers.
2. **Preprocessing:** prepare seasonal Landsat composites and align spatial datasets to a common projected coordinate system.
3. **Grid construction:** represent the study area using 300 m analytical grid cells.
4. **Feature engineering:** derive land-cover, population, terrain, built-up and neighbourhood features.
5. **Exploratory analysis:** examine seasonal patterns and relationships between surface temperature and explanatory features.
6. **Model training and validation:** compare regression models using held-out spatial blocks and a buffer to reduce spatial leakage.
7. **Vulnerability screening:** combine selected indicators into a weighted, season-specific percentile index and examine weight sensitivity.
8. **Dashboard development:** present maps, comparisons, model results and methodology in a Streamlit application.

For the project structure and component relationships, see [Architecture](docs/architecture.md). Further phase-specific details are available in the `docs/` directory.

## Technology stack

- **Language and data analysis:** Python, Pandas, NumPy
- **Machine learning:** Scikit-learn, XGBoost, SHAP
- **Geospatial analysis:** raster and vector data processing, coordinate reference systems, spatial grids
- **Visualisation:** Plotly, Matplotlib, PyDeck
- **Application:** Streamlit
- **Quality checks:** Pytest, Ruff, Git and GitHub Actions

## Run locally

### 1. Clone the repository

```bash
git clone https://github.com/meenakshi2776/urban-heat-risk-intelligence.git
cd urban-heat-risk-intelligence
```

### 2. Create and activate a virtual environment

**Windows (PowerShell):**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Start the dashboard

```bash
streamlit run app/streamlit_app.py
```

The application uses the precomputed files packaged in `app_data/`. The full data preparation and modelling workflow is documented separately in the repository.

## Repository structure

```text
.
├── app/                 # Streamlit dashboard
├── app_data/            # Precomputed data used by the dashboard
├── config/              # Project configuration
├── data/                # Data workspace
├── docs/                # Architecture and phase documentation
├── notebooks/           # Exploratory and data-download notebooks
├── scripts/             # Pipeline entry points
├── src/urban_heat/      # Processing, features, analysis and models
├── tests/               # Automated tests
├── .github/workflows/   # CI workflows
├── pyproject.toml       # Project and tool configuration
└── requirements.txt     # Python dependencies
```

## Testing and code quality

Project documentation records **78 automated tests** and a clean Ruff lint check for the documented project test run. The GitHub Actions workflow is configured to run quality checks. See [Testing Notes](docs/phase10_testing.md) for the recorded test and validation details.

## Limitations and responsible interpretation

- **Surface temperature is not air temperature.** Landsat land surface temperature is a satellite-derived surface measurement, not the temperature people experience.
- **Observation time is limited.** The satellite observations represent a mid-morning overpass (approximately 10:30 IST), not conditions throughout the day or night.
- **The boundary is approximate.** The study area covers an estimated 1,501 km², around 73% of the 2,053 km² Core Urban Region; results should be interpreted within this study boundary.
- **Grid cells are not wards.** The analysis uses 300 m cells and should not be interpreted as official ward-level statistics.
- **The vulnerability index is a screening tool.** It does not include individual-level factors such as age, income, health, housing quality or access to services, and it is not an official or health-based risk assessment.
- **Associations are not causal effects.** The analysis does not quantify how much a tree, roof, park or other intervention would reduce temperature.
- **Input data have limitations.** Population and land-cover products have their own resolution and reference dates; OpenStreetMap completeness varies by location.
- **The dashboard is static.** It displays precomputed results and is not connected to a live sensor or weather feed.

## Further documentation

- [Architecture](docs/architecture.md)
- [Data sources](docs/data_sources.md)
- [Model evaluation](docs/phase7_models.md)
- [Application details](docs/phase9_app.md)
- [Testing notes](docs/phase10_testing.md)

## Author

**Meenakshi Singanamala**  
B.Tech, Computer Science and Engineering  
[GitHub](https://github.com/meenakshi2776)

---

This project is an independent open-data exploration of urban heat patterns, geospatial analysis and machine learning for Hyderabad.
