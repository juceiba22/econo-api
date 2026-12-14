# Inventario de cobertura

Generado el 14/12/2026 10:46 con `generar_informes.py` a partir de la base y de `portal/catalogo.py`. Se regenera después de cada actualización.

Cada indicador se identifica por el **ID estable** de su serie; las transformaciones se calculan al consultar y no se guardan como series nuevas.

## Resumen

| Módulo | Secciones | Paneles | Indicadores (tarjetas + series de paneles) |
|---|---|---|---|
| Macroeconomía | 10 | 39 | 199 |
| Comercio exterior | 7 | 24 | 67 |
| Economías regionales | 12 | 16 | 36 |
| Economía monetaria | 9 | 38 | 126 |

Además: monitor general (29 tarjetas), explorador de series (las 35.113 series) y 7 herramientas de consulta.

## Macroeconomía

Economía real: actividad, precios, ingresos, empleo y situación social.

### Resumen

**Tarjetas:** EMAE desestacionalizado (`indec:estimador-mensual-de-actividad-economica-nivel-general:1af6e4f03550`); EMAE – var. % i.a. (`indec:estimador-mensual-de-actividad-economica-nivel-general:67e82231da7a`); PIB desestacionalizado – var. % trimestral (`indec:cn:desest_var:pib`); PIB – var. % i.a. (trimestre) (`indec:cn:c2:B1b:producto_interno_bruto`); Industria manufacturera (IPI) desest. (`indec:ipi_manufacturero:81f97eb61a06`); Inflación mensual (`indec:ipc_nacional:326e318d964e`); Inflación interanual (`indec:ipc_nacional:ba6f87b87214`); Inflación acumulada en el año (`indec:ipc_nacional:1cd88c30dc33`); Inflación núcleo mensual (`indec:ipc_nacional:72fcecabf281`); Salarios registrados – var. % i.a. (`indec:indice_salarios:c1f77dddfb60`); Desocupación (`indec:mercado_trabajo_eph:6c61e8e81752`); Tasa de empleo (`indec:mercado_trabajo_eph:8cc189d1e031`); Pobreza (personas) (`indec:pobreza_eph:cd2368c5b2a4`); Indigencia (personas) (`indec:pobreza_eph:a9271116c620`)

### Actividad económica

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| PIB trimestral: serie original y desestacionalizada | linea | Original | `indec:cn:c1:B1b:producto_interno_bruto` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Desestacionalizado | `indec:cn:desest:pib` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| PIB desestacionalizado: variación trimestral | columnas | Var. % t/t-1 | `indec:cn:desest_var:pib` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| PIB: variación interanual | columnas | Var. % i.a. | `indec:cn:c2:B1b:producto_interno_bruto` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| Oferta y demanda: variación interanual del último trimestre | barras | PIB | `indec:cn:c2:B1b:producto_interno_bruto` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Consumo privado | `indec:cn:c2:P3_S14_S15:consumo_privado` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Consumo público | `indec:cn:c2:P3_S13:consumo_publico` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Inversión (FBCF) | `indec:cn:c2:P51b:formacion_bruta_de_capital_fijo` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Exportaciones | `indec:cn:c2:P6:exportaciones_fob_bienes_y_servicios_rea` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Importaciones | `indec:cn:c2:P7:importaciones_fob_bienes_y_servicios_rea` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| Componentes de la demanda en % del PIB (precios corrientes) | linea | Consumo privado | `indec:cn:c11:P3_S14_S15:consumo_privado` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Consumo público | `indec:cn:c11:P3_S13:consumo_publico` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Inversión (FBCF) | `indec:cn:c11:P51b:formacion_bruta_de_capital_fijo` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Exportaciones | `indec:cn:c11:P6:exportaciones_fob_bienes_y_servicios_rea` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Importaciones | `indec:cn:c11:P7:importaciones_fob_bienes_y_servicios_rea` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| PIB por sector: variación interanual del último trimestre | barras | Agro | `indec:cn:c5:A:agricultura_ganaderia_caza_y_silvicultur` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Pesca | `indec:cn:c5:B:pesca` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Minería | `indec:cn:c5:C:explotacion_de_minas_y_canteras` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Industria | `indec:cn:c5:D:industria_manufacturera` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Electricidad, gas y agua | `indec:cn:c5:E:electricidad_gas_y_agua` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Construcción | `indec:cn:c5:F:construccion` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Comercio | `indec:cn:c5:G:comercio_mayorista_minorista_y_reparacio` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Hoteles y restaurantes | `indec:cn:c5:H:hoteles_y_restaurantes` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Transporte y comunicaciones | `indec:cn:c5:I:transporte_almacenamiento_y_comunicacion` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Intermediación financiera | `indec:cn:c5:J:intermediacion_financiera` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Inmobiliarias y empresariales | `indec:cn:c5:K:actividades_inmobiliarias_empresariales_` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Administración pública | `indec:cn:c5:L:administracion_publica_y_defensa_planes_` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Enseñanza | `indec:cn:c5:M:ensenanza` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Salud | `indec:cn:c5:N:servicios_sociales_y_de_salud` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Otros servicios | `indec:cn:c5:O:otras_actividades_de_servicios_comunitar` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| EMAE: serie original, desestacionalizada y tendencia-ciclo | linea | Original | `indec:estimador-mensual-de-actividad-economica-nivel-general:ec943573a8c7` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Desestacionalizada | `indec:estimador-mensual-de-actividad-economica-nivel-general:1af6e4f03550` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Tendencia-ciclo | `indec:estimador-mensual-de-actividad-economica-nivel-general:4b27a23148d3` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| EMAE: variación interanual | columnas | Var. % i.a. | `indec:estimador-mensual-de-actividad-economica-nivel-general:67e82231da7a` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| EMAE por sector: variación interanual del último mes | barras | Agro, ganadería y silvicultura | `indec:estimador-mensual-de-actividad-economica-sectores:8c42010cff3f` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Pesca | `indec:estimador-mensual-de-actividad-economica-sectores:58189b88b006` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Minas y canteras | `indec:estimador-mensual-de-actividad-economica-sectores:a51ded2ff2d0` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Industria manufacturera | `indec:estimador-mensual-de-actividad-economica-sectores:17996ccc888c` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Electricidad, gas y agua | `indec:estimador-mensual-de-actividad-economica-sectores:f094c99da909` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Construcción | `indec:estimador-mensual-de-actividad-economica-sectores:8dc5e16843c0` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Comercio | `indec:estimador-mensual-de-actividad-economica-sectores:8d371e2cbde7` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Hoteles y restaurantes | `indec:estimador-mensual-de-actividad-economica-sectores:3c82f8810ca8` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Transporte y comunicaciones | `indec:estimador-mensual-de-actividad-economica-sectores:fbc4cc44df23` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Intermediación financiera | `indec:estimador-mensual-de-actividad-economica-sectores:17f55da615c9` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Actividades inmobiliarias | `indec:estimador-mensual-de-actividad-economica-sectores:f138b12f6d5d` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Administración pública | `indec:estimador-mensual-de-actividad-economica-sectores:2b3516fa2359` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Enseñanza | `indec:estimador-mensual-de-actividad-economica-sectores:bbf32449b149` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Salud | `indec:estimador-mensual-de-actividad-economica-sectores:107f1caffbe5` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Otros servicios | `indec:estimador-mensual-de-actividad-economica-sectores:a3b185586117` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Impuestos netos de subsidios | `indec:estimador-mensual-de-actividad-economica-sectores:03f8900cd087` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| EMAE desestacionalizado: variación mensual | columnas | Var. % mensual | `indec:estimador-mensual-de-actividad-economica-nivel-general:7367989f86e3` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| Industria y minería (desestacionalizadas) | multiples | IPI manufacturero | `indec:ipi_manufacturero:81f97eb61a06` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | IPI minero | `indec:ipi_minero:67edabc88544` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| Industria manufacturera por rama: variación interanual | barras | Nivel general | `indec:ipi_manufacturero:b396425d0660` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Alimentos y bebidas | `indec:ipi_manufacturero:2f978336d694` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Carne vacuna | `indec:ipi_manufacturero:571df1b76c71` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Carne aviar | `indec:ipi_manufacturero:2d0e7234e6f1` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Panificados y pastas | `indec:ipi_manufacturero:2aa29d6d46a6` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Azúcar y confitería | `indec:ipi_manufacturero:74d2fa394c40` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Cigarrillos | `indec:ipi_manufacturero:c6c13ed3c618` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Calzado | `indec:ipi_manufacturero:af97819884ed` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Hilados de algodón | `indec:ipi_manufacturero:d959ea20e31d` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Detergentes y jabones | `indec:ipi_manufacturero:996934ba512f` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Agroquímicos | `indec:ipi_manufacturero:c181604ad088` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Gasoil | `indec:ipi_manufacturero:edc22055ed5e` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Cemento | `indec:ipi_manufacturero:0c0efa0366a0` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Fundición de metales | `indec:ipi_manufacturero:ae9e96f6e33e` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Autopartes | `indec:ipi_manufacturero:25fb989e4c18` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Equipos eléctricos | `indec:ipi_manufacturero:e9f13b494ae9` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Aparatos de uso doméstico | `indec:ipi_manufacturero:c7c16aa8d3e8` | Nivel | INDEC | Mensual | 09/2026 | vigente |

