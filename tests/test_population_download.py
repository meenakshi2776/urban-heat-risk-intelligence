"""A small local web server that, like WorldPop's, refuses partial reads."""
import functools
import http.server
import threading

import numpy as np
import pytest
import rasterio
from rasterio.transform import Affine

from urban_heat.processing import population


class NoRange(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.headers.replace_header("Range", "") if "Range" in self.headers else None
        super().do_GET()


def serve(directory):
    handler = functools.partial(NoRange, directory=str(directory))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def test_download_then_window_read(tmp_path):
    step = 3 / 3600
    data = np.zeros((600, 600), "float32")
    data[50:60, 300:310] = 2.0
    data[0, 0] = -99999                       # missing value marker
    with rasterio.open(tmp_path / "pop.tif", "w", driver="GTiff", height=600, width=600, count=1,
                       dtype="float32", crs="EPSG:4326", nodata=-99999,
                       transform=Affine(step, 0, 78.0, 0, -step, 17.9)) as dst:
        dst.write(data, 1)
    server = serve(tmp_path)
    try:
        url = f"http://127.0.0.1:{server.server_port}/pop.tif"
        out = population.download(["http://127.0.0.1:1/missing.tif", url], tmp_path / "copy.tif", tries=1)
    finally:
        server.shutdown()
    counts, _ = population.read_window(str(out), [78.0, 17.8, 78.3, 17.9], pad=0)
    assert counts.sum() == 200 and counts.min() == 0


def test_download_fails_clearly(tmp_path):
    with pytest.raises(RuntimeError, match="Could not download"):
        population.download(["http://127.0.0.1:1/none.tif"], tmp_path / "x.tif", tries=1)
