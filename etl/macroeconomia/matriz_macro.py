"""
MATRIZ MAESTRA DE LOS 30 KPI MACROECONÓMICOS (fuente única de verdad del paso macroeconomia/).

De acá salen:
  - VARIABLES_DESCARGA: lo que baja extraer_macroeconomia.py (fuente, código, filtro, columna). Las marcadas
    auxiliar=True se bajan solo para calcular otras y no quedan como columna.
  - CALCULADAS: columnas que calcula el propio extractor (fórmula en palabras; el código está en
    extraer_macroeconomia.calcular()).
  - EXISTENTES: variables que el KPI usa y el proyecto ya tenía (panel paises_anual.csv): no se vuelven a bajar.
  - KPIS: la ficha de cada KPI tal como la pidió la usuaria (qué mide, por qué lo mira un economista,
    umbrales, cruce clave, fuentes de referencia) más las variables de la base y los vacíos.
  - UMBRALES: las reglas del semáforo (saludable / intermedio / alerta) que aplica el extractor al último dato.
  - escribir_matriz(): MATRIZ_MAESTRA_30_KPI_MACRO.md, matriz_maestra_30_kpi_macro.csv,
    variables_kpi_macro.csv y matriz_maestra_30_kpi_macro.xlsx (con la cobertura real de cada variable).

Convención de "sentido": +1 = más es mejor, -1 = más es peor, 0 = depende del rango (lo explica la ficha).
"""

from pathlib import Path

import pandas as pd

DIMENSIONES = {
    1: "Actividad, crecimiento y estructura productiva",
    2: "Estabilidad nominal, política monetaria y sector financiero",
    3: "Sostenibilidad fiscal y deuda soberana",
    4: "Sector externo, comercio y vulnerabilidad cambiaria",
    5: "Mercado laboral, demografía y cohesión social",
    6: "Calidad institucional, gobernanza y riesgos estructurales y geopolíticos",
}
TABLA_DIMENSION = {1: "actividad", 2: "monetario_financiero", 3: "fiscal", 4: "externo", 5: "laboral_social",
                   6: "institucional_riesgo"}


def dimension(kpi):
    return (kpi - 1) // 5 + 1


def _v(kpi, columna, fuente, codigo, unidad, sentido, descripcion, filtro=None, escala=None, auxiliar=False,
       desde=None):
    kpis = kpi if isinstance(kpi, list) else [kpi]
    return {"kpi": kpis, "columna": columna, "fuente": fuente, "codigo": codigo, "unidad": unidad,
            "sentido": sentido, "descripcion": descripcion, "filtro": filtro or {}, "escala": escala,
            "auxiliar": auxiliar, "desde": desde, "tabla": TABLA_DIMENSION[dimension(kpis[0])]}


# Códigos del FMI (api.imf.org, SDMX 2.1): "agencia,flujo/clave"; la clave usa el orden de dimensiones del flujo
WEO = "IMF.RES,WEO/.{}.A"
T = {"sex": "SEX_T"}  # OIT: ambos sexos