### Inflación

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Inflación mensual – Nivel general | columnas | Var. % mensual | `indec:ipc_nacional:326e318d964e` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| Inflación interanual: nivel general y núcleo | linea | Nivel general | `indec:ipc_nacional:ba6f87b87214` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Núcleo | `indec:ipc_nacional:52d4f1f3984e` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| Inflación mensual por categoría | linea | Nivel general | `indec:ipc_nacional:326e318d964e` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Núcleo | `indec:ipc_nacional:72fcecabf281` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Regulados | `indec:ipc_nacional:d7a90178cf5d` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Estacionales | `indec:ipc_nacional:2629822b4802` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| Variación mensual por división (último mes) | barras | Nivel general | `indec:ipc_nacional:326e318d964e` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Alimentos y bebidas no alcohólicas | `indec:ipc_nacional:c3e2a00bc3ee` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Bebidas alcohólicas y tabaco | `indec:ipc_nacional:4f51610f353a` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Prendas de vestir y calzado | `indec:ipc_nacional:572c08b90f25` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Vivienda, agua, electricidad y gas | `indec:ipc_nacional:bb84a79e7693` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Equipamiento del hogar | `indec:ipc_nacional:ca029d9f6dab` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Salud | `indec:ipc_nacional:ec296788b5bf` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Transporte | `indec:ipc_nacional:9759d4d75460` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Comunicación | `indec:ipc_nacional:c9125c3a80a8` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Recreación y cultura | `indec:ipc_nacional:c0c2e7c24d44` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Educación | `indec:ipc_nacional:a742364f81cb` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Restaurantes y hoteles | `indec:ipc_nacional:6d4eaae33618` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Bienes y servicios varios | `indec:ipc_nacional:90069f57cd65` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| Variación interanual por división | barras | Nivel general | `indec:ipc_nacional:ba6f87b87214` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Alimentos y bebidas no alcohólicas | `indec:ipc_nacional:14505a9e1264` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Bebidas alcohólicas y tabaco | `indec:ipc_nacional:c5c71ae27b2f` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Prendas de vestir y calzado | `indec:ipc_nacional:b3b0f49f5319` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Vivienda, agua, electricidad y gas | `indec:ipc_nacional:8ea0f09c10ed` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Equipamiento del hogar | `indec:ipc_nacional:9d354675cad0` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Salud | `indec:ipc_nacional:f0ba64c2f462` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Transporte | `indec:ipc_nacional:be964fdc9d87` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Comunicación | `indec:ipc_nacional:629e118a0f39` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Recreación y cultura | `indec:ipc_nacional:cfe83c10566f` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Educación | `indec:ipc_nacional:e1905de1cdb3` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Restaurantes y hoteles | `indec:ipc_nacional:449e6a9334c6` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Bienes y servicios varios | `indec:ipc_nacional:20f2b4f55e30` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| Variación mensual por región | barras | Nacional | `indec:ipc_nacional:326e318d964e` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | GBA | `indec:ipc_nacional:feff5f95f2ce` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Pampeana | `indec:ipc_nacional:2032ec89aac5` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Noreste | `indec:ipc_nacional:367a60cfe3bd` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Noroeste | `indec:ipc_nacional:c7dc83ff6a42` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Cuyo | `indec:ipc_nacional:78ce71ac8910` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Patagonia | `indec:ipc_nacional:ab9051929d2a` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| Bienes y servicios: variación interanual | linea | Bienes | `indec:ipc_nacional:df39c23ea236` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Servicios | `indec:ipc_nacional:3d6a59c37554` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| Inflación acumulada en el año | linea | Nacional | `indec:ipc_nacional:1cd88c30dc33` | Nivel | INDEC | Mensual | 10/2026 | vigente |

### Observatorio de precios

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Precios promedio de productos seleccionados | tabla_sub | Subcategoría `observatorio_precios` | – | – | – | – | – | – |

### Mayoristas y costos

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Precios mayoristas: variación interanual | linea | IPIM (mayoristas internos) | `indec:sipm_precios_mayoristas:df4e35d96d53` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | IPIB (básicos internos) | `indec:sipm_precios_mayoristas:d75ef5f18f8f` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | IPP (productor) | `indec:sipm_precios_mayoristas:3b957f6b89c0` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| IPIM por rubro: variación interanual | barras | Nivel general | `indec:sipm_precios_mayoristas:df4e35d96d53` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Productos primarios | `indec:sipm_precios_mayoristas:9d94ea4a2fc1` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Agrícolas | `indec:sipm_precios_mayoristas:11f4ff102307` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Ganaderos | `indec:sipm_precios_mayoristas:b5d4c82b26f0` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Frutas | `indec:sipm_precios_mayoristas:f2e9e3d9dd54` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Harinas | `indec:sipm_precios_mayoristas:9e4654c6d263` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Azúcar | `indec:sipm_precios_mayoristas:655ace44c6ab` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Tabaco | `indec:sipm_precios_mayoristas:332a563c6b29` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Cervezas | `indec:sipm_precios_mayoristas:7cafd6327e01` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Calzado | `indec:sipm_precios_mayoristas:c78a24ae5d4d` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Papeles | `indec:sipm_precios_mayoristas:31667841ed8b` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| Costo de la construcción: variación interanual | linea | Nivel general | `indec:icc_precios_construccion:b146dde84342` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Materiales | `indec:icc_precios_construccion:3eb9f8eccce8` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Mano de obra | `indec:icc_precios_construccion:aac6a2efb826` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Gastos generales | `indec:icc_precios_construccion:88c3d0240649` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| Costo de la construcción por capítulo: variación interanual | barras | Nivel general | `indec:icc_precios_construccion:b146dde84342` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Mano de obra | `indec:icc_precios_construccion:aac6a2efb826` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Materiales | `indec:icc_precios_construccion:3eb9f8eccce8` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Gastos generales | `indec:icc_precios_construccion:88c3d0240649` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Albañilería | `indec:icc_precios_construccion:a5132d08f2fb` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Estructura | `indec:icc_precios_construccion:a88f994a2d1e` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Instalación eléctrica | `indec:icc_precios_construccion:b9847be0a83b` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Instalación sanitaria | `indec:icc_precios_construccion:59aaba8391d5` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Instalación de gas | `indec:icc_precios_construccion:b787e67d25c7` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Carpintería de madera | `indec:icc_precios_construccion:c9aecb7fac20` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Carpintería metálica | `indec:icc_precios_construccion:f434cd7c415b` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Ascensores | `indec:icc_precios_construccion:3ca948384e4b` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Movimiento de tierra | `indec:icc_precios_construccion:dd3b8dfa4e82` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Pintura | `indec:icc_precios_construccion:1c996fb619f1` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| Mayoristas vs. consumidor: variación interanual | linea | Mayoristas (IPIM) | `indec:sipm_precios_mayoristas:df4e35d96d53` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Consumidor (IPC) | `indec:ipc_nacional:ba6f87b87214` | Nivel | INDEC | Mensual | 10/2026 | vigente |

