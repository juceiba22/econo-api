"""
Capa central de clasificación temática y calidad de las series.

Agrega a datos/portal.sqlite dos tablas, sin tocar `series` ni `valores` (las observaciones no se duplican):

  clasificacion  una fila por serie: módulo principal y secundarios, subcategoría, estado de actualización,
                 naturaleza (oficial / no oficial), condición (observado / proyectado / programado),
                 tipo de variable, ajuste estacional, cobertura geográfica, escala y moneda.
  calidad        inconsistencias detectadas (escala, fechas futuras, títulos ambiguos…) con su estado.

Las reglas usan la fuente, la categoría/tabla de origen y el código de la serie; el título se usa solo como
señal secundaria (p. ej. "desestacionalizada"), nunca para elegir indicadores críticos. Los indicadores
destacados de cada dashboard se fijan por ID estable en portal/catalogo.py.

construir_base.py la ejecuta al final de cada construcción. También se puede correr sola sobre la base
existente, sin volver a descargar ni reconstruir nada:

    python clasificacion.py
"""

from __future__ import annotations

import re
import sqlite3
import sys
import time
from pathlib import Path

MODULOS = {
    "macro": "Macroeconomía",
    "comercio": "Comercio exterior",
    "regional": "Economías regionales",
    "monetaria": "Economía monetaria",
}

# Días máximos desde el último dato para considerar una serie "vigente", según su frecuencia
VIGENCIA = {"Diaria": 30, "Semanal": 45, "Quincenal": 60, "Mensual": 120, "Trimestral": 270,
            "Semestral": 450, "Anual": 800}

ESQUEMA = """
DROP TABLE IF EXISTS clasificacion;
CREATE TABLE clasificacion (
    serie_id TEXT PRIMARY KEY,
    modulo TEXT,                -- principal: macro | comercio | regional | monetaria | NULL (sin clasificar)
    modulos_secundarios TEXT,   -- lista separada por comas
    subcategoria TEXT,
    estado TEXT,                -- vigente | rezagada | historica
    naturaleza TEXT,            -- oficial | organismo internacional | no oficial
    fuente_primaria TEXT,       -- quién produce el dato (puede diferir de quién lo distribuye)
    condicion TEXT,             -- observado | proyectado | programado
    tipo_variable TEXT,         -- indice | tasa | variacion | stock | flujo | precio | cantidad | cotizacion | otro
    ajuste TEXT,                -- original | desestacionalizada | tendencia-ciclo
    cobertura_geo TEXT,
    escala TEXT,                -- unidades | miles | millones
    moneda TEXT                 -- ARS | USD | NULL
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS clasif_modulo ON clasificacion(modulo, subcategoria);

DROP TABLE IF EXISTS calidad;
CREATE TABLE calidad (
    id INTEGER PRIMARY KEY,
    tipo TEXT, severidad TEXT, serie_id TEXT, detalle TEXT, estado TEXT, detectado TEXT
);
"""

TASAS_JUDICIALES = re.compile(r"justicia|moratori|ley 27\.802|tasa pasiva", re.I)


