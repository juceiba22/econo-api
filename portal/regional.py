"""
Agregados demográficos para el módulo de Economías regionales.

Las proyecciones de población de INDEC vienen desagregadas (provincia × sexo × grupo de edad, departamento × sexo,
país × sexo × edad simple). Los totales se calculan acá, en el momento, sumando las series por sus CÓDIGOS
(jurisdiccion_cod, sexo_cod, edad_cod, departamento_cod) tomados de la descripción estructurada de cada serie;
no se guardan series derivadas en la base y no se usan coincidencias de texto en los títulos.

Indicadores (año t):
  dependencia      (población 0-14 + 65 y más) / población 15-64 × 100
  envejecimiento   población 65 y más / población 0-14 × 100
  pct_65           población 65 y más / población total × 100
  crecimiento      (P_hasta / P_desde − 1) × 100
"""

from __future__ import annotations

import re
from collections import defaultdict

TABLA_PROV = "indec:proyecciones_poblacion_jurisdiccion_2022_2040:"
TABLA_NAC = "indec:proyecciones_poblacion_nacional_2022_2040:"
TABLA_DEPTO = "indec:estimaciones_poblacion_departamento_2022_2035:"
DIM = re.compile(r"(\w+): (.+?)(?= · \w+: |$)")
SEXOS = {"1": "Mujeres", "2": "Varones"}


def dims(descripcion: str) -> dict:
    return dict(DIM.findall(descripcion or ""))


