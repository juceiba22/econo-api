# Observatorio de Economías Regionales: informe de cobertura real de datos

Etapas 1 (investigación y descarga) y 2 (auditoría de disponibilidad) del rediseño del módulo. Relevamiento del 08/12/2026.

**Alcance.** Todo lo que figura acá se verificó abriendo el portal o el archivo. No se asumió ninguna API ni se inventaron endpoints.

Las cifras de registros, fechas y niveles territoriales salen de leer los archivos descargados.

En esta etapa no se modificó la base ni el portal. La implementación (Etapas 3 a 8) está en [OBSERVATORIO_REGIONAL.md](OBSERVATORIO_REGIONAL.md), que también registra las correcciones a este informe surgidas al cargar los archivos.

## 1. Resumen

| | |
|---|---|
| Fuentes relevadas | 24 portales u organismos |
| Fuentes con datos estructurados descargables | 10 (CSV, XLS/XLSX o ZIP) |
| Archivos descargados | 113, en `datos/fuentes_regionales/` (≈ 300 MB) |
| Registros perfilados | ≈ 1,3 millones: MECON 618.801 · OEDE departamental 280.140 · estimaciones agrícolas 160.499 · microdatos INV ≈ 200.000, más planillas OEDE e INDEC |
| Cadenas con cobertura buena (producción + precios o comercio + territorio, vigente) | 18 de las 24 pedidas |
| Cadenas con cobertura parcial | 5: té, olivicultura, apicultura, forestal y minería |
| Cadenas sin fuente estructurada específica | 1: frutos secos |

### Hallazgos principales

1. **La base transversal más completa es la del Ministerio de Economía (SSPMI).**
   - Son 40 CSV, uno por cadena o sector, en un formato largo homogéneo: sector, producto, indicador, unidad, fuente primaria, frecuencia, nivel territorial (país, provincia, departamento, ingenio, puerto), fecha y valor.
   - Se actualizaron el 16/11/2026 y llegan a 2026 en la mayoría de las cadenas.
   - Cubre las tres cadenas piloto y casi todas las pedidas.
2. **Las estimaciones agrícolas originales están en `datos.magyp.gob.ar`**, no en `datos.agroindustria.gob.ar`: ese dominio ya no resuelve DNS.
   - Es un CKAN con API pública (`/api/3/action/package_search`).
   - El CSV vigente es `estimaciones-agricolas-2026-03.csv`: 41 cultivos, por departamento, campañas 1969/70 a 2024/25.
   - **Limón, naranja, mandarina y pomelo terminan en 1996/97 y caña de azúcar en 2004/05.** Para esos cultivos la fuente vigente es otra: Federcitrus, EEAOC y Centro Azucarero, vía MECON.
3. **El INV publica microdatos en el CKAN de Agricultura:**
   - Viñedos por variedad, año de plantación y localidad (2025).
   - Uva cosechada por variedad, origen y destino (2025).
   - Elaboración por establecimiento y localidad (2025).
   - Despachos al mercado interno (2024).
   - Exportaciones por país, variedad y provincia (enero a abril de 2025).

   **Vitivinicultura es la cadena con mejor información del país.**
4. **El OEDE publica empleo, remuneraciones y empresas por provincia y rama CIIU Rev. 3 a 4 dígitos:**
   - Empleo trimestral de 1996 al 1.er trimestre de 2026.
   - Remuneraciones mensuales de 1995 a junio de 2026.
   - Empresas anuales de 1996 a 2025.
   - Empleo y salario por departamento, mensual de 2019 a marzo de 2026, en 8 grandes sectores.

   **Limitación metodológica:** la rama 114, "Cultivos industriales", mezcla tabaco, yerba, té, caña y algodón. El empleo primario de esas cadenas no se puede separar. Sí se separa el industrial:
   - 1600: tabaco.
   - 1552: vinos.
   - 1542: azúcar.
   - 1520: lácteos.
   - 1511: carnes.
5. **Exportaciones por origen provincial (INDEC, OPEX):**
   - En XLS hay provincia × grandes rubros anual 1993–2025 y complejos exportadores por región (primeros semestres 2023–2026).
   - La base de origen provincial (2002–2025) viene dentro del ZIP del sistema de comercio exterior (`comex.indec.gob.ar/files/zips/exports_<año>_Y.zip`), en formato `.xlsb`. **Corrección:** al leerla (con `pyxlsb`) resultó ser provincia × **rubro INDEC** (196 rubros) × país, no por NCM. Tiene rubros propios para tabaco, yerba mate, té, vino, miel y otras cadenas.
