"""Concepcion (Mallplaza Premium Outlets, ex Mirador Biobio): Censo 2017 vs Censo 2024 por manzana, en anillos alrededor del mall.
Fuentes: INE Censo 2017 manzanas (capa publica 'Manzana_2017_2', INE) y Censo 2024 manzanas ('Microdatos_Censo_2024', Esri Chile, datos INE).
Salidas: concepcion/data/manzanas_2017.geojson, manzanas_2024.geojson, censo_anillos.csv
"""
import json, math, os, csv
import requests
from shapely.geometry import shape, Point

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "concepcion", "data")
LAT, LON = -36.83050, -73.06350
U17 = "https://services5.arcgis.com/hUyD8u3TeZLKPe4T/arcgis/rest/services/Manzana_2017_2/FeatureServer/0/query"
U24 = "https://services.arcgis.com/r7t1P5pnkoOLRdhr/arcgis/rest/services/Microdatos_Censo_2024/FeatureServer/0/query"
F17 = ["MANZENT", "COMUNA", "TOTAL_PERSONAS", "TOTAL_VIVIENDAS", "VIV_TIPO_CASA", "VIV_TIPO_DEPTO", "CANTIDAD_HOGARES", "VIV_MATERIAL_IRRECUPERABLE"]
F24 = ["MANZENT", "CUT", "NOM_COMUNA", "n_per", "n_vp", "n_vp_ocupada", "n_vp_desocupada", "n_tipo_viv_casa", "n_tipo_viv_depto", "n_hog",
       "prom_escolaridad18", "n_cine_terciaria_maestria_doctorado", "n_edad_18_24", "n_edad_25_44", "n_edad_45_59", "n_edad_60_mas",
       "n_inmigrantes", "n_tenencia_arrendada_contrato", "n_tenencia_arrendada_sin_contrato", "n_viv_hacinadas", "n_ocupado", "n_desocupado",
       "n_ciuo_1", "n_ciuo_2", "n_ciuo_3", "n_transporte_auto", "n_transporte_publico", "n_transporte_camina", "n_edad_0_5", "n_edad_6_13", "n_edad_14_17"]
ANILLOS = [("0-0.5 km", 0, 500), ("0.5-1 km", 500, 1000), ("1-2 km", 1000, 2000), ("2-3 km", 2000, 3000)]

def fetch(url, fields, where, env=None):
    feats, off = [], 0
    while True:
        p = {"where": where, "outFields": ",".join(fields), "outSR": 4326, "f": "geojson", "resultOffset": off, "resultRecordCount": 2000, "geometryPrecision": 6}
        if env:
            p.update({"geometry": env, "geometryType": "esriGeometryEnvelope", "inSR": 4326, "spatialRel": "esriSpatialRelIntersects"})
        j = requests.get(url, params=p, timeout=120).json()
        fs = j.get("features", [])
        feats += fs
        if len(fs) < 2000: break
        off += 2000
    return feats

def dist_m(lat, lon):
    return math.hypot((lon - LON) * 111320 * math.cos(math.radians(LAT)), (lat - LAT) * 111320)

def main():
    d = 3200 / 111320; dl = 3200 / (111320 * math.cos(math.radians(LAT)))
    env = f"{LON-dl},{LAT-d},{LON+dl},{LAT+d}"
    m17 = fetch(U17, F17, "1=1", env)
    m24 = fetch(U24, F24, "1=1", env)
    c17 = fetch(U17, F17, "COMUNA='8101' OR COMUNA=8101") if False else None
    for name, feats in [("manzanas_2017", m17), ("manzanas_2024", m24)]:
        for f in feats:
            if f.get("geometry"):
                c = shape(f["geometry"]).representative_point()
                f["properties"]["dist_m"] = round(dist_m(c.y, c.x))
        json.dump({"type": "FeatureCollection", "features": feats}, open(os.path.join(OUT, name + ".geojson"), "w"))
    print("manzanas", len(m17), len(m24))

if __name__ == "__main__":
    main()
