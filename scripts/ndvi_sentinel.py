"""Vegetacion (NDVI) en el barrio vs. el resto de la ciudad cercana, Sentinel-2 L2A (verano 2025).
Tambien estima la fraccion de tierra (no agua) de cada anillo, usada para corregir anillos costeros.
Salida: data/ndvi_2025.csv
"""
import csv, math, os, json
import numpy as np, requests, rasterio
from rasterio.warp import transform_bounds, transform as warp_transform
from rasterio.windows import from_bounds

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("CURL_CA_BUNDLE", "/root/.ccr/ca-bundle.crt")
os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
ANILLOS = {"nucleo": (0, 300), "barrio": (300, 1000), "control": (1500, 3000)}
RMAX = 3100

def best_scene(lat, lon):
    body = {"collections": ["sentinel-2-c1-l2a"], "intersects": {"type": "Point", "coordinates": [lon, lat]},
            "datetime": "2025-01-01T00:00:00Z/2025-03-31T23:59:59Z", "query": {"eo:cloud_cover": {"lt": 10}}, "limit": 50}
    fs = requests.post("https://earth-search.aws.element84.com/v1/search", json=body, timeout=60).json()["features"]
    fs.sort(key=lambda f: f["properties"]["eo:cloud_cover"])
    return fs[0]

def read(href, lat, lon):
    with rasterio.open(href) as ds:
        dlat = RMAX / 111320; dlon = RMAX / (111320 * math.cos(math.radians(lat)))
        b = transform_bounds("EPSG:4326", ds.crs, lon - dlon, lat - dlat, lon + dlon, lat + dlat)
        win = from_bounds(*b, ds.transform).round_offsets().round_lengths()
        a = ds.read(1, window=win, boundless=True, fill_value=0).astype("float64")
        t = ds.window_transform(win)
        cx, cy = warp_transform("EPSG:4326", ds.crs, [lon], [lat])
    return a, t, cx[0], cy[0]

def main():
    malls = list(csv.DictReader(open(os.path.join(ROOT, "data", "malls.csv"), encoding="utf-8")))
    w = csv.writer(open(os.path.join(ROOT, "data", "ndvi_2025.csv"), "w", newline=""))
    w.writerow(["mall", "escena", "nubosidad", "anillo", "ndvi_medio_tierra", "pct_vegetacion_ndvi_gt_0_3", "fraccion_tierra"])
    for m in malls:
        lat, lon = float(m["lat"]), float(m["lon"])
        f = best_scene(lat, lon)
        red, t, cx, cy = read(f["assets"]["red"]["href"], lat, lon)
        nir, _, _, _ = read(f["assets"]["nir"]["href"], lat, lon)
        scl, ts, _, _ = read(f["assets"]["scl"]["href"], lat, lon)
        scl = np.kron(scl, np.ones((2, 2)))  # SCL 20 m -> 10 m
        scl = np.pad(scl, ((0, max(0, red.shape[0] - scl.shape[0])), (0, max(0, red.shape[1] - scl.shape[1]))), mode="edge")[: red.shape[0], : red.shape[1]]
        ndvi = (nir - red) / np.maximum(nir + red, 1)
        rows, cols = np.indices(red.shape)
        d = np.hypot(t.c + (cols + 0.5) * t.a - cx, t.f + (rows + 0.5) * t.e - cy)
        agua = (scl == 6)
        nube = np.isin(scl, [3, 8, 9, 10]) | (red == 0)
        for k, (r0, r1) in ANILLOS.items():
            ring = (d >= r0) & (d < r1)
            ok = ring & ~agua & ~nube
            land_frac = 1 - (ring & agua).sum() / max(ring.sum(), 1)
            w.writerow([m["id"], f["id"], round(f["properties"]["eo:cloud_cover"], 2), k,
                        round(float(ndvi[ok].mean()), 4), round(float((ndvi[ok] > 0.3).mean() * 100), 2), round(float(land_frac), 4)])
        print("ok", m["id"], f["id"], flush=True)

if __name__ == "__main__":
    main()
