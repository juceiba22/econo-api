"""
PDF de un informe a pedido: convierte el Markdown que escribe Claude (títulos, párrafos, viñetas, tablas, negrita y
marcas [[F1]]) en un documento con gráficos de matplotlib y un anexo con todas las series consultadas.

Los gráficos usan la paleta categórica del portal en orden fijo, un solo eje, líneas finas, grilla horizontal suave y
leyenda cuando hay más de una serie. Los números van con formato argentino (1.234,5).
"""

from __future__ import annotations

import io
import re
from datetime import date, datetime
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.enums import TA_LEFT  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.pdfbase import pdfmetrics  # noqa: E402
from reportlab.pdfbase.ttfonts import TTFont  # noqa: E402
from reportlab.platypus import (Image, KeepTogether, ListFlowable, ListItem, Paragraph,  # noqa: E402
                                SimpleDocTemplate, Spacer, Table, TableStyle)

from portal import transformaciones as tr  # noqa: E402

# Paleta categórica del portal (estilos.css, tema claro), en orden fijo
PALETA = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
TINTA, TINTA2, GRILLA, EJE = "#1f2328", "#5b6370", "#e4e7eb", "#9aa3ad"
ANCHO = A4[0] - 4 * cm

# ---------------------------------------------------------------- tipografía (DejaVu: viene con matplotlib, cubre Unicode)

_FUENTES = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
for nombre, archivo in (("DejaVu", "DejaVuSans.ttf"), ("DejaVu-Bold", "DejaVuSans-Bold.ttf"),
                        ("DejaVu-Oblique", "DejaVuSans-Oblique.ttf"), ("DejaVu-BoldOblique", "DejaVuSans-BoldOblique.ttf")):
    if nombre not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont(nombre, str(_FUENTES / archivo)))
pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold", italic="DejaVu-Oblique",
                              boldItalic="DejaVu-BoldOblique")

E = {
    "titulo": ParagraphStyle("titulo", fontName="DejaVu-Bold", fontSize=19, leading=24, textColor=TINTA, spaceAfter=6),
    "h2": ParagraphStyle("h2", fontName="DejaVu-Bold", fontSize=13.5, leading=18, textColor=TINTA, spaceBefore=12, spaceAfter=5),
    "h3": ParagraphStyle("h3", fontName="DejaVu-Bold", fontSize=11.5, leading=15, textColor=TINTA, spaceBefore=8, spaceAfter=3),
    "cuerpo": ParagraphStyle("cuerpo", fontName="DejaVu", fontSize=9.8, leading=14.2, textColor=TINTA, spaceAfter=6, alignment=TA_LEFT),
    "chico": ParagraphStyle("chico", fontName="DejaVu", fontSize=7.8, leading=10.5, textColor=TINTA2),
    "celda": ParagraphStyle("celda", fontName="DejaVu", fontSize=8.2, leading=10.5, textColor=TINTA),
    "celda_cab": ParagraphStyle("celda_cab", fontName="DejaVu-Bold", fontSize=8.2, leading=10.5, textColor=TINTA),
    "pie_fig": ParagraphStyle("pie_fig", fontName="DejaVu", fontSize=7.8, leading=10.5, textColor=TINTA2, spaceAfter=10),
    "fig_titulo": ParagraphStyle("fig_titulo", fontName="DejaVu-Bold", fontSize=9.5, leading=12.5, textColor=TINTA, spaceBefore=6, spaceAfter=2),
    "aviso": ParagraphStyle("aviso", fontName="DejaVu", fontSize=8.2, leading=11.5, textColor=TINTA2, backColor="#f3f5f7",
                            borderPadding=(6, 8, 6, 8), spaceBefore=4, spaceAfter=12),
}


# ---------------------------------------------------------------- formato numérico

def num(v: float, dec: int | None = None) -> str:
    if v is None:
        return "–"
    if dec is None:
        a = abs(v)
        dec = 0 if a >= 100 else 1 if a >= 10 else 2
    s = f"{v:,.{dec}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def _fmt_eje(v, _pos=None):
    a = abs(v)
    if a >= 1e9:
        return num(v / 1e9, 1).rstrip("0").rstrip(",") + " mil M"
    if a >= 1e6:
        return num(v / 1e6, 1).rstrip("0").rstrip(",") + " M"
    return num(v, 0 if a >= 100 or v == int(v) else 1)


# ---------------------------------------------------------------- Markdown → flowables

def inline(texto: str) -> str:
    t = escape(texto)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<link href="\2" color="#257de0">\1</link>', t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", t)
    t = re.sub(r"`([^`]+)`", r"\1", t)
    return t