# ---------------------------------------------------------------------------
# Variables que se bajan
# ---------------------------------------------------------------------------
VARIABLES_DESCARGA = [
    # --- KPI 1: crecimiento del PIB real per cápita en PPA
    _v(1, "aux_pib_pc_ppa_constante", "BM", "NY.GDP.PCAP.PP.KD", "US$ internacionales de 2021", +1,
       "PIB per cápita PPA a precios constantes (para calcular su variación)", auxiliar=True, desde=1990),
    _v(1, "crecimiento_pib_real_fmi_pct", "FMI", WEO.format("NGDP_RPCH"), "% anual", +1,
       "Crecimiento del PIB real (FMI, World Economic Outlook)"),
    _v(1, "pib_pc_ppa_constante_fmi", "FMI", WEO.format("NGDPRPPPPC"), "US$ internacionales constantes", +1,
       "PIB per cápita en PPA a precios constantes (FMI WEO)"),
    # --- KPI 2: productividad total de los factores
    _v(2, "ptf_nivel_pwt_2021_1", "OWID", "total-factor-productivity:rtfpna", "índice (2021 = 1)", +1,
       "Nivel de la PTF a precios nacionales constantes (Penn World Table 11, vía Our World in Data)"),
    # --- KPI 3: formación bruta de capital fijo
    _v(3, "fbcf_pct_pib", "BM", "NE.GDI.FTOT.ZS", "% del PIB", +1, "Formación bruta de capital fijo"),
    _v(3, "fbcf_privada_pct_pib", "BM", "NE.GDI.FPRV.ZS", "% del PIB", +1,
       "Formación bruta de capital fijo del sector privado"),
    _v(3, "formacion_bruta_capital_fmi_pct_pib", "FMI", WEO.format("NID_NGDP"), "% del PIB", +1,
       "Formación bruta de capital (incluye variación de existencias), FMI WEO"),
    _v(3, "ahorro_nacional_bruto_pct_pib", "FMI", WEO.format("NGSD_NGDP"), "% del PIB", +1,
       "Ahorro nacional bruto (FMI WEO): si es menor que la inversión, la diferencia la financia el exterior"),
    _v(3, "stock_capital_publico_pct_pib", "FMI", "IMF.FAD,ICSD/.CAPSTCK_S13_Q_POGDP_PT.A", "% del PIB", 0,
       "Stock de capital del gobierno general (FMI Investment and Capital Stock Dataset, hasta 2019)"),
    _v(3, "stock_capital_privado_pct_pib", "FMI", "IMF.FAD,ICSD/.CAPSTCK_PS_Q_POGDP_PT.A", "% del PIB", 0,
       "Stock de capital privado (FMI ICSD, hasta 2019)"),
    # --- KPI 4: brecha de producto
    _v(4, "brecha_producto_fmi_pct", "FMI", WEO.format("NGAP_NPGDP"), "% del PIB potencial", 0,
       "Brecha de producto estimada por el FMI (WEO; solo ~30 economías, sobre todo avanzadas)"),
    _v(4, "aux_pib_real_constante", "BM", "NY.GDP.MKTP.KD", "US$ constantes de 2015", +1,
       "PIB real (para estimar la brecha con filtro Hodrick-Prescott)", auxiliar=True, desde=1960),
    # --- KPI 5: complejidad y adopción tecnológica
    _v(5, "manufactura_pct_pib", "BM", "NV.IND.MANF.ZS", "% del PIB", +1, "Valor agregado de la industria manufacturera"),
    _v(5, "exportaciones_alta_tecnologia_pct_manuf", "BM", "TX.VAL.TECH.MF.ZS", "% de las exportaciones de manufacturas",
       +1, "Exportaciones de alta tecnología"),
    _v([5, 17], "diversificacion_exportaciones_theil", "FMI", "IMF.RES,ED/.TOTAL_THEIL_IX.A", "índice de Theil", -1,
       "Concentración de la canasta exportadora por producto (Theil total; más alto = más concentrada). FMI, hasta 2014"),
    _v([5, 17], "theil_margen_extensivo", "FMI", "IMF.RES,ED/.BETWEEN_THEIL_IX.A", "índice de Theil", -1,
       "Theil entre productos: cuántos productos se exportan (margen extensivo)"),
    _v([5, 17], "theil_margen_intensivo", "FMI", "IMF.RES,ED/.WITHIN_THEIL_IX.A", "índice de Theil", -1,
       "Theil dentro de los productos exportados: cuán parejos son sus montos (margen intensivo)"),
    # --- KPI 6: inflación
    _v(6, "inflacion_ipc_pct", "BM", "FP.CPI.TOTL.ZG", "% anual", 0, "Inflación de precios al consumidor (Banco Mundial)"),
    _v(6, "inflacion_ipc_fmi_pct", "FMI", WEO.format("PCPIPCH"), "% anual (promedio del año)", 0,
       "Inflación promedio del año (FMI WEO; incluye Argentina y otros países que el Banco Mundial no publica)"),
    _v(6, "aux_ipc_subyacente_mensual", "OCDE",
       "OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,1.0/.M.N.CPI.IX._TXCP01_NRG.N._Z", "índice", 0,
       "IPC sin alimentos ni energía, mensual (OCDE, países OCDE y G20)", auxiliar=True),
    _v([6, 24], "aux_ipc_indice", "BM", "FP.CPI.TOTL", "índice 2010 = 100", 0, "IPC (para deflactar salarios)",
       auxiliar=True, desde=1995),
    # --- KPI 7: tasa real ex ante
    _v(7, "tasa_politica_monetaria_pct", "FMI", "IMF.STA,MFS_IR/.MFS166_RT_PT_A_PT.A", "% anual", 0,
       "Tasa de política monetaria (FMI, Monetary and Financial Statistics; promedio anual)"),
    _v(7, "tasa_interes_real_bm_pct", "BM", "FR.INR.RINR", "% anual", 0,
       "Tasa de interés real ex post (tasa activa deflactada por el deflactor del PIB)"),
    _v(7, "tasa_activa_pct", "BM", "FR.INR.LEND", "% anual", 0, "Tasa de interés activa bancaria"),
    # --- KPI 9: brecha de crédito
    _v(9, "credito_privado_pct_pib", "BM", "FS.AST.PRVT.GD.ZS", "% del PIB", 0,
       "Crédito interno al sector privado", desde=1960),
    # --- KPI 10: cartera irregular y capital bancario
    _v(10, "npl_bruto_pct", "BM", "FB.AST.NPER.ZS", "% de los préstamos", -1,
       "Préstamos bancarios en mora sobre préstamos brutos (FMI FSI vía Banco Mundial)"),
    _v(10, "capital_sobre_activos_bancos_pct", "BM", "FB.BNK.CAPA.ZS", "% de los activos", +1,
       "Capital y reservas de los bancos sobre activos totales"),
    _v(10, "aux_fsi_npl", "FMI", "IMF.STA,FSIBSIS/.S12CFSI.NPF4_XDC.A", "moneda local", -1,
       "Préstamos en mora, entidades de depósito (FMI FSI)", auxiliar=True),
    _v(10, "aux_fsi_previsiones_especificas", "FMI", "IMF.STA,FSIBSIS/.S12CFSI.SP_A_XDC.A", "moneda local", +1,
       "Previsiones específicas, entidades de depósito", auxiliar=True),
    _v(10, "aux_fsi_tier1", "FMI", "IMF.STA,FSIBSIS/.S12CFSI.T1KXCSD_XDC.A", "moneda local", +1,
       "Capital Tier 1 neto de deducciones", auxiliar=True),
    _v(10, "aux_fsi_capital_regulatorio", "FMI", "IMF.STA,FSIBSIS/.S12CFSI.TREGK_XDC.A", "moneda local", +1,
       "Capital regulatorio total", auxiliar=True),
    _v(10, "aux_fsi_activos_ponderados", "FMI", "IMF.STA,FSIBSIS/.S12CFSI.RWA_XDC.A", "moneda local", 0,
       "Activos ponderados por riesgo", auxiliar=True),
    # --- KPI 11-14: deuda y resultado fiscal del gobierno general (FMI)
    _v(11, "deuda_bruta_gg_pct_pib", "FMI", WEO.format("GGXWDG_NGDP"), "% del PIB", -1,
       "Deuda bruta del gobierno general (FMI WEO)"),
    _v(11, "deuda_neta_gg_pct_pib", "FMI", WEO.format("GGXWDN_NGDP"), "% del PIB", -1,
       "Deuda neta del gobierno general: bruta menos activos financieros líquidos (FMI WEO; ~90 países)"),
    _v([12, 14], "balance_fiscal_gg_pct_pib", "FMI", WEO.format("GGXCNL_NGDP"), "% del PIB", +1,
       "Resultado fiscal total (préstamo neto +/endeudamiento neto -) del gobierno general"),
    _v(12, "balance_primario_gg_pct_pib", "FMI", WEO.format("GGXONLB_NGDP"), "% del PIB", +1,
       "Resultado primario (sin intereses) del gobierno general"),
    _v(12, "balance_estructural_gg_pct_pib_potencial", "FMI", WEO.format("GGSB_NPGDP"), "% del PIB potencial", +1,
       "Resultado estructural (ajustado por el ciclo y por partidas extraordinarias) del gobierno general"),
    _v(12, "balance_primario_ciclico_ajustado_pct_pib_potencial", "FMI", "IMF.FAD,FM/.CAPB_S13_POPGDP_PT.A",
       "% del PIB potencial", +1, "Resultado primario ajustado por el ciclo (FMI Fiscal Monitor)"),
    _v(15, "ingresos_gg_pct_pib", "FMI", WEO.format("GGR_NGDP"), "% del PIB", 0, "Ingresos del gobierno general"),
    _v(15, "gasto_gg_pct_pib", "FMI", WEO.format("GGX_NGDP"), "% del PIB", 0, "Gasto del gobierno general"),
    _v(13, "aux_pib_nominal_moneda_local", "FMI", WEO.format("NGDP"), "moneda local", 0,
       "PIB nominal (para el crecimiento nominal y la tasa efectiva)", auxiliar=True),
    _v(14, "aux_amortizacion_deuda_ext_publica_usd", "BM_IDS", "DT.AMT.DPPG.CD", "US$", -1,
       "Amortizaciones de deuda externa pública y con garantía pública (IDS)", auxiliar=True),
    _v(14, "aux_pib_usd", "BM", "NY.GDP.MKTP.CD", "US$", 0, "PIB en dólares corrientes", auxiliar=True),
    _v(14, "vencimiento_promedio_nueva_deuda_externa_anios", "BM_IDS", "DT.MAT.DPPG", "años", +1,
       "Vencimiento promedio de los nuevos compromisos de deuda externa pública (IDS; solo países que informan al BM)"),
    # --- KPI 15: rigidez del gasto
    _v(15, "remuneraciones_pct_gasto", "BM", "GC.XPN.COMP.ZS", "% del gasto", -1,
       "Remuneración de empleados del gobierno central"),
    _v(15, "subsidios_transferencias_pct_gasto", "BM", "GC.XPN.TRFT.ZS", "% del gasto", -1,
       "Subsidios y otras transferencias (incluye prestaciones sociales y jubilaciones) del gobierno central"),
    _v(15, "intereses_pct_gasto", "BM", "GC.XPN.INTP.ZS", "% del gasto", -1, "Intereses del gobierno central"),
    # --- KPI 16: cuenta corriente y su financiamiento
    _v(16, "cuenta_corriente_pct_pib", "BM", "BN.CAB.XOKA.GD.ZS", "% del PIB", 0, "Saldo de la cuenta corriente"),
    _v(16, "ied_entrada_neta_pct_pib", "BM", "BX.KLT.DINV.WD.GD.ZS", "% del PIB", +1,
       "Inversión extranjera directa, entradas netas (pasivos)"),
    _v(16, "aux_ied_neta_usd", "BM", "BN.KLT.DINV.CD", "US$", 0,
       "Inversión directa neta de la balanza de pagos (activos menos pasivos)", auxiliar=True),
    _v(16, "aux_cartera_neta_usd", "BM", "BN.KLT.PTXL.CD", "US$", 0,
       "Inversión de cartera neta de la balanza de pagos (activos menos pasivos)", auxiliar=True),
    # --- KPI 17: concentración y términos de intercambio
    _v(17, "aux_exportaciones_por_socio", "FMI", "IMF.STA,IMTS/.XG_FOB_USD..A", "US$", 0,
       "Exportaciones de bienes por país de destino (FMI IMTS)", auxiliar=True),
    _v([17, 30], "aux_importaciones_por_socio", "FMI", "IMF.STA,IMTS/.MG_CIF_USD..A", "US$", 0,
       "Importaciones de bienes por país de origen (FMI IMTS)", auxiliar=True),
    _v(17, "terminos_intercambio_indice_2015", "BM", "TT.PRI.MRCH.XD.WD", "índice 2015 = 100", +1,
       "Términos de intercambio netos de mercancías", desde=1999),
    _v(17, "precio_neto_commodities_indice", "FMI", "IMF.RES,CTOT/.CEMPI_CTOTXM_GDP.H_RW_IX.A",
       "índice (junio 2012 = 100)", +1,
       "Precio de las exportaciones netas de commodities ponderado por su peso en el PIB (FMI CTOT, serie histórica anual con ponderaciones móviles)"),
    # --- KPI 18: reservas y deuda de corto plazo
    _v(18, "deuda_corto_plazo_pct_reservas", "BM", "DT.DOD.DSTC.IR.ZS", "% de las reservas", -1,
       "Deuda externa de corto plazo sobre reservas (IDS; solo países que informan al BM)"),
    # --- KPI 19: tipo de cambio real
    _v(19, "tcre_indice_2010", "FMI", "IMF.STA,EER/.REER_IX_RY2010_ACW_RCPI.A", "índice 2010 = 100", 0,
       "Tipo de cambio real efectivo (FMI; suba = apreciación real)", desde=1990),
    # --- KPI 20: posición de inversión internacional
    _v(20, "aux_iip_activos_usd", "FMI", "IMF.STA,IIP/.A_P.IIP.USD.A", "US$", 0,
       "Activos externos totales (FMI IIP)", auxiliar=True),
    _v(20, "aux_iip_pasivos_usd", "FMI", "IMF.STA,IIP/.L_P.IIP.USD.A", "US$", 0,
       "Pasivos externos totales (FMI IIP)", auxiliar=True),
    _v(20, "aux_iip_pasivos_ied_usd", "FMI", "IMF.STA,IIP/.L_P.D.USD.A", "US$", 0,
       "Pasivos de inversión directa (FMI IIP)", auxiliar=True),
    # --- KPI 21: informalidad y subempleo
    _v(21, "informalidad_pct", "OIT", "SDG_0831_SEX_ECO_RT_A", "% del empleo", -1,
       "Empleo informal sobre el empleo total (ODS 8.3.1, encuestas de hogares)",
       {"sex": "SEX_T", "classif1": "ECO_AGGREGATE_TOTAL"}),
    _v(21, "subempleo_horario_pct", "OIT", "EMP_XTRU_SEX_RT_A", "% del empleo", -1,
       "Subempleo por insuficiencia de horas (quieren y pueden trabajar más horas)", T),
    _v(21, "tasa_subutilizacion_lu2_pct", "OIT", "LUU_XLU2_SEX_RT_A", "% de la fuerza de trabajo ampliada", -1,
       "LU2: desempleo más subempleo por horas", T),
    _v(21, "desempleo_pct", "BM", "SL.UEM.TOTL.ZS", "% de la fuerza de trabajo", -1,
       "Desempleo total (estimación modelada de la OIT)"),
    # --- KPI 23: desigualdad después de impuestos y transferencias
    _v(23, "gini_disponible_ocde", "OCDE", "OECD.WISE.INE,DSD_WISE_IDD@DF_IDD,1.0/..INC_DISP_GINI.......",
       "0-1", -1, "Gini del ingreso disponible (después de impuestos y transferencias), OCDE IDD",
       {"AGE": "_T", "METHODOLOGY": "METH2012", "DEFINITION": "D_CUR"}),
    _v(23, "gini_mercado_ocde", "OCDE", "OECD.WISE.INE,DSD_WISE_IDD@DF_IDD,1.0/..INC_MRKT_GINI.......",
       "0-1", -1, "Gini del ingreso de mercado (antes de impuestos y transferencias), OCDE IDD",
       {"AGE": "_T", "METHODOLOGY": "METH2012", "DEFINITION": "D_CUR"}),
    _v(23, "palma_ocde", "OCDE", "OECD.WISE.INE,DSD_WISE_IDD@DF_IDD,1.0/..PAL_INC_DISP.......", "cociente", -1,
       "Ratio de Palma del ingreso disponible (10 % más rico / 40 % más pobre), OCDE IDD",
       {"AGE": "_T", "METHODOLOGY": "METH2012", "DEFINITION": "D_CUR"}),
    # --- KPI 24: salario real y vivienda
    _v(24, "participacion_salarial_pib_pct", "OIT", "SDG_1041_NOC_RT_A", "% del PIB", 0,
       "Participación del ingreso laboral en el PIB (ODS 10.4.1)"),
    _v(24, "precio_vivienda_ingreso_indice_2015", "OCDE",
       "OECD.ECO.MPD,DSD_AN_HOUSE_PRICES@DF_HOUSE_PRICES,1.0/.A.HPI_YDH.", "índice 2015 = 100", -1,
       "Precio de la vivienda sobre ingreso disponible por habitante (OCDE)"),
    _v(24, "precio_real_vivienda_indice_2015", "OCDE",
       "OECD.ECO.MPD,DSD_AN_HOUSE_PRICES@DF_HOUSE_PRICES,1.0/.A.RHP.", "índice 2015 = 100", 0,
       "Precio real de la vivienda (deflactado por el consumo privado), OCDE"),
    # --- KPI 25: capital humano
    _v(25, "indice_capital_humano", "BM", "HD.HCI.OVRL", "0-1", +1, "Índice de Capital Humano del Banco Mundial"),
    _v(25, "anios_escolaridad_ajustados_aprendizaje", "BM", "HD.HCI.LAYS", "años", +1,
       "Años de escolaridad ajustados por aprendizaje"),
    _v(25, "pisa_matematica", "BM", "LO.PISA.MAT", "puntos", +1, "PISA, puntaje medio en matemática (hasta 2018)"),
    _v(25, "pisa_lectura", "BM", "LO.PISA.REA", "puntos", +1, "PISA, puntaje medio en lectura (hasta 2018)"),
    _v(25, "pisa_ciencias", "BM", "LO.PISA.SCI", "puntos", +1, "PISA, puntaje medio en ciencias (hasta 2018)"),
    # --- KPI 27: banco central
    _v(27, "bc_independencia_rendicion_indice_2007", "FMI", "IMF.RES,MPFT/.IA.IX.A", "índice 2007 = 100", +1,
       "Independencia y rendición de cuentas del banco central (FMI Monetary Policy Frameworks Toolkit, 2007-2018). "
       "La API publica la evolución de cada país con 2007 = 100: sirve para ver reformas o retrocesos del propio país, "
       "no para comparar niveles entre países"),
    _v(27, "bc_marco_politica_monetaria_indice_2007", "FMI", "IMF.RES,MPFT/.IAPOC.IX.A", "índice 2007 = 100", +1,
       "Marco de política monetaria completo (independencia, estrategia y comunicación), FMI MPFT, 2007 = 100"),
    # --- KPI 28: eficiencia regulatoria (Doing Business, archivado en 2021)
    _v(28, "facilidad_negocios_puntaje_db", "BM_DB", "IC.BUS.EASE.DFRN.XQ.DB1719", "0-100", +1,
       "Doing Business: puntaje global de facilidad para hacer negocios (metodología 2017-2020)"),
    _v(28, "apertura_empresa_dias", "BM_DB", "IC.REG.DURS.MA.DY", "días", -1, "Doing Business: días para abrir una empresa"),
    _v(28, "apertura_empresa_procedimientos", "BM_DB", "IC.REG.PROC.MA.NO", "trámites", -1,
       "Doing Business: trámites para abrir una empresa"),
    _v(28, "permisos_construccion_dias", "BM_DB", "IC.CNST.PRMT.TM.DY", "días", -1,
       "Doing Business: días para obtener un permiso de construcción"),
    _v(28, "pago_impuestos_horas_anio", "BM_DB", "PAY.TAX.TM", "horas por año", -1,
       "Doing Business: horas por año para cumplir con los impuestos"),
    _v(28, "pagos_impuestos_por_anio", "BM_DB", "PAY.TAX.PYMT.FREQ.NO", "pagos por año", -1,
       "Doing Business: cantidad de pagos de impuestos por año"),
    _v(28, "carga_tributaria_total_pct_ganancias", "BM_DB", "PAY.TAX.TOT.TAX.RT.ZS", "% de las ganancias", -1,
       "Doing Business: carga tributaria y contribuciones totales de una empresa tipo"),
    # --- KPI 29: malestar social
    _v(29, "indice_malestar_social_rsui", "FMI", "IMF.WHD,RSUI/.HEADLINE.M", "índice (promedio anual)", -1,
       "Reported Social Unrest Index del FMI (menciones de protestas en la prensa; promedio de los 12 meses)"),
    _v(29, "eventos_malestar_social_rsui", "FMI", "IMF.WHD,RSUI/.EVENT.M", "meses con evento mayor", -1,
       "Meses del año con un evento mayor de malestar social según el RSUI"),
    # --- KPI 30: exposición geopolítica, energética y climática
    _v(30, "importaciones_netas_energia_pct_uso", "BM", "EG.IMP.CONS.ZS", "% del uso de energía", -1,
       "Importaciones netas de energía (negativo = exportador neto)"),
    _v(30, "importaciones_combustibles_pct_mercancias", "BM", "TM.VAL.FUEL.ZS.UN", "% de las importaciones", -1,
       "Importaciones de combustibles"),
    _v(30, "importaciones_alimentos_pct_mercancias", "BM", "TM.VAL.FOOD.ZS.UN", "% de las importaciones", -1,
       "Importaciones de alimentos"),
    _v(30, "nd_gain_fmi_indice", "FMI", "IMF.STA,NDGAIN/.NDGAIN_IX.A", "0-100", +1,
       "Índice ND-GAIN adaptado por el FMI (más alto = menos vulnerable y más preparado)"),
    _v(30, "nd_gain_vulnerabilidad", "FMI", "IMF.STA,NDGAIN/.VSV_NUM.A", "0-1", -1,
       "ND-GAIN (FMI): puntaje de vulnerabilidad climática"),
    _v(30, "nd_gain_preparacion", "FMI", "IMF.STA,NDGAIN/.RS_NUM.A", "0-1", +1,
       "ND-GAIN (FMI): puntaje de preparación (económica, de gobernanza y social)"),
]

