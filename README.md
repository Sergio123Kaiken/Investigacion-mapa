# ¿Los Mall Plaza mejoran su barrio?

Investigación sobre los **17 Mall Plaza de Chile** (la cadena no tiene 30), con foco en los 9 de regiones. Para cada mall se reunió el año de apertura, imágenes satelitales del entorno (2014 y 2026) y tres mediciones del barrio, para probar la hipótesis de que los malls son agentes potenciadores de su barrio.

**Versión web pública:** https://raw.githack.com/Sergio123Kaiken/Investigacion-mapa/ccr-28af53ad-1jmech/index.html (portada con los dos informes: `index.html`, `informe-mall-plaza.html`, `informe-concepcion.html`, generados con `scripts/generar_web.py`).

## Respuesta corta

No hay evidencia de que los Mall Plaza con más años tengan, en general, mejores barrios.

- Los 6 malls de los 90 muestran una ventaja de **+7,0 pp** de hogares ABC1+C2 en su barrio frente a la ciudad cercana; en los abiertos desde 2002 la ventaja es ~0. La diferencia viene de Santiago (Vespucio, Oeste) y no es estadísticamente sólida (Spearman ρ = +0,30; p = 0,25; n = 17).
- **En regiones no hay patrón por antigüedad** (ρ = +0,05; p = 0,91; n = 9). 7 de los 9 malls regionales se instalaron en el centro de la ciudad o junto a él: se sumaron a barrios que ya existían.
- Medido en el tiempo (superficie construida GHSL 1975–2020), algunos barrios de periferia crecieron más que su ciudad (Tobalaba, Oeste, Norte, Sur, Iquique), pero en Tobalaba e Iquique ya crecían más rápido antes de la apertura, y en Oeste y Sur lo nuevo son en buena parte bodegas. Ajustado por años transcurridos no hay relación (ρ = +0,04; p = 0,89; n = 15).
- Los mejores entornos son los de malls **recientes** (Egaña 2013, Los Dominicos 2017), ubicados en barrios que ya eran de altos ingresos: la ubicación elegida pesa más que los años.

## Los 17 malls

| Mall | Ciudad | Apertura | Ventaja ABC1+C2 barrio vs ciudad (pp) | Construcción adicional desde apertura (pp) | Lectura visual (1–5) |
|---|---|---|---|---|---|
| Trébol | Gran Concepción | 1995 | +2,5 | −3,6 | 3 |
| La Serena | La Serena | 1998 | −0,6 | +0,9 | 3 |
| Iquique (ex Las Américas) | Iquique | 1999 | +10,6 | +10,9 | 4 |
| Calama (ex Mall Calama) | Calama | 2002 | −3,7 | −1,2 | 2 |
| Los Ángeles | Los Ángeles | 2003 | −4,6 | −1,6 | 3 |
| Antofagasta | Antofagasta | 2006 | +27,2 | +1,7 | 3 |
| Premium Outlets Concepción (ex Mirador Biobío) | Gran Concepción | 2012 | −10,4 | 0,0 | 3 |
| Copiapó | Copiapó | 2014 | +4,5 | +1,0 | 3 |
| Arica | Arica | 2018 | +2,1 | s/d | 3 |
| Vespucio | Santiago (La Florida) | 1990 | +15,0 | −1,2 | 4 |
| Oeste | Santiago (Cerrillos) | 1994 | +27,0 | +6,5 | 2 |
| Tobalaba | Santiago (Puente Alto) | 1998 | −12,5 | +8,5 | 2 |
| Norte | Santiago (Huechuraba) | 2003 | +7,2 | +3,2 | 2 |
| Alameda | Santiago (Estación Central) | 2008 | −6,6 | +0,9 | 3 |
| Sur | Santiago (San Bernardo) | 2008 | −20,5 | +2,8 | 2 |
| Egaña | Santiago (La Reina) | 2013 | +17,0 | −0,4 | 5 |
| Los Dominicos | Santiago (Las Condes) | 2017 | −14,4 | s/d | 5 |

Barrio = anillo de 300 m a 1 km del mall; ciudad cercana = anillo de 1,5 a 3 km.

## Método

1. **Listado y años de apertura**: ficha de Mallplaza en Wikipedia. Ubicaciones geocodificadas con OpenStreetMap/Nominatim (`data/malls.csv`).
2. **Imágenes**: Esri World Imagery (actual) y Esri Wayback feb-2014, zoom 16, ~2,8 km de lado, con el círculo de 1 km (`imagenes/<id>_actual.jpg`, `<id>_2014.jpg`, `<id>_comparacion.jpg`). Google Maps no permite descargar imágenes sin API de pago.
3. **Nivel socioeconómico (Censo 2017)**: ISMT y grupos socioeconómicos por zona censal urbana del Observatorio de Ciudades UC, promediados por superficie en cada anillo (`data/ismt_2017.csv`).
4. **Crecimiento construido 1975–2020**: GHSL R2023A (JRC, Comisión Europea), superficie construida cada 5 años, ~90 m; mar y ríos descontados con la máscara de agua de Sentinel-2 (`data/ghsl_series.csv`, `data/ndvi_2025.csv`).
5. **Lectura visual**: puntaje 1–5 asignado por el analista a la imagen actual (`data/evaluacion_visual.csv`).
6. **Estadística**: correlación de Spearman entre años de funcionamiento y cada indicador, con valor p por permutación (`data/correlaciones.json`).

## Límites

- 17 casos: solo un efecto grande sería detectable.
- El Censo 2017 es una foto; no permite ver el antes y el después del nivel socioeconómico de cada barrio.
- GHSL interpola entre años con imagen Landsat, casi no capta cambios posteriores a 2015 y subestima lo construido en el norte en los 70-80.
- No se usaron precios de suelo o vivienda: el Visor Inmobiliario de Propiteq respondió que la suscripción no está activa. Con esos datos se podría repetir la prueba de cambio en el tiempo con valores de mercado.
- La lectura visual es subjetiva.

## Reproducir

```bash
pip install requests pillow numpy pandas rasterio shapely
python3 scripts/descargar_imagenes.py     # imágenes satelitales
python3 scripts/ismt_censo2017.py         # Censo 2017 / ISMT por anillo
python3 scripts/ndvi_sentinel.py          # vegetación y máscara de agua (Sentinel-2)
python3 scripts/ghsl_series.py            # serie GHSL 1975-2020 (descarga ~700 MB, se borra al procesar)
python3 scripts/analizar.py               # indicadores y correlaciones
python3 scripts/generar_reporte.py        # reporte.html
```

## Profundización: Mallplaza Concepción (ex Mirador Biobío)

[`concepcion.html`](concepcion.html) analiza si el entorno del Mallplaza Premium Outlets Concepción seguirá mejorando: serie de imágenes 2014–2026, Censo 2017 vs 2024 por manzana, zonificación del Plan Seccional Ribera Norte, suelo disponible y proyectos en curso. Datos en `concepcion/data/`, imágenes en `concepcion/imagenes/`.

```bash
python3 scripts/concepcion_imagenes.py   # serie Esri Wayback 2014/2018/2022/2026
python3 scripts/concepcion_censo.py      # manzanas Censo 2017 y 2024 alrededor del mall
python3 scripts/concepcion_analisis.py   # indicadores por anillo y comuna
python3 scripts/concepcion_mapas.py      # zonificación, suelo disponible, escolaridad
python3 scripts/concepcion_sectores.py   # lado río vs lado centro de la línea férrea
python3 scripts/generar_concepcion.py    # concepcion.html
```
