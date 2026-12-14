"""
Descargas a pedido: arma archivos CSV o XLSX con series del portal o con tablas del observatorio regional.

No usa ningún modelo de IA: el chat solo elige qué pedir; acá se valida todo (tablas y columnas de una lista cerrada,
consultas parametrizadas) y se lee de las bases en modo solo lectura. Cada archivo lleva sus metadatos y fuentes:
en XLSX, una hoja "metadatos"; en CSV, las primeras líneas comentadas con #.
"""

from __future__ import annotations

import csv
import re
import uuid
from datetime import date, datetime
from pathlib import Path

from portal import transformaciones as tr

LIMITE_FILAS = {"csv": 1_000_000, "xlsx": 300_000}
MAX_SERIES = 60
ID_VALIDO = re.compile(r"^[0-9a-f]{32}\.(csv|xlsx)$")

# Tablas del observatorio que se pueden exportar. Filtros: "texto" = contiene (sin distinguir mayúsculas),
# "exacto" = igual, "prefijo" = empieza con. "tiempo" = columna para desde/hasta (fecha AAAA-MM-DD o año).
TABLAS = {
    "precio_mayorista": {
        "descripcion": "Precios mayoristas diarios de frutas y hortalizas en el Mercado Central de Buenos Aires ($ por bulto y por kg).",
        "tiempo": ("fecha", "fecha"),
        "filtros": {"especie": "texto", "variedad": "texto", "rubro": "exacto", "procedencia": "texto"},
        "valores": "especie",
    },
    "produccion_agricola": {
        "descripcion": "Estimaciones agrícolas por departamento y campaña (MAGyP): superficie sembrada y cosechada, producción y rendimiento.",
        "tiempo": ("anio", "anio"),
        "filtros": {"cultivo": "texto", "provincia": "texto", "departamento": "texto"},
        "valores": "cultivo",
    },
    "exportacion_origen": {
        "descripcion": "Exportaciones por provincia de origen, rubro y país de destino (INDEC, anual, USD FOB y kg).",
        "tiempo": ("anio", "anio"),
        "filtros": {"provincia": "texto", "rubro_nombre": "texto", "rubro": "exacto", "pais": "texto"},
        "valores": "rubro_nombre",
    },
    "empleo_rama": {
        "descripcion": ("Empleo registrado, empresas y remuneración por provincia y rama CIIU a 3 dígitos (OEDE, trimestral). "
                        "variable: empleo | empresas | remuneracion. provincia_id: código INDEC de 2 dígitos."),
        "tiempo": ("periodo", "fecha"),
        "filtros": {"variable": "exacto", "provincia_id": "exacto", "jurisdiccion": "texto", "ciiu": "prefijo"},
        "valores": "variable",
        "unir": "LEFT JOIN rama_ciiu r USING (ciiu)",
        "extra": "r.descripcion AS ciiu_descripcion",
    },
    "hecho_sectorial": {
        "descripcion": ("Indicadores sectoriales del Ministerio de Economía (producción, consumo, exportaciones, precios por "
                        "producto). Conviene filtrar por producto e indicador."),
        "tiempo": ("fecha", "fecha"),
        "filtros": {"producto": "texto", "indicador": "texto", "sector": "texto", "alcance_nombre": "texto", "variable_id": "exacto"},
        "valores": "producto",
        "unir": "JOIN mecon_variable m USING (variable_id)",
        "extra": "m.sector, m.producto, m.indicador, m.unidad, m.frecuencia",
        "columnas_union": {"producto": "m.producto", "indicador": "m.indicador", "sector": "m.sector"},
        "archivo": "m.archivo_id",
    },
    "vitivinicola_superficie": {
        "descripcion": "Superficie de viñedos por departamento, variedad y color (INV, anual).",
        "tiempo": ("anio", "anio"),
        "filtros": {"provincia": "texto", "departamento": "texto", "variedad": "texto", "color": "texto"},
        "valores": "variedad",
    },
    "vitivinicola_uva": {
        "descripcion": "Cosecha de uva por departamento, variedad y destino en quintales (INV, anual).",
        "tiempo": ("anio", "anio"),
        "filtros": {"provincia": "texto", "departamento": "texto", "variedad": "texto", "destino": "texto"},
        "valores": "variedad",
    },
}


