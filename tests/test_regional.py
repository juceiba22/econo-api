"""Pruebas del módulo demográfico (parseo de códigos y consistencia de agregados con la base real)."""
import sqlite3
import unittest
from pathlib import Path

from portal import regional

DB = Path(__file__).resolve().parent.parent / "datos" / "portal.sqlite"


class Codigos(unittest.TestCase):
    def test_dims(self):
        d = regional.dims("jurisdiccion_cod: 02 · jurisdiccion_nom: Tierra del Fuego, Antártida · sexo_cod: 1 · edad_cod: 100")
        self.assertEqual(d["jurisdiccion_cod"], "02")
        self.assertEqual(d["jurisdiccion_nom"], "Tierra del Fuego, Antártida")
        self.assertEqual(d["edad_cod"], "100")

    def test_grupos(self):
        self.assertEqual([regional.grupo_edad(e) for e in (0, 4, 5, 99, 100, 104)], [0, 0, 5, 95, 100, 100])
        self.assertEqual(regional.etiqueta_grupo(100), "100 y más")


@unittest.skipUnless(DB.exists(), "sin base construida")
class Consistencia(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = regional.Demografia(sqlite3.connect(DB))

    def test_pais_igual_suma_provincias(self):
        for anio in (2022, 2030, 2040):
            prov = sum(self.d.total(j, anio) for j in self.d.nombres if j != "00")
            self.assertAlmostEqual(self.d.total("00", anio), prov, delta=self.d.total("00", anio) * 0.001)

    def test_24_jurisdicciones_y_horizonte(self):
        self.assertEqual(len([j for j in self.d.nombres if j != "00"]), 24)
        self.assertEqual(self.d.anios("00")[-1], 2040)

    def test_piramide_suma_100(self):
        p = self.d.piramide("00", [2026])["datos"]["2026"]
        self.assertAlmostEqual(sum(g["varones"] + g["mujeres"] for g in p), 100, places=6)


if __name__ == "__main__":
    unittest.main()
