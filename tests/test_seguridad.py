"""Pruebas de seguridad de credenciales. Nunca imprimen el token: solo informan nombres de archivo."""
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
EXCLUIR = {".venv", "__pycache__", ".git"}


def leer_token(archivo: Path) -> str | None:
    if not archivo.exists():
        return None
    for linea in archivo.read_text(encoding="utf-8").splitlines():
        if linea.startswith("INDEC_TOKEN="):
            return linea.split("=", 1)[1].strip().strip("'\"") or None
    return None


class Seguridad(unittest.TestCase):
    def test_env_excluido_del_control_de_versiones(self):
        reglas = (RAIZ / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertIn(".env", [r.strip() for r in reglas])

    def test_plantilla_sin_credenciales(self):
        self.assertIsNone(leer_token(RAIZ / ".env.example"), ".env.example debe tener INDEC_TOKEN vacío")

    def test_token_solo_en_env(self):
        token = leer_token(RAIZ / ".env")
        if not token:
            self.skipTest("no hay .env con token")
        clave = token.encode()
        expuesto = []
        for p in RAIZ.rglob("*"):
            if not p.is_file() or EXCLUIR & set(p.relative_to(RAIZ).parts) or p.name == ".env":
                continue
            if p.suffix == ".sqlite":            # la base no guarda URLs ni cabeceras; se revisa aparte
                continue
            try:
                if clave in p.read_bytes():
                    expuesto.append(str(p.relative_to(RAIZ)))
            except OSError:
                continue
        self.assertEqual(expuesto, [], "el token aparece fuera de .env (no se muestra su valor)")

    def test_frontend_y_portal_no_leen_credenciales(self):
        for p in list((RAIZ / "portal").rglob("*.py")) + list((RAIZ / "portal" / "static").rglob("*")):
            if p.is_file():
                texto = p.read_text(encoding="utf-8", errors="ignore")
                self.assertNotRegex(texto, r"INDEC_TOKEN|Bearer\s", f"{p.name} no debe usar credenciales")

    def test_descarga_no_registra_el_token(self):
        codigo = (RAIZ / "descargar_series.py").read_text(encoding="utf-8")
        # el token solo se usa en la cabecera Authorization, nunca dentro de log() ni print()
        for llamada in re.findall(r"(?:log|print)\((.*)", codigo):
            # variable interpolada ({token}, {cab}) o pasada como argumento; la palabra "token" en un texto de ayuda vale
            self.assertNotRegex(llamada, r"\{(?:token|cab)\b|(?:^|[,(])\s*(?:token|cab)\s*(?:[,)]|$)",
                                "log/print no debe incluir el token")


if __name__ == "__main__":
    unittest.main()
