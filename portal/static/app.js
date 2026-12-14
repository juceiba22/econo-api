"use strict";

// ---------------------------------------------------------------- utilidades

const $ = (sel, raiz = document) => raiz.querySelector(sel);
const MAX_SERIES = 8;

/** Crea un elemento. Los textos van siempre por textContent (los títulos vienen de APIs externas). */
function el(tag, attrs = {}, ...hijos) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k === "class") n.className = v;
    else if (k === "style") n.style.cssText = v;
    else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
    else n.setAttribute(k, v === true ? "" : v);
  }
  for (const h of hijos.flat()) if (h != null) n.append(h instanceof Node ? h : document.createTextNode(String(h)));
  return n;
}

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const css = (nombre) => getComputedStyle(document.documentElement).getPropertyValue(nombre).trim();
const colorSlot = (slot) => css(`--s${slot}`);

function fmt(v, decimales) {
  if (v == null || !isFinite(v)) return "–";
  const a = Math.abs(v);
  if (decimales != null) {
    return new Intl.NumberFormat("es-AR", { minimumFractionDigits: decimales, maximumFractionDigits: decimales }).format(v);
  }
  const d = a >= 10000 ? 0 : a >= 100 ? 1 : a >= 1 ? 2 : a === 0 ? 0 : 4;
  return new Intl.NumberFormat("es-AR", { maximumFractionDigits: d, minimumFractionDigits: a >= 1 && a < 10000 ? d : 0 }).format(v);
}

/** Etiquetas de eje: sin decimales innecesarios. */
function fmtEje(v) {
  const a = Math.abs(v);
  return new Intl.NumberFormat("es-AR", { maximumFractionDigits: a >= 100 ? 0 : a >= 1 ? 1 : 3 }).format(v);
}

function fmtFecha(f, frecuencia) {
  if (!f) return "–";
  const [a, m, d] = f.split("-");
  if (frecuencia === "Anual") return a;
  if (frecuencia === "Trimestral") return `${Math.ceil(Number(m) / 3)}° trim. ${a}`;
  if (frecuencia === "Semestral") return `${Number(m) <= 6 ? 1 : 2}° sem. ${a}`;
  if (frecuencia === "Mensual") return `${m}/${a}`;
  return `${d}/${m}/${a}`;
}

const esPorcentaje = (unidad) => /%|porcentaje|tasa|percent|tna|tea/i.test(unidad || "");

async function api(ruta) {
  const r = await fetch(ruta);
  if (!r.ok) throw new Error(`${r.status} ${await r.text()}`);
  return r.json();
}

function debounce(fn, ms) {
  let t;
  return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); };
}

// ---------------------------------------------------------------- tema

function aplicarTema(t) {
  if (t) document.documentElement.dataset.theme = t;
  else delete document.documentElement.dataset.theme;
}
aplicarTema(localStorage.getItem("tema"));
$("#tema").addEventListener("click", () => {
  const oscuro = getComputedStyle(document.documentElement).colorScheme.includes("dark");
  const nuevo = oscuro ? "light" : "dark";
  localStorage.setItem("tema", nuevo);
  aplicarTema(nuevo);
  if (graficos.length) dibujar();
  if (graficosPanel.length) enrutar();
});

// ---------------------------------------------------------------- navegación

