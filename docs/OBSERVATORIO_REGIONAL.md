# Observatorio de Economías Regionales y Cadenas Productivas

Rediseño del módulo **Economías regionales**. Este documento cubre las Etapas 3 a 8: la arquitectura de datos, la reorganización del módulo, el catálogo de cadenas, los tableros, los cruces con INDEC y BCRA, y las tres cadenas piloto.

Las Etapas 1 y 2 (relevamiento de fuentes y cobertura por cadena) están en [OBSERVATORIO_REGIONAL_COBERTURA.md](OBSERVATORIO_REGIONAL_COBERTURA.md).

## Qué se hizo

- **Base propia.** Se creó `datos/observatorio.sqlite` con `construir_observatorio.py`. La base principal (`portal.sqlite`, 35.113 series) **no se modificó ni se reconstruyó**.
- **Ocho secciones.** El módulo quedó organizado como lo pide el rediseño. Las cuatro secciones anteriores (demografía, perfil provincial, precios regionales y federalismo fiscal) pasaron sin cambios a **Contexto territorial**, junto con el panorama que antes era el resumen.
- **Catálogo de 25 cadenas,** cada una con su ficha y su tablero en las cinco dimensiones. Las tres piloto (tabaco, yerba mate y vitivinicultura) tienen paneles curados.
- **Sin datos inventados.** Lo que no tiene fuente se informa como faltante y no se reemplaza.

## Etapa 3: arquitectura de datos

`python construir_observatorio.py` lee los archivos originales de `datos/fuentes_regionales/` (no los modifica) y arma la base en un archivo temporal. Al terminar, lo reemplaza: el portal puede seguir funcionando mientras tanto. Tarda alrededor de un minuto.

| Tabla | Clave | Registros | Origen |
|---|---|---:|---|
| `fuente_archivo` | id | 73 archivos | Un registro por archivo: organismo, URL de origen, fecha de publicación, fecha de descarga, bytes, SHA-256, licencia, tabla destino y registros cargados |
| `cadena` | id | 25 | Copia del catálogo `portal/cadenas.py`, para consultas y trazabilidad |
| `mecon_variable` | variable_id | 1.047 | Metadatos de cada variable del MECON: sector, producto, indicador, unidad, fuente primaria, frecuencia, rango |
| `hecho_sectorial` | (variable, tipo de alcance, alcance, fecha) | 613.570 | Valores de los 40 datasets sectoriales del MECON, en formato largo. El alcance puede ser país, provincia, departamento, ingenio, puerto o localidad |
| `produccion_agricola` | (cultivo, campaña, departamento) | 160.499 | Estimaciones agrícolas: superficie sembrada y cosechada, producción y rendimiento |
| `empleo_rama`, `rama_ciiu` | (variable, jurisdicción, rama, período) | 3.960.000 | OEDE: empleo trimestral, remuneración mensual y empresas anuales por jurisdicción y rama CIIU rev. 3 a 4 dígitos |
| `exportacion_origen` | (año, provincia, rubro, país) | 489.521 | INDEC, base de origen provincial de las exportaciones 2002–2025: FOB y peso neto |
| `vitivinicola_superficie` | – | 3.228 | INV 2025: hectáreas por departamento, variedad, color, tipo de uva y estado |
| `vitivinicola_uva` | – | 1.884 | INV 2025: quintales por departamento del viñedo, variedad, color y destino |
| `vitivinicola_depto` | – | 2.952 | INV: superficie (2012–2024) y uva (2012–2025) por departamento |
| `precio_mayorista` | (fecha, rubro, especie, variedad, procedencia, envase, kilos, calidad, tamaño, grado) | 63.798 | Mercado Central de Buenos Aires: cotizaciones diarias de frutas y hortalizas desde enero de 2026; precio máximo, modal y mínimo por bulto y por kilo, en pesos corrientes |

### Reglas de carga

