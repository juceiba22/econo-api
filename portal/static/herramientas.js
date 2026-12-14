"use strict";
// Herramientas de consulta. Usa utilidades de app.js (el, api, fmt, fmtFecha, panelLinea, panelMultiples,
// iniciarPendientes, csvPanel). Cada herramienta guarda sus parámetros en la URL (#herramientas/<id>?...), así
// un resultado se puede compartir o volver a abrir. Todos los cálculos se hacen en el backend.

const HERRAMIENTAS = [
  { id: "inflacion", nombre: "Calculadora de inflación", desc: "Actualizá un monto en pesos entre dos meses con el IPC nacional de INDEC." },
  { id: "salario", nombre: "Salario real", desc: "Compará tu salario en dos meses contra la inflación y contra el índice de salarios de INDEC." },
  { id: "tasa", nombre: "Tasa real", desc: "Convertí una TNA en TEA y calculá el rendimiento real esperado frente a la inflación." },
  { id: "plazo_fijo", nombre: "Plazo fijo vs. inflación", desc: "Simulá un plazo fijo renovado todos los meses con las tasas históricas del BCRA y comparalo con la inflación y el dólar." },
  { id: "costos", nombre: "Comparador de costos", desc: "Expresá un costo en pesos constantes, dólares y UVA en dos fechas para ver si se encareció o se abarató." },
  { id: "comparador", nombre: "Comparador de series", desc: "Compará hasta 6 series desde una fecha común: base 100, nivel o variación interanual." },
  { id: "indicador", nombre: "Constructor de indicadores", desc: "Armá un indicador combinando dos series con operaciones predefinidas (sin fórmulas libres)." },
];

let PARAM_H = null;
const moneda = (v) => (v == null || !isFinite(v) ? "–" : `${v < 0 ? "−" : ""}$ ${fmt(Math.abs(v), Math.abs(v) >= 1000 ? 0 : 2)}`);
const pct = (v, d = 1) => (v == null || !isFinite(v) ? "–" : `${v > 0 ? "+" : ""}${fmt(v, d)} %`);
const signo = (v) => (v == null ? "neutro" : v > 0 ? "sube" : v < 0 ? "baja" : "neutro");
const mesTxt = (m) => (m ? `${m.slice(5, 7)}/${m.slice(0, 4)}` : "–");

function irHerramienta(id, valores) {
  const p = new URLSearchParams();
  for (const [k, v] of Object.entries(valores)) if (v !== "" && v != null) p.set(k, v);
  const nuevo = `#herramientas/${id}?${p}`;
  if (location.hash === nuevo) enrutar(); else location.hash = nuevo;
}

function campo(etiqueta, input, ayuda) {
  return el("label", { class: "campo" }, el("span", { class: "campo-etiqueta" }, etiqueta), input,
    ayuda ? el("span", { class: "campo-ayuda" }, ayuda) : null);
}
const entrada = (nombre, tipo, valor, extra = {}) => el("input", { name: nombre, type: tipo, value: valor ?? "", ...extra });
function selector(nombre, opciones, valor) {
  const s = el("select", { name: nombre }, ...opciones.map(([v, t]) => el("option", { value: v }, t)));
  s.value = valor ?? opciones[0][0];
  return s;
}

function formulario(id, campos, textoBoton = "Calcular") {
  const f = el("form", { class: "form-herramienta" }, ...campos, el("button", { class: "boton boton-primario", type: "submit" }, textoBoton));
  f.addEventListener("submit", (e) => {
    e.preventDefault();
    irHerramienta(id, Object.fromEntries(new FormData(f).entries()));
  });
  return f;
}

function dato(etiqueta, valor, clase = "", detalle = "") {
  return el("div", { class: "dato" }, el("div", { class: "dato-etiqueta" }, etiqueta),
    el("div", { class: `dato-valor ${clase}` }, valor), detalle ? el("div", { class: "dato-detalle" }, detalle) : null);
}

const aviso = (texto) => el("p", { class: "aviso-herramienta", role: "status" }, texto);
const notaFuente = (texto) => el("p", { class: "nota-panel" }, texto);

