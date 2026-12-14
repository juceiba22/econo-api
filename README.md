# Monitor económico Argentina

Plataforma de inteligencia económica de Argentina: unas 35.000 series públicas (INDEC, BCRA y otras fuentes abiertas) organizadas en cuatro módulos (Macroeconomía, Comercio exterior, Economías regionales y Economía monetaria), con un explorador de series y calculadoras de consulta.

| Fuente | Series | Qué trae |
|---|---|---|
| BCRA – Estadísticas monetarias (API v4.0) | ~3.800 | Reservas, base monetaria, tasas, depósitos, préstamos, inflación, bandas cambiarias |
| BCRA – Estadísticas cambiarias (API v1.0) | 43 | Cotización diaria de todas las monedas desde 1992 |
| Datos Argentina – Series de Tiempo | ~20.000 | INDEC, Economía, Producción, Trabajo: actividad, precios, fiscal, externo, empleo |
| ArgentinaDatos (no oficial) | 21 | Dólar blue/MEP/CCL/cripto, riesgo país, UVA, inflación |
| Banco Mundial – WDI | ~1.300 | Indicadores anuales de Argentina |
| FMI – DataMapper | – | Hoy el FMI rechaza clientes automatizados (403); el script lo saltea |
| INDEC – CSV públicos | ~900 | IPC por región, división, bienes/servicios, núcleo/regulados/estacionales (sin token) |
| Planillas oficiales (BCRA e INDEC) | ~220 | Tipo de cambio real multilateral y bilaterales (BCRA, diario desde 1997); PBI trimestral, oferta y demanda, sectores e inversión (INDEC, informe de avance, desde 2004). Sin token; se leen con `planillas.py` |
| INDEC – API oficial (beta) | ~9.400 | 19 tablas: IPC (con precios promedio), EMAE y sectores, salarios, IPI manufacturero y minero, costo de la construcción, mayoristas, obra pública, canastas, pobreza, EPH, exportaciones e importaciones (total, por rubro y por país), población. **Requiere token** |

### Token de INDEC

1. Registrarse en https://api.indec.gob.ar/register y verificar el mail con el código.
2. Generar el token en el perfil (se muestra una sola vez).
3. Copiar `.env.example` como `.env` y pegar el token en `INDEC_TOKEN=`.
4. `python descargar_series.py --fuentes indec_api` y después `python construir_base.py`.

Con la API activa, el IPC se toma de ahí y se omite el CSV.

## Uso

```powershell
# 0. Entorno (Python 3.14) y dependencias
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt

# 1. Descargar todo (reanudable: si se corta, se vuelve a correr y sigue)
python descargar_series.py

# 2. Unificar en datos/portal.sqlite
python construir_base.py

# 2b. Observatorio de economías regionales → datos/observatorio.sqlite (base aparte; lee datos/fuentes_regionales/,
#     que se actualiza con: python descargar_series.py --fuentes regionales)
python construir_observatorio.py

# 3. Levantar el portal en http://localhost:8765
.venv\Scripts\python -m uvicorn portal.app:app --port 8765

# 4. (Opcional) Regenerar el inventario de cobertura y el informe de calidad en docs/
.venv\Scripts\python generar_informes.py

# 5. Pruebas (motor de cálculo, herramientas, integridad de la base, seguridad de credenciales)
.venv\Scripts\python -m unittest discover -s tests -t .
```

Para actualizar los datos se repiten los pasos 1 y 2 con el portal encendido: la base se reemplaza al final
y el portal la toma sin reiniciarse. La descarga saltea lo bajado hace menos de 12 horas (`--max-horas`) y
vuelve a bajar todo lo demás; `--forzar` re-baja todo.

## Portal

- **Monitor general**: tarjetas con el último dato de las series clave y enlace al módulo correspondiente.
- **Módulos** (Macroeconomía, Comercio exterior, Economías regionales, Economía monetaria): resumen con tarjetas y
  secciones con paneles calculados en el backend. Indicadores, paneles y faltantes se definen en `portal/catalogo.py`
  por ID estable de serie.
- **Explorador**: búsqueda de texto y filtros por módulo, estado, fuente, categoría y frecuencia; hasta 8 series,
  transformaciones del motor (`portal/transformaciones.py`), tabla, CSV y enlace compartible.
- **Calculadoras y comparadores**: inflación, salario real, tasa real, plazo fijo vs. inflación, comparador de costos,
  comparador de series y constructor de indicadores (operaciones de lista cerrada, sin fórmulas libres).
- **Fuentes y calidad**: vigencia por fuente y módulo, hallazgos de calidad e indicadores faltantes.
- **Asistente IA** (`/asistente`, opcional): chat con Claude que responde datos puntuales, prepara descargas en
  CSV/XLSX (series y tablas del observatorio) y guía el pedido de informes en PDF.
- **Informes a pedido** (opcional): el usuario describe qué quiere analizar y Claude arma un PDF con gráficos usando
  solo las bases del portal. Requiere `ANTHROPIC_API_KEY` en `.env`; cupo diario y tope de gasto mensual configurables.
  Ver `docs/INFORMES_IA.md`.
- API JSON documentada en `/api/docs`.

- **Observatorio de economías regionales** (módulo Economías regionales): 25 cadenas productivas con ficha y tableros
  de producción, precios y costos, exportaciones, empleo y competitividad; pilotos de tabaco, yerba mate y
  vitivinicultura. Ver `docs/OBSERVATORIO_REGIONAL.md`.

Documentación: `docs/ENTREGA_FINAL.md` (índice), `docs/FORMULAS.md`, `docs/INVENTARIO_COBERTURA.md`,
`docs/INFORME_CALIDAD.md`, `docs/FUENTES_RECOMENDADAS.md`, `docs/INFORMES_IA.md` y un informe por etapa (`docs/ETAPA_*.md`).

## Estructura

```
descargar_series.py        descarga cruda de cada API → datos/<fuente>/ (el token se lee de .env)
construir_base.py          normaliza todo → datos/portal.sqlite (catálogo + valores + buscador FTS5)
construir_observatorio.py  fuentes sectoriales (MECON, Agricultura, OEDE, INDEC, INV) → datos/observatorio.sqlite
clasificacion.py           módulo, subcategoría, vigencia y auditoría de calidad (se puede correr solo)
generar_informes.py        inventario de cobertura e informe de calidad → docs/
portal/app.py              backend FastAPI (solo lectura)
portal/catalogo.py         módulos, secciones, paneles, tarjetas y faltantes (IDs estables)
portal/transformaciones.py motor de transformaciones
portal/regional.py         agregados demográficos por códigos INDEC
portal/cadenas.py          catálogo extensible de cadenas productivas
portal/observatorio.py     paneles del observatorio (cadenas, cruces con IPC e ITCRM)
portal/herramientas.py     cálculos de las calculadoras y comparadores
portal/informes.py         informes a pedido: bucle con Claude, herramientas sobre las bases, cupos y gasto
portal/informe_pdf.py      Markdown + gráficos (matplotlib) → PDF (reportlab)
portal/chat.py             asistente conversacional (Claude + herramientas, respuesta en vivo por SSE)
portal/exportar.py         descargas CSV/XLSX de series y tablas del observatorio (sin IA)
portal/static/             frontend (HTML + JS + ECharts)
tests/                     pruebas unitarias, de integridad y de seguridad
```