def _tabla_md(lineas: list[str]):
    filas = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lineas
             if not re.fullmatch(r"\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?", l.strip())]
    if not filas:
        return None
    n = max(len(f) for f in filas)
    filas = [f + [""] * (n - len(f)) for f in filas]
    datos = [[Paragraph(inline(c), E["celda_cab"] if i == 0 else E["celda"]) for c in f] for i, f in enumerate(filas)]
    t = Table(datos, colWidths=[ANCHO / n] * n, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.HexColor(EJE)),
        ("LINEBELOW", (0, 1), (-1, -1), 0.3, colors.HexColor(GRILLA)),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def markdown(texto: str, figuras: dict) -> tuple[str | None, list, set]:
    """(título, flowables, figuras usadas)."""
    lineas = texto.replace("\r\n", "\n").split("\n")
    titulo, salida, usadas, parrafo, i = None, [], set(), [], 0

    def cerrar_parrafo():
        if parrafo:
            salida.append(Paragraph(inline(" ".join(parrafo)), E["cuerpo"]))
            parrafo.clear()

    while i < len(lineas):
        l = lineas[i].rstrip()
        s = l.strip()
        m_fig = re.fullmatch(r"\[\[(F\d+)\]\]", s)
        if not s:
            cerrar_parrafo()
        elif m_fig:
            cerrar_parrafo()
            if m_fig.group(1) in figuras and m_fig.group(1) not in usadas:
                salida.append(figuras[m_fig.group(1)])
                usadas.add(m_fig.group(1))
        elif s.startswith("# "):
            cerrar_parrafo()
            if titulo is None:
                titulo = s[2:].strip()
            else:
                salida.append(Paragraph(inline(s[2:]), E["h2"]))
        elif s.startswith("## "):
            cerrar_parrafo()
            salida.append(Paragraph(inline(s[3:]), E["h2"]))
        elif s.startswith(("### ", "#### ")):
            cerrar_parrafo()
            salida.append(Paragraph(inline(s.lstrip("#").strip()), E["h3"]))
        elif s.startswith("|"):
            cerrar_parrafo()
            bloque = []
            while i < len(lineas) and lineas[i].strip().startswith("|"):
                bloque.append(lineas[i])
                i += 1
            t = _tabla_md(bloque)
            if t:
                salida += [t, Spacer(1, 8)]
            continue
        elif re.match(r"^([-*•]|\d+[.)])\s+", s):
            cerrar_parrafo()
            numerada = bool(re.match(r"^\d+[.)]", s))
            items = []
            while i < len(lineas) and re.match(r"^\s*([-*•]|\d+[.)])\s+", lineas[i]):
                contenido = re.sub(r"^\s*([-*•]|\d+[.)])\s+", "", lineas[i])
                items.append(ListItem(Paragraph(inline(contenido), E["cuerpo"]), leftIndent=12))
                i += 1
            salida.append(ListFlowable(items, bulletType="1" if numerada else "bullet", start="1" if numerada else "•",
                                       bulletFormat="%s." if numerada else None,
                                       leftIndent=14, bulletFontName="DejaVu", bulletFontSize=8.5))
            continue
        elif re.fullmatch(r"-{3,}|\*{3,}", s):
            cerrar_parrafo()
        else:
            parrafo.append(s)
        i += 1
    cerrar_parrafo()
    return titulo, salida, usadas


# ---------------------------------------------------------------- gráficos

def _estilo_ejes(ax):
    for lado in ("top", "right", "left"):
        ax.spines[lado].set_visible(False)
    ax.spines["bottom"].set_color(EJE)
    ax.tick_params(colors=TINTA2, labelsize=7.5, length=0)
    ax.grid(axis="y", color=GRILLA, linewidth=0.6)
    ax.set_axisbelow(True)


def _png(fig) -> io.BytesIO:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    buf.seek(0)
    return buf


def grafico(f: dict, n: int) -> KeepTogether:
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.5})
    if f["tipo"] == "linea":
        fig, ax = plt.subplots(figsize=(6.6, 3.0))
        for k, s in enumerate(f["series"]):
            xs = [datetime.fromisoformat(p[0][:10]) for p in s["datos"] if p[1] is not None]
            ys = [p[1] for p in s["datos"] if p[1] is not None]
            ax.plot(xs, ys, color=PALETA[k % len(PALETA)], linewidth=1.5, label=s["etiqueta"], solid_capstyle="round")
        _estilo_ejes(ax)
        ax.yaxis.set_major_formatter(FuncFormatter(_fmt_eje))
        loc = mdates.AutoDateLocator(minticks=4, maxticks=8)
        ax.xaxis.set_major_locator(loc)
        ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(loc, show_offset=False))
        ymin, ymax = ax.get_ylim()
        if ymin < 0 < ymax:
            ax.axhline(0, color=EJE, linewidth=0.8)
        if len(f["series"]) > 1:
            ax.legend(loc="upper left", bbox_to_anchor=(0, 1.16), ncol=min(3, len(f["series"])), frameon=False,
                      fontsize=7.2, handlelength=1.6, labelcolor=TINTA)
    else:
        barras = sorted(f["barras"], key=lambda b: b[1])
        fig, ax = plt.subplots(figsize=(6.6, max(1.6, 0.3 * len(barras) + 0.6)))
        etiquetas = [str(b[0])[:42] for b in barras]
        valores = [b[1] for b in barras]
        ax.barh(etiquetas, valores, color=PALETA[0], height=0.62)
        _estilo_ejes(ax)
        ax.grid(axis="y", visible=False)
        ax.grid(axis="x", color=GRILLA, linewidth=0.6)
        ax.xaxis.set_major_formatter(FuncFormatter(_fmt_eje))
        rango = (max(valores + [0]) - min(valores + [0])) or 1
        for y, v in enumerate(valores):
            ax.text(v + (0.01 * rango if v >= 0 else -0.01 * rango), y, num(v), va="center",
                    ha="left" if v >= 0 else "right", fontsize=7, color=TINTA)
        if min(valores) < 0:
            ax.axvline(0, color=EJE, linewidth=0.8)
    img = Image(_png(fig), width=ANCHO, height=ANCHO * fig.get_figheight() / fig.get_figwidth())
    pie = [f"Unidad: {f.get('unidad') or 's/d'}."]
    if f.get("fuentes"):
        pie.append("Fuente: " + "; ".join(f["fuentes"]) + ".")
    if f.get("fechas"):
        pie.append("Último dato de cada serie: " + ", ".join(sorted(set(f["fechas"]))) + ".")
    if f.get("nota"):
        pie.append(f["nota"])
    return KeepTogether([Paragraph(f"Gráfico {n}. {escape(f['titulo'])}", E["fig_titulo"]), img,
                         Paragraph(escape(" ".join(pie)), E["pie_fig"])])