function graficoLinea(caja, titulo, series, tipo = "linea") {
  const s = series.map((x, i) => ({ slot: i + 1, ...x }));
  panelLinea(caja, { tipo }, s);
  caja.append(el("div", { class: "pie-panel" }, el("span", { class: "espaciador" }),
    el("button", { class: "enlace", type: "button", onclick: () => csvPanel({ titulo, tipo: "linea" }, s) }, "CSV")));
}

async function mostrarHerramienta(id, params) {
  if (!PARAM_H) PARAM_H = await api("/api/herramientas/parametros");
  const h = HERRAMIENTAS.find((x) => x.id === id) || HERRAMIENTAS[0];
  $("#herr-subnav").replaceChildren(...HERRAMIENTAS.map((x) =>
    el("a", { href: `#herramientas/${x.id}`, class: x.id === h.id ? "activa" : null }, x.nombre)));
  const cont = $("#herr-contenido");
  const caja = el("section", { class: "panel" }, el("h2", {}, h.nombre), el("p", { class: "secundario" }, h.desc));
  const resultado = el("div", { class: "resultado-herramienta" });
  cont.replaceChildren(caja, resultado);
  try {
    await RENDER[h.id](caja, resultado, params);
  } catch (err) {
    resultado.replaceChildren(aviso(`No se pudo calcular: ${err.message}`));
  }
  iniciarPendientes();
}

// ---------------------------------------------------------------- calculadoras

const ultimoIpc = () => PARAM_H.ipc.fin.slice(0, 7);
const primerIpc = () => PARAM_H.ipc.inicio.slice(0, 7);

