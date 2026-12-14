"""Pruebas de las herramientas de consulta con datos sintéticos de control (no se usan como datos del portal)."""
import math
import unittest

from portal import herramientas as h

IPC = [["2024-01-01", 100.0], ["2024-02-01", 110.0], ["2024-03-01", 121.0], ["2025-01-01", 200.0]]


def cerca(a, b, tol=1e-9):
    return math.isclose(a, b, rel_tol=tol, abs_tol=tol)


class Pruebas(unittest.TestCase):
    def test_actualizar_por_inflacion(self):
        r = h.actualizar_por_inflacion(IPC, 1000, "2024-01", "2024-03")
        self.assertTrue(cerca(r["monto_final"], 1210) and cerca(r["inflacion"], 21) and r["meses"] == 2)
        self.assertTrue(cerca(r["anualizada"], (1.21 ** 6 - 1) * 100))
        self.assertEqual(len(r["camino"]), 3)
        # hacia atrás: deflacta
        self.assertTrue(cerca(h.actualizar_por_inflacion(IPC, 1210, "2024-03", "2024-01")["monto_final"], 1000))

    def test_inflacion_fuera_de_rango(self):
        with self.assertRaises(h.ErrorHerramienta):
            h.actualizar_por_inflacion(IPC, 1000, "2023-01", "2024-03")
        with self.assertRaises(h.ErrorHerramienta):
            h.actualizar_por_inflacion(IPC, -5, "2024-01", "2024-03")

    def test_salario_real(self):
        r = h.salario_real(IPC, 1000, "2024-01", 1100, "2024-03")
        self.assertTrue(cerca(r["inflacion"], 21) and cerca(r["variacion_nominal"], 10))
        self.assertTrue(cerca(r["variacion_real"], (1.1 / 1.21 - 1) * 100))
        self.assertTrue(cerca(r["salario_necesario"], 1210) and cerca(r["diferencia"], -110))

    def test_salario_referencia_con_rezago(self):
        idx = [["2024-01-01", 50.0], ["2024-02-01", 60.0]]       # el índice de salarios llega solo a febrero
        r = h.salario_real(IPC, 1000, "2024-01", 1100, "2024-03", idx)
        self.assertEqual(r["referencia"]["hasta"], "2024-02")
        self.assertTrue(cerca(r["referencia"]["variacion_real"], (1.2 / 1.1 - 1) * 100))

    def test_tasa_real(self):
        r = h.tasa_real(36.5, 30, 0.0)
        self.assertTrue(cerca(r["tasa_periodo"], 3.0) and cerca(r["real_periodo"], 3.0))
        self.assertTrue(cerca(r["tea"], (1.03 ** (365 / 30) - 1) * 100))
        r = h.tasa_real(10, 365, 10)
        self.assertTrue(cerca(r["real_anual"], 0) and cerca(r["tna_equilibrio"], 10))
        with self.assertRaises(h.ErrorHerramienta):
            h.tasa_real(10, 0, 10)

    def test_plazo_fijo_historico(self):
        tasas = [["2024-02-05", 36.5], ["2024-02-20", 36.5], ["2024-03-04", 73.0]]
        usd = [["2024-02-01", 10.0], ["2024-03-29", 12.0]]
        r = h.plazo_fijo_historico(tasas, IPC, "2024-02", "2024-03", 100, {"Dólar": usd})
        esperado = (1 + 0.365 * 29 / 365) * (1 + 0.73 * 31 / 365)
        self.assertTrue(cerca(r["monto_final"], 100 * esperado))
        self.assertTrue(cerca(r["inflacion"], 21))                 # IPC mar / IPC ene
        self.assertTrue(cerca(r["alternativas"][0]["rendimiento"], 20))
        with self.assertRaises(h.ErrorHerramienta):              # falta la tasa de enero
            h.plazo_fijo_historico(tasas, IPC, "2024-01", "2024-03")

    def test_valor_en_fecha_no_extrapola(self):
        datos = [["2024-01-02", 1.0], ["2024-01-10", 2.0]]
        self.assertEqual(h.valor_en_fecha(datos, "2024-01-12"), ("2024-01-10", 2.0))
        self.assertEqual(h.valor_en_fecha(datos, "2024-01-01"), (None, None))
        self.assertEqual(h.valor_en_fecha(datos, "2024-03-01"), (None, None))

    def test_comparar_costo(self):
        usd = [["2024-01-02", 10.0], ["2024-03-01", 20.0]]
        r = h.comparar_costo(1000, "2024-01-05", "2024-03-05", {"Dólar": (usd, "USD")}, IPC, monto_b=1500)
        fila_ipc, fila_usd = r["filas"]
        self.assertTrue(cerca(fila_ipc["equivalente_b"], 1210) and cerca(fila_ipc["variacion"], (1500 / 1210 - 1) * 100))
        self.assertTrue(cerca(fila_usd["unidades_a"], 100) and cerca(fila_usd["unidades_b"], 75))
        self.assertTrue(cerca(fila_usd["equivalente_b"], 2000) and cerca(fila_usd["variacion"], -25))

    def test_resumen_serie(self):
        r = h.resumen_serie([["2020-01-01", 100.0], ["2021-01-01", 50.0], ["2022-01-01", 121.0]], "2020-01-01")
        self.assertTrue(cerca(r["variacion"], 21) and cerca(r["anual"], 10, 1e-3))
        self.assertEqual(r["minimo"], ["2021-01-01", 50.0])


if __name__ == "__main__":
    unittest.main()