- **Codificación.** Cada fuente se lee con la suya: latin-1 en los CSV del MECON y UTF-8 en los de Agricultura e INV.
- **Celdas confidenciales.** Las marcas `s` y `s.d.` se guardan como `NULL` con `confidencial = 1`. Así se distingue "no publicado" de "no existe". Nunca se imputan.
- **Filas repetidas en exportaciones.** Dos filas con igual año, provincia, rubro y país son flujos distintos, por ejemplo de origen indeterminado: se **suman**. Hubo 2 casos.
- **Filas sin departamento.** Seis registros de 1979–1980 de las estimaciones vienen con provincia y departamento "NULL". Se conservan con un id propio y no entran en los totales provinciales.
- **Versiones del OEDE.** Se toma la versión más reciente de cada archivo, porque el número de versión cambia en cada publicación.
- **Trazabilidad.** Cada archivo queda registrado con su URL de origen. Un dataset del MECON que se había bajado sin registro (`automotriz-y-autopartista.csv`) se verificó con una consulta HEAD (mismo tamaño y fecha) y se agregó a `_descargas.tsv`.
- **Mercado Central.** Los ZIP mensuales traen planillas diarias (`RF` frutas, `RH` hortalizas) en codificación DOS (cp850). Se repiten: hay ZIP dentro de ZIP y días de otro mes. De 496 planillas encontradas quedan 454, una por día y rubro; si dos copias difieren (pasó una vez), se usa la de modificación más reciente. Las filas `Prom.Esp.` son promedios que calcula el Mercado y se descartan. Un precio 0 significa "no informado" y queda vacío. La procedencia se guarda como viene y se le asigna provincia solo cuando es inequívoca (Mar del Plata → Buenos Aires; San Pedro o General Belgrano existen en varias provincias y quedan sin provincia).
- **Datos personales.** El listado de la Ley 25.080 no se carga porque trae nombre y DNI o CUIT de cada titular. Una prueba lo verifica.

### Correcciones al informe de cobertura

Al cargar los archivos aparecieron tres diferencias con lo que decía el informe de las Etapas 1–2. Ya están corregidas allí.

- **La base `Datos_origen_2002_2025.xlsb` no viene por NCM.** Viene por provincia × **rubro INDEC** (196 rubros) × país, anual. Alcanza para las cadenas: hay rubros propios de tabaco (108A), yerba mate (206B), té (206A), vino (211A), miel (103), arroz, maní, legumbres, lácteos, carnes y otros.
- **El archivo de empresas a 4 dígitos es `provinciales_serie_empresas3`.** `empresas2` trae cuadros nacionales.
- **Ese archivo no tiene columna 2023.** Su título dice 1996–2024, pero los encabezados llegan a 2025. Se respetan los encabezados publicados y el panel lo aclara.

## Etapa 4: módulo reorganizado

| Sección | Contenido |
|---|---|
| Resumen productivo | Exportaciones por cadena del último año (sin repetir rubros compartidos), empleo en ramas propias de cada cadena, exportaciones de las tres piloto y catálogo |
| Cadenas | Catálogo. Al elegir una cadena se abre su **ficha**: descripción, cobertura, provincias, limitaciones, fuentes con URL y hash, y los paneles principales |
| Producción | Variables de volumen del MECON, estimaciones agrícolas por campaña, departamentos principales e industria (VAB e índice de volumen) |
| Precios y costos | Precios nominales y a pesos constantes, consumo y mercado interno; precios mayoristas del Mercado Central por especie y procedencia (frutas y hortalizas); aviso explícito cuando no hay costos |
| Exportaciones | Valor anual por rubro, valor unitario (USD/t), provincias de origen y destinos. En vitivinicultura, además, la serie mensual por provincia del INV |
| Empleo y empresas | Empleo por rama, empleo por provincia, remuneración real en las tres provincias con más empleo de la rama y empresas activas |
| Competitividad y rentabilidad | Cruces con el tipo de cambio real y el IPC. La rentabilidad siempre figura como "no se calcula" |
| Contexto territorial | Panorama territorial (el resumen anterior), demografía, perfil provincial, precios regionales y federalismo fiscal, **sin cambios** |

Detalles de funcionamiento:

- Las secciones 2 a 7 tienen un **selector de cadena**: las piloto primero, y las de cobertura parcial o sin fuente rotuladas en el nombre. La cadena elegida queda en la dirección (`#m/regional/precios?cadena=yerba_mate`), así cada vista se puede compartir.
- **Contexto territorial** se ve como una pestaña con una segunda fila de pestañas, y como un grupo en la barra lateral. Las direcciones anteriores (`#m/regional/demografia`, etc.) siguen funcionando.

## Etapas 5 y 6: catálogo y tableros por cadena

Las cadenas se declaran en `portal/cadenas.py`. Para **sumar una cadena alcanza con agregar una entrada**, con estos campos:

- Archivos del MECON y filtro por producto.
- Variable principal.
- Cultivos de las estimaciones.
- Ramas del OEDE, marcando las que mezclan varias cadenas.
- Rubros de exportación, indicando si son exactos.
- Provincias principales.
- Limitaciones.

