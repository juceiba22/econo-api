"""
Catálogo central de indicadores destacados y estructura de navegación de los módulos.

Cada indicador se define por ID ESTABLE de serie (nunca por coincidencia de texto). Cuando hay fuentes
equivalentes se listan en orden de prioridad; `elegir()` aplica la política de fuentes:

  1. fuente primaria oficial primero (INDEC para precios/actividad/empleo/comercio, BCRA para monetarias);
  2. se usa la primera alternativa VIGENTE (según clasificacion.estado de cada serie, no de la fuente);
  3. si ninguna está vigente, se usa la primera que exista y se marca como desactualizada;
  4. las alternativas se conservan para comparación histórica: nunca se empalman automáticamente.

Para sumar un indicador a un dashboard alcanza con agregar su ID aquí.
"""

from __future__ import annotations

# ---------------------------------------------------------------- IDs de series clave (estables)

IPC = {
    "indice": "indec:ipc_nacional:587e3d0910ce",
    "vm": ("indec:ipc_nacional:326e318d964e", "bcra:27"),
    "via": ("indec:ipc_nacional:ba6f87b87214", "bcra:28"),
    "acum": "indec:ipc_nacional:1cd88c30dc33",
    "nucleo_vm": "indec:ipc_nacional:72fcecabf281",
    "nucleo_via": "indec:ipc_nacional:52d4f1f3984e",
    "regulados_vm": "indec:ipc_nacional:d7a90178cf5d",
    "estacional_vm": "indec:ipc_nacional:2629822b4802",
    "bienes_vm": "indec:ipc_nacional:28a509ee921a",
    "servicios_vm": "indec:ipc_nacional:549b276b3f3b",
}
IPC_REGIONES_VM = {
    "GBA": "indec:ipc_nacional:feff5f95f2ce", "Pampeana": "indec:ipc_nacional:2032ec89aac5",
    "Noreste": "indec:ipc_nacional:367a60cfe3bd", "Noroeste": "indec:ipc_nacional:c7dc83ff6a42",
    "Cuyo": "indec:ipc_nacional:78ce71ac8910", "Patagonia": "indec:ipc_nacional:ab9051929d2a",
}
EMAE = {
    "original": "indec:estimador-mensual-de-actividad-economica-nivel-general:ec943573a8c7",
    "desest": "indec:estimador-mensual-de-actividad-economica-nivel-general:1af6e4f03550",
    "tendencia": "indec:estimador-mensual-de-actividad-economica-nivel-general:4b27a23148d3",
    "vm_desest": "indec:estimador-mensual-de-actividad-economica-nivel-general:7367989f86e3",
    "via": "indec:estimador-mensual-de-actividad-economica-nivel-general:67e82231da7a",
}
IPI = {
    "manuf_desest": "indec:ipi_manufacturero:81f97eb61a06",
    "manuf_via": "indec:ipi_manufacturero:b396425d0660",
    "minero_desest": "indec:ipi_minero:67edabc88544",
    "minero_via": "indec:ipi_minero:f05f8117b546",
}
SALARIOS = {
    "general_indice": "indec:indice_salarios:a2b6ae4d01cf",
    "general_via": "indec:indice_salarios:cdcdfee9b68d",
    "registrado_via": "indec:indice_salarios:c1f77dddfb60",
    "privado_reg_indice": "indec:indice_salarios:cf95317b0cb1",
    "privado_reg_via": "indec:indice_salarios:0af84794b00c",
    "publico_indice": "indec:indice_salarios:c0a0915414e6",
    "publico_via": "indec:indice_salarios:0d6c358c3bda",
    "no_registrado_indice": "indec:indice_salarios:7b919d60f38b",
    "no_registrado_via": "indec:indice_salarios:da5ccf1590ab",
}
EPH = {
    "actividad": "indec:mercado_trabajo_eph:93b6e630cfaf",
    "empleo": "indec:mercado_trabajo_eph:8cc189d1e031",
    "desocupacion": "indec:mercado_trabajo_eph:6c61e8e81752",
    "subocupacion": "indec:mercado_trabajo_eph:f087dc6376f5",
    "empleo_informal": "indec:mercado_trabajo_eph:d84d145c712f",
    "pobreza_personas": "indec:pobreza_eph:cd2368c5b2a4",
    "pobreza_hogares": "indec:pobreza_eph:b907dda306db",
    "indigencia_personas": "indec:pobreza_eph:a9271116c620",
    "indigencia_hogares": "indec:pobreza_eph:0dddc1c9648b",
}
CANASTAS = {
    "cba": "indec:valorizacion_canastas_cba_cbt:2a85c27cd748",
    "cbt": "indec:valorizacion_canastas_cba_cbt:1a22a63127e9",
    "cbt_hogar2": "indec:valorizacion_canastas_cba_cbt:8bd15e4707f4",
    "crianza_1a3": "indec:canasta-crianza:53e2cd2f3900",
}
MAYORISTAS = {
    "ipim_via": "indec:sipm_precios_mayoristas:df4e35d96d53",
    "ipim_vm": "indec:sipm_precios_mayoristas:93c5b0a1ab24",
    "ipim_indice": "indec:sipm_precios_mayoristas:1dc72b92085b",
    "ipib_indice": "indec:sipm_precios_mayoristas:6b20cb3c5820",
    "ipp_indice": "indec:sipm_precios_mayoristas:0f64670d76ff",
    "icc_indice": "indec:icc_precios_construccion:865fc41e8303",
    "icc_vm": "indec:icc_precios_construccion:06a7839b9739",
    "icc_via": "indec:icc_precios_construccion:b146dde84342",
}
COMERCIO = {
    "expo": "indec:comercio_exterior_exportacion_bienes:valor_FOB:total",
    "impo": "indec:comercio_exterior_importacion_bienes:valor_CIF:total",
}
MONETARIAS = {
    "reservas": "bcra:1", "mayorista": "bcra:5", "minorista": "bcra:4",
    "base": "bcra:15", "circulacion": "bcra:16", "publico": "bcra:17", "m2": "bcra:1233", "m3": "bcra:1234",
    "m2_privado_via": "bcra:25", "depositos": "bcra:21", "prestamos": "bcra:26",
    "badlar": "bcra:7", "tamar": "bcra:44", "plazo_fijo": "bcra:1189", "baiba": "bcra:11",
    "personales": "bcra:14", "adelantos": "bcra:13", "politica": "bcra:160",
    "rem_inflacion": "bcra:29", "uva": ("bcra:31", "adat:uva"), "cer": "bcra:30",
    "banda_techo": "bcra:1188", "banda_piso": "bcra:1187",
    "blue": "adat:dolar_blue_venta", "mep": "adat:dolar_bolsa_venta", "ccl": "adat:dolar_contadoconliqui_venta",
    "riesgo_pais": "adat:riesgo_pais",
}


def tarjeta(ids, etiqueta: str, nota: str | None = None) -> dict:
    return {"ids": (ids,) if isinstance(ids, str) else tuple(ids), "etiqueta": etiqueta, "nota": nota}


# ---------------------------------------------------------------- módulos

