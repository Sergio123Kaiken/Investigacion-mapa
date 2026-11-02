"""Genera poligonos GeoJSON de radio 1 km alrededor de cada mall (para consultas Propiteq por zona)."""
import csv, json, math, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMUNAS = {  # codigos SII (Propiteq metadata_listar_comunas) de las comunas que toca el radio de 1 km
 "vespucio":[15128,15152,15151], "oeste":[14166,14109,16164], "trebol":[8206,8212,8201],
 "tobalaba":[16301,15128], "laserena":[4101], "iquique":[1201], "calama":[2301], "losangeles":[8401],
 "norte":[14158,14127,13159], "antofagasta":[2201], "alameda":[14157,13101,14107], "sur":[16401],
 "biobio":[8201,8210,8212], "egana":[15132,15105,15152], "copiapo":[3201], "losdominicos":[15108], "arica":[1101]}
def circle(lat, lon, r=1000, n=36):
    pts=[]
    for i in range(n+1):
        a=2*math.pi*i/n
        dlat=(r*math.cos(a))/111320; dlon=(r*math.sin(a))/(111320*math.cos(math.radians(lat)))
        pts.append([round(lon+dlon,6), round(lat+dlat,6)])
    return {"type":"Polygon","coordinates":[pts]}
if __name__=="__main__":
    rows=list(csv.DictReader(open(os.path.join(ROOT,"data","malls.csv"),encoding="utf-8")))
    out={r["id"]:{"geojson":json.dumps(circle(float(r["lat"]),float(r["lon"])),separators=(",",":")),"comunas":COMUNAS[r["id"]],"anio":int(r["anio_apertura"])} for r in rows}
    json.dump(out,open(os.path.join(ROOT,"data","buffers_1km.json"),"w"),indent=1)
    for k in (sys.argv[1:] or []): print(k, out[k]["comunas"], out[k]["anio"]); print(out[k]["geojson"])