function leerHash() {
  const [vista, qs] = location.hash.replace(/^#/, "").split("?");
  return { vista: vista || "monitor", params: new URLSearchParams(qs || "") };
}

function mostrarVista(vista, modulo = null, seccion = null) {
  for (const s of document.querySelectorAll(".vista")) s.classList.toggle("activa", s.id === `vista-${vista}`);
  for (const a of document.querySelectorAll(".lateral .nav-item")) {
    a.classList.toggle("activa", modulo ? a.dataset.modulo === modulo : a.dataset.vista === vista);
  }
  for (const d of document.querySelectorAll(".nav-sub")) d.hidden = d.dataset.modulo !== modulo;
  for (const a of document.querySelectorAll(".nav-sub a")) a.classList.toggle("activa", a.dataset.seccion === seccion && a.dataset.modulo === modulo);
  if (modulo) document.body.dataset.modulo = modulo; else delete document.body.dataset.modulo;
}

async function enrutar() {
  const { vista, params } = leerHash();
  if (vista.startsWith("m/")) {
    const [, modulo, seccion] = vista.split("/");
    mostrarVista("modulo", modulo, seccion || "resumen");
    await mostrarModulo(modulo, seccion || "resumen", params);
    return;
  }
  for (const g of graficosPanel) g.dispose();
  graficosPanel = [];
  if (vista.startsWith("herramientas")) {
    mostrarVista("herramientas");
    await mostrarHerramienta(vista.split("/")[1] || "inflacion", params);
    return;
  }
  mostrarVista(vista);
  if (vista === "monitor" && !monitorCargado) cargarMonitor();
  if (vista === "fuentes") cargarFuentes();
  if (vista === "informes") mostrarInformes();
  if (vista === "explorar") {
    if (!explorarIniciado) iniciarExplorador();
    const ids = (params.get("s") || "").split(",").filter(Boolean);
    estado.rango = params.has("r") ? Number(params.get("r")) : estado.rango;
    estado.transf = params.get("t") || estado.transf;
    if (params.has("modulo")) { $("#f-modulo").value = params.get("modulo"); $("#f-estado").value = params.get("estado") || ""; buscar(); }
    await sincronizarSeries(ids);
  }
}

function actualizarHash() {
  const p = new URLSearchParams();
  if (estado.series.length) p.set("s", estado.series.map((s) => s.id).join(","));
  p.set("r", estado.rango);
  p.set("t", estado.transf);
  const nuevo = `#explorar?${p.toString().replace(/%3A/g, ":").replace(/%2C/g, ",")}`;
  if (location.hash !== nuevo) history.replaceState(null, "", nuevo);
}

window.addEventListener("hashchange", enrutar);

// Barra lateral plegable (estado recordado)
if (localStorage.getItem("plegado") === "1") document.body.classList.add("plegado");
$("#plegar").addEventListener("click", () => {
  const plegado = document.body.classList.toggle("plegado");
  localStorage.setItem("plegado", plegado ? "1" : "0");
  $("#plegar").setAttribute("aria-expanded", String(!plegado));
  setTimeout(() => graficos.forEach((g) => g.resize()), 50);
});

// ---------------------------------------------------------------- módulos

let MODULOS = [];
const datosModulo = new Map();

async function cargarNavModulos() {
  MODULOS = await api("/api/modulos");
  $("#nav-modulos").replaceChildren(...MODULOS.flatMap((m) => [
    el("a", { href: `#m/${m.id}/resumen`, class: "nav-item", "data-modulo": m.id, style: `--mod-item:var(--m-${m.id})`,
      title: `${m.nombre}: ${fmt(m.vigentes, 0)} series vigentes de ${fmt(m.series, 0)}` },
      el("span", { class: "ico", "aria-hidden": "true" }, el("span", { class: "punto" })),
      el("span", { class: "txt" }, m.nombre)),
    el("div", { class: "nav-sub", "data-modulo": m.id, style: `--mod-item:var(--m-${m.id})`, hidden: true },
      ...m.secciones.flatMap((s, i) => [
        s.grupo && s.grupo !== m.secciones[i - 1]?.grupo ? el("span", { class: "nav-grupo" }, s.grupo) : null,
        el("a", { href: `#m/${m.id}/${s.id}`, "data-modulo": m.id, "data-seccion": s.id, class: s.grupo ? "en-grupo" : null }, s.nombre),
      ].filter(Boolean))),
  ]));
}

/** Pestañas de sección: las secciones de un grupo se reúnen en una sola pestaña con una segunda fila propia. */
function pestanasModulo(m, sec) {
  const pestana = (s, texto, activa) => el("a", { href: `#m/${m.id}/${s.id}`, class: activa ? "activa" : null },
    texto, s.conteo && !s.grupo ? el("span", { class: "cuenta", title: s.estado_defecto === "historica" ? "Series históricas" : "Series vigentes" },
      fmt(s.estado_defecto === "historica" ? s.conteo.total : s.conteo.vigentes, 0)) : null);
  const vistos = new Set();
  const fila1 = [];
  for (const s of m.secciones) {
    if (!s.grupo) { fila1.push(pestana(s, s.nombre, s.id === sec.id)); continue; }
    if (vistos.has(s.grupo)) continue;
    vistos.add(s.grupo);
    fila1.push(pestana(s, s.grupo, sec.grupo === s.grupo));
  }
  const fila2 = sec.grupo ? m.secciones.filter((s) => s.grupo === sec.grupo).map((s) => pestana(s, s.nombre, s.id === sec.id)) : [];
  return [fila1, fila2];
}

async function mostrarModulo(mid, sid, params) {
  const cont = $("#modulo-contenido");
  if (!datosModulo.has(mid)) {
    cont.replaceChildren(el("p", { class: "secundario" }, "Cargando…"));
    try { datosModulo.set(mid, await api(`/api/modulo/${encodeURIComponent(mid)}`)); }
    catch (err) { cont.replaceChildren(el("p", { class: "secundario" }, `No se pudo cargar el módulo: ${err.message}`)); return; }
  }
  const m = datosModulo.get(mid);
  const resumen = MODULOS.find((x) => x.id === mid);
  $("#modulo-nombre").textContent = m.nombre;
  $("#modulo-descripcion").replaceChildren(m.descripcion,
    resumen ? el("div", { class: "cifras" }, `${fmt(resumen.vigentes, 0)} series vigentes · ${fmt(resumen.series, 0)} en total (incluye históricas)`) : null);
  const sec = m.secciones.find((s) => s.id === sid) || m.secciones[0];
  const [fila1, fila2] = pestanasModulo(m, sec);
  $("#modulo-subnav").replaceChildren(...fila1);
  $("#modulo-subnav2").replaceChildren(...fila2);
  $("#modulo-subnav2").hidden = !fila2.length;
  if (sec.observatorio) {
    await dashboard(cont, m, sec, params);
  } else if (sec.tarjetas) {
    const subPaneles = sec.paneles ? el("div", { class: "resumen-paneles" }) : null;
    cont.replaceChildren(
      el("div", { class: "tarjetas" }, ...sec.tarjetas.map(tarjetaMonitor)),
      subPaneles,
      m.faltantes.length ? el("div", { class: "panel" },
        el("h2", {}, "Indicadores prioritarios sin fuente vigente"),
        el("p", { class: "secundario" }, "No se muestran porque la base no tiene una serie actualizada. No se generan datos sustitutos."),
        el("ul", { class: "faltantes" }, ...m.faltantes.map((f) => el("li", {}, el("strong", {}, f.indicador), el("span", { class: "secundario" }, f.detalle))))) : null);
    if (subPaneles) await dashboard(subPaneles, m, sec, params);
  } else if (sec.paneles) {
    await dashboard(cont, m, sec, params);
  } else {
    seccionSeries(cont, m, sec, params);
  }
}

// ---------------------------------------------------------------- dashboards (paneles)

let graficosPanel = [];
const cachePaneles = new Map();
window.addEventListener("resize", debounce(() => graficosPanel.forEach((g) => g.resize()), 100));

const PERIODOS = [[1, "1A"], [3, "3A"], [5, "5A"], [10, "10A"], [0, "Todo"]];

async function dashboard(cont, m, sec, params) {
  for (const g of graficosPanel) g.dispose();
  graficosPanel = [];
  const periodo = params.has("p") ? Number(params.get("p")) : null;   // null = período propio de cada panel
  const irPeriodo = (v) => {
    const p = new URLSearchParams(params);
    if (v == null) p.delete("p"); else p.set("p", v);
    location.hash = `#m/${m.id}/${sec.id}${p.toString() ? "?" + p : ""}`;
  };
  const control = el("div", { class: "segmentado", role: "group", "aria-label": "Período de los gráficos" },
    el("button", { class: periodo == null ? "activo" : null, onclick: () => irPeriodo(null), title: "Período sugerido para cada gráfico" }, "Sugerido"),
    ...PERIODOS.map(([v, t]) => el("button", { class: periodo === v ? "activo" : null, onclick: () => irPeriodo(v) }, t)));
  const grilla = el("div", { class: "paneles" });
  const listaSeries = el("details", { class: "panel todas-series" },
    el("summary", {}, `Todas las series de la sección (${fmt(sec.conteo?.vigentes ?? 0, 0)} vigentes)`), el("div"));
  listaSeries.addEventListener("toggle", () => {
    if (listaSeries.open && !listaSeries.dataset.cargada) {
      listaSeries.dataset.cargada = "1";
      seccionSeries(listaSeries.lastChild, m, sec, new URLSearchParams());
    }
  }, { once: false });
  cont.replaceChildren(el("div", { class: "barra-dashboard" }, el("span", { class: "secundario" }, "Período:"), control), grilla,
    ...(sec.observatorio ? [] : [listaSeries]));

  const prov = sec.selector_provincia ? (params.get("prov") || "06") : "06";
  // cadena elegida: en "Cadenas" sin cadena se ve el catálogo; en las demás secciones, tabaco por defecto
  const cadena = sec.selector_cadena ? (params.get("cadena") || (sec.id === "cadenas" ? "" : "tabaco")) : "";
  if (sec.selector_cadena && m.cadenas) {
    const irCadena = (id) => { const q = new URLSearchParams(params); if (id) q.set("cadena", id); else q.delete("cadena"); location.hash = `#m/${m.id}/${sec.id}?${q}`; };
    const grupos = [["Cadenas piloto", m.cadenas.filter((c) => c.piloto)], ["Otras cadenas", m.cadenas.filter((c) => !c.piloto)]];
    cont.firstChild.prepend(el("label", { class: "selector-cadena" }, el("span", { class: "secundario" }, "Cadena:"),
      el("select", { "aria-label": "Cadena productiva", onchange: (e) => irCadena(e.target.value) },
        sec.id === "cadenas" ? el("option", { value: "", selected: !cadena ? true : null }, "Catálogo de cadenas") : null,
        ...grupos.map(([t, cs]) => el("optgroup", { label: t }, ...cs.map((c) => el("option", { value: c.id, selected: c.id === cadena ? true : null },
          c.nombre + (c.cobertura === "sin_fuente" ? " (sin fuente)" : c.cobertura === "parcial" ? " (parcial)" : ""))))))));
    sec.irCadena = irCadena;
  }
  const clave = `${m.id}/${sec.id}/${prov}/${cadena}`;
  let paneles = cachePaneles.get(clave);
  if (!paneles) {
    grilla.replaceChildren(el("p", { class: "secundario" }, "Cargando…"));
    try { paneles = await api(`/api/paneles/${m.id}/${sec.id}?prov=${prov}${cadena ? `&cadena=${encodeURIComponent(cadena)}` : ""}`); cachePaneles.set(clave, paneles); }
    catch (err) { grilla.replaceChildren(el("p", { class: "secundario" }, `No se pudieron cargar los paneles: ${err.message}`)); return; }
  }
  grilla.replaceChildren();
  // el período solo aplica si hay gráficos temporales
  const sinTiempo = ["barras", "tabla_sub", "piramide", "tabla_provincias", "departamentos", "barras_provincias", "tabla", "ficha", "aviso"];
  const sinPeriodo = paneles.every((p) => sinTiempo.includes(p.tipo));
  cont.firstChild.querySelector(".segmentado").hidden = sinPeriodo;
  cont.firstChild.querySelector(".segmentado").previousSibling.hidden = sinPeriodo;
  for (const p of paneles) if (p.tipo === "tabla" && p.enlace === "cadena") p.irCadena = sec.irCadena;
  const tablaProv = paneles.find((p) => p.tipo === "tabla_provincias");
  if (sec.selector_provincia && tablaProv) {
    const irProv = (codigo) => { const q = new URLSearchParams(params); q.set("prov", codigo); location.hash = `#m/${m.id}/${sec.id}?${q}`; };
    cont.firstChild.append(el("span", { class: "secundario", style: "margin-left:16px" }, "Provincia:"),
      el("select", { "aria-label": "Provincia", onchange: (e) => irProv(e.target.value) },
        ...[...tablaProv.filas].sort((a, b) => a.provincia.localeCompare(b.provincia))
          .map((f) => el("option", { value: f.codigo, selected: f.codigo === prov ? true : null }, f.provincia))));
    tablaProv.irProv = irProv;
  }
  pendientesPanel = [];
  for (const p of paneles) grilla.append(dibujarPanel(p, periodo));
  iniciarPendientes();
}

function recortar(datos, anios) {
  if (!anios || !datos.length) return datos;
  const d = new Date(datos[datos.length - 1][0] + "T00:00:00Z");
  d.setUTCFullYear(d.getUTCFullYear() - anios);
  const desde = d.toISOString().slice(0, 10);
  return datos.filter((x) => x[0] > desde);
}

function pieDePanel(p, series) {
  const fuentes = [...new Set(series.map((s) => s.fuente).filter(Boolean))].join(", ");
  const fin = series.map((s) => s.fin || s.fecha).filter(Boolean).sort().pop();
  const frec = series[0]?.frecuencia;
  const ids = series.map((s) => s.id).filter((id) => id && !id.startsWith("demografia:") && !id.startsWith("obs:")).slice(0, MAX_SERIES);
  return el("div", { class: "pie-panel" },
    el("span", { class: "secundario" }, [fuentes && `Fuente: ${fuentes}`, fin && `último dato ${fmtFecha(fin, frec)}`].filter(Boolean).join(" · ")),
    el("span", { class: "espaciador" }),
    ids.length ? el("a", { href: `#explorar?s=${ids.join(",")}&r=5&t=nivel`, title: "Abrir estas series en el explorador" }, "Explorar") : null,
    p.tipo !== "tabla_sub" ? el("button", { class: "enlace", onclick: () => csvPanel(p, series) }, "CSV") : null);
}

function csvPanel(p, series) {
  const q = (t) => `"${String(t ?? "").replace(/"/g, '""')}"`;
  let lineas;
  if (p.tipo === "barras") {
    lineas = [["indicador", "fecha", "valor", "id"].join(","), ...p.filas.map((f) => [q(f.etiqueta), f.fecha, f.valor ?? "", f.id].join(","))];
  } else {
    const fechas = new Map();
    series.forEach((s, k) => s.datos.forEach(([f, v]) => {
      if (!fechas.has(f)) fechas.set(f, new Array(series.length).fill(""));
      fechas.get(f)[k] = v;
    }));
    lineas = [["fecha", ...series.map((s) => q(`${s.etiqueta} [${s.unidad ?? ""}]`))].join(","),
      ...[...fechas.entries()].sort((a, b) => (a[0] < b[0] ? -1 : 1)).map(([f, vs]) => [f, ...vs].join(","))];
  }
  const blob = new Blob(["\ufeff" + lineas.join("\n")], { type: "text/csv;charset=utf-8" });
  const a = el("a", { href: URL.createObjectURL(blob), download: `${p.titulo.replace(/[^\wáéíóúñ]+/gi, "_").slice(0, 60)}.csv` });
  a.click();
  URL.revokeObjectURL(a.href);
}

function dibujarPanel(p, periodo) {
  const anios = periodo ?? p.anios ?? 0;
  const caja = el("section", { class: `panel panel-${p.tipo}${["tabla_sub", "multiples", "tabla_provincias", "tabla", "ficha"].includes(p.tipo) ? " ancho" : ""}` },
    el("h2", {}, p.titulo));
  if (p.tipo === "ficha") { panelFicha(caja, p); return caja; }
  if (p.tipo === "aviso") { caja.append(el("p", { class: "aviso-panel" }, p.texto)); return caja; }
  if (p.tipo === "tabla") {
    panelTablaGenerica(caja, p);
    if (p.nota) caja.append(el("p", { class: "nota-panel" }, p.nota));
    return caja;
  }
  const series = (p.series || []).filter((s) => !s.error);
  const errores = (p.series || []).filter((s) => s.error);
  if (p.subtitulo) caja.append(el("div", { class: "subtitulo-panel" }, p.subtitulo));
  if (p.tipo === "barras") panelBarras(caja, p);
  else if (p.tipo === "tabla_sub") panelTabla(caja, p);
  else if (p.tipo === "piramide") panelPiramide(caja, p);
  else if (p.tipo === "tabla_provincias") panelProvincias(caja, p);
  else if (p.tipo === "departamentos") panelDepartamentos(caja, p);
  else if (p.tipo === "multiples") panelMultiples(caja, series, anios);
  else panelLinea(caja, p, series.map((s, i) => ({ ...s, slot: i + 1, datos: recortar(s.datos, anios) })));
  if (p.nota) caja.append(el("p", { class: "nota-panel" }, p.nota));
  for (const e of errores) caja.append(el("p", { class: "nota-panel" }, `${e.etiqueta}: ${e.error}`));
  caja.append(pieDePanel(p, ["barras", "tabla_provincias", "departamentos"].includes(p.tipo) ? (p.filas || []).map((f) => ({ ...f, fuente: f.fuente || "INDEC" }))
    : p.tipo === "piramide" ? [{ fuente: "INDEC" }] : series));
  return caja;
}

// Los paneles se arman fuera del documento: los gráficos se inician recién cuando el contenedor ya tiene tamaño
let pendientesPanel = [];
function iniciarGrafico(div, opciones) {
  pendientesPanel.push([div, opciones]);
}
function iniciarPendientes() {
  for (const [div, opciones] of pendientesPanel) {
    const g = echarts.init(div, null, { renderer: "canvas" });
    g.setOption(opciones);
    graficosPanel.push(g);
  }
  pendientesPanel = [];
}

function ejesBase() {
  const tinta2 = css("--tinta-2"), grilla = css("--grilla"), eje = css("--eje");
  return {
    animation: false, textStyle: { fontFamily: css("--fuente") },
    grid: { left: 8, right: 16, top: 12, bottom: 8, containLabel: true },
    xAxis: { type: "time", axisLine: { lineStyle: { color: eje } }, axisTick: { show: false }, axisLabel: { color: tinta2, hideOverlap: true }, splitLine: { show: false } },
    yAxis: { type: "value", axisLabel: { color: tinta2, formatter: fmtEje }, splitLine: { lineStyle: { color: grilla } } },
  };
}

function tooltipEje(series) {
  const tinta2 = css("--tinta-2");
  return {
    trigger: "axis", backgroundColor: css("--superficie"), borderColor: css("--grilla"), textStyle: { color: css("--tinta"), fontSize: 12 },
    axisPointer: { type: "line", lineStyle: { color: css("--eje") } },
    formatter: (items) => {
      if (!items.length) return "";
      const fecha = fmtFecha(new Date(items[0].value[0]).toISOString().slice(0, 10), series[0]?.frecuencia);
      return `<div style="color:${tinta2}">${esc(fecha)}</div>` + items.map((it) =>
        `<div style="display:flex;gap:8px;align-items:center;margin-top:3px"><span style="width:14px;height:2px;background:${it.color}"></span>
         <strong style="font-variant-numeric:tabular-nums">${esc(fmt(it.value[1]))}</strong><span style="color:${tinta2}">${esc(it.seriesName)}</span></div>`).join("");
    },
  };
}

function leyendaPanel(series) {
  return el("ul", { class: "leyenda" }, ...series.map((s) => el("li", {},
    el("span", { class: "linea", style: `background:${colorSlot(s.slot)}` }),
    el("span", { class: "nombre", title: s.titulo || s.etiqueta }, s.etiqueta),
    el("span", { class: "secundario", style: "font-variant-numeric:tabular-nums" }, s.datos.length ? fmt(s.datos[s.datos.length - 1][1]) : "–"))));
}

function panelLinea(caja, p, series) {
  if (!series.length) { caja.append(el("p", { class: "secundario" }, "Sin datos.")); return; }
  const columnas = p.tipo === "columnas";
  if (!columnas && series.length > 1) caja.append(leyendaPanel(series));
  caja.append(el("div", { class: "unidad-panel" }, series[0].unidad || ""));
  const div = el("div", { class: "grafico-panel" });
  caja.append(div);
  const valores = series.flatMap((s) => s.datos.map((d) => d[1]));
  const cruzaCero = Math.min(...valores) < 0 && Math.max(...valores) > 0;
  const ref = p.tipo === "ratio" ? 100 : cruzaCero ? 0 : null;
  const o = ejesBase();
  o.yAxis.scale = !columnas && ref === null;
  o.tooltip = tooltipEje(series);
  o.series = series.map((s, i) => ({
    name: s.etiqueta, type: columnas ? "bar" : "line", showSymbol: false, symbolSize: 8, color: colorSlot(s.slot),
    lineStyle: { width: 2 }, barMaxWidth: 14, itemStyle: columnas ? { borderRadius: [2, 2, 0, 0] } : undefined,
    emphasis: { disabled: true }, data: s.datos,
    markLine: i === 0 && ref !== null ? { silent: true, symbol: "none", label: { show: false }, lineStyle: { color: css("--eje"), type: "solid", width: 1 }, data: [{ yAxis: ref }] } : undefined,
  }));
  iniciarGrafico(div, o);
}

function panelMultiples(caja, series, anios) {
  const grilla = el("div", { class: "multiples" });
  caja.append(grilla);
  for (const s of series) {
    const datos = recortar(s.datos, anios);
    const ult = datos[datos.length - 1];
    const div = el("div", { class: "grafico-mini" });
    grilla.append(el("div", { class: "mini" },
      el("div", { class: "mini-titulo" }, el("span", {}, s.etiqueta),
        el("strong", {}, ult ? fmt(ult[1]) : "–"), el("span", { class: "secundario" }, ult ? fmtFecha(ult[0], s.frecuencia) : "")),
      div));
    const o = ejesBase();
    o.yAxis.scale = true;
    o.yAxis.splitNumber = 3;
    o.tooltip = tooltipEje([s]);
    o.series = [{ name: s.etiqueta, type: "line", showSymbol: false, symbolSize: 8, color: colorSlot(1), lineStyle: { width: 2 }, emphasis: { disabled: true }, data: datos }];
    iniciarGrafico(div, o);
  }
}

/** En rankings se usa una precisión fija: 1 decimal para porcentajes y variaciones. */
function fmtBarra(v, unidad) {
  if (esPorcentaje(unidad)) return fmt(v, 1);
  return Math.abs(v) < 100 ? fmt(v, 2) : fmtTarjeta(v);
}

function panelBarras(caja, p) {
  if (!p.filas?.length) { caja.append(el("p", { class: "secundario" }, "Sin datos.")); return; }
  const periodoTxt = p.periodo_txt || (p.ventana ? `${p.ventana} meses a ${fmtFecha(p.fecha, p.frecuencia)}` : fmtFecha(p.fecha, p.frecuencia));
  const topTxt = p.top && p.total_grupo > p.filas.length ? ` · ${p.filas.length} principales de ${p.total_grupo}` : "";
  caja.append(el("div", { class: "unidad-panel" }, `${p.unidad || ""} · ${periodoTxt}${topTxt}`));
  const filas = [...p.filas].reverse();   // el mayor arriba
  const div = el("div", { class: "grafico-panel", style: `height:${Math.max(160, filas.length * 26 + 30)}px` });
  caja.append(div);
  const tinta2 = css("--tinta-2");
  iniciarGrafico(div, {
    animation: false, textStyle: { fontFamily: css("--fuente") },
    grid: { left: 8, right: p.ventana ? 110 : 56, top: 4, bottom: 4, containLabel: true },
    xAxis: { type: "value", axisLabel: { show: false }, splitLine: { show: false } },
    yAxis: { type: "category", data: filas.map((f) => f.etiqueta + (f.otra_fecha ? " *" : "")), axisTick: { show: false },
      axisLine: { lineStyle: { color: css("--eje") } }, axisLabel: { color: tinta2, width: 210, overflow: "truncate" } },
    tooltip: { trigger: "item", backgroundColor: css("--superficie"), borderColor: css("--grilla"), textStyle: { color: css("--tinta"), fontSize: 12 },
      formatter: (it) => {
        const f = filas[it.dataIndex];
        const v = f.var != null ? `<br>Var. vs. 12 meses previos: <strong>${esc((f.var > 0 ? "+" : "") + fmt(f.var, 1))}%</strong>` : "";
        const inc = f.incompleta ? `<br><span style="color:${tinta2}">Sin datos en algunos meses</span>` : "";
        return `${esc(f.etiqueta)}<br><strong>${esc(fmt(f.valor))}</strong> ${esc(f.unidad || "")}${v}<br><span style="color:${tinta2}">${esc(periodoTxt)}</span>${inc}`;
      } },
    series: [{
      type: "bar", barMaxWidth: 16, emphasis: { disabled: true },
      data: filas.map((f) => ({ value: f.valor, itemStyle: { color: f.destacada ? css("--tinta-2") : colorSlot(1), borderRadius: f.valor >= 0 ? [0, 2, 2, 0] : [2, 0, 0, 2] } })),
      label: { show: true, position: "right", color: css("--tinta"), formatter: (it) => {
        const f = filas[it.dataIndex];
        return fmtBarra(it.value, p.unidad) + (f.var != null ? `  (${f.var > 0 ? "+" : ""}${fmt(f.var, 0)}%)` : "");
      } },
    }],
  });
  if (filas.some((f) => f.otra_fecha)) caja.append(el("p", { class: "nota-panel" }, "* Último dato disponible con fecha distinta a la de referencia."));
}

/** Tabla ordenable genérica. cols: [clave, título, formato?]; formato numérico → columna alineada a la derecha. */
function tablaOrdenable(cols, filas, { orden: inicial, onFila, seleccion } = {}) {
  let orden = inicial || { col: cols[0][0], desc: false };
  const tabla = el("table", { class: "tabla tabla-precios" });
  function pintar() {
    const fs = [...filas].sort((a, b) => {
      const x = a[orden.col], y = b[orden.col];
      const c = typeof x === "string" ? x.localeCompare(y) : (x ?? -Infinity) - (y ?? -Infinity);
      return orden.desc ? -c : c;
    });
    tabla.replaceChildren(
      el("thead", {}, el("tr", {}, ...cols.map(([k, t, f]) => el("th", {
        class: f ? "num ordenable" : "ordenable", "aria-sort": orden.col === k ? (orden.desc ? "descending" : "ascending") : null,
        onclick: () => { orden = { col: k, desc: orden.col === k ? !orden.desc : true }; pintar(); },
      }, t, orden.col === k ? (orden.desc ? " ▾" : " ▴") : "")))),
      el("tbody", {}, ...fs.map((r) => el("tr", {
        class: [onFila ? "fila-enlace" : "", seleccion && seleccion(r) ? "fila-elegida" : ""].join(" ").trim() || null,
        onclick: onFila ? () => onFila(r) : null,
      }, ...cols.map(([k, , f]) => el("td", { class: f ? "num" : null }, f ? f(r[k]) : r[k]))))));
  }
  pintar();
  return el("div", { class: "tabla-contenedor" }, tabla);
}

const fmtPersonas = (v) => fmt(v, 0);
const fmtPct1 = (v) => (v == null ? "–" : fmt(v, 1));

const FORMATOS = { num0: (v) => (v == null ? "–" : fmt(v, 0)), num1: (v) => (v == null ? "–" : fmt(v, 1)),
  anio: (v) => (v == null ? "–" : String(v)) };

/** Tabla genérica del observatorio: columnas [clave, título, formato]; con enlace "cadena" cada fila abre su ficha. */
function panelTablaGenerica(caja, p) {
  const cols = p.columnas.map(([k, t, f]) => [k, t, f ? FORMATOS[f] : null]);
  caja.append(tablaOrdenable(cols, p.filas, { orden: { col: cols[0][0], desc: false },
    onFila: p.enlace === "cadena" && p.irCadena ? (r) => p.irCadena(r.id) : null }));
}

/** Ficha de una cadena: descripción, cobertura, provincias, limitaciones y fuentes con su URL de origen. */
function panelFicha(caja, p) {
  caja.append(...[
    el("p", {}, p.descripcion),
    el("div", { class: "ficha-datos" },
      el("span", { class: `etiqueta-cobertura cobertura-${p.cobertura_id}` }, p.cobertura),
      el("span", { class: "secundario" }, p.categoria + (p.piloto ? " · cadena piloto" : "")),
      p.provincias.length ? el("span", { class: "secundario" }, "Provincias principales: " + p.provincias.join(", ")) : null),
    p.limitaciones.length ? el("div", {}, el("h3", {}, "Limitaciones de los datos"),
      el("ul", { class: "limitaciones" }, ...p.limitaciones.map((t) => el("li", {}, t)))) : null,
    el("details", { class: "fuentes-ficha" }, el("summary", {}, `Fuentes y trazabilidad (${p.fuentes.length} archivos)`),
      el("div", { class: "tabla-contenedor" }, el("table", { class: "tabla" },
        el("thead", {}, el("tr", {}, ...["Organismo", "Archivo", "Publicado", "Descargado", "Registros", "SHA-256"].map((t) => el("th", {}, t)))),
        el("tbody", {}, ...p.fuentes.map((f) => el("tr", {},
          el("td", {}, f.organismo),
          el("td", {}, f.url ? el("a", { href: f.url, target: "_blank", rel: "noopener noreferrer" }, f.archivo) : f.archivo),
          el("td", { class: "secundario" }, f.publicado || "–"), el("td", { class: "secundario" }, f.descargado),
          el("td", { class: "num" }, fmt(f.registros, 0)), el("td", { class: "secundario mono" }, f.sha256))))))),
  ].filter(Boolean));
}

function panelProvincias(caja, p) {
  caja.append(el("div", { class: "unidad-panel" }, `Año ${p.anio}; crecimiento proyectado ${p.anio}-${p.hasta}`),
    tablaOrdenable([["provincia", "Provincia"], ["poblacion", "Población", fmtPersonas], ["participacion", "% del país", fmtPct1],
      ["crecimiento", `Crec. % ${p.anio}-${p.hasta}`, fmtPct1], ["pct_65", "% 65 y más", fmtPct1],
      ["dependencia", "Dependencia", fmtPct1], ["envejecimiento", "Envejecimiento", fmtPct1]], p.filas,
    { orden: { col: "poblacion", desc: true }, onFila: (r) => p.irProv?.(r.codigo), seleccion: (r) => r.codigo === p.seleccion }));
}

function panelDepartamentos(caja, p) {
  caja.append(el("div", { class: "unidad-panel" }, `${p.filas.length} departamentos · año ${Math.min(p.anio, p.hasta)}; crecimiento hasta ${p.hasta}`),
    tablaOrdenable([["departamento", "Departamento"], ["poblacion", "Población", fmtPersonas], ["participacion", "% de la provincia", fmtPct1],
      ["crecimiento", `Crec. % al ${p.hasta}`, fmtPct1]], p.filas, { orden: { col: "poblacion", desc: true } }));
}

function panelPiramide(caja, p) {
  const [actual, comparar] = p.anios.map(String);
  const datos = p.datos[actual] || [];
  const comp = comparar ? p.datos[comparar] : null;
  caja.append(el("ul", { class: "leyenda" },
    el("li", {}, el("span", { class: "linea", style: `background:${colorSlot(1)};height:8px` }), el("span", { class: "nombre" }, `Varones ${actual}`)),
    el("li", {}, el("span", { class: "linea", style: `background:${colorSlot(2)};height:8px` }), el("span", { class: "nombre" }, `Mujeres ${actual}`)),
    comp ? el("li", {}, el("span", { class: "linea", style: `background:${css("--tinta")}` }), el("span", { class: "nombre" }, `Perfil ${comparar}`)) : null));
  const div = el("div", { class: "grafico-panel", style: "height:420px" });
  caja.append(div);
  const tinta2 = css("--tinta-2");
  const max = Math.max(...datos.flatMap((d) => [d.varones, d.mujeres]), ...(comp || []).flatMap((d) => [d.varones, d.mujeres]));
  const linea = (k, signo) => ({
    type: "line", name: `${k} ${comparar}`, data: comp.map((d) => signo * d[k]), symbol: "none", step: "middle",
    lineStyle: { width: 1.5, color: css("--tinta") }, color: css("--tinta"), z: 5, emphasis: { disabled: true },
  });
  iniciarGrafico(div, {
    animation: false, textStyle: { fontFamily: css("--fuente") },
    grid: { left: 8, right: 16, top: 8, bottom: 8, containLabel: true },
    xAxis: { type: "value", min: -Math.ceil(max), max: Math.ceil(max), axisLabel: { color: tinta2, formatter: (v) => `${fmtEje(Math.abs(v))}%` },
      splitLine: { lineStyle: { color: css("--grilla") } } },
    yAxis: { type: "category", data: datos.map((d) => d.grupo), axisTick: { show: false }, axisLabel: { color: tinta2, fontSize: 11 },
      axisLine: { lineStyle: { color: css("--eje") } } },
    tooltip: { trigger: "axis", axisPointer: { type: "shadow" }, backgroundColor: css("--superficie"), borderColor: css("--grilla"),
      textStyle: { color: css("--tinta"), fontSize: 12 },
      formatter: (items) => `${esc(items[0].name)} años<br>` + items.map((it) => `${esc(it.seriesName)}: <strong>${esc(fmt(Math.abs(it.value), 2))}%</strong>`).join("<br>") },
    series: [
      { type: "bar", name: `Varones ${actual}`, stack: "p", data: datos.map((d) => -d.varones), color: colorSlot(1), barCategoryGap: "8%", emphasis: { disabled: true } },
      { type: "bar", name: `Mujeres ${actual}`, stack: "p", data: datos.map((d) => d.mujeres), color: colorSlot(2), emphasis: { disabled: true } },
      ...(comp ? [linea("varones", -1), linea("mujeres", 1)] : []),
    ],
  });
}

function panelTabla(caja, p) {
  let region = p.regiones.includes("GBA") ? "GBA" : p.regiones[0];
  let orden = { col: "var_ia", desc: true };
  let filtro = "";
  const tabla = el("table", { class: "tabla tabla-precios" });
  const selector = el("select", { "aria-label": "Región", onchange: (e) => { region = e.target.value; pintar(); } },
    ...p.regiones.map((r) => el("option", { value: r, selected: r === region ? true : null }, r)));
  const buscador = el("input", { type: "search", placeholder: "Filtrar productos…", oninput: (e) => { filtro = e.target.value.toLowerCase(); pintar(); } });
  caja.append(el("div", { class: "barra-seccion filtros" }, buscador, selector), el("div", { class: "tabla-contenedor" }, tabla));
  const COLS = [["producto", "Producto"], ["presentacion", "Presentación"], ["valor", "Precio ($)"], ["var_m", "Var. % mensual"], ["var_ia", "Var. % i.a."]];
  function pintar() {
    const filas = p.filas.filter((f) => f.region === region && (!filtro || f.producto.toLowerCase().includes(filtro)));
    filas.sort((a, b) => {
      const x = a[orden.col], y = b[orden.col];
      const c = typeof x === "string" ? x.localeCompare(y) : (x ?? -Infinity) - (y ?? -Infinity);
      return orden.desc ? -c : c;
    });
    tabla.replaceChildren(
      el("thead", {}, el("tr", {}, ...COLS.map(([k, t]) => el("th", {
        class: ["valor", "var_m", "var_ia"].includes(k) ? "num ordenable" : "ordenable", "aria-sort": orden.col === k ? (orden.desc ? "descending" : "ascending") : null,
        onclick: () => { orden = { col: k, desc: orden.col === k ? !orden.desc : true }; pintar(); },
      }, t, orden.col === k ? (orden.desc ? " ▾" : " ▴") : "")))),
      el("tbody", {}, ...filas.map((f) => el("tr", { class: "fila-enlace", title: "Ver evolución en el explorador", onclick: () => { location.hash = `#explorar?s=${f.id}&r=0&t=nivel`; } },
        el("td", {}, f.producto), el("td", { class: "secundario" }, f.presentacion), el("td", { class: "num" }, fmt(f.valor, 2)),
        el("td", { class: "num" }, fmt(f.var_m, 1)), el("td", { class: "num" }, fmt(f.var_ia, 1))))));
  }
  pintar();
}

/** Sección genérica: series del módulo/subcategoría, vigentes primero; clic abre el explorador. */
async function seccionSeries(cont, m, sec, params) {
  const estadoSel = params.get("estado") ?? sec.estado_defecto ?? "vigente";
  const qs = new URLSearchParams({ modulo: sec.modulo_series || m.id, subcategoria: sec.subcategoria, orden: "relevancia", limite: 100 });
  if (estadoSel) qs.set("estado", estadoSel);
  if (params.get("q")) qs.set("q", params.get("q"));
  const filtro = el("select", { "aria-label": "Vigencia", onchange: (e) => {
    const p = new URLSearchParams(params); p.set("estado", e.target.value);
    location.hash = `#m/${m.id}/${sec.id}?${p}`;
  } }, ...[["vigente", "Solo vigentes"], ["rezagada", "Rezagadas"], ["historica", "Históricas"], ["", "Todas"]]
    .map(([v, t]) => el("option", { value: v, selected: v === estadoSel ? true : null }, t)));
  const buscador = el("input", { type: "search", placeholder: `Buscar en ${sec.nombre.toLowerCase()}…`, value: params.get("q") || "",
    onchange: (e) => { const p = new URLSearchParams(params); p.set("q", e.target.value); location.hash = `#m/${m.id}/${sec.id}?${p}`; } });
  const lista = el("ol", { class: "lista lista-seccion" });
  const total = el("span", { class: "secundario" }, "Cargando…");
  cont.replaceChildren(el("div", { class: "panel" },
    el("div", { class: "barra-seccion filtros" }, buscador, filtro, total),
    lista,
    el("p", { class: "secundario", style: "margin-top:10px" }, "Clic en una serie para graficarla en el explorador con todas las transformaciones disponibles.")));
  try {
    const res = await api(`/api/series?${qs}`);
    total.textContent = `${fmt(res.total, 0)} series${res.total > 100 ? " (se muestran 100; usá el buscador para acotar)" : ""}`;
    lista.replaceChildren(...res.series.map((s) => {
      const li = itemLista(s);
      li.onclick = null;
      li.title = "Abrir en el explorador";
      li.addEventListener("click", () => { location.hash = `#explorar?s=${s.id}&r=5&t=nivel`; });
      return li;
    }));
  } catch (err) {
    total.textContent = `Error: ${err.message}`;
  }
}

// ---------------------------------------------------------------- estado global (barra)

async function cargarEstadoGlobal() {
  try {
    const e = await api("/api/estado");
    $("#estado-global").textContent = `${fmt(e.series, 0)} series · ${fmt(e.datos, 0)} datos · actualizado ${e.actualizado ?? "–"}`;
    return e;
  } catch (err) {
    $("#estado-global").textContent = "Base no disponible";
    throw err;
  }
}

// ---------------------------------------------------------------- monitor

let monitorCargado = false;

function delta(actual, base, unidad) {
  if (actual == null || base == null) return { texto: "–", clase: "neutro" };
  let d, texto;
  if (esPorcentaje(unidad)) {
    d = actual - base;
    texto = `${d > 0 ? "+" : ""}${fmt(d, 2)} pp`;
  } else {
    if (base === 0) return { texto: "–", clase: "neutro" };
    d = (actual / base - 1) * 100;
    texto = `${d > 0 ? "+" : ""}${fmt(d, 1)}%`;
  }
  const flecha = d > 0 ? "▲ " : d < 0 ? "▼ " : "";
  return { texto: flecha + texto, clase: "neutro" };
}

function chispa(puntos) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 100 30");
  svg.setAttribute("preserveAspectRatio", "none");
  if (puntos.length < 2) return svg;
  const vs = puntos.map((p) => p[1]);
  const min = Math.min(...vs), max = Math.max(...vs), rango = max - min || 1;
  const xy = puntos.map((p, i) => `${(i / (puntos.length - 1)) * 100},${28 - ((p[1] - min) / rango) * 26}`);
  const linea = document.createElementNS(ns, "polyline");
  linea.setAttribute("points", xy.join(" "));
  linea.setAttribute("fill", "none");
  linea.setAttribute("stroke", "var(--s1)");
  linea.setAttribute("stroke-width", "2");
  linea.setAttribute("vector-effect", "non-scaling-stroke");
  linea.setAttribute("stroke-linejoin", "round");
  svg.append(linea);
  return svg;
}

