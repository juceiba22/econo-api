"""
Genera los informes de cobertura y calidad a partir de la base y del catálogo del portal:

  docs/INVENTARIO_COBERTURA.md   qué indicadores muestra cada módulo y sección, con fuente, frecuencia y último dato
  docs/INFORME_CALIDAD.md        vigencia por fuente y módulo, hallazgos de calidad, verificaciones e indicadores faltantes

Uso (después de construir_base.py):  python generar_informes.py
Solo lee la base; no descarga nada ni modifica datos.
"""

from __future__ import annotations

import sqlite3
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

RAIZ = Path(__file__).parent
sys.path.insert(0, str(RAIZ))

from portal import app, catalogo  # noqa: E402
from portal import transformaciones as tr  # noqa: E402

DOCS = RAIZ / "docs"
OPS = {k: v[0] for k, v in tr.OPERACIONES.items()}
OPS["tasa12"] = "Rendimiento 12 meses"


def fmt_fecha(f: str | None, frecuencia: str | None = None) -> str:
    if not f:
        return "–"
    a, m, d = f[:10].split("-")
    return a if frecuencia == "Anual" else f"{m}/{a}" if frecuencia in ("Mensual", "Trimestral", "Semestral") else f"{d}/{m}/{a}"


def celda(t) -> str:
    return str(t if t is not None else "–").replace("|", "/").replace("\n", " ")


def entradas_panel(p: dict) -> list[dict]:
    salida = []
    for e in p.get("series", []):
        d = dict(e) if isinstance(e, dict) else {"id": e[0], "etiqueta": e[1]}
        d.setdefault("op", p.get("op"))
        salida.append(d)
    return salida


def inventario(con) -> str:
    meta = {r[0]: r for r in con.execute("SELECT s.id, s.fuente, s.frecuencia, s.fin, c.estado FROM series s "
                                          "JOIN clasificacion c ON c.serie_id = s.id")}
    lineas = ["# Inventario de cobertura", "",
              f"Generado el {time.strftime('%d/%m/%Y %H:%M')} con `generar_informes.py` a partir de la base y de "
              "`portal/catalogo.py`. Se regenera después de cada actualización.", "",
              "Cada indicador se identifica por el **ID estable** de su serie; las transformaciones se calculan al "
              "consultar y no se guardan como series nuevas.", ""]
    resumen = []
    cuerpo = []
    for m in catalogo.MODULOS:
        n_paneles = n_series = 0
        cuerpo += [f"## {m['nombre']}", "", m["descripcion"], ""]
        for s in m["secciones"]:
            paneles = catalogo.PANELES.get((m["id"], s["id"]), [])
            tarjetas = s.get("tarjetas", [])
            if s.get("observatorio"):
                cuerpo += [f"### {s['nombre']}", "", "Paneles del observatorio de cadenas, generados por cadena desde "
                           "`datos/observatorio.sqlite` (ver [OBSERVATORIO_REGIONAL.md](OBSERVATORIO_REGIONAL.md)).", ""]
                continue
            if not paneles and not tarjetas:
                continue
            cuerpo += [f"### {s['nombre']}", ""]
            if tarjetas:
                cuerpo += ["**Tarjetas:** " + "; ".join(
                    f"{t['etiqueta']} (`{catalogo.elegir(con, t['ids'])[0] or t['ids'][0]}`)" for t in tarjetas), ""]
                n_series += len(tarjetas)
            if paneles:
                cuerpo += ["| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |",
                           "|---|---|---|---|---|---|---|---|---|"]
                for p in paneles:
                    n_paneles += 1
                    entradas = entradas_panel(p)
                    if not entradas:
                        detalle = ("Grupo por prefijo de ID `" + p["prefijo"] + "*`") if p.get("prefijo") else \
                            "Agregado demográfico calculado (portal/regional.py)" if p["tipo"] in app.TIPOS_REGIONALES else \
                            f"Subcategoría `{p.get('subcategoria')}`" if p.get("subcategoria") else "–"
                        cuerpo.append(f"| {celda(p['titulo'])} | {p['tipo']} | {detalle} | – | – | – | – | – | – |")
                        continue
                    for i, e in enumerate(entradas):
                        r = meta.get(e["id"])
                        op = OPS.get(e.get("op") or "", "")
                        if e.get("pre"):
                            op = f"{OPS.get(e['pre'], e['pre'])} → {op}" if op else OPS.get(e["pre"], e["pre"])
                        if e.get("id2"):
                            op += f" con `{e['id2']}`"
                        n_series += 1
                        cuerpo.append("| " + " | ".join([
                            celda(p["titulo"]) if i == 0 else "″", p["tipo"] if i == 0 else "″", celda(e["etiqueta"]),
                            f"`{e['id']}`", op or "Nivel", r[1] if r else "NO EXISTE", r[2] if r else "–",
                            fmt_fecha(r[3], r[2]) if r else "–", r[4] if r else "–"]) + " |")
                cuerpo.append("")
        resumen.append((m["nombre"], len(m["secciones"]), n_paneles, n_series))
    lineas += ["## Resumen", "", "| Módulo | Secciones | Paneles | Indicadores (tarjetas + series de paneles) |",
               "|---|---|---|---|"]
    lineas += [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in resumen]
    lineas += ["", "Además: monitor general (" + str(sum(len(e) for _, e in app.MONITOR)) +
               " tarjetas), explorador de series (las " + f"{con.execute('SELECT COUNT(*) FROM series').fetchone()[0]:,}".replace(",", ".") +
               " series) y 7 herramientas de consulta.", ""]
    return "\n".join(lineas + cuerpo)


