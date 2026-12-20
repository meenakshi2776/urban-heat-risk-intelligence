# Data sources (Phase 2 review, 12 December 2026)

Nothing has been downloaded yet. "Checked" means confirmed from a web source during this review.
"To confirm" items must be verified from the file metadata at download time.

## Study area
Core Urban Region (GHMC + Cyberabad + Malkajgiri corporations), about 2,053 sq km, 300 wards.
**Gap:** no published combined outline or 300-ward boundary file was found. The older
150-ward layers (OpenCity, DataMeet) must not be presented as current wards.
Source to follow up: Telangana G.O.Ms.No.55 of 11 February 2026 and corporation maps.

## Selected sources
| Data | Product | Resolution | Period | Licence | Access | Status |
|---|---|---|---|---|---|---|
| Surface temperature, NDVI | Landsat 8/9 Collection 2 Level-2 | 30 m grid (thermal sensed at 100 m); 8 days combined | 2013 onward | USGS public domain | Planetary Computer, no account | Checked: scale 0.00341802, offset 149 K, fill 0 |
| Land cover | ESA WorldCover v200 | 10 m | 2021 only | CC BY 4.0 | AWS open bucket or Planetary Computer | Checked |
| Population | WorldPop R2025A (alpha) | about 100 m, annual | 2015-2030 | CC BY 4.0 | data.worldpop.org | Checked |
| Weather | ERA5-Land | about 9 km, hourly | 1950 onward | CC BY 4.0 | Copernicus CDS, free account and API key | Checked |
| Built-up | GHSL R2023A | 100 m | multi-year epochs | CC BY 4.0 | JRC download | To confirm |
| Elevation | Copernicus DEM GLO-30 | 30 m | single surface model | Copernicus DEM licence | Planetary Computer | To confirm |
| Roads, parks, water, facilities | OpenStreetMap | vector | snapshot date recorded | ODbL 1.0 | Overpass or Geofabrik | To confirm |

Missing data, geographic coverage over the study area and actual collection dates
will be measured in Phase 3 for every layer.

## Known limitations
- Landsat observes mid-morning, not the afternoon peak, and has no routine night coverage here.
- Cloud during the June-September monsoon will leave large gaps.
- LST is not air temperature or what a person feels.
- NDVI measures greenness, not tree cover or public access to green space.
- Population is modelled. India's last completed census was 2011, so recent values are projections.
- ERA5-Land is too coarse to compare neighbourhoods. Use it for season and year context only.
- WorldCover 2020 and 2021 use different algorithms, so their difference is not a clean change signal.
- Elevation is a surface model and includes buildings and canopy.

## MODIS (not selected for the core pipeline)
Terra stopped collecting new data on 1 December 2026, and Aqua is projected to end around
September 2027. Archives remain usable for night-time context. VIIRS is the successor.

## Design decisions
- Analysis unit: 300 m grid (about 23,000 cells). Wards can be added when a boundary file exists.
- Main heat season: March-May. Other seasons reported with the number of clear observations.
- Candidate years: 2014-2026, subject to cloud-free coverage.

## Sources
- https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-temperature
- https://developers.google.com/earth-engine/datasets/catalog/ESA_WorldCover_v200
- https://hub.worldpop.org/geodata/listing?id=135
- https://cds.climate.copernicus.eu/datasets/reanalysis-era5-land
- https://www.earthdata.nasa.gov/data/catalog/lpcloud-mod11a2-061
- https://x.com/GHMCOnline/status/2021458110792204760
