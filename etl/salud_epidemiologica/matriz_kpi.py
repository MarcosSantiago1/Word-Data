"""
MATRIZ MAESTRA DE LOS 30 KPI EPIDEMIOLÓGICOS Y DE SALUD POBLACIONAL (fuente única de verdad).

De acá salen:
  - VARIABLES_DESCARGA: lo que baja extraer_salud_epidemiologica.py (fuente, código, filtro, columna).
  - EXISTENTES / DEMOGRAFIA / DERIVADAS: variables que el KPI usa y ya están en el proyecto, las que baja
    el paso demografia_poblacional/ y las que calcula la vista v_pais_epidemiologia del master.
  - KPIS: la ficha condensada de cada KPI (conceptualización, métricas, interpretación, gobernanza,
    evolución, fuentes, vacíos).
  - escribir_matriz(): MATRIZ_MAESTRA_30_KPI.md, matriz_maestra_30_kpi.csv, variables_kpi.csv y
    matriz_maestra_30_kpi.xlsx (con la cobertura real de cada variable).

Convenciones de cada variable:
  sentido  +1 = más es mejor, -1 = más es peor, 0 = depende del rango (se explica en la ficha)
  tipo     observado (registro o encuesta), notificado (vigilancia, sujeto a subnotificación),
           modelado (estimación de la OMS/ONU/IHME con modelo estadístico), estimado (combina datos
           informados y encuestas, p. ej. WUENIC), autoevaluacion (lo informa el propio Estado, p. ej. SPAR),
           politica (existencia de ley, plan o servicio: 1/0)
"""

from pathlib import Path

import pandas as pd

DIMENSIONES = {
    1: "Carga de enfermedad y mortalidad",
    2: "Demografía y transición epidemiológica",
    3: "Sistemas de salud y cobertura",
    4: "Vigilancia, laboratorio y respuesta",
    5: "Resistencia antimicrobiana y farmacovigilancia",
    6: "Determinantes sociales y equidad en salud",
    7: "Salud ambiental y One Health",
    8: "Salud digital, información y gobernanza",
}
# KPI -> dimensión (el pedido agrupa los 30 KPI en "diez dimensiones" pero enumera ocho bloques)
DIMENSION_KPI = {k: d for d, ks in {1: range(1, 5), 2: range(5, 9), 3: range(9, 13), 4: range(13, 17),
                                     5: range(17, 20), 6: range(20, 24), 7: range(24, 27),
                                     8: range(27, 31)}.items() for k in ks}

BT = {"Dim1": "SEX_BTSX"}


def _v(kpi, columna, fuente, codigo, tabla, unidad, sentido, tipo, descripcion, filtro=None, categorica=False,
       escala=None):
    return {"kpi": kpi if isinstance(kpi, list) else [kpi], "columna": columna, "fuente": fuente,
            "codigo": codigo, "tabla": tabla, "unidad": unidad, "sentido": sentido, "tipo": tipo,
            "descripcion": descripcion, "filtro": filtro or {}, "categorica": categorica, "escala": escala}


def _spar(kpi, capacidad, nombre, descripcion):
    """Puntaje SPAR (2.ª edición, 2021 en adelante) de una capacidad (C05) o subindicador (C04_2)."""
    return _v(kpi, f"spar_{capacidad.lower()}_{nombre}", "OMS", "SDGIHR2021", "rsi", "puntaje 0-100", +1,
              "autoevaluacion", f"RSI, SPAR {capacidad.replace('_', '.')}: {descripcion}",
              filtro={"Dim2": f"IHRSPARINDICATORSCORE_{capacidad}"})


