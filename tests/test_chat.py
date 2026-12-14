"""Pruebas del asistente y de las descargas. El modelo se simula: ninguna prueba llama a la API de Anthropic."""
import json
import os
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

from portal import chat as C
from portal import exportar as X
from portal import informes as I

RAIZ = Path(__file__).resolve().parent.parent
HAY_BASES = (RAIZ / "datos" / "portal.sqlite").exists() and (RAIZ / "datos" / "observatorio.sqlite").exists()


def uso():
    return NS(input_tokens=100, output_tokens=50, cache_read_input_tokens=0, cache_creation_input_tokens=0, iterations=None)


class Bloque(NS):
    def model_dump(self, **_):
        return {k: v for k, v in vars(self).items() if v is not None}


class StreamFalso:
    def __init__(self, resp, textos):
        self.resp, self.textos = resp, textos

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def __iter__(self):
        for t in self.textos:
            yield NS(type="content_block_delta", delta=NS(type="text_delta", text=t))

    def get_final_message(self):
        return self.resp


class ClienteFalso:
    """Devuelve las respuestas en orden y guarda los mensajes que recibió en cada pedido."""

    def __init__(self, respuestas):
        self.respuestas = iter(respuestas)
        self.pedidos = []
        self.beta = NS(messages=NS(stream=self._stream))

    def _stream(self, **kw):
        self.pedidos.append(json.loads(json.dumps(kw["messages"], default=str)))
        resp, textos = next(self.respuestas)
        return StreamFalso(resp, textos)


def respuesta(contenido, stop="end_turn"):
    return NS(stop_reason=stop, model="claude-sonnet-5-5", usage=uso(), content=contenido)


def eventos(gen):
    return [json.loads(e[6:]) for e in gen]


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.parches = [mock.patch.object(I, "DIR", self.dir),
                        mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "prueba", "INFORMES_HABILITADO": "1",
                                                     "INFORMES_CHAT_MENSAJES_DIA": "3", "INFORMES_TOPE_MENSUAL_USD": "5"})]
        for p in self.parches:
            p.start()
        C._conversaciones.clear()

    def tearDown(self):
        for p in self.parches:
            p.stop()
        C._conversaciones.clear()
        shutil.rmtree(self.dir, ignore_errors=True)