6. **Las fuentes de CAME, INYM y el Monitor de Productos Regionales son informes, no datos.**
   - CAME publica notas de prensa en HTML, el INYM PDFs mensuales y el MECON PDFs.
   - Las series del INYM (hoja verde, canchada, salida de molino) ya están en el CSV del MECON hasta septiembre de 2026, así que no hace falta extraerlas de los PDF.
   - **CAME no es fuente oficial y sus valores no deben mezclarse con los totales de INDEC.**
7. **Costos y márgenes no tienen fuente estructurada en casi ninguna cadena.**
   - La única excepción encontrada es el índice de costo de producción del pollo parrillero (Agricultura, mensual a septiembre de 2026).
   - Por eso **no se podrá mostrar rentabilidad** salvo donde haya ingresos y costos del mismo origen. La Etapa 7 lo prohíbe explícitamente, y así se respetará.

## 2. Matriz de cobertura por fuente

Licencia "CC BY 4.0" quiere decir uso libre citando la fuente. Para argentina.gob.ar y datos.magyp.gob.ar figura en el pie del sitio o en los metadatos del dataset.

| # | Organismo / recurso | Endpoint o archivo verificado | Formato | Autenticación | Licencia | Frecuencia | Última observación | Histórico | Territorio | Cadenas | Registros | Automatizable | Estado |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | MECON (SSPMI): datasets sectoriales | `https://www.mecon.gob.ar/catalogo-sspmi/nuevo_dataset/<cadena>.csv` (40 archivos; listado en la página de datasets) | CSV largo, **latin-1** | No | CC BY 4.0 | Mensual, trimestral y anual según variable | Hasta 11/2026 (azúcar), 10/2026 (la mayoría) | Desde 1960–1990 según cadena | País, provincia, departamento, ingenio, puerto, localidad | 40 sectores, incluidas 26 cadenas agroindustriales y extractivas | 618.801 | Sí: URL estable y `Last-Modified` | **Descargado y perfilado** |
| 2 | MECON: diccionario de variables y catálogo | `.../diccionario-de-variables.csv`, `.../catalog.csv` | CSV | No | CC BY 4.0 | – | 16/11/2026 | – | – | Todas | ≈ 1.200 variables | Sí | Descargado |
| 3 | MECON: resumen de cadenas, VAB por cadena y provincia 2018, VAB por provincia 2018–2021 | `.../resumen-cadenas.csv`, `.../vab-por-cadenas-y-provincias-2018.csv`, `.../vab-por-provincias-2018-2021.csv` | CSV `;`, miles de pesos de 2018 | No | CC BY 4.0 | Estático | 2021 (archivo de 06/2022) | 2016–2021 | Provincia | 30+ cadenas | ≈ 5.000 | Sí | Descargado. Sirve para el peso relativo de cada cadena; **no está actualizado** |
| 4 | MECON: indicadores provinciales | `.../indicadores-provinciales.csv` | CSV largo | No | CC BY 4.0 | Anual | 2026 (con proyecciones a 2040) | 1980 | Provincia | Contexto territorial | 15.976 | Sí | Descargado |
| 5 | Agricultura: estimaciones agrícolas | CKAN `datos.magyp.gob.ar`, dataset `estimaciones-agricolas`, recurso `estimaciones-agricolas-2026-03.csv` | CSV | No | CC BY 4.0 (metadato) | Por campaña | Campaña 2024/25 | 1969/70 | **Departamento** | 41 cultivos | 160.499 | Sí: API CKAN `package_show` | **Descargado y perfilado** |
| 6 | INV vía CKAN de Agricultura: superficie de viñedos | `inv-superficie-viniedos-2025.csv` (y 2012–2024) | CSV, microdato | No | CC BY 4.0 | Anual | 2025 | 2012 | **Localidad**, variedad, año de plantación, conducción | Vitivinicultura | 85.740 (2025) | Sí | Descargado |
| 7 | INV: producción de uvas | `inv-produccion-uvas-2025.csv`, `inv-produccion-uvas-2012-2025.csv` | CSV | No | CC BY 4.0 | Anual | 2025 | 2012 | Localidad de viña e ingreso, variedad, destino | Vitivinicultura | 44.585 / 7.582 | Sí | Descargado |
| 8 | INV: elaboración de vinos y mostos | `inv-elaboracion-mosto-vinos-2025.csv` | CSV | No | CC BY 4.0 | Anual | 2025 | 2025 (años previos en MECON desde 1990) | Localidad, tipo de producto | Vitivinicultura | 2.165 | Sí | Descargado |
| 9 | INV: mercado interno y exportaciones | `inv-mercado-interno-2024.csv`, `inv-exportanciones-2025-ene-abr.csv` | CSV | No | CC BY 4.0 | Mensual | 09/2024 y 04/2025 en microdato; **10/2026 en MECON** por provincia | 2001 (MECON) | Provincia, departamento, país de destino, variedad, envase | Vitivinicultura | 41.975 / 22.520 | Sí | Descargado |
| 10 | INV: web de estadísticas | `argentina.gob.ar/inv/...`: principales datos 2025 en HTML; informes mensuales en PDF | HTML, PDF | No | CC BY 4.0 | Mensual | 10/2026 (PDF) | – | Nacional | Vitivinicultura | – | Parcial | Relevado; no hace falta (cubierto por 6–9 y MECON) |
| 11 | Agricultura: índice de costo del pollo parrillero | dataset `indice-de-costo-de-pollos-parrilleros` | CSV | No | CC BY 4.0 | Mensual | 09/2026 | 12/2014 | Buenos Aires, Entre Ríos | Avicultura (**costos**) | 284 | Sí | Descargado |
| 12 | Agricultura: RENAPA (apicultura) | `renapa-productores-apiarios-colmenas-provincia-2026-marzo.csv` y por departamento | CSV | No | CC BY 4.0 | Corte | 03/2026 | Solo corte | Provincia, departamento | Apicultura (**productores**) | 23 / ≈ 500 | Sí | Descargado |
| 13 | Agricultura: Ley 25.080 (bosques cultivados) | `ley-25080-resoluciones-inversiones-bosques-cultivados-2025-04-29.csv` | CSV | No | CC BY 4.0 | Irregular | 04/2025 | 2000 | **Sin provincia ni montos** | Forestal | 35.268 | Sí | Descargado, pero **no se integra**: es un listado de resoluciones con nombre y DNI/CUIT de cada titular (datos personales), sin montos. No sirve como indicador de asistencia |
| 14 | Agricultura: datasets de tabaco (acopio, áreas, % claro y oscuro) | `acopio-tabaco`, `produccion-primaria-tabaco`, `porcentaje-de-tabaco-claro-y-oscuro...` | CSV | No | CC BY 4.0 | Anual | **2017–2018**: congelados desde 2019 | 1986 | Provincia | Tabaco | < 2.000 | Sí | Descargado. Superados por MECON (hasta 2025) |
| 15 | OEDE (Trabajo): empleo, remuneraciones y empresas | `argentina.gob.ar/sites/default/files/provinciales_serie_*.xlsx` y `departamento_series_*.csv` (13 archivos) | XLSX (una hoja por provincia) y CSV `;` | No | CC BY 4.0 | Trimestral, mensual y anual | Empleo 1T-2026 · salarios 06/2026 · empresas 2025 · departamentos 03/2026 | 1995–1996 (departamentos desde 2019) | Provincia × CIIU Rev. 3 de 4 dígitos; departamento × 8 sectores; áreas económicas locales (2017) | Todas (por rama) | ≈ 300 ramas × 24 jurisdicciones × 121 trimestres; 280.140 filas departamentales | Sí, pero **el nombre del archivo cambia con cada versión** (`_7`, `_8`…): hay que leerlo desde la página | **Descargado y perfilado** |
| 16 | INDEC: OPEX (origen provincial de las exportaciones) | `indec.gob.ar/ftp/cuadros/economia/sh_opex_*_1993_2025.xls`, `opex_anexo_cuadros_02_09_26.xls` | XLS | No | Uso libre con cita (política de difusión INDEC) | Anual y semestral | 1.er semestre 2026 | 1993 | Provincia y región × grandes rubros; región × 46 complejos | Por complejo: tabacalero, yerba mate, té, uva, limón, cítricos, peras y manzanas, maní, olivícola, porotos, garbanzos, miel, azucarero, forestal, lácteo, avícola, pesquero, petrolero, minero… | Cientos de celdas por hoja | Sí (el nombre del anexo cambia con la fecha) | Descargado |
| 17 | INDEC: bases de comercio exterior | `https://comex.indec.gob.ar/files/zips/exports_<año>_<Y|M>.zip` (patrón leído del código de la página oficial) | ZIP con CSV (NCM × país) y **XLSB** (origen provincial × rubro INDEC × país, 2002–2025) | No | Uso libre con cita | Anual y mensual | 2026 (en curso) | 2002 | País de destino; provincia de origen en el XLSB | Todas por NCM (2025: 82 filas de NCM 2401, 59 de 0903, 65 de 0902, 293 de 2204, 61 de 0802) | 2025: 41.057 filas NCM × país; XLSB: 489.523 filas | Sí | 2025 descargado. **XLSB integrado** en el observatorio. Los valores confidenciales vienen como `s` y no se imputan |
| 18 | INYM | `inym.org.ar/descargar/publicaciones/estadisticas/<año>.html` → `descargar.html?archivo=...` | **PDF** (7 páginas por mes) | No | Sin licencia explícita | Mensual | 10/2026 | 2011 | Provincia | Yerba mate | – | Solo con extracción de PDF | Relevado (1 PDF de muestra). Las mismas series están en MECON hasta 09/2026 |
| 19 | CAME: Monitor de Exportación de Economías Regionales | `www3.came.org.ar/estadisticas-pyme/80/...` → notas en `/novedades-seccion/153/` | HTML (notas de prensa) | No | Privada; sin licencia de reutilización | Mensual | – | – | Nacional, 31 complejos | Varias | – | No | **No integrar.** Es fuente privada, con canasta y ponderación propias, y no equivale a INDEC |
| 20 | MECON: Monitor de Productos Regionales | `argentina.gob.ar/sites/default/files/monitor_productos_regionales_<AAAA.MM>.pdf` | PDF | No | CC BY 4.0 | Mensual (discontinuo) | 06/2025 (último publicado) | 11/2020 | Nacional y provincial | ≈ 20 productos regionales | – | Solo con extracción de PDF | Relevado. Útil como referencia metodológica (productos y posiciones NCM); no como fuente de datos |
| 21 | MECON: Informes Productivos | `argentina.gob.ar/economia/politicaeconomica/informes-productivos-0` | PDF | No | CC BY 4.0 | Irregular | 10/2026 | – | Provincial y sectorial | Varias | – | No | Relevado. Los datos de base son los del ítem 1 |
| 22 | Mercado Central de Buenos Aires: precios mayoristas | `mercadocentral.gob.ar/sites/default/files/precios_mayoristas/<FRUTAS|HORTALIZAS>_<MES>-26.zip` | ZIP con XLS diarios (BIFF) | No | Sin licencia explícita | Diaria (mensual por ZIP) | 11/2026 | Según los ZIP publicados | **Procedencia** (provincia o país), especie, variedad, envase | Frutas (limón, cítricos, peras, manzanas…) y hortalizas | ≈ 150 filas por día | Sí; los nombres de archivo no siguen un patrón fijo y hay que leerlos de la página | Muestra descargada (11/2026) |
| 23 | Secretaría de Energía | CKAN `datos.energia.gob.ar` (`produccion-de-petroleo-y-gas-por-pozo`, `...-tablas-dinamicas`, etc.) | CSV | No | CC BY 4.0 | Mensual | Actualizado al 04/12/2026 | 2006 | Pozo, área, provincia, cuenca | Petróleo y gas | Millones (por pozo) | Sí, API CKAN | Relevado. **Basta MECON `hidrocarburos.csv`** (provincia, a 09/2026) para el observatorio |
| 24 | SIACAM (Minería) | Redirige a `datos.gob.ar/dataset/?organization=secretaria-de-mineria` | – | – | – | – | – | – | – | Minería | – | – | **Pendiente de relevar** el catálogo. MECON solo trae precios internacionales de minería |

