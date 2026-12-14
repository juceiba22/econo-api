# Etapa 7: herramientas de consulta

Hay una vista nueva, **Calculadoras y comparadores** (`#herramientas/<id>`), en el grupo "Herramientas" del menú lateral.

- **Parámetros en la URL:** cada herramienta guarda sus parámetros en la dirección. Un resultado se puede compartir o volver a abrir; por ejemplo, `#herramientas/inflacion?monto=100000&desde=2020-01&hasta=2026-10`.
- **Cálculos en el backend:** se hacen en `portal/herramientas.py`, con funciones puras probadas con datos sintéticos, y se exponen en `/api/herramientas/*`.
- **Carga liviana:** el navegador recibe solo el resultado, nunca la base.

## Herramientas

| Herramienta | Qué calcula | Fórmula | Datos |
|---|---|---|---|
| Calculadora de inflación | Actualiza un monto entre dos meses (también hacia atrás). Da inflación del período y anual equivalente, con el camino mes a mes. | monto × IPC_destino / IPC_origen; anual = factor^(12/meses) − 1 | IPC nacional INDEC, dic-2016 a último mes |
| Salario real | Variación nominal y real de un salario, salario necesario para empatar la inflación, salario final a precios del mes inicial. Lo compara con el índice de salarios del sector elegido (total, privado registrado, público, no registrado). | real = (1 + nominal) / (1 + π) − 1 | IPC + índice de salarios INDEC. Si el índice tiene rezago, la referencia usa su último mes y lo aclara. |
| Tasa real | TEA, rendimiento e inflación del plazo, tasa real del período y anual, TNA que empata la inflación | TEA = (1 + TNA·d/365)^(365/d) − 1; π_d = (1 + π)^(d/365) − 1 | Inflación esperada: la ingresa el usuario o, por defecto, la mediana del REM (BCRA) |
| Plazo fijo vs. inflación | Simula un plazo fijo renovado cada mes con la TNA promedio del mes. Lo compara con la inflación y con comprar dólar mayorista, MEP o blue el primer día y vender el último. | Π (1 + TNA_m · días_m / 365) | BCRA: tasa a 30 días, plazo fijo total o de personas humanas. Sin impuestos ni comisiones. |
| Comparador de costos | Expresa un costo en pesos constantes, dólar mayorista, MEP, blue y UVA en dos fechas. Da el equivalente en la fecha final y, si se informa el costo final, si se encareció o abarató en cada unidad. | unidades = costo / cotización; equivalente = unidades × cotización final | Cotización diaria: último dato en o antes de la fecha (hasta 10 días), sin extrapolar |
| Comparador de series | Hasta 6 series cualesquiera desde una fecha común, en base 100, nivel o variación interanual. Tabla con variación, tasa anual equivalente, máximo y mínimo. | Base 100 = x / x_inicial × 100 | Buscador sobre las 34.894 series |
| Constructor de indicadores | Serie A (transformación) ⊕ serie B (transformación). | Transformaciones: nivel, var., i.a., acumulada, media móvil, suma 12 meses, a pesos constantes, en dólares, agregado mensual. Operaciones: cociente, participación, diferencia, brecha, tasa real (Fisher). | **Lista cerrada de operaciones:** no se evalúan fórmulas ni código escritos por el usuario |

## Validaciones y manejo de errores

- **Parámetros validados en el servidor:** formato de mes y fecha, montos positivos, plazo de 1 a 3.650 días, operaciones y series de tasa solo de listas fijas.
- **Errores explicados:** si falta un dato o la fecha está fuera de rango, se responde con un mensaje y no con un error de red. Por ejemplo: "No hay IPC para el mes inicial (2010-01). Disponible de 2016-12 a 2026-10".
- **IPC que no llega a la fecha final:** el comparador de costos usa el último mes con IPC y lo avisa.

## Ejemplos verificados (datos de la base)

- **Inflación:** $100.000 de enero de 2020 equivalen a $4.411.530 en octubre de 2026 (+4.311 %, 75,2 % anual).
- **Tasa real:** una TNA de 24,75 % a 30 días equivale a una TEA de 27,76 %. Con el REM (23,5 %), la tasa real anual es 3,45 % y la TNA que empata la inflación es 21,29 %.
- **Plazo fijo:** renovado de enero de 2024 a octubre de 2026, rinde +186,2 % nominal contra una inflación de +261,9 %, es decir −20,9 % real. Comprar dólar mayorista en el mismo período da −47,6 % real.

## Otros cambios

- **Desborde horizontal:** el contenido principal se ajusta a su columna (`main` con `width: 100%`). Antes, una tabla ancha podía ensanchar toda la página.
- **Versiones viejas en el navegador:** la página y sus scripts se sirven con `Cache-Control: no-cache` (se revalidan con ETag). Así, tras una actualización, el navegador no sigue mostrando versiones anteriores.

## Pruebas

- `tests/test_herramientas.py` (nuevo, 9 pruebas):
  - actualización por inflación (también hacia atrás) y fuera de rango;
  - salario real y referencia con rezago;
  - tasa real;
  - plazo fijo renovado con dólar alternativo y mes faltante;
  - valor en fecha sin extrapolar;
  - comparador de costos;
  - resumen de serie.
- **Suite completa:** 30 de 30 OK.
- **Navegador:**
  - Las 7 herramientas con parámetros reales.
  - En el comparador, el flujo completo: buscar, elegir dos series, comparar, y la URL se actualiza.
  - Sin desbordes horizontales en herramientas, módulos ni explorador, y sin errores de consola nuevos.

## Limitaciones

- **IPC desde diciembre de 2016:** no se encadenan series anteriores, para evitar mezclar el IPC 2007–2015, cuestionado. Para fechas previas la calculadora lo informa.
- **Plazo fijo:** no incluye impuestos, comisiones ni la diferencia entre la tasa promedio del sistema y la de cada banco.
- **Comparador de costos:** usa la cotización de venta. La UVA se toma del BCRA.
