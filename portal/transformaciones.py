"""
Motor de transformaciones de series (se ejecuta en el backend sobre una o dos series; nunca evalúa código).

Todas las funciones reciben y devuelven listas [[fecha 'YYYY-MM-DD', valor], ...] ordenadas por fecha.
Reglas generales:
  - nunca se divide por cero ni por valores faltantes: ese punto se omite;
  - no se extrapolan valores: si falta el deflactor o el denominador de una fecha, el punto se omite;
  - cada operación declara a qué tipos de variable aplica (ver APLICA) para no producir resultados sin sentido
    (p. ej. deflactar una tasa o acumular un stock).

Fórmulas (x_t = valor en t; k = períodos por año según frecuencia):
  var        variación % respecto del período anterior          (x_t / x_{t-1} − 1) × 100
  ia         variación % interanual                              (x_t / x_{t-1 año} − 1) × 100
  dif        diferencia absoluta con el período anterior         x_t − x_{t-1}
  dif_ia     diferencia absoluta interanual                      x_t − x_{t-1 año}
  acum       variación acumulada en el año calendario
               - sobre niveles/índices:                          (x_t / x_{dic año anterior} − 1) × 100
               - sobre variaciones % mensuales (compuesta):      (Π (1 + r_i/100) − 1) × 100, i = ene..t
  base100    índice base 100 en la fecha elegida (o la primera) x_t / x_base × 100
  mm         media móvil de n períodos                           Σ x_{t-n+1..t} / n
  suma12     suma móvil de 12 meses (flujos mensuales)           Σ x_{t-11..t}
  anualizar  tasa mensual → anual compuesta                      ((1 + r/100)^12 − 1) × 100
  real       valores a pesos constantes del último mes con IPC   x_t × IPC_ref / IPC_mes(t)
  usd        pesos → dólares al tipo de cambio mayorista         x_t / TC_t (TC del mismo día o el último hábil previo)
  ratio      cociente de dos series                              x_t / y_t
  share      participación %                                     x_t / y_t × 100
  resta      diferencia entre dos series                         x_t − y_t
  brecha     brecha % entre dos cotizaciones                     (x_t / y_t − 1) × 100
  per_capita valor por habitante (población anual)               x_t / P_año(t)
  fisher     tasa real (ecuación de Fisher)                      ((1 + i_t/100) / (1 + π_t/100) − 1) × 100
  tasa12     rendimiento de 12 meses de una tasa acumulada (%)  ((100 + A_t) / (100 + A_{t-1 año}) − 1) × 100
             (las tasas de uso judicial del BCRA se publican como porcentaje acumulado compuesto)
  mensual    lleva una serie diaria a mensual: suma de los flujos del mes (flujos y variaciones en moneda),
             último dato para stocks, promedio para tasas, cotizaciones e índices
"""

from __future__ import annotations

from bisect import bisect_right
from datetime import date

IPC_INDICE = "indec:ipc_nacional:587e3d0910ce"   # IPC nivel general nacional, base dic-2016 = 100
TC_MAYORISTA = "bcra:5"                          # Comunicación A 3500
POBLACION = "wb:SP.POP.TOTL"                     # Banco Mundial, población total anual

K_ANUAL = {"Diaria": None, "Semanal": 52, "Mensual": 12, "Trimestral": 4, "Semestral": 2, "Anual": 1}

OPERACIONES = {
    # id: (nombre, unidad resultante o None si conserva la unidad, tipos de variable admitidos o None = todos)
    "nivel": ("Nivel", None, None),
    "var": ("Variación % período anterior", "%", {"stock", "flujo", "indice", "precio", "cotizacion", "cantidad", "otro"}),
    "ia": ("Variación % interanual", "%", {"stock", "flujo", "indice", "precio", "cotizacion", "cantidad", "otro"}),
    "dif": ("Diferencia con período anterior", None, None),
    "dif_ia": ("Diferencia interanual", None, None),
    "acum": ("Variación % acumulada en el año", "%", {"indice", "precio", "cotizacion", "stock", "variacion"}),
    "base100": ("Índice base 100", "Índice base 100", {"stock", "flujo", "indice", "precio", "cotizacion", "cantidad", "otro"}),
    "mm": ("Media móvil", None, None),
    "suma12": ("Suma móvil 12 meses", None, {"flujo", "cantidad"}),
    "anualizar": ("Tasa mensual anualizada", "% anual", {"variacion"}),
    "real": ("A pesos constantes (IPC)", None, {"stock", "flujo", "precio", "otro"}),
    "usd": ("En dólares (mayorista)", None, {"stock", "flujo", "precio", "otro"}),
    "ratio": ("Cociente entre series", "cociente", None),
    "share": ("Participación %", "%", None),
    "resta": ("Diferencia entre series", None, None),
    "brecha": ("Brecha %", "%", None),
    "per_capita": ("Por habitante", None, {"stock", "flujo", "otro"}),
    "fisher": ("Tasa real (Fisher)", "% real", {"tasa", "variacion"}),
    "mensual": ("Agregado mensual", None, None),
    "tasa12": ("Rendimiento de 12 meses (tasa acumulada)", "% en 12 meses", {"tasa"}),
}


