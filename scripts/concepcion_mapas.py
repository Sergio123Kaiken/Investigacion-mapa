"""Mapas del entorno del Mallplaza de Concepcion:
 - mapa_zonificacion.jpg: zonas del Plan Seccional Ribera Norte / PRC sobre imagen 2026
 - mapa_suelo_disponible.jpg: paños sin edificar o subutilizados (lectura visual de la imagen jun-2026) numerados
 - mapa_escolaridad_2024.jpg: escolaridad promedio de adultos por manzana, Censo 2024
"""
import json, math, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageOps
from shapely.geometry import shape, Point
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import descargar_imagenes as di

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "concepcion", "imagenes"); DATA = os.path.join(ROOT, "concepcion", "data")
LAT, LON = -36.83050, -73.06350
WB2026 = "https://wayback.maptiles.arcgis.com/arcgis/rest/services/World_Imagery/WMTS/1.0.0/default028mm/MapServer/tile/32246/{z}/{y}/{x}"
F = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", s)

# Paños identificados visualmente en la imagen Esri jun-2026 (coordenadas de pixel en serie_2026.jpg, zoom 17, centro en el mall)
PANOS = [
    (1, 570, 845, "Paño entre el mall y la Costanera, de tierra y usado como estacionamiento"),
    (2, 680, 930, "Sitio junto a la rotonda, ocupado por un circo en 2026"),
    (3, 1045, 940, "Obra en construcción al oriente de las torres nuevas de la explanada"),
    (4, 1010, 1245, "Terreno despejado dentro del sector de vivienda de radicación"),
    (5, 1250, 1270, "Paño con vegetación sin edificar en el sector de tejido intermedio"),
    (6, 1050, 450, "Sitio eriazo al otro lado de la línea férrea, junto a torres del centro"),
]

def px_to_ll(px, py, z=17, half=800):
    cx, cy = di.px(LAT, LON, z)
    X, Y = cx - half + px, cy - half + py
    n = 256 * 2 ** z
    lon = X / n * 360 - 180
    lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * Y / n))))
    return lat, lon

def ll_to_px(lat, lon, z, half):
    cx, cy = di.px(LAT, LON, z); X, Y = di.px(lat, lon, z)
    return X - (cx - half), Y - (cy - half)

def draw_poly(d, geom, z, half, **kw):
    polys = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
    for p in polys:
        pts = [ll_to_px(y, x, z, half) for x, y in p.exterior.coords]
        d.polygon(pts, **kw)

FAMILIAS = [  # (prefijos de zona, etiqueta, color RGBA)
    (("Z-1",), "Pieza de ensanche (comercio, servicios, residencial)", (230, 120, 40)),
    (("Z-2",), "Borde río (equipamiento, residencial)", (40, 150, 200)),
    (("Z-3", "Z-4"), "Tejido intermedio (residencial y equipamiento)", (200, 170, 40)),
    (("Z-5", "AV", "MC-AV"), "Parques y áreas verdes", (60, 170, 80)),
    (("Z-6",), "Vivienda de radicación (ex Aurora de Chile / Pedro del Río)", (210, 70, 140)),
    (("Z-7",), "Barrio consolidado", (150, 110, 210)),
    (("Z-8",), "Nudo ferroviario", (120, 120, 120)),
    (("C", "CU", "H", "MC", "E", "PP"), "Centro y corredores (PRC general)", (240, 240, 240)),
]

def familia(zona):
    for pref, et, col in FAMILIAS:
        if any(zona.startswith(p) for p in pref):
            return et, col
    return None, None

def leyenda(img, items, title):
    d = ImageDraw.Draw(img, "RGBA"); f, ft = F(17), F(19)
    h = 34 + 26 * len(items); w = 640
    x0, y0 = 16, img.height - h - 70
    d.rectangle((x0, y0, x0 + w, y0 + h), fill=(0, 0, 0, 200))
    d.text((x0 + 12, y0 + 8), title, font=ft, fill="white")
    for i, (lab, col) in enumerate(items):
        y = y0 + 38 + 26 * i
        d.rectangle((x0 + 12, y, x0 + 32, y + 18), fill=col + (230,) if len(col) == 3 else col, outline="white")
        d.text((x0 + 42, y), lab, font=f, fill="white")

