#!/usr/bin/env python3
"""Descarga el Marco Geoestadístico Integrado 2026 del INEGI y genera capas ligeras.

Fuente oficial (ficha): https://www.inegi.org.mx/app/biblioteca/ficha.html?upc=794551207543
Archivo: mg_2026_integrado.zip (252,072,636 bytes; SHA-256 verificado en README).

Uso:
    pip install geopandas requests
    python scripts/descargar_y_procesar.py [--zip ruta/al/mg_2026_integrado.zip]

Sin --zip descarga el original a ./descargas/ (por rangos HTTP, porque el
servidor del INEGI a veces responde una página HTML a descargas completas).
Genera en ./data/: estados.geojson, municipios.geojson,
localidades.geojson (centroides de localidades amanzanadas) y
localidades_rurales_puntos_*.csv (puntos de localidades rurales).

Las geometrías se simplifican (estados 1,000 m, municipios 500 m, en la
proyección original EPSG:6372) y se reproyectan a WGS84 (EPSG:4326) con
coordenadas redondeadas a 5 decimales. Son capas de referencia para
visualización y cruces por clave, no cartografía oficial de precisión.
"""
import argparse
import csv
import hashlib
import json
import time
import zipfile
from pathlib import Path

import geopandas as gpd
import requests
from shapely.geometry import mapping

URL = (
    "https://www.inegi.org.mx/contenidos/productos/prod_serv/contenidos/"
    "espanol/bvinegi/productos/geografia/marcogeo/794551207543/"
    "mg_2026_integrado.zip"
)
TOTAL = 252_072_636
SHA256 = "9e89459736797307e45cbc597ce642fea93b01df6e558773e741cfad9fcd049d"
ROOT = Path(__file__).resolve().parent.parent


def descargar(destino: Path) -> None:
    """Descarga por rangos con reintentos y verifica el SHA-256."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    chunk = 4 << 20
    pos = destino.stat().st_size if destino.exists() else 0
    pos = (pos // chunk) * chunk
    with open(destino, "r+b" if destino.exists() else "w+b") as f:
        f.truncate(pos)
        f.seek(pos)
        while pos < TOTAL:
            end = min(pos + chunk - 1, TOTAL - 1)
            for _ in range(10):
                try:
                    r = requests.get(
                        URL, headers={"Range": f"bytes={pos}-{end}"}, timeout=180
                    )
                    if r.status_code == 206 and len(r.content) == end - pos + 1:
                        break
                except requests.RequestException:
                    pass
                time.sleep(5)
            else:
                raise SystemExit(f"Descarga falló en el byte {pos}")
            f.write(r.content)
            pos = end + 1
            print(f"\r{pos / TOTAL:.0%}", end="", flush=True)
    print()
    digest = hashlib.sha256(destino.read_bytes()).hexdigest()
    if digest != SHA256:
        raise SystemExit(f"SHA-256 no coincide: {digest}")


def redondear(obj, dec=5):
    if isinstance(obj, float):
        return round(obj, dec)
    if isinstance(obj, (list, tuple)):
        return [redondear(x, dec) for x in obj]
    return obj


def escribir_geojson(gdf, ruta: Path, props: dict) -> None:
    feats = []
    for _, row in gdf.iterrows():
        feats.append(
            {
                "type": "Feature",
                "properties": {k: row[v] for k, v in props.items()},
                "geometry": redondear(mapping(row.geometry)),
            }
        )
    ruta.write_text(
        json.dumps(
            {"type": "FeatureCollection", "features": feats},
            ensure_ascii=False,
            separators=(",", ":"),
        ),
        encoding="utf-8",
    )
    print(ruta.name, len(feats), f"{ruta.stat().st_size / 1e6:.2f} MB")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", type=Path, default=ROOT / "descargas" / "mg_2026_integrado.zip")
    args = ap.parse_args()
    if not args.zip.exists() or args.zip.stat().st_size != TOTAL:
        descargar(args.zip)

    raw = ROOT / "descargas" / "raw"
    with zipfile.ZipFile(args.zip) as z:
        for capa in ("00ent", "00mun", "00l", "00lpr"):
            for ext in ("shp", "shx", "dbf", "prj", "cpg"):
                z.extract(f"conjunto_de_datos/{capa}.{ext}", raw)
    datos = raw / "conjunto_de_datos"
    salida = ROOT / "data"
    salida.mkdir(exist_ok=True)

    ent = gpd.read_file(datos / "00ent.shp").sort_values("CVEGEO")
    ent["geometry"] = ent.geometry.simplify(1000, preserve_topology=True)
    escribir_geojson(
        ent.to_crs(4326), salida / "estados.geojson",
        {"cvegeo": "CVEGEO", "cve_ent": "CVE_ENT", "nomgeo": "NOMGEO"},
    )

    mun = gpd.read_file(datos / "00mun.shp").sort_values("CVEGEO")
    mun["geometry"] = mun.geometry.simplify(500, preserve_topology=True)
    escribir_geojson(
        mun.to_crs(4326), salida / "municipios.geojson",
        {"cvegeo": "CVEGEO", "cve_ent": "CVE_ENT", "cve_mun": "CVE_MUN", "nomgeo": "NOMGEO"},
    )

    loc = gpd.read_file(datos / "00l.shp").sort_values("CVEGEO")
    loc["geometry"] = loc.geometry.centroid
    escribir_geojson(
        loc.to_crs(4326), salida / "localidades.geojson",
        {"cvegeo": "CVEGEO", "cve_ent": "CVE_ENT", "cve_mun": "CVE_MUN",
         "cve_loc": "CVE_LOC", "nomgeo": "NOMGEO", "ambito": "AMBITO"},
    )

    rur = gpd.read_file(datos / "00lpr.shp").sort_values("CVEGEO").to_crs(4326)
    for sufijo, mitad in (("01_16", rur[rur.CVE_ENT <= "16"]), ("17_32", rur[rur.CVE_ENT > "16"])):
        ruta = salida / f"localidades_rurales_puntos_{sufijo}.csv"
        with open(ruta, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["cvegeo", "nomgeo", "lon", "lat"])
            for _, row in mitad.iterrows():
                w.writerow([row.CVEGEO, row.NOMGEO,
                            f"{row.geometry.x:.5f}", f"{row.geometry.y:.5f}"])
        print(ruta.name, len(mitad), f"{ruta.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
