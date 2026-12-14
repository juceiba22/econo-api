# Etapa 3: módulo de Macroeconomía

## Qué se implementó

**Paneles de dashboard reutilizables.** Se definen en `portal/catalogo.py → PANELES`, se calculan en `GET /api/paneles/{módulo}/{sección}` y el navegador los dibuja con ECharts. Hay seis tipos:

| Tipo | Uso |
|---|---|
| `linea` | Varias series con la **misma unidad** en un gráfico. Admite una operación del motor de transformaciones (p. ej. `real`). |
| `columnas` | Una serie en columnas a lo largo del tiempo (inflación mensual, EMAE i.a.). |
| `barras` | Ranking del último dato de varias series. Usa una fecha de referencia común (la más frecuente) y marca con * las series que no la tienen. La referencia ("Nivel general") va en gris. |
| `multiples` | Un gráfico chico por serie cuando las unidades difieren (**nunca doble eje**). |
| `ratio` | Cociente de dos series en base 100 (salario real = salario / IPC). |
| `tabla_sub` | Tabla ordenable y filtrable con todas las series vigentes de una subcategoría. |

**Funciones comunes a todos los paneles:**

- Un selector de **período compartido** por sección: Sugerido, 1A, 3A, 5A, 10A o Todo. Se guarda en la URL (`?p=`).
- Leyenda con el último valor cuando hay 2 o más series, tooltip con cruz y línea de referencia en 0 (o en 100 para los índices).
- Pie con la fuente y el último dato, enlace "Explorar" para abrir las series en el explorador y descarga en CSV.
- Al pie de cada sección queda la lista completa de sus series, desplegable.
- Los resultados se cachean en el backend y se invalidan solos cuando cambia la base.

## Secciones e indicadores (todos con ID estable, fuente INDEC salvo donde se indica)

| Sección | Paneles |
|---|---|
| Resumen | 12 tarjetas: EMAE desestacionalizado e i.a., IPI, IPC mensual, i.a., acumulado y núcleo, salarios registrados, desocupación, empleo, pobreza e indigencia |
| Actividad | EMAE original, desestacionalizado y tendencia-ciclo; EMAE i.a. (columnas); EMAE por sector (16 sectores); EMAE desestacionalizado mensual; IPI manufacturero y minero (múltiples); IPI por rama (16 ramas + nivel general) |
| Inflación | IPC mensual (columnas); i.a. general vs. núcleo; mensual por categoría (general, núcleo, regulados, estacionales); ranking mensual e i.a. por división (12 divisiones); ranking por región (6 + nacional); bienes vs. servicios; acumulada en el año |
| Observatorio de precios | Tabla de los precios promedio del IPC (59 productos en GBA y 14 en cada una de las otras 5 regiones): precio, var. mensual y var. i.a. Se ordena y filtra; con un clic se abre la evolución en el explorador, donde se puede pasar a pesos constantes |
| Mayoristas y costos | IPIM, IPIB e IPP i.a.; IPIM por rubro (incluye tabaco y frutas); costo de la construcción (nivel general, materiales, mano de obra, gastos generales) y ranking de 13 capítulos; mayoristas vs. consumidor |
| Empleo | Tasas de actividad y empleo; desocupación y subocupación; informalidad (EPH, 31 aglomerados, trimestral) |
| Salarios | **Salario real** (índice de salarios / IPC, base ene-2017 = 100) para total, privado registrado, público y no registrado; variación i.a. por sector; salarios registrados vs. IPC |
| Pobreza y canastas | Pobreza e indigencia en personas y hogares; CBA y CBT; CBT a pesos constantes; canasta de crianza por edad |
| Situación fiscal | Ingresos y gastos en % del PBI (Banco Mundial, anual). El resultado fiscal mensual figura como faltante |
| Comparación internacional | 10 indicadores del Banco Mundial en múltiples: crecimiento, PBI per cápita, inflación, desempleo, inversión, consumo, exportaciones, cuenta corriente, deuda externa, Gini |

## Cambios de soporte

- `clasificacion.py`: la vigencia se mide desde el **fin del período** del último dato. Un dato anual de 2024 cierra el 31/12/2024, y antes contaba desde el 1/1. Con esto, los indicadores anuales del Banco Mundial con dato 2024 quedan vigentes. El total de series vigentes de Macro pasó de 6.633 a 6.917.
- `portal/app.py`: endpoint `/api/paneles/{mid}/{sec}` y cantidad de paneles por sección en `/api/modulo`.
- `portal/static/app.js` y `estilos.css`: renderizadores de paneles. Los gráficos se inician cuando el contenedor ya está en la página.

## Limitaciones

- **PBI, consumo e inversión trimestrales:** no hay serie vigente (solo Banco Mundial anual). Fuente a incorporar: INDEC Cuentas Nacionales.
- **Resultado fiscal mensual:** no está integrado. Fuente: Secretaría de Hacienda o Presupuesto Abierto.
- **Empleo y pobreza:** solo existe el total de 31 aglomerados. Las aperturas por aglomerado, sexo y edad no están en la API de INDEC.
- **Canastas CBA y CBT:** son de GBA. INDEC publica el valor de las regiones en informes XLS que no están integrados.
- **Salario no registrado:** INDEC lo informa con un rezago de 5 meses en su relevamiento, así que su salario real debe leerse con cautela.
- **Observatorio de precios:** cubre 59 productos en GBA y solo 14 en cada región del interior, porque INDEC publica menos productos fuera de GBA.

## Pruebas

- **Backend:** los 9 conjuntos de paneles responden sin errores, en menos de 50 ms cada uno (con caché aún menos). Todos los IDs se validaron contra la base y están vigentes.
- **Consistencia de los datos:**
  - Salario real: el índice empieza en 100 en la base (ene-2017) y el último dato es 78,5 para el total.
  - Ranking del IPC: usa la misma fecha (10/2026) para las 12 divisiones.
  - EMAE por sector: 16 sectores en 09/2026, sin series de otra fecha.
- **Navegador:** se recorrieron Resumen, Actividad, Inflación, Observatorio de precios, Mayoristas y costos, Empleo (con período 3A), Salarios, Pobreza, Fiscal e Internacional. No hubo errores de consola nuevos. Se corrigieron dos problemas: gráficos vacíos (se iniciaban antes de estar en la página) y decimales de más en los rankings.
- `python -m unittest tests.test_transformaciones`: 12 de 12 OK.
