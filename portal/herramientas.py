"""
Herramientas de consulta: cálculos puros sobre listas [[fecha, valor], ...] (sin acceso a la base ni a la red).

Convenciones:
  - Los meses se expresan 'YYYY-MM'. El IPC de un mes es el índice de ese mes (INDEC, base dic-2016 = 100).
  - "Actualizar por inflación de A a B" = monto × IPC_B / IPC_A.
  - Un valor diario "en una fecha" es el último dato publicado en o antes de esa fecha (hasta 10 días antes);
    nunca se extrapola hacia adelante.

Fórmulas:
  variación real            ((1 + v_nominal) / (1 + π) − 1) × 100
  tasa anualizada           ((1 + v)^(12 / meses) − 1) × 100
  TNA → tasa del período    TNA × días / 365
  TNA → TEA                 (1 + TNA × días / 365)^(365 / días) − 1
  inflación del período     (1 + π_anual)^(días / 365) − 1
  plazo fijo renovado       Π_m (1 + TNA_prom(m) × días(m) / 365), un mes m por renovación
"""

from __future__ import annotations

import calendar
import math
from bisect import bisect_right
from datetime import date


class ErrorHerramienta(ValueError):
    pass


def _ok(v) -> bool:
    return v is not None and isinstance(v, (int, float)) and math.isfinite(v)


def por_mes(datos) -> dict:
    """{'YYYY-MM': valor} con el último dato de cada mes."""
    return {f[:7]: v for f, v in datos if _ok(v)}


def mes_siguiente(m: str, n: int = 1) -> str:
    a, mm = int(m[:4]), int(m[5:7]) - 1 + n
    return f"{a + mm // 12:04d}-{mm % 12 + 1:02d}"


def meses_entre(a: str, b: str) -> int:
    return (int(b[:4]) - int(a[:4])) * 12 + int(b[5:7]) - int(a[5:7])


def valor_en_fecha(datos, fecha: str, tolerancia_dias: int = 10):
    """Último dato en o antes de `fecha` (sin extrapolar). Devuelve (fecha_dato, valor) o (None, None)."""
    fechas = [f for f, _ in datos]
    i = bisect_right(fechas, fecha) - 1
    while i >= 0 and not _ok(datos[i][1]):
        i -= 1
    if i < 0:
        return None, None
    d0, d1 = date.fromisoformat(datos[i][0]), date.fromisoformat(fecha)
    if (d1 - d0).days > tolerancia_dias:
        return None, None
    return datos[i][0], datos[i][1]


def _ipc_mes(ipc: dict, mes: str, nombre: str) -> float:
    if mes not in ipc:
        primero, ultimo = min(ipc), max(ipc)
        raise ErrorHerramienta(f"No hay IPC para {nombre} ({mes}). Disponible de {primero} a {ultimo}.")
    return ipc[mes]


# ---------------------------------------------------------------- inflación

def actualizar_por_inflacion(ipc_datos, monto: float, desde: str, hasta: str) -> dict:
    ipc = por_mes(ipc_datos)
    if not _ok(monto) or monto <= 0:
        raise ErrorHerramienta("El monto debe ser un número positivo.")
    i0, i1 = _ipc_mes(ipc, desde, "el mes inicial"), _ipc_mes(ipc, hasta, "el mes final")
    factor = i1 / i0
    meses = meses_entre(desde, hasta)
    camino, m = [], min(desde, hasta)
    while m <= max(desde, hasta):
        if m in ipc:
            camino.append([f"{m}-01", monto * ipc[m] / i0])
        m = mes_siguiente(m)
    return {
        "monto": monto, "desde": desde, "hasta": hasta, "monto_final": monto * factor, "factor": factor,
        "inflacion": (factor - 1) * 100, "meses": meses,
        "anualizada": ((factor ** (12 / abs(meses)) - 1) * 100) if meses else None,
        "camino": camino, "ipc_desde": i0, "ipc_hasta": i1, "ultimo_ipc": max(ipc),
    }


# ---------------------------------------------------------------- salario real

