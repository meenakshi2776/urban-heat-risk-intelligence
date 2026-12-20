import pandas as pd
import streamlit as st
from app import common as C

C.setup("Data sources and methodology", "What was used, how it was processed and what it cannot tell you.")
C.require_data()
osm = C.load_json("osm_info")
st.subheader("Data sources")
st.dataframe(pd.DataFrame([
    ["Land surface temperature, NDVI", "Landsat 8/9 Collection 2 Level-2 (USGS), via Microsoft Planetary Computer", "30 m (thermal about 100 m), aggregated to 300 m", "Mar-May 2014-2026; other seasons 2019-2026; monsoon 2022-2026", "USGS, public domain", "Mid-morning (about 10:30 IST) only; clear days only; usable-year rules in Methodology below"],
    ["Land cover", "ESA WorldCover 2021 v200", "10 m, shares per 300 m cell", "2021 (used for all years)", "CC BY 4.0", "One year; classification errors; 'grassland' is mostly dry open land in spring (not field-checked)"],
    ["Population", "WorldPop R2025A v1 constrained, 100 m (alpha)", "100 m, converted to people per cell", "2026 estimate", "CC BY 4.0", "Modelled, not counted; adjusted to national totals, so recent change is not reliable"],
    ["Elevation", "Copernicus DEM GLO-30", "30 m", "Single surface model", "Copernicus DEM licence", "Includes buildings and canopy"],
    ["Parks, major roads, hospitals and clinics, civic buildings", "OpenStreetMap via Overpass", "Vector", f"Snapshot {osm['result']['parks']['osm_data_timestamp'][:10]}", "ODbL 1.0", "Volunteer-mapped; clinics under-mapped; a mapped park may not be open or shaded"],
    ["Study boundary", "OpenStreetMap relations (Hyderabad district plus two neighbouring districts)", "Vector", "Snapshot", "ODbL 1.0", "Approximate: 1,501 km2 of the 2,053 km2 Core Urban Region; no official file found"]],
    columns=["Data", "Source", "Resolution", "Period", "Licence", "Main limitation"]), hide_index=True, width="stretch")
C.note("Not used: air-temperature or weather data (ERA5-Land needs a Copernicus account and was not downloaded), ward boundaries, census age or income data, MODIS (Terra stopped on 1 December 2026), live feeds. **Nothing in this app is live.**")

st.subheader("Definitions that matter")
st.markdown("""
| Term | Meaning here |
|---|---|
| Land surface temperature (LST) | Temperature of the ground, roofs and canopy seen from space, at about 10:30 IST |
| Relative surface temperature | A cell's LST minus the median of the study area on the same dates, averaged over usable years, so differences in which dates were clear do not matter |
| Air temperature | Not measured here |
| Heat exposure | How much heat a place and its people are subject to (approximated by relative LST and population) |
| Heat vulnerability | Likelihood of harm, which depends on age, health, income, housing and cooling access. **Not measured here.** The index is a screening score only |
""")

st.subheader("Pipeline")
st.markdown("""
1. **Ingestion:** Landsat scenes for each season and year (clear-sky pixels only, using the scene quality flags), WorldCover, DEM, WorldPop and OpenStreetMap, all stored unchanged as raw data.
2. **Grid and CRS:** everything is resampled onto one 300 m grid in UTM zone 44N (EPSG:32644), aligned to the Landsat 30 m grid; results are stored in lon/lat (EPSG:4326) for mapping. Resampling is by averaging; WorldPop is converted to density, resampled, and converted back to counts so totals are preserved.
3. **Quality rule:** a season-year is used only if at least 90% of cells have a value and the median cell has at least two clear observations. Monsoon 2019-2021 failed this and is excluded.
4. **Features:** shares and averages within about 1 km and 3 km, distances to water, trees, dense built-up areas, the population centre, parks, roads, clinics and civic buildings.
5. **Models:** Linear Regression, Random Forest, Gradient Boosting and XGBoost, one per season, validated on held-out 12 km blocks.
6. **Index:** percentile ranks combined with published weights (see the Heat Vulnerability page).
""")

st.subheader("Known limits")
st.markdown("""
- The overpass is mid-morning, so the afternoon peak and night-time heat are not seen. The seasonal pattern shows why this matters: built-up land is cooler than open land at that hour in March to May and warmer after the monsoon.
- The boundary is approximate and cells are 300 m squares, not wards or neighbourhoods.
- A year-to-year trend cannot be read from this data (the observation dates differ every year).
- Population is modelled. The last Indian census was in 2011.
- All relationships shown are associations across places. Correlation is not causation, and nothing here predicts the effect of an intervention.
""")

st.subheader("Reports and reproducibility")
st.markdown("Phase notes with all numbers and their caveats are in the project's `docs/` folder: data audits, exploratory analysis, seasonal analysis, features, models and index. The code, tests and pipeline notebooks are in the GitHub repository (link added once published).")
st.subheader("Attribution")
st.markdown(C.ATTRIBUTION)
st.caption(f"App data built on {C.last_updated()}. Static analysis, not live.")
