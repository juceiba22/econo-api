# Fórmulas y convenciones de cálculo

Todos los cálculos se hacen en el backend y sobre las series originales. **No se guardan series derivadas** ni se evalúa código escrito por el usuario. Notación:

- x_t: valor de la serie en t.
- π: inflación.
- IPC: IPC nacional nivel general de INDEC (`indec:ipc_nacional:587e3d0910ce`), base dic-2016 = 100.

## Convenciones generales

- **Nunca se extrapola.** Si falta el deflactor, el denominador o el valor de hace un año, ese punto se omite. Nunca se divide por cero.
- **Fechas mensuales.** INDEC fecha el mes el día 1; el BCRA, a fin de mes. Al combinar series mensuales, ambas se llevan al día 1.
- **Frecuencias distintas.** Al combinar una serie diaria con una mensual, la diaria se promedia por mes.
- **Valor diario "en una fecha".** Es el último dato publicado en o antes de esa fecha, con tolerancia de 7 días en las variaciones interanuales y de 10 días en las herramientas.
- **Tipo de variable.** Cada operación declara a qué tipos aplica (stock, flujo, tasa, índice, cotización…), para no producir resultados sin sentido como deflactar una tasa o acumular un stock.

## Motor de transformaciones (`portal/transformaciones.py`)

| Operación | Fórmula | Aplica a |
|---|---|---|
| `var` variación % | (x_t / x_{t−1} − 1) × 100 | niveles |
| `ia` variación % interanual | (x_t / x_{t−1 año} − 1) × 100 | niveles |
| `dif`, `dif_ia` | x_t − x_{t−1}; x_t − x_{t−1 año} | todas |
| `acum` acumulada en el año | Niveles: (x_t / x_{dic año anterior} − 1) × 100. Variaciones mensuales: (Π(1 + r_i/100) − 1) × 100 | niveles, variaciones |
| `base100` | x_t / x_base × 100 (base: la fecha elegida o la primera) | niveles |
| `mm` media móvil | Σ x_{t−n+1..t} / n | todas |
| `suma12` | Σ x_{t−11..t} (solo mensuales) | flujos, cantidades |
| `anualizar` | ((1 + r/100)^12 − 1) × 100 | variaciones mensuales |
| `real` pesos constantes | x_t × IPC_último / IPC_mes(t) | montos en pesos |
| `usd` | x_t / TC_t, con el dólar mayorista A3500 (`bcra:5`) del mismo día; en mensuales, el promedio del mes | montos en pesos |
| `ratio`, `share` | x_t / y_t; x_t / y_t × 100 | dos series |
| `resta` | x_t − y_t | dos series |
| `brecha` | (x_t / y_t − 1) × 100 | dos cotizaciones |
| `fisher` tasa real | ((1 + i_t/100) / (1 + π_t/100) − 1) × 100 | tasa e inflación |
| `per_capita` | x_t / población del año (Banco Mundial) | stocks y flujos |
| `mensual` | De diaria a mensual. **Suma** para flujos y variaciones en moneda (si el último dato del mes es anterior al día 25, el mes se descarta por incompleto). **Último dato** para stocks. **Promedio** para tasas, cotizaciones e índices. | series diarias |
| `tasa12` | ((100 + A_t) / (100 + A_{t−1 año}) − 1) × 100, para tasas publicadas como porcentaje acumulado (tasas judiciales del BCRA) | tasas acumuladas |

**En los paneles:**

- **Encadenar dos pasos:** `pre` y `op`. Por ejemplo, `pre: real` + `op: ia` da la variación interanual real.
- **Rankings con ventana de 12 meses:** suman los últimos 12 meses y comparan contra los 12 previos.
- **Salario real:** índice de salarios / IPC, en base enero 2017 = 100.
- **Tipo de cambio implícito:** base monetaria (millones de ARS) / reservas brutas (millones de USD).

## Demografía (`portal/regional.py`)

Los totales se suman por códigos INDEC (jurisdicción, sexo, edad, departamento).

- **Razón de dependencia:** (población 0–14 + 65 y más) / población 15–64 × 100.
- **Índice de envejecimiento:** población 65 y más / población 0–14 × 100.
- **% de 65 y más:** población 65 y más / población total × 100.
- **Crecimiento proyectado:** (P_hasta / P_desde − 1) × 100.
- **Pirámide:** población de cada grupo de edad y sexo / población total × 100.

## Herramientas (`portal/herramientas.py`)

| Herramienta | Fórmulas |
|---|---|
| Inflación | Monto final = monto × IPC_destino / IPC_origen. Anual equivalente = (factor^(12/meses) − 1) × 100 |
| Salario real | Variación real = (1 + v_nominal) / (1 + π) − 1. Salario necesario = salario_inicial × (1 + π). Salario final a precios iniciales = salario_final / (1 + π) |
| Tasa real | Tasa del período = TNA × d / 365. TEA = (1 + TNA·d/365)^(365/d) − 1. π del período = (1 + π_anual)^(d/365) − 1. Real = (1 + tasa) / (1 + π) − 1. TNA de equilibrio = π_período × 365 / d |
| Plazo fijo renovado | Factor = Π_m (1 + TNA_prom(m)/100 × días(m) / 365). Inflación = IPC_hasta / IPC_{mes previo al inicio} − 1. Dólar: venta del último día / venta del primero |
| Comparador de costos | Unidades = costo / cotización. Equivalente en B = unidades × cotización_B. Pesos constantes = costo × IPC_B / IPC_A |
| Comparador de series | Base 100 en la fecha inicial. Anual equivalente = ((x_fin / x_ini)^(1/años) − 1) × 100 (desde 1 año) |

## Vigencia de las series (`clasificacion.py`)

- **Días de atraso:** días desde el fin del período del último dato (por ejemplo, un dato mensual de octubre se mide desde el 31/10).
- **Vigente:** atraso dentro de la tolerancia de su frecuencia (diaria 30 días, semanal 45, quincenal 60, mensual 120, trimestral 270, semestral 450, anual 800).
- **Rezagada:** fuera de la tolerancia pero con 730 días o menos.
- **Histórica:** más de 730 días.
- **Proyecciones demográficas y valores programados:** bandas cambiarias, CER y UVA, entre otros, se publican por adelantado. Se marcan como tales y no como error.