**Relevados sin fuente estructurada encontrada:**

| Organismo | Qué hay |
|---|---|
| Datos personales | El listado de la Ley 25.080 (ítem 13) trae nombre y DNI/CUIT de los titulares. No se integra ni se muestra |
| SENASA | Lo que está en el CKAN de Agricultura, congelado en 2019–2020 |
| INTA | Informes técnicos en PDF; ningún dataset de costos o márgenes |
| Fondo Especial del Tabaco | El monto del FET por provincia y tipo está en MECON (ítem 1). No se encontró una publicación propia de las unidades ejecutoras provinciales |
| Organismos provinciales de producción | No relevados uno por uno. Ver § 7 |

## 3. Matriz de cobertura por cadena

**Notación:**
- **Sí**: serie oficial vigente, con dato de 2025 o 2026.
- **Hist.**: termina antes de 2024.
- **Parcial**: nivel nacional solamente, mezclado con otras actividades o derivable.
- **No**: no hay fuente estructurada.

Entre paréntesis, la fuente y el nivel territorial más fino.

| Cadena | Superficie / producción / rendimiento | Unidades productivas | Empleo y salarios (OEDE) | Empresas (OEDE) | Precio al productor | Precio mayorista | Precio al consumidor | Exportaciones (USD, t, destinos) | Costos / margen | Asistencia estatal |
|---|---|---|---|---|---|---|---|---|---|---|
| **Tabaco** | Sí, **por tipo** (Virginia, Burley, criollos): sembrada, cosechada, producción, 1990–2025 (MECON, provincia) | No | Industria: sí (1600). Primaria: parcial (114 mezclada) | Sí (1600) | Parcial: precio implícito de acopio = valor de acopio / kg, por tipo y provincia, 2009–2025 (nominal) | No | Sí: cigarrillos por cuartil y ventas mensuales a 09/2026 (país) | Complejo tabacalero por región (OPEX). NCM 2401/2402 por país (comex). Provincia × NCM en el XLSB | No | Sí: **valor FET** por tipo y provincia, 2009–2025 |
| **Yerba mate** | Sí: departamento hasta 2023/24 (estimaciones) y 2025 (MECON). Hoja verde, canchada y molino mensual por provincia a 09/2026 (INYM vía MECON) | No (INYM en PDF) | Parcial (114 y alimentos n.c.p.) | Parcial | Hist.: hoja verde y canchada hasta 03/2024 (fin del precio oficial INYM) | No | Sí: paquete de 1 kg en CABA a 10/2026 | Complejo yerba mate (OPEX). NCM 0903 (comex) | No | No |
| **Vitivinicultura** | Sí: superficie por **localidad y variedad** (2025), uva por variedad y destino (2025), elaboración por localidad (2025); series provinciales desde 1990 | Sí: viñedos por provincia 1997–2025; bodegas en la web del INV (2025) | Industria: sí (1552) | Sí (1552) | Parcial: precio de traslado del vino (Bolsa de Comercio de Mendoza) mensual a 09/2026 | Igual que productor | No | Sí: **mensual por provincia** en USD y hl a 10/2026 (MECON); microdato por país y variedad (INV); mosto concentrado a 2023 | No | No |
| Té | Sí: departamento a 2023/24 y 2025 (MECON) | No | Parcial (114) | Parcial | Hist.: brote verde en secadero hasta 2020 | No | Sí: caja de 25 saquitos en CABA a 10/2026 | Complejo té (OPEX). NCM 0902 | No | No |
| Azúcar | Producción por **ingenio** a 09/2026 (Centro Azucarero). Caña: hist. (estimaciones hasta 2004/05) | Sí (ingenios) | Sí (1542) | Sí | Parcial (precios internos y externos, país) | Parcial | No | Complejo azucarero (OPEX) | No | No |
| Limón | Sí: provincia 1985–2025 (Federcitrus y EEAOC vía MECON) | No | Parcial (113) | Parcial | No | Sí: Mercado Central, diario, por procedencia | No | Complejo limón (OPEX) | No | No |
| Cítricos dulces | Sí: provincia a 2025 (Federcitrus) | No | Parcial (113) | Parcial | No | Sí (Mercado Central) | No | Complejo cítricos sin limón (OPEX) | No | No |
| Porotos y legumbres | Sí: departamento a 2024/25 (poroto por tipo, arveja, garbanzo, lenteja) | No | Parcial (112) | Parcial | Hist. (MECON a 2018) | No | No | Complejos porotos y garbanzos (OPEX) | No | No |
| Algodón | Sí: departamento a 2024/25 | No | Parcial (114) | Parcial | No: solo el precio internacional (índice A) a 10/2026 | No | No | Complejo textil (OPEX) | No | No |
| Arroz | Sí: departamento a 2024/25 | No | Parcial (111) | Parcial | Sí: arroz cáscara (país) a 10/2026 | No | No | Complejo arrocero (OPEX) | No | No |
| Olivicultura | Parcial: producción nacional COI a 2025; superficie La Rioja y Catamarca 2020 | No | Parcial (1514) | Parcial | No | No | No | Complejo olivícola (OPEX) | No | No |
| Frutos secos | **No** | No | Parcial (113 incluye nueces) | Parcial | No | Parcial (Mercado Central, si cotiza) | No | Solo dentro de "resto frutícola" (OPEX). NCM 0802 (comex) | No | No |
| Maní | Sí: departamento a 2024/25 | No | Parcial (111) | Parcial | No | No | No | Complejo maní (OPEX) | No | No |
| Apicultura | Parcial: producción nacional (FAO e INTA) a 2024 | **Sí: productores, apiarios y colmenas** por departamento (RENAPA 03/2026) | Parcial (122) | Parcial | Parcial: miel a granel (país) a 04/2024 | No | Parcial: miel fraccionada en comercios, ferias y supermercados (país) a 05/2025 | Complejo miel (OPEX) | No | No |
| Fruticultura (pera, manzana, carozo) | Sí: provincia (superficie 2025, producción 2023; carozo en Mendoza a 2024) | No | Parcial (113) | Parcial | No | Sí (Mercado Central) | No | Complejo peras y manzanas (OPEX) | No | No |
| Forestal y madera | Parcial: producción por provincia a 2024 | No | Sí (201, 2010, 2101) | Sí | No | No | No | Complejo forestal (OPEX) | No | No: el listado de la Ley 25.080 no tiene montos y contiene datos personales |
| Lechería | Producción nacional mensual a 10/2026. Existencias por departamento hasta 2020 | No | Sí (1520). Primaria en 121 (mezclada) | Sí | Sí: precio al productor (país) a 10/2026 | No | No | Complejo lácteo (OPEX) | No | No |
| Ganadería bovina | Sí: faena por departamento a 10/2026, existencias por departamento a 2025 | No | Sí (1511). Primaria en 121 | Sí | Sí: novillo en pie (país) a 10/2026 | No | Sí: asado en GBA a 10/2026 | Complejo carne y cuero (OPEX) | No | No |
| Avicultura | Sí: producción por provincia a 09/2026 | No | Parcial (122, 1511) | Parcial | No | Sí: pollo eviscerado sin IVA (país) a 09/2026 | Sí: pollo entero en GBA a 10/2026 | Complejo avícola (OPEX) | **Sí: índice de costo** del pollo parrillero (Buenos Aires, Entre Ríos) a 09/2026 | No |
| Porcinos | Sí: faena y existencias por departamento a 2026 | No | Parcial (122, 1511) | Parcial | Sí: capón (país) a 09/2026 | No | Sí: pechito en GBA a 10/2026 | No específico | No | No |
| Pesca | Sí: desembarques por **puerto** y especie a 10/2026 | No | Sí (501, 1512) | Sí | Parcial | No | No | Complejo pesquero (OPEX) | No | No |
| Lana y ovinos | Sí: producción y existencias por departamento a 2026 | No | Parcial (121) | Parcial | Sí: lana por finura a 02/2026 | No | No | No específico | No | No |
| Minería | No (MECON solo trae precios internacionales; SIACAM pendiente) | No | Sí (1310, 1320) | Sí | No | No | No | Complejos oro y plata, litio (OPEX) | No | No |
| Petróleo y gas | Sí: producción por provincia mensual a 08/2026 (por pozo en Energía) | No | Sí (1110, 1120) | Sí | Sí: precios por provincia a 09/2026 | No | No | Complejo petrolero (OPEX) | No | No |

