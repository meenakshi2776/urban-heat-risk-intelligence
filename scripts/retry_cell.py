# Retry failed reads with a freshly signed link. Safe to run more than once.
import os, time
import planetary_computer, rasterio
from planetary_computer import sas

# Stop GDAL remembering a failed response for these files
os.environ["CPL_VSIL_CURL_NON_CACHED"] = "/vsicurl/https://landsateuwest.blob.core.windows.net"
if "_read_once" not in globals():
    _read_once = read_to_grid


def read_to_grid(href, grid, nodata):
    for attempt in range(1, 6):
        try:
            return _read_once(href, grid, nodata)
        except Exception as error:
            if attempt == 5:
                raise
            print(f"Read failed ({type(error).__name__}), retry {attempt} of 4")
            time.sleep(10 * attempt)
            sas.TOKEN_CACHE.clear()
            href = planetary_computer.sign(href.split("?")[0])
