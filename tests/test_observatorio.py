"""Observatorio de Economías Regionales: parsers puros con tablas sintéticas y verificaciones sobre la base real
(datos/observatorio.sqlite). Las pruebas sobre la base se saltean si no está construida."""

import sqlite3
import unittest
from datetime import date, datetime
from pathlib import Path

import construir_observatorio as CO
from portal import observatorio as O
from portal.cadenas import CADENAS, POR_ID

RAIZ = Path(__file__).resolve().parent.parent
OBS = RAIZ / "datos" / "observatorio.sqlite"
DB = RAIZ / "datos" / "portal.sqlite"


class TestDescargaRegional(unittest.TestCase):
    """Descubrimiento de enlaces y elección de versiones (sin red)."""

    def test_enlaces(self):
        import descargar_series as D
        html = ('<a href="/sites/default/files/provinciales_serie_empleo_trimestral_4dig_8.xlsx">x</a>'
                '<a href="/sites/default/files/provinciales_serie_empleo_trimestral_4dig_8.xlsx">repetido</a>'
                '<a href="https://otro.sitio/a.pdf">no</a> texto https://www.mecon.gob.ar/catalogo-sspmi/nuevo_dataset/te.csv')
        self.assertEqual(D.enlaces(html, "https://www.argentina.gob.ar/trabajo/x", r"provinciales_serie_.*\.xlsx$"),
                         ["https://www.argentina.gob.ar/sites/default/files/provinciales_serie_empleo_trimestral_4dig_8.xlsx"])
        self.assertEqual(D.enlaces(html, "https://x", r"catalogo-sspmi/.+\.csv$"),
                         ["https://www.mecon.gob.ar/catalogo-sspmi/nuevo_dataset/te.csv"])

    def test_version_mas_reciente(self):
        import descargar_series as D
        nombres = ["provinciales_serie_empresas3_8.xlsx", "provinciales_serie_empresas3_10.xlsx",
                   "provinciales_serie_empresas3_9.xlsx"]
        self.assertEqual(max(nombres, key=D.version_archivo), "provinciales_serie_empresas3_10.xlsx")
        rutas = [Path(n) for n in nombres]
        self.assertEqual(CO.mas_reciente(rutas).name, "provinciales_serie_empresas3_10.xlsx")
        meses = [Path("estimaciones-agricolas-2025-11.csv"), Path("estimaciones-agricolas-2026-03.csv")]
        self.assertEqual(CO.mas_reciente(meses).name, "estimaciones-agricolas-2026-03.csv")
        self.assertIsNone(CO.mas_reciente([]))

    def test_excluidos(self):
        import descargar_series as D
        self.assertIn("resoluciones-de-pago", D.EXCLUIDOS_AGRICULTURA)        # datos personales (Ley 25.080)
        self.assertNotIn("resoluciones-de-pago", D.DATASETS_AGRICULTURA)


class TestParsers(unittest.TestCase):
    def test_periodos(self):
        self.assertEqual(CO.periodo_oede("1° Trim 1996"), "1996-01-01")
        self.assertEqual(CO.periodo_oede("4º Trim 2025"), "2025-10-01")
        self.assertEqual(CO.periodo_oede(datetime(2026, 6, 1)), "2026-06-01")
        self.assertEqual(CO.periodo_oede(2024), "2024-01-01")
        self.assertIsNone(CO.periodo_oede("Total"))

    def test_hoja_oede(self):
        filas = [
            ["JUJUY", None, None, None],
            ["Empleo. Asalariados registrados...", None, None, None],
            ["Ramas", "Descripción", "1° Trim 2025", "2° Trim 2025"],
            [None, None, None, None],
            [114, "Cultivos industriales ", 8706, "s.d."],
            [1600.0, "Elaboración de productos de tabaco", 553, 730],
            ["D", "INDUSTRIA MANUFACTURERA", 10, 11],     # letra de sección: no es rama
            ["Nota: s.d. = secreto estadístico", None, None, None],
        ]
        r = CO.leer_oede(filas)
        self.assertIn(("114", "Cultivos industriales", "2025-01-01", 8706.0, 0), r)
        self.assertIn(("114", "Cultivos industriales", "2025-04-01", None, 1), r)   # confidencial: no se imputa
        self.assertIn(("1600", "Elaboración de productos de tabaco", "2025-04-01", 730.0, 0), r)
        self.assertFalse(any(x[0] == "D" for x in r))

    def test_hoja_oede_columna_desplazada(self):
        # remuneraciones: el encabezado empieza en la segunda columna
        filas = [[None, "Ramas", "Descripción", datetime(2026, 5, 1)], [None, 1552, "Vinos", 595836.03]]
        self.assertEqual(CO.leer_oede(filas), [("1552", "Vinos", "2026-05-01", 595836.03, 0)])

    def test_numeros(self):
        self.assertEqual(CO.numero("2e+05"), (200000.0, False))
        self.assertEqual(CO.numero("s"), (None, True))
        self.assertEqual(CO.numero(""), (None, False))
        self.assertEqual(CO.numero(float("nan")), (None, False))


