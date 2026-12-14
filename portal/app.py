"""
Portal de series económicas de Argentina - backend.

  uvicorn portal.app:app --port 8000      (desde la carpeta datos-economia-argentina)

Lee datos/portal.sqlite (generada por construir_base.py) en modo solo lectura.
"""

from __future__ import annotations

import os
import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from fastapi import Body, FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from portal import catalogo
from portal import transformaciones as tr
from portal import regional
from portal import observatorio as obs
from portal import cadenas as cad
from portal import herramientas as hz
from portal import informes as inf
from portal import chat as asistente
from portal import exportar as exp

RAIZ = Path(__file__).resolve().parent
DB = Path(os.environ.get("PORTAL_DB", RAIZ.parent / "datos" / "portal.sqlite"))

# Tablero de monitoreo por secciones. Cada entrada: (id o tupla de ids alternativos, etiqueta);
# con varias opciones se usa la primera que exista (API de INDEC → CSV de INDEC → BCRA).
MONITOR = [
    ("Cambiario y financiero", [
        ("bcra:1", "Reservas internacionales"),
        ("bcra:5", "Dólar mayorista (A3500)"),
        ("adat:dolar_blue_venta", "Dólar blue"),
        ("adat:dolar_bolsa_venta", "Dólar MEP"),
        ("adat:dolar_contadoconliqui_venta", "Dólar CCL"),
        ("adat:riesgo_pais", "Riesgo país"),
        ("bcra:1188", "Banda cambiaria – techo"),
        ("bcra:1187", "Banda cambiaria – piso"),
    ]),
    ("Monetario", [
        ("bcra:15", "Base monetaria"),
        ("bcra:21", "Depósitos totales en efectivo"),
        ("bcra:26", "Préstamos al sector privado"),
        ("bcra:7", "Tasa BADLAR privados"),
        ("bcra:44", "Tasa TAMAR privados"),
    ]),
    ("Precios", [
        (("indec:ipc_nacional:326e318d964e", "bcra:27"), "Inflación mensual (IPC)"),
        (("indec:ipc_nacional:ba6f87b87214", "bcra:28"), "Inflación interanual (IPC)"),
        ("indec:ipc_nacional:72fcecabf281", "Inflación núcleo mensual"),
        ("bcra:29", "Expectativa de inflación 12m (REM)"),
        ("indec:sipm_precios_mayoristas:df4e35d96d53", "Precios mayoristas (IPIM) – var. % i.a."),
        ("indec:valorizacion_canastas_cba_cbt:1a22a63127e9", "Canasta básica total (por adulto)"),
    ]),
    ("Actividad", [
        ("indec:estimador-mensual-de-actividad-economica-nivel-general:1af6e4f03550", "EMAE desestacionalizado"),
        ("indec:estimador-mensual-de-actividad-economica-nivel-general:67e82231da7a", "EMAE – var. % i.a."),
        ("indec:ipi_manufacturero:81f97eb61a06", "Industria (IPI) desestacionalizado"),
        ("indec:cn:desest_var:pib", "PIB desestacionalizado – var. % trimestral"),
    ]),
    ("Empleo, ingresos y social", [
        ("indec:indice_salarios:c1f77dddfb60", "Salarios registrados – var. % i.a."),
        ("indec:mercado_trabajo_eph:6c61e8e81752", "Desocupación (EPH)"),
        ("indec:pobreza_eph:cd2368c5b2a4", "Pobreza en personas (EPH)"),
    ]),
    ("Sector externo", [
        ("indec:comercio_exterior_exportacion_bienes:valor_FOB:total", "Exportaciones de bienes (mes)"),
        ("indec:comercio_exterior_importacion_bienes:valor_CIF:total", "Importaciones de bienes (mes)"),
        ("bcra:itcrm", "Tipo de cambio real multilateral"),
    ]),
]

app = FastAPI(title="Monitor económico Argentina", docs_url="/api/docs", redoc_url=None)


@app.middleware("http")
async def sin_cache_estatico(request, call_next):
    """La página y sus scripts se revalidan siempre (ETag): tras una actualización el navegador no usa versiones viejas."""
    respuesta = await call_next(request)
    if request.url.path == "/" or request.url.path.startswith("/static/"):
        respuesta.headers["Cache-Control"] = "no-cache"
    return respuesta


@contextmanager
def conexion():
    if not DB.exists():
        raise HTTPException(503, "La base todavía no está construida (correr construir_base.py)")
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        yield con
    finally:
        con.close()


def fts(q: str) -> str | None:
    """Convierte texto libre en una consulta FTS5 segura: cada palabra como prefijo, todas obligatorias."""
    palabras = re.findall(r"\w+", q, flags=re.UNICODE)
    return " AND ".join(f'"{p}"*' for p in palabras) or None


COLUMNAS = "id, fuente, categoria, titulo, unidad, frecuencia, inicio, fin, n, ultimo_valor, valor_anterior"


@app.get("/api/estado")
def estado():
    with conexion() as con:
        fuentes = [dict(r) for r in con.execute("SELECT * FROM fuentes WHERE series > 0 ORDER BY series DESC")]
    return {
        "fuentes": fuentes,
        "series": sum(f["series"] for f in fuentes),
        "datos": sum(f["datos"] for f in fuentes),
        "actualizado": max((f["actualizado"] for f in fuentes), default=None),
    }


def filtros(fuente: str | None, categoria: str | None, frecuencia: str | None, q: str | None,
            modulo: str | None = None, subcategoria: str | None = None, estado: str | None = None):
    where, params, join = [], [], ""
    if q and (consulta := fts(q)):
        join = "JOIN buscador b ON b.id = s.id"
        where.append("buscador MATCH ?")
        params.append(consulta)
    for col, val in (("fuente", fuente), ("categoria", categoria), ("frecuencia", frecuencia)):
        if val:
            where.append(f"s.{col} = ?")
            params.append(val)
    clasif = [(c, v) for c, v in (("modulo", modulo), ("subcategoria", subcategoria), ("estado", estado)) if v]
    if clasif:
        join += " JOIN clasificacion c ON c.serie_id = s.id"
        for col, val in clasif:
            if col == "modulo":   # módulo principal o secundario
                where.append("(c.modulo = ? OR (',' || IFNULL(c.modulos_secundarios, '') || ',') LIKE ?)")
                params += [val, f"%,{val},%"]
            else:
                where.append(f"c.{col} = ?")
                params.append(val)
    return join, (" WHERE " + " AND ".join(where)) if where else "", params