**Además están disponibles** y pueden sumarse como cadenas:
- En MECON: maíz, trigo, oleaginosas (soja y girasol), maquinaria agrícola, energías alternativas (generación por provincia, CAMMESA), siderurgia y aluminio, construcción, automotriz.
- En estimaciones agrícolas: cebada, sorgo, girasol, centeno, colza, lino y alpiste.

## 4. Cadenas piloto: qué se puede construir con lo verificado

### Tabaco

| Dimensión | Datos disponibles | Fuente | Período / nivel |
|---|---|---|---|
| Virginia vs. Burley vs. criollos | Superficie sembrada y cosechada, producción, kg acopiados, valor del acopio, valor FET | MAGYP vía MECON (`tabaco.csv`, variables 866–922) | 1990–2025 (acopio y FET desde 2009), por provincia |
| Producción por provincia | 7 provincias: Jujuy, Salta, Misiones, Tucumán, Corrientes, Catamarca, Chaco | Ídem | Anual |
| Acopio y precio | El precio promedio de acopio por kg se **deriva** de valor de acopio / kg acopiados, en pesos corrientes; se puede deflactar con el IPC de la base | Derivado | Anual, por tipo y provincia |
| Fondo Especial del Tabaco | Valor del FET por tipo y provincia (pesos corrientes) | Ídem | 2009–2025 |
| Industria | VAB, índice de volumen físico e índice de precios implícitos de "Elaboración de productos de tabaco" | INDEC vía MECON | Trimestral a 2T-2026, país |
| Consumo | Paquetes vendidos por cuartil de precio; precios inferior, promedio ponderado y superior | MAGYP vía MECON | Mensual a 09/2026 |
| Empleo y empresas | Rama 1600 (elaboración de tabaco) por provincia. La producción primaria no se separa (rama 114) | OEDE | Trimestral a 1T-2026; empresas anual a 2025 |
| Exportaciones | Complejo tabacalero por región (OPEX). Por NCM (2401 tabaco en rama, 2402 cigarrillos) y país de destino. Por provincia × NCM cuando se lea el XLSB | INDEC | Anual 2002–2025; semestral 2026 |

