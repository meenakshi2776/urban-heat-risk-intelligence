# Urban Heat Risk & Cooling Access Intelligence

A geospatial study of land surface temperature, vegetation and potential heat
vulnerability in Hyderabad, India.

Status: Phases 1-9 done (data, features, validated models, vulnerability index, Streamlit app). Next: GitHub and public deployment.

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


## Run the app
```
pip install -r requirements.txt
streamlit run app/streamlit_app.py
```
The app reads the small packed files in `app_data/` (rebuild with `python scripts/build_app_data.py`). See `docs/phase9_app.md`.