class ErrorExportacion(ValueError):
    pass


VIGENCIA_HORAS = 48          # las descargas se borran pasado este plazo (se pueden volver a generar)


def _dir() -> Path:
    from portal import informes
    d = informes.DIR / "descargas"
    d.mkdir(parents=True, exist_ok=True)
    return d


def limpiar() -> int:
    import time
    limite = time.time() - VIGENCIA_HORAS * 3600
    borrados = 0
    for f in _dir().iterdir():
        if f.is_file() and f.stat().st_mtime < limite:
            f.unlink(missing_ok=True)
            borrados += 1
    return borrados


def ruta(nombre: str) -> Path | None:
    if not ID_VALIDO.match(nombre or ""):
        return None
    p = _dir() / nombre
    return p if p.exists() else None


def _columna(tabla: str, col: str) -> str:
    return TABLAS[tabla].get("columnas_union", {}).get(col, f"t.{col}")


def _where(tabla: str, filtros: dict | None, desde, hasta):
    spec = TABLAS[tabla]
    where, params = [], []
    for col, valor in (filtros or {}).items():
        modo = spec["filtros"].get(col)
        if not modo:
            raise ErrorExportacion(f"Filtro no admitido en {tabla}: {col}. Admitidos: {', '.join(spec['filtros'])}")
        valores = valor if isinstance(valor, list) else [valor]
        partes = []
        for v in valores[:30]:
            v = str(v)
            if modo == "texto":
                partes.append(f"{_columna(tabla, col)} LIKE ?")
                params.append(f"%{v}%")
            elif modo == "prefijo":
                partes.append(f"{_columna(tabla, col)} LIKE ?")
                params.append(f"{v}%")
            else:
                partes.append(f"{_columna(tabla, col)} = ?")
                params.append(v)
        if partes:
            where.append("(" + " OR ".join(partes) + ")")
    col_t, tipo_t = spec["tiempo"]
    for limite, op in ((desde, ">="), (hasta, "<=")):
        if limite:
            v = int(str(limite)[:4]) if tipo_t == "anio" else str(limite)
            where.append(f"t.{col_t} {op} ?")
            params.append(v)
    return (" WHERE " + " AND ".join(where)) if where else "", params


def describir_tabla(con, tabla: str, buscar: str | None = None) -> dict:
    """Columnas, cantidad de filas, rango temporal y valores disponibles de la columna principal (para elegir filtros)."""
    if tabla not in TABLAS:
        raise ErrorExportacion(f"Tabla inexistente: {tabla}. Opciones: {', '.join(TABLAS)}")
    spec = TABLAS[tabla]
    columnas = [r[1] for r in con.execute(f"PRAGMA table_info({tabla})") if r[1] != "archivo_id"]
    col_t = spec["tiempo"][0]
    rango = con.execute(f"SELECT MIN({col_t}), MAX({col_t}) FROM {tabla}").fetchone()
    vcol = spec["valores"]
    origen = f"{tabla} t {spec.get('unir', '')}"
    vexpr = _columna(tabla, vcol)
    sql = f"SELECT {vexpr} AS v, COUNT(*) AS n FROM {origen}"
    params = []
    if buscar:
        sql += f" WHERE {vexpr} LIKE ?"
        params.append(f"%{buscar}%")
    sql += " GROUP BY 1 ORDER BY 2 DESC LIMIT 60"
    valores = [{"valor": v, "filas": n} for v, n in con.execute(sql, params)]
    return {"tabla": tabla, "descripcion": spec["descripcion"], "columnas": columnas, "filtros": spec["filtros"],
            "desde_hasta_sobre": col_t, "rango": list(rango), "valores_de": vcol, "valores": valores}


def contar_tabla(con, tabla: str, filtros: dict | None, desde=None, hasta=None) -> int:
    spec = TABLAS[tabla]
    where, params = _where(tabla, filtros, desde, hasta)
    return con.execute(f"SELECT COUNT(*) FROM {tabla} t {spec.get('unir', '')}{where}", params).fetchone()[0]


# ---------------------------------------------------------------- escritura