const RENDER = {
  async inflacion(caja, res, p) {
    const v = { monto: p.get("monto") || "100000", desde: p.get("desde") || "2020-01", hasta: p.get("hasta") || ultimoIpc() };
    caja.append(formulario("inflacion", [
      campo("Monto en pesos", entrada("monto", "number", v.monto, { min: "0.01", step: "any", required: true })),
      campo("Mes de origen", entrada("desde", "month", v.desde, { min: primerIpc(), max: ultimoIpc(), required: true })),
      campo("Mes de destino", entrada("hasta", "month", v.hasta, { min: primerIpc(), max: ultimoIpc(), required: true })),
    ]), notaFuente(`IPC nacional de INDEC disponible de ${mesTxt(primerIpc())} a ${mesTxt(ultimoIpc())}. ` +
      "Monto final = monto × IPC destino / IPC origen."));
    if (!p.has("monto")) return;
    const r = await api(`/api/herramientas/inflacion?monto=${v.monto}&desde=${v.desde}&hasta=${v.hasta}`);
    if (r.error) { res.append(aviso(r.error)); return; }
    const panel = el("section", { class: "panel" },
      el("div", { class: "datos-grid" },
        dato(`${moneda(r.monto)} de ${mesTxt(r.desde)} equivalen en ${mesTxt(r.hasta)} a`, moneda(r.monto_final)),
        dato("Inflación del período", pct(r.inflacion), "", `${Math.abs(r.meses)} meses`),
        dato("Inflación anual equivalente", pct(r.anualizada), "", "Tasa compuesta promedio")));
    graficoLinea(panel, "inflacion_monto", [{ etiqueta: `Equivalente de ${moneda(r.monto)} de ${mesTxt(r.desde)}`, unidad: "Pesos corrientes",
      frecuencia: "Mensual", datos: r.camino }]);
    panel.append(notaFuente(`Fuente: ${r.fuente}.`));
    res.append(panel);
  },

  async salario(caja, res, p) {
    const v = { salario_ini: p.get("salario_ini") || "", mes_ini: p.get("mes_ini") || "2024-01", salario_fin: p.get("salario_fin") || "",
      mes_fin: p.get("mes_fin") || ultimoIpc(), sector: p.get("sector") || "general" };
    caja.append(formulario("salario", [
      campo("Salario en el mes inicial", entrada("salario_ini", "number", v.salario_ini, { min: "1", step: "any", required: true, placeholder: "Ej.: 800000" })),
      campo("Mes inicial", entrada("mes_ini", "month", v.mes_ini, { min: primerIpc(), max: ultimoIpc(), required: true })),
      campo("Salario en el mes final", entrada("salario_fin", "number", v.salario_fin, { min: "1", step: "any", required: true, placeholder: "Ej.: 1500000" })),
      campo("Mes final", entrada("mes_fin", "month", v.mes_fin, { min: primerIpc(), max: ultimoIpc(), required: true })),
      campo("Comparar con salarios de", selector("sector", PARAM_H.sectores.map((s) => [s.id, s.nombre]), v.sector)),
    ]), notaFuente("Usá el salario neto o bruto, pero el mismo concepto en ambos meses. Variación real = (1 + nominal) / (1 + inflación) − 1."));
    if (!p.has("salario_ini")) return;
    const r = await api(`/api/herramientas/salario?${new URLSearchParams(v)}`);
    if (r.error) { res.append(aviso(r.error)); return; }
    const ref = r.referencia;
    res.append(el("section", { class: "panel" },
      el("div", { class: "datos-grid" },
        dato("Variación real de tu salario", pct(r.variacion_real), signo(r.variacion_real),
          r.variacion_real >= 0 ? "Tu poder de compra aumentó" : "Tu poder de compra disminuyó"),
        dato("Variación nominal", pct(r.variacion_nominal)),
        dato("Inflación del período", pct(r.inflacion)),
        dato("Salario necesario para empatar la inflación", moneda(r.salario_necesario), "",
          `Diferencia: ${moneda(r.diferencia)}`),
        dato(`Tu salario final a precios de ${mesTxt(v.mes_ini)}`, moneda(r.salario_fin_a_precios_ini)),
        ref ? dato(`Salarios ${r.sector.toLowerCase()} (INDEC), variación real`, pct(ref.variacion_real), signo(ref.variacion_real),
          `${mesTxt(v.mes_ini)} a ${mesTxt(ref.hasta)}${ref.hasta !== v.mes_fin ? " (último dato del índice)" : ""}`) : null),
      notaFuente(`Fuente: ${r.fuente}.`)));
  },

  async tasa(caja, res, p) {
    const v = { tna: p.get("tna") || "", dias: p.get("dias") || "30", inflacion: p.get("inflacion") || "" };
    const rem = PARAM_H.rem;
    caja.append(formulario("tasa", [
      campo("TNA (%)", entrada("tna", "number", v.tna, { step: "any", required: true, placeholder: "Ej.: 25" })),
      campo("Plazo (días)", entrada("dias", "number", v.dias, { min: "1", max: "3650", step: "1", required: true })),
      campo("Inflación esperada anual (%)", entrada("inflacion", "number", v.inflacion, { step: "any", placeholder: rem ? `REM: ${fmt(rem.valor, 1)}` : "" }),
        "Vacío = mediana del REM del BCRA"),
    ]), notaFuente("TEA = (1 + TNA × días / 365)^(365 / días) − 1. Inflación del período = (1 + π)^(días / 365) − 1. Tasa real = (1 + tasa) / (1 + inflación) − 1."));
    if (!p.has("tna")) return;
    const qs = new URLSearchParams({ tna: v.tna, dias: v.dias });
    if (v.inflacion !== "") qs.set("inflacion", v.inflacion);
    const r = await api(`/api/herramientas/tasa?${qs}`);
    if (r.error) { res.append(aviso(r.error)); return; }
    res.append(el("section", { class: "panel" },
      el("div", { class: "datos-grid" },
        dato("Tasa real anual", pct(r.real_anual, 2), signo(r.real_anual), r.real_anual >= 0 ? "Le gana a la inflación esperada" : "Pierde contra la inflación esperada"),
        dato("TEA", `${fmt(r.tea, 2)} %`),
        dato(`Rendimiento en ${r.dias} días`, `${fmt(r.tasa_periodo, 2)} %`),
        dato(`Inflación esperada en ${r.dias} días`, `${fmt(r.inflacion_periodo, 2)} %`),
        dato("Tasa real del período", pct(r.real_periodo, 2), signo(r.real_periodo)),
        dato("TNA que empata la inflación", `${fmt(r.tna_equilibrio, 2)} %`)),
      notaFuente(`Inflación anual usada: ${fmt(r.inflacion_anual, 1)} % (${r.origen}).`)));
  },

  async plazo_fijo(caja, res, p) {
    const v = { monto: p.get("monto") || "100000", desde: p.get("desde") || "2024-01", hasta: p.get("hasta") || ultimoIpc(), serie: p.get("serie") || "bcra:12" };
    caja.append(formulario("plazo_fijo", [
      campo("Monto inicial", entrada("monto", "number", v.monto, { min: "1", step: "any", required: true })),
      campo("Desde (inicio del mes)", entrada("desde", "month", v.desde, { min: "2017-01", max: ultimoIpc(), required: true })),
      campo("Hasta (fin del mes)", entrada("hasta", "month", v.hasta, { min: "2017-01", max: ultimoIpc(), required: true })),
      campo("Tasa", selector("serie", PARAM_H.tasas_pf.map((t) => [t.id, t.nombre]), v.serie)),
    ], "Simular"), notaFuente("Supone renovar el capital más los intereses cada mes a la TNA promedio de ese mes (sin impuestos ni comisiones). " +
      "Las alternativas en dólares compran el primer día hábil y venden el último."));
    if (!p.has("monto")) return;
    const r = await api(`/api/herramientas/plazo_fijo?${new URLSearchParams(v)}`);
    if (r.error) { res.append(aviso(r.error)); return; }
    const panel = el("section", { class: "panel" },
      el("div", { class: "datos-grid" },
        dato("Monto final", moneda(r.monto_final), "", `Rendimiento nominal ${pct(r.rendimiento)}`),
        dato("Inflación del período", pct(r.inflacion)),
        dato("Resultado real del plazo fijo", pct(r.real), signo(r.real))));
    graficoLinea(panel, "plazo_fijo_vs_inflacion", [
      { etiqueta: "Plazo fijo (acumulado)", unidad: "% acumulado", frecuencia: "Mensual", datos: r.camino.map((c) => [`${c.mes}-01`, c.acumulado]) },
      { etiqueta: "Inflación (acumulada)", unidad: "% acumulado", frecuencia: "Mensual", datos: r.camino.filter((c) => c.inflacion != null).map((c) => [`${c.mes}-01`, c.inflacion]) }]);
    if (r.alternativas.length) {
      panel.append(el("h3", { class: "subtitulo-tabla" }, "Comparación con comprar dólares"),
        el("div", { class: "tabla-contenedor" }, el("table", { class: "tabla" },
          el("thead", {}, el("tr", {}, el("th", {}, "Alternativa"), el("th", {}, "Compra"), el("th", {}, "Venta"), el("th", { class: "num" }, "Rendimiento en pesos"), el("th", { class: "num" }, "Resultado real"))),
          el("tbody", {},
            el("tr", {}, el("td", {}, `Plazo fijo (${r.tasa})`), el("td", {}, mesTxt(v.desde)), el("td", {}, mesTxt(v.hasta)),
              el("td", { class: "num" }, pct(r.rendimiento)), el("td", { class: `num ${signo(r.real)}` }, pct(r.real))),
            ...r.alternativas.map((a) => el("tr", {}, el("td", {}, a.nombre), el("td", {}, fmtFecha(a.desde)), el("td", {}, fmtFecha(a.hasta)),
              el("td", { class: "num" }, pct(a.rendimiento)), el("td", { class: `num ${signo(a.real)}` }, pct(a.real))))))));
    }
    panel.append(notaFuente(`Fuente: ${r.fuente}.`));
    res.append(panel);
  },

  async costos(caja, res, p) {
    const hoy = new Date().toISOString().slice(0, 10);
    const v = { monto_a: p.get("monto_a") || "", fecha_a: p.get("fecha_a") || "2023-12-01", monto_b: p.get("monto_b") || "", fecha_b: p.get("fecha_b") || hoy };
    caja.append(formulario("costos", [
      campo("Costo en la fecha inicial", entrada("monto_a", "number", v.monto_a, { min: "0.01", step: "any", required: true, placeholder: "Ej.: 1000000" })),
      campo("Fecha inicial", entrada("fecha_a", "date", v.fecha_a, { min: "2017-01-01", max: hoy, required: true })),
      campo("Costo en la fecha final (opcional)", entrada("monto_b", "number", v.monto_b, { min: "0.01", step: "any", placeholder: "Vacío = solo equivalentes" })),
      campo("Fecha final", entrada("fecha_b", "date", v.fecha_b, { min: "2017-01-01", max: hoy, required: true })),
    ], "Comparar"), notaFuente("Para cada medida: unidades = costo / cotización. «Equivalente» es lo que costaría hoy si el precio hubiera seguido a esa medida. " +
      "Con el costo final se ve si el bien se encareció (+) o se abarató (−) medido en esa unidad."));
    if (!p.has("monto_a")) return;
    const r = await api(`/api/herramientas/costo?${new URLSearchParams(Object.entries(v).filter(([, x]) => x !== ""))}`);
    if (r.error) { res.append(aviso(r.error)); return; }
    const conB = r.monto_b != null;
    const panel = el("section", { class: "panel" });
    if (conB) panel.append(el("div", { class: "datos-grid" }, dato("Variación nominal del costo", pct(r.variacion_nominal))));
    panel.append(el("div", { class: "tabla-contenedor" }, el("table", { class: "tabla" },
      el("thead", {}, el("tr", {}, el("th", {}, "Medida"), el("th", { class: "num" }, `Cotización ${fmtFecha(r.fecha_a)}`),
        el("th", { class: "num" }, "Costo inicial en la medida"), el("th", { class: "num" }, `Equivalente al ${fmtFecha(r.fecha_b)}`),
        conB ? el("th", { class: "num" }, "Costo final en la medida") : null, conB ? el("th", { class: "num" }, "Variación") : null)),
      el("tbody", {}, ...r.filas.map((f) => {
        const ipc = f.medida.startsWith("Pesos");
        return el("tr", {}, el("td", {}, f.medida, el("div", { class: "secundario" }, ipc ? `Índice ${fmt(f.cotiz_a, 1)} → ${fmt(f.cotiz_b, 1)}` : `${fmtFecha(f.fecha_a)} → ${fmtFecha(f.fecha_b)}`)),
          el("td", { class: "num" }, ipc ? "–" : moneda(f.cotiz_a)),
          el("td", { class: "num" }, ipc ? moneda(f.unidades_a) : `${fmt(f.unidades_a, 2)} ${f.unidad}`),
          el("td", { class: "num" }, moneda(f.equivalente_b)),
          conB ? el("td", { class: "num" }, ipc ? moneda(f.unidades_b) : `${fmt(f.unidades_b, 2)} ${f.unidad}`) : null,
          conB ? el("td", { class: `num` }, pct(f.variacion)) : null);
      })))));
    for (const a of r.avisos) panel.append(aviso(a));
    panel.append(notaFuente("Fuentes: INDEC (IPC), BCRA (dólar mayorista y UVA), ArgentinaDatos (MEP y blue, fuente no oficial). " +
      "En la fila de pesos constantes, el costo inicial se expresa en pesos del último mes con IPC."));
    res.append(panel);
  },

  async comparador(caja, res, p) {
    const ids = (p.get("ids") || "").split(",").filter(Boolean);
    const v = { desde: p.get("desde") || "2020-01-01", modo: p.get("modo") || "base100" };
    const elegidas = el("div", { class: "chips" });
    const oculto = entrada("ids", "hidden", ids.join(","));
    const pintar = (lista) => {
      oculto.value = lista.map((s) => s.id).join(",");
      elegidas.replaceChildren(...lista.map((s) => el("span", { class: "chip", title: s.id }, s.titulo,
        el("button", { type: "button", "aria-label": `Quitar ${s.titulo}`, onclick: () => pintar(lista.filter((x) => x.id !== s.id)) }, "×"))));
    };
    const lista = await Promise.all(ids.map((id) => api(`/api/serie/${encodeURIComponent(id)}?desde=9999-01-01`).then((r) => ({ id, titulo: (r.meta || r).titulo || id })).catch(() => ({ id, titulo: id }))));
    pintar(lista);
    caja.append(formulario("comparador", [
      campo("Agregar serie", buscadorSeries((s) => { if (lista.length < 6 && !lista.some((x) => x.id === s.id)) { lista.push(s); pintar(lista); } }), "Hasta 6 series"),
      elegidas, oculto,
      campo("Desde", entrada("desde", "date", v.desde, { required: true })),
      campo("Mostrar", selector("modo", [["base100", "Base 100 en la fecha inicial"], ["nivel", "Nivel (una serie por gráfico si las unidades difieren)"], ["ia", "Variación interanual"]], v.modo)),
    ], "Comparar"));
    if (!ids.length) { res.append(aviso("Elegí al menos una serie para comparar.")); return; }
    const r = await api(`/api/herramientas/comparar?ids=${encodeURIComponent(ids.join(","))}&desde=${v.desde}&modo=${v.modo}`);
    const series = r.series.filter((s) => !s.error && s.datos.length).map((s) => ({ ...s, etiqueta: acortar(s.titulo) }));
    const panel = el("section", { class: "panel" });
    for (const s of r.series.filter((x) => x.error || !x.datos.length)) panel.append(aviso(`${s.id}: ${s.error || "sin datos desde la fecha elegida"}`));
    const unidades = new Set(series.map((s) => s.unidad));
    if (v.modo === "nivel" && unidades.size > 1) {
      panelMultiples(panel, series, 0);
      panel.append(notaFuente("Las series tienen unidades distintas: se muestran en gráficos separados (no se usan dos ejes)."));
    } else {
      graficoLinea(panel, `comparador_${v.modo}`, series);
    }
    const conResumen = series.filter((s) => s.resumen && s.resumen.desde);
    if (conResumen.length) {
      panel.append(el("div", { class: "tabla-contenedor" }, el("table", { class: "tabla" },
        el("thead", {}, el("tr", {}, ...["Serie", "Desde", "Valor inicial", "Último", "Variación", "Anual equivalente", "Máximo", "Mínimo"].map((t, i) => el("th", { class: i > 1 ? "num" : null }, t)))),
        el("tbody", {}, ...conResumen.map((s) => { const q = s.resumen; return el("tr", {},
          el("td", { title: s.titulo }, s.etiqueta, el("div", { class: "secundario" }, `${s.unidad_original || ""} · ${s.fuente}`)),
          el("td", {}, fmtFecha(q.desde, s.frecuencia)), el("td", { class: "num" }, fmt(q.inicial)), el("td", { class: "num" }, `${fmt(q.final)} (${fmtFecha(q.hasta, s.frecuencia)})`),
          el("td", { class: "num" }, pct(q.variacion)), el("td", { class: "num" }, pct(q.anual)),
          el("td", { class: "num" }, `${fmt(q.maximo[1])} (${fmtFecha(q.maximo[0], s.frecuencia)})`),
          el("td", { class: "num" }, `${fmt(q.minimo[1])} (${fmtFecha(q.minimo[0], s.frecuencia)})`)); })))));
    }
    res.append(panel);
  },

  async indicador(caja, res, p) {
    const v = { a: p.get("a") || "", ta: p.get("ta") || "nivel", op: p.get("op") || "", b: p.get("b") || "", tb: p.get("tb") || "nivel" };
    const ops = [["", "Ninguna (solo la serie A)"], ...PARAM_H.ops_combinar.map((o) => [o.id, o.nombre])];
    const simples = PARAM_H.ops_simples.map((o) => [o.id, o.nombre]);
    const titulos = {};
    for (const id of [v.a, v.b].filter(Boolean)) {
      titulos[id] = await api(`/api/serie/${encodeURIComponent(id)}?desde=9999-01-01`).then((r) => (r.meta || r).titulo).catch(() => id);
    }
    const elegirSerie = (nombre) => {
      const oculto = entrada(nombre, "hidden", v[nombre]);
      const muestra = el("div", { class: "serie-elegida" }, v[nombre] ? titulos[v[nombre]] : "Sin elegir");
      return [buscadorSeries((s) => { oculto.value = s.id; muestra.textContent = s.titulo; }), muestra, oculto];
    };
    const [busA, muestraA, ocultoA] = elegirSerie("a");
    const [busB, muestraB, ocultoB] = elegirSerie("b");
    caja.append(formulario("indicador", [
      el("fieldset", { class: "grupo-campos" }, el("legend", {}, "Serie A"), campo("Buscar", busA), muestraA, ocultoA,
        campo("Transformación de A", selector("ta", simples, v.ta))),
      campo("Operación", selector("op", ops, v.op)),
      el("fieldset", { class: "grupo-campos" }, el("legend", {}, "Serie B"), campo("Buscar", busB), muestraB, ocultoB,
        campo("Transformación de B", selector("tb", simples, v.tb))),
    ], "Construir"), notaFuente("Operaciones: cociente A / B; participación A / B × 100; diferencia A − B; brecha (A / B − 1) × 100; " +
      "tasa real ((1 + A) / (1 + B) − 1) × 100. Si las frecuencias difieren, la serie diaria se promedia por mes."));
    if (!v.a) return;
    if (v.op && !v.b) { res.append(aviso("La operación necesita una serie B.")); return; }
    const r = await api(`/api/herramientas/indicador?${new URLSearchParams(Object.entries(v).filter(([, x]) => x !== ""))}`);
    if (r.error) { res.append(aviso(r.error)); return; }
    if (r.aviso) { res.append(aviso(r.aviso)); return; }
    const panel = el("section", { class: "panel" }, el("h2", {}, "Indicador construido"), el("p", { class: "secundario" }, r.nombre));
    graficoLinea(panel, "indicador", [{ etiqueta: "Indicador", unidad: r.unidad, frecuencia: r.frecuencia, datos: r.datos }]);
    panel.append(notaFuente(`Fuente: ${r.fuentes.join(", ")}. Copiá la dirección de la página para compartir este indicador.`));
    res.append(panel);
  },
};