# ---------------------------------------------------------------------------
# Variables que calcula el extractor (tabla = la de su primer KPI)
# ---------------------------------------------------------------------------
def _c(kpi, columna, unidad, sentido, formula):
    kpis = kpi if isinstance(kpi, list) else [kpi]
    return {"kpi": kpis, "columna": columna, "unidad": unidad, "sentido": sentido, "descripcion": formula,
            "tabla": TABLA_DIMENSION[dimension(kpis[0])]}


CALCULADAS = [
    _c(1, "crecimiento_pib_pc_ppa_pct", "% anual", +1,
       "Variación anual del PIB per cápita PPA a precios constantes (Banco Mundial NY.GDP.PCAP.PP.KD)"),
    _c(1, "crecimiento_pib_pc_ppa_prom5_pct", "% anual", +1, "Promedio de las 5 últimas variaciones (t-4 a t)"),
    _c(1, "es_contraccion_pc_dos_anios", "1/0", -1, "1 si el PIB per cápita PPA cayó en t y en t-1"),
    _c(2, "crecimiento_ptf_pct", "% anual", +1, "Variación anual del nivel de PTF de la Penn World Table"),
    _c(2, "crecimiento_ptf_prom5_pct", "% anual", +1, "Promedio de las 5 últimas variaciones de la PTF"),
    _c(4, "brecha_producto_hp_pct", "% del PIB tendencial", 0,
       "100 × (ln PIB − ln tendencia), tendencia por filtro Hodrick-Prescott (λ = 100, datos anuales 1960 en "
       "adelante). Aproximación estadística para los países sin estimación del FMI; los últimos años tienen sesgo "
       "de punta (la tendencia se corrige cuando llegan datos nuevos)"),
    _c(6, "inflacion_subyacente_pct", "% anual", 0,
       "Variación del promedio anual del IPC sin alimentos ni energía (OCDE) respecto del año anterior"),
    _c(6, "inflacion_subyacente_trim_anualizada_pct", "% anual", 0,
       "Último trimestre del año contra el anterior, anualizado: ((prom. oct-dic / prom. jul-sep)^4 − 1) × 100. "
       "Es el 'momentum' de cierre de año; la serie mensual no está desestacionalizada"),
    _c(7, "tasa_interes_real_ex_ante_pct", "% anual", 0,
       "Fisher: ((1 + tasa de política) / (1 + inflación esperada) − 1) × 100. Inflación esperada = la inflación "
       "del año siguiente según el FMI WEO (dato observado para años pasados, proyección para el último)"),
    _c(9, "brecha_credito_pib_pp", "puntos del PIB", 0,
       "Crédito privado/PIB menos su tendencia por filtro HP de una sola cola (solo datos hasta t), λ = 1.562,5 "
       "(equivalente anual del λ = 400.000 trimestral del BIS); requiere 10 años previos"),
    _c(10, "npl_neto_previsiones_pct_tier1", "% del capital Tier 1", -1,
       "(Préstamos en mora − previsiones específicas) / capital Tier 1 × 100, entidades de depósito (FMI FSI)"),
    _c(10, "npl_bruto_fsi_pct_capital_regulatorio", "% del capital regulatorio", -1,
       "Préstamos en mora / capital regulatorio × 100 (FMI FSI), para países sin Tier 1 informado"),
    _c(10, "capital_regulatorio_pct_apr", "% de los activos ponderados por riesgo", +1,
       "Capital regulatorio / activos ponderados por riesgo × 100 (FMI FSI)"),
    _c(12, "intereses_gg_pct_pib", "% del PIB", -1,
       "Resultado primario − resultado total del gobierno general (FMI WEO) = intereses netos pagados"),
    _c(12, "balance_primario_estructural_pct_pib_potencial", "% del PIB potencial", +1,
       "Resultado primario ajustado por el ciclo del Fiscal Monitor; si falta, resultado estructural + intereses netos"),
    _c(13, "crecimiento_pib_nominal_pct", "% anual", 0, "Variación del PIB nominal en moneda local (FMI WEO)"),
    _c(13, "tasa_interes_efectiva_deuda_pct", "% anual", -1,
       "Intereses del año / deuda bruta del año anterior (ambos en moneda local, FMI WEO) × 100"),
    _c(13, "diferencial_r_menos_g_pp", "puntos porcentuales", -1,
       "((1 + r) / (1 + g) − 1) × 100, con r = tasa efectiva nominal y g = crecimiento nominal: es el mismo "
       "diferencial que en términos reales"),
    _c(13, "superavit_primario_estabilizador_pct_pib", "% del PIB", 0,
       "Superávit primario que deja la deuda/PIB constante: (r − g)/(1 + g) × deuda/PIB del año anterior"),
    _c(13, "brecha_superavit_estabilizador_pp", "puntos del PIB", +1,
       "Resultado primario observado − superávit estabilizador (negativo = la deuda/PIB sube)"),
    _c(14, "amortizacion_deuda_externa_publica_pct_pib", "% del PIB", -1,
       "Amortizaciones de deuda externa pública y garantizada (IDS) / PIB en dólares"),
    _c(14, "necesidades_financiamiento_aprox_pct_pib", "% del PIB", -1,
       "Cota inferior de las necesidades brutas de financiamiento: déficit fiscal total (FMI) + amortizaciones de "
       "deuda externa pública (IDS). No incluye vencimientos de deuda interna: subestima el GFN del FMI"),
    _c(15, "gasto_rigido_aprox_pct_gasto", "% del gasto", -1,
       "Remuneraciones + subsidios y transferencias + intereses del gobierno central (aproximación al gasto "
       "inflexible: no distingue lo indexado por ley de lo discrecional)"),
    _c(15, "intereses_gg_pct_ingresos_gg", "% de los ingresos", -1,
       "Intereses netos del gobierno general / ingresos del gobierno general × 100 (FMI WEO)"),
    _c(16, "ied_neta_pct_pib", "% del PIB", +1,
       "Inversión directa neta recibida (pasivos − activos) / PIB, desde la balanza de pagos (signo invertido del BM)"),
    _c(16, "cartera_neta_pct_pib", "% del PIB", 0,
       "Inversión de cartera neta recibida (pasivos − activos) / PIB"),
    _c(16, "balance_basico_pct_pib", "% del PIB", +1, "Cuenta corriente + inversión directa neta recibida"),
    _c(17, "hhi_exportaciones_socios", "0-1", -1,
       "Herfindahl-Hirschman de las exportaciones de bienes por país de destino (FMI IMTS): Σ participación²"),
    _c(17, "principal_destino_exportaciones_pct", "% de las exportaciones", -1, "Peso del primer destino"),
    _c(17, "variacion_terminos_intercambio_pct", "% anual", +1, "Variación anual de los términos de intercambio"),
    _c(18, "ratio_guidotti_greenspan", "veces", +1,
       "Reservas / deuda externa de corto plazo = 100 / (deuda de corto plazo en % de las reservas). Usa reservas "
       "brutas y deuda de corto plazo por plazo original: no descuenta swaps ni encajes"),
    _c(19, "desalineacion_tcre_10a_pct", "%", 0,
       "Desvío del tipo de cambio real efectivo respecto de su promedio de los 10 años anteriores "
       "(positivo = apreciado)"),
    _c(20, "piin_pct_pib", "% del PIB", +1, "(Activos externos − pasivos externos) / PIB en dólares (FMI IIP)"),
    _c(20, "activos_externos_pct_pib", "% del PIB", 0, "Activos externos / PIB"),
    _c(20, "pasivos_externos_pct_pib", "% del PIB", 0, "Pasivos externos / PIB"),
    _c(20, "pasivos_ied_pct_pasivos_externos", "% de los pasivos", +1,
       "Inversión directa / pasivos externos totales (más alto = pasivos menos volátiles)"),
    _c(23, "reduccion_gini_redistribucion_pct", "%", +1,
       "(Gini de mercado − Gini disponible) / Gini de mercado × 100 (OCDE): efecto redistributivo del Estado"),
    _c(24, "variacion_salario_real_pct", "% anual", +1,
       "Variación del salario medio mensual en moneda local (panel, OIT) deflactado por el IPC"),
    _c(24, "variacion_salario_real_2a_pct", "% en dos años", +1, "Variación acumulada del salario real en t-1 y t"),
    _c(26, "estado_derecho_percentil", "percentil 0-100", +1,
       "Percentil del país en el estimador WGI de Estado de derecho de ese año (calculado sobre el panel)"),
    _c(26, "cambio_estado_derecho_percentil_5a", "puntos", +1, "Cambio del percentil en 5 años"),
    _c(28, "calidad_regulatoria_percentil", "percentil 0-100", +1,
       "Percentil del país en el estimador WGI de calidad regulatoria de ese año"),
    _c(29, "estabilidad_politica_percentil", "percentil 0-100", +1,
       "Percentil del país en el estimador WGI de estabilidad política y ausencia de violencia de ese año"),
    _c(30, "hhi_importaciones_socios", "0-1", -1, "Herfindahl-Hirschman de las importaciones por país de origen"),
    _c(30, "principal_proveedor_importaciones_pct", "% de las importaciones", -1, "Peso del primer proveedor"),
    _c(30, "indice_exposicion_geoeconomica", "0-100", -1,
       "40 % dependencia energética (importaciones netas de energía, recortadas a 0-100) + 30 % concentración de "
       "proveedores (peso del primer proveedor) + 30 % vulnerabilidad climática ND-GAIN × 100. Solo si están los tres"),
]