El tablero se arma solo (`portal/observatorio.py`):

- **Clasificación.** Las variables del MECON se reparten por dimensión según su indicador: producción, precios, exportaciones, industria, consumo y asistencia.
- **Selección.** De cada grupo se muestran las variables vigentes de mayor valor, hasta seis por panel, y el panel aclara cuántas quedaron afuera.
- **Precios en pesos.** Siempre se muestran dos veces: en pesos corrientes y a pesos constantes.

| Cobertura | Cadenas |
|---|---|
| Buena (18) | tabaco, yerba mate, vitivinicultura, azúcar, limón, cítricos dulces, porotos y legumbres, algodón, arroz, maní, peras/manzanas/carozo, lechería, bovina, avícola, porcina, pesca, lana y ovinos, petróleo y gas |
| Parcial (5) | té, olivicultura, apicultura, forestal y madera, minería |
| Sin fuente estructurada (1) | frutos secos: solo exportaciones y empleo aproximados, rotulados como tales |

## Etapa 7: cruces con INDEC y BCRA

| Cruce | Cómo se calcula | Salvaguarda |
|---|---|---|
| Precios reales | Mensual: IPC del mes. Trimestral y anual: IPC promedio del período, **solo con el período completo**. Referencia: último período completo | El IPC está desde diciembre de 2016, así que las series anuales reales empiezan en 2017. No se extrapola |
| Salarios reales | Remuneración promedio de la rama (OEDE) deflactada por el IPC mensual | Incluye aguinaldo en junio y diciembre, y el panel lo dice |
| Exportaciones vs. tipo de cambio | Valor exportado y promedio anual del ITCRM como índice con el mismo año base, en un solo eje | Solo años completos del ITCRM. La nota advierte que correlación no es causalidad |
| Precios de la cadena vs. IPC | Precios mensuales vigentes e IPC, índice enero 2017 = 100 | La nota aclara que el IPC **no es un índice de costos** |
| Rentabilidad | **No se calcula.** Cada cadena muestra un aviso: no hay ingresos y costos de la misma fuente | Una prueba verifica que ninguna cadena muestre un indicador de rentabilidad |

Otras reglas que se aplican en todos los paneles:

- **No se suma lo que no es sumable.** Solo se suman entre provincias las variables aditivas (cantidades y montos). Precios, índices, tasas y rendimientos nunca.
- **Totales parciales.** Cuando una suma provincial tiene menos jurisdicciones de las habituales en el último período, el panel lo dice.
- **Ramas mezcladas.** Las ramas OEDE 111, 113, 114, 121, 122, 1511 y 1549 se rotulan "incluye otras actividades". El resumen solo compara ramas propias de una cadena.
- **Confidencialidad.** Los totales del OEDE se rotulan "suma de jurisdicciones con dato" y dicen cuántas celdas son confidenciales en el último trimestre.
- **Campañas.** Se fechan por el año de cierre (2024/25 = 2025), como en el MECON.
- **Valores futuros.** Los que la fuente publica como programación, por ejemplo existencias aviares a marzo de 2027, se rotulan como estimación.

## Etapa 8: cadenas piloto

### Tabaco

| Dimensión | Paneles |
|---|---|
| Producción | Producción por tipo (Virginia, Burley y criollos), superficie cosechada, Virginia y Burley por provincia, rendimiento derivado (t / ha) |
| Precios | Precio promedio de acopio implícito (valor / kg) nominal y real, precio del paquete de cigarrillos (inferior, promedio y superior) nominal y real |
| FET | Fondo Especial del Tabaco como porcentaje del valor del acopio por tipo, y FET por provincia |
| Consumo | Venta mensual de cigarrillos |
| Exportaciones | Rubros 108A y 108Z: valor, USD/t, provincias de origen y destinos |
| Empleo | Rama 1600 (industria, exacta) y 114 (primaria, mezclada); remuneración real; empresas |

Cifras de control 2025, verificadas por prueba:
- Jujuy acopió 34.256 t de Virginia y Salta 36.042 t de Virginia.
- Misiones acopió 39.375 t de Burley.
- La producción publicada es igual a los kg acopiados / 1.000, y así se rotula.

### Yerba mate

