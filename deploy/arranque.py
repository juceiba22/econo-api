"""
Arranque del portal en el servidor (Fly.io).

1. Si el volumen /data no tiene las bases de la versión indicada, baja el ZIP de la release de GitHub, verifica su
   sha256 y extrae solo portal.sqlite y observatorio.sqlite. Si ya están, no descarga nada.
2. Levanta uvicorn en 0.0.0.0:$PORT.

Variables: DATOS_URL, DATOS_SHA256, DATA_DIR (defecto /data), PORT (defecto 8080).
Para publicar bases nuevas: subir otro ZIP a una release y cambiar DATOS_URL y DATOS_SHA256 en fly.toml.
"""

import hashlib
import os
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path

DATA = Path(os.environ.get("DATA_DIR", "/data"))
URL = os.environ["DATOS_URL"]
SHA = os.environ["DATOS_SHA256"].lower()
BASES = ("portal.sqlite", "observatorio.sqlite")
MARCA = DATA / ".version_bases"


def log(t: str) -> None:
    print(f"[arranque] {t}", flush=True)


def preparar() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    if MARCA.exists() and MARCA.read_text().strip() == SHA and all((DATA / b).exists() for b in BASES):
        log("bases al día, sin descarga")
        return
    zip_tmp = DATA / "bases.zip.tmp"
    log(f"descargando bases ({URL.rsplit('/', 1)[-1]})")
    h = hashlib.sha256()
    with urllib.request.urlopen(URL, timeout=120) as r, open(zip_tmp, "wb") as f:
        while bloque := r.read(1 << 20):
            h.update(bloque)
            f.write(bloque)
    if h.hexdigest() != SHA:
        zip_tmp.unlink(missing_ok=True)
        sys.exit("[arranque] el sha256 del ZIP no coincide: no se usan esas bases")
    log("sha256 verificado, extrayendo")
    with zipfile.ZipFile(zip_tmp) as z:
        for nombre in BASES:                       # solo los nombres esperados (sin rutas del ZIP)
            destino = DATA / f"{nombre}.nuevo"
            with z.open(nombre) as src, open(destino, "wb") as dst:
                shutil.copyfileobj(src, dst, 1 << 20)
    for nombre in BASES:
        (DATA / f"{nombre}.nuevo").replace(DATA / nombre)
    zip_tmp.unlink()
    MARCA.write_text(SHA)
    log("bases listas")


if __name__ == "__main__":
    preparar()
    os.execvp("uvicorn", ["uvicorn", "portal.app:app", "--host", "0.0.0.0", "--port", os.environ.get("PORT", "8080"),
                          "--proxy-headers", "--forwarded-allow-ips", "*"])