# Variables del proyecto que estos KPI usan (columna del panel -> descripción); no se bajan de nuevo
EXISTENTES = {
    "pib_pc_ppp": (1, "PIB per cápita PPA constante (paso 1)"),
    "crecimiento_pib_pc_pct": (1, "Crecimiento del PIB per cápita en moneda local constante (datos_demograficos)"),
    "crecimiento_pib_pct": (4, "Crecimiento del PIB real (datos_demograficos)"),
    "gasto_en_i_d_pct_pib": (5, "Gasto en I+D (fuentes_nuevas)"),
    "usuarios_internet_pct": (5, "Usuarios de internet (fuentes_nuevas)"),
    "banda_ancha_fija_x100": (5, "Suscripciones de banda ancha fija (fuentes_nuevas)"),
    "deuda_gobierno_central_pct_pib": (11, "Deuda del gobierno central, Banco Mundial (fuentes_nuevas)"),
    "intereses_pct_ingresos_fiscales": (15, "Intereses sobre ingresos del gobierno central (fuentes_nuevas)"),
    "spread_embi_pb": (14, "Riesgo país EMBI (fuentes_nuevas, BCRP)"),
    "deuda_externa_corto_plazo_pct": (14, "Deuda externa de corto plazo, % de la total (fuentes_nuevas)"),
    "reservas_internacionales_usd": (18, "Reservas internacionales (fuentes_nuevas)"),
    "reservas_internacionales_meses_importacion": (18, "Reservas en meses de importaciones (fuentes_nuevas)"),
    "dependencia_total_pct": (22, "Razón de dependencia total (demografia_poblacional)"),
    "dependencia_mayores_pct": (22, "Razón de dependencia de mayores (demografia_poblacional)"),
    "fecundidad_hijos_por_mujer": (22, "Tasa global de fecundidad (datos_demograficos)"),
    "es_ventana_demografica": (22, "Bono demográfico abierto (demografia_poblacional)"),
    "gini": (23, "Gini del Banco Mundial (encuestas; ingreso o consumo, paso 2)"),
    "ratio_palma": (23, "Ratio de Palma del Banco Mundial (paso 2)"),
    "salario_promedio_mensual_lcu": (24, "Salario medio mensual en moneda local (OIT, paso 2)"),
    "salario_promedio_mensual_ppa": (24, "Salario medio mensual en PPA (OIT, paso 2)"),
    "dieta_saludable_ppa_dia": (24, "Costo de la dieta saludable (sustituto de la canasta básica, paso 2)"),
    "indice_estado_derecho": (26, "WGI Estado de derecho, estimador (fuentes_nuevas)"),
    "indice_estado_derecho_0_100": (26, "WGI Estado de derecho, puntaje 0-100 de la edición 2025 (fuentes_nuevas)"),
    "indice_estado_derecho_vdem_0_1": (26, "V-Dem Estado de derecho (fuentes_nuevas)"),
    "restricciones_judiciales_ejecutivo_0_1": (26, "V-Dem límites judiciales al Ejecutivo (fuentes_nuevas)"),
    "calidad_regulatoria": (28, "WGI calidad regulatoria, estimador (fuentes_nuevas)"),
    "estabilidad_politica_ausencia_violencia": (29, "WGI estabilidad política, estimador (fuentes_nuevas)"),
    "veto_players_count": (29, "Actores con veto (BID DPI, fuentes_nuevas)"),
    "n_conflictos_intraestatales": (29, "Conflictos armados internos (UCDP, datos_demograficos)"),
    "emisiones_co2_per_capita_tco2e": (30, "Emisiones de CO2 por habitante (fuentes_nuevas)"),
}

# ---------------------------------------------------------------------------
# Fichas de los 30 KPI (texto de la usuaria, condensado)
# ---------------------------------------------------------------------------
def _k(n, nombre, mide, por_que, umbral, cruce, fuentes_ref, vacios=""):
    return {"kpi": n, "nombre": nombre, "mide": mide, "por_que": por_que, "umbral": umbral, "cruce": cruce,
            "fuentes_referencia": fuentes_ref, "vacios": vacios}


