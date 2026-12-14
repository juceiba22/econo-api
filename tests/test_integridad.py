"""Pruebas de integridad sobre la base real (datos/portal.sqlite) y la API del portal.

Verifican las restricciones del proyecto: IDs estables del catálogo, IPC continuo, sin observaciones duplicadas,
clasificación completa, política de fuentes (Datos Argentina solo como histórico) y que todos los paneles y
herramientas respondan sin errores. Se omiten si la base no existe (p. ej. en una copia sin datos).
"""
import sqlite3
import unittest
from datetime import date

from portal import app, catalogo
from portal import transformaciones as tr

HAY_BASE = app.DB.exists()


def ids_catalogo():
    """Todos los IDs que el catálogo usa: tarjetas de módulos, monitor y paneles (series e id2)."""
    ids = set()
    for m in catalogo.MODULOS:
        for s in m["secciones"]:
            for t in s.get("tarjetas", []):
                ids.update(t["ids"])
    for _, entradas in app.MONITOR:
        for x, _ in entradas:
            ids.update((x,) if isinstance(x, str) else x)
    for paneles in catalogo.PANELES.values():
        for p in paneles:
            for e in p.get("series", []):
                d = e if isinstance(e, dict) else {"id": e[0]}
                ids.add(d["id"])
                if d.get("id2"):
                    ids.add(d["id2"])
            for k in ("denominador",):
                if p.get(k):
                    ids.add(p[k])
    return ids


