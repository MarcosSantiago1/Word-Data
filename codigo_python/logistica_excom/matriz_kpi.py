"""
MATRIZ MAESTRA DE LOS 30 KPI LOGÍSTICOS, ADUANEROS Y MULTIMODALES (fuente única de verdad).

Proyecto "Country Logistics, Trade & Supply Chain Intelligence" (diciembre 2026). De acá salen:
  - VARIABLES_DESCARGA: lo que baja extraer_logistica_excom.py (fuente, código, filtro, columna).
  - EXISTENTES / OTROS_HILOS / DERIVADAS: variables que el KPI usa y ya están en el proyecto, las que bajan
    otros pasos (macroeconomía, desarrollo urbano) y las que calcula la vista v_pais_logistica del master.
  - KPIS: la ficha condensada de cada KPI (A conceptualización, B métricas, C interpretación, D gobernanza
    EXCOM, E evolución, F fuentes, temporalidad, vacíos).
  - MARCO: marco metodológico (tipos de dato, planos normativo/operativo/estructural, normalización,
    scoring 0-100, pares, sensibilidad, faltantes, contradicciones, análisis sistémico).
  - escribir_matriz(): MATRIZ_MAESTRA_30_KPI.md, matriz_maestra_30_kpi.csv/.xlsx y variables_kpi.csv
    (con la cobertura real de cada variable y su distribución mundial en el año de referencia).

Convenciones de cada variable:
  sentido  +1 = más es mejor, -1 = más es peor, 0 = depende (escala o contexto; se explica en la ficha)
  plano    estructural (dotación física: km, puertos, aeropuertos, flota), normativo (reglas y trámites
           formales, de iure: documentos, horas de cumplimiento del caso estándar), operativo (lo que pasa de
           verdad, de facto: volúmenes, demoras, robos, huelgas, emisiones, percepción de operadores)
  tipo     observado (estadística oficial de volumen o stock), telemetria (estimación de la OCDE a partir de
           posiciones AIS de buques o de vuelos), encuesta_empresas (Enterprise Surveys del Banco Mundial:
           lo que informan las firmas), percepcion (encuesta a operadores logísticos: LPI), caso_estandarizado
           (Doing Business: un embarque hipotético fijo medido por expertos), inventario (conteo de nodos del
           CIA World Factbook)
"""

from pathlib import Path

import pandas as pd