MODULOS = [
    {
        "id": "macro", "nombre": "Macroeconomía", "color": "azul",
        "descripcion": "Economía real: actividad, precios, ingresos, empleo y situación social.",
        "secciones": [
            {"id": "resumen", "nombre": "Resumen", "tarjetas": [
                tarjeta(EMAE["desest"], "EMAE desestacionalizado"),
                tarjeta(EMAE["via"], "EMAE – var. % i.a."),
                tarjeta("indec:cn:desest_var:pib", "PIB desestacionalizado – var. % trimestral"),
                tarjeta("indec:cn:c2:B1b:producto_interno_bruto", "PIB – var. % i.a. (trimestre)"),
                tarjeta(IPI["manuf_desest"], "Industria manufacturera (IPI) desest."),
                tarjeta(IPC["vm"], "Inflación mensual"),
                tarjeta(IPC["via"], "Inflación interanual"),
                tarjeta(IPC["acum"], "Inflación acumulada en el año"),
                tarjeta(IPC["nucleo_vm"], "Inflación núcleo mensual"),
                tarjeta(SALARIOS["registrado_via"], "Salarios registrados – var. % i.a."),
                tarjeta(EPH["desocupacion"], "Desocupación", "31 aglomerados urbanos (EPH)"),
                tarjeta(EPH["empleo"], "Tasa de empleo", "31 aglomerados urbanos (EPH)"),
                tarjeta(EPH["pobreza_personas"], "Pobreza (personas)", "31 aglomerados urbanos (EPH)"),
                tarjeta(EPH["indigencia_personas"], "Indigencia (personas)", "31 aglomerados urbanos (EPH)"),
            ]},
            {"id": "actividad", "nombre": "Actividad económica", "subcategoria": "actividad"},
            {"id": "inflacion", "nombre": "Inflación", "subcategoria": "inflacion"},
            {"id": "precios", "nombre": "Observatorio de precios", "subcategoria": "observatorio_precios"},
            {"id": "costos", "nombre": "Mayoristas y costos", "subcategoria": "costos"},
            {"id": "empleo", "nombre": "Empleo", "subcategoria": "empleo"},
            {"id": "salarios", "nombre": "Salarios e ingresos", "subcategoria": "salarios"},
            {"id": "pobreza", "nombre": "Pobreza y canastas", "subcategoria": "pobreza_canastas"},
            {"id": "fiscal", "nombre": "Situación fiscal", "subcategoria": "fiscal"},
            {"id": "internacional", "nombre": "Comparación internacional", "subcategoria": "internacional"},
        ],
    },
    {
        "id": "comercio", "nombre": "Comercio exterior", "color": "petroleo",
        "descripcion": "Exportaciones, importaciones y socios comerciales de Argentina desde 1986.",
        "secciones": [
            {"id": "resumen", "nombre": "Resumen", "tarjetas": [
                tarjeta(COMERCIO["expo"], "Exportaciones de bienes (mes)"),
                tarjeta(COMERCIO["impo"], "Importaciones de bienes (mes)"),
                tarjeta("bcra:itcrm", "Tipo de cambio real multilateral", "BCRA, base 17-12-2015 = 100"),
            ]},
            {"id": "balanza", "nombre": "Balanza comercial", "subcategoria": "exportaciones"},
            {"id": "exportaciones", "nombre": "Exportaciones", "subcategoria": "exportaciones"},
            {"id": "importaciones", "nombre": "Importaciones", "subcategoria": "importaciones"},
            {"id": "socios", "nombre": "Socios comerciales", "subcategoria": "socios"},
            {"id": "competitividad", "nombre": "Competitividad", "subcategoria": "cambiario", "modulo_series": "monetaria"},
            {"id": "historico", "nombre": "Series históricas", "subcategoria": "historico"},
        ],
    },
    {
        "id": "regional", "nombre": "Economías regionales", "color": "ambar",
        "descripcion": "Observatorio de economías regionales y cadenas productivas: producción, precios, exportaciones, "
                       "empleo y competitividad de 25 cadenas, con el contexto demográfico, de precios y fiscal de cada provincia.",
        "secciones": [
            # Observatorio de cadenas productivas (portal/observatorio.py, datos/observatorio.sqlite)
            {"id": "resumen", "nombre": "Resumen productivo", "observatorio": True},
            {"id": "cadenas", "nombre": "Cadenas", "observatorio": True, "selector_cadena": True},
            {"id": "produccion", "nombre": "Producción", "observatorio": True, "selector_cadena": True},
            {"id": "precios", "nombre": "Precios y costos", "observatorio": True, "selector_cadena": True},
            {"id": "exportaciones", "nombre": "Exportaciones", "observatorio": True, "selector_cadena": True},
            {"id": "empleo", "nombre": "Empleo y empresas", "observatorio": True, "selector_cadena": True},
            {"id": "competitividad", "nombre": "Competitividad y rentabilidad", "observatorio": True, "selector_cadena": True},
            # Contexto territorial: las secciones previas del módulo, sin cambios de contenido
            {"id": "territorio", "nombre": "Panorama territorial", "grupo": "Contexto territorial", "tarjetas": [
                tarjeta(IPC_REGIONES_VM["GBA"], "Inflación mensual – GBA"),
                tarjeta(IPC_REGIONES_VM["Pampeana"], "Inflación mensual – Pampeana"),
                tarjeta(IPC_REGIONES_VM["Noreste"], "Inflación mensual – Noreste"),
                tarjeta(IPC_REGIONES_VM["Noroeste"], "Inflación mensual – Noroeste"),
                tarjeta(IPC_REGIONES_VM["Cuyo"], "Inflación mensual – Cuyo"),
                tarjeta(IPC_REGIONES_VM["Patagonia"], "Inflación mensual – Patagonia"),
            ]},
            {"id": "demografia", "nombre": "Demografía", "subcategoria": "demografia", "grupo": "Contexto territorial"},
            {"id": "provincias", "nombre": "Perfil provincial", "subcategoria": "demografia", "grupo": "Contexto territorial"},
            {"id": "precios_regionales", "nombre": "Precios regionales", "subcategoria": "inflacion", "modulo_series": "macro",
             "grupo": "Contexto territorial"},
            {"id": "fiscal", "nombre": "Federalismo fiscal", "subcategoria": "fiscal", "modulo_series": "macro",
             "grupo": "Contexto territorial"},
        ],
    },
    {
        "id": "monetaria", "nombre": "Economía monetaria", "color": "violeta",
        "descripcion": "Mercado cambiario, reservas, agregados monetarios, tasas, crédito y depósitos.",
        "secciones": [
            {"id": "resumen", "nombre": "Resumen", "tarjetas": [
                tarjeta(MONETARIAS["reservas"], "Reservas internacionales brutas"),
                tarjeta(MONETARIAS["mayorista"], "Dólar mayorista (A3500)"),
                tarjeta(MONETARIAS["minorista"], "Dólar minorista (promedio)"),
                tarjeta(MONETARIAS["mep"], "Dólar MEP", "Fuente no oficial"),
                tarjeta(MONETARIAS["ccl"], "Dólar CCL", "Fuente no oficial"),
                tarjeta(MONETARIAS["blue"], "Dólar blue", "Fuente no oficial"),
                tarjeta(MONETARIAS["riesgo_pais"], "Riesgo país", "Fuente no oficial"),
                tarjeta(MONETARIAS["base"], "Base monetaria"),
                tarjeta(MONETARIAS["m2"], "M2"),
                tarjeta(MONETARIAS["badlar"], "Tasa BADLAR privados"),
                tarjeta(MONETARIAS["tamar"], "Tasa TAMAR privados"),
                tarjeta(MONETARIAS["depositos"], "Depósitos totales en efectivo"),
                tarjeta(MONETARIAS["prestamos"], "Préstamos al sector privado"),
                tarjeta(MONETARIAS["rem_inflacion"], "Expectativa de inflación 12m (REM)"),
            ]},
            {"id": "cambiario", "nombre": "Mercado cambiario", "subcategoria": "cambiario"},
            {"id": "reservas", "nombre": "Reservas", "subcategoria": "reservas"},
            {"id": "agregados", "nombre": "Agregados monetarios", "subcategoria": "agregados"},
            {"id": "tasas", "nombre": "Tasas de interés", "subcategoria": "tasas"},
            {"id": "credito", "nombre": "Crédito", "subcategoria": "credito"},
            {"id": "depositos", "nombre": "Depósitos", "subcategoria": "depositos"},
            {"id": "expectativas", "nombre": "Expectativas (REM)", "subcategoria": "expectativas"},
            {"id": "judiciales", "nombre": "Tasas judiciales y de ajuste", "subcategoria": "tasas_judiciales"},
        ],
    },
]

# Secciones del monitor general → módulo especializado al que llevan
MONITOR_A_MODULO = {
    "Cambiario y financiero": ("monetaria", "cambiario"), "Monetario": ("monetaria", "resumen"),
    "Precios": ("macro", "inflacion"), "Actividad": ("macro", "actividad"),
    "Empleo, ingresos y social": ("macro", "empleo"), "Sector externo": ("comercio", "resumen"),
}