class ErrorTransformacion(ValueError):
    pass


def _d(f: str) -> date:
    return date.fromisoformat(f[:10])


def _hace_un_anio(f: str) -> str:
    d = _d(f)
    try:
        return d.replace(year=d.year - 1).isoformat()
    except ValueError:          # 29 de febrero
        return d.replace(year=d.year - 1, day=28).isoformat()


def _valido(v) -> bool:
    return v is not None and v == v


def var(datos):
    return [[f, (v / v0 - 1) * 100] for (_, v0), (f, v) in zip(datos, datos[1:]) if _valido(v) and _valido(v0) and v0 != 0]


def dif(datos):
    return [[f, v - v0] for (_, v0), (f, v) in zip(datos, datos[1:]) if _valido(v) and _valido(v0)]


def _anterior_anual(datos, frecuencia):
    """Para cada punto devuelve el valor de hace un año: misma fecha (mensual/trimestral/anual) o el último
    dato disponible en o antes de esa fecha (diaria/semanal), con tolerancia de 7 días."""
    fechas = [f for f, _ in datos]
    exacto = dict(datos)
    for f, v in datos:
        objetivo = _hace_un_anio(f)
        if K_ANUAL.get(frecuencia):
            yield f, v, exacto.get(objetivo)
        else:
            i = bisect_right(fechas, objetivo) - 1
            if i >= 0 and (_d(objetivo) - _d(fechas[i])).days <= 7:
                yield f, v, datos[i][1]
            else:
                yield f, v, None


def ia(datos, frecuencia):
    return [[f, (v / v0 - 1) * 100] for f, v, v0 in _anterior_anual(datos, frecuencia)
            if _valido(v) and _valido(v0) and v0 != 0]


def tasa12(datos, frecuencia):
    return [[f, ((100 + v) / (100 + v0) - 1) * 100] for f, v, v0 in _anterior_anual(datos, frecuencia)
            if _valido(v) and _valido(v0) and v0 != -100]


def dif_ia(datos, frecuencia):
    return [[f, v - v0] for f, v, v0 in _anterior_anual(datos, frecuencia) if _valido(v) and _valido(v0)]


def acum(datos, tipo_variable):
    salida = []
    if tipo_variable == "variacion":           # composición de variaciones % del período
        anio, factor = None, 1.0
        for f, v in datos:
            if f[:4] != anio:
                anio, factor = f[:4], 1.0
            if _valido(v):
                factor *= 1 + v / 100
                salida.append([f, (factor - 1) * 100])
        return salida
    cierre = {}                                # último valor de cada año
    for f, v in datos:
        if _valido(v):
            cierre[f[:4]] = v
    for f, v in datos:
        base = cierre.get(str(int(f[:4]) - 1))
        if _valido(v) and base:
            salida.append([f, (v / base - 1) * 100])
    return salida


def base100(datos, fecha_base: str | None = None):
    if not datos:
        return []
    if fecha_base:
        fechas = [f for f, _ in datos]
        i = max(0, bisect_right(fechas, fecha_base) - 1)
    else:
        i = 0
    base = datos[i][1]
    if not _valido(base) or base == 0:
        raise ErrorTransformacion("El valor en la fecha base es cero o falta; elegí otra fecha base.")
    return [[f, v / base * 100] for f, v in datos if _valido(v)]


def mm(datos, n: int = 3):
    n = max(1, min(int(n), 365))
    salida, ventana, suma = [], [], 0.0
    for f, v in datos:
        if not _valido(v):
            continue
        ventana.append(v)
        suma += v
        if len(ventana) > n:
            suma -= ventana.pop(0)
        if len(ventana) == n:
            salida.append([f, suma / n])
    return salida