KPIS = [
    _k(1, "Crecimiento del PIB real per cápita en PPA",
       "Variación anual del PIB real dividido por la población, ajustado por paridad de poder adquisitivo.",
       "Desnuda el crecimiento ilusorio impulsado por la demografía o la inflación de activos: si el PIB crece 3 % y la "
       "población 3,2 %, el nivel de vida promedio empeora.",
       "Saludable: más de 2 % anual sostenido. Alerta: menos de 0,5 % en emergentes (trampa de ingreso medio) o dos "
       "años seguidos de contracción.",
       "#23 Gini: ver si la expansión del ingreso promedio se concentra arriba o llega a la economía real.",
       "Banco Mundial (WDI), FMI (WEO), Penn World Table."),
    _k(2, "Productividad total de los factores (PTF)",
       "Parte del crecimiento del producto que no explican el capital (K) ni el trabajo (L): el residuo de Solow "
       "(eficiencia, innovación, adopción tecnológica).",
       "Es el único motor sostenible de largo plazo; sumar capital u horas tiene rendimientos decrecientes.",
       "Saludable: más de 1 % anual en promedio de 5 años. Alerta: caída o estancamiento (menos de 0 %) 3 años o más.",
       "#5 I+D y economía digital: distinguir falta de capital intelectual de fricción institucional.",
       "Conference Board (Total Economy Database), OCDE, Penn World Table.",
       "La Penn World Table 11 cubre 120 países hasta 2023 y no actualiza todos los años; el Conference Board no "
       "es de libre descarga."),
    _k(3, "Formación bruta de capital fijo (% del PIB)",
       "Parte del PIB que va a infraestructura, maquinaria, equipos y construcción nuevos.",
       "Separa el crecimiento genuino (capacidad instalada) del impulsado por consumo o gasto público improductivo; si "
       "cae, la economía se come su capital.",
       "Saludable: más de 22 % en emergentes (25 % para convergencia rápida); 18-22 % en desarrollados. Alerta: menos "
       "de 16 % sostenido.",
       "#4 brecha de producto: inversión alta en recesión sugiere sobreinversión estatal; inversión baja con brecha "
       "positiva anticipa cuellos de botella e inflación.",
       "Cuentas nacionales (bancos centrales, oficinas de estadística), Banco Mundial.",
       "El Banco Mundial publica la FBCF bruta; la neta de depreciación no tiene serie abierta comparable."),
    _k(4, "Brecha de producto (output gap)",
       "(PIB real − PIB potencial) / PIB potencial, en %.",
       "Ubica al país en el ciclo: evita confundir un rebote con expansión estructural y anticipa presiones "
       "inflacionarias antes de que aparezcan en el IPC.",
       "Equilibrio: entre −0,5 % y +0,5 %. Recalentamiento: más de +1,5 %. Depresión: menos de −2 %.",
       "#7 tasa real ex ante: brecha positiva con tasas reales negativas = política monetaria procíclica.",
       "FMI (WEO, Fiscal Monitor), OCDE (Economic Outlook), bancos centrales.",
       "El FMI publica la brecha de solo ~30 economías; para el resto se usa la brecha por filtro HP (aproximación)."),
    _k(5, "Complejidad económica (ECI) y adopción tecnológica",
       "Diversidad y ubicuidad de la canasta exportadora (70 % ECI) y penetración de I+D e infraestructura digital "
       "(30 %).",
       "Predice el techo de crecimiento a 10 años: exportar materias primas condena a la volatilidad de los términos de "
       "intercambio; exportar bienes complejos da poder de fijación de precios.",
       "Saludable: ECI mayor a +0,5. Alerta: ECI menor a −0,5 con tendencia plana o decreciente (reprimarización).",
       "#17 concentración de exportaciones: vulnerabilidad de la estructura productiva a un shock sectorial.",
       "Harvard Growth Lab (Atlas of Economic Complexity), MIT (OEC), Banco Mundial (I+D).",
       "El ECI de Harvard (dataverse.harvard.edu / atlas.hks.harvard.edu) no está habilitado en el entorno; mientras "
       "tanto se usan manufactura, exportaciones de alta tecnología, I+D, internet y el Theil de diversificación "
       "del FMI (hasta 2014). El compuesto 70/30 queda para cuando esté el ECI."),
    _k(6, "Inflación subyacente trimestral anualizada",
       "Variación anualizada de los últimos 3 meses del IPC sin alimentos no procesados ni energía.",
       "El interanual mira por el espejo retrovisor; el trimestral anualizado capta la velocidad actual sin el ruido "
       "climático o energético.",
       "Saludable: alineada a la meta (2-3 % desarrollados, 3-4,5 % emergentes). Alerta: más de 150 pb sobre la meta "
       "dos trimestres seguidos.",
       "#8 desanclaje de expectativas: ¿pérdida de credibilidad o shock temporal?",
       "Bancos centrales, oficinas de estadística, FMI.",
       "La subyacente abierta y comparable es la de la OCDE (países OCDE y G20). Para el resto queda la inflación "
       "general. El semáforo usa el rango de meta típico, no la meta de cada banco central."),
    _k(7, "Tasa de interés real ex ante",
       "Tasa de política nominal menos la inflación esperada a 12 meses (Fisher: (1+i)/(1+πᵉ) − 1).",
       "Dice si la política monetaria es contractiva o expansiva; mirar la tasa nominal sin descontar expectativas es "
       "el error más básico.",
       "Neutral: +0,5 a +1,5 % en desarrollados; +2,5 a +4,5 % en emergentes. Alerta: tasa real negativa sostenida "
       "fuera de una recesión aguda.",
       "#9 brecha de crédito: ¿el dinero barato infla el crédito privado?",
       "Bancos centrales (encuestas de expectativas), Bloomberg/Consensus Economics.",
       "Las encuestas de expectativas no tienen una base abierta multipaís: se usa la inflación del año siguiente del "
       "FMI WEO (observada para el pasado, proyectada para el último año)."),
    _k(8, "Brecha de expectativas de inflación (5y5y o encuesta)",
       "Diferencia entre la inflación esperada a mediano plazo (5 años dentro de 5) y la meta del banco central.",
       "Mide la credibilidad monetaria: si las expectativas se desanclan, bajar la inflación cuesta mucho más "
       "(ratio de sacrificio).",
       "Saludable: desvío menor a ±30 pb. Alerta: más de +100 pb.",
       "#27 independencia del banco central: ¿dominancia fiscal o presión política?",
       "Bonos indexados (TIPS/CER), bancos centrales, FocusEconomics.",
       "No hay 5y5y ni metas de inflación en una fuente abierta multipaís. Se guarda la inflación proyectada por el "
       "FMI a 5 años (tabla de proyecciones) como ancla de mediano plazo; la brecha contra la meta queda pendiente de "
       "cargar las metas de cada banco central."),
    _k(9, "Brecha de crédito privado / PIB (credit-to-GDP gap)",
       "Desvío del crédito privado/PIB respecto de su tendencia de largo plazo (filtro Hodrick-Prescott).",
       "Es el mejor predictor temprano de crisis bancarias (BIS): los auges de crédito suelen terminar en mora cuando "
       "sube la tasa.",
       "Saludable: entre −2 y +2 pp. Alerta temprana: más de +2. Alerta crítica (Basilea III): más de +10 (o menos de "
       "−10, credit crunch).",
       "#10 mora y capital bancario: ¿qué tan expuestos están los bancos si el ciclo se da vuelta?",
       "Bank for International Settlements (credit-to-GDP gaps).",
       "La serie oficial del BIS (data.bis.org, crédito total trimestral, 44 países) no está habilitada; se calcula con "
       "el crédito bancario al sector privado anual del Banco Mundial y el mismo filtro de una cola."),
    _k(10, "Cartera irregular neta de previsiones / capital Tier 1",
       "Préstamos en mora (más de 90 días) menos previsiones, sobre el capital básico del sistema bancario.",
       "El NPL bruto dice cuánto falla; este cociente dice cuánto patrimonio se come. Bancos subprevisionados = riesgo de "
       "congelamiento del crédito o rescate.",
       "Saludable: NPL bruto menor a 3 % y neto/Tier 1 menor a 10 %. Alerta: más de 25 %.",
       "#11 deuda pública: riesgo de doom loop entre bancos débiles y Estado débil.",
       "FMI (Financial Soundness Indicators), bancos centrales y superintendencias.",
       "El FMI publica las partidas del balance bancario (FSI BSIS) de los países que reportan; el cociente se arma "
       "con ellas."),
    _k(11, "Deuda pública bruta y neta (% del PIB)",
       "Stock de deuda del gobierno general, bruta y neta de activos financieros líquidos.",
       "Define el espacio fiscal; con fondos soberanos o reservas grandes, 100 % bruto no es el mismo riesgo.",
       "Desarrollados: más de 90-100 % bruta requiere vigilancia. Emergentes: más de 60 % bruta o 50 % neta.",
       "#13 r − g: una deuda alta es manejable si crece menos que la economía.",
       "FMI (WEO, Historical Public Debt Database)."),
    _k(12, "Balance fiscal primario estructural (% del PIB potencial)",
       "Resultado sin intereses, ajustado por el ciclo y por precios extraordinarios de commodities.",
       "Separa disciplina fiscal de suerte: el superávit con la soja o el petróleo en máximos no es estructural.",
       "Saludable: entre −0,5 % y +1 %. Alerta: menos de −2 % en fase expansiva.",
       "#15 rigidez del gasto: ¿hay margen político para corregir?",
       "FMI (Fiscal Monitor), OCDE, ministerios de economía.",
       "El FMI publica el primario ajustado por el ciclo de ~100 países; el ajuste por commodities solo está en el "
       "resultado estructural del WEO."),
    _k(13, "Diferencial tasa-crecimiento (r − g)",
       "Tasa de interés efectiva real de la deuda soberana menos el crecimiento real del PIB.",
       "Gobierna la dinámica de la deuda: si r > g hace falta superávit primario solo para que no crezca.",
       "Saludable: r − g ≤ 0. Alerta crítica: más de +200 pb junto con déficit primario.",
       "#11 deuda: con ella sale el superávit primario estabilizador exacto.",
       "Cálculo propio sobre FMI (WEO), tesoros nacionales, Bloomberg/Refinitiv.",
       "La tasa efectiva sale de intereses / deuda del año anterior en moneda local: no incluye el efecto de una "
       "devaluación sobre la deuda en moneda extranjera, así que en países con inflación alta y deuda dolarizada "
       "(p. ej. Argentina) r − g sale muy negativo aunque la deuda/PIB suba. Leerlo junto con la variación de la "
       "deuda/PIB."),
    _k(14, "Necesidades brutas de financiamiento (GFN/PIB) y vida media de la deuda",
       "Déficit total más vencimientos de capital de los próximos 12 meses sobre el PIB, con la madurez promedio y el "
       "% en moneda extranjera.",
       "Un país no quiebra por el stock sino por no poder refinanciar (rollover).",
       "Saludable: GFN menor a 10 % (emergentes) o 15 % (desarrollados) y vida media de más de 6 años. Alerta: GFN más "
       "de 15 % / 20 %, peor si más del 40 % es en moneda extranjera.",
       "#18 reservas / deuda de corto plazo: capacidad de pagar en dólares sin mercado.",
       "FMI (análisis de sostenibilidad de la deuda), ministerios de hacienda.",
       "El GFN y la vida media del FMI están en los informes de cada país (DSA), no en una base abierta. Se arma una "
       "cota inferior (déficit + amortizaciones externas públicas) y el vencimiento promedio de la deuda externa nueva."),
    _k(15, "Rigidez del gasto público e intereses / ingresos",
       "Porcentaje del gasto primario indexado o inelástico (salarios, jubilaciones, transferencias) y carga de "
       "intereses sobre ingresos (50/50).",
       "Mide la flexibilidad real: si 85 % del presupuesto no se puede tocar y 20 % de lo que se recauda va a intereses, "
       "el ajuste cae sobre la inversión o sobre impuestos distorsivos.",
       "Saludable: intereses/ingresos menor a 10 % y gasto rígido menor a 65 %. Alerta: intereses/ingresos más de "
       "15-20 % o gasto rígido más de 80 %.",
       "#22 dependencia demográfica: ¿la rigidez previsional empeora en la próxima década?",
       "FMI (GFS), Banco Mundial (BOOST), leyes de presupuesto.",
       "El gasto rígido es una aproximación (remuneraciones + transferencias + intereses del gobierno central); la "
       "indexación legal de cada partida no está en una base abierta."),
    _k(16, "Cuenta corriente (% del PIB) y calidad de su financiamiento",
       "Saldo de bienes, servicios, rentas y transferencias, cruzado con la IED neta (balance básico = CC + IED).",
       "Un déficit financiado con IED es sano; financiado con capital de corto plazo es letal ante el primer susto global.",
       "Saludable: balance básico ≥ 0. Alerta: déficit de cuenta corriente de más de 4 % del PIB financiado con cartera "
       "o préstamos de corto plazo.",
       "#19 tipo de cambio real: déficit creciente con moneda apreciada = receta de sudden stop.",
       "FMI (Balance of Payments Statistics), bancos centrales."),
    _k(17, "Concentración de exportaciones (HHI) y términos de intercambio",
       "Concentración de las exportaciones por producto o mercado (HHI 0-1) y precios de exportación sobre precios de "
       "importación.",
       "Cuantifica la vulnerabilidad a un solo shock de precio o de demanda externa.",
       "Saludable: HHI menor a 0,15. Alerta: HHI mayor a 0,35 o caída interanual de los términos de intercambio de más "
       "de 10 %.",
       "#5 complejidad: ¿puede el país sustituir exportaciones si colapsa un precio?",
       "UNCTAD, OMC, Banco Mundial (WITS).",
       "El HHI por producto de la UNCTAD (unctadstat-api.unctad.org) y WITS no están habilitados; se calcula el HHI "
       "por mercado de destino con el FMI (IMTS) y se suma el Theil por producto del FMI (hasta 2014)."),
    _k(18, "Ratio Guidotti-Greenspan y reservas netas líquidas (ARA del FMI)",
       "Reservas líquidas propias (sin préstamos, swaps ni encajes) sobre la deuda externa que vence en 12 meses.",
       "Es el seguro contra corridas: reservas brutas abultadas con pasivos detrás no son munición real.",
       "Saludable: Guidotti-Greenspan ≥ 1 y ARA del FMI entre 100 y 150 %. Alerta: menos de 0,8 o reservas netas "
       "negativas.",
       "#14 necesidades de financiamiento en moneda extranjera.",
       "FMI (Assessing Reserve Adequacy), bancos centrales.",
       "Las reservas netas (sin swaps ni encajes) y el ARA no tienen base abierta multipaís; se usan reservas brutas y "
       "deuda externa de corto plazo por plazo original (IDS, solo países que informan al Banco Mundial)."),
    _k(19, "Desalineación del tipo de cambio real multilateral (REER)",
       "Desvío del tipo de cambio real efectivo respecto de su promedio de largo plazo o su equilibrio estimado.",
       "Detecta atrasos cambiarios antes de que exploten: la moneda apreciada da sensación de riqueza y destruye la "
       "competitividad.",
       "Saludable: dentro de ±10 %. Alerta: sobrevaluación real de más de 15 % durante más de 12 meses (peor con déficit "
       "de cuenta corriente).",
       "#6 inflación subyacente y #16 cuenta corriente: ¿apreciación por productividad (Balassa-Samuelson) o atraso?",
       "BIS (tipos de cambio efectivos), FMI (External Sector Report), Bruegel.",
       "El equilibrio estimado del External Sector Report no es una serie abierta; se usa el desvío contra el "
       "promedio de los 10 años anteriores. El FMI publica el REER de ~93 países."),
    _k(20, "Posición de inversión internacional neta (% del PIB)",
       "Activos financieros externos de los residentes menos sus pasivos externos, sobre el PIB.",
       "Es el balance patrimonial del país frente al mundo: muestra la vulnerabilidad acumulada a subas de tasas globales.",
       "Saludable: mayor a −30 % del PIB. Alerta: menor a −50 %, sobre todo si los pasivos son deuda en moneda dura y no "
       "capital o IED.",
       "#13 r − g: peso de las rentas e intereses en la balanza de pagos.",
       "FMI (IIP Statistics), bancos centrales."),
    _k(21, "Informalidad laboral y subempleo",
       "Ocupados sin seguridad social ni contrato formal, más quienes quieren y pueden trabajar más horas.",
       "Un desempleo bajo puede esconder un mercado laboral destruido; además achica la base tributaria y previsional.",
       "Saludable: menos de 15 % (desarrollados) o 30 % (emergentes de ingreso medio-alto). Alerta: más de 45 %.",
       "#2 PTF y #15 rigidez del gasto (menos aportantes = más déficit previsional).",
       "OIT (ILOSTAT), encuestas de hogares, Banco Mundial."),
    _k(22, "Razón de dependencia demográfica y fecundidad",
       "Personas menores de 15 y mayores de 65 por cada 100 en edad de trabajar, junto con la fecundidad.",
       "La demografía es destino: bono demográfico o invierno demográfico que comprime el crecimiento potencial y "
       "quiebra los sistemas de retiro.",
       "Reemplazo: 2,1 hijos por mujer. Alerta: fecundidad menor a 1,4 o dependencia mayor a 65 % con tendencia alcista.",
       "#1 PIB per cápita y #15 rigidez del gasto.",
       "ONU (World Population Prospects), Banco Mundial.",
       "Ya está en el proyecto (paso demografia_poblacional, con proyecciones 2024-2050): no se baja de nuevo."),
    _k(23, "Gini después de impuestos y transferencias (y ratio de Palma)",
       "Desigualdad del ingreso disponible (0 a 1) después de la intervención fiscal; Palma = 10 % más rico / 40 % más "
       "pobre.",
       "Mide la efectividad redistributiva del Estado y el riesgo de fractura social.",
       "Saludable: Gini disponible menor a 0,32 (OCDE) o 0,40 (emergentes). Alerta: más de 0,45 o reducción de menos "
       "del 10 % respecto del Gini de mercado.",
       "#29 conflictividad social y estabilidad política.",
       "OCDE (Income Distribution Database), SWIID, Banco Mundial.",
       "El Gini de mercado y disponible está en la OCDE (~40 países); el del Banco Mundial (panel) mezcla ingreso y "
       "consumo. SWIID está en dataverse.harvard.edu (no habilitado)."),
    _k(24, "Salario real frente a canasta básica y vivienda",
       "Variación del salario real medio y relación precio de la vivienda / ingreso (o % del ingreso al alquiler).",
       "El IPC promedio subestima el estrés de la clase media: si la vivienda consume más del 45 % del ingreso, el "
       "consumo discrecional colapsa.",
       "Saludable: vivienda menos de 30 % del ingreso disponible; salario real creciendo como la productividad. Alerta: "
       "alquiler o hipoteca más de 40 % del ingreso o pérdida salarial real acumulada de más de 10 % en dos años.",
       "#6 inflación subyacente y #9 brecha de crédito (el crédito tapa la pérdida de poder adquisitivo).",
       "OIT, Numbeo/OCDE (Affordable Housing Database), estadísticas nacionales.",
       "El % del ingreso destinado a vivienda (OCDE Affordable Housing Database) no está en la API SDMX; se usa el índice "
       "precio/ingreso de la OCDE (2015 = 100). Numbeo no tiene licencia abierta."),
    _k(25, "Capital humano ajustado por aprendizaje (HCI / PISA)",
       "Productividad futura de un niño nacido hoy: años de escolaridad ajustados por aprendizaje y salud.",
       "La matrícula no sirve si no hay comprensión lectora ni matemática básica: define si el país puede subirse a los "
       "servicios de alto valor agregado.",
       "Saludable: HCI mayor a 0,70 o más de 480 puntos PISA. Alerta: HCI menor a 0,55 o caída persistente en PISA.",
       "#2 PTF: sin capital humano la inversión en tecnología no rinde.",
       "Banco Mundial (Human Capital Index), OCDE (PISA).",
       "El HCI del Banco Mundial llega hasta 2020; PISA 2022 no está en la API del Banco Mundial (queda 2000-2018)."),
    _k(26, "Estado de derecho y derechos de propiedad",
       "Percepción y evidencia de que las leyes se aplican por igual, los contratos se cumplen y la justicia es "
       "independiente.",
       "Es el cimiento de la tasa de descuento: sin seguridad jurídica nadie invierte a 15 años.",
       "Percentil WGI: saludable más de 70. Alerta: menos de 40 o caída de más de 10 puntos en 5 años.",
       "#3 FBCF y #16 IED: la inversión es el primer termómetro del miedo jurídico.",
       "Banco Mundial (WGI), World Justice Project.",
       "WGI y V-Dem ya están en el proyecto (fuentes_nuevas) y el hilo de los 30 KPI jurídicos suma V-Dem completo y los "
       "indicadores judiciales del Doing Business: no se bajan acá. World Justice Project no está habilitado."),
    _k(27, "Independencia del banco central y dominancia fiscal",
       "Autonomía legal y de hecho del banco central para fijar tasas y negarse a financiar al Tesoro (50 % legal, 50 % "
       "rotación anormal de autoridades).",
       "Un banco central subordinado destruye la moneda: riesgo de monetizar déficits en años electorales.",
       "Índice CBI (Garriga/Cukierman, 0 a 1): saludable más de 0,75. Alerta: menos de 0,50 o remoción política de "
       "autoridades.",
       "#8 expectativas y #12 balance estructural.",
       "Garriga CBI Dataset, FMI (Central Bank Transparency Code), calificadoras.",
       "Falta el nivel comparable: el índice de Garriga (sites.google.com) y el CBIE de Romelli (cbidata.org) no están "
       "habilitados en el entorno, y la rotación de gobernadores no tiene base abierta. Mientras tanto se guarda la "
       "evolución del índice de independencia y rendición de cuentas del FMI (MPFT, 49 países, 2007-2018, 2007 = 100), "
       "que muestra reformas o retrocesos de cada país pero no compara países. Sin semáforo hasta tener el nivel."),
    _k(28, "Eficiencia regulatoria y carga de cumplimiento",
       "Tiempo y costo de abrir una empresa, tramitar permisos, importar y pagar impuestos (sin corrupción).",
       "La burocracia es un impuesto invisible que expulsa a las pymes a la informalidad.",
       "Saludable: cuartil superior de los índices globales. Alerta: más de 200 horas por año para impuestos o más de "
       "30 días para permisos básicos.",
       "#21 informalidad: cuando formalizarse es caro y lento, la economía sumergida es el refugio racional.",
       "Banco Mundial (B-READY, sucesor del Doing Business), Heritage, IMD.",
       "Doing Business se discontinuó en 2021 (datos hasta 2019-2020); B-READY 2024 se publica en archivos que no están "
       "en la API. El comercio exterior del Doing Business lo baja el hilo logístico (hecho_pais_logi_aduanas)."),
    _k(29, "Estabilidad política, polarización y riesgo de disrupción social",
       "Riesgo de violencia política, cambios abruptos de régimen, bloqueos legislativos y protestas masivas.",
       "Los mercados odian la incertidumbre institucional más que las malas noticias económicas.",
       "Percentil WGI: saludable más de 65. Alerta: menos de 35 o caída acelerada con fragmentación parlamentaria.",
       "#23 Gini y #24 salario real vs vivienda.",
       "Banco Mundial (WGI), EIU, PRS Group (ICRG).",
       "EIU e ICRG son pagos. Se suman el índice de malestar social del FMI (RSUI, 133 países, mensual) y los actores "
       "con veto ya cargados."),
    _k(30, "Exposición geopolítica, cadenas de suministro y vulnerabilidad energética y climática",
       "Dependencia neta de importaciones estratégicas, alineamiento en bloques en tensión y exposición climática "
       "(40 % dependencia energética/alimentaria, 30 % fragmentación/sanciones, 30 % vulnerabilidad climática).",
       "Con la fragmentación geoeconómica, la seguridad de abastecimiento pesa más que el costo (friend-shoring).",
       "Saludable: autosuficiencia energética/alimentaria mayor a 70 % o proveedores diversificados y bajo riesgo "
       "ND-GAIN. Alerta: más del 50 % de un insumo estratégico de un único proveedor.",
       "#17 concentración de exportaciones: ¿el shock pega por los dos lados?",
       "ND-GAIN, FMI (fragmentación geoeconómica), Agencia Internacional de Energía.",
       "La dependencia de un proveedor por producto estratégico (energía, semiconductores) y los datos de sanciones no "
       "tienen fuente abierta habilitada; el componente de fragmentación usa el peso del primer proveedor de todas las "
       "importaciones de bienes."),
]