# Indicadores prioritarios que hoy NO tienen una serie vigente en la base (se informan, no se inventan)
FALTANTES = [
    ("macro", "Resultado fiscal, ingresos y gasto del Sector Público Nacional",
     "Solo Datos Argentina hasta 2018. Fuente: Secretaría de Hacienda (base caja) y Presupuesto Abierto (API con token)."),
    ("macro", "Recaudación tributaria", "Solo hasta 2018. Fuente: ARCA (ex AFIP), informes mensuales en XLS."),
    ("macro", "RIPTE", "Solo hasta 2015. Fuente: Secretaría de Seguridad Social (XLS mensual)."),
    ("comercio", "Índices de precios y cantidades del comercio exterior / términos del intercambio",
     "Solo hasta 2018. Fuente: INDEC (XLS trimestral)."),
    ("comercio", "Comercio por posición arancelaria (NCM) y por provincia de origen",
     "La API de INDEC trae rubro × 50 subrubros × país. NCM: INDEC (base de microdatos) o UN Comtrade (API con clave)."),
    ("regional", "Producto Bruto Geográfico",
     "Sin fuente integrada: lo publican las direcciones provinciales de estadística, con formatos distintos y rezago. "
     "El empleo y las remuneraciones por provincia y rama (OEDE) ya están en el observatorio de cadenas."),
    ("regional", "Coparticipación y transferencias a provincias",
     "Sin fuente integrada. Fuente: Dirección Nacional de Asuntos Provinciales (XLS diario/mensual)."),
    ("regional", "Costos de producción y márgenes por cadena",
     "Sin series oficiales, salvo el índice de costo del pollo parrillero (Agricultura). No se sustituyen con el IPC."),
    ("regional", "Desocupación y pobreza por aglomerado urbano",
     "La API de INDEC solo trae el total de 31 aglomerados. Fuente: informes EPH por aglomerado (XLS)."),
    ("monetaria", "REM completo (tipo de cambio, tasas, PBI esperados)",
     "Solo la mediana de inflación 12m (bcra:29). Fuente: BCRA, planilla REM mensual."),
    ("monetaria", "Tasa de política monetaria vigente",
     "bcra:160 se discontinuó el 10/07/2025 al cambiar el esquema; usar tasas de mercado (TAMAR, BAIBAR)."),
]


def elegir(con, ids: tuple[str, ...]) -> tuple[str | None, bool]:
    """Política de fuentes: primera serie vigente; si ninguna, la primera existente (marcada como desactualizada)."""
    existentes = []
    for sid in ids:
        fila = con.execute("SELECT c.estado FROM series s LEFT JOIN clasificacion c ON c.serie_id = s.id WHERE s.id = ?",
                           (sid,)).fetchone()
        if fila:
            if fila[0] == "vigente":
                return sid, False
            existentes.append(sid)
    return (existentes[0], True) if existentes else (None, False)


# ---------------------------------------------------------------- paneles de los dashboards
#
# Cada sección de un módulo puede tener paneles. Tipos:
#   linea      series con la MISMA unidad en un gráfico (op opcional del motor de transformaciones)
#   columnas   una serie como columnas en el tiempo (p. ej. inflación mensual)
#   barras     último dato de varias series (ranking horizontal), con la fecha de referencia
#   multiples  varias series de unidades distintas, un gráfico chico por serie (nunca doble eje)
#   ratio      cociente de dos series en base 100 (p. ej. salario real = salario / IPC)
#   tabla_sub  tabla de todas las series vigentes de una subcategoría con último dato, var. mensual e interanual
# Todas las series se referencian por ID estable.

def _ipc(h):
    return f"indec:ipc_nacional:{h}"


def _emae_s(h):
    return f"indec:estimador-mensual-de-actividad-economica-sectores:{h}"


def _ipi(h):
    return f"indec:ipi_manufacturero:{h}"


def _icc(h):
    return f"indec:icc_precios_construccion:{h}"


def _sipm(h):
    return f"indec:sipm_precios_mayoristas:{h}"


IPC_DIVISIONES = [  # (var. mensual, var. interanual, etiqueta)
    ("c3e2a00bc3ee", "14505a9e1264", "Alimentos y bebidas no alcohólicas"),
    ("4f51610f353a", "c5c71ae27b2f", "Bebidas alcohólicas y tabaco"),
    ("572c08b90f25", "b3b0f49f5319", "Prendas de vestir y calzado"),
    ("bb84a79e7693", "8ea0f09c10ed", "Vivienda, agua, electricidad y gas"),
    ("ca029d9f6dab", "9d354675cad0", "Equipamiento del hogar"),
    ("ec296788b5bf", "f0ba64c2f462", "Salud"),
    ("9759d4d75460", "be964fdc9d87", "Transporte"),
    ("c9125c3a80a8", "629e118a0f39", "Comunicación"),
    ("c0c2e7c24d44", "cfe83c10566f", "Recreación y cultura"),
    ("a742364f81cb", "e1905de1cdb3", "Educación"),
    ("6d4eaae33618", "449e6a9334c6", "Restaurantes y hoteles"),
    ("90069f57cd65", "20f2b4f55e30", "Bienes y servicios varios"),
]
IPC_REGIONES = [  # (mensual, interanual, etiqueta)
    ("326e318d964e", "ba6f87b87214", "Nacional"), ("feff5f95f2ce", "4bff209167b1", "GBA"),
    ("2032ec89aac5", "8d16bd993f90", "Pampeana"), ("367a60cfe3bd", "de5087798304", "Noreste"),
    ("c7dc83ff6a42", "de343df33b25", "Noroeste"), ("78ce71ac8910", "da27ecb32615", "Cuyo"),
    ("ab9051929d2a", "e694a570a610", "Patagonia"),
]
EMAE_SECTORES_IA = [
    ("8c42010cff3f", "Agro, ganadería y silvicultura"), ("58189b88b006", "Pesca"), ("a51ded2ff2d0", "Minas y canteras"),
    ("17996ccc888c", "Industria manufacturera"), ("f094c99da909", "Electricidad, gas y agua"),
    ("8dc5e16843c0", "Construcción"), ("8d371e2cbde7", "Comercio"), ("3c82f8810ca8", "Hoteles y restaurantes"),
    ("fbc4cc44df23", "Transporte y comunicaciones"), ("17f55da615c9", "Intermediación financiera"),
    ("f138b12f6d5d", "Actividades inmobiliarias"), ("2b3516fa2359", "Administración pública"),
    ("bbf32449b149", "Enseñanza"), ("107f1caffbe5", "Salud"), ("a3b185586117", "Otros servicios"),
    ("03f8900cd087", "Impuestos netos de subsidios"),
]
IPI_RAMAS_IA = [
    ("2f978336d694", "Alimentos y bebidas"), ("571df1b76c71", "Carne vacuna"), ("2d0e7234e6f1", "Carne aviar"),
    ("2aa29d6d46a6", "Panificados y pastas"), ("74d2fa394c40", "Azúcar y confitería"),
    ("c6c13ed3c618", "Cigarrillos"), ("af97819884ed", "Calzado"), ("d959ea20e31d", "Hilados de algodón"),
    ("996934ba512f", "Detergentes y jabones"), ("c181604ad088", "Agroquímicos"), ("edc22055ed5e", "Gasoil"),
    ("0c0efa0366a0", "Cemento"), ("ae9e96f6e33e", "Fundición de metales"), ("25fb989e4c18", "Autopartes"),
    ("e9f13b494ae9", "Equipos eléctricos"), ("c7c16aa8d3e8", "Aparatos de uso doméstico"),
]
ICC_CAPITULOS_IA = [
    ("aac6a2efb826", "Mano de obra"), ("3eb9f8eccce8", "Materiales"), ("88c3d0240649", "Gastos generales"),
    ("a5132d08f2fb", "Albañilería"), ("a88f994a2d1e", "Estructura"), ("b9847be0a83b", "Instalación eléctrica"),
    ("59aaba8391d5", "Instalación sanitaria"), ("b787e67d25c7", "Instalación de gas"),
    ("c9aecb7fac20", "Carpintería de madera"), ("f434cd7c415b", "Carpintería metálica"),
    ("3ca948384e4b", "Ascensores"), ("dd3b8dfa4e82", "Movimiento de tierra"), ("1c996fb619f1", "Pintura"),
]
IPIM_RUBROS_IA = [
    ("9d94ea4a2fc1", "Productos primarios"), ("11f4ff102307", "Agrícolas"), ("b5d4c82b26f0", "Ganaderos"),
    ("f2e9e3d9dd54", "Frutas"), ("9e4654c6d263", "Harinas"), ("655ace44c6ab", "Azúcar"), ("332a563c6b29", "Tabaco"),
    ("7cafd6327e01", "Cervezas"), ("c78a24ae5d4d", "Calzado"), ("31667841ed8b", "Papeles"),
]