### Empleo

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Tasas del mercado de trabajo | linea | Actividad | `indec:mercado_trabajo_eph:93b6e630cfaf` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Empleo | `indec:mercado_trabajo_eph:8cc189d1e031` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| Desocupación y subocupación | linea | Desocupación | `indec:mercado_trabajo_eph:6c61e8e81752` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| ″ | ″ | Subocupación | `indec:mercado_trabajo_eph:f087dc6376f5` | Nivel | INDEC | Trimestral | 04/2026 | vigente |
| Informalidad: asalariados sin descuento jubilatorio | linea | Empleo informal | `indec:mercado_trabajo_eph:d84d145c712f` | Nivel | INDEC | Trimestral | 04/2026 | vigente |

### Salarios e ingresos

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Salario real (salario / IPC) | ratio | Total | `indec:indice_salarios:a2b6ae4d01cf` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Privado registrado | `indec:indice_salarios:cf95317b0cb1` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Público | `indec:indice_salarios:c0a0915414e6` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | No registrado | `indec:indice_salarios:7b919d60f38b` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| Salarios: variación interanual por sector | linea | Total | `indec:indice_salarios:cdcdfee9b68d` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Privado registrado | `indec:indice_salarios:0af84794b00c` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | Público | `indec:indice_salarios:0d6c358c3bda` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | No registrado | `indec:indice_salarios:da5ccf1590ab` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| Salarios registrados vs. inflación: variación interanual | linea | Salarios registrados | `indec:indice_salarios:c1f77dddfb60` | Nivel | INDEC | Mensual | 09/2026 | vigente |
| ″ | ″ | IPC | `indec:ipc_nacional:ba6f87b87214` | Nivel | INDEC | Mensual | 10/2026 | vigente |

### Pobreza y canastas

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Pobreza e indigencia (personas) | linea | Pobreza | `indec:pobreza_eph:cd2368c5b2a4` | Nivel | INDEC | Semestral | 01/2026 | vigente |
| ″ | ″ | Indigencia | `indec:pobreza_eph:a9271116c620` | Nivel | INDEC | Semestral | 01/2026 | vigente |
| Pobreza e indigencia (hogares) | linea | Pobreza | `indec:pobreza_eph:b907dda306db` | Nivel | INDEC | Semestral | 01/2026 | vigente |
| ″ | ″ | Indigencia | `indec:pobreza_eph:0dddc1c9648b` | Nivel | INDEC | Semestral | 01/2026 | vigente |
| Canastas básicas por adulto equivalente | linea | Canasta básica alimentaria | `indec:valorizacion_canastas_cba_cbt:2a85c27cd748` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Canasta básica total | `indec:valorizacion_canastas_cba_cbt:1a22a63127e9` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| Canasta básica total a pesos constantes | linea | CBT | `indec:valorizacion_canastas_cba_cbt:1a22a63127e9` | A pesos constantes (IPC) | INDEC | Mensual | 10/2026 | vigente |
| Canasta de crianza por edad (último mes) | barras | Menores de 1 año | `indec:canasta-crianza:534ab59b85e4` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | 1 a 3 años | `indec:canasta-crianza:53e2cd2f3900` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | 4 a 5 años | `indec:canasta-crianza:de3aba7c6fb2` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | 6 a 12 años | `indec:canasta-crianza:4b5474ab15fd` | Nivel | INDEC | Mensual | 10/2026 | vigente |

### Situación fiscal

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Ingresos y gastos del Gobierno (Banco Mundial, anual) | multiples | Ingresos (% del PBI) | `wb:GC.REV.XGRT.GD.ZS` | Nivel | Banco Mundial | Anual | 2024 | vigente |
| ″ | ″ | Gastos (% del PBI) | `wb:GC.XPN.TOTL.GD.ZS` | Nivel | Banco Mundial | Anual | 2023 | historica |

### Comparación internacional

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Argentina en indicadores del Banco Mundial | multiples | Crecimiento del PBI (% anual) | `wb:NY.GDP.MKTP.KD.ZG` | Nivel | Banco Mundial | Anual | 2025 | vigente |
| ″ | ″ | PBI per cápita (USD de 2015) | `wb:NY.GDP.PCAP.KD` | Nivel | Banco Mundial | Anual | 2025 | vigente |
| ″ | ″ | Inflación (% anual) | `wb:FP.CPI.TOTL.ZG` | Nivel | Banco Mundial | Anual | 2024 | vigente |
| ″ | ″ | Desempleo (% de la fuerza laboral) | `wb:SL.UEM.TOTL.ZS` | Nivel | Banco Mundial | Anual | 2025 | vigente |
| ″ | ″ | Inversión (% del PBI) | `wb:NE.GDI.TOTL.ZS` | Nivel | Banco Mundial | Anual | 2025 | vigente |
| ″ | ″ | Consumo privado (% del PBI) | `wb:NE.CON.PRVT.ZS` | Nivel | Banco Mundial | Anual | 2025 | vigente |
| ″ | ″ | Exportaciones (% del PBI) | `wb:NE.EXP.GNFS.ZS` | Nivel | Banco Mundial | Anual | 2025 | vigente |
| ″ | ″ | Cuenta corriente (% del PBI) | `wb:BN.CAB.XOKA.GD.ZS` | Nivel | Banco Mundial | Anual | 2025 | vigente |
| ″ | ″ | Deuda externa (% del INB) | `wb:DT.DOD.DECT.GN.ZS` | Nivel | Banco Mundial | Anual | 2025 | vigente |
| ″ | ″ | Índice de Gini | `wb:SI.POV.GINI` | Nivel | Banco Mundial | Anual | 2024 | vigente |

## Comercio exterior

Exportaciones, importaciones y socios comerciales de Argentina desde 1986.

### Resumen

**Tarjetas:** Exportaciones de bienes (mes) (`indec:comercio_exterior_exportacion_bienes:valor_FOB:total`); Importaciones de bienes (mes) (`indec:comercio_exterior_importacion_bienes:valor_CIF:total`); Tipo de cambio real multilateral (`bcra:itcrm`); Expo. productos primarios (`indec:comercio_exterior_exportacion_bienes:valor_FOB:rubro_cod_1`); Expo. manufacturas de origen agropecuario (`indec:comercio_exterior_exportacion_bienes:valor_FOB:rubro_cod_2`); Expo. manufacturas de origen industrial (`indec:comercio_exterior_exportacion_bienes:valor_FOB:rubro_cod_3`); Expo. combustibles y energía (`indec:comercio_exterior_exportacion_bienes:valor_FOB:rubro_cod_4`); Impo. bienes de capital (`indec:comercio_exterior_importacion_bienes:valor_CIF:uso_economico_cod_1`); Impo. bienes intermedios (`indec:comercio_exterior_importacion_bienes:valor_CIF:uso_economico_cod_2`); Impo. bienes de consumo (`indec:comercio_exterior_importacion_bienes:valor_CIF:uso_economico_cod_5`)