**Cifras de control 2025** (leídas del archivo, para validar la carga):
- Jujuy acopió 34.256 t de Virginia y Salta 36.042 t de Virginia.
- Misiones acopió 39.375 t de Burley, sobre 39.559 t totales de la provincia.

**Observación:** en el archivo, la "producción" (t) coincide exactamente con los kg acopiados / 1.000. La producción se mide por el acopio, y así hay que rotularla.

### Yerba mate

| Dimensión | Datos disponibles | Fuente | Período / nivel |
|---|---|---|---|
| Superficie, producción, rendimiento | Por departamento (21 departamentos de Misiones y Corrientes) | Estimaciones agrícolas y MECON | 1970–2025 |
| Flujo de la cadena | Ingreso de hoja verde → yerba canchada → salida de molino (yerba elaborada) | INYM vía MECON | Mensual a 09/2026, por provincia y país |
| Precios | Hoja verde y canchada "puesta en secadero": **hasta 03/2024**, cuando el INYM dejó de fijar precios. Precio al consumidor del paquete de 1 kg en CABA | INYM y DGEyC CABA vía MECON | Mensual |
| Exportaciones | Complejo yerba mate por región; NCM 0903 por país | INDEC | Anual / semestral |
| Empleo | Sin rama específica (114 primaria y alimentos n.c.p.) | OEDE | Solo como contexto, rotulado así |

