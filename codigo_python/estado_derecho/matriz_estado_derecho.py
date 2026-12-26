"""
MATRIZ MAESTRA DE LOS 30 KPI JURÍDICOS Y DE ESTADO DE DERECHO (fuente única de verdad).

Proyecto "Country Legal & Rule of Law Intelligence" (diciembre 2026). Primera instrucción del pedido:
la matriz maestra y un marco metodológico reproducible, sin analizar todavía un país concreto.

De acá salen:
  - VARIABLES_DESCARGA: lo que baja extraer_estado_derecho.py (fuente, código, transformación, columna).
  - EXISTENTES: variables que el KPI usa y ya están en el proyecto (WGI y V-Dem de fuentes_nuevas).
  - DERIVADAS: las que calcula la vista v_pais_estado_derecho del master (brechas ley-práctica, cocientes).
  - KPIS: la ficha de cada KPI (A conceptualización, B variables y métricas, C interpretación,
    D poder y gobernabilidad, E evolución, F fuentes) más vacíos de datos.
  - escribir_matriz(): MATRIZ_MAESTRA_30_KPI.md, matriz_maestra_30_kpi.csv, variables_kpi.csv y
    matriz_maestra_30_kpi.xlsx (con la cobertura real de cada variable).

Convenciones de cada variable:
  plano    iure  = lo que dice la norma (texto constitucional, ley); facto = lo que pasa en la práctica;
           mixto = evaluación que combina norma y práctica (p. ej. Doing Business, Freedom House).
  sentido  +1 = más es mejor para el Estado de derecho, -1 = más es peor, 0 = depende (se explica).
  tipo     normativo (codificación del texto legal: 1/0), experto (panel de expertos con modelo de medición,
           V-Dem), caso_estandarizado (caso hipotético evaluado por abogados locales, Doing Business),
           registro (estadística administrativa: cárceles, homicidios), encuesta (hogares o empresas),
           indice_compuesto (agrega otras fuentes: IPC, Freedom House, RSF), autoevaluacion (lo informa el Estado).
"""

from pathlib import Path

import pandas as pd