def panel(tipo, titulo, series=(), **kw):
    return {"tipo": tipo, "titulo": titulo, "series": [x if isinstance(x, dict) else tuple(x) for x in series], **kw}


# Cuentas nacionales trimestrales (INDEC, informe de avance; ver planillas.py)
CN = "indec:cn:"
CN_COMP = [("B1b:producto_interno_bruto", "PIB"), ("P3_S14_S15:consumo_privado", "Consumo privado"),
           ("P3_S13:consumo_publico", "Consumo público"), ("P51b:formacion_bruta_de_capital_fijo", "Inversión (FBCF)"),
           ("P6:exportaciones_fob_bienes_y_servicios_rea", "Exportaciones"),
           ("P7:importaciones_fob_bienes_y_servicios_rea", "Importaciones")]
CN_SECTORES = [("A:agricultura_ganaderia_caza_y_silvicultur", "Agro"), ("B:pesca", "Pesca"),
               ("C:explotacion_de_minas_y_canteras", "Minería"), ("D:industria_manufacturera", "Industria"),
               ("E:electricidad_gas_y_agua", "Electricidad, gas y agua"), ("F:construccion", "Construcción"),
               ("G:comercio_mayorista_minorista_y_reparacio", "Comercio"), ("H:hoteles_y_restaurantes", "Hoteles y restaurantes"),
               ("I:transporte_almacenamiento_y_comunicacion", "Transporte y comunicaciones"),
               ("J:intermediacion_financiera", "Intermediación financiera"),
               ("K:actividades_inmobiliarias_empresariales_", "Inmobiliarias y empresariales"),
               ("L:administracion_publica_y_defensa_planes_", "Administración pública"), ("M:ensenanza", "Enseñanza"),
               ("N:servicios_sociales_y_de_salud", "Salud"), ("O:otras_actividades_de_servicios_comunitar", "Otros servicios")]
ITCRM = {"multilateral": "bcra:itcrm", "brasil": "bcra:itcrb_brasil", "eeuu": "bcra:itcrb_estados_unidos",
         "china": "bcra:itcrb_china", "euro": "bcra:itcrb_zona_euro"}
CN_NOTA = "INDEC, informe de avance del nivel de actividad. Millones de pesos de 2004."

PANELES = {
    ("macro", "actividad"): [
        panel("linea", "PIB trimestral: serie original y desestacionalizada", [
            (CN + "c1:B1b:producto_interno_bruto", "Original"), (CN + "desest:pib", "Desestacionalizado")],
            anios=12, nota=CN_NOTA),
        panel("columnas", "PIB desestacionalizado: variación trimestral", [(CN + "desest_var:pib", "Var. % t/t-1")], anios=8),
        panel("columnas", "PIB: variación interanual", [(CN + "c2:B1b:producto_interno_bruto", "Var. % i.a.")], anios=8),
        panel("barras", "Oferta y demanda: variación interanual del último trimestre",
              [(CN + "c2:" + k, e) for k, e in CN_COMP], destacar="PIB"),
        panel("linea", "Componentes de la demanda en % del PIB (precios corrientes)",
              [(CN + "c11:" + k, e) for k, e in CN_COMP[1:]], anios=12),
        panel("barras", "PIB por sector: variación interanual del último trimestre",
              [(CN + "c5:" + k, e) for k, e in CN_SECTORES], destacar=None),
        panel("linea", "EMAE: serie original, desestacionalizada y tendencia-ciclo", [
            (EMAE["original"], "Original"), (EMAE["desest"], "Desestacionalizada"), (EMAE["tendencia"], "Tendencia-ciclo")],
            anios=6, nota="Índice base 2004 = 100"),
        panel("columnas", "EMAE: variación interanual", [(EMAE["via"], "Var. % i.a.")], anios=6),
        panel("barras", "EMAE por sector: variación interanual del último mes",
              [(_emae_s(h), e) for h, e in EMAE_SECTORES_IA], destacar=None),
        panel("columnas", "EMAE desestacionalizado: variación mensual", [(EMAE["vm_desest"], "Var. % mensual")], anios=4),
        panel("multiples", "Industria y minería (desestacionalizadas)", [
            (IPI["manuf_desest"], "IPI manufacturero"), (IPI["minero_desest"], "IPI minero")], anios=6),
        panel("barras", "Industria manufacturera por rama: variación interanual",
              [(IPI["manuf_via"], "Nivel general")] + [(_ipi(h), e) for h, e in IPI_RAMAS_IA], destacar="Nivel general"),
    ],
    ("macro", "inflacion"): [
        panel("columnas", "Inflación mensual – Nivel general", [(IPC["vm"][0], "Var. % mensual")], anios=4),
        panel("linea", "Inflación interanual: nivel general y núcleo", [
            (IPC["via"][0], "Nivel general"), (IPC["nucleo_via"], "Núcleo")], anios=6),
        panel("linea", "Inflación mensual por categoría", [
            (IPC["vm"][0], "Nivel general"), (IPC["nucleo_vm"], "Núcleo"), (IPC["regulados_vm"], "Regulados"),
            (IPC["estacional_vm"], "Estacionales")], anios=3),
        panel("barras", "Variación mensual por división (último mes)",
              [(IPC["vm"][0], "Nivel general")] + [(_ipc(m), e) for m, _, e in IPC_DIVISIONES], destacar="Nivel general"),
        panel("barras", "Variación interanual por división",
              [(IPC["via"][0], "Nivel general")] + [(_ipc(i), e) for _, i, e in IPC_DIVISIONES], destacar="Nivel general"),
        panel("barras", "Variación mensual por región", [(_ipc(m), e) for m, _, e in IPC_REGIONES], destacar="Nacional"),
        panel("linea", "Bienes y servicios: variación interanual", [
            (_ipc("df39c23ea236"), "Bienes"), (_ipc("3d6a59c37554"), "Servicios")], anios=6),
        panel("linea", "Inflación acumulada en el año", [(IPC["acum"], "Nacional")], anios=4),
    ],
    ("macro", "precios"): [
        panel("tabla_sub", "Precios promedio de productos seleccionados", subcategoria="observatorio_precios",
              agrupar="region", nota="Precio promedio relevado por INDEC para el IPC. Clic en un producto para ver su evolución "
                                     "nominal y a pesos constantes."),
    ],
    ("macro", "costos"): [
        panel("linea", "Precios mayoristas: variación interanual", [
            (MAYORISTAS["ipim_via"], "IPIM (mayoristas internos)"), (_sipm("d75ef5f18f8f"), "IPIB (básicos internos)"),
            (_sipm("3b957f6b89c0"), "IPP (productor)")], anios=6),
        panel("barras", "IPIM por rubro: variación interanual", [(MAYORISTAS["ipim_via"], "Nivel general")] +
              [(_sipm(h), e) for h, e in IPIM_RUBROS_IA], destacar="Nivel general"),
        panel("linea", "Costo de la construcción: variación interanual", [
            (MAYORISTAS["icc_via"], "Nivel general"), (_icc("3eb9f8eccce8"), "Materiales"),
            (_icc("aac6a2efb826"), "Mano de obra"), (_icc("88c3d0240649"), "Gastos generales")], anios=6, nota="GBA"),
        panel("barras", "Costo de la construcción por capítulo: variación interanual",
              [(MAYORISTAS["icc_via"], "Nivel general")] + [(_icc(h), e) for h, e in ICC_CAPITULOS_IA], destacar="Nivel general"),
        panel("linea", "Mayoristas vs. consumidor: variación interanual", [
            (MAYORISTAS["ipim_via"], "Mayoristas (IPIM)"), (IPC["via"][0], "Consumidor (IPC)")], anios=6),
    ],
    ("macro", "empleo"): [
        panel("linea", "Tasas del mercado de trabajo", [
            (EPH["actividad"], "Actividad"), (EPH["empleo"], "Empleo")], anios=10, nota="31 aglomerados urbanos (EPH)"),
        panel("linea", "Desocupación y subocupación", [
            (EPH["desocupacion"], "Desocupación"), (EPH["subocupacion"], "Subocupación")], anios=10,
            nota="31 aglomerados urbanos (EPH)"),
        panel("linea", "Informalidad: asalariados sin descuento jubilatorio", [(EPH["empleo_informal"], "Empleo informal")],
              anios=10, nota="31 aglomerados urbanos (EPH)"),
    ],
    ("macro", "salarios"): [
        panel("ratio", "Salario real (salario / IPC)", [
            (SALARIOS["general_indice"], "Total"), (SALARIOS["privado_reg_indice"], "Privado registrado"),
            (SALARIOS["publico_indice"], "Público"), (SALARIOS["no_registrado_indice"], "No registrado")],
            denominador=IPC["indice"], base="2017-01-01",
            nota="Índice de salarios deflactado por IPC nacional. Base enero 2017 = 100. El sector no registrado tiene un rezago de 5 meses."),
        panel("linea", "Salarios: variación interanual por sector", [
            (SALARIOS["general_via"], "Total"), (SALARIOS["privado_reg_via"], "Privado registrado"),
            (SALARIOS["publico_via"], "Público"), (SALARIOS["no_registrado_via"], "No registrado")], anios=6),
        panel("linea", "Salarios registrados vs. inflación: variación interanual", [
            (SALARIOS["registrado_via"], "Salarios registrados"), (IPC["via"][0], "IPC")], anios=6),
    ],
    ("macro", "pobreza"): [
        panel("linea", "Pobreza e indigencia (personas)", [
            (EPH["pobreza_personas"], "Pobreza"), (EPH["indigencia_personas"], "Indigencia")], anios=10,
            nota="% de personas, 31 aglomerados urbanos (semestral)"),
        panel("linea", "Pobreza e indigencia (hogares)", [
            (EPH["pobreza_hogares"], "Pobreza"), (EPH["indigencia_hogares"], "Indigencia")], anios=10,
            nota="% de hogares, 31 aglomerados urbanos (semestral)"),
        panel("linea", "Canastas básicas por adulto equivalente", [
            (CANASTAS["cba"], "Canasta básica alimentaria"), (CANASTAS["cbt"], "Canasta básica total")], anios=4, nota="GBA"),
        panel("linea", "Canasta básica total a pesos constantes", [(CANASTAS["cbt"], "CBT")], op="real", anios=8,
              nota="Deflactada por IPC nacional: muestra si la canasta sube más o menos que la inflación promedio."),
        panel("barras", "Canasta de crianza por edad (último mes)", [
            ("indec:canasta-crianza:534ab59b85e4", "Menores de 1 año"), ("indec:canasta-crianza:53e2cd2f3900", "1 a 3 años"),
            ("indec:canasta-crianza:de3aba7c6fb2", "4 a 5 años"), ("indec:canasta-crianza:4b5474ab15fd", "6 a 12 años")]),
    ],
    ("macro", "fiscal"): [
        panel("multiples", "Ingresos y gastos del Gobierno (Banco Mundial, anual)", [
            ("wb:GC.REV.XGRT.GD.ZS", "Ingresos (% del PBI)"), ("wb:GC.XPN.TOTL.GD.ZS", "Gastos (% del PBI)")], anios=25,
            nota="Indicador anual de referencia internacional. El resultado fiscal mensual del Sector Público Nacional "
                 "no está integrado todavía (ver indicadores faltantes)."),
    ],
    ("macro", "internacional"): [
        panel("multiples", "Argentina en indicadores del Banco Mundial", [
            ("wb:NY.GDP.MKTP.KD.ZG", "Crecimiento del PBI (% anual)"), ("wb:NY.GDP.PCAP.KD", "PBI per cápita (USD de 2015)"),
            ("wb:FP.CPI.TOTL.ZG", "Inflación (% anual)"), ("wb:SL.UEM.TOTL.ZS", "Desempleo (% de la fuerza laboral)"),
            ("wb:NE.GDI.TOTL.ZS", "Inversión (% del PBI)"), ("wb:NE.CON.PRVT.ZS", "Consumo privado (% del PBI)"),
            ("wb:NE.EXP.GNFS.ZS", "Exportaciones (% del PBI)"), ("wb:BN.CAB.XOKA.GD.ZS", "Cuenta corriente (% del PBI)"),
            ("wb:DT.DOD.DECT.GN.ZS", "Deuda externa (% del INB)"), ("wb:SI.POV.GINI", "Índice de Gini")], anios=35,
            nota="Series anuales; el último año disponible varía por indicador."),
    ],
}


