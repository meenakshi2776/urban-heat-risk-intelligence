import json, time, zipfile, requests, geopandas as gpd
BBOX = [78.15, 17.15, 78.80, 17.75]
south, west, north, east = BBOX[1], BBOX[0], BBOX[3], BBOX[2]
SERVERS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
           "https://overpass.private.coffee/api/interpreter"]
box_ = f"({south},{west},{north},{east})"
QUERIES = {   # name: (what to ask for, shape)
    "parks": (f'nwr["leisure"~"^(park|garden|recreation_ground|nature_reserve|playground)$"]{box_};'
              f'nwr["landuse"~"^(recreation_ground|village_green)$"]{box_};', "polygon"),
    "roads": (f'way["highway"~"^(motorway|trunk|primary|secondary)(_link)?$"]{box_};', "line"),
    "health": (f'nwr["amenity"~"^(hospital|clinic)$"]{box_};', "point"),
    "civic": (f'nwr["amenity"~"^(community_centre|library|townhall|marketplace)$"]{box_};', "point"),
}


def overpass(body, tries=3):
    """Ask Overpass, trying each server in turn; say why any attempt failed. Returns the whole reply."""
    for attempt in range(tries):
        for url in SERVERS:
            try:
                reply = requests.post(url, data={"data": f"[out:json][timeout:300];({body});out geom;"}, timeout=330,
                                      headers={"User-Agent": "urban-heat-risk-study/0.1"})
                payload = reply.json()
                if "elements" in payload:
                    return payload
                print(url.split("/")[2], "->", payload.get("remark", str(payload)[:200]))
            except Exception as error:
                print(url.split("/")[2], "->", type(error).__name__, "| HTTP", getattr(reply, "status_code", "?"),
                      "|", getattr(reply, "text", "")[:150].replace("\n", " "))
        time.sleep(20 * (attempt + 1))
    return None


info, layers = {}, {}
for name, (body, kind) in QUERIES.items():
    payload = overpass(body)
    assert payload is not None, f"Overpass did not answer for {name}. Copy the lines printed above into the chat."
    layers[name] = elements_to_gdf(payload["elements"], kind)
    info[name] = {"elements": len(payload["elements"]), "kept": len(layers[name]),
                  "osm_data_timestamp": payload.get("osm3s", {}).get("timestamp_osm_base")}
    print(name, info[name])

facilities = gpd.GeoDataFrame(
    __import__("pandas").concat([layers["health"].assign(category="health"), layers["civic"].assign(category="civic")], ignore_index=True),
    geometry="geometry", crs="EPSG:4326")
layers["parks"].to_file("osm_parks.geojson", driver="GeoJSON")
layers["roads"].to_file("osm_roads.geojson", driver="GeoJSON")
facilities.to_file("osm_facilities.geojson", driver="GeoJSON")
json.dump({"queries": {k: v[0] for k, v in QUERIES.items()}, "result": info, "licence": "ODbL 1.0, (c) OpenStreetMap contributors"},
          open("osm_info.json", "w"), indent=2)
with zipfile.ZipFile("osm_features.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for name in ["osm_parks.geojson", "osm_roads.geojson", "osm_facilities.geojson", "osm_info.json"]:
        z.write(name)
import os
print(f"Zip size: {os.path.getsize('osm_features.zip') / 1e6:.1f} MB")
from google.colab import files
files.download("osm_features.zip")