def salario_real(ipc_datos, salario_ini: float, mes_ini: str, salario_fin: float, mes_fin: str,
                 indice_salarios=None) -> dict:
    if not (_ok(salario_ini) and _ok(salario_fin)) or salario_ini <= 0 or salario_fin <= 0:
        raise ErrorHerramienta("Los salarios deben ser números positivos.")
    if mes_fin <= mes_ini:
        raise ErrorHerramienta("El mes final debe ser posterior al inicial.")
    ipc = por_mes(ipc_datos)
    pi = _ipc_mes(ipc, mes_fin, "el mes final") / _ipc_mes(ipc, mes_ini, "el mes inicial") - 1
    nominal = salario_fin / salario_ini - 1
    real = (1 + nominal) / (1 + pi) - 1
    salida = {
        "variacion_nominal": nominal * 100, "inflacion": pi * 100, "variacion_real": real * 100,
        "salario_necesario": salario_ini * (1 + pi), "diferencia": salario_fin - salario_ini * (1 + pi),
        "salario_fin_a_precios_ini": salario_fin / (1 + pi), "referencia": None,
    }
    if indice_salarios:
        idx = por_mes(indice_salarios)
        fin_ref = mes_fin if mes_fin in idx else max(m for m in idx if m <= mes_fin) if any(m <= mes_fin for m in idx) else None
        if mes_ini in idx and fin_ref and fin_ref > mes_ini and fin_ref in ipc:
            n_ref = idx[fin_ref] / idx[mes_ini] - 1
            pi_ref = ipc[fin_ref] / ipc[mes_ini] - 1
            salida["referencia"] = {"hasta": fin_ref, "variacion_nominal": n_ref * 100,
                                    "variacion_real": ((1 + n_ref) / (1 + pi_ref) - 1) * 100}
    return salida


# ---------------------------------------------------------------- tasa real

def tasa_real(tna: float, dias: int, inflacion_anual: float) -> dict:
    """tna e inflacion_anual en % (inflación esperada a 12 meses); dias = plazo de la colocación."""
    if not (_ok(tna) and _ok(inflacion_anual)) or not isinstance(dias, int) or not 1 <= dias <= 3650:
        raise ErrorHerramienta("Datos inválidos: TNA e inflación numéricas y plazo de 1 a 3650 días.")
    if inflacion_anual <= -100:
        raise ErrorHerramienta("La inflación anual debe ser mayor a −100 %.")
    periodo = tna / 100 * dias / 365
    tea = (1 + periodo) ** (365 / dias) - 1
    pi_periodo = (1 + inflacion_anual / 100) ** (dias / 365) - 1
    real_periodo = (1 + periodo) / (1 + pi_periodo) - 1
    return {"tna": tna, "dias": dias, "tasa_periodo": periodo * 100, "tea": tea * 100,
            "inflacion_periodo": pi_periodo * 100, "real_periodo": real_periodo * 100,
            "real_anual": ((1 + real_periodo) ** (365 / dias) - 1) * 100,
            "tna_equilibrio": ((1 + pi_periodo) - 1) * 365 / dias * 100}


def plazo_fijo_historico(tasas_diarias, ipc_datos, desde: str, hasta: str, monto: float = 100.0,
                         cotizaciones: dict | None = None) -> dict:
    """Plazo fijo renovado cada mes desde el inicio de `desde` hasta el fin de `hasta` (meses 'YYYY-MM').
    Rinde la TNA promedio de cada mes; se compara con la inflación del período (IPC hasta / IPC mes previo a desde)
    y, opcionalmente, con comprar dólares al inicio y venderlos al final (cotizaciones = {nombre: datos diarios})."""
    if hasta < desde:
        raise ErrorHerramienta("El mes final debe ser igual o posterior al inicial.")
    ipc = por_mes(ipc_datos)
    previo = mes_siguiente(desde, -1)
    pi = _ipc_mes(ipc, hasta, "el mes final") / _ipc_mes(ipc, previo, "el mes anterior al inicial") - 1
    prom: dict = {}
    for f, v in tasas_diarias:
        if _ok(v) and desde <= f[:7] <= hasta:
            prom.setdefault(f[:7], []).append(v)
    factor, camino, m = 1.0, [], desde
    while m <= hasta:
        if m not in prom:
            raise ErrorHerramienta(f"No hay tasas de plazo fijo para {m}.")
        tna = sum(prom[m]) / len(prom[m])
        dias = calendar.monthrange(int(m[:4]), int(m[5:7]))[1]
        factor *= 1 + tna / 100 * dias / 365
        camino.append({"mes": m, "tna": tna, "acumulado": (factor - 1) * 100,
                       "inflacion": (ipc[m] / ipc[previo] - 1) * 100 if m in ipc else None})
        m = mes_siguiente(m)
    alternativas = []
    inicio = f"{desde}-01"
    fin = f"{hasta}-{calendar.monthrange(int(hasta[:4]), int(hasta[5:7]))[1]:02d}"
    for nombre, datos in (cotizaciones or {}).items():
        f0, c0 = _primer_dato_desde(datos, inicio)
        f1, c1 = valor_en_fecha(datos, fin)
        if c0 and c1 and f0 <= fin:
            alternativas.append({"nombre": nombre, "desde": f0, "hasta": f1, "rendimiento": (c1 / c0 - 1) * 100,
                                 "real": (c1 / c0 / (1 + pi) - 1) * 100})
    return {"monto": monto, "monto_final": monto * factor, "rendimiento": (factor - 1) * 100,
            "inflacion": pi * 100, "real": (factor / (1 + pi) - 1) * 100, "camino": camino,
            "alternativas": alternativas}