# ---------------------------------------------------------------- comercio exterior
EXPO = "indec:comercio_exterior_exportacion_bienes:"
IMPO = "indec:comercio_exterior_importacion_bienes:"
RUBROS_EXPO = [("1", "Productos primarios"), ("2", "Manufacturas de origen agropecuario (MOA)"),
               ("3", "Manufacturas de origen industrial (MOI)"), ("4", "Combustibles y energía")]
USOS_IMPO = [("1", "Bienes de capital"), ("2", "Bienes intermedios"), ("3", "Combustibles y lubricantes"),
             ("4", "Piezas y accesorios para bienes de capital"), ("5", "Bienes de consumo"),
             ("6", "Vehículos automotores de pasajeros")]
SOCIOS = [("BR", "Brasil"), ("CN", "China"), ("US", "Estados Unidos"), ("CL", "Chile")]
MILLONES = {"escala": 1e6, "unidad": "Millones de USD"}

PANELES.update({
    ("comercio", "balanza"): [
        panel("linea", "Exportaciones e importaciones mensuales", [
            (EXPO + "valor_FOB:total", "Exportaciones (FOB)"), (IMPO + "valor_CIF:total", "Importaciones (CIF)")],
            anios=6, **MILLONES),
        panel("columnas", "Saldo comercial mensual", [
            {"id": EXPO + "valor_FOB:total", "etiqueta": "Saldo", "op": "resta", "id2": IMPO + "valor_CIF:total"}],
            anios=6, **MILLONES, nota="Exportaciones FOB menos importaciones CIF."),
        panel("linea", "Comercio acumulado en 12 meses", [
            {"id": EXPO + "valor_FOB:total", "etiqueta": "Exportaciones", "op": "suma12"},
            {"id": IMPO + "valor_CIF:total", "etiqueta": "Importaciones", "op": "suma12"}], anios=20, **MILLONES),
        panel("columnas", "Saldo comercial acumulado en 12 meses", [
            {"id": EXPO + "valor_FOB:total", "etiqueta": "Saldo 12 meses", "op": "resta", "pre": "suma12",
             "id2": IMPO + "valor_CIF:total"}], anios=20, **MILLONES),
        panel("linea", "Variación interanual del comercio", [
            {"id": EXPO + "valor_FOB:total", "etiqueta": "Exportaciones", "op": "ia"},
            {"id": IMPO + "valor_CIF:total", "etiqueta": "Importaciones", "op": "ia"}], anios=4),
    ],
    ("comercio", "exportaciones"): [
        panel("barras", "Exportaciones por gran rubro: últimos 12 meses",
              [(EXPO + f"valor_FOB:rubro_cod_{c}", e) for c, e in RUBROS_EXPO] + [(EXPO + "valor_FOB:rubro_cod_9", "Confidencial")],
              ventana=12, **MILLONES, nota="Suma de los últimos 12 meses; la variación compara con los 12 meses previos."),
        panel("linea", "Exportaciones por gran rubro (acumulado 12 meses)", [
            {"id": EXPO + f"valor_FOB:rubro_cod_{c}", "etiqueta": e, "op": "suma12"} for c, e in RUBROS_EXPO],
            anios=15, **MILLONES),
        panel("barras", "Principales productos exportados (subrubros): últimos 12 meses", [],
              prefijo=EXPO + "valor_FOB:subrubro_cod_", ventana=12, top=15, **MILLONES),
        panel("linea", "Precio implícito de exportación (valor unitario)", [
            {"id": EXPO + "valor_FOB:total", "etiqueta": "Total", "op": "ratio", "id2": EXPO + "Peso_Neto:total",
             "unidad": "USD por tonelada", "factor": 1000}] + [
            {"id": EXPO + f"valor_FOB:rubro_cod_{c}", "etiqueta": e, "op": "ratio", "id2": EXPO + f"Peso_Neto:rubro_cod_{c}",
             "unidad": "USD por tonelada", "factor": 1000} for c, e in RUBROS_EXPO[:3]], anios=10,
            nota="Valor FOB dividido por peso neto. Aproxima precios: cambia también con la composición de lo exportado."),
        panel("linea", "Cantidades exportadas (peso neto, acumulado 12 meses)", [
            {"id": EXPO + "Peso_Neto:total", "etiqueta": "Total", "op": "suma12"}], anios=15,
            escala=1e9, unidad="Millones de toneladas"),
    ],
    ("comercio", "importaciones"): [
        panel("barras", "Importaciones por uso económico: últimos 12 meses",
              [(IMPO + f"valor_CIF:uso_economico_cod_{c}", e) for c, e in USOS_IMPO] + [(IMPO + "valor_CIF:uso_economico_cod_9", "Resto")],
              ventana=12, **MILLONES, nota="Suma de los últimos 12 meses; la variación compara con los 12 meses previos."),
        panel("linea", "Importaciones por uso económico (acumulado 12 meses)", [
            {"id": IMPO + f"valor_CIF:uso_economico_cod_{c}", "etiqueta": e, "op": "suma12"} for c, e in USOS_IMPO],
            anios=15, **MILLONES),
        panel("barras", "Importaciones por gran categoría económica: últimos 12 meses", [],
              prefijo=IMPO + "valor_CIF:gce_cod_", ventana=12, top=15, **MILLONES),
        panel("linea", "Precio implícito de importación (valor unitario)", [
            {"id": IMPO + "valor_CIF:total", "etiqueta": "Total", "op": "ratio", "id2": IMPO + "peso_neto:total",
             "unidad": "USD por tonelada", "factor": 1000}], anios=10,
            nota="Valor CIF dividido por peso neto; varía con los precios y con la composición de lo importado."),
    ],
    ("comercio", "socios"): [
        panel("barras", "Principales destinos de exportación: últimos 12 meses", [],
              prefijo=EXPO + "valor_FOB:pais_cod_", ventana=12, top=15, **MILLONES,
              nota="«Indeterminado» es la categoría de INDEC para operaciones sin país de destino informado."),
        panel("barras", "Principales orígenes de importación: últimos 12 meses", [],
              prefijo=IMPO + "valor_CIF:pais_cod_", ventana=12, top=15, **MILLONES),
        panel("linea", "Exportaciones a los principales socios (acumulado 12 meses)", [
            {"id": EXPO + f"valor_FOB:pais_cod_{c}", "etiqueta": e, "op": "suma12"} for c, e in SOCIOS], anios=15, **MILLONES),
        panel("linea", "Saldo comercial bilateral (acumulado 12 meses)", [
            {"id": EXPO + f"valor_FOB:pais_cod_{c}", "etiqueta": e, "op": "resta", "pre": "suma12",
             "id2": IMPO + f"valor_CIF:pais_cod_{c}"} for c, e in SOCIOS], anios=15, **MILLONES),
    ],
    ("comercio", "competitividad"): [
        panel("linea", "Tipo de cambio real multilateral y bilaterales (promedio mensual)", [
            {"id": ITCRM["multilateral"], "etiqueta": "Multilateral", "op": "mensual"},
            {"id": ITCRM["brasil"], "etiqueta": "Brasil", "op": "mensual"},
            {"id": ITCRM["eeuu"], "etiqueta": "Estados Unidos", "op": "mensual"},
            {"id": ITCRM["china"], "etiqueta": "China", "op": "mensual"},
            {"id": ITCRM["euro"], "etiqueta": "Zona euro", "op": "mensual"}], anios=10,
            nota="BCRA, índice base 17-12-2015 = 100. Más alto = peso más depreciado en términos reales (más competitividad). El último mes puede estar incompleto: el BCRA publica con rezago."),
        panel("linea", "Tipo de cambio real multilateral: serie larga", [
            {"id": ITCRM["multilateral"], "etiqueta": "ITCRM", "op": "mensual"}], anios=30,
            nota="Promedio mensual desde 1997."),
        panel("columnas", "Tipo de cambio real multilateral: variación interanual",
              [{"id": ITCRM["multilateral"], "etiqueta": "Var. % i.a.", "pre": "mensual", "op": "ia"}], anios=5),
        panel("linea", "Tipo de cambio mayorista (nominal)", [(MONETARIAS["mayorista"], "Mayorista A3500")], anios=5),
        panel("linea", "Brecha cambiaria respecto del mayorista", [
            {"id": MONETARIAS["mep"], "etiqueta": "MEP", "op": "brecha", "id2": MONETARIAS["mayorista"]},
            {"id": MONETARIAS["ccl"], "etiqueta": "CCL", "op": "brecha", "id2": MONETARIAS["mayorista"]},
            {"id": MONETARIAS["blue"], "etiqueta": "Blue", "op": "brecha", "id2": MONETARIAS["mayorista"]}], anios=5,
            nota="(cotización / mayorista − 1) × 100, mismo día. MEP, CCL y blue: ArgentinaDatos (fuente no oficial)."),
        panel("linea", "Exportaciones vs. tipo de cambio: variación interanual", [
            {"id": EXPO + "valor_FOB:total", "etiqueta": "Exportaciones (USD)", "op": "ia"},
            {"id": EXPO + "Peso_Neto:total", "etiqueta": "Exportaciones (toneladas)", "op": "ia"}], anios=6),
    ],
})

