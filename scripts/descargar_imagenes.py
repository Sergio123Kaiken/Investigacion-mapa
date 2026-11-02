"""Descarga imagen satelital (Esri World Imagery) del entorno de cada Mall Plaza.
Genera: imagenes/<id>_actual.jpg (radio 1 km marcado) e imagenes/<id>_2014.jpg (Esri Wayback, feb-2014)
y una comparacion lado a lado imagenes/<id>_comparacion.jpg.
"""
import csv, io, math, os, sys, time
import requests
from PIL import Image, ImageDraw, ImageFont

Z = 16
HALF = 700  # px a cada lado del centro (~1.4 km a esta latitud)
CUR = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
WB2014 = "https://wayback.maptiles.arcgis.com/arcgis/rest/services/World_Imagery/WMTS/1.0.0/default028mm/MapServer/tile/10/{z}/{y}/{x}"
H = {"User-Agent": "InvestigacionMapa/1.0 (research)"}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "imagenes")
try:
    FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
    FONT_S = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20)
except OSError:
    FONT = FONT_S = ImageFont.load_default()

def px(lat, lon, z):
    n = 256 * 2 ** z
    x = (lon + 180) / 360 * n
    s = math.sin(math.radians(lat))
    y = (0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n
    return x, y

def m_per_px(lat, z):
    return 156543.03392 * math.cos(math.radians(lat)) / 2 ** z

def mosaic(url, lat, lon):
    cx, cy = px(lat, lon, Z)
    x0, y0 = int(cx - HALF), int(cy - HALF)
    tx0, ty0 = x0 // 256, y0 // 256
    tx1, ty1 = (x0 + 2 * HALF) // 256, (y0 + 2 * HALF) // 256
    big = Image.new("RGB", ((tx1 - tx0 + 1) * 256, (ty1 - ty0 + 1) * 256))
    for tx in range(tx0, tx1 + 1):
        for ty in range(ty0, ty1 + 1):
            for attempt in range(4):
                try:
                    r = requests.get(url.format(z=Z, x=tx, y=ty), headers=H, timeout=30)
                    r.raise_for_status()
                    big.paste(Image.open(io.BytesIO(r.content)).convert("RGB"), ((tx - tx0) * 256, (ty - ty0) * 256))
                    break
                except Exception:
                    time.sleep(2 ** attempt)
    ox, oy = x0 - tx0 * 256, y0 - ty0 * 256
    return big.crop((ox, oy, ox + 2 * HALF, oy + 2 * HALF))

def annotate(img, lat, title, sub):
    d = ImageDraw.Draw(img)
    r = 1000 / m_per_px(lat, Z)
    c = HALF
    d.ellipse((c - r, c - r, c + r, c + r), outline=(255, 214, 0), width=4)
    d.ellipse((c - 9, c - 9, c + 9, c + 9), fill=(230, 30, 30), outline="white", width=3)
    d.rectangle((0, 0, 2 * HALF, 70), fill=(0, 0, 0))
    d.text((16, 6), title, font=FONT, fill="white")
    d.text((16, 40), sub, font=FONT_S, fill=(220, 220, 220))
    # barra de escala 500 m
    L = 500 / m_per_px(lat, Z)
    y = 2 * HALF - 40
    d.rectangle((14, y - 26, 30 + L, y + 14), fill=(0, 0, 0))
    d.line((22, y, 22 + L, y), fill="white", width=5)
    d.text((22, y - 25), "500 m", font=FONT_S, fill="white")
    d.text((2 * HALF - 330, 2 * HALF - 28), "Imagen: Esri World Imagery", font=FONT_S, fill="white")
    return img

def main(only=None):
    rows = list(csv.DictReader(open(os.path.join(ROOT, "data", "malls.csv"), encoding="utf-8")))
    for r in rows:
        if only and r["id"] not in only:
            continue
        lat, lon = float(r["lat"]), float(r["lon"])
        print("descargando", r["id"], flush=True)
        cur = annotate(mosaic(CUR, lat, lon), lat, f'{r["nombre"]} ({r["anio_apertura"]})',
                       f'{r["comuna"]}, {r["region"]} - circulo = radio 1 km - imagen actual (2026)')
        cur.save(os.path.join(OUT, f'{r["id"]}_actual.jpg'), quality=82)
        old = annotate(mosaic(WB2014, lat, lon), lat, f'{r["nombre"]} - archivo Esri Wayback feb-2014',
                       "Imagen historica (la fecha de captura puede ser anterior a 2014)")
        old.save(os.path.join(OUT, f'{r["id"]}_2014.jpg'), quality=82)
        w = 2 * HALF
        comp = Image.new("RGB", (2 * w + 20, w), "white")
        comp.paste(old, (0, 0)); comp.paste(cur, (w + 20, 0))
        comp.resize((comp.width // 2, comp.height // 2), Image.LANCZOS).save(
            os.path.join(OUT, f'{r["id"]}_comparacion.jpg'), quality=82)

if __name__ == "__main__":
    main(sys.argv[1:] or None)
