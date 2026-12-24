# Phase 6: features (20 December 2026)

Output: `data/processed/features.parquet`, one row per 300 m cell (52,650), made by `scripts/build_features.py`
(part 1) and `scripts/add_osm_features.py` (part 2). Both feature-building steps are documented as completed
using real data. Study area: the approximate boundary; 16,673 cells fall inside it. A report with missing
values and ranges is in `data/processed/features_report.json`.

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

## Part 2: from OpenStreetMap (10 features, processed)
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


## Part 2: OpenStreetMap features (real data, snapshot 20 Dec 2026)

Downloaded in Colab (`06_osm_layers.ipynb`) from Overpass; OSM data timestamp 2026-12-20, licence ODbL 1.0, (c) OpenStreetMap contributors. Raw files are in `data/raw/osm/` (not committed).

| Layer | Objects kept | Notes |
|---|---|---|
| Parks and green spaces | 1,671 polygons (27.0 km2 in the download box; 13.7 km2 inside the boundary) | Only 26% are named; the largest is Mahavir Harina Vanasthali National Park (about 14 km2) |
| Major roads (motorway to secondary, plus links) | 8,562 segments, about 3,350 km | |
| Hospitals and clinics | 1,532 | 176 pairs lie within 40 m of each other; merged so one place is counted once |
| Community centres, libraries, town halls, markets | 277 | 12 close pairs merged |

Ten features were added (35 in total): `park_share`, `park_share_1km`, `dist_park_m`, `dist_any_park_m`, `major_road_km_per_sqkm`, `dist_major_road_m`, `health_facilities_2km`, `dist_health_m`, `civic_facilities_2km`, `dist_civic_m`. No missing values inside the boundary. `dist_park_m` measures to a cell that is at least 10% park (about 1 ha); `dist_any_park_m` measures to any mapped park.

### What the numbers say, and how far to trust them
- **Park access depends heavily on the size of park you count.** The share of people with a mapped park within about 1 km is 76% if any park counts, 52% if it must fill 5% of a cell, 30% if 10%, and 15% if 25%. No single figure is "the" answer, so the app will show a slider rather than one number.
- Median distance to the nearest mapped park (of any size) is about 0.3 km in the densest areas (over 15,000 people per km2 within 1 km) and 4.2 km in the sparsest (under 2,000). Most small mapped parks sit inside neighbourhoods; this does not mean they are large or well used.
- 77% of people live within about 1 km of a mapped hospital or clinic, and 47% within 1 km of a mapped civic building. These counts follow population (r = 0.77 between facility count and population density), so they say little about heat on their own.
- **Correlations with relative LST are weak** (|r| mostly under 0.25). Mapped parks are small and rare (only 1.7% of cells are 10% or more park), so this data cannot show a park cooling effect at 300 m. The facility and road features mostly act as stand-ins for the dense urban core, and their sign flips between pre-monsoon and post-monsoon, as population density did.
- **Limits:** OSM is volunteer-mapped and its completeness varies; a mapped park may not be open, shaded or walkable; clinics are under-mapped; "access" here is straight-line distance, not walking time; facility features are not measures of health-care capacity.