# Resumen de comercio: tarjetas por rubro y uso económico
for _m in MODULOS:
    if _m["id"] == "comercio":
        _m["secciones"][0]["tarjetas"] += [
            tarjeta(EXPO + f"valor_FOB:rubro_cod_{c}", f"Expo. {e.split(' (')[0].lower()}") for c, e in RUBROS_EXPO] + [
            tarjeta(IMPO + f"valor_CIF:uso_economico_cod_{c}", f"Impo. {e.lower()}") for c, e in USOS_IMPO if c in ("1", "2", "5")]
        for _s in _m["secciones"]:
            if _s["id"] == "historico":
                _s["estado_defecto"] = "historica"
            if _s["id"] == "balanza":
                _s["subcategoria"] = "exportaciones"


# ---------------------------------------------------------------- economías regionales
# Paneles demográficos (calculados en portal/regional.py). "ambito": "00" = país, "sel" = provincia elegida (?prov=).
IPC_REGIONES_INDICE = [("587e3d0910ce", "Nacional"), ("e15a0c6a122a", "GBA"), ("a409c19dc5e9", "Pampeana"),
                       ("199e516ab036", "Noreste"), ("d883baabb705", "Noroeste"), ("48e4f8c92442", "Cuyo"),
                       ("5875daed06fe", "Patagonia")]
IPC_REGIONES_ACUM = [("1cd88c30dc33", "Nacional"), ("71780813a54c", "GBA"), ("778f8fcc7200", "Pampeana"),
                     ("91a5196fd927", "Noreste"), ("062dc09edcb4", "Noroeste"), ("e9abb0cb2927", "Cuyo"),
                     ("e7aecfacdd98", "Patagonia")]
NOTA_PROYECCION = "Proyecciones de INDEC basadas en el Censo 2022 (no son observaciones)."

