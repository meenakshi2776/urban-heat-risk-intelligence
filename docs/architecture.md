# Project Architecture

This project uses an offline geospatial data pipeline to prepare seasonal heat, land-cover, population and location-based features for Hyderabad. The processed outputs are then used by a Streamlit application to explore heat patterns, population exposure and cooling-access indicators.

The pipeline and dashboard are separate: computationally intensive raster processing and model evaluation are performed offline, while the deployed application reads prepared datasets.

## 1. High-level architecture

```mermaid
flowchart TD
    A[Open data sources] --> B[Data acquisition and quality checks]
    B --> C[Study area and spatial grid]
    C --> D[Raster and vector preprocessing]
    D --> E[Seasonal grid-cell datasets]
    E --> F[Feature engineering]
    F --> G[Exploratory and seasonal analysis]
    F --> H[Machine learning experiments]
    H --> I[Spatial cross-validation and evaluation]
    F --> J[Heat vulnerability index]
    I --> K[Model outputs and explanations]
    J --> L[Prepared application datasets]
    K --> L
    G --> L
    L --> M[Streamlit dashboard]
```

## 2. Data sources

The project combines publicly available geospatial datasets:

- **Landsat 8/9 Collection 2 Level-2:** Land surface temperature and vegetation-related information.
- **ESA WorldCover:** Land-cover classification.
- **WorldPop:** Gridded population estimates.
- **Copernicus DEM GLO-30:** Elevation information.
- **OpenStreetMap:** Parks, roads, clinics and other mapped urban features.

The sources, licences, dates and known limitations are documented in `docs/data_sources.md`.

## 3. Spatial preprocessing

The study area is represented using an approximate Hyderabad core urban boundary.

The main analysis uses a 300-metre grid in UTM Zone 44N. Raster and vector datasets are processed and summarised at grid-cell level to create comparable spatial observations.

Seasonal datasets are prepared to examine how surface-temperature patterns and their relationships with urban features vary across the year.

The grid cells are analytical units. They should not be interpreted as official municipal wards or administrative neighbourhood boundaries.

## 4. Feature engineering and analysis

Features are prepared from the processed satellite, land-cover, population, terrain and OpenStreetMap datasets.

The analysis includes:

- Seasonal land surface temperature patterns.
- Vegetation and land-cover characteristics.
- Population distribution.
- Built-up and surrounding land characteristics.
- Distance and neighbourhood-related spatial features.

Exploratory analysis is used to examine seasonal differences and relationships between these variables.

## 5. Machine learning and evaluation

The modelling workflow compares four regression approaches:

- Linear Regression
- Random Forest
- Gradient Boosting
- XGBoost

The models study relative land surface temperature patterns using engineered spatial features.

Evaluation includes spatial cross-validation using held-out geographic blocks and buffer areas. Random-split results are also compared to show why spatial validation matters for geographic data.

Model interpretation and feature-contribution analysis are included in the modelling workflow. Detailed results and limitations are recorded in `docs/phase7_models.md`.

**Important:** Model outputs represent estimated relative land surface temperature patterns. They are not measurements of air temperature, personal heat exposure or how hot a person feels.

## 6. Heat vulnerability screening

A separate weighted index combines indicators related to surface heat, population, vegetation, built-up characteristics and mapped park access.

The index is intended as a transparent screening tool for comparing grid cells. It is not an official government risk classification or a health-based vulnerability assessment.

The assumptions, weights and sensitivity analysis are documented in `docs/phase8_vulnerability.md`.

## 7. Dashboard and deployment

The Streamlit application is located in `app/`.

It reads prepared datasets from `app_data/` and provides views for:

- Overview dashboard
- Seasonal heat maps
- Grid-area comparisons
- Green-cover analysis
- Heat vulnerability screening
- Cooling intervention priorities
- Model performance
- Data sources and methodology

The application is designed for interactive exploration of the prepared analysis. It does not run the complete satellite-processing or model-training pipeline each time a visitor opens the dashboard.

## 8. Main repository components

| Path | Purpose |
|---|---|
| `app/` | Streamlit application and page views |
| `app_data/` | Prepared datasets used by the deployed app |
| `config/` | Project configuration |
| `data/` | Local data and intermediate project outputs |
| `docs/` | Data sources, methods, results and testing notes |
| `notebooks/` | Data exploration and supporting notebooks |
| `scripts/` | Pipeline execution and data preparation scripts |
| `src/urban_heat/` | Reusable processing, feature, analysis and modelling code |
| `tests/` | Automated tests |
| `.github/workflows/` | Automated checks using GitHub Actions |

## 9. Reproducibility and limitations

The project separates data preparation from dashboard delivery to keep the deployed application lightweight.

Reproduction depends on the availability of the original open datasets, compatible software dependencies and the documented processing steps.

Important limitations include the approximate study boundary, 300-metre spatial resolution, mid-morning satellite observations, variation in OpenStreetMap coverage and the limitations of population and land-cover datasets.

The results describe spatial associations and screening indicators. They do not establish that a particular intervention will cause a specific reduction in temperature.

For detailed implementation steps and results, refer to the phase-wise documentation in the `docs/` directory.