def clasificar_serie(s: dict) -> dict:
    """Reglas de clasificación de una serie. `s` es una fila de la tabla series."""
    fuente, cat, sid = s["fuente"], s["categoria"] or "", s["id"]
    titulo = s["titulo"] or ""
    t = titulo.lower()
    unidad = (s["unidad"] or "").lower()
    r = dict(modulo=None, secundarios=[], sub=None, naturaleza="oficial", primaria=fuente,
             cobertura="Nacional", tipo="otro")

    if fuente == "INDEC":
        tabla = sid.split(":")[1] if sid.startswith("indec:") else ""
        r["modulo"] = "macro"
        if tabla in ("ipc_nacional", "ipc"):
            r["sub"] = "observatorio_precios" if "precio promedio" in t else "inflacion"
            m = re.search(r"· (Nacional|GBA|Pampeana|Noreste|Noroeste|Cuyo|Patagonia)$", titulo) or \
                re.search(r"– (Nacional|GBA|Pampeana|Noreste|Noroeste|Cuyo|Patagonia) –", titulo)
            if m:
                r["cobertura"] = "Nacional" if m.group(1) == "Nacional" else f"Región {m.group(1)}"
                if m.group(1) != "Nacional":
                    r["secundarios"].append("regional")
        elif tabla in ("sipm_precios_mayoristas", "icc_precios_construccion",
                       "redeterminacion_precios_contratos_obras_publicas"):
            r["sub"] = "costos"
        elif tabla in ("valorizacion_canastas_cba_cbt", "canasta-crianza", "pobreza_eph"):
            r["sub"] = "pobreza_canastas"
            r["cobertura"] = "GBA" if tabla == "valorizacion_canastas_cba_cbt" else (
                "31 aglomerados urbanos" if tabla == "pobreza_eph" else "Nacional")
        elif tabla == "indice_salarios":
            r["sub"] = "salarios"
        elif tabla == "mercado_trabajo_eph":
            r["sub"] = "empleo"
            r["cobertura"] = "31 aglomerados urbanos"
        elif tabla.startswith("estimador-mensual") or tabla.startswith("ipi_"):
            r["sub"] = "actividad"
        elif tabla == "cn":                 # cuentas nacionales trimestrales (planillas.py)
            r["sub"] = "actividad"
            if "pesos de 2004" in unidad:     # ya está a precios constantes: no admite deflactar ni dolarizar
                r["tipo"] = "cantidad"
            elif unidad.startswith("millones"):
                r["tipo"] = "flujo"
            elif "var." in unidad:
                r["tipo"] = "variacion"
            elif "índice" in unidad:
                r["tipo"] = "indice"
            elif "% del pib" in unidad:
                r["tipo"] = "tasa"
        elif tabla.startswith("comercio_exterior"):
            r["modulo"], r["sub"] = "comercio", ("exportaciones" if "exportacion" in tabla else "importaciones")
            if "pais_cod" in sid:          # apertura por país de destino/origen
                r["sub"] = "socios"
        elif "poblacion" in tabla:
            r["modulo"], r["sub"] = "regional", "demografia"
            r["cobertura"] = {"estimaciones_poblacion_departamento_2022_2035": "Departamental",
                              "proyecciones_poblacion_jurisdiccion_2022_2040": "Provincial"}.get(tabla, "Nacional")

    elif fuente == "BCRA":
        r["modulo"] = "monetaria"
        if sid.startswith(("bcra:itcrm", "bcra:itcrb_")):   # tipo de cambio real (planillas.py)
            r["sub"], r["tipo"] = "cambiario", "indice"
            r["secundarios"].append("comercio")
        elif TASAS_JUDICIALES.search(titulo):
            r["sub"] = "tasas_judiciales"
        elif cat == "Principales Variables":
            if "reservas" in t:
                r["sub"] = "reservas"
            elif "tipo de cambio" in t or "banda" in t:
                r["sub"] = "cambiario"
            elif "inflaci" in t or "variación interanual" in t and "índice de precios" in t:
                r["sub"], r["secundarios"] = "expectativas" if "mediana" in t else "precios", ["macro"]
            elif "tasa" in t:
                r["sub"] = "tasas"
            elif "préstamo" in t:
                r["sub"] = "credito"
            elif "depósito" in t:
                r["sub"] = "depositos"
            elif "unidad de valor" in t or "coeficiente" in t or "índice para contratos" in t or "unidad de vivienda" in t:
                r["sub"] = "indices_ajuste"
            else:
                r["sub"] = "agregados"
        elif cat.startswith("Tasas de interés"):
            r["sub"] = "tasas" if t.startswith("tasa") else "credito"
        elif cat.startswith("Depósitos"):
            r["sub"] = "depositos"
        elif cat.startswith("Préstamos"):
            r["sub"] = "depositos" if "depósito" in t or "efectivo" in t else "credito"
        elif cat in ("Agregados monetarios y sus componentes", "Informe Monetario Diario", "Series.xlsm"):
            r["sub"] = "agregados"
        elif cat == "Activos y pasivos del BCRA":
            r["sub"] = "reservas" if "reserva" in t or "oro" in t or "divisas" in t else "balance_bcra"
        else:
            r["sub"] = "otros_monetarios"

    elif fuente == "BCRA Cambiario":
        r["modulo"], r["sub"] = "monetaria", "cambiario"
        r["secundarios"].append("comercio")
        r["tipo"] = "cotizacion"

    elif fuente == "ArgentinaDatos":
        r["naturaleza"] = "no oficial"
        r["primaria"] = "ArgentinaDatos (agregador privado)"
        if sid.startswith("adat:dolar_"):
            r["modulo"], r["sub"], r["tipo"] = "monetaria", "cambiario", "cotizacion"
            oficiales = ("adat:dolar_oficial_", "adat:dolar_mayorista_")
            r["primaria"] = "BCRA / bancos (redistribuido)" if sid.startswith(oficiales) else "Mercado (fuente privada)"
        elif sid == "adat:riesgo_pais":
            r["modulo"], r["sub"] = "monetaria", "financiero"
            r["primaria"] = "J.P. Morgan EMBI (redistribuido)"
        elif "inflacion" in sid:
            r["modulo"], r["sub"] = "macro", "inflacion"
            r["primaria"] = "INDEC (redistribuido)"
        else:  # UVA, tasas
            r["modulo"], r["sub"] = "monetaria", ("indices_ajuste" if sid == "adat:uva" else "tasas")
            r["primaria"] = "BCRA (redistribuido)"

    elif fuente == "Banco Mundial":
        r["naturaleza"] = "organismo internacional"
        r["modulo"], r["sub"] = "macro", "internacional"
        if cat in ("Comercio exterior", "Balanza de pagos"):
            r["secundarios"].append("comercio")
        if cat in ("Monetario", "Financiero", "Mercado de capitales", "Precios y tipo de cambio"):
            r["secundarios"].append("monetaria")

    elif fuente == "Datos Argentina":
        r["primaria"] = "Datos Argentina (distribución de organismos nacionales)"
        mapa = {"Actividad": ("macro", "actividad"), "Finanzas Públicas": ("macro", "fiscal"),
                "Sector Externo": ("comercio", "historico"), "Precios": ("macro", "inflacion"),
                "Empleo e Ingresos": ("macro", "empleo"), "Dinero y Bancos": ("monetaria", "agregados"),
                "Economía Internacional": ("macro", "internacional"), "Consumo": ("macro", "consumo"),
                "Mercados Financieros": ("monetaria", "financiero"), "Producción": ("macro", "actividad"),
                "Empresas": ("macro", "actividad"), "Inversión": ("macro", "actividad")}
        r["modulo"], r["sub"] = mapa.get(cat, (None, None))
        if "provincia" in (s["descripcion"] or "").lower() or "provincial" in (s["descripcion"] or "").lower():
            r["secundarios"].append("regional")
        if "rem" in t.split(":")[0]:
            r["sub"] = "expectativas"

    # Tipo de variable: por unidad y título (no afecta la selección de indicadores)
    if r["tipo"] == "otro":
        if "precio promedio" in t:
            r["tipo"] = "precio"
        elif re.search(r"\bvar(\.|iación|iacion)?\b|var %", t) or "incidencia" in t:
            r["tipo"] = "variacion"
        elif "%" in unidad or "porcentaje" in unidad or "tasa" in t[:12]:
            r["tipo"] = "tasa"
        elif "índice" in unidad or "indice" in unidad or t.startswith("índice") or "índice" in t:
            r["tipo"] = "indice"
        elif "personas" in unidad or "kilogramos" in unidad or "toneladas" in unidad:
            r["tipo"] = "cantidad"
        elif fuente == "BCRA" and (s["descripcion"] or "").startswith("Saldos"):
            r["tipo"] = "stock"
        elif "efecto monetario" in t or "monto" in t or r["modulo"] == "comercio":
            r["tipo"] = "flujo"
        elif "pesos por" in unidad or "cotizaci" in t:
            r["tipo"] = "cotizacion"
    return r


