"""
Catálogo extensible de cadenas productivas del Observatorio de Economías Regionales.

Para sumar una cadena alcanza con agregar una entrada a CADENAS. Los tableros se arman solos con lo que la cadena
declara (portal/observatorio.py); las cadenas piloto agregan paneles propios en PANELES_PILOTO.

Campos:
  id, nombre, categoria          identificación (categoria: agricola, agroindustrial, pecuaria, pesquera, forestal, extractiva)
  cobertura                      "buena", "parcial" o "sin_fuente" (docs/OBSERVATORIO_REGIONAL_COBERTURA.md, § 3)
  mecon                          [(archivo del MECON sin extensión, regex sobre el producto o None)]
  produccion_principal           (variable MECON, etiqueta): la variable de volumen que resume la cadena
  cultivos                       nombres de cultivo de las estimaciones agrícolas de Agricultura
  ciiu                           [(rama OEDE, etiqueta, exacta)]: exacta=False si la rama mezcla varias cadenas
  rubros                         rubros INDEC de la base de exportaciones por provincia de origen
  rubros_exactos                 False si los rubros incluyen productos de otras cadenas
  provincias                     códigos INDEC de las provincias productoras principales
  mercado_central                especies del Mercado Central de Buenos Aires (precios mayoristas), en el orden en que
                                 se muestran; la primera es la principal
  limitaciones                   textos que se muestran en la ficha; no se ocultan vacíos de información
"""

from __future__ import annotations

MEZCLA_114 = "La rama 114 del OEDE (cultivos industriales) agrupa tabaco, yerba mate, té, caña de azúcar, algodón y otros: " \
             "su empleo no es atribuible a una sola cadena."
MEZCLA_113 = "La rama 113 del OEDE agrupa todos los cultivos de frutas y nueces."
MEZCLA_121 = "La rama 121 del OEDE (cría de ganado) agrupa bovinos, ovinos, porcinos y tambos."
MEZCLA_1511 = "La rama 1511 del OEDE (frigoríficos) agrupa carne bovina, porcina, aviar y de otras especies."
CITRICOS_EXPO = "El rubro de exportación 105C agrupa todos los cítricos frescos (limón, naranja, mandarina y pomelo)."

