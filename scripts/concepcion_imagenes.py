"""Serie de imagenes Esri Wayback (zoom 17) del entorno del Mallplaza de Concepcion: 2014, 2018, 2022, 2026."""
import os, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import descargar_imagenes as di

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "concepcion", "imagenes")
LAT, LON = -36.83050, -73.06350
WB = "https://wayback.maptiles.arcgis.com/arcgis/rest/services/World_Imagery/WMTS/1.0.0/default028mm/MapServer/tile/{k}/{{z}}/{{y}}/{{x}}"
VERSIONES = [("2014", "10", "feb-2014"), ("2018", "18820", "oct-2018"), ("2022", "44710", "jun-2022"), ("2026", "32246", "jun-2026")]
di.Z = 17
di.HALF = 800

def ring(img, r_m):
    d = ImageDraw.Draw(img); r = r_m / di.m_per_px(LAT, di.Z); c = di.HALF
    d.ellipse((c - r, c - r, c + r, c + r), outline=(255, 214, 0), width=4)

if __name__ == "__main__":
    tiles = []
    for anio, k, etiqueta in VERSIONES:
        img = di.mosaic(WB.format(k=k), LAT, LON)
        ring(img, 500)
        img = di.annotate(img, LAT, f"Ribera Norte, Concepcion - {anio}", f"Archivo Esri Wayback {etiqueta} - circulo = 500 m del mall")
        img.save(os.path.join(OUT, f"serie_{anio}.jpg"), quality=82)
        tiles.append(img)
        print("ok", anio, flush=True)
    w = tiles[0].width; g = Image.new("RGB", (2 * w + 16, 2 * w + 16), "white")
    for i, t in enumerate(tiles):
        g.paste(t, ((i % 2) * (w + 16), (i // 2) * (w + 16)))
    g.resize((g.width // 2, g.height // 2), Image.LANCZOS).save(os.path.join(OUT, "serie_2014_2026.jpg"), quality=82)