async function cargarMonitor() {
  const cont = $("#tarjetas");
  cont.replaceChildren(el("p", { class: "secundario" }, "Cargando…"));
  try {
    const [secciones] = await Promise.all([api("/api/monitor"), navLista]);
    monitorCargado = true;
    cont.replaceChildren(...secciones.map((sec) => el("section", { class: "seccion-monitor" },
      el("h2", {}, sec.seccion, sec.modulo ? el("a", { class: "enlace-modulo", href: `#m/${sec.modulo}/${sec.modulo_seccion}` },
        `Ver en ${MODULOS.find((m) => m.id === sec.modulo)?.nombre ?? "módulo"} →`) : null),
      el("div", { class: "tarjetas" }, ...sec.series.map(tarjetaMonitor)))));
  } catch (err) {
    cont.replaceChildren(el("p", { class: "secundario" }, `No se pudo cargar el monitor: ${err.message}`));
  }
}

/** Valores enormes (p. ej. exportaciones en USD) se muestran en millones. */
function fmtTarjeta(v) {
  return v != null && Math.abs(v) >= 1e9 ? `${fmt(v / 1e6, 0)} M` : fmt(v);
}

function tarjetaMonitor(s) {
  const dPrev = delta(s.ultimo_valor, s.valor_anterior, s.unidad);
  const dAnio = delta(s.ultimo_valor, s.valor_anio, s.unidad);
  // valores enormes (p. ej. comercio en USD) se expresan en millones, aclarándolo en la unidad
  const enMillones = s.ultimo_valor != null && Math.abs(s.ultimo_valor) >= 1e9;
  const desde = s.chispa.length ? fmtFecha(s.chispa[0][0], s.frecuencia) : "";
  return el("button", {
    class: "tarjeta",
    title: `${s.titulo}\nFuente: ${s.fuente}\nGráfico desde ${desde}`,
    onclick: () => { location.hash = `#explorar?s=${s.id}&r=5&t=nivel`; },
  },
    el("span", { class: "titulo" }, s.etiqueta),
    el("span", { class: "valor" }, enMillones ? fmt(s.ultimo_valor / 1e6, 0) : fmt(s.ultimo_valor)),
    el("span", { class: "unidad" }, enMillones ? `Millones de ${s.unidad || "unidades"}` : s.unidad || ""),
    el("span", { class: "deltas" },
      el("span", { class: dPrev.clase, title: "Contra el dato anterior" }, `${dPrev.texto} ant.`),
      el("span", { class: dAnio.clase, title: "Contra el dato de hace un año" }, `${dAnio.texto} i.a.`)),
    chispa(s.chispa),
    el("span", { class: "fecha" }, `${fmtFecha(s.fin, s.frecuencia)} · ${s.fuente}`),
    s.nota ? el("span", { class: "etiqueta-nota" }, s.nota) : null,
    s.desactualizada ? el("span", { class: "marca-vieja" }, "⚠ Sin fuente vigente: último dato disponible") : null);
}