# ---------------------------------------------------------------------------
# Variables que se bajan (OMS GHO, Banco Mundial, OIT)
# ---------------------------------------------------------------------------
VARIABLES_DESCARGA = [
    # --- KPI 1: mortalidad general y esperanza de vida ajustada por salud
    _v(1, "hale_nacer_anios", "OMS", "WHOSIS_000002", "carga", "años", +1, "modelado",
       "Esperanza de vida saludable (HALE) al nacer, ambos sexos", BT),
    _v([1, 20], "hale_nacer_hombres_anios", "OMS", "WHOSIS_000002", "carga", "años", +1, "modelado",
       "HALE al nacer, hombres", {"Dim1": "SEX_MLE"}),
    _v([1, 20], "hale_nacer_mujeres_anios", "OMS", "WHOSIS_000002", "carga", "años", +1, "modelado",
       "HALE al nacer, mujeres", {"Dim1": "SEX_FMLE"}),
    _v([1, 5], "hale_60_anios", "OMS", "WHOSIS_000007", "carga", "años", +1, "modelado",
       "HALE a los 60 años, ambos sexos", BT),
    _v(1, "esperanza_vida_oms_nacer_anios", "OMS", "WHOSIS_000001", "carga", "años", +1, "modelado",
       "Esperanza de vida al nacer según la OMS (GHE), solo para restarle la HALE con el mismo modelo", BT),
    _v(1, "mortalidad_adultos_15_60_x1000", "OMS", "WHOSIS_000004", "carga", "por 1.000", -1, "modelado",
       "Probabilidad de morir entre 15 y 60 años (45q15), ambos sexos", BT),
    _v(1, "muertes_lesiones_pct", "BM", "SH.DTH.INJR.ZS", "carga", "% de las muertes", -1, "modelado",
       "Muertes por lesiones (intencionales y no intencionales), % del total (OMS GHE)"),
    _v(1, "mortalidad_transito_x100k", "OMS", "RS_198", "carga", "por 100.000 hab.", -1, "modelado",
       "Tasa estimada de muertes por siniestros de tránsito (ODS 3.6.1)", BT),
    # --- KPI 2: materno-infantil y neonatal
    _v(2, "mortalidad_materna_x100k_nacidos", "BM", "SH.STA.MMRT", "carga", "por 100.000 nacidos vivos", -1,
       "modelado", "Razón de mortalidad materna, estimación MMEIG (ODS 3.1.1)"),
    _v(2, "mortinatalidad_x1000_nacimientos", "OMS", "WHOSIS_000014", "carga", "por 1.000 nacimientos", -1,
       "modelado", "Tasa de mortinatalidad (muertes fetales a las 28 semanas o más), UN IGME", BT),
    _v(2, "bajo_peso_al_nacer_pct", "BM", "SH.STA.BRTW.ZS", "carga", "% de nacidos vivos", -1, "modelado",
       "Nacidos con menos de 2.500 g (UNICEF-OMS)"),
    _v(2, "parto_asistido_personal_calificado_pct", "BM", "SH.STA.BRTC.ZS", "carga", "% de partos", +1,
       "observado", "Partos atendidos por personal de salud calificado (ODS 3.1.2; encuestas y registros)"),
    _v(2, "control_prenatal_4_visitas_pct", "OMS", "WHS4_154", "carga", "% de embarazadas", +1, "observado",
       "Cobertura de control prenatal de al menos cuatro visitas (encuestas DHS/MICS y registros)"),
    # --- KPI 3: enfermedades crónicas no transmisibles
    _v(3, "mortalidad_ent_estandarizada_x100k", "OMS", "WHS2_131", "carga", "por 100.000 hab.", -1, "modelado",
       "Tasa de mortalidad por ENT estandarizada por edad (población estándar OMS)", BT),
    _v(3, "tabaquismo_estandarizado_pct", "OMS", "M_Est_smk_curr_std", "carga", "% de 15+ años", -1, "modelado",
       "Prevalencia de tabaquismo actual estandarizada por edad (ODS 3.a.1); la OMS publica 2000-2030: los años "
       "posteriores a la última encuesta del país son proyecciones", BT),
    _v(3, "inactividad_fisica_adultos_pct", "OMS", "NCD_PAA", "carga", "% de 18+ años", -1, "modelado",
       "Actividad física insuficiente en adultos, estandarizada por edad",
       {"Dim1": "SEX_BTSX", "Dim2": "AGEGROUP_YEARS18-PLUS"}),
    _v(3, "uhc_subindice_ent", "OMS", "UHC_SCI_NCD", "sistema", "índice 0-100", +1, "modelado",
       "Subíndice de cobertura de servicios para ENT del índice UHC (hipertensión tratada, glucemia, tabaco)"),
    # --- KPI 4: transmisibles, desatendidas y prevenibles
    _v(4, "incidencia_tuberculosis_x100k", "OMS", "MDG_0000000020", "carga", "por 100.000 hab.", -1, "modelado",
       "Incidencia estimada de tuberculosis (ODS 3.3.2)"),
    _v([4, 12], "mortalidad_tuberculosis_vih_negativos_x100k", "OMS", "MDG_0000000017", "carga",
       "por 100.000 hab.", -1, "modelado", "Muertes por tuberculosis en personas sin VIH"),
    _v(4, "nuevas_infecciones_vih_x1000_no_infectados", "OMS", "SDGHIV", "carga", "por 1.000 no infectados", -1,
       "modelado", "Nuevas infecciones por VIH (ODS 3.3.1), ONUSIDA", BT),
    _v([4, 25], "incidencia_malaria_x1000_en_riesgo", "OMS", "MALARIA_EST_INCIDENCE", "carga",
       "por 1.000 en riesgo", -1, "modelado",
       "Incidencia estimada de malaria (ODS 3.3.3); solo países endémicos (vacío ≠ cero)"),
    _v(4, "hepatitis_b_prevalencia_menores_5_pct", "OMS", "SDGHEPHBSAGPRV", "carga", "%", -1, "modelado",
       "Prevalencia de HBsAg en menores de 5 años (ODS 3.3.4)"),
    _v(4, "personas_requieren_intervenciones_etd", "OMS", "SDGNTDTREATMENT", "carga", "personas", -1,
       "notificado", "Personas que requieren intervenciones contra enfermedades tropicales desatendidas (ODS 3.3.5)"),
    _v([4, 18], "casos_sarampion_notificados", "OMS", "WHS3_62", "carga", "casos", -1, "notificado",
       "Casos de sarampión notificados a la OMS"),
    _v(4, "muertes_transmisibles_maternas_nutricionales_pct", "BM", "SH.DTH.COMM.ZS", "carga",
       "% de las muertes", -1, "modelado",
       "Muertes por enfermedades transmisibles, maternas, perinatales y nutricionales, % del total (OMS GHE)"),
    # --- KPI 7 y 8: movilidad, salud mental y sustancias
    _v(7, "lesiones_fatales_trabajo_migrantes_x100k", "OIT", "SDG_F881_SEX_MIG_RT_A", "salud_mental",
       "por 100.000 trabajadores", -1, "observado",
       "Lesiones ocupacionales mortales en trabajadores migrantes (ODS 8.8.1)",
       {"sex": "SEX_T", "classif1": "MIG_STATUS_MIGRANT"}),
    _v(8, "alcohol_litros_puros_per_capita", "BM", "SH.ALC.PCAP.LI", "salud_mental", "litros por persona 15+",
       -1, "estimado", "Consumo total de alcohol puro por persona de 15 años o más (registrado y no registrado)"),
    _v(8, "psiquiatras_x100k", "OMS", "MH_6", "salud_mental", "por 100.000 hab.", +1, "autoevaluacion",
       "Psiquiatras que trabajan en salud mental (Atlas de Salud Mental)"),
    _v(8, "camas_salud_mental_hospital_general_x100k", "OMS", "MH_13", "salud_mental", "por 100.000 hab.", 0,
       "autoevaluacion", "Camas de salud mental en hospitales generales (modelo comunitario: preferibles)"),
    _v(8, "camas_hospital_psiquiatrico_x100k", "OMS", "MH_16", "salud_mental", "por 100.000 hab.", 0,
       "autoevaluacion", "Camas en hospitales psiquiátricos monovalentes"),
    _v([8, 20], "violencia_pareja_ultimo_anio_mujeres_pct", "OMS", "SDGIPV12M", "salud_mental",
       "% de mujeres 15-49", -1, "modelado",
       "Mujeres que sufrieron violencia física o sexual de la pareja en los últimos 12 meses (ODS 5.2.1)",
       {"Dim2": "AGEGROUP_YEARS15-49"}),
    # --- KPI 9: cobertura efectiva y acceso
    _v(9, "indice_cobertura_uhc", "OMS", "UHC_INDEX_REPORTED", "sistema", "índice 0-100", +1, "modelado",
       "Índice de cobertura de servicios esenciales (ODS 3.8.1)"),
    _v(9, "uhc_subindice_materno_infantil", "OMS", "UHC_SCI_RMNCH", "sistema", "índice 0-100", +1, "modelado",
       "Subíndice reproductivo, materno, neonatal e infantil del índice UHC"),
    _v(9, "uhc_subindice_infecciosas", "OMS", "UHC_SCI_INFECT", "sistema", "índice 0-100", +1, "modelado",
       "Subíndice de enfermedades infecciosas del índice UHC"),
    _v([9, 10], "uhc_subindice_capacidad_acceso", "OMS", "UHC_SCI_CAPACITY", "sistema", "índice 0-100", +1,
       "modelado", "Subíndice de capacidad y acceso del índice UHC (camas, personal, RSI)"),
    _v(9, "gasto_bolsillo_pct_gasto_salud", "BM", "SH.XPD.OOPC.CH.ZS", "sistema", "% del gasto corriente en salud",
       -1, "observado", "Gasto de bolsillo de los hogares (cuentas de salud, OMS GHED)"),
    _v(9, "gasto_salud_per_capita_usd", "BM", "SH.XPD.CHEX.PC.CD", "sistema", "US$ corrientes por hab.", +1,
       "observado", "Gasto corriente en salud por habitante (OMS GHED)"),
    _v(9, "gasto_catastrofico_10_pct_poblacion", "OMS", "FINPROTECTION_CATA_TOT_10_POP", "sistema",
       "% de la población", -1, "observado",
       "Población con gasto en salud mayor al 10 % del presupuesto del hogar (ODS 3.8.2)",
       {"Dim1": "RESIDENCEAREATYPE_TOTL"}),
    _v(9, "gasto_catastrofico_25_pct_poblacion", "OMS", "FINPROTECTION_CATA_TOT_25_POP", "sistema",
       "% de la población", -1, "observado", "Población con gasto en salud mayor al 25 % del presupuesto del hogar",
       {"Dim1": "RESIDENCEAREATYPE_TOTL"}),
    _v(20, "gasto_catastrofico_10_rural_pct", "OMS", "FINPROTECTION_CATA_TOT_10_POP", "determinantes",
       "% de la población rural", -1, "observado", "Gasto catastrófico (>10 %) en hogares rurales",
       {"Dim1": "RESIDENCEAREATYPE_RUR"}),
    _v(20, "gasto_catastrofico_10_urbano_pct", "OMS", "FINPROTECTION_CATA_TOT_10_POP", "determinantes",
       "% de la población urbana", -1, "observado", "Gasto catastrófico (>10 %) en hogares urbanos",
       {"Dim1": "RESIDENCEAREATYPE_URB"}),
    _v(9, "riesgo_gasto_catastrofico_cirugia_pct", "BM", "SH.SGR.CRSK.ZS", "sistema", "% de la población", -1,
       "modelado", "Riesgo de gasto catastrófico si se necesita cirugía (Lancet Commission on Global Surgery)"),
    # --- KPI 10: capacidad hospitalaria, críticos, insumos
    _v(10, "camas_hospital_oms_x10000", "OMS", "WHS6_102", "sistema", "por 10.000 hab.", 0, "observado",
       "Camas de hospital (serie OMS, más reciente que la del Banco Mundial del panel)"),
    _v(10, "tomografos_x_millon", "OMS", "DEVICES09", "sistema", "por millón de hab.", +1, "autoevaluacion",
       "Tomógrafos computados (encuesta de dispositivos médicos de la OMS)"),
    _v(10, "resonadores_x_millon", "OMS", "DEVICES08", "sistema", "por millón de hab.", +1, "autoevaluacion",
       "Equipos de resonancia magnética"),
    _v(10, "procedimientos_quirurgicos_x100k", "BM", "SH.SGR.PROC.P5", "sistema", "por 100.000 hab.", +1,
       "observado", "Procedimientos quirúrgicos realizados (meta Lancet: 5.000 por 100.000)"),
    # --- KPI 11: fuerza laboral
    _v(11, "enfermeria_parteria_x10000", "OMS", "HWF_0006", "sistema", "por 10.000 hab.", +1, "observado",
       "Personal de enfermería y partería (cuentas nacionales de personal de salud)"),
    _v(11, "cirujanos_especialistas_x100k", "BM", "SH.MED.SAOP.P5", "sistema", "por 100.000 hab.", +1,
       "observado", "Cirujanos, anestesistas y obstetras especialistas (meta Lancet: 20 por 100.000)"),
    _v(14, "tecnicos_laboratorio", "OMS", "HWF_0020", "sistema", "personas", +1, "observado",
       "Técnicos de laboratorio médico y de patología (número)"),
    _v(23, "trabajadores_salud_ambiental_ocupacional", "OMS", "HWF_0017", "sistema", "personas", +1, "observado",
       "Profesionales de salud ambiental, ocupacional e higiene (número)"),
    # --- KPI 12: calidad y seguridad del paciente
    _v(12, "cesareas_pct", "OMS", "WHS4_115", "sistema", "% de nacimientos", 0, "observado",
       "Nacimientos por cesárea (rango de referencia poblacional 10-15 %)"),
    # --- KPI 13-16 (y otros): RSI, autoevaluación SPAR 2.ª edición
    _spar([13, 15], "TOTL", "promedio_15_capacidades", "promedio de las 15 capacidades básicas (ODS 3.d.1)"),
    _spar(29, "C01", "instrumentos_legales", "instrumentos de política, legales y normativos"),
    _spar([29, 30], "C02", "coordinacion_cne", "coordinación del RSI, funciones del Centro Nacional de Enlace"),
    _spar(15, "C03", "financiamiento", "financiamiento de la preparación y la respuesta"),
    _spar(14, "C04", "laboratorio", "laboratorio (capacidad global)"),
    _spar(14, "C04_1", "transporte_muestras", "sistema de derivación y transporte de muestras"),
    _spar(16, "C04_2", "bioseguridad_laboratorio", "bioseguridad y bioprotección de laboratorio"),
    _spar(14, "C04_3", "calidad_laboratorio", "sistema de calidad de laboratorio"),
    _spar(14, "C04_4", "modalidades_diagnostico", "modalidades de capacidad de diagnóstico"),
    _spar(14, "C04_5", "red_diagnostica", "red nacional de diagnóstico efectiva"),
    _spar(13, "C05", "vigilancia", "vigilancia (capacidad global)"),
    _spar(13, "C05_1", "alerta_temprana", "función de vigilancia de alerta temprana"),
    _spar(13, "C05_2", "gestion_eventos", "gestión de eventos (verificación, investigación, análisis, difusión)"),
    _spar(11, "C06", "recursos_humanos", "recursos humanos para el RSI y capacidad de refuerzo"),
    _spar(15, "C07", "gestion_emergencias", "gestión de emergencias sanitarias"),
    _spar(19, "C07_3", "logistica_suministros", "logística y cadena de suministros en emergencias"),
    _spar(10, "C08", "prestacion_servicios", "prestación de servicios de salud (manejo de casos, continuidad)"),
    _spar(10, "C08_3", "continuidad_servicios_esenciales", "continuidad de los servicios esenciales"),
    _spar([12, 17], "C09", "prevencion_control_infecciones", "prevención y control de infecciones (PCI)"),
    _spar(12, "C09_2", "vigilancia_iaas", "vigilancia de infecciones asociadas a la atención de la salud"),
    _spar(15, "C10", "comunicacion_riesgos", "comunicación de riesgos y participación comunitaria"),
    _spar(16, "C11", "puntos_entrada", "puntos de entrada y salud en fronteras"),
    _spar(26, "C12", "zoonosis", "enfermedades zoonóticas (interfaz humano-animal)"),
    _spar(26, "C13", "inocuidad_alimentos", "inocuidad de los alimentos"),
    _spar(16, "C14", "eventos_quimicos", "eventos químicos"),
    _spar(16, "C15", "emergencias_radiologicas", "emergencias radiológicas"),
    _v(15, "spar_1ra_edicion_promedio_13_capacidades", "OMS", "SDGIHR2018", "rsi", "puntaje 0-100", +1,
       "autoevaluacion", "RSI, SPAR 1.ª edición (2018-2020): promedio de 13 capacidades; no comparable 1 a 1 con la 2.ª"),
    _v(15, "rsi_cuestionario_2010_2017_promedio", "OMS", "SDGIHR", "rsi", "puntaje 0-100", +1, "autoevaluacion",
       "RSI, cuestionario de seguimiento 2010-2017: promedio de 13 capacidades (serie histórica)"),
    # --- KPI 17: resistencia antimicrobiana
    _v(17, "ram_e_coli_resistente_cefalosporinas_pct", "OMS", "AMR_INFECT_ECOLI", "inmunizacion_ram",
       "% de bacteriemias por E. coli", -1, "notificado",
       "Bacteriemias por E. coli resistente a cefalosporinas de 3.ª generación (ODS 3.d.2, GLASS)"),
    _v(17, "ram_staphylococcus_meticilino_resistente_pct", "OMS", "AMR_INFECT_MRSA", "inmunizacion_ram",
       "% de bacteriemias por S. aureus", -1, "notificado",
       "Bacteriemias por S. aureus resistente a meticilina, SARM (ODS 3.d.2, GLASS)"),
    # --- KPI 18: inmunización
    _v(18, "vacuna_dtp3_pct", "OMS", "WHS4_100", "inmunizacion_ram", "% de niños de 1 año", +1, "estimado",
       "Cobertura de 3 dosis de difteria-tétanos-tos convulsa (WUENIC)"),
    _v(18, "vacuna_sarampion_1ra_dosis_pct", "OMS", "WHS8_110", "inmunizacion_ram", "% de niños de 1 año", +1,
       "estimado", "Cobertura de la 1.ª dosis de vacuna con componente sarampión, MCV1 (WUENIC)"),
    _v(18, "vacuna_sarampion_2da_dosis_pct", "OMS", "MCV2", "inmunizacion_ram", "% en la edad recomendada", +1,
       "estimado", "Cobertura de la 2.ª dosis de vacuna con componente sarampión, MCV2 (WUENIC)"),
    _v(18, "vacuna_neumococo_pct", "OMS", "PCV3", "inmunizacion_ram", "% en la edad recomendada", +1, "estimado",
       "Cobertura de vacuna conjugada contra neumococo, esquema completo (WUENIC); 0 = no introducida"),
    _v(18, "vacuna_hepatitis_b3_pct", "OMS", "WHS4_117", "inmunizacion_ram", "% de niños de 1 año", +1,
       "estimado", "Cobertura de 3 dosis de hepatitis B (WUENIC)"),
    _v(18, "vacuna_rotavirus_pct", "OMS", "ROTAC", "inmunizacion_ram", "% de niños de 1 año", +1, "estimado",
       "Cobertura de vacuna contra rotavirus, esquema completo (WUENIC); 0 = no introducida"),
    _v(18, "vacuna_bcg_pct", "OMS", "WHS4_543", "inmunizacion_ram", "% de niños de 1 año", +1, "estimado",
       "Cobertura de BCG (solo países que la aplican de rutina)"),
    _v(18, "vacuna_vph_ninas_pct", "OMS", "SDGHPVRECEIVED", "inmunizacion_ram", "% de niñas 9-14", +1,
       "estimado", "Cobertura de vacuna contra VPH en la cohorte objetivo de niñas"),
    # --- KPI 19: disponibilidad de medicamentos
    _v(19, "es_insulina_disponible_sector_publico", "OMS", "NCD_CCS_Insulin", "inmunizacion_ram", "1/0", +1,
       "autoevaluacion", "Disponibilidad general de insulina en el sector público (encuesta de capacidad ENT)",
       categorica=True),
    _v(19, "es_estatinas_disponibles_sector_publico", "OMS", "NCD_CCS_Statins", "inmunizacion_ram", "1/0", +1,
       "autoevaluacion", "Disponibilidad general de estatinas en el sector público", categorica=True),
    _v(19, "es_morfina_oral_disponible_sector_publico", "OMS", "NCD_CCS_OralMorph", "inmunizacion_ram", "1/0",
       +1, "autoevaluacion", "Disponibilidad general de morfina oral (cuidados paliativos) en el sector público",
       categorica=True),
    _v(19, "es_metformina_disponible_sector_publico", "OMS", "NCD_CCS_Metformin", "inmunizacion_ram", "1/0", +1,
       "autoevaluacion", "Disponibilidad general de metformina en el sector público", categorica=True),
    # --- KPI 20: brechas socioeconómicas y geográficas
    _v(20, "retraso_crecimiento_quintil_mas_pobre_pct", "OMS", "NUTRITION_ANT_HAZ_NE2", "determinantes",
       "% de menores de 5", -1, "observado", "Retraso de crecimiento en el 20 % más pobre (encuestas)",
       {"Dim1": "WEALTHQUINTILE_WQ1"}),
    _v(20, "retraso_crecimiento_quintil_mas_rico_pct", "OMS", "NUTRITION_ANT_HAZ_NE2", "determinantes",
       "% de menores de 5", -1, "observado", "Retraso de crecimiento en el 20 % más rico (encuestas)",
       {"Dim1": "WEALTHQUINTILE_WQ5"}),
    _v(20, "retraso_crecimiento_rural_pct", "OMS", "NUTRITION_ANT_HAZ_NE2", "determinantes", "% de menores de 5",
       -1, "observado", "Retraso de crecimiento en zona rural (encuestas)", {"Dim1": "RESIDENCEAREATYPE_RUR"}),
    _v(20, "retraso_crecimiento_urbano_pct", "OMS", "NUTRITION_ANT_HAZ_NE2", "determinantes", "% de menores de 5",
       -1, "observado", "Retraso de crecimiento en zona urbana (encuestas)", {"Dim1": "RESIDENCEAREATYPE_URB"}),
    _v(20, "agua_basica_urbana_pct", "OMS", "WSH_WATER_BASIC", "determinantes", "% de la población urbana", +1,
       "modelado", "Agua potable al menos básica, zona urbana (JMP)", {"Dim1": "RESIDENCEAREATYPE_URB"}),
    _v(20, "agua_basica_rural_pct", "OMS", "WSH_WATER_BASIC", "determinantes", "% de la población rural", +1,
       "modelado", "Agua potable al menos básica, zona rural (JMP)", {"Dim1": "RESIDENCEAREATYPE_RUR"}),
    _v(20, "saneamiento_basico_urbano_pct", "OMS", "WSH_SANITATION_BASIC", "determinantes",
       "% de la población urbana", +1, "modelado", "Saneamiento al menos básico, zona urbana (JMP)",
       {"Dim1": "RESIDENCEAREATYPE_URB"}),
    _v(20, "saneamiento_basico_rural_pct", "OMS", "WSH_SANITATION_BASIC", "determinantes",
       "% de la población rural", +1, "modelado", "Saneamiento al menos básico, zona rural (JMP)",
       {"Dim1": "RESIDENCEAREATYPE_RUR"}),
    # --- KPI 21: nutrición
    _v(21, "retraso_crecimiento_menores_5_pct", "OMS", "NUTSTUNTINGPREV", "determinantes", "% de menores de 5",
       -1, "modelado", "Retraso de crecimiento (talla/edad < -2 DE), estimación modelada JME", BT),
    _v(21, "emaciacion_menores_5_pct", "OMS", "NUTRITION_WH_2", "determinantes", "% de menores de 5", -1,
       "observado", "Emaciación (peso/talla < -2 DE), encuestas", {"Dim1": None, "Dim2": None}),
    _v(21, "sobrepeso_menores_5_pct", "OMS", "NUTOVERWEIGHTPREV", "determinantes", "% de menores de 5", -1,
       "modelado", "Sobrepeso (peso/talla > +2 DE), estimación modelada JME", BT),
    _v(21, "sobrepeso_mujeres_adultas_pct", "OMS", "NCD_BMI_25A", "determinantes", "% de mujeres 18+", -1,
       "modelado", "Sobrepeso u obesidad (IMC ≥ 25) en mujeres adultas, estandarizado por edad (NCD-RisC)",
       {"Dim1": "SEX_FMLE", "Dim2": "AGEGROUP_YEARS18-PLUS"}),
    _v(21, "anemia_mujeres_15_49_pct", "OMS", "NUTRITION_ANAEMIA_REPRODUCTIVEAGE_PREV", "determinantes",
       "% de mujeres 15-49", -1, "modelado", "Prevalencia de anemia en mujeres en edad reproductiva (ODS 2.2.3)",
       {"Dim2": "PREGNANCYSTATUS_TOTAL"}),
    _v(21, "subalimentacion_pct", "BM", "SN.ITK.DEFC.ZS", "determinantes", "% de la población", -1, "modelado",
       "Prevalencia de subalimentación (ODS 2.1.1, FAO)"),
    _v(21, "inseguridad_alimentaria_moderada_grave_pct", "BM", "SN.ITK.MSFI.ZS", "determinantes",
       "% de la población", -1, "observado", "Inseguridad alimentaria moderada o grave, escala FIES (ODS 2.1.2)"),
    # --- KPI 22: WASH
    _v(22, "agua_basica_pct", "OMS", "WSH_WATER_BASIC", "determinantes", "% de la población", +1, "modelado",
       "Agua potable al menos básica (JMP)", {"Dim1": "RESIDENCEAREATYPE_TOTL"}),
    _v(22, "agua_gestion_segura_pct", "OMS", "WSH_WATER_SAFELY_MANAGED", "determinantes", "% de la población", +1,
       "modelado", "Agua gestionada de forma segura (ODS 6.1.1)", {"Dim1": "RESIDENCEAREATYPE_TOTL"}),
    _v(22, "saneamiento_basico_pct", "OMS", "WSH_SANITATION_BASIC", "determinantes", "% de la población", +1,
       "modelado", "Saneamiento al menos básico (JMP)", {"Dim1": "RESIDENCEAREATYPE_TOTL"}),
    _v(22, "saneamiento_gestion_segura_pct", "OMS", "WSH_SANITATION_SAFELY_MANAGED", "determinantes",
       "% de la población", +1, "modelado", "Saneamiento gestionado de forma segura (ODS 6.2.1a)",
       {"Dim1": "RESIDENCEAREATYPE_TOTL"}),
    _v(22, "higiene_basica_pct", "OMS", "WSH_HYGIENE_BASIC", "determinantes", "% de la población", +1, "modelado",
       "Instalación básica para lavarse las manos en el hogar (ODS 6.2.1b)", {"Dim1": "RESIDENCEAREATYPE_TOTL"}),
    _v(22, "mortalidad_wash_inseguro_x100k", "OMS", "SDGWSHBOD", "determinantes", "por 100.000 hab.", -1,
       "modelado", "Mortalidad atribuida a agua, saneamiento e higiene inseguros (ODS 3.9.2)",
       {"Dim1": "SEX_BTSX", "Dim2": "AGEGROUP_YEARSALL"}),
    # --- KPI 23: salud ocupacional
    _v(23, "lesiones_fatales_trabajo_x100k", "OIT", "SDG_F881_SEX_MIG_RT_A", "determinantes",
       "por 100.000 trabajadores", -1, "observado", "Lesiones ocupacionales mortales (ODS 8.8.1), total",
       {"sex": "SEX_T", "classif1": "MIG_STATUS_TOTAL"}),
    _v(23, "lesiones_no_fatales_trabajo_x100k", "OIT", "SDG_N881_SEX_MIG_RT_A", "determinantes",
       "por 100.000 trabajadores", 0, "observado",
       "Lesiones ocupacionales no mortales (ODS 8.8.1); valores bajos pueden ser subregistro",
       {"sex": "SEX_T", "classif1": "MIG_STATUS_TOTAL"}),
    _v(23, "mortalidad_intoxicacion_no_intencional_x100k", "OMS", "SDGPOISON", "determinantes",
       "por 100.000 hab.", -1, "modelado", "Mortalidad por intoxicación no intencional (ODS 3.9.3)", BT),
    # --- KPI 24: contaminación atmosférica
    _v(24, "pm25_exposicion_media_ugm3", "OMS", "SDGPM25", "ambiente", "µg/m³", -1, "modelado",
       "Concentración media anual de PM2.5 ponderada por población (ODS 11.6.2)",
       {"Dim1": "RESIDENCEAREATYPE_TOTL"}),
    _v([24, 20], "pm25_exposicion_urbana_ugm3", "OMS", "SDGPM25", "ambiente", "µg/m³", -1, "modelado",
       "PM2.5 en zonas urbanas", {"Dim1": "RESIDENCEAREATYPE_URB"}),
    _v(24, "mortalidad_contaminacion_aire_estandarizada_x100k", "OMS", "SDGAIRBODA", "ambiente",
       "por 100.000 hab.", -1, "modelado",
       "Mortalidad atribuida a contaminación del aire ambiental y doméstica, estandarizada por edad (ODS 3.9.1)",
       {"Dim1": "SEX_BTSX", "Dim2": "GHECAUSE_GHE000000"}),
    _v(24, "combustibles_limpios_cocina_pct", "BM", "EG.CFT.ACCS.ZS", "ambiente", "% de la población", +1,
       "modelado", "Acceso a combustibles y tecnologías limpias para cocinar (ODS 7.1.2)"),
    # --- KPI 25: clima, eventos extremos y vectores
    _v(25, "mortalidad_desastres_x100k", "OMS", "SDGDISASTER", "ambiente", "por 100.000 hab.", -1, "observado",
       "Tasa media de muertes por desastres naturales (ODS 1.5.1/11.5.1/13.1.1)"),
    _v(25, "dias_indice_calor_mayor_35", "BM", "EN.CLC.HEAT.XD", "ambiente", "días por año", -1, "modelado",
       "Días del año con índice de calor (temperatura + humedad) medio diario mayor a 35 °C"),
    _v(25, "grados_dia_refrigeracion", "BM", "EN.CLC.CDDY.XD", "ambiente", "grados-día", -1, "modelado",
       "Grados-día de refrigeración (carga térmica anual)"),
    # --- KPI 26: One Health y zoonosis
    _v(26, "muertes_rabia_humana", "OMS", "NTD_RAB2", "ambiente", "muertes", -1, "notificado",
       "Muertes humanas por rabia notificadas (meta Zero by 30)"),
    # --- KPI 27-30: información y gobernanza
    _v(27, "causas_muerte_mal_definidas_pct", "OMS", "WHS10_9", "informacion", "% de las muertes registradas", -1,
       "observado", "Causas mal definidas en el registro de causas de muerte (códigos basura R00-R99)"),
    _v(27, "disponibilidad_datos_uhc_pct", "OMS", "UHC_AVAILABILITY_SCORE", "informacion", "%", +1, "observado",
       "Disponibilidad de datos primarios para el índice UHC"),
    _v(28, "es_historia_clinica_electronica_nacional", "OMS", "GOE_Q144", "informacion", "1/0", +1, "politica",
       "El país tiene historia clínica electrónica nacional (encuesta mundial de salud digital, 2015)",
       categorica=True),
    _v(28, "es_ley_historia_clinica_electronica", "OMS", "GOE_Q146", "informacion", "1/0", +1, "politica",
       "Legislación específica sobre el uso de la historia clínica electrónica nacional (2015)", categorica=True),
    _v(28, "es_estrategia_salud_digital", "OMS", "GOE_Q003", "informacion", "1/0", +1, "politica",
       "Estrategia nacional de salud digital (eHealth) (2015)", categorica=True),
    _v(28, "es_politica_sistema_informacion_salud", "OMS", "GOE_Q006", "informacion", "1/0", +1, "politica",
       "Política o estrategia nacional de sistema de información de salud (2015)", categorica=True),
    _v(28, "es_politica_telesalud", "OMS", "GOE_Q069", "informacion", "1/0", +1, "politica",
       "Política o estrategia de telesalud (2015)", categorica=True),
    _v(28, "es_politica_big_data_salud", "OMS", "GOE_Q196", "informacion", "1/0", +1, "politica",
       "Política que regula el uso de big data en salud (2015)", categorica=True),
    _v([28, 29], "spi_puntaje_general", "BM", "IQ.SPI.OVRL", "informacion", "puntaje 0-100", +1, "observado",
       "Desempeño estadístico del país (SPI), puntaje general"),
    _v(28, "spi_pilar1_uso_datos", "BM", "IQ.SPI.PIL1", "informacion", "puntaje 0-100", +1, "observado",
       "SPI pilar 1: uso de los datos"),
    _v(28, "spi_pilar5_infraestructura_datos", "BM", "IQ.SPI.PIL5", "informacion", "puntaje 0-100", +1,
       "observado", "SPI pilar 5: infraestructura de datos"),
    _v(29, "es_ley_cobertura_universal", "OMS", "HSS_UHCLEGISLATION", "informacion", "1/0", +1, "politica",
       "El país sancionó legislación de cobertura universal de salud (relevamiento 2017)", categorica=True),
    _v(30, "gasto_externo_salud_pct", "BM", "SH.XPD.EHEX.CH.ZS", "informacion", "% del gasto corriente en salud",
       0, "observado", "Gasto en salud financiado por fuentes externas (cooperación y donantes)"),
    _v(30, "ayuda_oficial_salud_recibida_per_capita_usd", "OMS", "SDGODA01", "informacion", "US$ por hab.", 0,
       "observado", "Ayuda oficial al desarrollo neta para investigación médica y salud básica (ODS 3.b.2)"),
]