**Lo que falta:**
- El precio al productor después de 03/2024. Las actas del INYM y los informes privados no son series oficiales estructuradas.
- El número de productores: el INYM lo publica en PDF o en su mapa GIS.

### Vitivinicultura

| Dimensión | Datos disponibles | Fuente | Período / nivel |
|---|---|---|---|
| Superficie | Por localidad, variedad, color, año de plantación, sistema de conducción y estado | INV (microdatos) | 2025; serie 2012–2024 |
| Viñedos | Cantidad por provincia | INV vía MECON | 1997–2025 |
| Cosecha | Quintales por variedad, origen y destino (elaboración, consumo en fresco, pasa) | INV | 2025; serie provincial 1997–2026 |
| Elaboración | Vino y mosto por tipo y localidad | INV | 2025; serie provincial 1990–2026 |
| Mercado interno | Despachos por producto, envase, variedad e indicación geográfica | INV | Microdato 2024; mensual por provincia a 09/2026 |
| Exportaciones | USD y hl por provincia, mensual; microdato por país, variedad y envase | INV / MECON | 2001–10/2026 |
| Existencias | Por provincia y tipo | OVA vía MECON | Mensual 2009–05/2024 |
| Precios | Traslado de vino tinto, blanco escurrido y malbec | Bolsa de Comercio de Mendoza vía MECON | Mensual 1997–09/2026 |
| Empleo y empresas | Rama 1552 (vinos) por provincia | OEDE | A 1T-2026 / 2025 |