### Balanza comercial

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Exportaciones e importaciones mensuales | linea | Exportaciones (FOB) | `indec:comercio_exterior_exportacion_bienes:valor_FOB:total` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Importaciones (CIF) | `indec:comercio_exterior_importacion_bienes:valor_CIF:total` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| Saldo comercial mensual | columnas | Saldo | `indec:comercio_exterior_exportacion_bienes:valor_FOB:total` | Diferencia entre series con `indec:comercio_exterior_importacion_bienes:valor_CIF:total` | INDEC | Mensual | 10/2026 | vigente |
| Comercio acumulado en 12 meses | linea | Exportaciones | `indec:comercio_exterior_exportacion_bienes:valor_FOB:total` | Suma móvil 12 meses | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Importaciones | `indec:comercio_exterior_importacion_bienes:valor_CIF:total` | Suma móvil 12 meses | INDEC | Mensual | 10/2026 | vigente |
| Saldo comercial acumulado en 12 meses | columnas | Saldo 12 meses | `indec:comercio_exterior_exportacion_bienes:valor_FOB:total` | Suma móvil 12 meses → Diferencia entre series con `indec:comercio_exterior_importacion_bienes:valor_CIF:total` | INDEC | Mensual | 10/2026 | vigente |
| Variación interanual del comercio | linea | Exportaciones | `indec:comercio_exterior_exportacion_bienes:valor_FOB:total` | Variación % interanual | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Importaciones | `indec:comercio_exterior_importacion_bienes:valor_CIF:total` | Variación % interanual | INDEC | Mensual | 10/2026 | vigente |

### Exportaciones

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Exportaciones por gran rubro: últimos 12 meses | barras | Productos primarios | `indec:comercio_exterior_exportacion_bienes:valor_FOB:rubro_cod_1` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Manufacturas de origen agropecuario (MOA) | `indec:comercio_exterior_exportacion_bienes:valor_FOB:rubro_cod_2` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Manufacturas de origen industrial (MOI) | `indec:comercio_exterior_exportacion_bienes:valor_FOB:rubro_cod_3` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Combustibles y energía | `indec:comercio_exterior_exportacion_bienes:valor_FOB:rubro_cod_4` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Confidencial | `indec:comercio_exterior_exportacion_bienes:valor_FOB:rubro_cod_9` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| Exportaciones por gran rubro (acumulado 12 meses) | linea | Productos primarios | `indec:comercio_exterior_exportacion_bienes:valor_FOB:rubro_cod_1` | Suma móvil 12 meses | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Manufacturas de origen agropecuario (MOA) | `indec:comercio_exterior_exportacion_bienes:valor_FOB:rubro_cod_2` | Suma móvil 12 meses | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Manufacturas de origen industrial (MOI) | `indec:comercio_exterior_exportacion_bienes:valor_FOB:rubro_cod_3` | Suma móvil 12 meses | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Combustibles y energía | `indec:comercio_exterior_exportacion_bienes:valor_FOB:rubro_cod_4` | Suma móvil 12 meses | INDEC | Mensual | 10/2026 | vigente |
| Principales productos exportados (subrubros): últimos 12 meses | barras | Grupo por prefijo de ID `indec:comercio_exterior_exportacion_bienes:valor_FOB:subrubro_cod_*` | – | – | – | – | – | – |
| Precio implícito de exportación (valor unitario) | linea | Total | `indec:comercio_exterior_exportacion_bienes:valor_FOB:total` | Cociente entre series con `indec:comercio_exterior_exportacion_bienes:Peso_Neto:total` | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Productos primarios | `indec:comercio_exterior_exportacion_bienes:valor_FOB:rubro_cod_1` | Cociente entre series con `indec:comercio_exterior_exportacion_bienes:Peso_Neto:rubro_cod_1` | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Manufacturas de origen agropecuario (MOA) | `indec:comercio_exterior_exportacion_bienes:valor_FOB:rubro_cod_2` | Cociente entre series con `indec:comercio_exterior_exportacion_bienes:Peso_Neto:rubro_cod_2` | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Manufacturas de origen industrial (MOI) | `indec:comercio_exterior_exportacion_bienes:valor_FOB:rubro_cod_3` | Cociente entre series con `indec:comercio_exterior_exportacion_bienes:Peso_Neto:rubro_cod_3` | INDEC | Mensual | 10/2026 | vigente |
| Cantidades exportadas (peso neto, acumulado 12 meses) | linea | Total | `indec:comercio_exterior_exportacion_bienes:Peso_Neto:total` | Suma móvil 12 meses | INDEC | Mensual | 10/2026 | vigente |

### Importaciones

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Importaciones por uso económico: últimos 12 meses | barras | Bienes de capital | `indec:comercio_exterior_importacion_bienes:valor_CIF:uso_economico_cod_1` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Bienes intermedios | `indec:comercio_exterior_importacion_bienes:valor_CIF:uso_economico_cod_2` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Combustibles y lubricantes | `indec:comercio_exterior_importacion_bienes:valor_CIF:uso_economico_cod_3` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Piezas y accesorios para bienes de capital | `indec:comercio_exterior_importacion_bienes:valor_CIF:uso_economico_cod_4` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Bienes de consumo | `indec:comercio_exterior_importacion_bienes:valor_CIF:uso_economico_cod_5` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Vehículos automotores de pasajeros | `indec:comercio_exterior_importacion_bienes:valor_CIF:uso_economico_cod_6` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Resto | `indec:comercio_exterior_importacion_bienes:valor_CIF:uso_economico_cod_9` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| Importaciones por uso económico (acumulado 12 meses) | linea | Bienes de capital | `indec:comercio_exterior_importacion_bienes:valor_CIF:uso_economico_cod_1` | Suma móvil 12 meses | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Bienes intermedios | `indec:comercio_exterior_importacion_bienes:valor_CIF:uso_economico_cod_2` | Suma móvil 12 meses | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Combustibles y lubricantes | `indec:comercio_exterior_importacion_bienes:valor_CIF:uso_economico_cod_3` | Suma móvil 12 meses | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Piezas y accesorios para bienes de capital | `indec:comercio_exterior_importacion_bienes:valor_CIF:uso_economico_cod_4` | Suma móvil 12 meses | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Bienes de consumo | `indec:comercio_exterior_importacion_bienes:valor_CIF:uso_economico_cod_5` | Suma móvil 12 meses | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Vehículos automotores de pasajeros | `indec:comercio_exterior_importacion_bienes:valor_CIF:uso_economico_cod_6` | Suma móvil 12 meses | INDEC | Mensual | 10/2026 | vigente |
| Importaciones por gran categoría económica: últimos 12 meses | barras | Grupo por prefijo de ID `indec:comercio_exterior_importacion_bienes:valor_CIF:gce_cod_*` | – | – | – | – | – | – |
| Precio implícito de importación (valor unitario) | linea | Total | `indec:comercio_exterior_importacion_bienes:valor_CIF:total` | Cociente entre series con `indec:comercio_exterior_importacion_bienes:peso_neto:total` | INDEC | Mensual | 10/2026 | vigente |