def main():
    di.Z, di.HALF = 17, 800
    base = di.mosaic(WB2026, LAT, LON)
    # --- zonificacion
    z = json.load(open(os.path.join(DATA, "prc_zonas_1km.geojson")))
    img = base.copy().convert("RGBA"); ov = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    usadas = {}
    mall_zone = None
    for f in z["features"]:
        if f["properties"].get("capa") != 1 or not f["geometry"]: continue
        zona = f["properties"]["ZONA"] or ""
        et, col = familia(zona)
        if not et: continue
        g = shape(f["geometry"])
        if g.contains(Point(LON, LAT)): mall_zone = f["properties"]["NOM"]
        draw_poly(d, g, 17, 800, fill=col + (85,), outline=col + (255,))
        usadas[et] = col
    img = Image.alpha_composite(img, ov).convert("RGB")
    img = di.annotate(img, LAT, "Zonificacion vigente alrededor del mall", "Plan Seccional Ribera Norte (2000) y PRC Concepcion (2004) - fuente: capa municipal/MINVU")
    leyenda(img, [(k, v) for k, v in usadas.items()], "Zonas")
    img.save(os.path.join(OUT, "mapa_zonificacion.jpg"), quality=85)
    print("zona del mall:", mall_zone)
    # --- suelo disponible
    img = base.copy(); d = ImageDraw.Draw(img); f = F(30)
    zonas_panos = []
    for n, x, y, desc in PANOS:
        d.ellipse((x - 26, y - 26, x + 26, y + 26), fill=(255, 214, 0), outline="black", width=3)
        d.text((x - 9 if n < 10 else x - 17, y - 18), str(n), font=f, fill="black")
        lat, lon = px_to_ll(x, y)
        zz = [ft["properties"]["NOM"] for ft in z["features"] if ft["properties"].get("capa") == 1 and ft["geometry"] and shape(ft["geometry"]).contains(Point(lon, lat))]
        zonas_panos.append({"n": n, "descripcion": desc, "lat": round(lat, 5), "lon": round(lon, 5), "zona_prc": zz[0] if zz else ""})
    img = di.annotate(img, LAT, "Suelo sin edificar o subutilizado cerca del mall (2026)", "Lectura visual de la imagen Esri jun-2026 - numeros = panos descritos en el reporte")
    img.save(os.path.join(OUT, "mapa_suelo_disponible.jpg"), quality=85)
    json.dump(zonas_panos, open(os.path.join(DATA, "panos_disponibles.json"), "w"), ensure_ascii=False, indent=1)
    for p in zonas_panos: print(p)
    # --- escolaridad 2024 por manzana (zoom 16, ~2.8 km)
    di.Z, di.HALF = 16, 700
    b16 = ImageOps.grayscale(di.mosaic(di.CUR, LAT, LON)).convert("RGBA")
    m = json.load(open(os.path.join(DATA, "manzanas_2024.geojson")))
    ov = Image.new("RGBA", b16.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    ramp = [(9, "<10 años", (205, 226, 251)), (11, "10-11", (134, 182, 239)), (13, "12-13", (57, 135, 229)), (15, "14-15", (37, 106, 191)), (99, "16 o más", (13, 54, 107))]
    for ft in m["features"]:
        p = ft["properties"]; e = p.get("prom_escolaridad18"); npers = p.get("n_per") or 0
        if not ft["geometry"] or e is None or npers < 10: continue
        col = next(c for lim, _, c in ramp if e < lim + 1 or lim == 99)
        draw_poly(d, shape(ft["geometry"]), 16, 700, fill=col + (190,), outline=(255, 255, 255, 120))
    img = Image.alpha_composite(b16, ov).convert("RGB")
    dd = ImageDraw.Draw(img); r = 1000 / di.m_per_px(LAT, 16)
    dd.ellipse((700 - r, 700 - r, 700 + r, 700 + r), outline=(255, 214, 0), width=4)
    dd.ellipse((691, 691, 709, 709), fill=(230, 30, 30), outline="white", width=3)
    img = di.annotate(img, LAT, "Escolaridad promedio de adultos por manzana - Censo 2024", "Circulo = 1 km del mall. Manzanas con menos de 10 personas sin color. Fuente: INE")
    leyenda(img, [(l, c) for _, l, c in ramp], "Años de escolaridad (mayores de 18)")
    img.save(os.path.join(OUT, "mapa_escolaridad_2024.jpg"), quality=85)

if __name__ == "__main__":
    main()
