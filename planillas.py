"""
Lectura de planillas oficiales que no están en ninguna API (descargadas por descargar_series.py --fuentes planillas).

  bcra_itcrm.xlsx                  BCRA, índice de tipo de cambio real multilateral y bilaterales (diario,
                                   base 17-12-2015 = 100). Hoja "ITCRM y bilaterales".
  indec_oferta_demanda.xls         INDEC, informe de avance del nivel de actividad: oferta y demanda globales,
                                   PIB por sector, inversión; valores trimestrales (cuadros 1 a 15).
  indec_oferta_demanda_desest.xls  INDEC, oferta y demanda globales desestacionalizadas (niveles y variación t/t-1).

IDs estables: nunca dependen de la posición de una fila o columna, que puede cambiar entre publicaciones.
  bcra:itcrm                       ITCRM
  bcra:itcrb_<socio>               bilateral, p. ej. bcra:itcrb_brasil
  indec:cn:c<N>:<código>:<texto>   fila del cuadro N, por código del Sistema de Cuentas Nacionales y texto
                                   normalizado (sin notas al pie); las filas sin código heredan el del renglón
                                   padre, p. ej. indec:cn:c6:AN113-AN114:importado
  indec:cn:desest:<variable>       niveles desestacionalizados; indec:cn:desest_var:<variable> variación t/t-1

Funciones puras: reciben una tabla (lista de filas) y devuelven series; la lectura de archivos está aparte.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime
from pathlib import Path

TRIMESTRE = {"1": "01", "2": "04", "3": "07", "4": "10", "I": "01", "II": "04", "III": "07", "IV": "10"}
NOTA = re.compile(r"\s*\(\d+\)")


def slug(texto: str, largo: int = 60) -> str:
    t = unicodedata.normalize("NFKD", NOTA.sub("", str(texto))).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", t).strip("_")[:largo]


def limpio(texto) -> str:
    return re.sub(r"\s+", " ", NOTA.sub("", str(texto))).strip()


def vacio(x) -> bool:
    return x is None or (isinstance(x, float) and x != x) or (isinstance(x, str) and not x.strip())


def numero(x):
    if vacio(x) or isinstance(x, bool):
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v == v else None


# ---------------------------------------------------------------- BCRA ITCRM

def leer_itcrm(filas: list[list]) -> list[dict]:
    """filas: hoja "ITCRM y bilaterales" (la fila con 'Período' es el encabezado). Devuelve series diarias."""
    cab = next(i for i, f in enumerate(filas) if f and str(f[0]).strip().lower().startswith("per"))
    base = limpio(filas[0][0]) if filas and not vacio(filas[0][0]) else "Índice base 17-12-15=100"
    series = []
    for j, nombre in enumerate(filas[cab]):
        if j == 0 or vacio(nombre):
            continue
        nombre = limpio(nombre)
        if nombre.upper() == "ITCRM":
            sid, titulo = "bcra:itcrm", "Tipo de cambio real multilateral (ITCRM)"
        else:
            socio = re.sub(r"^ITCRB\s*", "", nombre).rstrip("*").strip()
            sid, titulo = f"bcra:itcrb_{slug(socio)}", f"Tipo de cambio real bilateral – {socio}"
        datos = []
        for f in filas[cab + 1:]:
            if not f or not isinstance(f[0], (datetime, date)):
                continue
            v = numero(f[j]) if j < len(f) else None
            if v is not None:
                datos.append((f[0].strftime("%Y-%m-%d"), v))
        series.append({"id": sid, "titulo": titulo, "unidad": base.replace("Índices con base", "Índice base"),
                       "frecuencia": "Diaria", "datos": datos})
    return series


# ---------------------------------------------------------------- INDEC cuentas nacionales

def unidad_cuadro(titulo: str) -> str:
    t = titulo.lower()
    if "variación porcentual" in t and "precios implícitos" in t:
        return "Var. % i.a. del índice de precios implícitos"
    if "variación porcentual" in t:
        return "Var. % i.a."
    if "porcentaje del pib" in t:
        return "% del PIB" + (" (precios corrientes)" if "corrientes" in t else " (precios de 2004)")
    if "precios implícitos" in t:
        return "Índice de precios implícitos (2004 = 100)"
    if "corrientes" in t:
        return "Millones de pesos corrientes"
    if "precios de 2004" in t:
        return "Millones de pesos de 2004"
    return ""


def leer_cuadro(n: int, filas: list[list]) -> list[dict]:
    """Un cuadro del informe de avance: título en las primeras filas, fila de años, fila de trimestres,
    fila 'Código' y luego una fila por variable (código en la columna 0, texto en la 1)."""
    titulo = next((limpio(f[0]) for f in filas[:3] if f and not vacio(f[0]) and not str(f[0]).lower().startswith("cuadro")), "")
    i_cod = next(i for i, f in enumerate(filas) if f and str(f[0]).strip().lower() == "código")
    # fila de años: la más cercana por encima de la de trimestres que tenga algún año
    i_trim = next(i for i in range(i_cod - 1, -1, -1) if any("trimestre" in str(x).lower() for x in filas[i]))
    i_anio = next(i for i in range(i_trim - 1, -1, -1) if any(re.match(r"\s*\d{4}", str(x)) for x in filas[i] if not vacio(x)))
    columnas, anio = {}, None
    for j, x in enumerate(filas[i_anio]):
        m = re.match(r"\s*(\d{4})", str(x)) if not vacio(x) else None
        if m:
            anio = m.group(1)
        t = str(filas[i_trim][j]) if j < len(filas[i_trim]) else ""
        mt = re.match(r"\s*([1-4])", t)
        if anio and mt and "trimestre" in t.lower():
            columnas[j] = f"{anio}-{TRIMESTRE[mt.group(1)]}-01"
    unidad = unidad_cuadro(titulo)
    series, usados, padre = [], set(), None
    for f in filas[i_cod + 1:]:
        if not f or len(f) < 2 or vacio(f[1]):
            continue
        texto = limpio(f[1])
        if texto.lower().startswith(("nota", "fuente")):
            continue
        datos = [(columnas[j], numero(f[j])) for j in columnas if j < len(f) and numero(f[j]) is not None]
        if not datos:
            continue
        codigo = re.sub(r"\s*/\s*|\s+-\s+", "-", limpio(f[0])).replace(" ", "") if not vacio(f[0]) else None
        if codigo:
            padre = codigo
        # solo las aperturas Nacional / Importado cuelgan del renglón anterior; los agregados sin código
        # (Oferta global, Demanda global, Discrepancia) van con "sc"
        clave = codigo or (padre if slug(texto) in ("nacional", "importado") and padre else "sc")
        sid = f"indec:cn:c{n}:{clave}:{slug(texto, 40)}"
        if sid in usados:                       # mismo código y texto repetido dentro del cuadro: no se pisa
            continue
        usados.add(sid)
        series.append({"id": sid, "titulo": f"{texto} – {titulo}", "unidad": unidad, "frecuencia": "Trimestral",
                       "codigo": codigo or "", "datos": datos, "cuadro": n})
    return series


def leer_desest(filas: list[list], variacion: bool) -> list[dict]:
    """Hojas de series desestacionalizadas: columnas Año, Trimestre (I..IV) y una por variable."""
    i_cab = next(i for i, f in enumerate(filas) if f and str(f[0]).strip().lower() == "año")
    nombres = {j: limpio(x) for j, x in enumerate(filas[i_cab]) if j >= 2 and not vacio(x)}
    titulo = limpio(filas[0][0])
    acum = {j: [] for j in nombres}
    anio = None
    for f in filas[i_cab + 1:]:
        if not f:
            continue
        m = re.match(r"\s*(\d{4})", str(f[0])) if not vacio(f[0]) else None
        if m:
            anio = m.group(1)
        trim = str(f[1]).strip() if len(f) > 1 and not vacio(f[1]) else ""
        if not anio or trim not in TRIMESTRE:
            continue
        for j in nombres:
            v = numero(f[j]) if j < len(f) else None
            if v is not None:
                acum[j].append((f"{anio}-{TRIMESTRE[trim]}-01", v))
    pref = "indec:cn:desest_var" if variacion else "indec:cn:desest"
    unidad = "Var. % trimestre anterior" if variacion else "Millones de pesos de 2004"
    return [{"id": f"{pref}:{slug(nombre)}", "titulo": f"{nombre} desestacionalizado – {titulo}", "unidad": unidad,
             "frecuencia": "Trimestral", "datos": acum[j]} for j, nombre in nombres.items() if acum[j]]


# ---------------------------------------------------------------- lectura de archivos

def _hoja(ruta: Path, hoja: str) -> list[list]:
    import pandas as pd
    motor = "openpyxl" if ruta.suffix == ".xlsx" else "xlrd"
    df = pd.read_excel(ruta, sheet_name=hoja, header=None, engine=motor)
    return [[None if (isinstance(v, float) and v != v) else (v.to_pydatetime() if hasattr(v, "to_pydatetime") else v)
             for v in fila] for fila in df.itertuples(index=False, name=None)]


def series_itcrm(ruta: Path) -> list[dict]:
    return leer_itcrm(_hoja(ruta, "ITCRM y bilaterales"))


def series_cuentas_nacionales(ruta: Path, ruta_desest: Path | None = None) -> list[dict]:
    import pandas as pd
    salida = []
    for hoja in pd.ExcelFile(ruta, engine="xlrd").sheet_names:
        m = re.match(r"cuadro\s+(\d+)", hoja.strip().lower())
        if m:
            salida += leer_cuadro(int(m.group(1)), _hoja(ruta, hoja))
    if ruta_desest and ruta_desest.exists():
        for hoja in pd.ExcelFile(ruta_desest, engine="xlrd").sheet_names:
            h = hoja.strip().lower()
            if h.startswith("desestacionalizado"):
                salida += leer_desest(_hoja(ruta_desest, hoja), variacion=h.endswith("v"))
    return salida