### Socios comerciales

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Principales destinos de exportación: últimos 12 meses | barras | Grupo por prefijo de ID `indec:comercio_exterior_exportacion_bienes:valor_FOB:pais_cod_*` | – | – | – | – | – | – |
| Principales orígenes de importación: últimos 12 meses | barras | Grupo por prefijo de ID `indec:comercio_exterior_importacion_bienes:valor_CIF:pais_cod_*` | – | – | – | – | – | – |
| Exportaciones a los principales socios (acumulado 12 meses) | linea | Brasil | `indec:comercio_exterior_exportacion_bienes:valor_FOB:pais_cod_BR` | Suma móvil 12 meses | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | China | `indec:comercio_exterior_exportacion_bienes:valor_FOB:pais_cod_CN` | Suma móvil 12 meses | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Estados Unidos | `indec:comercio_exterior_exportacion_bienes:valor_FOB:pais_cod_US` | Suma móvil 12 meses | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Chile | `indec:comercio_exterior_exportacion_bienes:valor_FOB:pais_cod_CL` | Suma móvil 12 meses | INDEC | Mensual | 10/2026 | vigente |
| Saldo comercial bilateral (acumulado 12 meses) | linea | Brasil | `indec:comercio_exterior_exportacion_bienes:valor_FOB:pais_cod_BR` | Suma móvil 12 meses → Diferencia entre series con `indec:comercio_exterior_importacion_bienes:valor_CIF:pais_cod_BR` | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | China | `indec:comercio_exterior_exportacion_bienes:valor_FOB:pais_cod_CN` | Suma móvil 12 meses → Diferencia entre series con `indec:comercio_exterior_importacion_bienes:valor_CIF:pais_cod_CN` | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Estados Unidos | `indec:comercio_exterior_exportacion_bienes:valor_FOB:pais_cod_US` | Suma móvil 12 meses → Diferencia entre series con `indec:comercio_exterior_importacion_bienes:valor_CIF:pais_cod_US` | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Chile | `indec:comercio_exterior_exportacion_bienes:valor_FOB:pais_cod_CL` | Suma móvil 12 meses → Diferencia entre series con `indec:comercio_exterior_importacion_bienes:valor_CIF:pais_cod_CL` | INDEC | Mensual | 10/2026 | vigente |

### Competitividad

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Tipo de cambio real multilateral y bilaterales (promedio mensual) | linea | Multilateral | `bcra:itcrm` | Agregado mensual | BCRA | Diaria | 16/10/2026 | rezagada |
| ″ | ″ | Brasil | `bcra:itcrb_brasil` | Agregado mensual | BCRA | Diaria | 16/10/2026 | rezagada |
| ″ | ″ | Estados Unidos | `bcra:itcrb_estados_unidos` | Agregado mensual | BCRA | Diaria | 16/10/2026 | rezagada |
| ″ | ″ | China | `bcra:itcrb_china` | Agregado mensual | BCRA | Diaria | 16/10/2026 | rezagada |
| ″ | ″ | Zona euro | `bcra:itcrb_zona_euro` | Agregado mensual | BCRA | Diaria | 16/10/2026 | rezagada |
| Tipo de cambio real multilateral: serie larga | linea | ITCRM | `bcra:itcrm` | Agregado mensual | BCRA | Diaria | 16/10/2026 | rezagada |
| Tipo de cambio real multilateral: variación interanual | columnas | Var. % i.a. | `bcra:itcrm` | Agregado mensual → Variación % interanual | BCRA | Diaria | 16/10/2026 | rezagada |
| Tipo de cambio mayorista (nominal) | linea | Mayorista A3500 | `bcra:5` | Nivel | BCRA | Diaria | 04/12/2026 | vigente |
| Brecha cambiaria respecto del mayorista | linea | MEP | `adat:dolar_bolsa_venta` | Brecha % con `bcra:5` | ArgentinaDatos | Diaria | 08/12/2026 | vigente |
| ″ | ″ | CCL | `adat:dolar_contadoconliqui_venta` | Brecha % con `bcra:5` | ArgentinaDatos | Diaria | 08/12/2026 | vigente |
| ″ | ″ | Blue | `adat:dolar_blue_venta` | Brecha % con `bcra:5` | ArgentinaDatos | Diaria | 08/12/2026 | vigente |
| Exportaciones vs. tipo de cambio: variación interanual | linea | Exportaciones (USD) | `indec:comercio_exterior_exportacion_bienes:valor_FOB:total` | Variación % interanual | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Exportaciones (toneladas) | `indec:comercio_exterior_exportacion_bienes:Peso_Neto:total` | Variación % interanual | INDEC | Mensual | 10/2026 | vigente |

## Economías regionales

Observatorio de economías regionales y cadenas productivas: producción, precios, exportaciones, empleo y competitividad de 25 cadenas, con el contexto demográfico, de precios y fiscal de cada provincia.

### Resumen productivo

Paneles del observatorio de cadenas, generados por cadena desde `datos/observatorio.sqlite` (ver [OBSERVATORIO_REGIONAL.md](OBSERVATORIO_REGIONAL.md)).

### Cadenas

Paneles del observatorio de cadenas, generados por cadena desde `datos/observatorio.sqlite` (ver [OBSERVATORIO_REGIONAL.md](OBSERVATORIO_REGIONAL.md)).

### Producción

Paneles del observatorio de cadenas, generados por cadena desde `datos/observatorio.sqlite` (ver [OBSERVATORIO_REGIONAL.md](OBSERVATORIO_REGIONAL.md)).

### Precios y costos

Paneles del observatorio de cadenas, generados por cadena desde `datos/observatorio.sqlite` (ver [OBSERVATORIO_REGIONAL.md](OBSERVATORIO_REGIONAL.md)).

### Exportaciones

Paneles del observatorio de cadenas, generados por cadena desde `datos/observatorio.sqlite` (ver [OBSERVATORIO_REGIONAL.md](OBSERVATORIO_REGIONAL.md)).

### Empleo y empresas

Paneles del observatorio de cadenas, generados por cadena desde `datos/observatorio.sqlite` (ver [OBSERVATORIO_REGIONAL.md](OBSERVATORIO_REGIONAL.md)).

### Competitividad y rentabilidad

Paneles del observatorio de cadenas, generados por cadena desde `datos/observatorio.sqlite` (ver [OBSERVATORIO_REGIONAL.md](OBSERVATORIO_REGIONAL.md)).

### Panorama territorial

**Tarjetas:** Inflación mensual – GBA (`indec:ipc_nacional:feff5f95f2ce`); Inflación mensual – Pampeana (`indec:ipc_nacional:2032ec89aac5`); Inflación mensual – Noreste (`indec:ipc_nacional:367a60cfe3bd`); Inflación mensual – Noroeste (`indec:ipc_nacional:c7dc83ff6a42`); Inflación mensual – Cuyo (`indec:ipc_nacional:78ce71ac8910`); Inflación mensual – Patagonia (`indec:ipc_nacional:ab9051929d2a`)

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Población total del país | demo_total | Agregado demográfico calculado (portal/regional.py) | – | – | – | – | – | – |
| Población por provincia | barras_provincias | Agregado demográfico calculado (portal/regional.py) | – | – | – | – | – | – |

### Demografía

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Población total del país, 2022-2040 | demo_total | Agregado demográfico calculado (portal/regional.py) | – | – | – | – | – | – |
| Pirámide de población del país | piramide | Agregado demográfico calculado (portal/regional.py) | – | – | – | – | – | – |
| Indicadores demográficos del país | demo_indicadores | Agregado demográfico calculado (portal/regional.py) | – | – | – | – | – | – |
| Crecimiento proyectado de la población 2026-2040 | barras_provincias | Agregado demográfico calculado (portal/regional.py) | – | – | – | – | – | – |
| Población de 65 años y más por provincia | barras_provincias | Agregado demográfico calculado (portal/regional.py) | – | – | – | – | – | – |