function acortar(t) {
  return t.length > 70 ? t.slice(0, 68) + "…" : t;
}

/** Buscador de series con lista desplegable (usa /api/series; prioriza vigentes). */
function buscadorSeries(alElegir) {
  const lista = el("ul", { class: "desplegable", hidden: true, role: "listbox" });
  const input = el("input", { type: "search", placeholder: "Buscar: dólar blue, IPC, reservas…", autocomplete: "off", "aria-label": "Buscar series" });
  const buscarSeries = debounce(async () => {
    const q = input.value.trim();
    if (q.length < 2) { lista.hidden = true; return; }
    const r = await api(`/api/series?q=${encodeURIComponent(q)}&limite=10`);
    lista.replaceChildren(...r.series.map((s) => el("li", { role: "option", tabindex: "0",
      onmousedown: (e) => { e.preventDefault(); alElegir({ id: s.id, titulo: s.titulo }); input.value = ""; lista.hidden = true; } },
      el("span", {}, s.titulo), el("span", { class: "secundario" }, ` ${s.fuente} · ${s.frecuencia || ""} · hasta ${fmtFecha(s.fin, s.frecuencia)}`))));
    lista.hidden = !r.series.length;
  }, 250);
  input.addEventListener("input", buscarSeries);
  input.addEventListener("blur", () => setTimeout(() => { lista.hidden = true; }, 150));
  input.addEventListener("keydown", (e) => { if (e.key === "Enter") e.preventDefault(); });
  return el("div", { class: "buscador-series" }, input, lista);
}
