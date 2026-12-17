# AgroWatts Geo Data — Marco Geoestadístico 2026 (capas ligeras)

Capas geográficas ligeras de México para AgroWatts y AMAYAD, derivadas del
**Marco Geoestadístico 2026** del INEGI: estados, municipios y localidades
con sus claves geoestadísticas oficiales, listas para cargar en web, GIS o
para cruzar polígonos de proyectos (leads, pilotos agrivoltaicos) con datos
del INEGI por clave.

## Fuente

- INEGI, *Marco Geoestadístico 2026*, ficha oficial:
  https://www.inegi.org.mx/app/biblioteca/ficha.html?upc=794551207543
- Archivo original: `mg_2026_integrado.zip` (Marco Geoestadístico Integrado
  2026), 252,072,636 bytes, descargado el 16 de diciembre de 2026 de
  https://www.inegi.org.mx/contenidos/productos/prod_serv/contenidos/espanol/bvinegi/productos/geografia/marcogeo/794551207543/mg_2026_integrado.zip
- SHA-256 del zip original:
  `9e89459736797307e45cbc597ce642fea93b01df6e558773e741cfad9fcd049d`
- Cobertura temporal del producto: 2025-11-28 a 2026-05-29. Proyección
  original: Cónica Conforme de Lambert (EPSG:6372), ITRF2008/GRS80.

El archivo original (252 MB) **no** está en este repositorio; se descarga
del INEGI con el script incluido. Los datos son del INEGI y se usan bajo
sus Términos de Libre Uso de la Información, con la atribución
correspondiente: Instituto Nacional de Estadística y Geografía (INEGI),
Marco Geoestadístico 2026. Las delimitaciones geoestadísticas sirven para
referenciar información de censos y encuestas; no son la división
político-administrativa oficial del país.

## Capas

Todas en WGS84 (EPSG:4326), coordenadas redondeadas a 5 decimales.

| Archivo | Contenido | Registros | Tamaño |
|---|---|---:|---:|
| `data/estados.geojson` | Polígonos de las 32 entidades (AGEE), simplificados a 1,000 m | 32 | 0.44 MB |
| `data/municipios.geojson` | Polígonos municipales (AGEM), simplificados a 500 m | 2,478 | 5.12 MB |
| `data/localidades.geojson` | Centroides de localidades urbanas y rurales amanzanadas | 51,848 | 11.95 MB |
| `data/localidades_rurales_puntos_01_16.csv` | Puntos de localidades rurales, entidades 01–16 | 154,134 | 7.22 MB |
| `data/localidades_rurales_puntos_17_32.csv` | Puntos de localidades rurales, entidades 17–32 | 137,623 | 6.37 MB |

### Campos

- `estados.geojson`: `cvegeo` (= `cve_ent`, 2 dígitos), `nomgeo`.
- `municipios.geojson`: `cvegeo` (5 dígitos), `cve_ent`, `cve_mun`, `nomgeo`.
- `localidades.geojson`: `cvegeo` (9 dígitos), `cve_ent`, `cve_mun`,
  `cve_loc`, `nomgeo`, `ambito` (Urbano/Rural). La geometría es el
  centroide del polígono original de la localidad amanzanada.
- CSV rurales: `cvegeo` (9 dígitos), `nomgeo`, `lon`, `lat`. La clave de
  entidad y municipio se obtiene de los primeros 2 y 5 dígitos de `cvegeo`.

### Qué se simplificó o se dejó fuera

- Geometrías de estados y municipios simplificadas (1,000 m y 500 m) para
  visualización y cruces por clave; en bordes puede diferir del trazo
  oficial. Para trabajo de precisión, usar el shapefile original del INEGI.
- Localidades amanzanadas como centroides, no polígonos.
- No se incluyó la capa AGEB (00a) del integrado; el script puede
  extenderse si se necesita.

## Reproducir

```bash
pip install geopandas requests
python scripts/descargar_y_procesar.py
```

Descarga el zip original del INEGI a `descargas/` (por rangos HTTP, con
verificación SHA-256), extrae las capas 00ent, 00mun, 00l y 00lpr, y
regenera todo `data/`. Si ya tienes el zip:
`python scripts/descargar_y_procesar.py --zip ruta/mg_2026_integrado.zip`.

## Uso previsto

- AgroWatts Studio: capa base nacional y ubicación automática de polígonos
  de leads en su municipio/localidad por clave INEGI.
- AMAYAD: propuestas a gobierno y financiadores en municipios y
  localidades oficiales, cruces con Censo Agropecuario y otros datos INEGI.
- Selección de sitios agrivoltaicos y zonas de generación distribuida por
  municipio, cruzando después radiación, uso de suelo y red eléctrica
  (capas que este producto no trae).

## Nota sobre archivos divididos en el repo
Por límites de tamaño de subida, en GitHub las localidades van en `data/localidades_parte1de3.geojson` a `parte3de3` (51,848 centroides en total) y los puntos rurales en cuatro CSV `*_parte1de2.csv` / `*_parte2de2.csv` (291,757 puntos en total). El script regenera las capas completas sin dividir.