### Perfil provincial

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Indicadores demográficos por provincia | tabla_provincias | Agregado demográfico calculado (portal/regional.py) | – | – | – | – | – | – |
| Pirámide de población | piramide | Agregado demográfico calculado (portal/regional.py) | – | – | – | – | – | – |
| Indicadores demográficos de la provincia | demo_indicadores | Agregado demográfico calculado (portal/regional.py) | – | – | – | – | – | – |
| Población por departamento | departamentos | Agregado demográfico calculado (portal/regional.py) | – | – | – | – | – | – |

### Precios regionales

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Inflación mensual por región | barras | Nacional | `indec:ipc_nacional:326e318d964e` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | GBA | `indec:ipc_nacional:feff5f95f2ce` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Pampeana | `indec:ipc_nacional:2032ec89aac5` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Noreste | `indec:ipc_nacional:367a60cfe3bd` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Noroeste | `indec:ipc_nacional:c7dc83ff6a42` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Cuyo | `indec:ipc_nacional:78ce71ac8910` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Patagonia | `indec:ipc_nacional:ab9051929d2a` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| Inflación acumulada en el año por región | barras | Nacional | `indec:ipc_nacional:1cd88c30dc33` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | GBA | `indec:ipc_nacional:71780813a54c` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Pampeana | `indec:ipc_nacional:778f8fcc7200` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Noreste | `indec:ipc_nacional:91a5196fd927` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Noroeste | `indec:ipc_nacional:062dc09edcb4` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Cuyo | `indec:ipc_nacional:e9abb0cb2927` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Patagonia | `indec:ipc_nacional:e7aecfacdd98` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| Inflación interanual por región | linea | Nacional | `indec:ipc_nacional:ba6f87b87214` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | GBA | `indec:ipc_nacional:4bff209167b1` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Pampeana | `indec:ipc_nacional:8d16bd993f90` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Noreste | `indec:ipc_nacional:de5087798304` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Noroeste | `indec:ipc_nacional:de343df33b25` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Cuyo | `indec:ipc_nacional:da27ecb32615` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Patagonia | `indec:ipc_nacional:e694a570a610` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| Nivel de precios por región | linea | Nacional | `indec:ipc_nacional:587e3d0910ce` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | GBA | `indec:ipc_nacional:e15a0c6a122a` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Pampeana | `indec:ipc_nacional:a409c19dc5e9` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Noreste | `indec:ipc_nacional:199e516ab036` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Noroeste | `indec:ipc_nacional:d883baabb705` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Cuyo | `indec:ipc_nacional:48e4f8c92442` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| ″ | ″ | Patagonia | `indec:ipc_nacional:5875daed06fe` | Nivel | INDEC | Mensual | 10/2026 | vigente |

### Federalismo fiscal

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Depósitos de los gobiernos provinciales en el sistema financiero (a pesos constantes) | linea | Gobiernos provinciales | `bcra:212` | A pesos constantes (IPC) | BCRA | Mensual | 09/2026 | vigente |
| ″ | ″ | Empresas y entes públicos provinciales | `bcra:216` | A pesos constantes (IPC) | BCRA | Mensual | 09/2026 | vigente |

## Economía monetaria

Mercado cambiario, reservas, agregados monetarios, tasas, crédito y depósitos.

### Resumen

**Tarjetas:** Reservas internacionales brutas (`bcra:1`); Dólar mayorista (A3500) (`bcra:5`); Dólar minorista (promedio) (`bcra:4`); Dólar MEP (`adat:dolar_bolsa_venta`); Dólar CCL (`adat:dolar_contadoconliqui_venta`); Dólar blue (`adat:dolar_blue_venta`); Riesgo país (`adat:riesgo_pais`); Base monetaria (`bcra:15`); M2 (`bcra:1233`); Tasa BADLAR privados (`bcra:7`); Tasa TAMAR privados (`bcra:44`); Depósitos totales en efectivo (`bcra:21`); Préstamos al sector privado (`bcra:26`); Expectativa de inflación 12m (REM) (`bcra:29`)

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Cotizaciones del dólar | linea | Mayorista (A3500) | `bcra:5` | Nivel | BCRA | Diaria | 04/12/2026 | vigente |
| ″ | ″ | Minorista (BCRA) | `bcra:4` | Nivel | BCRA | Diaria | 04/12/2026 | vigente |
| ″ | ″ | MEP | `adat:dolar_bolsa_venta` | Nivel | ArgentinaDatos | Diaria | 08/12/2026 | vigente |
| ″ | ″ | CCL | `adat:dolar_contadoconliqui_venta` | Nivel | ArgentinaDatos | Diaria | 08/12/2026 | vigente |
| ″ | ″ | Blue | `adat:dolar_blue_venta` | Nivel | ArgentinaDatos | Diaria | 08/12/2026 | vigente |
| Reservas internacionales brutas | linea | Reservas | `bcra:1` | Nivel | BCRA | Diaria | 02/12/2026 | vigente |

### Mercado cambiario

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Tipo de cambio mayorista y bandas cambiarias | linea | Mayorista (A3500) | `bcra:5` | Nivel | BCRA | Diaria | 04/12/2026 | vigente |
| ″ | ″ | Banda superior | `bcra:1188` | Nivel | BCRA | Diaria | 31/12/2026 | vigente |
| ″ | ″ | Banda inferior | `bcra:1187` | Nivel | BCRA | Diaria | 31/12/2026 | vigente |
| Cotizaciones del dólar | linea | Mayorista (A3500) | `bcra:5` | Nivel | BCRA | Diaria | 04/12/2026 | vigente |
| ″ | ″ | Minorista (BCRA) | `bcra:4` | Nivel | BCRA | Diaria | 04/12/2026 | vigente |
| ″ | ″ | MEP | `adat:dolar_bolsa_venta` | Nivel | ArgentinaDatos | Diaria | 08/12/2026 | vigente |
| ″ | ″ | CCL | `adat:dolar_contadoconliqui_venta` | Nivel | ArgentinaDatos | Diaria | 08/12/2026 | vigente |
| ″ | ″ | Blue | `adat:dolar_blue_venta` | Nivel | ArgentinaDatos | Diaria | 08/12/2026 | vigente |
| Brecha cambiaria respecto del mayorista | linea | MEP | `adat:dolar_bolsa_venta` | Brecha % con `bcra:5` | ArgentinaDatos | Diaria | 08/12/2026 | vigente |
| ″ | ″ | CCL | `adat:dolar_contadoconliqui_venta` | Brecha % con `bcra:5` | ArgentinaDatos | Diaria | 08/12/2026 | vigente |
| ″ | ″ | Blue | `adat:dolar_blue_venta` | Brecha % con `bcra:5` | ArgentinaDatos | Diaria | 08/12/2026 | vigente |
| Dólar mayorista vs. inflación: variación interanual | linea | Dólar mayorista | `bcra:5` | Variación % interanual | BCRA | Diaria | 04/12/2026 | vigente |
| ″ | ″ | IPC | `indec:ipc_nacional:ba6f87b87214` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| Monedas: variación interanual de su cotización en pesos | barras | Dólar (EE. UU.) | `bcrafx:USD` | Variación % interanual | BCRA Cambiario | Diaria | 04/12/2026 | vigente |
| ″ | ″ | Euro | `bcrafx:EUR` | Variación % interanual | BCRA Cambiario | Diaria | 04/12/2026 | vigente |
| ″ | ″ | Real (Brasil) | `bcrafx:BRL` | Variación % interanual | BCRA Cambiario | Diaria | 04/12/2026 | vigente |
| ″ | ″ | Yuan (China) | `bcrafx:CNY` | Variación % interanual | BCRA Cambiario | Diaria | 04/12/2026 | vigente |
| ″ | ″ | Libra esterlina | `bcrafx:GBP` | Variación % interanual | BCRA Cambiario | Diaria | 04/12/2026 | vigente |
| ″ | ″ | Yen (Japón) | `bcrafx:JPY` | Variación % interanual | BCRA Cambiario | Diaria | 04/12/2026 | vigente |
| ″ | ″ | Peso chileno | `bcrafx:CLP` | Variación % interanual | BCRA Cambiario | Diaria | 04/12/2026 | vigente |
| ″ | ″ | Peso uruguayo | `bcrafx:UYU` | Variación % interanual | BCRA Cambiario | Diaria | 04/12/2026 | vigente |
| ″ | ″ | Guaraní | `bcrafx:PYG` | Variación % interanual | BCRA Cambiario | Diaria | 04/12/2026 | vigente |
| ″ | ″ | Peso mexicano | `bcrafx:MXP` | Variación % interanual | BCRA Cambiario | Diaria | 04/12/2026 | vigente |
| ″ | ″ | Franco suizo | `bcrafx:CHF` | Variación % interanual | BCRA Cambiario | Diaria | 04/12/2026 | vigente |
| Riesgo país (EMBI) | linea | Riesgo país | `adat:riesgo_pais` | Nivel | ArgentinaDatos | Diaria | 07/12/2026 | vigente |

