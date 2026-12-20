# Context layers (real data, checked 19 December 2026)
Tiles: ESA WorldCover 2021 v200 (N15E078), Copernicus DEM GLO-30 (N17E078). Same 225 x 234 grid of 300 m cells as the Landsat layers.

Mean land cover across the download rectangle (cells at least half valid): cropland 38.6%, grassland 25.9%,
built-up 15.6%, tree cover 10.4%, shrubland 6.5%, water 1.6%, bare/sparse 1.5%.
This is the whole rectangle, mostly rural, not the city. WorldCover is 2021 only.
Elevation (cell means): 1st percentile 416 m, median 557 m, 99th percentile 634 m. It is a surface model (includes buildings and trees).

## OpenStreetMap boundaries found (area from the geometry)
| name | admin level | km2 |
|---|---|---|
| Medchal-Malkajgiri | 5 | 1088.4 (district) |
| Hyderabad | 8 | 609.6 (matches the five GHMC zones: 605.3) |
| Hyderabad | 5 | 182.7 (district) |
| GHMC zones: West 169.5, East 126.3, North 110.4, Central 101.8, South 97.3 | 9 | |
| Malkajgiri mandal | 6 | 32.2 |

**Gap confirmed:** no Cyberabad, no Malkajgiri corporation, no combined 2,053 sq km outline. The level 8 outline is
about 610 sq km, close to the pre-split GHMC core, and does not match the 689 sq km reported for the new GHMC.
