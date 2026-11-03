"""Agrega Censo 2017 y 2024 por anillos alrededor del Mallplaza de Concepcion y compara con la comuna."""
import json, os, csv, requests
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "concepcion", "data")
ANILLOS = [("0–500 m", 0, 500), ("500 m–1 km", 500, 1000), ("1–2 km", 1000, 2000)]
U17 = "https://services5.arcgis.com/hUyD8u3TeZLKPe4T/arcgis/rest/services/Manzana_2017_2/FeatureServer/0/query"
U24 = "https://services.arcgis.com/r7t1P5pnkoOLRdhr/arcgis/rest/services/Microdatos_Censo_2024/FeatureServer/0/query"

def load(name):
    return pd.DataFrame([f["properties"] for f in json.load(open(os.path.join(OUT, name)))["features"]])

def comuna_stats(url, fields, where="CUT=8101"):
    st = [{"statisticType": "sum", "onStatisticField": f, "outStatisticFieldName": f} for f in fields]
    return requests.get(url, params={"where": where, "outStatistics": json.dumps(st), "f": "json"}, timeout=60).json()["features"][0]["attributes"]

def ind24(s):
    adultos = s["n_edad_18_24"] + s["n_edad_25_44"] + s["n_edad_45_59"] + s["n_edad_60_mas"]
    ocup = s["n_ocupado"]
    return {
        "personas_2024": s["n_per"], "viviendas_2024": s["n_vp"], "deptos_2024": s["n_tipo_viv_depto"],
        "pct_deptos_2024": 100 * s["n_tipo_viv_depto"] / max(s["n_vp"], 1),
        "pct_viv_desocupadas_2024": 100 * s["n_vp_desocupada"] / max(s["n_vp"], 1),
        "escolaridad_prom_2024": s["esc_x_ad"] / max(adultos, 1),
        "pct_educ_terciaria_adultos_2024": 100 * s["n_cine_terciaria_maestria_doctorado"] / max(adultos, 1),
        "pct_ocup_profesionales_2024": 100 * (s["n_ciuo_1"] + s["n_ciuo_2"] + s["n_ciuo_3"]) / max(ocup, 1),
        "pct_hogares_arrendatarios_2024": 100 * (s["n_tenencia_arrendada_contrato"] + s["n_tenencia_arrendada_sin_contrato"]) / max(s["n_hog"], 1),
        "pct_inmigrantes_2024": 100 * s["n_inmigrantes"] / max(s["n_per"], 1),
        "pct_viv_hacinadas_2024": 100 * s["n_viv_hacinadas"] / max(s["n_vp_ocupada"], 1),
        "pct_25_44_2024": 100 * s["n_edad_25_44"] / max(s["n_per"], 1),
        "pct_60mas_2024": 100 * s["n_edad_60_mas"] / max(s["n_per"], 1),
    }

def main():
    m17, m24 = load("manzanas_2017.geojson"), load("manzanas_2024.geojson")
    num24 = [c for c in m24.columns if c.startswith("n_")]
    m24[num24] = m24[num24].fillna(0)
    m24["adultos"] = m24[["n_edad_18_24", "n_edad_25_44", "n_edad_45_59", "n_edad_60_mas"]].sum(axis=1)
    m24["esc_x_ad"] = m24["prom_escolaridad18"].fillna(0) * m24["adultos"]
    rows = []
    for nom, r0, r1 in ANILLOS:
        a = m17[(m17.dist_m >= r0) & (m17.dist_m < r1)]
        b = m24[(m24.dist_m >= r0) & (m24.dist_m < r1)]
        s = b[num24 + ["esc_x_ad"]].sum()
        r = {"zona": nom, "personas_2017": a.TOTAL_PERSONAS.sum(), "viviendas_2017": a.TOTAL_VIVIENDAS.sum(), "deptos_2017": a.VIV_TIPO_DEPTO.sum()}
        r.update(ind24(s)); rows.append(r)
    # totales comunales: todas las manzanas urbanas de la comuna (solo atributos)
    def all_attrs(url, fields, where="CUT=8101"):
        out, off = [], 0
        while True:
            j = requests.post(url, data={"where": where, "outFields": ",".join(fields), "returnGeometry": "false", "f": "json",
                                         "resultOffset": off, "resultRecordCount": 2000}, timeout=120).json()["features"]
            out += [f["attributes"] for f in j]
            if len(j) < 2000: break
            off += 2000
        return pd.DataFrame(out)
    c = all_attrs(U24, list(dict.fromkeys(num24 + ["prom_escolaridad18"]))).fillna(0)
    c["adultos"] = c[["n_edad_18_24", "n_edad_25_44", "n_edad_45_59", "n_edad_60_mas"]].sum(axis=1)
    c["esc_x_ad"] = c.prom_escolaridad18 * c.adultos
    c24 = c[num24 + ["esc_x_ad"]].sum()
    c17 = all_attrs(U17, ["TOTAL_PERSONAS", "TOTAL_VIVIENDAS", "VIV_TIPO_DEPTO"]).sum()
    r = {"zona": "Comuna de Concepción (urbana)", "personas_2017": c17["TOTAL_PERSONAS"], "viviendas_2017": c17["TOTAL_VIVIENDAS"], "deptos_2017": c17["VIV_TIPO_DEPTO"]}
    r.update(ind24(c24)); rows.append(r)
    df = pd.DataFrame(rows)
    df["var_personas_pct"] = 100 * (df.personas_2024 / df.personas_2017 - 1)
    df["var_viviendas_pct"] = 100 * (df.viviendas_2024 / df.viviendas_2017 - 1)
    df["var_deptos_pct"] = 100 * (df.deptos_2024 / df.deptos_2017 - 1)
    df["pct_deptos_2017"] = 100 * df.deptos_2017 / df.viviendas_2017
    df.to_csv(os.path.join(OUT, "censo_anillos.csv"), index=False, float_format="%.2f")
    pd.set_option("display.width", 250)
    print(df.set_index("zona").T.round(1).to_string())

if __name__ == "__main__":
    main()