class TestChat(Base):
    def test_texto_simple_y_continuidad(self):
        cli = ClienteFalso([(respuesta([Bloque(type="text", text="Hola, ¿qué buscás?")]), ["Hola, ", "¿qué buscás?"]),
                            (respuesta([Bloque(type="text", text="Dale.")]), ["Dale."])])
        ev = eventos(C.responder("hola", None, "1.1.1.1", cli))
        self.assertEqual([e["tipo"] for e in ev], ["conversacion", "texto", "texto", "fin"])
        cid = ev[0]["id"]
        ev2 = eventos(C.responder("quiero datos", cid, "1.1.1.1", cli))
        self.assertEqual(ev2[0]["id"], cid)
        self.assertEqual(len(cli.pedidos[1]), 3)          # usuario, asistente, usuario
        # otro visitante no puede continuar una conversación ajena
        ev3 = eventos(C.responder("hola", cid, "9.9.9.9", ClienteFalso([(respuesta([Bloque(type="text", text="x")]), ["x"])])))
        self.assertNotEqual(ev3[0]["id"], cid)

    def test_cupo_diario_de_mensajes(self):
        for _ in range(3):
            eventos(C.responder("hola", None, "2.2.2.2", ClienteFalso([(respuesta([Bloque(type="text", text="ok")]), ["ok"])])))
        ev = eventos(C.responder("hola", None, "2.2.2.2", ClienteFalso([])))
        self.assertEqual(ev[0]["tipo"], "error")
        self.assertIn("máximo", ev[0]["texto"])

    def test_propuesta_de_informe_y_herramienta_invalida(self):
        cli = ClienteFalso([
            (respuesta([Bloque(type="tool_use", id="a", name="proponer_informe",
                               input={"pedido": "Informe sobre la cadena del limón 2015-2025: producción y exportaciones", "resumen": "Limón"}),
                        Bloque(type="tool_use", id="b", name="borrar_base", input={})], "tool_use"), []),
            (respuesta([Bloque(type="text", text="Listo, tocá el botón.")]), ["Listo, tocá el botón."]),
        ])
        ev = eventos(C.responder("quiero un informe del limón", None, "3.3.3.3", cli))
        tarjetas = [e["tarjeta"] for e in ev if e["tipo"] == "tarjeta"]
        self.assertEqual(tarjetas[0]["tipo"], "informe")
        resultados = cli.pedidos[1][-1]["content"]
        self.assertFalse(resultados[0].get("is_error"))
        self.assertTrue(resultados[1]["is_error"])
        self.assertFalse(list(self.dir.glob("*.pdf")))     # proponer no genera nada

    def test_corte_por_longitud_no_deja_herramientas_colgadas(self):
        cli = ClienteFalso([(respuesta([Bloque(type="tool_use", id="a", name="buscar_series", input={"consulta": "x"})], "max_tokens"), [])])
        eventos(C.responder("hola", None, "4.4.4.4", cli))
        c = next(iter(C._conversaciones.values()))
        self.assertEqual(c["mensajes"][-1]["role"], "user")

    def test_validacion(self):
        C.validar("preparar_descarga_tabla", {"tabla": "precio_mayorista", "formato": "csv", "filtros": {"especie": "TOMATE"}, "desde": "2026"})
        for nombre, mal in (("preparar_descarga_series", {"ids": "x", "formato": "csv"}),
                            ("preparar_descarga_series", {"ids": ["x"], "formato": "pdf"}),
                            ("preparar_descarga_tabla", {"tabla": "sqlite_master", "formato": "csv"}),
                            ("preparar_descarga_tabla", {"tabla": "precio_mayorista", "formato": "csv", "desde": "ayer"}),
                            ("proponer_informe", {"pedido": "x"})):
            with self.assertRaises(ValueError, msg=str(mal)):
                C.validar(nombre, mal)

    def test_sin_clave(self):
        with mock.patch.object(I, "_env", lambda n, d=None: None if n == "ANTHROPIC_API_KEY" else d):
            ev = eventos(C.responder("hola", None, "5.5.5.5", ClienteFalso([])))
        self.assertEqual(ev[0]["tipo"], "error")


@unittest.skipUnless(HAY_BASES, "requiere las bases en datos/")
class TestDescargas(Base):
    def test_series_y_tablas(self):
        from portal import observatorio as obs
        con = sqlite3.connect(f"file:{RAIZ / 'datos' / 'portal.sqlite'}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        ids = [r[0] for r in con.execute("SELECT id FROM series WHERE id LIKE 'indec:mercado_trabajo_eph:%' LIMIT 3")]
        r = X.exportar_series(con, ids, "xlsx", desde="2020-01-01")
        self.assertTrue(X.ruta(r["archivo"]))
        from openpyxl import load_workbook
        wb = load_workbook(X.ruta(r["archivo"]), read_only=True)
        self.assertEqual(wb.sheetnames, ["datos", "metadatos"])
        r2 = X.exportar_series(con, ids[:1], "csv", disposicion="larga")
        texto = X.ruta(r2["archivo"]).read_text(encoding="utf-8-sig")
        self.assertTrue(texto.startswith("# Monitor Económico Argentina"))
        with obs.conexion() as o:
            r3 = X.exportar_tabla(o, "precio_mayorista", "csv", {"especie": "tomate"}, "2026-01-01")
            self.assertGreater(r3["filas"], 0)
            with self.assertRaises(X.ErrorExportacion):
                X.exportar_tabla(o, "empleo_rama", "xlsx")             # demasiadas filas
            with self.assertRaises(X.ErrorExportacion):
                X.exportar_tabla(o, "precio_mayorista", "csv", {"especie; DROP": "x"})
            self.assertIn("valores", X.describir_tabla(o, "produccion_agricola", "soja"))

    def test_rutas_de_descarga_validadas(self):
        self.assertIsNone(X.ruta("../../.env"))
        self.assertIsNone(X.ruta("0" * 32 + ".exe"))


if __name__ == "__main__":
    unittest.main()
