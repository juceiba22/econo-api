"""Pruebas del motor de transformaciones con datos sintéticos de control (no se usan como datos del portal)."""
import math
import unittest

from portal import transformaciones as tr

MENSUAL = [["2023-12-01", 100.0], ["2024-01-01", 110.0], ["2024-02-01", 121.0], ["2024-12-01", 150.0],
           ["2025-01-01", 165.0]]


def cerca(a, b):
    return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9)


class Pruebas(unittest.TestCase):
    def test_var(self):
        r = tr.var(MENSUAL[:3])
        self.assertTrue(cerca(r[0][1], 10) and cerca(r[1][1], 10))

    def test_var_sin_division_por_cero(self):
        self.assertEqual(tr.var([["2024-01-01", 0.0], ["2024-02-01", 5.0]]), [])

    def test_ia_mensual_exacta(self):
        r = dict(tr.ia(MENSUAL, "Mensual"))
        self.assertTrue(cerca(r["2024-12-01"], 50) and cerca(r["2025-01-01"], 50))
        self.assertNotIn("2024-02-01", r)

    def test_ia_diaria_tolerancia(self):
        datos = [["2024-01-05", 10.0], ["2025-01-06", 12.0]]
        self.assertTrue(cerca(dict(tr.ia(datos, "Diaria"))["2025-01-06"], 20))
        self.assertEqual(tr.ia([["2024-01-01", 10.0], ["2025-02-01", 12.0]], "Diaria"), [])

    def test_acum_nivel(self):
        r = dict(tr.acum(MENSUAL, "indice"))
        self.assertTrue(cerca(r["2024-02-01"], 21))       # 121 / 100 (cierre 2023)
        self.assertTrue(cerca(r["2025-01-01"], 10))       # 165 / 150 (cierre 2024)

    def test_acum_compuesta(self):
        r = tr.acum([["2024-01-01", 10.0], ["2024-02-01", 10.0], ["2025-01-01", 5.0]], "variacion")
        self.assertTrue(cerca(r[1][1], 21) and cerca(r[2][1], 5))

    def test_base100(self):
        r = dict(tr.base100(MENSUAL, "2024-12-01"))
        self.assertTrue(cerca(r["2024-12-01"], 100) and cerca(r["2025-01-01"], 110))
        with self.assertRaises(tr.ErrorTransformacion):
            tr.base100([["2024-01-01", 0.0]])

    def test_mm_y_suma12(self):
        self.assertTrue(cerca(tr.mm([["a", 1.0], ["b", 2.0], ["c", 3.0]], 3)[0][1], 2))
        meses = [[f"2024-{m:02d}-01", 1.0] for m in range(1, 13)]
        self.assertTrue(cerca(tr.suma12(meses, "Mensual")[0][1], 12))
        with self.assertRaises(tr.ErrorTransformacion):
            tr.suma12(meses, "Diaria")

    def test_anualizar(self):
        self.assertTrue(cerca(tr.anualizar([["x", 1.0]])[0][1], (1.01 ** 12 - 1) * 100))

    def test_real_no_extrapola(self):
        ipc = [["2024-01-01", 100.0], ["2024-02-01", 200.0]]
        res, ref = tr.real([["2024-01-15", 50.0], ["2024-02-10", 50.0], ["2024-03-01", 50.0]], ipc)
        self.assertEqual(ref, "2024-02-01")
        self.assertEqual(res, [["2024-01-15", 100.0], ["2024-02-10", 50.0]])

    def test_combinar_y_frecuencias(self):
        a = [["2024-01-01", 10.0], ["2024-02-01", 20.0]]
        b = [["2024-01-01", 5.0], ["2024-02-01", 0.0]]
        self.assertEqual(tr.combinar(a, b, "ratio", "Mensual", "Mensual"), [["2024-01-01", 2.0]])
        self.assertEqual(tr.combinar(a, b, "share", "Mensual", "Mensual"), [["2024-01-01", 200.0]])
        diaria = [["2024-01-02", 4.0], ["2024-01-03", 6.0]]
        self.assertEqual(tr.combinar(a, diaria, "ratio", "Mensual", "Diaria"), [["2024-01-01", 2.0]])
        with self.assertRaises(tr.ErrorTransformacion):
            tr.combinar(a, b, "ratio", "Mensual", "Trimestral")

    def test_brecha_y_resta(self):
        a = [["2024-01-02", 110.0], ["2024-01-03", 120.0]]
        b = [["2024-01-02", 100.0], ["2024-01-03", 0.0]]
        self.assertEqual(tr.combinar(a, b, "brecha", "Diaria", "Diaria"), [["2024-01-02", 10.000000000000009]])
        self.assertEqual(tr.combinar(a, b, "resta", "Diaria", "Diaria"), [["2024-01-02", 10.0], ["2024-01-03", 120.0]])

    def test_mensual_suma_descarta_mes_incompleto(self):
        datos = [["2024-01-03", 10.0], ["2024-01-31", 5.0], ["2024-02-28", 7.0], ["2024-03-04", 100.0]]
        self.assertEqual(tr.mensual(datos, "suma"), [["2024-01-01", 15.0], ["2024-02-01", 7.0]])
        self.assertEqual(tr.mensual(datos, "ultimo")[-1], ["2024-03-01", 100.0])
        r = tr.aplicar("mensual", datos, {"frecuencia": "Diaria"}, {"tipo_variable": "flujo", "moneda": "USD"}, None)
        self.assertEqual(r["frecuencia"], "Mensual")
        self.assertEqual(len(r["datos"]), 2)

    def test_fisher_y_fechas_mensuales(self):
        # tasa diaria (promedio mensual) contra inflación esperada fechada a fin de mes (BCRA)
        tasa = [["2024-01-02", 30.0], ["2024-01-03", 34.0]]
        rem = [["2024-01-31", 20.0]]
        r = tr.combinar(tasa, rem, "fisher", "Diaria", "Mensual")
        self.assertEqual(r[0][0], "2024-01-01")
        self.assertTrue(cerca(r[0][1], (1.32 / 1.20 - 1) * 100))
        # dos mensuales con convenciones de fecha distintas (fin vs. inicio de mes) también se alinean
        self.assertEqual(len(tr.combinar([["2024-01-31", 30.0]], [["2024-01-01", 20.0]], "resta", "Mensual", "Mensual")), 1)

    def test_tasa12_acumulada(self):
        datos = [["2023-01-02", 100.0], ["2024-01-02", 140.0]]
        self.assertTrue(cerca(dict(tr.tasa12(datos, "Diaria"))["2024-01-02"], (240 / 200 - 1) * 100))

    def test_operacion_no_admitida(self):
        with self.assertRaises(tr.ErrorTransformacion):
            tr.aplicar("real", MENSUAL, {"frecuencia": "Mensual"}, {"tipo_variable": "tasa"}, None)


if __name__ == "__main__":
    unittest.main()