def calidad(con) -> str:
    hoy = time.strftime("%d/%m/%Y")
    L = ["# Informe de calidad de datos", "", f"Generado el {hoy} con `generar_informes.py`.", ""]
    total = con.execute("SELECT COUNT(*) FROM series").fetchone()[0]
    datos = con.execute("SELECT SUM(n) FROM series").fetchone()[0]
    L += [f"La base tiene **{total:,} series** y **{datos:,} observaciones**.".replace(",", "."), ""]

    L += ["## Vigencia por fuente", "",
          "Vigente: último dato dentro del plazo esperado para su frecuencia (medido desde el fin del período). "
          "Rezagada: fuera de plazo pero con menos de 2 años. Histórica: más de 2 años sin datos o discontinuada.", "",
          "| Fuente | Vigentes | Rezagadas | Históricas | Total | Último dato |", "|---|---|---|---|---|---|"]
    por = defaultdict(Counter)
    for f, e, n in con.execute("SELECT s.fuente, c.estado, COUNT(*) FROM series s JOIN clasificacion c ON c.serie_id = s.id GROUP BY 1, 2"):
        por[f][e] = n
    ultimo = dict(con.execute("SELECT fuente, MAX(fin) FROM series WHERE fin <= date('now') GROUP BY 1"))
    for f, c in sorted(por.items(), key=lambda x: -sum(x[1].values())):
        L.append(f"| {f} | {c['vigente']:,} | {c['rezagada']:,} | {c['historica']:,} | {sum(c.values()):,} | "
                 f"{fmt_fecha(ultimo.get(f))} |".replace(",", "."))

    L += ["", "## Vigencia por módulo", "", "| Módulo | Vigentes | Rezagadas | Históricas |", "|---|---|---|---|"]
    nombres = {m["id"]: m["nombre"] for m in catalogo.MODULOS} | {"regional": "Economías regionales"}
    for mod, c in sorted(_por_modulo(con).items(), key=lambda x: x[0] or "~"):
        L.append(f"| {nombres.get(mod, mod or '(sin clasificar)')} | {c['vigente']:,} | {c['rezagada']:,} | "
                 f"{c['historica']:,} |".replace(",", "."))

    L += ["", "## Verificaciones automáticas", "", "Se ejecutan con `python -m unittest discover -s tests -t .`.", "",
          "| Verificación | Resultado |", "|---|---|"]
    for nombre, ok in verificaciones(con):
        L.append(f"| {nombre} | {'OK' if ok else '**FALLA**'} |")

    L += ["", "## Hallazgos de calidad", "",
          "Detectados en cada reconstrucción por `clasificacion.py`. **Ningún valor se corrige automáticamente**: "
          "se registran, se excluyen de los paneles cuando corresponde y se informan.", ""]
    for tipo, sev, sid, det, est in con.execute(
            "SELECT tipo, severidad, serie_id, detalle, estado FROM calidad ORDER BY CASE severidad WHEN 'alta' THEN 0 "
            "WHEN 'media' THEN 1 ELSE 2 END, tipo, serie_id"):
        if tipo == "titulo_ambiguo":
            continue
        L.append(f"- **{tipo}** ({sev}){f' `{sid}`' if sid else ''}: {det} *Estado: {est}.*")
    n_amb = con.execute("SELECT COUNT(*) FROM calidad WHERE tipo = 'titulo_ambiguo'").fetchone()[0]
    L += [f"- **titulo_ambiguo** (media): {n_amb} títulos repetidos dentro de una misma fuente (sobre todo Datos "
          "Argentina y BCRA). El portal muestra la descripción y el ID junto al título.", ""]

    L += ["## Indicadores prioritarios sin fuente vigente", "", "| Módulo | Indicador | Situación y fuente recomendada |",
          "|---|---|---|"]
    L += [f"| {nombres.get(m, m)} | {celda(i)} | {celda(d)} |" for m, i, d in catalogo.FALTANTES]
    return "\n".join(L) + "\n"