## 5. Riesgos metodológicos detectados

1. **Codificación:** los 46 CSV del MECON están en latin-1, mientras que los de Agricultura están en UTF-8. El cargador tiene que detectarla por archivo; si no, los acentos se corrompen.
2. **Ramas OEDE mezcladas:** 111, 113, 114, 121 y 122 agrupan varias cadenas. Se mostrarán como "rama que incluye…" y nunca como empleo de una cadena puntual.
3. **Estimaciones discontinuadas:** cítricos (1997), caña (2005), ajo, cebolla, papa y banana (1998) se marcarán como históricas y se usará la fuente vigente correspondiente.
4. **Valores en pesos corrientes:** el valor de acopio, el FET y los precios internos requieren deflactar con el IPC (Etapa 7). **No se usará el IPC como índice de costos productivos.**
5. **Secreto estadístico:** INDEC marca con `s` los valores confidenciales por NCM y destino. Se tratan como faltantes y no se imputan.
6. **CAME** usa una canasta propia de 31 complejos. Si se incorporara, iría separado y rotulado como "fuente privada"; nunca sumado ni comparado como total oficial.
7. **Fechas de campaña:** las estimaciones usan `campania` (2024/2025) y `anio`. MECON fecha la campaña en el año de cierre (2025-01-01). Se normalizará a la campaña, sin perder ninguna de las dos fechas.
8. **Archivos versionados:** el OEDE y el anexo OPEX cambian de nombre en cada publicación. El descargador debe leer la página de origen, no usar URLs fijas.

