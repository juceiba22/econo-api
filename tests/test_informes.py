"""Pruebas de los informes a pedido. Ninguna llama a la API de Anthropic: el modelo se reemplaza por respuestas fijas."""
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

from portal import informes as I
from portal import informe_pdf as P

RAIZ = Path(__file__).resolve().parent.parent
HAY_BASE = (RAIZ / "datos" / "portal.sqlite").exists()


def uso(entrada=1000, salida=500, lectura=0, escritura=0):
    return NS(input_tokens=entrada, output_tokens=salida, cache_read_input_tokens=lectura,
              cache_creation_input_tokens=escritura, iterations=None)


class TestValidacionYCostos(unittest.TestCase):
    def test_validar_acepta_y_rechaza(self):
        self.assertEqual(I.validar("obtener_serie", {"id": "x", "transformacion": "ia"})["id"], "x")
        for nombre, mal in (("obtener_serie", {"id": 3}), ("obtener_serie", {"id": "x", "extra": 1}),
                            ("obtener_serie", {"transformacion": "ia"}), ("obtener_serie", {"id": "x", "desde": "2020"}),
                            ("obtener_serie", {"id": "x", "transformacion": "inventada"}),
                            ("agregar_grafico", {"titulo": "t", "tipo": "torta"}), ("borrar_todo", {})):
            with self.assertRaises(ValueError, msg=str(mal)):
                I.validar(nombre, mal)

    def test_herramientas_con_entrada_sin_buffer(self):
        self.assertTrue(all(t["eager_input_streaming"] for t in I.TOOLS))
        self.assertEqual({t["name"] for t in I.TOOLS}, set(I.HERRAMIENTAS))

    def test_costo_opus(self):
        # 1M de entrada a US$ 4 + 1M de salida a US$ 20 + 1M leído de caché a US$ 0,20 + 1M escrito a US$ 5
        self.assertAlmostEqual(I.costo("claude-opus-5-5", uso(10**6, 10**6, 10**6, 10**6)), 29.2)

    def test_costo_con_fallback_por_iteracion(self):
        u = NS(input_tokens=0, output_tokens=0, iterations=[
            NS(model="claude-opus-5-5", input_tokens=10**6, output_tokens=0, cache_read_input_tokens=0, cache_creation_input_tokens=0),
            NS(model="claude-sonnet-5-5", input_tokens=10**6, output_tokens=0, cache_read_input_tokens=0, cache_creation_input_tokens=0)])
        self.assertAlmostEqual(I.costo("claude-opus-5-5", u), 6.0)

    def test_agrupar_marca_periodo_incompleto(self):
        datos = [[f"2026-{m:02d}-{d:02d}", 1.0] for m in (1, 2, 3) for d in (1, 10, 20)] + [["2026-04-02", 4.0]]
        res, nota = I._agrupar(datos, "mensual", "promedio")
        self.assertEqual(res[-1], ["2026-04-01", 4.0])
        self.assertIn("incompleto", nota)


class TestCuposYTope(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.parches = [mock.patch.object(I, "DIR", self.dir),
                        mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "prueba", "INFORMES_CUPO_DIARIO": "2",
                                                     "INFORMES_TOPE_MENSUAL_USD": "5", "INFORMES_HABILITADO": "1"}),
                        mock.patch.object(I._ejecutor, "submit", lambda *a: None)]
        for p in self.parches:
            p.start()
        I._trabajos.clear()

    def tearDown(self):
        for p in self.parches:
            p.stop()
        I._trabajos.clear()
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_cupo_diario_por_visitante(self):
        I.crear("Informe sobre inflación reciente", "1.1.1.1")
        I._trabajos.clear()                       # simula que terminaron
        I.crear("Informe sobre salarios reales", "1.1.1.1")
        I._trabajos.clear()
        with self.assertRaises(PermissionError):
            I.crear("Un tercer informe del mismo día", "1.1.1.1")
        self.assertTrue(I.disponibilidad("2.2.2.2")["disponible"])
        self.assertNotIn("1.1.1.1", (self.dir / "_cupos.json").read_text(encoding="utf-8"))   # no se guarda la IP

    def test_tope_mensual(self):
        I._sumar_gasto(4.5)
        d = I.disponibilidad("3.3.3.3")
        self.assertFalse(d["disponible"])
        self.assertIn("tope", d["motivo"])

    def test_sin_clave(self):
        with mock.patch.object(I, "_env", lambda n, d=None: None if n == "ANTHROPIC_API_KEY" else d):
            self.assertIn("ANTHROPIC_API_KEY", I.disponibilidad("4.4.4.4")["motivo"])

    def test_pedido_invalido(self):
        with self.assertRaises(ValueError):
            I.crear("corto", "5.5.5.5")
        with self.assertRaises(ValueError):
            I.crear("x" * 2001, "5.5.5.5")

    def test_ids_validados(self):
        self.assertIsNone(I.estado("../../.env"))
        self.assertIsNone(I.ruta_pdf("..\\portal"))


def bloque_texto(t):
    return NS(type="text", text=t)


