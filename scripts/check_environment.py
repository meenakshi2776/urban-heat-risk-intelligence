"""Report whether this machine can run the pipeline. Run: python scripts/check_environment.py"""
import importlib
import sys
import urllib.error
import urllib.request

PACKAGES = ["pandas", "numpy", "geopandas", "rasterio", "shapely", "pyproj", "xarray",
            "rioxarray", "rasterstats", "sklearn", "xgboost", "shap", "streamlit",
            "folium", "plotly", "reportlab"]
HOSTS = {
    "OpenStreetMap (Overpass)": "https://overpass-api.de/api/status",
    "Planetary Computer (Landsat)": "https://planetarycomputer.microsoft.com/api/stac/v1",
    "Earth Engine": "https://earthengine.googleapis.com",
    "Copernicus CDS (ERA5-Land)": "https://cds.climate.copernicus.eu",
    "WorldPop": "https://data.worldpop.org",
    "ESA WorldCover": "https://esa-worldcover.s3.eu-central-1.amazonaws.com",
}

print("Python", sys.version.split()[0])
for name in PACKAGES:
    try:
        module = importlib.import_module(name)
        print(f"  ok       {name} {getattr(module, '__version__', '')}")
    except Exception as error:
        print(f"  MISSING  {name}: {error}")

print("Data hosts")
for label, url in HOSTS.items():
    try:
        urllib.request.urlopen(url, timeout=10)
        status = "reachable"
    except urllib.error.HTTPError as error:
        # The server (or a proxy) answered with an error code.
        status = f"answered HTTP {error.code}"
    except Exception as error:
        status = f"NOT reachable ({type(error).__name__})"
    print(f"  {label}: {status}")
