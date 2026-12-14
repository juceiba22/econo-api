"""
Observatorio de Economías Regionales y Cadenas Productivas: paneles calculados en el backend.

Lee datos/observatorio.sqlite (construir_observatorio.py) y, para los cruces con precios y tipo de cambio, la base
principal (IPC e ITCRM). El navegador recibe solo el resultado, en los mismos formatos de panel que el resto del portal:
  linea / columnas   {"series": [{id, etiqueta, unidad, frecuencia, fuente, fin, datos: [[fecha, valor], ...]}]}
  barras             {"filas": [{etiqueta, valor, fecha, unidad, fuente}], "unidad", "fecha", "periodo_txt"}
  tabla              {"columnas": [[clave, título, formato]], "filas": [...], "enlace": "cadena" | None}
  ficha              ficha de la cadena: descripción, cobertura, fuentes con URL y limitaciones
  aviso              texto sin gráfico: indicadores que no se calculan por falta de datos (p. ej. rentabilidad)

Reglas metodológicas que se aplican acá (docs/OBSERVATORIO_REGIONAL_COBERTURA.md, § 5):
  - Solo se suman variables aditivas (cantidades y montos); precios, índices y tasas nunca se suman entre provincias.
  - Las celdas confidenciales del OEDE no se imputan: los totales se rotulan "suma de jurisdicciones con dato".
  - Las ramas OEDE que mezclan cadenas se rotulan como tales.
  - El IPC se usa para deflactar, nunca como índice de costos. No se calcula rentabilidad sin ingresos y costos propios.
"""

from __future__ import annotations

import os
import re
import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from statistics import median

from portal import transformaciones as tr
from portal.cadenas import CADENAS, POR_ID, COBERTURA, CATEGORIAS

RAIZ = Path(__file__).resolve().parent
OBS = Path(os.environ.get("OBSERVATORIO_DB", RAIZ.parent / "datos" / "observatorio.sqlite"))
ITCRM = "bcra:itcrm"

PROVINCIAS = {
    "02": "CABA", "06": "Buenos Aires", "10": "Catamarca", "14": "Córdoba", "18": "Corrientes", "22": "Chaco",
    "26": "Chubut", "30": "Entre Ríos", "34": "Formosa", "38": "Jujuy", "42": "La Pampa", "46": "La Rioja",
    "50": "Mendoza", "54": "Misiones", "58": "Neuquén", "62": "Río Negro", "66": "Salta", "70": "San Juan",
    "74": "San Luis", "78": "Santa Cruz", "82": "Santa Fe", "86": "Santiago del Estero", "90": "Tucumán",
    "94": "Tierra del Fuego", "98": "Indeterminada",
}

F_MECON = "Ministerio de Economía (SSPMI)"
F_AGRI = "Agricultura (estimaciones agrícolas)"
F_OEDE = "OEDE (Capital Humano)"
F_INDEC = "INDEC (origen provincial de las exportaciones)"
F_INV = "INV"
F_MC = "Mercado Central de Buenos Aires (precios mayoristas)"
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
NOTA_CAMPANIA = "Campañas fechadas por el año de cierre (2024/25 = 2025), como en las series del MECON."


class SinObservatorio(Exception):
    pass


