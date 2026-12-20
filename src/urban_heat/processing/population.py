"""Turn WorldPop counts (about 100 m, lon/lat) into people per 300 m cell on the project grid."""
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.transform import Affine
from rasterio.warp import reproject


def pixel_area_km2(transform, height):
    """Area of each row of lon/lat pixels, in square kilometres (spherical approximation)."""
    lat = transform.f + transform.e * (np.arange(height) + 0.5)
    width_km = abs(transform.a) * 111.32 * np.cos(np.radians(lat))
    height_km = abs(transform.e) * 110.57
    return width_km * height_km


def counts_to_cells(counts, transform, grid, size=3):  # size: 100 m pixels per 300 m cell
    """People per 300 m cell. Counts become density, are averaged onto a 100 m UTM grid,
    turned back into counts (0.01 sq km per pixel) and summed 3 x 3. Total is kept to within
    about 1-2 percent; edges of the window are not exact."""
    density = counts / pixel_area_km2(transform, counts.shape[0])[:, None]
    fine = {"crs": grid["crs"], "height": -(-grid["height"] // 10) * size, "width": -(-grid["width"] // 10) * size}
    left, top = grid["transform"].c, grid["transform"].f
    fine["transform"] = Affine(100, 0, left, 0, -100, top)
    out = np.zeros((fine["height"], fine["width"]), "float32")
    reproject(density.astype("float32"), out, src_transform=transform, src_crs="EPSG:4326",
              dst_transform=fine["transform"], dst_crs=fine["crs"], resampling=Resampling.average,
              src_nodata=np.nan, dst_nodata=np.nan)
    people = np.nan_to_num(out) * 0.01
    h, w = people.shape
    return people.reshape(h // size, size, w // size, size).sum(axis=(1, 3)).astype("float32")


def read_window(href, bbox, pad=0.02):
    """Read counts for a lon/lat box. Missing values become 0 (constrained product: no people)."""
    with rasterio.open(href) as src:
        window = src.window(bbox[0] - pad, bbox[1] - pad, bbox[2] + pad, bbox[3] + pad).round_offsets().round_lengths()
        data = src.read(1, window=window).astype("float64")
        transform = src.window_transform(window)
        nodata = src.nodata
    if nodata is not None:
        data[data == nodata] = 0
    data[~np.isfinite(data) | (data < 0)] = 0
    return data, transform


def download(urls, path, tries=3):
    """Download a whole file to disk, trying each address in turn. For servers that
    do not allow reading part of a file. Prints progress and the reason for any failure."""
    import time

    import requests

    for attempt in range(tries):
        for url in urls:
            try:
                with requests.get(url, stream=True, timeout=120,
                                  headers={"User-Agent": "urban-heat-risk-study/0.1"}) as reply:
                    reply.raise_for_status()
                    total = int(reply.headers.get("content-length", 0))
                    done = 0
                    with open(path, "wb") as handle:
                        for chunk in reply.iter_content(1 << 20):
                            handle.write(chunk)
                            done += len(chunk)
                    if total and done != total:
                        raise OSError(f"incomplete download: {done} of {total} bytes")
                    print(f"downloaded {done / 1e6:.0f} MB from {url.split('/')[2]}")
                    return path
            except Exception as error:
                print(url.split("/")[2], "->", type(error).__name__, str(error)[:150])
        time.sleep(15 * (attempt + 1))
    raise RuntimeError("Could not download the file. Copy the lines printed above into the chat.")