# Endemicidad: textos propios de cada encuesta de enfermedades desatendidas
VARIABLES_DESCARGA += [
    _v(26, "es_endemica_leishmaniasis_visceral", "OMS", "NTD_LEISHVEND", "ambiente", "1/0", -1, "notificado",
       "Leishmaniasis visceral endémica (zoonosis con reservorio canino en América)", categorica=True),
    _v(26, "es_endemica_taenia_solium", "OMS", "NTD_TSOL1", "ambiente", "1/0", -1, "notificado",
       "Taenia solium (teniasis/cisticercosis, ciclo cerdo-humano) endémica", categorica=True),
]
MAPA_CATEGORIAS = {
    "NTD_LEISHVEND": {"endemic": 1, "no autochthonous cases reported": 0, "previously reported cases": 0},
    "NTD_TSOL1": {"endemic": 1, "non-endemic": 0},
}

# Variables que ya están en el proyecto: columna -> (KPI, tabla o carpeta de origen)
EXISTENTES = {
    "esperanza_vida": ([1], "panel base (Banco Mundial)"),
    "mortalidad_general_x1000": ([1], "datos_demograficos"),
    "mortalidad_ent_30_70_pct": ([3, 12], "fuentes_nuevas, salud crónica (OMS vía Banco Mundial, ODS 3.4.1)"),
    "muertes_ent_pct": ([3], "fuentes_nuevas, salud crónica"),
    "diabetes_prevalencia_pct": ([3], "fuentes_nuevas, salud crónica"),
    "hipertension_prevalencia_pct": ([3], "fuentes_nuevas, salud crónica"),
    "obesidad_adultos_pct": ([3, 21], "fuentes_nuevas, salud crónica"),
    "mortalidad_infantil": ([2], "panel base (Banco Mundial, UN IGME)"),
    "mortalidad_neonatal_por_1000_nacidos": ([2], "datos_demograficos"),
    "mortalidad_menores_5_por_1000_nacidos": ([2], "datos_demograficos"),
    "natalidad_x1000": ([6], "datos_demograficos"),
    "fecundidad_hijos_por_mujer": ([6], "datos_demograficos"),
    "stock_migrantes_pct_poblacion": ([7], "fuentes_nuevas, migración"),
    "saldo_migratorio_neto": ([7], "fuentes_nuevas, migración"),
    "suicidio_estandarizado_total_x100k": ([8], "suicidio_estandarizado (OMS MH_12)"),
    "suicidio_estandarizado_hombres_x100k": ([8], "suicidio_estandarizado"),
    "suicidio_estandarizado_mujeres_x100k": ([8], "suicidio_estandarizado"),
    "gasto_salud_pct_pib": ([9], "panel base (Banco Mundial)"),
    "gasto_salud_pct_gasto_pub": ([9, 29], "panel base (Banco Mundial)"),
    "camas_hospital_x1000": ([10], "panel base (Banco Mundial)"),
    "medicos_x1000": ([11], "panel base (Banco Mundial)"),
    "farmaceuticos_cada_10000_hab": ([11, 19], "datos_demograficos (OMS HWF_0014)"),
    "gini": ([20], "panel base (Banco Mundial)"),
    "ratio_palma": ([20], "paso 2"),
    "pct_no_puede_pagar_dieta_saludable": ([21], "paso 2 (Banco Mundial/FAO)"),
    "muertes_desastres_climaticos": ([25], "fuentes_nuevas, emisiones y clima (EM-DAT)"),
    "personas_afectadas_desastres_climaticos": ([25], "fuentes_nuevas, emisiones y clima (EM-DAT)"),
    "usuarios_internet_pct": ([28], "fuentes_nuevas, tecnología"),
    "efectividad_gobierno": ([29], "fuentes_nuevas, gobernanza (WGI)"),
    "indice_control_corrupcion": ([29], "fuentes_nuevas, gobernanza (WGI)"),
    "voz_rendicion_cuentas": ([29], "fuentes_nuevas, gobernanza (WGI)"),
    "calidad_regulatoria": ([29], "fuentes_nuevas, gobernanza (WGI)"),
    "n_organizaciones_clave": ([30], "alianzas (vista v_pais_anual)"),
}

