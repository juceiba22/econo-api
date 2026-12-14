# Etapa 4: módulo de Comercio exterior

## Datos

Fuente: API de INDEC (tablas `comercio_exterior_exportacion_bienes` e `importacion_bienes`), mensual desde 1986, en USD.

- **Nuevas agregaciones**, calculadas desde los CSV ya descargados (no se descargó nada de nuevo):
  - Exportaciones por **subrubro**: 50 códigos × valor FOB y peso neto.
  - Importaciones por **gran categoría económica (GCE)**: 20 códigos × valor CIF y peso neto.
  - Total: 142 series nuevas (la base pasó de 34.752 a 34.894). Los nombres vienen de la tabla de nomenclaturas de INDEC.
- **Agregaciones que ya existían:** total, rubro y uso económico, y país (226 destinos y orígenes).
- **IDs:** las series nuevas usan el código como identificador (`…:valor_FOB:subrubro_cod_101`). Los IDs existentes no cambiaron y el IPC sigue continuo de 2017 a 2026 (118 datos).

## Herramientas nuevas de paneles

| Herramienta | Qué hace |
|---|---|
| Series derivadas | Cada serie de un panel puede llevar `op` + `id2` (diferencia, cociente, brecha) y `pre: suma12` para acumular 12 meses antes de operar. Así se calculan el saldo mensual, el saldo de 12 meses, el saldo bilateral y el valor unitario. |
| Rankings por grupo de códigos | Seleccionan por **prefijo de ID** (país, subrubro, GCE), nunca por texto. |
| Ventana de 12 meses en rankings | Suma los últimos 12 meses y la variación % compara con los 12 meses previos. Marca los períodos incompletos. |
| `top` | Muestra los N principales e indica cuántos hay en total ("15 principales de 147"). |
| Escala | Valores en millones de USD o millones de toneladas, con la unidad aclarada. |
| Operación `brecha` | (x / y − 1) × 100, en el motor de transformaciones (con prueba unitaria). |
| `suma12` | Ahora admite cantidades (toneladas), no solo flujos en moneda. |

## Secciones

| Sección | Paneles |
|---|---|
| Resumen | Exportaciones e importaciones del mes; exportaciones por los 4 grandes rubros; importaciones de bienes de capital, intermedios y de consumo |
| Balanza comercial | Expo e impo mensuales; saldo mensual (columnas); expo e impo acumuladas 12 meses; saldo de 12 meses; variación i.a. |
| Exportaciones | Ranking de los 12 meses por gran rubro, con variación; evolución por rubro; top 15 de 48 subrubros; precio implícito (USD/t) total y por rubro; cantidades (millones de t) |
| Importaciones | Ranking por uso económico con variación; evolución por uso; top 15 de 18 GCE; precio implícito de importación |
| Socios comerciales | Top 15 destinos y orígenes (12 meses, con variación); exportaciones a Brasil, China, EE. UU. y Chile; saldo bilateral de 12 meses |
| Competitividad | Tipo de cambio mayorista; brecha de MEP, CCL y blue respecto del mayorista; exportaciones en valor vs. cantidad (i.a.) |
| Series históricas | 3.396 series de Datos Argentina (hasta 2018), con filtro "Históricas" por defecto |

## Datos destacados (12 meses a octubre de 2026)

Se informan solo para dejar registro de la validación; son los valores de la base.

- **Saldo comercial acumulado:** USD 29.029 millones.
- **Principal destino:** Brasil, USD 13.076 M. Le sigue la categoría "Indeterminado", que INDEC usa para operaciones sin país informado.
- **Principales orígenes:** China, USD 17.766 M, y Brasil, USD 15.793 M.

## Limitaciones

- **Tipo de cambio real multilateral:** sin fuente vigente (BCRA, ITCRMSerie.xlsx). La competitividad se aproxima con el tipo de cambio nominal y la brecha.
- **Índices de precios y cantidades / términos del intercambio:** no están integrados. El "precio implícito" (valor / peso) es una aproximación que también cambia con la composición de lo exportado.
- **Aperturas no disponibles:**
  - No hay posiciones arancelarias (NCM) ni provincia de origen.
  - Los cruces subrubro × país o rubro × país existen en los CSV crudos, pero no se agregaron: serían muchas series nuevas. Si se necesitan, se pueden agregar para los socios principales.
- **Exportaciones "Confidencial":** el rubro 9 y el subrubro "Confidencial" (USD 11.012 M en 12 meses) son exportaciones que INDEC no abre por secreto estadístico.

## Pruebas

- Pruebas unitarias: 13 de 13 OK (se sumó una para brecha y diferencia).
- **Backend:** los 5 conjuntos de paneles responden sin errores.
- **Navegador:** se recorrieron Resumen, Balanza, Exportaciones, Importaciones, Socios, Competitividad y Series históricas, sin errores de consola nuevos ni desbordes. Ajustes hechos durante la prueba:
  - Las cantidades no se podían acumular en 12 meses.
  - Las tarjetas grandes ahora dicen "Millones de USD FOB" en lugar de "2.557 M".
  - El contador de la pestaña de series históricas mostraba 0.
