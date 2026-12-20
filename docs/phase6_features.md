# Phase 6: features (20 December 2026)

Output: `data/processed/features.parquet`, one row per 300 m cell (52,650), made by `scripts/build_features.py`
(part 1, built and checked on real data) and `scripts/add_osm_features.py` (part 2, **waiting for the OpenStreetMap download**).
Study area: the approximate boundary. A report with missing values and ranges is in `data/processed/features_report.json`.

## Part 1: built from layers we already hold (25 features, no missing values inside the boundary)
| Group | Features | What they mean | Source |
|---|---|---|---|
| Surroundings of land cover | `nb1km_` and `nb3km_` plus `built_up`, `tree_cover`, `cropland`, `bare_sparse`, `water` | Average share of that land cover within about 1 km and 3 km (round window, 7 and 21 cells wide) | WorldCover 2021 |
| Surroundings of people | `nb1km_pop_density`, `nb3km_pop_density` | Average people per sq km in the same windows | WorldPop 2026 |
| Surroundings of greenness | `nb1km_ndvi_<season>`, `nb3km_ndvi_<season>` for the four seasons | Average NDVI around the cell, 2019 to 2026 | Landsat |
| Terrain | `elev_above_3km_mean` | Height compared with the 3 km average: negative in a valley, positive on a rise | Copernicus DEM |
| Distances (metres) | `dist_water_m`, `dist_trees_m`, `dist_dense_built_m`, `dist_pop_centre_m` | To the nearest water (over 30% of the cell), tree-dominated cell (over 50%), dense built-up cell (over 75%), and to the population-weighted centre of the study area | WorldCover, WorldPop |

The cell's own land cover, NDVI, elevation and population density are already in `cells.parquet`.
Windows are circular. Near the edge of the download rectangle they use fewer cells, and distances there are upper bounds, since features outside the rectangle are unknown.
The population-weighted centre is at cell row 114, column 119 (not a named place).

## Part 2: from OpenStreetMap (9 features, pending)
`park_share`, `park_share_1km`, `dist_park_m` (parks, gardens, playgrounds, recreation grounds and nature reserves), `major_road_km_per_sqkm`, `dist_major_road_m`
(motorway to secondary roads), `health_facilities_2km` and `dist_health_m` (hospitals and clinics), `civic_facilities_2km` and `dist_civic_m`
(community centres, libraries, town halls and marketplaces).

Limits to say plainly: OSM is mapped by volunteers, so coverage is uneven and clinics in particular will be incomplete. Parks are only those that are mapped as parks, so
this does not measure whether a park is open, shaded or reachable on foot. The facility features are inputs for suggesting candidate sites; they are not proof a place is a working cooling centre.
The notebook records the OSM data snapshot date.

## A first look: how each feature relates to relative surface temperature
Correlations across boundary cells (a check, not a model; relative temperature as defined in `phase5_eda.md`):
- **Pre-monsoon (March to May):** strongest for `nb1km_tree_cover` (-0.38), `nb3km_pop_density` (-0.26), `nb3km_built_up` (-0.24); positive for `dist_trees_m` (+0.27),
  `dist_pop_centre_m` (+0.27), `elev_above_3km_mean` (+0.24).
- **Monsoon:** the signs flip for built-up and people: `nb1km_built_up` +0.30 and `nb1km_pop_density` +0.27, while tree cover (-0.43) and greenness around the cell (-0.49) stay cooling.
- `dist_water_m` has almost no relation in either season (-0.03 and +0.02), at this resolution.

## Decisions for Phase 7 (modelling)
1. **Longitude and latitude are not used as inputs.** They would let a model memorise places, which looks good when tested on neighbours and fails on new areas.
2. **Testing uses whole spatial blocks of 10 km or more** that the model has not seen, because nearby cells are correlated (Phase 5).
3. **One model per season, with the March to May relative temperature as the headline.** A second version of each model leaves out the cell's own NDVI, because NDVI and
   surface temperature both come from the same satellite images. With NDVI the model is an estimator; without it, it better shows what planners can change (land cover and surroundings).
4. `dist_pop_centre_m` is a stand-in for how central a place is and may absorb many effects at once. I will check whether the model leans on it and show results with and without it.
5. Everything the model learns is an association in these years. It does not predict what a new park would do.