# Variables que baja el hilo demográfico (etl/demografia_poblacional/): se usan sin volver a bajarlas.
# Los nombres de columna definitivos los fija ese paso; acá va el concepto.
DEMOGRAFIA = {
    "esperanza de vida a los 65 y tablas de vida (OMS LIFE_*)": [1, 5],
    "brecha de esperanza de vida por sexo y rectangularización": [1, 20],
    "índice de envejecimiento, edad mediana, población 65+ y 80+": [5],
    "relaciones de dependencia joven, de vejez y total": [5],
    "fecundidad adolescente, edad media a la maternidad": [2, 6],
    "urbanización, densidad y concentración territorial": [6],
    "refugiados, desplazados internos y tasas de migración": [7],
    "nacimientos y defunciones registrados (% del registro civil), SPI pilares 2-4": [27],
}

# Calculadas por la vista v_pais_epidemiologia del master: columna -> (KPI, unidad, sentido, fórmula)
DERIVADAS = {
    "anios_vividos_con_mala_salud": ([1], "años", -1, "esperanza_vida_oms_nacer_anios - hale_nacer_anios"),
    "pct_vida_con_mala_salud": ([1], "%", -1, "100 × (esperanza de vida OMS - HALE) / esperanza de vida OMS"),
    "brecha_hale_mujeres_menos_hombres_anios": ([20], "años", 0, "hale_nacer_mujeres_anios - hale_nacer_hombres_anios"),
    "razon_mortalidad_incidencia_tuberculosis_pct": (
        [12], "%", -1, "100 × mortalidad TB (sin VIH) / incidencia TB: aproximación a la letalidad"),
    "casos_sarampion_x_millon": ([4, 18], "por millón de hab.", -1, "casos notificados × 10⁶ / población"),
    "personas_requieren_intervenciones_etd_pct": ([4], "% de la población", -1, "100 × personas que requieren intervenciones ETD / población"),
    "abandono_sarampion_mcv1_mcv2_pp": ([18], "puntos porcentuales", -1, "MCV1 - MCV2 (deserción del esquema)"),
    "tecnicos_laboratorio_x100k": ([14], "por 100.000 hab.", +1, "técnicos de laboratorio × 10⁵ / población"),
    "trabajadores_salud_ambiental_ocupacional_x100k": ([23], "por 100.000 hab.", +1, "profesionales × 10⁵ / población"),
    "camas_salud_mental_x100k": ([8], "por 100.000 hab.", 0, "camas en hospital general + hospital psiquiátrico"),
    "razon_lesiones_fatales_migrantes_total": ([7], "razón", -1, "lesiones fatales en migrantes / en el total de trabajadores"),
    "brecha_agua_basica_urbano_rural_pp": ([20], "puntos porcentuales", -1, "agua básica urbana - rural"),
    "brecha_saneamiento_basico_urbano_rural_pp": ([20], "puntos porcentuales", -1, "saneamiento básico urbano - rural"),
    "razon_retraso_crecimiento_pobre_rico": ([20], "razón", -1, "retraso de crecimiento quintil 1 / quintil 5"),
    "brecha_retraso_crecimiento_rural_urbano_pp": ([20], "puntos porcentuales", -1, "retraso de crecimiento rural - urbano"),
    "brecha_gasto_catastrofico_rural_urbano_pp": ([20], "puntos porcentuales", -1, "gasto catastrófico rural - urbano"),
    "es_doble_carga_malnutricion": (
        [21], "1/0", -1, "(retraso ≥ 30 % o emaciación ≥ 15 %) y (sobrepeso en mujeres ≥ 20 % o en menores de 5 ≥ 15 %), "
                         "umbrales de Popkin y col., Lancet 2020 (versión simplificada)"),
    "es_informo_spar": ([30], "1/0", +1, "1 si el país presentó la autoevaluación SPAR ese año (desde 2021)"),
}