def suma12(datos, frecuencia):
    if frecuencia != "Mensual":
        raise ErrorTransformacion("La suma móvil de 12 meses solo aplica a series mensuales.")
    return [[f, v * 12] for f, v in mm(datos, 12)]


def anualizar(datos):
    return [[f, ((1 + v / 100) ** 12 - 1) * 100] for f, v in datos if _valido(v)]


def _por_mes(datos, como="promedio"):
    """Agrega a mensual (fecha = día 1 del mes): promedio para cotizaciones/tasas, último dato para stocks."""
    grupos = {}
    for f, v in datos:
        if _valido(v):
            grupos.setdefault(f[:7] + "-01", []).append(v)
    return {m: (sum(vs) / len(vs) if como == "promedio" else vs[-1]) for m, vs in grupos.items()}


def real(datos, ipc):
    """Deflacta con el IPC del mes de cada dato y expresa en pesos del último mes con IPC publicado."""
    indice = _por_mes(ipc, "ultimo")
    if not indice:
        raise ErrorTransformacion("No hay datos del IPC para deflactar.")
    ref_mes = max(indice)
    ref = indice[ref_mes]
    salida = [[f, v * ref / indice[f[:7] + "-01"]] for f, v in datos
              if _valido(v) and indice.get(f[:7] + "-01")]
    if not salida:
        raise ErrorTransformacion("La serie no se superpone con el IPC (disponible desde dic-2016).")
    return salida, ref_mes


def _alinear(datos, otra, tolerancia_dias=7):
    """Une cada fecha de `datos` con el último valor de `otra` en o antes de esa fecha (sin extrapolar)."""
    fechas = [f for f, _ in otra]
    for f, v in datos:
        i = bisect_right(fechas, f) - 1
        if i >= 0 and (_d(f) - _d(fechas[i])).days <= tolerancia_dias:
            yield f, v, otra[i][1]
        else:
            yield f, v, None


def usd(datos, tc, frecuencia):
    if frecuencia == "Diaria":
        pares = _alinear(datos, tc)
    else:                                        # mensual o menor: TC promedio del mes
        prom = _por_mes(tc, "promedio")
        pares = ((f, v, prom.get(f[:7] + "-01")) for f, v in datos)
    return [[f, v / t] for f, v, t in pares if _valido(v) and _valido(t) and t != 0]


def mensual(datos, como: str):
    """Agrega a mensual (fecha = día 1 del mes). como: 'suma', 'ultimo' o 'promedio'."""
    if como == "suma":
        grupos = {}
        for f, v in datos:
            if _valido(v):
                grupos[f[:7] + "-01"] = grupos.get(f[:7] + "-01", 0.0) + v
        salida = [[m, v] for m, v in sorted(grupos.items())]
        # un mes cuyo último dato es anterior al día 25 está incompleto: sumarlo subestimaría el flujo
        if salida and datos and int(datos[-1][0][8:10]) < 25:
            salida.pop()
        return salida
    return [[m, v] for m, v in sorted(_por_mes(datos, como).items())]


def _al_mes(datos):
    """Fechas mensuales a día 1 (el BCRA fecha sus series mensuales a fin de mes; INDEC, a inicio)."""
    return [[f[:7] + "-01", v] for f, v in datos]


def combinar(datos, otra, op: str, frec_a: str, frec_b: str):
    """ratio, share, resta, brecha o fisher entre dos series. Si la frecuencia difiere se lleva la más alta a
    mensual (promedio) y ambas se fechan el día 1 del mes."""
    if frec_a != frec_b:
        if "Diaria" in (frec_a, frec_b) or "Semanal" in (frec_a, frec_b):
            a = sorted(_por_mes(datos).items()) if frec_a in ("Diaria", "Semanal") else _al_mes(datos)
            b = sorted(_por_mes(otra).items()) if frec_b in ("Diaria", "Semanal") else _al_mes(otra)
            datos, otra = [list(p) for p in a], [list(p) for p in b]
        else:
            raise ErrorTransformacion(f"No se pueden combinar series {frec_a.lower()} y {frec_b.lower()}.")
    elif frec_a == "Mensual":
        datos, otra = _al_mes(datos), _al_mes(otra)
    otra_d = dict((f, v) for f, v in otra)
    salida = []
    for f, v in datos:
        w = otra_d.get(f)
        if not (_valido(v) and _valido(w)):
            continue
        if op == "resta":
            salida.append([f, v - w])
        elif op == "brecha" and w != 0:
            salida.append([f, (v / w - 1) * 100])
        elif op == "fisher":
            if w != -100:
                salida.append([f, ((1 + v / 100) / (1 + w / 100) - 1) * 100])
        elif w != 0:
            salida.append([f, v / w * (100 if op == "share" else 1)])
    return salida


