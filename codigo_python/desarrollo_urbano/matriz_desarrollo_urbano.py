"""
MATRIZ MAESTRA DE LOS 30 KPI URBANOS, TERRITORIALES, EDILICIOS Y DE HABITABILIDAD (fuente única de verdad).

Proyecto "Country Urban Development, Real Estate & Spatial Intelligence" (diciembre 2026). Primera instrucción
del pedido: la matriz maestra y un marco metodológico reproducible, sin analizar todavía un país concreto.
Exclusión explícita del pedido: nada de PIB, inflación, deuda, déficit, comercio, IED ni competitividad general.

De acá salen:
  - VARIABLES_DESCARGA: lo que baja extraer_desarrollo_urbano.py del Banco Mundial (Doing Business,
    Enterprise Surveys, WDI/JMP, PPI), de los ODS 11 de la ONU vía Our World in Data y de Eurostat.
  - VARIABLES_GHSL: agregados por país de los 11.422 centros urbanos del GHSL Urban Centre Database R2024A
    (Comisión Europea, JRC) que el proyecto ya tenía bajado para el scorecard mundial (no se vuelve a bajar).
  - EXISTENTES / OTROS_HILOS / CIUDADES: variables que el KPI usa y ya están en el proyecto (panel, tablas de
    otros hilos, bases por ciudad): se nombran, no se duplican.
  - DERIVADAS: las que calcula la vista v_pais_desarrollo_urbano del master.
  - KPIS: la ficha de cada KPI (A conceptualización, B variables y métricas, C interpretación, D gobernanza y
    política urbana, E evolución, F fuentes), su escala espacial y sus vacíos de datos.
  - escribir_matriz(): MATRIZ_MAESTRA_30_KPI.md, matriz_maestra_30_kpi.csv, variables_kpi.csv y
    matriz_maestra_30_kpi.xlsx (con la cobertura real de cada variable).

Convenciones de cada variable:
  plano    iure  = norma, regulación o política formal (lo que está en el papel);
           facto = resultado físico u operativo observado (lo que pasa en el territorio);
           mixto = evaluación que combina norma y práctica (p. ej. Doing Business: caso estandarizado).
  sentido  +1 = más es mejor para un desarrollo urbano ordenado, habitable y resiliente; -1 = más es peor;
           0 = depende del rango o del contexto (se puntúa contra un rango de referencia, ver la ficha).
  tipo     caso_estandarizado (caso hipotético en la ciudad principal evaluado por expertos locales: Doing
           Business), encuesta (hogares o empresas), registro (estadística administrativa o censal),
           satelital (teledetección y SIG: GHSL, LCZ), modelado (estimación con modelo estadístico),
           politica (existencia de una política o plan: 1/0), autoevaluacion (lo informa el propio Estado).
  escala   escala espacial del dato de origen: ciudad_principal (Doing Business mide la ciudad de negocios
           más grande; en 11 países también la segunda), centros_urbanos (agregado de los centros urbanos
           GHSL del país), urbana_nacional (población urbana del país), ciudades_degurba (Eurostat: "ciudades"
           según el grado de urbanización), nacional.
"""

from pathlib import Path

import pandas as pd