# ---------------------------------------------------------------------------
# Fichas condensadas de los 30 KPI
# ---------------------------------------------------------------------------
# Campos: nombre, definicion (A), metricas y formula (B), favorable / desfavorable / umbrales (C),
# sesgos (C), gobernanza (D), evolucion (E), fuentes (F), temporalidad (adelantado/rezagado), vacios.
KPIS = [
    dict(n=1, nombre="Mortalidad general y esperanza de vida ajustada por salud",
         definicion="Cuántos años vive en promedio una persona y cuántos de ellos en buena salud. La HALE descuenta "
                    "de la esperanza de vida los años vividos con discapacidad (AVD), ponderados por gravedad. Resume "
                    "el resultado final del sistema y de los determinantes: es el indicador de impacto por excelencia.",
         metricas="HALE al nacer y a los 60 (Sullivan: Σ nLx·(1 - prevalencia ponderada de discapacidad) / lx); "
                  "esperanza de vida; años vividos con mala salud = e0 - HALE; 45q15 (probabilidad de morir entre 15 "
                  "y 60); % de muertes por lesiones; mortalidad vial. Simples: e0, 45q15. Compuesto: HALE.",
         formula="anios_vividos_con_mala_salud = e0(OMS) - HALE; pct_vida_con_mala_salud = 100·(e0 - HALE)/e0",
         favorable="HALE alta y creciente, brecha e0 - HALE estable o en baja, 45q15 baja.",
         desfavorable="HALE estancada con e0 en suba (más años, pero enfermos); 45q15 alta (muerte adulta prematura).",
         umbrales="Sin umbral absoluto: se compara con pares (región y nivel de ingreso) y contra la propia tendencia. "
                  "ODS 3.6: reducir a la mitad las muertes viales (Decenio de Acción 2021-2030).",
         sesgos="HALE y e0 de la OMS son modeladas (GHE): en países sin registro vital completo dependen de modelos "
                "y no de muertes observadas. La prevalencia de discapacidad proviene del GBD y comparte su incertidumbre.",
         gobernanza="Mide el resultado agregado de la rectoría: un Ministerio que mejora cobertura pero no HALE "
                    "tiene problemas de calidad o de determinantes fuera del sector. Su caída es señal de crisis "
                    "sistémica (conflicto, pandemia, colapso económico).",
         evolucion="Mirar variación a 5, 10 y 20 años; la caída de 2020-2021 por COVID-19 es coyuntural y debe "
                   "separarse de la tendencia. Señal temprana: aumento de 45q15 masculina (violencia, alcohol, ENT).",
         fuentes="OMS Global Health Estimates (GHO WHOSIS_000001/2/4/7), IHME GBD, ONU WPP, registros vitales nacionales.",
         temporalidad="rezagado", vacios="AVAD/DALY por causa y país (OMS GHE e IHME) no están en la API abierta del "
                                         "proyecto: se necesita habilitar vizhub.healthdata.org o el portal de la OMS."),
    dict(n=2, nombre="Mortalidad materno-infantil y neonatal",
         definicion="Muertes de mujeres por causas del embarazo, parto y puerperio, y de niños desde la gestación "
                    "tardía hasta los 5 años. Es el trazador más sensible del acceso a atención calificada y del "
                    "estatus social de la mujer.",
         metricas="Razón de mortalidad materna (RMM) = muertes maternas / nacidos vivos × 100.000; mortinatalidad "
                  "por 1.000 nacimientos; neonatal, infantil y menores de 5 por 1.000 nacidos vivos (probabilidades "
                  "de tabla de vida); bajo peso al nacer; parto asistido; control prenatal 4+.",
         formula="RMM = muertes maternas × 100.000 / nacidos vivos; razón neonatal/menores de 5 = NMR / U5MR",
         favorable="RMM < 70 y descendente; neonatal ≤ 12 y menores de 5 ≤ 25 por 1.000 (metas ODS 3.1 y 3.2); "
                   "parto asistido > 95 %.",
         desfavorable="RMM alta con parto asistido alto (problema de calidad, no de acceso); peso creciente de la "
                      "mortalidad neonatal dentro de la de menores de 5 sin baja del nivel.",
         umbrales="ODS 3.1: RMM mundial < 70 por 100.000 a 2030; ODS 3.2: neonatal ≤ 12, menores de 5 ≤ 25 por 1.000.",
         sesgos="RMM modelada (MMEIG) con intervalos muy amplios donde no hay registro; la mortalidad materna se "
                "subregistra aun con registro vital completo (mala clasificación de causa). El bajo peso al nacer "
                "se mide mal donde muchos partos no se pesan.",
         gobernanza="Revela la capacidad de garantizar una red obstétrica y neonatal con derivación oportuna. "
                    "Una suba de la RMM erosiona rápidamente la confianza en el sistema público.",
         evolucion="Tendencia estructural descendente en casi todo el mundo; repuntes coyunturales por COVID-19, "
                   "conflictos o colapso de servicios. Señal temprana: caída del control prenatal o del parto institucional.",
         fuentes="MMEIG (OMS, UNICEF, UNFPA, BM), UN IGME, encuestas DHS/MICS, estadísticas vitales.",
         temporalidad="rezagado (control prenatal y parto asistido: adelantados)",
         vacios="Near miss materno y auditoría de muertes maternas: sin base comparable abierta."),
    dict(n=3, nombre="Carga de enfermedades crónicas no transmisibles (ENT)",
         definicion="Peso de las enfermedades cardiovasculares, cáncer, diabetes y respiratorias crónicas, y de sus "
                    "factores de riesgo. Marca el avance de la transición epidemiológica y la presión futura sobre "
                    "el sistema.",
         metricas="Probabilidad de morir entre 30 y 70 por las 4 ENT (ODS 3.4.1); tasa de mortalidad por ENT "
                  "estandarizada por edad; prevalencias estandarizadas de tabaquismo, inactividad física, "
                  "hipertensión, diabetes y obesidad; subíndice UHC de ENT.",
         formula="30q40 (ENT) = 1 - Π(1 - 5qx) para x = 30..65 con tasas específicas por las 4 ENT",
         favorable="30q40 en descenso de 1/3 entre 2015 y 2030; tabaquismo en baja relativa ≥ 30 %.",
         desfavorable="Mortalidad ENT estandarizada estable o en suba; obesidad y diabetes en alza simultánea.",
         umbrales="ODS 3.4: reducir 1/3 la mortalidad prematura por ENT (2015-2030); metas mundiales OMS: -30 % "
                  "tabaco, -15 % inactividad física a 2030, detener el aumento de diabetes y obesidad.",
         sesgos="Usar siempre tasas estandarizadas para comparar países con distinta estructura etaria (la tasa cruda "
                "castiga a los países envejecidos). Las prevalencias son modeladas (NCD-RisC) con encuestas escasas.",
         gobernanza="Exige rectoría intersectorial (impuestos, etiquetado, regulación de publicidad) más que "
                    "hospitalaria: indica si el Ministerio puede imponer políticas de prevención a industrias poderosas.",
         evolucion="Estructural: sube con el envejecimiento; la tasa estandarizada debería bajar. Señal temprana: "
                   "obesidad infantil y sedentarismo adolescente.",
         fuentes="OMS GHE y NCD-RisC, encuestas STEPS, registros de cáncer (GLOBOCAN/IARC), IHME GBD.",
         temporalidad="rezagado (factores de riesgo: adelantados)",
         vacios="Mortalidad por causa específica (cardiovascular, cáncer) por país y año: en la API abierta solo hay "
                "el total ENT; el detalle necesita el portal de la OMS (data.who.int) o IHME."),
    dict(n=4, nombre="Carga de enfermedades transmisibles, desatendidas y prevenibles",
         definicion="Incidencia y mortalidad de TB, VIH, malaria, hepatitis, ETD y enfermedades inmunoprevenibles. "
                    "Indica exposición, transmisión activa y fallas de prevención.",
         metricas="Incidencia de TB por 100.000; nuevas infecciones de VIH por 1.000 no infectados; incidencia de "
                  "malaria por 1.000 en riesgo; prevalencia de HBsAg en menores de 5; personas que requieren "
                  "intervenciones contra ETD; casos de sarampión; % de muertes transmisibles/maternas/nutricionales.",
         formula="Incidencia = casos nuevos / población expuesta (persona-tiempo) × 10ⁿ",
         favorable="Descensos sostenidos; sarampión en cero (eliminación); HBsAg < 0,1 % en menores de 5.",
         desfavorable="Brotes de inmunoprevenibles; TB estancada; malaria en suba en zonas que la habían controlado.",
         umbrales="Estrategia Fin de la TB: -80 % incidencia 2015-2030; malaria GTS: -90 % a 2030; hepatitis B: "
                  "HBsAg ≤ 0,1 % en menores de 5 a 2030; TB de baja incidencia < 10 por 100.000.",
         sesgos="Casos notificados ≠ casos reales (subnotificación variable); la malaria solo existe para países "
                "endémicos: un vacío no es cero. Las estimaciones de VIH dependen de los modelos de ONUSIDA (Spectrum).",
         gobernanza="Brotes de enfermedades prevenibles son el mayor golpe a la legitimidad sanitaria y alimentan la "
                    "desconfianza vacunal; la TB revela abandono de poblaciones vulnerables (cárceles, migrantes).",
         evolucion="Estructural a la baja con desarrollo; shocks por conflictos, migraciones masivas o interrupción "
                   "de programas (COVID-19 hizo caer la detección de TB). Señal temprana: caída de coberturas vacunales.",
         fuentes="OMS (Global TB Report, World Malaria Report), ONUSIDA, OMS hepatitis, OMS NTD, IHME.",
         temporalidad="intermedio (los brotes son adelantados de crisis del sistema)",
         vacios="Dengue, cólera y otras arbovirosis por país: no hay serie abierta accesible (OPS PLISA y la "
                "OMS dengue no están habilitados)."),
    dict(n=5, nombre="Estructura etaria, envejecimiento y dependencia sanitaria",
         definicion="Cómo cambia la demanda de atención con la edad. El envejecimiento multiplica la carga de ENT, "
                    "multimorbilidad y dependencia funcional.",
         metricas="Índice de envejecimiento, población 65+ y 80+, relación de dependencia de vejez (del paso "
                  "demográfico); HALE a los 60; esperanza de vida a los 65.",
         formula="Dependencia sanitaria de vejez = población 65+ / población 15-64 × 100, ponderable por años con "
                 "mala salud a los 60 (e60 - HALE60).",
         favorable="Envejecimiento con HALE60 en suba (compresión de la morbilidad).",
         desfavorable="Envejecimiento rápido con HALE60 estancada (expansión de la morbilidad).",
         umbrales="No hay umbral sanitario fijo; el ritmo (años para pasar de 7 % a 14 % de 65+) importa más que el nivel.",
         sesgos="Es estructura, no desempeño: no debe castigar el puntaje del sistema; se usa para ajustar y elegir pares.",
         gobernanza="Pone a prueba la planificación de cuidados de largo plazo, geriatría y financiamiento.",
         evolucion="Estructural y predecible a 20 años (cohortes ya nacidas).",
         fuentes="ONU WPP, OMS GHE (HALE60), tablas de vida OMS. Lo baja el paso demografia_poblacional.",
         temporalidad="adelantado (anticipa demanda)", vacios="Camas de cuidados de largo plazo: solo 2017 y 31 países."),
    dict(n=6, nombre="Fecundidad, natalidad y distribución territorial de la población",
         definicion="Nivel de reproducción y dónde vive la población: define demanda materno-infantil y la "
                    "geografía del acceso.",
         metricas="TGF, tasa bruta de natalidad, fecundidad adolescente, urbanización y densidad (paso demográfico).",
         formula="TGF = 5 × Σ tasas específicas de fecundidad por edad (15-49)",
         favorable="Fecundidad adolescente baja; población concentrada donde hay servicios (o servicios que siguen a "
                   "la población dispersa).",
         desfavorable="Fecundidad adolescente alta (riesgo materno y perinatal); población rural dispersa sin red.",
         umbrales="Sin umbral sanitario; la fecundidad adolescente se compara con pares.",
         sesgos="Estructural: se usa para contexto y comparación entre pares, no para puntuar gestión.",
         gobernanza="Revela si la planificación territorial de la red de servicios acompaña a la población.",
         evolucion="Estructural; caídas abruptas de natalidad (post-2015 en América Latina) cambian la demanda pediátrica.",
         fuentes="ONU WPP, estadísticas vitales, censos (paso demografia_poblacional).",
         temporalidad="adelantado", vacios="—"),
    dict(n=7, nombre="Movilidad poblacional, migración y vulnerabilidad sanitaria",
         definicion="Población migrante, refugiada o desplazada y su exposición a riesgos de salud (barreras de "
                    "acceso, trabajo precario, brotes).",
         metricas="Stock de migrantes (% de la población), saldo migratorio, refugiados y desplazados (paso demográfico); "
                  "lesiones laborales fatales en migrantes y su razón respecto del total.",
         formula="razón = tasa de lesiones fatales en migrantes / tasa en el total de trabajadores",
         favorable="Razón cercana a 1 (sin penalidad de ser migrante).",
         desfavorable="Razón > 1,5; grandes flujos de desplazamiento forzado sin cobertura.",
         umbrales="Sin umbral internacional.",
         sesgos="ILOSTAT solo tiene la apertura migrante para un subconjunto de países (mayormente Europa).",
         gobernanza="Mide si el sistema protege a quienes no votan: indicador de equidad y de riesgo de brotes.",
         evolucion="Coyuntural (crisis migratorias) sobre una base estructural.",
         fuentes="ONU DESA (stock), ACNUR, IDMC, OIT ILOSTAT (ODS 8.8.1).",
         temporalidad="adelantado (flujos) y rezagado (lesiones)", vacios="Cobertura sanitaria de migrantes por país: no existe serie comparable."),
    dict(n=8, nombre="Salud mental, suicidio y consumo de sustancias",
         definicion="Carga de los trastornos mentales y por uso de sustancias y capacidad del sistema para "
                    "atenderlos.",
         metricas="Tasa de suicidio estandarizada por edad y por sexo (ya en el proyecto); consumo de alcohol puro "
                  "por persona 15+; psiquiatras y camas de salud mental por 100.000; violencia de pareja.",
         formula="Tasa estandarizada = Σ (tasa por edad × peso de la población estándar OMS)",
         favorable="Suicidio estandarizado en baja de 1/3 (ODS 3.4.2); camas en hospital general más que en "
                   "monovalentes (modelo comunitario).",
         desfavorable="Suicidio en suba con brecha por sexo creciente; alcohol en alza.",
         umbrales="ODS 3.4.2: -1/3 la tasa de suicidio 2015-2030; OMS: -20 % el consumo nocivo de alcohol a 2030 (vs 2010).",
         sesgos="El suicidio se subregistra donde está penalizado o estigmatizado (se clasifica como causa "
                "indeterminada). El Atlas de Salud Mental es autoinformado y no anual.",
         gobernanza="Contradicción típica: baja mortalidad infantil con crisis de salud mental adolescente. "
                    "La desinstitucionalización sin red comunitaria es una señal de alarma.",
         evolucion="Mirar 5 y 10 años; shocks: crisis económicas (suba masculina), pandemia.",
         fuentes="OMS GHE (MH_12), Atlas de Salud Mental OMS, OMS GISAH (alcohol), UNODC.",
         temporalidad="rezagado (alcohol y violencia: adelantados)",
         vacios="Prevalencia de depresión/ansiedad y muertes por sobredosis por país y año: IHME/UNODC no habilitados."),
    dict(n=9, nombre="Cobertura efectiva y acceso geográfico y financiero",
         definicion="Si la población recibe los servicios esenciales que necesita sin empobrecerse.",
         metricas="Índice de cobertura de servicios esenciales (ODS 3.8.1) y sus subíndices; gasto de bolsillo % "
                  "del gasto en salud; gasto catastrófico > 10 % y > 25 % (ODS 3.8.2); gasto en salud per cápita.",
         formula="Índice UHC = media geométrica de 14 indicadores trazadores en 4 subíndices",
         favorable="Índice UHC ≥ 80; gasto de bolsillo < 15-20 % del gasto en salud; gasto catastrófico en baja.",
         desfavorable="Cobertura alta con gasto catastrófico alto (acceso que empobrece).",
         umbrales="OMS (Informe 2010): el gasto catastrófico se vuelve raro cuando el gasto de bolsillo es < 15-20 %.",
         sesgos="El índice UHC mide cobertura de intervenciones, no calidad (cobertura nominal vs efectiva). "
                "El gasto catastrófico viene de encuestas de hogares cada 3-5 años.",
         gobernanza="Núcleo de la legitimidad del sistema: el gasto de bolsillo alto es una fuente directa de "
                    "malestar social.",
         evolucion="Tendencia estructural lenta; shocks: devaluaciones, pandemia.",
         fuentes="OMS/BM Tracking UHC, OMS GHED, encuestas de ingresos y gastos.",
         temporalidad="intermedio", vacios="Distancia/tiempo al establecimiento más cercano: sin serie mundial abierta."),
    dict(n=10, nombre="Capacidad hospitalaria, cuidados críticos y dotación de insumos",
         definicion="Infraestructura física y tecnológica para internar, operar y diagnosticar.",
         metricas="Camas por 10.000 (OMS) y por 1.000 (BM); tomógrafos y resonadores por millón; procedimientos "
                  "quirúrgicos por 100.000; SPAR C8 (prestación de servicios) y C8.3 (continuidad).",
         formula="Densidad = recursos / población × 10ⁿ",
         favorable="Volumen quirúrgico ≥ 5.000 por 100.000 (Lancet Commission on Global Surgery); continuidad SPAR ≥ 80.",
         desfavorable="Muchas camas con baja ocupación y poca tecnología (modelo hospitalocéntrico ineficiente) o "
                      "muy pocas camas con ocupación crónica > 90 %.",
         umbrales="No hay norma OMS de camas por habitante; se compara con pares.",
         sesgos="Camas: sentido ambiguo (más no siempre es mejor). Datos de equipos: encuesta OMS esporádica.",
         gobernanza="Indica capacidad de absorber picos (pandemias, desastres) y de sostener servicios esenciales.",
         evolucion="Estructural; la caída de camas por habitante puede ser eficiencia (ambulatorización) o deterioro.",
         fuentes="OMS (GHO WHS6_102, DEVICES), BM, Lancet Commission on Global Surgery, OCDE.",
         temporalidad="intermedio",
         vacios="Camas de cuidados intensivos por país: solo OCDE/estudios puntuales, sin serie mundial abierta."),
    dict(n=11, nombre="Fuerza laboral sanitaria y distribución territorial",
         definicion="Disponibilidad de médicos, enfermería, partería, farmacia y especialistas quirúrgicos.",
         metricas="Médicos por 1.000; enfermería y partería por 10.000; farmacéuticos; cirujanos/anestesistas/"
                  "obstetras por 100.000; SPAR C6 (recursos humanos y refuerzo).",
         formula="Umbral ODS = (médicos + enfermería + partería) por 10.000",
         favorable="≥ 44,5 médicos + enfermería + partería por 10.000; ≥ 20 especialistas quirúrgicos por 100.000.",
         desfavorable="Razón enfermería/médico < 1 (sistema médico-céntrico); emigración de personal.",
         umbrales="OMS, Estrategia Mundial de RRHH 2030: 44,5 por 10.000 (índice ODS); Lancet: 20 SAO por 100.000.",
         sesgos="Cuentas nacionales de personal: cuentan registrados, no activos; la distribución territorial "
                "interna no está en las bases mundiales.",
         gobernanza="Capacidad de retener y distribuir personal: termómetro de las condiciones laborales del sector.",
         evolucion="Estructural; shocks: migración de enfermería a países ricos, burnout post-pandemia.",
         fuentes="OMS National Health Workforce Accounts, BM, OCDE.",
         temporalidad="adelantado (la falta de personal anticipa caída de cobertura)",
         vacios="Distribución urbano-rural del personal: solo nacional (para Argentina hay datos por provincia en el proyecto)."),
    dict(n=12, nombre="Calidad asistencial, seguridad del paciente y evitabilidad",
         definicion="Si la atención que se recibe logra los resultados esperables y sin daño.",
         metricas="Mortalidad ENT 30-70 como aproximación a mortalidad evitable; razón mortalidad/incidencia de TB "
                  "(letalidad aproximada); % de cesáreas; SPAR C9 (PCI) y C9.2 (vigilancia de IAAS).",
         formula="Letalidad aproximada TB = mortalidad TB / incidencia TB × 100",
         favorable="Cesáreas entre 10 y 15 %; letalidad TB < 10 %; PCI ≥ 80.",
         desfavorable="Cesáreas > 30 % (sobremedicalización) o < 5 % (falta de acceso); letalidad TB > 15 %.",
         umbrales="OMS: tasa de cesáreas poblacional 10-15 %; meta Fin de la TB: letalidad ≤ 6,5 % a 2025.",
         sesgos="La mortalidad evitable propiamente dicha (HAQ, OCDE) no está disponible en abierto; la razón "
                "TB es una aproximación (numerador solo sin VIH).",
         gobernanza="Revela capacidad regulatoria (acreditación, auditoría). Las fallas de calidad generan litigios y "
                    "desconfianza aun con buena cobertura.",
         evolucion="Lenta; mirar 10 años.",
         fuentes="OMS (GHO, SPAR), IHME HAQ Index, OCDE Health Care Quality Indicators.",
         temporalidad="rezagado", vacios="Índice HAQ e infecciones asociadas a la atención por país: no habilitados."),
    dict(n=13, nombre="Capacidad de vigilancia epidemiológica y oportunidad de reporte",
         definicion="Capacidad del país para detectar, verificar e informar eventos de salud pública a tiempo.",
         metricas="SPAR C5 (vigilancia), C5.1 (alerta temprana), C5.2 (gestión de eventos); promedio SPAR.",
         formula="Puntaje SPAR = nivel 1-5 de cada atributo → 0-100; capacidad = promedio de sus indicadores",
         favorable="Nivel 4-5 (61-100) en C5.",
         desfavorable="≤ 40 (niveles 1-2): detección tardía; eventos que se conocen por medios antes que por el sistema.",
         umbrales="SPAR: 5 niveles (1: ≤ 20; 2: 21-40; 3: 41-60; 4: 61-80; 5: 81-100). Métrica 7-1-7 "
                  "(detectar en 7 días, notificar en 1, responder en 7) como referencia operativa.",
         sesgos="Autoevaluación del propio Estado (sesgo de deseabilidad); no mide oportunidad real.",
         gobernanza="Es el corazón de la seguridad sanitaria nacional y del cumplimiento del RSI (2005).",
         evolucion="Desde 2021 (SPAR 2.ª ed.); series previas 2010-2020 no son comparables 1 a 1.",
         fuentes="OMS e-SPAR, Evaluaciones Externas Conjuntas (JEE), CDC/ECDC.",
         temporalidad="adelantado", vacios="Oportunidad real (7-1-7) por país: no hay base pública."),
    dict(n=14, nombre="Red diagnóstica, capacidad de laboratorio y genómica",
         definicion="Capacidad para confirmar diagnósticos, transportar muestras y secuenciar patógenos.",
         metricas="SPAR C4 y sus subindicadores (transporte de muestras, calidad, modalidades, red diagnóstica); "
                  "técnicos de laboratorio por 100.000.",
         formula="Densidad = técnicos × 10⁵ / población",
         favorable="C4 ≥ 80; red diagnóstica con laboratorios de referencia acreditados.",
         desfavorable="C4.1 bajo (las muestras no llegan) aunque haya laboratorio central bueno.",
         umbrales="Niveles SPAR (ver KPI 13).",
         sesgos="Autoevaluación. La capacidad genómica no tiene indicador oficial por país.",
         gobernanza="Sin laboratorio no hay vigilancia confirmada: base de la soberanía diagnóstica.",
         evolucion="Salto de capacidad 2020-2022 (COVID-19); señal de deterioro: pérdida de esa capacidad.",
         fuentes="OMS e-SPAR, JEE, GISAID/NCBI (secuencias), redes GISRS y GLASS.",
         temporalidad="adelantado",
         vacios="Secuencias genómicas depositadas por país (GISAID/NCBI): no habilitado."),
    dict(n=15, nombre="Preparación ante brotes, epidemias y emergencias sanitarias",
         definicion="Capacidad de planificar, financiar, coordinar y comunicar la respuesta a emergencias.",
         metricas="Promedio SPAR de las 15 capacidades; C3 financiamiento; C7 gestión de emergencias; C10 "
                  "comunicación de riesgos; series 2010-2017 y 2018-2020.",
         formula="SPAR total = promedio simple de las 15 capacidades",
         favorable="≥ 80 con capacidades parejas (sin eslabones débiles).",
         desfavorable="Promedio aceptable con alguna capacidad ≤ 40 (el eslabón débil define la respuesta).",
         umbrales="Niveles SPAR. El GHS Index 2021 sirve de contraste externo (no habilitado).",
         sesgos="Puntajes altos no predijeron el desempeño en COVID-19: deben leerse junto a resultados.",
         gobernanza="Mide la capacidad ejecutiva del Ministerio en crisis y su coordinación con otras áreas.",
         evolucion="Comparar dentro de cada edición; mirar cambios post-pandemia.",
         fuentes="OMS e-SPAR (GHO SDGIHR2021, SDGIHR2018, SDGIHR), JEE, GHS Index.",
         temporalidad="adelantado", vacios="GHS Index y JEE: no habilitados en la red del entorno."),
    dict(n=16, nombre="Bioseguridad, contención y riesgo de amenazas biológicas",
         definicion="Capacidad de evitar liberaciones accidentales o deliberadas de agentes biológicos y de "
                    "contener eventos químicos, radiológicos y en fronteras.",
         metricas="SPAR C4.2 (bioseguridad y bioprotección de laboratorio), C11 (puntos de entrada), C14 "
                  "(químicos), C15 (radiológicos).",
         formula="Promedio de las 4 capacidades (subíndice de contención)",
         favorable="C4.2 ≥ 80 y C11 ≥ 80.",
         desfavorable="Laboratorios de alta contención con C4.2 bajo.",
         umbrales="Niveles SPAR.",
         sesgos="Autoevaluación; no hay registro público de laboratorios BSL-3/4 por país.",
         gobernanza="Seguridad nacional y diplomacia sanitaria (Convención de Armas Biológicas).",
         evolucion="Estructural; mirar cambios bruscos entre ediciones.",
         fuentes="OMS e-SPAR, JEE, Global BioLabs, GHS Index.",
         temporalidad="adelantado", vacios="Laboratorios BSL-4 por país (Global BioLabs): no habilitado."),
    dict(n=17, nombre="Resistencia a los antimicrobianos (RAM) y uso racional",
         definicion="Proporción de infecciones causadas por bacterias resistentes y calidad del uso de antibióticos.",
         metricas="% de bacteriemias por E. coli resistente a cefalosporinas de 3.ª generación y por SARM (ODS 3.d.2); "
                  "SPAR C9 (PCI).",
         formula="% resistente = aislamientos resistentes / aislamientos testeados × 100",
         favorable="Valores bajos y estables con vigilancia de cobertura amplia.",
         desfavorable="E. coli resistente > 40 % (opciones terapéuticas agotadas) o en suba rápida.",
         umbrales="Declaración política ONU 2024: -10 % muertes asociadas a RAM a 2030 y ≥ 70 % del consumo humano "
                  "de antibióticos del grupo Access (AWaRe).",
         sesgos="Vigilancia hospitalaria: sesga hacia casos graves; pocos aislamientos dan proporciones inestables; "
                "un país sin dato no es un país sin resistencia.",
         gobernanza="Revela capacidad regulatoria sobre venta de antibióticos y uso veterinario (One Health).",
         evolucion="Riesgo estructural a 10 años; mirar pendiente, no nivel de un año.",
         fuentes="OMS GLASS, ECDC EARS-Net, TrACSS (FAO-OMS-WOAH), IHME/GRAM.",
         temporalidad="adelantado (anticipa letalidad futura)",
         vacios="Consumo de antibióticos AWaRe (GLASS-AMU) y TrACSS: no están en la API abierta."),
    dict(n=18, nombre="Inmunización poblacional y confianza vacunal",
         definicion="Cobertura de vacunas del calendario y su sostenibilidad.",
         metricas="DTP3, MCV1, MCV2, neumococo, hepatitis B3, rotavirus, BCG, VPH (WUENIC); abandono MCV1-MCV2; "
                  "casos de sarampión por millón.",
         formula="Abandono = MCV1 - MCV2 (puntos); cobertura = vacunados / cohorte objetivo",
         favorable="≥ 90 % nacional en todas; MCV2 ≥ 95 % (inmunidad de rebaño del sarampión).",
         desfavorable="Cobertura alta con brotes (falla de cadena de frío, bolsones sin vacunar o sobreestimación "
                      "del denominador).",
         umbrales="Agenda de Inmunización 2030: 90 % de cobertura; sarampión: ≥ 95 % con dos dosis.",
         sesgos="WUENIC combina datos administrativos (denominador incierto, puede superar 100 %) y encuestas.",
         gobernanza="Caídas de cobertura son la señal más temprana de pérdida de confianza institucional.",
         evolucion="Mirar 5 años; COVID-19 provocó el mayor retroceso en 30 años.",
         fuentes="OMS/UNICEF WUENIC, OPS, Vaccine Confidence Project, Wellcome Global Monitor.",
         temporalidad="adelantado",
         vacios="Confianza vacunal por país (Vaccine Confidence Project, Wellcome): no habilitado."),
    dict(n=19, nombre="Disponibilidad, cadena de frío y farmacovigilancia",
         definicion="Si los medicamentos y vacunas esenciales están disponibles, se conservan y se vigilan sus efectos.",
         metricas="Disponibilidad en el sector público de insulina, estatinas, metformina y morfina oral (1/0); "
                  "SPAR C7.3 (logística y suministros); farmacéuticos por 10.000.",
         formula="Índice de disponibilidad = promedio de los 1/0 de medicamentos trazadores × 100",
         favorable="Todos los trazadores disponibles; C7.3 ≥ 80.",
         desfavorable="Falta de insulina o de morfina oral (falla grave de acceso a ENT y cuidados paliativos).",
         umbrales="Meta OMS (Plan ENT): 80 % de disponibilidad de medicamentos esenciales para ENT.",
         sesgos="Encuesta de capacidad ENT es autoinformada y binaria (disponibilidad 'general').",
         gobernanza="Revela capacidad de compra pública, regulación y logística.",
         evolucion="Esporádica (encuestas 2013-2021).",
         fuentes="OMS NCD Country Capacity Survey, OMS e-SPAR, Programa de Monitoreo Internacional de Medicamentos (Uppsala).",
         temporalidad="intermedio",
         vacios="Cadena de frío (evaluaciones EVM) y miembros del programa de farmacovigilancia de la OMS: sin API abierta."),
    dict(n=20, nombre="Brechas socioeconómicas y geográficas en mortalidad",
         definicion="Desigualdad en resultados y acceso entre ricos y pobres, zonas urbanas y rurales, y sexos.",
         metricas="Retraso de crecimiento quintil 1 vs quintil 5 y rural vs urbano; agua y saneamiento urbano vs "
                  "rural; gasto catastrófico rural vs urbano; brecha de HALE por sexo; Gini y Palma.",
         formula="Brecha absoluta = Q1 - Q5 (o rural - urbano); brecha relativa = Q1 / Q5",
         favorable="Razón Q1/Q5 cercana a 1; brechas en reducción.",
         desfavorable="Mejora del promedio con brecha creciente (progreso que deja afuera a los pobres).",
         umbrales="Sin umbral; se sigue la tendencia (OMS Health Inequality Monitor).",
         sesgos="Datos desagregados solo en años de encuesta (DHS/MICS); la razón es inestable con prevalencias bajas.",
         gobernanza="La desigualdad visible en salud deteriora la cohesión social y la legitimidad.",
         evolucion="Mirar 10 y 20 años.",
         fuentes="OMS Health Inequality Data Repository, JMP, DHS/MICS, BM.",
         temporalidad="rezagado",
         vacios="Mortalidad infantil por quintil de riqueza y mortalidad por nivel educativo: no están en la API abierta."),
    dict(n=21, nombre="Nutrición, seguridad alimentaria y malnutrición dual",
         definicion="Coexistencia de desnutrición (retraso, emaciación, anemia) y exceso de peso.",
         metricas="Retraso de crecimiento, emaciación y sobrepeso en menores de 5; sobrepeso en mujeres adultas; "
                  "obesidad adulta; anemia en mujeres 15-49; subalimentación; inseguridad alimentaria (FIES); "
                  "bandera de doble carga.",
         formula="Doble carga = (retraso ≥ 30 % o emaciación ≥ 15 %) y (sobrepeso mujeres ≥ 20 % o menores de 5 ≥ 15 %)",
         favorable="Retraso < 10 %, emaciación < 5 %, sobrepeso infantil < 5 %, anemia < 20 %.",
         desfavorable="Doble carga presente; anemia ≥ 40 % (problema grave).",
         umbrales="OMS-UNICEF (de Onis 2019) retraso: < 2,5 muy bajo, 2,5-10 bajo, 10-20 medio, 20-30 alto, ≥ 30 "
                  "muy alto; emaciación: ≥ 15 % muy alto; anemia: 20-40 moderado, ≥ 40 grave.",
         sesgos="Emaciación solo en años de encuesta y muy estacional. Doble carga simplificada (sin delgadez).",
         gobernanza="Política alimentaria intersectorial (agro, comercio, educación, etiquetado).",
         evolucion="Estructural; shocks por precios de alimentos y conflictos.",
         fuentes="UNICEF/OMS/BM JME, NCD-RisC, FAO (SOFI), OMS (anemia).",
         temporalidad="adelantado (nutrición infantil predice salud adulta)", vacios="—"),
    dict(n=22, nombre="Agua segura, saneamiento e higiene (WASH)",
         definicion="Acceso a agua potable, saneamiento y lavado de manos, y su carga de enfermedad.",
         metricas="Agua básica y gestionada de forma segura; saneamiento básico y seguro; higiene básica; "
                  "mortalidad atribuida a WASH inseguro (ODS 3.9.2).",
         formula="Escalera JMP: sin mejorar < limitado < básico < gestionado de forma segura",
         favorable="Gestión segura universal (ODS 6.1 y 6.2 a 2030).",
         desfavorable="Básico alto con gestionado seguro bajo (agua que llega pero contaminada).",
         umbrales="ODS 6: acceso universal gestionado de forma segura a 2030.",
         sesgos="Estimaciones JMP interpoladas entre encuestas; el 'gestionado de forma seguro' falta en muchos países.",
         gobernanza="Infraestructura municipal y provincial: depende de rectoría fuera del Ministerio de Salud.",
         evolucion="Estructural lenta.", fuentes="OMS/UNICEF JMP, OMS (carga atribuible).",
         temporalidad="adelantado (anticipa diarreas y desnutrición)", vacios="—"),
    dict(n=23, nombre="Salud ocupacional y exposición laboral",
         definicion="Lesiones y muertes vinculadas al trabajo y exposición a tóxicos.",
         metricas="Lesiones ocupacionales mortales y no mortales por 100.000 trabajadores (ODS 8.8.1); mortalidad "
                  "por intoxicación no intencional (ODS 3.9.3); profesionales de salud ocupacional por 100.000.",
         formula="Tasa = lesiones / trabajadores cubiertos × 100.000",
         favorable="Lesiones mortales bajas y descendentes con registro amplio.",
         desfavorable="Lesiones no mortales muy bajas con mortales altas (subregistro de las no mortales).",
         umbrales="Sin umbral internacional.",
         sesgos="Registros de seguros de riesgos del trabajo: excluyen informalidad (subestiman en países con "
                "alta informalidad).",
         gobernanza="Capacidad de inspección laboral y regulación química.",
         evolucion="Estructural.", fuentes="OIT ILOSTAT, OMS/OIT estimaciones conjuntas, OMS GHE.",
         temporalidad="rezagado", vacios="Carga de enfermedad ocupacional OMS/OIT por país y año: no en la API abierta."),
    dict(n=24, nombre="Contaminación atmosférica y carga atribuible",
         definicion="Exposición a material particulado fino y muertes atribuibles al aire contaminado.",
         metricas="PM2.5 media anual ponderada por población (total y urbana); mortalidad atribuible a "
                  "contaminación ambiental y doméstica estandarizada (ODS 3.9.1); combustibles limpios para cocinar.",
         formula="Fracción atribuible poblacional = Σ P(RR - 1) / [Σ P(RR - 1) + 1]",
         favorable="PM2.5 ≤ 5 µg/m³ (guía OMS 2021); combustibles limpios ≈ 100 %.",
         desfavorable="PM2.5 > 35 (por encima de la meta intermedia 1).",
         umbrales="Guía OMS 2021: 5 µg/m³ anual; metas intermedias 35, 25, 15 y 10.",
         sesgos="PM2.5 modelada por satélite; la carga atribuible depende de funciones exposición-respuesta.",
         gobernanza="Regulación ambiental, energía y transporte: rectoría compartida.",
         evolucion="Estructural; shocks por incendios forestales.",
         fuentes="OMS (GHO SDGPM25, SDGAIRBODA), BM, IHME, State of Global Air.",
         temporalidad="adelantado (exposición) y rezagado (mortalidad)", vacios="—"),
    dict(n=25, nombre="Cambio climático, eventos extremos y vectores",
         definicion="Exposición a calor extremo, desastres y expansión de enfermedades transmitidas por vectores.",
         metricas="Muertes por desastres por 100.000 (ODS 13.1.1); días con índice de calor > 35 °C; grados-día "
                  "de refrigeración; muertes y afectados por desastres climáticos (EM-DAT, ya en el proyecto); "
                  "incidencia de malaria.",
         formula="Exceso de mortalidad por calor = observadas - esperadas (requiere serie diaria: fuera de alcance)",
         favorable="Mortalidad por desastres en baja (Marco de Sendai).",
         desfavorable="Días de calor extremo en suba con sistema sin plan de calor.",
         umbrales="Sendai meta A: reducir la mortalidad por desastres 2020-2030 respecto de 2005-2015.",
         sesgos="Desastres: años con un gran evento distorsionan los promedios; usar medias de 5-10 años.",
         gobernanza="Integración del sector salud en planes de adaptación.",
         evolucion="Estructural a 20 años (proyecciones IPCC).",
         fuentes="EM-DAT, OMS, BM Climate Change Knowledge Portal, Lancet Countdown.",
         temporalidad="adelantado", vacios="Dengue y otras arbovirosis por país y año: no habilitado (OPS PLISA)."),
    dict(n=26, nombre="Interfaz humano-animal-ecosistema y zoonosis",
         definicion="Riesgo de zoonosis y capacidad One Health de prevenirlas.",
         metricas="SPAR C12 (zoonosis) y C13 (inocuidad de alimentos); muertes humanas por rabia; endemicidad de "
                  "leishmaniasis visceral y de Taenia solium.",
         formula="Subíndice One Health = promedio C12, C13",
         favorable="C12 ≥ 80; cero muertes por rabia transmitida por perros.",
         desfavorable="Muertes por rabia (falla de vacunación canina y profilaxis post-exposición).",
         umbrales="Zero by 30: cero muertes humanas por rabia transmitida por perros a 2030.",
         sesgos="Notificación de rabia muy incompleta en Asia y África.",
         gobernanza="Coordinación salud-agricultura-ambiente (cuadripartita FAO-OMS-WOAH-PNUMA).",
         evolucion="Estructural; brotes coyunturales (influenza aviar H5N1).",
         fuentes="OMS e-SPAR, OMS NTD, WOAH WAHIS, FAO.",
         temporalidad="adelantado", vacios="Brotes animales (WOAH WAHIS) y gripe aviar en humanos: no habilitados."),
    dict(n=27, nombre="Calidad de registros vitales y subregistro de mortalidad",
         definicion="Si las muertes se registran y con causa útil.",
         metricas="% de causas mal definidas (códigos basura); disponibilidad de datos para el índice UHC; "
                  "% de defunciones registradas (paso demográfico).",
         formula="% mal definidas = muertes con códigos R00-R99 / muertes registradas × 100",
         favorable="Completitud ≥ 90 % y mal definidas < 10 % (calidad alta, Mathers y col. 2005).",
         desfavorable="Mal definidas > 20 %: toda la carga por causa es poco confiable.",
         umbrales="Mathers y col. (Bull WHO 2005): calidad alta = completitud ≥ 90 % y mal definidas < 10 %.",
         sesgos="La serie de mal definidas de la API abierta llega a 2016.",
         gobernanza="Sin estadísticas vitales la rectoría planifica a ciegas: condición de todo lo demás.",
         evolucion="Lenta; mirar 10-20 años.",
         fuentes="OMS Mortality Database, ONU (registro civil), BM SPI.",
         temporalidad="estructural (condiciona la calidad de los demás KPI)",
         vacios="Completitud de causas de muerte reciente (OMS Mortality Database): no habilitado."),
    dict(n=28, nombre="Madurez de historia clínica, interoperabilidad y analítica sanitaria",
         definicion="Grado de digitalización del sistema de salud y de uso de los datos.",
         metricas="Historia clínica electrónica nacional, ley de HCE, estrategia de salud digital, política de "
                  "sistema de información, telesalud y big data (encuesta OMS 2015); SPI general, pilar 1 (uso de "
                  "datos) y 5 (infraestructura); usuarios de internet.",
         formula="Índice de madurez digital = promedio de los 1/0 de política × 100 (complementado con SPI)",
         favorable="HCE nacional con ley y estándares de interoperabilidad.",
         desfavorable="Estrategia sin ley ni HCE (madurez en papel).",
         umbrales="Sin umbral; modelo de madurez OPS IS4H como referencia.",
         sesgos="La encuesta OMS de salud digital es de 2015 (foto vieja); el SPI mide el sistema estadístico general.",
         gobernanza="Interoperabilidad depende de rectoría sobre prestadores privados y provincias.",
         evolucion="Saltos rápidos post-pandemia que la base 2015 no capta.",
         fuentes="OMS Global Observatory for eHealth, BM SPI, OPS IS4H, Global Digital Health Monitor.",
         temporalidad="adelantado", vacios="Global Digital Health Monitor (2023+): no habilitado."),
    dict(n=29, nombre="Gobernanza sanitaria, rectoría y transparencia de datos",
         definicion="Calidad institucional del Estado aplicada al sector salud.",
         metricas="Efectividad del gobierno, control de la corrupción, voz y rendición de cuentas, calidad "
                  "regulatoria (WGI); SPAR C1 (marco legal) y C2 (coordinación); ley de cobertura universal; "
                  "gasto en salud % del gasto público; SPI general.",
         formula="Índice compuesto = promedio de componentes normalizados",
         favorable="WGI > 0 y en suba; marco legal SPAR ≥ 80.",
         desfavorable="Corrupción alta con gasto en salud alto (fuga de recursos).",
         umbrales="WGI: escala -2,5 a 2,5 (0 = promedio mundial).",
         sesgos="WGI son percepciones agregadas; no específicas del sector salud.",
         gobernanza="Es la dimensión de gobernanza en sí misma.",
         evolucion="Lenta; quiebres por cambios de régimen.",
         fuentes="BM WGI, OMS e-SPAR, OMS (legislación UHC), BM SPI, Open Data Inventory.",
         temporalidad="estructural", vacios="Open Data Inventory: no habilitado."),
    dict(n=30, nombre="Inserción en redes globales de alerta y cooperación sanitaria",
         definicion="Participación del país en el RSI, redes de vigilancia y cooperación.",
         metricas="Presentación anual del SPAR (cumplimiento del RSI); SPAR C2 (Centro Nacional de Enlace); "
                  "gasto externo en salud (% del gasto); ayuda oficial recibida para salud; organizaciones "
                  "internacionales de las que es miembro.",
         formula="Cumplimiento = años con SPAR presentado / años desde 2021",
         favorable="SPAR presentado todos los años; dependencia externa baja salvo en países de ingreso bajo.",
         desfavorable="Años sin informe; dependencia externa > 30 % del gasto en salud (vulnerable a recortes de donantes).",
         umbrales="Sin umbral internacional.",
         sesgos="Participación formal ≠ cooperación efectiva.",
         gobernanza="Diplomacia sanitaria y acceso a contramedidas en emergencias.",
         evolucion="Shocks por recortes de cooperación (2025).",
         fuentes="OMS e-SPAR, OMS GHED, OCDE CRS, membresías (alianzas/ del proyecto).",
         temporalidad="intermedio", vacios="Membresía en GOARN, GISRS y GLASS por país: no hay base descargable."),
]