def _escribir(nombre_base: str, formato: str, columnas: list[str], filas, metadatos: list[tuple[str, str]],
              fuentes: list[list] | None = None) -> tuple[str, int]:
    if formato not in LIMITE_FILAS:
        raise ErrorExportacion("formato debe ser 'csv' o 'xlsx'.")
    limpiar()
    archivo = f"{uuid.uuid4().hex}.{formato}"
    destino = _dir() / archivo
    tmp = destino.with_suffix(".tmp")
    n = 0
    if formato == "csv":
        with open(tmp, "w", newline="", encoding="utf-8-sig") as f:
            for k, v in metadatos:
                f.write(f"# {k}: {v}\n")
            w = csv.writer(f)
            w.writerow(columnas)
            for fila in filas:
                w.writerow(fila)
                n += 1
    else:
        from openpyxl import Workbook
        from openpyxl.cell import WriteOnlyCell
        from openpyxl.styles import Font
        wb = Workbook(write_only=True)
        hoja = wb.create_sheet("datos")
        negrita = Font(bold=True)

        def cab(valores):
            celdas = []
            for v in valores:
                c = WriteOnlyCell(hoja if valores is columnas else meta, value=v)
                c.font = negrita
                celdas.append(c)
            return celdas

        hoja.append(cab(columnas))
        for fila in filas:
            hoja.append([datetime.fromisoformat(v) if isinstance(v, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) else v
                         for v in fila])
            n += 1
        meta = wb.create_sheet("metadatos")
        for k, v in metadatos:
            meta.append([k, v])
        if fuentes:
            meta.append([])
            meta.append(cab(fuentes[0]))
            for f in fuentes[1:]:
                meta.append(f)
        wb.save(tmp)
    tmp.replace(destino)
    return archivo, n


def exportar_series(con, ids: list[str], formato: str = "xlsx", transformacion: str = "nivel", desde: str | None = None,
                    hasta: str | None = None, disposicion: str = "ancha") -> dict:
    if not ids:
        raise ErrorExportacion("Indicá al menos una serie.")
    ids = list(dict.fromkeys(ids))[:MAX_SERIES]
    cargar = lambda sid: _cargar(con, sid)
    series = []
    for sid in ids:
        meta, datos = cargar(sid)
        if transformacion and transformacion != "nivel":
            fila = con.execute("SELECT * FROM clasificacion WHERE serie_id = ?", (sid,)).fetchone()
            res = tr.aplicar(transformacion, datos, meta, dict(fila) if fila else None, cargar)
            datos, unidad = res["datos"], res.get("unidad") or meta.get("unidad")
        else:
            unidad = meta.get("unidad")
        datos = [p for p in datos if (not desde or p[0] >= desde) and (not hasta or p[0] <= hasta) and p[1] is not None]
        series.append((meta, unidad, datos))
    op = tr.OPERACIONES.get(transformacion or "nivel", ("Nivel",))[0]
    if disposicion == "larga":
        columnas = ["fecha", "serie_id", "titulo", "valor", "unidad"]
        filas = ([f[:10], m["id"], m["titulo"], v, u] for m, u, d in series for f, v in d)
    else:
        fechas = sorted({f for _, _, d in series for f, _ in d})
        mapas = [dict(d) for _, _, d in series]
        columnas = ["fecha"] + [m["id"] for m, _, _ in series]
        filas = ([f[:10]] + [mp.get(f) for mp in mapas] for f in fechas)
    metadatos = [("Monitor Económico Argentina", f"descarga del {date.today().isoformat()}"),
                 ("Transformación", op), ("Período", f"{desde or 'inicio'} a {hasta or 'último dato'}")]
    fuentes = [["serie_id", "titulo", "fuente", "unidad", "frecuencia", "origen", "primer dato", "último dato"]]
    for m, u, d in series:
        fuentes.append([m["id"], m["titulo"], m["fuente"], u, m["frecuencia"], m.get("origen"),
                        d[0][0][:10] if d else None, d[-1][0][:10] if d else None])
        if formato == "csv":
            metadatos.append((m["id"], f"{m['titulo']} | {m['fuente']} | {u} | {m['frecuencia']}"))
    archivo, n = _escribir("series", formato, columnas, filas, metadatos, fuentes)
    return {"archivo": archivo, "formato": formato, "filas": n, "series": len(series),
            "detalle": [{"id": m["id"], "titulo": m["titulo"], "datos": len(d)} for m, _, d in series]}


