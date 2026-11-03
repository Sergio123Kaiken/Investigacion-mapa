"""Divide las manzanas a menos de 1 km del mall en dos sectores segun la zonificacion:
 - Ribera (poniente/sur de la linea ferrea): zonas Z-2 a Z-7 del Plan Seccional Ribera Norte
 - Centro (oriente de la linea ferrea): Pieza de ensanche Z-1 y zonas del PRC general
y compara Censo 2017 vs 2024. Salida: concepcion/data/censo_sectores.csv"""
import json, os
import pandas as pd
from shapely.geometry import shape
from shapely.strtree import STRtree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "concepcion", "data")
zon = [f for f in json.load(open(os.path.join(D, "prc_zonas_1km.geojson")))["features"] if f["properties"].get("capa") == 1 and f["geometry"]]
geoms = [shape(f["geometry"]).buffer(0) for f in zon]; tree = STRtree(geoms)

def sector(geom):
    p = shape(geom).representative_point()
    for i in tree.query(p):
        if geoms[i].contains(p):
            z = zon[i]["properties"]["ZONA"] or ""
            if z.startswith("Z-") and not z.startswith("Z-1") and not z.startswith("Z-8"): return "Ribera (poniente de la línea férrea)"
            return "Centro (oriente de la línea férrea)"
    return None

rows = []
for anio, fn in [(2017, "manzanas_2017.geojson"), (2024, "manzanas_2024.geojson")]:
    for f in json.load(open(os.path.join(D, fn)))["features"]:
        p = f["properties"]
        if not f["geometry"] or p["dist_m"] > 1000: continue
        s = sector(f["geometry"])
        if not s: continue
        if anio == 2017:
            rows.append(dict(anio=anio, sector=s, personas=p["TOTAL_PERSONAS"] or 0, viviendas=p["TOTAL_VIVIENDAS"] or 0, deptos=p["VIV_TIPO_DEPTO"] or 0))
        else:
            ad = sum((p.get(k) or 0) for k in ["n_edad_18_24", "n_edad_25_44", "n_edad_45_59", "n_edad_60_mas"])
            rows.append(dict(anio=anio, sector=s, personas=p["n_per"] or 0, viviendas=p["n_vp"] or 0, deptos=p["n_tipo_viv_depto"] or 0,
                             adultos=ad, esc_x_ad=(p.get("prom_escolaridad18") or 0) * ad, terciaria=p.get("n_cine_terciaria_maestria_doctorado") or 0,
                             hacinadas=p.get("n_viv_hacinadas") or 0, ocupadas=p.get("n_vp_ocupada") or 0,
                             arr=(p.get("n_tenencia_arrendada_contrato") or 0) + (p.get("n_tenencia_arrendada_sin_contrato") or 0), hog=p.get("n_hog") or 0))
df = pd.DataFrame(rows).groupby(["sector", "anio"]).sum(numeric_only=True)
out = []
for s in df.index.get_level_values(0).unique():
    a, b = df.loc[(s, 2017)], df.loc[(s, 2024)]
    out.append(dict(sector=s, personas_2017=a.personas, personas_2024=b.personas, var_personas_pct=100 * (b.personas / a.personas - 1),
                    viviendas_2017=a.viviendas, viviendas_2024=b.viviendas, var_viviendas_pct=100 * (b.viviendas / a.viviendas - 1),
                    deptos_2017=a.deptos, deptos_2024=b.deptos, escolaridad_2024=b.esc_x_ad / b.adultos,
                    pct_terciaria_2024=100 * b.terciaria / b.adultos, pct_hacinadas_2024=100 * b.hacinadas / b.ocupadas, pct_arrendatarios_2024=100 * b.arr / b.hog))
o = pd.DataFrame(out); o.to_csv(os.path.join(D, "censo_sectores.csv"), index=False, float_format="%.2f")
print(o.set_index("sector").T.round(1).to_string())
