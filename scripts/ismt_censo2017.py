"""Nivel socioeconomico del barrio (Censo 2017) alrededor de cada Mall Plaza.
Fuente: Indice Socio-Material Territorial (ISMT) por zona censal urbana, Observatorio de Ciudades UC
(capa publica 'ismt_pais_zonas_PR' en ArcGIS Online). ismtpn: 0 (peor) a 1 (mejor).
Se promedia por area de interseccion dentro de los anillos barrio (0.3-1 km) y control (1.5-3 km).
Salida: data/ismt_2017.csv y data/ismt_zonas_raw.geojson
"""
import csv, json, math, os
import requests
from shapely.geometry import shape, Point
from shapely.ops import transform as shp_transform  # noqa

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "https://services9.arcgis.com/kKJR3Qt68ohAWuet/arcgis/rest/services/ismt_pais_zonas_PR/FeatureServer/0/query"
CAMPOS = ["ismtpn", "AB", "C1", "C2", "C3", "D", "E", "escolar", "ind_hac", "ind_mat"]
GSE = ["AB", "C1", "C2", "C3", "D", "E"]  # conteos de hogares por grupo socioeconomico en la zona
SALIDA = ["ismtpn", "pct_ABC1", "pct_ABC1C2", "pct_DE", "escolar", "ind_hac", "ind_mat"]

def valores(pr):
    tot = sum(float(pr[c] or 0) for c in GSE) or float("nan")
    v = {c: float(pr[c] or 0) for c in ["ismtpn", "escolar", "ind_hac", "ind_mat"]}
    v["pct_ABC1"] = (float(pr["AB"] or 0) + float(pr["C1"] or 0)) / tot * 100
    v["pct_ABC1C2"] = v["pct_ABC1"] + float(pr["C2"] or 0) / tot * 100
    v["pct_DE"] = (float(pr["D"] or 0) + float(pr["E"] or 0)) / tot * 100
    return v
ANILLOS = {"barrio": (300, 1000), "control": (1500, 3000)}

def to_local(lat, lon):
    k = 111320 * math.cos(math.radians(lat))
    return lambda x, y, z=None: ((x - lon) * k, (y - lat) * 111320)

def main():
    malls = list(csv.DictReader(open(os.path.join(ROOT, "data", "malls.csv"), encoding="utf-8")))
    out = csv.writer(open(os.path.join(ROOT, "data", "ismt_2017.csv"), "w", newline=""))
    out.writerow(["mall", "anillo", "zonas", "cobertura_pct"] + SALIDA)
    raw = []
    for m in malls:
        lat, lon = float(m["lat"]), float(m["lon"])
        d = 3100 / 111320; dl = 3100 / (111320 * math.cos(math.radians(lat)))
        p = {"where": "1=1", "geometry": f"{lon-dl},{lat-d},{lon+dl},{lat+d}", "geometryType": "esriGeometryEnvelope",
             "inSR": 4326, "spatialRel": "esriSpatialRelIntersects", "outFields": ",".join(CAMPOS + ["NOM_COM", "zona"]),
             "outSR": 4326, "f": "geojson"}
        feats = requests.get(URL, params=p, timeout=60).json()["features"]
        f = to_local(lat, lon)
        polys = [(shp_transform(f, shape(ft["geometry"])).buffer(0), ft["properties"]) for ft in feats if ft["geometry"]]
        for ft in feats: ft["properties"]["mall"] = m["id"]
        raw += feats
        for ring, (r0, r1) in ANILLOS.items():
            annulus = Point(0, 0).buffer(r1, 64).difference(Point(0, 0).buffer(r0, 64))
            acc = {c: 0.0 for c in SALIDA}; wsum = 0.0; n = 0
            for poly, pr in polys:
                a = poly.intersection(annulus).area
                if a <= 0 or pr.get("ismtpn") is None: continue
                v = valores(pr)
                if v["pct_ABC1"] != v["pct_ABC1"]: continue
                n += 1; wsum += a
                for c in SALIDA: acc[c] += a * v[c]
            out.writerow([m["id"], ring, n, round(wsum / annulus.area * 100, 1)] + [round(acc[c] / wsum, 4) if wsum else "" for c in SALIDA])
        print("ok", m["id"], len(feats), flush=True)
    json.dump({"type": "FeatureCollection", "features": raw}, open(os.path.join(ROOT, "data", "ismt_zonas_raw.geojson"), "w"))

if __name__ == "__main__":
    main()
