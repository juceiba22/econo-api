# Informe de calidad de datos

Generado el 14/12/2026 con `generar_informes.py`.

La base tiene **35.113 series** y **10.463.760 observaciones**.

## Vigencia por fuente

Vigente: último dato dentro del plazo esperado para su frecuencia (medido desde el fin del período). Rezagada: fuera de plazo pero con menos de 2 años. Histórica: más de 2 años sin datos o discontinuada.

| Fuente | Vigentes | Rezagadas | Históricas | Total | Último dato |
|---|---|---|---|---|---|
| Datos Argentina | 0 | 0 | 20.181 | 20.181 | 01/06/2019 |
| INDEC | 9.352 | 148 | 219 | 9.719 | 01/10/2026 |
| BCRA | 3.367 | 269 | 197 | 3.833 | 09/12/2026 |
| Banco Mundial | 775 | 0 | 541 | 1.316 | 01/01/2025 |
| BCRA Cambiario | 39 | 0 | 4 | 43 | 04/12/2026 |
| ArgentinaDatos | 19 | 0 | 2 | 21 | 09/12/2026 |

## Vigencia por módulo

| Módulo | Vigentes | Rezagadas | Históricas |
|---|---|---|---|
| Comercio exterior | 742 | 142 | 3.584 |
| Macroeconomía | 7.121 | 6 | 14.467 |
| Economía monetaria | 3.423 | 269 | 1.998 |
| Economías regionales | 2.266 | 0 | 0 |
| (sin clasificar) | 0 | 0 | 1.095 |

## Verificaciones automáticas

Se ejecutan con `python -m unittest discover -s tests -t .`.

| Verificación | Resultado |
|---|---|
| IPC nacional continuo de 12/2016 a 10/2026 (119 meses, sin huecos) | OK |
| Sin observaciones duplicadas (clave primaria serie + fecha) | OK |
| Todos los IDs usados por los paneles existen en la base | OK |
| Todas las series tienen clasificación | OK |
| Datos Argentina solo como histórico (ninguna serie marcada vigente) | OK |
| Los 117 paneles responden sin series vacías ni errores | OK |

## Hallazgos de calidad

Detectados en cada reconstrucción por `clasificacion.py`. **Ningún valor se corrige automáticamente**: se registran, se excluyen de los paneles cuando corresponde y se informan.