def exportar_tabla(con, tabla: str, formato: str = "xlsx", filtros: dict | None = None, desde=None, hasta=None) -> dict:
    if tabla not in TABLAS:
        raise ErrorExportacion(f"Tabla inexistente: {tabla}. Opciones: {', '.join(TABLAS)}")
    spec = TABLAS[tabla]
    where, params = _where(tabla, filtros, desde, hasta)
    total = con.execute(f"SELECT COUNT(*) FROM {tabla} t {spec.get('unir', '')}{where}", params).fetchone()[0]
    if total == 0:
        raise ErrorExportacion("Con esos filtros no hay filas. Revisá los valores con describir_tabla.")
    limite = LIMITE_FILAS[formato]
    if total > limite:
        raise ErrorExportacion(f"Son {total:,} filas; el máximo para {formato.upper()} es {limite:,}. Acotá con filtros o período"
                               + (" o pedí CSV." if formato == "xlsx" and total <= LIMITE_FILAS["csv"] else "."))
    columnas = [r[1] for r in con.execute(f"PRAGMA table_info({tabla})") if r[1] != "archivo_id"]
    extra = spec.get("extra")
    arch = spec.get("archivo", "t.archivo_id")
    select = ", ".join(f"t.{c}" for c in columnas) + (f", {extra}" if extra else "") + f", {arch} AS archivo_id"
    cur = con.execute(f"SELECT {select} FROM {tabla} t {spec.get('unir', '')}{where} ORDER BY t.{spec['tiempo'][0]}", params)
    nombres = [d[0] for d in cur.description]
    i_arch = nombres.index("archivo_id")

    def filas():
        for f in cur:
            yield list(f[:i_arch]) + list(f[i_arch + 1:])

    cols = nombres[:i_arch] + nombres[i_arch + 1:]
    metadatos = [("Monitor Económico Argentina", f"descarga del {date.today().isoformat()}"),
                 ("Tabla", f"{tabla}: {spec['descripcion']}"),
                 ("Filtros", ", ".join(f"{k}={v}" for k, v in (filtros or {}).items()) or "ninguno"),
                 ("Período", f"{desde or 'inicio'} a {hasta or 'último dato'}")]
    # las fuentes se completan después de recorrer las filas: se escriben en una segunda pasada solo para XLSX
    if formato == "csv":
        archivos = con.execute(f"SELECT DISTINCT {arch} FROM {tabla} t {spec.get('unir', '')}{where}", params).fetchall()
        for (aid,) in archivos[:40]:
            r = con.execute("SELECT organismo, archivo, url FROM fuente_archivo WHERE id = ?", (aid,)).fetchone()
            if r:
                metadatos.append(("Fuente", f"{r[0]} - {r[1]} - {r[2]}"))
        archivo, n = _escribir(tabla, formato, cols, filas(), metadatos)
    else:
        archivos = con.execute(f"SELECT DISTINCT {arch} FROM {tabla} t {spec.get('unir', '')}{where}", params).fetchall()
        fuentes = [["organismo", "conjunto", "archivo", "url", "publicado", "sha256"]]
        for (aid,) in archivos[:200]:
            r = con.execute("SELECT organismo, conjunto, archivo, url, publicado, sha256 FROM fuente_archivo WHERE id = ?", (aid,)).fetchone()
            if r:
                fuentes.append(list(r))
        archivo, n = _escribir(tabla, formato, cols, filas(), metadatos, fuentes)
    return {"archivo": archivo, "formato": formato, "filas": n, "tabla": tabla}


def _cargar(con, sid: str):
    meta = con.execute("SELECT * FROM series WHERE id = ?", (sid,)).fetchone()
    if not meta:
        raise ErrorExportacion(f"No existe la serie {sid}")
    return dict(meta), [[f, v] for f, v in con.execute("SELECT fecha, valor FROM valores WHERE serie_id = ? ORDER BY fecha", (sid,))]