## 6. Propuesta para la Etapa 3: arquitectura de datos sectoriales

Se agrega sin tocar las tablas actuales (`series` y `valores` siguen igual):

| Tabla | Clave | Contenido |
|---|---|---|
| `fuente_archivo` | id | URL original, fecha de descarga, `Last-Modified`, hash, ruta local (trazabilidad) |
| `cadena` | id | Catálogo extensible: nombre, categoría, productos, códigos CIIU del OEDE, NCM, complejo OPEX, provincias principales |
| `hecho_sectorial` | (cadena, producto, variable, territorio, período, fuente) | Formato largo para MECON e INYM: indicador, unidad, moneda, frecuencia, metodología |
| `produccion_agricola` | (cultivo, campaña, departamento) | Estimaciones agrícolas: superficie sembrada y cosechada, producción, rendimiento |
| `vitivinicola_*` | según microdato | Superficie, cosecha, elaboración, despachos y exportaciones del INV, con variedad y localidad |
| `empleo_rama` | (provincia, CIIU, período) | Empleo, remuneración y empresas del OEDE |
| `exportacion_origen` | (provincia, complejo o NCM, período) | OPEX y comex |
| `precio_mayorista` | (fecha, especie, variedad, procedencia, envase) | Mercado Central |

Los paneles leen de esas tablas con agregaciones en el backend, como hoy. Así se respeta "no cargar la base en el navegador".

## 7. Decisiones

1. **Instalar `pyxlsb`.** Resuelto: autorizado e instalado. Se usa para leer la base de origen provincial (2002–2025), que resultó estar por rubro INDEC y no por NCM.
2. **Descargar la historia completa de comex.** Ya no hace falta para el observatorio: el ZIP de 2025 trae la base de origen provincial completa desde 2002. Solo haría falta para el detalle por NCM y país de años anteriores.
3. **Extraer tablas de PDF del INYM.** No parece necesario porque MECON replica esas series. Solo haría falta para el número de productores o para datos que no estén en MECON.
4. **Relevar organismos provinciales**, como el IDR de Mendoza, la EEAOC de Tucumán y las cámaras tabacaleras de Jujuy y Salta. Se haría después de las tres cadenas piloto, para cubrir productores, costos y márgenes donde existan.

## Archivos

- **Descargas:** `datos/fuentes_regionales/<fuente>/`. Cada carpeta registra la URL de origen y la fecha (`_descargas.tsv` y `_origen_otros.tsv`).
- **Páginas consultadas:** guardadas en `datos/fuentes_regionales/_paginas/` como evidencia del relevamiento.
- **Este informe** no modificó la base `portal.sqlite` ni el portal. La carga posterior genera `datos/observatorio.sqlite`, una base aparte.