def per_capita(datos, poblacion):
    anual = {f[:4]: v for f, v in poblacion if _valido(v) and v > 0}
    return [[f, v / anual[f[:4]]] for f, v in datos if _valido(v) and f[:4] in anual]


def aplicar(op: str, datos, meta: dict, clasif: dict | None, cargar, param: str | None = None,
            id2: str | None = None) -> dict:
    """Aplica `op` y devuelve {'datos', 'unidad', 'nota'}. `cargar(id)` devuelve (meta, datos) de otra serie."""
    if op not in OPERACIONES:
        raise ErrorTransformacion(f"Operación desconocida: {op}")
    nombre, unidad_res, admite = OPERACIONES[op]
    tipo = (clasif or {}).get("tipo_variable") or "otro"
    if admite and tipo not in admite:
        raise ErrorTransformacion(f"«{nombre}» no aplica a una serie de tipo «{tipo}».")
    frec = meta.get("frecuencia") or ""
    unidad = unidad_res or meta.get("unidad")
    nota = None

    if op == "nivel":
        res = datos
    elif op == "var":
        res = var(datos)
    elif op == "ia":
        res = ia(datos, frec)
    elif op == "tasa12":
        res = tasa12(datos, frec)
        nota = "Calculado desde la tasa acumulada que publica el BCRA"
    elif op == "dif":
        res = dif(datos)
    elif op == "dif_ia":
        res = dif_ia(datos, frec)
    elif op == "acum":
        res = acum(datos, tipo)
        nota = "Composición de variaciones del período" if tipo == "variacion" else "Respecto del cierre del año anterior"
    elif op == "base100":
        res = base100(datos, param)
        nota = f"Base 100 = {param or (datos[0][0] if datos else '')}"
    elif op == "mm":
        n = int(param or 3)
        res = mm(datos, n)
        nota = f"Media móvil de {n} períodos"
    elif op == "suma12":
        res = suma12(datos, frec)
    elif op == "anualizar":
        res = anualizar(datos)
    elif op == "real":
        if (clasif or {}).get("moneda") not in ("ARS", None):
            raise ErrorTransformacion("Solo se deflactan series en pesos.")
        _, ipc = cargar(IPC_INDICE)
        res, ref = real(datos, ipc)
        unidad = f"{meta.get('unidad') or ''} a precios de {ref[:7]}".strip()
        nota = "Deflactado por IPC nacional (INDEC)"
    elif op == "usd":
        if (clasif or {}).get("moneda") != "ARS":
            raise ErrorTransformacion("Solo se convierten a dólares series en pesos.")
        _, tc = cargar(TC_MAYORISTA)
        res = usd(datos, tc, frec)
        unidad = (meta.get("unidad") or "").replace("ARS", "USD").replace("pesos", "dólares") or "USD"
        nota = "Tipo de cambio mayorista A3500 (BCRA)"
    elif op == "mensual":
        if frec not in ("Diaria", "Semanal"):
            raise ErrorTransformacion("El agregado mensual solo aplica a series diarias o semanales.")
        moneda = (clasif or {}).get("moneda")
        como = "suma" if tipo == "flujo" or (tipo == "variacion" and moneda) else "ultimo" if tipo == "stock" else "promedio"
        res = mensual(datos, como)
        nota = {"suma": "Suma de los datos diarios del mes", "ultimo": "Último dato de cada mes",
                "promedio": "Promedio mensual de los datos diarios"}[como]
        frec = "Mensual"
    elif op in ("ratio", "share", "resta", "brecha", "fisher"):
        if not id2:
            raise ErrorTransformacion("Esta operación necesita una segunda serie (id2).")
        meta2, datos2 = cargar(id2)
        frec2 = meta2.get("frecuencia") or ""
        res = combinar(datos, datos2, op, frec, frec2)
        if frec != frec2:
            frec = "Mensual"
        nota = f"Respecto de: {meta2.get('titulo')}"
    elif op == "per_capita":
        _, pob = cargar(id2 or POBLACION)
        res = per_capita(datos, pob)
        unidad = f"{meta.get('unidad') or ''} por habitante".strip()
        nota = "Población total anual (Banco Mundial)" if not id2 else None
    return {"datos": res, "unidad": unidad, "nota": nota, "operacion": nombre, "frecuencia": frec}