DIMENSIONES = {
    1: "Supremacía constitucional y calidad normativa",
    2: "Independencia y gobierno judicial",
    3: "Acceso a la justicia y eficiencia procesal",
    4: "Derecho civil, patrimonial y contractual",
    5: "Derecho administrativo y control estatal",
    6: "Justicia penal y garantías",
    7: "Integridad, corrupción y compliance",
    8: "Derechos humanos y tutela efectiva",
    9: "Derecho digital, privacidad e innovación legal",
    10: "Derecho internacional y cooperación jurídica",
}
DIMENSION_KPI = {k: (k - 1) // 3 + 1 for k in range(1, 31)}

# Tablas de salida (archivo en datos/ -> tabla del master hecho_pais_jur_<clave>)
ARCHIVO_TABLA = {
    "constitucional": "pais_jur_constitucional_normativo_anual.csv",
    "judicial": "pais_jur_judicial_procesal_anual.csv",
    "civil": "pais_jur_civil_patrimonial_anual.csv",
    "administrativo": "pais_jur_administrativo_integridad_anual.csv",
    "penal": "pais_jur_penal_garantias_anual.csv",
    "derechos": "pais_jur_derechos_humanos_anual.csv",
    "digital": "pais_jur_digital_internacional_anual.csv",
}

LATENTE = "escala latente V-Dem (aprox. -5 a 5; 0 = media histórica)"


def _v(kpi, columna, fuente, codigo, tabla, unidad, sentido, tipo, plano, descripcion, **extra):
    return {"kpi": kpi if isinstance(kpi, list) else [kpi], "columna": columna, "fuente": fuente,
            "codigo": codigo, "tabla": tabla, "unidad": unidad, "sentido": sentido, "tipo": tipo,
            "plano": plano, "descripcion": descripcion, **extra}


def _vdem(kpi, columna, codigo, tabla, descripcion, sentido=+1, unidad=LATENTE, plano="facto"):
    return _v(kpi, columna, "VDEM", codigo, tabla, unidad, sentido, "experto", plano, descripcion)


def _ccp(kpi, columna, codigo, tabla, descripcion, regla="si_no", sentido=+1, unidad="1/0"):
    """Comparative Constitutions Project. regla: si_no (1 sí, 2/3/98 no), alguno (multirrespuesta:
    1 si alguna opción marcada), cuenta (n.º de opciones marcadas) o una función propia del extractor."""
    return _v(kpi, columna, "CCP", codigo, tabla, unidad, sentido, "normativo", "iure", descripcion, regla=regla)


def _db(kpi, columna, codigo, tabla, unidad, sentido, descripcion, plano="mixto"):
    """Doing Business (Banco Mundial, base archivada, fuente 1): años DB2004-DB2020 (datos 2003-2019)."""
    return _v(kpi, columna, "BM", codigo, tabla, unidad, sentido, "caso_estandarizado", plano, descripcion,
              fuente_bm=1)


# ---------------------------------------------------------------------------
# Variables que se bajan (V-Dem v16, CCP v5, Banco Mundial, Our World in Data)
# ---------------------------------------------------------------------------
VARIABLES_DESCARGA = [
    # ---------------- 1. Supremacía constitucional y calidad normativa ----------------
    _ccp(1, "edad_constitucion_anios", "SYSTYEAR", "constitucional",
         "Años desde la promulgación del sistema constitucional vigente (año - SYSTYEAR)", regla="edad",
         sentido=0, unidad="años"),
    _ccp(1, "es_anio_enmienda_constitucional", "EVNTTYPE", "constitucional",
         "1 si ese año hubo una enmienda constitucional formal (EVNTTYPE = 1 o 6)", regla="enmienda", sentido=0),
    _ccp(1, "enmiendas_constitucionales_10a", "EVNTTYPE", "constitucional",
         "Cantidad de años con enmienda constitucional en los últimos 10 (incluye el año)", regla="enmiendas_10a",
         sentido=0, unidad="años con enmienda en 10"),
    _ccp(1, "reemplazos_constitucionales_30a", "EVNTTYPE", "constitucional",
         "Constituciones nuevas, interinas o reinstauradas en los últimos 30 años (EVNTTYPE = 2, 3 o 5)",
         regla="reemplazos_30a", sentido=-1, unidad="eventos en 30 años"),
    _ccp(1, "es_constitucion_suspendida", "EVNTTYPE", "constitucional",
         "1 si la constitución estuvo suspendida ese año (EVNTTYPE = 7)", regla="suspension", sentido=-1),
    _ccp(1, "es_clausulas_petreas", "UNAMEND", "constitucional",
         "La constitución declara partes no reformables (cláusulas pétreas)", sentido=0),
    _ccp(1, "es_tribunal_constitucional", "INTERP_2|JUDCRTS_2", "constitucional",
         "La constitución prevé un tribunal o consejo constitucional", regla="alguno"),
    _ccp(1, "es_control_difuso_tribunales_ordinarios", "INTERP_1", "constitucional",
         "Cualquier tribunal ordinario puede interpretar la constitución (control difuso)", regla="alguno", sentido=0),
    _ccp(1, "n_legitimados_inconstitucionalidad", "CHALLEG_1-9", "constitucional",
         "Cantidad de actores con legitimación para impugnar la constitucionalidad de una ley (0-9)",
         regla="cuenta", unidad="actores (0-9)"),
    _ccp([1, 22], "es_accion_publica_inconstitucionalidad", "CHALLEG_8", "constitucional",
         "El público puede impugnar la constitucionalidad de leyes (acción popular o queja)", regla="alguno"),
    _ccp(2, "es_clausula_estado_derecho", "RULELAW", "constitucional",
         "La constitución contiene una declaración general de Estado de derecho o legalidad"),
    _vdem(1, "control_judicial_constitucionalidad_vdem", "v2jureview", "constitucional",
          "Revisión judicial: ¿algún tribunal tiene autoridad para declarar inconstitucional una norma? (práctica)"),
    _vdem([1, 13], "ejecutivo_respeta_constitucion_vdem", "v2exrescon", "constitucional",
          "Respeto del ejecutivo a la constitución (altos = el jefe de gobierno y ministros la respetan)"),
    _vdem([1, 9], "cumplimiento_fallos_corte_suprema_vdem", "v2juhccomp", "constitucional",
          "El gobierno cumple las decisiones importantes de la corte suprema con las que no está de acuerdo"),
    _vdem([2, 13], "leyes_transparentes_aplicacion_predecible_vdem", "v2cltrnslw", "constitucional",
          "Las leyes son claras, están bien publicitadas, son coherentes y se aplican de forma predecible"),
    _v(2, "estado_derecho_bti_1_10", "OWID", "rule-of-law-index-bti", "constitucional", "puntaje 1-10", +1,
       "experto", "mixto", "BTI (Bertelsmann): criterio Estado de derecho (separación de poderes, independencia "
       "judicial, persecución del abuso de cargo, derechos civiles); bienal",
       columna_owid="rule_of_law_bti"),
    _ccp(3, "es_decreto_jefe_estado", "HOSDEC", "constitucional",
         "El jefe de Estado tiene poder de decreto con fuerza de ley", sentido=-1),
    _ccp(3, "es_decreto_jefe_gobierno", "HOGDEC", "constitucional",
         "El jefe de gobierno tiene poder de decreto con fuerza de ley", sentido=-1),
    _ccp(3, "es_estado_emergencia_previsto", "EM", "constitucional",
         "La constitución regula el estado de emergencia, sitio, guerra o ley marcial", sentido=0),
    _ccp(3, "es_suspension_derechos_emergencia", "EMRIGHTS", "constitucional",
         "La constitución permite suspender o restringir derechos durante la emergencia", sentido=-1),
    _ccp(3, "n_actores_aprueban_emergencia", "EMAPPR_2-8", "constitucional",
         "Cantidad de órganos que deben aprobar la declaración de emergencia (más = más control)",
         regla="cuenta", unidad="órganos (0-7)"),
    _vdem(3, "jefe_estado_propone_leyes_vdem", "v2exdfpphs", "constitucional",
          "Poder práctico del jefe de Estado para proponer legislación (alto = más poder legislativo del ejecutivo)",
          sentido=0),
    # ---------------- 2. Independencia y gobierno judicial ----------------
    _ccp(4, "es_independencia_judicial_declarada", "JUDIND", "judicial",
         "La constitución declara explícitamente la independencia del poder judicial"),
    _vdem(4, "independencia_corte_suprema_vdem", "v2juhcind", "judicial",
          "Independencia de la corte suprema: decide sin reflejar los deseos del gobierno"),
    _vdem(4, "independencia_tribunales_inferiores_vdem", "v2juncind", "judicial",
          "Independencia de los tribunales inferiores"),
    _v([4, 17], "estado_derecho_freedom_house_0_16", "VDEM", "e_fh_rol", "judicial", "puntaje 0-16", +1,
       "indice_compuesto", "mixto", "Freedom House, categoría F (Estado de derecho): poder judicial independiente, "
       "debido proceso, protección frente al uso ilegítimo de la fuerza, igualdad ante la ley (vía V-Dem)"),
    _vdem(5, "ausencia_purgas_judiciales_vdem", "v2jupurge", "judicial",
          "Purgas judiciales: alto = el ejecutivo no remueve jueces arbitrariamente"),
    _vdem(5, "ausencia_ataques_gobierno_judicial_vdem", "v2jupoatck", "judicial",
          "Ataques del gobierno a la integridad del poder judicial: alto = no hay ataques públicos"),
    _vdem(5, "ausencia_ampliacion_cortes_vdem", "v2jupack", "judicial",
          "Ampliación de cortes (court packing): alto = no se agregan jueces por motivos políticos"),
    _vdem(5, "rendicion_cuentas_judicial_vdem", "v2juaccnt", "judicial",
          "Rendición de cuentas judicial: los jueces con falta grave son removidos o sancionados"),
    _ccp(5, "es_consejo_magistratura", "JC", "judicial",
         "La constitución prevé un Consejo de la Magistratura o comisión judicial"),
    _ccp(5, "es_consejo_nomina_corte_suprema", "SUPNOM_6", "judicial",
         "El Consejo o comisión judicial interviene en la nominación de jueces de la corte suprema", regla="alguno"),
    _ccp(5, "n_actores_nominacion_corte_suprema", "SUPNOM_1-7", "judicial",
         "Cantidad de órganos que intervienen en la nominación de jueces de la corte suprema", regla="cuenta",
         unidad="órganos (0-7)"),
    _ccp(5, "n_actores_aprobacion_corte_suprema", "SUPAP_1-7", "judicial",
         "Cantidad de órganos que deben aprobar la designación de jueces de la corte suprema", regla="cuenta",
         unidad="órganos (0-7)"),
    _ccp(5, "es_destitucion_jueces_discrecional", "JREMCON_1", "judicial",
         "Los jueces pueden ser destituidos por 'insatisfacción general' (remoción poco restringida)",
         regla="alguno", sentido=-1),
    _ccp(6, "es_salarios_judiciales_protegidos", "JUDSAL", "judicial",
         "La constitución protege los salarios judiciales frente a la intervención del gobierno"),
    _ccp(6, "es_fallos_corte_suprema_definitivos", "JUDFIN", "judicial",
         "Las decisiones del máximo tribunal ordinario son definitivas"),
    _vdem(6, "reforma_judicial_vdem", "v2jureform", "judicial",
          "Reformas judiciales del año: bajo = reducen la autonomía o competencias judiciales; alto = las amplían",
          sentido=0),
    _vdem([6, 19], "ausencia_corrupcion_judicial_vdem", "v2jucorrdc", "judicial",
          "Decisiones judiciales corruptas: alto = jueces y litigantes casi nunca pagan sobornos por un fallo"),
    # ---------------- 3. Acceso a la justicia y eficiencia procesal ----------------
    _vdem(7, "acceso_justicia_hombres_vdem", "v2clacjstm", "judicial",
          "Acceso a la justicia para los hombres: pueden llevar casos a tribunales y ser oídos con garantías"),
    _vdem(7, "acceso_justicia_mujeres_vdem", "v2clacjstw", "judicial", "Acceso a la justicia para las mujeres"),
    _vdem(7, "indice_acceso_justicia_vdem_0_1", "v2xcl_acjst", "judicial",
          "Índice de acceso a la justicia (promedio hombres y mujeres)", unidad="índice 0-1"),
    _ccp(7, "es_derecho_abogado", "COUNS", "judicial", "Derecho a abogado defensor desde la imputación o detención"),
    _ccp(7, "es_defensa_publica_gratuita", "COUNSCOS", "judicial",
         "La defensa se provee a costa del Estado (defensa pública)"),
    _v(7, "denuncia_violencia_fisica_pct", "OWID", "share-of-victims-who-reported-crime-to-the-police", "judicial",
       "% de víctimas", +1, "encuesta", "facto",
       "ODS 16.3.1: víctimas de violencia física que denunciaron a la policía u otra autoridad",
       columna_owid="_16_3_1__vc_prr_phyv__both_sexes"),
    _v(7, "denuncia_robo_pct", "OWID", "share-of-victims-who-reported-crime-to-the-police", "judicial",
       "% de víctimas", +1, "encuesta", "facto", "ODS 16.3.1: víctimas de robo que denunciaron",
       columna_owid="_16_3_1__vc_prr_robb__both_sexes"),
    _db(8, "contratos_tiempo_total_dias", "ENF.CONT.DURS.DY", "judicial", "días", -1,
        "Cumplimiento de contratos: tiempo desde la demanda hasta el cobro (disputa comercial estándar)"),
    _db(8, "contratos_tiempo_juicio_sentencia_dias", "ENF.CONT.COEN.TRJU.DY", "judicial", "días", -1,
        "Tiempo de juicio y sentencia (primera instancia)"),
    _db(8, "contratos_tiempo_presentacion_notificacion_dias", "ENF.CONT.COEN.FLSR.DY", "judicial", "días", -1,
        "Tiempo de presentación de la demanda y notificación"),
    _db(8, "contratos_costo_pct_reclamo", "ENF.CONT.COEN.COST.ZS", "judicial", "% del monto reclamado", -1,
        "Costo total de litigar (abogados, tasas judiciales, ejecución)"),
    _db(8, "contratos_honorarios_abogado_pct_reclamo", "ENF.CONT.COEN.ATFE.PR", "judicial",
        "% del monto reclamado", -1, "Honorarios de abogado"),
    _db(8, "contratos_tasas_judiciales_pct_reclamo", "ENF.CONT.COEN.CTFE.PR", "judicial",
        "% del monto reclamado", -1, "Tasas judiciales"),
    _db(9, "contratos_tiempo_ejecucion_sentencia_dias", "ENF.CONT.COEN.ENJU.DY", "judicial", "días", -1,
        "Tiempo de ejecución de la sentencia (desde el fallo firme hasta el cobro)"),
    _db(9, "contratos_gestion_casos_0_6", "ENF.CONT.COEN.CSMG", "judicial", "índice 0-6", +1,
        "Gestión de casos: estándares de tiempo, aplazamientos, informes de desempeño, conferencia previa", "iure"),
    _db(9, "contratos_automatizacion_tribunales_0_4", "ENF.CONT.COEN.CTAU", "judicial", "índice 0-4", +1,
        "Automatización: presentación y notificación electrónica, pago electrónico de tasas, publicación de fallos"),
    _db(9, "contratos_estructura_tribunales_0_5", "ENF.CONT.COEN.CTSP.DB1719", "judicial", "índice 0-5", +1,
        "Estructura y procedimientos: tribunal comercial especializado, pequeñas causas, embargo preventivo"),
    _v(9, "empresas_tribunales_restriccion_grave_pct", "BM", "IC.FRM.CORR.CRIME9", "judicial", "% de empresas", -1,
       "encuesta", "facto", "Enterprise Surveys: empresas que ven al sistema judicial como una restricción grave",
       fuente_bm=13),
    # ---------------- 4. Derecho civil, patrimonial y contractual ----------------
    _db(10, "contratos_calidad_procesos_judiciales_0_18", "ENF.CONT.COEN.QUJP.XD", "civil", "índice 0-18", +1,
        "Calidad de los procesos judiciales (estructura, gestión de casos, automatización, ADR)", "iure"),
    _db(10, "contratos_tramites_n", "ENF.CONT.COEN.PROC.NO", "civil", "trámites", -1,
        "Cantidad de trámites para hacer cumplir un contrato (metodología hasta DB2016)"),
    _vdem(10, "indice_corrupcion_sector_publico_vdem_0_1", "v2x_pubcorr", "civil",
          "Índice de corrupción del sector público (alto = más corrupción; sesga la ejecución de contratos con el "
          "Estado)", sentido=-1, unidad="índice 0-1"),
    _db(11, "registro_propiedad_calidad_administracion_tierras_0_30",
        "IC.REG.PRRT.QUAL.LNDADM.XD.030.DB16", "civil", "índice 0-30", +1,
        "Calidad de la administración de tierras (infraestructura, transparencia, cobertura, disputas, igualdad)"),
    _db(11, "registro_propiedad_confiabilidad_infraestructura_0_8",
        "IC.REG.PRRT.RELI.INFR.XD.09.DB1619", "civil", "índice 0-8", +1,
        "Confiabilidad de la infraestructura registral y catastral (digitalización, vinculación)"),
    _db(11, "registro_propiedad_transparencia_0_6", "IC.REG.PRRT.TRAP.INFO.XD.06.DB1619", "civil", "índice 0-6", +1,
        "Transparencia de la información registral (aranceles, plazos, quejas, estadísticas)"),
    _db(11, "registro_propiedad_cobertura_geografica_0_8", "IC.REG.PRRT.GEO.COVR.XD.08.DB1619", "civil",
        "índice 0-8", +1, "Cobertura geográfica del registro y del catastro"),
    _db(11, "registro_propiedad_resolucion_disputas_0_8", "IC.REG.PRRT.LAND.DISP.XD.08.DB1619", "civil",
        "índice 0-8", +1, "Resolución de disputas de tierras (garantías, tiempo de primera instancia)"),
    _db(11, "registro_propiedad_igualdad_acceso_menos2_0", "IC.REG.PRRT.EQACCS.XD.08.DB1619", "civil",
        "índice -2 a 0", +1, "Igualdad de acceso a la propiedad (mujeres solteras y casadas; 0 = igualdad)", "iure"),
    _db(11, "registro_propiedad_tiempo_dias", "IC.REG.PRRT.DURS.TM", "civil", "días", -1,
        "Tiempo para registrar una transferencia de inmueble"),
    _db(11, "registro_propiedad_costo_pct_valor", "IC.REG.PRRT.COST.PRT.VAL", "civil", "% del valor", -1,
        "Costo de registrar la transferencia (impuestos, aranceles, honorarios)"),
    _db(11, "registro_propiedad_tramites_n", "IC.REG.PRRT.PROC.NO", "civil", "trámites", -1,
        "Trámites para registrar la propiedad"),
    _vdem(11, "indice_derechos_propiedad_vdem_0_1", "v2xcl_prpty", "civil",
          "Índice de derechos de propiedad privada (adquirir, vender, heredar sin interferencia)",
          unidad="índice 0-1"),
    _v(11, "cpia_derechos_propiedad_1_6", "BM", "IQ.CPA.PROP.XQ", "civil", "puntaje 1-6", +1, "experto", "mixto",
       "CPIA del Banco Mundial: derechos de propiedad y gobernanza basada en reglas (solo países AIF)", fuente_bm=2),
    _v(11, "derechos_tierra_documentados_pct", "OWID", "legally-recognized-rights-to-land", "civil",
       "% de adultos", +1, "encuesta", "facto",
       "ODS 1.4.2: adultos con derechos de tenencia de la tierra documentados legalmente",
       columna_owid="_1_4_2__sp_lgl_lnddoc__both_sexes"),
    _ccp(11, "es_derecho_propiedad_constitucional", "PROPRGHT", "civil", "Derecho a la propiedad privada"),
    _ccp(11, "es_expropiacion_con_indemnizacion", "EXPRCOMP", "civil",
         "La constitución exige indemnización en la expropiación", regla="expropiacion"),
    _db(12, "insolvencia_tasa_recupero_centavos_dolar", "RESLV.ISV.RCOV.RT", "civil", "centavos por dólar", +1,
        "Resolución de insolvencia: cuánto recuperan los acreedores garantizados", "facto"),
    _db(12, "insolvencia_tiempo_anios", "RESLV.ISV.DURS.YR", "civil", "años", -1,
        "Tiempo del proceso de insolvencia"),
    _db(12, "insolvencia_costo_pct_patrimonio", "RESLV.ISV.COST.ZS", "civil", "% del patrimonio", -1,
        "Costo del proceso de insolvencia"),
    _db(12, "insolvencia_solidez_marco_0_16", "RESLV.ISV.SOIF.06.DB1519", "civil", "índice 0-16", +1,
        "Solidez del marco legal de insolvencia (inicio, gestión de activos, reorganización, acreedores)", "iure"),
    _db(12, "insolvencia_continuidad_empresa", "RESLV.ISV.OTCM", "civil", "0 venta por partes / 1 empresa en marcha",
        +1, "Resultado típico: la empresa sigue operando (1) o se liquida por partes (0)", "facto"),
    _db(12, "garantias_derechos_legales_0_12", "IC.CRED.ACC.LGL.RGHT.XD.012.DB1519", "civil", "índice 0-12", +1,
        "Fortaleza de los derechos legales de deudores y acreedores en leyes de garantías y quiebras", "iure"),
    _db(12, "minoritarios_proteccion_0_50", "PROT.MINOR.INV.STRENG.MIN.INV.PROT.XD.010.DB0614", "civil",
        "índice 0-50", +1, "Protección de inversores minoritarios (DB2015-2020)", "iure"),
    _db(12, "minoritarios_facilidad_demandas_0_10", "PROT.MINOR.INV.EASE.SHARE.LGL.XD.010.DB1519", "civil",
        "índice 0-10", +1, "Facilidad de los accionistas para demandar (acceso a pruebas, costas)", "iure"),
    # ---------------- 5. Derecho administrativo y control estatal ----------------
    _vdem(13, "administracion_publica_imparcial_vdem", "v2clrspct", "administrativo",
          "Administración pública rigurosa e imparcial: los funcionarios aplican la ley sin arbitrariedad"),
    _vdem(13, "meritocracia_administracion_vdem", "v2stcritrecadm", "administrativo",
          "Criterio de designación en la administración: alto = mérito y capacidad; bajo = lealtad política"),
    _ccp(13, "es_servicio_civil_meritocratico", "CIVIL", "administrativo",
         "La constitución prevé reclutamiento meritocrático de los funcionarios"),
    _ccp(13, "es_agencias_regulatorias_independientes", "EXINST", "administrativo",
         "La constitución prevé agencias regulatorias independientes (además de anticorrupción, DD. HH., "
         "banco central y electoral)"),
    _ccp(13, "es_tribunales_contencioso_administrativos", "JUDCRTS_1", "administrativo",
         "La constitución prevé tribunales administrativos (contencioso-administrativo)", regla="alguno"),
    _v(14, "empresas_regalo_contrato_publico_pct", "BM", "IC.FRM.CORR.CORR2", "administrativo", "% de empresas",
       -1, "encuesta", "facto", "Enterprise Surveys: empresas que esperan dar regalos para obtener un contrato público",
       fuente_bm=13),
    _v(14, "empresas_valor_regalo_contrato_pct", "BM", "IC.FRM.CORR.CORR3", "administrativo",
       "% del valor del contrato", -1, "encuesta", "facto",
       "Enterprise Surveys: valor del regalo esperado para asegurar un contrato público", fuente_bm=13),
    _vdem(14, "ausencia_malversacion_ejecutivo_vdem", "v2exembez", "administrativo",
          "Malversación en el ejecutivo: alto = los funcionarios casi nunca roban o desvían fondos públicos"),
    _vdem(15, "control_legislativo_ejecutivo_vdem", "v2lgotovst", "administrativo",
          "Si el ejecutivo comete actos ilegales o antiéticos, ¿algún órgano de control lo cuestiona e investiga?"),
    _vdem(15, "investigaciones_legislativas_vdem", "v2lginvstp", "administrativo",
          "El legislativo investiga efectivamente al ejecutivo y produce resultados desfavorables para él"),
    _vdem(15, "rendicion_cuentas_horizontal_vdem", "v2x_horacc", "administrativo",
          "Índice de rendición de cuentas horizontal (legislativo, judicial y organismos de control)"),
    _ccp(15, "es_defensor_pueblo", "OMBUDS", "administrativo", "La constitución prevé un Defensor del Pueblo"),
    _v(15, "cpia_transparencia_rendicion_1_6", "BM", "IQ.CPA.TRAN.XQ", "administrativo", "puntaje 1-6", +1,
       "experto", "mixto", "CPIA: transparencia, rendición de cuentas y corrupción en el sector público (AIF)",
       fuente_bm=2),
    _v([15, 21], "satisfaccion_servicios_publicos_pct", "OWID", "share-of-population-satisfied-with-government-services",
       "administrativo", "% de la población", +1, "encuesta", "facto",
       "ODS 16.6.2: población satisfecha con su última experiencia con servicios públicos",
       columna_owid="AUTO"),
    _vdem(19, "ausencia_soborno_ejecutivo_vdem", "v2exbribe", "administrativo",
          "Soborno en el ejecutivo: alto = los funcionarios casi nunca reciben sobornos"),
    _vdem(19, "ausencia_corrupcion_legislativa_vdem", "v2lgcrrpt", "administrativo",
          "Corrupción en el legislativo: alto = los legisladores casi nunca la cometen"),
    _vdem(19, "indice_corrupcion_ejecutivo_vdem_0_1", "v2x_execorr", "administrativo",
          "Índice de corrupción en el ejecutivo (alto = más corrupción)", sentido=-1, unidad="índice 0-1"),
    _ccp(19, "es_comision_anticorrupcion_constitucional", "CC", "administrativo",
         "La constitución prevé una comisión o agencia anticorrupción"),
    _ccp(19, "es_procurador_general_constitucional", "ATGEN", "administrativo",
         "La constitución prevé un Procurador o Fiscal General", regla="procurador"),
    _v(19, "indice_percepcion_corrupcion_ti_0_100", "OWID", "corruption-perceptions-index", "administrativo",
       "puntaje 0-100", +1, "indice_compuesto", "facto",
       "Índice de Percepción de la Corrupción de Transparencia Internacional (100 = muy limpio)",
       columna_owid="cpi_score"),
    _v(19, "soborno_prevalencia_pct", "OWID", "bribery-prevalence-un", "administrativo", "% de la población", -1,
       "encuesta", "facto", "ODS 16.5.1: personas que pagaron un soborno o se lo pidieron en los últimos 12 meses",
       columna_owid="_16_5_1__iu_cor_brib__both_sexes"),
    _v(19, "empresas_soborno_incidencia_pct", "BM", "IC.FRM.BRIB.ZS", "administrativo", "% de empresas", -1,
       "encuesta", "facto", "ODS 16.5.2: empresas con al menos un pedido de soborno", fuente_bm=2),
    _ccp(21, "es_declaracion_patrimonial_legisladores", "ASSETS", "administrativo",
         "La constitución exige que los legisladores declaren ingresos o patrimonio"),
    _ccp(21, "es_derecho_acceso_informacion_constitucional", "INFOACC", "administrativo",
         "Derecho individual de acceso a documentos del gobierno"),
    _v(21, "es_garantias_acceso_informacion", "OWID", "countries-that-adopt-guarantees-for-public-access-to-information",
       "administrativo", "1/0", +1, "autoevaluacion", "iure",
       "ODS 16.10.2: el país adoptó garantías constitucionales, legales o de política de acceso a la información",
       columna_owid="_16_10_2__sg_inf_accss"),
    # ---------------- 6. Justicia penal y garantías ----------------
    _v(16, "homicidios_intencionales_x100k", "BM", "VC.IHR.PSRC.P5", "penal", "por 100.000 hab.", -1, "registro",
       "facto", "Homicidios intencionales (UNODC): resultado final de la capacidad de investigación y prevención",
       fuente_bm=2),
    _v(16, "victimas_trata_detectadas", "OWID", "human-trafficking-victims", "penal", "personas", 0, "registro",
       "facto", "ODS 16.2.2: víctimas de trata detectadas (refleja capacidad de detección, no solo prevalencia)",
       columna_owid="AUTO"),
    _vdem(16, "ausencia_asesinatos_politicos_vdem", "v2clkill", "penal",
          "Libertad frente a asesinatos políticos (por agentes del Estado o con su aval)"),
    _v(17, "presos_sin_condena_pct", "OWID", "unsentenced-detainees-as-proportion-of-prison-population", "penal",
       "% de la población penal", -1, "registro", "facto",
       "ODS 16.3.2: detenidos sin condena como proporción de la población carcelaria total",
       columna_owid="_16_3_2__vc_prs_unsnt__both_sexes"),
    _v(17, "presos_prision_preventiva_wpb_pct", "OWID", "share-of-prisoners-that-are-pre-trial-detainees", "penal",
       "% de la población penal", -1, "registro", "facto",
       "World Prison Brief: presos en prisión preventiva o sin juicio", columna_owid="pretrial_detainees_pct"),
    _vdem(17, "ausencia_tortura_vdem", "v2cltort", "penal", "Libertad frente a la tortura por agentes del Estado"),
    _ccp(17, "es_presuncion_inocencia", "PRESINOC", "penal", "Presunción de inocencia en el juicio"),
    _ccp(17, "es_juicio_justo", "FAIRTRI", "penal", "Derecho a un juicio justo"),
    _ccp(17, "es_juicio_rapido", "SPEEDTRI", "penal", "Derecho a un juicio rápido o en plazo razonable"),
    _ccp(17, "es_libertad_durante_proceso", "PREREL", "penal", "Derecho o posibilidad de libertad antes del juicio (fianza)"),
    _ccp(17, "es_regulacion_prueba", "EVIDENCE", "penal", "La constitución regula la obtención de pruebas"),
    _v(18, "presos_x100k", "OWID", "prison-population-rate", "penal", "por 100.000 hab.", 0, "registro", "facto",
       "World Prison Brief: población carcelaria por 100.000 habitantes (alto = punitivismo o alta criminalidad)",
       columna_owid="prison_population_rate"),
    _v(18, "ocupacion_carcelaria_pct", "OWID", "prison-capacity", "penal", "% de la capacidad oficial", -1, "registro",
       "facto", "World Prison Brief: nivel de ocupación (100 = lleno; > 120 = hacinamiento crítico según CPT)",
       columna_owid="occupancy_level_pct"),
    _ccp(18, "es_registro_publico_presos", "PRISONRG", "penal",
         "La constitución exige un registro público de personas detenidas"),
    # ---------------- 8. Derechos humanos y tutela efectiva ----------------
    _ccp(22, "es_habeas_corpus", "HABCORP", "derechos", "Protección frente a la detención arbitraria (hábeas corpus)"),
    _ccp(22, "es_amparo", "AMPARO", "derechos", "Derecho a interponer amparo"),
    _ccp(22, "es_comision_derechos_humanos_constitucional", "HR", "derechos",
         "La constitución prevé una comisión de derechos humanos"),
    _vdem(22, "indice_libertades_civiles_vdem_0_1", "v2x_civlib", "derechos",
          "Índice de libertades civiles (integridad física, libertades privadas y políticas)", unidad="índice 0-1"),
    _vdem(22, "indice_integridad_fisica_vdem_0_1", "v2x_clphy", "derechos",
          "Índice de integridad física (sin tortura ni asesinatos políticos)", unidad="índice 0-1"),
    _v(22, "libertades_civiles_freedom_house_0_60", "OWID", "civil-liberties-score-fh", "derechos", "puntaje 0-60", +1,
       "indice_compuesto", "facto", "Freedom House: puntaje de libertades civiles", columna_owid="civlibs_score"),
    _v(22, "institucion_nacional_ddhh_paris", "OWID", "countries-with-independent-national-human-rights-institution",
       "derechos", "1 plena / 0,5 parcial / 0 sin estatus", +1, "registro", "iure",
       "ODS 16.a.1: institución nacional de derechos humanos acreditada según los Principios de París "
       "(A = plenamente conforme, B = parcialmente)", columna_owid="_16_a_1__sg_nhr_cmplnc",
       categorias={"Fully compliant": 1.0, "Partially compliant": 0.5, "No status": 0.0, "Not compliant": 0.0}),
    _vdem(23, "indice_libertad_expresion_vdem_0_1", "v2x_freexp", "derechos",
          "Índice de libertad de expresión (prensa, medios, debate académico y cultural)", unidad="índice 0-1"),
    _vdem(23, "ausencia_censura_medios_vdem", "v2mecenefm", "derechos",
          "Esfuerzos del gobierno por censurar a los medios: alto = no lo intenta"),
    _vdem(23, "ausencia_hostigamiento_periodistas_vdem", "v2meharjrn", "derechos",
          "Hostigamiento a periodistas: alto = no hay intimidación, arresto ni violencia"),
    _vdem(23, "ausencia_autocensura_medios_vdem", "v2meslfcen", "derechos",
          "Autocensura de los medios en temas sensibles para el gobierno"),
    _vdem(23, "ausencia_abuso_difamacion_vdem", "v2smdefabu", "derechos",
          "Abuso de las leyes de difamación y derechos de autor por las élites para censurar (aproximación a SLAPP): "
          "alto = nunca"),
    _vdem(23, "ausencia_arrestos_contenido_online_vdem", "v2smarrest", "derechos",
          "Arrestos por publicar contenido político en línea: alto = improbables"),
    _v(23, "libertad_prensa_rsf_0_100", "OWID", "press-freedom-index-rsf", "derechos", "puntaje 0-100", -1,
       "indice_compuesto", "facto",
       "Reporteros Sin Fronteras, Clasificación Mundial (escala vieja hasta 2021: más alto = menos libertad)",
       columna_owid="press_freedom_score"),
    _ccp(23, "es_libertad_prensa_constitucional", "PRESS", "derechos", "Libertad de prensa"),
    _ccp(23, "prohibicion_censura_constitucion", "CENSOR", "derechos",
         "Prohibición de la censura (1 = absoluta; 0,5 = salvo excepciones; 0 = no)", regla="censura",
         unidad="1 / 0,5 / 0"),
    _vdem(24, "indice_proteccion_igualitaria_vdem_0_1", "v2xeg_eqprotec", "derechos",
          "Índice de protección igualitaria: todos los grupos gozan por igual de libertades y acceso a la justicia",
          unidad="índice 0-1"),
    _vdem(24, "indice_igualdad_ante_ley_vdem_0_1", "v2xcl_rol", "derechos",
          "Índice de igualdad ante la ley y libertad individual", unidad="índice 0-1"),
    _vdem(24, "igualdad_civil_grupos_sociales_vdem", "v2clsocgrp", "derechos",
          "Igualdad de los grupos sociales (étnicos, religiosos, de casta) en el respeto de libertades civiles"),
    _vdem(24, "igualdad_civil_genero_vdem", "v2clgencl", "derechos",
          "Igualdad de género en el respeto de las libertades civiles"),
    _ccp(24, "es_igualdad_ante_ley_constitucional", "EQUAL", "derechos",
         "Igualdad ante la ley o no discriminación"),
    _ccp(24, "n_grupos_protegidos_constitucion", "EQUALGR_1-16", "derechos",
         "Cantidad de motivos de discriminación prohibidos expresamente (género, raza, religión...)", regla="cuenta",
         unidad="motivos (0-16)"),
    _v(24, "mujeres_empresa_ley_wbl_0_100", "OWID", "women-business-and-the-law-index", "derechos", "puntaje 0-100",
       +1, "normativo", "iure", "Mujeres, Empresa y el Derecho (Banco Mundial): igualdad jurídica de género",
       columna_owid="sg_law_indx"),
    _v(24, "marco_legal_violencia_mujeres_0_100", "OWID", "legal-frameworks-regarding-violence-against-women",
       "derechos", "puntaje 0-100", +1, "normativo", "iure",
       "ODS 5.1.1: marcos legales sobre violencia contra la mujer", columna_owid="_5_1_1__sg_lgl_geneqvaw"),
    _v(24, "discriminacion_percibida_pct", "OWID", "share-of-the-population-reporting-having-felt-discriminated-against",
       "derechos", "% de la población", -1, "encuesta", "facto",
       "ODS 16.b.1 / 10.3.1: población que se sintió discriminada en los últimos 12 meses", columna_owid="AUTO"),
    _v(24, "mujeres_judicatura_razon", "OWID", "representation-of-women-in-the-judiciary", "derechos",
       "razón (1 = paridad)", +1, "registro", "facto",
       "ODS 16.7.1: proporción de juezas respecto de su peso en la población", columna_owid="AUTO"),
    # ---------------- 9. Derecho digital, privacidad e innovación legal ----------------
    _ccp(25, "es_derecho_privacidad_constitucional", "PRIVACY", "digital",
         "Derecho a la privacidad (domicilio, correspondencia, comunicaciones)"),
    _vdem(25, "proteccion_datos_existe_vdem", "v2smprivex", "digital",
          "¿Existe un marco legal de protección de la privacidad y los datos de los usuarios de internet?",
          plano="iure"),
    _vdem(25, "proteccion_datos_frente_gobierno_vdem", "v2smprivcon", "digital",
          "Contenido de ese marco: alto = el gobierno no puede acceder a datos personales sin control judicial",
          plano="iure"),
    _vdem(25, "ausencia_monitoreo_redes_gobierno_vdem", "v2smgovsmmon", "digital",
          "Monitoreo gubernamental de redes sociales: alto = no monitorea contenido político"),
    _vdem(26, "capacidad_ciberseguridad_gobierno_vdem", "v2smgovcapsec", "digital",
          "Capacidad del gobierno en ciberseguridad (recursos y personal para prevenir ciberataques)"),
    _vdem(26, "ausencia_cortes_internet_vdem", "v2smgovshut", "digital",
          "Cortes de internet ordenados por el gobierno: alto = nunca"),
    _vdem(27, "capacidad_regular_contenido_online_vdem", "v2smregcap", "digital",
          "Capacidad del gobierno para regular contenido en línea (alta capacidad puede servir para censurar)",
          sentido=0),
    _ccp(27, "es_propiedad_intelectual_constitucional", "INTPROP_1-4", "digital",
         "La constitución menciona patentes, derechos de autor, marcas o la propiedad intelectual", regla="alguno"),
    _v(27, "patentes_residentes", "BM", "IP.PAT.RESD", "digital", "solicitudes", +1, "registro", "facto",
       "Solicitudes de patente de residentes (OMPI): uso efectivo del sistema de propiedad industrial", fuente_bm=2),
    _v(27, "patentes_no_residentes", "BM", "IP.PAT.NRES", "digital", "solicitudes", +1, "registro", "facto",
       "Solicitudes de patente de no residentes (confianza de titulares extranjeros en la protección local)",
       fuente_bm=2),
    # ---------------- 10. Derecho internacional y cooperación jurídica ----------------
    _ccp(28, "es_derecho_internacional_en_constitucion", "INTLAW", "digital",
         "La constitución regula la relación con el derecho internacional"),
    _ccp(28, "es_tratados_supralegales", "TREATST", "digital",
         "Los tratados tienen jerarquía superior a las leyes ordinarias", regla="tratados"),
    _ccp(28, "es_derecho_consuetudinario_internacional", "CUSTLAW", "digital",
         "La constitución remite al derecho internacional consuetudinario o 'derecho de gentes'"),
    _vdem(28, "legislativo_aprueba_tratados_vdem", "v2lgtreaty", "digital",
          "El legislativo tiene poder (de hecho) para aprobar o rechazar tratados", unidad="0/1/2 (V-Dem ordinal)",
          plano="mixto"),
    _ccp(29, "extradicion_constitucion", "EXCRIM", "digital",
         "Extradición: 1 = permitida (libre o condicionada), 0 = prohibida", regla="extradicion", sentido=0),
    _db(30, "contratos_resolucion_alternativa_0_3", "ENF.CONT.COEN.ATDR", "civil", "índice 0-3", +1,
        "Resolución alternativa de disputas: arbitraje regulado, mediación voluntaria, incentivos", "iure"),
]


def _wjp(kpi, columna, codigo, tabla, descripcion):
    """World Justice Project Rule of Law Index (hoja 'Historical Data'): puntaje 0-1, más alto = mejor.
    Combina encuesta de hogares (GPP) y de expertos (QRQ): mide la experiencia y la percepción, no la ley."""
    return _v(kpi, columna, "WJP", codigo, tabla, "0-1", +1, "encuesta", "facto", descripcion)


# World Justice Project (worldjusticeproject.org, habilitado 2026-12-20): índice, 8 factores y 44 subfactores.
# Ediciones 2012-2013 y 2017-2018 se asignan al segundo año.
VARIABLES_DESCARGA += [
    _wjp(2, "indice_estado_derecho_wjp_0_1", "rol_score", "constitucional",
         "Índice general de Estado de derecho del WJP (promedio de los 8 factores)"),
    _wjp(1, "wjp_limites_al_poder_gobierno_0_1", "f_1", "constitucional",
         "Factor 1: límites efectivos a los poderes del gobierno"),
    _wjp(15, "wjp_limites_legislativos_al_gobierno_0_1", "f_1_1", "administrativo",
         "1.1 El legislativo limita efectivamente al gobierno"),
    _wjp(4, "wjp_limites_judiciales_al_gobierno_0_1", "f_1_2", "judicial",
         "1.2 El poder judicial limita efectivamente al gobierno"),
    _wjp(15, "wjp_control_auditoria_independiente_0_1", "f_1_3", "administrativo",
         "1.3 Auditoría y revisión independientes limitan al gobierno"),
    _wjp(19, "wjp_sancion_funcionarios_mala_conducta_0_1", "f_1_4", "administrativo",
         "1.4 Los funcionarios son sancionados por mala conducta"),
    _wjp(23, "wjp_controles_no_gubernamentales_0_1", "f_1_5", "derechos",
         "1.5 Prensa y sociedad civil controlan al gobierno"),
    _wjp(1, "wjp_transicion_poder_sujeta_ley_0_1", "f_1_6", "constitucional",
         "1.6 La transición del poder está sujeta a la ley"),
    _wjp(19, "wjp_ausencia_corrupcion_0_1", "f_2", "administrativo", "Factor 2: ausencia de corrupción"),
    _wjp(19, "wjp_ausencia_corrupcion_ejecutivo_0_1", "f_2_1", "administrativo",
         "2.1 Funcionarios del ejecutivo no usan el cargo para beneficio privado"),
    _wjp([6, 19], "wjp_ausencia_corrupcion_judicial_0_1", "f_2_2", "judicial",
         "2.2 Funcionarios judiciales no usan el cargo para beneficio privado"),
    _wjp(19, "wjp_ausencia_corrupcion_policia_fuerzas_0_1", "f_2_3", "administrativo",
         "2.3 Policía y fuerzas armadas no usan el cargo para beneficio privado"),
    _wjp(19, "wjp_ausencia_corrupcion_legislativo_0_1", "f_2_4", "administrativo",
         "2.4 Legisladores no usan el cargo para beneficio privado"),
    _wjp(21, "wjp_gobierno_abierto_0_1", "f_3", "administrativo", "Factor 3: gobierno abierto"),
    _wjp(2, "wjp_leyes_y_datos_publicados_0_1", "f_3_1", "constitucional",
         "3.1 Leyes y datos del gobierno publicados y accesibles"),
    _wjp(21, "wjp_derecho_informacion_0_1", "f_3_2", "administrativo", "3.2 Derecho a la información"),
    _wjp(23, "wjp_participacion_civica_0_1", "f_3_3", "derechos", "3.3 Participación cívica"),
    _wjp(15, "wjp_mecanismos_reclamo_0_1", "f_3_4", "administrativo", "3.4 Mecanismos de reclamo ante el Estado"),
    _wjp(22, "wjp_derechos_fundamentales_0_1", "f_4", "derechos", "Factor 4: derechos fundamentales"),
    _wjp(24, "wjp_igualdad_trato_no_discriminacion_0_1", "f_4_1", "derechos",
         "4.1 Igualdad de trato y ausencia de discriminación"),
    _wjp(22, "wjp_derecho_vida_seguridad_0_1", "f_4_2", "derechos",
         "4.2 Derecho a la vida y a la seguridad de la persona garantizado"),
    _wjp(17, "wjp_debido_proceso_0_1", "f_4_3", "penal", "4.3 Debido proceso legal y derechos del acusado"),
    _wjp(23, "wjp_libertad_opinion_expresion_0_1", "f_4_4", "derechos", "4.4 Libertad de opinión y expresión"),
    _wjp(24, "wjp_libertad_creencia_religion_0_1", "f_4_5", "derechos", "4.5 Libertad de creencia y religión"),
    _wjp(25, "wjp_privacidad_sin_injerencia_arbitraria_0_1", "f_4_6", "digital",
         "4.6 Ausencia de injerencia arbitraria en la privacidad"),
    _wjp(23, "wjp_libertad_reunion_asociacion_0_1", "f_4_7", "derechos", "4.7 Libertad de reunión y asociación"),
    _wjp(22, "wjp_derechos_laborales_0_1", "f_4_8", "derechos", "4.8 Derechos laborales fundamentales"),
    _wjp(16, "wjp_orden_seguridad_0_1", "f_5", "penal", "Factor 5: orden y seguridad"),
    _wjp(16, "wjp_delito_controlado_0_1", "f_5_1", "penal", "5.1 El delito está efectivamente controlado"),
    _wjp(16, "wjp_conflicto_civil_limitado_0_1", "f_5_2", "penal", "5.2 El conflicto civil está limitado"),
    _wjp(16, "wjp_violencia_no_aceptada_0_1", "f_5_3", "penal",
         "5.3 La gente no recurre a la violencia para resolver agravios"),
    _wjp(13, "wjp_cumplimiento_regulatorio_0_1", "f_6", "administrativo", "Factor 6: cumplimiento regulatorio"),
    _wjp(13, "wjp_regulaciones_aplicadas_0_1", "f_6_1", "administrativo",
         "6.1 Las regulaciones se aplican efectivamente"),
    _wjp(13, "wjp_regulacion_sin_influencia_indebida_0_1", "f_6_2", "administrativo",
         "6.2 Las regulaciones se aplican sin influencia indebida"),
    _wjp(13, "wjp_procedimientos_admin_sin_demora_0_1", "f_6_3", "administrativo",
         "6.3 Procedimientos administrativos sin demoras injustificadas"),
    _wjp(13, "wjp_debido_proceso_administrativo_0_1", "f_6_4", "administrativo",
         "6.4 Debido proceso en los procedimientos administrativos"),
    _wjp(11, "wjp_sin_expropiacion_sin_indemnizacion_0_1", "f_6_5", "civil",
         "6.5 El gobierno no expropia sin indemnización adecuada"),
    _wjp(10, "wjp_justicia_civil_0_1", "f_7", "civil", "Factor 7: justicia civil"),
    _wjp(7, "wjp_justicia_civil_accesible_asequible_0_1", "f_7_1", "judicial",
         "7.1 La gente puede acceder a la justicia civil y pagarla"),
    _wjp(7, "wjp_justicia_civil_sin_discriminacion_0_1", "f_7_2", "judicial",
         "7.2 Justicia civil libre de discriminación"),
    _wjp(10, "wjp_justicia_civil_sin_corrupcion_0_1", "f_7_3", "civil", "7.3 Justicia civil libre de corrupción"),
    _wjp(4, "wjp_justicia_civil_sin_influencia_gobierno_0_1", "f_7_4", "judicial",
         "7.4 Justicia civil libre de influencia indebida del gobierno"),
    _wjp(8, "wjp_justicia_civil_sin_demoras_0_1", "f_7_5", "judicial",
         "7.5 Justicia civil sin demoras injustificadas"),
    _wjp(9, "wjp_justicia_civil_ejecucion_efectiva_0_1", "f_7_6", "judicial",
         "7.6 Las decisiones de la justicia civil se ejecutan efectivamente"),
    _wjp(30, "wjp_adr_accesible_imparcial_efectivo_0_1", "f_7_7", "civil",
         "7.7 Mecanismos alternativos de resolución de disputas accesibles, imparciales y efectivos"),
    _wjp(16, "wjp_justicia_penal_0_1", "f_8", "penal", "Factor 8: justicia penal"),
    _wjp(16, "wjp_investigacion_penal_efectiva_0_1", "f_8_1", "penal", "8.1 La investigación penal es efectiva"),
    _wjp(16, "wjp_juzgamiento_penal_oportuno_0_1", "f_8_2", "penal",
         "8.2 El juzgamiento penal es oportuno y efectivo"),
    _wjp(18, "wjp_sistema_penitenciario_efectivo_0_1", "f_8_3", "penal",
         "8.3 El sistema penitenciario reduce efectivamente la conducta delictiva"),
    _wjp(17, "wjp_justicia_penal_imparcial_0_1", "f_8_4", "penal", "8.4 La justicia penal es imparcial"),
    _wjp(17, "wjp_justicia_penal_sin_corrupcion_0_1", "f_8_5", "penal", "8.5 Justicia penal libre de corrupción"),
    _wjp(4, "wjp_justicia_penal_sin_influencia_gobierno_0_1", "f_8_6", "judicial",
         "8.6 Justicia penal libre de influencia indebida del gobierno"),
    _wjp(17, "wjp_debido_proceso_acusado_0_1", "f_8_7", "penal",
         "8.7 Debido proceso legal y derechos del acusado en la justicia penal"),
]

# OHCHR (indicators.ohchr.org, panel de ratificaciones de los 18 instrumentos internacionales de derechos humanos):
# Estado parte desde la fecha de ratificación, adhesión o sucesión. codigo = Id de tratado en el panel o un conjunto.
VARIABLES_DESCARGA += [
    _v(28, "n_tratados_ddhh_ratificados", "OHCHR", "TODOS", "digital", "tratados (0-18)", +1, "normativo",
       "iure", "Instrumentos internacionales de derechos humanos de la ONU en los que el país es Estado parte "
       "(9 tratados principales y 9 protocolos)"),
    _v(28, "n_tratados_ddhh_nucleo_ratificados", "OHCHR", "NUCLEO", "digital", "tratados (0-9)", +1,
       "normativo", "iure", "De los 9 tratados principales (CAT, PIDCP, CED, CEDAW, CERD, PIDESC, CMW, CDN, "
       "CDPD), en cuántos es Estado parte"),
    _v([18, 22], "es_parte_protocolo_contra_tortura", "OHCHR", "2", "penal", "1/0", +1, "normativo", "iure",
       "Estado parte del Protocolo Facultativo de la Convención contra la Tortura (OPCAT: visitas a lugares de "
       "detención y mecanismo nacional de prevención)"),
    _v(22, "es_parte_convencion_desaparicion_forzada", "OHCHR", "6", "derechos", "1/0", +1, "normativo", "iure",
       "Estado parte de la Convención Internacional para la Protección de Todas las Personas contra las "
       "Desapariciones Forzadas"),
    _v([22, 28], "es_parte_protocolo_denuncias_pidcp", "OHCHR", "4", "derechos", "1/0", +1, "normativo", "iure",
       "Estado parte del Primer Protocolo Facultativo del PIDCP (denuncias individuales ante el Comité de "
       "Derechos Humanos)"),
]

# CIADI (icsid.worldbank.org, base de casos que usa el sitio): casos registrados por año contra cada Estado.
VARIABLES_DESCARGA += [
    _v(29, "n_casos_ciadi_demandado", "CIADI", "ANUAL", "digital", "casos", 0, "registro", "facto",
       "Casos registrados en el CIADI ese año con el Estado como demandado (incluye Mecanismo Complementario "
       "y conciliaciones; no cuenta empresas estatales demandadas solas)"),
    _v(29, "n_casos_ciadi_demandado_10a", "CIADI", "DIEZ", "digital", "casos en 10 años", -1, "registro",
       "facto", "Casos CIADI registrados contra el Estado en los últimos 10 años (incluye el año)"),
]

# Open Budget Survey (International Budget Partnership, internationalbudget.org): rondas bienales 2006-2025.
VARIABLES_DESCARGA += [
    _v([15, 21], "indice_presupuesto_abierto_obs_0_100", "OBS", "OBI (unrounded)", "administrativo", "0-100",
       +1, "experto", "facto", "Índice de Presupuesto Abierto: publicación oportuna y completa de los 8 "
       "documentos presupuestarios clave"),
    _v(15, "supervision_legislativa_presupuesto_obs_0_100", "OBS", "Legislative Oversight", "administrativo",
       "0-100", +1, "experto", "facto", "Supervisión del presupuesto por el legislativo"),
    _v(15, "supervision_efs_presupuesto_obs_0_100", "OBS", "SAI Oversight", "administrativo", "0-100", +1,
       "experto", "facto", "Supervisión por la entidad fiscalizadora superior (auditoría general)"),
    _v(21, "participacion_publica_presupuesto_obs_0_100", "OBS", "Public Participation", "administrativo",
       "0-100", +1, "experto", "facto", "Oportunidades de participación pública en el proceso presupuestario"),
]

# Variables que ya están en el proyecto: columna -> (KPI, tabla o carpeta de origen)
EXISTENTES = {
    "indice_estado_derecho": ([2, 4, 10], "fuentes_nuevas, gobernanza (WGI, Banco Mundial)"),
    "indice_estado_derecho_0_100": ([2], "fuentes_nuevas, gobernanza (WGI, percentil)"),
    "calidad_regulatoria": ([13], "fuentes_nuevas, gobernanza (WGI)"),
    "efectividad_gobierno": ([13, 15], "fuentes_nuevas, gobernanza (WGI)"),
    "indice_control_corrupcion": ([19], "fuentes_nuevas, gobernanza (WGI)"),
    "voz_rendicion_cuentas": ([15, 23], "fuentes_nuevas, gobernanza (WGI)"),
    "indice_estado_derecho_vdem_0_1": ([2, 4], "fuentes_nuevas, gobernanza (V-Dem v2x_rule)"),
    "indice_corrupcion_politica_vdem_0_1": ([19], "fuentes_nuevas, gobernanza (V-Dem v2x_corr)"),
    "restricciones_judiciales_ejecutivo_0_1": ([4], "fuentes_nuevas, gobernanza (V-Dem v2x_jucon)"),
    "restricciones_legislativas_ejecutivo_0_1": ([3, 15], "fuentes_nuevas, gobernanza (V-Dem v2xlg_legcon)"),
    "indice_democracia_liberal_0_1": ([1], "fuentes_nuevas, gobernanza (V-Dem)"),
    "desconfianza_poder_judicial_pct": ([4, 7], "fuentes_nuevas, gobernanza (CEPAL/Latinobarómetro, solo LATAM)"),
    "n_organizaciones_clave": ([28], "alianzas (vista v_pais_anual)"),
    "miembro_consejo_europa": ([28], "alianzas (sujeción al TEDH y a la Comisión de Venecia)"),
    "miembro_oea": ([28], "alianzas (sistema interamericano: CIDH y Corte IDH)"),
}

# Calculadas por la vista v_pais_estado_derecho del master: columna -> (KPI, unidad, sentido, fórmula)
DERIVADAS = {
    "brecha_independencia_judicial_iure_facto": (
        [4], "índice (-1 a 1)", -1,
        "es_independencia_judicial_declarada - Φ(independencia_corte_suprema_vdem) aproximado por (x + 3) / 6 "
        "recortado a 0-1: positivo = la constitución promete más independencia que la observada"),
    "brecha_debido_proceso_iure_facto": (
        [17], "índice (-1 a 1)", -1,
        "promedio(presunción de inocencia, juicio justo, juicio rápido) - (1 - presos_sin_condena_pct / 100)"),
    "contratos_tiempo_juicio_pct_total": (
        [8, 9], "%", 0, "100 × tiempo de juicio y sentencia / tiempo total (el resto es notificación y ejecución)"),
    "contratos_tiempo_ejecucion_pct_total": (
        [9], "%", -1, "100 × tiempo de ejecución de sentencia / tiempo total: peso del 'ganar y no cobrar'"),
    "acceso_justicia_brecha_genero_vdem": (
        [7, 24], "escala latente", -1, "acceso_justicia_hombres_vdem - acceso_justicia_mujeres_vdem"),
    "presos_sin_condena_x100k": (
        [17, 18], "por 100.000 hab.", -1, "presos_x100k × presos_sin_condena_pct / 100"),
    "es_hacinamiento_critico": ([18], "1/0", -1, "ocupacion_carcelaria_pct > 120 (umbral del Comité Europeo "
                                                   "para la Prevención de la Tortura, CPT)"),
    "es_poder_decreto_ejecutivo": ([3], "1/0", -1, "es_decreto_jefe_estado o es_decreto_jefe_gobierno"),
    "garantias_penales_constitucion_0_6": (
        [17, 22], "conteo 0-6", +1, "suma de presunción de inocencia, juicio justo, juicio rápido, libertad durante "
                                     "el proceso, hábeas corpus y derecho a abogado"),
}


# ---------------------------------------------------------------------------
# Fichas de los 30 KPI
# ---------------------------------------------------------------------------
# Campos: n, nombre, definicion (A: qué es, qué fenómeno representa, qué permite comprender, relevancia),
# iure, facto (B: variables de iure y de facto), formula (B: fórmula, unidades, simple/compuesto),
# favorable, desfavorable, referencia (C: valores de referencia y estándares), familias (C: Civil vs Common Law),
# limitaciones (C), poder (D), evolucion (E: 5/10/20 años, estructural/coyuntural, señales tempranas),
# fuentes (F), temporalidad (adelantado/rezagado/estructural), vacios (datos que faltan y fuente que los cubriría).
KPIS = [
    dict(
        n=1, nombre="Estabilidad constitucional y rigor del control de constitucionalidad",
        definicion="Grado en que la constitución funciona como norma suprema estable y efectivamente aplicada: "
                   "cuánto dura, con qué frecuencia y por qué vías se reforma o reemplaza, y si existe un órgano "
                   "que anula normas inconstitucionales y cuyas decisiones se cumplen. Representa la 'regla de "
                   "reconocimiento' del sistema (Hart): sin supremacía efectiva, el resto del ordenamiento queda "
                   "a merced de la mayoría coyuntural. Es estratégico porque fija el horizonte de previsibilidad "
                   "de todas las demás reglas.",
        iure="Edad del sistema constitucional, cláusulas pétreas, existencia de tribunal constitucional, control "
             "difuso o concentrado, cantidad de legitimados y acción pública de inconstitucionalidad (CCP).",
        facto="Revisión judicial efectiva, respeto del ejecutivo a la constitución y cumplimiento de fallos de la "
              "corte suprema (V-Dem); enmiendas en 10 años y reemplazos en 30 años (frecuencia real de cambio).",
        formula="Edad = año - año de promulgación del sistema vigente (años). Volatilidad = años con enmienda en "
                "una ventana de 10 años; reemplazos = constituciones nuevas, interinas o reinstauradas en 30 años. "
                "Compuesto propuesto: 50 % facto (promedio normalizado de v2jureview, v2exrescon, v2juhccomp) + 25 % "
                "estabilidad (inverso de reemplazos) + 25 % diseño de iure (tribunal, legitimados, acción pública).",
        favorable="Constitución con décadas de vigencia, reformas por el procedimiento previsto y espaciadas, "
                  "control de constitucionalidad accesible y fallos acatados por el gobierno.",
        desfavorable="Reemplazos frecuentes (más de uno en 30 años), suspensiones, enmiendas anuales para "
                     "habilitar reelecciones o ampliar poderes, fallos ignorados.",
        referencia="Vida media de una constitución nacional: ~19 años (Elkins, Ginsburg y Melton, The Endurance of "
                   "National Constitutions, 2009). Comisión de Venecia, Rule of Law Checklist (2016), punto II.A "
                   "(supremacía y control). V-Dem: valores > 1 en la escala latente son típicos de democracias "
                   "consolidadas; < -1 de autocracias.",
        familias="Common Law: control difuso por la corte suprema (EE. UU.) o soberanía parlamentaria sin control "
                 "fuerte (Reino Unido, con la Human Rights Act como control débil). Civil Law europeo: control "
                 "concentrado kelseniano (tribunal constitucional). América Latina: sistemas mixtos (difuso + "
                 "concentrado, acción pública en Colombia). Ninguno es mejor per se: se evalúa eficacia, no modelo.",
        limitaciones="Muchas enmiendas no implican inestabilidad (constituciones largas y detalladas, como India o "
                     "Brasil, se reforman más). Una constitución vieja puede ser rígida y desactualizada. El CCP "
                     "codifica texto, no práctica; V-Dem es juicio experto con incertidumbre (intervalos).",
        poder="Mide si existe un árbitro final del reparto de poderes y si el ejecutivo se somete a él. La "
              "erosión suele empezar por neutralizar el control constitucional (Hungría 2010-2013, Polonia "
              "2015-2016). Con supremacía débil, la previsibilidad depende de quién gobierna, la legitimidad se "
              "personaliza y los conflictos se trasladan a la calle o a la reforma constitucional permanente.",
        evolucion="5 años: enmiendas y cumplimiento de fallos (coyuntural). 10 años: cambio de diseño del "
                  "tribunal o de su composición. 20 años: reemplazos constitucionales (estructural). Señales "
                  "tempranas: caída de v2exrescon y v2juhccomp antes que la de los índices agregados; enmiendas "
                  "sobre mandatos o reelección; estados de excepción prolongados.",
        fuentes="Comparative Constitutions Project (Elkins y Ginsburg, CCP v5, 1789-2023); V-Dem v16 (2025); "
                "Comisión de Venecia (opiniones por país); Constitute Project; tribunales constitucionales "
                "(estadísticas de acciones y sentencias).",
        temporalidad="estructural (diseño) y adelantado (cumplimiento de fallos, respeto del ejecutivo)",
        vacios="Tasa de cumplimiento de sentencias de inconstitucionalidad y cantidad de normas anuladas por año "
               "(no hay base comparada; requiere estadísticas de cada tribunal constitucional).",
    ),
    dict(
        n=2, nombre="Calidad técnica legislativa y seguridad jurídica",
        definicion="Claridad, coherencia, publicidad y estabilidad de las leyes, y su aplicación predecible. Es "
                   "la dimensión formal del Estado de derecho (Fuller: generalidad, publicidad, no retroactividad, "
                   "claridad, coherencia, posibilidad de cumplimiento, estabilidad, congruencia entre la regla y "
                   "su aplicación). Permite saber si un ciudadano o una empresa puede conocer de antemano las "
                   "consecuencias jurídicas de sus actos.",
        iure="Cláusula general de Estado de derecho o legalidad (CCP).",
        facto="Leyes transparentes con aplicación predecible (V-Dem v2cltrnslw); Estado de derecho BTI; WGI "
              "Estado de derecho (ya en el proyecto).",
        formula="Simple: puntajes de cada fuente normalizados a 0-100 (min-max mundial del año de referencia). "
                "Compuesto: promedio de V-Dem v2cltrnslw, BTI y WGI RL, con la cláusula CCP como condición de iure "
                "(no suma: describe).",
        favorable="Leyes publicadas, codificadas o consolidadas, con técnica legislativa uniforme, sin reformas "
                  "ómnibus sorpresivas, y aplicación administrativa y judicial coherente.",
        desfavorable="Inflación normativa, leyes contradictorias, reglamentación tardía que suspende la vigencia "
                     "real, retroactividad, cambios frecuentes de reglas tributarias o regulatorias.",
        referencia="OCDE, Recommendation on Regulatory Policy and Governance (2012); Comisión de Venecia, "
                   "Checklist II.B (seguridad jurídica: accesibilidad, previsibilidad, irretroactividad); WGI RL "
                   "percentil > 75 = cuartil superior mundial.",
        familias="Civil Law: códigos sistemáticos favorecen coherencia, pero la proliferación de leyes "
                 "especiales y decretos la erosiona. Common Law: la seguridad descansa en el precedente "
                 "(stare decisis) más que en el texto; menos codificación no implica menos certeza.",
        limitaciones="No hay medición global directa de calidad técnica (antinomias, reformas por año, plazos de "
                     "reglamentación). Los índices combinan percepción de expertos y empresas: sesgo hacia el "
                     "ambiente de negocios.",
        poder="Leyes oscuras amplían la discrecionalidad de quien las aplica (administración, policía, fiscal): "
              "transfieren poder del legislador al ejecutor. La imprevisibilidad castiga a quien no tiene acceso "
              "político y premia la búsqueda de excepciones; debilita la obediencia voluntaria a la ley.",
        evolucion="5 años: cambios en v2cltrnslw tras reformas exprés. 10 años: programas de simplificación o "
                  "digesto (Digesto Jurídico Argentino 2014, codificaciones). 20 años: tradición de técnica "
                  "legislativa. Señal temprana: caída de previsibilidad junto con aumento de decretos (KPI 3).",
        fuentes="V-Dem v16; BTI (vía OWID); WGI (Banco Mundial); CCP; OCDE iREG; boletines oficiales y "
                "digestos nacionales.",
        temporalidad="intermedio",
        vacios="Cantidad de normas sancionadas por año, normas vigentes, reformas por código, plazo medio de "
               "reglamentación (boletines oficiales); OCDE iREG solo para miembros.",
    ),
    dict(
        n=3, nombre="Uso y abuso de decretos de necesidad, emergencia o facultades delegadas",
        definicion="Capacidad del ejecutivo de legislar por decreto y declarar estados de excepción, y los "
                   "controles a esa capacidad. Representa el desplazamiento de la función legislativa hacia el "
                   "ejecutivo. Permite detectar 'hiperpresidencialismo' y gobierno por emergencia permanente.",
        iure="Poder de decreto del jefe de Estado o de gobierno, regulación del estado de emergencia, "
             "posibilidad de suspender derechos, cantidad de órganos que aprueban la emergencia (CCP).",
        facto="Poder práctico del ejecutivo para proponer legislación (V-Dem); restricciones legislativas al "
              "ejecutivo (V-Dem, ya en el proyecto).",
        formula="Índice de iure de poder excepcional = poder de decreto (1/0) + suspensión de derechos (1/0) - "
                "controles (n.º de órganos que aprueban la emergencia, normalizado). Facto: restricciones "
                "legislativas al ejecutivo (0-1). Indicador nacional ideal: decretos con fuerza de ley / leyes "
                "sancionadas por año (%).",
        favorable="Decretos excepcionales, con materias vedadas (penal, tributaria, electoral), control "
                  "parlamentario rápido y caducidad automática; emergencias con plazo y control judicial.",
        desfavorable="Decretos como vía ordinaria de legislación, emergencias prorrogadas por años, delegaciones "
                     "amplias sin bases ni plazo.",
        referencia="Comisión de Venecia, Report on respect for democracy, human rights and the rule of law "
                   "during states of emergency (2020); Pacto Internacional de Derechos Civiles y Políticos, art. 4 "
                   "(derechos no suspendibles); Convención Americana, art. 27.",
        familias="Presidencialismos latinoamericanos con decretos de necesidad (Argentina DNU, Brasil medidas "
                 "provisórias, Colombia decretos de emergencia económica). Parlamentarismos europeos: decretos-ley "
                 "(Italia, España) con convalidación parlamentaria. Common Law: legislación delegada sujeta a "
                 "control parlamentario (statutory instruments).",
        limitaciones="La frecuencia real de decretos no tiene base comparada mundial: el KPI mide sobre todo "
                     "capacidad de iure y controles. V-Dem no mide decretos directamente.",
        poder="Es el termómetro de la división de poderes: cuantos más decretos, menos deliberación y menos "
              "control. La emergencia permanente normaliza la excepción y degrada derechos; la legislación por "
              "decreto es más reversible (cambia con cada gobierno), lo que daña la previsibilidad.",
        evolucion="5 años: emergencias declaradas y prorrogadas (coyuntural: pandemia 2020-2022). 10 años: "
                  "reformas que limitan o amplían decretos (Argentina 1994 constitucionalizó los DNU, ley 26.122). "
                  "Señal temprana: emergencia sin plazo + decretos en materias vedadas.",
        fuentes="CCP; V-Dem; Comisión de Venecia; boletines oficiales; Pandemic Backsliding Project (V-Dem, "
                "2020-2022); estudios nacionales de decretos.",
        temporalidad="adelantado",
        vacios="Decretos de necesidad y urgencia por año y su proporción sobre leyes (registros nacionales); "
               "días bajo estado de excepción por año (no hay base mundial abierta actualizada).",
    ),
    dict(
        n=4, nombre="Independencia judicial de iure y de facto",
        definicion="Capacidad de los jueces de decidir según el derecho y la prueba, sin presiones del "
                   "ejecutivo, el legislativo, partidos o poderes privados. La independencia de iure (garantías "
                   "formales) y la de facto (comportamiento observado) divergen mucho: es el caso típico de "
                   "trasplante legal sin eficacia.",
        iure="Declaración constitucional de independencia (CCP).",
        facto="Independencia de la corte suprema y de tribunales inferiores (V-Dem), restricciones judiciales "
              "al ejecutivo (V-Dem, ya en el proyecto), Freedom House F, WGI RL.",
        formula="Puntaje de iure (0-100) = garantías formales (declaración, estabilidad, salarios, consejo: KPI "
                "4-6). Puntaje de facto (0-100) = promedio normalizado de v2juhcind y v2juncind. Brecha = iure - "
                "facto (vista: brecha_independencia_judicial_iure_facto). Compuesto.",
        favorable="Alta independencia de facto en ambos niveles; brecha cercana a 0 o negativa (práctica mejor "
                  "que la letra, típico de democracias antiguas con poca garantía escrita).",
        desfavorable="Independencia de facto baja, especialmente si cae en la corte suprema y no en los "
                     "inferiores (captura desde arriba); brecha positiva grande.",
        referencia="Principios Básicos de la ONU relativos a la Independencia de la Judicatura (1985); Carta "
                   "Europea sobre el Estatuto de los Jueces (1998); Estatuto del Juez Iberoamericano (2001); "
                   "Linzer y Staton (2015, índice latente LJI).",
        familias="Common Law: independencia apoyada en cultura profesional, inamovibilidad y nombramientos con "
                 "escrutinio. Civil Law: carrera judicial burocrática y consejos de la magistratura; la "
                 "independencia interna (frente a superiores) importa tanto como la externa.",
        limitaciones="Las garantías escritas casi no predicen la independencia real (Melton y Ginsburg 2014). "
                     "Los expertos pueden confundir independencia con resultados que les agradan.",
        poder="Es la pieza que hace exigible todo lo demás: sin jueces independientes los límites al poder son "
              "declaraciones. Su erosión anticipa captura del Estado, persecución judicial de opositores "
              "(lawfare) y pérdida de confianza en la ley.",
        evolucion="5 años: cambios en v2juhcind tras reformas o cambio de gobierno. 10 años: composición de la "
                  "corte. 20 años: cultura judicial. Señales tempranas: purgas, ataques retóricos y ampliación "
                  "de cortes (KPI 5) preceden a la caída de independencia.",
        fuentes="V-Dem; CCP; Freedom House; WGI; WJP 1.2, 7.4 y 8.6; CEPEJ (Europa); Justice Barometer "
                "de la UE.",
        temporalidad="intermedio",
        vacios="EU Justice Scoreboard (percepción de independencia, solo UE). WJP sumado el 2026-12-20 "
               "(143 países, 2013-2026).",
    ),
    dict(
        n=5, nombre="Imparcialidad y mecanismos de designación, evaluación y remoción de jueces",
        definicion="Cómo se elige, evalúa y destituye a los jueces, y si esos mecanismos se usan con criterios "
                   "técnicos o como herramienta política. Mide el 'gobierno de los jueces' visto desde la "
                   "carrera: quien controla nombramientos y remociones controla la judicatura.",
        iure="Consejo de la Magistratura, su intervención en la nominación, cantidad de órganos que nominan y "
             "aprueban, destitución por 'insatisfacción general' (CCP).",
        facto="Purgas, ataques del gobierno, ampliación de cortes y rendición de cuentas judicial (V-Dem).",
        formula="Diseño de iure: (consejo + consejo nomina + min(n.º nominan + n.º aprueban, 4)/4 - destitución "
                "discrecional) normalizado. Facto: promedio normalizado de v2jupurge, v2jupoatck, v2jupack, "
                "v2juaccnt. Compuesto con desglose.",
        favorable="Selección por concurso y mérito con participación de varios órganos, remoción solo por "
                  "causas tasadas con debido proceso, sin purgas ni ampliaciones; jueces que sí responden por "
                  "faltas graves.",
        desfavorable="Nombramientos discrecionales del ejecutivo, consejos dominados por el oficialismo, jueces "
                     "interinos o subrogantes en masa, remociones masivas, ampliación de la corte.",
        referencia="Comisión de Venecia, Judicial Appointments (CDL-AD(2007)028): al menos la mitad del consejo "
                   "elegida por los jueces; Consejo Consultivo de Jueces Europeos, Opinión 10 (2007); CIDH, "
                   "Garantías para la independencia de las y los operadores de justicia (2013).",
        familias="Common Law: comisiones de nombramiento (Reino Unido desde 2005) o nominación presidencial con "
                 "acuerdo del Senado (EE. UU.). Civil Law: consejos de la magistratura (Italia, España, Francia, "
                 "Argentina). La rendición de cuentas sin independencia degenera en disciplinamiento.",
        limitaciones="Los consejos pueden ser capturados (Polonia 2017). Más órganos no es siempre mejor si todos "
                     "responden a la misma mayoría. V-Dem codifica purgas y ampliación por año: un solo evento "
                     "pesa mucho.",
        poder="Revela el equilibrio entre independencia y rendición de cuentas. La ampliación de cortes y las "
              "purgas son las herramientas clásicas del autoritarismo competitivo; su ausencia es condición de "
              "previsibilidad para cualquier litigante con el Estado.",
        evolucion="5 años: purgas y ataques (coyuntural, muy sensible a cambios de gobierno). 10 años: reformas "
                  "del consejo. 20 años: profesionalización de la carrera. Señal temprana: ataques públicos del "
                  "gobierno a jueces (v2jupoatck) suelen anticipar purgas en 1-3 años.",
        fuentes="V-Dem; CCP; Comisión de Venecia; consejos de la magistratura (concursos, sanciones); CEJA "
                "(Centro de Estudios de Justicia de las Américas).",
        temporalidad="adelantado",
        vacios="Porcentaje de jueces interinos o subrogantes; plazos de concursos; sanciones disciplinarias por "
               "año (consejos nacionales; CEPEJ para Europa).",
    ),
    dict(
        n=6, nombre="Autarquía presupuestaria y gobierno del Poder Judicial",
        definicion="Autonomía financiera y administrativa del Poder Judicial: si fija y ejecuta su presupuesto, "
                   "si los salarios están protegidos y quién gobierna la administración de los tribunales. La "
                   "asfixia presupuestaria es una forma silenciosa de dependencia.",
        iure="Salarios judiciales protegidos, fallos del máximo tribunal definitivos (CCP).",
        facto="Reformas judiciales del año (V-Dem: reducen o amplían competencias), corrupción judicial "
              "(V-Dem).",
        formula="Indicador ideal: presupuesto judicial / gasto público total (%) y presupuesto judicial por "
                "habitante (USD PPA). Con lo disponible: índice de iure (salarios + definitividad) y facto "
                "(v2jureform, v2jucorrdc) normalizados.",
        favorable="Presupuesto estable por ley o fórmula, sin recortes discrecionales, con ejecución propia; "
                  "reformas que amplían capacidades; corrupción judicial rara.",
        desfavorable="Recortes en represalia por fallos, salarios congelados o licuados por inflación, "
                     "administración judicial en manos del ministerio de justicia sin garantías.",
        referencia="CEPEJ (Europa): presupuesto judicial medio ≈ 0,3 % del PIB y ~ 80 EUR por habitante (European "
                   "judicial systems, ciclo 2024). Algunas constituciones fijan un piso (p. ej. Costa Rica 6 % del "
                   "presupuesto ordinario, art. 177).",
        familias="Modelo de ministerio de justicia que administra (Alemania, Francia) vs. consejo o corte que "
                 "administra (Italia, América Latina). En Common Law es habitual la administración por agencias "
                 "de tribunales (HM Courts & Tribunals Service).",
        limitaciones="No hay base mundial abierta de presupuesto judicial; el KPI queda débil fuera de Europa y "
                     "América Latina. Mayor presupuesto no implica eficiencia.",
        poder="El control del presupuesto es una palanca del ejecutivo y del legislativo sobre los jueces. "
              "La autarquía sin control puede generar corporativismo: se evalúa junto con rendición de cuentas.",
        evolucion="5 años: ejecución presupuestaria y salarios reales. 10 años: reformas de gobierno judicial. "
                  "Señal temprana: recortes concentrados en tribunales que fallaron contra el gobierno.",
        fuentes="CCP; V-Dem; CEPEJ (European judicial systems, bienal); CEJA; leyes de presupuesto.",
        temporalidad="intermedio",
        vacios="Presupuesto judicial (% del gasto, por habitante) y jueces por 100.000 habitantes: CEPEJ "
               "(www.coe.int) y UNODC (dataunodc.un.org), ambos por habilitar.",
    ),
    dict(
        n=7, nombre="Acceso efectivo a la justicia, defensa pública y litigiosidad",
        definicion="Posibilidad real de las personas de llevar un conflicto ante un tribunal o autoridad y "
                   "obtener respuesta: costos, distancia, información, asistencia letrada gratuita y confianza. "
                   "Abarca la justicia civil y penal y la 'brecha de justicia' (necesidades legales no resueltas).",
        iure="Derecho a abogado y defensa pública gratuita (CCP).",
        facto="Acceso a la justicia para hombres y mujeres (V-Dem), denuncia de delitos a la policía (ODS "
              "16.3.1), desconfianza en el poder judicial (CEPAL, ya en el proyecto).",
        formula="Facto = promedio normalizado de acceso a la justicia V-Dem y tasa de denuncia; brecha de género "
                "= hombres - mujeres (vista). Indicadores ideales: defensores públicos por 100.000 hab.; % de la "
                "población con un problema legal que lo resolvió (WJP Global Insights on Access to Justice).",
        favorable="Defensa pública con presupuesto y autonomía, tasas judiciales bajas o exenciones, alta tasa de "
                  "denuncia, sin brechas por género, zona o ingreso.",
        desfavorable="Justicia lejana, cara o en otro idioma; bajas tasas de denuncia (desconfianza), brechas "
                     "grandes de género o territorio.",
        referencia="ODS 16.3 ('garantizar la igualdad de acceso a la justicia'); Reglas de Brasilia sobre acceso "
                   "a la justicia de personas en condición de vulnerabilidad (2008, actualizadas 2018); Principios "
                   "y directrices de la ONU sobre asistencia jurídica en la justicia penal (2012). WJP estima que "
                   "1.400 millones de personas tienen necesidades de justicia no resueltas (2019).",
        familias="Civil Law: proceso más inquisitivo, menor costo de prueba, defensa pública institucional. "
                 "Common Law: proceso adversarial más caro; peso del legal aid y de los honorarios de éxito.",
        limitaciones="Más litigiosidad puede reflejar acceso o conflictividad; baja denuncia puede ser "
                     "desconfianza o baja victimización. Las encuestas de victimización son escasas y no "
                     "comparables entre países.",
        poder="El acceso desigual convierte al derecho en un privilegio: quien no puede litigar no tiene "
              "derechos exigibles. Su déficit alimenta la justicia por mano propia y la conflictividad social.",
        evolucion="5 años: tasas de denuncia y litigiosidad. 10 años: creación o fortalecimiento de defensorías. "
                  "20 años: reformas procesales (oralidad). Señal temprana: brecha de género o territorial "
                  "creciente; caída de la denuncia junto con suba de homicidios.",
        fuentes="V-Dem; CCP; ONU (ODS 16.3.1, encuestas de victimización); WJP; UNODC; CEJA; defensorías "
                "públicas nacionales.",
        temporalidad="intermedio",
        vacios="Defensores públicos y abogados por 100.000 hab. (UNODC CTS: el sitio no responde a este entorno); "
               "encuesta de necesidades legales del WJP; casos ingresados por 100 habitantes (CEPEJ, CEJA).",
    ),
    dict(
        n=8, nombre="Duración efectiva de procesos civiles, comerciales y laborales",
        definicion="Tiempo que tarda un proceso desde la demanda hasta la sentencia firme y su cobro. La demora "
                   "es en sí una denegación de justicia (plazo razonable, art. 6 CEDH, art. 8 CADH) y un costo "
                   "que cambia el valor de los derechos.",
        iure="(Se completa con KPI 9: gestión de casos y estructura procesal.)",
        facto="Tiempo total, tiempo de juicio y sentencia, de presentación y notificación; costo, honorarios y "
              "tasas (Doing Business, caso de disputa comercial estándar).",
        formula="Tiempo total (días) = presentación y notificación + juicio y sentencia + ejecución. Costo (% del "
                "reclamo) = honorarios + tasas + ejecución. Indicador CEPEJ ideal: disposition time = (casos "
                "pendientes al cierre / casos resueltos) × 365. Simples.",
        favorable="Menos de 1 año hasta el cobro; costo < 20 % del monto reclamado.",
        desfavorable="Más de 3 años (1.095 días); costos que superan un tercio del reclamo.",
        referencia="Doing Business 2020: promedio OCDE de altos ingresos 589 días y 21,5 % del reclamo; América "
                   "Latina 774 días y 31,4 %. TEDH: plazos superiores a ~3 años por instancia suelen considerarse "
                   "irrazonables según complejidad (jurisprudencia de plazo razonable).",
        familias="Common Law con case management fuerte (Singapur, Reino Unido) suele ser más rápido; Civil Law "
                 "escrito tradicional más lento; las reformas a la oralidad acortan plazos en ambos.",
        limitaciones="Doing Business mide un caso hipotético en la ciudad comercial principal, con abogados "
                     "encuestados: no es estadística judicial. Serie discontinuada en 2021 (datos hasta 2019) "
                     "tras revisar irregularidades en ediciones 2018-2020; B-READY la reemplaza con otra "
                     "metodología.",
        poder="La lentitud favorece al deudor y al litigante poderoso que puede esperar; induce acuerdos "
              "desventajosos y desalienta el uso de la justicia. También reduce la sanción efectiva al Estado "
              "incumplidor.",
        evolucion="5 años: efectos de digitalización y pandemia. 10 años: reformas procesales. 20 años: cultura "
                  "litigiosa. Señal temprana: crecimiento de pendientes (backlog) por encima de los resueltos.",
        fuentes="Banco Mundial, Doing Business (2004-2020, fuente 1 de la API); CEPEJ; EU Justice Scoreboard; "
                "CEJA; estadísticas de cortes supremas.",
        temporalidad="rezagado",
        vacios="Disposition time y clearance rate reales por materia (CEPEJ, por habilitar www.coe.int); B-READY "
               "2024 (pilar Dispute Resolution) cuando se habilite su descarga; laboral no tiene base comparada.",
    ),
    dict(
        n=9, nombre="Congestión judicial, tasa de resolución (clearance rate) y ejecución de sentencias",
        definicion="Capacidad del sistema de resolver al menos tantos casos como ingresan y de hacer cumplir lo "
                   "que decide. Un fallo que no se ejecuta es una promesa incumplida del Estado.",
        iure="Gestión de casos, automatización y estructura de tribunales (Doing Business, índices de buenas "
             "prácticas legales).",
        facto="Tiempo de ejecución de sentencia (DB), cumplimiento de fallos de la corte suprema (V-Dem), "
              "empresas que ven a los tribunales como restricción grave (Enterprise Surveys).",
        formula="Clearance rate = casos resueltos / casos ingresados × 100 (CEPEJ). Ejecución = días de "
                "ejecución / días totales (vista contratos_tiempo_ejecucion_pct_total). Compuesto propuesto: "
                "clearance, pendientes por 100 hab., ejecución y cumplimiento de fallos.",
        favorable="Clearance ≥ 100 % sostenido; ejecución rápida; tribunales automatizados con gestión de casos.",
        desfavorable="Clearance < 95 % varios años (acumulación), sentencias contra el Estado que no se pagan, "
                     "ejecución que dura más que el juicio.",
        referencia="CEPEJ: clearance rate de 100 % es el umbral de equilibrio; disposition time europeo de "
                   "primera instancia civil ~ 240 días. Doing Business 2020: ejecución media mundial ~ 160 días.",
        familias="Common Law: ejecución con oficiales de justicia privados o agencias (bailiffs) y desacato "
                 "(contempt). Civil Law: ejecución judicial con oficiales públicos; mayor formalismo.",
        limitaciones="Sin estadística judicial comparada fuera de Europa y América Latina; DB es un caso tipo. "
                     "Clearance > 100 % puede venir de archivar causas sin resolverlas.",
        poder="El incumplimiento de fallos por el propio Estado (sentencias previsionales, expropiaciones) mide "
              "su sometimiento a la ley; la congestión desplaza conflictos hacia arreglos informales.",
        evolucion="5 años: acumulación de causas tras crisis (pandemia, crisis económicas que disparan litigios). "
                  "10 años: digitalización (expediente electrónico). Señal temprana: clearance < 100 % tres años "
                  "seguidos.",
        fuentes="Doing Business; V-Dem; Enterprise Surveys (Banco Mundial); CEPEJ; CEJA; poderes judiciales.",
        temporalidad="rezagado (clearance) y adelantado (automatización, gestión)",
        vacios="Clearance rate y pendientes por 100 habitantes (CEPEJ, por habilitar); pago de sentencias contra "
               "el Estado (presupuestos nacionales).",
    ),
    dict(
        n=10, nombre="Exigibilidad y cumplimiento efectivo de contratos",
        definicion="Probabilidad de que un contrato se cumpla o, si no, de que un tribunal lo haga cumplir a "
                   "costo y tiempo razonables. Es la base del intercambio impersonal (North): sin ella, solo se "
                   "contrata con quien se conoce.",
        iure="Calidad de los procesos judiciales (índice 0-18 de Doing Business).",
        facto="Trámites, tiempo y costo (KPI 8), corrupción del sector público (V-Dem), WGI RL.",
        formula="Compuesto: 40 % calidad de procesos (0-18 → 0-100), 40 % tiempo y costo normalizados (KPI 8), "
                "20 % ausencia de corrupción. Escala 0-100.",
        favorable="Procesos con calidad ≥ 12/18, tiempo < 1 año y costo < 20 %, poca corrupción.",
        desfavorable="Calidad < 6/18, ejecución incierta, sobornos para acelerar o torcer fallos.",
        referencia="UNIDROIT, Principios sobre los contratos comerciales internacionales (2016); Doing Business "
                   "2020: mejor práctica en calidad 18/18; puntaje medio mundial ≈ 8,8.",
        familias="Common Law: amplia libertad contractual, remedios en dinero, ejecución específica "
                 "excepcional. Civil Law: buena fe objetiva y normas supletorias de códigos; ejecución "
                 "específica como regla. La eficacia depende más del tribunal que de la familia.",
        limitaciones="Doing Business evalúa contratos comerciales entre empresas en la ciudad principal; no "
                     "cubre consumidores, Estado ni zonas rurales.",
        poder="Cuando el contrato no es exigible, los actores con poder (económico o político) imponen "
              "condiciones; la previsibilidad se reemplaza por relaciones personales o protección política.",
        evolucion="5 años: reformas procesales comerciales. 10 años: tribunales comerciales especializados. "
                  "Señal temprana: aumento de cláusulas de arbitraje extranjero (huida de la jurisdicción local).",
        fuentes="Doing Business; V-Dem; WGI; WJP factor 7 (justicia civil); Enterprise Surveys.",
        temporalidad="rezagado",
        vacios="Serie posterior a 2019: B-READY 2024-2026 (Banco Mundial); el WJP 7 la cubre desde 2013 como "
               "percepción.",
    ),
    dict(
        n=11, nombre="Seguridad registral y certeza de derechos de propiedad",
        definicion="Grado en que la titularidad de inmuebles (y bienes registrables) está documentada, es "
                   "pública, confiable y oponible, y en que el Estado respeta la propiedad. Mide la certeza "
                   "sobre quién es dueño de qué y la protección frente a expropiaciones arbitrarias.",
        iure="Derecho constitucional de propiedad, indemnización en la expropiación (CCP); igualdad de acceso "
             "(DB).",
        facto="Calidad de la administración de tierras y sus componentes (infraestructura, transparencia, "
              "cobertura, disputas), tiempo, costo y trámites del registro (DB); derechos de propiedad (V-Dem, "
              "CPIA); tenencia documentada (ODS 1.4.2).",
        formula="Índice de calidad de la administración de tierras 0-30 = infraestructura (0-8) + transparencia "
                "(0-6) + cobertura (0-8) + disputas (0-8) + igualdad (-2-0). Compuesto propuesto: 50 % calidad, "
                "25 % derechos de propiedad V-Dem, 25 % tiempo y costo (inversos).",
        favorable="Registro y catastro digitalizados, vinculados y con cobertura total; transferencia en días a "
                  "costo bajo; propiedad respetada; mayoría de adultos con títulos.",
        desfavorable="Cobertura parcial (tierras sin registrar), superposición de títulos, conflictos de tierra "
                     "sin resolver, expropiaciones sin indemnización.",
        referencia="Doing Business 2020: mejor puntaje en calidad 30 (pocos países ≥ 25); promedio mundial ≈ 14. "
                   "Directrices Voluntarias de la FAO sobre la Gobernanza Responsable de la Tenencia (2012). ODS "
                   "1.4.2.",
        familias="Registro de derechos con fe pública (sistema Torrens, Alemania, España) vs. registro de "
                 "documentos (Francia, EE. UU. con seguro de título). El primero da más certeza estatal; el "
                 "segundo traslada el riesgo al mercado de seguros.",
        limitaciones="DB mide un inmueble urbano en la ciudad principal; la informalidad rural queda afuera. La "
                     "encuesta ODS 1.4.2 cubre pocos países.",
        poder="Sin seguridad registral, la propiedad depende del poder de hecho (ocupación, violencia, "
              "conexiones). La expropiación arbitraria es un indicador clásico de captura del Estado.",
        evolucion="5 años: digitalización de registros. 10 años: catastros multifinalitarios y programas de "
                  "titulación. 20 años: formalización de la tenencia. Señal temprana: aumento de conflictos de "
                  "tierras y expropiaciones sin indemnización.",
        fuentes="Doing Business; V-Dem; CPIA (Banco Mundial); ONU (ODS 1.4.2, vía OWID); CCP; Prindex (encuesta "
                "de percepción de seguridad de tenencia).",
        temporalidad="estructural",
        vacios="Prindex (percepción de inseguridad de la tenencia, 140 países); International Property Rights "
               "Index; B-READY.",
    ),
    dict(
        n=12, nombre="Eficacia de regímenes de insolvencia, concursos y garantías",
        definicion="Capacidad del derecho concursal y de garantías de resolver la insolvencia de forma ordenada: "
                   "preservar empresas viables, liquidar rápido las inviables, respetar la prelación de "
                   "acreedores y proteger a minoritarios.",
        iure="Solidez del marco de insolvencia (0-16), derechos legales de garantías (0-12), protección de "
             "minoritarios (DB).",
        facto="Tasa de recupero, tiempo, costo y resultado (empresa en marcha vs. venta por partes) (DB).",
        formula="Recupero (centavos por dólar) = valor presente de lo cobrado por acreedores garantizados, neto "
                "de costos y tiempo. Compuesto DB original: 50 % recupero + 50 % solidez. Escala 0-100.",
        favorable="Recupero > 70 centavos, proceso < 1,5 años, empresa continúa, marco ≥ 12/16.",
        desfavorable="Recupero < 20 centavos, procesos > 4 años, liquidación por partes, marco débil.",
        referencia="Doing Business 2020: OCDE altos ingresos recupero ≈ 70,2 centavos, 1,7 años; América Latina "
                   "≈ 31 centavos, 2,9 años. Guía Legislativa de la CNUDMI sobre el Régimen de la Insolvencia "
                   "(2004); Principios del Banco Mundial (ICR Principles, 2021).",
        familias="Common Law (Chapter 11 EE. UU., schemes británicos): orientación a la reorganización y al "
                 "acreedor. Civil Law: tradición más protectora del deudor o del empleo, con mayor intervención "
                 "judicial.",
        limitaciones="Caso hipotético de un hotel en la ciudad principal; no refleja insolvencia de personas ni "
                     "pymes rurales.",
        poder="Regímenes débiles trasladan el costo del fracaso a acreedores y trabajadores, encarecen el "
              "crédito y facilitan el vaciamiento de empresas. La protección de minoritarios mide cuánto "
              "controlan los insiders.",
        evolucion="5 años: reformas concursales poscrisis. 10 años: tribunales especializados. Señal temprana: "
                  "suba de concursos junto con caída del recupero.",
        fuentes="Doing Business; CNUDMI; Banco Mundial (ICR); B-READY (pilar Business Insolvency).",
        temporalidad="rezagado",
        vacios="Serie posterior a 2019 (B-READY, por habilitar); estadísticas nacionales de concursos.",
    ),
    dict(
        n=13, nombre="Legalidad, previsibilidad y estabilidad regulatoria",
        definicion="Sujeción de la administración a la ley (principio de legalidad), imparcialidad en su "
                   "aplicación, mérito en el servicio civil y estabilidad de las reglas sectoriales. Mide si la "
                   "regulación es un marco estable o una herramienta discrecional.",
        iure="Servicio civil meritocrático, agencias regulatorias independientes, tribunales "
             "contencioso-administrativos (CCP).",
        facto="Administración imparcial, meritocracia en la administración (V-Dem), respeto del ejecutivo a la "
              "constitución, leyes predecibles (V-Dem), calidad regulatoria y efectividad del gobierno (WGI, ya "
              "en el proyecto).",
        formula="Compuesto: promedio normalizado de v2clrspct, v2stcritrecadm, v2cltrnslw y WGI RQ; capa de "
                "iure separada.",
        favorable="Administración profesional, reglas estables con consulta pública y análisis de impacto, "
                  "control judicial de actos administrativos.",
        desfavorable="Cambios regulatorios sorpresivos, aplicación selectiva, funcionarios designados por "
                     "lealtad, agencias capturadas.",
        referencia="OCDE, Recommendation on Regulatory Policy and Governance (2012) e iREG; Carta Iberoamericana "
                   "de la Función Pública (CLAD 2003); Banco Mundial, Global Indicators of Regulatory Governance.",
        familias="Civil Law: derecho administrativo codificado y jurisdicción contencioso-administrativa "
                 "separada (modelo francés). Common Law: control por tribunales ordinarios y judicial review "
                 "de agencias; doctrina de deferencia (Chevron, revocada en 2024 por Loper Bright en EE. UU.).",
        limitaciones="WGI RQ mide sobre todo amistad con el mercado; la imparcialidad V-Dem es juicio experto.",
        poder="Regulación imprevisible = poder discrecional del gobierno sobre empresas y ciudadanos; facilita "
              "la captura regulatoria y el clientelismo.",
        evolucion="5 años: cambios en v2clrspct tras cambios de gobierno. 10 años: reformas del servicio "
                  "civil. Señal temprana: despidos masivos o designaciones políticas en agencias técnicas.",
        fuentes="V-Dem; CCP; WGI; OCDE iREG; Banco Mundial GIRG.",
        temporalidad="intermedio",
        vacios="Banco Mundial Global Indicators of Regulatory Governance (consulta pública, análisis de "
               "impacto); WJP factor 6 (cumplimiento regulatorio).",
    ),
    dict(
        n=14, nombre="Transparencia y competencia en contratación pública",
        definicion="Grado en que las compras del Estado se adjudican por procedimientos abiertos, competitivos "
                   "y publicados, sin sobornos ni direccionamiento.",
        iure="(Ley de compras, portal y estándar de datos abiertos: no hay base global codificada.)",
        facto="Empresas que esperan dar regalos para obtener un contrato y valor del regalo (Enterprise "
              "Surveys); malversación en el ejecutivo (V-Dem).",
        formula="Indicadores ideales: % de licitaciones con un solo oferente (single bidding), % adjudicado por "
                "procedimiento abierto, plazo medio de adjudicación, % publicado en formato OCDS. Con lo "
                "disponible: promedio normalizado de regalos esperados (inverso) y v2exembez.",
        favorable="< 10 % de empresas esperan pagar; licitaciones abiertas con varios oferentes y datos "
                  "abiertos.",
        desfavorable="> 30 % de empresas esperan pagar; contrataciones directas por emergencia; un solo "
                     "oferente en la mayoría de los procesos.",
        referencia="Convención de la ONU contra la Corrupción (UNCAC) art. 9; Ley Modelo de la CNUDMI sobre "
                   "Contratación Pública (2011); Acuerdo sobre Contratación Pública de la OMC; Open Contracting "
                   "Data Standard (OCDS); Single Market Scoreboard de la UE (single bidding < 10 % = bueno).",
        familias="La familia jurídica importa poco: la diferencia está en la publicidad de datos y en el control "
                 "(tribunales de cuentas en Civil Law; inspectores generales y False Claims Act en Common Law).",
        limitaciones="Enterprise Surveys tiene rondas espaciadas y no cubre países de altos ingresos "
                     "sistemáticamente. Percepción de sobornos no es incidencia medida.",
        poder="La contratación es el principal canal de renta estatal hacia privados: su opacidad financia "
              "redes políticas y captura del Estado.",
        evolucion="5 años: emergencias que justifican compras directas (pandemia). 10 años: portales y OCDS. "
                  "Señal temprana: aumento de contrataciones directas y de un solo oferente.",
        fuentes="Enterprise Surveys (Banco Mundial); V-Dem; Open Contracting Partnership; Opentender (UE); "
                "Global Data Barometer.",
        temporalidad="adelantado",
        vacios="Single bidding y procedimientos abiertos (Opentender, portales OCDS); Global Data Barometer; "
               "requieren habilitar sus sitios.",
    ),
    dict(
        n=15, nombre="Eficacia del control administrativo, auditorías y responsabilidad del Estado",
        definicion="Capacidad de los órganos de control (legislativo, entidades fiscalizadoras, defensor del "
                   "pueblo, justicia) de detectar irregularidades del ejecutivo y producir consecuencias, y de "
                   "que el Estado responda por los daños que causa.",
        iure="Defensor del Pueblo (CCP).",
        facto="Control del legislativo sobre el ejecutivo, investigaciones legislativas, rendición de cuentas "
              "horizontal (V-Dem); CPIA transparencia; satisfacción con servicios públicos (ODS 16.6.2); "
              "restricciones legislativas y voz y rendición de cuentas (ya en el proyecto).",
        formula="Compuesto: promedio normalizado de v2lgotovst, v2lginvstp y v2x_horacc; ideal: Open Budget "
                "Survey, pilar supervisión (0-100) y % de recomendaciones de auditoría implementadas.",
        favorable="Entidad fiscalizadora independiente que publica informes, legislativo que investiga, "
                  "condenas al Estado que se pagan.",
        desfavorable="Informes de auditoría secretos o sin consecuencias, comisiones investigadoras bloqueadas.",
        referencia="Declaración de Lima (INTOSAI 1977) y de México (2007) sobre independencia de las EFS; Open "
                   "Budget Survey: supervisión 'adecuada' ≥ 61/100.",
        familias="Tribunales de cuentas con funciones jurisdiccionales (Francia, España, Italia, Brasil) vs. "
                 "auditor general dependiente del parlamento (Westminster).",
        limitaciones="La medición de facto es experta; no hay base global de recomendaciones implementadas.",
        poder="Es la rendición de cuentas horizontal (O'Donnell): sin control efectivo el ejecutivo actúa sin "
              "costos; su debilitamiento precede al de la independencia judicial en muchos casos.",
        evolucion="5 años: bloqueos de comisiones y auditorías. 10 años: reformas de EFS. Señal temprana: "
                  "remoción de auditores o recortes a la EFS.",
        fuentes="V-Dem; CCP; CPIA; ONU (ODS 16.6.2); Open Budget Survey (International Budget Partnership); "
                "INTOSAI.",
        temporalidad="adelantado",
        vacios="SAI PMF de INTOSAI (no comparable entre países). Open Budget Survey sumado el 2026-12-20 "
               "(128 países, bienal 2006-2025).",
    ),
    dict(
        n=16, nombre="Eficacia de la investigación penal y tasa de impunidad",
        definicion="Capacidad del sistema penal (policía, fiscalía, tribunales) de esclarecer delitos y "
                   "sancionar a sus autores. La impunidad es la proporción de delitos sin respuesta penal.",
        iure="(Código procesal acusatorio, autonomía de la fiscalía: sin base global codificada.)",
        facto="Homicidios intencionales por 100.000 (resultado), víctimas de trata detectadas, ausencia de "
              "asesinatos políticos (V-Dem).",
        formula="Impunidad en homicidios = 1 - (personas condenadas por homicidio / víctimas de homicidio). "
                "Índice Global de Impunidad (UDLAP): compuesto de estructura y funcionamiento. Con lo disponible: "
                "homicidios (resultado) y detección de trata.",
        favorable="Homicidios < 2 por 100.000; más del 60 % de los homicidios con condena.",
        desfavorable="Homicidios > 20 por 100.000; menos del 20 % con condena; asesinatos políticos impunes.",
        referencia="UNODC, Global Study on Homicide (media mundial ≈ 5,8 por 100.000 en 2021; Europa ≈ 2,2; "
                   "América ≈ 15). OMS considera epidemia > 10 por 100.000. UNODC estima ~43 condenas por 100 "
                   "homicidios a nivel mundial (las Américas ~24).",
        familias="Sistemas acusatorios (Common Law y reformas latinoamericanas) vs. inquisitivos: lo que mide la "
                 "eficacia es la capacidad investigativa, no el modelo.",
        limitaciones="El homicidio es el delito mejor registrado; los demás tienen cifra negra alta. Más "
                     "víctimas de trata detectadas puede reflejar mejor detección.",
        poder="La impunidad selectiva (castiga a unos, protege a otros) es un indicador de captura del sistema "
              "penal; la impunidad generalizada erosiona la legitimidad del Estado y alimenta la violencia "
              "privada.",
        evolucion="5 años: homicidios y esclarecimiento (coyuntural: crimen organizado). 10 años: reformas "
                  "procesales penales. Señal temprana: suba de homicidios con caída de condenas.",
        fuentes="UNODC (vía Banco Mundial y OWID); V-Dem; Índice Global de Impunidad (UDLAP); fiscalías y "
                "poderes judiciales.",
        temporalidad="rezagado",
        vacios="Condenados por homicidio por 100 víctimas y personas en contacto formal con el sistema penal "
               "(UNODC CTS: el sitio no responde a este entorno).",
    ),
    dict(
        n=17, nombre="Debido proceso, presunción de inocencia y abuso de prisión preventiva",
        definicion="Respeto de las garantías del imputado (defensa, juicio justo, plazo razonable, presunción "
                   "de inocencia, prohibición de tortura) y uso excepcional de la prisión preventiva.",
        iure="Presunción de inocencia, juicio justo, juicio rápido, libertad durante el proceso, regulación de "
             "la prueba (CCP).",
        facto="Presos sin condena (ODS 16.3.2) y en prisión preventiva (World Prison Brief), ausencia de "
              "tortura (V-Dem), Freedom House F.",
        formula="Presos sin condena (%) = detenidos sin sentencia / población penal × 100. Brecha ley-práctica "
                "= garantías escritas (0-1) - (1 - presos sin condena / 100) (vista). Compuesto.",
        favorable="Presos sin condena < 20 %; garantías escritas y aplicadas; sin tortura.",
        desfavorable="Presos sin condena > 50 % (la prisión preventiva funciona como pena anticipada); "
                     "confesiones bajo coacción.",
        referencia="Reglas de Tokio (ONU, 1990) sobre medidas no privativas; CIDH, Informe sobre el uso de la "
                   "prisión preventiva en las Américas (2013): excepcionalidad. Media mundial ≈ 30 % (World "
                   "Prison Brief, World Pre-trial/Remand Imprisonment List).",
        familias="Common Law: fianza (bail) y jurado; Civil Law: juez de garantías y plazos máximos legales. "
                 "América Latina reformó hacia el sistema acusatorio sin bajar siempre la preventiva.",
        limitaciones="Los porcentajes dependen de la duración de las condenas y de cómo se cuentan los "
                     "procesados con sentencia no firme.",
        poder="El abuso de la preventiva y la tortura afectan sobre todo a pobres y minorías; el debido "
              "proceso es la frontera entre persecución penal y persecución política.",
        evolucion="5 años: leyes de 'mano dura' y emergencias de seguridad. 10 años: reformas procesales. Señal "
                  "temprana: suba de presos sin condena con población carcelaria en alza.",
        fuentes="ONU (ODS 16.3.2); World Prison Brief (ICPR, vía OWID); V-Dem; CCP; Freedom House; CIDH; "
                "Comité contra la Tortura.",
        temporalidad="intermedio",
        vacios="Duración media de la prisión preventiva.",
    ),
    dict(
        n=18, nombre="Capacidad penitenciaria, hacinamiento y reinserción",
        definicion="Relación entre población carcelaria y capacidad, condiciones de detención y capacidad de "
                   "reinserción. La cárcel es el último eslabón del sistema penal y el lugar donde el Estado "
                   "tiene control total sobre la persona.",
        iure="Registro público de personas detenidas (CCP).",
        facto="Presos por 100.000 hab. y nivel de ocupación (World Prison Brief).",
        formula="Ocupación (%) = población penal / capacidad oficial × 100; hacinamiento crítico si > 120 % "
                "(vista es_hacinamiento_critico). Tasa de encarcelamiento = presos × 100.000 / población.",
        favorable="Ocupación ≤ 100 %; tasa de encarcelamiento moderada; programas de trabajo y educación.",
        desfavorable="Ocupación > 120 %; autogobierno de los presos; muertes bajo custodia; reincidencia alta.",
        referencia="Reglas Nelson Mandela (ONU, 2015); Comité Europeo para la Prevención de la Tortura: > 120 % = "
                   "hacinamiento crítico. Tasa mundial ≈ 140 por 100.000 (World Prison Brief, 13.ª edición).",
        familias="Common Law (EE. UU.) con tasas muy altas por penas largas y negociación de culpabilidad; "
                 "Europa continental con penas más cortas y alternativas.",
        limitaciones="La capacidad oficial la define cada Estado (criterios distintos); la reincidencia no se "
                     "mide de forma comparable.",
        poder="El hacinamiento genera gobierno criminal dentro de las cárceles (control de pandillas) que se "
              "extiende afuera; las violaciones masivas generan condenas internacionales.",
        evolucion="5 años: crecimiento de la población penal tras leyes punitivas. 10 años: construcción de "
                  "plazas. Señal temprana: ocupación en alza > 5 puntos por año.",
        fuentes="World Prison Brief (ICPR, vía OWID); UNODC; CCP; comités de prevención de la tortura.",
        temporalidad="rezagado",
        vacios="Reincidencia, muertes bajo custodia, presos por personal penitenciario (UNODC CTS, por "
               "habilitar; World Prison Brief directo).",
    ),
    dict(
        n=19, nombre="Independencia y eficacia de fiscalías anticorrupción",
        definicion="Capacidad del Estado de investigar y sancionar la corrupción de alto nivel mediante "
                   "fiscalías o agencias independientes, y nivel de corrupción en los tres poderes.",
        iure="Comisión anticorrupción y Procurador General con rango constitucional (CCP).",
        facto="Soborno y malversación en el ejecutivo, corrupción legislativa y judicial (V-Dem); IPC de "
              "Transparencia Internacional; prevalencia de soborno (ODS 16.5.1, 16.5.2); control de la "
              "corrupción WGI (ya en el proyecto).",
        formula="Compuesto de corrupción por poder (ejecutivo, legislativo, judicial) normalizado 0-100; "
                "indicador ideal de eficacia: condenas por corrupción / investigaciones abiertas.",
        favorable="IPC > 70; soborno < 5 %; agencias independientes con condenas a altos funcionarios.",
        desfavorable="IPC < 30; agencias capturadas o disueltas; corrupción judicial alta.",
        referencia="UNCAC arts. 6 y 36 (órganos especializados independientes); Principios de Yakarta para "
                   "agencias anticorrupción (2012). IPC 2024: media mundial 43.",
        familias="No depende de la familia jurídica; sí del modelo de fiscalía (autónoma vs. dependiente del "
                 "ejecutivo) y de figuras como la colaboración eficaz y la responsabilidad penal de empresas.",
        limitaciones="El IPC mide percepción; los escándalos aumentan la percepción aun cuando la lucha "
                     "anticorrupción mejora.",
        poder="Agencias anticorrupción pueden usarse contra opositores (persecución selectiva). La impunidad de "
              "la corrupción de alto nivel es el indicador más directo de captura del Estado.",
        evolucion="5 años: grandes casos (Lava Jato) y reacciones (disolución de la CICIG 2019). 10 años: "
                  "creación de agencias. Señal temprana: remoción del fiscal o cambios a la ley de la fiscalía.",
        fuentes="V-Dem; Transparencia Internacional (vía OWID); ONU (ODS 16.5); Enterprise Surveys; CCP; "
                "Mecanismo de examen de la UNCAC; GRECO (Consejo de Europa); MESICIC (OEA).",
        temporalidad="intermedio",
        vacios="Condenas por corrupción y casos de alto nivel (no hay base comparada); informes GRECO y MESICIC "
               "por país.",
    ),
    dict(
        n=20, nombre="Efectividad del marco antilavado (ALA/CFT) y extinción de dominio",
        definicion="Cumplimiento técnico de las 40 Recomendaciones del GAFI y efectividad de los 11 resultados "
                   "inmediatos (detección, investigación, decomiso), más la existencia de extinción de dominio "
                   "o decomiso sin condena.",
        iure="Calificaciones de cumplimiento técnico del GAFI (C, LC, PC, NC); ley de extinción de dominio.",
        facto="Calificaciones de efectividad del GAFI (alto, sustancial, moderado, bajo); Basel AML Index; "
              "inclusión en listas gris o negra.",
        formula="Cumplimiento técnico = % de recomendaciones C o LC; efectividad = % de resultados inmediatos "
                "altos o sustanciales; Basel AML Index 0-10 (más = más riesgo).",
        favorable="≥ 80 % de recomendaciones C/LC y ≥ 6 de 11 resultados sustanciales; fuera de listas.",
        desfavorable="Lista gris (seguimiento reforzado) o negra; efectividad baja en investigación y decomiso.",
        referencia="Recomendaciones del GAFI (2012, actualizadas); Convenciones de Viena (1988), Palermo (2000) "
                   "y Mérida (2003).",
        familias="Common Law: decomiso civil (civil forfeiture) arraigado. Civil Law: decomiso penal con "
                 "condena; América Latina adoptó la extinción de dominio (Colombia 1996, Argentina 2019).",
        limitaciones="Evaluaciones mutuas cada ~10 años: fotos espaciadas. El Basel AML Index combina "
                     "corrupción y transparencia fiscal.",
        poder="Sin control del lavado, el crimen organizado y la corrupción financian política; la lista gris "
              "tiene costos de reputación y financieros.",
        evolucion="5 años: entradas y salidas de la lista gris. 10 años: rondas de evaluación mutua. Señal "
                  "temprana: deterioro en el seguimiento posevaluación.",
        fuentes="GAFI / FATF (evaluaciones mutuas y calificaciones consolidadas); GAFILAT; Basel Institute on "
                "Governance (Basel AML Index).",
        temporalidad="intermedio",
        vacios="Todo el KPI: www.fatf-gafi.org rechaza la descarga aun habilitado (403) e "
               "index.baselgovernance.org exige cuenta registrada. Cargar a mano la lista gris/negra del GAFI.",
    ),
    dict(
        n=21, nombre="Protección de denunciantes y regulación de lobbies y conflictos de interés",
        definicion="Normas e instituciones que permiten denunciar irregularidades sin represalias, que hacen "
                   "visibles los intereses que influyen en decisiones públicas y que obligan a declarar "
                   "patrimonio y conflictos de interés.",
        iure="Declaración patrimonial de legisladores y derecho de acceso a la información en la constitución "
             "(CCP); garantías de acceso a la información (ODS 16.10.2).",
        facto="(Uso efectivo de canales de denuncia, registros de lobby consultables: sin base comparada.)",
        formula="Índice de iure = acceso a la información + declaración patrimonial + ley de denunciantes + "
                "registro de lobby (0-4). Facto ideal: RTI Rating (0-150) y solicitudes de información "
                "respondidas en plazo.",
        favorable="Ley de denunciantes con protección laboral y canales anónimos; registro de lobby público; "
                  "declaraciones patrimoniales verificadas y publicadas.",
        desfavorable="Sin ley o con ley que no protege; represalias a denunciantes; declaraciones secretas.",
        referencia="UNCAC arts. 8, 13 y 33; Directiva (UE) 2019/1937 sobre protección de denunciantes; OCDE, "
                   "Recommendation on Transparency and Integrity in Lobbying (2010, revisada 2024); RTI Rating "
                   "(Access Info Europe y CLD).",
        familias="Common Law pionero en whistleblowing (EE. UU., Reino Unido) y lobby registrado; Civil Law "
                 "con avances recientes por la directiva europea y la Ley Modelo Interamericana.",
        limitaciones="La existencia de la ley dice poco de su aplicación; casi no hay indicadores de facto.",
        poder="Mide cuánto se puede conocer y cuestionar la influencia privada sobre el Estado; su ausencia "
              "favorece la captura regulatoria.",
        evolucion="5 años: transposición de la directiva europea y leyes de acceso. 10 años: consolidación de "
                  "oficinas de ética. Señal temprana: represalias públicas a denunciantes o periodistas.",
        fuentes="CCP; ONU (ODS 16.10.2, vía OWID); RTI Rating; OCDE; Transparency International.",
        temporalidad="adelantado",
        vacios="RTI Rating (www.rti-rating.org no responde a este entorno) y leyes de denunciantes y lobby "
               "(OCDE).",
    ),
    dict(
        n=22, nombre="Cumplimiento de garantías constitucionales y recursos de amparo/hábeas corpus",
        definicion="Existencia y eficacia de los recursos rápidos para proteger derechos (amparo, hábeas "
                   "corpus, tutela), de instituciones de derechos humanos y respeto real de la integridad "
                   "física y las libertades civiles.",
        iure="Hábeas corpus, amparo, comisión de derechos humanos, acción pública (CCP); institución nacional "
             "de derechos humanos acreditada (Principios de París).",
        facto="Libertades civiles e integridad física (V-Dem), Freedom House libertades civiles.",
        formula="Garantías escritas 0-6 (vista garantias_penales_constitucion_0_6) + institución acreditada "
                "(1/0,5/0); facto: promedio normalizado de v2x_civlib y Freedom House.",
        favorable="Recursos de amparo resueltos en días, institución nacional clase A, libertades civiles altas.",
        desfavorable="Recursos que no se resuelven o no se acatan, desapariciones, institución sin estatus.",
        referencia="Convención Americana art. 25 (protección judicial) y Opinión Consultiva OC-9/87 (hábeas y "
                   "amparo no suspendibles); Principios de París (ONU 1993); Freedom House: libertades civiles "
                   "≥ 50/60 = 'libre'.",
        familias="Amparo y tutela: creación latinoamericana (México 1841) adoptada en España y Colombia. Common "
                 "Law: writs (habeas corpus, mandamus) y judicial review.",
        limitaciones="Sin estadística comparada de amparos presentados y resueltos; la acreditación de la "
                     "institución nacional es formal.",
        poder="Los recursos rápidos son la defensa inmediata frente al abuso del poder; su ineficacia deja a "
              "las personas sin protección frente a la arbitrariedad.",
        evolucion="5 años: estados de excepción y suspensión de garantías. 10 años: creación de instituciones. "
                  "Señal temprana: caída de v2x_clphy y aumento de detenciones arbitrarias.",
        fuentes="CCP; V-Dem; Freedom House (vía OWID); GANHRI/ONU (ODS 16.a.1); CIDH; Corte IDH; TEDH.",
        temporalidad="intermedio",
        vacios="Amparos y hábeas presentados y resueltos (poderes judiciales).",
    ),
    dict(
        n=23, nombre="Libertad de expresión, prensa y protección frente al acoso judicial (SLAPP)",
        definicion="Posibilidad de informar, opinar y criticar al poder sin censura, violencia ni represalias "
                   "legales, incluido el uso abusivo de demandas por difamación (SLAPP: demandas estratégicas "
                   "contra la participación pública).",
        iure="Libertad de prensa y prohibición de censura en la constitución (CCP).",
        facto="Libertad de expresión, censura, hostigamiento a periodistas, autocensura, abuso de leyes de "
              "difamación, arrestos por contenido en línea (V-Dem); RSF.",
        formula="Compuesto: promedio normalizado de v2x_freexp, v2mecenefm, v2meharjrn, v2smdefabu; RSF como "
                "contraste. Indicador SLAPP ideal: casos documentados por millón de habitantes (CASE coalition).",
        favorable="Expresión libre, periodistas seguros, difamación despenalizada o solo civil.",
        desfavorable="Censura, cierre de medios, periodistas asesinados, demandas millonarias contra "
                     "periodistas, cárcel por publicaciones en redes.",
        referencia="PIDCP art. 19; CADH art. 13; Declaración de Principios sobre Libertad de Expresión de la CIDH "
                   "(2000); Directiva (UE) 2024/1069 anti-SLAPP; Recomendación CM/Rec(2024)2 del Consejo de "
                   "Europa.",
        familias="Common Law: protección fuerte en EE. UU. (New York Times v. Sullivan, leyes anti-SLAPP "
                 "estatales); Reino Unido históricamente favorable al demandante por difamación. Civil Law: "
                 "difamación penal aún vigente en muchos países.",
        limitaciones="La escala RSF cambió en 2022 (la serie vieja llega a 2021 y es inversa: más = peor). "
                     "V-Dem es juicio experto.",
        poder="La libertad de prensa es control vertical del poder; su erosión antecede casi siempre a la de "
              "elecciones y tribunales.",
        evolucion="5 años: leyes de medios y de 'desinformación'. 10 años: concentración de medios. Señal "
                  "temprana: hostigamiento y uso de la difamación contra periodistas (v2meharjrn, v2smdefabu).",
        fuentes="V-Dem (incluido el Digital Society Project); RSF (vía OWID); CCP; UNESCO (periodistas "
                "asesinados, ODS 16.10.1); CPJ; CASE (Coalition Against SLAPPs in Europe).",
        temporalidad="adelantado",
        vacios="RSF 2022-2026 con la escala nueva (rsf.org, por habilitar); casos SLAPP (CASE, solo Europa).",
    ),
    dict(
        n=24, nombre="No discriminación, igualdad ante la ley y protección de minorías",
        definicion="Igualdad formal (prohibición de discriminación) y material (todos los grupos gozan de los "
                   "mismos derechos y del mismo acceso a la justicia).",
        iure="Igualdad ante la ley y motivos de discriminación prohibidos (CCP); Mujeres, Empresa y el Derecho; "
             "marco legal contra la violencia hacia las mujeres (ODS 5.1.1).",
        facto="Protección igualitaria, igualdad ante la ley, igualdad entre grupos sociales y de género (V-Dem); "
              "discriminación percibida (ODS 16.b.1); juezas respecto de su peso en la población (ODS 16.7.1).",
        formula="Iure: n.º de motivos protegidos (0-16) normalizado + WBL (0-100). Facto: promedio normalizado "
                "de v2xeg_eqprotec y v2clsocgrp; discriminación percibida (inversa).",
        favorable="Igualdad jurídica plena (WBL ≥ 90), protección igualitaria alta, < 10 % se siente "
                  "discriminado.",
        desfavorable="Leyes que discriminan por género, religión u orientación; minorías sin acceso a la "
                     "justicia.",
        referencia="PIDCP art. 26; CEDAW; Convención Internacional sobre la Eliminación de todas las Formas de "
                   "Discriminación Racial; Convenio 169 de la OIT. WBL 2024: media mundial ≈ 77.",
        familias="Common Law y Civil Law convergen en igualdad formal; la diferencia está en las acciones "
                 "afirmativas y en sistemas plurales con derecho religioso o consuetudinario (familia, "
                 "sucesiones).",
        limitaciones="La igualdad escrita no mide discriminación indirecta; las encuestas de discriminación "
                     "percibida son escasas.",
        poder="La exclusión jurídica de grupos genera conflictividad identitaria y deslegitima al Estado ante "
              "esos grupos.",
        evolucion="5 años: reformas de igualdad de género. 10 años: matrimonio igualitario, leyes "
                  "antidiscriminación. Señal temprana: leyes que restringen derechos de minorías.",
        fuentes="V-Dem; CCP; Banco Mundial (WBL, vía OWID); ONU (ODS 5.1.1, 16.7.1, 16.b.1).",
        temporalidad="estructural",
        vacios="Indicadores de discriminación en el sistema penal (sobrerrepresentación de minorías en cárceles).",
    ),
    dict(
        n=25, nombre="Marco y autoridad de protección de datos personales y privacidad",
        definicion="Existencia de un régimen legal de protección de datos con una autoridad de control "
                   "independiente y límites al acceso estatal a datos personales y a la vigilancia.",
        iure="Derecho a la privacidad en la constitución (CCP); existencia y contenido del marco de protección "
             "de datos en línea (V-Dem, Digital Society Project).",
        facto="Monitoreo gubernamental de redes sociales (V-Dem).",
        formula="Iure: privacidad constitucional + ley de datos + autoridad independiente (0-3). Facto: "
                "v2smgovsmmon y v2smprivcon normalizados; ideal: sanciones aplicadas por la autoridad.",
        favorable="Ley integral tipo RGPD, autoridad independiente con poder sancionatorio, acceso estatal con "
                  "orden judicial, sin vigilancia masiva.",
        desfavorable="Sin ley o con autoridad dependiente; vigilancia masiva de redes; datos de opositores "
                     "usados por el Estado.",
        referencia="RGPD (UE 2016/679); Convenio 108+ del Consejo de Europa (2018); Estándares de Protección de "
                   "Datos de la Red Iberoamericana (2017). Decisiones de adecuación de la Comisión Europea "
                   "(Argentina, Uruguay, Japón, etc.).",
        familias="Modelo europeo (derecho fundamental, autoridad única) vs. modelo sectorial estadounidense "
                 "(leyes por sector y estados, FTC).",
        limitaciones="V-Dem codifica el marco online; no mide la actividad sancionatoria. La existencia de la "
                     "ley no indica enforcement.",
        poder="Los datos son poder: sin límites, el Estado y las grandes plataformas pueden vigilar y "
              "perfilar; la privacidad protege la disidencia.",
        evolucion="5 años: leyes nuevas y autoridades. 10 años: adecuación al RGPD. Señal temprana: leyes de "
                  "retención de datos o acceso sin orden judicial.",
        fuentes="CCP; V-Dem (Digital Society Project); UNCTAD (Data Protection and Privacy Legislation "
                "Worldwide); Consejo de Europa (Convenio 108+); autoridades nacionales.",
        temporalidad="adelantado",
        vacios="Ley de protección de datos y autoridad (UNCTAD Global Cyberlaw Tracker, unctad.org por "
               "habilitar); sanciones aplicadas.",
    ),
    dict(
        n=26, nombre="Regulación de ciberdelitos, evidencia digital y firma electrónica",
        definicion="Existencia de leyes de ciberdelito y de transacciones electrónicas (firma, documento "
                   "electrónico), reglas sobre evidencia digital y cooperación (Convenio de Budapest), y "
                   "capacidad estatal de ciberseguridad.",
        iure="Leyes de ciberdelito y transacciones electrónicas (UNCTAD); ratificación del Convenio de "
             "Budapest.",
        facto="Capacidad gubernamental de ciberseguridad (V-Dem); cortes de internet ordenados por el gobierno "
              "(V-Dem).",
        formula="Iure: ley de ciberdelito + ley de firma/transacciones + Budapest (0-3). Facto: v2smgovcapsec "
                "normalizado; ITU Global Cybersecurity Index (pilar legal).",
        favorable="Marco completo, Budapest ratificado, equipos de respuesta (CSIRT) y fiscalías especializadas.",
        desfavorable="Sin ley de ciberdelito o con tipos penales amplios usados contra la expresión; cortes de "
                     "internet.",
        referencia="Convenio de Budapest (2001) y su Segundo Protocolo (2022); Convención de la ONU contra la "
                   "Ciberdelincuencia (2024); Ley Modelo de la CNUDMI sobre Firmas Electrónicas (2001).",
        familias="Convergencia por tratados; en Common Law la admisibilidad de evidencia digital sigue reglas "
                 "de autenticación; en Civil Law, libre valoración con peritajes.",
        limitaciones="La medición de facto es indirecta (capacidad, no eficacia en casos).",
        poder="Las leyes de ciberdelito con tipos vagos pueden convertirse en herramientas de censura; la "
              "capacidad de ciberseguridad protege infraestructura y elecciones.",
        evolucion="5 años: ratificaciones de Budapest y de la convención ONU. 10 años: fiscalías "
                  "especializadas. Señal temprana: cortes de internet en elecciones o protestas.",
        fuentes="V-Dem; UNCTAD Global Cyberlaw Tracker; Consejo de Europa (Budapest); UIT (Global "
                "Cybersecurity Index, lo toma el hilo de logística si lo usa).",
        temporalidad="adelantado",
        vacios="UNCTAD cyberlaw tracker (unctad.org) y tabla de ratificaciones de Budapest (www.coe.int), por "
               "habilitar.",
    ),
    dict(
        n=27, nombre="Gobernanza regulatoria de tecnologías emergentes y propiedad intelectual",
        definicion="Capacidad del ordenamiento de proteger la propiedad intelectual y de regular tecnologías "
                   "nuevas (inteligencia artificial, plataformas, biotecnología) con reglas claras y "
                   "proporcionadas.",
        iure="Propiedad intelectual en la constitución (CCP).",
        facto="Solicitudes de patente de residentes y no residentes (OMPI vía Banco Mundial); capacidad del "
              "gobierno para regular contenido en línea (V-Dem).",
        formula="Uso del sistema = patentes por millón de habitantes (vista, con población); protección = IPRI "
                "(pilar de PI) o WIPO; gobernanza de IA = existencia de ley o estrategia (OECD.AI).",
        favorable="Protección de PI con tribunales especializados, regulación de IA basada en riesgo y con "
                  "sandboxes, patentamiento de residentes en alza.",
        desfavorable="Piratería tolerada, regulación inexistente o prohibitiva, cambios abruptos de reglas para "
                     "plataformas.",
        referencia="ADPIC/TRIPS (OMC 1994); Ley de IA de la UE (Reglamento 2024/1689); Recomendación de la OCDE "
                   "sobre IA (2019, revisada 2024); Convenio Marco del Consejo de Europa sobre IA (2024).",
        familias="La PI está armonizada por tratados; la regulación de IA diverge: UE basada en riesgo, EE. UU. "
                 "sectorial y por órdenes ejecutivas, China por registro de algoritmos.",
        limitaciones="Las patentes reflejan innovación y tamaño económico más que calidad jurídica: se usan "
                     "como uso efectivo del sistema, no como puntaje normativo directo.",
        poder="La regulación de tecnologías define quién captura el valor (Estado, plataformas, usuarios); la "
              "falta de reglas deja a los ciudadanos sin remedios.",
        evolucion="5 años: leyes de IA. 10 años: tribunales de PI. Señal temprana: regulaciones de emergencia "
                  "sobre plataformas sin consulta.",
        fuentes="CCP; Banco Mundial (OMPI); V-Dem; OECD.AI Policy Observatory; WIPO Global Innovation Index.",
        temporalidad="adelantado",
        vacios="International Property Rights Index; existencia de ley o estrategia de IA (OECD.AI).",
    ),
    dict(
        n=28, nombre="Ratificación, jerarquía y cumplimiento de tratados y fallos internacionales",
        definicion="Grado de integración del país al derecho internacional: qué tratados ratificó, qué jerarquía "
                   "les da su constitución y si cumple las sentencias de tribunales internacionales.",
        iure="Regulación del derecho internacional en la constitución, jerarquía supralegal de los tratados, "
             "remisión al derecho consuetudinario (CCP); aprobación legislativa de tratados (V-Dem).",
        facto="Membresía en el Consejo de Europa y la OEA (alianzas, ya en el proyecto); cumplimiento de fallos "
              "internacionales (sin base abierta).",
        formula="Ratificación = tratados de DD. HH. ratificados / 18 principales (OHCHR). Cumplimiento = "
                "sentencias del TEDH o la Corte IDH cumplidas / dictadas. Jerarquía: 1 supralegal / 0 otra.",
        favorable="Ratificación amplia, tratados con jerarquía supralegal o constitucional, fallos cumplidos.",
        desfavorable="Denuncia de tratados (retiro de la CADH o de la Corte Penal Internacional), fallos "
                     "ignorados.",
        referencia="Convención de Viena sobre el Derecho de los Tratados (1969) arts. 26-27 (pacta sunt "
                   "servanda, no invocar derecho interno); Consejo de Europa, Department for the Execution of "
                   "Judgments (HUDOC-EXEC).",
        familias="Monismo (Países Bajos, gran parte de América Latina con bloque de constitucionalidad) vs. "
                 "dualismo (Reino Unido, países nórdicos, que requieren ley de incorporación).",
        limitaciones="El CCP codifica texto; la jerarquía real depende de la jurisprudencia. Sin espejo abierto "
                     "de ratificaciones en los sitios permitidos.",
        poder="Los tratados funcionan como compromiso externo que limita al poder de turno; el retiro es una "
              "señal de desinstitucionalización.",
        evolucion="5 años: denuncias de tratados. 10 años: reformas que dan jerarquía constitucional (Argentina "
                  "1994). Señal temprana: desacato a medidas provisionales de tribunales internacionales.",
        fuentes="CCP; V-Dem; alianzas del proyecto; OHCHR (ratificaciones); HUDOC-EXEC; Corte IDH (supervisión "
                "de cumplimiento).",
        temporalidad="estructural",
        vacios="Ejecución de sentencias del TEDH (HUDOC-EXEC) y de la Corte IDH (sin base descargable). "
               "Ratificaciones OHCHR sumadas el 2026-12-20.",
    ),
    dict(
        n=29, nombre="Eficacia de la cooperación jurídica internacional, extradición y arbitraje",
        definicion="Capacidad de cooperar con otros Estados en materia judicial (exhortos, asistencia penal, "
                   "extradición) y de respetar el arbitraje internacional de inversiones y comercial.",
        iure="Regulación constitucional de la extradición (CCP).",
        facto="Casos CIADI registrados contra el Estado por año y en 10 años (CIADI); laudos cumplidos y "
              "extradiciones concedidas: sin base abierta.",
        formula="Membresía CIADI y Convención de Nueva York (1/0); casos CIADI como demandado por década; % de "
                "laudos cumplidos; tiempo medio de respuesta a exhortos.",
        favorable="Miembro de CIADI y Nueva York, laudos cumplidos, cooperación penal ágil.",
        desfavorable="Laudos impagos, denuncia del CIADI (Bolivia 2007, Ecuador 2009, Venezuela 2012), "
                     "negativa sistemática a extraditar.",
        referencia="Convención de Nueva York (1958); Convenio CIADI (1965); Convención Interamericana sobre "
                   "Asistencia Mutua en Materia Penal (1992).",
        familias="Common Law: extradición con control judicial fuerte (prima facie). Civil Law: control de "
                 "legalidad y doble incriminación; muchas constituciones prohíben extraditar nacionales.",
        limitaciones="Sin base global abierta en los sitios permitidos.",
        poder="Mide el sometimiento del Estado a compromisos frente a inversores y otros Estados; los laudos "
              "impagos elevan el riesgo jurídico percibido.",
        evolucion="5 años: casos y laudos. 10 años: denuncias o reingresos al CIADI (Ecuador 2021). Señal "
                  "temprana: incumplimiento de laudos firmes.",
        fuentes="CCP; CIADI (icsid.worldbank.org); CNUDMI (estado de la Convención de Nueva York); UNCTAD "
                "Investment Policy Hub.",
        temporalidad="intermedio",
        vacios="Membresía CIADI, Convención de Nueva York (uncitral.un.org y unctad.org rechazan la descarga "
               "desde este entorno) y cumplimiento de laudos. Casos CIADI sumados el 2026-12-20.",
    ),
    dict(
        n=30, nombre="Seguridad jurídica para la resolución alternativa de conflictos (ADR)",
        definicion="Marco legal y práctica del arbitraje, la mediación y la conciliación: reconocimiento de "
                   "acuerdos, ejecución de laudos, independencia de centros y control judicial limitado.",
        iure="Índice de resolución alternativa de disputas (Doing Business, 0-3: arbitraje regulado, "
             "mediación voluntaria, incentivos).",
        facto="(Uso de ADR y tiempo de ejecución de laudos: sin base comparada.)",
        formula="Índice ADR 0-3 normalizado; ideal: adopción de la Ley Modelo CNUDMI de arbitraje (1/0) y "
                "Convención de Singapur sobre mediación (1/0).",
        favorable="Ley de arbitraje basada en la Ley Modelo, Nueva York y Singapur ratificadas, mediación con "
                  "incentivos.",
        desfavorable="Sin ley de arbitraje moderna; anulación frecuente de laudos por tribunales locales.",
        referencia="Ley Modelo de la CNUDMI sobre Arbitraje Comercial Internacional (1985, 2006); Convención de "
                   "Singapur sobre Mediación (2019).",
        familias="Common Law con fuerte tradición arbitral (Londres, Singapur, Nueva York); Civil Law con "
                 "centros consolidados (París, Ginebra) y adopción creciente de la Ley Modelo.",
        limitaciones="El índice DB es binario por componentes y se discontinuó en 2019.",
        poder="El ADR descongestiona tribunales pero puede privatizar la justicia y excluir a quien no puede "
              "pagarla; su seguridad depende del respaldo judicial.",
        evolucion="5 años: leyes de mediación. 10 años: adopción de la Ley Modelo. Señal temprana: anulaciones "
                  "de laudos por motivos de orden público ampliados.",
        fuentes="Doing Business; CNUDMI (estado de los textos); centros de arbitraje.",
        temporalidad="estructural",
        vacios="Adopción de la Ley Modelo y Convención de Singapur (uncitral.un.org, por habilitar).",
    ),
]

MARCO = """
## Marco metodológico

**Unidad y clave.** País-año, clave `iso3` + `anio` (ISO 3166-1 alfa-3), la misma que el resto del proyecto.
Período 2000 en adelante. El texto constitucional (CCP) se codifica por año de vigencia. Año de referencia
recomendado: el último con dato de al menos dos tercios de los países en cada variable (columnas `ultimo_anio`
y `paises_dato_reciente`). Doing Business termina en 2019 (DB2020): se usa como línea de base, nunca como dato
actual.

**De iure, de facto y mixto (siempre separados).** Cada variable lleva su plano:
- *iure*: lo que dice el texto (constitución, ley). Fuente principal: Comparative Constitutions Project (CCP),
  que codifica el texto vigente de cada constitución nacional;
- *facto*: lo que ocurre (estadísticas judiciales y penitenciarias, encuestas, evaluaciones de expertos sobre la
  práctica, como V-Dem);
- *mixto*: evaluaciones que combinan norma y práctica (Doing Business, Freedom House, BTI, WGI).
El puntaje de cada dimensión se calcula y se publica tres veces: de iure, de facto y total. Nunca se reporta un
solo número sin su desglose.

**Tipo de dato.** *normativo* (texto legal 1/0), *experto* (V-Dem: varios expertos por país con modelo de
medición bayesiano; se publica la estimación puntual y el proyecto conserva la incertidumbre en el .RData
original), *caso_estandarizado* (Doing Business: caso hipotético respondido por abogados), *registro*
(estadística administrativa), *encuesta* (hogares o empresas), *indice_compuesto* (IPC, Freedom House, RSF),
*autoevaluacion* (lo informa el propio Estado).

**Normalización a 0-100.** 1) Orientar cada variable con su `sentido` (las de sentido -1 se invierten; las de
sentido 0 no puntúan: describen o se evalúan contra un rango de referencia explícito, p. ej. presos por 100.000
o edad de la constitución); 2) recortar en los percentiles 2,5 y 97,5 del año de referencia (winsorización);
3) min-max a 0-100 contra ese rango mundial. Variables 1/0 del CCP: 1 = 100, 0 = 0. Escalas latentes V-Dem:
se normalizan igual (no se interpretan como porcentajes). Alternativa para sensibilidad: rango percentil.

**Ponderación e índices compuestos.** Base: pesos iguales entre variables de un plano dentro de cada KPI;
puntaje del KPI = 50 % iure + 50 % facto cuando ambos existen (si falta un plano, se usa el otro y se marca).
Puntaje de la dimensión = promedio de sus tres KPI. Las fórmulas compuestas sugeridas en cada ficha son la
versión "experta"; el análisis de sensibilidad compara: (a) pesos iguales, (b) 30 % iure / 70 % facto
(supuesto: la práctica pesa más que la letra), (c) pesos por componentes principales dentro de la dimensión,
(d) excluir percepciones (solo registros y normas). Se informa cuántos puestos cambia cada país.

**Brecha ley-práctica.** Para cada dimensión, brecha = puntaje de iure - puntaje de facto (en puntos de 0-100).
Brecha > 30 = "Constitución de papel" (trasplante formal sin eficacia). Brecha < -30 = práctica mejor que el
texto (democracias antiguas con constituciones lacónicas: Reino Unido, Países Bajos, Nórdicos). La vista
`v_pais_estado_derecho` calcula dos brechas directas (independencia judicial y debido proceso).

**Datos faltantes, opacidad y subregistro.** No se imputan ceros. Se arrastra el último dato hasta 5 años
(10 para Doing Business y CCP, que cambian poco) con marca de antigüedad. Un KPI se calcula si tiene al menos
la mitad de sus variables y al menos una de facto; si no, queda vacío y se informa. La falta de estadísticas
judiciales es en sí un dato: se reporta un "índice de opacidad" = % de variables de facto sin dato en 5 años.
Los registros (homicidios, cárceles) tienen subregistro desigual: se marcan si el país no informa a UNODC.

**Comparación internacional.** Pares = misma familia jurídica (Civil Law de tradición francesa, alemana o
escandinava; Common Law; sistemas mixtos con derecho religioso o consuetudinario) y mismo nivel de desarrollo
institucional (terciles del índice de Estado de derecho WGI). Familia jurídica: clasificación de La Porta y
col. (2008) y JuriGlobe (Universidad de Ottawa), a cargar como tabla de referencia. Se informa la posición
dentro de los pares y en el mundo. No se premia ninguna tradición: los umbrales se expresan en resultados
(tiempo, cumplimiento, garantías), no en instituciones de una familia.

**Causalidad.** Las correlaciones entre países no prueban causalidad. Relaciones causales usadas en el análisis
sistémico, respaldadas por literatura comparada: independencia judicial de facto → cumplimiento de contratos y
derechos de propiedad (Feld y Voigt 2003; Voigt 2016); ataques al poder judicial → caída posterior de la
independencia (Levitsky y Ziblatt 2018; V-Dem Democracy Reports); prisión preventiva excesiva → hacinamiento
(CIDH 2013); impunidad → violencia (UNODC). Las garantías formales escritas predicen poco la práctica (Melton y
Ginsburg 2014): por eso el plano de iure nunca se usa solo.

**Adelantados, rezagados y estructurales.** Adelantados (1-3 años): ataques del gobierno a jueces, purgas,
ampliación de cortes, hostigamiento a periodistas, abuso de la difamación, decretos y emergencias, respeto del
ejecutivo a la constitución, cumplimiento de fallos. Rezagados: duración de procesos, recupero en insolvencia,
homicidios, hacinamiento, IPC. Estructurales: diseño constitucional, edad de la constitución, familia jurídica,
registro de la propiedad.

**Alertas tempranas y banderas rojas (para el tablero).** Una bandera se enciende si:
1. Caída de 1 punto o más en dos años en `independencia_corte_suprema_vdem` o `ausencia_ataques_gobierno_judicial_vdem`.
2. `ausencia_purgas_judiciales_vdem` o `ausencia_ampliacion_cortes_vdem` < -1 (purga o ampliación en curso).
3. Reemplazo o suspensión constitucional (`reemplazos_constitucionales_30a` sube; `es_constitucion_suspendida` = 1).
4. `ejecutivo_respeta_constitucion_vdem` o `cumplimiento_fallos_corte_suprema_vdem` caen 1 punto en dos años.
5. `presos_sin_condena_pct` > 50 o `ocupacion_carcelaria_pct` > 120.
6. `ausencia_hostigamiento_periodistas_vdem` o `ausencia_abuso_difamacion_vdem` caen 1 punto en dos años.
7. Caída de 10 puntos o más en 5 años del percentil WGI de Estado de derecho.
8. Retiro de un tratado de derechos humanos o del CIADI; ingreso a la lista gris del GAFI (cuando haya datos).

**Contradicciones a vigilar (análisis sistémico).**
1. Independencia judicial declarada en la constitución y baja independencia de facto (brecha > 0,5).
2. Garantías penales completas en el texto y más de la mitad de los presos sin condena.
3. Comisión anticorrupción constitucional e IPC < 30 (agencia de papel).
4. Calidad de procesos judiciales alta (≥ 12/18) y ejecución de sentencias lenta (ganar y no cobrar).
5. Ley de protección de datos y monitoreo estatal de redes alto.
6. Celeridad procesal alta y caída de debido proceso (tensión celeridad vs. garantías).
7. Estabilidad constitucional alta y leyes poco predecibles (estabilidad formal, inestabilidad ordinaria).
8. Muchos legitimados para el control de constitucionalidad y bajo cumplimiento de fallos.

**Lo que NO entra.** Siguiendo el pedido, no hay indicadores macroeconómicos ni financieros generales (PIB,
inflación, deuda, déficit, comercio, IED, productividad, competitividad). Las variables de Doing Business que
entran son las jurídicas (procesos, registro, insolvencia, garantías, minoritarios, ADR); patentes solo como uso
del sistema de propiedad intelectual. Apertura de empresas, permisos, impuestos y comercio son del hilo
macroeconómico; permisos de construcción y electricidad, del urbano.

**Fuentes sumadas el 2026-12-20.** World Justice Project Rule of Law Index (índice, 8 factores y 44
subfactores, 143 países, 2013-2026), ratificaciones de los 18 instrumentos de derechos humanos (OHCHR), casos
del CIADI por Estado demandado y Open Budget Survey (128 países, 2006-2025).

**Vacíos que siguen (declarados).** GAFI (el sitio rechaza la descarga) y Basel AML Index (requiere cuenta):
el KPI 20 sigue sin datos. UNCTAD Cyberlaw Tracker y CNUDMI (rechazan la descarga), UNODC (no responde), CEPEJ
(Consejo de Europa), RTI Rating, RSF 2022 en adelante. Cada ficha dice cuál cubriría su vacío.
"""


def _lista(x):
    return ", ".join(str(k) for k in x)


def tabla_variables(cobertura, panel_cols):
    nombre_fuente = {"VDEM": "V-Dem v16", "CCP": "Comparative Constitutions Project v5",
                     "BM": "Banco Mundial", "OWID": "Our World in Data",
                     "WJP": "World Justice Project Rule of Law Index", "OHCHR": "ONU, OHCHR (ratificaciones)",
                     "CIADI": "CIADI (Banco Mundial)", "OBS": "Open Budget Survey (IBP)"}
    filas = []
    for v in VARIABLES_DESCARGA:
        c = cobertura.loc[v["columna"]] if v["columna"] in cobertura.index else None
        fuente = nombre_fuente[v["fuente"]]
        if v["fuente"] == "BM" and v.get("fuente_bm") == 1:
            fuente = "Banco Mundial, Doing Business (archivo)"
        elif v["fuente"] == "BM" and v.get("fuente_bm") == 13:
            fuente = "Banco Mundial, Enterprise Surveys"
        filas.append({
            "kpi": _lista(v["kpi"]), "variable": v["columna"], "origen": "descarga nueva", "fuente": fuente,
            "codigo": v["codigo"], "plano": v["plano"], "unidad": v["unidad"], "sentido": v["sentido"],
            "tipo_dato": v["tipo"], "descripcion": v["descripcion"],
            "paises_con_dato": None if c is None else c.paises_con_dato,
            "primer_anio": None if c is None else c.primer_anio,
            "ultimo_anio": None if c is None else c.ultimo_anio,
            "paises_dato_reciente": None if c is None else c.paises_dato_reciente,
        })
    for col, (kpis, origen) in EXISTENTES.items():
        filas.append({"kpi": _lista(kpis), "variable": col, "origen": f"ya en el proyecto: {origen}",
                      "plano": "facto" if "miembro" not in col else "iure",
                      "descripcion": "" if col in panel_cols or col.startswith(("miembro_", "n_organizaciones"))
                      else "AVISO: no está en el panel"})
    for col, (kpis, unidad, sentido, formula) in DERIVADAS.items():
        filas.append({"kpi": _lista(kpis), "variable": col, "origen": "calculada (vista v_pais_estado_derecho)",
                      "plano": "brecha" if col.startswith("brecha") else "facto",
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
            "A_conceptualizacion": k["definicion"], "B_variables_iure": k["iure"], "B_variables_facto": k["facto"],
            "B_formula_unidades": k["formula"], "C_favorable": k["favorable"], "C_desfavorable": k["desfavorable"],
            "C_referencias_estandares": k["referencia"], "C_familias_juridicas": k["familias"],
            "C_limitaciones": k["limitaciones"], "D_poder_gobernabilidad": k["poder"],
            "E_evolucion_senales": k["evolucion"], "F_fuentes": k["fuentes"], "temporalidad": k["temporalidad"],
            "variables": ", ".join(vars_k.variable), "n_variables": len(vars_k),
            "n_descargadas": int((vars_k.origen == "descarga nueva").sum()),
            "n_iure": int((vars_k.plano == "iure").sum()), "n_facto": int(vars_k.plano.isin(["facto"]).sum()),
            "n_mixto": int((vars_k.plano == "mixto").sum()), "vacios_de_datos": k["vacios"],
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
            "concepto": ["iure", "facto", "mixto", "normativo", "experto", "caso_estandarizado", "registro",
                         "encuesta", "indice_compuesto", "autoevaluacion"],
            "significado": ["lo que dice la norma", "lo que pasa en la práctica", "combina norma y práctica",
                            "texto legal codificado 1/0", "panel de expertos (V-Dem)",
                            "caso hipotético respondido por abogados (Doing Business)",
                            "estadística administrativa", "encuesta de hogares o empresas",
                            "agrega otras fuentes (IPC, Freedom House, RSF)", "lo informa el Estado"]}
        ).to_excel(x, sheet_name="Planos_y_tipos", index=False)
        for hoja in x.sheets.values():
            for col in hoja.columns:
                hoja.column_dimensions[col[0].column_letter].width = min(
                    60, max(10, max(len(str(c.value or "")) for c in col[:40]) * 0.9))
            hoja.freeze_panes = "B2"

    md = ["# Matriz maestra de 30 KPI jurídicos y de Estado de derecho", "",
          "Proyecto *Country Legal & Rule of Law Intelligence*. Archivo generado por "
          "`estado_derecho/extraer_estado_derecho.py` desde `matriz_estado_derecho.py` (no editar a mano).", "",
          f"- {len(kpis)} KPI en {len(DIMENSIONES)} dimensiones; "
          f"{(variables.origen == 'descarga nueva').sum()} variables nuevas descargadas "
          f"({(variables[variables.origen == 'descarga nueva'].plano == 'iure').sum()} de iure, "
          f"{(variables[variables.origen == 'descarga nueva'].plano == 'facto').sum()} de facto, "
          f"{(variables[variables.origen == 'descarga nueva'].plano == 'mixto').sum()} mixtas), "
          f"{variables.origen.str.startswith('ya en').sum()} que el proyecto ya tenía y "
          f"{variables.origen.str.startswith('calculada').sum()} calculadas.",
          "- Detalle por variable (código, plano, tipo de dato, países con dato, primer y último año): "
          "`variables_kpi.csv` y la hoja *Variables* de `matriz_maestra_30_kpi.xlsx`.",
          "- Cómo se actualiza: `python estado_derecho/extraer_estado_derecho.py` (desde `etl/`) baja los datos a "
          "`datos/pais_jur_*_anual.csv` (clave iso3 + anio) y reescribe esta matriz; después "
          "`paso3_dimensiones_nuevas.py` los suma al panel y `modelo_unificado/construir_master.py` a la base "
          "(tablas `hecho_pais_jur_*`, vista `v_pais_estado_derecho` con las calculadas). La rutina mensual lo "
          "hace sola.", "", MARCO.strip(), "",
          "## Resumen de la matriz", "",
          "| KPI | Dimensión | Indicador | Variables (nuevas) | iure / facto / mixto | Temporalidad |",
          "|---|---|---|---|---|---|"]
    for _, r in kpis.iterrows():
        md.append(f"| {r.kpi} | {r.dimension} | {r.nombre} | {r.n_variables} ({r.n_descargadas}) | "
                  f"{r.n_iure} / {r.n_facto} / {r.n_mixto} | {r.temporalidad} |")
    md += ["", "## Fichas por KPI", ""]
    for _, r in kpis.iterrows():
        md += [f"### {r.kpi}. {r.nombre}", f"*{r.dimension}*", "",
               f"- **A. Conceptualización.** {r.A_conceptualizacion}",
               f"- **B. Variables y métricas.** De iure: {r.B_variables_iure} De facto: {r.B_variables_facto} "
               f"Fórmulas y unidades: {r.B_formula_unidades}",
               f"- **C. Interpretación.** Favorable: {r.C_favorable} Desfavorable: {r.C_desfavorable} "
               f"Referencias y estándares: {r.C_referencias_estandares} Familias jurídicas: "
               f"{r.C_familias_juridicas} Limitaciones: {r.C_limitaciones}",
               f"- **D. Poder y gobernabilidad.** {r.D_poder_gobernabilidad}",
               f"- **E. Evolución histórica.** {r.E_evolucion_senales}",
               f"- **F. Fuentes.** {r.F_fuentes}",
               f"- **Temporalidad:** {r.temporalidad}",
               f"- **Variables en la base:** `{'`, `'.join(r.variables.split(', '))}`",
               f"- **Vacíos de datos:** {r.vacios_de_datos}", ""]
    (carpeta / "MATRIZ_MAESTRA_30_KPI.md").write_text("\n".join(md), encoding="utf-8")
    print(f"   -> matriz: {len(kpis)} KPI, {len(variables)} filas de variables "
          f"(MATRIZ_MAESTRA_30_KPI.md, matriz_maestra_30_kpi.csv/.xlsx, variables_kpi.csv)")