@app.get("/api/facetas")
def facetas(fuente: str | None = None, categoria: str | None = None,
            frecuencia: str | None = None, q: str | None = None, modulo: str | None = None,
            subcategoria: str | None = None, estado: str | None = None):
    """Conteos por fuente, categoría y frecuencia para el filtro actual (cada faceta ignora su propio filtro)."""
    res = {}
    with conexion() as con:
        for col, args in (("fuente", (None, categoria, frecuencia, q)),
                          ("categoria", (fuente, None, frecuencia, q)),
                          ("frecuencia", (fuente, categoria, None, q))):
            join, where, params = filtros(*args, modulo, subcategoria, estado)
            sql = f"SELECT s.{col} v, COUNT(*) c FROM series s {join} {where} GROUP BY s.{col} ORDER BY c DESC"
            res[col] = [{"valor": r["v"], "cantidad": r["c"]} for r in con.execute(sql, params) if r["v"]]
    return res


@app.get("/api/series")
def buscar(q: str | None = None, fuente: str | None = None, categoria: str | None = None,
           frecuencia: str | None = None, orden: str = "relevancia",
           limite: int = Query(50, le=200), desde: int = 0, modulo: str | None = None,
           subcategoria: str | None = None, estado: str | None = None):
    join, where, params = filtros(fuente, categoria, frecuencia, q, modulo, subcategoria, estado)
    orden_sql = {
        # series vigentes (con datos en los últimos 2 años) primero, luego por relevancia de texto
        "relevancia": ("(s.fin >= date('now', '-2 years')) DESC, bm25(buscador, 0, 10, 2, 1, 1)" if "buscador" in join
                       else "(s.fin >= date('now', '-2 years')) DESC, s.n DESC"),
        "recientes": "s.fin DESC, s.n DESC",
        "titulo": "s.titulo COLLATE NOCASE",
        "largas": "s.n DESC",
    }.get(orden, "s.fin DESC")
    cols = ", ".join(f"s.{c.strip()}" for c in COLUMNAS.split(","))
    with conexion() as con:
        total = con.execute(f"SELECT COUNT(*) FROM series s {join} {where}", params).fetchone()[0]
        filas = con.execute(f"SELECT {cols} FROM series s {join} {where} ORDER BY {orden_sql} LIMIT ? OFFSET ?",
                            [*params, limite, desde]).fetchall()
    return {"total": total, "series": [dict(r) for r in filas]}


@app.get("/api/serie/{sid:path}")
def serie(sid: str, desde: str | None = None):
    with conexion() as con:
        meta = con.execute("SELECT * FROM series WHERE id = ?", (sid,)).fetchone()
        if not meta:
            raise HTTPException(404, f"No existe la serie {sid}")
        sql, params = "SELECT fecha, valor FROM valores WHERE serie_id = ?", [sid]
        if desde:
            sql += " AND fecha >= ?"
            params.append(desde)
        datos = con.execute(sql + " ORDER BY fecha", params).fetchall()
    return {"meta": dict(meta), "datos": [[f, v] for f, v in datos]}


@app.get("/api/monitor")
def monitor(puntos: int = 90):
    salida = []
    with conexion() as con:
        for seccion, entradas in MONITOR:
            tarjetas = []
            for ids, etiqueta in entradas:
                if t := tarjeta(con, ids, etiqueta, puntos):
                    tarjetas.append(t)
            if tarjetas:
                modulo, sec = catalogo.MONITOR_A_MODULO.get(seccion, (None, None))
                salida.append({"seccion": seccion, "series": tarjetas, "modulo": modulo, "modulo_seccion": sec})
    return salida


