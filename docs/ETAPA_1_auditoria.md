# Etapa 1: auditoría del estado actual

Fecha de corte: 08/12/2026. Base: `datos/portal.sqlite`, con 34.752 series y 10,2 millones de observaciones.

## 1. Inventario de cobertura por fuente

Una serie es **vigente** si tiene datos recientes según su frecuencia. Es **rezagada** si su último dato tiene menos de 2 años y **histórica** si es anterior.

| Fuente | Vigentes | Rezagadas | Históricas | Uso en la plataforma |
|---|---:|---:|---:|---|
| INDEC (API con token) | 8.989 | 171 | 213 | Fuente primaria: precios, actividad, empleo, comercio, población |
| BCRA (monetarias v4) | 3.351 | 270 | 197 | Fuente primaria: agregados, tasas, crédito, depósitos, reservas |
| BCRA cambiario | 39 | 0 | 4 | Tipos de cambio oficiales |
| ArgentinaDatos | 19 | 0 | 2 | Fuente no oficial: dólares paralelos, riesgo país |
| Banco Mundial | 492 | 0 | 824 | Comparación internacional (anual) |
| Datos Argentina | 0 | 0 | 20.181 | **Repositorio histórico**, congelado en 2019-06; no se usa para indicadores actuales |

Las 2.266 series de proyecciones de población de INDEC (2022–2040) se marcan como `proyectado`. No son observaciones.

## 2. Cobertura por módulo

| Módulo | Series | Vigentes | Subcategorías con datos vigentes |
|---|---:|---:|---|
| Macroeconomía | 21.390 | 6.633 | actividad (506), inflación (1.870), costos/mayoristas (3.572), observatorio de precios (129), salarios (26), pobreza y canastas (29), empleo (9), internacional (492) |
| Comercio exterior | 4.326 | 584 | exportaciones (12), importaciones (16), socios por país (556); históricas (3.396, Datos Argentina) |
| Economías regionales | 2.266 | 2.266 | demografía (provincia × sexo × edad 2022–2040; departamento × sexo 2022–2035) |
| Economía monetaria | 5.675 | 3.407 | cambiario (57), reservas (4), agregados (183), tasas (747), crédito (1.581), depósitos (801), REM (1), tasas judiciales (3) |
| Sin clasificar | 1.095 | 0 | Datos Argentina "Sin tema" |

## 3. Indicadores prioritarios sin serie vigente

Estos indicadores **no se muestran** y no se reemplazan con datos sustitutos. La lista mantenida está en `portal/catalogo.py` → `FALTANTES` y se ve en Fuentes → Calidad.

| Módulo | Indicador | Situación | Fuente recomendada |
|---|---|---|---|
| Macro | PBI trimestral y demanda (consumo, inversión) | Solo Datos Argentina (2018) y Banco Mundial anual | INDEC, Cuentas Nacionales (XLS trimestral) |
| Macro | Resultado fiscal del SPN | Solo hasta 2018 | Secretaría de Hacienda (base caja); Presupuesto Abierto (API con token) |
| Macro | Recaudación tributaria | Solo hasta 2018 | ARCA (ex AFIP), XLS mensual |
| Macro | RIPTE | Solo hasta 2015 | Secretaría de Seguridad Social |
| Comercio | Tipo de cambio real multilateral | Solo hasta 2018 | BCRA, ITCRMSerie.xlsx (diario) |
| Comercio | Precios y cantidades / términos del intercambio | Solo hasta 2018 | INDEC (XLS trimestral) |
| Comercio | Comercio por NCM y por provincia de origen | No disponible en la API | INDEC (microdatos), UN Comtrade (API con clave) |
| Regional | PBG, empleo y salarios provinciales | Sin fuente | Direcciones provinciales de estadística; SIPA por provincia |
| Regional | Coparticipación | Sin fuente | Dirección Nacional de Asuntos Provinciales |
| Regional | Producción regional (tabaco, yerba, azúcar, vino) | Solo el IPI incluye algunos productos | INYM, INV, Ministerio de Agricultura |
| Regional | Desocupación y pobreza por aglomerado | La API solo trae el total de 31 aglomerados | Informes EPH por aglomerado (XLS) |
| Monetaria | REM completo | Solo la mediana de inflación a 12 meses (bcra:29) | BCRA, planilla REM mensual |
| Monetaria | Tasa de política monetaria | bcra:160 se discontinuó el 10/07/2025 | Usar TAMAR/BAIBAR (vigentes) |

## 4. Informe de calidad

La auditoría es automática (`clasificacion.py`, tabla `calidad`). Se recalcula en cada `construir_base.py`. Ningún valor observado se corrige.

| Severidad | Tipo | Cantidad | Detalle |
|---|---|---:|---|
| Alta | Escala | 1 | `bcra:1271` (Efectivo en entidades, categoría Préstamos por línea) vale **1.000 veces** `bcra:18` en la misma fecha y declara la misma unidad ("En millones de ARS"). La escala real probablemente sea miles. Hay que consultarlo con BCRA antes de usarla. |
| Alta | Fuente congelada | 1 | Datos Argentina: sus 20.181 series terminan en 2019-06 o antes. `apis.datos.gob.ar` responde con error 521. |
| Media | Discontinuadas | 4 grupos | 197 series de BCRA, 213 de INDEC, 4 de BCRA cambiario y 2 de ArgentinaDatos dejaron de actualizarse aunque la fuente sigue publicando. |
| Media | Título ambiguo | 40 | Grupos de títulos duplicados (sobre todo datos fiscales provinciales de Datos Argentina: la jurisdicción solo figura en la descripción). |
| Info | Fechas futuras | 10 | Valores publicados por anticipado: bandas cambiarias, CER, UVA, UVI, ICL y tasas judiciales. Se marcan `programado`. |

Validaciones de integridad ya resueltas en la construcción de la base:

- Se descartan fechas posteriores a hoy + 6 años (había fechas como 2118 en Datos Argentina).
- Las series de INDEC se identifican por **código** (`codigo` / `codigo_apertura`), no por texto. Así el IPC es continuo de 2017 a 2026, aunque INDEC cambie mayúsculas o acentos entre publicaciones.
- La unidad faltante del EMAE se infiere del título.

## 5. Comercio exterior: estructura disponible

- **Exportaciones:** rubro (7) × subrubro (50) × país (226), mensual desde 1986, en valor FOB y peso neto.
- **Importaciones:** uso económico (8) × grandes categorías económicas (20) × país, en valor CIF.
- Hoy la base agrega total, rubro y país. Los CSV crudos (`datos/indec_api`) permiten cruces adicionales en la Etapa 4 sin volver a descargar.

## 6. Seguridad de credenciales

- El token de INDEC se lee solo desde `.env` o desde la variable de entorno `INDEC_TOKEN`, y solo en `descargar_series.py`, que corre en el backend.
- `.env.example` es una plantilla vacía y `.gitignore` excluye `.env` y `datos/`.
- El token no aparece en el frontend, en los logs, en la base ni en la documentación. El portal no hace llamadas autenticadas.
- **El token estuvo escrito temporalmente en `.env.example`.** Ese archivo es una plantilla que suele compartirse. Por precaución, conviene **rotarlo** en el portal de INDEC y guardar el nuevo solo en `.env`.
