# Phase 5b: the four seasons (20 December 2026)

Numbers come from `scripts/seasons_analysis.py` (saved as `data/processed/seasons_numbers.json` and `season_year_summary.csv`); figures from
`scripts/make_season_figures.py`. As before, the study area is the **approximate boundary**, and the comparison is about **mid-morning ground
temperature** (Landsat passes at about 10:30), not air temperature or how hot people feel.

## What was compared
Winter (December to February), pre-monsoon (March to May), monsoon (June to September) and post-monsoon (October to November), for 2019 to 2026.
Each season and year is the median of all clear days, built the same way as the March to May composites.

## Data quality, and what was left out
A season-year is kept only if at least 90% of boundary cells have a value and the typical cell was clearly seen on at least 2 dates.
- **Monsoon 2019, 2020 and 2021 are excluded.** Only 65 to 80% of cells had any value, and the typical cell was seen on about one date. The monsoon median for 2020
  was 26.7 degrees C, probably a cloudy or rainy day. The monsoon therefore uses **2022 to 2026 (5 years)**.
- One scene could not be read and was skipped: Landsat 9, 4 August 2022. It is one of 9 monsoon dates that year.
- All other season-years pass. Winter has 5 to 11 dates per year, post-monsoon 2 to 7, and monsoon 4 to 10, with only 3 to 4 clear dates for a typical cell.
- The monsoon is still the noisiest season. Its yearly median ranges from 33.7 to 41.2 degrees C, so single weather days matter.

## Findings
![Relative surface temperature in the four seasons](figures/fig6_season_maps.png)
![Heat level and built-up versus open land, by season](figures/fig7_season_contrast.png)

### 1. Spring is hottest, and the March to May pattern does not hold in the other seasons
Median surface temperature across years: winter 33.9, pre-monsoon 42.5, monsoon 38.6 (range 33.7 to 41.2), post-monsoon 34.5 degrees C.

Comparing dense built-up cells (over 75% built, 3,918 cells) with open land (under 10% built, 7,362 cells) on the same dates:

| Season | Built-up minus open land, median of years | Range across years | Built-up warmer in |
|---|---|---|---|
| Winter | 0.0 | -0.5 to +3.0 | mixed |
| Pre-monsoon (Mar to May) | -0.8 | -3.8 to -0.1 | no year |
| Monsoon | +2.0 | +1.2 to +3.8 | every year (5) |
| Post-monsoon | +2.2 | +0.8 to +3.8 | every year (8) |

So the finding from the March to May analysis, that built-up land is cooler on the ground in the morning, is specific to the dry spring. In the monsoon
and post-monsoon the built-up core is about 2 degrees warmer than open land, in every usable year.

### 2. Why it may happen (not proven)
Open land turns green after the rains while built-up areas barely change. Median NDVI of open land is 0.37 in winter and 0.37 in spring, then 0.51 in the monsoon and 0.59
after it. In built-up cells it goes 0.22, 0.23, 0.29, 0.30. Green and wet ground cools by evaporation, so the contrast moves with the rain. This fits the numbers, but I have not
tested it with rainfall or soil moisture data.

### 3. Who is exposed depends on the season
- The share of people living in the hottest fifth of cells (compared on the same 16,506 cells, about 8.7 million people, 2026) is **6.7% in the pre-monsoon, 14.2% in winter,
  29.6% in the monsoon and 31.3% in the post-monsoon**. Equal exposure would be 20%.
- People-weighted average relative temperature: -0.5 (pre-monsoon), +0.1 (winter), +0.6 (monsoon), +0.7 (post-monsoon) degrees C.
- Judging the city on March to May alone understates how much urban areas run warmer than their surroundings in the rest of the year. But absolute ground temperatures are
  much lower then (about 34 to 39 degrees C against 42.5), so this does not mean those seasons carry the greatest heat danger.

### 4. What stays the same
- Greener cells are cooler in every season. The correlation between NDVI and temperature is -0.48 to -0.57 across all cells.
  Within open land it is -0.46 (monsoon) to -0.76 (pre-monsoon); within built-up cells it is weaker, -0.17 to -0.34.
- Cells with over half tree cover are cooler than open land in all four seasons (median 1.3 to 2.5 degrees C cooler).
- The geography overlaps but is not the same. Correlation between the relative-temperature maps of two seasons: winter and pre-monsoon 0.80, winter and post-monsoon 0.75,
  monsoon and post-monsoon 0.64, winter and monsoon 0.60, pre-monsoon and post-monsoon 0.52, pre-monsoon and monsoon 0.49.

| Dominant land cover | Winter | Pre-monsoon | Monsoon | Post-monsoon |
|---|---|---|---|---|
| Built-up | +0.2 | -0.4 | +0.9 | +0.9 |
| Tree cover | -1.7 | -1.5 | -2.6 | -2.1 |
| Cropland | +0.1 | +0.5 | -0.4 | -0.7 |
| Grassland | +0.6 | +1.4 | -0.1 | +0.1 |
(Median relative surface temperature, degrees C, 16,506 cells.)

## What this means for the rest of the project
1. **Season matters, so the models and the vulnerability index must be season-aware.** I will build the model with season as an input and report results by season,
   and the vulnerability index will say which season it uses.
2. **Plan: use the hot dry season (March to May) as the headline season**, because ground temperatures are highest then, and show the other seasons next to it.
   Air-temperature records (ERA5-Land) should confirm whether April and May are also the hottest for air; that check is still to do.
3. **Green cover remains the most consistent signal** across seasons, which supports tree and green-space planning as a priority idea. It remains an association.

## Limits
- Mid-morning only: nothing here describes afternoon, evening or night, when built-up areas typically stay warmer.
- Monsoon rests on five years and few clear dates per cell. Treat its maps as indicative.
- Eight years (2019 to 2026) is too short for a trend, and years with different weather are not directly comparable.
- Land cover and population are fixed layers (2021 and 2026).