def tarjeta(con, ids, etiqueta: str, puntos: int, nota: str | None = None) -> dict | None:
    sid, desactualizada = catalogo.elegir(con, (ids,) if isinstance(ids, str) else tuple(ids))
    if not sid:
        return None
    meta = con.execute(f"SELECT {COLUMNAS} FROM series WHERE id = ?", (sid,)).fetchone()
    m = dict(meta)
    # ventana de la mini-curva según frecuencia: 1 año diario, 3 años mensual, 8 años trimestral/semestral
    dias = {"Diaria": 365, "Semanal": 365, "Mensual": 365 * 3}.get(m["frecuencia"], 365 * 8)
    filas = con.execute(
        "SELECT fecha, valor FROM valores WHERE serie_id = ? AND fecha >= date(?, ?) ORDER BY fecha",
        (sid, m["fin"], f"-{dias} days")).fetchall()
    paso = max(1, len(filas) // puntos)
    chispa = [[f, v] for f, v in filas[::paso]]
    if filas and chispa[-1][0] != filas[-1][0]:
        chispa.append(list(filas[-1]))
    # valor de hace ~1 año para la variación interanual
    hace_un_anio = con.execute(
        "SELECT valor FROM valores WHERE serie_id = ? AND fecha <= date(?, '-1 year') ORDER BY fecha DESC LIMIT 1",
        (sid, m["fin"])).fetchone()
    return {**m, "etiqueta": etiqueta, "chispa": chispa, "nota": nota, "desactualizada": desactualizada,
            "valor_anio": hace_un_anio[0] if hace_un_anio else None}


# ---------------------------------------------------------------- módulos, catálogo y calidad

def _modulo(mid: str) -> dict:
    for m in catalogo.MODULOS:
        if m["id"] == mid:
            return m
    raise HTTPException(404, f"No existe el módulo {mid}")


@app.get("/api/modulos")
def modulos():
    with conexion() as con:
        conteo = {(r[0], r[1]): r[2] for r in con.execute(
            "SELECT modulo, estado, COUNT(*) FROM clasificacion GROUP BY 1, 2")}
    salida = []
    for m in catalogo.MODULOS:
        salida.append({
            "id": m["id"], "nombre": m["nombre"], "color": m["color"], "descripcion": m["descripcion"],
            "secciones": [{"id": s["id"], "nombre": s["nombre"], "grupo": s.get("grupo")} for s in m["secciones"]],
            "series": sum(v for (mod, _), v in conteo.items() if mod == m["id"]),
            "vigentes": conteo.get((m["id"], "vigente"), 0),
        })
    return salida


@app.get("/api/modulo/{mid}")
def modulo(mid: str, puntos: int = 60):
    m = _modulo(mid)
    with conexion() as con:
        conteos = {r[0]: {"total": r[1], "vigentes": r[2]} for r in con.execute(
            "SELECT subcategoria, COUNT(*), SUM(estado = 'vigente') FROM clasificacion WHERE modulo = ? GROUP BY 1",
            (mid,))}
        secciones = []
        for s in m["secciones"]:
            sec = {"id": s["id"], "nombre": s["nombre"], "subcategoria": s.get("subcategoria"),
                   "paneles": len(catalogo.PANELES.get((mid, s["id"]), [])),
                   "estado_defecto": s.get("estado_defecto", "vigente"),
                   "selector_provincia": s.get("selector_provincia", False),
                   "observatorio": s.get("observatorio", False), "selector_cadena": s.get("selector_cadena", False),
                   "grupo": s.get("grupo")}
            if "tarjetas" in s:
                sec["tarjetas"] = [t for t in (tarjeta(con, x["ids"], x["etiqueta"], puntos, x["nota"])
                                               for x in s["tarjetas"]) if t]
            if s.get("subcategoria"):
                c = conteos.get(s["subcategoria"]) if s.get("modulo_series", mid) == mid else None
                if c is None and s.get("modulo_series"):
                    fila = con.execute("SELECT COUNT(*), SUM(estado = 'vigente') FROM clasificacion "
                                       "WHERE modulo = ? AND subcategoria = ?",
                                       (s["modulo_series"], s["subcategoria"])).fetchone()
                    c = {"total": fila[0], "vigentes": fila[1] or 0}
                sec["conteo"] = c or {"total": 0, "vigentes": 0}
                sec["modulo_series"] = s.get("modulo_series", mid)
            secciones.append(sec)
    salida = {"id": m["id"], "nombre": m["nombre"], "color": m["color"], "descripcion": m["descripcion"],
              "secciones": secciones,
              "faltantes": [{"indicador": i, "detalle": d} for mod, i, d in catalogo.FALTANTES if mod == mid]}
    if any(s.get("observatorio") for s in m["secciones"]):
        salida["cadenas"] = [{"id": c["id"], "nombre": c["nombre"], "piloto": bool(c.get("piloto")),
                              "cobertura": c["cobertura"]} for c in cad.CADENAS]
        salida["cobertura"] = obs.cobertura_resumen()
    return salida


@app.get("/api/clasificacion/{sid:path}")
def clasificacion_serie(sid: str):
    with conexion() as con:
        fila = con.execute("SELECT * FROM clasificacion WHERE serie_id = ?", (sid,)).fetchone()
    if not fila:
        raise HTTPException(404, f"Sin clasificación para {sid}")
    return dict(fila)


@app.get("/api/calidad")
def calidad():
    with conexion() as con:
        resumen = [dict(r) for r in con.execute(
            "SELECT s.fuente, c.estado, COUNT(*) series FROM series s JOIN clasificacion c ON c.serie_id = s.id "
            "GROUP BY 1, 2 ORDER BY 1, 2")]
        por_modulo = [dict(r) for r in con.execute(
            "SELECT IFNULL(modulo, 'sin clasificar') modulo, estado, COUNT(*) series FROM clasificacion "
            "GROUP BY 1, 2 ORDER BY 1, 2")]
        hallazgos = [dict(r) for r in con.execute(
            "SELECT h.*, s.titulo FROM calidad h LEFT JOIN series s ON s.id = h.serie_id "
            "ORDER BY CASE h.severidad WHEN 'alta' THEN 0 WHEN 'media' THEN 1 ELSE 2 END, h.tipo, h.serie_id")]
    return {"resumen": resumen, "por_modulo": por_modulo, "hallazgos": hallazgos,
            "faltantes": [{"modulo": m, "indicador": i, "detalle": d} for m, i, d in catalogo.FALTANTES]}


@app.get("/api/operaciones")
def operaciones():
    return [{"id": k, "nombre": n, "unidad": u, "admite": sorted(a) if a else None}
            for k, (n, u, a) in tr.OPERACIONES.items()]


def _cargar(con, sid: str):
    meta = con.execute("SELECT * FROM series WHERE id = ?", (sid,)).fetchone()
    if not meta:
        raise HTTPException(404, f"No existe la serie {sid}")
    datos = [[f, v] for f, v in con.execute(
        "SELECT fecha, valor FROM valores WHERE serie_id = ? ORDER BY fecha", (sid,))]
    return dict(meta), datos


@app.get("/api/transformar")
def transformar(id: str, op: str = "nivel", param: str | None = None, id2: str | None = None,
                desde: str | None = None, suave: bool = False):
    """Aplica una transformación del motor. Con suave=1 una operación no aplicable devuelve 200 con 'error'
    (lo usa el explorador para informar sin registrar errores de red)."""
    with conexion() as con:
        meta, datos = _cargar(con, id)
        fila = con.execute("SELECT * FROM clasificacion WHERE serie_id = ?", (id,)).fetchone()
        try:
            res = tr.aplicar(op, datos, meta, dict(fila) if fila else None, lambda s: _cargar(con, s), param, id2)
        except tr.ErrorTransformacion as e:
            if suave:
                return {"meta": meta, "datos": [], "error": str(e)}
            raise HTTPException(422, str(e))
    if desde:
        res["datos"] = [p for p in res["datos"] if p[0] >= desde]
    return {"meta": meta, **res}


# ---------------------------------------------------------------- paneles de dashboards

_cache_paneles: dict = {}


def _entrada(x) -> dict:
    """Normaliza una entrada de panel: (id, etiqueta) o dict con id, etiqueta, op, id2, pre, unidad."""
    return dict(x) if isinstance(x, dict) else {"id": x[0], "etiqueta": x[1]}


def _serie_panel(con, entrada, op: str | None = None, param: str | None = None, escala: float | None = None,
                 unidad_escala: str | None = None) -> dict | None:
    e = _entrada(entrada)
    sid, etiqueta = e["id"], e["etiqueta"]
    op = e.get("op", op)
    try:
        meta, datos = _cargar(con, sid)
    except HTTPException:
        return None
    unidad, nota = meta.get("unidad"), None
    cargar = lambda x: _cargar(con, x)
    if e.get("pre") == "suma12":           # suma móvil de 12 meses antes de operar (p. ej. saldo anual móvil)
        datos = tr.suma12(datos, meta["frecuencia"])
        m2, d2 = _cargar(con, e["id2"]) if e.get("id2") else (None, None)
        if d2 is not None:
            d2 = tr.suma12(d2, m2["frecuencia"])
            cargar = lambda x, _m=m2, _d=d2: (_m, _d) if x == e["id2"] else _cargar(con, x)
    frecuencia = meta["frecuencia"]
    fila = con.execute("SELECT * FROM clasificacion WHERE serie_id = ?", (sid,)).fetchone() if op or e.get("pre") else None
    clasif = dict(fila) if fila else None
    pasos = ([e["pre"]] if e.get("pre") and e["pre"] != "suma12" else []) + ([op] if op else [])
    for i, paso in enumerate(pasos):     # p. ej. pre "real" + op "ia" = variación interanual a pesos constantes
        try:
            r = tr.aplicar(paso, datos, {**meta, "frecuencia": frecuencia}, clasif, cargar,
                           e.get("param", param) if paso == op else None, e.get("id2") if paso == op else None)
        except tr.ErrorTransformacion as err:
            return {"id": sid, "etiqueta": etiqueta, "error": str(err), "datos": []}
        datos, unidad, frecuencia = r["datos"], r["unidad"], r.get("frecuencia") or frecuencia
        nota = "; ".join(x for x in (nota, r["nota"]) if x) or None
    if escala and op not in ("ratio", "brecha", "share", "var", "ia", "acum"):
        datos = [[f, v / escala] for f, v in datos]
        unidad = unidad_escala or unidad
    if e.get("unidad"):
        unidad = e["unidad"]
    if e.get("factor"):
        datos = [[f, v * e["factor"]] for f, v in datos]
    return {"id": sid, "etiqueta": etiqueta, "titulo": meta["titulo"], "unidad": unidad, "frecuencia": frecuencia,
            "fuente": meta["fuente"], "fin": datos[-1][0] if (op or e.get("pre")) and datos else meta["fin"],
            "nota": nota, "datos": datos}


ETIQUETA_TITULO = re.compile(r"– (?P<e>.+?) \((?:Valor|Peso)")


def _etiqueta(titulo: str) -> str:
    m = ETIQUETA_TITULO.search(titulo or "")
    e = m["e"] if m else titulo
    return e.capitalize() if e.isupper() else e


def _barras(con, p: dict) -> dict:
    entradas = [_entrada(x) for x in p["series"]]
    if p.get("prefijo"):                   # grupo definido por prefijo de ID (códigos estables: país, subrubro…)
        entradas += [{"id": r[0], "etiqueta": _etiqueta(r[1])} for r in con.execute(
            "SELECT id, titulo FROM series WHERE id LIKE ? || '%'", (p["prefijo"],))]
    ventana, escala = p.get("ventana"), p.get("escala") or 1
    filas = []
    op = p.get("op")
    for e in entradas:
        if e.get("op", op):                # ranking sobre una transformación (p. ej. variación i.a. de cada moneda)
            s = _serie_panel(con, e, op)
            if s and s["datos"]:
                f, v = s["datos"][-1]
                filas.append({"id": e["id"], "etiqueta": e["etiqueta"], "valor": v, "fecha": f, "puntos": s["datos"],
                              "unidad": p.get("unidad") or s["unidad"], "frecuencia": s["frecuencia"],
                              "fuente": s["fuente"], "destacada": e["etiqueta"] == p.get("destacar")})
            continue
        m = con.execute("SELECT id, titulo, unidad, frecuencia, fuente, fin, ultimo_valor FROM series WHERE id = ?",
                        (e["id"],)).fetchone()
        if m:
            filas.append({"id": e["id"], "etiqueta": e["etiqueta"], "valor": m["ultimo_valor"], "fecha": m["fin"],
                          "unidad": p.get("unidad") or m["unidad"], "frecuencia": m["frecuencia"], "fuente": m["fuente"],
                          "destacada": e["etiqueta"] == p.get("destacar")})
    if not filas:
        return {"filas": []}
    # fecha de referencia: la más frecuente; las series con otra fecha se marcan (no se mezclan en silencio)
    fechas = [f["fecha"] for f in filas]
    ref = max(set(fechas), key=fechas.count)
    for f in filas:
        if ventana:                        # suma de los últimos `ventana` meses hasta la fecha de referencia
            vals = [v for (v,) in con.execute(
                "SELECT valor FROM valores WHERE serie_id = ? AND fecha > date(?, ?) AND fecha <= ? ORDER BY fecha",
                (f["id"], ref, f"-{ventana} months", ref))]
            prev = [v for (v,) in con.execute(
                "SELECT valor FROM valores WHERE serie_id = ? AND fecha > date(?, ?) AND fecha <= date(?, '-12 months')",
                (f["id"], ref, f"-{ventana + 12} months", ref))]
            f["valor"] = sum(vals) / escala if vals else None
            f["anterior"] = sum(prev) / escala if prev else None
            f["fecha"] = ref
            f["incompleta"] = len(vals) < ventana
            f["var"] = (f["valor"] / f["anterior"] - 1) * 100 if f["valor"] is not None and f["anterior"] else None
        elif f["fecha"] != ref and "puntos" in f:
            v = dict(f["puntos"]).get(ref)
            if v is not None:
                f["valor"], f["fecha"] = v, ref
            else:
                f["otra_fecha"] = True
        elif f["fecha"] != ref:
            v = con.execute("SELECT valor FROM valores WHERE serie_id = ? AND fecha = ?", (f["id"], ref)).fetchone()
            if v:
                f["valor"], f["fecha"] = v[0], ref
            else:
                f["otra_fecha"] = True
        if not ventana and escala != 1 and f["valor"] is not None:
            f["valor"] /= escala
    for f in filas:
        f.pop("puntos", None)
    filas = [f for f in filas if f["valor"] is not None]
    filas.sort(key=lambda f: -f["valor"])
    total = len(filas)
    if p.get("top"):
        filas = filas[: p["top"]]
    return {"filas": filas, "fecha": ref, "unidad": filas[0]["unidad"] if filas else None,
            "frecuencia": filas[0]["frecuencia"] if filas else None, "total_grupo": total}


def _ratio(con, p: dict) -> dict:
    meta_d, den = _cargar(con, p["denominador"])
    series = []
    for sid, etiqueta in p["series"]:
        meta, datos = _cargar(con, sid)
        try:
            r = tr.base100(tr.combinar(datos, den, "ratio", meta["frecuencia"], meta_d["frecuencia"]), p.get("base"))
        except tr.ErrorTransformacion as e:
            series.append({"id": sid, "etiqueta": etiqueta, "error": str(e), "datos": []})
            continue
        series.append({"id": sid, "etiqueta": etiqueta, "titulo": meta["titulo"], "frecuencia": meta["frecuencia"],
                       "fuente": f"{meta['fuente']} / {meta_d['fuente']}", "fin": r[-1][0] if r else None,
                       "unidad": f"Índice base {p.get('base', '')[:7]} = 100", "datos": r})
    return {"series": series}


TITULO_PRECIO = re.compile(r"^IPC – (?P<producto>.+?) · Precio promedio \((?P<presentacion>[^)]*)\) · (?P<region>.+)$")


def _tabla_sub(con, p: dict) -> dict:
    filas = []
    for r in con.execute(
            "SELECT s.id, s.titulo, s.unidad, s.fin, s.ultimo_valor, s.valor_anterior FROM series s "
            "JOIN clasificacion c ON c.serie_id = s.id WHERE c.subcategoria = ? AND c.estado = 'vigente' ORDER BY s.titulo",
            (p["subcategoria"],)):
        m = TITULO_PRECIO.match(r["titulo"])
        anio = con.execute("SELECT valor FROM valores WHERE serie_id = ? AND fecha = date(?, '-1 year')",
                           (r["id"], r["fin"])).fetchone()
        ult, ant = r["ultimo_valor"], r["valor_anterior"]
        filas.append({
            "id": r["id"], "producto": m["producto"] if m else r["titulo"], "presentacion": m["presentacion"] if m else "",
            "region": m["region"] if m else "", "fecha": r["fin"], "valor": ult,
            "var_m": (ult / ant - 1) * 100 if ult is not None and ant else None,
            "var_ia": (ult / anio[0] - 1) * 100 if ult is not None and anio and anio[0] else None,
        })
    return {"filas": filas, "regiones": sorted({f["region"] for f in filas})}


_demografia: dict = {}


def demografia(con) -> regional.Demografia:
    clave = DB.stat().st_mtime if DB.exists() else 0
    if clave not in _demografia:
        _demografia.clear()
        _demografia[clave] = regional.Demografia(con)
    return _demografia[clave]


def _panel_regional(con, p: dict, prov: str) -> dict:
    from datetime import date
    d = demografia(con)
    ambito = prov if p.get("ambito") == "sel" else p.get("ambito", "00")
    anios = d.anios(ambito)
    actual = min(max(date.today().year, anios[0]), anios[-1]) if anios else None
    nombre = d.nombres.get(ambito, ambito)
    t = p["tipo"]
    if t == "demo_total":
        return {"tipo": "linea", "series": [{"id": f"demografia:{ambito}:total", "etiqueta": nombre, "unidad": "Personas",
                                             "frecuencia": "Anual", "fuente": "INDEC", "fin": f"{anios[-1]}-01-01",
                                             "datos": d.serie_total(ambito)}], "anios": 0}
    if t == "demo_indicadores":
        return {"tipo": "multiples", "series": d.series_indicadores(ambito), "anios": 0, "subtitulo": nombre}
    if t == "piramide":
        return {**d.piramide(ambito, [a for a in [actual] + p["anios"][1:] if a in anios]), "subtitulo": nombre,
                "anios": [a for a in [actual] + p["anios"][1:] if a in anios]}
    if t in ("barras_provincias", "tabla_provincias"):
        filas = d.provincias(actual, 2040)
        if t == "tabla_provincias":
            return {"filas": filas, "anio": actual, "hasta": 2040, "seleccion": prov}
        m, esc = p["metrica"], p.get("escala") or 1
        barras = [{"id": None, "etiqueta": f["provincia"], "valor": f[m] / esc if f[m] is not None else None,
                   "fecha": f"{actual}-01-01", "unidad": p.get("unidad"), "frecuencia": "Anual", "fuente": "INDEC",
                   "codigo": f["codigo"]} for f in filas if f[m] is not None]
        barras.sort(key=lambda f: -f["valor"])
        return {"tipo": "barras", "filas": barras, "fecha": f"{actual}-01-01", "frecuencia": "Anual",
                "unidad": p.get("unidad"), "periodo_txt": f"{actual} → 2040" if m == "crecimiento" else str(actual)}
    if t == "departamentos":
        return {"filas": d.departamentos(prov, actual if actual <= p["hasta"] else p["hasta"], p["hasta"]),
                "anio": actual, "hasta": p["hasta"], "subtitulo": d.nombres.get(prov, prov)}
    return {}


TIPOS_REGIONALES = {"demo_total", "demo_indicadores", "piramide", "barras_provincias", "tabla_provincias", "departamentos"}


def _paneles_observatorio(sec: str, cadena: str | None) -> list:
    if cadena is not None and cadena not in cad.POR_ID:
        raise HTTPException(400, "Cadena inexistente")
    if sec not in obs.SECCIONES_CADENA | {"resumen", "cadenas"}:
        return []
    if sec in obs.SECCIONES_CADENA and cadena is None:
        cadena = "tabaco"
    clave = ("obs", sec, cadena, obs.version(), DB.stat().st_mtime if DB.exists() else 0)
    if clave in _cache_paneles:
        return _cache_paneles[clave]
    try:
        with obs.conexion() as con_obs, conexion() as con:
            if sec == "resumen":
                salida = obs.resumen(con_obs, con)
            elif sec == "cadenas":
                salida = obs.ficha(con_obs, con, cad.POR_ID[cadena]) if cadena else [obs.tabla_cadenas(con_obs)]
            else:
                salida = obs.paneles_seccion(con_obs, con, sec, cad.POR_ID[cadena])
    except obs.SinObservatorio as e:
        return [{"tipo": "aviso", "titulo": "Observatorio sin construir", "texto": str(e)}]
    if len(_cache_paneles) > 64:
        _cache_paneles.clear()
    _cache_paneles[clave] = salida
    return salida


@app.get("/api/paneles/{mid}/{sec}")
def paneles(mid: str, sec: str, prov: str = "06", cadena: str | None = None):
    modulo_def = next((m for m in catalogo.MODULOS if m["id"] == mid), None)
    if modulo_def and any(s["id"] == sec and s.get("observatorio") for s in modulo_def["secciones"]):
        return _paneles_observatorio(sec, cadena)
    definicion = catalogo.PANELES.get((mid, sec))
    if definicion is None:
        return []
    if not re.fullmatch(r"\d{2}", prov):
        raise HTTPException(400, "Código de provincia inválido")
    clave = (mid, sec, prov, DB.stat().st_mtime if DB.exists() else 0)
    if clave in _cache_paneles:
        return _cache_paneles[clave]
    salida = []
    with conexion() as con:
        for p in definicion:
            base = {k: v for k, v in p.items() if k not in ("series", "prefijo")}
            if p["tipo"] in TIPOS_REGIONALES:
                salida.append({**base, **_panel_regional(con, p, prov)})
            elif p["tipo"] == "barras":
                salida.append({**base, **_barras(con, p)})
            elif p["tipo"] == "ratio":
                salida.append({**base, **_ratio(con, p)})
            elif p["tipo"] == "tabla_sub":
                salida.append({**base, **_tabla_sub(con, p)})
            else:
                series = [x for x in (_serie_panel(con, e, p.get("op"), p.get("param"), p.get("escala"), p.get("unidad"))
                                       for e in p["series"]) if x]
                salida.append({**base, "series": series})
    if len(_cache_paneles) > 64:
        _cache_paneles.clear()
    _cache_paneles[clave] = salida
    return salida


# ---------------------------------------------------------------- herramientas de consulta
# Todas reciben parámetros validados y devuelven 200 con {"error": ...} si el cálculo no es posible (dato faltante,
# fecha fuera de rango): el frontend lo muestra como aviso. Nunca se evalúan fórmulas escritas por el usuario.

MES = re.compile(r"\d{4}-(0[1-9]|1[0-2])")
FECHA = re.compile(r"\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])")
SALARIOS_SECTOR = {"general": ("general_indice", "Total"), "privado_reg": ("privado_reg_indice", "Privado registrado"),
                   "publico": ("publico_indice", "Público"), "no_registrado": ("no_registrado_indice", "No registrado")}
TASAS_PF = {"bcra:12": "Depósitos a 30 días (promedio del sistema)", "bcra:1190": "Plazo fijo en pesos, personas humanas",
            "bcra:1189": "Plazo fijo en pesos (total)"}
MEDIDAS_COSTO = {"Dólar mayorista (BCRA)": (catalogo.MONETARIAS["mayorista"], "USD"),
                 "Dólar MEP": (catalogo.MONETARIAS["mep"], "USD"), "Dólar blue": (catalogo.MONETARIAS["blue"], "USD"),
                 "UVA": ("bcra:31", "UVA")}
COTIZ_PF = {"Dólar mayorista": catalogo.MONETARIAS["mayorista"], "Dólar MEP": catalogo.MONETARIAS["mep"],
            "Dólar blue": catalogo.MONETARIAS["blue"]}
OPS_SIMPLES = ("nivel", "var", "ia", "acum", "mm", "suma12", "real", "usd", "mensual")
OPS_COMBINAR = ("ratio", "share", "resta", "brecha", "fisher")


def _validar(patron, valor, nombre):
    if valor is None or not patron.fullmatch(valor):
        raise HTTPException(400, f"Parámetro inválido: {nombre}")
    return valor


def _herramienta(fn):
    try:
        return fn()
    except (hz.ErrorHerramienta, tr.ErrorTransformacion) as e:
        return {"error": str(e)}


@app.get("/api/herramientas/parametros")
def herramientas_parametros():
    with conexion() as con:
        def rango(sid):
            r = con.execute("SELECT inicio, fin FROM series WHERE id = ?", (sid,)).fetchone()
            return {"inicio": r[0], "fin": r[1]} if r else None
        rem = con.execute("SELECT ultimo_valor, fin FROM series WHERE id = ?", (catalogo.MONETARIAS["rem_inflacion"],)).fetchone()
        return {"ipc": rango(tr.IPC_INDICE), "salarios": rango(catalogo.SALARIOS["general_indice"]),
                "rem": {"valor": rem[0], "fecha": rem[1]} if rem else None,
                "tasas_pf": [{"id": k, "nombre": v, **(rango(k) or {})} for k, v in TASAS_PF.items()],
                "sectores": [{"id": k, "nombre": v[1]} for k, v in SALARIOS_SECTOR.items()],
                "medidas_costo": list(MEDIDAS_COSTO), "ops_simples": [{"id": o, "nombre": tr.OPERACIONES[o][0]} for o in OPS_SIMPLES],
                "ops_combinar": [{"id": o, "nombre": tr.OPERACIONES[o][0]} for o in OPS_COMBINAR]}


@app.get("/api/herramientas/inflacion")
def herramienta_inflacion(monto: float, desde: str, hasta: str):
    _validar(MES, desde, "desde"), _validar(MES, hasta, "hasta")
    with conexion() as con:
        _, ipc = _cargar(con, tr.IPC_INDICE)
    return _herramienta(lambda: {**hz.actualizar_por_inflacion(ipc, monto, desde, hasta),
                                 "fuente": "INDEC, IPC nacional nivel general (base dic-2016 = 100)"})


@app.get("/api/herramientas/salario")
def herramienta_salario(salario_ini: float, mes_ini: str, salario_fin: float, mes_fin: str, sector: str = "general"):
    _validar(MES, mes_ini, "mes_ini"), _validar(MES, mes_fin, "mes_fin")
    if sector not in SALARIOS_SECTOR:
        raise HTTPException(400, "Sector inválido")
    clave, nombre = SALARIOS_SECTOR[sector]
    with conexion() as con:
        _, ipc = _cargar(con, tr.IPC_INDICE)
        _, idx = _cargar(con, catalogo.SALARIOS[clave])
    return _herramienta(lambda: {**hz.salario_real(ipc, salario_ini, mes_ini, salario_fin, mes_fin, idx),
                                 "sector": nombre, "fuente": "INDEC: IPC nacional e índice de salarios"})


@app.get("/api/herramientas/tasa")
def herramienta_tasa(tna: float, dias: int = 30, inflacion: float | None = None):
    with conexion() as con:
        rem = con.execute("SELECT ultimo_valor, fin FROM series WHERE id = ?", (catalogo.MONETARIAS["rem_inflacion"],)).fetchone()
    origen = "ingresada"
    if inflacion is None:
        if not rem:
            return {"error": "No hay dato del REM: ingresá una inflación esperada."}
        inflacion, origen = rem[0], f"REM del BCRA ({rem[1][:7]}), mediana a 12 meses"
    return _herramienta(lambda: {**hz.tasa_real(tna, dias, inflacion), "inflacion_anual": inflacion, "origen": origen})


@app.get("/api/herramientas/plazo_fijo")
def herramienta_plazo_fijo(desde: str, hasta: str, monto: float = 100000, serie: str = "bcra:12"):
    _validar(MES, desde, "desde"), _validar(MES, hasta, "hasta")
    if serie not in TASAS_PF:
        raise HTTPException(400, "Serie de tasa inválida")
    with conexion() as con:
        _, ipc = _cargar(con, tr.IPC_INDICE)
        _, tasas = _cargar(con, serie)
        cotiz = {n: _cargar(con, sid)[1] for n, sid in COTIZ_PF.items()}
    return _herramienta(lambda: {**hz.plazo_fijo_historico(tasas, ipc, desde, hasta, monto, cotiz),
                                 "tasa": TASAS_PF[serie],
                                 "fuente": "BCRA (tasas y dólar mayorista), INDEC (IPC), ArgentinaDatos (MEP y blue, no oficial)"})


@app.get("/api/herramientas/costo")
def herramienta_costo(monto_a: float, fecha_a: str, fecha_b: str, monto_b: float | None = None):
    _validar(FECHA, fecha_a, "fecha_a"), _validar(FECHA, fecha_b, "fecha_b")
    with conexion() as con:
        _, ipc = _cargar(con, tr.IPC_INDICE)
        medidas = {n: (_cargar(con, sid)[1], u) for n, (sid, u) in MEDIDAS_COSTO.items()}
    return _herramienta(lambda: hz.comparar_costo(monto_a, fecha_a, fecha_b, medidas, ipc, monto_b))


def _serie_transformada(con, sid: str, op: str):
    meta, datos = _cargar(con, sid)
    if op == "nivel":
        return meta, datos, meta.get("unidad"), meta["frecuencia"]
    fila = con.execute("SELECT * FROM clasificacion WHERE serie_id = ?", (sid,)).fetchone()
    r = tr.aplicar(op, datos, meta, dict(fila) if fila else None, lambda x: _cargar(con, x))
    return meta, r["datos"], r["unidad"], r.get("frecuencia") or meta["frecuencia"]


@app.get("/api/herramientas/comparar")
def herramienta_comparar(ids: str, desde: str | None = None, modo: str = "base100"):
    lista = [i for i in ids.split(",") if i][:6]
    if not lista or modo not in ("nivel", "base100", "ia"):
        raise HTTPException(400, "Parámetros inválidos")
    if desde:
        _validar(FECHA, desde, "desde")
    salida = []
    with conexion() as con:
        for sid in lista:
            try:
                meta, datos, unidad, frec = _serie_transformada(con, sid, "ia" if modo == "ia" else "nivel")
                tramo = [p for p in datos if not desde or p[0] >= desde]
                resumen = hz.resumen_serie(datos, desde)
                if modo == "base100":
                    tramo, unidad = tr.base100(tramo), f"Índice base {tramo[0][0] if tramo else ''} = 100"
            except (HTTPException, tr.ErrorTransformacion, hz.ErrorHerramienta) as e:
                salida.append({"id": sid, "error": getattr(e, "detail", None) or str(e), "datos": []})
                continue
            salida.append({"id": sid, "etiqueta": meta["titulo"], "titulo": meta["titulo"], "unidad": unidad,
                           "frecuencia": frec, "fuente": meta["fuente"], "fin": meta["fin"], "datos": tramo,
                           "resumen": resumen if modo != "ia" else None, "unidad_original": meta.get("unidad")})
    return {"modo": modo, "series": salida}


@app.get("/api/herramientas/indicador")
def herramienta_indicador(a: str, op: str = "", b: str | None = None, ta: str = "nivel", tb: str = "nivel"):
    """Constructor de indicadores: (A transformada) [operación] (B transformada), con operaciones de una lista cerrada."""
    if ta not in OPS_SIMPLES or tb not in OPS_SIMPLES or (op and op not in OPS_COMBINAR) or (op and not b):
        raise HTTPException(400, "Operación inválida")

    def calcular():
        with conexion() as con:
            ma, da, ua, fa = _serie_transformada(con, a, ta)
            if not op:
                return {"datos": da, "unidad": ua, "frecuencia": fa, "fuentes": [ma["fuente"]],
                        "nombre": f"{ma['titulo']} · {tr.OPERACIONES[ta][0]}"}
            mb, db, ub, fb = _serie_transformada(con, b, tb)
        res = tr.combinar(da, db, op, fa, fb)
        unidad = {"ratio": f"{ua} / {ub}", "share": "%", "resta": ua, "brecha": "%", "fisher": "% real"}[op]
        return {"datos": res, "unidad": unidad, "frecuencia": fa if fa == fb else "Mensual",
                "fuentes": sorted({ma["fuente"], mb["fuente"]}),
                "nombre": f"{tr.OPERACIONES[op][0]}: {ma['titulo']} ({tr.OPERACIONES[ta][0].lower()}) y "
                          f"{mb['titulo']} ({tr.OPERACIONES[tb][0].lower()})",
                "aviso": None if res else "Las series no tienen fechas en común."}
    try:
        return _herramienta(calcular)
    except HTTPException as e:
        return {"error": e.detail}



# ---------------------------------------------------------------- informes a pedido (Claude + PDF)

def _ip(request: Request) -> str:
    # detrás de un proxy (Fly.io) la IP real viene en la cabecera; solo se usa, con hash, para el cupo diario
    return request.headers.get("fly-client-ip") or (request.client.host if request.client else None) or "local"


@app.get("/api/informes/estado")
def informes_disponibilidad(request: Request):
    return inf.disponibilidad(_ip(request))


@app.post("/api/informes")
def informes_crear(request: Request, cuerpo: dict = Body(...)):
    try:
        return inf.crear(str(cuerpo.get("pedido") or ""), _ip(request))
    except ValueError as e:
        raise HTTPException(400, str(e))
    except PermissionError as e:
        raise HTTPException(429, str(e))


@app.get("/api/informes/{iid}")
def informes_estado(iid: str):
    t = inf.estado(iid)
    if not t:
        raise HTTPException(404, "Informe inexistente")
    return t


@app.get("/api/informes/{iid}/pdf")
def informes_pdf(iid: str):
    ruta = inf.ruta_pdf(iid)
    if not ruta:
        raise HTTPException(404, "El PDF no está disponible")
    t = inf.estado(iid) or {}
    nombre = re.sub(r"[^\w\-]+", "_", (t.get("titulo") or "informe"), flags=re.UNICODE).strip("_")[:80] or "informe"
    return FileResponse(ruta, media_type="application/pdf", filename=f"{nombre}.pdf")



_cache_cifras: dict = {}
_TABLAS_OBS = ("precio_mayorista", "produccion_agricola", "exportacion_origen", "empleo_rama", "hecho_sectorial",
               "vitivinicola_superficie", "vitivinicola_uva", "vitivinicola_depto")


@app.get("/api/cifras")
def cifras():
    """Tamaño de lo integrado: conjuntos de datos, variables y datos (portal + observatorio). Se recalcula si cambia una base."""
    clave = (DB.stat().st_mtime if DB.exists() else 0, obs.version())
    if clave in _cache_cifras:
        return _cache_cifras[clave]
    with conexion() as con:
        bases = con.execute("SELECT COUNT(DISTINCT fuente || '|' || IFNULL(categoria, '')) FROM series").fetchone()[0]
        variables = con.execute("SELECT COUNT(*) FROM series").fetchone()[0]
        datos = con.execute("SELECT IFNULL(SUM(datos), 0) FROM fuentes").fetchone()[0]
    try:
        with obs.conexion() as o:
            bases += o.execute("SELECT COUNT(DISTINCT conjunto) FROM fuente_archivo").fetchone()[0]
            variables += o.execute("SELECT COUNT(*) FROM mecon_variable").fetchone()[0]
            datos += sum(o.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in _TABLAS_OBS)
    except obs.SinObservatorio:
        pass
    _cache_cifras.clear()
    _cache_cifras[clave] = {"bases": bases, "variables": variables, "datos": datos}
    return _cache_cifras[clave]


# ---------------------------------------------------------------- asistente conversacional y descargas

@app.get("/api/asistente/estado")
def asistente_estado(request: Request):
    return asistente.disponibilidad(_ip(request))


@app.post("/api/asistente")
def asistente_mensaje(request: Request, cuerpo: dict = Body(...)):
    eventos = asistente.responder(str(cuerpo.get("mensaje") or ""), cuerpo.get("conversacion"), _ip(request))
    return StreamingResponse(eventos, media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/api/descargas/{archivo}")
def descarga(archivo: str):
    ruta = exp.ruta(archivo)
    if not ruta:
        raise HTTPException(404, "El archivo no existe o venció")
    tipo = "text/csv" if archivo.endswith(".csv") else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return FileResponse(ruta, media_type=tipo, filename=f"monitor-economico-{archivo[:8]}{ruta.suffix}")


@app.get("/asistente")
def pagina_asistente():
    return FileResponse(RAIZ / "static" / "asistente.html")


app.mount("/static", StaticFiles(directory=RAIZ / "static"), name="static")


@app.get("/")
def inicio():
    return FileResponse(RAIZ / "static" / "index.html")
