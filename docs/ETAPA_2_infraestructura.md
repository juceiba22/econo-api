# Etapa 2: infraestructura compartida

## Arquitectura

```
descargar_series.py  →  datos/<fuente>/*.csv          (sin cambios)
construir_base.py    →  datos/portal.sqlite
   └─ clasificacion.py  →  tablas clasificacion + calidad  (se puede correr solo: python clasificacion.py)
portal/app.py        →  API FastAPI (solo lectura)
   ├─ portal/catalogo.py         módulos, secciones, indicadores destacados (IDs estables), faltantes, política de fuentes
   └─ portal/transformaciones.py motor de transformaciones (sin evaluación de código)
portal/static/       →  SPA: barra lateral, monitor, 4 módulos, explorador, fuentes y calidad
```

Las observaciones se guardan **una sola vez** en `valores`. Los módulos no duplican datos: cada serie tiene un módulo principal, módulos secundarios opcionales y una subcategoría en la tabla `clasificacion`.

## Clasificación temática (`clasificacion`)

| Campo | Valores |
|---|---|
| modulo | macro, comercio, regional, monetaria (NULL = sin clasificar) |
| modulos_secundarios | lista separada por comas |
| subcategoria | actividad, inflacion, costos, empleo, salarios, pobreza_canastas, fiscal, internacional, exportaciones, importaciones, socios, historico, demografia, cambiario, reservas, agregados, tasas, credito, depositos, expectativas, tasas_judiciales… |
| estado | vigente / rezagada / historica (días desde el último dato según frecuencia: diaria 30, semanal 45, mensual 120, trimestral 270, semestral 450, anual 800) |
| naturaleza | oficial / no oficial / organismo internacional |
| condicion | observado / programado / proyectado |
| tipo_variable | stock, flujo, tasa, variacion, indice, precio, cotizacion, cantidad, otro |
| ajuste | original / desestacionalizada / tendencia-ciclo |
| cobertura_geo, escala, moneda | Nacional/GBA/31 aglomerados/Provincial/…; unidades/miles/millones; ARS/USD |

Las reglas dependen de la fuente, la categoría y la tabla de origen, nunca de coincidencias libres en el título de un indicador destacado.

## Catálogo y política de fuentes (`portal/catalogo.py`)

- Cada tarjeta se define por **ID estable** o por una tupla de IDs alternativos en orden de prioridad. Por ejemplo, la inflación mensual usa primero `indec:ipc_nacional:326e318d964e` y después `bcra:27`.
- `elegir()` toma la primera serie **vigente**. Si ninguna lo está, toma la primera existente y la tarjeta muestra "⚠ Sin fuente vigente".
- Las alternativas nunca se empalman automáticamente.
- La prioridad es INDEC para precios, actividad, empleo y comercio; BCRA para variables monetarias y cambiarias; ArgentinaDatos solo para lo que no publica una fuente oficial (paralelos, riesgo país), con la marca "Fuente no oficial"; Banco Mundial para comparaciones internacionales. Datos Argentina queda solo como histórico.
- Para agregar un indicador a un dashboard alcanza con sumar su ID en `MODULOS`.

## Motor de transformaciones (`portal/transformaciones.py`, `GET /api/transformar`)

| Operación | Fórmula | Admite |
|---|---|---|
| var | (xₜ / xₜ₋₁ − 1) × 100 | niveles, índices, stocks, flujos |
| ia | (xₜ / xₜ₋₁ₐñₒ − 1) × 100; diaria: último dato ≤ t−1 año con tolerancia de 7 días | ídem |
| dif / dif_ia | xₜ − xₜ₋₁ / xₜ − xₜ₋₁ₐñₒ | todas |
| acum | niveles: (xₜ / x_dic año anterior − 1) × 100; variaciones %: (Π(1 + rᵢ/100) − 1) × 100 | índices, precios, stocks, variaciones |
| base100 | xₜ / x_base × 100 | niveles |
| mm | media móvil de n períodos | todas |
| suma12 | Σ de 12 meses | flujos mensuales |
| anualizar | ((1 + r/100)¹² − 1) × 100 | variaciones mensuales |
| real | xₜ × IPC_ref / IPC_mes(t), con IPC nacional de INDEC base dic-2016 y referencia en el último mes publicado | series en pesos (no tasas) |
| usd | xₜ / TC mayorista A3500 (diaria: mismo día o hábil previo ≤ 7 días; mensual: promedio del mes) | series en pesos |
| ratio / share / resta | xₜ / yₜ; xₜ / yₜ × 100; xₜ − yₜ (diaria con mensual: la diaria se promedia por mes) | todas |
| per_capita | xₜ / población anual (Banco Mundial por defecto o la serie que se indique) | stocks, flujos |

