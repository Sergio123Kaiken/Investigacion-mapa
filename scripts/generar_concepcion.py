"""Genera concepcion.html (raiz del repo) desde concepcion/data/*.csv y la plantilla."""
import json, os
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "concepcion", "data")
rings = pd.read_csv(os.path.join(D, "censo_anillos.csv"))
sect = pd.read_csv(os.path.join(D, "censo_sectores.csv")).sort_values("sector", ascending=False)  # Ribera primero
panos = json.load(open(os.path.join(D, "panos_disponibles.json")))
usos = {f["properties"]["NOM"]: f["properties"]["UPERM"] for f in json.load(open(os.path.join(D, "prc_zonas_1km.geojson")))["features"] if f["properties"].get("capa") == 1}
for p in panos: p["usos"] = usos.get(p["zona_prc"], "")
pct = lambda v: (f"+{v:.0f} %" if v >= 0 else f"{v:.0f} %").replace(".", ",")
r = rings.set_index("zona"); s = sect.set_index("sector")
cen = s.loc["Centro (oriente de la línea férrea)"]; rib = s.loc["Ribera (poniente de la línea férrea)"]
html = open(os.path.join(ROOT, "scripts", "plantilla_concepcion.html"), encoding="utf-8").read()
rep = {"%%RINGS%%": rings.to_json(orient="records", force_ascii=False), "%%SECT%%": sect.to_json(orient="records", force_ascii=False),
       "%%PANOS%%": json.dumps(panos, ensure_ascii=False),
       "%%P0500%%": pct(r.loc["0–500 m", "var_personas_pct"]), "%%PCOM%%": pct(r.loc["Comuna de Concepción (urbana)", "var_personas_pct"]),
       "%%VCEN%%": pct(cen.var_viviendas_pct), "%%VRIB%%": pct(rib.var_viviendas_pct),
       "%%ECEN%%": f"{cen.escolaridad_2024:.1f}".replace(".", ","), "%%ERIB%%": f"{rib.escolaridad_2024:.1f}".replace(".", ",")}
for k, v in rep.items(): html = html.replace(k, v)
assert "%%" not in html
open(os.path.join(ROOT, "concepcion.html"), "w", encoding="utf-8").write(html)
print("concepcion.html", len(html))