class TestMercadoCentral(unittest.TestCase):
    """Planillas diarias del Mercado Central (tablas sintéticas con el formato publicado)."""

    CAB = ["ESP", "VAR", "PROC", "ENV", "KG", "CAL", "TAM", "GRADO", "MA020326", "MO020326", "MI020326", "MAPK", "MOPK", "MIPK"]

    def test_fecha(self):
        self.assertEqual(CO.fecha_mc(self.CAB, "RF020326.XLS"), "2026-03-02")
        self.assertEqual(CO.fecha_mc(["ESP"], "RH311226.XLS"), "2026-12-31")     # sin cabecera: el nombre
        self.assertIsNone(CO.fecha_mc(["ESP"], "RHxxxxxx.XLS"))

    def test_filas(self):
        filas = [self.CAB,
                 ["ANANA", "", "BRASIL", "CA", 18.0, "EL", "012/014", "", 41000.0, 38000.0, 36000.0, 2277.78, 2111.11, 2000.0],
                 ["ANANA", "Prom.Esp.", "", "", 0.0, "", "", "", 0.0, 41000.0, 0.0, 0.0, 2277.78, 0.0],
                 ["ACHICORIA", "", "BS. AS.", "AT", 0.0, "", "MEDIANO", "", 0.0, 0.0, 0.0, 450.0, 340.0, 300.0],
                 ["APIO", "", "BS. AS.", "JA", 10.0, "", "", "", 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]]
        r = CO.filas_mc(filas)
        self.assertEqual(len(r), 2)                                   # sin el promedio de especie ni la fila vacía
        self.assertEqual(r[0][:5], ("ANANA", "", "BRASIL", "CA", 18.0))
        self.assertEqual(r[1][4], 0.0)                                # kilos sin dato
        self.assertEqual(r[1][8:11], (None, None, None))              # precio 0 = no informado, nunca un precio
        self.assertEqual(r[1][11:], (450.0, 340.0, 300.0))

    def test_procedencia(self):
        self.assertEqual(CO.procedencia_mc("R. NEGRO"), ("provincia", "62"))
        self.assertEqual(CO.procedencia_mc("M.D.PLAT"), ("localidad", "06"))
        self.assertEqual(CO.procedencia_mc("S. PEDRO"), ("localidad", None))   # ambigua: sin provincia
        self.assertEqual(CO.procedencia_mc("ESPAÑA"), ("importado", None))
        self.assertEqual(CO.procedencia_mc(""), ("sin dato", None))
        self.assertEqual(CO.procedencia_mc("XYZ"), ("sin clasificar", None))

    def test_mes_parcial(self):
        self.assertTrue(O.mes_parcial("2026-12-11"))
        self.assertFalse(O.mes_parcial("2026-11-30"))
        self.assertFalse(O.mes_parcial("2026-02-27"))


class TestReglas(unittest.TestCase):
    def test_aditividad(self):
        self.assertTrue(O.aditiva("Producción", "tn"))
        self.assertTrue(O.aditiva("Valor FET", "$"))
        self.assertFalse(O.aditiva("Precio interno_puesta en secadero", "$/tn"))
        self.assertFalse(O.aditiva("Índice de Volumen Físico", "índice base 2004=100"))
        self.assertFalse(O.aditiva("Faena", "%"))

    def test_dimensiones(self):
        self.assertEqual(O.dimension("Precio interno_de traslado", "$/hl"), "precios")
        self.assertEqual(O.dimension("Exportaciones", "miles de dólares"), "exportaciones")
        self.assertEqual(O.dimension("Área Sembrada", "ha"), "produccion")
        self.assertEqual(O.dimension("Valor FET", "$"), "asistencia")

    def test_deflactar_solo_anios_completos(self):
        ipc = {f"2017-{m:02d}-01": 100.0 for m in range(1, 13)}
        ipc.update({f"2018-{m:02d}-01": 200.0 for m in range(1, 13)})
        ipc.update({f"2019-{m:02d}-01": 300.0 for m in range(1, 6)})           # 2019 incompleto
        reales, ref = O.deflactar([["2016-01-01", 1.0], ["2017-01-01", 10.0], ["2018-01-01", 30.0], ["2019-01-01", 99.0]],
                                  "Anual", ipc)
        self.assertEqual(ref, "2018")
        self.assertEqual(reales, [["2017-01-01", 20.0], ["2018-01-01", 30.0]])  # sin 2016 ni 2019: no se extrapola

    def test_catalogo(self):
        self.assertGreaterEqual(len(CADENAS), 24)
        self.assertEqual(len(POR_ID), len(CADENAS))                             # ids únicos
        for c in CADENAS:
            self.assertIn(c["cobertura"], ("buena", "parcial", "sin_fuente"), c["id"])
            for rama in c.get("ciiu", []):
                self.assertEqual(len(rama), 3, c["id"])
        self.assertTrue({"tabaco", "yerba_mate", "vitivinicultura"} <= {c["id"] for c in CADENAS if c.get("piloto")})


