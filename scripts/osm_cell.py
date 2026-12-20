import json, time, zipfile, requests, geopandas as gpd, planetary_computer, pystac_client
BBOX = [78.15, 17.15, 78.80, 17.75]
grid = make_grid(BBOX)
south, west, north, east = BBOX[1], BBOX[0], BBOX[3], BBOX[2]
SERVERS = ["https://overpass-api.de/api/interpreter",
           "https://overpass.kumi.systems/api/interpreter",
           "https://overpass.private.coffee/api/interpreter"]


def overpass(query, tries=3):
    """Ask Overpass, trying each server in turn, and say why any attempt failed."""
    for attempt in range(tries):
        for url in SERVERS:
            try:
                reply = requests.post(url, data={"data": query}, timeout=240,
                                      headers={"User-Agent": "urban-heat-risk-study/0.1"})
                payload = reply.json()
                if "elements" in payload:
                    return payload["elements"]
                print(url.split("/")[2], "->", payload.get("remark", str(payload)[:200]))
            except Exception as error:
                print(url.split("/")[2], "->", type(error).__name__, "| HTTP", getattr(reply, "status_code", "?"),
                      "|", getattr(reply, "text", "")[:150].replace("\n", " "))
        time.sleep(20 * (attempt + 1))
    return None


# Step 1: a light query listing the matching boundaries (names and tags only)
listing = overpass(f'[out:json][timeout:90];relation["boundary"="administrative"]'
                   f'["name"~"Hyderabad|Cyberabad|Malkajgiri|Medchal",i]({south},{west},{north},{east});out tags;')
assert listing is not None, "Overpass did not answer. Copy the lines printed above into the chat."
print(len(listing), "boundaries found")

# Step 2: fetch each outline on its own, so one heavy boundary cannot stop the rest
rows = []
for item in listing:
    elements = overpass(f'[out:json][timeout:120];relation({item["id"]});out geom;')
    if not elements:
        print("could not fetch", item["id"], item["tags"].get("name"))
        continue
    polygon = relation_polygon(elements[0])
    if polygon is not None:
        rows.append({"osm_id": item["id"], "name": item["tags"].get("name"),
                     "admin_level": item["tags"].get("admin_level"), "geometry": polygon})
assert rows, "No outlines could be built. Copy the lines printed above into the chat."
outlines = gpd.GeoDataFrame(rows, crs="EPSG:4326")
outlines["area_km2"] = (outlines.to_crs("EPSG:32644").area / 1e6).round(1)
print(outlines.drop(columns="geometry").to_string())
outlines.to_file("osm_candidates.geojson", driver="GeoJSON")