def estado_serie(fin: str | None, frecuencia: str | None, hoy: str) -> str:
    if not fin:
        return "historica"
    from datetime import date
    # la fecha de un dato es el INICIO de su período: se mide la antigüedad desde el fin del período
    # (un dato anual de 2024 cierra el 31/12/2024)
    periodo = {"Mensual": 30, "Trimestral": 91, "Semestral": 182, "Anual": 365}.get(frecuencia or "", 0)
    dias = (date.fromisoformat(hoy) - date.fromisoformat(min(fin, hoy)[:10])).days - periodo
    if dias <= VIGENCIA.get(frecuencia or "", 365):
        return "vigente"
    return "rezagada" if dias <= 730 else "historica"


def escala_moneda(unidad: str) -> tuple[str, str | None]:
    u = (unidad or "").lower()
    escala = "millones" if "millones" in u else ("miles" if "miles" in u else "unidades")
    moneda = "USD" if ("usd" in u or "dólar" in u and "pesos por" not in u) else ("ARS" if ("ars" in u or "pesos" in u) else None)
    return escala, moneda


def ajuste_de(titulo: str) -> str:
    t = titulo.lower()
    if "desestacionaliz" in t:
        return "desestacionalizada"
    if "tendencia" in t:
        return "tendencia-ciclo"
    return "original"


