"""
Unifica todo lo descargado por descargar_series.py en una base SQLite para el portal.

  datos/portal.sqlite
    series   catálogo unificado (id, fuente, categoría, título, unidad, frecuencia, rango, último valor)
    valores  (serie_id, fecha, valor)
    buscador índice FTS5 para búsqueda de texto
    fuentes  resumen por fuente y fecha de construcción

Se construye en un archivo temporal y se reemplaza al final, así el portal puede
seguir sirviendo mientras se reconstruye.

Uso:  python construir_base.py [--datos ./datos]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import os
import sqlite3
import sys
import time
from pathlib import Path

csv.field_size_limit(min(sys.maxsize, 2**31 - 1))

FRECUENCIAS_ISO = {
    "R/P1D": "Diaria", "R/P1W": "Semanal", "R/P2W": "Quincenal", "R/P1M": "Mensual",
    "R/P3M": "Trimestral", "R/P6M": "Semestral", "R/P1Y": "Anual",
}
FRECUENCIAS_BCRA = {"D": "Diaria", "S": "Semanal", "M": "Mensual", "T": "Trimestral", "A": "Anual"}

# Temas del Banco Mundial según el prefijo del código de indicador
TEMAS_WB = {
    "NY": "Cuentas nacionales", "NV": "Cuentas nacionales", "NE": "Cuentas nacionales",
    "FP": "Precios", "PA": "Precios y tipo de cambio", "FM": "Monetario", "FR": "Financiero",
    "FS": "Financiero", "FB": "Financiero", "FD": "Financiero", "CM": "Mercado de capitales",
    "GC": "Fiscal", "DT": "Deuda externa", "BX": "Balanza de pagos", "BM": "Balanza de pagos",
    "BN": "Balanza de pagos", "TX": "Comercio exterior", "TM": "Comercio exterior",
    "TG": "Comercio exterior", "SL": "Trabajo", "SI": "Pobreza y distribución",
    "SP": "Población", "SH": "Salud", "SE": "Educación", "EG": "Energía", "EN": "Ambiente",
    "AG": "Agro", "IC": "Clima de negocios", "IT": "Infraestructura", "IS": "Infraestructura",
    "IQ": "Gobernanza", "MS": "Defensa", "ST": "Turismo", "IP": "Innovación", "GB": "Innovación",
    "ER": "Ambiente", "EP": "Energía", "SN": "Nutrición", "SM": "Migración", "VC": "Seguridad",
}

ESQUEMA = """
PRAGMA journal_mode = OFF;
PRAGMA synchronous = OFF;
CREATE TABLE series (
    id TEXT PRIMARY KEY,
    fuente TEXT NOT NULL,
    categoria TEXT,
    titulo TEXT NOT NULL,
    descripcion TEXT,
    unidad TEXT,
    frecuencia TEXT,
    origen TEXT,
    inicio TEXT, fin TEXT, n INTEGER,
    ultimo_valor REAL, valor_anterior REAL
);
CREATE TABLE valores (
    serie_id TEXT NOT NULL,
    fecha TEXT NOT NULL,
    valor REAL,
    PRIMARY KEY (serie_id, fecha)
) WITHOUT ROWID;
CREATE TABLE fuentes (fuente TEXT PRIMARY KEY, nombre TEXT, url TEXT, series INTEGER, datos INTEGER, actualizado TEXT);
"""

NOMBRES_FUENTE = {
    "INDEC": ("INDEC – API oficial y CSV públicos", "https://api.indec.gob.ar"),
    "BCRA": ("BCRA – Estadísticas monetarias", "https://api.bcra.gob.ar"),
    "BCRA Cambiario": ("BCRA – Estadísticas cambiarias", "https://api.bcra.gob.ar"),
    "Datos Argentina": ("Datos Argentina – Series de Tiempo", "https://datos.gob.ar/series"),
    "ArgentinaDatos": ("ArgentinaDatos (no oficial)", "https://argentinadatos.com"),
    "Banco Mundial": ("Banco Mundial – WDI", "https://data.worldbank.org/country/argentina"),
    "FMI": ("FMI – DataMapper", "https://www.imf.org/external/datamapper"),
}


FECHA_MAXIMA = f"{int(time.strftime('%Y')) + 6}-12-31"


def log(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def num(x):
    if x is None or x == "":
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v == v else None  # descarta NaN


class Constructor:
    def __init__(self, db: sqlite3.Connection):
        self.db = db
        self.lote: list[tuple] = []
        self.vistos: set[str] = set()

    def serie(self, **meta) -> None:
        cols = ["id", "fuente", "categoria", "titulo", "descripcion", "unidad", "frecuencia", "origen"]
        self.db.execute(
            f"INSERT OR IGNORE INTO series ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
            [meta.get(c) for c in cols],
        )

    def valor(self, serie_id: str, fecha: str, valor, horizonte: str | None = None) -> None:
        v = num(valor)
        # descarta fechas mal cargadas en origen (p. ej. 2118); admite valores programados de hasta 6 años y,
        # en tablas de proyección declaradas (p. ej. "proyecciones_poblacion_..._2022_2040"), hasta su horizonte
        if v is None or not fecha or fecha[:10] > (horizonte or FECHA_MAXIMA):
            return
        self.lote.append((serie_id, fecha[:10], v))
        if len(self.lote) >= 200_000:
            self.vaciar()

    def vaciar(self) -> None:
        if self.lote:
            self.db.executemany("INSERT OR REPLACE INTO valores VALUES (?,?,?)", self.lote)
            self.lote.clear()


# --------------------------------------------------------------------------- fuentes

def cargar_bcra(c: Constructor, d: Path) -> None:
    base = d / "bcra_monetarias"
    if not (base / "_variables.csv").exists():
        return
    with (base / "_variables.csv").open(encoding="utf-8") as fh:
        for v in csv.DictReader(fh):
            archivo = base / "series" / f"{v['idVariable']}.csv"
            if not archivo.exists():
                continue
            sid = f"bcra:{v['idVariable']}"
            c.serie(id=sid, fuente="BCRA", categoria=v["categoria"], titulo=v["descripcion"].strip(),
                    descripcion=f"{v['tipoSerie']} · moneda {v['moneda']}", unidad=v["unidadExpresion"],
                    frecuencia=FRECUENCIAS_BCRA.get(v["periodicidad"], v["periodicidad"]),
                    origen=f"api.bcra.gob.ar/estadisticas/v4.0/monetarias/{v['idVariable']}")
            with archivo.open(encoding="utf-8") as fs:
                for r in csv.DictReader(fs):
                    c.valor(sid, r["fecha"], r["valor"])


def cargar_bcra_cambiario(c: Constructor, d: Path) -> None:
    base = d / "bcra_cambiarias"
    if not (base / "_divisas.csv").exists():
        return
    with (base / "_divisas.csv").open(encoding="utf-8") as fh:
        for m in csv.DictReader(fh):
            archivo = base / "series" / f"{m['codigo']}.csv"
            if not archivo.exists():
                continue
            sid = f"bcrafx:{m['codigo']}"
            c.serie(id=sid, fuente="BCRA Cambiario", categoria="Cotizaciones de monedas",
                    titulo=f"{m['denominacion'].strip().title()} ({m['codigo']}) – cotización en pesos",
                    descripcion="Tipo de cotización BCRA (pesos por unidad de moneda)",
                    unidad="Pesos por unidad", frecuencia="Diaria",
                    origen=f"api.bcra.gob.ar/estadisticascambiarias/v1.0/Cotizaciones/{m['codigo']}")
            with archivo.open(encoding="utf-8") as fs:
                for r in csv.DictReader(fs):
                    c.valor(sid, r["fecha"], r["tipoCotizacion"])


def cargar_datos_ar(c: Constructor, d: Path) -> None:
    base = d / "datos_argentina"
    meta, valores = base / "series-tiempo-metadatos.csv", base / "series-tiempo.csv"
    if not meta.exists() or not valores.exists():
        return
    with meta.open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            desc = (r["serie_descripcion"] or "").strip()
            c.serie(id=f"dar:{r['serie_id']}", fuente="Datos Argentina",
                    categoria=(r["dataset_tema"] or "Sin tema").strip(),
                    titulo=desc or r["serie_titulo"],
                    descripcion=f"{r['dataset_titulo']} · {r['dataset_fuente']}".strip(" ·"),
                    unidad=r["serie_unidades"],
                    frecuencia=FRECUENCIAS_ISO.get(r["indice_tiempo_frecuencia"], r["indice_tiempo_frecuencia"]),
                    origen=f"apis.datos.gob.ar/series/api/series/?ids={r['serie_id']}")
    n = 0
    with valores.open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            c.valor(f"dar:{r['serie_id']}", r["indice_tiempo"], r["valor"])
            n += 1
            if n % 1_000_000 == 0:
                log(f"  Datos Argentina: {n:,} filas")


CASAS_DOLAR = {"bolsa": "MEP (bolsa)", "contadoconliqui": "contado con liqui (CCL)"}


def cargar_argentinadatos(c: Constructor, d: Path) -> None:
    base = d / "argentinadatos"
    origen = "api.argentinadatos.com/v1"

    simples = {
        "inflacion_mensual": ("Inflación mensual (IPC, var. % mensual)", "Precios", "%", "Mensual"),
        "inflacion_interanual": ("Inflación interanual (IPC, var. % i.a.)", "Precios", "%", "Mensual"),
        "uva": ("Unidad de Valor Adquisitivo (UVA)", "Precios", "Pesos", "Diaria"),
        "riesgo_pais": ("Riesgo país (EMBI Argentina)", "Financiero", "Puntos básicos", "Diaria"),
        "tasas_depositos_30_dias": ("Tasa de depósitos a 30 días", "Tasas", "Tasa (proporción)", "Diaria"),
    }
    for nombre, (titulo, cat, unidad, frec) in simples.items():
        archivo = base / f"{nombre}.csv"
        if not archivo.exists():
            continue
        sid = f"adat:{nombre}"
        c.serie(id=sid, fuente="ArgentinaDatos", categoria=cat, titulo=titulo, unidad=unidad,
                frecuencia=frec, origen=origen)
        with archivo.open(encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                c.valor(sid, r["fecha"], r["valor"])

    # Dólares: una serie por casa (blue, oficial, MEP, CCL, cripto…) y por punta (compra / venta)
    archivo = base / "cotizaciones_dolares.csv"
    if archivo.exists():
        vistos = set()
        with archivo.open(encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                casa = r["casa"]
                for punta in ("venta", "compra"):
                    sid = f"adat:dolar_{casa}_{punta}"
                    if sid not in vistos:
                        vistos.add(sid)
                        c.serie(id=sid, fuente="ArgentinaDatos", categoria="Dólar",
                                titulo=f"Dólar {CASAS_DOLAR.get(casa, casa)} – {punta}", unidad="Pesos por dólar",
                                frecuencia="Diaria", origen=f"{origen}/cotizaciones/dolares/{casa}")
                    c.valor(sid, r["fecha"], r[punta])


def cargar_banco_mundial(c: Constructor, d: Path) -> None:
    base = d / "banco_mundial"
    datos = next(base.glob("API_ARG_*.csv"), None) if base.exists() else None
    if not datos:
        return
    notas = {}
    meta = next(base.glob("Metadata_Indicator_*.csv"), None)
    if meta:
        with meta.open(encoding="utf-8-sig") as fh:
            for r in csv.DictReader(fh):
                notas[r["INDICATOR_CODE"]] = (r.get("SOURCE_NOTE") or "")[:600]
    with datos.open(encoding="utf-8-sig") as fh:
        for _ in range(4):  # encabezado del Banco Mundial
            next(fh)
        for r in csv.DictReader(fh):
            cod = r["Indicator Code"]
            anios = {k: v for k, v in r.items() if k and k.isdigit() and v}
            if not anios:
                continue
            sid = f"wb:{cod}"
            nombre = r["Indicator Name"]
            unidad = nombre[nombre.rfind("(") + 1:-1] if nombre.endswith(")") else None
            c.serie(id=sid, fuente="Banco Mundial", categoria=TEMAS_WB.get(cod[:2], "Otros"),
                    titulo=nombre, descripcion=notas.get(cod), unidad=unidad, frecuencia="Anual",
                    origen=f"api.worldbank.org/v2/country/ARG/indicator/{cod}")
            for anio, v in anios.items():
                c.valor(sid, f"{anio}-01-01", v)


def cargar_fmi(c: Constructor, d: Path) -> None:
    base = d / "fmi"
    datos, meta = base / "datamapper_argentina.csv", base / "_indicadores.csv"
    if not datos.exists() or not meta.exists():
        return
    with meta.open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            c.serie(id=f"fmi:{r['indicador']}", fuente="FMI", categoria=r.get("dataset") or "WEO",
                    titulo=r.get("label") or r["indicador"], descripcion=r.get("description"),
                    unidad=r.get("unit"), frecuencia="Anual",
                    origen=f"imf.org/external/datamapper/api/v1/{r['indicador']}/ARG")
    with datos.open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            c.valor(f"fmi:{r['indicador']}", f"{r['anio']}-01-01", r["valor"])


# --------------------------------------------------------------------------- INDEC

def num_ar(x):
    """Número en formato argentino del CSV de INDEC (coma decimal, 'NA')."""
    if x is None:
        return None
    return num(str(x).strip().replace(".", "").replace(",", ".")) if "," in str(x) else num(x)


IPC_MEDIDAS = {
    "Indice_IPC": ("indice", "Índice", "Índice base dic-2016=100"),
    "v_m_IPC": ("vm", "Var. % mensual", "%"),
    "v_i_a_IPC": ("via", "Var. % interanual", "%"),
}


def cargar_indec_csv(c: Constructor, d: Path) -> None:
    """IPC desde los CSV públicos de INDEC. IDs legibles: indec:ipc:<codigo>:<region>:<medida>."""
    base = d / "indec_csv"
    if (d / "indec_api" / "ipc_nacional.csv").exists():
        log("  IPC ya viene por la API de INDEC: se omite el CSV")
        return
    vistos = set()
    for archivo, col_desc in (("serie_ipc_divisiones.csv", "Descripcion"), ("serie_ipc_aperturas.csv", "Descripcion_aperturas")):
        ruta = base / archivo
        if not ruta.exists():
            continue
        with ruta.open(encoding="latin-1") as fh:
            for r in csv.DictReader(fh, delimiter=";"):
                codigo = (r["Codigo"] or "").strip()
                desc = (r.get(col_desc) or "").strip()
                clasif = (r["Clasificador"] or "").strip()
                if not desc:  # Bienes / Servicios / Estacional / Núcleo / Regulados
                    desc = {"B": "Bienes", "S": "Servicios"}.get(codigo, codigo)
                desc = desc[:1].upper() + desc[1:].lower() if desc.isupper() else desc
                region = r["Region"].strip()
                p = r["Periodo"].strip()
                fecha = f"{p[:4]}-{p[4:6]}-01"
                for col, (sufijo, nombre_medida, unidad) in IPC_MEDIDAS.items():
                    sid = f"indec:ipc:{codigo}:{region}:{sufijo}"
                    if sid not in vistos:
                        vistos.add(sid)
                        c.serie(id=sid, fuente="INDEC", categoria=f"Precios – IPC ({clasif})",
                                titulo=f"IPC {desc} – {region} – {nombre_medida}",
                                descripcion=f"Índice de precios al consumidor. {clasif}. Región {region}.",
                                unidad=unidad, frecuencia="Mensual",
                                origen="www.indec.gob.ar/ftp/cuadros/economia/" + archivo)
                    c.valor(sid, fecha, num_ar(r[col]))


COLS_TIEMPO = {"periodo", "anio", "mes", "trimestre", "semestre", "fecha"}
COLS_NO_DIMENSION = {"observaciones", "unidad_de_medida"}
COLS_SOLO_CLAVE = {"clasificador", "nivel", "cuadro_web", "operativo", "rmba"}  # distinguen series pero no van al título


def fecha_indec(r: dict) -> tuple[str | None, str]:
    """Devuelve (fecha ISO, frecuencia) a partir de las columnas de tiempo de una fila de la API de INDEC."""
    low = {k.lower(): v for k, v in r.items()}
    anio = num(low.get("anio"))
    if anio:
        a = int(anio)
        if num(low.get("mes")):
            return f"{a}-{int(float(low['mes'])):02d}-01", "Mensual"
        if num(low.get("trimestre")):
            return f"{a}-{(int(float(low['trimestre'])) - 1) * 3 + 1:02d}-01", "Trimestral"
        if num(low.get("semestre")):
            return f"{a}-{(int(float(low['semestre'])) - 1) * 6 + 1:02d}-01", "Semestral"
        return f"{a}-01-01", "Anual"
    f = str(low.get("fecha") or "").strip()
    if f:
        if f.replace(".0", "").isdigit() and len(f.replace(".0", "")) == 4:
            return f"{f[:4]}-01-01", "Anual"
        return f[:10], "Anual"
    return None, ""


# Títulos cortos para que la serie se entienda sola en leyendas y tarjetas
TITULOS_INDEC = {
    "ipi_manufacturero": "IPI manufacturero", "ipi_minero": "IPI minero", "ipc_nacional": "IPC",
    "valorizacion_canastas_cba_cbt": "Canastas CBA/CBT", "indice_salarios": "Índice de salarios",
    "icc_precios_construccion": "Costo de la construcción", "sipm_precios_mayoristas": "Precios mayoristas (SIPM)",
    "redeterminacion_precios_contratos_obras_publicas": "Redeterminación obra pública",
    "estimador-mensual-de-actividad-economica-nivel-general": "EMAE",
    "estimador-mensual-de-actividad-economica-sectores": "EMAE por sector",
    "pobreza_eph": "Pobreza (EPH)", "mercado_trabajo_eph": "Mercado de trabajo (EPH)",
    "canasta-crianza": "Canasta de crianza", "comercio_exterior_exportacion_bienes": "Exportaciones",
    "comercio_exterior_importacion_bienes": "Importaciones",
    "estimaciones_poblacion_departamento_2022_2035": "Población por departamento",
    "proyecciones_poblacion_jurisdiccion_2022_2040": "Población por provincia",
    "proyecciones_poblacion_nacional_2022_2040": "Población nacional",
}
UNIDADES_INDEC = {"poblacion": "Personas", "valor_fob": "USD FOB", "valor_cif": "USD CIF",
                  "peso_neto": "Kilogramos", "peso neto": "Kilogramos"}


CODIGOS_TIPO = {
    "v_m": "Var. % mensual", "v_ia": "Var. % interanual", "v_acum": "Var. % acumulada en el año",
    "indice": "Índice", "incidencia": "Incidencia mensual", "incidencia_m": "Incidencia mensual",
    "incidencia_ia": "Incidencia interanual", "incidencia_acum": "Incidencia acumulada",
}
VALORES_LEGIBLES = {"T_31_A": "Total 31 aglomerados"}
PARTES_COLUMNA = {"bys": "Bienes y servicios", "cuid": "Cuidado", "tot": "Total", "men1": "menores de 1 año",
                  "1a3": "1 a 3 años", "4a5": "4 a 5 años", "6a12": "6 a 12 años"}


def tipo_legible(codigo: str, descripcion: str) -> str:
    """'v_m' → 'Var. % mensual'; descripciones cortas se usan tal cual; las largas se reemplazan por el código."""
    if codigo.lower() in CODIGOS_TIPO:
        return CODIGOS_TIPO[codigo.lower()]
    if codigo == "Precio promedio" and descripcion:
        return f"Precio promedio ({descripcion.lower()})"
    return descripcion if descripcion and len(descripcion) <= 45 else codigo


def columna_legible(col: str) -> str:
    """'tasa_de_desocupacion' → 'Tasa de desocupación'; 'tot_men1' → 'Total – menores de 1 año'."""
    trozos = col.split("_")
    if all(t in PARTES_COLUMNA for t in trozos):
        return " – ".join(PARTES_COLUMNA[t] for t in trozos)
    texto = col.replace("_", " ")
    texto = re.sub(r"cion\b", "ción", texto)
    return texto[:1].upper() + texto[1:]


def normalizar(texto: str) -> str:
    """Sin tildes ni mayúsculas: 'NIVEL GENERAL' y 'Nivel general' dan la misma clave."""
    import unicodedata
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().casefold().strip()


def es_codigo(col: str) -> bool:
    l = col.lower()
    return l.endswith("_cod") or l.startswith("codigo") or l in ("rmba",)


def cargar_indec_api(c: Constructor, d: Path) -> None:
    """Carga genérica de las tablas de api.indec.gob.ar (formato largo) como series."""
    base = d / "indec_api"
    meta_ruta = base / "_tablas.json"
    if not meta_ruta.exists():
        return
    tablas = json.loads(meta_ruta.read_text(encoding="utf-8"))
    nomencl = {}
    ruta_nom = base / "comercio_exterior_nomenclaturas.csv"
    if ruta_nom.exists():
        with ruta_nom.open(encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                nomencl.setdefault(r["nombre_columna"].lower(), {})[r["codigo"]] = r["codigo_descripcion"]

    for nombre, meta in tablas.items():
        ruta = base / f"{nombre}.csv"
        if not ruta.exists() or nombre == "comercio_exterior_nomenclaturas":
            continue
        cols = meta["columnas"]
        tiempo = {k for k in cols if k.lower() in COLS_TIEMPO}
        pk = set(meta.get("pk") or [])
        # columnas de la clave primaria (aunque sean numéricas, como 'edad') son dimensiones, no valores
        valores = [k for k, t in cols.items() if t != "string" and k not in tiempo and k not in pk
                   and k.lower() not in COLS_NO_DIMENSION and not es_codigo(k)]
        dims = [k for k, t in cols.items() if (t == "string" or k in pk) and k not in tiempo
                and k.lower() not in COLS_NO_DIMENSION]
        corto = TITULOS_INDEC.get(nombre, meta["titulo"])
        # horizonte declarado en el nombre de las tablas de proyecciones/estimaciones de población
        m_h = re.search(r"(?:proyecciones|estimaciones).*_\d{4}_(\d{4})$", nombre)
        horizonte = f"{m_h.group(1)}-12-31" if m_h else None
        comercio = nombre.startswith("comercio_exterior_")
        n_series = 0
        acumulado: dict[tuple, float] = {}  # comercio exterior: agregados (serie, fecha) -> suma

        metas: dict[str, tuple[str, dict]] = {}
        # Si la tabla tiene columna de código, la clave no usa descripciones ni clasificadores (cambian de texto)
        if any(k.lower() in ("codigo", "codigo_apertura") for k in dims):
            dims_clave = [k for k in dims if k.lower() not in ("descripcion", "clasificador", "nivel")
                          and not k.lower().endswith("_descripcion")]
        else:
            dims_clave = dims  # sin código, la descripción es lo único que distingue (p. ej. EMAE original/desest.)
        # Dimensiones con un único valor en toda la tabla no aportan al título (sí a la clave)
        unicas = set()
        if not comercio:
            distintos: dict[str, set] = {k: set() for k in dims}
            with ruta.open(encoding="utf-8") as fh:
                for r in csv.DictReader(fh):
                    for k in dims:
                        if len(distintos[k]) < 2:
                            distintos[k].add(r.get(k))
            unicas = {k for k, s in distintos.items() if len(s) < 2}

        with ruta.open(encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                fecha, frec = fecha_indec(r)
                if not fecha:
                    continue
                if comercio:
                    # Demasiadas combinaciones rubro × subrubro × país: se agregan total, por rubro/uso económico,
                    # por subrubro/gran categoría económica (GCE) y por país
                    principal, secundaria = dims[0], (dims[1] if len(dims) > 2 else None)
                    for v in valores:
                        x = num(r.get(v))
                        if x is None:
                            continue
                        claves = [("Total",), (principal, r[principal]), ("pais_cod", r.get("pais_cod"))]
                        if secundaria:
                            claves.append((secundaria, r[secundaria]))
                        for clave in claves:
                            acumulado[(v, clave, fecha)] = acumulado.get((v, clave, fecha), 0.0) + x
                    continue
                presentes = {k: (r.get(k) or "").strip() for k in dims}
                # INDEC cambia mayúsculas y nombres entre meses ("NIVEL GENERAL"/"Nivel general"): la clave usa
                # los códigos normalizados, no las descripciones, para no partir una serie en dos
                clave = "|".join(normalizar(presentes[k]) for k in dims_clave)
                partes = []
                for k in dims:
                    val = presentes[k]
                    kl = k.lower()
                    if not val or val == "-" or kl in COLS_SOLO_CLAVE or k in unicas or kl == "tipo_de_indicador_descripcion":
                        continue
                    if es_codigo(k) and any(presentes.get(o) for o in dims if o != k and not es_codigo(o)
                                            and o.lower().replace("_nom", "") == kl.replace("_cod", "")):
                        continue
                    if es_codigo(k) and presentes.get("descripcion"):
                        continue
                    if kl == "tipo_de_indicador":
                        val = tipo_legible(val, presentes.get("tipo_de_indicador_descripcion", ""))
                    if val.isupper() and len(val) > 4:  # "NIVEL GENERAL" → "Nivel general"
                        val = val.capitalize()
                    partes.append(VALORES_LEGIBLES.get(val, val) if cols[k] == "string" else f"{k} {val.removesuffix('.0')}")
                for v in valores:
                    sid = f"indec:{nombre}:{hashlib.md5(f'{clave}|{v}'.encode()).hexdigest()[:12]}"
                    # los metadatos (título, unidad) se toman de la fila más reciente de cada serie
                    if sid not in metas or fecha >= metas[sid][0]:
                        medida = "" if v.lower() == "valor" else f" – {columna_legible(v)}"
                        metas[sid] = (fecha, dict(
                            id=sid, fuente="INDEC", categoria=meta["titulo"],
                            titulo=f"{corto} – {' · '.join(partes)}{medida}" if partes else f"{corto}{medida}",
                            descripcion=" · ".join(f"{k}: {presentes[k]}" for k in dims if presentes[k]),
                            unidad=(r.get("unidad_de_medida") or "").strip() or UNIDADES_INDEC.get(v.lower())
                            or ("%" if v.lower().startswith("tasa") else None),
                            frecuencia=frec, origen=f"api.indec.gob.ar/v1/{nombre}"))
                    c.valor(sid, fecha, r.get(v), horizonte)

        for sid, (_, m) in metas.items():
            if not m["unidad"]:  # p. ej. EMAE no trae unidad: se deduce del título
                m["unidad"] = "%" if re.search(r"\bVar", m["titulo"]) else ("Índice" if "Índice" in m["titulo"] else None)
            c.serie(**m)
        n_series += len(metas)

        for (v, clave, fecha), x in acumulado.items():
            if clave[0] == "Total":
                etiqueta, sufijo = "Total", "total"
            else:
                col, cod = clave
                etiqueta = nomencl.get(col.lower(), {}).get(cod, cod)
                sufijo = f"{col}_{cod}"
            sid = f"indec:{nombre}:{v}:{sufijo}"
            if sid not in c.vistos:
                c.vistos.add(sid)
                n_series += 1
                c.serie(id=sid, fuente="INDEC", categoria=meta["titulo"],
                        titulo=f"{corto} – {etiqueta} ({columna_legible(v)})",
                        descripcion=meta.get("descripcion"), unidad=UNIDADES_INDEC.get(v.lower(), v.replace("_", " ")),
                        frecuencia="Mensual", origen=f"api.indec.gob.ar/v1/{nombre}")
            c.valor(sid, fecha, x)
        log(f"  INDEC {nombre}: {n_series:,} series")


def cargar_planillas(c: Constructor, d: Path) -> None:
    """Planillas oficiales sin API: ITCRM (BCRA) y cuentas nacionales trimestrales (INDEC). Ver planillas.py."""
    import planillas
    base = d / "planillas"
    origen = json.loads((base / "_origen.json").read_text(encoding="utf-8")) if (base / "_origen.json").exists() else {}
    fuentes = [("bcra_itcrm.xlsx", "BCRA", "Tipo de cambio real multilateral", planillas.series_itcrm),
               ("indec_oferta_demanda.xls", "INDEC", "Cuentas nacionales – oferta y demanda globales",
                lambda r: planillas.series_cuentas_nacionales(r, base / "indec_oferta_demanda_desest.xls"))]
    for archivo, fuente, categoria, leer in fuentes:
        ruta = base / archivo
        if not ruta.exists():
            continue
        url = origen.get(archivo, {}).get("url", "")
        series = leer(ruta)
        for s in series:
            if s["id"].startswith("indec:cn:desest"):
                url_s = origen.get("indec_oferta_demanda_desest.xls", {}).get("url", url)
            else:
                url_s = url
            c.serie(id=s["id"], fuente=fuente, categoria=categoria, titulo=s["titulo"],
                    descripcion=(f"Código SCN {s['codigo']}" if s.get("codigo") else None),
                    unidad=s["unidad"], frecuencia=s["frecuencia"], origen=url_s.replace("https://", ""))
            for f, v in s["datos"]:
                c.valor(s["id"], f, v)
        log(f"  {archivo}: {len(series)} series")


CARGADORES = [
    ("INDEC API", cargar_indec_api), ("INDEC CSV", cargar_indec_csv),
    ("BCRA", cargar_bcra), ("BCRA Cambiario", cargar_bcra_cambiario),
    ("ArgentinaDatos", cargar_argentinadatos), ("Banco Mundial", cargar_banco_mundial),
    ("FMI", cargar_fmi), ("Planillas BCRA/INDEC", cargar_planillas), ("Datos Argentina", cargar_datos_ar),
]


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--datos", type=Path, default=Path(__file__).parent / "datos")
    args = ap.parse_args()

    destino = args.datos / "portal.sqlite"
    tmp = args.datos / "portal.sqlite.tmp"
    tmp.unlink(missing_ok=True)
    db = sqlite3.connect(tmp)
    db.executescript(ESQUEMA)
    c = Constructor(db)

    for nombre, fn in CARGADORES:
        t = time.time()
        log(f"Cargando {nombre}…")
        fn(c, args.datos)
        c.vaciar()
        db.commit()
        log(f"  {nombre} listo en {time.time() - t:.0f}s")

    log("Calculando rangos y últimos valores…")
    db.executescript("""
        CREATE TEMP TABLE agg AS
          SELECT serie_id, MIN(fecha) inicio, MAX(fecha) fin, COUNT(*) n FROM valores GROUP BY serie_id;
        UPDATE series SET
          inicio = (SELECT inicio FROM agg WHERE agg.serie_id = series.id),
          fin    = (SELECT fin    FROM agg WHERE agg.serie_id = series.id),
          n      = (SELECT n      FROM agg WHERE agg.serie_id = series.id);
        DELETE FROM series WHERE n IS NULL;   -- series sin datos
        UPDATE series SET
          ultimo_valor   = (SELECT valor FROM valores v WHERE v.serie_id = series.id ORDER BY fecha DESC LIMIT 1),
          valor_anterior = (SELECT valor FROM valores v WHERE v.serie_id = series.id ORDER BY fecha DESC LIMIT 1 OFFSET 1);
        CREATE INDEX series_fuente ON series(fuente, categoria);
        CREATE VIRTUAL TABLE buscador USING fts5(
          id UNINDEXED, titulo, descripcion, categoria, fuente, tokenize = 'unicode61 remove_diacritics 2');
        INSERT INTO buscador SELECT id, titulo, coalesce(descripcion,''), coalesce(categoria,''), fuente FROM series;
    """)
    ahora = time.strftime("%Y-%m-%d %H:%M")
    for fuente, (nombre, url) in NOMBRES_FUENTE.items():
        s, n = db.execute("SELECT COUNT(*), COALESCE(SUM(n),0) FROM series WHERE fuente=?", (fuente,)).fetchone()
        db.execute("INSERT INTO fuentes VALUES (?,?,?,?,?,?)", (fuente, nombre, url, s, n, ahora))
    db.commit()
    from clasificacion import clasificar  # capa temática y de calidad (tablas clasificacion y calidad)
    res = clasificar(db)
    log(f"Clasificación: {res['series']:,} series, {res['hallazgos']} hallazgos de calidad")
    db.execute("ANALYZE")
    db.close()
    for intento in range(30):  # en Windows falla si el portal justo tiene la base abierta
        try:
            os.replace(tmp, destino)
            break
        except PermissionError:
            time.sleep(1)
    else:
        raise RuntimeError(f"No se pudo reemplazar {destino}; la base nueva quedó en {tmp}")

    db = sqlite3.connect(destino)
    for fila in db.execute("SELECT fuente, series, datos FROM fuentes"):
        log(f"  {fila[0]:<16} {fila[1]:>7,} series {fila[2]:>12,} datos")
    log(f"Base lista: {destino} ({destino.stat().st_size / 1e6:.0f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
