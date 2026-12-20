# Phase 4: preprocessing (checked 19 December 2026)

Output: `data/processed/cells.parquet`, 52,650 rows (225 x 234 cells of 300 m) and 66 columns, built by
`scripts/build_cells.py`. 16,673 cells (1,500 sq km) fall inside the **approximate** study boundary
(`in_boundary`; it is the OSM union described in `phase3_context.md`, not the official outline). Cells outside it are kept
so that model training can use them, but results must be reported only for `in_boundary` cells. A cell is inside when its centre is inside.

## Coordinate systems
All layers use EPSG:32644 (UTM 44N, metres). Cell edges lie on Landsat's pixel edges (offset of 15 m from multiples of 30 m),
so each 300 m cell is exactly 10 x 10 Landsat pixels. Columns `lon` and `lat` (EPSG:4326) are cell centres for web maps.

## How each layer reached 300 m
| Layer | Source resolution | Method | Why |
|---|---|---|---|
| Surface temperature, NDVI | 30 m | Mean of the valid pixels in each cell | Water and cloud pixels are left out, so they do not distort the mean |
| Land cover | 10 m | Share of each class among valid pixels (3 x 3 pixels per 30 m, 30 x 30 per cell) | Classes cannot be averaged; shares keep the information |
| Elevation | 30 m | Mean and standard deviation per cell | Standard deviation is a roughness measure |
| Population | about 100 m, lon/lat | Count to density, averaged onto a 100 m UTM grid, back to counts, summed 3 x 3 | Keeps the total number of people to within about 2% |

The thermal band is sensed at 100 m and resampled to 30 m by USGS, so the real detail is coarser than 30 m. At 300 m this matters little.

## Rules for blanking values
- A cell's LST and NDVI for a year are blank when fewer than half its pixels were clear land that year (water, cloud, shadow).
- Each year uses the median of all clear dates in March to May. `obs_YYYY` says how many dates went into it.

## Missing data (inside the boundary, 16,673 cells)
- LST and NDVI missing per year: 0.2% to 0.8% (highest in 2023 and 2025).
- Cells with LST in all 13 years: 98.8%.
- Median dates per cell: 4 to 9 per year, lowest in 2019 and 2020 (4 to 5). Minimum seen is 1.25 (a few cells in 2018 and 2019); treat years with few dates with care.
- Land cover, elevation, population: no missing cells. 5.0% of cells hold zero people (water, farmland, rock, parks), which is real, not missing.
- Water-dominated cells: 0.4%.

## Alignment check
I shifted each layer against another by up to 2 cells (600 m) and looked at where the relationship was strongest.
At zero shift: NDVI against built-up r = -0.47 and against tree plus crop cover r = 0.60; population against built-up r = 0.94;
LST against elevation r = 0.27. All four peak at zero shift, so the layers are aligned. (LST against built-up is slightly stronger at a shift of
two cells, -0.24 against -0.21, but it varies smoothly across space, so that is not evidence of misalignment.)

## Findings that affect the analysis
1. **Built-up land is cooler, not hotter, in this data.** LST against WorldCover built-up gives r = -0.21 over the whole rectangle.
   Inside the boundary, LST against NDVI is -0.40 to -0.56 depending on the year. Landsat sees the ground at about 10:30 on dry-season mornings,
   when dry bare soil, rock and farmland heat quickly and dense, shaded urban areas lag. This is the pattern seen in the relative-heat map,
   and it does not mean built-up areas are cooler at 3 pm or at night. The cooling-priority work must account for this.
2. **Land cover is one year (2021).** It cannot describe change from 2014 to 2026. It will be used as a fixed background layer, not as a yearly variable.
3. **Population is modelled.** The 2020 and 2026 layers differ by only 3.6%, so population is also close to fixed.
4. Landsat 9 starts to contribute from 2022, and the dates per year differ; year-to-year differences in LST are not a climate trend.

## Columns
`cell_id, row, col, x_utm, y_utm, lon, lat, in_boundary`; `lst_YYYY` (degrees C), `ndvi_YYYY`, `obs_YYYY` for 2014 to 2026;
`landsat_land_share`; `lc_*` (share of each WorldCover class, plus `lc_valid_share`); `elev_mean`, `elev_std` (m);
`pop_2020`, `pop_2026` (people per cell), `pop_density_2020`, `pop_density_2026` (people per sq km).