def bloque_herramienta(i, nombre, entrada):
    return NS(type="tool_use", id=i, name=nombre, input=entrada)


@unittest.skipUnless(HAY_BASE, "requiere datos/portal.sqlite")
class TestBucleSimulado(unittest.TestCase):
    """El bucle completo con un modelo simulado: ejecuta herramientas reales sobre la base y arma el PDF."""

    def test_bucle_y_pdf(self):
        ipc = I.buscar_series(I.Contexto(), "IPC nivel general", "macro")["series"][0]["id"]
        respuestas = iter([
            NS(stop_reason="tool_use", model="claude-opus-5-5", usage=uso(), content=[
                bloque_herramienta("t1", "obtener_serie", {"id": ipc, "transformacion": "ia", "desde": "2022-01-01"}),
                bloque_herramienta("t2", "obtener_serie", {"id": "no-existe"}),
                bloque_herramienta("t3", "obtener_serie", {"id": 5})]),
            NS(stop_reason="tool_use", model="claude-opus-5-5", usage=uso(), content=[
                bloque_herramienta("t4", "agregar_grafico", {"titulo": "Inflación", "tipo": "linea",
                                                             "series": [{"id": ipc, "transformacion": "ia"}], "desde": "2022-01-01"})]),
            NS(stop_reason="end_turn", model="claude-opus-5-5", usage=uso(), content=[bloque_texto(
                "# Inflación\n\n## Resumen ejecutivo\n- Dato **clave**\n\n[[F1]]\n\n## Conclusiones\nFin.")]),
        ])
        vistos = []

        def turno(cliente, c, mensajes, sin_herramientas=False):
            vistos.append(mensajes[-1])
            return next(respuestas)

        c = I.config() | {"max_turnos": 5, "tope_informe": 10}
        with mock.patch.object(I, "_cliente", lambda: None), mock.patch.object(I, "_turno", turno):
            texto, ctx, total = I.generar("Inflación reciente en Argentina", c)
        resultados = vistos[1]["content"]
        self.assertFalse(resultados[0].get("is_error"))
        self.assertTrue(resultados[1]["is_error"])        # serie inexistente: error para el modelo, no excepción
        self.assertIn("se esperaba string", resultados[2]["content"])
        self.assertEqual(len(ctx.figuras), 1)
        self.assertAlmostEqual(total, 3 * I.costo("claude-opus-5-5", uso()))
        with tempfile.TemporaryDirectory() as d:
            titulo, paginas = P.generar_pdf(Path(d) / "i.pdf", texto, ctx, "Inflación reciente", "claude-opus-5-5")
            self.assertEqual(titulo, "Inflación")
            self.assertGreaterEqual(paginas, 1)
            self.assertTrue((Path(d) / "i.pdf").read_bytes().startswith(b"%PDF"))

    def test_rechazo_y_corte(self):
        c = I.config() | {"max_turnos": 5, "tope_informe": 10}
        for stop in ("refusal", "max_tokens"):
            r = NS(stop_reason=stop, model="claude-opus-5-5", usage=uso(), content=[])
            with mock.patch.object(I, "_cliente", lambda: None), mock.patch.object(I, "_turno", lambda *a, **k: r):
                with self.assertRaises(I.InformeAbortado):
                    I.generar("Pedido cualquiera de prueba", c)


class TestPDF(unittest.TestCase):
    def test_markdown_y_formato(self):
        self.assertEqual(P.num(1234.5, 1), "1.234,5")
        self.assertEqual(P.num(-0.123), "-0,12")
        titulo, cuerpo, usadas = P.markdown("# Título\n\nTexto con **negrita** & <símbolos>.\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n[[F9]]\n- uno\n- dos", {})
        self.assertEqual(titulo, "Título")
        self.assertEqual(usadas, set())               # figura inexistente: se ignora
        self.assertGreaterEqual(len(cuerpo), 3)
        self.assertIn("&amp;", P.inline("a & b"))
        self.assertEqual(P.inline("**x**"), "<b>x</b>")


class TestSeguridadInformes(unittest.TestCase):
    def test_frontend_sin_clave_ni_api_directa(self):
        for p in (RAIZ / "portal" / "static").rglob("*"):
            if p.is_file():
                texto = p.read_text(encoding="utf-8", errors="ignore")
                self.assertNotRegex(texto, r"ANTHROPIC_API_KEY\s*=|api\.anthropic\.com|x-api-key|sk-ant-", p.name)

    def test_plantilla_sin_clave(self):
        for linea in (RAIZ / ".env.example").read_text(encoding="utf-8").splitlines():
            if linea.startswith("ANTHROPIC_API_KEY="):
                self.assertEqual(linea.split("=", 1)[1].strip(), "")

    def test_la_clave_no_se_registra(self):
        codigo = (RAIZ / "portal" / "informes.py").read_text(encoding="utf-8")
        for llamada in __import__("re").findall(r"(?:_avance|print|log\w*)\((.*)", codigo):
            self.assertNotIn("API_KEY", llamada)


if __name__ == "__main__":
    unittest.main()