@unittest.skipUnless(HAY_BASE, "sin base de datos")
class Integridad(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.con = sqlite3.connect(app.DB)

    @classmethod
    def tearDownClass(cls):
        cls.con.close()

    def test_sin_observaciones_duplicadas(self):
        # la clave primaria (serie_id, fecha) impide duplicados por construcción
        pk = [r[1] for r in self.con.execute("PRAGMA table_info(valores)") if r[5]]
        self.assertEqual(pk, ["serie_id", "fecha"])

    def test_ipc_continuo(self):
        meses = [f[:7] for (f,) in self.con.execute(
            "SELECT fecha FROM valores WHERE serie_id = ? ORDER BY fecha", (tr.IPC_INDICE,))]
        self.assertEqual(meses[0], "2016-12")
        self.assertGreaterEqual(meses[-1], "2026-01")
        esperado, m = [], meses[0]
        while m <= meses[-1]:
            esperado.append(m)
            a, mm = int(m[:4]), int(m[5:7])
            m = f"{a + mm // 12}-{mm % 12 + 1:02d}"
        self.assertEqual(meses, esperado, "el IPC tiene meses faltantes")

    def test_cuentas_nacionales_trimestrales_continuas(self):
        for sid in ("indec:cn:c1:B1b:producto_interno_bruto", "indec:cn:desest:pib"):
            fechas = [f for (f,) in self.con.execute("SELECT fecha FROM valores WHERE serie_id = ? ORDER BY fecha", (sid,))]
            self.assertEqual(fechas[0], "2004-01-01", sid)
            meses = [int(f[:4]) * 12 + int(f[5:7]) for f in fechas]
            self.assertTrue(all(b - a == 3 for a, b in zip(meses, meses[1:])), f"{sid}: trimestres con huecos")
        # oferta = demanda en el cuadro 1 (identidad contable publicada por INDEC)
        filas = self.con.execute("""SELECT o.valor, d.valor FROM valores o JOIN valores d ON o.fecha = d.fecha
            WHERE o.serie_id = 'indec:cn:c1:sc:oferta_global' AND d.serie_id = 'indec:cn:c1:sc:demanda_global'""").fetchall()
        self.assertTrue(filas and all(abs(o / d - 1) < 1e-3 for o, d in filas))

    def test_itcrm_diario(self):
        ini, fin, n = self.con.execute("SELECT inicio, fin, n FROM series WHERE id = 'bcra:itcrm'").fetchone()
        self.assertEqual(ini, "1997-01-01")
        self.assertGreater(n, 10000)
        # el BCRA publica el ITCRM con rezago (usa la inflación de los socios): se exige menos de 90 días de atraso,
        # no el estado "vigente" de una serie diaria (30 días)
        from datetime import date
        self.assertLess((date.today() - date.fromisoformat(fin)).days, 90)

    def test_ids_del_catalogo_existen(self):
        existentes = {r[0] for r in self.con.execute("SELECT id FROM series")}
        faltan = sorted(i for i in ids_catalogo() if i not in existentes)
        # las tarjetas admiten alternativas (p. ej. UVA BCRA o ArgentinaDatos): basta con que exista una
        alternativas = {i for m in catalogo.MODULOS for s in m["secciones"] for t in s.get("tarjetas", [])
                        if len(t["ids"]) > 1 for i in t["ids"]}
        self.assertEqual([i for i in faltan if i not in alternativas], [])

    def test_paneles_usan_series_vigentes(self):
        estado = dict(self.con.execute("SELECT serie_id, estado FROM clasificacion"))
        no_vigentes = []
        for (mid, sec), paneles in catalogo.PANELES.items():
            if (mid, sec) in (("macro", "fiscal"), ("macro", "internacional")):
                continue                  # referencias anuales del Banco Mundial (rezago propio de la fuente)
            for p in paneles:
                for e in p.get("series", []):
                    sid = e["id"] if isinstance(e, dict) else e[0]
                    if estado.get(sid) not in ("vigente", "rezagada"):
                        no_vigentes.append((mid, sec, sid, estado.get(sid)))
        self.assertEqual(no_vigentes, [])

    def test_clasificacion_completa(self):
        sin = self.con.execute("SELECT COUNT(*) FROM series WHERE id NOT IN (SELECT serie_id FROM clasificacion)").fetchone()[0]
        self.assertEqual(sin, 0)
        estados = {r[0] for r in self.con.execute("SELECT DISTINCT estado FROM clasificacion")}
        self.assertTrue(estados <= {"vigente", "rezagada", "historica"})

    def test_datos_argentina_solo_historico(self):
        n = self.con.execute("SELECT COUNT(*) FROM series s JOIN clasificacion c ON c.serie_id = s.id "
                             "WHERE s.fuente = 'Datos Argentina' AND c.estado != 'historica'").fetchone()[0]
        self.assertEqual(n, 0)

    def test_sin_fechas_futuras_fuera_de_proyecciones(self):
        limite = f"{date.today().year + 2}-12-31"
        n = self.con.execute(
            "SELECT COUNT(DISTINCT serie_id) FROM valores WHERE fecha > ? AND serie_id NOT LIKE 'indec:proyecciones%' "
            "AND serie_id NOT LIKE 'indec:estimaciones%'", (limite,)).fetchone()[0]
        self.assertEqual(n, 0)


@unittest.skipUnless(HAY_BASE, "sin base de datos")
class Api(unittest.TestCase):
    def test_todos_los_paneles_responden(self):
        problemas = []
        for (mid, sec) in catalogo.PANELES:
            for p in app.paneles(mid, sec):
                if "series" in p:
                    for s in p["series"]:
                        if s.get("error") or not s.get("datos"):
                            problemas.append((mid, sec, p["titulo"], s.get("etiqueta"), s.get("error")))
                elif p["tipo"] in ("barras", "tabla_sub", "tabla_provincias", "departamentos") and not p.get("filas"):
                    problemas.append((mid, sec, p["titulo"], "sin filas", None))
        self.assertEqual(problemas, [])

    def test_modulos_y_monitor(self):
        mods = app.modulos()
        self.assertEqual({m["id"] for m in mods}, {"macro", "comercio", "regional", "monetaria"})
        for m in mods:
            self.assertTrue(app.modulo(m["id"])["secciones"])
        self.assertTrue(app.monitor())

    def test_herramientas(self):
        ult = app.herramientas_parametros()["ipc"]["fin"][:7]
        casos = [
            app.herramienta_inflacion(1000, "2020-01", ult),
            app.herramienta_salario(1000, "2024-01", 2000, ult, "general"),
            app.herramienta_tasa(30.0, 30),
            app.herramienta_plazo_fijo("2024-01", ult, 1000, "bcra:12"),
            app.herramienta_costo(1000, "2024-01-15", f"{ult}-15"),
            app.herramienta_indicador("bcra:26", "share", "bcra:21"),
        ]
        for r in casos:
            self.assertNotIn("error", r)
        self.assertIn("error", app.herramienta_inflacion(1000, "2001-01", ult))   # fuera de rango: aviso, no excepción

    def test_validacion_de_parametros(self):
        from fastapi import HTTPException
        with self.assertRaises(HTTPException):
            app.herramienta_inflacion(1000, "2020-13", "2021-01")
        with self.assertRaises(HTTPException):
            app.herramienta_indicador("bcra:26", "__import__", "bcra:21")
        with self.assertRaises(HTTPException):
            app.paneles("regional", "provincias", prov="../x")


if __name__ == "__main__":
    unittest.main()
