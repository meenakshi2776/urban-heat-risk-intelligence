"""Read Landsat 8/9 Collection 2 Level-2 assets onto one 30 m grid and convert units."""
import math
import warnings

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.vrt import WarpedVRT
from rasterio.warp import transform_bounds

CRS = "EPSG:32644"
RES = 30
# QA_PIXEL bits: fill, dilated cloud, cirrus, cloud, cloud shadow, snow
BAD_BITS = sum(1 << bit for bit in (0, 1, 2, 3, 4, 5))


def make_grid(bbox):
    """30 m grid covering bbox, with edges on Landsat's UTM pixel edges (15 m offset)."""
    left, bottom, right, top = transform_bounds("EPSG:4326", CRS, *bbox)
    left = math.floor((left - 15) / RES) * RES + 15
    bottom = math.floor((bottom - 15) / RES) * RES + 15
    width = math.ceil((right - left) / RES)
    height = math.ceil((top - bottom) / RES)
    return {"crs": CRS, "transform": from_origin(left, bottom + height * RES, RES, RES),
            "width": width, "height": height}


def read_to_grid(href, grid, nodata):
    """Read only the part of a file that falls on the grid (nearest neighbour)."""
    with rasterio.open(href) as src:
        with WarpedVRT(src, src_nodata=nodata, nodata=nodata,
                       resampling=Resampling.nearest, **grid) as vrt:
            return vrt.read(1)


def mosaic(hrefs, grid, nodata):
    """Combine same-day scenes: later files only fill gaps left by earlier ones."""
    result = read_to_grid(hrefs[0], grid, nodata)
    for href in hrefs[1:]:
        gap = result == nodata
        result[gap] = read_to_grid(href, grid, nodata)[gap]
    return result


def to_celsius(dn):
    return np.where(dn == 0, np.nan, dn * 0.00341802 + 149.0 - 273.15)


def to_reflectance(dn):
    return np.where(dn == 0, np.nan, dn * 0.0000275 - 0.2)


def is_clear(qa):
    return (qa & BAD_BITS) == 0


def is_water(qa):
    return (qa & (1 << 7)) != 0


def ndvi(red, nir):
    """NDVI, left empty where reflectance is negative (not physically meaningful)."""
    total = nir + red
    valid = (red >= 0) & (nir >= 0) & (total > 0)
    return np.where(valid, (nir - red) / np.where(valid, total, 1), np.nan)


def process_scene(assets, grid):
    """assets: {"lwir11": [hrefs], "red": [...], "nir08": [...], "qa_pixel": [...]}"""
    qa = mosaic(assets["qa_pixel"], grid, 1)
    clear = is_clear(qa)
    lst = to_celsius(mosaic(assets["lwir11"], grid, 0))
    index = ndvi(to_reflectance(mosaic(assets["red"], grid, 0)),
                 to_reflectance(mosaic(assets["nir08"], grid, 0)))
    lst[~clear] = np.nan
    index[~clear] = np.nan
    return lst, index, is_water(qa) & clear


def save_layer(path, values, grid, scale):
    """Store as compressed 16-bit integers (value = integer / scale)."""
    packed = np.where(np.isfinite(values), np.round(values * scale), -32768).astype("int16")
    with rasterio.open(path, "w", driver="GTiff", count=1, dtype="int16", nodata=-32768,
                       compress="deflate", predictor=2, **grid) as dst:
        dst.write(packed, 1)
        dst.scales = (1 / scale,)


def composite(scenes):
    """Per-pixel median over dates for land pixels. scenes: [(lst, ndvi, water), ...]"""
    lst = np.stack([s[0] for s in scenes]).astype("float32")
    index = np.stack([s[1] for s in scenes]).astype("float32")
    count = np.isfinite(lst).sum(axis=0)
    # Water = flagged as water in more than half of the clear observations
    water = np.stack([s[2] for s in scenes]).sum(axis=0) > count / 2
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # pixels never clear stay empty
        lst, index = np.nanmedian(lst, axis=0), np.nanmedian(index, axis=0)
    lst[water] = np.nan
    index[water] = np.nan
    return lst, index, water, count


def to_cells(values, size=10):
    """Mean of each size x size block (10 pixels = 300 m), and the share of pixels used."""
    height, width = values.shape
    padded = np.full((math.ceil(height / size) * size, math.ceil(width / size) * size),
                     np.nan, "float32")
    padded[:height, :width] = values
    blocks = padded.reshape(padded.shape[0] // size, size, padded.shape[1] // size, size)
    used = np.isfinite(blocks).sum(axis=(1, 3))
    total = np.nansum(blocks, axis=(1, 3))
    mean = np.where(used > 0, total / np.maximum(used, 1), np.nan)
    return mean.astype("float32"), (used / size**2).astype("float32")
