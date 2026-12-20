# Phase 5: exploratory analysis (19 December 2026)

Every number here comes from `scripts/eda_numbers.py` (saved as `data/processed/eda_numbers.json`) and every figure from
`scripts/make_figures.py`. The study area is the **approximate boundary** (1,501 sq km, 73% of the 2,053 sq km target), and 16,536 cells are analysed.
Nothing here shows cause and effect.

## Words used
- **Surface temperature (LST):** how hot the ground, roofs and canopy are, seen from space at about 10:30 in the morning on clear days in March to May.
  It is not air temperature and not what a person feels.
- **Relative surface temperature:** a cell's temperature minus the median of all cells in the same year, averaged over the years. It removes the effect of
  which dates happened to be observed. 0 means "typical for this area".
- **NDVI:** satellite greenness, from about 0 (bare) to 0.8 (dense leaves). It does not tell trees from crops from grass, or whether people can enter the place.

## What the data show

### 1. Temperature varies a lot across the area, and the pattern is stable
![Maps of relative surface temperature and NDVI](figures/fig1_maps.png)

- Across cells, the middle 80% of relative temperature runs from -2.4 to +2.5 degrees C; the extremes (1st to 99th percentile) from -7.1 to +4.1.
- The same places are warm or cool year after year. The correlation between two years' relative temperature maps is 0.47 to 0.91 (median 0.68).
- The central city is cooler on these mornings, while the north, east and some outskirts are warmer (see section 4 for why).
- 322 cells (29 sq km, 1.9% of the area) were in the hottest tenth in at least 10 of the 13 years. They hold 29,000 people (0.3%) and are mostly grassland (51%)
  and cropland (36%). Only 9% is built-up.

### 2. Years differ more than neighbourhoods do, and the reason is not known
![Median surface temperature by year](figures/fig2_years.png)

- The yearly median runs from 39.7 degrees C (2025) to 46.2 degrees C (2016), a spread of 6.5. Within a single year the middle half of cells spans only 2.4 to 4.2.
- The average observation date explains little of this (r = 0.23 across 13 years). Weather, soil moisture and cloud are likely reasons, but I have not tested them (no
  weather data downloaded yet). The number of dates per year (5 to 11) and the arrival of Landsat 9 in 2022 also differ.
- **Do not read this as warming or cooling.** Thirteen springs sampled on 5 to 11 mornings each cannot show a climate trend.

### 3. Greener means cooler, but only after land use is taken into account
![Temperature against NDVI](figures/fig3_vegetation_temperature.png)

- Across all cells the correlation is -0.46 (95% interval -0.58 to -0.34, from resampling 5 km blocks; -0.62 to -0.31 with 10 km blocks; -0.65 to -0.31 with 20 km blocks).
  Per year it is -0.39 to -0.56. The Spearman rank correlation is weaker (-0.27) because the line bends.
- The bend comes from mixing two kinds of land. Dense built-up cells have low NDVI (median 0.25) but cool mornings. Open land has higher NDVI but is hotter.
- Within each kind the link is clear:
  - **Open land** (under 10% built, 7,231 cells): r = -0.84. Cells at NDVI 0.25 or less are 2.7 degrees above the area median; cells above 0.5 are 5.9 below.
  - **Built-up cells** (over 75% built, 3,918 cells): r = -0.28. The cooler median moves from -0.2 (NDVI under 0.2) to -1.9 (above 0.3), about 1.6 degrees across a narrow NDVI range.
  - After removing the effect of elevation and land-cover mix, the correlation is -0.68.
- It is not driven by one place. The greenest cells (NDVI over 0.5) are 488 cells, and 36% of them sit in one cluster in the east. Without that cluster the overall correlation is
  -0.38, and in open land -0.80.
- Greener cells may also be wetter, irrigated, or close to water, and this data cannot separate those from the effect of plants themselves.

### 4. Why built-up land looks cool (in March to May)
| Dominant land cover | Cells | Median relative temperature | Median NDVI | Median people per sq km |
|---|---|---|---|---|
| Built-up | 6,437 | -0.5 | 0.25 | 13,414 |
| Tree cover | 1,880 | -1.5 | 0.41 | 2,384 |
| Cropland | 4,015 | +0.7 | 0.37 | 525 |
| Grassland | 3,320 | +1.5 | 0.30 | 663 |
| Other | 884 | 0.0 | 0.33 | 268 |

Land cover is from 2021 (the only year available), so it is a fixed background. In the March to May mornings sampled here, dry grass and fields heat up fastest,
and the dense city heats up more slowly. This pattern could reverse in the afternoon or at night, which this data cannot show.

### 5. People live in the places with the least green, not the hottest ground
![Where people live compared with greenness](figures/fig4_people_and_hotspots.png)

- 8.68 million people live in the analysed cells (2026 estimate). The average NDVI is 0.265 weighted by people against 0.319 by land area.
- 72.7% of people live in cells with 10,000 or more people per sq km. Those cells have a median NDVI of 0.24, and 57.5% of them are below 0.25.
- 44.8% of people live in the least green fifth of cells. Only 6.4% live in the hottest fifth of cells by morning surface temperature, and 2.2% live in both.
- People-weighted relative temperature is -0.6 against -0.05 for land area, so on this measure people are not concentrated in the hottest places.
- **What this means for the project:** morning surface temperature alone would point at empty fields. The vulnerability index needs to combine people, green cover and
  heat, and the write-up will explain why.

### 6. Nearby cells are not independent
![Spatial correlation by distance](figures/fig5_spatial_reach.png)

Neighbouring cells are very alike (Moran's I = 0.74 for temperature, 0.75 for NDVI). The correlation between two cells is 0.83 at 0.3 km, 0.35 at 5 km and 0.24 at 10.5 km.
For Phase 7, models will be tested on whole blocks of land of about 10 km or more that they have never seen. An ordinary random split would let a model see a cell's neighbours
in training and score much better than it deserves.

## What this phase could not do
- **Seasonal patterns.** This document covers March to May only. The other seasons are in `phase5b_seasons.md`, and they show that several findings here
  (built-up land being cooler, people not living in the hottest places) are specific to the dry spring.
- **Air temperature and weather.** ERA5-Land needs a free Copernicus account; not yet done.
- **Ward-level comparison.** There is no ward file, so the unit is the 300 m cell.
- **Boundary.** The boundary is an approximation (see `phase3_context.md`).

## Things to check later
- A short, hot, linear feature in the dense city centre appears on the maps. It may be an airport runway, but I have not verified that.
- The cool blue area at the south-eastern edge is next to a large water body that I have not identified from the data.