# ---------------------------------------------------------------------------
# Marco metodológico (texto del .md)
# ---------------------------------------------------------------------------
MARCO = """
## Marco metodológico

**Unidad y clave.** País-año, clave `iso3` + `anio` (ISO 3166-1 alfa-3), la misma que el resto del proyecto.
Período 2000 en adelante. Año de referencia recomendado para comparar: el último año con dato de al menos
dos tercios de los países en cada variable (la columna `ultimo_anio` y `paises_dato_reciente` lo muestran).

**Tipo de dato (siempre visible).** Cada variable lleva uno de estos rótulos y no se mezclan sin decirlo:
- *observado*: registro administrativo o encuesta con muestra (p. ej. gasto de bolsillo, parto asistido);
- *notificado*: vigilancia, sujeto a subnotificación (casos de sarampión, rabia, RAM);
- *modelado*: estimación con modelo estadístico (HALE, mortalidad materna, PM2.5, VIH);
- *estimado*: combina datos informados y encuestas (coberturas WUENIC);
- *autoevaluacion*: lo informa el propio Estado (SPAR, Atlas de Salud Mental, encuesta de capacidad ENT);
- *politica*: existencia de una ley, plan o servicio (1/0).

**Estandarización etaria.** Para comparar países se usan tasas estandarizadas por edad (población estándar
de la OMS) cuando existen: mortalidad ENT, suicidio, contaminación del aire, tabaquismo, inactividad física,
obesidad. Las tasas crudas solo describen carga absoluta. La estructura etaria (KPI 5-6) no puntúa la gestión:
se usa para elegir pares y para ajustar.

**Normalización a 0-100 (para el futuro scoring).** 1) Orientar cada variable con su `sentido` (las de sentido
-1 se invierten); 2) recortar en los percentiles 2,5 y 97,5 del año de referencia (winsorización) para que un
valor extremo no aplaste al resto; 3) min-max a 0-100 contra ese rango mundial; como alternativa, rango
percentil. Las de sentido 0 (camas, cesáreas, gasto externo) se puntúan por distancia a un rango de referencia
explícito, no por "más es mejor".

**Ponderación e incertidumbre.** Base: pesos iguales entre variables de un KPI y entre KPI de una dimensión.
Se reporta siempre el puntaje de cada dimensión por separado (no un número único). Ajuste por incertidumbre:
las variables *modeladas* con intervalos amplios y las *autoevaluaciones* pesan la mitad en la versión
"conservadora"; el análisis de sensibilidad compara pesos iguales, conservadora y componentes principales.

**Datos faltantes y subregistro.** No se imputan ceros (un país sin malaria informada no tiene malaria cero,
salvo que la OMS lo declare no endémico). Se arrastra el último dato hasta 5 años con marca de antigüedad.
Un KPI se calcula si tiene al menos 2/3 de sus variables; si no, queda vacío y se informa. Las variables de
calidad del dato (KPI 27) abren una bandera: si las causas mal definidas superan 20 %, todos los KPI por causa
del país llevan advertencia.

**Comparación internacional.** Pares = misma región del Banco Mundial y nivel de ingreso, y etapa de transición
demográfica (fecundidad y edad mediana del paso demográfico). Se informa la posición dentro de los pares y en
el mundo.

**Causalidad y falacia ecológica.** Las correlaciones entre países no prueban causalidad ni describen riesgo
individual. Las relaciones causales que se usan en el análisis sistémico son solo las respaldadas por literatura
epidemiológica (p. ej. WASH → diarrea → desnutrición; tabaco → ENT; cobertura MCV2 → brotes de sarampión).

**Indicadores adelantados y rezagados.** Adelantados: coberturas (vacunas, prenatal), factores de riesgo
(tabaco, PM2.5, nutrición infantil), capacidades RSI, personal de salud, RAM. Rezagados: mortalidad, HALE,
carga por causa. Estructurales: estructura etaria, calidad del registro, gobernanza.

**Contradicciones a vigilar (futuras alertas).**
1. Cobertura MCV1/MCV2 ≥ 90 % y casos de sarampión > 10 por millón (falla de cadena de frío, denominador o bolsones).
2. Mortalidad infantil baja y suicidio adolescente/juvenil en suba (crisis de salud mental con indicadores clásicos buenos).
3. Muchas camas por habitante y causas mal definidas > 20 % (capacidad hospitalaria con información pobre).
4. Índice UHC alto y gasto catastrófico alto (cobertura que empobrece).
5. SPAR alto y brotes recurrentes o mortalidad materna alta (autoevaluación optimista).
6. Parto asistido > 95 % y RMM > 70 (problema de calidad obstétrica, no de acceso).
7. Doble carga de malnutrición (desnutrición infantil + sobrepeso adulto en la misma población).
8. Agua básica alta y mortalidad WASH alta (agua que llega pero no es segura).

**Lo que NO entra.** Siguiendo el pedido, no hay indicadores macroeconómicos (PIB, inflación, deuda, comercio,
inversión, productividad). El gasto en salud sí entra como economía de la salud del sistema sanitario.
"""


