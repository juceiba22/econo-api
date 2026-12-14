# Fuentes recomendadas para completar la cobertura

Cubren los 11 indicadores prioritarios que hoy no tienen serie vigente. La lista mantenida está en `portal/catalogo.py` → `FALTANTES` y se ve en Fuentes → Calidad.

**Ninguno se reemplaza con datos sustitutos.** Cada uno debería incorporarse como una fuente nueva en `descargar_series.py`, con IDs por código y no por texto.

## Ya incorporadas

| Indicador | Fuente | Integración |
|---|---|---|
| Tipo de cambio real multilateral (ITCRM) y 14 bilaterales | BCRA, `ITCRMSerie.xlsx` (diario desde 1997, base 17-12-2015 = 100) | `descargar_series.py --fuentes planillas` → `planillas.py` → IDs `bcra:itcrm`, `bcra:itcrb_<socio>`. Paneles en Comercio → Competitividad. |
| PBI trimestral, oferta y demanda, PBI por sector, inversión (precios constantes y corrientes, precios implícitos, % del PIB) y series desestacionalizadas | INDEC, informe de avance del nivel de actividad (`sh_oferta_demanda_MM_AA.xls` y `sh_oferta_demanda_desest_MM_AA.xls`, desde 2004) | Mismo circuito; el script busca la publicación más reciente. IDs `indec:cn:c<N>:<código SCN>:<texto>` y `indec:cn:desest[_var]:<variable>`. Paneles en Macroeconomía → Actividad. |

| Producción, precios, exportaciones por provincia de origen, empleo y empresas por rama de 25 cadenas regionales | MECON (datasets sectoriales), Agricultura (estimaciones), OEDE, INDEC (origen provincial de las exportaciones), INV, Mercado Central (precios mayoristas) | `construir_observatorio.py` → `datos/observatorio.sqlite`. Ver [OBSERVATORIO_REGIONAL.md](OBSERVATORIO_REGIONAL.md). |

## Prioridad alta (fuente oficial, formato estable, alto impacto)

| Indicador | Módulo | Fuente | Acceso | Notas |
|---|---|---|---|---|
| REM completo (tipo de cambio, tasas, PBI esperados) | Monetaria | BCRA, planilla del Relevamiento de Expectativas de Mercado | XLSX mensual | Hoy solo está la mediana de inflación a 12 meses (`bcra:29`). |
| Resultado fiscal del Sector Público Nacional | Macro | Secretaría de Hacienda, base caja (mensual) | XLS; también Presupuesto Abierto (API con token) | Si se usa la API, el token va en `.env` como el de INDEC. |
| Recaudación tributaria | Macro | ARCA (ex AFIP), informes de recaudación | XLS mensual | Por impuesto; permite medir la presión tributaria con el PBI. |

## Prioridad media

| Indicador | Módulo | Fuente | Acceso |
|---|---|---|---|
| Índices de precios y cantidades del comercio exterior / términos del intercambio | Comercio | INDEC, ICA | XLS trimestral |
| RIPTE | Macro | Secretaría de Seguridad Social | XLS mensual |
| Coparticipación y transferencias a provincias | Regional | Dirección Nacional de Asuntos Provinciales | XLS diario y mensual |
| Desocupación y pobreza por aglomerado | Regional | INDEC, informes EPH por aglomerado | XLS semestral y trimestral |

## Prioridad baja (sectoriales o con más trabajo de integración)

| Indicador | Módulo | Fuente | Acceso |
|---|---|---|---|
| Costos de producción por cadena | Regional | Índice de costo del pollo parrillero (Agricultura, descargado); organismos provinciales (IDR, EEAOC) | CSV / informes |
| Precios mayoristas por procedencia | Regional | Mercado Central de Buenos Aires | ZIP mensuales con XLS diarios |
| Producto Bruto Geográfico | Regional | Direcciones provinciales de estadística | Formatos distintos por provincia, anual y con rezago |
| Comercio por posición arancelaria (NCM) | Comercio | INDEC (base de microdatos) o UN Comtrade | Comtrade requiere clave |
| Mapa coroplético de provincias | Regional | IGN, capa de provincias (GeoJSON) | Descarga única; requiere autorización para incorporarla |

## Mantenimiento de las fuentes actuales

- **Datos Argentina** (`apis.datos.gob.ar`): responde con error 521 desde 2019. Se conserva como repositorio histórico. Si vuelve, `construir_base.py` lo toma sin cambios y la clasificación lo marcará vigente.
- **FMI DataMapper:** rechaza clientes automatizados (403). Sus pronósticos podrían cargarse a mano desde el WEO (XLS semestral).
- **Cotizaciones del BCRA con valor 0** (oro, plata, ARS): figuran en el informe de calidad. Conviene reportarlo al BCRA o tomar el oro de otra fuente oficial.
- **Token de INDEC:** caduca o puede rotarse. Al renovarlo, reemplazarlo solo en `.env`.
