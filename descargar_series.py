"""
Descarga series económicas de Argentina desde todas las APIs públicas y gratuitas
(sin token):

  bcra            BCRA - Estadísticas monetarias v4.0 (~4.000 variables)
  bcra_cambiario  BCRA - Estadísticas cambiarias v1.0 (cotizaciones de todas las monedas)
  datos_ar        Datos Argentina - Series de Tiempo (volcado completo, ~20.000 series de INDEC,
                  Economía, Producción, etc.)
  argentinadatos  ArgentinaDatos (no oficial) - dólares, inflación, riesgo país, UVA, tasas, FCI
  banco_mundial   Banco Mundial - WDI, todos los indicadores de Argentina
  fmi             FMI - DataMapper (WEO y otros), todos los indicadores de Argentina
                  (hoy el FMI responde 403 a clientes automatizados; si pasa, se saltea)
  indec_csv       INDEC - IPC por región y apertura (CSV público, sin token)
  indec_api       INDEC - API oficial (api.indec.gob.ar): IPC, EMAE, salarios, IPI, ICC,
                  precios mayoristas, canastas, pobreza, mercado de trabajo, comercio exterior,
                  población. REQUIERE TOKEN: poner INDEC_TOKEN=... en el archivo .env
  planillas       Planillas oficiales que no están en ninguna API: BCRA tipo de cambio real
                  multilateral (ITCRMSerie.xlsx) e INDEC oferta y demanda globales / PBI trimestral
                  (sh_oferta_demanda, se busca la publicación más reciente)
  regionales      Archivos sectoriales para el Observatorio de Economías Regionales → datos/fuentes_regionales/:
                  MECON (datasets por cadena), OEDE (empleo por rama), Agricultura e INV (catálogo CKAN),
                  INDEC (origen provincial de las exportaciones) y Mercado Central. Los enlaces se leen de la
                  página de cada organismo; después correr construir_observatorio.py

Uso:
  python descargar_series.py                       # todas las fuentes
  python descargar_series.py --fuentes bcra fmi    # solo algunas
  python descargar_series.py --forzar              # re-descarga todo, aunque sea reciente

Es reanudable: saltea lo descargado hace menos de --max-horas (12 por defecto), así que si se
corta se vuelve a correr y sigue, y si se corre al día siguiente actualiza todo.
Las fuentes con token (Presupuesto Abierto, UN Comtrade, FRED) quedan para una segunda etapa.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests

USER_AGENT = "descarga-series-economia-ar/1.0"
TIMEOUT = 120

session = requests.Session()
session.headers["User-Agent"] = USER_AGENT


# --------------------------------------------------------------------------- utilidades

def log(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def get(url: str, params: dict | None = None, intentos: int = 5, stream: bool = False) -> requests.Response:
    """GET con reintentos y espera exponencial ante errores de red, 429 y 5xx."""
    espera = 2.0
    for intento in range(1, intentos + 1):
        try:
            r = session.get(url, params=params, timeout=TIMEOUT, stream=stream)
            if r.status_code == 429 or r.status_code >= 500:
                raise requests.HTTPError(f"HTTP {r.status_code}", response=r)
            r.encoding = "utf-8"
            return r
        except (requests.ConnectionError, requests.Timeout, requests.HTTPError) as e:
            if intento == intentos:
                raise
            log(f"  reintento {intento}/{intentos - 1} ({e}) {url}")
            time.sleep(espera)
            espera *= 2
    raise RuntimeError("inalcanzable")


def get_json(url: str, params: dict | None = None):
    r = get(url, params)
    r.raise_for_status()
    return r.json()


def escribir_csv(ruta: Path, filas: list[dict], columnas: list[str] | None = None) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    if columnas is None:
        columnas = []
        for f in filas:
            for k in f:
                if k not in columnas:
                    columnas.append(k)
    tmp = ruta.with_suffix(ruta.suffix + ".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=columnas, extrasaction="ignore")
        w.writeheader()
        for f in filas:
            w.writerow({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v)
                        for k, v in f.items()})
    tmp.replace(ruta)  # escritura atómica: nunca queda un CSV a medias


def descargar_archivo(url: str, destino: Path) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(destino.suffix + ".tmp")
    with get(url, stream=True) as r:
        r.raise_for_status()
        with tmp.open("wb") as fh:
            for chunk in r.iter_content(1 << 20):
                fh.write(chunk)
    tmp.replace(destino)


MAX_HORAS = 12.0  # lo descargado hace menos que esto se considera vigente (se ajusta con --max-horas)


def ya_existe(ruta: Path, forzar: bool) -> bool:
    """True si el archivo existe y es reciente: se saltea. Si es viejo, se vuelve a bajar (actualización)."""
    if forzar or not ruta.exists():
        return False
    return (time.time() - ruta.stat().st_mtime) < MAX_HORAS * 3600


# --------------------------------------------------------------------------- BCRA monetarias

BCRA_MON = "https://api.bcra.gob.ar/estadisticas/v4.0/monetarias"
BCRA_LIMITE = 3000  # máximo que acepta la API por página


def bcra_paginar(url: str, params: dict | None = None) -> list:
    """Recorre todas las páginas de un endpoint BCRA (offset/limit)."""
    params = dict(params or {})
    resultados, offset = [], 0
    while True:
        d = get_json(url, {**params, "limit": BCRA_LIMITE, "offset": offset})
        pagina = d.get("results") or []
        resultados.extend(pagina)
        total = (d.get("metadata") or {}).get("resultset", {}).get("count", 0)
        offset += BCRA_LIMITE
        if not pagina or offset >= total:
            return resultados


def bcra_variable(id_var: int, destino: Path) -> int:
    paginas = bcra_paginar(f"{BCRA_MON}/{id_var}")
    filas = [{"fecha": p["fecha"], "valor": p["valor"]}
             for bloque in paginas for p in bloque.get("detalle", [])]
    filas.sort(key=lambda f: f["fecha"])
    escribir_csv(destino, filas, ["fecha", "valor"])
    return len(filas)


def fuente_bcra(salida: Path, forzar: bool, hilos: int) -> None:
    base = salida / "bcra_monetarias"
    log("BCRA monetarias: leyendo catálogo de variables…")
    variables = bcra_paginar(BCRA_MON)
    escribir_csv(base / "_variables.csv", variables)
    log(f"BCRA monetarias: {len(variables)} variables")

    pendientes = [v for v in variables
                  if not ya_existe(base / "series" / f"{v['idVariable']}.csv", forzar)]
    log(f"BCRA monetarias: {len(pendientes)} por descargar ({hilos} en paralelo)")
    errores = []
    with ThreadPoolExecutor(hilos) as pool:
        futuros = {pool.submit(bcra_variable, v["idVariable"],
                               base / "series" / f"{v['idVariable']}.csv"): v for v in pendientes}
        for i, fut in enumerate(as_completed(futuros), 1):
            v = futuros[fut]
            try:
                n = fut.result()
                if i % 50 == 0 or i == len(futuros):
                    log(f"  {i}/{len(futuros)}  último: {v['idVariable']} {v['descripcion'][:50]} ({n} datos)")
            except Exception as e:  # noqa: BLE001
                errores.append({"idVariable": v["idVariable"], "error": str(e)})
    if errores:
        escribir_csv(base / "_errores.csv", errores)
        log(f"BCRA monetarias: {len(errores)} variables con error (ver _errores.csv; re-ejecutar para reintentar)")


# --------------------------------------------------------------------------- BCRA cambiarias

BCRA_CAMB = "https://api.bcra.gob.ar/estadisticascambiarias/v1.0"


def fuente_bcra_cambiario(salida: Path, forzar: bool, hilos: int) -> None:
    base = salida / "bcra_cambiarias"
    divisas = list({m["codigo"]: m for m in get_json(f"{BCRA_CAMB}/Maestros/Divisas")["results"]}.values())
    escribir_csv(base / "_divisas.csv", divisas)
    log(f"BCRA cambiarias: {len(divisas)} monedas")
    hoy = time.strftime("%Y-%m-%d")

    def una(moneda: dict) -> int:
        cod = moneda["codigo"]
        datos = []
        offset = 0
        while True:  # esta API pagina de a 1000
            d = get_json(f"{BCRA_CAMB}/Cotizaciones/{cod}",
                         {"fechadesde": "1992-01-02", "fechahasta": hoy, "limit": 1000, "offset": offset})
            pagina = d.get("results") or []
            datos.extend(pagina)
            total = (d.get("metadata") or {}).get("resultset", {}).get("count", 0)
            offset += 1000
            if not pagina or offset >= total:
                break
        filas = [{"fecha": b["fecha"], "tipoCotizacion": x.get("tipoCotizacion"), "tipoPase": x.get("tipoPase")}
                 for b in datos for x in b.get("detalle", [])]
        filas.sort(key=lambda f: f["fecha"])
        escribir_csv(base / "series" / f"{cod}.csv", filas, ["fecha", "tipoCotizacion", "tipoPase"])
        return len(filas)

    pendientes = [m for m in divisas if not ya_existe(base / "series" / f"{m['codigo']}.csv", forzar)]
    with ThreadPoolExecutor(hilos) as pool:
        futuros = {pool.submit(una, m): m for m in pendientes}
        for fut in as_completed(futuros):
            m = futuros[fut]
            try:
                log(f"  {m['codigo']} {m['denominacion']}: {fut.result()} datos")
            except Exception as e:  # noqa: BLE001
                log(f"  ERROR {m['codigo']}: {e}")


# --------------------------------------------------------------------------- Datos Argentina

# Primero la API viva (datos al día). El volcado de infra.datos.gob.ar es respaldo: está congelado en 2019.
DATOS_AR_DUMPS = {
    "series-tiempo-csv.zip": [
        "https://apis.datos.gob.ar/series/api/dump/series-tiempo-csv.zip",
        "https://infra.datos.gob.ar/catalog/modernizacion/dataset/1/distribution/1.1/download/series-tiempo-csv.zip",
    ],
    "series-tiempo-metadatos.csv": [
        "https://apis.datos.gob.ar/series/api/dump/series-tiempo-metadatos.csv",
        "https://infra.datos.gob.ar/catalog/modernizacion/dataset/1/distribution/1.2/download/series-tiempo-metadatos.csv",
    ],
}


def fuente_datos_ar(salida: Path, forzar: bool, hilos: int) -> None:
    base = salida / "datos_argentina"
    for nombre, urls in DATOS_AR_DUMPS.items():
        destino = base / nombre
        if ya_existe(destino, forzar):
            log(f"Datos Argentina: {nombre} ya existe, salteo")
            continue
        for url in urls:
            try:
                log(f"Datos Argentina: descargando {nombre}…")
                descargar_archivo(url, destino)
                break
            except Exception as e:  # noqa: BLE001
                log(f"  falló {url}: {e}")
        else:
            log(f"Datos Argentina: no se pudo descargar {nombre}")
            continue
        if nombre.endswith(".zip"):
            with zipfile.ZipFile(destino) as z:
                z.extractall(base)
            log(f"Datos Argentina: descomprimido en {base}")


# --------------------------------------------------------------------------- ArgentinaDatos

ARGDATOS = "https://api.argentinadatos.com/v1"
ARGDATOS_ENDPOINTS = {
    "cotizaciones_dolares": "/cotizaciones/dolares",
    "cotizaciones_otras_monedas": "/cotizaciones",
    "inflacion_mensual": "/finanzas/indices/inflacion",
    "inflacion_interanual": "/finanzas/indices/inflacionInteranual",
    "uva": "/finanzas/indices/uva",
    "riesgo_pais": "/finanzas/indices/riesgo-pais",
    "tasas_plazo_fijo": "/finanzas/tasas/plazoFijo",
    "tasas_depositos_30_dias": "/finanzas/tasas/depositos30Dias",
    "rendimientos": "/finanzas/rendimientos",
    "fci_mercado_dinero": "/finanzas/fci/mercadoDinero/ultimo",
    "fci_renta_variable": "/finanzas/fci/rentaVariable/ultimo",
    "fci_renta_fija": "/finanzas/fci/rentaFija/ultimo",
    "fci_renta_mixta": "/finanzas/fci/rentaMixta/ultimo",
    "fci_otros": "/finanzas/fci/otros/ultimo",
}


def fuente_argentinadatos(salida: Path, forzar: bool, hilos: int) -> None:
    base = salida / "argentinadatos"
    for nombre, ruta in ARGDATOS_ENDPOINTS.items():
        destino = base / f"{nombre}.csv"
        if ya_existe(destino, forzar):
            continue
        try:
            datos = get_json(ARGDATOS + ruta)
            filas = datos if isinstance(datos, list) else [datos]
            escribir_csv(destino, filas)
            log(f"ArgentinaDatos: {nombre} ({len(filas)} filas)")
        except Exception as e:  # noqa: BLE001
            log(f"ArgentinaDatos: ERROR {nombre}: {e}")


# --------------------------------------------------------------------------- Banco Mundial

def fuente_banco_mundial(salida: Path, forzar: bool, hilos: int) -> None:
    base = salida / "banco_mundial"
    destino = base / "wdi_argentina.zip"
    if ya_existe(destino, forzar):
        log("Banco Mundial: ya existe, salteo")
        return
    log("Banco Mundial: descargando todos los indicadores de Argentina…")
    descargar_archivo("https://api.worldbank.org/v2/en/country/ARG?downloadformat=csv", destino)
    with zipfile.ZipFile(destino) as z:
        z.extractall(base)
    log(f"Banco Mundial: descomprimido en {base}")


# --------------------------------------------------------------------------- FMI

FMI = "https://www.imf.org/external/datamapper/api/v1"


def fuente_fmi(salida: Path, forzar: bool, hilos: int) -> None:
    base = salida / "fmi"
    destino = base / "datamapper_argentina.csv"
    if ya_existe(destino, forzar):
        log("FMI: ya existe, salteo")
        return
    try:
        indicadores = get_json(f"{FMI}/indicators")["indicators"]
    except requests.HTTPError as e:
        if e.response is not None and e.response.status_code == 403:
            log("FMI: el servidor rechazó la descarga automatizada (403). Se saltea esta fuente.")
            return
        raise
    meta = [{"indicador": k, **{kk: vv for kk, vv in v.items()}} for k, v in indicadores.items() if k]
    escribir_csv(base / "_indicadores.csv", meta)
    log(f"FMI: {len(meta)} indicadores")

    def uno(cod: str) -> list[dict]:
        d = get_json(f"{FMI}/{cod}/ARG")
        valores = (d.get("values") or {}).get(cod, {}).get("ARG", {})
        return [{"indicador": cod, "anio": anio, "valor": v} for anio, v in valores.items()]

    filas = []
    with ThreadPoolExecutor(hilos) as pool:
        for fut in as_completed([pool.submit(uno, m["indicador"]) for m in meta]):
            try:
                filas.extend(fut.result())
            except Exception as e:  # noqa: BLE001
                log(f"  FMI error: {e}")
    filas.sort(key=lambda f: (f["indicador"], f["anio"]))
    escribir_csv(destino, filas, ["indicador", "anio", "valor"])
    log(f"FMI: {len(filas)} datos (incluye proyecciones WEO)")


# --------------------------------------------------------------------------- INDEC

INDEC_CSV = {
    "serie_ipc_divisiones.csv": "https://www.indec.gob.ar/ftp/cuadros/economia/serie_ipc_divisiones.csv",
    "serie_ipc_aperturas.csv": "https://www.indec.gob.ar/ftp/cuadros/economia/serie_ipc_aperturas.csv",
}
INDEC_API = "https://api.indec.gob.ar/v1"
INDEC_SPEC = "https://api.indec.gob.ar/api/openapi?v=2"


def fuente_indec_csv(salida: Path, forzar: bool, hilos: int) -> None:
    base = salida / "indec_csv"
    for nombre, url in INDEC_CSV.items():
        destino = base / nombre
        if ya_existe(destino, forzar):
            log(f"INDEC CSV: {nombre} vigente, salteo")
            continue
        descargar_archivo(url, destino)
        log(f"INDEC CSV: {nombre} ({destino.stat().st_size / 1e6:.1f} MB)")


def leer_env(nombre: str) -> str | None:
    """Lee una variable de entorno o, si no está, del archivo .env junto al script."""
    import os
    if os.environ.get(nombre):
        return os.environ[nombre].strip()
    env = Path(__file__).parent / ".env"
    if env.exists():
        for linea in env.read_text(encoding="utf-8").splitlines():
            k, _, v = linea.partition("=")
            if k.strip() == nombre and v.strip():
                return v.strip().strip('"').strip("'")
    return None


def indec_tablas() -> dict:
    """Descubre las tablas de la API de INDEC desde su documento OpenAPI (público)."""
    import re
    spec = get_json(INDEC_SPEC)["spec"]
    esquemas = spec.get("components", {}).get("schemas", {})
    tablas = {}
    for ruta, op in spec["paths"].items():
        get_op = op.get("get") or {}
        nombre = ruta.strip("/")
        pk = re.search(r"Clave primaria\s+Estas columnas[^:]*:\s*(.+)", get_op.get("description", ""))
        props = esquemas.get(nombre, {}).get("properties", {})
        tablas[nombre] = {
            "titulo": get_op.get("summary", nombre),
            "area": (get_op.get("tags") or [""])[0],
            "descripcion": (get_op.get("description", "").split("\n")[0])[:500],
            "pk": re.findall(r"`([^`]+)`", pk.group(1)) if pk else [],
            "columnas": {k: v.get("type") for k, v in props.items()},
        }
    return tablas


def fuente_indec_api(salida: Path, forzar: bool, hilos: int) -> None:
    token = leer_env("INDEC_TOKEN")
    if not token:
        log("INDEC API: falta el token. Registrate en https://api.indec.gob.ar/register, generá el token "
            "en tu perfil y guardalo en el archivo .env como INDEC_TOKEN=... Se saltea esta fuente.")
        return
    base = salida / "indec_api"
    base.mkdir(parents=True, exist_ok=True)
    tablas = indec_tablas()
    (base / "_tablas.json").write_text(json.dumps(tablas, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"INDEC API: {len(tablas)} tablas")
    cab = {"Authorization": f"Bearer {token}"}

    def pagina(nombre: str, orden: str, offset: int) -> tuple[list, str | None]:
        espera = 2.0
        for intento in range(5):
            r = session.get(f"{INDEC_API}/{nombre}", headers={**cab, "Prefer": "count=exact"},
                            params={"order": orden, "limit": 1000, "offset": offset}, timeout=TIMEOUT)
            if r.status_code in (401, 403):
                raise PermissionError(f"INDEC rechazó el token ({r.status_code}): revisá INDEC_TOKEN en .env")
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(espera)
                espera *= 2
                continue
            r.raise_for_status()
            r.encoding = "utf-8"
            return r.json(), r.headers.get("Content-Range")
        raise RuntimeError(f"INDEC: {nombre} offset {offset} falló tras reintentos")

    for nombre, meta in tablas.items():
        destino = base / f"{nombre}.csv"
        if ya_existe(destino, forzar):
            log(f"INDEC API: {nombre} vigente, salteo")
            continue
        orden = ",".join(meta["pk"]) if meta["pk"] else ""
        try:
            filas, rango = pagina(nombre, orden, 0)
            total = int(rango.split("/")[-1]) if rango and rango.split("/")[-1].isdigit() else len(filas)
            offsets = list(range(1000, total, 1000))
            with ThreadPoolExecutor(hilos) as pool:
                for resto in pool.map(lambda o: pagina(nombre, orden, o)[0], offsets):
                    filas.extend(resto)
            escribir_csv(destino, filas, list(meta["columnas"]) or None)
            log(f"INDEC API: {nombre} ({len(filas):,} filas)")
        except PermissionError:
            raise
        except Exception as e:  # noqa: BLE001
            log(f"INDEC API: ERROR {nombre}: {e}")



# --------------------------------------------------------------------------- planillas oficiales (XLS)

PLANILLAS_FIJAS = {
    # destino: URL (nombre estable)
    "bcra_itcrm.xlsx": "https://www.bcra.gob.ar/Pdfs/PublicacionesEstadisticas/ITCRMSerie.xlsx",
}
# INDEC publica el informe de avance del nivel de actividad con el mes y año de publicación en el nombre
# (p. ej. sh_oferta_demanda_09_26.xls): se prueba desde el mes actual hacia atrás hasta encontrar el último.
INDEC_CUADROS = "https://www.indec.gob.ar/ftp/cuadros/economia/"
PLANILLAS_INDEC = {"indec_oferta_demanda.xls": "sh_oferta_demanda", "indec_oferta_demanda_desest.xls": "sh_oferta_demanda_desest"}


def indec_ultima_publicacion(prefijo: str, meses_atras: int = 15) -> str | None:
    hoy = time.localtime()
    a, m = hoy.tm_year, hoy.tm_mon
    for _ in range(meses_atras):
        url = f"{INDEC_CUADROS}{prefijo}_{m:02d}_{a % 100:02d}.xls"
        try:
            r = session.head(url, timeout=30, allow_redirects=True)
            if r.status_code == 200 and "html" not in (r.headers.get("Content-Type") or ""):
                return url
        except requests.RequestException:
            pass
        m -= 1
        if m == 0:
            a, m = a - 1, 12
    return None


def fuente_planillas(salida: Path, forzar: bool, hilos: int) -> None:
    base = salida / "planillas"
    base.mkdir(parents=True, exist_ok=True)
    origen = {}
    pendientes = dict(PLANILLAS_FIJAS)
    for destino, prefijo in PLANILLAS_INDEC.items():
        if ya_existe(base / destino, forzar):
            continue
        url = indec_ultima_publicacion(prefijo)
        if url:
            pendientes[destino] = url
        else:
            log(f"Planillas: no se encontró una publicación reciente de {prefijo}")
    for destino, url in pendientes.items():
        if ya_existe(base / destino, forzar):
            log(f"Planillas: {destino} vigente, salteo")
            continue
        descargar_archivo(url, base / destino)
        origen[destino] = url
        log(f"Planillas: {destino} ← {url} ({(base / destino).stat().st_size / 1e6:.1f} MB)")
    if origen:   # registro de qué publicación se usó (la base lo muestra como fuente)
        reg = base / "_origen.json"
        previo = json.loads(reg.read_text(encoding="utf-8")) if reg.exists() else {}
        previo.update({k: {"url": v, "descargado": time.strftime("%Y-%m-%d %H:%M")} for k, v in origen.items()})
        reg.write_text(json.dumps(previo, ensure_ascii=False, indent=1), encoding="utf-8")


# --------------------------------------------------------------------------- fuentes regionales (observatorio)
# Archivos sectoriales oficiales para el Observatorio de Economías Regionales (construir_observatorio.py).
# Los enlaces se leen de la página o del catálogo de cada organismo: los nombres de archivo cambian con cada versión.
# Un archivo que cambia en origen con el mismo nombre se vuelve a bajar y la versión anterior se guarda en
# _anteriores/ (no se borra nada). El origen de cada archivo queda en los registros que lee el constructor.

REGIONALES = "fuentes_regionales"
MECON_PAGINA = "https://www.argentina.gob.ar/economia/politicaeconomica/regionalysectorial/informesproductivos/datasets"
OEDE_PAGINA = "https://www.argentina.gob.ar/trabajo/estadisticas/oede-estadisticas-provinciales"
MERCADO_CENTRAL_PAGINA = "https://mercadocentral.gob.ar/informaci%C3%B3n/precios-mayoristas"
CKAN_AGRICULTURA = "https://datos.magyp.gob.ar/api/3/action/package_show"
COMEX_ZIPS = "https://comex.indec.gob.ar/files/zips/"
OPEX_ARCHIVOS = ["sh_opex_principales_grubros", "sh_opex_regiones_economicas_grubros", "sh_opex_regiones_economicas_provincias"]
# dataset del catálogo de Agricultura → patrones de recurso (nombre completo); de cada patrón se baja la versión más
# reciente, salvo ".+\.csv" (todos los CSV del dataset)
DATASETS_AGRICULTURA = {
    "estimaciones-agricolas": [r"estimaciones-agricolas-\d{4}-\d{2}\.csv"],
    "superficie-implantada-con-vinedos-republica-argentina": [r"inv-superficie-viniedos-\d{4}\.csv",
                                                              r"inv-superficie-viniedos-2012-\d{4}\.csv"],
    "produccion-de-uvas": [r"inv-produccion-uvas-\d{4}\.csv", r"inv-produccion-uvas-2012-\d{4}\.csv"],
    "inv-actividad-vitivinicola": [r".+\.csv"],
    "inv-elaboracion-de-mostos-y-vino": [r"inv-elaboracion-mosto-vinos-\d{4}\.csv"],
    "indice-de-costo-de-pollos-parrilleros": [r".+\.csv"],
    "registro-nacional-de-productores-apicolas": [r".+\.csv"],
    "yerba-mate-siembra-cosecha-produccion-rendimiento": [r".+\.csv"],
    "te-siembra-cosecha-produccion-rendimiento": [r".+\.csv"],
    "arroz-siembra-cosecha-produccion-rendimiento": [r".+\.csv"],
    "mani-siembra-cosecha-produccion-rendimiento": [r".+\.csv"],
    "poroto-siembra-cosecha-produccion-rendimiento": [r".+\.csv"],
    "acopio-tabaco": [r".+\.csv"],
    "produccion-primaria-tabaco": [r".+\.csv"],
    "porcentaje-de-tabaco-claro-y-oscuro-en-cigarrillos": [r".+\.csv"],
    "olivo": [r".+\.csv"],
    "senasa-existencias-porcinas": [r".+\.csv"],
}
# Nunca se descargan: listado de beneficiarios de la Ley 25.080 con nombre y DNI/CUIT (datos personales)
EXCLUIDOS_AGRICULTURA = {"resoluciones-de-pago"}


def enlaces(html_texto: str, base: str, patron: str) -> list[str]:
    """URLs absolutas (sin repetir, en orden de aparición) de los href o URLs del texto que cumplen `patron`."""
    import html as html_mod
    import re
    from urllib.parse import urljoin
    vistos = []
    for m in re.finditer(r"""(?:href=["']([^"']+)["']|(https?://[^\s"'<>]+))""", html_texto):
        u = urljoin(base, html_mod.unescape(m.group(1) or m.group(2)))
        if re.search(patron, u) and u not in vistos:
            vistos.append(u)
    return vistos


def version_archivo(nombre: str) -> tuple:
    """Clave para elegir la versión más reciente: los números del nombre como enteros (…_10 > …_8; 2026-03 > 2025-11)."""
    import re
    return tuple(int(x) for x in re.findall(r"\d+", nombre))


def _anotar(ruta: Path, fila: list[str], cabecera: list[str] | None = None) -> None:
    nuevo = not ruta.exists()
    with ruta.open("a", encoding="utf-8", newline="") as fh:
        if nuevo and cabecera:
            fh.write("\t".join(cabecera) + "\n")
        fh.write("\t".join(str(x) for x in fila) + "\n")


def bajar_si_cambio(url: str, destino: Path, forzar: bool) -> tuple[str, str] | None:
    """Baja `url` a `destino` solo si es nuevo o cambió en origen (tamaño o Last-Modified). Devuelve
    (estado, last_modified) con estado 'nuevo' o 'actualizado', o None si no hizo falta bajarlo."""
    if ya_existe(destino, forzar):
        return None
    lm = ""
    try:
        h = session.head(url, allow_redirects=True, timeout=60)
        if h.status_code == 200:
            lm = h.headers.get("Last-Modified", "")
            largo = int(h.headers.get("Content-Length") or 0)
            if not forzar and destino.exists():
                if largo and destino.stat().st_size == largo:
                    return None
                if not largo and lm:                 # sin tamaño: la copia local es posterior a la publicación
                    from email.utils import parsedate_to_datetime
                    try:
                        if destino.stat().st_mtime >= parsedate_to_datetime(lm).timestamp():
                            return None
                    except (TypeError, ValueError):
                        pass
    except requests.RequestException:
        pass
    estado = "nuevo"
    if destino.exists():                     # se conserva la versión anterior
        previo = destino.parent / "_anteriores" / f"{destino.stem}.{time.strftime('%Y%m%d', time.localtime(destino.stat().st_mtime))}{destino.suffix}"
        previo.parent.mkdir(parents=True, exist_ok=True)
        if not previo.exists():
            destino.replace(previo)
        estado = "actualizado"
    descargar_archivo(url, destino)
    return estado, lm


def _existe_url(url: str) -> bool:
    try:
        r = session.head(url, timeout=30, allow_redirects=True)
        return r.status_code == 200 and "html" not in (r.headers.get("Content-Type") or "")
    except requests.RequestException:
        return False


def regional_mecon(base: Path, forzar: bool, hilos: int) -> None:
    html_pagina = get(MECON_PAGINA).text
    urls = enlaces(html_pagina, MECON_PAGINA, r"catalogo-sspmi/.+\.csv$")
    # la página mezcla www.economia.gob.ar y www.mecon.gob.ar; el segundo es el que responde de forma estable
    urls = list(dict.fromkeys(u.replace("://www.economia.gob.ar/", "://www.mecon.gob.ar/") for u in urls))
    if not urls:
        raise RuntimeError("la página de datasets del MECON no lista CSV (¿cambió el sitio?)")
    destino = base / "mecon"

    def uno(url):
        nombre = url.rsplit("/", 1)[-1]
        r = bajar_si_cambio(url, destino / nombre, forzar)
        if r:
            _anotar(destino / "_descargas.tsv", [nombre, 200, (destino / nombre).stat().st_size, r[1], url])
        return nombre, r

    with ThreadPoolExecutor(max_workers=min(hilos, 4)) as ex:
        cambios = [x for x in ex.map(uno, urls) if x[1]]
    log(f"Regionales MECON: {len(urls)} datasets listados, {len(cambios)} nuevos o actualizados")


def regional_oede(base: Path, forzar: bool) -> None:
    html_pagina = get(OEDE_PAGINA).text
    urls = enlaces(html_pagina, OEDE_PAGINA,
                   r"/sites/default/files/(provinciales_serie_|departamento_serie|oede_serie_ael)[^/]*\.(xlsx|csv)$")
    if not urls:
        raise RuntimeError("la página del OEDE no lista archivos de series (¿cambió el sitio?)")
    destino, n = base / "oede", 0
    for url in urls:
        nombre = url.rsplit("/", 1)[-1]
        r = bajar_si_cambio(url, destino / nombre, forzar)
        if r:
            n += 1
            _anotar(destino / "_descargas.tsv", [nombre, 200, (destino / nombre).stat().st_size, r[1], url])
            log(f"  OEDE {r[0]}: {nombre}")
    log(f"Regionales OEDE: {len(urls)} archivos listados, {n} nuevos o actualizados")


def regional_agricultura(base: Path, forzar: bool) -> None:
    import re
    n = 0
    for dataset, patrones in DATASETS_AGRICULTURA.items():
        if dataset in EXCLUIDOS_AGRICULTURA:
            continue
        try:
            paquete = get_json(CKAN_AGRICULTURA, {"id": dataset})["result"]
        except Exception as e:  # noqa: BLE001
            log(f"  Agricultura: no se pudo leer el dataset {dataset} ({e})")
            continue
        recursos = {r["url"].rsplit("/", 1)[-1]: r for r in paquete.get("resources", []) if r.get("url")}
        elegidos = set()
        for patron in patrones:
            nombres = [x for x in recursos if re.fullmatch(patron, x)]
            if patron == r".+\.csv":
                elegidos.update(nombres)
            elif nombres:
                elegidos.add(max(nombres, key=version_archivo))
        for nombre in sorted(elegidos):
            rec = recursos[nombre]
            r = bajar_si_cambio(rec["url"], base / "magyp" / dataset / nombre, forzar)
            if r:
                n += 1
                fecha = (rec.get("last_modified") or rec.get("created") or "")[:10]
                _anotar(base / "magyp" / "_recursos.tsv", [dataset, fecha, rec["url"]])
                log(f"  Agricultura {r[0]}: {dataset}/{nombre}")
    log(f"Regionales Agricultura: {n} archivos nuevos o actualizados")


def regional_indec(base: Path, forzar: bool) -> None:
    import zipfile as zf
    anio = time.localtime().tm_year
    otros = base / "_origen_otros.tsv"
    # cuadros OPEX: el nombre termina con el último año publicado
    for prefijo in OPEX_ARCHIVOS:
        url = next((u for u in (f"{INDEC_CUADROS}{prefijo}_1993_{a}.xls" for a in range(anio, anio - 3, -1)) if _existe_url(u)), None)
        if not url:
            log(f"  INDEC: no se encontró {prefijo}_1993_<año>.xls")
            continue
        nombre = url.rsplit("/", 1)[-1]
        r = bajar_si_cambio(url, base / "indec_opex" / nombre, forzar)
        if r:
            _anotar(otros, ["indec_opex", nombre, url], ["carpeta", "archivo", "url"])
            log(f"  INDEC {r[0]}: {nombre}")
    # base anual de comercio exterior: el origen provincial (Datos_origen_*.xlsb) solo viene en la del último año
    # cerrado; la del año en curso es un acumulado parcial sin ese archivo, por eso se empieza por el año anterior
    url = next((u for u in (f"{COMEX_ZIPS}exports_{a}_Y.zip" for a in range(anio - 1, anio - 4, -1)) if _existe_url(u)), None)
    if not url:
        log("  INDEC: no se encontró la base anual de exportaciones")
        return
    nombre = url.rsplit("/", 1)[-1]
    ruta = base / "indec_comex" / nombre
    r = bajar_si_cambio(url, ruta, forzar)
    carpeta = ruta.with_suffix("")
    if r or not carpeta.exists():
        if r:
            _anotar(otros, ["indec_comex", nombre, url], ["carpeta", "archivo", "url"])
        carpeta.mkdir(parents=True, exist_ok=True)
        with zf.ZipFile(ruta) as z:
            for info in z.infolist():
                destino = (carpeta / info.filename).resolve()
                if info.is_dir() or carpeta.resolve() not in destino.parents:   # sin rutas fuera de la carpeta
                    continue
                destino.parent.mkdir(parents=True, exist_ok=True)
                with z.open(info) as origen, destino.open("wb") as fh:
                    fh.write(origen.read())
        log(f"  INDEC: {nombre} extraído en {carpeta.name}/")


def regional_mercado_central(base: Path, forzar: bool) -> None:
    from urllib.parse import unquote
    html_pagina = get(MERCADO_CENTRAL_PAGINA).text
    urls = enlaces(html_pagina, MERCADO_CENTRAL_PAGINA, r"precios_mayoristas/[^/]+\.zip$")
    n = 0
    for url in urls:
        nombre = unquote(url.rsplit("/", 1)[-1]).replace(" ", "_")
        r = bajar_si_cambio(url, base / "mercado_central" / nombre, forzar)
        if r:
            n += 1
            _anotar(base / "_origen_otros.tsv", ["mercado_central", nombre, url], ["carpeta", "archivo", "url"])
    log(f"Regionales Mercado Central: {len(urls)} archivos listados, {n} nuevos o actualizados")


def fuente_regionales(salida: Path, forzar: bool, hilos: int) -> None:
    base = salida / REGIONALES
    fallidas = []
    for nombre, fn in (("MECON", lambda: regional_mecon(base, forzar, hilos)), ("OEDE", lambda: regional_oede(base, forzar)),
                       ("Agricultura", lambda: regional_agricultura(base, forzar)), ("INDEC", lambda: regional_indec(base, forzar)),
                       ("Mercado Central", lambda: regional_mercado_central(base, forzar))):
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            log(f"Regionales {nombre} FALLÓ: {e}")
            fallidas.append(nombre)
    if fallidas:
        raise RuntimeError(f"fallaron {', '.join(fallidas)}")

# --------------------------------------------------------------------------- main

FUENTES = {
    "indec_csv": fuente_indec_csv,
    "indec_api": fuente_indec_api,
    "bcra": fuente_bcra,
    "bcra_cambiario": fuente_bcra_cambiario,
    "datos_ar": fuente_datos_ar,
    "argentinadatos": fuente_argentinadatos,
    "banco_mundial": fuente_banco_mundial,
    "fmi": fuente_fmi,
    "planillas": fuente_planillas,
    "regionales": fuente_regionales,
}


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # acentos correctos en la consola de Windows
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fuentes", nargs="+", choices=list(FUENTES), default=list(FUENTES))
    ap.add_argument("--salida", type=Path, default=Path(__file__).parent / "datos")
    ap.add_argument("--hilos", type=int, default=4, help="descargas en paralelo (no abusar de las APIs)")
    ap.add_argument("--forzar", action="store_true", help="re-descargar aunque sea reciente")
    ap.add_argument("--max-horas", type=float, default=12.0,
                    help="lo descargado hace menos horas que esto se saltea (por defecto 12)")
    args = ap.parse_args()
    global MAX_HORAS
    MAX_HORAS = args.max_horas

    fallidas = []
    for nombre in args.fuentes:
        log(f"=== {nombre} ===")
        try:
            FUENTES[nombre](args.salida, args.forzar, args.hilos)
        except Exception as e:  # noqa: BLE001
            log(f"FUENTE {nombre} FALLÓ: {e}")
            fallidas.append(nombre)
    log(f"Listo. Datos en {args.salida.resolve()}")
    if fallidas:
        log(f"Fuentes con error: {', '.join(fallidas)}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