Reglas comunes:

- Nunca se divide por cero.
- Nunca se extrapola: si falta el deflactor o el denominador, el punto se omite.
- Las operaciones no aplicables devuelven el error 422 con una explicación. Por ejemplo, deflactar una tasa: «A pesos constantes (IPC)» no aplica a una serie de tipo «tasa».

En el explorador:

- **Nivel, var., i.a. e índice** se calculan en el navegador sobre la serie ya cargada.
- **Acumulada, media móvil, suma 12 meses, pesos constantes y dólares** se piden al motor del backend.

## Navegación

- **Barra lateral plegable:** recuerda el estado y en pantallas angostas se vuelve una barra superior. Incluye el Monitor general, los 4 módulos con su color (macro azul, comercio verde petróleo, regionales ámbar, monetaria violeta) y sus secciones, el Explorador y Fuentes y calidad.
- **Rutas:** `#monitor`, `#m/<módulo>/<sección>?estado=&q=`, `#explorar?s=&r=&t=` y `#fuentes`.
- **Monitor general:** conserva sus 6 secciones y cada una enlaza a su módulo.
- **Secciones de cada módulo:**
  - "Resumen": tarjetas del catálogo y el panel de indicadores faltantes.
  - Resto: lista de series de la subcategoría, con vigentes por defecto, buscador y acceso al explorador. Las Etapas 3 a 6 reemplazan estas listas por dashboards específicos.
- **Explorador:** nuevos filtros por módulo y vigencia.

## Endpoints nuevos

`/api/modulos`, `/api/modulo/{id}`, `/api/clasificacion/{serie}`, `/api/calidad`, `/api/operaciones`, `/api/transformar`. Además, `/api/series` y `/api/facetas` aceptan `modulo`, `subcategoria` y `estado`.

## Archivos modificados o creados

| Archivo | Cambio |
|---|---|
| `clasificacion.py` | **nuevo**: clasificación y auditoría de calidad |
| `construir_base.py` | ejecuta `clasificar()` al final |
| `portal/catalogo.py` | **nuevo** |
| `portal/transformaciones.py` | **nuevo** |
| `portal/__init__.py` | **nuevo** (paquete) |
| `portal/app.py` | endpoints de módulos, calidad y transformaciones; filtros por clasificación; política de fuentes en las tarjetas |
| `portal/static/index.html`, `app.js`, `estilos.css` | barra lateral, vista de módulo, calidad, filtros y transformaciones nuevas |
| `tests/test_transformaciones.py` | **nuevo**: 12 pruebas |
| `.gitignore` | **nuevo** |
| `docs/` | **nuevo** |

## Pruebas

- `python -m unittest tests.test_transformaciones`: 12 de 12 OK. Cubren división por cero, tolerancia interanual diaria, acumulación compuesta, no extrapolación del deflactor, combinación de frecuencias y operaciones no admitidas.
- Contraste con datos oficiales:
  - La inflación acumulada compuesta a oct-2026 desde la variación mensual da 26,38%, contra 26,3% publicado por INDEC (la diferencia es por redondeo de las mensuales).
  - Diciembre de 2023 da 211%, igual al dato oficial.
- Navegador: se recorrieron el monitor, los 4 módulos (resumen y secciones), el explorador con «pesos constantes» y «acumulada», y Fuentes y calidad, sin errores de consola.