PANELES.update({
    ("regional", "territorio"): [
        panel("demo_total", "Población total del país", ambito="00", nota=NOTA_PROYECCION),
        panel("barras_provincias", "Población por provincia", metrica="poblacion", unidad="Millones de personas",
              escala=1e6, nota=NOTA_PROYECCION),
    ],
    ("regional", "demografia"): [
        panel("demo_total", "Población total del país, 2022-2040", ambito="00", nota=NOTA_PROYECCION),
        panel("piramide", "Pirámide de población del país", ambito="00", anios=[2026, 2040],
              nota="Porcentaje de la población total en cada grupo de edad. Barras: año actual; línea: 2040."),
        panel("demo_indicadores", "Indicadores demográficos del país", ambito="00", nota=NOTA_PROYECCION),
        panel("barras_provincias", "Crecimiento proyectado de la población 2026-2040", metrica="crecimiento",
              unidad="%", nota=NOTA_PROYECCION),
        panel("barras_provincias", "Población de 65 años y más por provincia", metrica="pct_65", unidad="% de la población"),
    ],
    ("regional", "provincias"): [
        panel("tabla_provincias", "Indicadores demográficos por provincia",
              nota="Clic en una provincia para ver su perfil. " + NOTA_PROYECCION),
        panel("piramide", "Pirámide de población", ambito="sel", anios=[2026, 2040],
              nota="Porcentaje de la población de la provincia. Barras: año actual; línea: 2040."),
        panel("demo_indicadores", "Indicadores demográficos de la provincia", ambito="sel"),
        panel("departamentos", "Población por departamento", hasta=2035,
              nota="Estimaciones de INDEC por departamento (2022-2035)."),
    ],
    ("regional", "precios_regionales"): [
        panel("barras", "Inflación mensual por región", [(_ipc(m), e) for m, _, e in IPC_REGIONES], destacar="Nacional"),
        panel("barras", "Inflación acumulada en el año por región", [(_ipc(h), e) for h, e in IPC_REGIONES_ACUM],
              destacar="Nacional"),
        panel("linea", "Inflación interanual por región", [(_ipc(i), e) for _, i, e in IPC_REGIONES], anios=4),
        panel("linea", "Nivel de precios por región", [(_ipc(h), e) for h, e in IPC_REGIONES_INDICE], anios=0,
              nota="Índice base diciembre 2016 = 100 en todas las regiones: la distancia entre líneas muestra la inflación "
                   "acumulada relativa desde 2017."),
    ],
    ("regional", "fiscal"): [
        panel("linea", "Depósitos de los gobiernos provinciales en el sistema financiero (a pesos constantes)",
              [("bcra:212", "Gobiernos provinciales"), ("bcra:216", "Empresas y entes públicos provinciales")],
              op="real", anios=10,
              nota="BCRA, saldos a fin de mes deflactados por IPC. Es un indicador indirecto de la liquidez provincial: "
                   "la coparticipación y los resultados fiscales provinciales no están integrados (ver faltantes)."),
    ],
})

for _m in MODULOS:
    if _m["id"] == "regional":
        for _s in _m["secciones"]:
            if _s["id"] == "provincias":
                _s["selector_provincia"] = True
            if _s["id"] == "fiscal":
                _s["estado_defecto"] = "historica"


# ---------------------------------------------------------------- economía monetaria
# Todas las series son del BCRA (API de Principales Variables, Series.xlsm, Informe Monetario Diario y cotizaciones),
# salvo MEP, CCL, blue, cripto y riesgo país (ArgentinaDatos, fuente no oficial, se aclara en cada panel).
NO_OFICIAL = "MEP, CCL, blue y riesgo país: ArgentinaDatos (fuente no oficial)."
IPC_VIA = IPC["via"][0]
MONEDAS = [("bcrafx:USD", "Dólar (EE. UU.)"), ("bcrafx:EUR", "Euro"), ("bcrafx:BRL", "Real (Brasil)"),
           ("bcrafx:CNY", "Yuan (China)"), ("bcrafx:GBP", "Libra esterlina"), ("bcrafx:JPY", "Yen (Japón)"),
           ("bcrafx:CLP", "Peso chileno"), ("bcrafx:UYU", "Peso uruguayo"), ("bcrafx:PYG", "Guaraní"),
           ("bcrafx:MXP", "Peso mexicano"), ("bcrafx:CHF", "Franco suizo")]
DOLARES = [(MONETARIAS["mayorista"], "Mayorista (A3500)"), (MONETARIAS["minorista"], "Minorista (BCRA)"),
           (MONETARIAS["mep"], "MEP"), (MONETARIAS["ccl"], "CCL"), (MONETARIAS["blue"], "Blue")]
BRECHAS = [{"id": MONETARIAS[k], "etiqueta": e, "op": "brecha", "id2": MONETARIAS["mayorista"]}
           for k, e in (("mep", "MEP"), ("ccl", "CCL"), ("blue", "Blue"))]
REAL_IA = "Variación interanual de la serie a pesos constantes (deflactada por IPC)."