# ---------------------------------------------------------------------------
# Semáforo: reglas sobre el último dato (des = país de ingreso alto según el Banco Mundial)
# Cada regla devuelve "saludable", "alerta" o None (= intermedio)
# ---------------------------------------------------------------------------
def _rango(v, lo, hi):
    return lo <= v <= hi


UMBRALES = [
    (1, "crecimiento_pib_pc_ppa_prom5_pct", lambda v, des: "saludable" if v > 2 else "alerta" if v < 0.5 else None),
    (2, "crecimiento_ptf_prom5_pct", lambda v, des: "saludable" if v > 1 else "alerta" if v < 0 else None),
    (3, "fbcf_pct_pib", lambda v, des: "saludable" if (v >= 18 if des else v > 22) else "alerta" if v < 16 else None),
    (4, "brecha_producto_fmi_pct", lambda v, des: "saludable" if _rango(v, -0.5, 0.5)
     else "alerta" if v > 1.5 or v < -2 else None),
    (4, "brecha_producto_hp_pct", lambda v, des: "saludable" if _rango(v, -0.5, 0.5)
     else "alerta" if v > 1.5 or v < -2 else None),
    (6, "inflacion_subyacente_trim_anualizada_pct",
     lambda v, des: "saludable" if (_rango(v, 1.5, 3) if des else _rango(v, 2, 4.5))
     else "alerta" if v > (3 + 1.5 if des else 4.5 + 1.5) else None),
    (6, "inflacion_ipc_fmi_pct", lambda v, des: "saludable" if (_rango(v, 1.5, 3) if des else _rango(v, 2, 4.5))
     else "alerta" if v > (3 + 1.5 if des else 4.5 + 1.5) else None),
    (7, "tasa_interes_real_ex_ante_pct", lambda v, des: "saludable" if (_rango(v, 0.5, 1.5) if des
                                                                        else _rango(v, 2.5, 4.5))
     else "alerta" if v < 0 else None),
    (9, "brecha_credito_pib_pp", lambda v, des: "saludable" if _rango(v, -2, 2)
     else "alerta" if v > 10 or v < -10 else None),
    (10, "npl_neto_previsiones_pct_tier1", lambda v, des: "saludable" if v < 10 else "alerta" if v > 25 else None),
    (10, "npl_bruto_pct", lambda v, des: "saludable" if v < 3 else "alerta" if v > 10 else None),
    (11, "deuda_bruta_gg_pct_pib", lambda v, des: "saludable" if v < (60 if des else 40)
     else "alerta" if v > (90 if des else 60) else None),
    (11, "deuda_neta_gg_pct_pib", lambda v, des: None if des else "alerta" if v > 50 else "saludable" if v < 30 else None),
    (12, "balance_primario_estructural_pct_pib_potencial",
     lambda v, des: "saludable" if _rango(v, -0.5, 1) or v > 1 else "alerta" if v < -2 else None),
    (13, "diferencial_r_menos_g_pp", lambda v, des: "saludable" if v <= 0 else "alerta" if v > 2 else None),
    (14, "necesidades_financiamiento_aprox_pct_pib",
     lambda v, des: "saludable" if v < (15 if des else 10) else "alerta" if v > (20 if des else 15) else None),
    (15, "intereses_gg_pct_ingresos_gg", lambda v, des: "saludable" if v < 10 else "alerta" if v > 15 else None),
    (15, "gasto_rigido_aprox_pct_gasto", lambda v, des: "saludable" if v < 65 else "alerta" if v > 80 else None),
    (16, "cuenta_corriente_pct_pib", lambda v, des: "saludable" if v >= -2 else "alerta" if v < -4 else None),
    (16, "balance_basico_pct_pib", lambda v, des: "saludable" if v >= 0 else "alerta" if v < -4 else None),
    (17, "hhi_exportaciones_socios", lambda v, des: "saludable" if v < 0.15 else "alerta" if v > 0.35 else None),
    (17, "variacion_terminos_intercambio_pct", lambda v, des: "alerta" if v < -10 else None),
    (18, "ratio_guidotti_greenspan", lambda v, des: "saludable" if v >= 1 else "alerta" if v < 0.8 else None),
    (19, "desalineacion_tcre_10a_pct", lambda v, des: "saludable" if _rango(v, -10, 10) else "alerta" if v > 15 else None),
    (20, "piin_pct_pib", lambda v, des: "saludable" if v > -30 else "alerta" if v < -50 else None),
    (21, "informalidad_pct", lambda v, des: "saludable" if v < (15 if des else 30) else "alerta" if v > 45 else None),
    (22, "fecundidad_hijos_por_mujer", lambda v, des: "saludable" if v >= 1.8 else "alerta" if v < 1.4 else None),
    (22, "dependencia_total_pct", lambda v, des: "alerta" if v > 65 else "saludable" if v < 50 else None),
    (23, "gini_disponible_ocde", lambda v, des: "saludable" if v < 0.32 else "alerta" if v > 0.45 else None),
    (23, "gini", lambda v, des: "saludable" if v < (32 if des else 40) else "alerta" if v > 45 else None),
    (23, "reduccion_gini_redistribucion_pct", lambda v, des: "alerta" if v < 10 else None),
    (24, "variacion_salario_real_2a_pct", lambda v, des: "alerta" if v < -10 else "saludable" if v > 0 else None),
    (25, "indice_capital_humano", lambda v, des: "saludable" if v > 0.70 else "alerta" if v < 0.55 else None),
    (25, "pisa_matematica", lambda v, des: "saludable" if v > 480 else "alerta" if v < 420 else None),
    (26, "estado_derecho_percentil", lambda v, des: "saludable" if v > 70 else "alerta" if v < 40 else None),
    (26, "cambio_estado_derecho_percentil_5a", lambda v, des: "alerta" if v < -10 else None),
    (28, "pago_impuestos_horas_anio", lambda v, des: "alerta" if v > 200 else "saludable" if v < 150 else None),
    (28, "calidad_regulatoria_percentil", lambda v, des: "saludable" if v >= 75 else "alerta" if v < 25 else None),
    (29, "estabilidad_politica_percentil", lambda v, des: "saludable" if v > 65 else "alerta" if v < 35 else None),
    (30, "principal_proveedor_importaciones_pct", lambda v, des: "alerta" if v > 50 else "saludable" if v < 25 else None),
    (30, "importaciones_netas_energia_pct_uso", lambda v, des: "saludable" if v < 30 else "alerta" if v > 50 else None),
]

