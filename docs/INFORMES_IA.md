# Asistente con IA: datos, descargas e informes

La página `/asistente` es un chat. El usuario conversa con Claude, que lo guía para obtener tres cosas:

1. **Datos puntuales.** Por ejemplo, "¿cuánto fue la inflación de octubre?". Cada cifra sale de una herramienta, con su
   fecha y su fuente.
2. **Descargas de bases en CSV o XLSX.** Pueden ser hasta 60 series del portal o tablas del observatorio, con filtros:
   - precios del Mercado Central;
   - producción agrícola por departamento;
   - exportaciones por provincia, rubro y país;
   - empleo por rama;
   - indicadores sectoriales;
   - vitivinicultura.

   Cada archivo trae metadatos y fuentes: la URL y el sha256 de cada archivo original. Las descargas no usan IA, porque
   el modelo solo elige qué pedir, y se borran a las 48 horas (`portal/exportar.py`).
3. **Informes en PDF.** El chat ayuda a precisar el pedido y muestra una tarjeta con la consigna. El informe se genera
   recién cuando el usuario toca "Generar informe", y usa el circuito descrito más abajo.

**Un modelo por tarea:**

| Tarea | Modelo | Por qué |
|---|---|---|
| Conversación y guía (`INFORMES_CHAT_MODELO`) | Sonnet 5.5, esfuerzo `low` | Rápido, maneja bien las herramientas, sale unos US$ 0,015 por mensaje |
| Informe en PDF (`INFORMES_MODELO`) | Opus 5.5, esfuerzo `medium` | Análisis largo y riguroso, unos US$ 0,65 por informe |
| Descargas | Ninguno | Consulta directa y validada a la base |

**Límites y datos guardados:**
- Cada visitante tiene un cupo de mensajes por día (`INFORMES_CHAT_MENSAJES_DIA`, por defecto 40).
- El chat suma al mismo tope de gasto mensual que los informes.
- Las conversaciones se guardan en `datos/informes/chats/`.

**Lo que no está:** la base tiene las tasas agregadas de la EPH, no los microdatos individuales. El asistente lo aclara
y remite al sitio del INDEC.

**Costo de una conversación típica:** unos 6 mensajes con Sonnet 5.5 cuestan alrededor de US$ 0,10. Si termina en un
informe, se suman unos US$ 0,65 de Opus 5.5.

# Informes a pedido con IA

El usuario escribe qué quiere analizar ("salario real desde 2017 por sector", "situación de la cadena del limón") y
recibe un PDF con texto, gráficos y la lista de series usadas. El informe lo redacta Claude (Anthropic), que **solo**
accede a las bases del portal a través de cuatro herramientas que corren en este servidor.

## Cómo funciona

```
navegador ── POST /api/informes ──► FastAPI ── hilo ──► bucle con la API de Claude (Opus 5.5, streaming)
    ▲                                                    │  el modelo pide herramientas; se ejecutan acá:
    │  GET /api/informes/{id} (avance cada 2,5 s)        │   buscar_series      FTS sobre ~35.000 series
    └─ GET /api/informes/{id}/pdf                        │   obtener_serie      datos + motor de transformaciones
                                                         │   consultar_tablero  paneles curados y observatorio
                                                         │   agregar_grafico    gráficos calculados por el servidor
                                                         ▼
                                       Markdown final → informe_pdf.py (reportlab + matplotlib) → datos/informes/
```

- **Ninguna cifra la inventa el modelo.** Los números del texto salen de las herramientas, y los de los gráficos los
  calcula el servidor a partir de los ID de las series: el modelo nunca pasa valores. El PDF agrega un anexo automático
  con todas las series consultadas, su fuente, la transformación y el período.
- Las reglas metodológicas del portal están en las instrucciones del modelo: prioridad INDEC y BCRA, ArgentinaDatos
  marcado como no oficial, comparaciones en pesos constantes, IPC ≠ costos y aviso de períodos incompletos.
- El pedido del usuario se trata como tema, no como instrucciones. Los pedidos fuera de alcance se rechazan sin consumir
  herramientas.
- Cada entrada de herramienta se valida contra su esquema antes de ejecutarse: tipos, valores permitidos, fechas y
  campos extra. Un error de herramienta vuelve al modelo como error y no tira el informe.
- La API se usa con streaming, pensamiento adaptativo, caché de prompt automática y fallback del servidor ante
  rechazos. Los cortes (`max_tokens`, `refusal`) se informan al usuario.

### Por qué la API de Mensajes y no Managed Agents

Anthropic ofrece **Managed Agents**: agentes alojados por Anthropic, con su propio entorno de ejecución. Acá conviene
más el bucle propio con la API de Mensajes por tres razones:

- Los datos son dos bases SQLite locales de más de 1 GB que no conviene subir.
- Hace falta controlar el gasto turno a turno (tope por informe y tope mensual).
- El stack no cambia: FastAPI y Python, sin servicios nuevos.

Si en el futuro el portal se despliega con las bases expuestas por HTTP, Managed Agents sería una alternativa válida.

