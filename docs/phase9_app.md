# Phase 9: the web app

Run locally: `pip install -r requirements.txt` then `streamlit run app/streamlit_app.py`. The app reads only `app_data/` (4 MB, committed). Rebuild that folder after changing the pipeline with `python scripts/build_app_data.py`.

## Pages
| Page | What it does |
|---|---|
| Overview Dashboard | Key numbers, class map, share of people in the top fifth by season, plain-language findings, PDF summary report |
| Hyderabad Heat Map | Four layers (relative surface temperature, NDVI, model estimate on unseen areas, observed minus model); filters for value range, people per cell, land cover; histogram; CSV download |
| Neighbourhood Analysis | 2.4 km grid-square areas (no wards available); ranking table, comparison of two to four areas, focused map, CSV |
| Green Cover Analysis | Tree cover and NDVI maps, people-weighted greenness, tree cover against temperature, park access with a size option and distance slider |
| Heat Vulnerability | Weights as sliders, live recalculation of the index and map, what sets the top fifth apart, weight-sensitivity table, CSV with the chosen weights |
| Cooling Intervention Priorities | Filter by persistence, people and what drives a cell; priority areas table; measures table with caveats; CSV |
| Model Performance | Per-season table for all four models and three feature sets, random versus spatial validation, SHAP bars, figures |
| Data Sources and Methodology | Source table with licences and limits, definitions, pipeline, known limits, attribution |

A season selector in the sidebar applies to every page that shows a season.

## Design
Warm off-white surface, forest green, charcoal text, a single diverging blue-to-red scale for temperature and a five-step cream-to-dark-red scale for classes. Serif headings, thin 1 px borders, no gradients, shadows, glow or emojis. Every page that shows a derived result carries a note on what it is not (surface temperature is not air temperature; the index is not a health measure; the boundary is approximate).

## Checks made
- 18 automated page tests (each page, two seasons, plus the entry point and the PDF builder). Together with the pipeline tests, the suite has 78 tests.
- All pages were opened in a real Chrome browser against the running app and inspected as screenshots; the cell map, charts, tables and sliders render.
- **Not checked here:** the basemap tiles (CARTO) are blocked inside the build sandbox, so they were not seen. The cell squares and tooltips work without them. Confirm tiles on the first deployed run.

## Known limits of the app
- Static: no live data, no refresh. "Last built" is shown.
- Maps send about 4 MB of cell shapes to the browser on each redraw, so the first load on a slow connection takes a few seconds.
- The vulnerability sensitivity table and robustness figures are precomputed for the published weights; only the score, class and map respond to the sliders.
- The comparison areas are grid squares labelled by row and column; partial squares at the edge of the boundary are hidden by default.