DIMENSIONES = {
    1: "Infraestructura portuaria y transporte marítimo",
    2: "Infraestructura aeroportuaria y carga aérea",
    3: "Transporte terrestre, corredores y multimodalidad",
    4: "Aduanas, EXCOM y facilitación del comercio",
    5: "Tiempos, confiabilidad y costos operativos logísticos",
    6: "Almacenamiento, distribución y última milla",
    7: "Seguridad de la carga y resiliencia operativa",
    8: "Geopolítica de rutas y exposición externa",
    9: "Digitalización, datos y visibilidad de cadena",
    10: "Sostenibilidad, energía y logística inversa",
}
DIMENSION_KPI = {k: (k - 1) // 3 + 1 for k in range(1, 31)}  # tres KPI por dimensión, en orden
MODO_KPI = {1: "marítimo", 2: "marítimo", 3: "marítimo", 4: "aéreo", 5: "aéreo", 6: "aéreo",
            7: "terrestre", 8: "multimodal", 9: "terrestre"}  # el resto es transversal

TIPOS_DATO = {
    "observado": "estadística oficial de volumen, stock o actividad (UNCTAD, OACI, UIC, ITF vía BM/OCDE)",
    "telemetria": "estimación de la OCDE con posiciones AIS de buques o registros de vuelos (no la informa el país)",
    "encuesta_empresas": "lo informan las firmas en las Enterprise Surveys del Banco Mundial (muestra por país)",
    "percepcion": "encuesta a operadores logísticos y transitarios sobre sus socios (LPI del Banco Mundial)",
    "caso_estandarizado": "embarque hipotético fijo medido por expertos locales (Doing Business, 2014-2019)",
    "inventario": "conteo de nodos o flota en el CIA World Factbook (foto 22-01-2026, con el año de cada dato)",
    "declaracion_oficial": "lo que el gobierno declara o notifica y validan organismos internacionales (Encuesta "
                           "ONU de facilitación del comercio; notificaciones del AFC a la OMC): plano de iure",
}
PLANOS = {
    "estructural": "dotación física: red, nodos, flota (cambia en años)",
    "normativo": "reglas y trámites formales, de iure: documentos, horas del caso estándar, licencias",
    "operativo": "desempeño real, de facto: volúmenes, demoras, pérdidas, huelgas, emisiones, percepción",
}


def _v(kpi, columna, fuente, codigo, tabla, unidad, sentido, tipo, plano, descripcion, filtro=None, escala=None,
       fuente_bm=None):
    return {"kpi": kpi if isinstance(kpi, list) else [kpi], "columna": columna, "fuente": fuente,
            "codigo": codigo, "tabla": tabla, "unidad": unidad, "sentido": sentido, "tipo": tipo,
            "plano": plano, "descripcion": descripcion, "filtro": filtro or {}, "escala": escala,
            "fuente_bm": fuente_bm}


def _bm(kpi, columna, codigo, tabla, unidad, sentido, tipo, plano, descripcion, fuente_bm=2, escala=None):
    """Banco Mundial; fuente_bm: 2 WDI, 1 Doing Business, 13 Enterprise Surveys, 66 LPI."""
    return _v(kpi, columna, "BM", codigo, tabla, unidad, sentido, tipo, plano, descripcion, escala=escala,
              fuente_bm=fuente_bm)


def _ocde(kpi, columna, flujo, filtro, tabla, unidad, sentido, tipo, plano, descripcion, escala=None):
    return _v(kpi, columna, "OCDE", flujo, tabla, unidad, sentido, tipo, plano, descripcion, filtro, escala)


DB = "Doing Business 2016-2020 (caso estándar: exportar el producto de ventaja comparativa a su socio principal)"
DB_VIEJO = "Doing Business 2006-2015 (contenedor de 20 pies con carga seca, por el puerto principal)"
ES = "Enterprise Surveys"
PORT = "OECD.SDD.NAD.SEEA,DSD_MARITIME_TRANSPORT@DF_MARITIME_TRANSPORT"
AIRE = "OECD.SDD.NAD.SEEA,DSD_AIR_TRANSPORT@DF_AIR_TRANSPORT"
FLETE = "OECD.ITF,DSD_TRENDS@DF_TRENDSFREIGHT"
CONT = "OECD.ITF,DSD_TRENDS@DF_TRENDSCONT"
INFR = "OECD.ITF,DSD_TRENDS@DF_TRENDSINFR"
INV = "OECD.ITF,DSD_INFRINV@DF_INFRINV"
RAEE = "OECD.ENV.EPI,DSD_EWASTE@DF_EWASTE"
MUNW = "OECD.ENV.EPI,DSD_MUNW@DF_MUNW"

# ---------------------------------------------------------------------------
# Variables que se bajan (Banco Mundial, OCDE/ITF, OIT, CIA World Factbook local)
# ---------------------------------------------------------------------------
VARIABLES_DESCARGA = [
    # ===== LPI (Banco Mundial, fuente 66): ediciones 2007, 2010, 2012, 2014, 2016, 2018 y 2023 (el WDI,
    # fuente 2, rotula la de 2023 como 2022; la fuente 66 la deja en 2023). Intervalos solo 2010-2018 =====
    _bm([13, 5], "lpi_general_1a5", "LP.LPI.OVRL.XQ", "lpi", "puntaje 1-5", +1, "percepcion", "operativo",
        "LPI internacional, puntaje general (promedio ponderado de los 6 componentes)", 66),
    _bm([13], "lpi_general_lim_inf", "LP.LPI.OVRL.XQ.LB", "lpi", "puntaje 1-5", +1, "percepcion", "operativo",
        "LPI general, límite inferior del intervalo de confianza al 80 %", 66),
    _bm([13], "lpi_general_lim_sup", "LP.LPI.OVRL.XQ.UB", "lpi", "puntaje 1-5", +1, "percepcion", "operativo",
        "LPI general, límite superior del intervalo de confianza al 80 %", 66),
    _bm([13], "lpi_general_puesto", "LP.LPI.OVRL.RK", "lpi", "puesto (1 = mejor)", -1, "percepcion", "operativo",
        "LPI general, puesto en el ranking de la edición", 66),
    _bm([10, 5], "lpi_aduanas_1a5", "LP.LPI.CUST.XQ", "lpi", "puntaje 1-5", +1, "percepcion", "operativo",
        "LPI: eficiencia del despacho (velocidad, simplicidad y previsibilidad de aduana y agencias de frontera)", 66),
    _bm([1, 4, 7], "lpi_infraestructura_1a5", "LP.LPI.INFR.XQ", "lpi", "puntaje 1-5", +1, "percepcion",
        "operativo", "LPI: calidad de la infraestructura de comercio y transporte (puertos, rutas, ferrocarril, TIC)",
        66),
    _bm([14], "lpi_envios_internacionales_1a5", "LP.LPI.ITRN.XQ", "lpi", "puntaje 1-5", +1, "percepcion",
        "operativo", "LPI: facilidad para contratar envíos internacionales a precios competitivos", 66),
    _bm([8, 16], "lpi_competencia_logistica_1a5", "LP.LPI.LOGS.XQ", "lpi", "puntaje 1-5", +1, "percepcion",
        "operativo", "LPI: competencia y calidad de los servicios logísticos (operadores, agentes, transportistas)",
        66),
    _bm([25, 27], "lpi_rastreo_1a5", "LP.LPI.TRAC.XQ", "lpi", "puntaje 1-5", +1, "percepcion", "operativo",
        "LPI: capacidad de seguimiento y rastreo de los envíos", 66),
    _bm([13], "lpi_puntualidad_1a5", "LP.LPI.TIME.XQ", "lpi", "puntaje 1-5", +1, "percepcion", "operativo",
        "LPI: frecuencia con que los envíos llegan en el plazo programado o esperado", 66),
    _bm([13], "lead_time_export_mediana_dias", "LP.EXP.DURS.MD", "lpi", "días", -1, "percepcion", "operativo",
        "LPI (2007-2018): lead time de exportación, caso mediano, puerto o aeropuerto de embarque (días)"),
    _bm([13, 15], "lead_time_import_mediana_dias", "LP.IMP.DURS.MD", "lpi", "días", -1, "percepcion", "operativo",
        "LPI (2007-2018): lead time de importación, caso mediano, del puerto al depósito del consignatario"),

    # ===== Aduanas y frontera (Doing Business, fuente 1; Enterprise Surveys, fuente 13) =====
    _bm([9, 10], "db_tiempo_export_frontera_h", "TRD.ACRS.BRDR.EXPT.BRDR.COMP.HR.DB1619", "aduanas", "horas", -1,
        "caso_estandarizado", "normativo", f"Tiempo de cumplimiento fronterizo al exportar (aduana, inspecciones, "
                                          f"manipuleo en puerto o frontera). {DB}", 1),
    _bm([9, 10], "db_tiempo_import_frontera_h", "TRD.ACRS.BRDR.IMP.BRDR.COMP.HR.DB1619", "aduanas", "horas", -1,
        "caso_estandarizado", "normativo", f"Tiempo de cumplimiento fronterizo al importar. {DB}", 1),
    _bm([10, 11, 27], "db_tiempo_export_documental_h", "TRD.ACRS.BRDR.DOC.COMP.HR.DB1619", "aduanas", "horas", -1,
        "caso_estandarizado", "normativo", f"Tiempo de cumplimiento documental al exportar (obtener, preparar y "
                                          f"presentar documentos). {DB}", 1),
    _bm([10, 11, 27], "db_tiempo_import_documental_h", "TRD.ACRS.BRDR.IMP.DOC.COMP.HR.DB1619", "aduanas", "horas", -1,
        "caso_estandarizado", "normativo", f"Tiempo de cumplimiento documental al importar. {DB}", 1),
    _bm([14], "db_costo_export_frontera_usd", "TRD.ACRS.BRDR.EXPT.COST.BRDR.COMP.CD.DB1619", "aduanas", "USD", -1,
        "caso_estandarizado", "normativo", f"Costo de cumplimiento fronterizo al exportar (sin aranceles ni "
                                          f"flete). {DB}", 1),
    _bm([14], "db_costo_import_frontera_usd", "TRD.ACRS.BRDR.IMP.COST.BRDR.COMP.CD.DB1619", "aduanas", "USD", -1,
        "caso_estandarizado", "normativo", f"Costo de cumplimiento fronterizo al importar. {DB}", 1),
    _bm([14, 11], "db_costo_export_documental_usd", "TRD.ACRS.BRDR.EXPT.COST.DOC.COMP.CD.DB1619", "aduanas",
        "USD", -1, "caso_estandarizado", "normativo", f"Costo de cumplimiento documental al exportar. {DB}", 1),
    _bm([14, 11], "db_costo_import_documental_usd", "TRD.ACRS.BRDR.IMP.COST.DOC.COMP.CD.DB1619", "aduanas",
        "USD", -1, "caso_estandarizado", "normativo", f"Costo de cumplimiento documental al importar. {DB}", 1),
    _bm([10, 12], "db_puntaje_comercio_transfronterizo", "TRD.ACRS.BRDR.DB1619.DFRN", "aduanas", "puntaje 0-100",
        +1, "caso_estandarizado", "normativo", f"Puntaje de comercio transfronterizo (distancia a la frontera de "
                                              f"mejor práctica). {DB}", 1),
    _bm([11, 12], "db_documentos_export_n", "TRD.ACRS.BRDR.DOCS.EXPT.NO.DB0615", "aduanas", "documentos", -1,
        "caso_estandarizado", "normativo", f"Documentos exigidos para exportar. {DB_VIEJO}", 1),
    _bm([11, 12], "db_documentos_import_n", "TRD.ACRS.BRDR.DOCS.IMP.NO.DB0615", "aduanas", "documentos", -1,
        "caso_estandarizado", "normativo", f"Documentos exigidos para importar. {DB_VIEJO}", 1),
    _bm([13], "db_tiempo_export_dias_2006_2015", "TRD.ACRS.BRDR.EXPT.DURS.DY.DB0615", "aduanas", "días", -1,
        "caso_estandarizado", "normativo", f"Tiempo total para exportar, incluido el transporte interno. {DB_VIEJO}",
        1),
    _bm([13], "db_tiempo_import_dias_2006_2015", "TRD.ACRS.BRDR.IMP.DURS.DY.DB0615", "aduanas", "días", -1,
        "caso_estandarizado", "normativo", f"Tiempo total para importar, incluido el transporte interno. {DB_VIEJO}",
        1),
    _bm([14], "db_costo_export_contenedor_usd_2006_2015", "TRD.ACRS.BRDR.EXPT.COST.CD.DB0615", "aduanas",
        "USD por contenedor (deflactado)", -1, "caso_estandarizado", "normativo",
        f"Costo de exportar un contenedor, incluido el transporte interno. {DB_VIEJO}", 1),
    _bm([14], "db_costo_import_contenedor_usd_2006_2015", "TRD.ACRS.BRDR.IMP.COST.CD.DB0615", "aduanas",
        "USD por contenedor (deflactado)", -1, "caso_estandarizado", "normativo",
        f"Costo de importar un contenedor, incluido el transporte interno. {DB_VIEJO}", 1),
    _bm([10, 13], "empresas_dias_despacho_export", "IC.FRM.TRD.TR1", "aduanas", "días", -1, "encuesta_empresas",
        "operativo", f"Días promedio para despachar en aduana las exportaciones directas ({ES})", 13),
    _bm([10, 13, 15], "empresas_dias_despacho_import", "IC.FRM.TRD.TR2", "aduanas", "días", -1, "encuesta_empresas",
        "operativo", f"Días promedio para despachar en aduana las importaciones ({ES})", 13),
    _bm([12], "empresas_dias_licencia_import", "IC.FRM.REG.BUS1", "aduanas", "días", -1, "encuesta_empresas",
        "operativo", f"Días para obtener una licencia de importación ({ES})", 13),
    _bm([12], "empresas_aduana_obstaculo_grave_pct", "IC.FRM.TRD.TR9", "aduanas", "% de empresas", -1,
        "encuesta_empresas", "operativo", f"Empresas que señalan aduanas y regulación comercial como obstáculo "
                                         f"grave ({ES})", 13),
    _bm([12], "empresas_aduana_mayor_obstaculo_pct", "IC.FRM.OBS.OBST7", "aduanas", "% de empresas", -1,
        "encuesta_empresas", "operativo", f"Empresas que eligen aduanas y regulación comercial como su mayor "
                                         f"obstáculo ({ES})", 13),
    _bm([12, 26], "empresas_regalo_licencia_import_pct", "IC.FRM.CORR.CORR9", "aduanas", "% de empresas", -1,
        "encuesta_empresas", "operativo", f"Empresas a las que se les pidió un regalo o pago informal para obtener "
                                         f"una licencia de importación ({ES})", 13),

    # ===== Marítimo y puertos =====
    _bm([1, 22, 24], "conectividad_maritima_lsci", "IS.SHP.GCNW.XQ", "maritimo", "índice (máximo 2004 = 100)", +1,
        "observado", "operativo", "Índice de conectividad de transporte marítimo de línea (UNCTAD LSCI: buques, "
                                 "capacidad, servicios, navieras, buque más grande) en la serie del BM"),
    _bm([1, 2], "trafico_contenedores_teu", "IS.SHP.GOOD.TU", "maritimo", "TEU", 0, "observado", "operativo",
        "Tráfico portuario de contenedores (TEU, incluye transbordo y vacíos), UNCTAD vía Banco Mundial"),
    _ocde([1, 2], "itf_contenedores_maritimos_teu", CONT, {"TRANSPORT_MODE": "MAR", "UNIT_MEASURE": "TEU"},
          "maritimo", "TEU", 0, "observado", "operativo", "Contenedores movidos por vía marítima (ITF/OCDE)"),
    _ocde([1], "itf_contenedores_maritimos_miles_t", CONT, {"TRANSPORT_MODE": "MAR", "UNIT_MEASURE": "T"},
          "maritimo", "miles de toneladas", 0, "observado", "operativo",
          "Peso de la carga contenerizada movida por vía marítima (ITF/OCDE)"),
    _ocde([3], "itf_cabotaje_millones_tkm", FLETE, {"TRANSPORT_MODE": "COASTAL"}, "maritimo",
          "millones de t-km", 0, "observado", "operativo", "Cabotaje marítimo nacional (ITF/OCDE)"),
    _ocde([1, 3], "co2_buques_salida_internacional_t", PORT,
          {"FREQ": "A", "METHODOLOGY": "EMISSIONS_POD", "VESSEL_EMISSIONS_SOURCE": "TER_INT", "VESSEL": "ALL_VESSELS"},
          "maritimo", "t de CO2", 0, "telemetria", "operativo",
          "CO2 de los viajes internacionales que zarpan del país (todos los buques), estimado con AIS: mide "
          "actividad marítima de salida y su huella"),
    _ocde([3, 28], "co2_navegacion_nacional_t", PORT,
          {"FREQ": "A", "METHODOLOGY": "EMISSIONS_POD", "VESSEL_EMISSIONS_SOURCE": "TER_DOM", "VESSEL": "ALL_VESSELS"},
          "maritimo", "t de CO2", 0, "telemetria", "operativo",
          "CO2 de viajes nacionales (cabotaje, fluvial-marítimo, servicios) en aguas del país (AIS)"),
    _ocde([22], "co2_buques_salida_operadores_extranjeros_t", PORT,
          {"FREQ": "A", "METHODOLOGY": "_Z", "VESSEL_EMISSIONS_SOURCE": "NRES_INT_FROM", "VESSEL": "ALL_VESSELS"},
          "maritimo", "t de CO2", 0, "telemetria", "operativo",
          "CO2 de viajes internacionales que zarpan del país operados por no residentes (base de la dependencia "
          "de flota extranjera)"),
    _v([1, 3, 22], "puertos_total", "FACTBOOK", "Ports/total ports", "maritimo", "puertos", +1, "inventario",
       "estructural", "Puertos marítimos y fluviales informados (World Port Index vía CIA World Factbook)"),
    _v([1], "puertos_grandes_medianos", "FACTBOOK", "Ports/large+medium", "maritimo", "puertos", +1, "inventario",
       "estructural", "Puertos de tamaño grande y mediano (CIA World Factbook)"),
    _v([1, 29], "puertos_terminal_petrolera", "FACTBOOK", "Ports/ports with oil terminals", "maritimo", "puertos",
       0, "inventario", "estructural", "Puertos con terminal petrolera (CIA World Factbook)"),
    _v([3, 22], "flota_mercante_buques", "FACTBOOK", "Merchant marine/total", "maritimo", "buques", 0, "inventario",
       "estructural", "Flota mercante con bandera del país (buques de 1.000 GT o más; CIA World Factbook)"),
    _v([3, 22], "flota_mercante_portacontenedores", "FACTBOOK", "Merchant marine/by type:container ship",
       "maritimo", "buques", 0, "inventario", "estructural", "Portacontenedores con bandera del país (Factbook)"),

    # ===== Aéreo =====
    _bm([4], "carga_aerea_millones_tkm", "IS.AIR.GOOD.MT.K1", "aereo", "millones de t-km", 0, "observado",
        "operativo", "Carga aérea transportada por aerolíneas registradas en el país (OACI vía Banco Mundial)"),
    _bm([4, 6], "despegues_aerolineas_registradas", "IS.AIR.DPRT", "aereo", "despegues", 0, "observado",
        "operativo", "Despegues de aerolíneas registradas en el país, en todo el mundo (OACI vía Banco Mundial)"),
    _ocde([4], "co2_vuelos_carga_salida_internacional_t", AIRE,
          {"FREQ": "A", "POLLUTANT": "CO2", "METHODOLOGY": "EMISSIONS_UNFCCC", "EMISSIONS_SOURCE": "TER_INT",
           "FLIGHT_TYPE": "C"}, "aereo", "t de CO2", 0, "telemetria", "operativo",
          "CO2 de vuelos cargueros internacionales que despegan del país: proxy de capacidad carguera dedicada"),
    _ocde([4, 28], "co2_vuelos_salida_internacional_t", AIRE,
          {"FREQ": "A", "POLLUTANT": "CO2", "METHODOLOGY": "EMISSIONS_UNFCCC", "EMISSIONS_SOURCE": "TER_INT",
           "FLIGHT_TYPE": "_T"}, "aereo", "t de CO2", 0, "telemetria", "operativo",
          "CO2 de todos los vuelos internacionales que despegan del país (OCDE, base inventarios CMNUCC)"),
    _ocde([6, 28], "co2_vuelos_nacionales_t", AIRE,
          {"FREQ": "A", "POLLUTANT": "CO2", "METHODOLOGY": "EMISSIONS_UNFCCC", "EMISSIONS_SOURCE": "TER_DOM",
           "FLIGHT_TYPE": "_T"}, "aereo", "t de CO2", 0, "telemetria", "operativo",
          "CO2 de vuelos nacionales (OCDE, base inventarios CMNUCC)"),
    _ocde([22], "co2_vuelos_carga_salida_extranjeras_t", AIRE,
          {"FREQ": "A", "POLLUTANT": "CO2", "METHODOLOGY": "_Z", "EMISSIONS_SOURCE": "NRES_INT_FROM",
           "FLIGHT_TYPE": "C"}, "aereo", "t de CO2", 0, "telemetria", "operativo",
          "CO2 de vuelos cargueros internacionales que despegan del país operados por aerolíneas no residentes"),
    _v([4, 6], "aeropuertos_n", "FACTBOOK", "Airports", "aereo", "aeropuertos", +1, "inventario", "estructural",
       "Aeropuertos y aeródromos reconocibles desde el aire (CIA World Factbook)"),
    _v([6, 18], "helipuertos_n", "FACTBOOK", "Heliports", "aereo", "helipuertos", +1, "inventario", "estructural",
       "Helipuertos (CIA World Factbook)"),

    # ===== Terrestre, corredores y multimodalidad =====
    _bm([7], "red_ferroviaria_km", "IS.RRS.TOTL.KM", "terrestre", "km de ruta", +1, "observado", "estructural",
        "Longitud de la red ferroviaria (UIC vía Banco Mundial)"),
    _bm([7, 8], "carga_ferroviaria_millones_tkm", "IS.RRS.GOOD.MT.K6", "terrestre", "millones de t-km", 0,
        "observado", "operativo", "Carga transportada por ferrocarril (UIC vía Banco Mundial)"),
    _v([7], "red_ferroviaria_km_factbook", "FACTBOOK", "Railways/total", "terrestre", "km", +1, "inventario",
       "estructural", "Longitud de la red ferroviaria según el CIA World Factbook (cubre países sin dato UIC)"),
    _ocde([7], "itf_red_vial_km", INFR, {"TRANSPORT_MODE": "ROAD", "INFRASTRUCTURE_TYPE": "ROAD"}, "terrestre",
          "km", +1, "observado", "estructural", "Longitud de la red vial (ITF/OCDE)"),
    _ocde([7], "itf_autopistas_km", INFR, {"TRANSPORT_MODE": "ROAD", "INFRASTRUCTURE_TYPE": "MOTORWAYS"},
          "terrestre", "km", +1, "observado", "estructural", "Longitud de autopistas (ITF/OCDE)"),
    _ocde([7], "itf_vias_ferreas_km", INFR, {"TRANSPORT_MODE": "RAIL", "INFRASTRUCTURE_TYPE": "TRACKS"},
          "terrestre", "km", +1, "observado", "estructural", "Longitud de vías férreas (ITF/OCDE)"),
    _ocde([7, 28], "itf_vias_ferreas_electrificadas_km", INFR, {"TRANSPORT_MODE": "RAIL", "INFRASTRUCTURE_TYPE": "ELEC"},
          "terrestre", "km", +1, "observado", "estructural", "Longitud de vías férreas electrificadas (ITF/OCDE)"),
    _ocde([7, 29], "itf_vias_navegables_km", INFR, {"TRANSPORT_MODE": "IWW", "INFRASTRUCTURE_TYPE": "IWW"},
          "terrestre", "km", +1, "observado", "estructural", "Vías navegables interiores (ITF/OCDE)"),
    _ocde([8], "itf_carga_carretera_millones_tkm", FLETE, {"TRANSPORT_MODE": "ROAD"}, "terrestre",
          "millones de t-km", 0, "observado", "operativo", "Carga por carretera (ITF/OCDE)"),
    _ocde([8], "itf_carga_ferroviaria_millones_tkm", FLETE, {"TRANSPORT_MODE": "RAIL"}, "terrestre",
          "millones de t-km", 0, "observado", "operativo", "Carga por ferrocarril (ITF/OCDE)"),
    _ocde([8, 29], "itf_carga_fluvial_millones_tkm", FLETE, {"TRANSPORT_MODE": "IWW"}, "terrestre",
          "millones de t-km", 0, "observado", "operativo", "Carga por vías navegables interiores (ITF/OCDE)"),
    _ocde([8], "itf_carga_ductos_millones_tkm", FLETE, {"TRANSPORT_MODE": "PIPE"}, "terrestre",
          "millones de t-km", 0, "observado", "operativo", "Carga por ductos (ITF/OCDE)"),
    _ocde([8], "itf_carga_interior_millones_tkm", FLETE, {"TRANSPORT_MODE": "TOT_INL"}, "terrestre",
          "millones de t-km", 0, "observado", "operativo", "Carga interior total (carretera + ferrocarril + fluvial; "
                                                          "ITF/OCDE)"),
    _ocde([8], "itf_contenedores_ferroviarios_teu", CONT, {"TRANSPORT_MODE": "RAIL", "UNIT_MEASURE": "TEU"},
          "terrestre", "TEU", +1, "observado", "operativo", "Contenedores transportados por ferrocarril (ITF/OCDE)"),
    _ocde([7, 29], "itf_inversion_transporte_interior_eur", INV,
          {"MEASURE": "INV", "TRANSPORT_MODE": "TOT_INL", "PRICE_BASE": "V", "UNIT_MEASURE": "EUR"}, "terrestre",
          "euros corrientes", 0, "observado", "estructural",
          "Inversión en infraestructura de transporte interior (carretera, ferrocarril, fluvial; ITF/OCDE)"),
    _ocde([7, 29], "itf_inversion_vial_eur", INV,
          {"MEASURE": "INV", "TRANSPORT_MODE": "ROAD", "PRICE_BASE": "V", "UNIT_MEASURE": "EUR"}, "terrestre",
          "euros corrientes", 0, "observado", "estructural", "Inversión en infraestructura vial (ITF/OCDE)"),
    _ocde([7, 29], "itf_mantenimiento_vial_eur", INV,
          {"MEASURE": "MNT", "TRANSPORT_MODE": "ROAD", "PRICE_BASE": "V", "UNIT_MEASURE": "EUR"}, "terrestre",
          "euros corrientes", 0, "observado", "estructural", "Gasto de mantenimiento vial (ITF/OCDE)"),
    _ocde([7, 29], "itf_mantenimiento_ferroviario_eur", INV,
          {"MEASURE": "MNT", "TRANSPORT_MODE": "RAIL", "PRICE_BASE": "V", "UNIT_MEASURE": "EUR"}, "terrestre",
          "euros corrientes", 0, "observado", "estructural", "Gasto de mantenimiento ferroviario (ITF/OCDE)"),
    _ocde([7], "itf_inversion_ferroviaria_eur", INV,
          {"MEASURE": "INV", "TRANSPORT_MODE": "RAIL", "PRICE_BASE": "V", "UNIT_MEASURE": "EUR"}, "terrestre",
          "euros corrientes", 0, "observado", "estructural", "Inversión en infraestructura ferroviaria (ITF/OCDE)"),
    _ocde([1], "itf_inversion_maritima_eur", INV,
          {"MEASURE": "INV", "TRANSPORT_MODE": "MAR", "PRICE_BASE": "V", "UNIT_MEASURE": "EUR"}, "terrestre",
          "euros corrientes", 0, "observado", "estructural", "Inversión en infraestructura portuaria (ITF/OCDE)"),
    _ocde([4], "itf_inversion_aeroportuaria_eur", INV,
          {"MEASURE": "INV", "TRANSPORT_MODE": "AIR", "PRICE_BASE": "V", "UNIT_MEASURE": "EUR"}, "terrestre",
          "euros corrientes", 0, "observado", "estructural", "Inversión en infraestructura aeroportuaria (ITF/OCDE)"),
    _bm([7, 18], "empresas_transporte_obstaculo_grave_pct", "IC.FRM.INFRA.IN11", "terrestre", "% de empresas", -1,
        "encuesta_empresas", "operativo", f"Empresas que señalan el transporte como obstáculo grave ({ES})", 13),
    _bm([7, 15], "empresas_transporte_mayor_obstaculo_pct", "IC.FRM.OBS.OBST15", "terrestre", "% de empresas", -1,
        "encuesta_empresas", "operativo", f"Empresas que eligen el transporte como su mayor obstáculo ({ES})", 13),

    # ===== Seguridad de la carga, continuidad y almacenamiento =====
    _bm([19], "empresas_perdida_robo_envios_pct", "IC.FRM.CRM.CRIME5", "seguridad", "% del valor despachado", -1,
        "encuesta_empresas", "operativo", f"Valor de los productos enviados al mercado interno perdido por robo en "
                                         f"tránsito ({ES})", 13),
    _bm([19], "empresas_con_perdidas_robo_pct", "IC.FRM.CRM.CRIME10", "seguridad", "% de empresas", -1,
        "encuesta_empresas", "operativo", f"Empresas con pérdidas por robo o vandalismo ({ES})", 13),
    _bm([19], "empresas_delito_obstaculo_grave_pct", "IC.FRM.CRM.CRIME8", "seguridad", "% de empresas", -1,
        "encuesta_empresas", "operativo", f"Empresas que señalan delito, robo y desorden como obstáculo grave ({ES})",
        13),
    _bm([17, 21], "empresas_cortes_electricos_pct", "IC.FRM.INFRA.IN16", "seguridad", "% de empresas", -1,
        "encuesta_empresas", "operativo", f"Empresas con cortes eléctricos (riesgo para frío y depósitos; {ES})", 13),
    _bm([17], "empresas_cortes_electricos_por_mes", "IC.FRM.INFRA.IN2", "seguridad", "cortes por mes", -1,
        "encuesta_empresas", "operativo", f"Cortes eléctricos en un mes típico ({ES})", 13),
    _bm([17], "empresas_duracion_corte_electrico_h", "IC.FRM.INFRA.IN3_C", "seguridad", "horas", -1,
        "encuesta_empresas", "operativo", f"Duración de un corte eléctrico típico, si hubo cortes ({ES})", 13),
    _bm([16, 20], "empresas_certificacion_calidad_pct", "IC.FRM.INNOV.T1", "seguridad", "% de empresas", +1,
        "encuesta_empresas", "operativo", f"Empresas con certificación de calidad reconocida internacionalmente "
                                         f"(p. ej. ISO 9001; {ES})", 13),
    _v([21], "huelgas_transporte_dias_x1000", "OIT", "STR_DAYS_ECO_RT_A", "seguridad",
       "días no trabajados por 1.000 trabajadores", -1, "observado", "operativo",
       "Días no trabajados por huelgas y cierres patronales en transporte y almacenamiento (CIIU 4 H; si falta, "
       "CIIU 3 I, que incluye comunicaciones)", {"classif1": ["ECO_ISIC4_H", "ECO_ISIC3_I"]}),
    _v([21], "huelgas_transporte_dias_no_trabajados", "OIT", "STR_DAYS_ECO_NB_A", "seguridad", "días", -1,
       "observado", "operativo", "Días no trabajados por huelgas y cierres patronales en transporte y almacenamiento",
       {"classif1": ["ECO_ISIC4_H", "ECO_ISIC3_I"]}),
    _v([21], "huelgas_transporte_cantidad", "OIT", "STR_TSTR_ECO_NB_A", "seguridad", "huelgas y cierres", -1,
       "observado", "operativo", "Huelgas y cierres patronales en transporte y almacenamiento",
       {"classif1": ["ECO_ISIC4_H", "ECO_ISIC3_I"]}),
    _v([21], "huelgas_total_dias_x1000", "OIT", "STR_DAYS_ECO_RT_A", "seguridad",
       "días no trabajados por 1.000 trabajadores", -1, "observado", "operativo",
       "Días no trabajados por huelgas y cierres patronales, toda la economía (referencia para el transporte)",
       {"classif1": ["ECO_SECTOR_TOTAL", "ECO_ISIC4_TOTAL", "ECO_ISIC3_TOTAL", "ECO_AGGREGATE_TOTAL"]}),

    # ===== Sostenibilidad, energía y logística inversa =====
    _bm([28], "co2_transporte_mt", "EN.GHG.CO2.TR.MT.CE.AR5", "sostenibilidad", "Mt de CO2", -1, "observado",
        "operativo", "Emisiones de CO2 del transporte (todos los modos, inventario nacional; EDGAR vía Banco Mundial)"),
    _ocde([30], "raee_puestos_en_mercado_kg_hab", RAEE,
          {"PRODUCT_CATEGORIES": "EE6", "MEASURE": "MKT", "UNIT_MEASURE": "KG_PS"}, "sostenibilidad", "kg por hab.",
          0, "observado", "operativo", "Aparatos eléctricos y electrónicos puestos en el mercado (OCDE)"),
    _ocde([30], "raee_recolectados_kg_hab", RAEE,
          {"PRODUCT_CATEGORIES": "EE6", "MEASURE": "COL", "UNIT_MEASURE": "KG_PS"}, "sostenibilidad", "kg por hab.",
          +1, "observado", "operativo", "Residuos de aparatos eléctricos y electrónicos recolectados (OCDE)"),
    _ocde([30], "raee_reciclados_kg_hab", RAEE,
          {"PRODUCT_CATEGORIES": "EE6", "MEASURE": "RCY", "UNIT_MEASURE": "KG_PS"}, "sostenibilidad", "kg por hab.",
          +1, "observado", "operativo", "RAEE reciclados (OCDE)"),
    _ocde([30], "raee_generados_kg_hab", RAEE,
          {"PRODUCT_CATEGORIES": "EE6", "MEASURE": "GEN", "UNIT_MEASURE": "KG_PS"}, "sostenibilidad", "kg por hab.",
          0, "observado", "operativo", "RAEE generados (OCDE; menos países que lo puesto en el mercado)"),
    _ocde([30], "residuos_municipales_kg_hab", MUNW, {"MEASURE": "MUNICIPAL", "UNIT_MEASURE": "KG_PS"},
          "sostenibilidad", "kg por hab.", -1, "observado", "operativo", "Residuos municipales generados (OCDE)"),
    _ocde([30], "residuos_municipales_reciclaje_pct", MUNW, {"MEASURE": "RECYCLING", "UNIT_MEASURE": "PT_WST_TR"},
          "sostenibilidad", "% de lo tratado", +1, "observado", "operativo",
          "Residuos municipales tratados que van a reciclaje (OCDE)"),

    # ===== Encuesta Global ONU de Facilitación del Comercio Digital y Sostenible (www.untfsurvey.org): una
    # ronda cada dos años (2015-2025). Puntaje = % del máximo posible en las 31 medidas del núcleo, cada una
    # calificada por la ONU como plena, parcial, piloto, en planificación o nula. Medidas puntuales: 1 = plena,
    # 0 = cualquier otro estado (código propio, para no inventar pesos intermedios) =====
    _v([11, 27], "untf_puntaje_general_pct", "UNTF", "general", "aduanas", "% del máximo", +1,
       "declaracion_oficial", "normativo", "Encuesta ONU: puntaje de facilitación del comercio (31 medidas del núcleo)"),
    _v([27, 12], "untf_transparencia_pct", "UNTF", "Transparency", "aduanas", "% del máximo", +1,
       "declaracion_oficial", "normativo", "Encuesta ONU: grupo transparencia (publicación, consulta, resoluciones "
                                         "anticipadas, apelación)"),
    _v([10], "untf_formalidades_pct", "UNTF", "Formalities", "aduanas", "% del máximo", +1, "declaracion_oficial",
       "normativo", "Encuesta ONU: grupo formalidades (gestión de riesgo, prearribo, auditoría posterior, OEA, "
                    "envíos expresos, tiempos de liberación)"),
    _v([9, 24], "untf_cooperacion_institucional_pct", "UNTF", "Institutional Arrangement and Cooperation",
       "aduanas", "% del máximo", +1, "declaracion_oficial", "normativo",
       "Encuesta ONU: grupo arreglos institucionales y cooperación (comité nacional, cooperación entre agencias y "
       "con vecinos en frontera)"),
    _v([11, 25], "untf_sin_papel_pct", "UNTF", "Paperless Trade", "aduanas", "% del máximo", +1,
       "declaracion_oficial", "normativo", "Encuesta ONU: grupo comercio sin papel (sistema aduanero automatizado, "
                                         "ventanilla única, declaraciones, permisos y manifiestos electrónicos)"),
    _v([11, 25], "untf_sin_papel_transfronterizo_pct", "UNTF", "Cross-Border Paperless Trade", "aduanas",
       "% del máximo", +1, "declaracion_oficial", "normativo",
       "Encuesta ONU: grupo comercio sin papel transfronterizo (intercambio electrónico de declaraciones, "
       "certificados de origen y sanitarios con otros países)"),
    _v([11], "untf_ventanilla_unica_plena", "UNTF", "medida:E-Single Window System", "aduanas", "1 = plena", +1,
       "declaracion_oficial", "normativo", "Encuesta ONU: ventanilla única electrónica plenamente implementada"),
    _v([10], "untf_gestion_riesgo_plena", "UNTF", "medida:Risk management", "aduanas", "1 = plena", +1,
       "declaracion_oficial", "normativo", "Encuesta ONU: gestión de riesgo plenamente implementada"),
    _v([10, 2], "untf_prearribo_pleno", "UNTF", "medida:Pre-arrival processing", "aduanas", "1 = plena", +1,
       "declaracion_oficial", "normativo", "Encuesta ONU: procesamiento previo al arribo plenamente implementado"),
    _v([13, 27], "untf_publica_tiempos_liberacion", "UNTF",
       "medida:Establishment and publication of average release times", "aduanas", "1 = plena", +1,
       "declaracion_oficial", "normativo", "Encuesta ONU: medición y publicación de tiempos medios de liberación"),
    _v([20], "untf_oea_pleno", "UNTF", "medida:Trade facilitation measures for authorized operators", "aduanas",
       "1 = plena", +1, "declaracion_oficial", "normativo",
       "Encuesta ONU: medidas de facilitación para operadores autorizados (OEA) plenamente implementadas"),
    _v([5], "untf_envios_expresos_pleno", "UNTF", "medida:Expedited shipments", "aduanas", "1 = plena", +1,
       "declaracion_oficial", "normativo", "Encuesta ONU: régimen de envíos expresos plenamente implementado"),
    _v([17, 11], "untf_certificado_sanitario_electronico_pleno", "UNTF",
       "medida:Electronic exchange of Sanitary & Phyto-Sanitary Certificate", "aduanas", "1 = plena", +1,
       "declaracion_oficial", "normativo",
       "Encuesta ONU: intercambio electrónico de certificados sanitarios y fitosanitarios pleno"),
    _v([11], "untf_certificado_origen_electronico_pleno", "UNTF",
       "medida:Electronic exchange of Certificate of Origin", "aduanas", "1 = plena", +1, "declaracion_oficial",
       "normativo", "Encuesta ONU: intercambio electrónico de certificados de origen pleno"),

    # ===== Acuerdo de Facilitación del Comercio de la OMC (tfadatabase.org): % de los compromisos que el
    # miembro ya implementó según sus notificaciones. Solo miembros en desarrollo y PMA (127): los desarrollados
    # aplican todo desde 2017 y no notifican categorías, por eso no figuran (no se imputa 100). Foto del año
    # de la descarga =====
    _v([11, 12, 27], "afc_implementacion_pct", "TFA", "total", "aduanas", "% de compromisos", +1,
       "declaracion_oficial", "normativo", "OMC AFC: tasa actual de implementación de compromisos (todas las medidas)"),
    _v([12], "afc_categoria_a_pct", "TFA", "total:a", "aduanas", "% de compromisos", 0, "declaracion_oficial",
       "normativo", "OMC AFC: % de los compromisos que el miembro ya aplicaba al entrar en vigor el acuerdo "
                    "(categoría A); el resto de lo implementado llegó después, con plazo (B) o con asistencia (C)"),
    _v([27], "afc_publicacion_pct", "TFA", "article-1-1", "aduanas", "% implementado", +1, "declaracion_oficial",
       "normativo", "OMC AFC art. 1.1: publicación de información comercial"),
    _v([10], "afc_gestion_riesgo_pct", "TFA", "article-7-4", "aduanas", "% implementado", +1,
       "declaracion_oficial", "normativo", "OMC AFC art. 7.4: gestión de riesgo"),
    _v([13], "afc_tiempos_liberacion_pct", "TFA", "article-7-6", "aduanas", "% implementado", +1,
       "declaracion_oficial", "normativo", "OMC AFC art. 7.6: medición y publicación de tiempos medios de liberación"),
    _v([20], "afc_oea_pct", "TFA", "article-7-7", "aduanas", "% implementado", +1, "declaracion_oficial",
       "normativo", "OMC AFC art. 7.7: medidas para operadores autorizados"),
    _v([5], "afc_envios_urgentes_pct", "TFA", "article-7-8", "aduanas", "% implementado", +1,
       "declaracion_oficial", "normativo", "OMC AFC art. 7.8: envíos urgentes"),
    _v([11], "afc_ventanilla_unica_pct", "TFA", "article-10-4", "aduanas", "% implementado", +1,
       "declaracion_oficial", "normativo", "OMC AFC art. 10.4: ventanilla única"),
    _v([9, 24], "afc_transito_pct", "TFA", "article-11", "aduanas", "% implementado", +1, "declaracion_oficial",
       "normativo", "OMC AFC art. 11: libertad de tránsito"),

    # ===== IMF PortWatch (portwatch.imf.org, datos en services9.arcgis.com): escalas y toneladas por puerto
    # estimadas con AIS, diarias desde 2019, sumadas por año (el año en curso, incompleto, no entra) =====
    _v([1, 2], "portwatch_escalas", "PORTWATCH", "portcalls", "maritimo", "escalas", +1, "telemetria",
       "operativo", "IMF PortWatch: escalas de buques en los puertos del país (todas las cargas)"),
    _v([1], "portwatch_escalas_portacontenedores", "PORTWATCH", "portcalls_container", "maritimo", "escalas", +1,
       "telemetria", "operativo", "IMF PortWatch: escalas de portacontenedores"),
    _v([1], "portwatch_import_t", "PORTWATCH", "import", "maritimo", "toneladas", 0, "telemetria", "operativo",
       "IMF PortWatch: toneladas importadas por vía marítima (estimación AIS)"),
    _v([1], "portwatch_export_t", "PORTWATCH", "export", "maritimo", "toneladas", 0, "telemetria", "operativo",
       "IMF PortWatch: toneladas exportadas por vía marítima (estimación AIS)"),
    _v([3, 24], "portwatch_puertos_activos", "PORTWATCH", "puertos_activos", "maritimo", "puertos", +1,
       "telemetria", "estructural", "IMF PortWatch: puertos del país con al menos una escala en el año"),
    _v([3, 22, 24], "portwatch_hhi_puertos", "PORTWATCH", "hhi", "maritimo", "índice 0-1", -1, "telemetria",
       "operativo", "IMF PortWatch: concentración de las toneladas (import + export) entre puertos (Herfindahl)"),
    _v([3, 22], "portwatch_participacion_puerto_principal_pct", "PORTWATCH", "principal", "maritimo", "%", -1,
       "telemetria", "operativo", "IMF PortWatch: % de las toneladas que pasan por el puerto principal"),
    _v([29, 3], "portwatch_disrupciones", "PORTWATCH", "disrupciones", "maritimo", "eventos", -1, "observado",
       "operativo", "IMF PortWatch: eventos de disrupción (tormentas, inundaciones, sismos, conflictos) que "
                    "alcanzaron puertos del país, por año de inicio"),
]

# Variables que ya están en el proyecto: columna -> (KPI, tabla o carpeta de origen)
EXISTENTES = {
    "costa_km": ([3, 22], "factbook (hecho_pais_perfil_factbook)"),
    "fronteras_terrestres_km": ([9, 24], "factbook (hecho_pais_perfil_factbook)"),
    "n_paises_limitrofes": ([9, 24], "factbook (hecho_pais_perfil_factbook); detalle en rel_pais_frontera"),
    "superficie_tierra_km2": ([7], "factbook (hecho_pais_perfil_factbook)"),
    "poblacion": ([4, 7, 18], "panel base (Banco Mundial)"),
    "poblacion_urbana_pct": ([18], "panel base (Banco Mundial)"),
    "poblacion_aglomeraciones_1m_pct": ([18], "fuentes_nuevas (Banco Mundial)"),
    "metro_km": ([18], "metro_ciudades (hecho_pais_metro)"),
    "mortalidad_transito_x100k": ([7, 19], "salud_epidemiologica (OMS RS_198)"),
    "usuarios_internet_pct": ([25], "fuentes_nuevas, tecnología (UIT)"),
    "banda_ancha_fija_x100": ([25], "fuentes_nuevas, tecnología (UIT)"),
    "indice_control_corrupcion": ([20, 26], "fuentes_nuevas, gobernanza (WGI)"),
    "calidad_regulatoria": ([12], "fuentes_nuevas, gobernanza (WGI)"),
    "efectividad_gobierno": ([12, 15], "fuentes_nuevas, gobernanza (WGI)"),
    "indice_estado_derecho": ([19, 20], "fuentes_nuevas, gobernanza (WGI)"),
    "muertes_conflictos_armados": ([19, 23], "datos_demograficos (UCDP vía OWID)"),
    "n_conflictos_interestatales": ([23], "datos_demograficos (UCDP vía OWID)"),
    "personas_afectadas_desastres_climaticos": ([29], "fuentes_nuevas, emisiones y clima (EM-DAT)"),
    "muertes_desastres_climaticos": ([29], "fuentes_nuevas, emisiones y clima (EM-DAT)"),
    "electricidad_renovable_pct": ([28], "fuentes_nuevas, emisiones y clima"),
    "n_organizaciones_clave": ([23, 24], "alianzas (vista v_pais_anual); acuerdos en dim_acuerdo_comercial"),
}

# Lo que bajan otros pasos del proyecto (hilos en paralelo): se usa sin volver a bajarlo.
OTROS_HILOS = {
    "ND-GAIN (nd_gain_vulnerabilidad, nd_gain_preparacion en hecho_pais_macro_institucional_riesgo) - paso macroeconomia": [29],
    "dependencia de importaciones de energía y alimentos - paso macroeconomia": [22, 29],
    "diversificación y concentración de exportaciones (Theil, FMI) - paso macroeconomia": [22],
    "inversión con participación privada en transporte (IE.PPI.TRAN) - paso desarrollo_urbano": [8, 16],
    "Doing Business 'obtener electricidad' y confiabilidad del suministro (SAIDI/SAIFI) - paso desarrollo_urbano": [17],
    "densidad urbana, red vial urbana y exposición a inundaciones (GHSL) - paso desarrollo_urbano": [18, 29],
    "leyes de ciberdelito, protección de datos y firma electrónica - paso juridico": [26],
    "reclamos territoriales (rel_reclamo_territorial, carga manual del master)": [23],
}

# Calculadas por la vista v_pais_logistica del master: columna -> (KPI, unidad, sentido, fórmula)
DERIVADAS = {
    "lpi_ancho_intervalo": ([13], "puntos 1-5", -1, "lpi_general_lim_sup - lpi_general_lim_inf (incertidumbre de la "
                                                    "encuesta: pocos evaluadores = intervalo ancho)"),
    "lpi_brecha_infraestructura_menos_aduanas": (
        [10, 7], "puntos 1-5", 0, "lpi_infraestructura_1a5 - lpi_aduanas_1a5 (positivo: infraestructura mejor que la "
                                  "frontera; contradicción 'puerto moderno, aduana lenta')"),
    "lpi_brecha_puntualidad_menos_general": (
        [13], "puntos 1-5", 0, "lpi_puntualidad_1a5 - lpi_general_1a5 (puntualidad que no acompaña al resto)"),
    "db_tiempo_export_total_h": ([10, 13], "horas", -1, "db_tiempo_export_frontera_h + db_tiempo_export_documental_h"),
    "db_tiempo_import_total_h": ([10, 13], "horas", -1, "db_tiempo_import_frontera_h + db_tiempo_import_documental_h"),
    "db_costo_export_total_usd": ([14], "USD", -1, "frontera + documental, exportación"),
    "db_costo_import_total_usd": ([14], "USD", -1, "frontera + documental, importación"),
    "db_asimetria_import_export_h": (
        [12], "horas", -1, "tiempo total de importar - tiempo total de exportar (positivo: la frontera frena más "
                          "lo que entra; señal de barreras no arancelarias de procedimiento)"),
    "empresas_dias_despacho_import_menos_export": (
        [10, 12], "días", -1, "días de despacho de importaciones - de exportaciones (Enterprise Surveys)"),
    "contenedores_teu_x1000_hab": ([1, 2], "TEU por 1.000 hab.", 0, "trafico_contenedores_teu × 1.000 / población"),
    "carga_aerea_tkm_por_hab": ([4], "t-km por hab.", 0, "carga_aerea_millones_tkm × 10⁶ / población"),
    "pct_co2_vuelos_cargueros_internacional": (
        [4, 6], "%", 0, "100 × CO2 de cargueros / CO2 de todos los vuelos internacionales de salida (peso de la "
                        "capacidad carguera dedicada frente a la bodega de vuelos de pasajeros)"),
    "pct_co2_carga_aerea_operada_extranjeras": (
        [22], "%", -1, "100 × CO2 de cargueros de aerolíneas no residentes / CO2 de todos los cargueros de salida"),
    "pct_co2_buques_operados_extranjeros": (
        [22], "%", -1, "100 × CO2 de buques no residentes / CO2 de viajes internacionales de salida"),
    "densidad_ferroviaria_km_x1000km2": ([7], "km por 1.000 km²", +1,
                                        "red ferroviaria (UIC; si falta, Factbook) × 1.000 / superficie de tierra"),
    "densidad_vial_km_x100km2": ([7], "km por 100 km²", +1, "itf_red_vial_km × 100 / superficie de tierra"),
    "pct_vias_ferreas_electrificadas": ([7, 28], "%", +1, "100 × vías electrificadas / vías férreas (ITF)"),
    "pct_carga_interior_ferrocarril": ([8, 28], "% de las t-km interiores", +1,
                                      "100 × t-km ferroviarias / (carretera + ferrocarril + fluvial) (ITF)"),
    "pct_carga_interior_carretera": ([8, 28], "% de las t-km interiores", -1,
                                    "100 × t-km por carretera / (carretera + ferrocarril + fluvial) (ITF)"),
    "pct_carga_interior_fluvial": ([8, 29], "% de las t-km interiores", 0,
                                  "100 × t-km fluviales / (carretera + ferrocarril + fluvial) (ITF)"),
    "razon_mantenimiento_inversion_vial": (
        [7, 29], "razón", 0, "mantenimiento vial / inversión vial (ITF). Muy baja y sostenida: la red envejece sin "
                             "conservación"),
    "razon_mantenimiento_inversion_ferroviaria": (
        [7, 29], "razón", 0, "mantenimiento ferroviario / inversión ferroviaria (ITF)"),
    "huelgas_transporte_sobre_total": (
        [21], "razón", -1, "días no trabajados por 1.000 en transporte / en toda la economía (> 1: el transporte es "
                          "más conflictivo que el promedio)"),
    "co2_transporte_t_por_hab": ([28], "t de CO2 por hab.", -1, "co2_transporte_mt × 10⁶ / población"),
    "raee_tasa_recoleccion_pct": ([30], "%", +1, "100 × RAEE recolectados / aparatos puestos en el mercado el mismo "
                                                "año (aproximación; la directiva UE usa el promedio de los 3 años previos)"),
    "es_sin_litoral": ([3, 22, 24], "1/0", 0, "1 si costa_km = 0 (país mediterráneo: depende de puertos de tránsito)"),
}

# ---------------------------------------------------------------------------
# Fichas condensadas de los 30 KPI
# ---------------------------------------------------------------------------
# Campos: nombre, definicion (A: qué es, qué fenómeno de flujo/capacidad/fricción/riesgo representa, qué permite
# entender, por qué es estratégico), metricas (B, con de iure vs de facto y simple vs compuesto), formula
# (B, con ventana temporal y normalización), favorable / desfavorable / umbrales / sesgos (C), gobernanza (D),
# evolucion (E), fuentes (F), temporalidad (adelantado / rezagado / estructural), vacios (datos que faltan).
KPIS = [
    # ------------------------------------------------------------------ 1. Marítimo
    dict(n=1, nombre="Conectividad marítima, calado operativo y capacidad de terminales",
         definicion="Grado en que el país está integrado a las redes regulares de transporte marítimo de línea y "
                    "cuánta capacidad física tienen sus terminales para recibir buques grandes. Representa capacidad "
                    "y acceso: cuántos servicios, navieras y buques de qué tamaño llegan, y con qué profundidad "
                    "(calado) y equipamiento se los atiende. Permite entender si el país es origen-destino directo, "
                    "alimentador (feeder) de un hub o hub de transbordo. Es estratégico porque la conectividad de "
                    "línea explica buena parte del costo del flete y de la frecuencia con que sale la carga.",
         metricas="De facto: LSCI de UNCTAD (país) y PLSCI (por puerto); TEU movidos (incluye transbordo y vacíos); "
                  "toneladas contenerizadas; CO2 de buques que zarpan (actividad observada por AIS). Estructural: "
                  "puertos grandes y medianos, calado máximo operativo en muelle (m), longitud de muelles, grúas "
                  "STS, TEU de capacidad nominal. Simples: TEU, puertos. Compuesto: LSCI (5 componentes).",
         formula="TEU por 1.000 hab. = TEU × 1.000 / población; utilización = TEU movidos / capacidad nominal "
                 "(dato de cada autoridad portuaria); ventana anual (LSCI trimestral promediado). El LSCI se "
                 "compara en niveles y en variación a 5 años porque su base cambió con las revisiones de UNCTAD.",
         favorable="LSCI alto y creciente, muchas navieras en competencia, calado ≥ 15-16 m para buques "
                   "neo-Panamax o mayores y utilización por debajo del umbral de congestión.",
         desfavorable="Pocas navieras (riesgo de poder de mercado), servicios solo feeder, calado que obliga a "
                      "alijar o a esperar marea, utilización cercana a la capacidad.",
         umbrales="Sin umbral absoluto: el LSCI es relativo (máximo mundial = referencia). Se usan percentiles "
                  "de la distribución mundial del año de referencia (columnas p25/mediana/p75 de "
                  "variables_kpi.csv) y comparación entre pares de igual acceso marítimo.",
         sesgos="El TEU incluye transbordo: un hub (Singapur, Panamá) mueve muchos TEU que no son comercio "
                "propio. La capacidad nominal instalada no es rendimiento efectivo. El calado publicado puede no "
                "ser el operativo (sedimentación, dragado pendiente). La serie del BM del LSCI llega a 2021.",
         gobernanza="Revela la coordinación entre autoridad portuaria, concesionarios, Prefectura/guardacostas y "
                    "el Estado en el dragado. Calado y accesos náuticos son decisiones públicas de largo plazo "
                    "que fijan qué buques pueden venir: determinan la soberanía operativa frente a hubs vecinos.",
         evolucion="5 años: efecto de la crisis de fletes 2020-2022 y del desvío por el mar Rojo desde fines de "
                   "2023 sobre los servicios. 10 años: cascading del gigantismo naval (buques de 20.000+ TEU) "
                   "y consolidación en alianzas. 20 años: contenerización de cargas antes a granel. Señal "
                   "temprana: caída del número de navieras o del tamaño máximo de buque que recala.",
         fuentes="UNCTADstat (LSCI, PLSCI, tráfico portuario), Banco Mundial (IS.SHP.GCNW.XQ, IS.SHP.GOOD.TU), "
                 "ITF/OCDE (contenedores), OCDE emisiones marítimas por AIS, autoridades portuarias, World Port "
                 "Index (NGA), CIA World Factbook.",
         temporalidad="estructural",
         vacios="LSCI y PLSCI posteriores a 2021, calado y capacidad por terminal: UNCTADstat y las autoridades "
                "portuarias no están habilitados en el entorno (unctadstat.unctad.org)."),
    dict(n=2, nombre="Eficiencia portuaria, tiempos de atraque y rotación de contenedores",
         definicion="Velocidad y regularidad con que un puerto atiende al buque y a la carga: espera en rada, "
                    "tiempo atracado, productividad de grúas y permanencia del contenedor en la terminal (dwell "
                    "time). Representa fricción operativa en el nodo. Permite separar un puerto con buena "
                    "infraestructura de uno que la usa bien. Es estratégico porque cada día de buque o contenedor "
                    "detenido es costo de capital, inventario y penalidades (demurrage).",
         metricas="De facto: horas de puerto por escala (CPPI Banco Mundial-S&P), mediana de tiempo en puerto por "
                  "tipo de buque (UNCTAD con AIS), movimientos por hora de grúa o de buque, dwell time de "
                  "importación y exportación (días, p50 y p95), tiempo de espera en fondeo. Simples: dwell time. "
                  "Compuesto: CPPI (horas por escala ajustadas por tamaño de buque y volumen).",
         formula="Tiempo en puerto = salida - llegada a la zona portuaria (AIS); productividad = movimientos / "
                 "horas atracado; dwell = salida de terminal - descarga, por contenedor (p50 y p95); ventana "
                 "mensual y anual. Normalización por tamaño de escala (movimientos por llamada).",
         favorable="Pocas horas por escala, dwell de importación de pocos días y p95 cercano a p50 (previsible).",
         desfavorable="Esperas en rada crecientes, dwell alto con p95 muy por encima de p50 (colas por "
                      "inspecciones o falta de retiro), productividad cayendo con volumen estable.",
         umbrales="Se compara contra la distribución del CPPI y de UNCTAD para puertos de igual tamaño de "
                  "escala; no se fija un umbral único porque dependen del tipo de buque y del tamaño de llamada.",
         sesgos="El promedio anual oculta picos de cosecha o de fin de año. El dwell depende también de la "
                "aduana y del importador (uso de la terminal como depósito barato). En la base hay solo proxies "
                "de actividad (TEU, AIS), no tiempos.",
         gobernanza="Mide la coordinación puerto-aduana-transporte terrestre: un dwell alto suele originarse "
                    "fuera del muelle (inspecciones, turnos de camión, horarios de organismos). Afecta la "
                    "previsibilidad de contratos y la planificación de inventarios de toda la cadena regional.",
         evolucion="5 años: congestión pospandemia 2021-2022 y su normalización. 10 años: automatización de "
                   "terminales y sistemas de turnos. 20 años: competencia entre puertos por eficiencia. Señal "
                   "temprana: aumento simultáneo de espera en rada y de dwell time.",
         fuentes="Banco Mundial y S&P Global Market Intelligence (Container Port Performance Index, desde 2020), "
                 "UNCTAD (Port call and performance statistics, AIS), LPI 2023 (indicadores de big data de dwell "
                 "time), autoridades portuarias y terminales.",
         temporalidad="adelantado",
         vacios="CPPI y tiempos en puerto UNCTAD: sin API abierta habilitada (unctadstat.unctad.org). El LPI 2025 (LPI "
                "2.0, con dwell time y tiempos de puerto medidos con big data) se publica por data360api."
                "worldbank.org, que no está habilitado; lpi.worldbank.org solo sirve la página."),
    dict(n=3, nombre="Resiliencia de rutas marítimas, cabotaje y exposición a shocks náuticos",
         definicion="Capacidad del sistema marítimo del país para seguir operando si se cierra una ruta, un "
                    "puerto o un acceso náutico, y peso del cabotaje y la navegación fluvial propios. Representa "
                    "riesgo y redundancia. Permite saber si el país tiene puertos alternativos y flota o servicios "
                    "propios para mover carga interna. Es estratégico porque un accidente o un bajo calado de río "
                    "corta el abastecimiento de regiones enteras.",
         metricas="Estructural: número de puertos y dispersión a lo largo de la costa; costa en km; flota "
                  "mercante propia; país sin litoral (1/0). De facto: cabotaje en t-km; CO2 de navegación "
                  "nacional (actividad AIS); días de cierre de puerto por clima; restricciones de calado fluvial.",
         formula="Concentración portuaria = participación del puerto principal en los TEU nacionales (HHI de "
                 "puertos); días de cierre / 365; ventana anual y 5 años para eventos.",
         favorable="Varios puertos con capacidad comparable, cabotaje activo, accesos náuticos con mantenimiento.",
         desfavorable="Un solo puerto concentra la carga; vía navegable sin dragado; país sin litoral dependiente "
                      "de un único corredor de tránsito.",
         umbrales="HHI portuario > 0,25 = concentración alta (umbral habitual de concentración de mercados). "
                  "Resto por percentiles del panel.",
         sesgos="El cabotaje solo se publica para unos 50 países (ITF). Contar puertos sin tamaño exagera la "
                "redundancia: muchos son muy pequeños.",
         gobernanza="Muestra si el Estado planifica una red portuaria o deja que un nodo concentre todo; las "
                    "reglas de reserva de cabotaje (bandera nacional) y su costo forman parte de la tensión entre "
                    "soberanía y eficiencia.",
         evolucion="5 años: bajantes extremas (Paraná 2021-2022, Rin 2018 y 2022, Misisipi 2022). 10 años: "
                   "cambios en concesiones de dragado. 20 años: transición a buques de mayor calado. Señal "
                   "temprana: más días de restricción de calado por año.",
         fuentes="ITF/OCDE (cabotaje), OCDE emisiones marítimas por AIS, CIA World Factbook (puertos, flota), "
                 "autoridades portuarias e hidrovías, prefecturas y guardacostas.",
         temporalidad="estructural",
         vacios="Días de cierre por puerto: sin base abierta. IMF PortWatch (escalas, toneladas, concentración entre puertos y disrupciones) ya tiene lector, pero el servidor ArcGIS que lo sirve rechaza las consultas por cupo compartido con todos sus usuarios; se reintenta en cada corrida mensual."),
    # ------------------------------------------------------------------ 2. Aéreo
    dict(n=4, nombre="Conectividad aérea de carga, capacidad de hubs y slots operativos",
         definicion="Cuánta carga aérea mueve el país, con qué capacidad (bodega de pasajeros más cargueros "
                    "dedicados) y qué tan conectados están sus aeropuertos a la red mundial. Representa capacidad y "
                    "acceso para cargas urgentes, de alto valor y perecederas. Permite saber si el país depende de "
                    "la bodega de vuelos de pasajeros (que desaparece en una crisis, como en 2020) o tiene cargueros.",
         metricas="De facto: t-km de carga de aerolíneas registradas; toneladas por aeropuerto; despegues; CO2 de "
                  "cargueros que despegan (proxy de capacidad dedicada). Estructural: aeropuertos, pistas largas, "
                  "slots disponibles en hub. Simples: t-km, despegues. Compuesto: índice de conectividad aérea "
                  "(IATA, pago).",
         formula="Carga por habitante = t-km × 10⁶ / población; participación carguera = CO2 cargueros / CO2 "
                 "total de vuelos internacionales de salida; ventana anual.",
         favorable="Capacidad carguera dedicada relevante, varios aeropuertos con operación internacional de "
                   "carga, crecimiento estable.",
         desfavorable="Carga concentrada en bodega de pasajeros y en un solo aeropuerto saturado.",
         umbrales="Percentiles del panel entre pares de tamaño y rol de hub; no hay umbral normativo.",
         sesgos="Las t-km del BM son de aerolíneas registradas en el país, donde sea que vuelen (una aerolínea "
                "hub como Emirates infla a su país). Los cargueros extranjeros no aparecen ahí: por eso se suma el "
                "CO2 por aeropuerto de salida (telemetría).",
         gobernanza="Revela la coordinación entre autoridad aeronáutica, operador aeroportuario y aduana, y la "
                    "política de cielos abiertos o de quinta libertad para cargueros extranjeros.",
         evolucion="5 años: caída de la bodega de pasajeros en 2020 y salto de los cargueros; boom del "
                   "comercio electrónico transfronterizo. 10-20 años: hubs del Golfo y de Asia. Señal temprana: "
                   "baja de la participación carguera o de despegues internacionales.",
         fuentes="OACI vía Banco Mundial (IS.AIR.*), OCDE emisiones de aviación, ACI (tráfico por aeropuerto), "
                 "IATA (pago), ADS-B (OpenSky), CIA World Factbook (aeropuertos).",
         temporalidad="adelantado",
         vacios="Toneladas por aeropuerto (ACI) y slots no son abiertos."),
    dict(n=5, nombre="Tiempo de tránsito en terminal aérea, despacho exprés y cadena de frío",
         definicion="Horas que tarda la carga aérea desde que aterriza hasta que el consignatario la retira, y "
                    "capacidad de la terminal para cargas exprés y refrigeradas (farma, perecederos). Representa "
                    "fricción en el nodo aéreo. Es estratégico porque la carga aérea paga por velocidad: si la "
                    "terminal o la aduana retienen días, se pierde el valor del modo.",
         metricas="De facto: tiempo de despacho aéreo (horas, p50 y p95), regímenes de despacho exprés y umbral "
                  "de minimis, metros cúbicos de frío en terminal, certificación CEIV Pharma de IATA. Se usa "
                  "como proxy el LPI general y el componente de aduanas.",
         formula="Tiempo de liberación = hora de liberación - hora de arribo (Time Release Study de la OMA).",
         favorable="Despacho en horas con preaviso electrónico; frío con certificación; régimen exprés operativo.",
         desfavorable="Inspección física generalizada, almacenes sin frío en pista, despacho exprés inexistente.",
         umbrales="El Acuerdo de Facilitación del Comercio de la OMC (art. 7.8) pide procedimientos para envíos "
                  "urgentes; la Guía del Time Release Study de la OMA da el método para medir.",
         sesgos="Casi no hay datos comparables entre países: los TRS son estudios puntuales y no periódicos.",
         gobernanza="Muestra si aduana, sanidad (ANMAT, FDA, etc.) y terminal comparten ventanilla y horarios.",
         evolucion="Crecimiento del comercio electrónico y de la farma (vacunas 2021) exigió más frío y exprés.",
         fuentes="OMA (Time Release Study), OMC (Acuerdo de Facilitación, art. 7.8), IATA (CEIV Pharma), aduanas "
                 "nacionales, operadores de terminal.",
         temporalidad="adelantado",
         vacios="Tiempos de terminal aérea y frío: sin dato abierto por país. Lo normativo ya tiene dato: envíos "
                "expresos en la Encuesta ONU y AFC art. 7.8."),
    dict(n=6, nombre="Fiabilidad climática, congestión de espacio aéreo y redundancia de rutas",
         definicion="Probabilidad de que la operación aérea se interrumpa por clima, cierre de espacio aéreo o "
                    "saturación, y existencia de aeropuertos y rutas alternativas. Representa riesgo y "
                    "redundancia del modo aéreo.",
         metricas="Estructural: aeropuertos y helipuertos; aeropuertos con pista pavimentada > 2.400 m. De "
                  "facto: despegues y su variabilidad, cancelaciones y desvíos (ADS-B), cierres de espacio "
                  "aéreo (NOTAM), actividad doméstica (CO2 de vuelos nacionales).",
         formula="Variabilidad = desvío estándar mensual de despegues / media; redundancia = aeropuertos con "
                 "operación internacional de carga a < 300 km del principal.",
         favorable="Alternativas cercanas y operación estable todo el año.",
         desfavorable="Un único aeropuerto internacional expuesto a niebla, ceniza volcánica o cierres.",
         umbrales="Percentiles del panel.",
         sesgos="Contar aeropuertos incluye pistas de tierra sin servicio de carga.",
         gobernanza="Coordinación entre autoridad aeronáutica, control de tránsito aéreo y defensa (cierres).",
         evolucion="Cierre del espacio aéreo ruso para aerolíneas occidentales desde 2022 alargó rutas Europa-"
                   "Asia; eventos volcánicos (Eyjafjallajökull 2010).",
         fuentes="OACI, Eurocontrol, ADS-B (OpenSky Network), CIA World Factbook, OCDE emisiones de aviación.",
         temporalidad="estructural",
         vacios="Cancelaciones y desvíos por país no están en una fuente abierta habilitada."),
    # ------------------------------------------------------------------ 3. Terrestre
    dict(n=7, nombre="Densidad, calidad física y transitabilidad de la red vial y ferroviaria",
         definicion="Cuántos km de ruta y ferrocarril tiene el país por superficie, en qué estado están y si se "
                    "pueden transitar todo el año. Representa capacidad estructural y su degradación. Permite ver "
                    "si los puertos y aeropuertos tienen accesos o si la carga queda atrapada tierra adentro.",
         metricas="Estructural: red ferroviaria (km), vías electrificadas, red vial, autopistas, % pavimentado, "
                  "IRI (índice de rugosidad), inversión y mantenimiento. De facto: LPI infraestructura "
                  "(percepción), empresas que señalan el transporte como obstáculo, mortalidad vial. Simples: km. "
                  "Compuesto: densidad ponderada por calidad.",
         formula="Densidad ferroviaria = km × 1.000 / km² de tierra; vial = km × 100 / km² de tierra; razón "
                 "mantenimiento / inversión; ventana anual.",
         favorable="Densidad acorde a la población y la producción, mantenimiento sostenido, baja percepción de "
                   "obstáculo.",
         desfavorable="Red extensa pero deteriorada (inversión nueva sin mantenimiento), cortes estacionales.",
         umbrales="Percentiles por pares de superficie y densidad poblacional; la densidad absoluta no sirve "
                  "para comparar un país desértico con uno compacto.",
         sesgos="Km de red no dice estado ni capacidad portante. La red vial solo está para ~50 países (ITF).",
         gobernanza="Revela la capacidad del Estado (vialidad nacional, provincial) y de las concesionarias de "
                    "sostener la red; el desvío de mantenimiento a obra nueva es una señal política clásica.",
         evolucion="5-10 años: mantenimiento diferido; 20 años: autopistas y abandono de ramales ferroviarios.",
         fuentes="ITF/OCDE (infraestructura, inversión), UIC vía Banco Mundial (ferrocarril), CIA World "
                 "Factbook, IRF World Road Statistics (pago), Enterprise Surveys, LPI.",
         temporalidad="estructural",
         vacios="% pavimentado e IRI comparables: IRF es pago; el BM solo los tiene para África."),
    dict(n=8, nombre="Intermodalidad, transferencia carga-nodo y parques logísticos",
         definicion="Capacidad de combinar modos (barco-tren, tren-camión, barcaza) con transferencias rápidas y "
                    "baratas, y existencia de parques y plataformas logísticas. Representa eficiencia de la red, "
                    "no de un modo. Es estratégico porque la dependencia exclusiva del camión encarece y emite más.",
         metricas="De facto: reparto modal de t-km interiores (carretera, ferrocarril, fluvial, ductos), TEU por "
                  "ferrocarril, LPI competencia logística. Estructural: terminales intermodales y puertos secos, "
                  "parques logísticos (m²).",
         formula="% modal = t-km del modo / t-km interiores totales; ventana anual.",
         favorable="Participación ferroviaria o fluvial relevante en cargas masivas y TEU por tren crecientes.",
         desfavorable="Más del 80-90 % de las t-km por camión en un país extenso.",
         umbrales="Referencia de política: el Libro Blanco del Transporte de la UE (2011) propuso pasar a "
                  "ferrocarril o barco el 30 % del transporte de mercancías por carretera de más de 300 km para "
                  "2030. Resto por percentiles.",
         sesgos="El reparto modal depende de la geografía y del tipo de carga (granos y minerales favorecen el "
                "tren); no es una medida de gestión por sí solo.",
         gobernanza="Muestra si hay coordinación entre ferrocarril, puertos y rutas o silos sectoriales.",
         evolucion="Puertos secos y corredores bioceánicos; contenedor ferroviario Asia-Europa (corredor medio).",
         fuentes="ITF/OCDE (t-km por modo, contenedores por tren), UIC, LPI, cámaras de operadores logísticos.",
         temporalidad="estructural",
         vacios="Inventario de terminales intermodales y parques logísticos: no hay base abierta comparable."),
    dict(n=9, nombre="Fronteras terrestres, pasos internacionales y tiempos de cruce",
         definicion="Cuántos vecinos y km de frontera tiene el país, cuántos pasos de carga operan y cuánto "
                    "tarda un camión en cruzar. Representa fricción y redundancia transfronteriza.",
         metricas="Estructural: vecinos, km de frontera. Normativo: horas de cumplimiento fronterizo del caso "
                  "estándar (DB). De facto: tiempos de espera en pasos (GPS de camiones), cierres por clima "
                  "(pasos cordilleranos), controles integrados.",
         formula="Tiempo de cruce = salida del paso - llegada a la cola (p50 y p95), por paso y mes.",
         favorable="Pasos con control integrado, horarios 24 h y tiempos estables.",
         desfavorable="Cierres recurrentes, controles duplicados a cada lado, colas de días.",
         umbrales="Percentiles del panel y del propio paso.",
         sesgos="El DB mide el cruce con el socio principal, no todos los pasos; el GPS de flotas no es abierto.",
         gobernanza="Revela acuerdos bilaterales de control integrado y la coordinación con fuerzas de seguridad.",
         evolucion="Cierres de 2020 por la pandemia; acuerdos de control integrado (Mercosur, UE).",
         fuentes="Factbook (fronteras), Doing Business, CEPAL, autoridades de pasos fronterizos, cámaras de "
                 "transporte de carga.",
         temporalidad="adelantado",
         vacios="Tiempos de cruce por paso: sin fuente abierta habilitada."),
    # ------------------------------------------------------------------ 4. Aduanas
    dict(n=10, nombre="Despacho aduanero, selectividad y predictibilidad documental",
         definicion="Tiempo y costo de cumplir con la aduana y las agencias de frontera, proporción de cargas "
                    "inspeccionadas (canal rojo) y previsibilidad del resultado. Representa la fricción "
                    "regulatoria en frontera. Es el punto donde el desempeño normativo (lo que dice la norma) y "
                    "el operativo (lo que pasa) más se separan.",
         metricas="Normativo: horas de cumplimiento documental y fronterizo (DB 2014-2019). De facto: días de "
                  "despacho que informan las empresas (Enterprise Surveys), LPI aduanas (percepción), % de "
                  "canal rojo, tiempo de liberación (Time Release Study).",
         formula="Tiempo total DB = documental + fronterizo (horas); asimetría = importación - exportación; "
                 "tasa de inspección física = declaraciones en canal rojo / declaraciones totales.",
         favorable="Pocas horas, selectividad por riesgo (inspección física baja y dirigida), percepción y "
                   "tiempo de las empresas coherentes con la norma.",
         desfavorable="Norma rápida pero empresas que reportan días; canal rojo masivo; asimetría import > "
                      "export (barrera de procedimiento).",
         umbrales="Metodología DB16-20: el mejor desempeño posible (puntaje 100) correspondía a 1 hora y 0 USD; "
                  "la OMA recomienda selectividad por gestión de riesgo (Convenio de Kioto Revisado). Resto por "
                  "percentiles.",
         sesgos="Doing Business se discontinuó en 2021 tras irregularidades en los datos de algunas ediciones; "
                "mide un caso hipotético por la ciudad principal. Enterprise Surveys solo cubre firmas "
                "formales que comercian, con muestras chicas.",
         gobernanza="Revela captura o discrecionalidad: normas digitales con criterios arbitrarios en canal rojo "
                    "son una contradicción típica. Afecta inventarios de seguridad y contratos con penalidades.",
         evolucion="DB 2006-2015 y 2016-2019 no son comparables entre sí (cambió el caso). B-READY (Banco "
                   "Mundial, primer informe 2024) es el sucesor.",
         fuentes="Banco Mundial (Doing Business, Enterprise Surveys, LPI, B-READY), OMA, OMC (Acuerdo de "
                 "Facilitación), OCDE (Trade Facilitation Indicators), aduanas nacionales.",
         temporalidad="adelantado",
         vacios="B-READY, % de canal rojo y OCDE TFI no están en una API habilitada."),
    dict(n=11, nombre="Ventanilla única, digitalización EXCOM y trazabilidad de origen",
         definicion="Si los trámites de comercio exterior se hacen en un solo punto electrónico, con documentos "
                    "digitales intercambiables entre países y certificados de origen verificables. Representa "
                    "capacidad institucional digital (de iure) y su uso real.",
         metricas="Normativo: existencia y alcance de la ventanilla única, aceptación de documentos electrónicos, "
                  "certificado de origen electrónico, implementación de medidas de comercio sin papel (Encuesta "
                  "ONU). Proxy: documentos exigidos (DB 2006-2015), horas de cumplimiento documental.",
         formula="% de implementación = medidas implementadas / medidas evaluadas (Encuesta Global ONU de "
                 "Facilitación del Comercio Digital y Sostenible).",
         favorable="Ventanilla única integral con intercambio transfronterizo (ej. eCO, ePhyto).",
         desfavorable="Ventanilla 'electrónica' que exige papel en paralelo.",
         umbrales="Encuesta ONU: escala de implementación total, parcial, piloto, en planificación, nula.",
         sesgos="Lo que el gobierno informa (de iure) puede no reflejar el uso.",
         gobernanza="Mide la coordinación entre aduana, sanidad, agricultura y el sector privado.",
         evolucion="Crecimiento de ePhyto (CIPF) y certificados de origen digitales desde 2015.",
         fuentes="Encuesta Global ONU (untfsurvey.org), OMC base del Acuerdo de Facilitación (tfadatabase.org), "
                 "OCDE TFI, Doing Business.",
         temporalidad="adelantado",
         vacios="Cubierto: Encuesta ONU (180 países, 2015-2025) y AFC de la OMC (127 miembros en desarrollo). Falta el "
                "uso real de la ventanilla única (lo declarado no es lo usado)."),
    dict(n=12, nombre="Estabilidad de regímenes no arancelarios, licencias y compliance",
         definicion="Cuántas licencias, permisos y medidas no arancelarias se exigen y cuán seguido cambian. "
                    "Representa riesgo regulatorio para el operador: no el arancel, sino el permiso.",
         metricas="De facto: días para obtener una licencia de importación, empresas que ven la aduana como "
                  "obstáculo grave, pedidos de pagos informales para licencias (Enterprise Surveys); asimetría "
                  "import-export. Normativo: número de medidas no arancelarias notificadas (UNCTAD TRAINS).",
         formula="Rotación normativa = medidas nuevas + derogadas por año / stock de medidas.",
         favorable="Pocas licencias, plazos fijos, cambios anunciados con antelación (art. 2 del AFC: consulta).",
         desfavorable="Licencias no automáticas discrecionales y cambios por resolución sin aviso.",
         umbrales="Percentiles del panel.",
         sesgos="Las empresas que no comercian no sufren el obstáculo y no lo reportan.",
         gobernanza="Muestra el uso del permiso como herramienta de política (control de importaciones).",
         evolucion="Episodios de licencias no automáticas y su desmonte; controles de exportación de 2020-2022.",
         fuentes="Enterprise Surveys, UNCTAD TRAINS (medidas no arancelarias), OMC (notificaciones), Doing Business.",
         temporalidad="adelantado",
         vacios="TRAINS: sin acceso abierto habilitado."),
    # ------------------------------------------------------------------ 5. Tiempos y costos
    dict(n=13, nombre="Lead time puerta a puerta y variabilidad (OTIF / confiabilidad de itinerario)",
         definicion="Tiempo total desde que la carga sale del origen hasta que llega al destino, y su dispersión. "
                    "Representa la confiabilidad de la cadena, que importa más que la velocidad media: con alta "
                    "variabilidad hay que tener más inventario.",
         metricas="De facto: LPI puntualidad, lead time mediano de exportación e importación (2007-2018), "
                  "días de despacho de empresas; confiabilidad de itinerario de navieras (Sea-Intelligence, "
                  "pago); OTIF de operadores. Normativo: tiempo total del caso DB.",
         formula="Variabilidad = (p95 - p50) / p50; OTIF = pedidos a tiempo y completos / pedidos.",
         favorable="Lead time corto y p95 cercano a p50; LPI puntualidad alto con intervalo estrecho.",
         desfavorable="Variabilidad alta aunque la media sea aceptable.",
         umbrales="Percentiles del panel; el LPI publica intervalos de confianza: si se superponen, dos países "
                  "no son distinguibles.",
         sesgos="El LPI es percepción de operadores extranjeros y depende de cuántos evalúan al país.",
         gobernanza="Afecta la previsibilidad de contratos y el capital de trabajo inmovilizado.",
         evolucion="Caída de confiabilidad de itinerarios en 2021 y recuperación desde 2023.",
         fuentes="LPI del Banco Mundial, Enterprise Surveys, Doing Business, navieras y Sea-Intelligence (pago).",
         temporalidad="rezagado",
         vacios="Confiabilidad de itinerario por país: pago."),
    dict(n=14, nombre="Costo logístico modal por tonelada-kilómetro y recargos operativos",
         definicion="Cuánto cuesta mover una tonelada un km en cada modo, más los costos de frontera y los "
                    "recargos (combustible, congestión, peajes). Representa la fricción económica de la "
                    "logística, sin entrar en precios generales.",
         metricas="Normativo: costo documental y fronterizo del caso DB (USD). De facto: LPI envíos a precios "
                  "competitivos, tarifas de flete (índices de mercado), costo de transporte y seguro sobre el "
                  "valor CIF (OCDE ITIC).",
         formula="Costo por t-km = tarifa / (toneladas × km); ad valorem = (CIF - FOB) / FOB.",
         favorable="Costos bajos y estables con competencia entre transportistas.",
         desfavorable="Recargos opacos, costos fronterizos altos o crecientes.",
         umbrales="Percentiles del panel; los costos DB están en USD corrientes del caso, no por tonelada.",
         sesgos="Las tarifas varían por ruta y temporada; los índices de flete (Drewry, Freightos) son por ruta.",
         gobernanza="Revela poder de mercado (cartelización del transporte, gremios) y costos regulatorios.",
         evolucion="Fletes de contenedor 2021-2022 varias veces los de 2019 y normalización posterior.",
         fuentes="Doing Business, LPI, OCDE ITIC, índices Drewry WCI y Freightos FBX, cámaras de transporte.",
         temporalidad="adelantado",
         vacios="ITIC (OCDE) es bilateral por producto: integrarlo exige un desarrollo aparte."),
    dict(n=15, nombre="Demoras, estadías, congestión en patios y cuellos de botella crónicos",
         definicion="Tiempo que la carga y los equipos esperan sin moverse: demurrage y detention, colas de "
                    "camiones, patios saturados. Representa fricción crónica y señales de saturación.",
         metricas="De facto: empresas que eligen el transporte como su mayor obstáculo; dwell time; espera en "
                  "rada; colas de camiones (GPS). Costos de demurrage y detention (estudios de mercado).",
         formula="Índice de congestión = espera media / tiempo de servicio; ventana mensual.",
         favorable="Esperas bajas y estables.",
         desfavorable="Congestión recurrente en temporada (cosecha) que no se resuelve.",
         umbrales="Percentiles del panel y del propio nodo.",
         sesgos="Los promedios anuales ocultan picos estacionales.",
         gobernanza="Coordinación de turnos, horarios y espacio de patio entre terminal, aduana y transporte.",
         evolucion="Congestión 2021-2022 en los puertos de la costa oeste de EE. UU. y en China.",
         fuentes="Enterprise Surveys, CPPI, UNCTAD, IMF PortWatch, autoridades portuarias.",
         temporalidad="adelantado",
         vacios="Esperas en rada y colas de camiones: sin fuente abierta. IMF PortWatch (escalas, toneladas, concentración entre puertos y disrupciones) ya tiene lector, pero el servidor ArcGIS que lo sirve rechaza las consultas por cupo compartido con todos sus usuarios; se reintenta en cada corrida mensual."),
    # ------------------------------------------------------------------ 6. Almacenamiento y última milla
    dict(n=16, nombre="Capacidad, modernización y disponibilidad de depósitos y centros de distribución",
         definicion="Stock de superficie logística cubierta (depósitos, centros de distribución, depósitos "
                    "fiscales), su vacancia, antigüedad y estándar técnico (altura libre, pisos, muelles, "
                    "sistemas de gestión), y la competencia de los operadores que la gestionan. Representa "
                    "capacidad de almacenamiento y calidad del servicio en los nodos interiores. Es estratégico "
                    "porque sin depósitos modernos cerca de puertos y ciudades la cadena compensa con más "
                    "inventario o más viajes.",
         metricas="De facto: LPI competencia y calidad logística (percepción), empresas con certificación de "
                  "calidad internacional (Enterprise Surveys). Estructural: m² de depósitos clase A, vacancia, "
                  "edad media del stock, depósitos fiscales habilitados. Simples: m², vacancia. Compuesto: "
                  "índice de modernización (clase A / stock total).",
         formula="Vacancia = m² disponibles / m² totales (trimestral); m² por habitante urbano; ventana anual.",
         favorable="Vacancia moderada (hay oferta sin sobreconstrucción), stock moderno, operadores "
                   "certificados en competencia.",
         desfavorable="Vacancia casi nula (escasez que encarece alquileres y fuerza a usar terminales como "
                      "depósito) o stock obsoleto.",
         umbrales="Percentiles del panel; la vacancia de equilibrio es la que publican las consultoras para "
                  "cada mercado (no hay estándar internacional).",
         sesgos="Los datos inmobiliarios son privados y cubren las ciudades principales; la certificación de "
                "calidad de las empresas es un proxy general, no logístico.",
         gobernanza="Zonificación urbana, permisos, regímenes de depósito fiscal y zonas francas: revela si el "
                    "Estado facilita o traba la localización logística cerca de la demanda.",
         evolucion="5 años: expansión por comercio electrónico 2020-2022 y luego ajuste. 10-20 años: "
                   "automatización (sistemas AS/RS) y relocalización cerca de mercados (nearshoring). Señal "
                   "temprana: vacancia que cae bajo el nivel histórico con alquileres en suba.",
         fuentes="LPI, Enterprise Surveys, consultoras inmobiliarias (CBRE, JLL, Cushman & Wakefield), cámaras "
                 "de operadores logísticos, aduanas (depósitos fiscales).",
         temporalidad="estructural",
         vacios="m², vacancia y stock clase A: fuentes privadas, no hay base abierta comparable."),
    dict(n=17, nombre="Cadena de frío integral y manejo de cargas peligrosas y especiales",
         definicion="Capacidad de mantener la temperatura de punta a punta (alimentos, farma, vacunas) y de "
                    "manipular mercancías peligrosas y sobredimensionadas con seguridad y cumplimiento. "
                    "Representa capacidad técnica especializada y riesgo de pérdida o accidente. Es estratégico "
                    "para exportadores de perecederos y para la seguridad sanitaria.",
         metricas="Proxy de facto: empresas con cortes eléctricos, cortes por mes y duración (la energía es la "
                  "primera condición del frío). Estructural: m³ de cámaras de frío, enchufes reefer en "
                  "terminales, certificaciones (CEIV Pharma de IATA, buenas prácticas de distribución). "
                  "Normativo: adhesión al Código IMDG (OMI) y al ADR o equivalente para carretera. Simples: "
                  "cortes. Compuesto: índice de capacidad de frío.",
         formula="Pérdida en frío = producto descartado por quiebre de temperatura / producto despachado; "
                 "horas de corte por mes = cortes × duración; ventana anual.",
         favorable="Suministro eléctrico estable, cámaras y reefer suficientes, certificaciones, cumplimiento de "
                   "normas de mercancías peligrosas.",
         desfavorable="Cortes frecuentes y largos, frío solo en la ciudad principal, accidentes con peligrosas.",
         umbrales="Percentiles del panel; las normas técnicas (IMDG, ADR, buenas prácticas de la OMS para "
                  "productos sensibles a la temperatura) fijan requisitos, no promedios nacionales.",
         sesgos="Los cortes eléctricos son proxy indirecto y vienen de encuestas a empresas con años distintos "
                "por país.",
         gobernanza="Coordinación entre agencias sanitarias, energía, aduana y operadores; revela si las cadenas "
                    "críticas (vacunas, alimentos) tienen respaldo.",
         evolucion="Vacunas COVID-19 en 2021: prueba de estrés mundial de la cadena de frío (ultrafrío). 10-20 "
                   "años: crecimiento de la farma biológica y de los perecederos de alto valor.",
         fuentes="Enterprise Surveys, Global Cold Chain Alliance, OMS (buenas prácticas), FAO (pérdidas de "
                 "alimentos), OMI (Código IMDG), CEPE (ADR), IATA (CEIV Pharma).",
         temporalidad="estructural",
         vacios="Capacidad de frío y accidentes con mercancías peligrosas por país: sin base abierta."),
    dict(n=18, nombre="Capilaridad de distribución urbana, congestión y última milla",
         definicion="Facilidad y costo para llegar al consumidor o comercio final en ciudades densas: red vial "
                    "urbana, congestión, ventanas de carga, alternativas (microhubs, bicicletas de carga, "
                    "lockers) y cobertura postal. Representa el tramo más caro y contaminante por unidad.",
         metricas="Contexto: población urbana y en aglomeraciones de más de 1 millón, km de metro, densidad y red "
                  "vial urbana (paso desarrollo_urbano). De facto: empresas que ven el transporte como obstáculo, "
                  "índices de tráfico (TomTom, pago), desempeño postal (UPU 2IPD). Simples: congestión. "
                  "Compuesto: capilaridad = puntos de entrega accesibles por km² y hora.",
         formula="Velocidad media de reparto = km recorridos / horas de reparto; tiempo perdido por congestión = "
                 "tiempo real / tiempo a flujo libre - 1.",
         favorable="Congestión moderada, regulación clara de carga y descarga, red postal confiable.",
         desfavorable="Congestión alta con restricciones de horario sin alternativas.",
         umbrales="Percentiles del panel entre países de urbanización comparable.",
         sesgos="Los promedios nacionales ocultan las diferencias entre ciudades; la última milla rural tiene "
                "otro problema (distancia, no congestión).",
         gobernanza="Gobiernos locales (ordenanzas de carga, zonas de bajas emisiones) y coordinación con la "
                    "política nacional; afecta el abasto urbano.",
         evolucion="Comercio electrónico 2020-2022, microhubs y vehículos eléctricos de reparto.",
         fuentes="Banco Mundial, paso desarrollo_urbano (GHSL), metro_ciudades, Unión Postal Universal (2IPD), "
                 "TomTom Traffic Index (pago).",
         temporalidad="estructural",
         vacios="2IPD de la UPU y tráfico urbano: no habilitados."),
    # ------------------------------------------------------------------ 7. Seguridad
    dict(n=19, nombre="Robo, merma, piratería y seguridad en corredores y terminales",
         definicion="Probabilidad y magnitud de pérdida de carga por delito en tránsito, en nodos o en el mar "
                    "(robo de camiones, robo en depósitos, piratería y robo armado contra buques). Representa "
                    "riesgo operativo que se paga en seguros, custodia, rutas más largas e inventario extra.",
         metricas="De facto: valor perdido por robo en envíos al mercado interno (% del valor), empresas con "
                  "pérdidas por robo, delito como obstáculo grave (Enterprise Surveys); incidentes de piratería y "
                  "robo armado en aguas del país (IMB, ReCAAP); mortalidad vial (seguridad del corredor). Simples: "
                  "tasas. Compuesto: índice de riesgo de corredor.",
         formula="Tasa de pérdida = valor robado / valor despachado; incidentes marítimos por 1.000 escalas; "
                 "ventana anual con promedio móvil de 3 años (eventos raros).",
         favorable="Pérdidas bajas y estables, sin incidentes marítimos.",
         desfavorable="Pérdidas altas o en suba, robo con violencia en rutas, incidentes en fondeaderos.",
         umbrales="Percentiles del panel; la OMI y el IMB clasifican incidentes, no fijan umbrales.",
         sesgos="Subreporte fuerte: muchos robos no se denuncian para no encarecer seguros; las encuestas a "
                "empresas tienen años distintos por país.",
         gobernanza="Capacidad de fuerzas de seguridad, justicia y prefecturas; revela si los corredores "
                    "logísticos tienen control territorial.",
         evolucion="Piratería somalí 2008-2012 y su reaparición desde 2023; golfo de Guinea; robo de carga en "
                   "corredores urbanos latinoamericanos. Señal temprana: suba de primas y de pedidos de custodia.",
         fuentes="Enterprise Surveys, IMB Piracy Reporting Centre, ReCAAP ISC, OMI (GISIS), TT Club y BSI "
                 "(pago), estadísticas criminales nacionales.",
         temporalidad="rezagado",
         vacios="Incidentes de piratería por país (IMB, GISIS): no habilitados."),
    dict(n=20, nombre="Certificaciones de seguridad (OEA/AEO, C-TPAT) y control antinarcóticos y de contrabando",
         definicion="Existencia, alcance y reconocimiento mutuo de programas de Operador Económico Autorizado "
                    "(OEA) y de seguridad de la cadena (C-TPAT en EE. UU.), y eficacia del control de drogas y "
                    "contrabando. Representa la confianza entre aduanas y operadores: más OEA permite inspeccionar "
                    "menos a los confiables y concentrar el control en el riesgo.",
         metricas="Normativo: programa OEA vigente (1/0), acuerdos de reconocimiento mutuo firmados (número y "
                  "con qué socios). De facto: empresas certificadas OEA y su peso en el comercio; incautaciones "
                  "(UNODC); control de la corrupción y estado de derecho (WGI); empresas con certificación de "
                  "calidad (contexto). Compuesto: cobertura OEA ponderada por comercio.",
         formula="Cobertura OEA = comercio declarado por OEA / comercio total; ARM cubiertos = comercio con "
                 "socios con ARM / comercio total.",
         favorable="Programa OEA maduro con ARM con los principales socios y alta participación del comercio.",
         desfavorable="Sin programa, o programa de papel con pocas empresas; corrupción en frontera.",
         umbrales="Marco normativo SAFE de la OMA (2005, actualizado) como estándar de referencia.",
         sesgos="Contar empresas OEA no dice volumen; las incautaciones dependen del esfuerzo de control, no solo "
                "del flujo ilícito.",
         gobernanza="Revela cooperación aduanera internacional y confianza público-privada; la tensión central "
                    "es seguridad (más control) frente a velocidad.",
         evolucion="C-TPAT desde 2001, Marco SAFE desde 2005, primer ARM (EE. UU.-Nueva Zelanda) en 2007; "
                   "contaminación de contenedores con cocaína en puertos sudamericanos y europeos como tendencia "
                   "de la última década.",
         fuentes="OMA (Compendio de programas OEA), CBP (C-TPAT y ARM), UNODC (incautaciones), WGI (ya en el "
                 "proyecto), aduanas nacionales.",
         temporalidad="estructural",
         vacios="Programa OEA: cubierto lo normativo (Encuesta ONU y AFC art. 7.7). Faltan empresas certificadas y ARM "
                "(compendio de la OMA, wcoomd.org) e incautaciones (UNODC): no habilitados."),
    dict(n=21, nombre="Continuidad operativa ante paros, conflictos laborales y bloqueos",
         definicion="Frecuencia, duración y alcance de huelgas y cierres patronales en transporte y "
                    "almacenamiento (portuarios, camioneros, ferroviarios, controladores aéreos) y bloqueos de "
                    "rutas. Representa riesgo de interrupción por conflicto social.",
         metricas="De facto: días no trabajados por 1.000 trabajadores en transporte (OIT), cantidad de huelgas, "
                  "días no trabajados totales, razón transporte / toda la economía; bloqueos de rutas (ACLED). "
                  "Simples: tasas y conteos. Compuesto: días de interrupción ponderados por el nodo afectado.",
         formula="Días no trabajados × 1.000 / trabajadores del sector; razón = tasa del transporte / tasa total; "
                 "ventana anual con promedio de 3 años.",
         favorable="Conflictividad baja y negociación institucionalizada (servicios mínimos acordados).",
         desfavorable="Paros recurrentes en puertos o transporte y bloqueos frecuentes.",
         umbrales="Percentiles; razón transporte / total > 1 indica un sector más conflictivo que el promedio.",
         sesgos="Cobertura OIT limitada y con definiciones nacionales distintas (umbral de huelga a registrar); "
                "CIIU 3 I incluye comunicaciones.",
         gobernanza="Relaciones laborales, capacidad de mediación del Estado y poder de los gremios en nodos "
                    "críticos (un paro portuario corta la cadena aunque el resto funcione).",
         evolucion="Paros portuarios en la costa este de EE. UU. (2024) y del Pacífico; paros de camioneros "
                   "(Brasil 2018). Señal temprana: negociaciones colectivas vencidas en puertos clave.",
         fuentes="OIT ILOSTAT (STR_*), ACLED (bloqueos, requiere clave), sindicatos y cámaras.",
         temporalidad="adelantado",
         vacios="ACLED requiere clave; datos OIT de transporte recientes en ~40 países."),
    # ------------------------------------------------------------------ 8. Geopolítica
    dict(n=22, nombre="Dependencia de hubs extranjeros, transbordos y chokepoints",
         definicion="Qué parte del movimiento internacional del país depende de operadores, hubs de transbordo o "
                    "estrechos que no controla (Suez, Panamá, Malaca, Ormuz, Bab el-Mandeb, Bósforo, Gibraltar). "
                    "Representa exposición externa de la red. Permite saber si un cierre lejano corta el "
                    "abastecimiento propio. Es estratégico porque la concentración en un megahub abarata en "
                    "tiempos normales y amplifica el daño cuando falla.",
         metricas="De facto: % del CO2 de salida marítima operado por buques no residentes y % de la carga aérea "
                  "carguera operada por aerolíneas extranjeras (telemetría OCDE); LSCI; flota propia; país sin "
                  "litoral (1/0). Con PortWatch: participación del comercio que cruza cada chokepoint y puertos de "
                  "transbordo. Simples: % operado por extranjeros. Compuesto: exposición = Σ (participación "
                  "por chokepoint × probabilidad histórica de disrupción).",
         formula="pct extranjeros = 100 × CO2 no residentes / CO2 total de salida (ventana anual); exposición a "
                 "chokepoints = Σ_c (t que cruzan c / t totales del país) en la ventana de los últimos 12 meses.",
         favorable="Rutas y operadores diversificados, transbordo repartido entre más de un hub, flota o "
                   "servicios propios para cargas críticas.",
         desfavorable="Un estrecho o un hub extranjero concentra la carga; país sin litoral con un solo puerto de "
                      "tránsito.",
         umbrales="Sin umbral normativo. Un porcentaje alto de operadores extranjeros es normal en países chicos: "
                  "se compara entre pares de igual tamaño y acceso marítimo; la alerta es su suba con caída de "
                  "LSCI.",
         sesgos="El CO2 por residencia del operador es un proxy de actividad (depende del tamaño y velocidad de "
                "los buques), no de toneladas. La bandera de conveniencia separa bandera, propietario y operador.",
         gobernanza="Toca la soberanía operativa: reserva de cargas, acuerdos de tránsito con vecinos (países "
                    "sin litoral, Convención de Nueva York de 1965 sobre comercio de tránsito), estrategia de hub "
                    "propio frente a ser feeder.",
         evolucion="5 años: encallamiento del Ever Given (marzo 2021, Suez cerrado 6 días), sequía del canal de "
                   "Panamá 2023-2024 (cupos de tránsito), ataques en el mar Rojo desde noviembre 2023 (desvío por el "
                   "Cabo de Buena Esperanza). 10-20 años: ascenso de hubs de transbordo en el Mediterráneo, el "
                   "Golfo y Asia. Señal temprana: más días de tránsito por desvíos y concentración del transbordo.",
         fuentes="OCDE (emisiones marítimas y aéreas por residencia, con AIS), IMF PortWatch (chokepoints y "
                 "puertos), UNCTAD (Review of Maritime Transport, LSCI), CIA World Factbook.",
         temporalidad="estructural",
         vacios="Comercio por chokepoint: sin fuente abierta habilitada. IMF PortWatch (escalas, toneladas, concentración entre puertos y disrupciones) ya tiene lector, pero el servidor ArcGIS que lo sirve rechaza las consultas por cupo compartido con todos sus usuarios; se reintenta en cada corrida mensual."),
    dict(n=23, nombre="Exposición a sanciones, restricciones de tránsito y disputas territoriales",
         definicion="Riesgo de que sanciones (propias o de terceros), conflictos armados, cierres de espacio "
                    "aéreo o disputas de límites bloqueen rutas, encarezcan seguros o impidan operar con ciertos "
                    "socios. Representa riesgo geopolítico sobre el flujo físico y documental (bancos, navieras y "
                    "aseguradoras se retiran ante el riesgo de cumplimiento).",
         metricas="De facto: conflictos armados y muertes (UCDP), conflictos interestatales; reclamos "
                  "territoriales (master); sanciones vigentes como país objetivo o como emisor (OpenSanctions, "
                  "Global Sanctions Data Base); zonas de riesgo de guerra declaradas por aseguradoras (Joint War "
                  "Committee). Normativo: regímenes de control de exportaciones. Simples: 1/0 y conteos. "
                  "Compuesto: índice de exposición ponderado por la participación del socio sancionado en el "
                  "comercio.",
         formula="Exposición = Σ_s (comercio con socio s / comercio total) × 1[s sancionado o en conflicto]; "
                 "ventana anual, con marca de inicio y fin de cada medida.",
         favorable="Sin sanciones relevantes, sin conflictos en sus corredores, disputas limítrofes resueltas.",
         desfavorable="Sanciones sectoriales sobre transporte o finanzas del comercio; conflicto activo en una "
                      "ruta principal.",
         umbrales="Variables binarias y conteos: no se puntúan por percentiles sino por presencia y duración.",
         sesgos="Las sanciones tienen alcances muy distintos (individuos, sectores, embargos totales): contarlas "
                "sin ponderar engaña. Los reclamos territoriales son una carga manual del master.",
         gobernanza="Política exterior y cumplimiento: el país puede quedar expuesto por sanciones de terceros "
                    "(efecto extraterritorial) aunque no sea objetivo. Afecta la estabilidad del abasto de "
                    "energía, granos y fertilizantes.",
         evolucion="Sanciones a Rusia desde 2022 y tope al precio del petróleo; cierre del espacio aéreo ruso; "
                   "controles de exportación de semiconductores desde 2022. Señal temprana: primas de seguro de "
                   "guerra y desvío de navieras.",
         fuentes="UCDP vía OWID (ya en el proyecto), reclamos territoriales del master, OpenSanctions, Global "
                 "Sanctions Data Base (Drexel), OFAC, UE, ONU, Joint War Committee.",
         temporalidad="adelantado",
         vacios="Base de sanciones abierta (opensanctions.org): no habilitada."),
    dict(n=24, nombre="Diversificación de corredores alternativos y redundancia transfronteriza",
         definicion="Cantidad y capacidad de rutas alternativas para el comercio: otros puertos, otros pasos "
                    "fronterizos, otros modos y otros vecinos. Representa capacidad de recuperación (MTTR: tiempo "
                    "medio de recuperación) ante el cierre de un corredor.",
         metricas="Estructural: vecinos y km de frontera, puertos, aeropuertos, acuerdos regionales de comercio y "
                  "tránsito, país sin litoral. De facto: LSCI, número de navieras, reparto modal. Compuesto: "
                  "índice de redundancia = número efectivo de corredores (1 / HHI de participación por corredor).",
         formula="Corredores efectivos = 1 / Σ_c (participación del corredor c)²; MTTR = días hasta recuperar el "
                 "volumen previo tras una disrupción (series mensuales).",
         favorable="Varios corredores con capacidad comparable y acuerdos de tránsito vigentes.",
         desfavorable="Un único corredor domina; alternativas solo nominales (sin capacidad ni servicios).",
         umbrales="Corredores efectivos < 2 = dependencia alta (equivale a un corredor con más de ~70 % de la "
                  "carga). Resto por percentiles.",
         sesgos="Una alternativa que existe en el mapa no es capacidad disponible: hay que mirar servicios y "
                "tiempos. Sin datos por corredor, la base solo tiene los componentes estructurales.",
         gobernanza="Integración regional (acuerdos de tránsito, controles integrados, corredores bioceánicos) y "
                    "planificación de contingencias; un país sin redundancia tiene menor poder de negociación "
                    "con el operador dominante.",
         evolucion="20 años: corredores bioceánicos sudamericanos, corredor medio transcaspiano, puentes "
                   "terrestres. Coyuntura: cierres de frontera de 2020 y por conflictos. Señal temprana: "
                   "concentración creciente en un corredor.",
         fuentes="CIA World Factbook (fronteras, puertos, aeropuertos), alianzas del proyecto (acuerdos), UNCTAD "
                 "(LSCI), ITF, IMF PortWatch.",
         temporalidad="estructural",
         vacios="Participación de la carga por corredor: sin fuente abierta (PortWatch cubriría la parte marítima)."),
    # ------------------------------------------------------------------ 9. Digital
    dict(n=25, nombre="Adopción de PCS (Port Community Systems), EDI, IoT y gemelos digitales",
         definicion="Grado en que puertos, aduanas, transportistas y depósitos intercambian datos de forma "
                    "electrónica y estandarizada (PCS, EDI, mensajes UN/EDIFACT, API), y uso de sensores (IoT) y "
                    "gemelos digitales para planificar. Representa capacidad digital de la comunidad logística. "
                    "Es estratégico porque sin intercambio de datos cada actor reingresa información y la cadena "
                    "se vuelve opaca.",
         metricas="De facto: LPI rastreo (percepción), usuarios de internet y banda ancha (contexto). Normativo: "
                  "PCS operativo en el puerto principal (1/0), implementación de comercio sin papel (Encuesta ONU). "
                  "Simples: 1/0. Compuesto: madurez digital (escala de 0 a 4 por componente).",
         formula="Madurez = promedio de componentes (PCS, ventanilla única, EDI con navieras, IoT en terminales) en "
                 "escala 0-4; ventana bienal (Encuesta ONU).",
         favorable="PCS integrado con aduana y ventanilla única; rastreo en tiempo real de contenedores.",
         desfavorable="Comunicación por correo y papel; sistemas aislados por organismo.",
         umbrales="Encuesta ONU: implementación total / parcial / piloto / planificada / nula.",
         sesgos="La existencia de un PCS no dice su uso ni su cobertura de actores; internet es solo contexto.",
         gobernanza="Revela quién gobierna los datos (autoridad portuaria, aduana, privados) y si hay "
                    "interoperabilidad; el PCS es un bien club que necesita coordinación público-privada.",
         evolucion="10-20 años: de EDI a API y plataformas; fracaso de TradeLens (cerrada en 2023) muestra el "
                   "límite de las plataformas privadas. Señal temprana: proyectos de ventanilla única portuaria "
                   "(obligatoria en la UE desde 2025, Reglamento 2019/1239 de la EMSWe).",
         fuentes="LPI, Encuesta Global ONU de Facilitación del Comercio Digital y Sostenible, IPCSA (asociación "
                 "de PCS), UNCTAD, UIT (ya en el proyecto: internet y banda ancha).",
         temporalidad="adelantado",
         vacios="Inventario de PCS por puerto e IoT: sin base abierta. La Encuesta ONU (sin papel y sin papel "
                "transfronterizo) cubre la parte de iure."),
    dict(n=26, nombre="Integridad de datos logísticos, aduanas predictivas y ciberseguridad operativa",
         definicion="Calidad y confiabilidad de los datos que mueve la cadena (declaraciones, manifiestos), uso de "
                    "análisis de riesgo predictivo en aduana y capacidad para resistir ciberataques a puertos, "
                    "navieras y aduanas. Representa riesgo informacional y su gobernanza.",
         metricas="De facto: pedidos de pagos informales para licencias de importación (señal de manipulación del "
                  "dato y del trámite), control de la corrupción (WGI). Normativo: Global Cybersecurity Index de "
                  "la UIT (pendiente, ver vacíos), leyes de ciberdelito y firma electrónica. De facto: "
                  "incidentes cibernéticos en logística (bases de incidentes).",
         formula="Brecha de integridad = diferencia entre valores declarados de exportación del socio e "
                 "importación propia (estadística espejo) / comercio total.",
         favorable="Gestión de riesgo con datos de calidad, baja brecha espejo, protocolos de ciberseguridad.",
         desfavorable="Alta brecha espejo (subfacturación o contrabando), pagos informales, sin protocolos.",
         umbrales="Percentiles; la brecha espejo tiene ruido normal por CIF/FOB y tiempos de tránsito.",
         sesgos="La estadística espejo mezcla errores, tiempos y fraude: es una señal, no una prueba.",
         gobernanza="Revela la capacidad de la aduana de detectar fraude sin inspeccionar todo (selectividad "
                    "basada en datos) y la exposición de la cadena a ataques.",
         evolucion="Ataque NotPetya a Maersk (2017) y ataques a puertos (2021-2023) mostraron la fragilidad "
                   "digital. Señal temprana: nuevos incidentes y paralización de terminales.",
         fuentes="Enterprise Surveys, WGI (ya en el proyecto), UIT (GCI), OMA (gestión de riesgo), UN Comtrade "
                 "(estadística espejo).",
         temporalidad="adelantado",
         vacios="Global Cybersecurity Index de la UIT (www.itu.int, no habilitado) y estadística espejo bilateral (UN "
                "Comtrade): pendientes."),
    dict(n=27, nombre="Transparencia en tarifas, trazabilidad end-to-end y auditoría documental",
         definicion="Si las tarifas de puertos, terminales y servicios están publicadas y son previsibles, si la "
                    "carga se puede seguir de punta a punta, y si los documentos se pueden auditar. Representa "
                    "transparencia y reduce asimetrías de información entre usuarios y operadores.",
         metricas="De facto: LPI rastreo. Normativo: publicación de tarifas y regulaciones (art. 1 del AFC de la "
                  "OMC), horas y costo de cumplimiento documental (DB). Simples: 1/0 de publicación. Compuesto: "
                  "transparencia = publicación + consulta previa + resoluciones anticipadas.",
         formula="Índice = promedio de medidas de transparencia implementadas (art. 1 a 5 del AFC) en escala 0-1.",
         favorable="Tarifas publicadas, consulta previa a cambios, resoluciones anticipadas, rastreo completo.",
         desfavorable="Recargos no publicados, cambios sin aviso, documentos no auditables.",
         umbrales="Notificaciones de implementación del AFC (categorías A, B y C).",
         sesgos="Publicar no garantiza cumplir; el rastreo depende de operadores privados.",
         gobernanza="Muestra el equilibrio de poder entre operadores y usuarios, y la calidad regulatoria.",
         evolucion="El AFC de la OMC entró en vigor el 22 de febrero de 2017; los países notifican plazos.",
         fuentes="LPI, OMC (base del AFC), Doing Business, OCDE (TFI: información disponible, participación de "
                 "la comunidad comercial, resoluciones anticipadas).",
         temporalidad="rezagado",
         vacios="Cubierto en lo normativo: AFC art. 1.1 y transparencia de la Encuesta ONU. Falta medir si las tarifas "
                "publicadas se cumplen."),
    # ------------------------------------------------------------------ 10. Sostenibilidad
    dict(n=28, nombre="Intensidad de emisiones del transporte y combustibles alternativos",
         definicion="Cuánto CO2 emite el transporte del país y por unidad de actividad, y cuánto avanza la "
                    "electrificación y los combustibles alternativos. Representa la huella climática de la "
                    "logística y su riesgo de transición (regulación, costos de carbono).",
         metricas="De facto: CO2 del transporte (inventario), CO2 de buques y aviones de salida (telemetría), CO2 "
                  "de navegación y vuelos nacionales; vías electrificadas; reparto modal (más tren y barco = "
                  "menor intensidad). Intensidad = CO2 / t-km. Contexto: electricidad renovable.",
         formula="Intensidad modal = CO2 del modo / t-km del modo; CO2 por habitante = CO2 transporte / población; "
                 "ventana anual y variación a 5 y 10 años.",
         favorable="Intensidad en baja con actividad estable o en suba (desacople); electrificación ferroviaria.",
         desfavorable="Emisiones en suba por más camión; dependencia total de combustibles fósiles.",
         umbrales="OMI (estrategia 2023): cero emisiones netas del transporte marítimo hacia 2050, con puntos de "
                  "control de -20 a -30 % en 2030 y -70 a -80 % en 2040 respecto de 2008. OACI: meta "
                  "aspiracional de cero neto en 2050 (2022) y CORSIA.",
         sesgos="El CO2 por habitante castiga a países de tránsito o con hubs aéreos; el inventario nacional "
                "excluye búnker internacional.",
         gobernanza="Riesgo regulatorio: el mercado de carbono de la UE incluye el transporte marítimo desde "
                    "2024 y el mecanismo de ajuste en frontera; afecta la competitividad de las rutas.",
         evolucion="10-20 años: combustibles alternativos (GNL, metanol, amoníaco), camiones eléctricos y de "
                   "hidrógeno; 5 años: caída de 2020 y rebote.",
         fuentes="EDGAR vía Banco Mundial, OCDE (emisiones marítimas y aéreas), ITF, OMI, OACI.",
         temporalidad="rezagado",
         vacios="Combustibles alternativos por país: sin base abierta comparable."),
    dict(n=29, nombre="Resiliencia climática de nodos (inundaciones, sequías fluviales, tormentas)",
         definicion="Exposición de puertos, vías navegables, rutas, puentes y aeropuertos a eventos climáticos "
                    "extremos (inundación, bajante de ríos, ciclones, calor extremo) y capacidad de volver a operar "
                    "rápido. Representa riesgo físico de la red y su tendencia con el cambio climático. Es "
                    "estratégico porque las bajantes y las tormentas ya cortan corredores enteros (granos, "
                    "combustibles) y porque la infraestructura que se construye hoy opera en el clima de 2050.",
         metricas="De facto: personas afectadas y muertes por desastres climáticos (EM-DAT, ya en el proyecto); "
                  "carga fluvial y km de vías navegables (sensibles a bajantes); días de cierre de puerto. "
                  "Estructural: puertos con terminal petrolera (exposición a tormentas y derrames), razón "
                  "mantenimiento / inversión. Compuesto: ND-GAIN vulnerabilidad y preparación (paso "
                  "macroeconómico). Simples: eventos y afectados. Compuesto: exposición de activos.",
         formula="Exposición = activos logísticos en zona de amenaza / activos totales; MTTR = días hasta "
                 "recuperar el volumen mensual previo al evento; afectados por 100.000 hab. con promedio móvil de "
                 "5 años (los desastres son eventos raros y una ventana anual engaña).",
         favorable="Baja exposición, redundancia de nodos, mantenimiento y planes de adaptación con presupuesto.",
         desfavorable="Nodos críticos expuestos sin alternativa, eventos recurrentes con MTTR largo, mantenimiento "
                      "diferido.",
         umbrales="Sin umbral internacional para nodos logísticos; percentiles del panel con promedio de 5 años. "
                  "ND-GAIN tiene su propia escala.",
         sesgos="EM-DAT registra desastres a escala país y con umbral de impacto (sesgo hacia eventos grandes y "
                "países con buen registro); no indica qué nodo se afectó.",
         gobernanza="Planificación territorial, códigos de diseño, seguros y presupuestos de adaptación; revela "
                    "si el Estado anticipa o reacciona. Afecta la estabilidad del abasto regional (combustibles, "
                    "alimentos) y el orden territorial (aislamiento de regiones).",
         evolucion="5 años: bajantes del Paraná (2021-2022), del Rin (2018 y 2022) y del Misisipi (2022); "
                   "sequía del canal de Panamá (2023-2024); colapso del puente Key de Baltimore (2024, no "
                   "climático pero muestra el efecto de un nodo único). 20 años: más frecuencia de extremos. "
                   "Señal temprana: más días de restricción de calado o de cierre por año.",
         fuentes="EM-DAT (CRED, ya en el proyecto), ND-GAIN (paso macroeconómico), ITF/OCDE, autoridades "
                 "portuarias e hidrovías, IMF PortWatch (disrupciones por puerto).",
         temporalidad="estructural",
         vacios="Exposición por nodo y días de cierre: sin base abierta. IMF PortWatch (escalas, toneladas, concentración entre puertos y disrupciones) ya tiene lector, pero el servidor ArcGIS que lo sirve rechaza las consultas por cupo compartido con todos sus usuarios; se reintenta en cada corrida mensual."),
    dict(n=30, nombre="Capacidad de logística inversa, reacondicionamiento y gestión de envases",
         definicion="Capacidad del país para recuperar productos al final de su uso, envases y residuos y "
                    "devolverlos a la cadena (reuso, reacondicionamiento, reciclaje). Representa los flujos "
                    "físicos de retorno, que tienen su propia red de recolección, consolidación y tratamiento. Es "
                    "estratégico por la regulación de responsabilidad extendida del productor y porque los "
                    "materiales recuperados reducen dependencia de insumos importados.",
         metricas="De facto: aparatos eléctricos y electrónicos puestos en el mercado y RAEE recolectados, "
                  "reciclados y generados (kg por hab., OCDE); residuos municipales por habitante y % reciclado. "
                  "Normativo: leyes de responsabilidad extendida del productor y sistemas de depósito y retorno de "
                  "envases (1/0). Simples: kg por hab. Compuesto: tasa de recolección y de reciclaje.",
         formula="Tasa de recolección de RAEE = recolectados / puestos en el mercado (la directiva UE 2012/19 "
                 "usa el promedio de los 3 años previos en el denominador); % reciclaje = reciclado / tratado; "
                 "ventana anual.",
         favorable="Tasas de recolección y reciclaje altas y crecientes, reuso en aumento, sistemas de retorno "
                   "operativos.",
         desfavorable="Mucho puesto en el mercado y poco recolectado; disposición en relleno; sin regulación.",
         umbrales="Directiva UE de RAEE (2012/19/UE): recolección mínima del 65 % del peso promedio puesto en el "
                  "mercado en los tres años anteriores (desde 2019). Resto por percentiles.",
         sesgos="La OCDE cubre unos 50 países (sesgo hacia ingresos altos); el reciclaje informal no se registra "
                "y subestima la logística inversa en países en desarrollo.",
         gobernanza="Revela la capacidad de coordinar productores, municipios y recicladores (sistemas colectivos "
                    "de gestión) y de fiscalizar exportaciones de residuos (Convenio de Basilea).",
         evolucion="10-20 años: directivas de RAEE y envases en la UE, prohibición china de importar residuos "
                   "(2018) que redirigió flujos a otros países de Asia. Señal temprana: aumento de lo puesto en el "
                   "mercado sin aumento de la recolección.",
         fuentes="OCDE (Waste - e-waste, Municipal waste), Global E-waste Monitor (UNITAR-UIT), Convenio de "
                 "Basilea (informes nacionales), Eurostat.",
         temporalidad="rezagado",
         vacios="Global E-waste Monitor (cobertura mundial): no habilitado; solo OCDE."),
]


# ---------------------------------------------------------------------------
# Marco metodológico (texto del .md y del documento)
# ---------------------------------------------------------------------------
MARCO = """
## Marco metodológico

**Unidad, clave y corte.** País-año, clave `iso3` + `anio` (ISO 3166-1 alfa-3), la misma que el resto del
proyecto, desde 2000. Cada variable dice su alcance modal (marítimo, aéreo, terrestre o transversal), su año de
referencia (`ultimo_anio` y `paises_dato_reciente` en `variables_kpi.csv`) y su definición de corte (la de la
fuente, en la columna `descripcion`). Año de referencia recomendado para comparar: el último con dato para al
menos dos tercios de los países en cada variable. Excepciones conocidas: LPI solo en las ediciones 2007, 2010, 2012,
2014, 2016, 2018 y 2023 (se toma de la fuente 66 del Banco Mundial; el WDI rotula la de 2023 como 2022), Doing Business solo hasta 2019 y Enterprise Surveys con un año
distinto por país.

**Tipo de dato (siempre visible, nunca mezclado sin decirlo).**
- *observado*: estadística oficial de volumen o stock (TEU, t-km, km de red, emisiones de inventario);
- *telemetria*: estimación de la OCDE a partir de posiciones AIS de buques y registros de vuelos; no la
  informa el país y por eso sirve para controlar el subreporte;
- *encuesta_empresas*: lo que informan las firmas en las Enterprise Surveys (días de aduana, robo, cortes);
- *percepcion*: lo que opinan operadores logísticos de otros países (LPI); trae intervalo de confianza;
- *caso_estandarizado*: un embarque hipotético fijo medido por expertos (Doing Business); mide la norma y
  la práctica habitual del caso, no la distribución real de embarques;
- *inventario*: conteo de nodos o flota (CIA World Factbook, con el año de cada dato).

**Tres planos por KPI (normativo, operativo, estructural).** Cada variable lleva su `plano`:
*normativo* (de iure: lo que exigen las reglas y trámites), *operativo* (de facto: lo que efectivamente
pasa) y *estructural* (dotación física, que cambia en años). El scoring de cada dimensión se publica con los
tres subpuntajes por separado y su brecha: **brecha normativo-operativa = puntaje normativo - puntaje
operativo**. Una brecha positiva grande es la contradicción clásica (normas modernas que no se cumplen); una
negativa indica operadores que compensan reglas malas. Del mismo modo, **capacidad nominal no es rendimiento**:
km, puertos y aeropuertos (estructural) nunca reemplazan a volúmenes, tiempos o percepción (operativo).

**Normalización a 0-100.**
1. Escala: los volúmenes se normalizan antes de puntuar (TEU por 1.000 hab., t-km por hab., km por km² de
   tierra, CO2 por t-km); un volumen absoluto mide tamaño, no desempeño, y queda como contexto (sentido 0).
2. Orientación: las de sentido -1 se invierten; las de sentido 0 no puntúan (contexto o rango).
3. Recorte en los percentiles 2,5 y 97,5 del año de referencia (winsorización) para que un hub extremo
   (Singapur, Hong Kong, Emiratos) no aplaste al resto; las distribuciones de tiempos y costos se pasan a
   logaritmo antes de recortar porque tienen cola larga.
4. Min-max a 0-100 contra ese rango mundial; como alternativa robusta, rango percentil. Las columnas `p25`,
   `mediana` y `p75` de `variables_kpi.csv` dan la distribución mundial del año de referencia, calculada sobre
   los datos (no son umbrales inventados).

**Ponderación e índices compuestos.** Base: pesos iguales entre variables de un KPI y entre KPI de una
dimensión, y pesos iguales entre los planos normativo y operativo; el estructural se informa aparte. Versión
"ejecución real": operativo 60 %, normativo 20 %, estructural 20 % (premia lo que pasa, no lo que se promete).
Versión "conservadora": percepción (LPI) y caso estandarizado (DB) pesan la mitad. El análisis de sensibilidad
compara las tres versiones y una por componentes principales, e informa cuántos puestos se mueve cada país: si
el orden cambia mucho, el puntaje no es robusto y se informa el rango, no un número.

**Desglose modal y control por geografía.** Cada dimensión 1 a 3 es un modo; las demás se calculan además por
modo donde la variable lo permite. Se mantienen visibles las asimetrías modales (por ejemplo, marítimo alto y
terrestre bajo = puerto moderno con accesos colapsados). Antes de comparar se controla por geografía: países
sin litoral (`es_sin_litoral`) no se puntúan en lo marítimo propio sino por su acceso a puertos de tránsito;
islas pequeñas no se puntúan en ferrocarril; la densidad de red se compara entre pares de densidad poblacional.

**Comparación internacional.** Pares = mismo perfil geográfico (sin litoral, costero, insular), rol (hub de
transbordo, origen-destino, alimentador) y región del Banco Mundial; el nivel de ingreso se usa solo para
describir pares, no como variable de desempeño (el pedido excluye la macroeconomía). Se informa la posición
entre pares y en el mundo, y si los intervalos del LPI se superponen se declaran indistinguibles.

**Datos faltantes, opacidad y subreporte.** No se imputan ceros. Se arrastra el último dato hasta 5 años con
marca de antigüedad (10 para Doing Business y Enterprise Surveys, que no se repiten seguido), y el puntaje
informa la antigüedad media de sus datos. Un KPI se calcula si tiene al menos 2/3 de sus variables y al menos
una operativa; si no, queda vacío y se informa. Banderas de opacidad: (a) país sin datos operativos propios y
solo con telemetría; (b) robo, huelgas o piratería sin dato = "sin información", nunca "cero incidentes";
(c) LPI con intervalo ancho (`lpi_ancho_intervalo` en el percentil 90 o más) = pocos evaluadores.

**Causalidad.** Las correlaciones entre países no prueban causalidad. En el análisis sistémico solo se usan
relaciones causales con mecanismo operativo documentado (por ejemplo, demora en aduana → dwell time en
terminal → congestión de patio → espera en rada) y se distinguen de asociaciones estructurales (geografía).

**Indicadores adelantados y rezagados.** Adelantados: tiempos de aduana y de puerto, congestión, huelgas,
licencias, conectividad y número de navieras, sanciones, inversión y mantenimiento. Rezagados: LPI (encuesta
cada varios años), emisiones, pérdidas por robo, reciclaje. Estructurales: red, nodos, flota, geografía.

**Efectos dominó (cascading delays) que el análisis sistémico debe seguir.** Puerto (espera en rada, dwell)
→ aduana (canal rojo, licencias) → acceso terrestre (turnos de camión, ferrocarril) → depósito → última milla;
y en sentido inverso, un paro de camioneros llena los patios y frena el puerto. Las tensiones a explicitar:
más inspección aduanera vs. velocidad de despacho; concentración en un megahub (barato) vs. resiliencia;
gigantismo naval vs. calado y accesos; reserva de cabotaje (soberanía) vs. costo; descarbonización vs. costo
del flete.

**Contradicciones a vigilar (base de las futuras alertas tempranas).**
1. LPI infraestructura alto y LPI aduanas bajo (`lpi_brecha_infraestructura_menos_aduanas` en el percentil 90):
   puerto moderno con frontera lenta.
2. Pocas horas de cumplimiento en Doing Business y muchos días de despacho en Enterprise Surveys: norma
   digital, práctica discrecional.
3. Importar tarda mucho más que exportar (`db_asimetria_import_export_h` alta): barrera no arancelaria de
   procedimiento.
4. LSCI alto y transporte señalado como obstáculo grave por las empresas: conectividad marítima sin accesos
   terrestres.
5. Muchos TEU y pocas t-km ferroviarias o contenedores por tren: puerto que descarga todo al camión.
6. Carga aérea alta con capacidad carguera dedicada baja: dependencia de la bodega de pasajeros.
7. Programa OEA y control de la corrupción bajo, o pagos informales para licencias: certificación de papel.
8. Inversión en infraestructura con mantenimiento muy bajo (`razon_mantenimiento_inversion_vial` en el
   percentil 10): red nueva que se degrada.
9. Huelgas del transporte muy por encima del total de la economía: nodo crítico con conflictividad propia.
10. Mucho aparato electrónico puesto en el mercado y poca recolección: logística inversa inexistente.

**Lo que NO entra.** Siguiendo el pedido, no hay indicadores macroeconómicos ni financieros generales (PIB,
inflación, deuda, déficit, balanza comercial, IED, productividad agregada, competitividad general). La
inversión en infraestructura de transporte sí entra, como dotación física del sistema. La diversificación de
exportaciones, los términos de intercambio y ND-GAIN los baja el paso macroeconómico y acá solo se leen.
"""


def _lista(x):
    return ", ".join(str(k) for k in x)


FUENTE_NOMBRE = {"BM": "Banco Mundial", "OCDE": "OCDE / ITF", "OIT": "OIT ILOSTAT", "FACTBOOK": "CIA World Factbook",
                 "UNTF": "Encuesta Global ONU de Facilitación del Comercio", "TFA": "OMC, base del AFC",
                 "PORTWATCH": "FMI PortWatch"}
FUENTE_BM = {1: "Doing Business", 2: "WDI", 13: "Enterprise Surveys", 66: "Logistics Performance Index"}


def tabla_variables(cobertura, panel_cols):
    filas = []
    for v in VARIABLES_DESCARGA:
        c = cobertura.loc[v["columna"]] if v["columna"] in cobertura.index else None
        fuente = FUENTE_NOMBRE[v["fuente"]]
        if v["fuente"] == "BM":
            fuente += f" ({FUENTE_BM[v['fuente_bm']]})"
        filas.append({
            "kpi": _lista(v["kpi"]), "variable": v["columna"], "origen": "descarga nueva", "fuente": fuente,
            "codigo": v["codigo"], "filtro": "; ".join(f"{k}={w}" for k, w in v["filtro"].items()),
            "unidad": v["unidad"], "sentido": v["sentido"], "plano": v["plano"], "tipo_dato": v["tipo"],
            "descripcion": v["descripcion"],
            **({} if c is None else c.to_dict()),
        })
    for col, (kpis, origen) in EXISTENTES.items():
        filas.append({"kpi": _lista(kpis), "variable": col, "origen": f"ya en el proyecto: {origen}",
                      "descripcion": "" if col in panel_cols or col in ("n_organizaciones_clave", "metro_km")
                      or "factbook" in origen else "AVISO: no está en el panel"})
    for concepto, kpis in OTROS_HILOS.items():
        filas.append({"kpi": _lista(kpis), "variable": concepto, "origen": "otro paso del proyecto (se lee, no se baja)"})
    for col, (kpis, unidad, sentido, formula) in DERIVADAS.items():
        filas.append({"kpi": _lista(kpis), "variable": col, "origen": "calculada (vista v_pais_logistica)",
                      "unidad": unidad, "sentido": sentido, "descripcion": formula})
    t = pd.DataFrame(filas)
    t["_k"] = t.kpi.str.split(",").str[0].astype(int)
    return t.sort_values(["_k", "origen", "variable"], kind="stable").drop(columns="_k")


def tabla_kpis(variables):
    filas = []
    for k in KPIS:
        n = k["n"]
        vars_k = variables[variables.kpi.str.split(", ").apply(lambda ks: str(n) in ks)]
        nuevas = vars_k[vars_k.origen == "descarga nueva"]
        filas.append({
            "kpi": n, "dimension": DIMENSIONES[DIMENSION_KPI[n]], "modo": MODO_KPI.get(n, "transversal"),
            "nombre": k["nombre"],
            "A_definicion": k["definicion"], "B_metricas": k["metricas"], "B_formula": k["formula"],
            "C_favorable": k["favorable"], "C_desfavorable": k["desfavorable"], "C_umbrales": k["umbrales"],
            "C_sesgos_limitaciones": k["sesgos"], "D_gobernanza_excom": k["gobernanza"],
            "E_evolucion": k["evolucion"], "F_fuentes": k["fuentes"], "temporalidad": k["temporalidad"],
            "variables": "; ".join(vars_k.variable), "n_variables": len(vars_k), "n_descargadas": len(nuevas),
            "planos_con_dato": ", ".join(sorted(set(nuevas.plano.dropna()))),
            "vacios_de_datos": k["vacios"],
        })
    return pd.DataFrame(filas)


def escribir_matriz(carpeta, cobertura, panel_cols):
    carpeta = Path(carpeta)
    variables = tabla_variables(cobertura, panel_cols)
    kpis = tabla_kpis(variables)
    variables.to_csv(carpeta / "variables_kpi.csv", index=False)
    kpis.to_csv(carpeta / "matriz_maestra_30_kpi.csv", index=False)
    with pd.ExcelWriter(carpeta / "matriz_maestra_30_kpi.xlsx", engine="openpyxl") as x:
        kpis.to_excel(x, sheet_name="Matriz_30_KPI", index=False)
        variables.to_excel(x, sheet_name="Variables", index=False)
        pd.DataFrame({"tipo_dato": list(TIPOS_DATO), "significado": list(TIPOS_DATO.values())}).to_excel(
            x, sheet_name="Tipos_de_dato", index=False)
        pd.DataFrame({"plano": list(PLANOS), "significado": list(PLANOS.values())}).to_excel(
            x, sheet_name="Planos", index=False)
        for hoja in x.sheets.values():
            for col in hoja.columns:
                hoja.column_dimensions[col[0].column_letter].width = min(
                    60, max(10, max(len(str(c.value or "")) for c in col[:40]) * 0.9))
            hoja.freeze_panes = "B2"

    md = ["# Matriz maestra de 30 KPI logísticos, aduaneros y multimodales", "",
          "Proyecto *Country Logistics, Trade & Supply Chain Intelligence*. Archivo generado por "
          "`logistica_excom/extraer_logistica_excom.py` desde `matriz_kpi.py` (no editar a mano).", "",
          f"- {len(kpis)} KPI en {len(DIMENSIONES)} dimensiones; "
          f"{(variables.origen == 'descarga nueva').sum()} variables nuevas descargadas, "
          f"{variables.origen.str.startswith('ya en').sum()} que el proyecto ya tenía, "
          f"{variables.origen.str.startswith('otro paso').sum()} conceptos de otros pasos y "
          f"{variables.origen.str.startswith('calculada').sum()} calculadas.",
          "- Detalle por variable (código, filtro, plano, tipo de dato, países con dato, años, distribución "
          "mundial p25/mediana/p75): `variables_kpi.csv` y la hoja *Variables* de `matriz_maestra_30_kpi.xlsx`.",
          "- Cómo se actualiza: `python logistica_excom/extraer_logistica_excom.py` (desde `etl/`) baja los datos a "
          "`datos/pais_logi_*_anual.csv` (clave iso3 + anio) y reescribe esta matriz; después "
          "`paso3_dimensiones_nuevas.py` los suma al panel y `modelo_unificado/construir_master.py` a la base "
          "(tablas `hecho_pais_logi_*`, vista `v_pais_logistica` con las calculadas). La rutina mensual lo hace sola.",
          "", MARCO.strip(), "",
          "## Resumen de la matriz", "",
          "| KPI | Dimensión | Modo | Indicador | Variables (nuevas) | Planos con dato | Temporalidad |",
          "|---|---|---|---|---|---|---|"]
    for _, r in kpis.iterrows():
        md.append(f"| {r.kpi} | {r.dimension} | {r.modo} | {r.nombre} | {r.n_variables} ({r.n_descargadas}) | "
                  f"{r.planos_con_dato or '-'} | {r.temporalidad} |")
    md += ["", "## Fichas por KPI", ""]
    for _, r in kpis.iterrows():
        md += [f"### {r.kpi}. {r.nombre}", f"*{r.dimension} · {r.modo}*", "",
               f"- **A. Conceptualización.** {r.A_definicion}",
               f"- **B. Variables y métricas.** {r.B_metricas} Fórmula: {r.B_formula}",
               f"- **C. Interpretación.** Favorable: {r.C_favorable} Desfavorable: {r.C_desfavorable} "
               f"Referencias: {r.C_umbrales} Limitaciones: {r.C_sesgos_limitaciones}",
               f"- **D. Gobernanza y política EXCOM.** {r.D_gobernanza_excom}",
               f"- **E. Evolución.** {r.E_evolucion}",
               f"- **F. Fuentes.** {r.F_fuentes}",
               f"- **Variables en la base:** `{'`, `'.join(r.variables.split('; '))}`",
               f"- **Vacíos de datos:** {r.vacios_de_datos}", ""]
    (carpeta / "MATRIZ_MAESTRA_30_KPI.md").write_text("\n".join(md), encoding="utf-8")
    print(f"   -> matriz: {len(kpis)} KPI, {len(variables)} filas de variables "
          f"(MATRIZ_MAESTRA_30_KPI.md, matriz_maestra_30_kpi.csv/.xlsx, variables_kpi.csv)")
