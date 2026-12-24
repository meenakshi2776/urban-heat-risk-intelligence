# Phase 10: testing and optimisation

## Checks run (20 December 2026)
| Check | Result |
|---|---|
| Automated tests | 78 pass (pipeline units, spatial validation, index, 18 page tests, PDF builder) |
| Lint (ruff, errors and unused code) | Clean after removing unused imports and variables; notebook cell fragments (`scripts/*_cell.py`) are excluded because they are pasted into notebooks |
| Clean-environment run | A new virtual environment with only `requirements.txt` (no geopandas, rasterio, xgboost or shap) served all eight pages with no errors |
| Browser check | Every page opened in Chrome against that clean environment; maps, charts, tables, sliders rendered |
| Memory | About 600 MB resident after opening all eight pages once (free hosting limits are around 1 GB) |
| Secrets scan | No keys, tokens or credentials in tracked files. Planetary Computer links are signed at run time in the notebooks and never stored |
| Repository size | About 7 MB tracked; raw, interim and processed data are ignored; the app's 4 MB data pack is committed |
| Continuous integration | `.github/workflows/tests.yml` is configured to run lint and tests automatically on every push and pull request. Check the repository's Actions tab for the status of individual workflow runs. |

## Optimisations already in place
The heavy work (rasters, features, models, index) runs offline and the app reads one 4 MB table; map colours are computed with vectorised numpy; cell shapes and data are cached across reruns.

## Known issues, not fixed
- Each map redraw sends roughly 4 MB to the browser. A tile or raster approach would be lighter but loses cell hover.
- The basemap could not be loaded in the build sandbox; verify on the first deployed run.
- Arrow type warnings for mixed-type table columns were fixed in the model table; none are known elsewhere.