// ---------------------------------------------------------------- fuentes

async function cargarFuentes() {
  const e = await cargarEstadoGlobal();
  $("#tabla-fuentes tbody").replaceChildren(...e.fuentes.map((f) =>
    el("tr", {},
      el("td", {}, el("a", { href: `#explorar`, onclick: (ev) => { ev.preventDefault(); irAFuente(f.fuente); } }, f.nombre)),
      el("td", { class: "num" }, fmt(f.series, 0)),
      el("td", { class: "num" }, fmt(f.datos, 0)),
      el("td", {}, f.actualizado),
      el("td", {}, el("a", { href: f.url, target: "_blank", rel: "noopener" }, f.url.replace(/^https?:\/\//, ""))))));
  cargarCalidad();
}

const ESTADOS = ["vigente", "rezagada", "historica"];
const NOMBRE_ESTADO = { vigente: "Vigentes", rezagada: "Rezagadas", historica: "Históricas" };
const SEVERIDAD = { alta: ["✖", "Alta"], media: ["▲", "Media"], info: ["ℹ", "Info"] };

function tablaCruce(tabla, filas, clave, etiqueta) {
  const grupos = new Map();
  for (const r of filas) {
    if (!grupos.has(r[clave])) grupos.set(r[clave], {});
    grupos.get(r[clave])[r.estado] = r.series;
  }
  tabla.replaceChildren(
    el("thead", {}, el("tr", {}, el("th", {}, etiqueta), ...ESTADOS.map((e) => el("th", { class: "num" }, NOMBRE_ESTADO[e])), el("th", { class: "num" }, "% vigente"))),
    el("tbody", {}, ...[...grupos.entries()].map(([k, v]) => {
      const tot = ESTADOS.reduce((a, e) => a + (v[e] || 0), 0);
      return el("tr", {}, el("td", {}, MODULOS.find((m) => m.id === k)?.nombre ?? k), ...ESTADOS.map((e) => el("td", { class: "num" }, fmt(v[e] || 0, 0))),
        el("td", { class: "num" }, tot ? `${fmt(((v.vigente || 0) / tot) * 100, 0)}%` : "–"));
    })));
}

async function cargarCalidad() {
  const c = await api("/api/calidad");
  tablaCruce($("#tabla-vigencia"), c.resumen, "fuente", "Fuente");
  tablaCruce($("#tabla-vigencia-modulo"), c.por_modulo, "modulo", "Módulo");
  $("#tabla-hallazgos").replaceChildren(
    el("thead", {}, el("tr", {}, el("th", {}, "Severidad"), el("th", {}, "Tipo"), el("th", {}, "Serie"), el("th", {}, "Detalle"))),
    el("tbody", {}, ...c.hallazgos.map((h) => {
      const [ico, txt] = SEVERIDAD[h.severidad] || ["", h.severidad];
      return el("tr", {},
        el("td", {}, el("span", { class: `sev ${h.severidad}` }, el("span", { "aria-hidden": "true" }, ico), txt)),
        el("td", {}, h.tipo.replace(/_/g, " ")),
        el("td", {}, h.serie_id ? el("a", { href: `#explorar?s=${h.serie_id}&r=0&t=nivel`, title: h.titulo || "" }, h.titulo || h.serie_id) : "–"),
        el("td", {}, h.detalle));
    })));
  $("#tabla-faltantes").replaceChildren(
    el("thead", {}, el("tr", {}, el("th", {}, "Módulo"), el("th", {}, "Indicador"), el("th", {}, "Situación y fuente sugerida"))),
    el("tbody", {}, ...c.faltantes.map((f) => el("tr", {},
      el("td", {}, MODULOS.find((m) => m.id === f.modulo)?.nombre ?? f.modulo), el("td", {}, f.indicador), el("td", {}, f.detalle)))));
}

function irAFuente(fuente) {
  location.hash = "#explorar";
  setTimeout(() => { $("#f-fuente").value = fuente; $("#f-categoria").value = ""; buscar(); }, 0);
}

// ---------------------------------------------------------------- explorador: búsqueda

let explorarIniciado = false;
let busqueda = { desde: 0, total: 0, token: 0 };
const filtrosEls = () => ({
  q: $("#q").value.trim(), modulo: $("#f-modulo").value, estado: $("#f-estado").value,
  fuente: $("#f-fuente").value, categoria: $("#f-categoria").value,
  frecuencia: $("#f-frecuencia").value, orden: $("#f-orden").value,
});

function iniciarExplorador() {
  explorarIniciado = true;
  $("#q").addEventListener("input", debounce(() => buscar(), 250));
  for (const id of ["#f-modulo", "#f-estado", "#f-fuente", "#f-frecuencia", "#f-orden"]) $(id).addEventListener("change", () => buscar());
  $("#f-fuente").addEventListener("change", () => { $("#f-categoria").value = ""; });
  $("#f-categoria").addEventListener("change", () => buscar());
  $("#mas").addEventListener("click", () => buscar(true));
  $("#rango").addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    estado.rango = Number(b.dataset.rango); actualizarHash(); dibujar();
  });
  $("#transformacion").addEventListener("change", (e) => { estado.transf = e.target.value; actualizarHash(); dibujar(); });
  $("#ver-tabla").addEventListener("click", () => { estado.tabla = !estado.tabla; dibujar(); });
  $("#descargar").addEventListener("click", descargarCSV);
  $("#compartir").addEventListener("click", async () => {
    await navigator.clipboard.writeText(location.href);
    $("#compartir").textContent = "¡Copiado!";
    setTimeout(() => { $("#compartir").textContent = "Copiar enlace"; }, 1500);
  });
  window.addEventListener("resize", debounce(() => graficos.forEach((g) => g.resize()), 100));
  buscar();
}

function llenarSelect(sel, opciones, etiquetaTodas) {
  const actual = sel.value;
  sel.replaceChildren(el("option", { value: "" }, etiquetaTodas),
    ...opciones.map((o) => el("option", { value: o.valor }, `${o.valor} (${fmt(o.cantidad, 0)})`)));
  sel.value = opciones.some((o) => o.valor === actual) ? actual : "";
}

async function buscar(mas = false) {
  const f = filtrosEls();
  const token = ++busqueda.token;
  busqueda.desde = mas ? busqueda.desde + 50 : 0;
  const qs = new URLSearchParams({ ...f, limite: 50, desde: busqueda.desde });
  for (const [k, v] of [...qs]) if (!v) qs.delete(k);
  const facetasQs = new URLSearchParams(qs); facetasQs.delete("orden"); facetasQs.delete("limite"); facetasQs.delete("desde");
  $("#lista").classList.add("cargando");
  try {
    const [res, fac] = await Promise.all([api(`/api/series?${qs}`), mas ? null : api(`/api/facetas?${facetasQs}`)]);
    if (token !== busqueda.token) return; // llegó una búsqueda más nueva
    if (fac) {
      llenarSelect($("#f-fuente"), fac.fuente, "Todas las fuentes");
      llenarSelect($("#f-categoria"), fac.categoria, "Todas las categorías");
      llenarSelect($("#f-frecuencia"), fac.frecuencia, "Toda frecuencia");
    }
    busqueda.total = res.total;
    $("#total").textContent = `${fmt(res.total, 0)} series`;
    const items = res.series.map(itemLista);
    if (mas) $("#lista").append(...items); else $("#lista").replaceChildren(...items);
    $("#mas").hidden = busqueda.desde + 50 >= res.total;
    if (!mas) $("#lista").scrollTop = 0;
  } catch (err) {
    $("#lista").replaceChildren(el("li", {}, el("span"), el("span", { class: "meta" }, `Error: ${err.message}`)));
  } finally {
    $("#lista").classList.remove("cargando");
  }
}

function itemLista(s) {
  const elegida = estado.series.find((x) => x.id === s.id);
  return el("li", {
    tabindex: 0, "data-id": s.id, class: elegida ? "elegida" : null,
    title: elegida ? "Quitar del gráfico" : "Agregar al gráfico",
    onclick: () => alternarSerie(s.id),
    onkeydown: (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); alternarSerie(s.id); } },
  },
    el("span", { class: "marca-color", style: elegida ? `background:${colorSlot(elegida.slot)}` : "" }),
    el("div", {},
      el("div", { class: "t" }, s.titulo),
      el("div", { class: "meta" }, [s.fuente, s.categoria, s.frecuencia, s.unidad].filter(Boolean).join(" · "))),
    el("div", { class: "ult" },
      el("div", { class: "v" }, fmt(s.ultimo_valor)),
      el("div", {}, fmtFecha(s.fin, s.frecuencia)),
      s.fin < HACE_DOS_ANIOS ? el("div", { class: "vieja", title: "Sin datos nuevos hace más de 2 años" }, "sin actualizar") : null));
}

const HACE_DOS_ANIOS = (() => { const d = new Date(); d.setFullYear(d.getFullYear() - 2); return d.toISOString().slice(0, 10); })();

function marcarLista() {
  for (const li of document.querySelectorAll("#lista li[data-id]")) {
    const s = estado.series.find((x) => x.id === li.dataset.id);
    li.classList.toggle("elegida", !!s);
    li.querySelector(".marca-color").style.background = s ? colorSlot(s.slot) : "";
    li.title = s ? "Quitar del gráfico" : "Agregar al gráfico";
  }
}

// ---------------------------------------------------------------- explorador: series elegidas

const estado = { series: [], rango: 5, transf: "nivel", tabla: false };
const cache = new Map();

async function traerSerie(id) {
  if (!cache.has(id)) cache.set(id, api(`/api/serie/${encodeURIComponent(id)}`).catch((e) => { cache.delete(id); throw e; }));
  return cache.get(id);
}

function slotLibre() {
  for (let i = 1; i <= MAX_SERIES; i++) if (!estado.series.some((s) => s.slot === i)) return i;
  return null;
}

async function alternarSerie(id) {
  const i = estado.series.findIndex((s) => s.id === id);
  if (i >= 0) estado.series.splice(i, 1);
  else {
    const slot = slotLibre();
    if (!slot) { mostrarAviso(`Máximo ${MAX_SERIES} series por gráfico. Quitá alguna para agregar otra.`); return; }
    const d = await traerSerie(id);
    if (estado.series.some((s) => s.id === id)) return;
    estado.series.push({ id, slot, meta: d.meta, datos: d.datos });
    // Unidades distintas en nivel: se sugiere índice para comparar en un solo eje
    const unidades = new Set(estado.series.map((s) => s.meta.unidad));
    if (estado.series.length === 2 && unidades.size > 1 && estado.transf === "nivel") estado.transf = "indice";
  }
  actualizarHash();
  marcarLista();
  dibujar();
}

async function sincronizarSeries(ids) {
  const actuales = estado.series.map((s) => s.id).join(",");
  if (actuales === ids.join(",") && graficos.length) return;
  const nuevas = [];
  for (const id of ids.slice(0, MAX_SERIES)) {
    try {
      const prev = estado.series.find((s) => s.id === id);
      const d = prev || await traerSerie(id);
      nuevas.push({ id, slot: prev?.slot ?? null, meta: d.meta, datos: d.datos });
    } catch { /* serie inexistente: se ignora */ }
  }
  // conservar colores de las que ya estaban, asignar los libres a las nuevas
  estado.series = nuevas.filter((s) => s.slot);
  for (const s of nuevas.filter((s) => !s.slot)) { s.slot = slotLibre(); estado.series.push(s); }
  estado.series.sort((a, b) => ids.indexOf(a.id) - ids.indexOf(b.id));
  actualizarHash();
  marcarLista();
  dibujar();
}

// ---------------------------------------------------------------- transformaciones

const TOLERANCIA_IA = { Diaria: 10, Semanal: 10, Quincenal: 16, Mensual: 20, Trimestral: 45, Semestral: 90, Anual: 200 };
const dias = (a, b) => (Date.parse(a) - Date.parse(b)) / 864e5;

function haceUnAnio(fecha) {
  const d = new Date(fecha + "T00:00:00Z");
  d.setUTCFullYear(d.getUTCFullYear() - 1);
  return d.toISOString().slice(0, 10);
}

/** Último índice con fecha <= objetivo (búsqueda binaria). */
function buscarIndice(datos, objetivo) {
  let lo = 0, hi = datos.length - 1, r = -1;
  while (lo <= hi) {
    const m = (lo + hi) >> 1;
    if (datos[m][0] <= objetivo) { r = m; lo = m + 1; } else hi = m - 1;
  }
  return r;
}

function inicioRango() {
  if (!estado.rango) return null;
  const fin = estado.series.reduce((m, s) => (s.meta.fin > m ? s.meta.fin : m), "0000");
  const d = new Date(fin + "T00:00:00Z");
  d.setUTCFullYear(d.getUTCFullYear() - estado.rango);
  return d.toISOString().slice(0, 10);
}

// Operaciones que se calculan en el backend (motor de transformaciones: deflactor, tipo de cambio, composición)
const TRANSF_SERVIDOR = new Set(["acum", "mm", "suma12", "real", "usd"]);
// Estas conservan unidades distintas entre series (se agrupan por unidad como el nivel)
const TRANSF_CON_UNIDAD = new Set(["nivel", "mm", "suma12", "real", "usd"]);

async function prepararServidor() {
  const op = estado.transf;
  if (!TRANSF_SERVIDOR.has(op)) return;
  await Promise.all(estado.series.map(async (s) => {
    s.serv ??= {};
    if (s.serv[op]) return;
    try {
      const j = await api(`/api/transformar?id=${encodeURIComponent(s.id)}&op=${op}&suave=1`);
      s.serv[op] = j.error ? { datos: [], error: j.error } : { datos: j.datos, unidad: j.unidad, nota: j.nota };
    } catch (err) { s.serv[op] = { datos: [], error: err.message }; }
  }));
}

function transformar(s, desde) {
  const datos = s.datos;
  let out;
  if (TRANSF_SERVIDOR.has(estado.transf)) {
    out = s.serv?.[estado.transf]?.datos ?? [];
    return desde ? out.filter((p) => p[0] >= desde) : out;
  }
  switch (estado.transf) {
    case "var":
      out = datos.map((p, i) => [p[0], i && datos[i - 1][1] ? (p[1] / datos[i - 1][1] - 1) * 100 : null]);
      break;
    case "ia": {
      const tol = TOLERANCIA_IA[s.meta.frecuencia] ?? 20;
      out = datos.map((p) => {
        const obj = haceUnAnio(p[0]);
        const j = buscarIndice(datos, obj);
        if (j < 0 || dias(obj, datos[j][0]) > tol || !datos[j][1]) return [p[0], null];
        return [p[0], (p[1] / datos[j][1] - 1) * 100];
      });
      break;
    }
    case "indice": {
      const j = desde ? datos.findIndex((p) => p[0] >= desde) : 0;
      const base = j >= 0 ? datos[j][1] : null;
      out = datos.map((p) => [p[0], base ? (p[1] / base) * 100 : null]);
      break;
    }
    default:
      out = datos;
  }
  return desde ? out.filter((p) => p[0] >= desde) : out;
}

const unidadTransformada = (s) => s.serv?.[estado.transf]?.unidad
  || ({ var: "Var. % período anterior", ia: "Var. % interanual", indice: "Índice (base 100)", acum: "Var. % acumulada en el año" }[estado.transf])
  || s.meta.unidad || "";

// ---------------------------------------------------------------- dibujo

let graficos = [];

function mostrarAviso(texto) {
  const a = $("#aviso");
  a.hidden = !texto;
  a.textContent = texto || "";
}

function opcionesGrafico(series, conZoom) {
  const tinta2 = css("--tinta-2"), grilla = css("--grilla"), eje = css("--eje"), sup = css("--superficie"), tinta = css("--tinta");
  return {
    animation: false,
    textStyle: { fontFamily: css("--fuente") },
    grid: { left: 8, right: 16, top: 16, bottom: conZoom ? 64 : 24, containLabel: true },
    xAxis: {
      type: "time", axisLine: { lineStyle: { color: eje } }, axisTick: { show: false },
      axisLabel: { color: tinta2, hideOverlap: true }, splitLine: { show: false },
    },
    yAxis: {
      type: "value", scale: TRANSF_CON_UNIDAD.has(estado.transf) || estado.transf === "indice",
      axisLabel: { color: tinta2, formatter: fmtEje },
      splitLine: { lineStyle: { color: grilla } }, axisLine: { show: false },
    },
    tooltip: {
      trigger: "axis", backgroundColor: sup, borderColor: css("--borde") || grilla, textStyle: { color: tinta, fontSize: 12 },
      axisPointer: { type: "line", lineStyle: { color: eje } },
      formatter: (items) => {
        if (!items.length) return "";
        const s0 = series.find((s) => s.id === items[0].seriesId);
        const fecha = fmtFecha(items[0].value[0], s0?.meta.frecuencia);
        const filas = items.map((it) => {
          const s = series.find((x) => x.id === it.seriesId);
          return `<div style="display:flex;align-items:center;gap:8px;margin-top:3px">
            <span style="width:14px;height:2px;background:${it.color};flex:none"></span>
            <strong style="font-variant-numeric:tabular-nums">${esc(fmt(it.value[1]))}</strong>
            <span style="color:${tinta2};max-width:320px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(s?.meta.titulo)}</span></div>`;
        }).join("");
        return `<div style="color:${tinta2}">${esc(fecha)}</div>${filas}`;
      },
    },
    dataZoom: conZoom ? [
      { type: "inside", throttle: 50 },
      { type: "slider", height: 22, bottom: 8, borderColor: grilla, fillerColor: "rgba(128,128,128,.12)",
        dataBackground: { lineStyle: { color: eje }, areaStyle: { opacity: 0 } }, textStyle: { color: tinta2 },
        labelFormatter: (v) => { const d = new Date(v); return isNaN(d) ? "" : d.toISOString().slice(0, 10); } },
    ] : [{ type: "inside", throttle: 50 }],
    series: series.map((s) => ({
      id: s.id, name: s.meta.titulo, type: "line", showSymbol: false, symbolSize: 8, sampling: "lttb",
      connectNulls: false, lineStyle: { width: 2 }, color: colorSlot(s.slot),
      emphasis: { disabled: true }, data: s.puntos,
    })),
  };
}

let dibujoToken = 0;
async function dibujar() {
  const token = ++dibujoToken;
  if (TRANSF_SERVIDOR.has(estado.transf) && estado.series.length) {
    $("#graficos").classList.add("cargando");
    await prepararServidor();
    $("#graficos").classList.remove("cargando");
    if (token !== dibujoToken) return;
  }
  for (const g of graficos) g.dispose();
  graficos = [];
  const cont = $("#graficos");
  cont.replaceChildren();
  const hay = estado.series.length > 0;
  $("#grafico-vacio").hidden = hay;
  $("#grafico-contenido").hidden = !hay;
  if (!hay) { mostrarAviso(""); return; }

  for (const b of document.querySelectorAll("#rango button")) b.classList.toggle("activo", Number(b.dataset.rango) === estado.rango);
  $("#transformacion").value = estado.transf;
  $("#ver-tabla").textContent = estado.tabla ? "Ver gráfico" : "Ver tabla";

  const desde = inicioRango();
  const preparadas = estado.series.map((s) => ({ ...s, puntos: transformar(s, desde) }));

  // Leyenda: siempre presente con 2+ series; cada ítem con su clave de línea y botón de quitar
  $("#leyenda").replaceChildren(...preparadas.map((s) => el("li", {},
    el("span", { class: "linea", style: `background:${colorSlot(s.slot)}` }),
    el("span", { class: "nombre", title: s.meta.titulo }, s.meta.titulo),
    el("button", { title: "Quitar", "aria-label": `Quitar ${s.meta.titulo}`, onclick: () => alternarSerie(s.id) }, "×"))));

  // Un solo eje por gráfico: en nivel con unidades distintas se separa en gráficos por unidad
  const grupos = new Map();
  for (const s of preparadas) {
    if (!s.puntos.length) continue;   // sin datos para esta transformación: queda en la leyenda y el aviso explica por qué
    const clave = TRANSF_CON_UNIDAD.has(estado.transf) ? unidadTransformada(s) : "_";
    if (!grupos.has(clave)) grupos.set(clave, []);
    grupos.get(clave).push(s);
  }
  const multiples = grupos.size > 1;
  const errores = preparadas.filter((s) => s.serv?.[estado.transf]?.error);
  const notas = [...new Set(preparadas.map((s) => s.serv?.[estado.transf]?.nota).filter(Boolean))];
  mostrarAviso([
    multiples ? "Las series tienen unidades distintas: se muestran en gráficos separados. Elegí «Índice» para compararlas en un mismo gráfico." : "",
    ...errores.map((s) => `${s.meta.titulo}: ${s.serv[estado.transf].error}`),
    ...notas,
  ].filter(Boolean).join(" · "));

  if (estado.tabla) {
    $("#tabla").hidden = false;
    cont.hidden = true;
    dibujarTabla(preparadas);
  } else {
    $("#tabla").hidden = true;
    cont.hidden = false;
    const lista = [...grupos.entries()];
    lista.forEach(([unidad, series], i) => {
      if (multiples || !TRANSF_CON_UNIDAD.has(estado.transf) || unidad) {
        cont.append(el("div", { class: "multiple-titulo" }, multiples ? unidad || "Sin unidad" : unidadTransformada(series[0])));
      }
      const div = el("div", { class: `grafico${multiples ? " chico" : ""}` });
      cont.append(div);
      const g = echarts.init(div, null, { renderer: "canvas" });
      g.setOption(opcionesGrafico(series, i === lista.length - 1));
      g.group = "explorador";
      graficos.push(g);
    });
    echarts.connect("explorador");
  }
  dibujarFichas(preparadas);
}

function filasUnidas(preparadas) {
  const fechas = new Map();
  preparadas.forEach((s, k) => {
    for (const [f, v] of s.puntos) {
      if (!fechas.has(f)) fechas.set(f, new Array(preparadas.length).fill(null));
      fechas.get(f)[k] = v;
    }
  });
  return [...fechas.entries()].sort((a, b) => (a[0] < b[0] ? 1 : -1));
}

function dibujarTabla(preparadas) {
  const filas = filasUnidas(preparadas);
  const LIM = 3000;
  $("#tabla").replaceChildren(el("table", { class: "tabla" },
    el("thead", {}, el("tr", {}, el("th", {}, "Fecha"), ...preparadas.map((s) => el("th", { class: "num", title: s.meta.titulo },
      el("span", { style: `display:inline-block;width:12px;height:2px;background:${colorSlot(s.slot)};vertical-align:middle;margin-right:6px` }),
      s.meta.titulo.length > 40 ? s.meta.titulo.slice(0, 40) + "…" : s.meta.titulo)))),
    el("tbody", {}, ...filas.slice(0, LIM).map(([f, vs]) =>
      el("tr", {}, el("td", {}, f), ...vs.map((v) => el("td", { class: "num" }, fmt(v))))))));
  if (filas.length > LIM) $("#tabla").append(el("p", { class: "secundario", style: "padding:8px" }, `Se muestran las ${LIM} fechas más recientes de ${fmt(filas.length, 0)}. Descargá el CSV para ver todo.`));
}

function dibujarFichas(preparadas) {
  $("#fichas").replaceChildren(...preparadas.map((s) => {
    const m = s.meta;
    const filas = [["Fuente", m.fuente], ["Categoría", m.categoria], ["Unidad", m.unidad], ["Frecuencia", m.frecuencia],
      ["Período", `${fmtFecha(m.inicio, m.frecuencia)} – ${fmtFecha(m.fin, m.frecuencia)} (${fmt(m.n, 0)} datos)`],
      ["Último", `${fmt(m.ultimo_valor)} (${fmtFecha(m.fin, m.frecuencia)})`], ["Descripción", m.descripcion], ["ID", m.id]];
    return el("div", { class: "ficha" },
      el("div", { class: "t" }, el("span", { style: `width:14px;height:2px;flex:none;background:${colorSlot(s.slot)}` }), m.titulo),
      el("dl", {}, ...filas.filter(([, v]) => v).flatMap(([k, v]) => [el("dt", {}, k), el("dd", {}, v)]),
        m.origen ? el("dt", {}, "API") : null,
        m.origen ? el("dd", {}, el("a", { href: `https://${m.origen}`, target: "_blank", rel: "noopener" }, m.origen)) : null));
  }));
}

function descargarCSV() {
  const desde = inicioRango();
  const preparadas = estado.series.map((s) => ({ ...s, puntos: transformar(s, desde) }));
  const filas = filasUnidas(preparadas).reverse();
  const q = (t) => `"${String(t).replace(/"/g, '""')}"`;
  const lineas = [["fecha", ...preparadas.map((s) => q(`${s.meta.titulo} [${unidadTransformada(s)}]`))].join(",")];
  for (const [f, vs] of filas) lineas.push([f, ...vs.map((v) => (v == null ? "" : v))].join(","));
  const blob = new Blob(["﻿" + lineas.join("\n")], { type: "text/csv;charset=utf-8" });
  const a = el("a", { href: URL.createObjectURL(blob), download: `series_${estado.transf}_${new Date().toISOString().slice(0, 10)}.csv` });
  a.click();
  URL.revokeObjectURL(a.href);
}

// ---------------------------------------------------------------- arranque

cargarEstadoGlobal().catch(() => {});
if (!location.hash) history.replaceState(null, "", "#monitor");
const navLista = cargarNavModulos().catch((err) => console.error("Módulos:", err));
navLista.then(enrutar);