def _lista(x):
    return ", ".join(str(k) for k in x)


def tabla_variables(cobertura, panel_cols):
    filas = []
    for v in VARIABLES_DESCARGA:
        c = cobertura.loc[v["columna"]] if v["columna"] in cobertura.index else None
        filas.append({
            "kpi": _lista(v["kpi"]), "variable": v["columna"], "origen": "descarga nueva",
            "fuente": {"OMS": "OMS GHO", "BM": "Banco Mundial", "OIT": "OIT ILOSTAT"}[v["fuente"]],
            "codigo": v["codigo"], "filtro": "; ".join(f"{k}={w}" for k, w in v["filtro"].items()),
            "unidad": v["unidad"], "sentido": v["sentido"], "tipo_dato": v["tipo"],
            "descripcion": v["descripcion"],
            "paises_con_dato": None if c is None else c.paises_con_dato,
            "primer_anio": None if c is None else c.primer_anio,
            "ultimo_anio": None if c is None else c.ultimo_anio,
            "paises_dato_reciente": None if c is None else c.paises_dato_reciente,
        })
    for col, (kpis, origen) in EXISTENTES.items():
        filas.append({"kpi": _lista(kpis), "variable": col, "origen": f"ya en el proyecto: {origen}",
                      "descripcion": "" if col in panel_cols or col == "n_organizaciones_clave"
                      else "AVISO: no está en el panel"})
    for concepto, kpis in DEMOGRAFIA.items():
        filas.append({"kpi": _lista(kpis), "variable": concepto, "origen": "paso demografia_poblacional (otro hilo)"})
    for col, (kpis, unidad, sentido, formula) in DERIVADAS.items():
        filas.append({"kpi": _lista(kpis), "variable": col, "origen": "calculada (vista v_pais_epidemiologia)",
                      "unidad": unidad, "sentido": sentido, "descripcion": formula})
    t = pd.DataFrame(filas)
    t["_k"] = t.kpi.str.split(",").str[0].astype(int)
    return t.sort_values(["_k", "origen", "variable"], kind="stable").drop(columns="_k")