@unittest.skipUnless(OBS.exists() and DB.exists(), "observatorio.sqlite no construida")
class TestBaseObservatorio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.con = sqlite3.connect(f"file:{OBS}?mode=ro", uri=True)
        cls.con.row_factory = sqlite3.Row
        cls.main = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)

    @classmethod
    def tearDownClass(cls):
        cls.con.close()
        cls.main.close()

    def test_mercado_central(self):
        c = self.con
        n, dias = c.execute("SELECT COUNT(*), COUNT(DISTINCT fecha || rubro) FROM precio_mayorista").fetchone()
        self.assertGreater(n, 0)
        # cada día y rubro viene de un solo ZIP (las copias repetidas no se suman)
        self.assertEqual(c.execute("""SELECT COUNT(*) FROM (SELECT fecha, rubro FROM precio_mayorista
                                      GROUP BY fecha, rubro HAVING COUNT(DISTINCT archivo_id) > 1)""").fetchone()[0], 0)
        # ningún precio cero o negativo; toda fila tiene algún precio
        for col in ("bulto_max", "bulto_modal", "bulto_min", "kg_max", "kg_modal", "kg_min"):
            self.assertEqual(c.execute(f"SELECT COUNT(*) FROM precio_mayorista WHERE {col} <= 0").fetchone()[0], 0, col)
        self.assertEqual(c.execute("""SELECT COUNT(*) FROM precio_mayorista WHERE coalesce(bulto_max, bulto_modal, bulto_min,
                                      kg_max, kg_modal, kg_min) IS NULL""").fetchone()[0], 0)
        self.assertEqual(c.execute("SELECT COUNT(*) FROM precio_mayorista WHERE especie LIKE 'PROM%' OR variedad LIKE 'Prom%'")
                         .fetchone()[0], 0)
        # trazabilidad: todo ZIP con URL y fechas dentro del año publicado
        sin_url = c.execute("SELECT COUNT(*) FROM fuente_archivo WHERE tabla = 'precio_mayorista' AND url IS NULL").fetchone()[0]
        self.assertEqual(sin_url, 0)
        self.assertLessEqual(c.execute("SELECT MAX(fecha) FROM precio_mayorista").fetchone()[0], date.today().isoformat())
        # la Ñ se decodifica bien (las planillas están en cp850)
        self.assertEqual(c.execute("SELECT COUNT(*) FROM precio_mayorista WHERE procedencia LIKE '%¥%'").fetchone()[0], 0)
        for cad in CADENAS:
            for e in cad.get("mercado_central", []):
                self.assertTrue(c.execute("SELECT 1 FROM precio_mayorista WHERE especie = ? LIMIT 1", (e,)).fetchone(),
                                f"{cad['id']}: {e} no está en el Mercado Central")

    def valor(self, vid, alcance, fecha):
        f = self.con.execute("SELECT valor FROM hecho_sectorial WHERE variable_id = ? AND alcance_id = ? AND fecha = ?",
                             (vid, alcance, fecha)).fetchone()
        return f[0] if f else None

    def test_cifras_de_control_tabaco_2025(self):
        self.assertAlmostEqual(self.valor(917, "38", "2025-01-01") / 1000, 34255.5, places=0)   # Jujuy, Virginia
        self.assertAlmostEqual(self.valor(917, "66", "2025-01-01") / 1000, 36041.7, places=0)   # Salta, Virginia
        self.assertAlmostEqual(self.valor(866, "54", "2025-01-01") / 1000, 39375.0, places=0)   # Misiones, Burley
        # producción publicada = kg acopiados / 1.000
        self.assertAlmostEqual(self.valor(920, "38", "2025-01-01"), self.valor(917, "38", "2025-01-01") / 1000, delta=1)

    def test_trazabilidad(self):
        for f in self.con.execute("SELECT * FROM fuente_archivo"):
            self.assertTrue(f["url"], f"{f['archivo']} sin URL de origen")
            self.assertRegex(f["url"], r"^https://")
            self.assertEqual(len(f["sha256"]), 64)
            self.assertTrue((RAIZ / f["ruta"]).exists(), f["ruta"])
            self.assertGreater(f["registros"], 0, f["archivo"])
        # el listado de la Ley 25.080 tiene datos personales: nunca se carga
        self.assertEqual(self.con.execute("SELECT COUNT(*) FROM fuente_archivo WHERE archivo LIKE '%25080%'").fetchone()[0], 0)

    def test_confidenciales_sin_imputar(self):
        n = self.con.execute("SELECT COUNT(*) FROM empleo_rama WHERE confidencial = 1 AND valor IS NOT NULL").fetchone()[0]
        self.assertEqual(n, 0)

    def test_sin_fechas_futuras(self):
        hoy = datetime.now().strftime("%Y-%m-%d")
        # las únicas fechas futuras admitidas son las proyecciones de población declaradas como tales
        # y las campañas anuales, que el MECON fecha por el año de cierre (zafra 2026/27 = 2027)
        maximo = self.con.execute("""SELECT MAX(fecha) FROM hecho_sectorial h JOIN mecon_variable v USING (variable_id)
                                     WHERE v.indicador NOT LIKE 'Proyecci%' AND v.frecuencia <> 'Anual'""").fetchone()[0]
        # MECON publica existencias aviares programadas a pocos meses: se rotulan en el panel, nunca más de un año
        self.assertLessEqual(maximo, f"{int(hoy[:4]) + 1}{hoy[4:]}")
        anual = self.con.execute("""SELECT MAX(fecha) FROM hecho_sectorial h JOIN mecon_variable v USING (variable_id)
                                    WHERE v.indicador NOT LIKE 'Proyecci%' AND v.frecuencia = 'Anual'""").fetchone()[0]
        self.assertLessEqual(anual, f"{int(hoy[:4]) + 1}-01-01")
        self.assertLessEqual(self.con.execute("SELECT MAX(periodo) FROM empleo_rama").fetchone()[0], hoy)
        self.assertLessEqual(f"{self.con.execute('SELECT MAX(anio) FROM exportacion_origen').fetchone()[0]}-12-31", hoy)

    def test_todas_las_cadenas_y_secciones(self):
        for c in CADENAS:
            for sec in sorted(O.SECCIONES_CADENA):
                paneles = O.paneles_seccion(self.con, self.main, sec, c)
                self.assertTrue(paneles, f"{c['id']}/{sec}")
                for p in paneles:
                    for s in p.get("series", []):
                        self.assertTrue(s["datos"], f"{c['id']}/{sec}: serie vacía en '{p['titulo']}'")
                        self.assertTrue(s["id"].startswith("obs:"))
                    if p["tipo"] in ("linea", "columnas") and any(s["unidad"].startswith("$/") for s in p["series"]):
                        self.assertNotIn("Suma de", p.get("nota") or "", "un precio no se suma entre provincias")
            self.assertEqual(O.ficha(self.con, self.main, c)[0]["tipo"], "ficha")

    def test_rentabilidad_nunca_se_calcula(self):
        for c in CADENAS:
            paneles = O.paneles_seccion(self.con, self.main, "competitividad", c)
            self.assertTrue(any(p["tipo"] == "aviso" and "Rentabilidad" in p["titulo"] for p in paneles), c["id"])
            self.assertFalse(any("rentabilidad" in p["titulo"].lower() and p["tipo"] != "aviso" for p in paneles))

    def test_api(self):
        from fastapi import HTTPException
        from portal import app as A
        m = A.modulo("regional")
        ids = [s["id"] for s in m["secciones"]]
        self.assertEqual(ids[:7], ["resumen", "cadenas", "produccion", "precios", "exportaciones", "empleo", "competitividad"])
        territoriales = [s["id"] for s in m["secciones"] if s.get("grupo") == "Contexto territorial"]
        self.assertEqual(territoriales, ["territorio", "demografia", "provincias", "precios_regionales", "fiscal"])
        self.assertEqual(len(m["cadenas"]), len(CADENAS))
        self.assertEqual(len(A.paneles("regional", "cadenas")), 1)                   # catálogo
        self.assertGreaterEqual(len(A.paneles("regional", "resumen")), 3)
        for c in ("tabaco", "yerba_mate", "vitivinicultura", "frutos_secos"):
            for sec in O.SECCIONES_CADENA | {"cadenas"}:
                self.assertTrue(A.paneles("regional", sec, cadena=c), f"{sec}/{c}")
        with self.assertRaises(HTTPException) as e:
            A.paneles("regional", "precios", cadena="../x")
        self.assertEqual(e.exception.status_code, 400)
        # las secciones territoriales siguen funcionando igual
        for sec in territoriales:
            self.assertTrue(A.paneles("regional", sec), sec)


if __name__ == "__main__":
    unittest.main()