@contextmanager
def conexion():
    if not OBS.exists():
        raise SinObservatorio("La base del observatorio no está construida (correr construir_observatorio.py)")
    con = sqlite3.connect(f"file:{OBS}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        yield con
    finally:
        con.close()


def version() -> float:
    return OBS.stat().st_mtime if OBS.exists() else 0


# ---------------------------------------------------------------- utilidades

def _serie(sid, etiqueta, unidad, frecuencia, fuente, datos, nota=None) -> dict:
    datos = [[f, v] for f, v in datos if v is not None]
    return {"id": f"obs:{sid}", "etiqueta": etiqueta, "unidad": unidad, "frecuencia": frecuencia, "fuente": fuente,
            "fin": datos[-1][0] if datos else None, "nota": nota, "datos": datos}


def _panel(tipo, titulo, **kw) -> dict:
    return {"tipo": tipo, "titulo": titulo, **kw}


def _escalar(datos, escala):
    return [[f, v / escala] for f, v in datos] if escala and escala != 1 else datos


def aditiva(indicador: str, unidad: str) -> bool:
    """Cantidades y montos se pueden sumar entre territorios; precios, índices, tasas y rendimientos no."""
    i, u = (indicador or "").lower(), (unidad or "").lower()
    return not (i.startswith(("precio", "índice", "indice", "tasa", "peso promedio", "utilización", "isac"))
                or "/" in u or "índice" in u or "indice" in u or u.strip() == "%" or "por 1.000" in u)


def dimension(indicador: str, unidad: str) -> str:
    """Dimensión del observatorio a la que pertenece una variable del MECON, según su indicador."""
    i = (indicador or "").lower()
    if i.startswith(("precio", "índice de precios")):
        return "precios"
    if i.startswith("exporta"):
        return "exportaciones"
    if i.startswith(("valor agregado", "valor bruto", "índice de volumen")):
        return "industria"
    if i.startswith(("venta", "mercado interno", "consumo", "dispensa")):
        return "consumo"
    if i.startswith("valor fet"):
        return "asistencia"
    if i.startswith(("producción", "captura", "área", "elaboración", "molienda", "faena", "acopiado", "existencias",
                     "stock", "bosques", "ingreso", "salida de molino", "egreso según destino", "superficie",
                     "cantidad", "certificación", "generación", "potencia")):
        return "produccion"
    return "otros"


def _corto(prod: str) -> str:
    """'Tabaco_virginia' → 'Virginia'; 'Vino' → 'Vino'."""
    p = prod.split("_", 1)[1] if "_" in prod else prod
    return p[:1].upper() + p[1:]


# ---------------------------------------------------------------- MECON

ORDEN_ALCANCE = ["PAIS", "PROVINCIA", "DEPARTAMENTO", "INGENIO", "PUERTO", "LOCALIDAD", "PARTIDO"]


def variables(con, cadena: dict) -> list[dict]:
    """Variables MECON de la cadena (archivos declarados y filtro opcional por producto)."""
    salida = []
    for archivo, patron in cadena.get("mecon", []):
        filas = con.execute("""SELECT v.* FROM mecon_variable v JOIN fuente_archivo a ON a.id = v.archivo_id
                               WHERE a.conjunto = ? ORDER BY v.variable_id""", (archivo,)).fetchall()
        salida += [dict(f) for f in filas if not patron or re.search(patron, f["producto"])]
    return salida


def var_meta(con, vid: int) -> dict | None:
    f = con.execute("SELECT * FROM mecon_variable WHERE variable_id = ?", (vid,)).fetchone()
    return dict(f) if f else None


def _tipo_alcance(con, vid: int) -> str | None:
    tipos = {r[0] for r in con.execute("SELECT DISTINCT alcance_tipo FROM hecho_sectorial WHERE variable_id = ?", (vid,))}
    return next((t for t in ORDEN_ALCANCE if t in tipos), next(iter(tipos), None))


def mecon_total(con, vid: int, alcance: str | None = None) -> tuple[list, str | None]:
    """Serie total de una variable: la fila 'país' si existe; si no, la suma de las provincias (u otro alcance) solo
    si la variable es aditiva. Con alcance = código de provincia devuelve esa provincia. Devuelve (datos, nota)."""
    m = var_meta(con, vid)
    if not m:
        return [], None
    if alcance:
        return [[f, v] for f, v in con.execute(
            "SELECT fecha, valor FROM hecho_sectorial WHERE variable_id = ? AND alcance_id = ? ORDER BY fecha",
            (vid, alcance))], None
    tipo = _tipo_alcance(con, vid)
    if tipo == "PAIS":
        return [[f, v] for f, v in con.execute(
            "SELECT fecha, valor FROM hecho_sectorial WHERE variable_id = ? AND alcance_tipo = 'PAIS' ORDER BY fecha",
            (vid,))], None
    if not aditiva(m["indicador"], m["unidad"]):
        return [], None
    filas = con.execute("""SELECT fecha, SUM(valor), COUNT(*) FROM hecho_sectorial WHERE variable_id = ? AND alcance_tipo = ?
                           GROUP BY fecha ORDER BY fecha""", (vid, tipo)).fetchall()
    datos = [[f, v] for f, v, _ in filas]
    nota = f"Suma de {tipo.lower().replace('pais', 'país')}s con dato."
    if len(filas) > 3:
        habitual = median(n for *_, n in filas[-6:-1])
        if filas[-1][2] < habitual:
            nota += f" El último período tiene datos de {filas[-1][2]} de {int(habitual)} jurisdicciones habituales: puede ser parcial."
    return datos, nota


def mecon_por_alcance(con, vid: int, fecha: str | None = None) -> tuple[list[dict], str | None]:
    """Último valor (o el de `fecha`) de cada provincia/departamento/ingenio/puerto de la variable."""
    tipo = _tipo_alcance(con, vid)
    if tipo in (None, "PAIS"):
        return [], None
    fecha = fecha or con.execute("SELECT MAX(fecha) FROM hecho_sectorial WHERE variable_id = ? AND alcance_tipo = ?",
                                 (vid, tipo)).fetchone()[0]
    filas = []
    for aid, nombre, v in con.execute("""SELECT alcance_id, alcance_nombre, valor FROM hecho_sectorial
                                         WHERE variable_id = ? AND alcance_tipo = ? AND fecha = ?""", (vid, tipo, fecha)):
        if tipo == "PROVINCIA":
            etiqueta = PROVINCIAS.get(aid, nombre.title())
        elif tipo == "DEPARTAMENTO" and re.fullmatch(r"\d{5}", aid or ""):
            etiqueta = f"{nombre.title()} ({PROVINCIAS.get(aid[:2], aid[:2])})"
        else:
            etiqueta = nombre
        filas.append({"etiqueta": etiqueta, "valor": v, "fecha": fecha, "codigo": aid})
    return filas, fecha


def panel_mecon(con, titulo, vids, tipo="linea", escala=1, unidad=None, etiquetas=None, anios=0, nota=None, alcance=None):
    series, notas = [], []
    for k, vid in enumerate(vids):
        m = var_meta(con, vid)
        if not m:
            continue
        datos, n = mecon_total(con, vid, alcance)
        if not datos:
            continue
        if n and n not in notas:
            notas.append(n)
        series.append(_serie(f"mecon:{vid}" + (f":{alcance}" if alcance else ""), (etiquetas or {}).get(vid) or _corto(m["producto"]),
                             unidad or m["unidad"], m["frecuencia"], f"{F_MECON} – {m['fuente']}", _escalar(datos, escala)))
    if not series:
        return None
    hoy = date.today().isoformat()
    if any(s["fin"] and s["fin"] > hoy for s in series) and "Proyecc" not in titulo:
        notas.append("Incluye valores posteriores a hoy que la fuente publica como estimación o programación.")
    return _panel(tipo, titulo, series=series, anios=anios, nota=" ".join(x for x in [nota, *notas] if x) or None)


def panel_mecon_barras(con, titulo, vid, escala=1, unidad=None, top=15, nota=None):
    m = var_meta(con, vid)
    if not m:
        return None
    filas, fecha = mecon_por_alcance(con, vid)
    filas = [f for f in filas if f["valor"] is not None and f["valor"] > 0]
    if not filas:
        return None
    filas.sort(key=lambda f: -f["valor"])
    total = len(filas)
    for f in filas:
        f.update(valor=f["valor"] / escala, unidad=unidad or m["unidad"], frecuencia=m["frecuencia"],
                 fuente=f"{F_MECON} – {m['fuente']}", id=None)
    return _panel("barras", titulo, filas=filas[:top], fecha=fecha, frecuencia=m["frecuencia"], unidad=unidad or m["unidad"],
                  top=top, total_grupo=total, nota=nota)


# ---------------------------------------------------------------- deflactar con IPC (base principal)

def ipc_mensual(con_main) -> dict[str, float]:
    return {f[:7] + "-01": v for f, v in con_main.execute(
        "SELECT fecha, valor FROM valores WHERE serie_id = ? ORDER BY fecha", (tr.IPC_INDICE,))}


def deflactar(datos, frecuencia: str, ipc: dict[str, float]) -> tuple[list, str | None]:
    """Expresa valores nominales en pesos constantes. Mensual: IPC del mes. Trimestral y anual: IPC promedio del
    período, solo si el IPC cubre todos sus meses. Referencia: último período completo con IPC."""
    if not ipc:
        return [], None
    if frecuencia == "Mensual":
        ref = max(ipc)
        return [[f, v * ipc[ref] / ipc[f[:7] + "-01"]] for f, v in datos if f[:7] + "-01" in ipc],             f"{MESES[int(ref[5:7]) - 1]}-{ref[:4]}"
    meses = 12 if frecuencia == "Anual" else 3 if frecuencia == "Trimestral" else None
    if not meses:
        return [], None
    prom = {}
    for f, _ in datos:
        y, m = int(f[:4]), int(f[5:7])
        claves = [f"{y + (m - 1 + k) // 12}-{(m - 1 + k) % 12 + 1:02d}-01" for k in range(meses)]
        if all(c in ipc for c in claves):
            prom[f] = sum(ipc[c] for c in claves) / meses
    if not prom:
        return [], None
    # referencia: el último período completo del IPC con la misma frecuencia
    ultimo = max(ipc)
    y, m = int(ultimo[:4]), int(ultimo[5:7])
    if meses == 12:
        y_ref = y if m == 12 else y - 1
        ref_claves, etiqueta = [f"{y_ref}-{k:02d}-01" for k in range(1, 13)], str(y_ref)
    else:
        q = (m // 3) * 3                     # último trimestre completo
        y_ref, m_fin = (y, q) if q else (y - 1, 12)
        ref_claves = [f"{y_ref}-{k:02d}-01" for k in range(m_fin - 2, m_fin + 1)]
        etiqueta = f"{(m_fin // 3)}T-{y_ref}"
    ref = sum(ipc[c] for c in ref_claves) / meses
    return [[f, v * ref / prom[f]] for f, v in datos if f in prom], etiqueta


def panel_real(con, con_main, titulo, vids, escala=1, unidad_base="$", nota=None, etiquetas=None, alcance=None, datos_propios=None):
    """Panel a pesos constantes. datos_propios: lista de (id, etiqueta, datos, frecuencia, fuente) ya calculados."""
    ipc = ipc_mensual(con_main)
    series, ref = [], None
    entradas = list(datos_propios or [])
    for vid in vids:
        m = var_meta(con, vid)
        if not m:
            continue
        datos, _ = mecon_total(con, vid, alcance)
        entradas.append((f"mecon:{vid}:real", (etiquetas or {}).get(vid) or _corto(m["producto"]), datos, m["frecuencia"],
                         f"{F_MECON} – {m['fuente']}"))
    for sid, etiqueta, datos, frecuencia, fuente in entradas:
        reales, r = deflactar(datos, frecuencia, ipc)
        if reales:
            ref = r
            series.append(_serie(sid, etiqueta, f"{unidad_base} de {r}", frecuencia, f"{fuente}; IPC INDEC", _escalar(reales, escala)))
    if not series:
        return None
    texto = (f"A pesos constantes de {ref}, deflactado por el IPC nacional de INDEC (disponible desde diciembre de 2016). "
             "El IPC mide precios al consumidor: no es un índice de costos de producción.")
    return _panel("linea", titulo, series=series, anios=0, nota=" ".join(x for x in [nota, texto] if x))


# ---------------------------------------------------------------- estimaciones agrícolas

def panel_estimaciones(con, cadena, metrica="produccion_t", escala=1, unidad="t", titulo=None):
    series = []
    for cultivo in cadena.get("cultivos", []):
        datos = [[f"{a + 1}-01-01", v] for a, v in con.execute(
            f"""SELECT anio, SUM({metrica}) FROM produccion_agricola WHERE cultivo = ? AND provincia_id IS NOT NULL
                GROUP BY anio ORDER BY anio""", (cultivo,))]
        if datos:
            series.append(_serie(f"agri:{cultivo}:{metrica}", cultivo.capitalize(), unidad, "Anual", F_AGRI, _escalar(datos, escala)))
    if not series:
        return None
    fin = max(s["fin"] for s in series)
    nota = NOTA_CAMPANIA + " Suma de departamentos."
    if fin < "2015":
        nota += f" Serie histórica: la estimación oficial termina en la campaña que cierra en {fin[:4]}."
    nombre = {"produccion_t": "Producción", "sup_sembrada_ha": "Superficie sembrada", "sup_cosechada_ha": "Superficie cosechada"}[metrica]
    return _panel("linea", titulo or f"{nombre} por campaña (estimaciones agrícolas)", series=series, anios=0, nota=nota)


def panel_estim_deptos(con, cadena, top=15):
    cultivos = cadena.get("cultivos", [])
    if not cultivos:
        return None
    cultivo = cultivos[0]
    anio = con.execute("SELECT MAX(anio) FROM produccion_agricola WHERE cultivo = ? AND produccion_t > 0", (cultivo,)).fetchone()[0]
    if anio is None:
        return None
    filas = [{"etiqueta": f"{d} ({PROVINCIAS.get(p, p)})", "valor": v, "fecha": f"{anio + 1}-01-01", "unidad": "t",
              "frecuencia": "Anual", "fuente": F_AGRI, "id": None}
             for d, p, v in con.execute("""SELECT departamento, provincia_id, produccion_t FROM produccion_agricola
                                           WHERE cultivo = ? AND anio = ? AND produccion_t > 0 ORDER BY produccion_t DESC""",
                                        (cultivo, anio))]
    campania = f"{anio}/{str(anio + 1)[2:]}"
    return _panel("barras", f"Producción de {cultivo} por departamento, campaña {campania}", filas=filas[:top],
                  fecha=f"{anio + 1}-01-01", frecuencia="Anual", unidad="t", top=top, total_grupo=len(filas),
                  periodo_txt=f"campaña {campania}")


# ---------------------------------------------------------------- exportaciones por origen provincial

def _rubros_txt(con, rubros):
    q = ",".join("?" * len(rubros))
    return {r: n for r, n in con.execute(f"SELECT rubro, MAX(rubro_nombre) FROM exportacion_origen WHERE rubro IN ({q}) GROUP BY rubro", rubros)}


def expo_anual(con, rubros, provincia=None) -> list:
    q = ",".join("?" * len(rubros))
    extra, args = ("AND provincia_id = ?", [provincia]) if provincia else ("", [])
    return [[f"{a}-01-01", fob, kg] for a, fob, kg in con.execute(
        f"""SELECT anio, SUM(fob_usd), SUM(peso_kg) FROM exportacion_origen WHERE rubro IN ({q}) {extra}
            GROUP BY anio ORDER BY anio""", [*rubros, *args])]


def paneles_exportaciones(con, cadena) -> list[dict]:
    rubros = cadena.get("rubros", [])
    if not rubros:
        return []
    nombres = _rubros_txt(con, rubros)
    if not nombres:
        return []
    nota_rubro = "Rubros INDEC: " + "; ".join(f"{r} {n}" for r, n in nombres.items()) + "."
    if not cadena.get("rubros_exactos", True):
        nota_rubro += " Los rubros incluyen productos de otras cadenas: es una aproximación."
    salida = []
    series = []
    for r, n in nombres.items():
        datos = expo_anual(con, [r])
        series.append(_serie(f"expo:{r}:fob", n, "Millones de USD FOB", "Anual", F_INDEC, [[f, fob / 1e6] for f, fob, _ in datos]))
    salida.append(_panel("columnas" if len(series) == 1 else "linea", "Exportaciones por año (todas las provincias)",
                         series=series, anios=0, nota=nota_rubro))
    unit = []
    for r, n in nombres.items():
        datos = expo_anual(con, [r])
        unit.append(_serie(f"expo:{r}:usd_t", n, "USD por tonelada", "Anual", F_INDEC,
                           [[f, fob / kg * 1000] for f, fob, kg in datos if fob and kg]))
    salida.append(_panel("linea", "Valor unitario de exportación (precio implícito)", series=unit, anios=0,
                         nota="FOB / peso neto. Cambia con los precios y también con la composición de productos y destinos."))
    q = ",".join("?" * len(rubros))
    anio = con.execute(f"SELECT MAX(anio) FROM exportacion_origen WHERE rubro IN ({q})", rubros).fetchone()[0]
    prov = [{"etiqueta": PROVINCIAS.get(p, n or p), "valor": v / 1e6, "fecha": f"{anio}-01-01", "unidad": "Millones de USD",
             "frecuencia": "Anual", "fuente": F_INDEC, "id": None, "codigo": p}
            for p, n, v in con.execute(f"""SELECT provincia_id, provincia, SUM(fob_usd) v FROM exportacion_origen
                                           WHERE rubro IN ({q}) AND anio = ? GROUP BY provincia_id HAVING v > 0 ORDER BY v DESC""",
                                       [*rubros, anio])]
    if prov:
        salida.append(_panel("barras", f"Exportaciones por provincia de origen, {anio}", filas=prov[:12], fecha=f"{anio}-01-01",
                             frecuencia="Anual", unidad="Millones de USD", top=12, total_grupo=len(prov),
                             nota="Provincia donde se produjo la mercadería (INDEC, OPEX). 'Indeterminado' y 'Extranjero' no son provincias."))
    dest = [{"etiqueta": n, "valor": v / 1e6, "fecha": f"{anio}-01-01", "unidad": "Millones de USD", "frecuencia": "Anual",
             "fuente": F_INDEC, "id": None}
            for n, v in con.execute(f"""SELECT pais, SUM(fob_usd) v FROM exportacion_origen WHERE rubro IN ({q}) AND anio = ?
                                       GROUP BY pais_id HAVING v > 0 ORDER BY v DESC""", [*rubros, anio])]
    if dest:
        salida.append(_panel("barras", f"Principales destinos, {anio}", filas=dest[:12], fecha=f"{anio}-01-01",
                             frecuencia="Anual", unidad="Millones de USD", top=12, total_grupo=len(dest)))
    return salida


# ---------------------------------------------------------------- precios mayoristas (Mercado Central)

_ACENTOS_MC = {"LIMON": "Limón", "PELON": "Pelón", "CASTAÑA": "Castaña", "MBURUCUYA": "Mburucuyá", "SANDIA": "Sandía",
               "MELON": "Melón", "BROCOLI": "Brócoli"}
NOTA_MC = ("Promedio simple de las cotizaciones diarias del precio modal por kilo (todas las variedades, calidades, "
           "tamaños y procedencias). Cambia con los precios y también con la composición de lo que entra al mercado. "
           "Un solo mercado mayorista (Buenos Aires); pesos corrientes.")


MESES_LARGOS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
                "noviembre", "diciembre"]


def mes_parcial(ultima: str) -> bool:
    """El mes de la última cotización está incompleto si esa fecha es anterior a los 3 últimos días del mes."""
    import calendar
    y, m, d = (int(x) for x in ultima.split("-"))
    return d < calendar.monthrange(y, m)[1] - 3


def _especie(e: str) -> str:
    return _ACENTOS_MC.get(e, e.capitalize())


def _procedencia_txt(proc: str, tipo: str, prov: str | None) -> str:
    if tipo == "provincia" and prov:
        return PROVINCIAS.get(prov, proc)
    if prov:
        return f"{proc.title()} ({PROVINCIAS.get(prov, prov)})"
    return f"{proc.title()} (importado)" if tipo == "importado" else proc.title()


def mayorista_mensual(con, especie: str) -> tuple[list, str | None]:
    """[[mes, promedio del precio modal por kg]], y la última fecha cotizada."""
    try:
        filas = con.execute("""SELECT substr(fecha, 1, 7) || '-01', AVG(kg_modal), MAX(fecha) FROM precio_mayorista
                               WHERE especie = ? AND kg_modal IS NOT NULL GROUP BY 1 ORDER BY 1""", (especie,)).fetchall()
    except sqlite3.OperationalError:          # base del observatorio anterior a esta tabla
        return [], None
    return [[m, v] for m, v, _ in filas], (filas[-1][2] if filas else None)


def paneles_mayorista(con, con_main, cadena, maximo=6) -> list[dict]:
    especies = cadena.get("mercado_central") or []
    series, propios, ultima = [], [], None
    for e in especies[:maximo]:
        datos, fin = mayorista_mensual(con, e)
        if not datos:
            continue
        ultima = max(ultima or fin, fin)
        series.append(_serie(f"mc:{e}", _especie(e), "$ por kg", "Mensual", F_MC, datos))
        propios.append((f"mc:{e}:real", _especie(e), datos, "Mensual", F_MC))
    if not series:
        return []
    nota_fin = ""
    if ultima and mes_parcial(ultima):
        nota_fin = f" El último mes tiene cotizaciones hasta el {int(ultima[8:])}/{int(ultima[5:7])}/{ultima[:4]}: es parcial."
    salida = [_panel("linea", "Precio mayorista por kilo en el Mercado Central (promedio mensual)", series=series, anios=0,
                     nota=NOTA_MC + nota_fin)]
    real = panel_real(con, con_main, "Precio mayorista por kilo – a precios constantes", [], unidad_base="$ por kg",
                      datos_propios=propios, nota="Mismo promedio que el panel anterior.")
    if real:
        salida.append(real)
    principal = next((e for e in especies if mayorista_mensual(con, e)[0]), None)
    # procedencias del último mes completo de la especie principal (o del último mes con datos)
    meses = [m for m, _ in mayorista_mensual(con, principal)[0]]
    mes = meses[-2] if len(meses) > 1 and nota_fin else meses[-1]
    filas = [{"etiqueta": _procedencia_txt(proc, tipo, prov), "valor": v, "fecha": mes, "unidad": "$ por kg",
              "frecuencia": "Mensual", "fuente": F_MC, "id": None}
             for proc, tipo, prov, v in con.execute(
                 """SELECT procedencia, origen_tipo, provincia_id, AVG(kg_modal) v FROM precio_mayorista
                    WHERE especie = ? AND substr(fecha, 1, 7) = ? AND kg_modal IS NOT NULL
                    GROUP BY procedencia ORDER BY v DESC""", (principal, mes[:7]))]
    if len(filas) > 1:                       # con una sola procedencia no hay nada que comparar
        salida.append(_panel("barras", f"{_especie(principal)}: precio modal por kilo según procedencia, "
                                        f"{MESES_LARGOS[int(mes[5:7]) - 1]} de {mes[:4]}",
                             filas=filas[:15], fecha=mes, frecuencia="Mensual", unidad="$ por kg", top=15,
                             total_grupo=len(filas),
                             nota="Procedencia declarada en el Mercado Central (provincia, zona, localidad o país). "
                                  "Las diferencias reflejan también variedad, calidad y tamaño."))
    q = ",".join("?" * len(especies))
    dia = con.execute(f"SELECT MAX(fecha) FROM precio_mayorista WHERE especie IN ({q})", especies).fetchone()[0]
    if dia:
        cot = [{"especie": _especie(e), "variedad": var.title() or "–", "procedencia": _procedencia_txt(proc, tipo, prov),
                "envase": f"{env} {kg:g} kg" if kg else env, "calidad": cal or "–", "tamanio": tam or "–",
                "min": mi, "modal": mo, "max": ma}
               for e, var, proc, tipo, prov, env, kg, cal, tam, mi, mo, ma in con.execute(
                   f"""SELECT especie, variedad, procedencia, origen_tipo, provincia_id, envase, kg, calidad, tamanio,
                              kg_min, kg_modal, kg_max FROM precio_mayorista
                       WHERE fecha = ? AND especie IN ({q}) ORDER BY especie, variedad, procedencia""", [dia, *especies])]
        salida.append(_panel("tabla", f"Cotizaciones del {int(dia[8:])}/{int(dia[5:7])}/{dia[:4]} ($ por kilo)", filas=cot,
                             columnas=[["especie", "Especie", None], ["variedad", "Variedad", None],
                                       ["procedencia", "Procedencia", None], ["envase", "Envase", None],
                                       ["calidad", "Calidad", None], ["tamanio", "Tamaño", None],
                                       ["min", "Mínimo", "num0"], ["modal", "Modal", "num0"], ["max", "Máximo", "num0"]],
                             nota=f"{F_MC}. Precios por kilo de la jornada; el precio por bulto está en la base."))
    return salida


# ---------------------------------------------------------------- empleo, remuneraciones y empresas (OEDE)

def _desc_rama(con, ciiu):
    f = con.execute("SELECT descripcion FROM rama_ciiu WHERE ciiu = ?", (ciiu,)).fetchone()
    return f[0] if f else ciiu


def empleo_total(con, ciiu, variable="empleo") -> tuple[list, int]:
    """Suma de jurisdicciones con dato. Devuelve (datos, celdas confidenciales del último período)."""
    filas = con.execute("""SELECT periodo, SUM(valor), SUM(confidencial) FROM empleo_rama WHERE variable = ? AND ciiu = ?
                           GROUP BY periodo HAVING COUNT(valor) > 0 ORDER BY periodo""", (variable, ciiu)).fetchall()
    return [[p, v] for p, v, _ in filas], (filas[-1][2] if filas else 0)


def empleo_por_provincia(con, ciiu, variable="empleo"):
    periodo = con.execute("SELECT MAX(periodo) FROM empleo_rama WHERE variable = ? AND ciiu = ? AND valor IS NOT NULL",
                          (variable, ciiu)).fetchone()[0]
    acum: dict[str, list] = {}
    for prov, v, conf in con.execute("""SELECT provincia_id, valor, confidencial FROM empleo_rama
                                        WHERE variable = ? AND ciiu = ? AND periodo = ?""", (variable, ciiu, periodo)):
        a = acum.setdefault(prov, [0.0, 0, 0])
        if v is not None:
            a[0] += v
            a[1] += 1
        a[2] += conf
    return periodo, acum


def paneles_empleo(con, con_main, cadena) -> list[dict]:
    ramas = cadena.get("ciiu", [])
    if not ramas:
        return []
    salida, series, notas = [], [], []
    for cod, etiqueta, exacta in ramas:
        datos, conf = empleo_total(con, cod)
        if not datos:
            continue
        series.append(_serie(f"oede:{cod}:empleo", f"{cod} {etiqueta}", "Puestos de trabajo", "Trimestral", F_OEDE, datos))
        if not exacta:
            notas.append(f"La rama {cod} incluye otras actividades además de esta cadena.")
        if conf:
            notas.append(f"Rama {cod}: {conf} jurisdicciones con dato confidencial en el último trimestre (no se imputa).")
    if series:
        salida.append(_panel("linea", "Empleo asalariado registrado privado por rama", series=series, anios=10,
                             nota="Suma de jurisdicciones con dato publicado. " + " ".join(notas)))
    cod, etiqueta, exacta = next((r for r in ramas if r[2]), ramas[0])
    periodo, acum = empleo_por_provincia(con, cod)
    if periodo:
        filas = [{"etiqueta": PROVINCIAS.get(p, p), "valor": a[0], "fecha": periodo, "unidad": "Puestos",
                  "frecuencia": "Trimestral", "fuente": F_OEDE, "id": None, "codigo": p, "incompleta": bool(a[2])}
                 for p, a in acum.items() if a[1] and a[0] > 0]
        filas.sort(key=lambda f: -f["valor"])
        trimestre = f"{(int(periodo[5:7]) - 1) // 3 + 1}° trim. {periodo[:4]}"
        if filas:
            salida.append(_panel("barras", f"Empleo de la rama {cod} por provincia", filas=filas[:12], fecha=periodo,
                                 frecuencia="Trimestral", unidad="Puestos", top=12, total_grupo=len(filas), periodo_txt=trimestre,
                                 nota=(None if exacta else f"La rama {cod} ({_desc_rama(con, cod)}) incluye otras actividades. ")
                                 or None))
        # remuneración real en las provincias con más empleo de la rama
        principales = [f["codigo"] for f in filas[:3]]
        entradas = []
        for p in principales:
            jur = con.execute("""SELECT jurisdiccion FROM empleo_rama WHERE variable = 'remuneracion' AND ciiu = ? AND provincia_id = ?
                                 GROUP BY jurisdiccion ORDER BY COUNT(valor) DESC LIMIT 1""", (cod, p)).fetchone()
            if not jur:
                continue
            datos = [[f, v] for f, v in con.execute("""SELECT periodo, valor FROM empleo_rama WHERE variable = 'remuneracion'
                                                       AND ciiu = ? AND jurisdiccion = ? AND valor IS NOT NULL ORDER BY periodo""",
                                                    (cod, jur[0]))]
            if datos:
                entradas.append((f"oede:{cod}:rem:{p}", jur[0], datos, "Mensual", F_OEDE))
        if entradas:
            pr = panel_real(con, con_main, f"Remuneración real promedio de la rama {cod}", [], unidad_base="$",
                            datos_propios=entradas,
                            nota="Remuneración bruta promedio de los asalariados registrados (incluye aguinaldo en junio y diciembre).")
            if pr:
                salida.append(pr)
    emp = []
    for cod, etiqueta, exacta in ramas:
        datos, _ = empleo_total(con, cod, "empresas")
        if datos:
            emp.append(_serie(f"oede:{cod}:empresas", f"{cod} {etiqueta}", "Empresas", "Anual", F_OEDE, datos))
    if emp:
        salida.append(_panel("columnas" if len(emp) == 1 else "linea", "Empresas privadas activas", series=emp, anios=0,
                             nota="Empresas con empleo registrado, suma de jurisdicciones con dato publicado. El archivo del "
                                  "OEDE no trae columna 2023 y su título dice 1996-2024 aunque los encabezados llegan a 2025: "
                                  "se respetan los encabezados publicados."))
    return salida


# ---------------------------------------------------------------- paneles genéricos por dimensión (MECON)

def _elegir(con, vs, maximo=6):
    """Variables más relevantes: vigentes primero, luego por magnitud del último valor."""
    def clave(v):
        ultimo = con.execute("SELECT valor FROM hecho_sectorial WHERE variable_id = ? ORDER BY fecha DESC LIMIT 1",
                             (v["variable_id"],)).fetchone()
        return ((v["fin"] or "") >= "2024", abs(ultimo[0]) if ultimo and ultimo[0] is not None else 0)
    return sorted(vs, key=clave, reverse=True)[:maximo]


def paneles_mecon_dimension(con, con_main, cadena, dim, maximo_paneles=4) -> list[dict]:
    vs = [v for v in variables(con, cadena) if dimension(v["indicador"], v["unidad"]) == dim]
    grupos: dict[tuple, list] = {}
    for v in vs:
        grupos.setdefault((v["indicador"], v["unidad"], v["frecuencia"]), []).append(v)
    # grupos vigentes y con más datos primero
    orden = sorted(grupos.items(), key=lambda kv: (max(x["fin"] or "" for x in kv[1]) >= "2024",
                                                   sum(x["n"] or 0 for x in kv[1])), reverse=True)
    salida = []
    for (indicador, unidad, frecuencia), grupo in orden:
        if len(salida) >= maximo_paneles:
            break
        elegidas = _elegir(con, grupo)
        titulo = f"{indicador.replace('_', ' – ')} ({frecuencia.lower()})"
        if dim == "precios" and unidad.startswith("$"):
            p = panel_mecon(con, titulo + " – nominal", [v["variable_id"] for v in elegidas], anios=0)
            if p:
                salida.append(p)
            pr = panel_real(con, con_main, titulo + " – a precios constantes", [v["variable_id"] for v in elegidas],
                            unidad_base=unidad)
            if pr and len(salida) < maximo_paneles:
                salida.append(pr)
            continue
        p = panel_mecon(con, titulo, [v["variable_id"] for v in elegidas],
                        tipo="columnas" if frecuencia == "Anual" and len(elegidas) == 1 else "linea", anios=0)
        if p:
            if len(grupo) > len(elegidas):
                p["nota"] = " ".join(x for x in [p.get("nota"), f"Se muestran {len(elegidas)} de {len(grupo)} productos (los de mayor valor vigente)."] if x)
            salida.append(p)
    return salida


# ---------------------------------------------------------------- pilotos

def paneles_tabaco(con, con_main, seccion) -> list[dict]:
    T = {"virginia": (920, 917, 921, 922, 918), "burley": (869, 866, 870, 871, 867), "total": (914, 911, 915, 916, 912)}
    et = {920: "Virginia", 869: "Burley", 914: "Total", 917: "Virginia", 866: "Burley", 911: "Total",
          918: "Virginia", 867: "Burley", 912: "Total", 887: "Criollo correntino", 893: "Criollo misionero",
          875: "Criollo argentino", 881: "Criollo chaqueño"}
    s = []
    if seccion in ("produccion", "ficha"):
        s.append(panel_mecon(con, "Producción de tabaco por tipo", [920, 869, 887, 893, 875, 881], escala=1, unidad="t",
                             etiquetas=et, nota="Producción = tabaco acopiado (coincide con los kg acopiados / 1.000)."))
        if seccion == "produccion":
            s.append(panel_mecon(con, "Superficie cosechada por tipo", [918, 867, 912], unidad="ha", etiquetas=et))
            for vid, nombre in ((920, "Virginia"), (869, "Burley")):
                s.append(panel_mecon_barras(con, f"Producción de tabaco {nombre} por provincia", vid, unidad="t"))
            # rendimiento derivado: producción / superficie cosechada
            ser = []
            for prod, sup, nombre in ((920, 918, "Virginia"), (869, 867, "Burley")):
                p, _ = mecon_total(con, prod)
                a = dict(mecon_total(con, sup)[0])
                ser.append(_serie(f"tabaco:rend:{nombre}", nombre, "kg/ha", "Anual", F_MECON,
                                  [[f, v * 1000 / a[f]] for f, v in p if a.get(f)]))
            s.append(_panel("linea", "Rendimiento por tipo (derivado)", series=ser, anios=0,
                            nota="Producción (t) / superficie cosechada (ha), sumas de todas las provincias."))
    if seccion in ("precios", "ficha"):
        ser, reales = [], []
        for nombre, (prod, kg, valor, fet, sup) in T.items():
            k = dict(mecon_total(con, kg)[0])
            datos = [[f, v / k[f]] for f, v in mecon_total(con, valor)[0] if k.get(f)]
            ser.append(_serie(f"tabaco:precio:{nombre}", nombre.capitalize(), "$ por kg", "Anual", F_MECON, datos))
            reales.append((f"tabaco:precio_real:{nombre}", nombre.capitalize(), datos, "Anual", F_MECON))
        s.append(_panel("linea", "Precio promedio de acopio (implícito)", series=ser, anios=0,
                        nota="Valor del acopio / kg acopiados, pesos corrientes. Es un promedio implícito, no un precio de referencia."))
        if seccion == "precios":
            s.append(panel_real(con, con_main, "Precio promedio de acopio a pesos constantes", [], unidad_base="$ por kg",
                                datos_propios=reales))
            s.append(panel_mecon(con, "Precio de los cigarrillos (paquete de 20)", [850, 851, 852], unidad="$ por paquete",
                                 etiquetas={850: "Inferior", 851: "Promedio ponderado", 852: "Superior"}, anios=5))
            s.append(panel_real(con, con_main, "Precio promedio ponderado del paquete a pesos constantes", [851],
                                unidad_base="$ por paquete", etiquetas={851: "Promedio ponderado"}))
    if seccion in ("asistencia", "precios"):
        ser = []
        for nombre, (prod, kg, valor, fet, sup) in T.items():
            v = dict(mecon_total(con, valor)[0])
            ser.append(_serie(f"tabaco:fet_pct:{nombre}", nombre.capitalize(), "% del valor del acopio", "Anual", F_MECON,
                              [[f, x / v[f] * 100] for f, x in mecon_total(con, fet)[0] if v.get(f)]))
        s.append(_panel("linea", "Fondo Especial del Tabaco en relación con el valor del acopio", series=ser, anios=0,
                        nota="Valor FET / valor del acopio, por tipo. Ambos en pesos corrientes del mismo año."))
        s.append(panel_mecon_barras(con, "Fondo Especial del Tabaco por provincia (último año)", 916, escala=1e6,
                                    unidad="Millones de $ corrientes"))
    if seccion == "consumo":
        s.append(panel_mecon(con, "Venta de cigarrillos", [858], escala=1e6, unidad="Millones de paquetes",
                             etiquetas={858: "Total"}, anios=10))
    return [p for p in s if p]


def paneles_yerba(con, con_main, seccion) -> list[dict]:
    s = []
    if seccion in ("produccion", "ficha"):
        s.append(panel_mecon(con, "Flujo de la cadena: hoja verde, canchada y salida de molino", [244, 240, 242],
                             etiquetas={244: "Ingreso de hoja verde (t)", 240: "Yerba canchada (t)", 242: "Salida de molino (t)"},
                             escala=1, anios=5, unidad="t",
                             nota="La salida de molino se publica en kg y se muestra en toneladas."))
        # corrige la escala de la salida de molino (kg → t) sin tocar las otras series
        p = s[-1]
        if p:
            for x in p["series"]:
                if x["id"] == "obs:mecon:242":
                    x["datos"] = [[f, v / 1000] for f, v in x["datos"]]
    if seccion == "produccion":
        m = var_meta(con, 245)
        prov = [_serie(f"mecon:245:{c}", n, "t", "Mensual", f"{F_MECON} – {m['fuente']}", mecon_total(con, 245, c)[0])
                for c, n in (("54", "Misiones"), ("18", "Corrientes"))] if m else []
        if any(x["datos"] for x in prov):
            s.append(_panel("linea", "Ingreso de hoja verde por provincia", series=[x for x in prov if x["datos"]], anios=10))
        s.append(panel_mecon(con, "Producción y superficie cosechada (suma de departamentos)", [237], unidad="t",
                             etiquetas={237: "Producción"}))
        s.append(panel_mecon_barras(con, "Producción de yerba mate por departamento (último año)", 237, unidad="t"))
    if seccion in ("precios", "ficha"):
        s.append(panel_mecon(con, "Precio oficial de la hoja verde y la canchada (INYM)", [246, 238], unidad="$ por tonelada",
                             etiquetas={246: "Hoja verde", 238: "Canchada"},
                             nota="Precio puesto en secadero fijado por el INYM. La serie termina en marzo de 2024, cuando el "
                                  "INYM dejó de fijar precios: no hay serie oficial posterior."))
    if seccion == "precios":
        s.append(panel_real(con, con_main, "Precio de la hoja verde a pesos constantes", [246], unidad_base="$ por tonelada",
                            etiquetas={246: "Hoja verde"}))
        s.append(panel_mecon(con, "Precio al consumidor del paquete de 1 kg (CABA)", [247, 248], unidad="$ por kg",
                             etiquetas={247: "Base 2012", 248: "Base 2021"},
                             nota="Relevamiento de la Dirección de Estadística de la Ciudad de Buenos Aires; cambio de base en 2022."))
        s.append(panel_real(con, con_main, "Precio al consumidor a pesos constantes", [248], unidad_base="$ por kg",
                            etiquetas={248: "Paquete de 1 kg (CABA)"}))
    return [p for p in s if p]


def paneles_vino(con, con_main, seccion) -> list[dict]:
    s = []
    if seccion in ("produccion", "ficha"):
        s.append(panel_mecon(con, "Elaboración de vino y mosto", [156, 148], escala=1e6, unidad="Millones de hl",
                             etiquetas={156: "Vino", 148: "Mosto"}))
    if seccion == "produccion":
        s.append(panel_mecon(con, "Cosecha de uva para vinificar", [153], escala=1e6, unidad="Millones de quintales",
                             etiquetas={153: "Según provincia de origen"}))
        s.append(panel_mecon(con, "Superficie de viñedos", [170], escala=1e3, unidad="Miles de ha", etiquetas={170: "Superficie"},
                             tipo="columnas"))
        s.append(panel_mecon_barras(con, "Elaboración de vino por provincia (último año)", 156, escala=1e6, unidad="Millones de hl"))
        filas = [{"etiqueta": v, "valor": ha / 1e3, "fecha": f"{a}-01-01", "unidad": "Miles de ha", "frecuencia": "Anual",
                  "fuente": F_INV, "id": None}
                 for v, a, ha in con.execute("""SELECT variedad, anio, SUM(superficie_ha) h FROM vitivinicola_superficie
                                                GROUP BY variedad ORDER BY h DESC""")]
        if filas:
            s.append(_panel("barras", f"Superficie por variedad, {filas[0]['fecha'][:4]}", filas=filas[:15], fecha=filas[0]["fecha"],
                            frecuencia="Anual", unidad="Miles de ha", top=15, total_grupo=len(filas),
                            nota="Microdatos del INV, todas las provincias y estados de la variedad."))
        filas = [{"etiqueta": d.capitalize(), "valor": q / 1e6, "fecha": f"{a}-01-01", "unidad": "Millones de quintales",
                  "frecuencia": "Anual", "fuente": F_INV, "id": None}
                 for d, a, q in con.execute("""SELECT destino, anio, SUM(quintales) q FROM vitivinicola_uva GROUP BY destino ORDER BY q DESC""")]
        if filas:
            s.append(_panel("barras", f"Destino de la uva cosechada, {filas[0]['fecha'][:4]}", filas=filas,
                            fecha=filas[0]["fecha"], frecuencia="Anual", unidad="Millones de quintales"))
    if seccion in ("precios", "ficha"):
        s.append(panel_mecon(con, "Precio de traslado del vino (Mendoza, sin IVA)", [163, 161, 162], unidad="$ por hl",
                             etiquetas={163: "Tintos", 161: "Blanco escurrido", 162: "Malbec (sin certificar)"}, anios=5,
                             nota="Bolsa de Comercio de Mendoza: precio mayorista de vino a granel."))
    if seccion == "precios":
        s.append(panel_real(con, con_main, "Precio de traslado a pesos constantes", [163, 162], unidad_base="$ por hl",
                            etiquetas={163: "Tintos", 162: "Malbec (sin certificar)"}))
    if seccion == "consumo":
        s.append(panel_mecon(con, "Despachos al mercado interno", [160], escala=1e3, unidad="Miles de hl",
                             etiquetas={160: "Vino"}, anios=5))
        s.append(panel_mecon(con, "Existencias de vino", [166], escala=1e6, unidad="Millones de hl", etiquetas={166: "Total"},
                             nota="La serie publicada termina en mayo de 2024."))
    if seccion == "exportaciones_mecon":
        s.append(panel_mecon(con, "Exportaciones mensuales de vino", [158], escala=1e3, unidad="Millones de USD",
                             etiquetas={158: "Valor"}, anios=5, nota="INV vía MECON, suma de provincias de origen. Miles de USD / 1.000."))
        s.append(panel_mecon(con, "Exportaciones mensuales de vino (volumen)", [157], escala=1e3, unidad="Miles de hl",
                             etiquetas={157: "Volumen"}, anios=5))
        s.append(panel_mecon_barras(con, "Exportaciones de vino por provincia (último mes)", 158, escala=1, unidad="Miles de USD"))
    return [p for p in s if p]


PILOTOS = {"tabaco": paneles_tabaco, "yerba_mate": paneles_yerba, "vitivinicultura": paneles_vino}


# ---------------------------------------------------------------- competitividad (cruces)

def paneles_competitividad(con, con_main, cadena) -> list[dict]:
    salida = []
    rubros = cadena.get("rubros", [])
    itcrm = [[f, v] for f, v in con_main.execute("SELECT fecha, valor FROM valores WHERE serie_id = ? ORDER BY fecha", (ITCRM,))]
    if rubros and itcrm:
        expo = {f[:4]: fob for f, fob, _ in expo_anual(con, rubros)}
        anual_tc = {}
        for f, v in itcrm:
            anual_tc.setdefault(f[:4], []).append(v)
        # solo años completos del ITCRM (más de 200 días hábiles)
        tc = {a: sum(vs) / len(vs) for a, vs in anual_tc.items() if len(vs) > 200}
        comunes = sorted(set(expo) & set(tc))
        if len(comunes) > 2:
            base = comunes[0]
            salida.append(_panel("linea", "Exportaciones de la cadena y tipo de cambio real", anios=0, series=[
                _serie(f"expo:{cadena['id']}:idx", "Exportaciones (USD FOB)", f"Índice {base} = 100", "Anual", F_INDEC,
                       [[f"{a}-01-01", expo[a] / expo[base] * 100] for a in comunes if expo[base]]),
                _serie("itcrm:anual:idx", "Tipo de cambio real multilateral", f"Índice {base} = 100", "Anual", "BCRA",
                       [[f"{a}-01-01", tc[a] / tc[base] * 100] for a in comunes]),
            ], nota=f"Ambas series como índice {base} = 100 en un mismo eje. ITCRM: promedio anual (BCRA); suba = peso "
                    "más depreciado en términos reales. La correlación no implica causalidad: también influyen precios "
                    "internacionales, cosecha y demanda externa."))
        unit = {f[:4]: fob / kg * 1000 for f, fob, kg in expo_anual(con, rubros) if fob and kg}
        comunes = sorted(set(unit) & set(tc))
        if len(comunes) > 2:
            base = comunes[0]
            salida.append(_panel("linea", "Precio implícito de exportación y tipo de cambio real", anios=0, series=[
                _serie(f"expo:{cadena['id']}:usdt_idx", "USD por tonelada exportada", f"Índice {base} = 100", "Anual", F_INDEC,
                       [[f"{a}-01-01", unit[a] / unit[base] * 100] for a in comunes]),
                _serie("itcrm:anual:idx", "Tipo de cambio real multilateral", f"Índice {base} = 100", "Anual", "BCRA",
                       [[f"{a}-01-01", tc[a] / tc[base] * 100] for a in comunes]),
            ], nota="Valor unitario en dólares corrientes."))
    # precios internos de la cadena frente al IPC general (poder de compra del producto)
    ipc = ipc_mensual(con_main)
    precios = [v for v in variables(con, cadena) if dimension(v["indicador"], v["unidad"]) == "precios"
               and v["unidad"].startswith("$") and v["frecuencia"] == "Mensual" and (v["fin"] or "") >= "2018"]
    precios = _elegir(con, precios, 3)
    if precios and ipc:
        series = []
        base = "2017-01-01"
        b_ipc = ipc.get(base)
        for v in precios:
            datos = dict(mecon_total(con, v["variable_id"])[0])
            if base in datos and datos[base]:
                series.append(_serie(f"mecon:{v['variable_id']}:idx", _corto(v["producto"]), "Índice ene-2017 = 100", "Mensual",
                                     F_MECON, [[f, x / datos[base] * 100] for f, x in sorted(datos.items()) if f >= base]))
        if series and b_ipc:
            series.append(_serie("ipc:idx", "IPC nivel general", "Índice ene-2017 = 100", "Mensual", "INDEC",
                                 [[f, x / b_ipc * 100] for f, x in sorted(ipc.items()) if f >= base]))
            salida.append(_panel("linea", "Precios de la cadena frente al IPC general", series=series, anios=0,
                                 nota="Si el precio crece menos que el IPC, el producto pierde poder de compra frente a la canasta "
                                      "del consumidor. El IPC no es un índice de costos de producción: no mide la rentabilidad."))
    if cadena["id"] == "tabaco":
        salida += [p for p in paneles_tabaco(con, con_main, "asistencia") if p]
    salida.append(_panel("aviso", "Rentabilidad y márgenes", texto=(
        "No se calcula. Para estimar márgenes hacen falta ingresos y costos de la misma fuente y período; no hay series "
        "oficiales de costos de producción para esta cadena" + (
            " (solo existe el índice de costo del pollo parrillero, todavía no integrado)" if cadena["id"] == "avicola" else "")
        + ". No se usa el IPC como sustituto de un índice de costos.")))
    return salida


# ---------------------------------------------------------------- ficha y secciones

SECCIONES_CADENA = {"produccion", "precios", "exportaciones", "empleo", "competitividad"}


def _fuentes_cadena(con, cadena) -> list[dict]:
    conjuntos = [a for a, _ in cadena.get("mecon", [])]
    filas = []
    if conjuntos:
        q = ",".join("?" * len(conjuntos))
        filas += con.execute(f"SELECT * FROM fuente_archivo WHERE tabla = 'hecho_sectorial' AND conjunto IN ({q})", conjuntos).fetchall()
    if cadena.get("cultivos"):
        filas += con.execute("SELECT * FROM fuente_archivo WHERE tabla = 'produccion_agricola'").fetchall()
    if cadena.get("ciiu"):
        filas += con.execute("SELECT * FROM fuente_archivo WHERE tabla = 'empleo_rama'").fetchall()
    if cadena.get("rubros"):
        filas += con.execute("SELECT * FROM fuente_archivo WHERE tabla = 'exportacion_origen'").fetchall()
    if cadena["id"] == "vitivinicultura":
        filas += con.execute("SELECT * FROM fuente_archivo WHERE tabla LIKE 'vitivinicola%'").fetchall()
    if cadena.get("mercado_central"):
        filas += con.execute("SELECT * FROM fuente_archivo WHERE tabla = 'precio_mayorista' ORDER BY archivo").fetchall()
    return [{"organismo": f["organismo"], "archivo": f["archivo"], "url": f["url"], "publicado": f["publicado"],
             "descargado": f["descargado"], "registros": f["registros"], "sha256": f["sha256"][:12], "licencia": f["licencia"]}
            for f in filas]


def ficha(con, con_main, cadena) -> list[dict]:
    cab = _panel("ficha", cadena["nombre"], descripcion=cadena["descripcion"], categoria=CATEGORIAS[cadena["categoria"]],
                 cobertura=COBERTURA[cadena["cobertura"]], cobertura_id=cadena["cobertura"], piloto=bool(cadena.get("piloto")),
                 provincias=[PROVINCIAS.get(p, p) for p in cadena.get("provincias", [])],
                 limitaciones=cadena.get("limitaciones", []), fuentes=_fuentes_cadena(con, cadena))
    paneles = [cab]
    if cadena["id"] in PILOTOS:
        paneles += PILOTOS[cadena["id"]](con, con_main, "ficha")
    else:
        paneles += paneles_mecon_dimension(con, con_main, cadena, "produccion", 2)
        paneles += paneles_mecon_dimension(con, con_main, cadena, "precios", 1)
    paneles += paneles_mayorista(con, con_main, cadena)[:1]
    expo = paneles_exportaciones(con, cadena)
    paneles += expo[:1] + expo[2:3]
    emp = paneles_empleo(con, con_main, cadena)
    paneles += emp[:1]
    return [p for p in paneles if p]


def paneles_seccion(con, con_main, seccion: str, cadena: dict) -> list[dict]:
    piloto = PILOTOS.get(cadena["id"])
    salida = []
    if seccion == "produccion":
        if piloto:
            salida += piloto(con, con_main, "produccion")
        else:
            salida += paneles_mecon_dimension(con, con_main, cadena, "produccion")
            salida += paneles_mecon_dimension(con, con_main, cadena, "industria", 1)
        if cadena.get("cultivos"):
            salida += [panel_estimaciones(con, cadena), panel_estimaciones(con, cadena, "sup_sembrada_ha", unidad="ha"),
                       panel_estim_deptos(con, cadena)]
    elif seccion == "precios":
        salida += piloto(con, con_main, "precios") if piloto else paneles_mecon_dimension(con, con_main, cadena, "precios")
        salida += piloto(con, con_main, "consumo") if piloto else paneles_mecon_dimension(con, con_main, cadena, "consumo", 2)
        salida += paneles_mayorista(con, con_main, cadena)
        if cadena["id"] not in ("tabaco",):
            salida.append(_panel("aviso", "Costos de producción", texto=(
                "No hay una serie oficial de costos de producción integrada para esta cadena. No se reemplaza con el IPC, "
                "que mide precios al consumidor.")))
    elif seccion == "exportaciones":
        salida += paneles_exportaciones(con, cadena)
        if cadena["id"] == "vitivinicultura":
            salida += paneles_vino(con, con_main, "exportaciones_mecon")
        else:
            salida += paneles_mecon_dimension(con, con_main, cadena, "exportaciones", 2)
    elif seccion == "empleo":
        salida += paneles_empleo(con, con_main, cadena)
    elif seccion == "competitividad":
        salida += paneles_competitividad(con, con_main, cadena)
    salida = [p for p in salida if p]
    if not salida:
        salida.append(_panel("aviso", "Sin datos estructurados", texto=(
            f"No hay series oficiales estructuradas de {cadena['nombre'].lower()} para esta dimensión. "
            "Ver la ficha de la cadena y el informe de cobertura.")))
    return salida


# ---------------------------------------------------------------- resumen productivo (todas las cadenas)

def _ultimo_y_var(datos):
    if not datos:
        return None, None, None
    f, v = datos[-1]
    previo = next((x for g, x in reversed(datos[:-1]) if g[:4] == str(int(f[:4]) - 1) and g[5:] == f[5:]), None)
    return f, v, ((v / previo - 1) * 100 if previo else None)


def tabla_cadenas(con) -> dict:
    filas = []
    for c in CADENAS:
        fila = {"id": c["id"], "cadena": c["nombre"], "categoria": CATEGORIAS[c["categoria"]], "cobertura": COBERTURA[c["cobertura"]],
                "indicador": None, "valor": None, "unidad": None, "fecha": None, "var": None, "expo": None, "expo_anio": None}
        pp = c.get("produccion_principal")
        if pp:
            m = var_meta(con, pp[0])
            datos, _ = mecon_total(con, pp[0])
            f, v, var = _ultimo_y_var(datos)
            if f:
                fila.update(indicador=pp[1], valor=v, unidad=m["unidad"], fecha=f, var=var)
        if c.get("rubros"):
            q = ",".join("?" * len(c["rubros"]))
            r = con.execute(f"""SELECT anio, SUM(fob_usd) FROM exportacion_origen WHERE rubro IN ({q})
                                GROUP BY anio ORDER BY anio DESC LIMIT 1""", c["rubros"]).fetchone()
            if r:
                fila.update(expo=r[1] / 1e6, expo_anio=r[0])
        filas.append(fila)
    return _panel("tabla", "Catálogo de cadenas productivas", enlace="cadena", filas=filas, columnas=[
        ["cadena", "Cadena", None], ["categoria", "Tipo", None], ["cobertura", "Cobertura de datos", None],
        ["expo", "Exportaciones (millones USD)", "num1"], ["expo_anio", "Año", "anio"]],
        nota="Clic en una cadena para ver su ficha. Exportaciones: rubros INDEC por provincia de origen; los rubros compartidos "
             "(p. ej. cítricos) se repiten en cada cadena que los usa.")


def resumen(con, con_main) -> list[dict]:
    salida = []
    # exportaciones por cadena, último año, sin repetir rubros compartidos
    grupos: dict[tuple, list] = {}
    for c in CADENAS:
        if c.get("rubros"):
            grupos.setdefault(tuple(sorted(c["rubros"])), []).append(c)
    anio = con.execute("SELECT MAX(anio) FROM exportacion_origen").fetchone()[0]
    filas = []
    for rubros, cs in grupos.items():
        q = ",".join("?" * len(rubros))
        v = con.execute(f"SELECT SUM(fob_usd) FROM exportacion_origen WHERE rubro IN ({q}) AND anio = ?", [*rubros, anio]).fetchone()[0]
        if v:
            aprox = any(not c.get("rubros_exactos", True) for c in cs)
            filas.append({"etiqueta": " / ".join(c["nombre"] for c in cs) + (" *" if aprox else ""), "valor": v / 1e6,
                          "fecha": f"{anio}-01-01", "unidad": "Millones de USD", "frecuencia": "Anual", "fuente": F_INDEC,
                          "id": None, "destacada": any(c.get("piloto") for c in cs)})
    filas.sort(key=lambda f: -f["valor"])
    salida.append(_panel("barras", f"Exportaciones por cadena, {anio}", filas=filas, fecha=f"{anio}-01-01", frecuencia="Anual",
                         unidad="Millones de USD", periodo_txt=str(anio),
                         nota="Rubros INDEC de la base de origen provincial de las exportaciones. * El rubro incluye productos "
                              "de otras cadenas. En gris, las cadenas piloto."))
    # empleo industrial en ramas exactas
    filas = []
    for c in CADENAS:
        for cod, etiqueta, exacta in c.get("ciiu", []):
            if exacta and not any(f["codigo"] == cod for f in filas):
                datos, conf = empleo_total(con, cod)
                if datos:
                    filas.append({"etiqueta": f"{c['nombre']}: {etiqueta}", "valor": datos[-1][1], "fecha": datos[-1][0],
                                  "unidad": "Puestos", "frecuencia": "Trimestral", "fuente": F_OEDE, "id": None, "codigo": cod,
                                  "incompleta": bool(conf), "destacada": bool(c.get("piloto"))})
    filas.sort(key=lambda f: -f["valor"])
    if filas:
        periodo = max(f["fecha"] for f in filas)
        salida.append(_panel("barras", "Empleo registrado en ramas propias de cada cadena", filas=filas, fecha=periodo,
                             frecuencia="Trimestral", unidad="Puestos",
                             periodo_txt=f"{(int(periodo[5:7]) - 1) // 3 + 1}° trim. {periodo[:4]}",
                             nota="Solo ramas CIIU que corresponden a una única cadena; las ramas primarias mezcladas (cultivos "
                                  "industriales, frutas, cría de ganado) se ven en cada ficha."))
    pilotos = [POR_ID[i] for i in PILOTOS]
    salida.append(_panel("linea", "Exportaciones de las cadenas piloto", anios=0, series=[
        _serie(f"expo:{c['id']}:fob", c["nombre"], "Millones de USD FOB", "Anual", F_INDEC,
               [[f, fob / 1e6] for f, fob, _ in expo_anual(con, c["rubros"])]) for c in pilotos]))
    salida.append(tabla_cadenas(con))
    return salida


def cobertura_resumen() -> dict:
    return {k: sum(1 for c in CADENAS if c["cobertura"] == k) for k in COBERTURA}
