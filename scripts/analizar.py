"""Analisis: ¿los Mall Plaza con mas anos tienen mejores barrios? ¿el barrio crecio mas que su ciudad tras la apertura?
Entradas: data/malls.csv, data/ghsl_series.csv, data/ndvi_2025.csv, data/ismt_2017.csv, data/evaluacion_visual.csv
Salidas:  data/indicadores_por_mall.csv, data/event_study.csv, data/correlaciones.json, data/resumen_grupos.csv
"""
import os, json
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = lambda f: os.path.join(ROOT, "data", f)
HOY = 2026
EPOCAS = [1975, 1980, 1985, 1990, 1995, 2000, 2005, 2010, 2015, 2020]

malls = pd.read_csv(D("malls.csv"))
g = pd.read_csv(D("ghsl_series.csv"))
g = g[g.producto == "S"].copy()  # superficie construida (el volumen GHSL multitemporal se deriva de alturas 2018: no aporta cambio vertical)
nd = pd.read_csv(D("ndvi_2025.csv"))
land = nd.set_index(["mall", "anillo"])["fraccion_tierra"]
g["tierra_m2"] = [a * max(land.get((m, r), 1.0), 0.05) for m, r, a in zip(g.mall, g.anillo, g.area_celdas_m2)]
g["pct"] = (g.valor_total / g.tierra_m2 * 100).clip(upper=100)   # % del suelo cubierto por construccion
w = g.pivot_table(index=["mall", "epoca"], columns="anillo", values="pct").reset_index()
ismt = pd.read_csv(D("ismt_2017.csv")).pivot(index="mall", columns="anillo")

def epoch_before(y):
    return max(e for e in EPOCAS if e < y)

rows, ev = [], []
for _, m in malls.iterrows():
    s = w[w.mall == m.id].set_index("epoca")
    e0 = epoch_before(m.anio_apertura); epre = e0 - 10
    r = dict(id=m.id, nombre=m.nombre, ciudad=m.ciudad, zona=m.zona, comuna=m.comuna, anio=m.anio_apertura,
             anios=HOY - m.anio_apertura, epoca_base=e0)
    r["constr_barrio_base"], r["constr_barrio_2020"] = s.loc[e0, "barrio"], s.loc[2020, "barrio"]
    r["constr_control_base"], r["constr_control_2020"] = s.loc[e0, "control"], s.loc[2020, "control"]
    r["dconstr_barrio_pp"] = r["constr_barrio_2020"] - r["constr_barrio_base"]
    r["dconstr_control_pp"] = r["constr_control_2020"] - r["constr_control_base"]
    r["did_pp"] = r["dconstr_barrio_pp"] - r["dconstr_control_pp"]            # crecimiento extra del barrio vs su ciudad
    r["did_pp_anual"] = r["did_pp"] / (2020 - e0)
    r["did_previo_pp"] = (s.loc[e0, "barrio"] - s.loc[epre, "barrio"]) - (s.loc[e0, "control"] - s.loc[epre, "control"]) if epre in s.index else np.nan
    r["did_previo_pp_anual"] = r["did_previo_pp"] / 10
    r["ghsl_confiable"] = bool(m.anio_apertura <= 2014)   # GHSL 2020 casi no capta cambios posteriores a ~2015
    for k, c in [("ismt_barrio", ("ismtpn", "barrio")), ("ismt_control", ("ismtpn", "control")),
                 ("escolaridad_barrio", ("escolar", "barrio")), ("escolaridad_control", ("escolar", "control"))]:
        if c: r[k] = ismt.loc[m.id, c]
    for a in ["barrio", "control"]:
        r[f"abc1c2_{a}_pct"] = ismt.loc[m.id, ("pct_ABC1C2", a)]
        r[f"de_{a}_pct"] = ismt.loc[m.id, ("pct_DE", a)]
    r["abc1c2_dif_pp"] = r["abc1c2_barrio_pct"] - r["abc1c2_control_pct"]
    r["ismt_dif"] = r["ismt_barrio"] - r["ismt_control"]
    r["ismt_cobertura_barrio_pct"] = ismt.loc[m.id, ("cobertura_pct", "barrio")]
    for e in EPOCAS:
        ev.append(dict(id=m.id, zona=m.zona, anio=m.anio_apertura, epoca=e, t=e - m.anio_apertura,
                       barrio=s.loc[e, "barrio"], control=s.loc[e, "control"],
                       brecha_pp=s.loc[e, "barrio"] - s.loc[e, "control"],
                       brecha_rel_base_pp=(s.loc[e, "barrio"] - s.loc[e, "control"]) - (s.loc[e0, "barrio"] - s.loc[e0, "control"])))
    rows.append(r)

ind = pd.DataFrame(rows)
ndp = nd.pivot(index="mall", columns="anillo", values="pct_vegetacion_ndvi_gt_0_3")
ind["veg_barrio_pct"] = ind.id.map(ndp["barrio"]); ind["veg_control_pct"] = ind.id.map(ndp["control"])
if os.path.exists(D("evaluacion_visual.csv")):
    ind = ind.merge(pd.read_csv(D("evaluacion_visual.csv")), on="id", how="left")
ind["grupo"] = pd.cut(ind.anio, [1980, 2001, 2010, 2030], labels=["Antiguos (1990-1999)", "Intermedios (2002-2008)", "Recientes (2012-2018)"])
ind.to_csv(D("indicadores_por_mall.csv"), index=False, float_format="%.4f")
pd.DataFrame(ev).to_csv(D("event_study.csv"), index=False, float_format="%.4f")

def spearman(x, y):
    return np.corrcoef(pd.Series(x).rank(), pd.Series(y).rank())[0, 1]

def perm_p(x, y, n=20000, seed=1):
    rng = np.random.default_rng(seed); x = np.asarray(x, float); y = np.asarray(y, float)
    obs = spearman(x, y)
    c = sum(abs(spearman(x, rng.permutation(y))) >= abs(obs) for _ in range(n))
    return float(obs), (c + 1) / (n + 1)

res = {}
METRICAS = ["ismt_barrio", "ismt_dif", "abc1c2_barrio_pct", "abc1c2_dif_pp", "did_pp", "did_pp_anual", "puntaje_visual", "cambio_visual_2014_2026"]
for y in METRICAS:
    if y not in ind: continue
    for nombre, sub in [("todos", ind), ("regiones", ind[ind.zona == "Regiones"]), ("santiago", ind[ind.zona == "Santiago"])]:
        sub = sub[sub[y].notna()]
        if y.startswith("did"): sub = sub[sub.ghsl_confiable]
        rho, p = perm_p(sub.anios, sub[y], n=10000)
        res[f"{y}|{nombre}"] = {"rho": round(rho, 2), "p": round(p, 3), "n": int(len(sub))}
json.dump(res, open(D("correlaciones.json"), "w"), indent=1)
grp = ind.groupby("grupo", observed=True)[[c for c in METRICAS + ["ismt_control"] if c in ind]].mean().round(3)
grp["n"] = ind.groupby("grupo", observed=True).size()
grp.to_csv(D("resumen_grupos.csv"))

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
    print(ind[["id", "anio", "zona", "ismt_barrio", "ismt_control", "ismt_dif", "abc1c2_barrio_pct", "abc1c2_control_pct", "abc1c2_dif_pp",
               "dconstr_barrio_pp", "dconstr_control_pp", "did_pp", "did_previo_pp"] + [c for c in ["puntaje_visual", "cambio_visual_2014_2026"] if c in ind]].round(3).to_string())
    for k, v in res.items(): print(k, v)
    print(grp)
