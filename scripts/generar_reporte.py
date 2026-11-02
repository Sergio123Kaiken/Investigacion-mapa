"""Genera reporte.html (raiz del repo) a partir de los CSV de data/ y la plantilla scripts/plantilla_reporte.html."""
import json, os
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = lambda f: os.path.join(ROOT, "data", f)
ind = pd.read_csv(D("indicadores_por_mall.csv"))
malls = pd.read_csv(D("malls.csv"), keep_default_na=False)
ind = ind.drop(columns=[c for c in ["nombre", "ciudad", "comuna"] if c in ind]).merge(malls[["id", "nombre", "ciudad", "comuna", "nota"]], on="id")
ind = ind.sort_values(["zona", "anio"], ascending=[True, True])
cols = ["id", "nombre", "ciudad", "comuna", "zona", "anio", "anios", "nota", "emplazamiento", "observacion_visual", "puntaje_visual",
        "abc1c2_barrio_pct", "abc1c2_control_pct", "abc1c2_dif_pp", "ismt_barrio", "ismt_control", "ismt_dif", "did_pp", "did_previo_pp"]
data = json.loads(ind[cols].to_json(orient="records", force_ascii=False))
corr = json.load(open(D("correlaciones.json")))
groups = []
for g, sub in ind.groupby("grupo", sort=False):
    groups.append({"grupo": g, "n": int(len(sub)), "malls": ", ".join(n.replace("Mallplaza ", "").replace(" Premium Outlets", "") for n in sub.sort_values("anio").nombre),
                   **{k: round(float(sub[k].mean()), 3) for k in ["abc1c2_dif_pp", "ismt_dif", "puntaje_visual"]},
                   "did_pp": round(float(sub[sub.ghsl_confiable].did_pp.mean()), 3)})  # sin Arica ni Los Dominicos (abrieron despues de 2015)
order = ["Antiguos (1990-1999)", "Intermedios (2002-2008)", "Recientes (2012-2018)"]
groups.sort(key=lambda g: order.index(g["grupo"]))
for g in groups:
    g["grupo"] = {"Antiguos (1990-1999)": "Antiguos · 1990–1999", "Intermedios (2002-2008)": "Intermedios · 2002–2008", "Recientes (2012-2018)": "Recientes · 2012–2018"}[g["grupo"]]
def r(k): c = corr[k]; return f"ρ = {c['rho']:+.2f}, p = {c['p']:.2f}, n = {c['n']}".replace(".", ",").replace("ρ = +", "ρ = +")
html = open(os.path.join(ROOT, "scripts", "plantilla_reporte.html"), encoding="utf-8").read()
ant = groups[0]["abc1c2_dif_pp"]
html = (html.replace("%%DATA%%", json.dumps(data, ensure_ascii=False)).replace("%%GROUPS%%", json.dumps(groups, ensure_ascii=False))
        .replace("%%F_ANT%%", f"+{ant:.1f} pp".replace(".", ","))
        .replace("%%F_RHO%%", "correlación con los años: " + r("abc1c2_dif_pp|todos"))
        .replace("%%F_REG%%", f"ρ = {corr['abc1c2_dif_pp|regiones']['rho']:+.2f}".replace(".", ","))
        .replace("%%F_DID%%", r("did_pp_anual|todos")))
open(os.path.join(ROOT, "reporte.html"), "w", encoding="utf-8").write(html)
print("reporte.html", len(html), "bytes")
