"""
Observatorio de Economías Regionales: arma datos/observatorio.sqlite a partir de los archivos oficiales descargados
en datos/fuentes_regionales/ (ver docs/OBSERVATORIO_REGIONAL_COBERTURA.md).

Es una base aparte de portal.sqlite: no la modifica ni obliga a reconstruirla. El portal abre las dos en solo lectura.

  fuente_archivo           un registro por archivo de origen: organismo, URL, fecha de publicación, hash, registros
  cadena                   catálogo de cadenas productivas (portal/cadenas.py), para consultas y trazabilidad
  mecon_variable           metadatos de cada variable de los datasets sectoriales del Ministerio de Economía
  hecho_sectorial          valores MECON en formato largo: (variable, alcance, fecha) → valor
  produccion_agricola      estimaciones agrícolas por cultivo, campaña y departamento (Agricultura)
  empleo_rama, rama_ciiu   empleo, remuneración y empresas por jurisdicción y rama CIIU rev. 3 (OEDE)
  exportacion_origen       exportaciones por provincia de origen, rubro INDEC y país de destino, anual (INDEC)
  vitivinicola_superficie  viñedos 2025 por departamento, variedad, color, tipo de uva y estado (INV)
  vitivinicola_uva         uva cosechada 2025 por departamento del viñedo, variedad, color y destino (INV)
  vitivinicola_depto       superficie y uva por departamento, 2012-2025 (INV)

Reglas: no se imputan valores. Filas de origen con la misma clave se suman solo si son flujos aditivos
(exportaciones); en el resto se informa y se conserva la primera. Las celdas confidenciales ('s', 's.d.') se guardan como NULL con confidencial = 1,
así se distingue "no publicado" de "no existe". Los archivos originales no se modifican.

Uso:  python construir_observatorio.py [--datos ./datos]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import numbers
import os
import re
import sqlite3
import sys
import time
import unicodedata
from datetime import date, datetime
from pathlib import Path

ESQUEMA = """
PRAGMA journal_mode = OFF;
PRAGMA synchronous = OFF;
CREATE TABLE fuente_archivo (
    id INTEGER PRIMARY KEY, organismo TEXT NOT NULL, conjunto TEXT, archivo TEXT NOT NULL, ruta TEXT NOT NULL,
    url TEXT, publicado TEXT, descargado TEXT, bytes INTEGER, sha256 TEXT, formato TEXT, licencia TEXT,
    tabla TEXT, registros INTEGER
);
CREATE TABLE cadena (
    id TEXT PRIMARY KEY, nombre TEXT NOT NULL, categoria TEXT, piloto INTEGER, cobertura TEXT, descripcion TEXT,
    mecon TEXT, cultivos TEXT, ciiu TEXT, rubros_exportacion TEXT, provincias TEXT, limitaciones TEXT
);
CREATE TABLE mecon_variable (
    variable_id INTEGER PRIMARY KEY, sector TEXT, producto TEXT, indicador TEXT, unidad TEXT, fuente TEXT,
    frecuencia TEXT, cobertura TEXT, archivo_id INTEGER REFERENCES fuente_archivo(id),
    inicio TEXT, fin TEXT, n INTEGER
);
CREATE TABLE hecho_sectorial (
    variable_id INTEGER NOT NULL, alcance_tipo TEXT NOT NULL, alcance_id TEXT NOT NULL, alcance_nombre TEXT,
    fecha TEXT NOT NULL, valor REAL,
    PRIMARY KEY (variable_id, alcance_tipo, alcance_id, fecha)
) WITHOUT ROWID;
CREATE TABLE produccion_agricola (
    cultivo TEXT NOT NULL, campania TEXT NOT NULL, anio INTEGER, provincia_id TEXT, provincia TEXT,
    departamento_id TEXT NOT NULL, departamento TEXT, sup_sembrada_ha REAL, sup_cosechada_ha REAL,
    produccion_t REAL, rendimiento_kg_ha REAL, archivo_id INTEGER,
    PRIMARY KEY (cultivo, campania, departamento_id)
) WITHOUT ROWID;
CREATE TABLE rama_ciiu (ciiu TEXT PRIMARY KEY, descripcion TEXT);
CREATE TABLE empleo_rama (
    variable TEXT NOT NULL, jurisdiccion TEXT NOT NULL, provincia_id TEXT, ciiu TEXT NOT NULL,
    periodo TEXT NOT NULL, valor REAL, confidencial INTEGER NOT NULL DEFAULT 0, archivo_id INTEGER,
    PRIMARY KEY (variable, jurisdiccion, ciiu, periodo)
) WITHOUT ROWID;
CREATE TABLE exportacion_origen (
    anio INTEGER NOT NULL, provincia_id TEXT NOT NULL, provincia TEXT, rubro TEXT NOT NULL, rubro_nombre TEXT,
    pais_id TEXT NOT NULL, pais TEXT, fob_usd REAL, peso_kg REAL, archivo_id INTEGER,
    PRIMARY KEY (anio, provincia_id, rubro, pais_id)
) WITHOUT ROWID;
CREATE TABLE vitivinicola_superficie (
    anio INTEGER, provincia_id TEXT, provincia TEXT, departamento_id TEXT, departamento TEXT, variedad TEXT,
    color TEXT, tipo_uva TEXT, estado TEXT, superficie_ha REAL, archivo_id INTEGER
);
CREATE TABLE vitivinicola_uva (
    anio INTEGER, provincia_id TEXT, provincia TEXT, departamento_id TEXT, departamento TEXT, variedad TEXT,
    color TEXT, destino TEXT, quintales REAL, archivo_id INTEGER
);
CREATE TABLE precio_mayorista (
    fecha TEXT NOT NULL, rubro TEXT NOT NULL, especie TEXT NOT NULL, variedad TEXT NOT NULL, procedencia TEXT NOT NULL,
    origen_tipo TEXT, provincia_id TEXT, envase TEXT NOT NULL, kg REAL NOT NULL, calidad TEXT NOT NULL, tamanio TEXT NOT NULL,
    grado TEXT NOT NULL, bulto_max REAL, bulto_modal REAL, bulto_min REAL, kg_max REAL, kg_modal REAL, kg_min REAL,
    archivo_id INTEGER,
    PRIMARY KEY (fecha, rubro, especie, variedad, procedencia, envase, kg, calidad, tamanio, grado)
) WITHOUT ROWID;
CREATE TABLE vitivinicola_depto (
    variable TEXT, anio INTEGER, provincia_id TEXT, provincia TEXT, departamento_id TEXT, departamento TEXT,
    valor REAL, archivo_id INTEGER
);
"""

LICENCIA_ABIERTA = "CC BY 4.0"
LICENCIA_INDEC = "Uso libre citando la fuente (política de difusión INDEC)"

# INDEC: códigos de provincia de dos dígitos, los mismos que usa el resto del portal
PROVINCIAS = {
    "02": "Ciudad Autónoma de Buenos Aires", "06": "Buenos Aires", "10": "Catamarca", "14": "Córdoba",
    "18": "Corrientes", "22": "Chaco", "26": "Chubut", "30": "Entre Ríos", "34": "Formosa", "38": "Jujuy",
    "42": "La Pampa", "46": "La Rioja", "50": "Mendoza", "54": "Misiones", "58": "Neuquén", "62": "Río Negro",
    "66": "Salta", "70": "San Juan", "74": "San Luis", "78": "Santa Cruz", "82": "Santa Fe",
    "86": "Santiago del Estero", "90": "Tucumán", "94": "Tierra del Fuego",
}

# Base OPEX (INDEC, comercio exterior): códigos alfabéticos de provincia de origen. EX, IN y PC no son provincias
# (extranjero, indeterminado, plataforma continental): se conservan con su código propio.
PROV_COMEX = {
    "CF": "02", "BA": "06", "CA": "10", "OB": "14", "RR": "18", "HA": "22", "CT": "26", "ER": "30", "FO": "34",
    "JU": "38", "LP": "42", "LR": "46", "ZA": "50", "MI": "54", "NE": "58", "RN": "62", "SA": "66", "NN": "70",
    "SL": "74", "AZ": "78", "SF": "82", "SE": "86", "TN": "90", "TF": "94",
}

CONFIDENCIAL = {"s", "s.d.", "sd", "s/d", "///", "-"}


def log(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def clave(texto) -> str:
    t = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


# OEDE: nombre de hoja → (jurisdicción normalizada, código de provincia). Buenos Aires viene partida en
# Partidos del GBA y Resto de la provincia: se guardan separadas y el portal las suma solo para empleo y empresas.
JURISDICCIONES_OEDE = {
    "gba": ("Partidos del GBA", "06"), "partidos de gba": ("Partidos del GBA", "06"),
    "caba": ("CABA", "02"), "capital federal": ("CABA", "02"),
    "resto de buenos aires": ("Resto de Buenos Aires", "06"),
    **{clave(n): (n, c) for c, n in PROVINCIAS.items() if c not in ("02", "06")},
}


def numero(x):
    """Devuelve (valor, confidencial). Texto 's'/'s.d.' → (None, True); vacío → (None, False)."""
    if x is None or isinstance(x, bool):
        return None, False
    if isinstance(x, numbers.Real):
        return (None, False) if x != x else (float(x), False)
    t = str(x).strip()
    if not t:
        return None, False
    if t.lower() in CONFIDENCIAL:
        return None, True
    try:
        return float(t.replace(",", ".")) if t.count(",") == 1 and "." not in t else float(t), False
    except ValueError:
        return None, False


# ---------------------------------------------------------------- OEDE (funciones puras)

TRIM = re.compile(r"([1-4])\s*[°º]?\s*trim\w*\s*(\d{4})", re.I)


def periodo_oede(x) -> str | None:
    """'1° Trim 1996' → 1996-01-01 (inicio del trimestre); fecha → primer día del mes; año → AAAA-01-01."""
    if isinstance(x, (datetime, date)):
        return f"{x.year:04d}-{x.month:02d}-01"
    if isinstance(x, numbers.Real) and not isinstance(x, bool) and x == x and 1900 < x < 2100:   # incluye numpy.int64
        return f"{int(x)}-01-01"
    m = TRIM.search(str(x or ""))
    if m:
        return f"{m.group(2)}-{(int(m.group(1)) - 1) * 3 + 1:02d}-01"
    m = re.fullmatch(r"\s*(\d{4})\s*", str(x or ""))
    return f"{m.group(1)}-01-01" if m else None


def leer_oede(filas: list[list]) -> list[tuple]:
    """Una hoja provincial del OEDE: fila de encabezado con 'Ramas', columna siguiente con la descripción y luego una
    columna por período. Devuelve (ciiu, descripción, período, valor, confidencial); solo ramas con código numérico."""
    cab = col = None
    for i, f in enumerate(filas[:20]):
        for j, v in enumerate(f):
            if isinstance(v, str) and v.strip().lower().startswith("ramas"):
                cab, col = i, j
                break
        if cab is not None:
            break
    if cab is None:
        return []
    periodos = {j: periodo_oede(v) for j, v in enumerate(filas[cab]) if j > col + 1}
    periodos = {j: p for j, p in periodos.items() if p}
    salida = []
    for f in filas[cab + 1:]:
        if len(f) <= col + 1:
            continue
        cod = f[col]
        if isinstance(cod, float) and cod == cod and cod == int(cod):
            cod = int(cod)
        cod = str(cod).strip() if cod is not None else ""
        if not cod.isdigit():
            continue
        desc = re.sub(r"\s+", " ", str(f[col + 1] or "")).strip()
        for j, p in periodos.items():
            v, conf = numero(f[j]) if j < len(f) else (None, False)
            if v is not None or conf:
                salida.append((cod, desc, p, v, int(conf)))
    return salida


# ---------------------------------------------------------------- trazabilidad

class Registro:
    """fuente_archivo: un id por archivo de origen, con URL, fecha de publicación y hash."""

    def __init__(self, db: sqlite3.Connection, raiz: Path):
        self.db, self.raiz = db, raiz
        self.urls: dict[str, tuple[str | None, str | None]] = {}   # nombre de archivo → (url, publicado)
        self._leer_origenes()

    def _tsv(self, ruta: Path) -> list[list[str]]:
        if not ruta.exists():
            return []
        with open(ruta, encoding="utf-8", newline="") as fh:
            return [[c.strip() for c in fila] for fila in csv.reader(fh, delimiter="\t")]

    def _leer_origenes(self) -> None:
        for carpeta in ("mecon", "oede"):          # archivo, estado HTTP, bytes, Last-Modified, url
            for f in self._tsv(self.raiz / carpeta / "_descargas.tsv"):
                if len(f) >= 5 and f[1] == "200":
                    self.urls[f[0]] = (f[4], f[3] or None)
        for f in self._tsv(self.raiz / "magyp" / "_recursos.tsv"):   # dataset, fecha de publicación, url
            if len(f) >= 3:
                self.urls[f[2].rsplit("/", 1)[-1]] = (f[2], f[1] or None)
        for f in self._tsv(self.raiz / "_origen_otros.tsv")[1:]:      # carpeta, archivo, url
            if len(f) >= 3:
                self.urls[f[1]] = (f[2], None)

    def alta(self, ruta: Path, organismo: str, conjunto: str, licencia: str, tabla: str, url_de: str | None = None) -> int:
        url, publicado = self.urls.get(url_de or ruta.name, (None, None))
        h = hashlib.sha256()
        with open(ruta, "rb") as fh:
            for bloque in iter(lambda: fh.read(1 << 20), b""):
                h.update(bloque)
        st = ruta.stat()
        cur = self.db.execute(
            "INSERT INTO fuente_archivo (organismo, conjunto, archivo, ruta, url, publicado, descargado, bytes, sha256,"
            " formato, licencia, tabla, registros) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,0)",
            (organismo, conjunto, ruta.name, ruta.relative_to(self.raiz.parent.parent).as_posix(), url, publicado,
             time.strftime("%Y-%m-%d %H:%M", time.localtime(st.st_mtime)), st.st_size, h.hexdigest(),
             ruta.suffix.lstrip(".").upper(), licencia, tabla))
        return cur.lastrowid

    def registros(self, aid: int, n: int) -> None:
        self.db.execute("UPDATE fuente_archivo SET registros = ? WHERE id = ?", (n, aid))


# ---------------------------------------------------------------- cargadores

COLUMNAS_MECON = ["sector_id", "sector_nombre", "variable_id", "actividad_producto_nombre", "indicador",
                  "unidad_de_medida", "fuente", "frecuencia_nombre", "cobertura_nombre", "alcance_tipo",
                  "alcance_id", "alcance_nombre", "indice_tiempo", "valor"]


def mas_reciente(rutas) -> Path | None:
    """La versión más reciente de un archivo versionado: compara los números del nombre como enteros
    (…_10 > …_8; 2026-03 > 2025-11). Un orden alfabético elegiría mal a partir de la versión 10."""
    rutas = list(rutas)
    return max(rutas, key=lambda r: tuple(int(x) for x in re.findall(r"\d+", r.name))) if rutas else None


def cargar_mecon(db, reg: Registro, raiz: Path) -> None:
    """Datasets sectoriales del Ministerio de Economía (SSPMI): CSV largos en latin-1, mismo esquema en todos."""
    meta: dict[int, tuple] = {}
    for ruta in sorted((raiz / "mecon").glob("*.csv")):
        with open(ruta, encoding="latin-1", newline="") as fh:
            lector = csv.reader(fh)
            cab = [c.strip().lstrip("﻿") for c in next(lector, [])]
            if cab[:len(COLUMNAS_MECON)] != COLUMNAS_MECON:
                continue                       # diccionario, catálogo, VAB, resumen: otro formato, no son hechos
            aid = reg.alta(ruta, "Ministerio de Economía (SSPMI)", ruta.stem, LICENCIA_ABIERTA, "hecho_sectorial")
            filas, n = [], 0
            for f in lector:
                if len(f) < 14:
                    continue
                v, _ = numero(f[13])
                if v is None or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", f[12].strip()):
                    continue
                vid = int(f[2])
                m = (f[1].strip(), f[3].strip(), f[4].strip(), f[5].strip(), f[6].strip(), f[7].strip(), f[8].strip())
                previo = meta.setdefault(vid, m + (aid,))
                if previo[:7] != m:
                    raise ValueError(f"MECON: la variable {vid} tiene metadatos distintos en {ruta.name}")
                filas.append((vid, f[9].strip(), f[10].strip(), f[11].strip(), f[12].strip(), v))
                n += 1
            antes = db.total_changes
            db.executemany("INSERT OR IGNORE INTO hecho_sectorial VALUES (?,?,?,?,?,?)", filas)
            if db.total_changes - antes != n:
                log(f"  aviso: {ruta.name} tiene {n - (db.total_changes - antes)} filas repetidas (se conserva la primera)")
            reg.registros(aid, db.total_changes - antes)
    db.executemany("INSERT INTO mecon_variable (variable_id, sector, producto, indicador, unidad, fuente, frecuencia,"
                   " cobertura, archivo_id) VALUES (?,?,?,?,?,?,?,?,?)", [(k, *m) for k, m in meta.items()])
    db.execute("""UPDATE mecon_variable SET (inicio, fin, n) = (SELECT MIN(fecha), MAX(fecha), COUNT(*)
                  FROM hecho_sectorial h WHERE h.variable_id = mecon_variable.variable_id)""")


def cargar_estimaciones(db, reg: Registro, raiz: Path) -> None:
    # cada publicación mensual es la serie completa revisada: se usa solo la última (sumar varias duplicaría)
    ultima = mas_reciente((raiz / "magyp" / "estimaciones-agricolas").glob("estimaciones-agricolas-*.csv"))
    for ruta in [ultima] if ultima else []:
        aid = reg.alta(ruta, "Ministerio de Agricultura (estimaciones agrícolas)", "estimaciones-agricolas",
                       LICENCIA_ABIERTA, "produccion_agricola")
        filas = []
        with open(ruta, encoding="utf-8-sig", newline="") as fh:
            for i, r in enumerate(csv.DictReader(fh), start=2):
                r = {k: ("" if (v or "").strip().upper() == "NULL" else (v or "").strip()) for k, v in r.items()}
                # unas pocas filas de 1979-1980 no tienen provincia ni departamento ("NULL"): se conservan con un id
                # propio (fila del archivo) en lugar de colapsarlas, y no entran en los agregados provinciales
                depto = r["departamento_id"].zfill(5) if r["departamento_id"] else f"sd-fila{i}"
                filas.append((r["cultivo"], r["campania"], int(r["anio"]), (r["provincia_id"].zfill(2) if r["provincia_id"] else None),
                              r["provincia"] or None, depto, r["departamento"] or None,
                              numero(r["superficie_sembrada_ha"])[0], numero(r["superficie_cosechada_ha"])[0],
                              numero(r["produccion_tm"])[0], numero(r["rendimiento_kgxha"])[0], aid))
        antes = db.total_changes
        db.executemany("INSERT OR IGNORE INTO produccion_agricola VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", filas)
        n = db.total_changes - antes
        reg.registros(aid, n)
        if n != len(filas):
            log(f"  aviso: {ruta.name}: {len(filas) - n} filas repetidas por cultivo/campaña/departamento")


OEDE_ARCHIVOS = [   # (patrón, variable, descripción)
    ("provinciales_serie_empleo_trimestral_4dig_*.xlsx", "empleo", "Puestos de trabajo asalariados registrados del sector privado"),
    ("provinciales_serie_remuneraciones_mensual_4dig_*.xlsx", "remuneracion", "Remuneración promedio, pesos corrientes"),
    ("provinciales_serie_empresas3_*.xlsx", "empresas", "Empresas privadas activas al cierre del año (rama a 4 dígitos)"),
]


def cargar_oede(db, reg: Registro, raiz: Path) -> None:
    import pandas as pd
    for patron, variable, _ in OEDE_ARCHIVOS:
        ruta = mas_reciente((raiz / "oede").glob(patron))   # la versión más reciente (el número de versión sube)
        if not ruta:
            log(f"  aviso: falta el archivo OEDE {patron}")
            continue
        aid = reg.alta(ruta, "Ministerio de Capital Humano – OEDE", variable, LICENCIA_ABIERTA, "empleo_rama")
        libro = pd.read_excel(ruta, sheet_name=None, header=None, engine="openpyxl")
        n, ramas = 0, {}
        for hoja, df in libro.items():
            j = JURISDICCIONES_OEDE.get(clave(hoja))
            if not j:
                continue
            filas = [[None if (isinstance(v, float) and v != v) else
                      (v.to_pydatetime() if hasattr(v, "to_pydatetime") else v) for v in fila]
                     for fila in df.itertuples(index=False, name=None)]
            leidas = leer_oede(filas)
            ramas.update({cod: desc for cod, desc, *_ in leidas if desc})
            datos = [(variable, j[0], j[1], cod, p, v, conf, aid) for cod, _, p, v, conf in leidas]
            antes = db.total_changes
            db.executemany("INSERT OR IGNORE INTO empleo_rama VALUES (?,?,?,?,?,?,?,?)", datos)
            n += db.total_changes - antes
        db.executemany("INSERT OR IGNORE INTO rama_ciiu VALUES (?,?)", ramas.items())
        reg.registros(aid, n)


def cargar_exportaciones(db, reg: Registro, raiz: Path) -> None:
    """Base OPEX del INDEC (dentro del ZIP anual de comercio exterior): provincia × rubro × país, anual desde 2002."""
    from pyxlsb import open_workbook
    ruta = mas_reciente((raiz / "indec_comex").glob("exports_*_Y/Datos_origen_*.xlsb"))
    if not ruta:
        log("  aviso: falta Datos_origen_*.xlsb")
        return
    aid = reg.alta(ruta, "INDEC – Origen provincial de las exportaciones", "Datos_origen", LICENCIA_INDEC,
                   "exportacion_origen", url_de=f"{ruta.parent.name}.zip")
    nombres_rubro: dict[str, str] = {}
    lote = []
    # dos filas con igual año, provincia, rubro y país son flujos distintos (p. ej. origen indeterminado): se suman
    sql = ("INSERT INTO exportacion_origen VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT DO UPDATE SET "
           "fob_usd = coalesce(fob_usd, 0) + coalesce(excluded.fob_usd, 0), peso_kg = coalesce(peso_kg, 0) + coalesce(excluded.peso_kg, 0)")
    with open_workbook(str(ruta)) as wb:
        for hoja in wb.sheets:
            with wb.get_sheet(hoja) as s:
                cab = None
                for fila in s.rows():
                    v = [c.v for c in fila]
                    if cab is None:
                        cab = [str(x).strip().upper() for x in v]
                        if cab[:10] != ["CANIO", "CMES", "PCIA", "DESCRIP_PCIA", "CCOD_RUBRO", "DESCRIP_RUBRO",
                                        "CCOD_PAIS", "DESCRIP_PAIS", "DOLARES_FOB", "PESO_NETO_KG"]:
                            raise ValueError(f"{ruta.name} [{hoja}]: encabezado inesperado {cab[:10]}")
                        continue
                    if str(v[1]).strip() != "12":      # solo acumulados anuales (mes 12)
                        continue
                    pcia = str(v[2]).strip()
                    rubro = str(v[4]).strip()
                    nombres_rubro[rubro] = re.sub(r"\s+", " ", str(v[5])).strip()
                    lote.append((int(v[0]), PROV_COMEX.get(pcia, pcia), str(v[3]).strip(), rubro, None,
                                 str(v[6]).strip(), str(v[7]).strip(), numero(v[8])[0], numero(v[9])[0], aid))
                    if len(lote) >= 100_000:
                        db.executemany(sql, lote)
                        lote.clear()
    db.executemany(sql, lote)
    n = db.execute("SELECT COUNT(*) FROM exportacion_origen WHERE archivo_id = ?", (aid,)).fetchone()[0]
    # el mismo código de rubro trae variantes de redacción entre años: se usa la última publicada
    db.executemany("UPDATE exportacion_origen SET rubro_nombre = ? WHERE rubro = ?",
                   [(nom, cod) for cod, nom in nombres_rubro.items()])
    db.executemany("UPDATE exportacion_origen SET provincia = ? WHERE provincia_id = ?", list(
        ((n_, c) for c, n_ in PROVINCIAS.items())))
    reg.registros(aid, n)


def _csv_dict(ruta: Path):
    with open(ruta, encoding="utf-8-sig", newline="") as fh:
        yield from csv.DictReader(fh)


def cargar_inv(db, reg: Registro, raiz: Path) -> None:
    """Microdatos del INV publicados en el catálogo de Agricultura. Se agregan a departamento × variedad: el detalle
    por localidad, año de plantación y conducción queda en el archivo original."""
    base = raiz / "magyp"
    sup = sorted((base / "superficie-implantada-con-vinedos-republica-argentina").glob("inv-superficie-viniedos-20[0-9][0-9].csv"))
    if sup:
        ruta = mas_reciente(sup)
        aid = reg.alta(ruta, "Instituto Nacional de Vitivinicultura", "superficie de viñedos", LICENCIA_ABIERTA,
                       "vitivinicola_superficie")
        acum: dict[tuple, float] = {}
        for r in _csv_dict(ruta):
            k = (int(r["anio"]), r["provincia_id"].zfill(2), r["provincia"], r["departamento_id"].zfill(5),
                 r["departamento"], r["variedad"].strip(), r["color"].strip(), r["tipo_uva"].strip(), r["estado_variedad"].strip())
            acum[k] = acum.get(k, 0.0) + (numero(r["superficie_plantada"])[0] or 0.0)
        db.executemany("INSERT INTO vitivinicola_superficie VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                       [(*k, v, aid) for k, v in acum.items()])
        reg.registros(aid, len(acum))
    uva = sorted((base / "produccion-de-uvas").glob("inv-produccion-uvas-20[0-9][0-9].csv"))
    if uva:
        ruta = mas_reciente(uva)
        aid = reg.alta(ruta, "Instituto Nacional de Vitivinicultura", "producción de uvas", LICENCIA_ABIERTA, "vitivinicola_uva")
        acum = {}
        for r in _csv_dict(ruta):
            k = (int(r["anio"]), r["provincia_vinia_id"].zfill(2), r["provincia_vinia"], r["departamento_vinia_id"].zfill(5),
                 r["departamento_vinia"], r["variedad"].strip(), r["color"].strip(), r["destino_uva"].strip())
            acum[k] = acum.get(k, 0.0) + (numero(r["quintales"])[0] or 0.0)
        db.executemany("INSERT INTO vitivinicola_uva VALUES (?,?,?,?,?,?,?,?,?,?)", [(*k, v, aid) for k, v in acum.items()])
        reg.registros(aid, len(acum))
    for carpeta, archivo, variable, col in (
            ("superficie-implantada-con-vinedos-republica-argentina", "inv-superficie-viniedos-2012-2024.csv", "superficie_ha", "superficie_ha"),
            ("produccion-de-uvas", "inv-produccion-uvas-2012-2025.csv", "uva_quintales", "quintales")):
        ruta = base / carpeta / archivo
        if not ruta.exists():
            continue
        aid = reg.alta(ruta, "Instituto Nacional de Vitivinicultura", variable, LICENCIA_ABIERTA, "vitivinicola_depto")
        acum = {}
        for r in _csv_dict(ruta):
            k = (variable, int(r["anio"]), r["provincia_id"].zfill(2), r["provincia"], r["departamento_id"].zfill(5), r["departamento"])
            acum[k] = acum.get(k, 0.0) + (numero(r[col])[0] or 0.0)
        db.executemany("INSERT INTO vitivinicola_depto VALUES (?,?,?,?,?,?,?,?)", [(*k, v, aid) for k, v in acum.items()])
        reg.registros(aid, len(acum))


# ---------------------------------------------------------------- Mercado Central de Buenos Aires

# Procedencia tal como la publica el Mercado Central → provincia (código INDEC). Solo se asigna cuando no hay
# ambigüedad: "S. PEDRO" o "GRL.BELG" existen en varias provincias y quedan sin provincia.
PROCEDENCIA_MC = {
    "BS. AS.": ("provincia", "06"), "S.BS.AS.": ("zona", "06"), "SE BS.AS": ("zona", "06"), "O BS.AS.": ("zona", "06"),
    "N BS.AS.": ("zona", "06"), "M.D.PLAT": ("localidad", "06"), "LA PLATA": ("localidad", "06"),
    "V.DOLOR.": ("localidad", "14"), "ROSARIO": ("localidad", "82"), "S. PEDRO": ("localidad", None),
    "GRL.BELG": ("localidad", None), "MENDOZA": ("provincia", "50"), "R. NEGRO": ("provincia", "62"),
    "SALTA": ("provincia", "66"), "CTES.": ("provincia", "18"), "E. RIOS": ("provincia", "30"), "JUJUY": ("provincia", "38"),
    "TUCUMAN": ("provincia", "90"), "SAN JUAN": ("provincia", "70"), "SANTA FE": ("provincia", "82"),
    "SGO.EST.": ("provincia", "86"), "CORDOBA": ("provincia", "14"), "FORMOSA": ("provincia", "34"),
    "MISIONES": ("provincia", "54"), "SAN LUIS": ("provincia", "74"), "CATAMARC": ("provincia", "10"),
    "CHUBUT": ("provincia", "26"), "STA.CRUZ": ("provincia", "78"), "CHACO": ("provincia", "22"),
    "LA RIOJA": ("provincia", "46"), "NEUQUEN": ("provincia", "58"), "LA PAMPA": ("provincia", "42"),
    "T.FUEGO": ("provincia", "94"),
}
PAISES_MC = {"BRASIL", "CHILE", "ECUADOR", "PERU", "ESPAÑA", "BOLIVIA", "PARAGUAY", "GRECIA", "EGIPTO", "COLOMBIA",
             "ITALIA", "ISRAEL", "CHINA", "MEXICO", "NVA.ZELA", "URUGUAY", "EE.UU.", "USA", "FRANCIA", "PORTUGAL",
             "SUDAFRIC", "TURQUIA", "MARRUECO", "HOLANDA", "COSTA RI", "GUATEMAL", "VENEZUEL"}
RUBRO_MC = {"RF": "Frutas", "RH": "Hortalizas"}


def procedencia_mc(texto: str) -> tuple[str, str | None]:
    """(tipo de origen, provincia INDEC o None)."""
    t = texto.strip().upper()
    if not t:
        return "sin dato", None
    if t in PROCEDENCIA_MC:
        return PROCEDENCIA_MC[t]
    return ("importado", None) if t in PAISES_MC else ("sin clasificar", None)


def fecha_mc(cabecera: list, nombre: str) -> str | None:
    """Fecha de la planilla: la cabecera de precios (MAddmmaa) y, si falta, el nombre del archivo (RFddmmaa.XLS)."""
    for texto in (str(cabecera[8]) if len(cabecera) > 8 else "", nombre[2:8]):
        m = re.search(r"(\d{2})(\d{2})(\d{2})", texto)
        if m:
            try:
                return date(2000 + int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
            except ValueError:
                pass
    return None


def filas_mc(filas: list[list]) -> list[tuple]:
    """Planilla diaria → (especie, variedad, procedencia, envase, kg, calidad, tamaño, grado, 3 precios por bulto,
    3 precios por kg). Las filas "Prom.Esp." (promedio de la especie que calcula el Mercado) no son cotizaciones y se
    descartan. Un precio 0 significa "no informado": queda vacío."""
    salida = []
    for f in filas[1:]:
        f = list(f) + [""] * (14 - len(f))
        especie, variedad = str(f[0]).strip(), str(f[1]).strip()
        if not especie or variedad.upper().startswith("PROM"):
            continue
        precios = [float(v) if isinstance(v, (int, float)) and v > 0 else None for v in f[8:14]]
        if all(v is None for v in precios):
            continue
        # kilos del envase: forma parte de la clave (un mismo envase se cotiza con distintos kilos); 0 = sin dato
        kg = float(f[4]) if isinstance(f[4], (int, float)) and f[4] > 0 else 0.0
        salida.append((especie, variedad, str(f[2]).strip(), str(f[3]).strip(), kg, str(f[5]).strip(), str(f[6]).strip(),
                       str(f[7]).strip(), *precios))
    return salida


def planillas_mc(z, origen: str, vistas: list) -> None:
    """Recorre un ZIP (y los ZIP que trae adentro) juntando las planillas diarias RF/RH. Ignora el resto
    (accesos directos, .rar, páginas guardadas que vienen por error en algunos ZIP)."""
    import io
    import zipfile
    for info in z.infolist():
        nombre = info.filename.replace("\\", "/").rsplit("/", 1)[-1]
        bajo = nombre.lower()
        if bajo.endswith(".zip"):
            planillas_mc(zipfile.ZipFile(io.BytesIO(z.read(info))), origen, vistas)
        elif bajo.endswith(".xls") and nombre[:2].upper() in RUBRO_MC:
            vistas.append((origen, nombre, info.date_time, z.read(info)))


def cargar_mercado_central(db, reg: Registro, raiz: Path) -> None:
    """Precios mayoristas diarios de frutas y hortalizas del Mercado Central de Buenos Aires (pesos corrientes).
    Los ZIP mensuales repiten planillas (copias anidadas, días de otro mes): se carga una por día y rubro, la de
    fecha de modificación más reciente dentro del ZIP."""
    import zipfile
    import xlrd
    zips = sorted((raiz / "mercado_central").glob("*.zip"))
    if not zips:
        log("  aviso: no hay archivos del Mercado Central")
        return
    vistas = []
    ids = {}
    for ruta in zips:
        ids[ruta.name] = reg.alta(ruta, "Mercado Central de Buenos Aires", "precios mayoristas", "Información pública",
                                  "precio_mayorista")
        with zipfile.ZipFile(ruta) as z:
            planillas_mc(z, ruta.name, vistas)
    elegidas: dict[tuple, tuple] = {}
    distintas = 0
    for origen, nombre, mod, contenido in vistas:
        # las planillas vienen sin página de códigos declarada y están en DOS (cp850): el byte A5 es la Ñ
        libro = xlrd.open_workbook(file_contents=contenido, logfile=open(os.devnull, "w"), encoding_override="cp850")
        hoja = libro.sheet_by_index(0)
        filas = [hoja.row_values(i) for i in range(hoja.nrows)]
        if not filas:
            continue
        fecha = fecha_mc(filas[0], nombre.upper())
        if not fecha:
            continue
        clave_dia = (fecha, RUBRO_MC[nombre[:2].upper()])
        previa = elegidas.get(clave_dia)
        if previa and previa[2] != contenido:
            distintas += 1
        if not previa or mod > previa[1]:
            elegidas[clave_dia] = (origen, mod, contenido, filas)
    n_por_zip: dict[str, int] = {}
    repetidas = 0
    for (fecha, rubro), (origen, _, _, filas) in sorted(elegidas.items()):
        datos = []
        for especie, variedad, proc, env, kg, cal, tam, grado, *precios in filas_mc(filas):
            tipo, prov = procedencia_mc(proc)
            datos.append((fecha, rubro, especie, variedad, proc, tipo, prov, env, kg, cal, tam, grado, *precios, ids[origen]))
        antes = db.total_changes
        db.executemany("INSERT OR IGNORE INTO precio_mayorista VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", datos)
        n_por_zip[origen] = n_por_zip.get(origen, 0) + db.total_changes - antes
        repetidas += len(datos) - (db.total_changes - antes)
    for nombre, aid in ids.items():
        reg.registros(aid, n_por_zip.get(nombre, 0))
    log(f"  {len(elegidas)} planillas diarias de {len(vistas)} encontradas"
        + (f"; {distintas} día{'s' if distintas > 1 else ''} con copias distintas (se usó la más reciente)" if distintas else "")
        + (f"; {repetidas} filas repetidas dentro de una misma planilla (se conservó la primera)" if repetidas else ""))


def cargar_cadenas(db) -> None:
    import json
    from portal.cadenas import CADENAS
    for c in CADENAS:
        db.execute("INSERT INTO cadena VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", (
            c["id"], c["nombre"], c["categoria"], int(c.get("piloto", False)), c["cobertura"], c["descripcion"],
            json.dumps(c.get("mecon", []), ensure_ascii=False), json.dumps(c.get("cultivos", []), ensure_ascii=False),
            json.dumps(c.get("ciiu", []), ensure_ascii=False), json.dumps(c.get("rubros", []), ensure_ascii=False),
            json.dumps(c.get("provincias", []), ensure_ascii=False), "\n".join(c.get("limitaciones", []))))


CARGADORES = [
    ("MECON – datasets sectoriales", cargar_mecon),
    ("Agricultura – estimaciones agrícolas", cargar_estimaciones),
    ("OEDE – empleo, remuneraciones y empresas", cargar_oede),
    ("INDEC – exportaciones por provincia de origen", cargar_exportaciones),
    ("INV – microdatos vitivinícolas", cargar_inv),
    ("Mercado Central – precios mayoristas", cargar_mercado_central),
]


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--datos", type=Path, default=Path(__file__).parent / "datos")
    args = ap.parse_args()
    raiz = args.datos / "fuentes_regionales"
    if not raiz.exists():
        log(f"No existe {raiz}: no hay archivos de origen para el observatorio")
        return 1
    destino, tmp = args.datos / "observatorio.sqlite", args.datos / "observatorio.sqlite.tmp"
    tmp.unlink(missing_ok=True)
    db = sqlite3.connect(tmp)
    db.executescript(ESQUEMA)
    reg = Registro(db, raiz)
    for nombre, fn in CARGADORES:
        t = time.time()
        log(f"Cargando {nombre}…")
        fn(db, reg, raiz)
        db.commit()
        log(f"  listo en {time.time() - t:.0f}s")
    cargar_cadenas(db)
    db.executescript("""
        CREATE INDEX hecho_fecha ON hecho_sectorial(variable_id, fecha);
        CREATE INDEX prod_cultivo ON produccion_agricola(cultivo, anio);
        CREATE INDEX empleo_ciiu ON empleo_rama(variable, ciiu, periodo);
        CREATE INDEX expo_rubro ON exportacion_origen(rubro, anio);
        CREATE INDEX mayorista_especie ON precio_mayorista(especie, fecha);
        ANALYZE;
    """)
    db.commit()
    for tabla, n in db.execute("""SELECT tabla, SUM(registros) FROM fuente_archivo GROUP BY tabla ORDER BY tabla"""):
        log(f"  {tabla:<24} {n:>10,} registros")
    db.close()
    for _ in range(30):
        try:
            os.replace(tmp, destino)
            break
        except PermissionError:
            time.sleep(1)
    else:
        raise RuntimeError(f"No se pudo reemplazar {destino}; la base nueva quedó en {tmp}")
    log(f"Observatorio listo: {destino} ({destino.stat().st_size / 1e6:.0f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