CADENAS: list[dict] = [
    # ---------------------------------------------------------------- pilotos
    {
        "id": "tabaco", "nombre": "Tabaco", "categoria": "agroindustrial", "piloto": True, "cobertura": "buena",
        "descripcion": "Producción primaria por tipo (Virginia, Burley y criollos), acopio, Fondo Especial del Tabaco, "
                       "industria del cigarrillo y exportaciones.",
        "mecon": [("tabaco", None)], "produccion_principal": (914, "Producción de tabaco (acopio)"),
        "cultivos": [], "ciiu": [("1600", "Elaboración de productos de tabaco", True),
                                 ("114", "Cultivos industriales (incluye tabaco)", False)],
        "rubros": ["108A", "108Z"], "rubros_exactos": True,
        "provincias": ["38", "66", "54", "90", "18", "10", "22"],
        "limitaciones": [
            "La producción publicada coincide con los kilos acopiados: mide el tabaco comprado por los acopiadores, no la cosecha total.",
            "El precio de acopio es implícito (valor del acopio / kg acopiados), en pesos corrientes; no es un precio de referencia.",
            MEZCLA_114,
            "No hay series oficiales de costos de producción ni de márgenes: no se calcula rentabilidad.",
        ],
    },
    {
        "id": "yerba_mate", "nombre": "Yerba mate", "categoria": "agroindustrial", "piloto": True, "cobertura": "buena",
        "descripcion": "Superficie y producción por departamento, flujo mensual de la cadena (hoja verde, canchada, salida de "
                       "molino), precios y exportaciones.",
        "mecon": [("yerba-mate", None)], "produccion_principal": (245, "Ingreso de hoja verde a secaderos"),
        "cultivos": ["yerba mate"],
        "ciiu": [("114", "Cultivos industriales (incluye yerba mate)", False),
                 ("1549", "Elaboración de productos alimenticios n.c.p. (incluye molienda de yerba)", False)],
        "rubros": ["206B"], "rubros_exactos": True, "provincias": ["54", "18"],
        "limitaciones": [
            "El precio oficial de la hoja verde y de la canchada termina en marzo de 2024, cuando el INYM dejó de fijarlo. "
            "No hay una serie oficial que lo reemplace.",
            "La cantidad de productores solo se publica en PDF o en el mapa del INYM; no está integrada.",
            MEZCLA_114,
        ],
    },
    {
        "id": "vitivinicultura", "nombre": "Vitivinicultura", "categoria": "agroindustrial", "piloto": True,
        "cobertura": "buena",
        "descripcion": "Viñedos, cosecha de uva, elaboración de vino y mosto, mercado interno, exportaciones mensuales por "
                       "provincia y precios de traslado.",
        "mecon": [("vitivinicultura", None)], "produccion_principal": (156, "Elaboración de vino"),
        "cultivos": [], "ciiu": [("1552", "Elaboración de vinos", True)],
        "rubros": ["211A"], "rubros_exactos": True, "provincias": ["50", "70", "46", "66", "10", "58", "62"],
        "limitaciones": [
            "El precio de traslado es una referencia mayorista de la Bolsa de Comercio de Mendoza (vino a granel), no el precio al productor de uva.",
            "Las existencias publicadas terminan en mayo de 2024.",
            "El empleo primario de la vid no tiene una rama propia en el OEDE.",
        ],
        "mercado_central": ['UVA'],
    },
    # ---------------------------------------------------------------- agroindustriales y agrícolas
    {
        "id": "te", "nombre": "Té", "categoria": "agroindustrial", "cobertura": "parcial",
        "descripcion": "Superficie y producción de té en Misiones y Corrientes, precios y exportaciones.",
        "mecon": [("te", None)], "cultivos": ["té"],
        "ciiu": [("114", "Cultivos industriales (incluye té)", False)], "rubros": ["206A"], "rubros_exactos": True,
        "provincias": ["54", "18"],
        "limitaciones": ["El precio del brote verde termina en 2020.", MEZCLA_114],
    },
    {
        "id": "azucar", "nombre": "Azúcar", "categoria": "agroindustrial", "cobertura": "buena",
        "descripcion": "Producción de azúcar por ingenio, caña molida, precios y exportaciones.",
        "mecon": [("azucar", None)], "cultivos": ["caña de azúcar"],
        "ciiu": [("1542", "Elaboración de azúcar", True), ("114", "Cultivos industriales (incluye caña)", False)],
        "rubros": ["209A"], "rubros_exactos": False, "provincias": ["90", "38", "66", "82", "54"],
        "limitaciones": ["Las estimaciones de caña de azúcar de Agricultura terminan en la campaña 2004/05.",
                         "El rubro 209A es azúcar de caña en bruto; el azúcar refinado queda en 'resto de azúcar y confitería'."],
    },
    {
        "id": "limon", "nombre": "Limón", "categoria": "agricola", "cobertura": "buena",
        "descripcion": "Producción por provincia, industrialización y exportaciones de limón.",
        "mecon": [("limon", None)], "cultivos": ["limón"],
        "ciiu": [("113", "Cultivo de frutas (incluye limón)", False)], "rubros": ["105C"], "rubros_exactos": False,
        "provincias": ["90", "66", "38", "18", "30"],
        "limitaciones": ["Las estimaciones de Agricultura terminan en 1996/97; la serie vigente es la de Federcitrus y la EEAOC.",
                         CITRICOS_EXPO, MEZCLA_113],
        "mercado_central": ['LIMON'],
    },
    {
        "id": "citricos_dulces", "nombre": "Cítricos dulces", "categoria": "agricola", "cobertura": "buena",
        "descripcion": "Naranja, mandarina y pomelo: producción por provincia y destino.",
        "mecon": [("fruticola-citricos-dulces", None)], "cultivos": ["naranja", "mandarina", "pomelo"],
        "ciiu": [("113", "Cultivo de frutas (incluye cítricos)", False)], "rubros": ["105C"], "rubros_exactos": False,
        "provincias": ["30", "18", "66", "38", "06"],
        "limitaciones": ["Las estimaciones de Agricultura terminan en 1996/97.", CITRICOS_EXPO, MEZCLA_113],
        "mercado_central": ['NARANJA', 'MANDARINA', 'POMELO'],
    },
    {
        "id": "legumbres", "nombre": "Porotos y legumbres", "categoria": "agricola", "cobertura": "buena",
        "descripcion": "Poroto, arveja, garbanzo y lenteja por departamento; exportaciones de legumbres.",
        "mecon": [("legumbres", None)], "cultivos": ["poroto total", "arveja", "garbanzo", "lenteja"],
        "ciiu": [("112", "Cultivo de hortalizas y legumbres", False)], "rubros": ["104C"], "rubros_exactos": True,
        "provincias": ["66", "38", "90", "86", "14", "06"],
        "limitaciones": ["Los precios internos publicados terminan en 2018."],
    },
    {
        "id": "horticultura", "nombre": "Horticultura", "categoria": "agricola", "cobertura": "parcial",
        "descripcion": "Hortalizas frescas: precios mayoristas diarios por procedencia en el Mercado Central de Buenos "
                       "Aires, empleo de la rama hortícola y exportaciones de ajo, cebolla y otras hortalizas.",
        "mecon": [], "cultivos": [],
        "ciiu": [("112", "Cultivo de hortalizas y legumbres", False)], "rubros": ["104A", "104B", "104Z"],
        "rubros_exactos": True, "provincias": ["06", "50", "18", "66", "86", "82"],
        "limitaciones": [
            "No hay una serie oficial estructurada de superficie y producción hortícola por provincia.",
            "La rama 112 del OEDE agrupa hortalizas, legumbres, flores y plantas ornamentales.",
            "Los precios del Mercado Central son de un solo mercado (el mayor del país) y en pesos corrientes; la página "
            "publica solo los meses recientes, así que la serie empieza en enero de 2026 y crece con cada descarga.",
        ],
        "mercado_central": ["TOMATE", "PAPA", "CEBOLLA", "LECHUGA", "ZANAHORIA", "ZAPALLO"],
    },
    {
        "id": "algodon", "nombre": "Algodón", "categoria": "agroindustrial", "cobertura": "buena",
        "descripcion": "Siembra y producción por departamento, desmotado, precios internacionales y exportaciones de fibra.",
        "mecon": [("algodonera-textil", None)], "cultivos": ["algodón"],
        "ciiu": [("114", "Cultivos industriales (incluye algodón)", False)], "rubros": ["110"], "rubros_exactos": True,
        "provincias": ["22", "86", "82", "34", "66"],
        "limitaciones": ["No hay precio interno al productor; solo el índice internacional.", MEZCLA_114],
    },
    {
        "id": "arroz", "nombre": "Arroz", "categoria": "agricola", "cobertura": "buena",
        "descripcion": "Siembra y producción por departamento, precio del arroz cáscara y exportaciones.",
        "mecon": [("arroz", None)], "cultivos": ["arroz"],
        "ciiu": [("111", "Cultivo de cereales y oleaginosas (incluye arroz)", False)], "rubros": ["106ZF"],
        "rubros_exactos": True, "provincias": ["18", "30", "82", "34", "22"], "limitaciones": [],
    },
    {
        "id": "olivicultura", "nombre": "Olivicultura", "categoria": "agroindustrial", "cobertura": "parcial",
        "descripcion": "Producción de aceite y aceitunas, superficie y exportaciones.",
        "mecon": [("olivicola", None)], "cultivos": [],
        "ciiu": [("1514", "Elaboración de aceites (incluye oliva)", False)], "rubros": ["208AD", "210A"],
        "rubros_exactos": True, "provincias": ["46", "10", "70", "50"],
        "limitaciones": ["La producción vigente es nacional (Consejo Oleícola Internacional); la superficie provincial es de 2020."],
        "mercado_central": ['ACEITUNA'],
    },
    {
        "id": "frutos_secos", "nombre": "Frutos secos", "categoria": "agricola", "cobertura": "sin_fuente",
        "descripcion": "Nuez, almendra, pecán y avellana.",
        "mecon": [], "cultivos": [], "ciiu": [("113", "Cultivo de frutas y nueces", False)],
        "rubros": ["205"], "rubros_exactos": False, "provincias": ["10", "46", "70", "50", "62"],
        "limitaciones": ["No hay series oficiales estructuradas de superficie, producción ni precios de frutos secos.",
                         "El rubro 205 'Frutas secas o procesadas' incluye frutas desecadas y otros procesados.", MEZCLA_113],
        "mercado_central": ['NUEZ', 'PECANA'],
    },
    {
        "id": "mani", "nombre": "Maní", "categoria": "agricola", "cobertura": "buena",
        "descripcion": "Siembra y producción por departamento, exportaciones de maní, aceite y subproductos.",
        "mecon": [("oleaginosa", r"(?i)\bman[ií]\b")], "cultivos": ["maní"],
        "ciiu": [("111", "Cultivo de cereales y oleaginosas (incluye maní)", False)], "rubros": ["107D", "208AC", "212AD"],
        "rubros_exactos": True, "provincias": ["14", "42", "74", "82"], "limitaciones": [],
    },
    {
        "id": "apicultura", "nombre": "Apicultura", "categoria": "pecuaria", "cobertura": "parcial",
        "descripcion": "Producción de miel, colmenas y exportaciones.",
        "mecon": [("apicola", None)], "cultivos": [],
        "ciiu": [("122", "Cría de animales n.c.p. (incluye apicultura)", False)], "rubros": ["103"], "rubros_exactos": True,
        "provincias": ["06", "30", "14", "82", "42"],
        "limitaciones": ["La producción es una estimación nacional (FAO e INTA).",
                         "Productores, apiarios y colmenas del RENAPA son un corte a marzo de 2026, no una serie."],
    },
    {
        "id": "fruticultura", "nombre": "Peras, manzanas y carozo", "categoria": "agricola", "cobertura": "buena",
        "descripcion": "Superficie y producción de pera, manzana y frutas de carozo; exportaciones de fruta fresca.",
        "mecon": [("fruticola-manzana-y-pera", None), ("fruticola-fruta-de-carozo", None)], "cultivos": [],
        "ciiu": [("113", "Cultivo de frutas (incluye pomáceas)", False)], "rubros": ["105A", "105B", "105E", "210C"],
        "rubros_exactos": True, "provincias": ["62", "58", "50", "70"], "limitaciones": [MEZCLA_113],
        "mercado_central": ['MANZANA', 'PERA', 'DURAZNO', 'CIRUELA', 'CEREZA', 'DAMASCO', 'PELON'],
    },
    {
        "id": "forestal", "nombre": "Forestal y madera", "categoria": "forestal", "cobertura": "parcial",
        "descripcion": "Producción forestal, papel y muebles.",
        "mecon": [("forestal-papel-y-muebles", None)], "cultivos": [],
        "ciiu": [("201", "Silvicultura", True), ("2010", "Aserrado y cepillado de madera", True),
                 ("2101", "Pasta de madera, papel y cartón", True)],
        "rubros": ["306C", "306A"], "rubros_exactos": False, "provincias": ["54", "18", "30", "06"],
        "limitaciones": ["El listado de la Ley 25.080 no se integra: contiene datos personales y no informa montos.",
                         "La base de exportaciones por provincia no tiene un rubro de madera en bruto o aserrada."],
    },
    # ---------------------------------------------------------------- pecuarias y pesca
    {
        "id": "lecheria", "nombre": "Lechería", "categoria": "pecuaria", "cobertura": "buena",
        "descripcion": "Producción de leche, precio al productor, elaboración de productos lácteos y exportaciones.",
        "mecon": [("lactea", None)], "cultivos": [],
        "ciiu": [("1520", "Elaboración de productos lácteos", True), ("121", "Cría de ganado (incluye tambos)", False)],
        "rubros": ["203A", "203B", "203C", "203Z"], "rubros_exactos": True, "provincias": ["82", "14", "06", "30"],
        "limitaciones": ["Las existencias por departamento terminan en 2020.", MEZCLA_121],
    },
    {
        "id": "bovina", "nombre": "Ganadería bovina", "categoria": "pecuaria", "cobertura": "buena",
        "descripcion": "Faena y existencias por departamento, precios de hacienda y de la carne al consumidor, exportaciones.",
        "mecon": [("carnica-vacuna", None)], "cultivos": [],
        "ciiu": [("1511", "Frigoríficos (todas las carnes)", False), ("121", "Cría de ganado", False)],
        "rubros": ["201AA"], "rubros_exactos": True, "provincias": ["06", "14", "82", "30", "42"],
        "limitaciones": [MEZCLA_1511, MEZCLA_121],
    },
    {
        "id": "avicola", "nombre": "Avicultura", "categoria": "pecuaria", "cobertura": "buena",
        "descripcion": "Producción de carne aviar y huevos, precios mayoristas y al consumidor, costo de producción del pollo.",
        "mecon": [("carnica-aviar", None)], "cultivos": [],
        "ciiu": [("1511", "Frigoríficos (todas las carnes)", False), ("122", "Cría de animales n.c.p.", False)],
        "rubros": ["201AE"], "rubros_exactos": True, "provincias": ["30", "06", "14", "82"],
        "limitaciones": [MEZCLA_1511, "El índice de costo del pollo parrillero (Agricultura) cubre Buenos Aires y Entre Ríos; "
                                      "todavía no está integrado en el tablero."],
    },
    {
        "id": "porcina", "nombre": "Porcinos", "categoria": "pecuaria", "cobertura": "buena",
        "descripcion": "Faena y existencias, precio del capón y del corte al consumidor.",
        "mecon": [("carnica-porcina", None)], "cultivos": [],
        "ciiu": [("1511", "Frigoríficos (todas las carnes)", False), ("122", "Cría de animales n.c.p.", False)],
        "rubros": ["201AC"], "rubros_exactos": True, "provincias": ["06", "14", "82", "30"],
        "limitaciones": [MEZCLA_1511],
    },
    {
        "id": "pesca", "nombre": "Pesca", "categoria": "pesquera", "cobertura": "buena",
        "descripcion": "Desembarques por puerto y especie, procesamiento y exportaciones de productos del mar.",
        "mecon": [("pesca-y-puertos-pesqueros", None)], "cultivos": [],
        "ciiu": [("501", "Pesca y recolección de productos marinos", True), ("1512", "Elaboración de pescado", True)],
        "rubros": ["102A", "102B", "202AA", "202AZ", "202B", "202C"], "rubros_exactos": True,
        "provincias": ["26", "06", "78", "94", "62"], "limitaciones": [],
    },
    {
        "id": "ovinos", "nombre": "Lana y ovinos", "categoria": "pecuaria", "cobertura": "buena",
        "descripcion": "Existencias, producción y precios de lana por finura; exportaciones de lana y carne ovina.",
        "mecon": [("ovinos-lana-y-carne", None)], "cultivos": [],
        "ciiu": [("121", "Cría de ganado (incluye ovinos)", False)], "rubros": ["109", "215", "201AB"],
        "rubros_exactos": True, "provincias": ["26", "78", "62", "94", "06"], "limitaciones": [MEZCLA_121],
    },
    # ---------------------------------------------------------------- extractivas
    {
        "id": "mineria", "nombre": "Minería", "categoria": "extractiva", "cobertura": "parcial",
        "descripcion": "Exportaciones de minerales y metales por provincia, empleo minero y precios internacionales.",
        "mecon": [("mineria-metalifera-y-rocas-de-aplicacion", None)], "cultivos": [],
        "ciiu": [("1320", "Extracción de minerales metalíferos no ferrosos", True), ("1429", "Explotación de minas y canteras n.c.p. (incluye litio)", False)],
        "rubros": ["111A", "111BA", "111BZ", "111Z", "310A"], "rubros_exactos": True,
        "provincias": ["70", "78", "10", "66", "38"],
        "limitaciones": ["MECON publica precios internacionales; la producción por yacimiento (SIACAM) no está relevada."],
    },
    {
        "id": "hidrocarburos", "nombre": "Petróleo y gas", "categoria": "extractiva", "cobertura": "buena",
        "descripcion": "Producción de petróleo y gas por provincia, precios y exportaciones de combustibles.",
        "mecon": [("hidrocarburos", None)], "cultivos": [],
        "ciiu": [("1110", "Extracción de petróleo y gas", True), ("1120", "Servicios petroleros", True), ("2320", "Refinación de petróleo", True)],
        "rubros": ["401", "402A", "402B", "402Z", "404A"], "rubros_exactos": True,
        "provincias": ["58", "26", "50", "78", "62"], "limitaciones": [],
    },
]

POR_ID = {c["id"]: c for c in CADENAS}

COBERTURA = {"buena": "Cobertura buena", "parcial": "Cobertura parcial", "sin_fuente": "Sin fuente estructurada"}
CATEGORIAS = {"agroindustrial": "Agroindustrial", "agricola": "Agrícola", "pecuaria": "Pecuaria", "pesquera": "Pesquera",
              "forestal": "Forestal", "extractiva": "Extractiva"}
