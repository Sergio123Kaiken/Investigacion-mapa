"""Genera versiones web independientes (con <!doctype>, <head> y navegacion) de los dos informes,
mas una portada index.html, para compartir publicamente desde el repositorio.
Salidas: index.html, informe-mall-plaza.html, informe-concepcion.html (raiz del repo)."""
import os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

HEAD_BASE = """<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<style>*,*::before,*::after{box-sizing:border-box}body{margin:0}img{max-width:100%}[hidden]{display:none!important}
.sitenav{max-width:1040px;margin:0 auto;padding:14px 0 0;display:flex;flex-wrap:wrap;gap:8px 18px;font-family:"IBM Plex Mono",ui-monospace,Menlo,Consolas,monospace;font-size:.82rem}
.sitenav a{color:var(--ink-2);text-decoration:none;border-bottom:1px solid var(--ring)}.sitenav a[aria-current]{color:var(--ink);font-weight:500;border-bottom-width:2px}</style>
"""

def nav(actual):
    items = [("index.html", "Inicio"), ("informe-mall-plaza.html", "Los 17 Mall Plaza"), ("informe-concepcion.html", "Profundización: Concepción")]
    links = "".join(f'<a href="{h}"{" aria-current=\"page\"" if h == actual else ""}>{t}</a>' for h, t in items)
    return f'<nav class="sitenav" aria-label="Informes">{links}</nav>'

def wrap(fragment, actual):
    i = fragment.index('<div class="wrap">')
    head, body = fragment[:i], fragment[i:]
    return HEAD_BASE + head + "</head>\n<body>\n" + nav(actual) + "\n" + body + "\n</body>\n</html>\n"

INDEX = """<title>Mall Plaza y sus barrios</title>
<meta name="description" content="Investigación sobre si los Mall Plaza de Chile mejoran su barrio, con profundización en Concepción.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@500;700;800&family=Source+Serif+4:opsz,wght@8..60,400;8..60,600&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>
:root { --paper:#f6f7f5; --panel:#ffffff; --ink:#18242a; --ink-2:#4b5a60; --ink-3:#6e7b80; --rule:#d9dedc; --ring:#b8860b;
  --f-display:"Archivo","Helvetica Neue",Arial,sans-serif; --f-body:"Source Serif 4",Georgia,serif; --f-data:"IBM Plex Mono",ui-monospace,Menlo,monospace; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --paper:#151a1c; --panel:#1d2427; --ink:#e8ecea; --ink-2:#b7c1c3; --ink-3:#8c9799; --rule:#2f383b; --ring:#e0b54a; color-scheme:dark } }
:root[data-theme="dark"] { --paper:#151a1c; --panel:#1d2427; --ink:#e8ecea; --ink-2:#b7c1c3; --ink-3:#8c9799; --rule:#2f383b; --ring:#e0b54a; color-scheme:dark }
body { background:var(--paper); color:var(--ink); font-family:var(--f-body); font-size:17px; line-height:1.55;
  padding-left:max(16px, env(safe-area-inset-left, 0px)); padding-right:max(16px, env(safe-area-inset-right, 0px)); }
.wrap { max-width:1040px; margin:0 auto; padding-block:40px 64px; display:grid; gap:36px; }
.eyebrow { font-family:var(--f-data); font-size:.78rem; letter-spacing:.08em; text-transform:uppercase; color:var(--ink-3); }
h1, h2 { font-family:var(--f-display); margin:0; line-height:1.15; text-wrap:balance; letter-spacing:-.01em; }
h1 { font-size:clamp(2rem,5vw,3rem); font-weight:800; } h2 { font-size:1.35rem; font-weight:700; }
p { margin:0; } .lede { font-size:1.2rem; color:var(--ink-2); max-width:62ch; }
header { display:grid; gap:16px; padding-bottom:26px; border-bottom:2px solid var(--ink); }
.cards { display:grid; grid-template-columns:repeat(auto-fit, minmax(min(100%, 420px), 1fr)); gap:22px; }
a.card { display:grid; grid-template-rows:auto 1fr; background:var(--panel); border:1px solid var(--rule); border-radius:4px; overflow:hidden; color:inherit; text-decoration:none; }
a.card:hover, a.card:focus-visible { border-color:var(--ring); outline:none; }
a.card img { width:100%; aspect-ratio:2/1; object-fit:cover; display:block; background:var(--rule); }
.card .body { padding:16px 18px 20px; display:grid; gap:10px; align-content:start; }
.card p { color:var(--ink-2); font-size:.97rem; }
.go { font-family:var(--f-data); font-size:.85rem; color:var(--ink); border-bottom:1px solid var(--ring); justify-self:start; }
footer { font-size:.86rem; color:var(--ink-3); border-top:1px solid var(--rule); padding-top:16px; }
</style>
<div class="wrap">
  <header>
    <span class="eyebrow">Investigación urbana · Chile · noviembre 2026</span>
    <h1>Mall Plaza y sus barrios</h1>
    <p class="lede">¿Los Mall Plaza mejoran el barrio que los rodea? Dos informes con imágenes satelitales, censos y datos de crecimiento urbano.</p>
  </header>
  <div class="cards">
    <a class="card" href="informe-mall-plaza.html">
      <img src="imagenes/vespucio_comparacion.jpg" alt="Imagen satelital del entorno de Mallplaza Vespucio en 2014 y 2026" loading="lazy">
      <div class="body"><span class="eyebrow">Informe 1</span><h2>¿Los Mall Plaza mejoran su barrio?</h2>
      <p>Los 17 Mall Plaza de Chile, con foco en regiones: año de apertura, imágenes 2014 y 2026, nivel socioeconómico (Censo 2017) y crecimiento construido 1975–2020.</p><span class="go">Abrir informe</span></div>
    </a>
    <a class="card" href="informe-concepcion.html">
      <img src="concepcion/imagenes/serie_2014_2026.jpg" alt="Serie de imágenes satelitales de la Ribera Norte de Concepción entre 2014 y 2026" loading="lazy">
      <div class="body"><span class="eyebrow">Informe 2</span><h2>¿Seguirá mejorando el entorno del Mallplaza de Concepción?</h2>
      <p>Ribera Norte del Biobío: censos 2017 y 2024 por manzana, la línea férrea como frontera, zonificación, suelo disponible y proyectos en curso.</p><span class="go">Abrir informe</span></div>
    </a>
  </div>
  <footer>Fuentes y método en cada informe. Datos y código: github.com/Sergio123Kaiken/Investigacion-mapa</footer>
</div>
"""

if __name__ == "__main__":
    for src, dst in [("reporte.html", "informe-mall-plaza.html"), ("concepcion.html", "informe-concepcion.html")]:
        frag = open(os.path.join(ROOT, src), encoding="utf-8").read()
        frag = frag.replace('<meta name="claude:viewport-fit-sides" content="cover">\n', "")
        open(os.path.join(ROOT, dst), "w", encoding="utf-8").write(wrap(frag, dst))
    idx = INDEX.replace('<div class="wrap">', '<div class="wrap">', 1)
    i = idx.index('<div class="wrap">')
    html = HEAD_BASE + idx[:i] + "</head>\n<body>\n" + nav("index.html") + "\n" + idx[i:] + "</body>\n</html>\n"
    open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8").write(html)
    print("ok")
