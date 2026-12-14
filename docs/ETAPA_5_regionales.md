# Etapa 5: módulo de Economías regionales

## Datos

- **Proyecciones de población de INDEC (Censo 2022):**
  - País × sexo × edad simple, 2022–2040.
  - 24 jurisdicciones × sexo × grupo quinquenal, 2022–2040.
  - 528 departamentos × sexo, estimaciones 2022–2035.
- **Corrección de ingesta:** el filtro de fechas futuras (hoy + 6 años, pensado para descartar errores como "2118") recortaba las proyecciones en 2032.
  - Ahora las tablas de proyecciones y estimaciones respetan el **horizonte que declara su nombre** (`…_2022_2040`, `…_2022_2035`).
  - Se recuperaron los años 2033–2040 (provincias) y 2033–2035 (departamentos). Los demás filtros quedaron igual. Se reconstruyó la base; los IDs no cambiaron.
- **IPC por región:** 6 regiones más el nacional, con variación mensual, interanual, acumulada e índice.
- **BCRA:** depósitos de gobiernos provinciales y de empresas públicas provinciales (mensual). Es el único indicador fiscal provincial vigente.

## Agregados demográficos (`portal/regional.py`)

Los totales se calculan en el momento: sumas por **códigos** INDEC (`jurisdiccion_cod`, `sexo_cod`, `edad_cod`, `departamento_cod`), tomados de la descripción estructurada de cada serie. **No se guardan series derivadas** y no se usan coincidencias de texto. El resultado se cachea por versión de la base (≈45.000 datos, 0,2 s la primera vez).

Indicadores:

- Razón de dependencia = (0–14 + 65 y más) / 15–64 × 100.
- Índice de envejecimiento = 65 y más / 0–14 × 100.
- % de 65 y más.
- Crecimiento proyectado.

## Secciones

| Sección | Paneles |
|---|---|
| Resumen | Inflación mensual de las 6 regiones (tarjetas); población del país 2022–2040; población por provincia |
| Observatorio demográfico | Población del país; **pirámide** de población (año actual en barras, perfil 2040 en línea); indicadores demográficos (múltiples); crecimiento proyectado 2026–2040 por provincia; % de 65 y más por provincia |
| Perfil provincial | **Selector de provincia** (también se elige con un clic en la tabla, y queda en la URL `?prov=`); tabla ordenable de las 24 jurisdicciones (población, % del país, crecimiento, % 65+, dependencia, envejecimiento); pirámide e indicadores de la provincia; tabla de departamentos con crecimiento al 2035 |
| Precios regionales | Inflación mensual y acumulada por región (rankings); interanual por región; nivel de precios por región (base dic-2016 = 100) |
| Federalismo fiscal | Depósitos de los gobiernos provinciales a pesos constantes (BCRA). La lista de la sección muestra por defecto las 3.665 series fiscales históricas (Datos Argentina, hasta 2018) |

Para reutilizar en otros módulos: el resumen ahora puede combinar tarjetas y paneles, y hay una tabla ordenable genérica con fila seleccionable.

## Validaciones

- **Total del país = suma de las 24 jurisdicciones** en 2022, 2030 y 2040 (diferencia < 0,1 %). Por ejemplo, 2026 da 46.466.688 en ambos cálculos.
- La pirámide suma 100 %. Hay 24 jurisdicciones, el horizonte llega a 2040 y Córdoba tiene 26 departamentos.
- **País 2026:**
  - Dependencia: 48,4.
  - Envejecimiento: 64,1.
  - 65 y más: 12,7 %.

## Limitaciones

- **Todo lo demográfico es proyección**, no observación. Los paneles lo aclaran.
- **Sin fuente integrada:**
  - PBG, empleo y salarios provinciales (SIPA por provincia).
  - Coparticipación y transferencias (DNAP).
  - Resultados fiscales provinciales vigentes.
  - Producción de economías regionales: tabaco, yerba, vino, azúcar (INYM, INV, Agricultura).
- **EPH:** la API solo trae el total de 31 aglomerados; no hay desocupación ni pobreza por aglomerado o provincia.
- **Canastas:** solo hay valores de GBA.
- **Mapa coroplético:** requiere un GeoJSON de provincias de una fuente externa (IGN). No se incorporó sin autorización; se usan rankings y tablas.

## Pruebas

- `tests/test_regional.py` (nuevo): parseo de códigos, grupos de edad, consistencia país vs. provincias, horizonte 2040 y pirámide = 100 %.
- Suite completa: **18 de 18 OK**.
- **Navegador:** se recorrieron Resumen, Observatorio demográfico, Perfil provincial (con cambio de provincia desde la tabla), Precios regionales y Federalismo fiscal, sin errores de consola. Corregido durante la prueba: subtítulo de departamentos, decimales en rankings de valores chicos y los paneles debajo de las tarjetas del resumen.
