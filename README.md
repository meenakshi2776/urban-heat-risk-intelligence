# Urban Heat Risk & Cooling Access Intelligence

A geospatial study of land surface temperature, vegetation and potential heat
vulnerability in Hyderabad, India.

**Status: Phase 3 (downloading data). Phase 6 in progress: 25 features built (docs/phase6_features.md), OpenStreetMap features pending. Earlier: exploratory analysis in docs/phase5_eda.md and docs/phase5b_seasons.md. Study boundary is an approximation. No model or app yet.**

## Terms used here
- **Land surface temperature (LST):** how hot the ground, roofs and canopy are, as seen by satellite.
- **Air temperature:** measured about 2 m above the ground. It differs from LST.
- **Heat exposure:** how much heat people in a place encounter.
- **Heat vulnerability:** exposure combined with how susceptible people are and how able they are to cope.

## Setup (Python 3.12)
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-pipeline.txt
python scripts/check_environment.py
pytest
```

See [docs/architecture.md](docs/architecture.md).

See [docs/data_sources.md](docs/data_sources.md) for datasets, licences and limitations.