### Reservas

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Reservas internacionales brutas | linea | Reservas | `bcra:1` | Nivel | BCRA | Diaria | 02/12/2026 | vigente |
| Compras netas de divisas del BCRA (por mes) | columnas | Compras netas | `bcra:78` | Agregado mensual | BCRA | Diaria | 01/12/2026 | vigente |
| Variación de reservas por factor (por mes) | multiples | Compra de divisas | `bcra:78` | Agregado mensual | BCRA | Diaria | 01/12/2026 | vigente |
| ″ | ″ | Organismos internacionales | `bcra:79` | Agregado mensual | BCRA | Diaria | 01/12/2026 | vigente |
| ″ | ″ | Otras operaciones del sector público | `bcra:80` | Agregado mensual | BCRA | Diaria | 01/12/2026 | vigente |
| ″ | ″ | Efectivo mínimo | `bcra:81` | Agregado mensual | BCRA | Diaria | 01/12/2026 | vigente |
| Tipo de cambio implícito (base monetaria / reservas) vs. mayorista | linea | Base / reservas | `bcra:15` | Cociente entre series con `bcra:1` | BCRA | Diaria | 02/12/2026 | vigente |
| ″ | ″ | Mayorista (A3500) | `bcra:5` | Nivel | BCRA | Diaria | 04/12/2026 | vigente |

### Agregados monetarios

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Agregados monetarios a pesos constantes | linea | Base monetaria | `bcra:15` | A pesos constantes (IPC) | BCRA | Diaria | 02/12/2026 | vigente |
| ″ | ″ | M2 | `bcra:1233` | A pesos constantes (IPC) | BCRA | Diaria | 02/12/2026 | vigente |
| ″ | ″ | M3 | `bcra:1234` | A pesos constantes (IPC) | BCRA | Diaria | 02/12/2026 | vigente |
| Agregados monetarios: variación real interanual | linea | Base monetaria | `bcra:15` | A pesos constantes (IPC) → Variación % interanual | BCRA | Diaria | 02/12/2026 | vigente |
| ″ | ″ | M2 privado | `bcra:1239` | A pesos constantes (IPC) → Variación % interanual | BCRA | Diaria | 02/12/2026 | vigente |
| ″ | ″ | M3 | `bcra:1234` | A pesos constantes (IPC) → Variación % interanual | BCRA | Diaria | 02/12/2026 | vigente |
| Componentes de la base monetaria a pesos constantes | multiples | Billetes y monedas en poder del público | `bcra:17` | A pesos constantes (IPC) | BCRA | Diaria | 02/12/2026 | vigente |
| ″ | ″ | Efectivo en entidades financieras | `bcra:18` | A pesos constantes (IPC) | BCRA | Diaria | 02/12/2026 | vigente |
| ″ | ″ | Cuentas corrientes de los bancos en el BCRA | `bcra:19` | A pesos constantes (IPC) | BCRA | Diaria | 02/12/2026 | vigente |
| Base monetaria en dólares | linea | Base monetaria | `bcra:15` | En dólares (mayorista) | BCRA | Diaria | 02/12/2026 | vigente |
| Factores de explicación de la base monetaria (por mes) | multiples | Compras de divisas al sector privado | `bcra:47` | Agregado mensual | BCRA | Diaria | 01/12/2026 | vigente |
| ″ | ″ | Compras de divisas al Tesoro | `bcra:48` | Agregado mensual | BCRA | Diaria | 01/12/2026 | vigente |
| ″ | ″ | Otras operaciones con el Tesoro | `bcra:51` | Agregado mensual | BCRA | Diaria | 01/12/2026 | vigente |
| ″ | ″ | Operaciones de pases | `bcra:52` | Agregado mensual | BCRA | Diaria | 01/12/2026 | vigente |
| ″ | ″ | Intereses de pases, LELIQ y redescuentos | `bcra:55` | Agregado mensual | BCRA | Diaria | 01/12/2026 | vigente |
| ″ | ″ | Otras operaciones | `bcra:59` | Agregado mensual | BCRA | Diaria | 01/12/2026 | vigente |

### Tasas de interés

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Tasas de interés de referencia (TNA) | linea | TAMAR privados | `bcra:44` | Nivel | BCRA | Diaria | 03/12/2026 | vigente |
| ″ | ″ | BADLAR privados | `bcra:7` | Nivel | BCRA | Diaria | 03/12/2026 | vigente |
| ″ | ″ | BAIBAR (interbancaria) | `bcra:11` | Nivel | BCRA | Diaria | 03/12/2026 | vigente |
| ″ | ″ | Plazo fijo 30 días | `bcra:12` | Nivel | BCRA | Diaria | 03/12/2026 | vigente |
| Tasas activas (TNA) | linea | Adelantos en cuenta corriente | `bcra:13` | Nivel | BCRA | Diaria | 03/12/2026 | vigente |
| ″ | ″ | Préstamos personales | `bcra:14` | Nivel | BCRA | Diaria | 03/12/2026 | vigente |
| ″ | ″ | Tarjetas de crédito | `bcra:1215` | Nivel | BCRA | Mensual | 11/2026 | vigente |
| ″ | ″ | Hipotecarios UVA (sobre capital ajustado) | `bcra:1240` | Nivel | BCRA | Mensual | 11/2026 | vigente |
| Tasa real esperada (ex ante) | linea | TAMAR | `bcra:45` | Tasa real (Fisher) con `bcra:29` | BCRA | Diaria | 03/12/2026 | vigente |
| ″ | ″ | BADLAR | `bcra:35` | Tasa real (Fisher) con `bcra:29` | BCRA | Diaria | 03/12/2026 | vigente |
| Tasas efectivas anuales vs. inflación | linea | TAMAR (TEA) | `bcra:45` | Nivel | BCRA | Diaria | 03/12/2026 | vigente |
| ″ | ″ | BADLAR (TEA) | `bcra:35` | Nivel | BCRA | Diaria | 03/12/2026 | vigente |
| ″ | ″ | Inflación esperada (REM) | `bcra:29` | Nivel | BCRA | Mensual | 11/2026 | vigente |
| ″ | ″ | Inflación interanual (IPC) | `indec:ipc_nacional:ba6f87b87214` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| Liquidez de las entidades financieras en pesos | linea | Liquidez | `bcra:1221` | Nivel | BCRA | Diaria | 02/12/2026 | vigente |

