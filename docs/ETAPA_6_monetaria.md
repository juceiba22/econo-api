# Etapa 6: módulo de Economía monetaria

## Datos

Se usaron series que ya estaban en la base, sin descargar nada nuevo:

- **BCRA:** Principales Variables, Series.xlsm, Informe Monetario Diario, Activos y pasivos del BCRA y Cotizaciones.
- **ArgentinaDatos** (fuente no oficial, se aclara en cada panel): MEP, CCL, blue y riesgo país.

Antes de usarlos, se comprobó que los IDs de los paneles existen y están **vigentes**.

## Herramientas nuevas del motor de transformaciones

| Operación | Fórmula | Uso |
|---|---|---|
| `mensual` | De diaria a mensual. Flujos y variaciones en moneda: **suma** del mes. Stocks: **último dato**. Tasas, cotizaciones e índices: **promedio**. Si el último dato cae antes del día 25, ese mes está incompleto y **no se suma**. | Compras de divisas, factores de la base monetaria |
| `fisher` | ((1 + i/100) / (1 + π/100) − 1) × 100 | Tasa real esperada (TEA contra inflación esperada del REM) |
| `tasa12` | ((100 + A_t) / (100 + A_hace un año) − 1) × 100 | Tasas de uso judicial |

Otros cambios:

- **Fechas mensuales:** el BCRA fecha sus series mensuales a fin de mes; INDEC, a inicio de mes. Al combinar dos series, ahora ambas se llevan al día 1 del mes. Antes, REM e IPC no se cruzaban.
- **Operaciones en cadena en los paneles:** `pre` acepta cualquier operación. Por ejemplo, `pre: real` + `op: ia` da la variación interanual a pesos constantes.
- **Frecuencia y último dato:** los paneles informan la frecuencia y el último dato **de la serie transformada**. Por ejemplo, "Mensual · 11/2026", y no el dato diario crudo.
- **Rankings con operación:** cada barra puede ser la última variación interanual de una serie diaria, como las monedas.

## Hallazgos sobre las fuentes

- **Tasas de uso judicial** (bcra:43, 1197, 1198):
  - El BCRA no las publica como tasa anual, sino como **porcentaje acumulado compuesto** desde 1991 o 1993 (por ejemplo, 28.227 %).
  - Se muestra el acumulado tal como viene y, además, el rendimiento de 12 meses calculado. Valores a dic-2026:
    - Tasa pasiva: 21,1 %.
    - Intereses moratorios: 36,2 %.
    - Ley 27.802: 25,7 %.
- **Oro (bcrafx:XAU):** los últimos datos de la cotización del BCRA valen 0, un error de la fuente. Se excluyó del ranking de monedas y la serie no se modificó.
- **Tasa de política monetaria (bcra:160):** discontinuada el 10/07/2025 (ya figura en la lista de faltantes). Se usan tasas de mercado: TAMAR, BADLAR y BAIBAR.

## Secciones

| Sección | Paneles |
|---|---|
| Resumen | 14 tarjetas; cotizaciones del dólar; reservas |
| Mercado cambiario | Mayorista con **bandas cambiarias**; mayorista, minorista, MEP, CCL y blue; brecha contra el mayorista; dólar contra IPC (var. i.a.); ranking de 11 monedas por variación i.a.; riesgo país |
| Reservas | Reservas brutas; **compras netas de divisas por mes**; variación de reservas por factor (compras, organismos internacionales, sector público, efectivo mínimo); tipo de cambio implícito (base / reservas) contra mayorista |
| Agregados monetarios | Base, M2 y M3 a pesos constantes; variación real i.a. (base, M2 privado, M3); componentes de la base; base en dólares; factores de explicación de la base por mes |
| Tasas de interés | TAMAR, BADLAR, BAIBAR y plazo fijo 30 días; tasas activas (adelantos, personales, tarjetas, hipotecarios UVA); **tasa real ex ante** (Fisher contra REM); TEA contra inflación esperada y observada; liquidez bancaria |
| Crédito | Préstamos privados a pesos constantes; variación real i.a. por línea; líneas a pesos constantes; préstamos en dólares; préstamos en % de depósitos |
| Depósitos | Total, a la vista y a plazo a pesos constantes; variación real i.a.; por tipo de cuenta; depósitos en dólares; tasas de plazo fijo (pesos, personas humanas, UVA, dólares) |
| Expectativas (REM) | Inflación esperada contra observada; tasa real ex ante |
| Tasas judiciales y de ajuste | Rendimiento de 12 meses y acumulado de las tasas judiciales; CER, UVA, UVI e ICL; índices de ajuste contra IPC (var. i.a.) |

## Validaciones (datos de la base)

- **Brecha:** se calcula contra el mayorista del mismo día. El 04/12/2026, MEP 2,7 %, CCL 8,1 % y blue 2,8 %.
- **Compras netas:** noviembre de 2026, USD 518 M. Diciembre se omite porque solo tiene un dato.
- **Tasa real ex ante (noviembre de 2026):** TAMAR 2,5 % y BADLAR 1,1 %, contra un REM de 23,5 %.
- **Índices de ajuste:** CER y UVA en 12 meses dan 33,2 % y 33,4 %, coherentes con el IPC interanual (33,1 %, con el rezago propio del CER).
- **Préstamos sobre depósitos en pesos:** 59,6 %.

## Limitaciones

- **REM:** solo está la mediana de inflación a 12 meses; el resto del REM no está integrado.
- **Tipo de cambio real multilateral:** no está integrado (ver faltantes).
- **Rezago de los paneles a pesos constantes:** llegan hasta el último IPC publicado (octubre de 2026), aunque el dato nominal sea más reciente.
- **Tipo de cambio implícito (base / reservas):** es un indicador de respaldo, no de equilibrio. Las reservas son brutas: no hay serie vigente de reservas netas.

## Pruebas

- **Unitarias:** 3 nuevas (agregado mensual con mes incompleto, Fisher con distintas convenciones de fecha, tasa acumulada). Suite: **21 de 21 OK**.
- **Backend:** las 9 secciones responden sin errores; ninguna serie vacía.
- **Navegador:** se recorrieron las 9 secciones sin errores de consola. Corregido durante la prueba: el pie de los paneles mensuales mostraba el mes del dato diario crudo.