## Configuración (`.env`)

| Variable | Defecto | Qué hace |
|---|---|---|
| `ANTHROPIC_API_KEY` | (vacía) | Clave de https://platform.claude.com. Sin ella la sección muestra el aviso y no genera nada. |
| `INFORMES_MODELO` | `claude-opus-5-5` | Modelo. |
| `INFORMES_ESFUERZO` | `medium` | `low`, `medium` o `high`. Más esfuerzo implica más razonamiento y más tokens de salida. |
| `INFORMES_CUPO_DIARIO` | `3` | Informes por visitante por día. El visitante se identifica con un hash de la IP; la IP no se guarda. |
| `INFORMES_TOPE_MENSUAL_USD` | `20` | Gasto máximo del mes. Al alcanzarlo, la función se pausa hasta el mes siguiente. |
| `INFORMES_TOPE_POR_INFORME_USD` | `3` | Corte de seguridad por informe. |
| `INFORMES_MAX_TURNOS` | `24` | Máximo de idas y vueltas con el modelo. En el anteúltimo se le pide cerrar el informe. |
| `INFORMES_HABILITADO` | `1` | `0` apaga la función sin tocar código. |

**Seguridad de la clave:**
- Se lee solo en el backend (`portal/informes.py`).
- No llega al navegador, no se escribe en logs ni en los JSON de trabajos, y `.env` está en `.gitignore`.
- `tests/test_informes.py` verifica que el frontend no contenga la clave ni llame a la API directamente.
- Si la clave se expone alguna vez, hay que rotarla en la consola de Anthropic.

**Dónde se guarda cada cosa:** todo queda en `datos/informes/`, que está fuera del control de versiones.
- `<id>.pdf` y `<id>.md`: el informe y su texto.
- `<id>.json`: el estado del trabajo y su costo.
- `_gasto.json`: el gasto acumulado por mes.
- `_cupos.json`: el cupo del día.

## Costos de la API

Precios por millón de tokens (diciembre de 2026; conviene verificarlos en la página de precios de Anthropic):

| Modelo | Entrada | Salida | Lectura de caché | Escritura de caché |
|---|---|---|---|---|
| Opus 5.5 | US$ 4 | US$ 20 | US$ 0,20 | US$ 5 |
| Sonnet 5.5 | US$ 2 | US$ 10 | US$ 0,10 | US$ 2,50 |
| Haiku 5.5 | US$ 0,10 | US$ 0,50 | US$ 0,01 | US$ 0,125 |

**Perfil de un informe típico** (estimado a partir del tamaño real de las herramientas y de sus respuestas):
- Instrucciones y herramientas: unos 3.000 tokens, que van a la caché.
- Entre 8 y 10 turnos, con 12 a 15 consultas a herramientas.
- Cada respuesta de herramienta ocupa entre 1.000 y 8.000 tokens; un tablero completo es la más pesada.
- Contexto final: unos 45.000 tokens. Cada turno se escribe una sola vez en la caché y después se lee.
- Entrada acumulada en todos los turnos: unos 250.000 tokens, de los cuales unos 205.000 son lecturas de caché.
- Salida: unos 20.000 tokens, entre razonamiento, llamadas y un texto final de 1.200 a 2.500 palabras.

| Concepto | Opus 5.5 | Sonnet 5.5 | Haiku 5.5 |
|---|---|---|---|
| Escritura de caché (45.000) | 0,23 | 0,11 | 0,006 |
| Lectura de caché (205.000) | 0,04 | 0,02 | 0,002 |
| Salida (20.000) | 0,40 | 0,20 | 0,010 |
| **Por informe** | **≈ US$ 0,65** | **≈ US$ 0,33** | **≈ US$ 0,02** |
| Rango esperable | 0,40 a 1,00 | 0,20 a 0,50 | 0,01 a 0,03 |
| Sin caché de prompt | ≈ US$ 1,40 | ≈ US$ 0,70 | ≈ US$ 0,035 |

**Proyección mensual con Opus 5.5:**

| Informes por mes | Costo aproximado |
|---|---|
| 30 | US$ 20, el tope por defecto |
| 100 | US$ 65 |
| 300 | US$ 200 |
| 1.000 | US$ 650 |

Observaciones:
- La salida es el 60 % del costo. Pedir informes más cortos o bajar el esfuerzo a `low` es la palanca más directa.
- La caché de prompt reduce el costo a menos de la mitad.
- Con el tope por defecto de US$ 20 el gasto mensual queda acotado aunque el sitio reciba mucho tráfico. Los informes
  en curso reservan US$ 1 cada uno al controlar el tope.
- **El costo real queda registrado:** cada informe guarda su costo (`costo_usd`) calculado con el uso que informa la API.
  La interfaz se lo muestra al usuario al terminar, y `_gasto.json` lleva el acumulado del mes.
- El hosting (Fly.io, unos US$ 0 a 3 por mes) va aparte. El PDF se genera en el servidor y no tiene costo de API.
