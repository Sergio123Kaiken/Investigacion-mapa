"""Serie temporal de superficie y volumen construido (GHSL R2023A, JRC/Comision Europea, 3 arcsec ~90 m)
alrededor de cada Mall Plaza, 1975-2020 cada 5 anos.

Anillos (distancia al mall):
  nucleo   0.0-0.3 km  (el propio mall; se reporta pero no se usa para el barrio)
  barrio   0.3-1.0 km  (entorno inmediato)
  control  1.5-3.0 km  (resto de la ciudad cercana, grupo de comparacion)
Salida: data/ghsl_series.csv (mall, producto, epoca, anillo, valor_total, celdas, area_celdas_m2)
"""
import csv, io, math, os, sys, zipfile, tempfile, shutil, concurrent.futures as cf
import numpy as np, requests, rasterio
from rasterio.windows import from_bounds

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_{P}_GLOBE_R2023A/GHS_BUILT_{P}_E{E}_GLOBE_R2023A_4326_3ss/V1-0/tiles/GHS_BUILT_{P}_E{E}_GLOBE_R2023A_4326_3ss_V1_0_R{R}_C{C}.zip"
EPOCAS = [1975, 1980, 1985, 1990, 1995, 2000, 2005, 2010, 2015, 2020]
PRODUCTOS = ["S", "V"]
ANILLOS = {"nucleo": (0, 300), "barrio": (300, 1000), "control": (1500, 3000)}
RMAX = 3100

def tile_of(lat, lon):
    # la grilla de teselas GHSL 4326 esta desplazada: borde superior de R1 = 89.1, borde izq. de C1 = -180.008
    return int((89.1 - lat) // 10) + 1, int((lon + 180.008) // 10) + 1

def fetch(url, dest):
    for i in range(5):
        try:
            r = requests.get(url, timeout=(15, 45)); r.raise_for_status()
            with zipfile.ZipFile(io.BytesIO(r.content)) as z:
                name = [n for n in z.namelist() if n.endswith(".tif")][0]
                with open(dest, "wb") as f: f.write(z.read(name))
            return dest
        except Exception as e:
            print("retry", url, e, flush=True)
    raise RuntimeError(url)

def stats(path, lat, lon):
    dlat = RMAX / 111320; dlon = RMAX / (111320 * math.cos(math.radians(lat)))
    with rasterio.open(path) as ds:
        win = from_bounds(lon - dlon, lat - dlat, lon + dlon, lat + dlat, ds.transform).round_offsets().round_lengths()
        a = ds.read(1, window=win).astype("float64")
        nod = ds.nodata
        t = ds.window_transform(win)
    if nod is not None: a[a == nod] = 0
    a[a < 0] = 0
    rows, cols = np.indices(a.shape)
    xs = t.c + (cols + 0.5) * t.a; ys = t.f + (rows + 0.5) * t.e
    dx = (xs - lon) * 111320 * np.cos(np.radians(lat)); dy = (ys - lat) * 111320
    d = np.hypot(dx, dy)
    cell_area = abs(t.a * 111320 * math.cos(math.radians(lat)) * t.e * 111320)
    out = {}
    for k, (r0, r1) in ANILLOS.items():
        m = (d >= r0) & (d < r1)
        out[k] = (float(a[m].sum()), int(m.sum()), float(m.sum() * cell_area))
    return out

def main():
    malls = list(csv.DictReader(open(os.path.join(ROOT, "data", "malls.csv"), encoding="utf-8")))
    for m in malls: m["tile"] = tile_of(float(m["lat"]), float(m["lon"]))
    tiles = sorted({m["tile"] for m in malls})
    print("tiles", tiles, flush=True)
    outp = os.path.join(ROOT, "data", "ghsl_series.csv")
    done = set()
    if os.path.exists(outp):  # permite reanudar una corrida interrumpida
        done = {(r["producto"], int(r["epoca"])) for r in csv.DictReader(open(outp))}
        fh = open(outp, "a", newline="")
    else:
        fh = open(outp, "w", newline="")
        csv.writer(fh).writerow(["mall", "producto", "epoca", "anillo", "valor_total", "celdas", "area_celdas_m2"])
    w = csv.writer(fh)
    tmp = tempfile.mkdtemp(dir=os.environ.get("GHSL_TMP"))
    for P in PRODUCTOS:
        for E in EPOCAS:
            if (P, E) in done:
                continue
            jobs = {}
            with cf.ThreadPoolExecutor(4) as ex:
                for (R, C) in tiles:
                    jobs[(R, C)] = ex.submit(fetch, BASE.format(P=P, E=E, R=R, C=C), os.path.join(tmp, f"{P}{E}_{R}_{C}.tif"))
                paths = {k: f.result() for k, f in jobs.items()}
            for m in malls:
                for ring, (v, n, ar) in stats(paths[m["tile"]], float(m["lat"]), float(m["lon"])).items():
                    w.writerow([m["id"], P, E, ring, round(v, 1), n, round(ar)])
            for p in paths.values(): os.remove(p)
            fh.flush()
            print("ok", P, E, flush=True)
    shutil.rmtree(tmp)

if __name__ == "__main__":
    main()