# ---------------------------------------------------------------- documento

def _anexo(ctx) -> list:
    filas = [[Paragraph(x, E["celda_cab"]) for x in ("Serie", "Fuente", "Transformación", "Período")]]
    vistos = set()
    for clave, s in sorted(ctx.series.items(), key=lambda kv: (kv[1].get("fuente") or "", kv[1].get("titulo") or "")):
        ident = (s.get("id"), s.get("op"))
        if ident in vistos:
            continue
        vistos.add(ident)
        op = "Como en el tablero" if s.get("op") == "tablero" else tr.OPERACIONES.get(s.get("op") or "nivel", (s.get("op"),))[0]
        periodo = f"{(s.get('inicio') or '')[:7]} a {(s.get('fin') or '')[:7]}" if s.get("inicio") else "–"
        filas.append([Paragraph(escape(f"{s.get('titulo') or ''} [{s.get('id') or clave}]"), E["celda"]),
                      Paragraph(escape(" / ".join(dict.fromkeys((s.get("fuente") or "–").split(" / ")))), E["celda"]), Paragraph(escape(op), E["celda"]),
                      Paragraph(periodo, E["celda"])])
    if len(filas) == 1:
        return []
    t = Table(filas, colWidths=[ANCHO * 0.42, ANCHO * 0.22, ANCHO * 0.21, ANCHO * 0.15], repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.HexColor(EJE)),
                           ("LINEBELOW", (0, 1), (-1, -1), 0.3, colors.HexColor(GRILLA)),
                           ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    return [Paragraph("Anexo: series consultadas", E["h2"]),
            Paragraph("Todas las series que el modelo consultó para este informe, con el identificador que permite "
                      "abrirlas en el explorador del portal.", E["chico"]), Spacer(1, 4), t]


def generar_pdf(destino: Path, texto: str, ctx, pedido: str, modelo: str) -> tuple[str, int]:
    figuras = {f["id"]: grafico(f, k + 1) for k, f in enumerate(ctx.figuras)}
    titulo, cuerpo, usadas = markdown(texto, figuras)
    titulo = titulo or pedido[:90]
    sobrantes = [figuras[k] for k in figuras if k not in usadas]
    hoy = date.today()
    cabecera = [
        Paragraph(inline(titulo), E["titulo"]),
        Paragraph(f"Monitor Económico Argentina · {hoy.day}/{hoy.month}/{hoy.year}", E["chico"]),
        Spacer(1, 6),
        Paragraph(f"<b>Pedido:</b> {escape(pedido)}", E["chico"]),
        Spacer(1, 4),
        Paragraph("Informe generado automáticamente por un modelo de inteligencia artificial "
                  f"({escape(modelo)}) a partir de las series públicas del portal. Puede contener errores de "
                  "interpretación: verificá las cifras en el portal antes de usarlas.", E["aviso"]),
    ]
    historia = cabecera + cuerpo
    if sobrantes:
        historia += [Paragraph("Gráficos complementarios", E["h2"]), *sobrantes]
    historia += _anexo(ctx)

    def pie(canvas, doc):
        canvas.saveState()
        canvas.setFont("DejaVu", 7)
        canvas.setFillColor(colors.HexColor(TINTA2))
        canvas.drawString(2 * cm, 1.2 * cm, "Monitor Económico Argentina · Informe generado con IA")
        canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Página {doc.page}")
        canvas.restoreState()

    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(".pdf.tmp")
    doc = SimpleDocTemplate(str(tmp), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm,
                            bottomMargin=2 * cm, title=titulo, author="Monitor Económico Argentina", subject=pedido[:200])
    doc.build(historia, onFirstPage=pie, onLaterPages=pie)
    tmp.replace(destino)
    return titulo, doc.page