### Crédito

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Préstamos al sector privado a pesos constantes | linea | Préstamos en pesos | `bcra:26` | A pesos constantes (IPC) | BCRA | Diaria | 02/12/2026 | vigente |
| Préstamos en pesos por línea: variación real interanual | linea | Total | `bcra:26` | A pesos constantes (IPC) → Variación % interanual | BCRA | Diaria | 02/12/2026 | vigente |
| ″ | ″ | Adelantos y documentos | `bcra:1235` | A pesos constantes (IPC) → Variación % interanual | BCRA | Diaria | 02/12/2026 | vigente |
| ″ | ″ | Personales y tarjetas | `bcra:1236` | A pesos constantes (IPC) → Variación % interanual | BCRA | Diaria | 02/12/2026 | vigente |
| ″ | ″ | Hipotecarios y prendarios | `bcra:1237` | A pesos constantes (IPC) → Variación % interanual | BCRA | Diaria | 02/12/2026 | vigente |
| Préstamos en pesos por línea a pesos constantes | multiples | Adelantos y documentos | `bcra:1235` | A pesos constantes (IPC) | BCRA | Diaria | 02/12/2026 | vigente |
| ″ | ″ | Personales y tarjetas | `bcra:1236` | A pesos constantes (IPC) | BCRA | Diaria | 02/12/2026 | vigente |
| ″ | ″ | Hipotecarios y prendarios | `bcra:1237` | A pesos constantes (IPC) | BCRA | Diaria | 02/12/2026 | vigente |
| ″ | ″ | Otros | `bcra:1238` | A pesos constantes (IPC) | BCRA | Diaria | 02/12/2026 | vigente |
| Préstamos en dólares al sector privado | linea | Préstamos en USD | `bcra:1355` | Nivel | BCRA | Diaria | 02/12/2026 | vigente |
| Préstamos en % de los depósitos en pesos | linea | Préstamos / depósitos | `bcra:26` | Participación % con `bcra:21` | BCRA | Diaria | 02/12/2026 | vigente |

### Depósitos

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Depósitos en pesos a pesos constantes | linea | Total | `bcra:21` | A pesos constantes (IPC) | BCRA | Diaria | 02/12/2026 | vigente |
| ″ | ″ | A la vista, sector privado | `bcra:1241` | A pesos constantes (IPC) | BCRA | Diaria | 02/12/2026 | vigente |
| ″ | ″ | A plazo, sector privado | `bcra:1242` | A pesos constantes (IPC) | BCRA | Diaria | 02/12/2026 | vigente |
| Depósitos en pesos: variación real interanual | linea | Total | `bcra:21` | A pesos constantes (IPC) → Variación % interanual | BCRA | Diaria | 02/12/2026 | vigente |
| ″ | ″ | A la vista, privado | `bcra:1241` | A pesos constantes (IPC) → Variación % interanual | BCRA | Diaria | 02/12/2026 | vigente |
| ″ | ″ | A plazo, privado | `bcra:1242` | A pesos constantes (IPC) → Variación % interanual | BCRA | Diaria | 02/12/2026 | vigente |
| Depósitos por tipo de cuenta a pesos constantes | multiples | Cuentas corrientes | `bcra:22` | A pesos constantes (IPC) | BCRA | Diaria | 02/12/2026 | vigente |
| ″ | ″ | Cajas de ahorro | `bcra:23` | A pesos constantes (IPC) | BCRA | Diaria | 02/12/2026 | vigente |
| ″ | ″ | Plazo fijo e inversiones | `bcra:24` | A pesos constantes (IPC) | BCRA | Diaria | 02/12/2026 | vigente |
| Depósitos en dólares (total de sectores) | linea | Depósitos en USD | `bcra:1414` | Nivel | BCRA | Diaria | 02/12/2026 | vigente |
| Tasas de plazo fijo (TNA) | linea | En pesos | `bcra:1189` | Nivel | BCRA | Diaria | 03/12/2026 | vigente |
| ″ | ″ | En pesos, personas humanas | `bcra:1190` | Nivel | BCRA | Diaria | 03/12/2026 | vigente |
| ″ | ″ | UVA | `bcra:1227` | Nivel | BCRA | Diaria | 03/12/2026 | vigente |
| ″ | ″ | En dólares | `bcra:1193` | Nivel | BCRA | Diaria | 03/12/2026 | vigente |

### Expectativas (REM)

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Inflación esperada (REM) vs. inflación observada | linea | Esperada próximos 12 meses (REM) | `bcra:29` | Nivel | BCRA | Mensual | 11/2026 | vigente |
| ″ | ″ | Observada últimos 12 meses (IPC) | `indec:ipc_nacional:ba6f87b87214` | Nivel | INDEC | Mensual | 10/2026 | vigente |
| Tasa real esperada (ex ante) | linea | TAMAR | `bcra:45` | Tasa real (Fisher) con `bcra:29` | BCRA | Diaria | 03/12/2026 | vigente |

### Tasas judiciales y de ajuste

| Panel | Tipo | Indicador | ID | Operación | Fuente | Frec. | Último dato | Estado |
|---|---|---|---|---|---|---|---|---|
| Tasas de uso judicial: rendimiento de los últimos 12 meses | linea | Tasa pasiva (Com. P 14.290) | `bcra:43` | Rendimiento 12 meses | BCRA | Diaria | 09/12/2026 | vigente |
| ″ | ″ | Intereses moratorios (CCC art. 768 c) | `bcra:1197` | Rendimiento 12 meses | BCRA | Diaria | 09/12/2026 | vigente |
| ″ | ″ | Tasa pasiva Ley 27.802 | `bcra:1198` | Rendimiento 12 meses | BCRA | Diaria | 09/12/2026 | vigente |
| Tasas de uso judicial: porcentaje acumulado | multiples | Tasa pasiva (Com. P 14.290), desde 1991 | `bcra:43` | Nivel | BCRA | Diaria | 09/12/2026 | vigente |
| ″ | ″ | Intereses moratorios, desde 1993 | `bcra:1197` | Nivel | BCRA | Diaria | 09/12/2026 | vigente |
| ″ | ″ | Tasa pasiva Ley 27.802, desde 1993 | `bcra:1198` | Nivel | BCRA | Diaria | 09/12/2026 | vigente |
| Índices de ajuste | multiples | CER | `bcra:30` | Nivel | BCRA | Diaria | 15/12/2026 | vigente |
| ″ | ″ | UVA | `bcra:31` | Nivel | BCRA | Diaria | 15/12/2026 | vigente |
| ″ | ″ | UVI | `bcra:32` | Nivel | BCRA | Diaria | 19/12/2026 | vigente |
| ″ | ″ | ICL (alquileres) | `bcra:40` | Nivel | BCRA | Diaria | 16/12/2026 | vigente |
| Índices de ajuste vs. inflación: variación interanual | linea | CER | `bcra:30` | Variación % interanual | BCRA | Diaria | 15/12/2026 | vigente |
| ″ | ″ | UVA | `bcra:31` | Variación % interanual | BCRA | Diaria | 15/12/2026 | vigente |
| ″ | ″ | ICL | `bcra:40` | Variación % interanual | BCRA | Diaria | 16/12/2026 | vigente |
| ″ | ″ | IPC | `indec:ipc_nacional:ba6f87b87214` | Nivel | INDEC | Mensual | 10/2026 | vigente |