def auditar_calidad(db: sqlite3.Connection, hoy: str) -> list[tuple]:
    """Detecta inconsistencias. No modifica ningún valor: solo las registra para revisión."""
    hallazgos = []

    # 1. Misma variable publicada en dos categorías de BCRA con escalas distintas pese a declarar la misma unidad
    pares = db.execute("""
        SELECT a.id, b.id, a.unidad, b.unidad, a.titulo
        FROM series a JOIN series b ON a.fuente = 'BCRA' AND b.fuente = 'BCRA' AND a.id < b.id
          AND rtrim(a.titulo, '. ') = rtrim(b.titulo, '. ') AND a.frecuencia = b.frecuencia
          AND a.unidad = b.unidad AND a.fin = b.fin
    """).fetchall()
    for a, b, ua, ub, titulo in pares:
        fila = db.execute("""SELECT va.valor, vb.valor FROM valores va JOIN valores vb ON va.fecha = vb.fecha
                             WHERE va.serie_id = ? AND vb.serie_id = ? AND va.valor != 0 ORDER BY va.fecha DESC LIMIT 1""",
                          (a, b)).fetchone()
        if fila and fila[0]:
            ratio = fila[1] / fila[0]
            for factor in (1000, 1e6):
                if abs(ratio / factor - 1) < 0.01 or abs(ratio * factor - 1) < 0.01:
                    mayor, menor = (b, a) if ratio > 1 else (a, b)
                    hallazgos.append(("escala", "alta", mayor,
                                      f"'{titulo}': {mayor} vale {factor:g} veces {menor} en la misma fecha, aunque ambas "
                                      f"declaran '{ua}'. Lo más probable es que la escala real de {mayor} sea {factor:g} "
                                      f"veces menor a la declarada (p. ej. miles en vez de millones).",
                                      "detectado: no se corrige sin verificar con la fuente"))

    # 2. Observaciones con fecha posterior a hoy: proyecciones, valores programados o errores de ingesta
    for sid, fuente, cat, maxf, n in db.execute("""
            SELECT s.id, s.fuente, s.categoria, MAX(v.fecha), COUNT(*) FROM valores v JOIN series s ON s.id = v.serie_id
            WHERE v.fecha > ? GROUP BY s.id""", (hoy,)):
        if "poblaci" in (cat or "").lower():
            continue  # proyecciones demográficas legítimas: se marcan como 'proyectado' en clasificacion
        hallazgos.append(("fecha_futura", "info", sid,
                          f"{n} observaciones posteriores a {hoy} (hasta {maxf}). Para {fuente} corresponde a valores "
                          f"publicados por anticipado (bandas, coeficientes, tasas reguladas): se marcan 'programado'.",
                          "clasificado como programado"))

    # 3. Títulos repetidos dentro de una fuente (ambiguos sin la descripción)
    for fuente, titulo, n in db.execute("""SELECT fuente, titulo, COUNT(*) FROM series GROUP BY fuente, titulo, frecuencia
                                           HAVING COUNT(*) > 4 ORDER BY 3 DESC LIMIT 40"""):
        hallazgos.append(("titulo_ambiguo", "media", None,
                          f"{fuente}: '{titulo}' aparece {n} veces con la misma frecuencia. Se distinguen por la "
                          f"descripción (organismo/jurisdicción); conviene mostrarla junto al título.",
                          "pendiente"))

    # 4. Fuentes enteras congeladas
    for fuente, maxfin, n in db.execute("SELECT fuente, MAX(fin), COUNT(*) FROM series GROUP BY fuente"):
        if maxfin and maxfin < "2020-01-01":
            hallazgos.append(("fuente_congelada", "alta", None,
                              f"{fuente}: sus {n:,} series terminan como máximo en {maxfin}. Se conservan como "
                              f"repositorio histórico y no se usan para indicadores actuales.",
                              "mitigado: prioridad a INDEC/BCRA; reactivar cuando vuelva la API"))

    # 5. Series discontinuadas dentro de fuentes vigentes (la fuente se actualiza pero la serie no)
    for fuente, n in db.execute("""SELECT s.fuente, COUNT(*) FROM series s JOIN clasificacion c ON c.serie_id = s.id
                                   WHERE c.estado = 'historica' AND s.fuente IN ('BCRA','INDEC','BCRA Cambiario','ArgentinaDatos')
                                   GROUP BY 1"""):
        hallazgos.append(("discontinuada", "media", None,
                          f"{fuente}: {n} series sin datos en los últimos 2 años aunque la fuente sigue publicando "
                          f"(series discontinuadas o reemplazadas).", "marcadas como 'historica'"))

    # 6. Cotizaciones que siguen publicándose pero con valor cero (la fuente dejó de informar el precio)
    for sid, titulo, fin, n0 in db.execute("""
            SELECT s.id, s.titulo, s.fin, (SELECT COUNT(*) FROM valores v WHERE v.serie_id = s.id AND v.valor = 0
                                            AND v.fecha > date(s.fin, '-60 days'))
            FROM series s WHERE s.ultimo_valor = 0 AND s.fin >= date(?, '-60 days')
              AND (s.unidad LIKE '%por unidad%' OR s.unidad LIKE '%por dólar%')""", (hoy,)):
        hallazgos.append(("valor_cero", "alta", sid,
                          f"'{titulo}': el último dato ({fin}) vale 0 y hay {n0} ceros en los últimos 60 días. "
                          f"Es una cotización sin precio informado, no un valor real: se excluye de rankings y cálculos.",
                          "excluida de los paneles; serie sin modificar"))

    # 7. Series rotuladas como tasa (%) cuyos valores son porcentajes acumulados, no tasas del período
    for sid, titulo, ult in db.execute("""
            SELECT id, titulo, ultimo_valor FROM series WHERE fuente = 'BCRA' AND unidad = 'En porcentaje'
              AND titulo LIKE 'Tasa%' AND ultimo_valor > 1000 AND fin >= date(?, '-60 days')""", (hoy,)):
        hallazgos.append(("tasa_acumulada", "media", sid,
                          f"'{titulo}': el último valor es {f'{ult:,.0f}'.replace(',', '.')} %, un porcentaje acumulado compuesto desde el "
                          f"inicio de la serie y no una tasa anual. Interés entre dos fechas: (100 + A_fin) / "
                          f"(100 + A_inicio) − 1.", "el portal muestra el rendimiento de 12 meses (operación tasa12)"))
    return hallazgos