def _por_modulo(con):
    c = defaultdict(Counter)
    for mod, e, n in con.execute("SELECT modulo, estado, COUNT(*) FROM clasificacion GROUP BY 1, 2"):
        c[mod][e] = n
    return c


def verificaciones(con) -> list[tuple[str, bool]]:
    meses = [f[:7] for (f,) in con.execute("SELECT fecha FROM valores WHERE serie_id = ? ORDER BY fecha", (tr.IPC_INDICE,))]
    continuo = all((int(b[:4]) * 12 + int(b[5:])) - (int(a[:4]) * 12 + int(a[5:])) == 1 for a, b in zip(meses, meses[1:]))
    pk = [r[1] for r in con.execute("PRAGMA table_info(valores)") if r[5]] == ["serie_id", "fecha"]
    existentes = {r[0] for r in con.execute("SELECT id FROM series")}
    ids_ok = all(e["id"] in existentes for ps in catalogo.PANELES.values() for p in ps for e in entradas_panel(p))
    sin_clasif = con.execute("SELECT COUNT(*) FROM series WHERE id NOT IN (SELECT serie_id FROM clasificacion)").fetchone()[0]
    dar = con.execute("SELECT COUNT(*) FROM series s JOIN clasificacion c ON c.serie_id = s.id "
                      "WHERE s.fuente = 'Datos Argentina' AND c.estado != 'historica'").fetchone()[0]
    errores = sum(1 for (m, s) in catalogo.PANELES for p in app.paneles(m, s)
                  for x in p.get("series", []) if x.get("error") or not x.get("datos"))
    return [
        (f"IPC nacional continuo de {mesesfmt(meses[0])} a {mesesfmt(meses[-1])} ({len(meses)} meses, sin huecos)", continuo),
        ("Sin observaciones duplicadas (clave primaria serie + fecha)", pk),
        ("Todos los IDs usados por los paneles existen en la base", ids_ok),
        ("Todas las series tienen clasificación", sin_clasif == 0),
        ("Datos Argentina solo como histórico (ninguna serie marcada vigente)", dar == 0),
        (f"Los {sum(len(v) for v in catalogo.PANELES.values())} paneles responden sin series vacías ni errores", errores == 0),
    ]


def mesesfmt(m: str) -> str:
    return f"{m[5:7]}/{m[:4]}"


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    con = sqlite3.connect(app.DB)
    (DOCS / "INVENTARIO_COBERTURA.md").write_text(inventario(con), encoding="utf-8")
    (DOCS / "INFORME_CALIDAD.md").write_text(calidad(con), encoding="utf-8")
    print("Informes generados en docs/: INVENTARIO_COBERTURA.md, INFORME_CALIDAD.md")
