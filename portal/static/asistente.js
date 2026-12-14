"use strict";
// Asistente conversacional. El navegador solo envía mensajes y muestra la respuesta en vivo (Server-Sent Events
// sobre fetch). La conversación visible y su id se guardan en localStorage para sobrevivir a una recarga.

const $ = (s) => document.querySelector(s);
const CLAVE = "asistente_conversacion";
const SUGERENCIAS = [
  ["Dato", "¿Cuánto fue la inflación del último mes y la interanual?"],
  ["Base", "Necesito las tasas de empleo y desocupación de la EPH desde 2016 en Excel"],
  ["Base", "Precios mayoristas del tomate en el Mercado Central este año, en CSV"],
  ["Informe", "Quiero un informe sobre la cadena del limón: producción, exportaciones y empleo"],
  ["Informe", "Informe del salario real registrado desde 2017 por sector"],
  ["Base", "Exportaciones de Mendoza por rubro y país de destino 2020-2025"],
];

function el(tag, attrs = {}, ...hijos) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k === "class") n.className = v;
    else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
    else n.setAttribute(k, v === true ? "" : v);
  }
  for (const h of hijos.flat()) if (h != null) n.append(h instanceof Node ? h : document.createTextNode(String(h)));
  return n;
}
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmt = (v, d = 0) => (v == null ? "–" : Number(v).toLocaleString("es-AR", { minimumFractionDigits: d, maximumFractionDigits: d }));

// ---------------------------------------------------------------- Markdown mínimo y seguro (se escapa todo antes)