- **Producción:** flujo mensual hoja verde → canchada → salida de molino, ingreso de hoja verde por provincia, producción por departamento y estimaciones por campaña.
- **Precios:** precio oficial del INYM hasta marzo de 2024, rotulado como discontinuado, nominal y real; precio al consumidor en CABA, con el cambio de base de 2022.

### Vitivinicultura

- **Producción:**
  - Elaboración de vino y mosto.
  - Cosecha de uva.
  - Superficie de viñedos.
  - Elaboración por provincia.
  - Superficie por variedad 2025 (microdatos INV).
  - Destino de la uva.
- **Precios:** traslado de tintos, blanco escurrido y malbec, nominal y real.
- **Exportaciones:**
  - Rubro 211A anual por provincia y destino.
  - Serie mensual del INV en valor y volumen.
- **Mercado interno y existencias:** despachos y existencias (estas hasta mayo de 2024).

## Pruebas

`tests/test_observatorio.py` tiene 15 pruebas.

**Con tablas sintéticas:**
- Lectura de hojas OEDE, incluido el encabezado desplazado.
- Celdas confidenciales sin imputar.
- Fechas trimestrales.

**Sobre las reglas:**
- Aditividad de las variables.
- Clasificación por dimensión.
- Deflactación solo con años completos.
- Catálogo con ids únicos y las tres piloto.

**Sobre la base real:**
- Cifras de control de tabaco.
- Trazabilidad: todos los archivos con URL `https`, hash, archivo presente y registros.
- Ley 25.080 no cargada.
- Ninguna fecha futura salvo proyecciones y campañas.
- Las 25 cadenas en las 5 secciones sin series vacías ni precios sumados.
- Rentabilidad nunca calculada.
- Secciones del módulo y del contexto territorial.
- Rechazo de una cadena inválida.

`python -m unittest discover -s tests -t .` → **71 pruebas, 71 OK**.

## Actualización automática

`python descargar_series.py --fuentes regionales` actualiza `datos/fuentes_regionales/` y después se corre
`python construir_observatorio.py`. No se suponen endpoints: cada enlace se lee de una fuente publicada.

| Organismo | Dónde se leen los enlaces | Carpeta |
|---|---|---|
| MECON (SSPMI) | página de datasets de informes productivos (los `catalogo-sspmi/…csv`) | `mecon/` |
| OEDE | página de estadísticas provinciales (los `provinciales_serie_*`, `departamento_serie*`) | `oede/` |
| Agricultura / INV | API CKAN de datos.magyp.gob.ar (`package_show`), 17 datasets | `magyp/<dataset>/` |
| INDEC | cuadros OPEX `sh_opex_*_1993_<año>.xls` y la base anual `exports_<año>_Y.zip` del último año cerrado (la del año en curso es parcial y no trae el origen provincial) | `indec_opex/`, `indec_comex/` |
| Mercado Central | página de precios mayoristas (ZIPs mensuales de frutas y hortalizas) | `mercado_central/` |

Reglas:

- Solo se baja lo nuevo o lo que cambió en origen: se compara el tamaño o el `Last-Modified` antes de bajar. Correrlo dos veces seguidas no baja nada.
- Si un archivo cambia con el mismo nombre, la versión anterior se mueve a `_anteriores/` y no se borra.
- Cada descarga se anota en el registro de origen de su carpeta (`_descargas.tsv`, `_recursos.tsv` o `_origen_otros.tsv`); de ahí sale la trazabilidad de `fuente_archivo`.
- Cuando el organismo sube una versión nueva (`…_4dig_9`), el constructor usa la más reciente comparando los números del nombre (un orden alfabético elegiría `_8` antes que `_10`). De las estimaciones agrícolas usa solo la última publicación mensual, para no duplicar observaciones.
- Nunca se descarga `resoluciones-de-pago` (beneficiarios de la Ley 25.080 con nombre y DNI/CUIT).
- No usa el token de INDEC: todas son páginas y archivos públicos.

## Pendiente

- **Mercado Central: profundidad histórica.** La página publica solo los meses recientes, así que la serie empieza en enero de 2026 y crece con cada descarga. No se buscó todavía un archivo histórico oficial.
- **Índice de costo del pollo parrillero.** Está descargado pero todavía no tiene panel. Es la única serie de costos oficial encontrada.
- **Complejos exportadores por región** (anexo OPEX, semestral). Están descargados y no integrados: las cadenas ya tienen exportaciones por rubro y provincia.
- **Organismos provinciales** (IDR, EEAOC, cámaras tabacaleras), para productores, costos y márgenes.