def tabla_kpis(variables):
    filas = []
    for k in KPIS:
        n = k["n"]
        vars_k = variables[variables.kpi.str.split(", ").apply(lambda ks: str(n) in ks)]
        filas.append({
            "kpi": n, "dimension": DIMENSIONES[DIMENSION_KPI[n]], "nombre": k["nombre"],
            "A_definicion": k["definicion"], "B_metricas": k["metricas"], "B_formula": k["formula"],
            "C_favorable": k["favorable"], "C_desfavorable": k["desfavorable"], "C_umbrales": k["umbrales"],
            "C_sesgos_limitaciones": k["sesgos"], "D_gobernanza": k["gobernanza"], "E_evolucion": k["evolucion"],
            "F_fuentes": k["fuentes"], "temporalidad": k["temporalidad"],
            "variables": ", ".join(vars_k.variable), "n_variables": len(vars_k),
            "n_descargadas": int((vars_k.origen == "descarga nueva").sum()),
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
        pd.DataFrame({"tipo_dato": ["observado", "notificado", "modelado", "estimado", "autoevaluacion", "politica"],
                      "significado": ["registro o encuesta", "vigilancia (subnotificación)", "modelo estadístico",
                                      "datos informados + encuestas", "lo informa el Estado", "ley/plan/servicio 1/0"]}
                     ).to_excel(x, sheet_name="Tipos_de_dato", index=False)
        for hoja in x.sheets.values():
            for col in hoja.columns:
                hoja.column_dimensions[col[0].column_letter].width = min(
                    60, max(10, max(len(str(c.value or "")) for c in col[:40]) * 0.9))
            hoja.freeze_panes = "B2"

    md = ["# Matriz maestra de 30 KPI epidemiológicos y de salud poblacional", "",
          "Proyecto *Country Epidemiological & Population Health Intelligence*. Archivo generado por "
          "`salud_epidemiologica/extraer_salud_epidemiologica.py` desde `matriz_kpi.py` (no editar a mano).", "",
          f"- {len(kpis)} KPI en {len(DIMENSIONES)} dimensiones; "
          f"{(variables.origen == 'descarga nueva').sum()} variables nuevas descargadas, "
          f"{variables.origen.str.startswith('ya en').sum()} que el proyecto ya tenía, "
          f"{variables.origen.str.startswith('paso demografia').sum()} conceptos del paso demográfico y "
          f"{variables.origen.str.startswith('calculada').sum()} calculadas.",
          "- Detalle por variable (código, filtro, tipo de dato, países con dato, primer y último año): "
          "`variables_kpi.csv` y la hoja *Variables* de `matriz_maestra_30_kpi.xlsx`.",
          "- Cómo se actualiza: `python salud_epidemiologica/extraer_salud_epidemiologica.py` (desde `etl/`) baja los "
          "datos a `datos/pais_epi_*_anual.csv` (clave iso3 + anio) y reescribe esta matriz; después "
          "`paso3_dimensiones_nuevas.py` los suma al panel y `modelo_unificado/construir_master.py` a la base "
          "(tablas `hecho_pais_epi_*`, vista `v_pais_epidemiologia` con las calculadas). La rutina mensual lo hace sola.",
          "", MARCO.strip(), "",
          "## Resumen de la matriz", "",
          "| KPI | Dimensión | Indicador | Variables (nuevas) | Temporalidad |", "|---|---|---|---|---|"]
    for _, r in kpis.iterrows():
        md.append(f"| {r.kpi} | {r.dimension} | {r.nombre} | {r.n_variables} ({r.n_descargadas}) | {r.temporalidad} |")
    md += ["", "## Fichas por KPI", ""]
    for _, r in kpis.iterrows():
        md += [f"### {r.kpi}. {r.nombre}", f"*{r.dimension}*", "",
               f"- **A. Conceptualización.** {r.A_definicion}",
               f"- **B. Variables y métricas.** {r.B_metricas} Fórmula: {r.B_formula}",
               f"- **C. Interpretación.** Favorable: {r.C_favorable} Desfavorable: {r.C_desfavorable} "
               f"Umbrales: {r.C_umbrales} Sesgos y limitaciones: {r.C_sesgos_limitaciones}",
               f"- **D. Gobernanza.** {r.D_gobernanza}",
               f"- **E. Evolución.** {r.E_evolucion}",
               f"- **F. Fuentes.** {r.F_fuentes}",
               f"- **Variables en la base:** `{'`, `'.join(r.variables.split(', '))}`",
               f"- **Vacíos de datos:** {r.vacios_de_datos}", ""]
    (carpeta / "MATRIZ_MAESTRA_30_KPI.md").write_text("\n".join(md), encoding="utf-8")
    print(f"   -> matriz: {len(kpis)} KPI, {len(variables)} filas de variables "
          f"(MATRIZ_MAESTRA_30_KPI.md, matriz_maestra_30_kpi.csv/.xlsx, variables_kpi.csv)")