# "Test rápido" de la Regla de Oro: tres preguntas, cada una con dos KPI
REGLA_DE_ORO = [
    ("supervivencia", "¿Tiene liquidez para pagar lo que vence en 12 meses sin quebrar ni devaluar?",
     ["necesidades_financiamiento_aprox_pct_pib", "ratio_guidotti_greenspan"]),
    ("solvencia", "¿La deuda se paga sola con el crecimiento o es una bola de nieve?",
     ["diferencial_r_menos_g_pp", "balance_primario_estructural_pct_pib_potencial"]),
    ("estabilidad", "¿Los precios relativos están en equilibrio o hay un atraso cambiario a punto de corregirse?",
     ["desalineacion_tcre_10a_pct", "cuenta_corriente_pct_pib"]),
]

MARCO = """
## Cómo leer esta matriz

- **Seis dimensiones, cinco KPI cada una**, con la ficha que pidió la usuaria: qué mide, por qué lo mira un economista
  senior, umbral de alerta, cruce clave con otro KPI y fuente de referencia. Debajo de cada ficha: las columnas de la
  base que lo miden (nuevas, calculadas o que el proyecto ya tenía) y los vacíos de datos.
- **Semáforo** (`datos/semaforo_kpi_macro.csv`): para cada país y regla, el último dato disponible (desde 2015), su año
  y el estado *saludable*, *intermedio* o *alerta* según el umbral de la ficha. Los umbrales que distinguen desarrollados
  y emergentes usan "ingreso alto" del Banco Mundial como desarrollado. La inflación se compara con el rango de meta
  típico (2-3 % desarrollados, 3-4,5 % emergentes), no con la meta de cada banco central.
- **Regla de oro** (`datos/test_rapido_regla_de_oro.csv`): las tres preguntas de cinco minutos (supervivencia, solvencia,
  estabilidad) con sus dos KPI cada una.
- **El error más común**: leer un KPI aislado. Cada ficha nombra su cruce; la regla de oro arma los pares clave.
- **Fuentes**: FMI (api.imf.org: WEO, Fiscal Monitor, FSI, IIP, IMTS, EER, MFS, MPFT, RSUI, ND-GAIN, ICSD,
  diversificación de exportaciones), Banco Mundial (WDI, IDS, Doing Business archivado, HCI, EdStats), OCDE (IPC
  subyacente, precios de vivienda, distribución del ingreso), OIT (informalidad, subempleo, participación salarial) y
  Penn World Table vía Our World in Data (PTF). Todas abiertas y sin clave.
- **Proyecciones del FMI**: el WEO trae proyecciones; en las tablas anuales solo quedan los años observados (hasta el
  "último dato real" que declara el FMI para cada país y serie). Las proyecciones van aparte, en
  `datos/pais_macro_proyecciones_fmi_anual.csv` (no se suman al panel).
"""