function enLinea(t) {
  return esc(t).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/(^|[^*])\*(?!\s)(.+?)\*(?!\*)/g, "$1<em>$2</em>")
    .replace(/`([^`]+)`/g, "<code>$1</code>");
}
function markdown(texto) {
  const lineas = texto.replace(/\r/g, "").split("\n");
  let html = "", lista = null, parrafo = [], tabla = [];
  const cerrarP = () => { if (parrafo.length) { html += `<p>${parrafo.map(enLinea).join("<br>")}</p>`; parrafo = []; } };
  const cerrarL = () => { if (lista) { html += `</${lista}>`; lista = null; } };
  const cerrarT = () => {
    if (!tabla.length) return;
    const filas = tabla.filter((l) => !/^\|?\s*:?-{2,}/.test(l.trim())).map((l) => l.trim().replace(/^\||\|$/g, "").split("|"));
    html += "<table>" + filas.map((f, i) => `<tr>${f.map((c) => `<${i ? "td" : "th"}>${enLinea(c.trim())}</${i ? "td" : "th"}>`).join("")}</tr>`).join("") + "</table>";
    tabla = [];
  };
  for (const l of lineas) {
    const s = l.trim();
    const item = s.match(/^([-*•]|\d+[.)])\s+(.*)$/);
    if (s.startsWith("|")) { cerrarP(); cerrarL(); tabla.push(s); continue; }
    cerrarT();
    if (!s) { cerrarP(); cerrarL(); continue; }
    if (item) {
      cerrarP();
      const tipo = /\d/.test(item[1]) ? "ol" : "ul";
      if (lista !== tipo) { cerrarL(); html += `<${tipo}>`; lista = tipo; }
      html += `<li>${enLinea(item[2])}</li>`;
      continue;
    }
    cerrarL();
    parrafo.push(s.replace(/^#{1,6}\s+/, ""));
  }
  cerrarP(); cerrarL(); cerrarT();
  return html;
}

// ---------------------------------------------------------------- estado

let estado = (() => { try { return JSON.parse(localStorage.getItem(CLAVE)) || null; } catch { return null; } })() || { id: null, items: [] };
const guardar = () => localStorage.setItem(CLAVE, JSON.stringify(estado));
let enCurso = false;

function bajar() { const c = $("#chat"); c.scrollTop = c.scrollHeight; }

function tarjetaDescarga(t) {
  return el("div", { class: "tarjeta-chat" },
    el("div", {}, el("div", { class: "t-titulo" }, `⬇ ${t.titulo || "Descarga"}`),
      el("div", { class: "t-detalle" }, `${t.formato.toUpperCase()} · ${fmt(t.filas)} filas${t.series ? ` · ${t.series} series` : ""} · con hoja de metadatos y fuentes`)),
    el("a", { class: "boton boton-primario", href: t.url, download: "" }, `Descargar ${t.formato.toUpperCase()}`));
}

function tarjetaInforme(t) {
  const caja = el("div", { class: "tarjeta-chat tarjeta-informe" });
  const accion = el("div", { class: "fila" });
  const pintar = () => {
    caja.replaceChildren(
      el("div", {}, el("div", { class: "t-titulo" }, `📄 Informe: ${t.resumen}`),
        el("details", {}, el("summary", {}, "Ver la consigna completa"), el("p", {}, t.pedido))),
      accion);
    accion.replaceChildren();
    if (t.informe_id) seguir(t, accion);
    else accion.append(el("span", { class: "t-detalle" }, "Tarda entre 1 y 4 minutos y usa uno de tus informes del día."),
      el("button", { class: "boton boton-primario", type: "button", onclick: generar }, "Generar informe"));
  };
  async function generar(e) {
    e.target.disabled = true;
    try {
      const r = await fetch("/api/informes", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ pedido: t.pedido }) });
      const c = await r.json();
      if (!r.ok) throw new Error(c.detail || `Error ${r.status}`);
      t.informe_id = c.id; guardar(); pintar();
    } catch (err) {
      accion.replaceChildren(el("span", { class: "msg-error" }, err.message));
    }
  }
  pintar();
  return caja;
}

async function seguir(t, accion) {
  let r;
  try { r = await (await fetch(`/api/informes/${t.informe_id}`)).json(); } catch { setTimeout(() => seguir(t, accion), 4000); return; }
  if (!accion.isConnected) return;
  if (r.estado === "listo") {
    accion.replaceChildren(el("span", { class: "t-detalle" }, `${r.titulo} · ${r.paginas} páginas`),
      el("a", { class: "boton boton-primario", href: `/api/informes/${t.informe_id}/pdf`, download: "" }, "Descargar PDF"));
  } else if (r.estado === "error" || r.detail) {
    accion.replaceChildren(el("span", { class: "msg-error" }, r.error || r.detail || "No se pudo generar el informe."));
  } else {
    accion.replaceChildren(el("div", {}, el("div", { class: "t-detalle escribiendo" }, "Preparando el informe"),
      el("ol", { class: "pasos" }, ...(r.progreso || []).slice(-4).map((p) => el("li", {}, p)))));
    setTimeout(() => seguir(t, accion), 2500);
  }
}

function pintarItem(it) {
  if (it.rol === "usuario") return el("div", { class: "msg msg-usuario" }, el("div", { class: "burbuja" }, it.texto));
  const cont = el("div", { class: "contenido" });
  cont.innerHTML = markdown(it.texto || "");
  const nodo = el("div", { class: "msg msg-asistente" }, cont);
  for (const t of it.tarjetas || []) nodo.append(t.tipo === "descarga" ? tarjetaDescarga(t) : tarjetaInforme(t));
  if (it.error) nodo.append(el("div", { class: "msg-error" }, it.error));
  return nodo;
}

function pintarTodo() {
  const m = $("#mensajes");
  m.replaceChildren(...estado.items.map(pintarItem));
  $("#bienvenida").hidden = estado.items.length > 0;
  bajar();
}

// ---------------------------------------------------------------- envío y recepción en vivo

async function enviar(texto) {
  if (enCurso || !texto.trim()) return;
  enCurso = true;
  $("#enviar").disabled = true;
  $("#bienvenida").hidden = true;
  estado.items.push({ rol: "usuario", texto });
  const it = { rol: "asistente", texto: "", tarjetas: [] };
  estado.items.push(it);
  $("#mensajes").append(pintarItem({ rol: "usuario", texto }));
  const nodo = el("div", { class: "msg msg-asistente" });
  const cont = el("div", { class: "contenido escribiendo" });
  const herr = el("div");
  nodo.append(cont, herr);
  $("#mensajes").append(nodo);
  bajar();
  let textoTurno = 0;   // cuánto texto llegó en el turno actual (por si hay que descartarlo)
  try {
    const r = await fetch("/api/asistente", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mensaje: texto, conversacion: estado.id }) });
    if (!r.ok || !r.body) throw new Error(`Error ${r.status}`);
    const lector = r.body.getReader();
    const dec = new TextDecoder();
    let buf = "";
    for (;;) {
      const { value, done } = await lector.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      let corte;
      while ((corte = buf.indexOf("\n\n")) >= 0) {
        const bloque = buf.slice(0, corte); buf = buf.slice(corte + 2);
        if (!bloque.startsWith("data: ")) continue;
        const ev = JSON.parse(bloque.slice(6));
        if (ev.tipo === "conversacion") estado.id = ev.id;
        else if (ev.tipo === "texto") { it.texto += ev.texto; textoTurno += ev.texto.length; cont.innerHTML = markdown(it.texto); herr.replaceChildren(); }
        else if (ev.tipo === "descartar") { it.texto = it.texto.slice(0, it.texto.length - textoTurno); textoTurno = 0; cont.innerHTML = markdown(it.texto); }
        else if (ev.tipo === "herramienta") { textoTurno = 0; if (it.texto && !it.texto.endsWith("\n\n")) it.texto += "\n\n"; herr.replaceChildren(el("div", { class: "estado-herr" }, ev.texto)); }
        else if (ev.tipo === "tarjeta") { const tj = ev.tarjeta; it.tarjetas.push(tj); nodo.insertBefore(tj.tipo === "informe" ? tarjetaInforme(tj) : tarjetaDescarga(tj), herr); }
        else if (ev.tipo === "error") { it.error = ev.texto; nodo.append(el("div", { class: "msg-error" }, ev.texto)); }
        bajar();
      }
    }
  } catch (err) {
    it.error = "Se cortó la conexión con el servidor. Probá de nuevo.";
    nodo.append(el("div", { class: "msg-error" }, it.error));
  } finally {
    cont.classList.remove("escribiendo");
    herr.replaceChildren();
    if (!it.texto && !it.tarjetas.length && !it.error) estado.items.pop();
    guardar();
    enCurso = false;
    $("#enviar").disabled = false;
    $("#mensaje").focus();
  }
}

// ---------------------------------------------------------------- arranque

const area = $("#mensaje");
area.addEventListener("input", () => { area.style.height = "auto"; area.style.height = `${Math.min(area.scrollHeight, 200)}px`; });
area.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); $("#form").requestSubmit(); } });
$("#form").addEventListener("submit", (e) => { e.preventDefault(); const t = area.value; area.value = ""; area.style.height = "auto"; enviar(t); });
$("#nueva").addEventListener("click", () => { if (enCurso) return; estado = { id: null, items: [] }; guardar(); pintarTodo(); area.focus(); });
$("#sugerencias").append(...SUGERENCIAS.map(([tipo, t]) => el("button", { class: "sugerencia", type: "button", onclick: () => enviar(t) }, el("small", {}, tipo), t)));

function aplicarTema(t) { if (t) document.documentElement.dataset.theme = t; else delete document.documentElement.dataset.theme; }
aplicarTema(localStorage.getItem("tema"));
$("#tema").addEventListener("click", () => {
  const nuevo = getComputedStyle(document.documentElement).colorScheme.includes("dark") ? "light" : "dark";
  localStorage.setItem("tema", nuevo); aplicarTema(nuevo);
});

(async () => {
  pintarTodo();
  fetch("/api/cifras").then((r) => r.json()).then((c) => {
    $("#c-bases").textContent = fmt(c.bases);
    $("#c-variables").textContent = fmt(c.variables);
    $("#c-datos").textContent = fmt(c.datos / 1e6, 1);
    $("#cifras").hidden = false;
  }).catch(() => {});
  try {
    const d = await (await fetch("/api/asistente/estado")).json();
    if (!d.disponible) { $("#pie").textContent = d.motivo; $("#pie").classList.add("msg-error"); $("#enviar").disabled = true; area.disabled = true; }
  } catch { /* sin estado: se intenta igual */ }
  area.focus();
})();
