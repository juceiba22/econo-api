# Plataforma de inteligencia económica de Argentina: entrega final

Etapas 1 a 8 completas. Este documento es el índice de los entregables e incluye el informe de la Etapa 8 (calidad y pruebas).

## Entregables

| Entregable | Documento |
|---|---|
| Inventario de cobertura (módulo → sección → panel → serie, con ID, fuente, frecuencia, último dato y estado) | [INVENTARIO_COBERTURA.md](INVENTARIO_COBERTURA.md) |
| Informe de calidad (vigencia por fuente y módulo, verificaciones, hallazgos) | [INFORME_CALIDAD.md](INFORME_CALIDAD.md) |
| Indicadores faltantes | [INFORME_CALIDAD.md](INFORME_CALIDAD.md#indicadores-prioritarios-sin-fuente-vigente) y Fuentes → Calidad en el portal |
| Documentación de fórmulas | [FORMULAS.md](FORMULAS.md) |
| Fuentes recomendadas | [FUENTES_RECOMENDADAS.md](FUENTES_RECOMENDADAS.md) |
| Observatorio de economías regionales: cobertura de datos y arquitectura/implementación | [OBSERVATORIO_REGIONAL_COBERTURA.md](OBSERVATORIO_REGIONAL_COBERTURA.md) · [OBSERVATORIO_REGIONAL.md](OBSERVATORIO_REGIONAL.md) |
| Informe por etapa | [Etapa 1](ETAPA_1_auditoria.md) · [2](ETAPA_2_infraestructura.md) · [3](ETAPA_3_macro.md) · [4](ETAPA_4_comercio.md) · [5](ETAPA_5_regionales.md) · [6](ETAPA_6_monetaria.md) · [7](ETAPA_7_herramientas.md) |

**Regenerar el inventario y el informe de calidad** después de actualizar la base: `python generar_informes.py`.

## Cobertura

| Módulo | Secciones | Paneles | Indicadores |
|---|---|---|---|
| Macroeconomía | 10 | 39 | 199 |
| Comercio exterior | 7 | 24 | 67 |
| Economías regionales | 12 (7 del observatorio + 5 de contexto territorial) | 16 fijos + paneles por cadena | 36 + observatorio |
| Economía monetaria | 9 | 38 | 126 |

También forman parte de la plataforma:

- **Monitor general:** 29 tarjetas.
- **Explorador:** las 35.113 series, con 17 transformaciones.
- **7 herramientas:** calculadoras de inflación, salario real y tasa real; plazo fijo vs. inflación; comparadores de costos y de series; constructor de indicadores.
- **Fuentes y calidad.**

**Estado de la base** (08/12/2026): 35.113 series y 10.463.760 observaciones.

| Estado | Series |
|---|---:|
| Vigentes | 13.552 |
| Rezagadas | 417 |
| Históricas | 21.144 (20.181 de Datos Argentina, congelada en 2019) |

## Etapa 8: calidad y pruebas

### Verificación de seguridad de credenciales

| Requisito | Resultado |
|---|---|
| `.env` excluido del control de versiones | Sí (`.gitignore`). |
| `.env.example` como plantilla sin credenciales | Sí: `INDEC_TOKEN=` está vacío. |
| El token no aparece en el frontend | Ni `portal/` ni `portal/static/` leen credenciales. El portal no hace llamadas autenticadas. |
| El token no aparece en logs | Se revisaron todos los archivos del proyecto, incluidos `datos/*.txt` y los CSV descargados. Solo está en `.env`. |
| El token no se incluye en documentación pública | Ningún documento lo contiene. |
| Consultas autenticadas solo desde el backend o los scripts | Solo `descargar_series.py`, con la cabecera `Authorization: Bearer`. Los `log()` nunca incluyen el token ni la cabecera. |
| Exposición previa | El token estuvo escrito en `.env.example` durante la configuración inicial. **Se recomienda rotarlo** en el portal de INDEC y guardar el nuevo solo en `.env`. |

Estas comprobaciones quedaron automatizadas en `tests/test_seguridad.py`. Esa prueba nunca imprime el token: solo informa nombres de archivo.

### Pruebas

`python -m unittest discover -s tests -t .` → **76 pruebas, 76 OK** (53 originales + 23 del observatorio, su descarga y el Mercado Central).

| Archivo | Pruebas | Qué cubre |
|---|---:|---|
| `test_transformaciones.py` | 16 | Las operaciones del motor con datos sintéticos de control: sin división por cero, sin extrapolación, fechas mensuales mixtas, mes incompleto, Fisher, tasa acumulada |
| `test_herramientas.py` | 9 | Calculadoras: inflación (también hacia atrás y fuera de rango), salario real con referencia rezagada, tasa real, plazo fijo renovado, comparador de costos, resumen de series |
| `test_regional.py` | 5 | Parseo de códigos INDEC, grupos de edad, país = suma de provincias, horizonte 2040, pirámide = 100 % |
| `test_integridad.py` | 13 | Sobre la base real: IPC continuo sin huecos, sin observaciones duplicadas (clave primaria), IDs del catálogo existentes, paneles con series vigentes, clasificación completa, Datos Argentina solo histórico, sin fechas futuras fuera de proyecciones, los 117 paneles sin errores, módulos y monitor, herramientas, validación de parámetros (incluido un intento de operación no permitida y de código de provincia malicioso) |
| `test_seguridad.py` | 5 | Credenciales (ver arriba) |
| `test_planillas.py` | 5 | Lectura de las planillas del BCRA y del INDEC con tablas sintéticas: IDs por código, notas al pie, columnas de totales, trimestres romanos, celdas vacías |
| `test_observatorio.py` | 23 | Observatorio de cadenas: parsers OEDE, celdas confidenciales, aditividad, deflactación, cifras de control de tabaco, trazabilidad, todas las cadenas × 5 secciones, rentabilidad nunca calculada, descarga regional, Mercado Central |

### Nuevas verificaciones de calidad (`clasificacion.py`)

Se agregaron dos detecciones automáticas que se recalculan en cada reconstrucción. **No modifican datos.**

- **`valor_cero`:** cotizaciones vigentes cuyo último dato vale 0. Detectó oro, plata y ARS en las cotizaciones del BCRA, con 39 ceros en 60 días.
- **`tasa_acumulada`:** series rotuladas como tasa cuyos valores son porcentajes acumulados. Detectó las 3 tasas judiciales del BCRA.

La auditoría pasó de 56 a 62 hallazgos. Para esto se volvió a correr solo la clasificación (6 s), sin re-descargar ni reconstruir la base.

### Recorrido final

Se recorrieron en el navegador las 41 vistas del portal: monitor, explorador, fuentes, las 31 secciones de los 4 módulos y las 7 herramientas. No hubo desbordes horizontales, textos de error ni errores de consola. Se verificaron los gráficos, la ausencia de desbordes y de textos de error, y la consola.

## Ampliación posterior: tipo de cambio real y PBI trimestral

Se incorporaron dos de los indicadores faltantes de prioridad alta, ambos de fuente oficial y sin token:

| Indicador | Fuente | Series | Dónde se ve |
|---|---|---|---|
| Tipo de cambio real multilateral y bilaterales | BCRA, `ITCRMSerie.xlsx` | 15 diarias desde 1997 (`bcra:itcrm`, `bcra:itcrb_<socio>`) | Comercio → Competitividad (3 paneles), resumen de Comercio, monitor general |
| PBI trimestral, oferta y demanda, sectores, inversión, precios implícitos | INDEC, informe de avance del nivel de actividad | 204 trimestrales desde 2004 (`indec:cn:...`), incluidas las desestacionalizadas | Macroeconomía → Actividad (6 paneles), resumen de Macro, monitor general |

- **Descarga:** `python descargar_series.py --fuentes planillas` guarda las planillas en `datos/planillas/` y registra la URL exacta en `_origen.json`. Para INDEC busca la publicación más reciente (`sh_oferta_demanda_MM_AA.xls`).
- **Lectura:** `planillas.py` tiene funciones puras con pruebas propias (`tests/test_planillas.py`). Los IDs se forman por código del Sistema de Cuentas Nacionales y texto sin notas al pie, nunca por posición de fila.
- **Tipos de variable:** las series a precios de 2004 se clasifican como `cantidad`, así el motor no permite deflactarlas ni dolarizarlas de nuevo.
- **Pruebas de integridad nuevas:** PBI original y desestacionalizado continuos desde 2004 sin trimestres faltantes; oferta global = demanda global en todos los trimestres; ITCRM diario desde 1997 y vigente.

## Ampliación posterior: Observatorio de Economías Regionales

El módulo Economías regionales se rediseñó como observatorio de cadenas productivas. Detalle en
[OBSERVATORIO_REGIONAL.md](OBSERVATORIO_REGIONAL.md).

- **Base aparte.** `datos/observatorio.sqlite`, armada por `construir_observatorio.py` desde los archivos oficiales de
  `datos/fuentes_regionales/`, con URL, fecha y SHA-256 de cada archivo. La base principal no se tocó.
- **Fuentes:** MECON (40 datasets sectoriales), estimaciones agrícolas, OEDE (empleo, remuneraciones y empresas por rama
  a 4 dígitos), INDEC (exportaciones por provincia de origen 2002–2025) e INV (microdatos vitivinícolas).
- **Módulo en 8 secciones:** resumen productivo, cadenas, producción, precios y costos, exportaciones, empleo y empresas,
  competitividad y rentabilidad, y contexto territorial (las secciones anteriores, sin cambios).
- **25 cadenas** con ficha y tablero; pilotos de tabaco, yerba mate y vitivinicultura. La rentabilidad no se calcula
  porque no hay costos oficiales; el IPC se usa solo para deflactar.

## Restricciones del proyecto: cumplimiento

| Restricción | Cómo se cumple |
|---|---|
| No usar datos falsos | Todos los paneles usan series de la base. Los faltantes se informan y no se sustituyen. Los datos sintéticos solo se usan en pruebas unitarias. |
| No borrar series históricas | Las 20.181 series de Datos Argentina y las 21.144 históricas siguen en la base y en el explorador. |
| No descargar de nuevo sin necesidad | Las agregaciones nuevas (subrubro, GCE, horizonte de proyecciones) se calcularon desde los CSV ya bajados. |
| No migrar el stack | Python + FastAPI + SQLite + JS sin frameworks + ECharts, como al inicio. |
| No cargar la base en el navegador | Paneles, transformaciones y herramientas se calculan en el backend; el navegador recibe solo el resultado. |
| No duplicar observaciones | Clave primaria (serie, fecha). Las transformaciones no se guardan como series. |
| IDs estables / IPC continuo | Los IDs se forman a partir de códigos. El IPC va de 12/2016 a 10/2026 (119 meses), verificado por prueba. |
| Scripts compatibles | `descargar_series.py` y `construir_base.py` mantienen sus argumentos. `clasificacion.py` y `generar_informes.py` se pueden correr solos. |
| Prioridad de fuentes | INDEC y BCRA primero. ArgentinaDatos solo para lo que no publica el BCRA (MEP, CCL, blue, riesgo país), marcado como no oficial. Datos Argentina solo como histórico. |

## Archivos

### Nuevos

**Código y pruebas**

- `planillas.py`
- `portal/catalogo.py`, `portal/regional.py`, `portal/herramientas.py`
- `portal/static/herramientas.js`
- `clasificacion.py`, `generar_informes.py`
- `tests/__init__.py`
- `tests/test_transformaciones.py`, `tests/test_regional.py`, `tests/test_herramientas.py`, `tests/test_integridad.py`, `tests/test_seguridad.py`, `tests/test_planillas.py`

**Documentación**

- `docs/ETAPA_1` … `ETAPA_7`
- `docs/ENTREGA_FINAL.md`, `docs/FORMULAS.md`, `docs/FUENTES_RECOMENDADAS.md`
- `docs/INVENTARIO_COBERTURA.md`, `docs/INFORME_CALIDAD.md`

### Modificados

- `construir_base.py`: clasificación al final; agregaciones por subrubro y GCE; horizonte de las proyecciones.
- `portal/app.py`: API de módulos, paneles, clasificación, calidad, transformaciones y herramientas; cabecera `no-cache`.
- `portal/transformaciones.py`: motor ampliado.
- `portal/static/index.html`, `app.js` y `estilos.css`: barra lateral, módulos, paneles y herramientas.
- `README.md`.
- `.env.example`: vaciado.

### Compatibilidad

- `descargar_series.py`: mantiene sus argumentos (`--fuentes`, `--max-horas`, `--forzar`) y su salida en `datos/<fuente>/`.
- `.gitignore`: ya excluía `.env` y `datos/`.
