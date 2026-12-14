"""Parsers de planillas oficiales (planillas.py) con tablas sintéticas que imitan la estructura publicada."""

import unittest
from datetime import datetime

import planillas as P


class TestITCRM(unittest.TestCase):
    FILAS = [
        ["Índices con base 17-12-15=100", None, None, None],
        ["Período", "ITCRM ", "ITCRB Brasil", "ITCRB Sudamérica*"],
        [datetime(2026, 1, 2), 90.5, 88.0, None],
        [datetime(2026, 1, 5), 91.0, None, 87.5],
        ["* Sudamérica incluye...", None, None, None],
        [None, None, None, None],
    ]

    def test_ids_y_datos(self):
        s = {x["id"]: x for x in P.leer_itcrm(self.FILAS)}
        self.assertEqual(set(s), {"bcra:itcrm", "bcra:itcrb_brasil", "bcra:itcrb_sudamerica"})
        self.assertEqual(s["bcra:itcrm"]["datos"], [("2026-01-02", 90.5), ("2026-01-05", 91.0)])
        # celdas vacías se omiten, no se rellenan
        self.assertEqual(s["bcra:itcrb_brasil"]["datos"], [("2026-01-02", 88.0)])
        self.assertEqual(s["bcra:itcrm"]["frecuencia"], "Diaria")
        self.assertIn("17-12-15", s["bcra:itcrm"]["unidad"])


class TestCuadro(unittest.TestCase):
    FILAS = [
        ["Cuadro 1", None, None, None, None, None, None],
        ["Oferta y demanda globales. Valores trimestrales en millones de pesos a precios de 2004", None, None, None, None, None, None],
        [None] * 7,
        [None, None, "2025", None, "2026 (2)", None, None],
        [None, None, "3º trimestre", "Total", "1º trimestre", "2º trimestre", "Total"],
        ["Código", None, None, None, None, None, None],
        ["B1b", "Producto Interno Bruto", 100.0, 400.0, 110.0, 120.0, 230.0],
        ["P7", "Importaciones FOB (5)", 20.0, 80.0, 21.0, 22.0, 43.0],
        [None, "Oferta global", 120.0, 480.0, 131.0, 142.0, 273.0],
        ["AN113 / AN114", "Maquinaria y equipo", 5.0, None, 6.0, 7.0, None],
        [None, "Nacional", 2.0, None, 3.0, 3.0, None],
        [None, "Importado", 3.0, None, 3.0, 4.0, None],
        ["(5) Nota al pie", None, None, None, None, None, None],
        [None, "Fuente: INDEC", None, None, None, None, None],
    ]

    def test_fechas_trimestrales_sin_totales(self):
        s = {x["id"]: x for x in P.leer_cuadro(1, self.FILAS)}
        pib = s["indec:cn:c1:B1b:producto_interno_bruto"]
        self.assertEqual(pib["datos"], [("2025-07-01", 100.0), ("2026-01-01", 110.0), ("2026-04-01", 120.0)])
        self.assertEqual(pib["unidad"], "Millones de pesos de 2004")
        self.assertEqual(pib["frecuencia"], "Trimestral")

    def test_ids_por_codigo_sin_notas(self):
        ids = {x["id"] for x in P.leer_cuadro(1, self.FILAS)}
        self.assertIn("indec:cn:c1:P7:importaciones_fob", ids)           # sin "(5)"
        self.assertIn("indec:cn:c1:sc:oferta_global", ids)               # agregado sin código: no hereda P7
        self.assertIn("indec:cn:c1:AN113-AN114:maquinaria_y_equipo", ids)
        self.assertIn("indec:cn:c1:AN113-AN114:nacional", ids)           # apertura: hereda el código del padre
        self.assertIn("indec:cn:c1:AN113-AN114:importado", ids)
        self.assertFalse(any("fuente" in i or "nota" in i for i in ids))

    def test_unidades(self):
        self.assertEqual(P.unidad_cuadro("Variación porcentual respecto a igual período del año anterior"), "Var. % i.a.")
        self.assertTrue(P.unidad_cuadro("En porcentaje del PIB a precios corrientes").startswith("% del PIB"))
        self.assertEqual(P.unidad_cuadro("Valores en millones de pesos a precios corrientes"), "Millones de pesos corrientes")


class TestDesest(unittest.TestCase):
    FILAS = [
        ["Oferta y demanda globales desestacionalizadas", None, None, None],
        [None] * 4,
        ["Año", "Trimestre", "PIB", "Consumo privado"],
        ["2025", "III", 100.0, 60.0],
        [None, "IV", 101.0, 61.0],
        [None, None, None, None],
        ["2026", "I", 102.0, None],
    ]

    def test_anio_arrastrado_y_trimestres_romanos(self):
        s = {x["id"]: x for x in P.leer_desest(self.FILAS, variacion=False)}
        self.assertEqual(s["indec:cn:desest:pib"]["datos"],
                         [("2025-07-01", 100.0), ("2025-10-01", 101.0), ("2026-01-01", 102.0)])
        self.assertEqual(len(s["indec:cn:desest:consumo_privado"]["datos"]), 2)
        v = P.leer_desest(self.FILAS, variacion=True)
        self.assertTrue(all(x["id"].startswith("indec:cn:desest_var:") for x in v))


if __name__ == "__main__":
    unittest.main()
