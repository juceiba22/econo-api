"use strict";
// Informes a pedido: el usuario describe qué quiere analizar y el servidor arma un PDF con Claude y las bases del
// portal. Acá solo se envía el pedido y se consulta el avance; la clave de la API vive en el servidor.
// Los informes pedidos desde este navegador se recuerdan en localStorage para poder volver a descargarlos.

const EJEMPLOS_INFORME = [
  "Evolución del salario real registrado desde 2017, por sector (privado, público y no registrado)",
  "Situación de la cadena del limón: producción, exportaciones, empleo y precios",
  "Inflación de los últimos 24 meses: nivel general, núcleo, regulados y estacionales",
  "Reservas internacionales del BCRA y tipo de cambio en 2025-2026",
  "Precios mayoristas de hortalizas en el Mercado Central a precios constantes",
  "Comparación de la economía de Mendoza y San Juan: población, empleo y exportaciones",
];

let sondeoInforme = null;
const MIS_INFORMES = "informes_propios";
const misInformes = () => { try { return JSON.parse(localStorage.getItem(MIS_INFORMES) || "[]"); } catch { return []; } };
const recordarInforme = (id) => localStorage.setItem(MIS_INFORMES, JSON.stringify([id, ...misInformes().filter((x) => x !== id)].slice(0, 20)));

async function mostrarInformes() {
  const caja = $("#informes-contenido");
  caja.replaceChildren();
  clearTimeout(sondeoInforme);
  let disp;
  try { disp = await api("/api/informes/estado"); } catch (e) { disp = { disponible: false, motivo: "No se pudo consultar el servidor." }; }

  const texto = el("textarea", { id: "pedido-informe", rows: 5, maxlength: 2000,
    placeholder: "Ej.: Evolución de las exportaciones de vino desde 2015 y su relación con el tipo de cambio real" });
  const contador = el("span", { class: "campo-ayuda" }, "0 / 2000");
  texto.addEventListener("input", () => { contador.textContent = `${texto.value.length} / 2000`; });
  const boton = el("button", { class: "boton boton-primario", type: "submit", disabled: !disp.disponible }, "Generar informe");
  const estado = el("div", { id: "estado-informe" });

  const form = el("form", { class: "form-informe" },
    el("label", { class: "campo campo-ancho", for: "pedido-informe" }, el("span", { class: "campo-etiqueta" }, "¿Qué querés analizar?"), texto, contador),
    el("div", { class: "ejemplos-informe" }, el("span", { class: "campo-etiqueta" }, "Ejemplos:"),
      ...EJEMPLOS_INFORME.map((t) => el("button", { type: "button", class: "chip", onclick: () => { texto.value = t; texto.dispatchEvent(new Event("input")); texto.focus(); } }, t))),
    el("div", { class: "fila-envio" }, boton,
      el("span", { class: "campo-ayuda" }, disp.disponible
        ? `Te quedan ${disp.restantes_hoy} de ${disp.cupo_diario} informes hoy. Tarda entre 1 y 4 minutos.`
        : disp.motivo)));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    boton.disabled = true;
    try {
      const r = await fetch("/api/informes", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ pedido: texto.value }) });
      const cuerpo = await r.json();
      if (!r.ok) throw new Error(cuerpo.detail || `Error ${r.status}`);
      recordarInforme(cuerpo.id);
      seguirInforme(cuerpo.id, estado);
    } catch (err) {
      estado.replaceChildren(el("p", { class: "aviso-herramienta", role: "alert" }, err.message));
      boton.disabled = false;
    }
  });

  caja.append(el("div", { class: "panel" }, form, estado),
    el("p", { class: "nota-panel" }, "El informe lo redacta un modelo de inteligencia artificial (Claude, de Anthropic) que consulta las series del portal: cada cifra sale de la base y el PDF incluye la lista de series usadas. Igual puede equivocarse al interpretar: verificá los datos antes de citarlos. El pedido se envía a la API de Anthropic; no incluyas datos personales."),
    await listaMisInformes());
}

function pasoInforme(t) {
  const pasos = t.progreso || [];
  return el("ol", { class: "pasos-informe" }, ...pasos.slice(-8).map((p, i, arr) =>
    el("li", { class: i === arr.length - 1 && t.estado === "trabajando" ? "actual" : "" }, p)));
}

async function seguirInforme(id, caja) {
  clearTimeout(sondeoInforme);
  let t;
  try { t = await api(`/api/informes/${id}`); } catch { caja.replaceChildren(el("p", { class: "aviso-herramienta" }, "Se perdió la conexión con el servidor.")); return; }
  if (!$("#vista-informes").classList.contains("activa")) return;
  if (t.estado === "listo") {
    caja.replaceChildren(el("div", { class: "informe-listo" },
      el("div", {}, el("strong", {}, t.titulo || "Informe listo"),
        el("div", { class: "campo-ayuda" }, `${t.paginas || "?"} páginas · costo de API US$ ${fmt(t.costo_usd, 2)}`)),
      el("a", { class: "boton boton-primario", href: `/api/informes/${id}/pdf`, download: "" }, "Descargar PDF")));
    $("#mis-informes")?.replaceWith(await listaMisInformes());
    return;
  }
  if (t.estado === "error") {
    caja.replaceChildren(el("p", { class: "aviso-herramienta", role: "alert" }, t.error || "No se pudo generar el informe."));
    return;
  }
  caja.replaceChildren(el("div", { class: "informe-en-curso", role: "status" },
    el("div", { class: "campo-etiqueta" }, "Preparando el informe…"), pasoInforme(t)));
  sondeoInforme = setTimeout(() => seguirInforme(id, caja), 2500);
}

async function listaMisInformes() {
  const ids = misInformes();
  const lista = el("div", { id: "mis-informes" });
  if (!ids.length) return lista;
  const estados = (await Promise.all(ids.map((id) => api(`/api/informes/${id}`).catch(() => null)))).filter(Boolean);
  if (!estados.length) return lista;
  lista.append(el("div", { class: "panel" }, el("h2", { class: "titulo-panel" }, "Tus informes"),
    el("table", { class: "tabla" }, el("tbody", {}, ...estados.map((t) => el("tr", {},
      el("td", {}, t.titulo || t.pedido.slice(0, 90)),
      el("td", { class: "campo-ayuda" }, (t.creado || "").replace("T", " ").slice(0, 16)),
      el("td", {}, t.pdf ? el("a", { href: `/api/informes/${t.id}/pdf`, download: "" }, "PDF")
        : t.estado === "error" ? el("span", { class: "campo-ayuda" }, "Error") : el("span", { class: "campo-ayuda" }, "En preparación"))))))));
  return lista;
}