# ---------------------------------------------------------------------------
# Escritura de la matriz
# ---------------------------------------------------------------------------
def tabla_variables(cobertura, panel_cols):
    filas = []
    for v in VARIABLES_DESCARGA:
        if v["auxiliar"]:
            continue
        filas.append(dict(columna=v["columna"], kpis=", ".join(map(str, v["kpi"])), origen="descarga nueva",
                          fuente=v["fuente"], codigo=v["codigo"],
                          filtro="; ".join(f"{k}={x}" for k, x in v["filtro"].items()), unidad=v["unidad"],
                          sentido=v["sentido"], descripcion=v["descripcion"], tabla=f"pais_macro_{v['tabla']}_anual"))
    for v in CALCULADAS:
        filas.append(dict(columna=v["columna"], kpis=", ".join(map(str, v["kpi"])), origen="calculada en el paso",
                          fuente="cálculo propio", codigo="", filtro="", unidad=v["unidad"], sentido=v["sentido"],
                          descripcion=v["descripcion"], tabla=f"pais_macro_{v['tabla']}_anual"))
    for col, (k, desc) in EXISTENTES.items():
        filas.append(dict(columna=col, kpis=str(k),
                          origen="ya en el panel" if col in panel_cols else "ya en el proyecto (falta en el panel)",
                          fuente="ver su paso", codigo="", filtro="", unidad="", sentido="", descripcion=desc,
                          tabla="paises_anual.csv"))
    d = pd.DataFrame(filas)
    if cobertura is not None and len(cobertura):
        d = d.merge(cobertura, left_on="columna", right_index=True, how="left")
    return d


def tabla_kpis(variables):
    filas = []
    for k in KPIS:
        n = k["kpi"]
        vs = variables[variables.kpis.str.split(", ").apply(lambda x: str(n) in x)]
        filas.append(dict(kpi=n, dimension=DIMENSIONES[dimension(n)], nombre=k["nombre"], que_mide=k["mide"],
                          por_que_lo_mira_un_economista=k["por_que"], umbral_alerta=k["umbral"],
                          interdependencia_clave=k["cruce"], fuentes_de_referencia=k["fuentes_referencia"],
                          variables=", ".join(vs.columna), n_variables=len(vs),
                          n_nuevas=int(vs.origen.isin(["descarga nueva", "calculada en el paso"]).sum()),
                          vacios_de_datos=k["vacios"] or "Sin vacíos relevantes."))
    return pd.DataFrame(filas)


def escribir_matriz(carpeta, cobertura, panel_cols):
    carpeta = Path(carpeta)
    variables = tabla_variables(cobertura, panel_cols)
    kpis = tabla_kpis(variables)
    variables.to_csv(carpeta / "variables_kpi_macro.csv", index=False)
    kpis.to_csv(carpeta / "matriz_maestra_30_kpi_macro.csv", index=False)
    umbrales = pd.DataFrame([dict(kpi=k, columna=c) for k, c, _ in UMBRALES])
    with pd.ExcelWriter(carpeta / "matriz_maestra_30_kpi_macro.xlsx", engine="openpyxl") as x:
        kpis.to_excel(x, sheet_name="Matriz_30_KPI", index=False)
        variables.to_excel(x, sheet_name="Variables", index=False)
        umbrales.merge(kpis[["kpi", "nombre", "umbral_alerta"]], on="kpi").to_excel(
            x, sheet_name="Semaforo_reglas", index=False)
        for hoja in x.sheets.values():
            for col in hoja.columns:
                hoja.column_dimensions[col[0].column_letter].width = min(
                    60, max(10, max(len(str(c.value or "")) for c in col[:40]) * 0.9))
            hoja.freeze_panes = "B2"

    md = ["# Matriz maestra de 30 KPI macroeconómicos", "",
          "Archivo generado por `macroeconomia/extraer_macroeconomia.py` desde `matriz_macro.py` (no editar a mano).",
          "",
          f"- {len(kpis)} KPI en {len(DIMENSIONES)} dimensiones; "
          f"{(variables.origen == 'descarga nueva').sum()} variables nuevas descargadas, "
          f"{(variables.origen == 'calculada en el paso').sum()} calculadas y "
          f"{variables.origen.str.startswith('ya en').sum()} que el proyecto ya tenía.",
          "- Detalle por variable (código, filtro, países con dato, primer y último año): `variables_kpi_macro.csv` y la "
          "hoja *Variables* de `matriz_maestra_30_kpi_macro.xlsx`.",
          "- Cómo se actualiza: `python macroeconomia/extraer_macroeconomia.py` (desde `etl/`) baja los datos a "
          "`datos/pais_macro_*_anual.csv` (clave iso3 + anio), calcula los derivados, el semáforo y la regla de oro, y "
          "reescribe esta matriz; después `paso3_dimensiones_nuevas.py` los suma al panel y "
          "`modelo_unificado/construir_master.py` a la base (tablas `hecho_pais_macro_*`). La rutina mensual lo hace sola.",
          "", MARCO.strip(), "", "## Resumen de la matriz", "",
          "| KPI | Dimensión | Indicador | Variables (nuevas o calculadas) |", "|---|---|---|---|"]
    for _, r in kpis.iterrows():
        md.append(f"| {r.kpi} | {r.dimension} | {r.nombre} | {r.n_variables} ({r.n_nuevas}) |")
    md += ["", "## Fichas por KPI", ""]
    for _, r in kpis.iterrows():
        md += [f"### {r.kpi}. {r.nombre}", f"*{r.dimension}*", "",
               f"- **Qué mide.** {r.que_mide}",
               f"- **Por qué lo mira un economista senior.** {r.por_que_lo_mira_un_economista}",
               f"- **Umbral de alerta.** {r.umbral_alerta}",
               f"- **Interdependencia clave.** {r.interdependencia_clave}",
               f"- **Fuente de referencia.** {r.fuentes_de_referencia}",
               "- **Variables en la base:** " + ("`" + "`, `".join(r.variables.split(", ")) + "`"
                                                  if r.variables else "ninguna todavía (ver vacíos)"),
               f"- **Vacíos de datos:** {r.vacios_de_datos}", ""]
    md += ["## Regla de oro (test rápido de 5 minutos)", ""]
    for clave, pregunta, cols in REGLA_DE_ORO:
        md.append(f"- **{clave.capitalize()}.** {pregunta} `{'` + `'.join(cols)}`")
    (carpeta / "MATRIZ_MAESTRA_30_KPI_MACRO.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"   -> matriz: {len(kpis)} KPI, {len(variables)} variables (MATRIZ_MAESTRA_30_KPI_MACRO.md, "
          "matriz_maestra_30_kpi_macro.csv/.xlsx, variables_kpi_macro.csv)")