def _primer_dato_desde(datos, fecha: str):
    fechas = [f for f, _ in datos]
    i = bisect_right(fechas, fecha) - 1
    if i >= 0 and datos[i][0] == fecha and _ok(datos[i][1]):
        return datos[i]
    for f, v in datos[i + 1:]:
        if _ok(v):
            return f, v
    return None, None


# ---------------------------------------------------------------- comparador de costos

def comparar_costo(monto_a: float, fecha_a: str, fecha_b: str, medidas: dict, ipc_datos,
                   monto_b: float | None = None) -> dict:
    """Expresa un costo en distintas medidas en dos fechas.
    medidas = {nombre: (datos diarios, unidad)}: cotizaciones o unidades de cuenta en pesos (dólar, UVA…).
    Para cada medida: unidades = monto / cotización. 'equivalente_b' es lo que costaría en B si el costo hubiera
    seguido a esa medida; si se informa monto_b, también la variación del costo medido en esa unidad."""
    if not _ok(monto_a) or monto_a <= 0 or (monto_b is not None and (not _ok(monto_b) or monto_b <= 0)):
        raise ErrorHerramienta("Los montos deben ser números positivos.")
    ipc = por_mes(ipc_datos)
    filas, avisos = [], []
    mes_a, mes_b = fecha_a[:7], fecha_b[:7]
    ult = max(ipc)
    if mes_b > ult:
        avisos.append(f"El IPC llega hasta {ult}: para la fecha final se usa ese mes.")
        mes_b = ult
    if mes_a in ipc:
        fac = ipc[mes_b] / ipc[mes_a]
        filas.append({"medida": "Pesos constantes (IPC)", "unidad": f"pesos de {mes_b}", "cotiz_a": ipc[mes_a],
                      "cotiz_b": ipc[mes_b], "unidades_a": monto_a * fac, "unidades_b": monto_b,
                      "equivalente_b": monto_a * fac,
                      "variacion": (monto_b / (monto_a * fac) - 1) * 100 if monto_b else None})
    else:
        avisos.append(f"No hay IPC para {mes_a} (disponible desde {min(ipc)}).")
    for nombre, (datos, unidad) in medidas.items():
        fa, ca = valor_en_fecha(datos, fecha_a)
        fb, cb = valor_en_fecha(datos, fecha_b)
        if not (ca and cb):
            avisos.append(f"{nombre}: sin cotización cercana a {fecha_a if not ca else fecha_b}.")
            continue
        ua = monto_a / ca
        ub = monto_b / cb if monto_b else None
        filas.append({"medida": nombre, "unidad": unidad, "fecha_a": fa, "fecha_b": fb, "cotiz_a": ca, "cotiz_b": cb,
                      "unidades_a": ua, "unidades_b": ub, "equivalente_b": ua * cb,
                      "variacion": (ub / ua - 1) * 100 if ub else None})
    return {"monto_a": monto_a, "monto_b": monto_b, "fecha_a": fecha_a, "fecha_b": fecha_b,
            "variacion_nominal": (monto_b / monto_a - 1) * 100 if monto_b else None, "filas": filas, "avisos": avisos}


# ---------------------------------------------------------------- comparador de series

def resumen_serie(datos, desde: str | None = None) -> dict:
    """Variación entre el primer dato desde `desde` y el último, tasa anual equivalente, máximo y mínimo."""
    tramo = [(f, v) for f, v in datos if _ok(v) and (not desde or f >= desde)]
    if not tramo:
        return {}
    (f0, v0), (f1, v1) = tramo[0], tramo[-1]
    anios = (date.fromisoformat(f1) - date.fromisoformat(f0)).days / 365.25
    var = (v1 / v0 - 1) * 100 if v0 else None
    maximo = max(tramo, key=lambda p: p[1])
    minimo = min(tramo, key=lambda p: p[1])
    return {"desde": f0, "hasta": f1, "inicial": v0, "final": v1, "variacion": var,
            "anual": ((v1 / v0) ** (1 / anios) - 1) * 100 if v0 and v1 / v0 > 0 and anios >= 1 else None,
            "maximo": list(maximo), "minimo": list(minimo)}