def clasificar(db: sqlite3.Connection, hoy: str | None = None) -> dict:
    hoy = hoy or time.strftime("%Y-%m-%d")
    db.executescript(ESQUEMA)
    filas = []
    db.row_factory = sqlite3.Row
    for s in db.execute("SELECT id, fuente, categoria, titulo, descripcion, unidad, frecuencia, inicio, fin FROM series"):
        s = dict(s)
        r = clasificar_serie(s)
        escala, moneda = escala_moneda(s["unidad"])
        futuro = (s["fin"] or "") > hoy
        if futuro:
            condicion = "proyectado" if r["sub"] == "demografia" else "programado"
        else:
            condicion = "observado"
        if r["sub"] == "demografia" and (s["inicio"] or "") >= "2022":
            condicion = "proyectado"  # estimaciones y proyecciones INDEC base Censo 2022, no datos censales
        filas.append((s["id"], r["modulo"], ",".join(dict.fromkeys(r["secundarios"])) or None, r["sub"],
                      "vigente" if futuro else estado_serie(s["fin"], s["frecuencia"], hoy),
                      r["naturaleza"], r["primaria"], condicion, r["tipo"], ajuste_de(s["titulo"] or ""),
                      r["cobertura"], escala, moneda))
    db.row_factory = None
    db.executemany("INSERT INTO clasificacion VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", filas)
    hallazgos = auditar_calidad(db, hoy)
    db.executemany("INSERT INTO calidad (tipo, severidad, serie_id, detalle, estado, detectado) VALUES (?,?,?,?,?,?)",
                   [(*h, hoy) for h in hallazgos])
    db.commit()
    return {"series": len(filas), "hallazgos": len(hallazgos)}


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ruta = Path(__file__).parent / "datos" / "portal.sqlite"
    con = sqlite3.connect(ruta)
    t = time.time()
    res = clasificar(con)
    print(f"Clasificadas {res['series']:,} series, {res['hallazgos']} hallazgos de calidad ({time.time() - t:.0f}s)")
    for fila in con.execute("""SELECT coalesce(modulo,'(sin clasificar)'), estado, COUNT(*) FROM clasificacion
                               GROUP BY 1, 2 ORDER BY 1, 2"""):
        print(f"  {fila[0]:<18} {fila[1]:<10} {fila[2]:>7,}")