- **escala** (alta) `bcra:1271`: 'Efectivo en entidades financieras': bcra:1271 vale 1000 veces bcra:18 en la misma fecha, aunque ambas declaran 'En millones de ARS'. Lo más probable es que la escala real de bcra:1271 sea 1000 veces menor a la declarada (p. ej. miles en vez de millones). *Estado: detectado: no se corrige sin verificar con la fuente.*
- **fuente_congelada** (alta): Datos Argentina: sus 20,181 series terminan como máximo en 2019-06-01. Se conservan como repositorio histórico y no se usan para indicadores actuales. *Estado: mitigado: prioridad a INDEC/BCRA; reactivar cuando vuelva la API.*
- **valor_cero** (alta) `bcrafx:ARS`: 'Peso (ARS) – cotización en pesos': el último dato (2026-12-04) vale 0 y hay 39 ceros en los últimos 60 días. Es una cotización sin precio informado, no un valor real: se excluye de rankings y cálculos. *Estado: excluida de los paneles; serie sin modificar.*
- **valor_cero** (alta) `bcrafx:XAG`: 'Plata - Onza Troy (XAG) – cotización en pesos': el último dato (2026-12-04) vale 0 y hay 39 ceros en los últimos 60 días. Es una cotización sin precio informado, no un valor real: se excluye de rankings y cálculos. *Estado: excluida de los paneles; serie sin modificar.*
- **valor_cero** (alta) `bcrafx:XAU`: 'Oro Fino (1 Onza) (XAU) – cotización en pesos': el último dato (2026-12-04) vale 0 y hay 39 ceros en los últimos 60 días. Es una cotización sin precio informado, no un valor real: se excluye de rankings y cálculos. *Estado: excluida de los paneles; serie sin modificar.*
- **discontinuada** (media): ArgentinaDatos: 2 series sin datos en los últimos 2 años aunque la fuente sigue publicando (series discontinuadas o reemplazadas). *Estado: marcadas como 'historica'.*
- **discontinuada** (media): BCRA: 197 series sin datos en los últimos 2 años aunque la fuente sigue publicando (series discontinuadas o reemplazadas). *Estado: marcadas como 'historica'.*
- **discontinuada** (media): BCRA Cambiario: 4 series sin datos en los últimos 2 años aunque la fuente sigue publicando (series discontinuadas o reemplazadas). *Estado: marcadas como 'historica'.*
- **discontinuada** (media): INDEC: 219 series sin datos en los últimos 2 años aunque la fuente sigue publicando (series discontinuadas o reemplazadas). *Estado: marcadas como 'historica'.*
- **tasa_acumulada** (media) `bcra:1197`: 'Tasa de Intereses Moratorios (TIM)  CCC, art. 768(c)': el último valor es 176.248 %, un porcentaje acumulado compuesto desde el inicio de la serie y no una tasa anual. Interés entre dos fechas: (100 + A_fin) / (100 + A_inicio) − 1. *Estado: el portal muestra el rendimiento de 12 meses (operación tasa12).*
- **tasa_acumulada** (media) `bcra:1198`: 'Tasa pasiva Ley 27.802, art. 55(a)': el último valor es 99.837 %, un porcentaje acumulado compuesto desde el inicio de la serie y no una tasa anual. Interés entre dos fechas: (100 + A_fin) / (100 + A_inicio) − 1. *Estado: el portal muestra el rendimiento de 12 meses (operación tasa12).*
- **tasa_acumulada** (media) `bcra:43`: 'Tasa de interés Comunicado P 14.290 (Uso de justicia)': el último valor es 28.227 %, un porcentaje acumulado compuesto desde el inicio de la serie y no una tasa anual. Interés entre dos fechas: (100 + A_fin) / (100 + A_inicio) − 1. *Estado: el portal muestra el rendimiento de 12 meses (operación tasa12).*
- **fecha_futura** (info) `adat:uva`: 1 observaciones posteriores a 2026-12-08 (hasta 2026-12-09). Para ArgentinaDatos corresponde a valores publicados por anticipado (bandas, coeficientes, tasas reguladas): se marcan 'programado'. *Estado: clasificado como programado.*
- **fecha_futura** (info) `bcra:1187`: 16 observaciones posteriores a 2026-12-08 (hasta 2026-12-31). Para BCRA corresponde a valores publicados por anticipado (bandas, coeficientes, tasas reguladas): se marcan 'programado'. *Estado: clasificado como programado.*
- **fecha_futura** (info) `bcra:1188`: 16 observaciones posteriores a 2026-12-08 (hasta 2026-12-31). Para BCRA corresponde a valores publicados por anticipado (bandas, coeficientes, tasas reguladas): se marcan 'programado'. *Estado: clasificado como programado.*
- **fecha_futura** (info) `bcra:1197`: 1 observaciones posteriores a 2026-12-08 (hasta 2026-12-09). Para BCRA corresponde a valores publicados por anticipado (bandas, coeficientes, tasas reguladas): se marcan 'programado'. *Estado: clasificado como programado.*
- **fecha_futura** (info) `bcra:1198`: 1 observaciones posteriores a 2026-12-08 (hasta 2026-12-09). Para BCRA corresponde a valores publicados por anticipado (bandas, coeficientes, tasas reguladas): se marcan 'programado'. *Estado: clasificado como programado.*
- **fecha_futura** (info) `bcra:30`: 7 observaciones posteriores a 2026-12-08 (hasta 2026-12-15). Para BCRA corresponde a valores publicados por anticipado (bandas, coeficientes, tasas reguladas): se marcan 'programado'. *Estado: clasificado como programado.*
- **fecha_futura** (info) `bcra:31`: 7 observaciones posteriores a 2026-12-08 (hasta 2026-12-15). Para BCRA corresponde a valores publicados por anticipado (bandas, coeficientes, tasas reguladas): se marcan 'programado'. *Estado: clasificado como programado.*
- **fecha_futura** (info) `bcra:32`: 11 observaciones posteriores a 2026-12-08 (hasta 2026-12-19). Para BCRA corresponde a valores publicados por anticipado (bandas, coeficientes, tasas reguladas): se marcan 'programado'. *Estado: clasificado como programado.*
- **fecha_futura** (info) `bcra:40`: 8 observaciones posteriores a 2026-12-08 (hasta 2026-12-16). Para BCRA corresponde a valores publicados por anticipado (bandas, coeficientes, tasas reguladas): se marcan 'programado'. *Estado: clasificado como programado.*
- **fecha_futura** (info) `bcra:43`: 1 observaciones posteriores a 2026-12-08 (hasta 2026-12-09). Para BCRA corresponde a valores publicados por anticipado (bandas, coeficientes, tasas reguladas): se marcan 'programado'. *Estado: clasificado como programado.*
- **titulo_ambiguo** (media): 40 títulos repetidos dentro de una misma fuente (sobre todo Datos Argentina y BCRA). El portal muestra la descripción y el ID junto al título.

## Indicadores prioritarios sin fuente vigente

| Módulo | Indicador | Situación y fuente recomendada |
|---|---|---|
| Macroeconomía | Resultado fiscal, ingresos y gasto del Sector Público Nacional | Solo Datos Argentina hasta 2018. Fuente: Secretaría de Hacienda (base caja) y Presupuesto Abierto (API con token). |
| Macroeconomía | Recaudación tributaria | Solo hasta 2018. Fuente: ARCA (ex AFIP), informes mensuales en XLS. |
| Macroeconomía | RIPTE | Solo hasta 2015. Fuente: Secretaría de Seguridad Social (XLS mensual). |
| Comercio exterior | Índices de precios y cantidades del comercio exterior / términos del intercambio | Solo hasta 2018. Fuente: INDEC (XLS trimestral). |
| Comercio exterior | Comercio por posición arancelaria (NCM) y por provincia de origen | La API de INDEC trae rubro × 50 subrubros × país. NCM: INDEC (base de microdatos) o UN Comtrade (API con clave). |
| Economías regionales | Producto Bruto Geográfico | Sin fuente integrada: lo publican las direcciones provinciales de estadística, con formatos distintos y rezago. El empleo y las remuneraciones por provincia y rama (OEDE) ya están en el observatorio de cadenas. |
| Economías regionales | Coparticipación y transferencias a provincias | Sin fuente integrada. Fuente: Dirección Nacional de Asuntos Provinciales (XLS diario/mensual). |
| Economías regionales | Costos de producción y márgenes por cadena | Sin series oficiales, salvo el índice de costo del pollo parrillero (Agricultura). No se sustituyen con el IPC. |
| Economías regionales | Desocupación y pobreza por aglomerado urbano | La API de INDEC solo trae el total de 31 aglomerados. Fuente: informes EPH por aglomerado (XLS). |
| Economía monetaria | REM completo (tipo de cambio, tasas, PBI esperados) | Solo la mediana de inflación 12m (bcra:29). Fuente: BCRA, planilla REM mensual. |
| Economía monetaria | Tasa de política monetaria vigente | bcra:160 se discontinuó el 10/07/2025 al cambiar el esquema; usar tasas de mercado (TAMAR, BAIBAR). |
