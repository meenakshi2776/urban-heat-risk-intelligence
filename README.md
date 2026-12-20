# Urban Heat Risk and Cooling Access Intelligence: Hyderabad

An open-data study and web app on where mid-morning surface heat, crowding and a lack of green cover coincide across the Hyderabad core urban area, built from satellite and map data only.

**Live app:** to be added after deployment. **Run it locally:** see below.

![Relative heat vulnerability by season](docs/figures/fig10_vulnerability.png)

## What this is, and what it is not
- It measures **land surface temperature (LST)** from Landsat 8/9 at about 10:30 IST. LST is not air temperature and not how hot people feel.
- The **heat vulnerability index** is a transparent screening score (heat, people, lack of green, built-up share, distance to a mapped park). It is **not** an official or health-based risk measure: age, income, health and housing are not in the data.
- Everything is an **association** across places. Nothing here estimates how much a tree, roof or park would cool anything.
- The **study boundary is approximate**: about 1,501 km2, or 73% of the 2,053 km2 Core Urban Region. No official outline was found. Results describe this area only.
- The app is a **static analysis**, not a live feed.

## Main findings (all with the caveats above)
- In March to May, built-up cells are not hotter than open land at 10:30 (about 0.8 C cooler). After the monsoon they are about 2 C warmer. Heat patterns depend on the season, so models and the index are made per season.
- Tree cover and nearby greenness are the strongest land-based links to cooler ground; mapped parks are too small and rare to show an effect at 300 m.
- Land features explain about half of the March to May pattern in places the model has not seen (R2 0.52, spatial validation), less in the monsoon (0.35). Random splits would have claimed 0.69 to 0.79.
- About 36% of people (3.1 million) live in the highest-scoring fifth of cells in March to May; 1,476 cells (about 1.9 million people) are in that fifth in all four seasons.

Details, numbers and limits are in `docs/` (one note per phase).

## Data (all open; no raw data is stored in this repository)
| Data | Source | Licence |
|---|---|---|
| Surface temperature, NDVI | Landsat 8/9 Collection 2 Level-2 (USGS) via Microsoft Planetary Computer | Public domain |
| Land cover | ESA WorldCover 2021 | CC BY 4.0 |
| Population | WorldPop R2025A (alpha) | CC BY 4.0 |
| Elevation | Copernicus DEM GLO-30 | Copernicus DEM licence |
| Parks, roads, clinics, civic buildings, boundary | OpenStreetMap | ODbL 1.0 |

See `docs/data_sources.md` and the Data Sources page of the app. Basemap: CARTO, OpenStreetMap contributors.

## Method in short
300 m grid in UTM 44N, per-season composites with a quality rule, spatial and neighbourhood features, four models (Linear Regression, Random Forest, Gradient Boosting, XGBoost) validated on held-out 12 km blocks with a 3 km buffer, SHAP for explanation, and a weighted percentile index with a weight-sensitivity check. See `docs/architecture.md`.

## Run the app
```bash
pip install -r requirements.txt
streamlit run app/streamlit_app.py
```
The app reads the small packed files in `app_data/` (4 MB). Rebuild them with `python scripts/build_app_data.py`.

## Reproduce the analysis
The downloads run in Google Colab notebooks (`notebooks/`, run in order 01 to 06), because they need access to the data hosts. The processing, features, models and index then run locally:
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-pipeline.txt
python scripts/check_environment.py
pytest
```
Scripts are listed in `docs/architecture.md`; each phase note says which script produced which result.

## Layout
`app/` Streamlit app | `src/urban_heat/` processing, features, analysis, models | `scripts/` pipeline entry points | `notebooks/` Colab download notebooks | `tests/` | `docs/` phase notes and figures | `app_data/` packed data for the app | `config/` settings

## Known limits
Mid-morning overpass only; approximate boundary; 300 m grid cells, not wards; modelled population; one land-cover year; OpenStreetMap completeness varies; no weather (air temperature) data yet.

## Licence
No licence has been chosen yet. Until one is added, all rights are reserved by the author. Data licences above apply to the underlying data.