DIMENSIONES = {
    1: "Planificación, zonificación y marco normativo",
    2: "Densidad, morfología y espacio público",
    3: "Vivienda, habitabilidad y tenencia",
    4: "Infraestructura básica y servicios urbanos",
    5: "Movilidad urbana y accesibilidad",
    6: "Gobernanza metropolitana y ejecución",
    7: "Calidad constructiva, innovación y patrimonio",
    8: "Sostenibilidad ambiental y resiliencia climática",
    9: "Cohesión socioespacial y seguridad urbana",
    10: "Transformación digital y madurez Smart City",
}
DIMENSION_KPI = {k: (k - 1) // 3 + 1 for k in range(1, 31)}

# Tablas de salida (archivo en datos/ -> tabla del master hecho_pais_urb_<clave>)
ARCHIVO_TABLA = {
    "normativa": "pais_urb_normativa_permisos_anual.csv",
    "servicios": "pais_urb_servicios_infraestructura_anual.csv",
    "ods11": "pais_urb_ods11_habitat_anual.csv",
    "europa": "pais_urb_habitabilidad_europa_anual.csv",
    "forma": "pais_urb_forma_urbana_ghsl_anual.csv",
}


def _v(kpi, columna, fuente, codigo, tabla, unidad, sentido, tipo, plano, escala, descripcion, **extra):
    return {"kpi": kpi if isinstance(kpi, list) else [kpi], "columna": columna, "fuente": fuente,
            "codigo": codigo, "tabla": tabla, "unidad": unidad, "sentido": sentido, "tipo": tipo,
            "plano": plano, "escala": escala, "descripcion": descripcion, **extra}


def _db(kpi, columna, codigo, unidad, sentido, descripcion, tabla="normativa", plano="mixto"):
    """Doing Business (Banco Mundial, base archivada): años DB2005-DB2020, el año del API es el de relevamiento
    (2019 = DB2020). Se discontinuó en 2021 tras irregularidades en DB2018-DB2020; su reemplazo (B-READY, 2024)
    todavía no tiene serie comparable en el API."""
    return _v(kpi, columna, "BM", codigo, tabla, unidad, sentido, "caso_estandarizado", plano, "ciudad_principal",
              descripcion, fuente_bm=1)


def _es(kpi, columna, codigo, unidad, sentido, descripcion, tabla="normativa"):
    """Enterprise Surveys (Banco Mundial, fuente 13): encuesta a empresas formales, una ola cada 3-6 años."""
    return _v(kpi, columna, "BM", codigo, tabla, unidad, sentido, "encuesta", "facto", "nacional", descripcion)


def _eu(kpi, columna, dataset, filtro, unidad, sentido, descripcion, tipo="encuesta", escala="ciudades_degurba"):
    """Eurostat (EU-SILC y residuos municipales): UE, AELC, candidatos; geo en ISO-2 de Eurostat."""
    return _v(kpi, columna, "EUROSTAT", dataset, "europa", unidad, sentido, tipo, "facto", escala, descripcion,
              filtro=filtro)


def _owid(kpi, columna, slug, columna_owid, unidad, sentido, tipo, plano, descripcion, rango=None):
    """Indicadores ODS de la base mundial de la ONU (UNSD), publicados por Our World in Data."""
    return _v(kpi, columna, "OWID", slug, "ods11", unidad, sentido, tipo, plano, "urbana_nacional", descripcion,
              columna_owid=columna_owid, rango=rango)


# ---------------------------------------------------------------------------
# Variables que se bajan (Banco Mundial, ODS vía OWID, Eurostat)
# ---------------------------------------------------------------------------
VARIABLES_DESCARGA = [
    # --- KPI 1: estabilidad y claridad de códigos
    _db(1, "calidad_regulaciones_edificacion_0_2", "IC.CNST.PRMT.QBR.XD.02.DB1619", "índice 0-2", +1,
        "Doing Business, índice de calidad de las regulaciones de edificación: normas accesibles en línea y "
        "requisitos de aprobación claros (lista de documentos, tasas, aprobaciones previas)", plano="iure"),
    # --- KPI 2: agilidad y previsibilidad de permisos
    _db(2, "permiso_obra_dias", "IC.CNST.PRMT.TM.DY", "días", -1,
        "Doing Business, días para obtener todos los permisos y conexiones de un depósito estándar"),
    _db(2, "permiso_obra_tramites", "IC.CNST.PRMT.PROC.NO", "número", -1,
        "Doing Business, cantidad de trámites para construir un depósito estándar"),
    _db(2, "permiso_obra_costo_pct_valor", "IC.CNST.PRMT.COST.WRH.VAL", "% del valor de la obra", -1,
        "Doing Business, costo de los trámites (% del valor del depósito)"),
    _db(2, "permiso_obra_puntaje_db_0_100", "IC.CNST.PRMT.DFRN.DB1619", "puntaje 0-100", +1,
        "Doing Business, puntaje de distancia a la frontera de 'manejo de permisos de construcción' "
        "(metodología DB16-20: tiempo, trámites, costo y control de calidad)"),
    _es(2, "permiso_obra_dias_encuesta_empresas", "IC.FRM.REG.BUS3", "días", -1,
        "Enterprise Surveys, días que tardó en obtenerse un permiso de construcción (lo que informan las empresas)"),
    _es([2, 18], "empresas_soborno_permiso_obra_pct", "IC.FRM.CORR.CORR8", "% de empresas", -1,
        "Enterprise Surveys, empresas a las que se les pidió un regalo o pago informal para un permiso de obra"),
    _es(2, "empresas_licencias_permisos_obstaculo_pct", "IC.FRM.REG.BUS5", "% de empresas", -1,
        "Enterprise Surveys, empresas que consideran las licencias y permisos un obstáculo importante"),
    # --- KPI 17: gestión del suelo (de facto)
    _es(17, "empresas_acceso_suelo_principal_obstaculo_pct", "IC.FRM.OBS.OBST2", "% de empresas", -1,
        "Enterprise Surveys, empresas que eligen el acceso al suelo como su principal obstáculo"),
    # --- KPI 18: alianzas público-privadas en infraestructura (volumen ejecutado)
    _v([18, 13], "inversion_privada_transporte_usd", "BM", "IE.PPI.TRAN.CD", "normativa", "US$ corrientes", 0,
       "registro", "facto", "nacional",
       "Inversión en proyectos de transporte con participación privada (base PPI): compromisos al cierre financiero"),
    _v([18, 10], "inversion_privada_agua_saneamiento_usd", "BM", "IE.PPI.WATR.CD", "normativa", "US$ corrientes",
       0, "registro", "facto", "nacional", "Inversión en agua y saneamiento con participación privada (base PPI)"),
    _v([18, 11], "inversion_privada_energia_usd", "BM", "IE.PPI.ENGY.CD", "normativa", "US$ corrientes", 0,
       "registro", "facto", "nacional", "Inversión en energía con participación privada (base PPI)"),
    # --- KPI 19: rigor y control de la seguridad edilicia
    _db(19, "control_calidad_edificacion_0_15", "IC.DCP.BQC.XD.015.DB1619", "índice 0-15", +1,
        "Doing Business, índice de control de calidad de la edificación (regulación, control antes, durante y "
        "después de la obra, régimen de responsabilidad y seguros, certificación profesional)"),
    _db(19, "control_calidad_antes_obra_0_1", "IC.CNST.PRMT.QCBC.XD.01.DB1619", "índice 0-1", +1,
        "Doing Business, revisión de planos por profesional habilitado antes de la obra", plano="iure"),
    _db(19, "control_calidad_durante_obra_0_3", "IC.CNST.PRMT.QCDC.XD.03.DB1619", "índice 0-3", +1,
        "Doing Business, inspecciones obligatorias durante la obra y si se hacen en la práctica"),
    _db(19, "control_calidad_despues_obra_0_3", "IC.CNST.PRMT.QCAC.XD.DB1619", "índice 0-3", +1,
        "Doing Business, inspección final y certificado de habitabilidad/final de obra"),
    _db(19, "regimen_responsabilidad_seguros_0_2", "IC.CNST.LIR.XD.02.DB1619", "índice 0-2", +1,
        "Doing Business, responsabilidad legal por defectos estructurales y seguro decenal o equivalente",
        plano="iure"),
    _db(19, "certificacion_profesional_0_4", "IC.CNST.PC.XD.04.DB1619", "índice 0-4", +1,
        "Doing Business, requisitos de calificación de quienes revisan planos e inspeccionan obras", plano="iure"),
    # --- KPI 10: agua y saneamiento urbano
    _v(10, "agua_gestion_segura_urbana_pct", "BM", "SH.H2O.SMDW.UR.ZS", "servicios", "% de la población urbana",
       +1, "modelado", "facto", "urbana_nacional",
       "Agua potable gestionada de forma segura en zonas urbanas: fuente mejorada en la vivienda, disponible "
       "cuando se necesita y libre de contaminación (OMS/UNICEF JMP, ODS 6.1.1)"),
    _v(10, "saneamiento_gestion_segura_urbano_pct", "BM", "SH.STA.SMSS.UR.ZS", "servicios",
       "% de la población urbana", +1, "modelado", "facto", "urbana_nacional",
       "Saneamiento gestionado de forma segura en zonas urbanas: excretas tratadas en el lugar o fuera de él "
       "(OMS/UNICEF JMP, ODS 6.2.1)"),
    _es(10, "empresas_falta_agua_pct", "IC.FRM.INFRA.IN17", "% de empresas", -1,
        "Enterprise Surveys, empresas que sufrieron faltantes de agua (continuidad del servicio)", tabla="servicios"),
    # --- KPI 11: confiabilidad energética
    _v(11, "electricidad_acceso_urbano_pct", "BM", "EG.ELC.ACCS.UR.ZS", "servicios", "% de la población urbana",
       +1, "modelado", "facto", "urbana_nacional", "Acceso a electricidad en zonas urbanas (ODS 7.1.1)"),
    _v(11, "perdidas_transmision_distribucion_pct", "BM", "EG.ELC.LOSS.ZS", "servicios", "% de la producción",
       -1, "registro", "facto", "nacional",
       "Pérdidas de electricidad en transmisión y distribución (técnicas y no técnicas: conexiones irregulares)"),
    _db(11, "saidi_horas_cliente_anio", "IC.ELC.SAID.XD.DB1619", "horas por cliente por año", -1,
        "Doing Business, duración media de cortes por cliente (SAIDI) en la ciudad principal", tabla="servicios",
        plano="facto"),
    _db(11, "saifi_cortes_cliente_anio", "IC.ELC.SAIF.XD.DB1619", "cortes por cliente por año", -1,
        "Doing Business, frecuencia media de cortes por cliente (SAIFI) en la ciudad principal", tabla="servicios",
        plano="facto"),
    _db(11, "confiabilidad_suministro_tarifas_0_8", "IC.ELC.RSTT.XD.08.DB1619", "índice 0-8", +1,
        "Doing Business, índice de confiabilidad del suministro y transparencia de tarifas", tabla="servicios"),
    _db([11, 2], "conexion_electrica_dias", "IC.ELC.TIME", "días", -1,
        "Doing Business, días para obtener una conexión eléctrica permanente para un depósito nuevo",
        tabla="servicios"),
    _es(11, "empresas_cortes_electricos_mes", "IC.FRM.INFRA.IN2", "cortes por mes", -1,
        "Enterprise Surveys, cantidad de cortes eléctricos en un mes típico", tabla="servicios"),
    # --- KPI 26: seguridad urbana (percepción de empresas)
    _es(26, "empresas_delito_obstaculo_pct", "IC.FRM.CRM.CRIME8", "% de empresas", -1,
        "Enterprise Surveys, empresas que consideran el delito, el robo y el desorden un obstáculo importante",
        tabla="servicios"),
    # --- ODS 11 (ONU) vía Our World in Data
    _owid(7, "vivienda_inadecuada_urbana_pct", "share-of-urban-population-living-in-inadequate-housing",
          "_11_1_1__en_lnd_indqthsng__all_areas_or_breakdown_by_cities_not_available__all_areas",
          "% de la población urbana", -1, "encuesta", "facto",
          "Población urbana en vivienda inadecuada (ODS 11.1.1: costo excesivo, hacinamiento o carencias)",
          rango=(0, 100)),
    _owid(13, "acceso_conveniente_transporte_publico_pct", "share-of-city-residents-with-convenient-access-to-public-transport",
          "public_transport_access", "% de la población de las ciudades", +1, "satelital", "facto",
          "Población de las ciudades a menos de 500 m a pie de una parada de baja capacidad o 1 km de una de alta "
          "capacidad (ODS 11.2.1, ONU-Hábitat; promedio de las ciudades relevadas)", rango=(0, 100)),
    _owid(12, "poblacion_servida_recoleccion_residuos_pct", "proportion-of-population-served-by-municipal-waste-collection",
          "_11_6_1__en_ref_wascol", "% de la población", +1, "registro", "facto",
          "Población servida por recolección de residuos municipales (ODS 11.6.1)", rango=(0, 100)),
    _owid(21, "gasto_patrimonio_cultural_natural_usd_ppa_hab", "expenditure-on-cultural-and-natural-heritage-per-capita",
          "_11_4_1__gb_xpd_culnat_pbpv", "US$ PPA por habitante", +1, "registro", "facto",
          "Gasto público y privado por habitante en preservación del patrimonio cultural y natural (ODS 11.4.1)"),
    _owid([3, 16], "es_politica_urbana_nacional", "urban-policies-population-dynamics", "_11_a_1__sd_cpa_uprdp",
          "1/0", +1, "politica", "iure",
          "Tiene política urbana nacional o plan de desarrollo regional que responde a la dinámica poblacional, "
          "asegura desarrollo territorial equilibrado y amplía el espacio fiscal local (ODS 11.a.1)", rango=(0, 1)),
    _owid([22, 16], "gobiernos_locales_estrategia_riesgo_pct", "local-gov-disaster-strategies", "_13_1_3__sg_dsr_sils",
          "% de los gobiernos locales", +1, "autoevaluacion", "iure",
          "Gobiernos locales con estrategia de reducción del riesgo de desastres alineada con la nacional "
          "(ODS 11.b.2 / 13.1.3, Monitor de Sendai)", rango=(0, 100)),
    # --- Eurostat: ciudades (grado de urbanización DEG1) de Europa
    _eu(7, "hacinamiento_ciudades_pct", "ilc_lvho05d", {"deg_urb": "DEG1", "unit": "PC"}, "% de la población", -1,
        "Tasa de hacinamiento en ciudades (EU-SILC: menos habitaciones que el mínimo según la composición del hogar)"),
    _eu(7, "privacion_severa_vivienda_ciudades_pct", "ilc_mdho06d", {"deg_urb": "DEG1", "unit": "PC"},
        "% de la población", -1,
        "Privación severa de vivienda en ciudades: hacinamiento más al menos una carencia (techo con goteras, "
        "sin baño ni ducha, sin inodoro interior, vivienda oscura)"),
    _eu(7, "sobrecarga_costo_vivienda_ciudades_pct", "ilc_lvho07d", {"deg_urb": "DEG1", "unit": "PC"},
        "% de la población", -1,
        "Población de ciudades que destina más del 40 % de su ingreso disponible a la vivienda (asequibilidad)"),
    _eu(24, "ruido_vecinos_calle_ciudades_pct", "ilc_mddw04", {"deg_urb": "DEG1", "unit": "PC", "rskpovth": "TOTAL"},
        "% de la población", -1, "Población de ciudades que declara ruido de vecinos o de la calle"),
    _eu(24, "contaminacion_suciedad_ciudades_pct", "ilc_mddw05",
        {"deg_urb": "DEG1", "unit": "PC", "rskpovth": "TOTAL"}, "% de la población", -1,
        "Población de ciudades que declara contaminación, suciedad u otros problemas ambientales en su zona"),
    _eu(26, "delito_vandalismo_zona_ciudades_pct", "ilc_mddw06", {"deg_urb": "DEG1", "unit": "PC", "rskpovth": "TOTAL"},
        "% de la población", -1, "Población de ciudades que declara delito, violencia o vandalismo en su zona"),
    _eu(12, "residuos_municipales_generados_kg_hab", "env_wasmun", {"wst_oper": "GEN", "unit": "KG_HAB"},
        "kg por habitante", -1, "Residuos municipales generados por habitante (Eurostat; la tabla logística trae la "
        "serie OCDE como residuos_municipales_kg_hab)", tipo="registro", escala="nacional"),
    _eu(12, "residuos_municipales_reciclados_kg_hab", "env_wasmun", {"wst_oper": "RCY", "unit": "KG_HAB"},
        "kg por habitante", +1, "Residuos municipales reciclados (material) por habitante", tipo="registro",
        escala="nacional"),
    _eu(12, "residuos_municipales_relleno_kg_hab", "env_wasmun", {"wst_oper": "DSP_L_OTH", "unit": "KG_HAB"},
        "kg por habitante", -1, "Residuos municipales dispuestos en relleno u otra disposición final por habitante",
        tipo="registro", escala="nacional"),
]

# ---------------------------------------------------------------------------
# Agregados por país del GHSL Urban Centre Database R2024A (11.422 centros urbanos de 50.000 hab. o más).
# Cálculo en extraer_desarrollo_urbano.py; años = épocas del GHSL (1975-2025 cada 5; décadas para el clima).
# Agregación: sumas para conteos y superficies; promedios ponderados por población (pob) o por superficie
# construida (bus) para proporciones e índices. Todo es "centros urbanos": excluye periferias y pueblos.
# ---------------------------------------------------------------------------
def _g(kpi, columna, unidad, sentido, descripcion, codigos, plano="facto"):
    return _v(kpi, columna, "GHSL", codigos, "forma", unidad, sentido, "satelital", plano, "centros_urbanos",
              descripcion)


VARIABLES_GHSL = [
    _g(4, "n_centros_urbanos", "número", 0, "Centros urbanos GHSL del país (delimitación 2025, ≥ 50.000 hab.)",
       "ID_UC_G0"),
    _g(4, "poblacion_centros_urbanos", "habitantes", 0, "Población dentro de los centros urbanos", "GH_POP_TOT"),
    _g(4, "densidad_centros_urbanos_hab_km2", "hab/km²", 0,
       "Población / superficie de los centros urbanos (límites fijos de 2025: la serie mide densificación interna)",
       "GH_POP_TOT, GC_UCA_KM2"),
    _g(4, "densidad_neta_construida_hab_ha", "hab por ha construida", 0,
       "Población / superficie construida (huella de edificios) de los centros urbanos", "GH_POP_TOT, GH_BUS_TOT"),
    _g(4, "superficie_construida_m2_hab", "m² por habitante", 0, "Superficie construida total por habitante",
       "GH_BUS_TOT, GH_POP_TOT"),
    _g(4, "consumo_suelo_tasa_anual_pct", "% anual", 0,
       "Tasa de consumo de suelo: ln(construido_t / construido_t-10) / 10, últimos 10 años", "GH_BUS_TOT"),
    _g(4, "crecimiento_poblacion_centros_tasa_anual_pct", "% anual", 0,
       "Tasa de crecimiento poblacional de los centros: ln(pob_t / pob_t-10) / 10", "GH_POP_TOT"),
    _g(4, "ratio_consumo_suelo_crecimiento_poblacion", "razón", 0,
       "ODS 11.3.1 calculado sobre el conjunto de centros del país: consumo de suelo / crecimiento poblacional "
       "en 10 años (1 = equilibrio; > 1 expansión del suelo más rápida que la población)", "GH_BUS_TOT, GH_POP_TOT"),
    _g(4, "altura_media_edificacion_m", "m", 0, "Altura media de lo construido (2020), ponderada por población",
       "GH_BUH_AVG"),
    _g(4, "residencial_8_pisos_o_mas_pct", "% de la superficie residencial", 0,
       "Superficie residencial en edificación de 8 pisos o más (verticalización, 2020)", "GH_BUT_S11-S13"),
    _g(4, "residencial_1_2_pisos_pct", "% de la superficie residencial", 0,
       "Superficie residencial en edificación de 1-2 pisos (tejido de baja altura, 2020)", "GH_BUT_S11-S13"),
    _g(6, "construido_no_residencial_pct", "% de la superficie construida", 0,
       "Superficie construida no residencial / total (aproximación a la mixtura funcional; óptimo intermedio)",
       "GH_BUS_NRE, GH_BUS_TOT"),
    _g(6, "superficie_no_residencial_m2_hab", "m² por habitante", 0, "Superficie construida no residencial por habitante",
       "GH_BUS_NRE, GH_POP_TOT"),
    _g(5, "verdor_medio_ndvi", "NDVI (0-1)", +1, "Verdor medio (NDVI) en el área construida, ponderado por población",
       "GR_AVG_GRN"),
    _g(5, "poblacion_zonas_verdor_alto_pct", "% de la población de los centros", +1,
       "Población que vive en zonas de verdor alto (umbral de ONU-Hábitat por zona agroecológica)", "SD_POP_HGR"),
    _g(23, "altura_dosel_arboreo_m", "m", +1, "Altura media del dosel arbóreo en el área construida (2020)",
       "GR_CTH_AVG"),
    _g(23, "dias_estres_termico_utci32", "días por año", -1,
       "Días por año (promedio de la década) con índice térmico universal UTCI > 32 °C (estrés por calor fuerte)",
       "CL_UTC_T32"),
    _g(23, "lcz_compacto_pct", "% del área de los centros", 0,
       "Zonas climáticas locales compactas (alta, media y baja altura: LCZ 1-3), 2025", "CL_LCZ_A01-A03"),
    _g(23, "lcz_abierto_bajo_pct", "% del área de los centros", 0,
       "Zona climática local abierta de baja altura (LCZ 6, tejido suburbano), 2025", "CL_LCZ_A06"),
    _g(23, "lcz_pavimentado_pct", "% del área de los centros", -1,
       "Zona climática local de roca o pavimento (LCZ E, superficie impermeable sin edificar), 2025", "CL_LCZ_A15"),
    _g(23, "lcz_arbolado_pct", "% del área de los centros", +1,
       "Zonas climáticas locales de árboles densos o dispersos (LCZ A y B), 2025", "CL_LCZ_A11-A12"),
    _g(30, "lcz_industria_pesada_pct", "% del área de los centros", 0,
       "Zona climática local de industria pesada (LCZ 10): suelo industrial dentro de los centros, candidato a "
       "reconversión o a conflicto de usos, 2025", "CL_LCZ_A10"),
    _g([21, 30], "construido_antes_1975_pct", "% de la superficie construida", 0,
       "Superficie construida cuya época dominante es anterior a 1975 (parque edilicio antiguo)", "GH_AGE_S75"),
    _g([4, 30], "construido_2015_2025_pct", "% de la superficie construida", 0,
       "Superficie construida cuya época dominante es 2015-2025 (expansión o renovación reciente)", "GH_AGE_S25"),
    _g(22, "poblacion_inundacion_fluvial_100a_pct", "% de la población de los centros", -1,
       "Población expuesta a inundación fluvial con período de retorno de 100 años", "EX_100_POP"),
    _g(22, "poblacion_inundacion_fluvial_10a_pct", "% de la población de los centros", -1,
       "Población expuesta a inundación fluvial con período de retorno de 10 años", "EX_010_POP"),
    _g(22, "construido_inundacion_fluvial_100a_pct", "% de la superficie construida", -1,
       "Superficie construida expuesta a inundación fluvial de 100 años", "EX_100_BUS"),
    _g(22, "poblacion_inundacion_costera_100a_pct", "% de la población de los centros", -1,
       "Población expuesta a inundación costera de 100 años", "EX_CF1_POP"),
    _g(22, "poblacion_cota_menor_10m_pct", "% de la población de los centros", -1,
       "Población en zona costera de baja elevación (< 10 m sobre el nivel del mar)", "EX_L05_POP, EX_L10_POP"),
    _g(19, "poblacion_sismo_mmi6_pct", "% de la población de los centros", 0,
       "Población expuesta a sacudida sísmica de intensidad Mercalli modificada ≥ 6 (amenaza de referencia: "
       "contexto para exigir normas sismorresistentes, no desempeño)", "EX_E06-E10_POP"),
    _g(27, "poblacion_acceso_hospital_1km_pct", "% de la población de los centros", +1,
       "Población a menos de 1 km de un hospital (healthsites.io/OpenStreetMap), 2025", "HL_POP_HOS"),
    _g(27, "poblacion_acceso_farmacia_1km_pct", "% de la población de los centros", +1,
       "Población a menos de 1 km de una farmacia (healthsites.io/OpenStreetMap), 2025", "HL_POP_PHA"),
    _g(27, "hospitales_x100k_hab_centros", "por 100.000 hab.", +1,
       "Hospitales mapeados por 100.000 habitantes de los centros urbanos, 2024", "HL_FCL_HOS"),
    _g(27, "acceso_hospital_ciudad_principal_pct", "% de la población", +1,
       "Población a menos de 1 km de un hospital en el centro urbano más poblado", "HL_POP_HOS"),
    _g(27, "acceso_hospital_resto_centros_pct", "% de la población", +1,
       "Población a menos de 1 km de un hospital en el resto de los centros urbanos", "HL_POP_HOS"),
    _g(4, "poblacion_centros_intermedios_pct", "% de la población de los centros", 0,
       "Población de centros urbanos de menos de 1 millón / población de todos los centros (peso de las ciudades "
       "intermedias)", "GH_POP_TOT"),
    _g([13, 15], "densidad_vial_km_km2", "km por km²", 0,
       "Largo de calles y caminos (OpenStreetMap) / superficie de los centros, 2024", "IN_ROA_LEN, GC_UCA_KM2"),
    _g([10, 11, 12, 13, 27, 29], "cisi_infraestructura_critica", "índice 0-1", +1,
       "Índice espacial de infraestructura crítica (CISI, Nirandjan et al. 2022, sobre OpenStreetMap): densidad "
       "de activos de energía, transporte, agua, residuos, telecomunicaciones, salud y educación; ponderado por "
       "población, 2020", "IN_CIS_ALL"),
    _g(11, "cisi_energia", "índice 0-1", +1, "CISI, sector energía (2020)", "IN_CIS_ENE"),
    _g(13, "cisi_transporte", "índice 0-1", +1, "CISI, sector transporte (2020)", "IN_CIS_TRA"),
    _g(10, "cisi_agua", "índice 0-1", +1, "CISI, sector agua (2020)", "IN_CIS_WAT"),
    _g(12, "cisi_residuos", "índice 0-1", +1, "CISI, sector residuos (2020)", "IN_CIS_WAS"),
    _g(29, "cisi_telecomunicaciones", "índice 0-1", +1, "CISI, sector telecomunicaciones (2020)", "IN_CIS_TEL"),
    _g(27, "cisi_salud", "índice 0-1", +1, "CISI, sector salud (2020)", "IN_CIS_HEA"),
    _g(27, "cisi_educacion", "índice 0-1", +1, "CISI, sector educación (2020)", "IN_CIS_EDU"),
    _g(20, "co2_residencial_t_hab_centros", "t CO₂ por habitante por año", -1,
       "Emisiones de CO₂ del sector residencial (EDGAR) por habitante de los centros: demanda operativa del parque "
       "(depende también del clima)", "EM_CO2_RES"),
]

# Variables que ya están en el proyecto: columna -> (KPI, origen)
EXISTENTES = {
    "poblacion_urbana_pct": ([4], "demografia_poblacional (ONU WPP)"),
    "poblacion_urbana_degurba_pct": ([4], "demografia_poblacional (grado de urbanización, GHSL vía OWID)"),
    "crecimiento_urbano_pct": ([4], "demografia_poblacional"),
    "primacia_ciudad_mayor_pct_urbana": ([4, 16], "demografia_poblacional"),
    "poblacion_aglomeraciones_1m_pct": ([4], "demografia_poblacional"),
    "densidad_hab_km2": ([4], "panel base (Banco Mundial)"),
    "poblacion_urbana_en_tugurios_pct": ([9], "demografia_poblacional (ODS 11.1.1, ONU-Hábitat)"),
    "agua_basica_urbana_pct": ([10], "salud_epidemiologica (OMS/UNICEF JMP)"),
    "saneamiento_basico_urbano_pct": ([10], "salud_epidemiologica (OMS/UNICEF JMP)"),
    "pm25_exposicion_urbana_ugm3": ([24], "salud_epidemiologica (OMS, ODS 11.6.2)"),
    "pm25_exposicion_media_ugm3": ([24], "salud_epidemiologica (OMS)"),
    "mortalidad_contaminacion_aire_estandarizada_x100k": ([24], "salud_epidemiologica (OMS)"),
    "dias_indice_calor_mayor_35": ([23], "salud_epidemiologica"),
    "mortalidad_transito_x100k": ([14, 15], "salud_epidemiologica (OMS, ODS 3.6.1)"),
    "homicidios_intencionales_x100k": ([26], "panel (UNODC vía Banco Mundial)"),
    "gini": ([25], "panel base (Banco Mundial)"),
    "banda_ancha_fija_x100": ([29], "fuentes_nuevas, tecnología (UIT)"),
    "usuarios_internet_pct": ([29], "fuentes_nuevas, tecnología (UIT)"),
    "suscripciones_celular_x100_hab": ([29], "fuentes_nuevas, tecnología (UIT)"),
    "efectividad_gobierno": ([16], "fuentes_nuevas, gobernanza (WGI)"),
    "calidad_regulatoria": ([1, 18], "fuentes_nuevas, gobernanza (WGI)"),
    "indice_control_corrupcion": ([18], "fuentes_nuevas, gobernanza (WGI)"),
    "muertes_desastres_climaticos": ([22], "fuentes_nuevas, emisiones y clima (EM-DAT)"),
    "personas_afectadas_desastres_climaticos": ([22], "fuentes_nuevas, emisiones y clima (EM-DAT)"),
}

# Variables de tablas de otros hilos (no se bajan acá)
OTROS_HILOS = {
    "registro_propiedad_* (calidad de la administración de tierras 0-30, confiabilidad de la infraestructura "
    "registral y catastral 0-8, transparencia de la información 0-6, cobertura geográfica 0-8, resolución de "
    "disputas de tierras 0-8, igualdad de acceso, tiempo, costo y trámites)": (
        [8, 28], "estado_derecho (hecho_pais_jur_civil, Doing Business 'Registering property')"),
    "documentación de la tenencia de la tierra (ODS 1.4.2)": ([8], "estado_derecho (ODS 1.4.2 vía OWID)"),
    "km de metro/subte por país y por millón de habitantes": ([13], "metro_ciudades (hecho_pais_metro)"),
    "red vial y ferroviaria nacional, Doing Business comercio y LPI": ([13, 14], "logistica_excom (otro hilo)"),
    "residuos_municipales_kg_hab (OCDE, países fuera de la UE)": ([12], "logistica_excom/datos/pais_logi_sostenibilidad_anual.csv"),
}

# Bases del proyecto a escala de ciudad que alimentan el análisis intraurbano (no entran al panel por país)
CIUDADES = {
    "Scorecard UNDRR de 375 ciudades de +2 M (Esencial 4 desarrollo urbano y códigos; 5 servicios ecosistémicos; "
    "8 infraestructura)": ([1, 19, 22, 10], "riesgo_ciudades_mundo/datos/puntajes_mundo.csv (modelo, confianza baja) "
                                            "y consultas/scorecard_undrr/alta_confianza (90 ciudades con evidencia)"),
    "Índices de enfoques urbanos (producción del riesgo, vulnerabilidad, metabolismo, gobernanza) y subíndice de "
    "precariedad habitacional": ([9, 16, 22, 25], "enfoques_urbanos/datos/indices_enfoques.csv"),
    "Tugurios y déficit habitacional por municipio (Brasil, Colombia, México, Perú, CABA)": (
        [7, 9], "enfoques_urbanos/datos/vivienda_municipal.csv"),
    "Metro por ciudad (km, estaciones, pasajeros)": ([13], "metro_ciudades/datos/metro_ciudades.csv"),
    "Pérdidas por desastres y gasto municipal en gestión del riesgo (16 ciudades latinoamericanas)": (
        [22, 16], "riesgo_ciudades/"),
}

# Calculadas por la vista v_pais_desarrollo_urbano del master: columna -> (KPI, unidad, sentido, fórmula)
DERIVADAS = {
    "brecha_permiso_obra_encuesta_menos_db_dias": (
        [2], "días", -1, "permiso_obra_dias_encuesta_empresas - permiso_obra_dias (mismo año o último DB): "
                         "distancia entre el caso estandarizado y lo que viven las empresas"),
    "brecha_saneamiento_vs_agua_segura_urbana_pp": (
        [10], "puntos porcentuales", -1, "agua_gestion_segura_urbana_pct - saneamiento_gestion_segura_urbano_pct "
                                         "(redes cloacales y tratamiento rezagados respecto del agua)"),
    "brecha_acceso_hospital_principal_resto_pp": (
        [27], "puntos porcentuales", 0, "acceso_hospital_ciudad_principal_pct - acceso_hospital_resto_centros_pct "
                                        "(asimetría entre la ciudad principal y las intermedias)"),
    "residuos_municipales_reciclados_pct": (
        [12], "% de lo generado", +1, "100 × reciclados / generados (kg por habitante, Eurostat)"),
    "residuos_municipales_relleno_pct": (
        [12], "% de lo generado", -1, "100 × relleno y otra disposición / generados (Eurostat)"),
    "inversion_privada_infraestructura_urbana_usd": (
        [18], "US$ corrientes", 0, "transporte + agua y saneamiento + energía con participación privada (PPI)"),
    "es_brecha_codigo_control": (
        [1, 19], "1/0", -1, "1 si calidad de regulaciones = 2 (máxima) y control de calidad < 10 de 15: norma clara "
                            "con fiscalización débil"),
}

# ---------------------------------------------------------------------------
# Fichas de los 30 KPI
# ---------------------------------------------------------------------------
# Campos: n, nombre, escala (espacial), A definición, B métricas (de iure / de facto, simples / compuestos),
# formula, C favorable / desfavorable / referencias / modelos urbanos / limitaciones, D gobernanza,
# E evolución, F fuentes, temporalidad (adelantado/rezagado/estructural), vacios.
KPIS = [
    dict(n=1, nombre="Estabilidad y claridad de códigos de edificación y uso de suelo",
         escala="nacional (marco) y municipal (código); Doing Business mide la ciudad principal",
         definicion="Grado en que las reglas que dicen qué, cuánto y cómo se puede construir en cada parcela (código "
                    "de edificación, código urbanístico o de planeamiento, zonificación, indicadores FOT/FOS, alturas, "
                    "retiros) son públicas, inteligibles, estables en el tiempo y aplicadas de manera uniforme. "
                    "Representa la previsibilidad normativa del suelo: el insumo básico de todo cálculo de "
                    "factibilidad inmobiliaria y de toda planificación de infraestructura.",
         metricas="De iure: índice de calidad de las regulaciones de edificación (Doing Business, 0-2: normas "
                  "disponibles en línea y requisitos claros); existencia de código urbanístico vigente y "
                  "digitalizado; antigüedad del código. De facto: cantidad de modificaciones, excepciones o "
                  "convenios urbanísticos por año (a nivel municipal; sin base internacional); calidad regulatoria "
                  "general (WGI). Simple: índice DB. Compuesto: índice de estabilidad = norma clara × (1 - tasa de "
                  "excepciones). Escala: municipal; el promedio nacional es una mezcla de códigos distintos.",
         formula="estabilidad = calidad_regulaciones (0-2 → 0-100) ajustada por excepciones/año cuando hay registro "
                 "municipal; es_brecha_codigo_control = norma clara con control < 10/15",
         favorable="Código único, publicado, consolidado, con cambios por revisión programada (cada 5-10 años) y "
                   "excepciones raras y motivadas.",
         desfavorable="Normas dispersas, interpretaciones discrecionales, reformas frecuentes o excepciones "
                      "negociadas caso por caso (urbanismo por convenio).",
         umbrales="Sin estándar numérico internacional. Referencia práctica: DB = 2 en 89 % de los países de "
                  "ingreso alto en 2019 (56 de 63; 29 % en los de ingreso bajo; cálculo propio). Modelos: Europa compacta con planes de largo plazo y códigos estables; "
                  "Estados Unidos con zonificación euclidiana rígida pero predecible; megalópolis latinoamericanas y "
                  "asiáticas con códigos modernos y alta tasa de excepciones o de informalidad que los vuelve "
                  "parcialmente irrelevantes.",
         sesgos="Doing Business evalúa la ciudad principal y un depósito estándar, no la vivienda ni las ciudades "
                "intermedias. Claridad no es calidad: un código claro puede ser excluyente (lotes mínimos grandes "
                "que encarecen la vivienda).",
         gobernanza="Revela si el Estado local gobierna el suelo con reglas o con negociación. La inestabilidad "
                    "aumenta el riesgo regulatorio de los proyectos (plazo y prima de riesgo), favorece a "
                    "quienes tienen acceso a la excepción y alimenta la conflictividad vecinal y judicial.",
         evolucion="Tendencia estructural a códigos de base digital y por desempeño (form-based codes); cambios "
                   "coyunturales con cada gestión. Señal temprana: aumento de excepciones o de amparos judiciales "
                   "contra obras.",
         fuentes="Banco Mundial Doing Business 2015-2020 y B-READY 2024 (Business Location); WGI; boletines "
                 "oficiales municipales y digestos; OCDE (Land-use Governance Survey 2017); colegios profesionales.",
         temporalidad="adelantado",
         vacios="Excepciones y modificaciones de código por municipio: no hay base comparable entre países. B-READY "
                "2024 no está en el API del Banco Mundial."),
    dict(n=2, nombre="Agilidad, digitalización y previsibilidad de permisos de obra y habilitaciones",
         escala="ciudad principal (DB) y nacional (encuesta a empresas)",
         definicion="Tiempo, costo y cantidad de pasos para pasar de un proyecto a una obra habilitada y conectada, "
                    "y qué tan predecible es ese plazo. Es el principal cuello de botella operativo del "
                    "desarrollo inmobiliario y una medida directa de la capacidad administrativa municipal.",
         metricas="De iure/caso estandarizado: días, trámites y costo (% del valor) del permiso de obra y de la "
                  "conexión eléctrica (Doing Business). De facto: días que informan las empresas (Enterprise Surveys), "
                  "% de empresas a las que se pidió un pago informal por el permiso, % que ve las licencias como "
                  "obstáculo. Métrica compuesta de previsibilidad: dispersión de plazos (P90/P50) cuando hay "
                  "registro municipal de expedientes. Brecha de implementación = días encuesta - días DB.",
         formula="brecha_permiso_obra_encuesta_menos_db_dias = días (empresas) - días (DB); puntaje DB 0-100",
         favorable="Cuartil más rápido del mundo en Doing Business 2019 (≤ 102 días y ≤ 12 trámites, cálculo propio "
                   "sobre 185 países), ventanilla única digital con plazos legales y "
                   "silencio positivo controlado; brecha encuesta-DB cercana a cero.",
         desfavorable="Cuartil más lento (≥ 184 días o ≥ 17 trámites en 2019), trámites secuenciales en varias "
                      "agencias, pagos informales frecuentes, "
                      "plazos impredecibles.",
         umbrales="Sin estándar internacional: se compara con la mediana de pares (región, ingreso) en el último "
                  "relevamiento DB, calculada en la base. Agilidad sin control es un riesgo: leer siempre junto al KPI 19.",
         sesgos="El caso DB es un depósito de dos pisos, no un edificio de vivienda en altura ni un loteo. "
                "Doing Business se discontinuó en 2021 por irregularidades en ediciones 2018-2020: usar como serie "
                "histórica, no como dato actual. Enterprise Surveys solo encuesta empresas formales.",
         gobernanza="Mide la capacidad técnica y la digitalización del municipio. Plazos largos encarecen el suelo "
                    "(costo financiero), empujan a la informalidad y a la construcción sin permiso, y concentran "
                    "el mercado en desarrolladores grandes que pueden absorber la demora.",
         evolucion="Reformas de ventanilla única en 2005-2019 redujeron plazos en muchos países; la pandemia aceleró "
                   "la tramitación digital. Señal temprana: aumento de expedientes en trámite o de obras "
                   "clausuradas.",
         fuentes="Banco Mundial Doing Business (IC.CNST.*, IC.ELC.TIME), Enterprise Surveys (IC.FRM.REG.BUS3, "
                 "CORR8, BUS5), B-READY; registros municipales de expedientes; portales de trámites.",
         temporalidad="adelantado",
         vacios="Plazos reales por municipio y por tipo de obra (vivienda): solo registros locales."),
    dict(n=3, nombre="Cobertura y rigor de planes maestros, ordenamiento territorial y reserva de suelo",
         escala="nacional (ley y política), metropolitana y municipal (planes)",
         definicion="Existencia, vigencia y cumplimiento de instrumentos que ordenan dónde y cómo crece la ciudad: "
                    "ley nacional de ordenamiento territorial, política urbana nacional, planes metropolitanos y "
                    "municipales con perímetro urbano, reserva de suelo para vivienda social, equipamiento, "
                    "infraestructura y protección ambiental.",
         metricas="De iure: política urbana nacional (ODS 11.a.1, 1/0); ley de ordenamiento territorial; % de "
                  "municipios con plan aprobado y vigente (< 10 años). De facto: ratio consumo de suelo / "
                  "crecimiento poblacional (ODS 11.3.1, KPI 4) como prueba de si el plan contiene la expansión; "
                  "% de suelo urbanizado fuera del perímetro previsto (requiere SIG municipal). Compuesto: índice de "
                  "cobertura × cumplimiento.",
         formula="cobertura_planes = municipios con plan vigente / municipios; cumplimiento = 1 - expansión fuera "
                 "del perímetro / expansión total",
         favorable="Política urbana nacional activa, planes metropolitanos con fuerza legal y expansión contenida "
                   "(ratio ODS 11.3.1 ≤ 1).",
         desfavorable="Planes desactualizados o meramente indicativos; urbanización que precede al plan; "
                      "reserva de suelo inexistente.",
         umbrales="ONU-Hábitat recomienda planificar la extensión urbana con anticipación (trazado de arterias y "
                  "reservas antes de la ocupación). Modelos: Europa (planes vinculantes, cinturones verdes); "
                  "Estados Unidos (planes locales, expansión por mercado); América Latina y Asia (planes formales con "
                  "baja capacidad de control).",
         sesgos="Tener un plan no es aplicarlo: el ODS 11.a.1 es una autodeclaración 1/0 y casi todos los países "
                "declaran tenerla.",
         gobernanza="Muestra si el Estado anticipa o persigue al crecimiento. Sin reserva de suelo, la vivienda "
                    "social se localiza en la periferia barata, se encarece la infraestructura y se profundiza la "
                    "segregación (KPI 25).",
         evolucion="Ola de políticas urbanas nacionales tras Hábitat III (2016). Señal temprana: aprobación de "
                   "loteos fuera de plan o rezonificaciones masivas.",
         fuentes="ONU-Hábitat/OCDE Global State of National Urban Policy; ODS 11.a.1 (UNSD vía OWID); leyes "
                 "nacionales; secretarías de planeamiento; Lincoln Institute; Atlas of Urban Expansion.",
         temporalidad="adelantado",
         vacios="% de municipios con plan vigente: no hay base internacional; ODS 11.3.2 (participación en la "
                "planificación) requiere unstats.un.org."),
    dict(n=4, nombre="Densidad poblacional óptima, compacidad vs. expansión descontrolada (urban sprawl)",
         escala="centro urbano (GHSL), agregada al país; barrio y manzana en análisis local",
         definicion="Cuánta gente vive por unidad de suelo urbanizado y cómo cambia esa relación cuando la ciudad "
                    "crece. Representa la eficiencia con que se usa el suelo y la infraestructura: densidades muy "
                    "bajas encarecen redes y transporte; muy altas sin servicios saturan la infraestructura y el "
                    "espacio público.",
         metricas="De facto (satelital): densidad de los centros urbanos (hab/km²), densidad neta construida "
                  "(hab/ha construida), m² construidos por habitante, tasa de consumo de suelo, ratio ODS 11.3.1, "
                  "altura media y % de superficie residencial en 8+ o 1-2 pisos, peso de ciudades intermedias. "
                  "Contexto: % urbano, primacía y aglomeraciones de +1 M (hilo demográfico). Simple: densidad. "
                  "Compuesto: índice de compacidad (densidad, ratio 11.3.1 y verticalización).",
         formula="LCR = ln(Urb_t/Urb_t-10)/10; PGR = ln(Pob_t/Pob_t-10)/10; ODS 11.3.1 = LCR/PGR; densidad = Pob/km²",
         favorable="Densidad media-alta con espacio público suficiente; ratio 11.3.1 cercano a 1 o menor; "
                   "densificación en corredores de transporte.",
         desfavorable="Ratio 11.3.1 > 1,5 sostenido (el suelo crece mucho más rápido que la población) o caída "
                      "continua de la densidad; también densidad extrema sin redes (hacinamiento).",
         umbrales="ONU-Hábitat (cinco principios del barrio sostenible, 2014): al menos 15.000 hab/km² (150 hab/ha). "
                  "ODS 11.3.1: 1 = equilibrio. Modelos: ciudad compacta europea (densidad media, alta continuidad); "
                  "expansión estadounidense (densidad baja, suburbio monofuncional); megalópolis asiáticas (densidad "
                  "muy alta y verticalización); latinoamericanas con centro denso y periferias extensas de baja altura. "
                  "Los valores de cada modelo se leen en la base (GHSL), no se fijan a priori.",
         sesgos="El GHSL usa límites de centro urbano fijos en 2025: la serie mide densificación dentro de ese "
                "límite, no la expansión hacia afuera (para eso, el ratio 11.3.1). La densidad media oculta "
                "barrios hacinados y vacíos urbanos. El ratio 11.3.1 es inestable si la población casi no crece.",
         gobernanza="Revela si el Estado orienta el crecimiento (DOT, infill) o lo deja al mercado de suelo barato. "
                    "La expansión dispersa traslada costos a futuro (redes, transporte, mantenimiento) y erosiona "
                    "el suelo productivo y los ecosistemas periurbanos.",
         evolucion="Tendencia estructural mundial a la caída de la densidad (Atlas of Urban Expansion, Lincoln "
                   "Institute/NYU); verticalización en Asia y en centros latinoamericanos. Señal temprana: aceleración "
                   "de la superficie construida sin crecimiento poblacional.",
         fuentes="GHSL Urban Centre Database R2024A (JRC); ONU WPP; ODS 11.3.1 (ONU-Hábitat); Atlas of Urban "
                 "Expansion; censos; catastros municipales.",
         temporalidad="estructural (la forma urbana cambia lento)",
         vacios="Densidad por barrio y manzana: requiere censo georreferenciado de cada país."),
    dict(n=5, nombre="Cantidad, calidad y accesibilidad a espacio público y áreas verdes por habitante",
         escala="centro urbano (satelital), barrio (accesibilidad a 300 m)",
         definicion="Superficie de plazas, parques, calles y espacios abiertos de uso público, su calidad (sombra, "
                    "equipamiento, mantenimiento) y la proporción de población que llega caminando. Sostiene la "
                    "salud, la regulación térmica y la vida social del barrio.",
         metricas="De facto: verdor medio (NDVI) del área construida y % de población en zonas de verdor "
                  "alto (GHSL). Normativo: % de suelo cedido para espacio público en "
                  "loteos. Métricas de referencia: m² de verde público por habitante; % de la población a ≤ 300 m de "
                  "un espacio verde de 0,5-1 ha; ODS 11.7.1 (% del área construida que es espacio abierto público).",
         formula="m² verde/hab = superficie de espacios verdes públicos / población; accesibilidad = pob a ≤ 300 m / pob",
         favorable="Verdor alto y bien distribuido; acceso peatonal universal a un espacio verde cercano.",
         desfavorable="Déficit concentrado en barrios densos o informales; espacio verde privado (no público).",
         umbrales="OMS Europa (2016): acceso a un espacio verde de al menos 0,5-1 ha a ≤ 300 m lineales. Regla "
                  "3-30-300 (Konijnendijk, 2021). ONU-Hábitat: 15-20 % del suelo urbano para espacio abierto público "
                  "y 30 % para calles. El '9 m²/hab de la OMS' citado con frecuencia no es una norma de la OMS.",
         sesgos="El NDVI mide vegetación, no acceso público (incluye jardines privados, campos de golf y baldíos). "
                "Clima: en zonas áridas el NDVI es bajo aunque haya plazas; comparar dentro de zonas climáticas.",
         gobernanza="Mide la capacidad de exigir cesiones de suelo y de mantener lo público. El déficit se "
                    "correlaciona con la segregación (KPI 25) y con la isla de calor (KPI 23).",
         evolucion="Pérdida de verde en las periferias que se densifican; programas de parques lineales y "
                   "renaturalización post-pandemia. Señal temprana: ocupación de espacios verdes por vivienda o "
                   "estacionamiento.",
         fuentes="GHSL (verdor, R2024A), ODS 11.7.1 (ONU-Hábitat, unstats.un.org), OMS Europa, OpenStreetMap, "
                 "catastros de espacios verdes municipales.",
         temporalidad="estructural",
         vacios="ODS 11.7.1 (espacio abierto público) requiere habilitar unstats.un.org; m² de verde público por "
                "habitante solo en registros municipales."),
    dict(n=6, nombre="Diversidad de usos del suelo (mixtura funcional) y vitalidad de corredores urbanos",
         escala="barrio y corredor (ideal), centro urbano (aproximación satelital)",
         definicion="Convivencia de vivienda, comercio, servicios, oficinas y equipamiento en un mismo tejido. La "
                    "mixtura reduce viajes, da vitalidad a las calles (fachadas activas) y sostiene la ciudad de "
                    "proximidad o de 15 minutos.",
         metricas="De facto: % de superficie construida no residencial y m² no residenciales por habitante (GHSL); "
                  "índice de entropía de usos (Shannon normalizado) por celda o barrio; % de planta baja con uso "
                  "comercial en corredores. De iure: % del suelo zonificado como uso mixto.",
         formula="Entropía H = -Σ p_j·ln(p_j) / ln(k), con p_j = superficie del uso j y k usos (0 = monofuncional, "
                 "1 = mezcla perfecta)",
         favorable="Mezcla equilibrada (entropía alta a escala de barrio); corredores con planta baja activa.",
         desfavorable="Zonificación monofuncional: dormitorios periféricos y centros que se vacían de noche.",
         umbrales="ONU-Hábitat (2014): al menos 40 % de la superficie construida para usos económicos y bloques "
                  "monofuncionales < 10 %. Modelos: centro europeo mixto; suburbio estadounidense monofuncional; "
                  "ciudades latinoamericanas con mixtura informal alta.",
         sesgos="La proporción residencial/no residencial del GHSL es una aproximación gruesa (no distingue "
                "comercio de industria ni el uso por piso). Óptimo intermedio: ni 0 ni 100.",
         gobernanza="Revela el paradigma del código (euclidiano vs mixto). La mixtura sostiene comercio local y "
                    "empleo cercano; la monofuncionalidad multiplica viajes y congestión.",
         evolucion="Vaciamiento de áreas de oficinas post-pandemia y reconversión a vivienda. Señal temprana: "
                   "locales vacíos en corredores.",
         fuentes="GHSL (superficie residencial/no residencial), catastros con uso por parcela, OpenStreetMap, "
                 "registros de habilitaciones comerciales.",
         temporalidad="intermedio",
         vacios="Entropía de usos por barrio: requiere catastro con uso por parcela o OSM procesado por ciudad."),
    dict(n=7, nombre="Déficit habitacional cuantitativo y cualitativo (estado edilicio y hacinamiento)",
         escala="hogar y vivienda (censo, encuesta), agregado urbano nacional",
         definicion="Viviendas que faltan para que cada hogar tenga la suya (cuantitativo) y viviendas existentes que "
                    "requieren mejora, ampliación o servicios (cualitativo). Mide la brecha entre parque y "
                    "necesidades, y su asequibilidad.",
         metricas="De facto: déficit cuantitativo (hogares - viviendas aptas, incluye allegamiento y viviendas "
                  "irrecuperables); cualitativo (materiales precarios, sin servicios, hacinamiento > 3 personas por "
                  "cuarto); % de población urbana en vivienda inadecuada (ODS 11.1.1); en Europa hacinamiento, "
                  "privación severa y sobrecarga del costo (> 40 % del ingreso) en ciudades. Unidades: viviendas, % "
                  "de hogares.",
         formula="Déficit cuantitativo = hogares + hogares allegados - viviendas aptas; cualitativo = viviendas "
                 "recuperables con al menos una carencia",
         favorable="Déficit en descenso y concentrado en lo cualitativo (mejorable); sobrecarga de costo baja.",
         desfavorable="Déficit cuantitativo creciente, allegamiento, alquileres que superan el 40 % del ingreso.",
         umbrales="ONU-Hábitat: hacinamiento = más de 3 personas por cuarto habitable. Eurostat: sobrecarga = gasto "
                  "en vivienda > 40 % del ingreso disponible.",
         sesgos="Cada país define déficit a su manera (no comparable sin armonizar); los censos son decenales. El "
                "promedio nacional oculta que el déficit se concentra en periferias y asentamientos.",
         gobernanza="Mide la eficacia de la política habitacional y del mercado de suelo. Déficit alto alimenta "
                    "ocupaciones, informalidad y conflictividad; la sobrecarga de costo desplaza hogares (gentrificación).",
         evolucion="Crisis de asequibilidad desde 2015 en grandes ciudades de ingreso alto; en América Latina el "
                   "déficit cualitativo pesa más que el cuantitativo. Señal temprana: aumento del alquiler / ingreso.",
         fuentes="Censos de población y vivienda, encuestas de hogares, BID (déficit habitacional en América Latina), "
                 "ONU-Hábitat (ODS 11.1.1), Eurostat EU-SILC, OCDE Affordable Housing Database.",
         temporalidad="rezagado",
         vacios="Déficit cuantitativo armonizado entre países: no existe; la base municipal del proyecto cubre "
                "Brasil, Colombia, México, Perú y CABA."),
    dict(n=8, nombre="Seguridad jurídica de la tenencia, regularización dominial y modernización catastral",
         escala="nacional (registro y catastro); parcela",
         definicion="Certeza de que el ocupante puede usar, transferir e hipotecar su inmueble, y calidad del "
                    "sistema que lo documenta (registro de la propiedad y catastro). Condición para el crédito, la "
                    "inversión y la captura de valor del suelo.",
         metricas="De iure: calidad de la administración de tierras (DB 0-30) y sus subíndices (confiabilidad de la "
                  "infraestructura, transparencia, cobertura geográfica, resolución de disputas, igualdad de acceso). "
                  "De facto: % de adultos con documentación de tenencia que percibe su derecho como seguro (ODS "
                  "1.4.2); % de parcelas urbanas registradas y mapeadas; tiempo y costo de registrar.",
         formula="cobertura catastral = parcelas mapeadas y registradas / parcelas totales",
         favorable="Cobertura total de parcelas privadas registradas y mapeadas en la ciudad principal y en el país; "
                   "registro digital y público.",
         desfavorable="Registro parcial, superposición de títulos, disputas largas; tenencia informal masiva.",
         umbrales="DB: cobertura geográfica 8/8 = todas las parcelas privadas registradas y mapeadas.",
         sesgos="Variables bajadas por el hilo jurídico (registro_propiedad_*): no se duplican acá. DB mide la "
                "ciudad principal.",
         gobernanza="Revela la capacidad de administrar el territorio y cobrar impuestos sobre la propiedad. La "
                    "inseguridad de la tenencia frena la inversión en vivienda, alimenta desalojos y conflictos.",
         evolucion="Digitalización de registros y catastros desde 2000; programas de titulación masiva. Señal "
                   "temprana: aumento de disputas o de ventas sin escritura.",
         fuentes="Banco Mundial Doing Business (Registering property), ODS 1.4.2 (Prindex/UN-Habitat), registros de "
                 "la propiedad, catastros nacionales, FIG.",
         temporalidad="estructural",
         vacios="% de parcelas urbanas registradas por país: no hay base comparable abierta."),
    dict(n=9, nombre="Asentamientos informales, precariedad urbana y capacidad de integración barrial",
         escala="urbana nacional (ODS 11.1.1), centro urbano (satelital), barrio",
         definicion="Población que vive en barrios surgidos fuera de la norma (tierra sin título, sin trazado ni "
                    "servicios formales) o en tugurios, y capacidad del Estado de integrarlos con infraestructura, "
                    "regularización y equipamiento sin expulsar a sus habitantes.",
         metricas="De facto: % de población urbana en tugurios (ODS 11.1.1; hilo demográfico); conteo de "
                  "barrios y hogares en registros nacionales (p. ej. RENABAP en Argentina, favelas IBGE). De iure: "
                  "ley de integración socio-urbana, presupuesto de mejoramiento de barrios.",
         formula="Tugurio (ONU-Hábitat) = hogar urbano que carece de al menos uno de: agua mejorada, saneamiento "
                 "mejorado, espacio suficiente (≤ 3 personas por cuarto), vivienda durable, tenencia segura",
         favorable="Proporción baja y en caída por integración (no por desalojo); programas con continuidad.",
         desfavorable="Crecimiento de la mancha informal en zonas de riesgo (KPI 22); desalojos sin relocalización.",
         umbrales="ODS 11.1: asegurar acceso a vivienda adecuada y mejorar los barrios marginales a 2030.",
         sesgos="El ODS 11.1.1 es modelado con encuestas espaciadas. La zona climática local 'construcción liviana "
                "de baja altura' (LCZ 7) se probó como aproximación satelital y se descartó: el mapa mundial casi no "
                "la detecta (0 % en India). La informalidad se subregistra en censos y catastros.",
         gobernanza="Mide la brecha entre ciudad formal e informal y la capacidad de urbanizar ex post. Afecta la "
                    "cohesión social, la salud y el riesgo de desastres; también la viabilidad de proyectos vecinos.",
         evolucion="Proporción mundial en caída lenta, números absolutos en alza en África y el sur de Asia. Señal "
                   "temprana: nuevas tomas en suelo vacante o inundable.",
         fuentes="ONU-Hábitat (ODS 11.1.1), GHSL LCZ (Demuzere et al. 2022), censos, RENABAP, IBGE, DANE, Slum "
                 "Dwellers International, enfoques_urbanos del proyecto.",
         temporalidad="rezagado",
         vacios="Mapeo de asentamientos informales armonizado: no existe a escala mundial."),
    dict(n=10, nombre="Cobertura y continuidad de redes de agua potable, cloacas y drenaje pluvial",
         escala="urbana nacional (JMP), centro urbano (CISI), barrio",
         definicion="Proporción de la población urbana conectada a agua segura y a saneamiento con tratamiento, "
                    "continuidad del servicio y capacidad de evacuar la lluvia. Es la infraestructura que habilita "
                    "o bloquea la densificación.",
         metricas="De facto: agua y saneamiento gestionados de forma segura en zonas urbanas (JMP, %); servicios "
                  "básicos (ya en el proyecto); % de empresas con faltantes de agua; CISI agua. Brecha saneamiento "
                  "vs agua (puntos). Métricas locales: horas de servicio por día, km de red pluvial por km², % de "
                  "aguas residuales tratadas (ODS 6.3.1).",
         formula="brecha = agua segura urbana - saneamiento seguro urbano (pp)",
         favorable="Agua y saneamiento seguros cerca del acceso universal (meta ODS 6.1 y 6.2), servicio continuo (24 h), "
                   "tratamiento de efluentes.",
         desfavorable="Cloacas rezagadas respecto del agua (efluentes a napas y cursos), cortes estacionales.",
         umbrales="ODS 6.1 y 6.2: acceso universal a 2030. JMP define 'gestión segura' por escalera de servicio.",
         sesgos="La serie 'gestión segura' falta en muchos países (requiere datos de calidad de agua); CISI mide "
                "densidad de activos en OpenStreetMap, no servicio.",
         gobernanza="Revela capacidad de inversión y de operación de los prestadores; condiciona la factibilidad de "
                    "nuevos desarrollos (cupo de conexión).",
         evolucion="Aumento de cobertura de agua más rápido que de cloacas; estrés hídrico creciente. Señal "
                   "temprana: restricciones de conexión para obras nuevas.",
         fuentes="OMS/UNICEF JMP vía Banco Mundial, Enterprise Surveys, GHSL CISI (Nirandjan et al. 2022), "
                 "entes reguladores de agua, IBNET.",
         temporalidad="intermedio",
         vacios="Continuidad (horas/día) y drenaje pluvial: sin base internacional; IBNET no habilitado."),
    dict(n=11, nombre="Confiabilidad energética urbana, alumbrado público y soterramiento de redes",
         escala="ciudad principal (DB SAIDI/SAIFI), urbana nacional",
         definicion="Acceso, frecuencia y duración de cortes eléctricos, pérdidas de red y calidad del alumbrado "
                    "y del tendido (aéreo o soterrado). Determina la habitabilidad, la seguridad nocturna y la "
                    "viabilidad de edificios en altura y de actividades productivas.",
         metricas="De facto: acceso urbano a electricidad (%), SAIDI (horas/cliente/año), SAIFI (cortes/cliente/año), "
                  "pérdidas de transmisión y distribución (%), cortes por mes que informan las empresas, CISI energía. "
                  "Mixto: índice de confiabilidad y transparencia de tarifas (DB 0-8), días para conectar. Locales: "
                  "% de alumbrado LED, km de red soterrada / total.",
         formula="SAIDI = Σ duración de interrupciones × clientes afectados / clientes totales; SAIFI = Σ clientes "
                 "interrumpidos / clientes totales (IEEE 1366)",
         favorable="SAIDI y SAIFI bajos y estables, pérdidas en descenso, acceso urbano universal.",
         desfavorable="Cortes frecuentes, pérdidas altas (conexiones irregulares), dependencia de generadores.",
         umbrales="Sin umbral internacional único: se compara con la mediana de pares; los reguladores europeos "
                  "(CEER) publican series comparables de SAIDI/SAIFI. ODS 7.1: acceso universal.",
         sesgos="DB mide la ciudad principal; el interior suele estar peor. Pérdidas mezclan técnica y robo.",
         gobernanza="Revela la salud del sector y la regulación. Afecta el costo de operación de edificios y la "
                    "seguridad (alumbrado).",
         evolucion="Electrificación casi universal en ciudades de ingreso medio; aumento de demanda por "
                   "refrigeración. Señal temprana: cortes en picos de calor.",
         fuentes="Banco Mundial (Doing Business Getting electricity, WDI, Enterprise Surveys), entes reguladores, "
                 "GHSL CISI.",
         temporalidad="intermedio",
         vacios="Alumbrado público y soterramiento: solo datos municipales."),
    dict(n=12, nombre="Gestión integral de residuos sólidos urbanos, recolección diferenciada y disposición final",
         escala="nacional y municipal",
         definicion="Cobertura de recolección, separación en origen, reciclaje y disposición final controlada de los "
                    "residuos municipales. Afecta salud, inundaciones (bocas de tormenta tapadas), suelo y clima.",
         metricas="De facto: población servida por recolección (ODS 11.6.1); kg/hab generados, reciclados y en "
                  "relleno (Eurostat); CISI residuos. Locales: % en disposición controlada vs basural a cielo "
                  "abierto, % de recolección diferenciada.",
         formula="% reciclado = reciclado / generado; ODS 11.6.1 = residuos recolectados y gestionados en "
                 "instalaciones controladas / generados",
         favorable="Recolección universal, reciclaje > 50 % y relleno en baja (jerarquía de residuos).",
         desfavorable="Basurales abiertos, quema, recolección parcial en barrios informales.",
         umbrales="UE: 55 % de preparación para reutilización y reciclaje de residuos municipales a 2025, 65 % a "
                  "2035 (Directiva 2018/851); ≤ 10 % a relleno en 2035 (Directiva 2018/850).",
         sesgos="Definición de residuo municipal varía; datos fuera de Europa escasos y autoinformados.",
         gobernanza="Mide capacidad operativa municipal y coordinación metropolitana (rellenos compartidos).",
         evolucion="Generación per cápita creciente con el ingreso. Señal temprana: saturación del relleno.",
         fuentes="ODS 11.6.1 (UNSD vía OWID), Eurostat env_wasmun, Banco Mundial What a Waste 2.0, GHSL CISI.",
         temporalidad="intermedio",
         vacios="What a Waste 2.0 (Banco Mundial) no está en el API habilitado; % de disposición controlada fuera de "
                "Europa."),
    dict(n=13, nombre="Cobertura, frecuencia e intermodalidad del transporte público masivo",
         escala="ciudad (ODS 11.2.1), red (metro), país",
         definicion="Proporción de población que vive cerca de una parada de transporte público, extensión de redes "
                    "de alta capacidad (metro, tren, BRT) y su integración tarifaria y física. Base de la "
                    "densificación orientada al transporte (DOT).",
         metricas="De facto: acceso conveniente al transporte público (ODS 11.2.1, %); km de metro por millón de "
                  "habitantes (metro_ciudades); CISI transporte; inversión privada en transporte. Locales: "
                  "frecuencia en hora pico, km de BRT, integración tarifaria (1/0).",
         formula="ODS 11.2.1 = población a ≤ 500 m de parada de baja capacidad o ≤ 1 km de alta capacidad / población",
         favorable="Acceso en el cuartil superior de sus pares, con frecuencias altas e integración tarifaria.",
         desfavorable="Cobertura alta en papel con frecuencias bajas, o redes radiales que no sirven a la periferia.",
         umbrales="ONU-Hábitat (ODS 11.2.1). Modelos: Europa y Asia oriental con redes densas; ciudades "
                  "estadounidenses dependientes del auto; América Latina con buses informales y BRT.",
         sesgos="11.2.1 mide proximidad, no frecuencia ni calidad. Informalidad de transporte no está mapeada.",
         gobernanza="Revela coordinación metropolitana (KPI 16) y capacidad de inversión. Habilita o impide la "
                    "densificación.",
         evolucion="Expansión de metros en Asia; BRT en América Latina. Señal temprana: caída de pasajeros.",
         fuentes="ODS 11.2.1 (ONU-Hábitat vía OWID), Wikipedia/UITP (metro_ciudades), GTFS, ITDP.",
         temporalidad="intermedio",
         vacios="Frecuencias y viajes (GTFS por ciudad): no agregados por país."),
    dict(n=14, nombre="Tiempos medios de desplazamiento casa-trabajo y congestión vial urbana",
         escala="ciudad y región metropolitana",
         definicion="Duración del viaje diario al trabajo y demoras por congestión. Integra el resultado de la forma "
                    "urbana, la localización del empleo y el sistema de transporte.",
         metricas="De facto: minutos promedio por viaje (encuestas origen-destino, censos); relación tiempo en "
                  "transporte público / auto; índice de congestión (% de tiempo extra); mortalidad vial (ya en el "
                  "proyecto) como costo de la movilidad motorizada.",
         formula="Relación TP/auto = tiempo medio TP / tiempo medio auto para el mismo par origen-destino",
         favorable="Viajes dentro del presupuesto de Marchetti (una hora diaria, unos 30 minutos por tramo) y tiempos "
                   "en transporte público cercanos a los del auto.",
         desfavorable="Viajes que duplican ese presupuesto en la periferia; transporte público mucho más lento que el "
                      "auto (castiga a quien no tiene auto).",
         umbrales="Constante de Marchetti: alrededor de una hora diaria de viaje como presupuesto estable.",
         sesgos="Datos privados (TomTom, Moovit, Google) con muestras sesgadas; encuestas OD poco frecuentes.",
         gobernanza="Mide la coordinación suelo-transporte; tiempos largos reducen acceso al empleo.",
         evolucion="Teletrabajo post-pandemia redujo viajes en algunas ciudades. Señal temprana: aumento del parque "
                   "automotor sin oferta de TP.",
         fuentes="Encuestas OD, censos, OCDE (modo de transporte al trabajo en FUA), TomTom Traffic Index.",
         temporalidad="rezagado",
         vacios="Sin base abierta comparable por país: OCDE FUA cubre países miembros; TomTom no es abierto."),
    dict(n=15, nombre="Infraestructura peatonal, accesibilidad universal y red de micromovilidad/ciclovías",
         escala="calle y barrio",
         definicion="Calidad y continuidad de veredas, cruces, rampas y ciclovías; accesibilidad para personas con "
                    "discapacidad. Determina la ciudad caminable y de proximidad.",
         metricas="De facto: km de ciclovías por 100.000 hab; % de calles con vereda; densidad vial (km/km², GHSL) "
                  "como estructura de la trama; mortalidad de peatones y ciclistas. De iure: norma de "
                  "accesibilidad universal.",
         formula="densidad vial = largo de calles / superficie; intersecciones por km² (conectividad)",
         favorable="Trama fina (alta conectividad), veredas continuas, red ciclista conectada.",
         desfavorable="Super-manzanas cerradas, autopistas urbanas, veredas inexistentes en periferias.",
         umbrales="ONU-Hábitat (2014): 18 km de calles por km² y 30 % del suelo para calles.",
         sesgos="OpenStreetMap varía en completitud entre países.",
         gobernanza="Revela prioridades de inversión (auto vs peatón) y equidad.",
         evolucion="Expansión de ciclovías post-2020. Señal temprana: siniestralidad de vulnerables.",
         fuentes="GHSL (red vial OSM), OpenStreetMap, OMS (mortalidad vial), ITDP.",
         temporalidad="intermedio",
         vacios="Ciclovías y veredas por país: no hay base comparable."),
    dict(n=16, nombre="Coordinación institucional metropolitana y capacidad técnica municipal",
         escala="metropolitana y municipal",
         definicion="Existencia de autoridades o acuerdos que gestionan en conjunto transporte, agua, residuos y "
                    "suelo de una metrópoli fragmentada en varios municipios, y capacidad técnica de esos gobiernos.",
         metricas="De iure: política urbana nacional (11.a.1), estrategias locales de riesgo (13.1.3), existencia "
                  "de autoridad metropolitana. De facto: efectividad del gobierno (WGI), primacía urbana, % de "
                  "presupuesto municipal ejecutado; personal técnico por 10.000 hab.",
         formula="fragmentación = municipios por cada 100.000 hab. de la metrópoli",
         favorable="Autoridad metropolitana con competencias y recursos; municipios con planta técnica.",
         desfavorable="Metrópoli partida en jurisdicciones que compiten por inversiones y externalizan costos.",
         umbrales="OCDE (2015, Governing the City): la fragmentación reduce la productividad y la calidad de vida.",
         sesgos="WGI es nacional; capacidad municipal muy heterogénea.",
         gobernanza="Es la dimensión de gobernanza en sí misma.",
         evolucion="Creación de autoridades de transporte metropolitano. Señal temprana: conflictos interjuris"
                   "diccionales por rellenos o cuencas.",
         fuentes="OCDE Metropolitan Governance Survey, ONU-Hábitat, WGI, enfoques_urbanos (gobernanza).",
         temporalidad="estructural",
         vacios="Autoridad metropolitana por país: no hay base; OCDE solo países miembros."),
    dict(n=17, nombre="Eficacia de captura de plusvalías y gestión pública del suelo",
         escala="nacional (marco) y municipal (aplicación)",
         definicion="Capacidad del Estado de recuperar parte del aumento de valor del suelo que generan sus "
                    "decisiones (rezonificación, obra pública) y de gestionar suelo propio (bancos de tierra, "
                    "reajuste de terrenos) para financiar infraestructura y vivienda.",
         metricas="De iure: instrumentos vigentes (contribución por mejoras, participación en plusvalías, venta de "
                  "derechos de edificación, reajuste de terrenos). De facto: recaudación por instrumento; % de "
                  "empresas que ven el acceso al suelo como principal obstáculo.",
         formula="recaudación de captura de valor / inversión municipal en infraestructura",
         favorable="Instrumentos aplicados de forma regular y transparente.",
         desfavorable="Valorización apropiada privadamente; suelo público vendido sin estrategia.",
         umbrales="OCDE/Lincoln Institute, Global Compendium of Land Value Capture Policies (2022).",
         sesgos="Recaudación por instrumento rara vez publicada.",
         gobernanza="Revela si la ciudad financia su crecimiento o lo subsidia.",
         evolucion="Difusión de instrumentos en América Latina (Colombia, Brasil). Señal temprana: grandes "
                   "rezonificaciones sin contrapartida.",
         fuentes="OCDE/Lincoln Institute Compendium, OCDE Revenue Statistics, Enterprise Surveys.",
         temporalidad="intermedio",
         vacios="Compendio OCDE/Lincoln: sin API; recaudación por instrumento: sin base."),
    dict(n=18, nombre="Transparencia y agilidad en alianzas público-privadas (APP) para obra urbana",
         escala="nacional (marco de APP) y proyecto",
         definicion="Calidad del marco legal e institucional y del proceso (preparación, licitación, gestión del "
                    "contrato) con que el Estado asocia capital privado a transporte, agua, energía y renovación "
                    "urbana, y volumen de obra que efectivamente se ejecuta por esa vía.",
         metricas="De facto: inversión comprometida con participación privada en transporte, agua y saneamiento y "
                  "energía (base PPI del Banco Mundial, US$; suma = infraestructura urbana); % de empresas a las que "
                  "se pidió un pago informal por un permiso de obra; control de la corrupción (WGI). De iure: ley "
                  "de APP, unidad especializada, publicación de contratos (Benchmarking Infrastructure Development). "
                  "Locales: plazo entre la iniciativa y el cierre financiero, % de contratos renegociados.",
         formula="inversion_privada_infraestructura_urbana_usd = transporte + agua y saneamiento + energía (PPI)",
         favorable="Cartera regular de proyectos licitados de forma competitiva, contratos publicados y pocas "
                   "renegociaciones.",
         desfavorable="Inversión espasmódica, adjudicaciones directas, renegociaciones frecuentes que trasladan "
                      "riesgo al Estado.",
         umbrales="Banco Mundial, Benchmarking Infrastructure Development (2020) y Marco de Divulgación de APP; "
                  "OCDE, Principios para la gobernanza pública de las APP (2012). Sin umbral numérico de inversión: "
                  "la variable tiene sentido 0 (más inversión privada no es por sí mejor).",
         sesgos="PPI registra compromisos al cierre financiero, no obra terminada ni calidad; omite APP "
                "subnacionales chicas. Los US$ corrientes no son comparables sin escalar por población.",
         gobernanza="Revela la capacidad de estructurar y supervisar contratos largos. Afecta plazos de obra, costo "
                    "de las tarifas y riesgo de captura; la opacidad en APP es fuente recurrente de conflictividad.",
         evolucion="Ciclos ligados a reformas sectoriales y al acceso a financiamiento. Señal temprana: proyectos "
                   "que no llegan al cierre financiero o renegociaciones tempranas.",
         fuentes="Banco Mundial PPI (IE.PPI.*), Benchmarking Infrastructure Development, WGI, Enterprise Surveys, "
                 "portales de contrataciones abiertas (OCDS).",
         temporalidad="intermedio",
         vacios="Benchmarking Infrastructure Development y renegociaciones: sin API abierta."),
    dict(n=19, nombre="Rigor de normas sismorresistentes, contra incendios y seguridad estructural",
         escala="nacional (norma técnica) y ciudad principal (control en obra, Doing Business)",
         definicion="Exigencia técnica de las normas estructurales, sismorresistentes y de protección contra "
                    "incendios, y sobre todo su fiscalización efectiva antes, durante y después de la obra, en relación "
                    "con la amenaza a la que está expuesta la población. Es el KPI donde la brecha entre el papel y "
                    "la obra cuesta vidas.",
         metricas="Mixto: índice de control de calidad de la edificación (DB 0-15) y sus subíndices: revisión de "
                  "planos (0-1), inspecciones durante la obra (0-3), inspección final (0-3), responsabilidad y "
                  "seguro por defectos (0-2), certificación de profesionales (0-4). Contexto de amenaza: % de la "
                  "población de los centros expuesta a intensidad sísmica MMI ≥ 6 (GHSL). Compuesto: brecha de "
                  "rigor = exposición alta (≥ 25 % de la población) y control < 10/15. Locales: año de la norma "
                  "sísmica vigente, % de edificios con certificado final, inspecciones por obra.",
         formula="índice de control (0-15) → 0-100; es_brecha_codigo_control = calidad de regulaciones 2/2 y "
                 "control < 10/15",
         favorable="Control en el cuartil superior de 2019 (≥ 13/15, cálculo propio) con exposición sísmica alta: inspecciones por terceros calificados, seguro "
                   "decenal, certificado final exigido para habitar.",
         desfavorable="Exposición alta con control bajo; normas modernas sin inspecciones en obra (lo que agrava "
                      "los daños de un sismo más que la falta de norma).",
         umbrales="Normas de referencia: Eurocódigo 8 (sismo), ASCE 7 e International Building Code (EE. UU.), "
                  "NFPA (incendio); en América Latina NCh 433 (Chile), NSR-10 (Colombia), INPRES-CIRSOC 103 "
                  "(Argentina). Modelos: Japón y Chile con norma exigente y control alto; megalópolis con "
                  "autoconstrucción fuera de todo control.",
         sesgos="DB mide un depósito en la ciudad principal: no capta la autoconstrucción ni las ciudades "
                "intermedias. La exposición del GHSL es amenaza, no riesgo (no mide vulnerabilidad del edificio).",
         gobernanza="Revela la capacidad de fiscalizar y el peso de los colegios profesionales. Tensión explícita "
                    "con el KPI 2: agilizar permisos eliminando inspecciones baja plazos y sube el riesgo. Un "
                    "colapso estructural tiene costo político, judicial y de reputación del mercado entero.",
         evolucion="Las normas se endurecen después de los grandes sismos e incendios (México 1985 y 2017, Chile "
                   "2010, Turquía 2023, Grenfell 2017). Señal temprana: amnistías de construcciones sin permiso.",
         fuentes="Banco Mundial Doing Business (IC.DCP.BQC, IC.CNST.*), GHSL (exposición sísmica, Global "
                 "Earthquake Model), normas técnicas nacionales, colegios de ingenieros, USGS.",
         temporalidad="adelantado (el control de hoy define los daños del próximo evento)",
         vacios="Año y versión de la norma sísmica vigente por país: no hay base comparable abierta."),
    dict(n=20, nombre="Adopción de estándares de construcción sostenible, certificaciones y eficiencia energética",
         escala="nacional (código energético) y edificio (certificación)",
         definicion="Medida en que las normas exigen desempeño energético y ambiental de los edificios (aislación, "
                    "orientación, energía incorporada) y en que el mercado adopta certificaciones voluntarias. Los "
                    "edificios explican alrededor de un tercio del uso final de energía en el mundo.",
         metricas="De facto: emisiones de CO₂ del sector residencial por habitante de los centros urbanos "
                  "(GHSL/EDGAR, t/hab). De iure: existencia y obligatoriedad del código energético de edificios "
                  "(RISE, Banco Mundial); etiquetado energético obligatorio. Mercado: edificios o m² certificados "
                  "(LEED, BREEAM, EDGE) por millón de habitantes.",
         formula="co2_residencial_t_hab_centros = CO₂ residencial / población de los centros",
         favorable="Código energético obligatorio y actualizado, emisiones residenciales por habitante en baja.",
         desfavorable="Sin código o voluntario; parque nuevo que repite los estándares del pasado.",
         umbrales="UE: directiva de eficiencia energética de edificios (EPBD, refundición 2024): edificios nuevos "
                  "de emisión cero desde 2030. Modelos: Europa del norte con códigos estrictos; países cálidos con "
                  "demanda creciente de refrigeración.",
         sesgos="Las emisiones residenciales dependen del clima (calefacción) y de la matriz eléctrica, no solo "
                "del edificio: comparar dentro de zonas climáticas. Las certificaciones se concentran en oficinas "
                "de alta gama.",
         gobernanza="Revela si la política climática llega al código de edificación. Afecta costo de obra, valor "
                    "de reventa y riesgo de obsolescencia ('activos varados') de los edificios.",
         evolucion="Expansión de certificaciones desde 2010; exigencias de emisión cero en Europa. Señal temprana: "
                   "pérdida de valor de edificios de baja calificación.",
         fuentes="GHSL/EDGAR v8 (emisiones por centro urbano), Banco Mundial RISE, IEA, GlobalABC, USGBC, BRE, "
                 "IFC EDGE.",
         temporalidad="intermedio",
         vacios="RISE (código energético de edificios) requiere habilitar rise.esmap.org; certificaciones por país "
                "sin base abierta."),
    dict(n=21, nombre="Preservación del patrimonio arquitectónico y capacidad de rehabilitación/reciclaje edilicio",
         escala="nacional (gasto) y centro histórico (inventario)",
         definicion="Protección, mantenimiento y reutilización del parque edilicio histórico y del paisaje urbano. "
                    "La rehabilitación evita demoliciones (carbono incorporado) y sostiene la identidad de los "
                    "centros, pero puede chocar con la densificación.",
         metricas="De facto: gasto público y privado en patrimonio por habitante (ODS 11.4.1, US$ PPA); % de la "
                  "superficie construida anterior a 1975 (GHSL: tamaño del parque antiguo a preservar o renovar). "
                  "De iure: inventario y catálogo de protección, incentivos fiscales a la rehabilitación. Locales: "
                  "licencias de rehabilitación / obra nueva.",
         formula="tasa de rehabilitación = m² rehabilitados / m² de obra nueva (por año, municipal)",
         favorable="Gasto sostenido, catálogo vigente y rehabilitación como práctica corriente.",
         desfavorable="Parque antiguo deteriorado sin inversión, demoliciones por abandono, o protección tan "
                      "rígida que congela barrios enteros.",
         umbrales="UNESCO: Convención del Patrimonio Mundial (1972) y Recomendación sobre el Paisaje Urbano "
                  "Histórico (2011). Modelos: centros europeos rehabilitados; centros latinoamericanos con "
                  "despoblamiento y deterioro.",
         sesgos="El ODS 11.4.1 cubre pocos países. 'Antes de 1975' es época dominante de la celda, no catálogo "
                "patrimonial.",
         gobernanza="Revela el equilibrio entre densificación y preservación, y el riesgo de gentrificación y "
                    "turistificación de los centros históricos.",
         evolucion="Rehabilitación creciente por razones climáticas (renovation wave europea). Señal temprana: "
                   "vacancia y edificios en ruina en el centro.",
         fuentes="UNSD (ODS 11.4.1) vía OWID, GHSL (edad del construido), UNESCO, inventarios nacionales.",
         temporalidad="estructural",
         vacios="Sitios de Patrimonio Mundial por país requiere whc.unesco.org; catálogos nacionales sin base común."),
    dict(n=22, nombre="Exposición a inundaciones, deslizamientos y capacidad de mitigación hídrica urbana",
         escala="centro urbano (GHSL) y gobierno local (estrategias de riesgo)",
         definicion="Cuánta población y cuánta edificación están en zonas inundables (fluvial, costera, baja cota) "
                    "y qué capacidad tienen las ciudades de mitigarlo con planificación, drenaje e infraestructura "
                    "verde y azul.",
         metricas="De facto: % de la población y de lo construido expuestos a inundación fluvial de 10 y 100 años, "
                  "% expuesto a inundación costera de 100 años, % en cota < 10 m (GHSL); muertes y afectados por "
                  "desastres (EM-DAT, ya en el proyecto). De iure: % de gobiernos locales con estrategia de "
                  "reducción del riesgo (ODS 13.1.3). Ciudad: scorecard UNDRR (Esenciales 4, 5 y 8).",
         formula="% expuesto = población en la mancha de inundación / población de los centros",
         favorable="Exposición baja o en descenso (la ciudad deja de crecer en zona inundable); estrategias locales "
                   "generalizadas.",
         desfavorable="La exposición crece más rápido que la población: urbanización de planicies y humedales.",
         umbrales="Marco de Sendai 2015-2030 (meta E: estrategias nacionales y locales). Período de retorno de 100 "
                  "años es el estándar habitual de diseño de defensas.",
         sesgos="Modelos globales de inundación con resolución gruesa; no consideran defensas existentes (sobre"
                "estiman en Países Bajos, por ejemplo). Deslizamientos sin serie utilizable por país.",
         gobernanza="Revela si el uso del suelo controla el riesgo. Afecta seguros, crédito hipotecario, costo de "
                    "obra (cota de piso, drenaje) y conflictividad por relocalizaciones.",
         evolucion="209 de 365 ciudades grandes del proyecto crecieron hacia la zona inundable (enfoques_urbanos). "
                   "Señal temprana: nueva urbanización en planicie de inundación.",
         fuentes="GHSL R2024A (exposición), Sendai Framework Monitor (ODS 13.1.3 vía OWID), EM-DAT, scorecard "
                 "UNDRR del proyecto.",
         temporalidad="adelantado",
         vacios="Deslizamientos y drenaje pluvial por país: sin base comparable."),
    dict(n=23, nombre="Efecto isla de calor urbano, permeabilidad del suelo y arborización vial",
         escala="centro urbano y zona climática local",
         definicion="Calentamiento adicional de la ciudad respecto de su entorno por materiales, falta de verde y "
                    "geometría urbana, y capacidad de mitigarlo con arbolado, suelos permeables y diseño "
                    "bioclimático.",
         metricas="De facto: días por año con UTCI > 32 °C; % del área de los centros en zonas climáticas locales "
                  "compactas (LCZ 1-3), abiertas de baja altura (LCZ 6), pavimentadas (LCZ E) y arboladas "
                  "(LCZ A-B); altura del dosel arbóreo (GHSL). Locales: intensidad "
                  "de isla de calor (°C), % de cobertura arbórea, árboles por km de calle.",
         formula="intensidad de isla de calor = T superficie urbana - T superficie rural de referencia (°C)",
         favorable="Cobertura arbórea alta, poca superficie impermeable, días de estrés térmico estables.",
         desfavorable="Tejidos compactos sin verde o pavimentados, días de estrés térmico en aumento.",
         umbrales="Regla 3-30-300 (Konijnendijk, 2021): 30 % de cobertura arbórea por barrio. Modelos: ciudades "
                  "tropicales densas con estrés térmico casi permanente; ciudades europeas con olas de calor nuevas.",
         sesgos="El UTCI depende sobre todo del clima regional, no de la gestión: usar como exposición y comparar "
                "con pares climáticos (Köppen). Las LCZ son clasificación satelital con errores locales.",
         gobernanza="Revela si el código y la gestión del arbolado incorporan clima. Afecta salud (mortalidad por "
                    "calor), demanda eléctrica (KPI 11) y valor de las propiedades.",
         evolucion="Aumento de días de calor en todas las regiones desde 1970 (GHSL). Señal temprana: picos de "
                   "demanda eléctrica y cortes en olas de calor.",
         fuentes="GHSL R2024A (UTCI, LCZ de Demuzere et al. 2022, dosel arbóreo), OCDE (isla de calor por FUA), "
                 "Copernicus.",
         temporalidad="adelantado",
         vacios="Intensidad de isla de calor por país: la OCDE la publica solo para áreas funcionales de países "
                "miembros."),
    dict(n=24, nombre="Calidad del aire urbano y contaminación sonora/lumínica en zonas residenciales",
         escala="urbana nacional (PM2.5) y ciudades (Eurostat)",
         definicion="Exposición de la población urbana a material particulado y otros contaminantes, al ruido del "
                    "tránsito y la actividad, y a la luz artificial nocturna.",
         metricas="De facto: PM2.5 anual en zonas urbanas ponderado por población (OMS, ODS 11.6.2) y mortalidad "
                  "atribuible (ya en el proyecto); % de población de ciudades que declara ruido o contaminación en "
                  "su zona (Eurostat). Locales: Lden de mapas de ruido estratégicos, radiancia nocturna.",
         formula="PM2.5 ponderado = Σ (concentración_i × población_i) / Σ población_i",
         favorable="PM2.5 cerca de la guía de la OMS; ruido percibido bajo.",
         desfavorable="PM2.5 varias veces la guía; corredores residenciales sobre vías rápidas.",
         umbrales="OMS (2021): PM2.5 anual 5 µg/m³, objetivos intermedios 35-25-15-10. OMS Europa (2018): ruido "
                  "vial Lden 53 dB y Lnight 45 dB.",
         sesgos="PM2.5 es modelado (satélite + estaciones); ruido solo con encuesta europea; luz nocturna sin "
                "serie por país.",
         gobernanza="Revela regulación ambiental y política de movilidad. Afecta la salud y el valor residencial.",
         evolucion="Mejoras en Europa, América del Norte y China desde 2013; deterioro en el sur de Asia. Señal "
                   "temprana: aumento del parque automotor y de la quema de residuos.",
         fuentes="OMS (GHO), Banco Mundial, Eurostat EU-SILC, Agencia Europea de Medio Ambiente, VIIRS.",
         temporalidad="intermedio",
         vacios="Ruido y contaminación lumínica fuera de Europa: sin base comparable."),
    dict(n=25, nombre="Grado de segregación socioespacial y fragmentación de barrios cerrados vs. ciudad abierta",
         escala="barrio y radio censal (exige datos intraurbanos)",
         definicion="Separación residencial entre grupos sociales en el espacio de la ciudad y fragmentación por "
                    "urbanizaciones cerradas. Condiciona el acceso a oportunidades, la cohesión y el derecho a la "
                    "ciudad.",
         metricas="De facto: índice de disimilitud (Duncan), índice de aislamiento, autocorrelación espacial "
                  "(I de Moran) del nivel educativo o del ingreso por radio censal; % del suelo urbanizado en "
                  "barrios cerrados. Contexto nacional: Gini (no es segregación espacial).",
         formula="D = ½ Σ |a_i/A - b_i/B| (0 = sin segregación, 1 = segregación total); aislamiento = Σ (a_i/A)(a_i/t_i)",
         favorable="D < 0,3 y barrios mixtos; nueva vivienda social bien localizada.",
         desfavorable="D > 0,6; expansión por barrios cerrados y conjuntos de vivienda social periféricos.",
         umbrales="Convención de la literatura: D < 0,3 baja, 0,3-0,6 moderada, > 0,6 alta.",
         sesgos="El índice depende del tamaño de las unidades (problema de la unidad espacial modificable); un "
                "promedio nacional de segregación casi no tiene sentido: se calcula por ciudad.",
         gobernanza="Revela los efectos acumulados de la política de suelo y vivienda. La segregación se "
                    "retroalimenta con inseguridad (KPI 26) y déficit de equipamiento (KPI 27).",
         evolucion="Barrios cerrados en expansión en América Latina desde los noventa; gentrificación en centros. "
                   "Señal temprana: aumento del precio del suelo en barrios populares bien ubicados.",
         fuentes="Censos georreferenciados (radios censales), encuestas de hogares, catastros, OCDE (segregación "
                 "en ciudades), enfoques_urbanos (vulnerabilidad socioespacial).",
         temporalidad="estructural",
         vacios="Índices de segregación comparables por país: no existen; requieren microdatos censales por ciudad."),
    dict(n=26, nombre="Percepción y diseño de seguridad urbana (iluminación, fachadas activas, prevención situacional)",
         escala="urbana nacional y barrio",
         definicion="Seguridad objetiva (delito violento) y percibida en el espacio público, y cuánto el diseño "
                    "urbano la favorece: iluminación, fachadas activas, mezcla de usos, 'ojos en la calle'.",
         metricas="De facto: homicidios por 100.000 (ya en el proyecto); % de población de ciudades que declara "
                  "delito o vandalismo en su zona (Eurostat); % de empresas que ven el delito como obstáculo "
                  "(Enterprise Surveys). Locales: % de calles iluminadas, % de fachadas activas, victimización "
                  "por barrio.",
         formula="tasa de homicidios = homicidios × 10⁵ / población",
         favorable="Homicidios bajos y en baja; percepción de inseguridad baja.",
         desfavorable="Inseguridad que vacía el espacio público y empuja a barrios cerrados.",
         umbrales="CPTED (Jeffery, 1971; Newman, 1972); Jane Jacobs (1961). Sin umbral internacional de percepción.",
         sesgos="Subdenuncia; la percepción depende de medios y no solo del riesgo. Homicidios es nacional.",
         gobernanza="Revela la articulación entre urbanismo y seguridad. Afecta el uso del espacio público, la "
                    "vitalidad comercial y el valor inmobiliario.",
         evolucion="Variaciones fuertes y locales. Señal temprana: cierre de comercios en corredores.",
         fuentes="UNODC vía Banco Mundial, Eurostat EU-SILC, Enterprise Surveys, encuestas de victimización.",
         temporalidad="rezagado",
         vacios="Percepción comparable (Gallup 'se siente seguro caminando de noche') no es abierta."),
    dict(n=27, nombre="Acceso equitativo a equipamiento social (escuelas, salud, cultura) a escala barrial",
         escala="centro urbano (GHSL, acceso a 1 km) y barrio",
         definicion="Proporción de la población que llega caminando a servicios básicos y cuán pareja es esa "
                    "llegada entre la ciudad principal y las intermedias y entre barrios. Base de la ciudad de "
                    "proximidad.",
         metricas="De facto: % de la población de los centros a ≤ 1 km de un hospital y de una farmacia; "
                  "hospitales por 100.000 hab.; CISI salud y educación; brecha de acceso entre la ciudad principal "
                  "y el resto (pp). Locales: % a ≤ 15 minutos a pie de escuela, centro de salud y biblioteca.",
         formula="acceso = población a ≤ 1 km / población; brecha = acceso principal - acceso resto",
         favorable="Acceso alto y parejo entre ciudades y barrios.",
         desfavorable="Equipamiento concentrado en la ciudad principal o en el centro; periferias desprovistas.",
         umbrales="Ciudad de 15 minutos (Moreno et al., 2021) como referencia conceptual, no norma.",
         sesgos="Hospitales y farmacias vienen de OpenStreetMap/healthsites.io: completitud desigual entre países "
                "(menos datos parecen menos acceso). No hay escuelas en el GHSL.",
         gobernanza="Revela la equidad territorial de la inversión pública. La falta de equipamiento empuja a "
                    "viajes largos (KPI 14) y desvaloriza barrios.",
         evolucion="Brechas persistentes entre centro y periferia. Señal temprana: nuevos barrios habitados sin "
                   "escuela ni centro de salud.",
         fuentes="GHSL R2024A (salud e infraestructura crítica), healthsites.io, OpenStreetMap, ministerios de "
                 "educación y salud (padrones georreferenciados).",
         temporalidad="intermedio",
         vacios="Escuelas y equipamiento cultural georreferenciados a escala mundial: sin base armonizada."),
    dict(n=28, nombre="Madurez de catastro digital, GIS abierto y modelado de información edilicia (BIM)",
         escala="nacional (registro y catastro) y ciudad principal",
         definicion="Grado en que la información del territorio (parcelas, planos, redes, normas) está digitalizada, "
                    "georreferenciada, vinculada entre registro y catastro y abierta al público, y en que la obra "
                    "pública exige BIM.",
         metricas="Mixto: confiabilidad de la infraestructura registral y catastral (DB 0-8: registro y catastro "
                  "digitales, base de datos única, identificación única de parcela) y transparencia de la "
                  "información (DB 0-6), del hilo jurídico. De iure: obligación de BIM en obra pública. Locales: "
                  "portal de datos geográficos abiertos (1/0), capas publicadas.",
         formula="índice 0-8 → 0-100",
         favorable="Registro y catastro digitales, vinculados y abiertos; BIM obligatorio en obra pública.",
         desfavorable="Catastro en papel o desactualizado, sin vínculo con el registro.",
         umbrales="UN-GGIM (marco integrado de información geoespacial); FIG. Ejemplos de mandato BIM: Reino Unido "
                  "(2016), Chile (Planbim).",
         sesgos="DB mide la ciudad principal. El catastro puede ser digital y desactualizado a la vez.",
         gobernanza="Revela la capacidad de gestionar el suelo y cobrar el impuesto inmobiliario; reduce costos "
                    "de transacción y conflictos.",
         evolucion="Digitalización de catastros desde 2000. Señal temprana: valuaciones fiscales desfasadas del "
                   "mercado.",
         fuentes="Banco Mundial Doing Business (Registering property, en estado_derecho), UN-GGIM, catastros "
                 "nacionales.",
         temporalidad="estructural",
         vacios="Mandatos BIM y portales GIS abiertos por país: sin base."),
    dict(n=29, nombre="Conectividad digital urbana (fibra óptica, cobertura) y sensórica de servicios",
         escala="nacional y centro urbano",
         definicion="Disponibilidad de banda ancha fija y móvil de calidad en las ciudades y uso de sensores en "
                    "servicios (agua, tránsito, alumbrado, residuos).",
         metricas="De facto: suscripciones de banda ancha fija por 100 hab., usuarios de internet (%), celulares "
                  "por 100 hab. (ya en el proyecto); CISI telecomunicaciones (GHSL). Locales: % de hogares con "
                  "fibra, velocidad mediana, sensores por km².",
         formula="banda ancha fija por 100 = suscripciones × 100 / población",
         favorable="Fibra extendida, cobertura 4G/5G urbana completa, servicios con telemetría.",
         desfavorable="Brecha digital entre barrios; servicios sin medición.",
         umbrales="UIT/Comisión de la Banda Ancha: metas de asequibilidad y uso.",
         sesgos="Datos nacionales que no separan lo urbano; CISI mide activos en OpenStreetMap.",
         gobernanza="Revela inversión y regulación de telecomunicaciones; habilita la gestión inteligente.",
         evolucion="Despliegue de fibra desde 2015. Señal temprana: barrios sin oferta de fibra.",
         fuentes="UIT vía Banco Mundial, GHSL CISI, OCDE (velocidad de internet por FUA).",
         temporalidad="intermedio",
         vacios="Fibra y velocidad urbana por país: OCDE solo países miembros; UIT DataHub bloquea el acceso."),
    dict(n=30, nombre="Disponibilidad de suelo apto para reconversión (brownfields) y regeneración de áreas centrales",
         escala="centro urbano (aproximación satelital) y parcela (inventario)",
         definicion="Stock de suelo ya urbanizado, subutilizado o abandonado (industrial, ferroviario, portuario, "
                    "edificios vacíos) que puede reconvertirse sin consumir suelo nuevo, y capacidad de "
                    "regenerarlo.",
         metricas="De facto: % del área de los centros en zona de industria pesada (LCZ 10); % del construido "
                  "anterior a 1975; % construido 2015-2025 (renovación o expansión reciente). Locales: inventario "
                  "de brownfields (ha), vacancia de viviendas y oficinas (%), ha regeneradas por año.",
         formula="potencial de reconversión = ha subutilizadas / ha urbanizadas",
         favorable="Inventario público de suelo subutilizado con instrumentos de regeneración activos.",
         desfavorable="Suelo central ocioso mientras la ciudad se expande en la periferia.",
         umbrales="UE: 'ningún consumo neto de suelo para 2050' (Hoja de ruta de eficiencia de recursos, 2011).",
         sesgos="LCZ 10 incluye industria activa, no solo abandonada; sin inventario oficial la medición es "
                "indirecta.",
         gobernanza="Revela la capacidad de gestión del suelo y de articulación público-privada (KPI 17 y 18). La "
                    "regeneración puede expulsar población (gentrificación).",
         evolucion="Reconversión de áreas portuarias e industriales; post-pandemia, oficinas a vivienda. Señal "
                   "temprana: vacancia de oficinas.",
         fuentes="GHSL R2024A (LCZ y edad del construido), inventarios nacionales de brownfields, catastros.",
         temporalidad="adelantado",
         vacios="Inventarios de brownfields y vacancia por país: sin base comparable."),
]


# ---------------------------------------------------------------------------
# Marco metodológico (texto del .md)
# ---------------------------------------------------------------------------
MARCO = """
## Marco metodológico

**Unidad, clave y escalas.** El panel es país-año (clave `iso3` + `anio`, ISO 3166-1 alfa-3), igual que el resto
del proyecto. Pero lo urbano ocurre en ciudades y barrios: cada variable declara su **escala espacial de origen**
(`escala`): *ciudad_principal* (Doing Business: la ciudad de negocios más grande), *centros_urbanos* (agregado de
los centros urbanos GHSL del país, ≥ 50.000 hab.), *urbana_nacional* (población urbana del país), *ciudades_degurba*
(Eurostat, "ciudades" según el grado de urbanización) o *nacional*. Las escalas barrio y manzana no tienen fuente
comparable entre países: se nombran en las fichas y quedan para el análisis de un país concreto con su censo y
catastro. Las bases por ciudad del proyecto (scorecard UNDRR de 375 ciudades, enfoques urbanos, metro, vivienda
municipal) alimentan el análisis intraurbano y no se mezclan con el promedio nacional.

**De iure y de facto (siempre separados).** Cada variable lleva `plano`: *iure* (norma, plan o política en el papel),
*facto* (resultado físico u operativo observado) o *mixto* (caso estandarizado que combina norma y práctica, como
Doing Business). El puntaje de cada dimensión se publica en tres números: subíndice de iure, subíndice de facto y
**brecha de implementación** = iure − facto (en puntos 0-100). Una brecha grande y positiva es la contradicción
típica del pedido: "códigos de vanguardia con nula fiscalización".

**Tipo de dato.** *caso_estandarizado* (Doing Business), *encuesta* (hogares, empresas), *registro* (estadística
administrativa), *satelital* (GHSL, zonas climáticas locales, OpenStreetMap), *modelado* (JMP, PM2.5),
*politica* (1/0), *autoevaluacion* (lo informa el Estado, p. ej. Monitor de Sendai). No se mezclan sin decirlo.

**Años de referencia.** GHSL: épocas 1975-2025 cada 5 años (clima por décadas; algunos temas solo 2020-2025).
Doing Business: 2005-2019 (año de relevamiento; DB2020 = 2019) y se discontinuó en 2021 tras irregularidades en
DB2018-DB2020: es serie histórica, no dato actual. Enterprise Surveys: una ola por país cada 3-6 años. Para comparar
se usa el último dato disponible con su año visible, nunca más de 10 años para
variables de gestión y sin límite para estructura física (forma urbana).

**Normalización a 0-100.** 1) Orientar con `sentido` (las de −1 se invierten). 2) Winsorizar en los percentiles 2,5 y
97,5 del año de referencia. 3) Min-max a 0-100 contra el rango mundial; alternativa: rango percentil. 4) Las de
sentido 0 (densidad, % no residencial, altura, inversión privada) se puntúan por **distancia a un rango de
referencia explícito**, no por "más es mejor": así el modelo no premia una tipología única. Pisos de referencia
publicados: densidad ≥ 150 hab/ha y ≥ 40 % de la superficie construida para usos económicos (ONU-Hábitat, *A New
Strategy of Sustainable Neighbourhood Planning: Five Principles*, 2014). Esos pisos son de barrio: a escala de
centro urbano GHSL se usan como orientación y el techo del rango (donde la densidad deja de sumar) se fija con la
distribución de pares, declarado en cada corrida; no hay techo internacional publicado.

**Control por escala y geografía.** Antes de comparar se controlan los factores que no son gestión: tamaño del
sistema urbano (población en centros urbanos, peso de la ciudad principal), densidad nacional, clima (zona de
Köppen o días UTCI de base), exposición a amenazas (sismo, inundación, costa) y etapa de urbanización (% urbano).
Dos vías: a) comparar solo contra pares (misma región del Banco Mundial, nivel de ingreso, tramo de urbanización y
tamaño del sistema urbano); b) residualizar la variable sobre esos factores y puntuar el residuo (desempeño "dado
su contexto"). Se informan ambas.

**Ponderación e índices compuestos.** Base: pesos iguales entre variables de un KPI y entre KPI de una dimensión, con
la regla de que de iure y de facto pesan lo mismo dentro de cada KPI. El índice compuesto de cada dimensión es la
media de sus KPI; **no se agrega un número único del país** como resultado principal: se muestran las diez
dimensiones, sus brechas y las asimetrías entre la ciudad principal y las intermedias (variables
`*_ciudad_principal*` y `*_resto*`, peso de ciudades intermedias).

**Análisis de sensibilidad.** Se recalculan los puntajes con: (i) pesos iguales; (ii) versión conservadora (las
variables *autoevaluacion*, *modelado* con cobertura < 2/3 y Doing Business con más de 5 años pesan la mitad);
(iii) pesos por componentes principales dentro de cada dimensión; (iv) normalización por rango percentil. Se
informa el rango de puestos que ocupa cada país en las cuatro versiones: si cambia más de un cuartil, el puntaje se
marca como inestable.

**Datos faltantes, desactualización y subregistro.** No se imputan ceros. Se arrastra el último dato hasta 5 años
(gestión) o 10 años (forma urbana) con marca de antigüedad. Un KPI se calcula si tiene al menos la mitad de sus
variables y al menos una de facto; una dimensión, si tiene 2 de sus 3 KPI. Subregistro de la informalidad: cuando
la población en tugurios (ODS 11.1.1) supera el 30 %, los
KPI basados en catastro, permisos y registros (1, 2, 8, 19, 28) llevan la advertencia "cubre solo la ciudad formal".
Fuentes basadas en OpenStreetMap (CISI, salud, red vial) llevan advertencia de completitud desigual.

**Comparación internacional.** Pares = región, ingreso, tramo de urbanización (< 50 %, 50-75 %, > 75 %), tamaño
del sistema urbano (población en centros) y exposición dominante. Modelos urbanos de referencia (no tipologías a
premiar): ciudad compacta europea, expansión norteamericana, megalópolis latinoamericana, megalópolis asiática,
ciudad africana de crecimiento rápido. Se informa la posición dentro de los pares y en el mundo.

**Causalidad.** Las correlaciones entre países no prueban causalidad. Las relaciones causales del análisis sistémico
son solo las respaldadas por la literatura urbana (p. ej. baja densidad → mayor costo de redes por habitante y más
viajes en auto; impermeabilización → escorrentía e inundación; ausencia de reserva de suelo → vivienda social
periférica → segregación). Planificación en papel ≠ transformación física: por eso iure y facto van separados.

**Indicadores adelantados, rezagados y estructurales.** Adelantados: permisos, códigos, planes, control de obra,
consumo de suelo, exposición nueva a inundación, calor. Rezagados: déficit habitacional, informalidad, tiempos de
viaje, delito. Estructurales: densidad, forma urbana, catastro, segregación, patrimonio.

**Contradicciones a vigilar (base del futuro sistema de alertas).**
1. Regulación de edificación clara (DB 2/2) y control de calidad < 10/15: norma de vanguardia sin fiscalización
   (`es_brecha_codigo_control`).
2. Permisos rápidos (cuartil más rápido de Doing Business) y control de calidad bajo: agilidad a costa de la seguridad estructural.
3. Días de permiso según empresas muy superiores al caso Doing Business: la reforma no llegó a la ventanilla.
4. Ratio ODS 11.3.1 > 1,5 y política urbana nacional declarada: plan que no contiene la expansión.
5. Densidad alta y verdor bajo o mucha superficie pavimentada: densificación sin espacio público ni drenaje.
6. Agua segura alta y saneamiento seguro bajo (brecha > 20 pp): densificación sobre napas contaminadas.
7. Exposición a inundación creciente y estrategias locales de riesgo declaradas: plan sin control del suelo.
8. Ciudad principal con acceso a servicios muy superior al de las intermedias (brecha > 20 pp).
9. Exposición sísmica alta (≥ 25 % de la población en MMI ≥ 6) y control de calidad de obra bajo.
10. Mucho suelo industrial central (LCZ 10) y consumo de suelo periférico alto: regeneración pendiente.

**Lo que NO entra.** Siguiendo el pedido, no hay indicadores macroeconómicos ni financieros generales (PIB,
inflación, deuda, déficit, comercio, IED, productividad, competitividad). La inversión privada en infraestructura
(PPI) entra como volumen de obra ejecutada por APP, no como indicador financiero.
"""


def _lista(x):
    return ", ".join(str(k) for k in x)


def tabla_variables(cobertura, panel_cols):
    fuentes = {"BM": "Banco Mundial", "OWID": "ONU (ODS) vía Our World in Data", "EUROSTAT": "Eurostat",
               "GHSL": "GHSL UCDB R2024A (JRC)"}
    filas = []
    for v in VARIABLES_DESCARGA + VARIABLES_GHSL:
        c = cobertura.loc[v["columna"]] if v["columna"] in cobertura.index else None
        filas.append({
            "kpi": _lista(v["kpi"]), "variable": v["columna"],
            "origen": "agregado GHSL" if v["fuente"] == "GHSL" else "descarga nueva",
            "fuente": fuentes[v["fuente"]], "codigo": v["codigo"],
            "filtro": "; ".join(f"{k}={w}" for k, w in (v.get("filtro") or {}).items()),
            "unidad": v["unidad"], "sentido": v["sentido"], "plano": v["plano"], "tipo_dato": v["tipo"],
            "escala": v["escala"], "descripcion": v["descripcion"],
            "paises_con_dato": None if c is None else c.paises_con_dato,
            "primer_anio": None if c is None else c.primer_anio,
            "ultimo_anio": None if c is None else c.ultimo_anio,
            "paises_dato_reciente": None if c is None else c.paises_dato_reciente,
        })
    for col, (kpis, origen) in EXISTENTES.items():
        filas.append({"kpi": _lista(kpis), "variable": col, "origen": f"ya en el proyecto: {origen}",
                      "descripcion": "" if col in panel_cols else "AVISO: no está en el panel"})
    for concepto, (kpis, origen) in OTROS_HILOS.items():
        filas.append({"kpi": _lista(kpis), "variable": concepto, "origen": f"otro paso: {origen}"})
    for concepto, (kpis, origen) in CIUDADES.items():
        filas.append({"kpi": _lista(kpis), "variable": concepto, "origen": f"base por ciudad: {origen}",
                      "escala": "ciudad"})
    for col, (kpis, unidad, sentido, formula) in DERIVADAS.items():
        filas.append({"kpi": _lista(kpis), "variable": col, "origen": "calculada (vista v_pais_desarrollo_urbano)",
                      "unidad": unidad, "sentido": sentido, "descripcion": formula})
    t = pd.DataFrame(filas)
    t["_k"] = t.kpi.str.split(",").str[0].astype(int)
    return t.sort_values(["_k", "origen", "variable"], kind="stable").drop(columns="_k")


def tabla_kpis(variables):
    filas = []
    for k in KPIS:
        n = k["n"]
        vars_k = variables[variables.kpi.str.split(", ").apply(lambda ks: str(n) in ks)]
        nuevas = vars_k.origen.isin(["descarga nueva", "agregado GHSL"])
        filas.append({
            "kpi": n, "dimension": DIMENSIONES[DIMENSION_KPI[n]], "nombre": k["nombre"],
            "escala_espacial": k["escala"],
            "A_definicion": k["definicion"], "B_metricas": k["metricas"], "B_formula": k["formula"],
            "C_favorable": k["favorable"], "C_desfavorable": k["desfavorable"],
            "C_referencias_y_modelos": k["umbrales"], "C_limitaciones": k["sesgos"],
            "D_gobernanza": k["gobernanza"], "E_evolucion": k["evolucion"], "F_fuentes": k["fuentes"],
            "temporalidad": k["temporalidad"],
            "variables": ", ".join(vars_k.variable), "n_variables": len(vars_k), "n_nuevas": int(nuevas.sum()),
            "n_iure": int((vars_k.plano == "iure").sum()), "n_facto": int((vars_k.plano == "facto").sum()),
            "n_mixto": int((vars_k.plano == "mixto").sum()),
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
        pd.DataFrame({
            "rotulo": ["iure", "facto", "mixto", "caso_estandarizado", "encuesta", "registro", "satelital", "modelado",
                       "politica", "autoevaluacion"],
            "significado": ["norma, plan o política en el papel", "resultado físico u operativo observado",
                            "combina norma y práctica", "caso hipotético en la ciudad principal (Doing Business)",
                            "hogares o empresas", "estadística administrativa", "teledetección y SIG",
                            "estimación con modelo", "existencia de política 1/0", "lo informa el Estado"]}
        ).to_excel(x, sheet_name="Rotulos", index=False)
        for hoja in x.sheets.values():
            for col in hoja.columns:
                hoja.column_dimensions[col[0].column_letter].width = min(
                    60, max(10, max(len(str(c.value or "")) for c in col[:40]) * 0.9))
            hoja.freeze_panes = "B2"

    nuevas = variables.origen.isin(["descarga nueva", "agregado GHSL"])
    md = ["# Matriz maestra de 30 KPI urbanos, territoriales, edilicios y de habitabilidad", "",
          "Proyecto *Country Urban Development, Real Estate & Spatial Intelligence*. Archivo generado por "
          "`desarrollo_urbano/extraer_desarrollo_urbano.py` desde `matriz_desarrollo_urbano.py` (no editar a mano).",
          "",
          f"- {len(kpis)} KPI en {len(DIMENSIONES)} dimensiones; {(variables.origen == 'descarga nueva').sum()} "
          f"variables nuevas descargadas, {(variables.origen == 'agregado GHSL').sum()} agregados por país del GHSL "
          f"(11.422 centros urbanos), {variables.origen.str.startswith('ya en').sum()} que el proyecto ya tenía, "
          f"{variables.origen.str.startswith('otro paso').sum()} de otros pasos, "
          f"{variables.origen.str.startswith('base por ciudad').sum()} bases por ciudad y "
          f"{variables.origen.str.startswith('calculada').sum()} calculadas.",
          f"- Plano de las variables nuevas: {(variables[nuevas].plano == 'iure').sum()} de iure, "
          f"{(variables[nuevas].plano == 'facto').sum()} de facto, {(variables[nuevas].plano == 'mixto').sum()} mixtas.",
          "- Detalle por variable (código, plano, tipo, escala, países con dato, primer y último año): "
          "`variables_kpi.csv` y la hoja *Variables* de `matriz_maestra_30_kpi.xlsx`.",
          "- Cómo se actualiza: `python desarrollo_urbano/extraer_desarrollo_urbano.py` (desde `etl/`) baja los datos a "
          "`datos/pais_urb_*_anual.csv` (clave iso3 + anio) y reescribe esta matriz; después `paso3_dimensiones_nuevas.py` "
          "los suma al panel y `modelo_unificado/construir_master.py` a la base (tablas `hecho_pais_urb_*`, vista "
          "`v_pais_desarrollo_urbano`). La rutina mensual lo hace sola.",
          "", MARCO.strip(), "",
          "## Resumen de la matriz", "",
          "| KPI | Dimensión | Indicador | Variables (nuevas) | iure/facto/mixto | Temporalidad |",
          "|---|---|---|---|---|---|"]
    for _, r in kpis.iterrows():
        md.append(f"| {r.kpi} | {r.dimension} | {r.nombre} | {r.n_variables} ({r.n_nuevas}) | "
                  f"{r.n_iure}/{r.n_facto}/{r.n_mixto} | {r.temporalidad} |")
    md += ["", "## Fichas por KPI", ""]
    for _, r in kpis.iterrows():
        md += [f"### {r.kpi}. {r.nombre}", f"*{r.dimension}* · Escala: {r.escala_espacial}", "",
               f"- **A. Conceptualización.** {r.A_definicion}",
               f"- **B. Variables y métricas.** {r.B_metricas} Fórmula: {r.B_formula}",
               f"- **C. Interpretación.** Favorable: {r.C_favorable} Desfavorable: {r.C_desfavorable} "
               f"Referencias y modelos urbanos: {r.C_referencias_y_modelos} Limitaciones: {r.C_limitaciones}",
               f"- **D. Gobernanza y política urbana.** {r.D_gobernanza}",
               f"- **E. Evolución.** {r.E_evolucion}",
               f"- **F. Fuentes.** {r.F_fuentes}",
               f"- **Variables en la base:** `{'`, `'.join(r.variables.split(', '))}`",
               f"- **Vacíos de datos:** {r.vacios_de_datos}", ""]
    (carpeta / "MATRIZ_MAESTRA_30_KPI.md").write_text("\n".join(md), encoding="utf-8")
    print(f"   -> matriz: {len(kpis)} KPI, {len(variables)} filas de variables "
          f"(MATRIZ_MAESTRA_30_KPI.md, matriz_maestra_30_kpi.csv/.xlsx, variables_kpi.csv)")
