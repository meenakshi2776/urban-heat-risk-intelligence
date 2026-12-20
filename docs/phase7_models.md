# Phase 7: models and honest evaluation

**What is predicted:** a cell's *relative* land surface temperature (°C above or below the area median of the same dates, averaged over usable years), one model per season, on 16,673 cells (300 m) inside the approximate boundary. It is mid-morning surface temperature seen from Landsat, not air temperature and not felt heat.

**Why a model at all:** to ask how much of the pattern of surface heat is explained by land cover, nearby surroundings, terrain, population and mapped amenities, and which of those matter. It is an association study. It does not show that adding trees or removing buildings would cool anything.

## How it was tested
- **Spatial blocks, not random cells.** Neighbouring cells are very alike (Moran's I about 0.74), so a random split lets a model peek at the neighbours of every test cell. Land was cut into 12 km squares, five folds each holding whole squares, and training cells within 3 km of a held-out square were dropped. Every cell is predicted by a model that never saw its surroundings. Code: `src/urban_heat/models/spatial_cv.py` (tested).
- **Random splits shown for contrast:** they give R² 0.69–0.79; spatial blocks give 0.32–0.61 for the same model (figure 8). Any figure quoted from this project is the spatial one.
- **Three feature sets.** A = everything, including greenness (NDVI) from the same Landsat images (41 features). B = no satellite greenness at all; only land cover (WorldCover), population, terrain, neighbourhood summaries and OpenStreetMap (38). C = B without distance to the population centre (37).
- **Baseline:** predicting the training average (R² about 0, MAE 1.45–1.71 °C).
- **Models:** Linear Regression, Random Forest (150 trees), Gradient Boosting (sklearn, 200 trees), XGBoost (300 trees). Settings were fixed in advance, not tuned on the test blocks, so numbers are not inflated by tuning (and are probably slightly below what tuning would give).
- **Hot-cell scores:** "hot" means the hottest fifth of cells (cut-off from training cells only); the predicted value is compared with the same cut-off for precision, recall and F1, and used as a score for ROC-AUC.

## Results (pooled over five held-out folds)

| Season | Set | Best model | R² | Range over folds | MAE °C | RMSE °C | Hot precision | Hot recall | Hot F1 | ROC-AUC |
|---|---|---|---|---|---|---|---|---|---|---|
| Pre-monsoon (Mar–May, headline) | A | XGBoost | 0.75 | 0.56–0.84 | 0.81 | 1.09 | 0.83 | 0.62 | 0.70 | 0.93 |
| Pre-monsoon | **B** | XGBoost | **0.52** | 0.31–0.57 | 1.13 | 1.53 | 0.75 | 0.52 | 0.58 | 0.87 |
| Monsoon (2022–26) | A | Random Forest | 0.44 | 0.33–0.47 | 1.27 | 1.59 | 0.51 | 0.23 | 0.30 | 0.79 |
| Monsoon | B | Random Forest | 0.35 | 0.27–0.37 | 1.37 | 1.72 | 0.47 | 0.15 | 0.21 | 0.73 |
| Winter | A | XGBoost | 0.66 | 0.56–0.71 | 0.62 | 0.82 | 0.70 | 0.42 | 0.51 | 0.85 |
| Winter | B | XGBoost | 0.53 | 0.35–0.60 | 0.73 | 0.96 | 0.63 | 0.34 | 0.43 | 0.81 |
| Post-monsoon | A | XGBoost | 0.65 | 0.47–0.79 | 0.82 | 1.06 | 0.65 | 0.45 | 0.52 | 0.88 |
| Post-monsoon | B | XGBoost | 0.61 | 0.43–0.73 | 0.87 | 1.12 | 0.63 | 0.43 | 0.49 | 0.87 |

Full table for every season, set and model: `data/processed/model_results.json`; held-out predictions for every cell: `model_oof.parquet`.

### What this says
- **B is the model to use for planning questions.** Greenness from the same satellite images partly *restates* the temperature (cool places are green because the same scene shows both), so A scores higher without telling you more about causes. Dropping it costs a lot in Mar–May (0.75 to 0.52) and little after the rains (0.65 to 0.61).
- **The tree models beat Linear Regression by a clear margin in B** (Mar–May: 0.34 vs 0.52), so the links are non-linear. The three tree models are within 0.02 of each other, so no one of them is meaningfully better; XGBoost is used going forward because it is best or tied in most cells of the table.
- **Roughly half the pattern is explained in Mar–May, and less in the monsoon** (0.35). Monsoon surface temperature depends on soil moisture, cloud and recent rain on each date, none of which these features hold. Monsoon results should be shown with that warning.
- **Accuracy varies by place.** Per-fold R² ranges widely (Mar–May B: 0.31–0.57), so some parts of the city are predicted much worse than others. The typical error is about 1.1 °C, against 1.7 °C for simply guessing the average.
- **The model catches hot cells more reliably than it finds them all.** In Mar–May (B), 75% of cells it flags as hot really are, but it finds only about half of the truly hot ones. Flagging cells from this model would miss many hot places.
- Removing the distance to the population centre barely changes anything (0.52 to 0.52), so the model is not leaning on it.

### What the model leans on (SHAP, Mar–May, set B; figure 9)
Ranked by mean absolute SHAP value: grassland share of the cell, tree cover of the cell, how high the cell sits above its 3 km surroundings, distance to the population centre, then elevation. Grassland, higher ground and distance from the centre push predictions warmer; tree cover, water and nearby tree cover push them cooler. SHAP describes what this fitted model does, not what would happen if the landscape changed.
- **Two cautions.** Elevation and distance to the centre can act as stand-ins for *where in the city* a cell is, so part of the skill is geography, not mechanism. And "grassland" in WorldCover is probably mostly dry open land in spring (not checked on the ground), so it likely stands for bare, sun-baked ground more than for lawns.
- Seasonal SHAP rankings are in `data/processed/shap_results.json`. In the monsoon and after the rains built-up share ranks higher, matching the seasonal reversal found in Phase 5b.

## Limits
Single satellite overpass per date at about 10:30 IST; approximate study boundary (73% of the 2,053 km² target, west and south missing); target and some features come from the same Landsat era; land cover is a 2021 snapshot used for all years; the models were not tuned; confidence intervals are the spread across folds, not formal. The model has been tested only on other parts of Hyderabad, so it says nothing about other cities.

Reproduce: `python scripts/run_models.py` (about 16 min on two cores), then `python scripts/model_explain.py`.