PANELES.update({
    ("monetaria", "resumen"): [
        panel("linea", "Cotizaciones del dólar", DOLARES, anios=2, nota=NO_OFICIAL),
        panel("linea", "Reservas internacionales brutas", [(MONETARIAS["reservas"], "Reservas")], anios=5),
    ],
    ("monetaria", "cambiario"): [
        panel("linea", "Tipo de cambio mayorista y bandas cambiarias", [
            (MONETARIAS["mayorista"], "Mayorista (A3500)"), (MONETARIAS["banda_techo"], "Banda superior"),
            (MONETARIAS["banda_piso"], "Banda inferior")], anios=2,
            nota="Régimen de bandas cambiarias del BCRA (desde abril de 2025). Los límites se publican por adelantado."),
        panel("linea", "Cotizaciones del dólar", DOLARES, anios=2, nota=NO_OFICIAL),
        panel("linea", "Brecha cambiaria respecto del mayorista", BRECHAS, anios=3,
              nota="(cotización / mayorista − 1) × 100, mismo día. " + NO_OFICIAL),
        panel("linea", "Dólar mayorista vs. inflación: variación interanual", [
            {"id": MONETARIAS["mayorista"], "etiqueta": "Dólar mayorista", "op": "ia"}, (IPC_VIA, "IPC")], anios=6,
            nota="Si el dólar sube menos que los precios, el peso se aprecia en términos reales (aproximación bilateral)."),
        panel("barras", "Monedas: variación interanual de su cotización en pesos", MONEDAS, op="ia",
              destacar="Dólar (EE. UU.)", nota="Cotizaciones del BCRA (Comunicación A 3500 para el dólar)."),
        panel("linea", "Riesgo país (EMBI)", [(MONETARIAS["riesgo_pais"], "Riesgo país")], anios=3,
              nota="Puntos básicos sobre bonos del Tesoro de EE. UU. ArgentinaDatos (fuente no oficial)."),
    ],
    ("monetaria", "reservas"): [
        panel("linea", "Reservas internacionales brutas", [(MONETARIAS["reservas"], "Reservas")], anios=10),
        panel("columnas", "Compras netas de divisas del BCRA (por mes)",
              [{"id": "bcra:78", "etiqueta": "Compras netas", "op": "mensual"}], anios=4,
              nota="Suma mensual de la variación diaria de reservas por compra de divisas."),
        panel("multiples", "Variación de reservas por factor (por mes)", [
            {"id": "bcra:78", "etiqueta": "Compra de divisas", "op": "mensual"},
            {"id": "bcra:79", "etiqueta": "Organismos internacionales", "op": "mensual"},
            {"id": "bcra:80", "etiqueta": "Otras operaciones del sector público", "op": "mensual"},
            {"id": "bcra:81", "etiqueta": "Efectivo mínimo", "op": "mensual"}], anios=4),
        panel("linea", "Tipo de cambio implícito (base monetaria / reservas) vs. mayorista", [
            {"id": MONETARIAS["base"], "etiqueta": "Base / reservas", "op": "ratio", "id2": MONETARIAS["reservas"],
             "unidad": "Pesos por dólar"}, (MONETARIAS["mayorista"], "Mayorista (A3500)")], anios=10,
            nota="Pesos de la base monetaria por cada dólar de reservas brutas: indicador de respaldo, no un tipo de cambio de equilibrio."),
    ],
    ("monetaria", "agregados"): [
        panel("linea", "Agregados monetarios a pesos constantes", [
            (MONETARIAS["base"], "Base monetaria"), (MONETARIAS["m2"], "M2"), (MONETARIAS["m3"], "M3")], op="real",
            anios=8, nota="Saldos diarios deflactados por IPC nacional (pesos del último mes con IPC publicado)."),
        panel("linea", "Agregados monetarios: variación real interanual", [
            {"id": MONETARIAS["base"], "etiqueta": "Base monetaria", "pre": "real", "op": "ia"},
            {"id": "bcra:1239", "etiqueta": "M2 privado", "pre": "real", "op": "ia"},
            {"id": MONETARIAS["m3"], "etiqueta": "M3", "pre": "real", "op": "ia"}], anios=5, nota=REAL_IA),
        panel("multiples", "Componentes de la base monetaria a pesos constantes", [
            (MONETARIAS["publico"], "Billetes y monedas en poder del público"),
            ("bcra:18", "Efectivo en entidades financieras"),
            ("bcra:19", "Cuentas corrientes de los bancos en el BCRA")], op="real", anios=8),
        panel("linea", "Base monetaria en dólares", [{"id": MONETARIAS["base"], "etiqueta": "Base monetaria", "op": "usd"}],
              anios=10, nota="Convertida al tipo de cambio mayorista del mismo día."),
        panel("multiples", "Factores de explicación de la base monetaria (por mes)", [
            {"id": "bcra:47", "etiqueta": "Compras de divisas al sector privado", "op": "mensual"},
            {"id": "bcra:48", "etiqueta": "Compras de divisas al Tesoro", "op": "mensual"},
            {"id": "bcra:51", "etiqueta": "Otras operaciones con el Tesoro", "op": "mensual"},
            {"id": "bcra:52", "etiqueta": "Operaciones de pases", "op": "mensual"},
            {"id": "bcra:55", "etiqueta": "Intereses de pases, LELIQ y redescuentos", "op": "mensual"},
            {"id": "bcra:59", "etiqueta": "Otras operaciones", "op": "mensual"}], anios=4,
            nota="Efecto monetario en millones de pesos corrientes; positivo = expansión de la base."),
    ],
    ("monetaria", "tasas"): [
        panel("linea", "Tasas de interés de referencia (TNA)", [
            (MONETARIAS["tamar"], "TAMAR privados"), (MONETARIAS["badlar"], "BADLAR privados"),
            (MONETARIAS["baiba"], "BAIBAR (interbancaria)"), ("bcra:12", "Plazo fijo 30 días")], anios=3),
        panel("linea", "Tasas activas (TNA)", [
            (MONETARIAS["adelantos"], "Adelantos en cuenta corriente"), (MONETARIAS["personales"], "Préstamos personales"),
            ("bcra:1215", "Tarjetas de crédito"), ("bcra:1240", "Hipotecarios UVA (sobre capital ajustado)")], anios=3,
            nota="Tarjetas e hipotecarios UVA son promedios mensuales; el resto, diarias."),
        panel("linea", "Tasa real esperada (ex ante)", [
            {"id": "bcra:45", "etiqueta": "TAMAR", "op": "fisher", "id2": MONETARIAS["rem_inflacion"]},
            {"id": "bcra:35", "etiqueta": "BADLAR", "op": "fisher", "id2": MONETARIAS["rem_inflacion"]}], anios=5,
            nota="((1 + TEA) / (1 + inflación esperada a 12 meses del REM) − 1) × 100. TEA: promedio mensual."),
        panel("linea", "Tasas efectivas anuales vs. inflación", [
            ("bcra:45", "TAMAR (TEA)"), ("bcra:35", "BADLAR (TEA)"), (MONETARIAS["rem_inflacion"], "Inflación esperada (REM)"),
            (IPC_VIA, "Inflación interanual (IPC)")], anios=4),
        panel("linea", "Liquidez de las entidades financieras en pesos", [("bcra:1221", "Liquidez")], anios=5,
              nota="Disponibilidades e instrumentos líquidos en % de los depósitos."),
    ],
    ("monetaria", "credito"): [
        panel("linea", "Préstamos al sector privado a pesos constantes", [(MONETARIAS["prestamos"], "Préstamos en pesos")],
              op="real", anios=10),
        panel("linea", "Préstamos en pesos por línea: variación real interanual", [
            {"id": MONETARIAS["prestamos"], "etiqueta": "Total", "pre": "real", "op": "ia"},
            {"id": "bcra:1235", "etiqueta": "Adelantos y documentos", "pre": "real", "op": "ia"},
            {"id": "bcra:1236", "etiqueta": "Personales y tarjetas", "pre": "real", "op": "ia"},
            {"id": "bcra:1237", "etiqueta": "Hipotecarios y prendarios", "pre": "real", "op": "ia"}], anios=5, nota=REAL_IA),
        panel("multiples", "Préstamos en pesos por línea a pesos constantes", [
            ("bcra:1235", "Adelantos y documentos"), ("bcra:1236", "Personales y tarjetas"),
            ("bcra:1237", "Hipotecarios y prendarios"), ("bcra:1238", "Otros")], op="real", anios=10),
        panel("linea", "Préstamos en dólares al sector privado", [("bcra:1355", "Préstamos en USD")], anios=10),
        panel("linea", "Préstamos en % de los depósitos en pesos", [
            {"id": MONETARIAS["prestamos"], "etiqueta": "Préstamos / depósitos", "op": "share", "id2": MONETARIAS["depositos"]}],
            anios=10, nota="Préstamos al sector privado sobre depósitos totales en efectivo, en pesos."),
    ],
    ("monetaria", "depositos"): [
        panel("linea", "Depósitos en pesos a pesos constantes", [
            (MONETARIAS["depositos"], "Total"), ("bcra:1241", "A la vista, sector privado"),
            ("bcra:1242", "A plazo, sector privado")], op="real", anios=8),
        panel("linea", "Depósitos en pesos: variación real interanual", [
            {"id": MONETARIAS["depositos"], "etiqueta": "Total", "pre": "real", "op": "ia"},
            {"id": "bcra:1241", "etiqueta": "A la vista, privado", "pre": "real", "op": "ia"},
            {"id": "bcra:1242", "etiqueta": "A plazo, privado", "pre": "real", "op": "ia"}], anios=5, nota=REAL_IA),
        panel("multiples", "Depósitos por tipo de cuenta a pesos constantes", [
            ("bcra:22", "Cuentas corrientes"), ("bcra:23", "Cajas de ahorro"), ("bcra:24", "Plazo fijo e inversiones")],
            op="real", anios=8),
        panel("linea", "Depósitos en dólares (total de sectores)", [("bcra:1414", "Depósitos en USD")], anios=10),
        panel("linea", "Tasas de plazo fijo (TNA)", [
            ("bcra:1189", "En pesos"), ("bcra:1190", "En pesos, personas humanas"), ("bcra:1227", "UVA"),
            ("bcra:1193", "En dólares")], anios=3),
    ],
    ("monetaria", "expectativas"): [
        panel("linea", "Inflación esperada (REM) vs. inflación observada", [
            (MONETARIAS["rem_inflacion"], "Esperada próximos 12 meses (REM)"), (IPC_VIA, "Observada últimos 12 meses (IPC)")],
            anios=5, nota="Mediana del Relevamiento de Expectativas de Mercado del BCRA. El resto del REM (tipo de cambio, "
                          "tasas, PBI) no está integrado: ver indicadores faltantes."),
        panel("linea", "Tasa real esperada (ex ante)", [
            {"id": "bcra:45", "etiqueta": "TAMAR", "op": "fisher", "id2": MONETARIAS["rem_inflacion"]}], anios=5,
            nota="((1 + TAMAR TEA) / (1 + inflación esperada del REM) − 1) × 100."),
    ],
    ("monetaria", "judiciales"): [
        panel("linea", "Tasas de uso judicial: rendimiento de los últimos 12 meses", [
            {"id": "bcra:43", "etiqueta": "Tasa pasiva (Com. P 14.290)", "op": "tasa12"},
            {"id": "bcra:1197", "etiqueta": "Intereses moratorios (CCC art. 768 c)", "op": "tasa12"},
            {"id": "bcra:1198", "etiqueta": "Tasa pasiva Ley 27.802", "op": "tasa12"}], anios=5,
            nota="El BCRA publica estas tasas como porcentaje acumulado compuesto desde 1991/1993; el rendimiento de 12 "
                 "meses es (100 + A_t) / (100 + A_hace un año) − 1."),
        panel("multiples", "Tasas de uso judicial: porcentaje acumulado", [
            ("bcra:43", "Tasa pasiva (Com. P 14.290), desde 1991"), ("bcra:1197", "Intereses moratorios, desde 1993"),
            ("bcra:1198", "Tasa pasiva Ley 27.802, desde 1993")], anios=5,
            nota="Valores tal como los publica el BCRA: para calcular intereses entre dos fechas se usa el cociente "
                 "(100 + A_final) / (100 + A_inicial)."),
        panel("multiples", "Índices de ajuste", [
            (MONETARIAS["cer"], "CER"), ("bcra:31", "UVA"), ("bcra:32", "UVI"), ("bcra:40", "ICL (alquileres)")], anios=5),
        panel("linea", "Índices de ajuste vs. inflación: variación interanual", [
            {"id": MONETARIAS["cer"], "etiqueta": "CER", "op": "ia"}, {"id": "bcra:31", "etiqueta": "UVA", "op": "ia"},
            {"id": "bcra:40", "etiqueta": "ICL", "op": "ia"}, (IPC_VIA, "IPC")], anios=5,
            nota="CER y UVA siguen al IPC con rezago; el ICL combina inflación y salarios."),
    ],
})