def grupo_edad(edad: int) -> int:
    """Edad simple → inicio del grupo quinquenal (100 = 100 y más)."""
    return min(edad // 5 * 5, 100)


def etiqueta_grupo(g: int) -> str:
    return "100 y más" if g >= 100 else f"{g} a {g + 4}"


class Demografia:
    """Carga una sola vez (por versión de la base) los ~45.000 datos de población y arma los agregados."""

    def __init__(self, con):
        # pob[ambito][anio][(sexo, grupo)] = personas; ambito: "00" país, "02".."94" provincias
        self.pob: dict = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
        self.nombres = {"00": "Total del país"}
        self.deptos: dict = defaultdict(lambda: defaultdict(float))   # (jur, depto_cod) -> anio -> personas
        self.nombre_depto: dict = {}
        self.fuentes = {}

        for desc, fecha, valor in con.execute(
                "SELECT s.descripcion, v.fecha, v.valor FROM valores v JOIN series s ON s.id = v.serie_id "
                "WHERE s.id LIKE ? || '%'", (TABLA_NAC,)):
            d = dims(desc)
            try:
                g = grupo_edad(int(float(d["edad"])))
            except (KeyError, ValueError):
                continue
            self.pob["00"][int(fecha[:4])][(d.get("sexo_cod"), g)] += valor

        for desc, fecha, valor in con.execute(
                "SELECT s.descripcion, v.fecha, v.valor FROM valores v JOIN series s ON s.id = v.serie_id "
                "WHERE s.id LIKE ? || '%'", (TABLA_PROV,)):
            d = dims(desc)
            jur = d.get("jurisdiccion_cod")
            try:
                g = min(int(d["edad_cod"]), 100)
            except (KeyError, ValueError):
                continue
            self.nombres[jur] = d.get("jurisdiccion_nom", jur)
            self.pob[jur][int(fecha[:4])][(d.get("sexo_cod"), g)] += valor

        for desc, fecha, valor in con.execute(
                "SELECT s.descripcion, v.fecha, v.valor FROM valores v JOIN series s ON s.id = v.serie_id "
                "WHERE s.id LIKE ? || '%'", (TABLA_DEPTO,)):
            d = dims(desc)
            clave = (d.get("jurisdiccion_cod"), d.get("departamento_cod"))
            self.nombre_depto[clave] = d.get("departamento_nom", clave[1])
            self.deptos[clave][int(fecha[:4])] += valor

    # ------------------------------------------------------------ básicos
    def anios(self, ambito="00") -> list[int]:
        return sorted(self.pob[ambito])

    def total(self, ambito, anio) -> float:
        return sum(self.pob[ambito][anio].values())

    def tramo(self, ambito, anio, desde, hasta=200) -> float:
        return sum(v for (_, g), v in self.pob[ambito][anio].items() if desde <= g < hasta)

    def indicadores(self, ambito, anio) -> dict:
        tot = self.total(ambito, anio)
        jov, act, may = self.tramo(ambito, anio, 0, 15), self.tramo(ambito, anio, 15, 65), self.tramo(ambito, anio, 65)
        return {"total": tot, "dependencia": (jov + may) / act * 100 if act else None,
                "envejecimiento": may / jov * 100 if jov else None, "pct_65": may / tot * 100 if tot else None}

    # ------------------------------------------------------------ paneles
    def serie_total(self, ambito="00") -> list:
        return [[f"{a}-01-01", self.total(ambito, a)] for a in self.anios(ambito)]

    def series_indicadores(self, ambito="00") -> list[dict]:
        nombres = [("total", "Población total", "Personas"), ("pct_65", "Población de 65 años y más", "% del total"),
                   ("dependencia", "Razón de dependencia", "Por cada 100 personas de 15 a 64"),
                   ("envejecimiento", "Índice de envejecimiento", "Mayores de 65 por cada 100 menores de 15")]
        datos = {a: self.indicadores(ambito, a) for a in self.anios(ambito)}
        return [{"id": f"demografia:{ambito}:{k}", "etiqueta": e, "unidad": u, "frecuencia": "Anual", "fuente": "INDEC",
                 "fin": f"{max(datos)}-01-01" if datos else None,
                 "datos": [[f"{a}-01-01", v[k]] for a, v in sorted(datos.items()) if v[k] is not None]}
                for k, e, u in nombres]

    def piramide(self, ambito, anios: list[int]) -> dict:
        grupos = sorted({g for a in anios for (_, g) in self.pob[ambito][a]})
        salida = {}
        for a in anios:
            tot = self.total(ambito, a) or 1
            salida[str(a)] = [{"grupo": etiqueta_grupo(g),
                               "varones": self.pob[ambito][a].get(("2", g), 0) / tot * 100,
                               "mujeres": self.pob[ambito][a].get(("1", g), 0) / tot * 100} for g in grupos]
        return {"grupos": [etiqueta_grupo(g) for g in grupos], "datos": salida}

    def provincias(self, anio, hasta) -> list[dict]:
        filas = []
        for jur, nombre in self.nombres.items():
            if jur == "00" or anio not in self.pob[jur]:
                continue
            ind = self.indicadores(jur, anio)
            fin = self.total(jur, hasta) if hasta in self.pob[jur] else None
            filas.append({"codigo": jur, "provincia": nombre, "poblacion": ind["total"],
                          "crecimiento": (fin / ind["total"] - 1) * 100 if fin and ind["total"] else None,
                          "pct_65": ind["pct_65"], "dependencia": ind["dependencia"],
                          "envejecimiento": ind["envejecimiento"]})
        tot = sum(f["poblacion"] for f in filas) or 1
        for f in filas:
            f["participacion"] = f["poblacion"] / tot * 100
        return sorted(filas, key=lambda f: -f["poblacion"])

    def departamentos(self, jur, anio, hasta) -> list[dict]:
        filas = []
        for (j, cod), por_anio in self.deptos.items():
            if j != jur or anio not in por_anio:
                continue
            p, f = por_anio[anio], por_anio.get(hasta)
            filas.append({"codigo": cod, "departamento": self.nombre_depto[(j, cod)], "poblacion": p,
                          "crecimiento": (f / p - 1) * 100 if f and p else None})
        tot = sum(f["poblacion"] for f in filas) or 1
        for f in filas:
            f["participacion"] = f["poblacion"] / tot * 100
        return sorted(filas, key=lambda f: -f["poblacion"])
