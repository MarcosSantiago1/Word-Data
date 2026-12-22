"""
MATRIZ MAESTRA DE LOS 30 KPI INDUSTRIALES, MANUFACTUREROS Y DE TRANSFORMACIÓN FÍSICA DE VALOR (fuente única).

Proyecto "Country Industrial, Manufacturing & Productive Intelligence" (diciembre 2026). Primera instrucción del
pedido: la matriz maestra y un marco metodológico reproducible, sin analizar todavía un país concreto.
Exclusión explícita del pedido: nada de PIB, inflación, deuda, déficit, tasas, tipo de cambio, balanza comercial
agregada ni mercados financieros. El valor agregado manufacturero (VAM) se usa como denominador físico-productivo
(intensidad de emisiones, de residuos, productividad), nunca como indicador macro en sí.

De acá salen:
  - VARIABLES_DESCARGA: lo que baja extraer_industria.py (Banco Mundial WDI y Enterprise Surveys, OCDE TiVA, MSTI,
    INNOSTAT, SDBS, RDTAX, residuos y restricciones a materias primas críticas, OIT ILOSTAT, Eurostat, Our World in
    Data) y los agregados que arma de UN Comtrade (bienes de capital, insumos estratégicos, bienes CBAM).
  - CALCULADAS: columnas que calcula extraer_industria.py con sus propios datos (guardadas en las tablas).
  - EXISTENTES / OTROS_HILOS: variables que el KPI usa y ya están en el proyecto: se nombran, no se duplican.
  - DERIVADAS: las que calcula la vista v_pais_industria del master (cruzan tablas de otros pasos).
  - KPIS: la ficha de cada KPI (A conceptualización, B variables y métricas, C interpretación, D gobernanza y
    política industrial, E evolución, F fuentes), su temporalidad y sus vacíos de datos.
  - escribir_matriz(): MATRIZ_MAESTRA_30_KPI.md, matriz_maestra_30_kpi.csv, variables_kpi.csv y
    matriz_maestra_30_kpi.xlsx (con la cobertura real de cada variable).

Convenciones de cada variable:
  plano    iure  = norma, plan, incentivo o política formal (lo que está en el papel);
           facto = capacidad instalada, resultado físico u operativo observado (lo que pasa en planta);
           mixto = combina ambos (p. ej. un precio del carbono efectivo, que nace de una norma y se paga).
  sentido  +1 = más es mejor para una industria compleja, autónoma, descarbonizada y resiliente; -1 = más es peor;
           0 = depende del modelo industrial o del rango (se puntúa contra pares o un rango, ver la ficha).
  tipo     registro (estadística oficial o administrativa), encuesta (empresas u hogares), cuentas (cuentas
           nacionales o insumo-producto: TiVA), comercio (registros aduaneros por capítulo SA), modelado
           (estimación con modelo), politica (existencia de un instrumento: 1/0 o conteo), indice (compuesto ajeno).
  escala   manufactura (sección C de la CIIU rev. 4 / D de la rev. 3), industria (B-F), economia (todas las
           actividades), empresas_formales (Enterprise Surveys: empresas privadas formales con 5+ empleados),
           comercio_sa (capítulos o partidas del Sistema Armonizado), nacional.
  ciiu     clasificación sectorial del dato (CIIU/ISIC rev. 4 salvo aviso; SA = Sistema Armonizado).
"""

from pathlib import Path

import pandas as pd

DIMENSIONES = {
    1: "Complejidad y estructura de la matriz industrial",
    2: "Cadenas de valor y desarrollo de proveedores",
    3: "Autonomía de insumos y soberanía tecnológica",
    4: "Capacidad instalada, parques y equipamiento",
    5: "Eficiencia energética, hídrica y descarbonización",
    6: "Innovación, I+D aplicada y extensión industrial",
    7: "Infraestructura de calidad y estándares",
    8: "Economía circular y gestión ambiental de planta",
    9: "Tejido empresarial y capital humano técnico",
    10: "Gobernanza industrial, ordenamiento y resiliencia",
}
DIMENSION_KPI = {k: (k - 1) // 3 + 1 for k in range(1, 31)}

# Tablas de salida (archivo en datos/ -> tabla del master hecho_pais_ind_<clave>)
ARCHIVO_TABLA = {
    "estructura": "pais_ind_estructura_anual.csv",
    "cadenas": "pais_ind_cadenas_valor_anual.csv",
    "insumos": "pais_ind_insumos_tecnologia_anual.csv",
    "capacidad": "pais_ind_capacidad_planta_anual.csv",
    "ambiente": "pais_ind_energia_ambiente_anual.csv",
    "innovacion": "pais_ind_innovacion_anual.csv",
    "tejido": "pais_ind_tejido_capital_humano_anual.csv",
}


def _v(kpi, columna, fuente, codigo, tabla, unidad, sentido, tipo, plano, escala, ciiu, descripcion, **extra):
    return {"kpi": kpi if isinstance(kpi, list) else [kpi], "columna": columna, "fuente": fuente,
            "codigo": codigo, "tabla": tabla, "unidad": unidad, "sentido": sentido, "tipo": tipo,
            "plano": plano, "escala": escala, "ciiu": ciiu, "descripcion": descripcion, **extra}


def _bm(kpi, columna, codigo, tabla, unidad, sentido, descripcion, tipo="registro", plano="facto",
        escala="manufactura", ciiu="C", **extra):
    """Banco Mundial WDI (fuente 2). Las series *.UN vienen de ONUDI (base INDSTAT/MVA) o de UN Comtrade."""
    return _v(kpi, columna, "BM", codigo, tabla, unidad, sentido, tipo, plano, escala, ciiu, descripcion, **extra)


def _es(kpi, columna, codigo, tabla, unidad, sentido, descripcion):
    """Enterprise Surveys (Banco Mundial, fuente 13): empresas privadas formales con 5+ empleados (manufactura,
    comercio y servicios), una ola por país cada 3-6 años; el año es el de la ola."""
    return _v(kpi, columna, "BM", codigo, tabla, unidad, sentido, "encuesta", "facto", "empresas_formales",
              "C, G, H, I, J (muestra de empresas)", descripcion, fuente_bm=13)


def _ocde(kpi, columna, flujo, clave, filtro, tabla, unidad, sentido, descripcion, tipo="registro", plano="facto",
          escala="manufactura", ciiu="C", base="public", **extra):
    """OCDE (sdmx.oecd.org). `clave` acota la consulta SDMX; `filtro` elige la serie entre lo que vuelve."""
    return _v(kpi, columna, "OCDE", flujo, tabla, unidad, sentido, tipo, plano, escala, ciiu, descripcion,
              clave=clave, filtro=filtro, base=base, **extra)


def _tiva(kpi, columna, medida, actividad, unidad_sdmx, unidad, sentido, descripcion, contraparte="W"):
    """OCDE TiVA 2026 (matrices insumo-producto internacionales ICIO): 76 economías + resto del mundo."""
    return _ocde(kpi, columna, "OECD.STI.PIE,DSD_TIVA_MAINSH@DF_MAINSH,1.2", f"{medida}..{actividad}..{unidad_sdmx}.A",
                 {"MEASURE": medida, "ACTIVITY": actividad, "UNIT_MEASURE": unidad_sdmx,
                  "COUNTERPART_AREA": contraparte}, "cadenas", unidad, sentido, descripcion, tipo="cuentas",
                 ciiu="C" if actividad == "C" else "todas", escala="manufactura" if actividad == "C" else "economia",
                 base="sti-public")


def _msti(kpi, columna, medida, unidad_sdmx, unidad, sentido, descripcion, tabla="innovacion", plano="facto",
          ciiu="todas (sector empresas)", escala="economia"):
    """OCDE Main Science and Technology Indicators: países OCDE y 9 asociados (ARG, CHN, RUS, SGP, TWN, ZAF...)."""
    return _ocde(kpi, columna, "OECD.STI.STP,DSD_MSTI@DF_MSTI,", f".A.{medida}.{unidad_sdmx}..",
                 {"MEASURE": medida, "UNIT_MEASURE": unidad_sdmx}, tabla, unidad, sentido, descripcion,
                 plano=plano, ciiu=ciiu, escala=escala)


def _oit(kpi, columna, indicador, filtro, tabla, unidad, sentido, descripcion, **extra):
    """OIT ILOSTAT (rplumber.ilo.org). `filtro`: classif1 en orden de preferencia (CIIU 4 antes que CIIU 3)."""
    return _v(kpi, columna, "OIT", indicador, tabla, unidad, sentido, extra.pop("tipo", "encuesta"), "facto",
              "manufactura", "C (rev. 4) o D (rev. 3)", descripcion, filtro=filtro, **extra)


def _eu(kpi, columna, dataset, filtro, tabla, unidad, sentido, descripcion, tipo="registro", escala="manufactura",
        ciiu="C", **extra):
    """Eurostat (UE, AELC y candidatos); geo en ISO-2 de Eurostat."""
    return _v(kpi, columna, "EUROSTAT", dataset, tabla, unidad, sentido, tipo, "facto", escala, ciiu, descripcion,
              filtro=filtro, **extra)


def _owid(kpi, columna, slug, columna_owid, tabla, unidad, sentido, descripcion, tipo="registro", plano="facto",
          escala="manufactura", ciiu="C", **extra):
    """Our World in Data (republica ODS de la ONU, IFR, OEC, Banco Mundial, Global Carbon Project)."""
    return _v(kpi, columna, "OWID", slug, tabla, unidad, sentido, tipo, plano, escala, ciiu, descripcion,
              columna_owid=columna_owid, **extra)


# ---------------------------------------------------------------------------
# Comtrade: agregados de comercio físico por capítulo/partida del SA (cálculo en extraer_industria.py)
# ---------------------------------------------------------------------------
# grupo -> (códigos SA, descripción). Se bajan importaciones (M) y exportaciones (X) al mundo (socio 0).
GRUPOS_COMTRADE = {
    "bienes_capital": ("84,85,90", "maquinaria y aparatos mecánicos (84), máquinas y material eléctrico (85) e "
                                   "instrumentos de óptica, medida y control (90)"),
    "semiconductores": ("8541,8542", "dispositivos semiconductores, celdas fotovoltaicas y LED (8541) y circuitos "
                                     "integrados (8542)"),
    "tierras_raras": ("2805,2846", "metales de tierras raras, escandio e itrio (2805) y sus compuestos (2846)"),
    "quimicos_basicos": ("28,29", "químicos inorgánicos (28) y orgánicos (29)"),
    "metales_especiales": ("81", "otros metales comunes y cermets: tungsteno, molibdeno, tantalio, cobalto, "
                                 "titanio, magnesio, galio, germanio, etc. (81)"),
    "bienes_cbam": ("72,73,76,2523,2808,2814,3102,3105", "bienes del Mecanismo de Ajuste en Frontera por Carbono "
                                                       "de la UE: hierro y acero (72, 73), aluminio (76), cemento "
                                                       "(2523), fertilizantes y amoníaco (2808, 2814, 3102, 3105)"),
}
# Años bajados de Comtrade (API pública sin clave, una consulta por año, grupo y flujo): para ver la evolución a
# 5, 10 y 20 años sin bajar todos los años.
ANIOS_COMTRADE = [2004, 2009] + list(range(2014, 2025))

# ---------------------------------------------------------------------------
# Variables que se bajan
# ---------------------------------------------------------------------------
VARIABLES_DESCARGA = [
    # ===== Dimensión 1. Complejidad y estructura =====
    _owid(1, "complejidad_economica_ranking_oec", "economic-complexity-rankings",
          "oec_eci_ranking__observatory_of_economic_complexity__2016", "estructura", "puesto (1 = más complejo)", -1,
          "Ranking del Índice de Complejidad Económica (OEC/MIT, edición 2016, exportaciones SA a 4 dígitos)",
          tipo="indice", escala="comercio_sa", ciiu="SA 4 dígitos (exportaciones de bienes)"),
    _bm(1, "exportaciones_manufacturas_pct_mercancias", "TX.VAL.MANF.ZS.UN", "estructura",
        "% de las exportaciones de mercancías", +1,
        "Exportaciones de manufacturas (CUCI 5, 6, 7 y 8 sin 68) sobre exportaciones de mercancías",
        tipo="comercio", escala="comercio_sa", ciiu="CUCI rev. 3: 5-8 sin 68"),
    _bm([1, 3], "exportaciones_tec_media_alta_pct_manuf", "TX.MNF.TECH.ZS.UN", "estructura",
        "% de las exportaciones manufactureras", +1,
        "Exportaciones de tecnología media y alta (clasificación de Lall) sobre exportaciones manufactureras",
        tipo="comercio", escala="comercio_sa", ciiu="CUCI rev. 3 (Lall)"),
    _bm(1, "exportaciones_bienes_tic_pct", "TX.VAL.ICTG.ZS.UN", "estructura", "% de las exportaciones de bienes", 0,
        "Exportaciones de bienes TIC (computadoras, comunicaciones, componentes electrónicos) sobre exportaciones de "
        "bienes; alto puede ser ensamblaje (ver KPI 4 y 8)", tipo="comercio", escala="comercio_sa",
        ciiu="SA (definición OCDE de bienes TIC)"),
    # ===== KPI 2. Transformación física y agregación de valor en origen =====
    _bm(2, "valor_agregado_manufactura_usd2015", "NV.IND.MANF.KD", "estructura", "US$ constantes de 2015", 0,
        "Valor agregado manufacturero (VAM) a precios constantes: denominador de intensidades y productividad, no "
        "indicador en sí", tipo="registro", ciiu="C"),
    _bm(2, "vam_per_capita_usd2015", "NV.IND.MANF.KD", "estructura", "US$ constantes de 2015 por habitante", +1,
        "ODS 9.2.1: valor agregado manufacturero por habitante (VAM / población, calculado con SP.POP.TOTL)",
        per_capita=True),
    _owid([2, 25], "empleo_manufacturero_pct_ods922", "manufacturing-share-of-total-employment",
          "_9_2_2__sl_tlf_manf", "estructura", "% del empleo total", 0,
          "ODS 9.2.2: empleo manufacturero sobre el empleo total (OIT)", tipo="encuesta"),
    _bm(2, "exportaciones_alimentos_pct_mercancias", "TX.VAL.FOOD.ZS.UN", "estructura",
        "% de las exportaciones de mercancías", 0, "Alimentos (CUCI 0, 1, 4 y 22) sobre exportaciones de mercancías",
        tipo="comercio", escala="comercio_sa", ciiu="CUCI 0, 1, 4, 22"),
    _bm(2, "exportaciones_materias_primas_agricolas_pct", "TX.VAL.AGRI.ZS.UN", "estructura",
        "% de las exportaciones de mercancías", -1, "Materias primas agrícolas (CUCI 2 sin 22, 27, 28)",
        tipo="comercio", escala="comercio_sa", ciiu="CUCI 2"),
    _bm(2, "exportaciones_combustibles_pct_mercancias", "TX.VAL.FUEL.ZS.UN", "estructura",
        "% de las exportaciones de mercancías", -1, "Combustibles (CUCI 3)", tipo="comercio", escala="comercio_sa",
        ciiu="CUCI 3"),
    _bm(2, "exportaciones_minerales_metales_pct_mercancias", "TX.VAL.MMTL.ZS.UN", "estructura",
        "% de las exportaciones de mercancías", -1, "Minerales y metales (CUCI 27, 28 y 68)", tipo="comercio",
        escala="comercio_sa", ciiu="CUCI 27, 28, 68"),
    _tiva([2, 4], "valor_agregado_sobre_produccion_manuf_pct", "VALU_PROD", "C", "PT_PROD_VAL",
          "% del valor bruto de producción", +1,
          "TiVA: valor agregado sobre valor bruto de producción de la manufactura (cuánto de lo que sale de planta "
          "se transforma dentro del país)"),
    # ===== KPI 3. Media y alta tecnología =====
    _bm(3, "va_tec_media_alta_pct_vam", "NV.MNF.TECH.ZS.UN", "estructura", "% del valor agregado manufacturero", +1,
        "ODS 9.b.1: valor agregado de industrias de tecnología media y alta (CIIU 20, 21, 26-30 sin 301) sobre el "
        "VAM (ONUDI)", ciiu="C20-C30 (sin C301)"),
    _bm([3, 1], "va_maquinaria_transporte_pct_vam", "NV.MNF.MTRN.ZS.UN", "estructura",
        "% del valor agregado manufacturero", +1, "Maquinaria y equipo de transporte (CIIU 28-30) sobre el VAM",
        ciiu="C28-C30"),
    _bm([3, 1], "va_quimica_pct_vam", "NV.MNF.CHEM.ZS.UN", "estructura", "% del valor agregado manufacturero", 0,
        "Química y farmacéutica (CIIU 20-21) sobre el VAM", ciiu="C20-C21"),
    _bm([3, 1, 2], "va_alimentos_bebidas_tabaco_pct_vam", "NV.MNF.FBTO.ZS.UN", "estructura",
        "% del valor agregado manufacturero", 0, "Alimentos, bebidas y tabaco (CIIU 10-12) sobre el VAM",
        ciiu="C10-C12"),
    _bm([3, 1], "va_textil_confeccion_pct_vam", "NV.MNF.TXTL.ZS.UN", "estructura",
        "% del valor agregado manufacturero", 0, "Textiles y confecciones (CIIU 13-14) sobre el VAM",
        ciiu="C13-C14"),
    _bm([3, 1], "va_otras_manufacturas_pct_vam", "NV.MNF.OTHR.ZS.UN", "estructura",
        "% del valor agregado manufacturero", 0, "Resto de la manufactura sobre el VAM", ciiu="C resto"),

    # ===== Dimensión 2. Cadenas de valor y proveedores =====
    _tiva([4, 5], "contenido_nacional_export_manuf_pct", "EXGR_DVA", "C", "PT_EXGR",
          "% de las exportaciones brutas manufactureras", +1,
          "TiVA: valor agregado nacional contenido en las exportaciones manufactureras (integración nacional)"),
    _tiva([4, 6], "servicios_nacionales_en_export_manuf_pct", "EXGR_SERV_DVA", "C", "PT_EXGR",
          "% de las exportaciones brutas manufactureras", +1,
          "TiVA: valor agregado de servicios nacionales en las exportaciones manufactureras (servicificación "
          "industrial: ingeniería, logística, software)"),
    _tiva([6, 5], "participacion_cgv_hacia_atras_manuf_pct", "EXGR_FVA", "C", "PT_EXGR",
          "% de las exportaciones brutas manufactureras", 0,
          "TiVA: valor agregado extranjero en las exportaciones manufactureras (participación en cadenas globales "
          "hacia atrás; alto con bajo contenido nacional = ensamblaje)"),
    _tiva(6, "participacion_cgv_hacia_adelante_manuf_pct", "FEXGR_DVA", "C", "PT_EXGR_T",
          "% de las exportaciones brutas totales", 0,
          "TiVA: valor agregado nacional de la manufactura incorporado en exportaciones de terceros países "
          "(participación hacia adelante: proveedor de insumos de otras cadenas)"),
    _es([5, 7], "empresas_insumos_importados_pct", "IC.FRM.TRD.TR11", "cadenas", "% de empresas", 0,
        "Empresas que usan insumos o materiales de origen extranjero"),
    _es([5, 8], "insumos_origen_extranjero_pct", "IC.FRM.TRD.TR8", "cadenas", "% del total de insumos", -1,
        "Proporción de los insumos de las empresas que son de origen extranjero (complemento: integración local)"),
    _es(6, "empresas_exportadoras_directas_indirectas_pct", "IC.FRM.TRD.TR17", "cadenas", "% de empresas", +1,
        "Empresas que exportan directa o indirectamente al menos 10 % de sus ventas"),
    _es(6, "ventas_exportadas_directamente_pct", "IC.FRM.TRD.TR5", "cadenas", "% de las ventas", +1,
        "Proporción de las ventas exportadas directamente"),

    # ===== Dimensión 3. Autonomía de insumos y soberanía tecnológica =====
    _es([7, 9], "empresas_tecnologia_licenciada_extranjera_pct", "IC.FRM.INNOV.T4", "insumos", "% de empresas", 0,
        "Empresas que usan tecnología con licencia de empresas extranjeras (difusión vs dependencia)"),
    _ocde([8, 30], "restricciones_export_materias_primas_criticas_n", "OECD.TAD.ADM,DSD_QDD_TAD_EXP_RESTRIC@"
          "DF_QDD_TAD_EXP_RESTRIC,", "....DIR+ADD", {}, "insumos", "productos SA 6 con alguna restricción", 0,
          "OCDE: cantidad de productos (SA 6 dígitos) de materias primas industriales críticas con alguna "
          "restricción a la exportación vigente impuesta por el país (impuestos, licencias, cupos, prohibiciones)",
          tipo="politica", plano="iure", escala="comercio_sa", ciiu="SA 6 dígitos (materias primas críticas)",
          conteo=True),
    _bm(9, "pagos_propiedad_intelectual_usd", "BM.GSR.ROYL.CD", "insumos", "US$ corrientes", 0,
        "Cargos por uso de propiedad intelectual pagados al exterior (licencias, regalías, franquicias)",
        escala="economia", ciiu="servicios (balanza de pagos)"),
    _bm(9, "cobros_propiedad_intelectual_usd", "BX.GSR.ROYL.CD", "insumos", "US$ corrientes", +1,
        "Cargos por uso de propiedad intelectual cobrados al exterior", escala="economia",
        ciiu="servicios (balanza de pagos)"),
    _owid(9, "patentes_solicitudes_por_millon_hab", "patent-applications-per-million", None, "insumos",
          "solicitudes por millón de habitantes", +1,
          "Solicitudes de patente de residentes por millón de habitantes (OMPI vía Banco Mundial)", escala="economia",
          ciiu="todas"),
    _bm([9, 24], "disenos_industriales_residentes", "IP.IDS.RSCT", "insumos", "solicitudes", +1,
        "Solicitudes de diseño industrial de residentes (OMPI)", escala="economia", ciiu="todas"),
    _bm([9, 24], "disenos_industriales_no_residentes", "IP.IDS.NRCT", "insumos", "solicitudes", 0,
        "Solicitudes de diseño industrial de no residentes (OMPI)", escala="economia", ciiu="todas"),
    _msti(9, "familias_patentes_triadicas", "P_TRIAD", "PATN", "familias de patentes", +1,
          "Familias de patentes triádicas (EPO, JPO y USPTO) por país del inventor: invención de frontera",
          tabla="insumos"),
    _msti(9, "berd_financiado_exterior_pct", "B_FA", "PT_BERD", "% del gasto en I+D empresarial", 0,
          "I+D empresarial financiada desde el exterior (casas matrices y clientes extranjeros)", tabla="insumos"),

    # ===== Dimensión 4. Capacidad instalada, automatización, parques =====
    _es(10, "utilizacion_capacidad_instalada_pct", "IC.FRM.INNOV.T3", "capacidad", "% de la capacidad", 0,
        "Enterprise Surveys: uso de la capacidad instalada (producción sobre producción máxima posible) de las "
        "empresas manufactureras"),
    _eu(10, "utilizacion_capacidad_manuf_eurostat_pct", "ei_bsin_q_r2", {"indic": "BS-ICU-PC", "s_adj": "NSA"},
        "capacidad", "% de la capacidad", 0,
        "Encuesta de coyuntura de la Comisión Europea: utilización de la capacidad en la manufactura (promedio "
        "anual de los cuatro trimestres)", tipo="encuesta", trimestral=True),
    _owid(11, "densidad_robots_por_1000_ocupados", "industrial-robots-in-operation-per-1000-employees",
          "robot_density", "capacidad", "robots industriales por 1.000 ocupados", +1,
          "Stock operativo de robots industriales por cada 1.000 ocupados en la manufactura (IFR vía AI Index)",
          tipo="registro"),
    _eu(11, "empresas_ia_procesos_produccion_pct", "isoc_eb_ai", {"indic_is": "E_AI_PPP", "unit": "PC_ENT",
                                                                  "size_emp": "GE10"},
        "capacidad", "% de empresas (10+ ocupados)", +1,
        "Empresas que usan inteligencia artificial en procesos de producción (todas las actividades sin "
        "agro, minería ni finanzas)", tipo="encuesta", escala="economia", ciiu="C-S sin K"),
    _eu(11, "empresas_robots_autonomos_ia_pct", "isoc_eb_ai", {"indic_is": "E_AI_TAR", "unit": "PC_ENT",
                                                               "size_emp": "GE10"},
        "capacidad", "% de empresas (10+ ocupados)", +1,
        "Empresas que usan IA para movimiento autónomo de máquinas (robots autónomos, vehículos, drones)",
        tipo="encuesta", escala="economia", ciiu="C-S sin K"),
    _es([12, 30], "empresas_con_generador_pct", "IC.FRM.INFRA.IN9", "capacidad", "% de empresas", -1,
        "Empresas que poseen o comparten un generador eléctrico (suministro de red poco confiable)"),
    _es([12, 30], "electricidad_de_generador_propio_pct", "IC.FRM.INFRA.IN10_C", "capacidad",
        "% de la electricidad usada", -1, "Si usa generador, proporción de la electricidad que viene de él"),
    _es([12, 30], "perdidas_por_cortes_electricos_pct_ventas", "IC.FRM.INFRA.IN4_C", "capacidad",
        "% de las ventas anuales", -1, "Si hubo cortes, pérdidas por cortes eléctricos sobre las ventas anuales"),

    # ===== Dimensión 5. Energía, agua y descarbonización =====
    _owid(13, "intensidad_energetica_industria_mj_usd", "energy-intensity-by-sector",
          "energy_intensity_of_industrial_sector__mj_2011_usd_ppp", "ambiente", "MJ por US$ PPA de 2011", -1,
          "Intensidad energética del sector industrial (ODS 7.3.1 desagregado; Banco Mundial/AIE, hasta 2012)",
          escala="industria", ciiu="B-F"),
    _eu([13, 14], "energia_final_industria_tj", "nrg_bal_c", {"nrg_bal": "FC_IND_E", "siec": "TOTAL", "unit": "TJ"},
        "ambiente", "TJ", 0, "Balance energético: consumo final de energía de la industria", escala="industria",
        ciiu="B-C (sin sector energía)"),
    _eu(14, "energia_final_industria_electricidad_tj", "nrg_bal_c",
        {"nrg_bal": "FC_IND_E", "siec": "E7000", "unit": "TJ"}, "ambiente", "TJ", 0,
        "Consumo final de electricidad de la industria (para la tasa de electrificación)", escala="industria",
        ciiu="B-C"),
    _eu(14, "energia_final_industria_renovables_tj", "nrg_bal_c",
        {"nrg_bal": "FC_IND_E", "siec": "RA000", "unit": "TJ"}, "ambiente", "TJ", 0,
        "Consumo final directo de renovables y biocombustibles de la industria", escala="industria", ciiu="B-C"),
    _eu(14, "energia_final_industria_carbon_tj", "nrg_bal_c",
        {"nrg_bal": "FC_IND_E", "siec": "C0000X0350-0370", "unit": "TJ"}, "ambiente", "TJ", 0,
        "Consumo final de combustibles fósiles sólidos (carbón) de la industria", escala="industria", ciiu="B-C"),
    _bm(13, "extraccion_agua_industria_pct", "ER.H2O.FWIN.ZS", "ambiente",
        "% de la extracción total de agua dulce", 0, "Extracción anual de agua dulce de la industria (FAO AQUASTAT)",
        escala="industria", ciiu="B-F (incluye refrigeración de centrales)", tipo="modelado"),
    _owid(13, "extraccion_agua_industria_m3", "industrial-water-withdrawal", "industrial_water_withdrawal",
          "ambiente", "m³ por año", 0, "Extracción anual de agua de la industria (FAO AQUASTAT)", escala="industria",
          ciiu="B-F", tipo="modelado"),
    _bm(15, "co2_combustion_industrial_mt", "EN.GHG.CO2.IC.MT.CE.AR5", "ambiente", "Mt CO2", -1,
        "CO2 de la combustión industrial (energía usada en manufactura y construcción; EDGAR)",
        escala="industria", ciiu="C y F", tipo="modelado"),
    _bm(15, "co2_procesos_industriales_mt", "EN.GHG.CO2.IP.MT.CE.AR5", "ambiente", "Mt CO2", -1,
        "CO2 de procesos industriales (cemento, acero, química: emisiones no energéticas; EDGAR)",
        escala="industria", ciiu="C", tipo="modelado"),
    _bm(15, "gases_fluorados_procesos_industriales_mtco2e", "EN.GHG.FGAS.IP.MT.CE.AR5", "ambiente", "Mt CO2e", -1,
        "Gases fluorados de procesos industriales (EDGAR)", escala="industria", ciiu="C", tipo="modelado"),
    _owid(15, "co2_cemento_t", "annual-co2-cement", "emissions_from_cement", "ambiente", "t CO2", -1,
          "CO2 de la producción de cemento (Global Carbon Project)", escala="industria", ciiu="C235",
          tipo="modelado"),
    _owid(15, "precio_carbono_ponderado_usd_t", "emissions-weighted-carbon-price",
          "price_with_tax_weighted_by_share_of_co2", "ambiente", "US$ por t CO2", +1,
          "Precio del carbono (impuestos y mercados) ponderado por la cobertura de emisiones (Dolphin y otros)",
          tipo="politica", plano="mixto", escala="economia", ciiu="todas"),
    _owid(15, "es_mercado_emisiones_ets", "carbon-emissions-trading-system", "ets", "ambiente", "1/0", +1,
          "Hay un sistema de comercio de emisiones nacional o supranacional que cubre al país (1 = sí)",
          tipo="politica", plano="iure", escala="economia", ciiu="todas", texto_a_1=("ETS",)),

    # ===== Dimensión 6. Innovación, I+D aplicada y extensión =====
    _ocde(16, "empresas_innovadoras_cooperan_universidades_pct", "OECD.STI.STP,DSD_INNOSTAT@DF_INNOCOOP,",
          ".INN_COOP_UNIV.PT_ENT_INN_SUB.C+BTE_G46_H_J_K_M71T73......",
          {"ACTIVITY": "C", "SIZE_CLASS": "_T"}, "innovacion", "% de las empresas con actividad innovadora", +1,
          "Encuestas de innovación (CIS y equivalentes): empresas manufactureras con actividad innovadora que "
          "cooperan con universidades u otras instituciones de educación superior (año = fin del período de 3 años)",
          tipo="encuesta"),
    _ocde(16, "pymes_innovadoras_cooperan_universidades_pct", "OECD.STI.STP,DSD_INNOSTAT@DF_INNOCOOP,",
          ".INN_COOP_UNIV.PT_ENT_INN_SUB.C+BTE_G46_H_J_K_M71T73......",
          {"ACTIVITY": "BTE_G46_H_J_K_M71T73", "SIZE_CLASS": "S10T249"}, "innovacion",
          "% de las empresas con actividad innovadora", +1,
          "Igual, pymes de 10 a 249 ocupados del núcleo de la encuesta (industria y servicios seleccionados: la "
          "OCDE no publica tamaño solo para la manufactura)", tipo="encuesta", escala="economia",
          ciiu="B-E, G46, H, J, K, M71-M73"),
    _ocde(16, "grandes_innovadoras_cooperan_universidades_pct", "OECD.STI.STP,DSD_INNOSTAT@DF_INNOCOOP,",
          ".INN_COOP_UNIV.PT_ENT_INN_SUB.C+BTE_G46_H_J_K_M71T73......",
          {"ACTIVITY": "BTE_G46_H_J_K_M71T73", "SIZE_CLASS": "S_GE250"}, "innovacion",
          "% de las empresas con actividad innovadora", +1,
          "Igual, grandes empresas de 250 o más ocupados del núcleo de la encuesta", tipo="encuesta",
          escala="economia", ciiu="B-E, G46, H, J, K, M71-M73"),
    _msti(16, "herd_financiado_empresas_pct", "H_FB", "PT_HERD", "% del gasto en I+D universitario", +1,
          "I+D de la educación superior financiada por empresas (vínculo universidad-industria con dinero)"),
    _msti(16, "goverd_financiado_empresas_pct", "GV_FB", "PT_GOVERD", "% del gasto en I+D de organismos públicos",
          +1, "I+D de institutos públicos financiada por empresas (institutos tecnológicos al servicio de planta)"),
    _msti(17, "berd_pct_pib", "B", "PT_B1GQ", "% del PIB", +1,
          "Gasto en I+D ejecutado por empresas (BERD) en proporción del PIB: intensidad de I+D empresarial"),
    _msti(17, "berd_manufactura_pct_berd", "B_MANUF", "PT_BERD", "% del gasto en I+D empresarial", 0,
          "Parte del gasto en I+D empresarial que ejecutan las industrias manufactureras", ciiu="C",
          escala="manufactura"),
    _msti(17, "investigadores_empresas_pct_total", "B_RS", "PT_RSH", "% de los investigadores (EJC)", +1,
          "Investigadores que trabajan en empresas sobre el total de investigadores (equivalente jornada completa)"),
    _bm(17, "investigadores_id_por_millon", "SP.POP.SCIE.RD.P6", "innovacion", "por millón de habitantes", +1,
        "Investigadores en I+D por millón de habitantes (UNESCO)", escala="economia", ciiu="todas"),
    _bm([17, 26], "tecnicos_id_por_millon", "SP.POP.TECH.RD.P6", "innovacion", "por millón de habitantes", +1,
        "Técnicos en I+D por millón de habitantes (UNESCO)", escala="economia", ciiu="todas"),
    _es(17, "empresas_gastan_id_pct", "IC.FRM.INNOV.T10", "innovacion", "% de empresas", +1,
        "Enterprise Surveys: empresas que gastan en I+D"),
    _es(17, "empresas_innovacion_proceso_pct", "IC.FRM.INNOV.T9", "innovacion", "% de empresas", +1,
        "Enterprise Surveys: empresas que introdujeron una innovación de proceso"),
    _ocde(18, "empresas_apoyo_publico_innovacion_pct", "OECD.STI.STP,DSD_INNOSTAT@DF_INNOSUPP,",
          ".ENT_SUPP.PT_ENT_SUB.C+BTE_G46_H_J_K_M71T73......", {"ACTIVITY": "C", "SIZE_CLASS": "_T"},
          "innovacion", "% de las empresas de la población de la encuesta", +1,
          "Empresas manufactureras que recibieron apoyo financiero público (subsidio, crédito, garantía o "
          "beneficio fiscal) para actividades de innovación", tipo="encuesta", plano="mixto"),
    _ocde(18, "pymes_apoyo_publico_innovacion_pct", "OECD.STI.STP,DSD_INNOSTAT@DF_INNOSUPP,",
          ".ENT_SUPP.PT_ENT_SUB.C+BTE_G46_H_J_K_M71T73......",
          {"ACTIVITY": "BTE_G46_H_J_K_M71T73", "SIZE_CLASS": "S10T249"}, "innovacion",
          "% de las empresas de la población de la encuesta", +1,
          "Igual, pymes de 10 a 249 ocupados del núcleo de la encuesta (alcance de la extensión hacia pymes)",
          tipo="encuesta", plano="mixto", escala="economia", ciiu="B-E, G46, H, J, K, M71-M73"),
    _ocde(18, "grandes_apoyo_publico_innovacion_pct", "OECD.STI.STP,DSD_INNOSTAT@DF_INNOSUPP,",
          ".ENT_SUPP.PT_ENT_SUB.C+BTE_G46_H_J_K_M71T73......",
          {"ACTIVITY": "BTE_G46_H_J_K_M71T73", "SIZE_CLASS": "S_GE250"}, "innovacion",
          "% de las empresas de la población de la encuesta", 0,
          "Igual, grandes empresas de 250 o más ocupados (para la brecha pyme-grande)", tipo="encuesta",
          plano="mixto", escala="economia", ciiu="B-E, G46, H, J, K, M71-M73"),
    _msti([18, 29], "berd_financiado_estado_pct", "B_FG", "PT_BERD", "% del gasto en I+D empresarial", 0,
          "I+D empresarial financiada por el Estado (subsidios, contratos, compras de I+D)", plano="mixto"),
    _ocde(29, "apoyo_fiscal_id_pct_pib", "OECD.STI.STP,DSD_RDTAX@DF_RDTAX,", "all",
          {"MEASURE": "RDTAX", "UNIT_MEASURE": "PT_B1GQ"}, "innovacion", "% del PIB", 0,
          "Gasto tributario en incentivos fiscales a la I+D empresarial", tipo="registro", plano="iure",
          escala="economia", ciiu="todas"),
    _ocde(29, "apoyo_directo_id_empresas_pct_pib", "OECD.STI.STP,DSD_RDTAX@DF_RDTAX,", "all",
          {"MEASURE": "DF", "UNIT_MEASURE": "PT_B1GQ"}, "innovacion", "% del PIB", 0,
          "Financiamiento público directo de la I+D empresarial (subsidios, préstamos, compras)", tipo="registro",
          plano="mixto", escala="economia", ciiu="todas"),

    # ===== Dimensión 8. Economía circular y gestión ambiental =====
    _eu(22, "tasa_uso_circular_materiales_pct", "env_ac_cur", {"unit": "PC"}, "ambiente",
        "% del uso de materiales", +1, "Tasa de uso circular de materiales (material reciclado que vuelve a la "
                                      "economía sobre el uso total de materiales)", escala="economia",
        ciiu="todas"),
    _ocde(22, "residuos_manufactura_t", "OECD.ENV.EPI,DSD_WSECTOR@DF_WSECTOR,", "all",
          {"MEASURE": "TOTAL", "ACTIVITY": "C", "UNIT_MEASURE": "T"}, "ambiente", "toneladas", -1,
          "Residuos generados por la industria manufacturera"),
    _owid([22, 24], "raee_tasa_reciclaje_pct", "electronic-waste-recycling-rate", "_12_5_1__en_ewt_rcyr",
          "ambiente", "% de los RAEE generados", +1, "ODS 12.5.1: residuos electrónicos reciclados sobre generados",
          escala="economia", ciiu="todas"),
    _owid(22, "consumo_material_domestico_kg_usd", "domestic-material-consumption-per-unit-of-gdp",
          "_12_2_2__en_mat_domcmpg__total_or_no_breakdown", "ambiente", "kg por US$ de PIB (2015)", -1,
          "ODS 12.2.2: consumo material doméstico por unidad de producto (intensidad material)",
          escala="economia", ciiu="todas", tipo="modelado"),
    _owid(23, "aguas_residuales_industriales_tratadas_pct", "share-of-industrial-wastewater-which-is-treated",
          "_6_3_1__en_wwt_treatr__industries", "ambiente", "% de las aguas residuales industriales", +1,
          "ODS 6.3.1: aguas residuales industriales tratadas de forma segura", escala="industria", ciiu="B-E",
          rango=(0, 100)),

    # ===== Dimensión 9. Tejido empresarial y capital humano técnico =====
    _owid(25, "pequenas_industrias_pct_va_industrial", "small-scale-industries-share",
          "_9_3_1__nv_ind_ssis__manufacturing", "tejido", "% del valor agregado manufacturero", 0,
          "ODS 9.3.1: participación de las pequeñas industrias en el valor agregado manufacturero (ONUDI)"),
    _owid(25, "pequenas_industrias_con_credito_pct", "smalsmall-scale-industries-loan", "_9_3_2__fc_acc_ssid",
          "tejido", "% de las pequeñas industrias", +1,
          "ODS 9.3.2: pequeñas industrias con préstamo o línea de crédito (Enterprise Surveys)", tipo="encuesta"),
    _ocde(25, "tasa_natalidad_empresas_manuf_pct", "OECD.SDD.TPS,DSD_SDBSBD_ISIC4@DF_BD_B_D,", "A..ENT.C._T.Y_LT1+_T..B+D.PT_ENT",
          {"MEASURE": "ENT", "ACTIVITY": "C", "SIZE_CLASS": "_T", "AGE": "Y_LT1", "BUSINESS_STAGE": "B",
           "UNIT_MEASURE": "PT_ENT"}, "tejido", "% de las empresas activas", +1,
          "Demografía empresarial: nacimientos de empresas manufactureras sobre las activas"),
    _ocde(25, "tasa_mortalidad_empresas_manuf_pct", "OECD.SDD.TPS,DSD_SDBSBD_ISIC4@DF_BD_B_D,", "A..ENT.C._T.Y_LT1+_T..B+D.PT_ENT",
          {"MEASURE": "ENT", "ACTIVITY": "C", "SIZE_CLASS": "_T", "AGE": "_T", "BUSINESS_STAGE": "D",
           "UNIT_MEASURE": "PT_ENT"}, "tejido", "% de las empresas activas", -1,
          "Demografía empresarial: cierres de empresas manufactureras sobre las activas"),
    _ocde(25, "empresas_alto_crecimiento_manuf_pct", "OECD.SDD.TPS,DSD_SDBSBD_ISIC4@DF_BD_EMP_HG,", "A..ENT.C.S_GE10._T..HGE10.PT_ENT10",
          {"MEASURE": "ENT", "ACTIVITY": "C", "SIZE_CLASS": "S_GE10", "AGE": "_T", "BUSINESS_STAGE": "HGE10",
           "UNIT_MEASURE": "PT_ENT10"}, "tejido", "% de las empresas con 10+ empleados", +1,
          "Empresas manufactureras de crecimiento medio-alto (empleo +10 % anual durante 3 años; incluye gacelas)"),
    _eu(25, "va_manuf_grandes_empresas_pct", "sbs_sc_ovw", {"nace_r2": "C", "indic_sbs": "AV_MFG_PC",
                                                           "size_emp": "GE250"},
        "tejido", "% del valor agregado manufacturero", 0,
        "Estadísticas estructurales de empresas: parte del valor agregado manufacturero que generan las empresas "
        "de 250 o más ocupados (el resto es de pymes)"),
    _eu(25, "productividad_manuf_grandes_miles_eur", "sbs_sc_ovw", {"nace_r2": "C", "indic_sbs": "LABPRY_TEUR",
                                                                   "size_emp": "GE250"},
        "tejido", "miles de euros por ocupado", +1, "Productividad aparente (VA por ocupado) de las manufactureras "
                                                   "de 250 o más ocupados"),
    _eu(25, "productividad_manuf_pymes_10_49_miles_eur", "sbs_sc_ovw",
        {"nace_r2": "C", "indic_sbs": "LABPRY_TEUR", "size_emp": "10-19"}, "tejido", "miles de euros por ocupado",
        +1, "Productividad aparente de las manufactureras de 10 a 19 ocupados (pequeñas)"),
    _oit(25, "informalidad_empleo_manufactura_pct", "EMP_NIFL_ECO_OCU_RT_A",
         {"classif1": ["ECO_AGGREGATE_MAN"], "classif2": ["OCU_SKILL_TOTAL", "OCU_ISCO08_TOTAL"]}, "tejido",
         "% del empleo manufacturero", -1, "Empleo informal en la manufactura (OIT, encuestas de hogares)"),
    _oit([26, 27], "empleo_manufactura_miles", "EMP_TEMP_SEX_ECO_NB_A",
         {"classif1": ["ECO_AGGREGATE_MAN"], "sex": ["SEX_T"]}, "tejido", "miles de ocupados", 0,
         "Ocupados en la manufactura (encuestas de hogares)"),
    _oit(27, "horas_semanales_manufactura", "HOW_TEMP_SEX_ECO_NB_A",
         {"classif1": ["ECO_AGGREGATE_MAN"], "sex": ["SEX_T"]}, "tejido", "horas por semana", 0,
         "Horas efectivamente trabajadas por semana por ocupado en la manufactura"),
    _oit(27, "lesiones_fatales_manufactura_x100k", "INJ_FATL_ECO_RT_A",
         {"classif1": ["ECO_ISIC4_C", "ECO_ISIC3_D"]}, "tejido", "por 100.000 trabajadores", -1,
         "Lesiones profesionales mortales en la manufactura por 100.000 trabajadores (registros de seguros y "
         "de inspección)", tipo="registro"),
    _oit(27, "lesiones_no_fatales_manufactura_x100k", "INJ_NFTL_ECO_RT_A",
         {"classif1": ["ECO_ISIC4_C", "ECO_ISIC3_D"]}, "tejido", "por 100.000 trabajadores", -1,
         "Lesiones profesionales no mortales en la manufactura por 100.000 trabajadores", tipo="registro"),
    _es(26, "empresas_capacitacion_formal_pct", "IC.FRM.WRKF.WK1", "tejido", "% de empresas", +1,
        "Empresas que ofrecen capacitación formal a sus empleados"),
    _es(26, "trabajadores_con_capacitacion_formal_pct", "IC.FRM.WRKF.WK2", "tejido", "% de los trabajadores", +1,
        "Proporción de los trabajadores que recibieron capacitación formal"),
    _bm(29, "arancel_aplicado_manufacturas_pct", "TM.TAX.MANF.WM.AR.ZS", "estructura", "%", 0,
        "Arancel aplicado ponderado por comercio a productos manufacturados (protección efectiva nominal)",
        tipo="politica", plano="iure", escala="comercio_sa", ciiu="CUCI 5-8 sin 68"),
]

# Ocupaciones dentro de la manufactura (OIT EMP_TEMP_ECO_OCU_NB_A, ECO_AGGREGATE_MAN): % del empleo manufacturero.
OCUPACIONES_MANUFACTURA = {
    "profesionales_pct_empleo_manuf": ("OCU_ISCO08_2", +1, "Profesionales científicos e intelectuales (CIUO 2: "
                                                           "ingenieros, químicos, diseñadores)"),
    "tecnicos_pct_empleo_manuf": ("OCU_ISCO08_3", +1, "Técnicos y profesionales de nivel medio (CIUO 3)"),
    "oficiales_operarios_pct_empleo_manuf": ("OCU_ISCO08_7", 0, "Oficiales, operarios y artesanos de oficios "
                                                                "(CIUO 7: soldadores, matriceros, electricistas)"),
    "operadores_maquinas_pct_empleo_manuf": ("OCU_ISCO08_8", 0, "Operadores de instalaciones y máquinas y "
                                                                "ensambladores (CIUO 8)"),
    "ocupaciones_elementales_pct_empleo_manuf": ("OCU_ISCO08_9", -1, "Ocupaciones elementales (CIUO 9)"),
}

# Calculadas por extraer_industria.py con datos propios (quedan guardadas en las tablas): columna -> (KPI, tabla,
# unidad, sentido, fórmula)
CALCULADAS = {
    "exportaciones_primarias_pct_mercancias": (
        [2], "estructura", "% de las exportaciones de mercancías", -1,
        "alimentos + materias primas agrícolas + combustibles + minerales y metales (CUCI 0-4 y 68)"),
    "concentracion_ramas_vam_hhi": (
        [1], "estructura", "índice 0-10.000", -1,
        "Herfindahl-Hirschman sobre las 5 ramas del VAM del BM (alimentos, textil, química, maquinaria y "
        "transporte, otras): 2.000 = cinco ramas iguales, 10.000 = una sola rama"),
    "cobertura_propiedad_intelectual_cobros_pagos": (
        [9], "insumos", "cociente", +1, "cobros / pagos por uso de propiedad intelectual (1 = equilibrio)"),
    "productividad_manuf_brecha_pymes_grandes_pct": (
        [25, 27], "tejido", "% de la productividad de las grandes", +1,
        "100 × productividad de manufactureras de 10-19 ocupados / de 250+ (Eurostat)"),
    "brecha_cooperacion_universidad_grandes_pymes_pp": (
        [16, 25], "innovacion", "puntos porcentuales", -1,
        "cooperación con universidades de grandes − de pymes (núcleo de la encuesta de innovación)"),
    "brecha_apoyo_publico_grandes_pymes_pp": (
        [18, 25], "innovacion", "puntos porcentuales", -1,
        "apoyo público a la innovación de grandes − de pymes: alcance de la política hacia pymes"),
    "va_manuf_pymes_pct": ([25], "tejido", "% del valor agregado manufacturero", 0,
                           "100 − parte de las empresas de 250 o más ocupados"),
    "productividad_manuf_por_ocupado_usd2015": (
        [27], "tejido", "US$ de 2015 por ocupado", +1, "VAM constante / ocupados en manufactura (OIT)"),
    "productividad_manuf_por_hora_usd2015": (
        [27], "tejido", "US$ de 2015 por hora", +1,
        "VAM constante / (ocupados × horas semanales × 52): productividad por hora trabajada"),
    "electrificacion_industria_pct": ([14], "ambiente", "% del consumo final de la industria", +1,
                                      "100 × electricidad / consumo final de energía de la industria"),
    "renovables_directas_industria_pct": ([14], "ambiente", "% del consumo final de la industria", +1,
                                          "100 × renovables y biocombustibles / consumo final de la industria"),
    "carbon_industria_pct": ([14, 15], "ambiente", "% del consumo final de la industria", -1,
                             "100 × combustibles fósiles sólidos / consumo final de la industria"),
    "co2_industrial_total_mt": ([15], "ambiente", "Mt CO2", -1, "combustión industrial + procesos industriales"),
    "co2_industrial_por_vam_kg_usd": (
        [15, 13], "ambiente", "kg CO2 por US$ de 2015 de VAM", -1,
        "ODS 9.4.1 aproximado: (CO2 combustión + procesos industriales) / VAM constante (incluye construcción en "
        "la combustión)"),
    "residuos_manufactura_kg_por_1000usd_vam": (
        [22], "ambiente", "kg por 1.000 US$ de 2015 de VAM", -1, "residuos de la manufactura / VAM constante"),
}
for _col, (_cod, _s, _desc) in OCUPACIONES_MANUFACTURA.items():
    CALCULADAS[_col] = ([26], "tejido", "% del empleo manufacturero", _s,
                        f"{_desc} / ocupados en manufactura (OIT, empleo por actividad y ocupación)")
for _g, (_codigos, _desc) in GRUPOS_COMTRADE.items():
    if _g == "bienes_cbam":
        CALCULADAS["exportaciones_bienes_cbam_usd"] = ([15], "insumos", "US$ corrientes", 0,
                                                      f"Comtrade, exportaciones al mundo de {_desc}")
        CALCULADAS["exportaciones_bienes_cbam_pct"] = (
            [15, 30], "insumos", "% de las exportaciones de bienes", -1,
            "exportaciones de bienes CBAM / exportaciones totales de bienes (exposición a ajustes en frontera por "
            "carbono; a todo destino, no solo la UE)")
        continue
    _k = [7] if _g == "bienes_capital" else [8]
    CALCULADAS[f"importaciones_{_g}_usd"] = (_k, "insumos", "US$ corrientes", 0, f"Comtrade, importaciones de {_desc}")
    CALCULADAS[f"exportaciones_{_g}_usd"] = (_k, "insumos", "US$ corrientes", 0, f"Comtrade, exportaciones de {_desc}")
    CALCULADAS[f"dependencia_neta_{_g}"] = (
        _k + [30], "insumos", "índice −1 a +1", -1,
        "(importaciones − exportaciones) / (importaciones + exportaciones): +1 = todo importado, 0 = comercio "
        "equilibrado, −1 = exportador neto")
CALCULADAS["bienes_capital_pct_importaciones"] = (
    [7], "insumos", "% de las importaciones de bienes", 0, "importaciones SA 84+85+90 / importaciones totales")
CALCULADAS["cobertura_bienes_capital_x_m"] = (
    [7, 1], "insumos", "cociente", +1, "exportaciones / importaciones de bienes de capital SA 84+85+90")

# ---------------------------------------------------------------------------
# Variables que ya están en el proyecto (columna del panel -> (KPI, de dónde viene))
# ---------------------------------------------------------------------------
EXISTENTES = {
    "manufactura_pct_pib": ([2], "macroeconomia/ (hecho_pais_macro_actividad), BM NV.IND.MANF.ZS"),
    "exportaciones_alta_tecnologia_pct_manuf": ([3, 1], "macroeconomia/ (hecho_pais_macro_actividad)"),
    "diversificacion_exportaciones_theil": ([1], "macroeconomia/ (FMI, Theil de exportaciones)"),
    "hhi_importaciones_socios": ([8, 30], "macroeconomia/ (concentración de proveedores)"),
    "importaciones_netas_energia_pct_uso": ([30, 14], "macroeconomia/ (dependencia energética)"),
    "gasto_en_i_d_pct_pib": ([17], "fuentes_nuevas/ (pais_tecnologia_anual)"),
    "patentes_residentes": ([9], "estado_derecho/ (hecho_pais_jur_digital_internacional)"),
    "patentes_no_residentes": ([9], "estado_derecho/ (hecho_pais_jur_digital_internacional)"),
    "empresas_certificacion_calidad_pct": ([20, 19], "logistica_excom/ (Enterprise Surveys IC.FRM.INNOV.T1)"),
    "empresas_cortes_electricos_pct": ([12, 30], "logistica_excom/ (Enterprise Surveys)"),
    "empresas_cortes_electricos_por_mes": ([12, 30], "logistica_excom/ (Enterprise Surveys)"),
    "empresas_duracion_corte_electrico_h": ([12, 30], "logistica_excom/ (Enterprise Surveys)"),
    "saifi_cortes_cliente_anio": ([12, 30], "desarrollo_urbano/ (Doing Business, confiabilidad eléctrica)"),
    "conexion_electrica_dias": ([12], "desarrollo_urbano/ (Doing Business, obtener electricidad)"),
    "lcz_industria_pesada_pct": ([28], "desarrollo_urbano/ (GHSL, zona climática local 10 en centros urbanos)"),
    "cisi_energia": ([12, 30], "desarrollo_urbano/ (GHSL, infraestructura crítica de energía)"),
    "electricidad_renovable_pct": ([14], "fuentes_nuevas/ (pais_emisiones_energia)"),
    "energia_renovable_pct_consumo_final": ([14], "fuentes_nuevas/ (pais_emisiones_energia)"),
    "emisiones_gei_total_mtco2e": ([15], "fuentes_nuevas/ (pais_emisiones_energia)"),
    "raee_reciclados_kg_hab": ([22, 24], "logistica_excom/ (pais_logi_sostenibilidad)"),
    "lesiones_fatales_trabajo_x100k": ([27], "salud_epidemiologica/ (todas las actividades)"),
    "lesiones_no_fatales_trabajo_x100k": ([27], "salud_epidemiologica/ (todas las actividades)"),
    "formacion_bruta_capital_fmi_pct_pib": ([10], "macroeconomia/ (inversión total; solo como contexto de "
                                                  "reposición del parque)"),
}
# Conceptos que trabaja otro paso del proyecto (no se duplican)
OTROS_HILOS = {
    "graduados terciarios en ingeniería, manufactura y construcción (graduados_terciarios_ingenieria_manufactura_"
    "construccion_pct) y en ciencias (graduados_terciarios_ciencias_matematica_estadistica_pct)": (
        [26], "paso educativo (etl/educacion_sistema, hecho_pais_edu_*)"),
    "matrícula secundaria técnico-profesional (matricula_secundaria_tecnico_profesional_pct) y formación dual "
    "escuela-empresa (etp_secundaria_alta_con_trabajo_pct)": ([26], "paso educativo (etl/educacion_sistema)"),
    "uso de fertilizantes y plaguicidas, agua de riego, emisiones agrícolas (la producción de fertilizantes entra "
    "acá como química)": ([13, 15], "paso agroecológico (etl/agroecologia, hecho_pais_agro_*)"),
    "desempeño logístico, tiempos de aduana, conectividad marítima y aérea (LPI, Doing Business comercio)": (
        [6, 30], "paso logístico (etl/logistica_excom, hecho_pais_logi_*)"),
    "calidad regulatoria, Estado de derecho, cumplimiento de contratos y propiedad intelectual en la constitución": (
        [29, 9], "paso jurídico (etl/estado_derecho) y WGI en fuentes_nuevas"),
    "obtener electricidad, SAIDI/SAIFI, infraestructura crítica (CISI) y zonas industriales urbanas (LCZ 10)": (
        [12, 28, 30], "paso urbano (etl/desarrollo_urbano, hecho_pais_urb_*)"),
    "PM2.5 y mortalidad por contaminación del aire": ([23], "paso epidemiológico (etl/salud_epidemiologica)"),
}

# Calculadas por la vista v_pais_industria del master (cruzan tablas de otros pasos): columna -> (KPI, unidad,
# sentido, fórmula)
DERIVADAS = {
    "autosuficiencia_patentes_pct": (
        [9], "% de las solicitudes", +1,
        "100 × patentes de residentes / (residentes + no residentes): parte de la invención patentada en el país "
        "que es propia. Sesgo: en Europa las solicitudes extranjeras suelen entrar por la Oficina Europea de "
        "Patentes y no cuentan como no residentes en la oficina nacional, así que el cociente sale inflado"),
    "es_ensamblaje_sin_integracion": (
        [4, 6], "1/0", -1,
        "1 si exportaciones de tec. media-alta ≥ 50 % de las manufactureras y contenido nacional de las "
        "exportaciones manufactureras < 60 % (alta tecnología exportada con poca integración nacional)"),
    "es_patentes_sin_transferencia": (
        [9, 16], "1/0", -1,
        "1 si patentes de residentes por millón ≥ 100 y empresas innovadoras que cooperan con universidades < 10 % "
        "(invención que no llega a planta)"),
    "es_cbam_sin_precio_carbono": (
        [15, 30], "1/0", -1,
        "1 si bienes CBAM ≥ 5 % de las exportaciones de bienes, sin mercado de emisiones y con precio del carbono "
        "ponderado = 0: exportador expuesto al ajuste en frontera sin instrumento propio que lo descuente"),
}

# ---------------------------------------------------------------------------
# Fichas de los 30 KPI
# ---------------------------------------------------------------------------
# Campos: n, nombre, escala, A definicion, B metricas (de iure / de facto, simples / compuestos), formula,
# C favorable / desfavorable / umbrales (referencias y modelos industriales) / sesgos (limitaciones),
# D gobernanza, E evolucion, F fuentes, temporalidad (adelantado / rezagado / estructural), vacios.
# Regla: los números de referencia son solo los publicados por la fuente que se cita o los cuartiles calculados
# sobre la propia descarga (columnas p25/mediana/p75 de variables_kpi.csv); no se inventan umbrales.
KPIS = [
    # ===================== 1. Complejidad y estructura de la matriz industrial =====================
    dict(n=1, nombre="Diversificación manufacturera y complejidad tecnológica de la canasta industrial",
         escala="nacional; ramas CIIU C10-C33 y productos SA a 4-6 dígitos",
         definicion="Cantidad, variedad y sofisticación de las capacidades productivas que un país demuestra al "
                    "fabricar y exportar bienes: cuántas ramas manufactureras tienen peso, qué tan concentrado está "
                    "el valor agregado industrial y qué tan 'raros' y exigentes en conocimiento son los productos que "
                    "logra vender con ventaja. Representa el acervo de saberes técnicos, proveedores y "
                    "organizaciones acumulado en el tejido fabril (enfoque de complejidad económica de Hidalgo y "
                    "Hausmann). Permite entender si la matriz manufacturera es una plataforma diversificada capaz de "
                    "saltar a productos cercanos o un enclave mono-rama vulnerable a un solo precio o cliente.",
         metricas="De facto: ranking del Índice de Complejidad Económica (OEC); exportaciones de manufacturas, de "
                  "tecnología media-alta y de bienes TIC sobre el total; Theil de diversificación de exportaciones "
                  "(FMI, ya en el proyecto); concentración del VAM entre ramas (Herfindahl-Hirschman sobre 5 ramas "
                  "ONUDI); cobertura exportaciones/importaciones de bienes de capital. De iure: no aplica (es "
                  "resultado). Simples: participaciones. Compuestos: ECI (método de reflexiones sobre la matriz "
                  "país-producto con ventaja comparativa revelada ≥ 1), HHI. Unidades: puesto, %, índice 0-10.000.",
         formula="HHI_ramas = Σ (100 × s_i / Σ s)^2 sobre las 5 ramas del VAM; ECI = segundo vector propio de la "
                 "matriz M̃ = D⁻¹ M U⁻¹ Mᵀ (diversidad × ubicuidad); ventana: último dato y promedio de 3 años para "
                 "suavizar precios",
         favorable="Muchas ramas con peso, HHI bajo, puesto alto en complejidad, exportaciones manufactureras "
                   "diversificadas y con participación creciente de productos de tecnología media-alta.",
         desfavorable="Una o dos ramas concentran el VAM (alimentos o refinación), complejidad en caída, canasta "
                      "exportadora dominada por pocos productos de baja sofisticación.",
         umbrales="HHI de 5 ramas: 2.000 = cinco ramas iguales (mínimo posible) y 10.000 = una sola rama; no hay "
                  "umbral internacional; se usan los cuartiles mundiales del año (variables_kpi.csv). Modelos: "
                  "manufactura avanzada asiática y europea (Japón, Corea, Alemania, Suiza: ECI alto, canasta "
                  "amplia en maquinaria, química y electrónica); industria de proceso sobre recursos naturales "
                  "(Chile, Australia, Noruega: ECI medio-bajo con alta productividad en pocas ramas); maquila de "
                  "ensamblaje (exportaciones de alta tecnología sin capacidades locales: ver KPI 4 y 6).",
         sesgos="El ECI usa solo exportaciones de bienes: ignora lo que se fabrica para el mercado interno y los "
                "servicios; el ranking OEC disponible se cortó en 2016. Las 5 ramas ONUDI son muy agregadas. La "
                "re-exportación (Singapur, Países Bajos, Hong Kong) infla la diversificación. Promedio nacional que "
                "oculta enclaves.",
         gobernanza="Revela si la política industrial logró sembrar capacidades nuevas (diversificación hacia "
                    "productos 'cercanos' en el espacio de productos) o solo administró las ventajas naturales. Una "
                    "matriz compleja sostiene empleo calificado, arraigo tecnológico y desarrollo regional; una "
                    "concentrada expone al país a desindustrialización súbita ante un shock de precios o de un "
                    "cliente, con efectos sociales localizados.",
         evolucion="5 años: cambios por precios de materias primas. 10 años: entrada o salida de ramas. 20 años: "
                   "trayectorias de complejidad (Asia oriental ascendente; América Latina y África mayormente "
                   "estancadas). Señal temprana: caída del número de productos con ventaja revelada y aumento del HHI.",
         fuentes="OEC/MIT y Atlas de Complejidad Económica (Harvard Growth Lab); ONUDI (CIP, INDSTAT, MVA); "
                 "UN Comtrade; Banco Mundial WDI; FMI (diversificación); censos industriales nacionales.",
         temporalidad="estructural",
         vacios="ECI actualizado (Atlas de Harvard, dataverse.harvard.edu) y ONUDI INDSTAT a 2-4 dígitos "
                "(stat.unido.org) no son accesibles desde este entorno; el ranking OEC de OWID termina en 2016."),
    dict(n=2, nombre="Grado de transformación física y agregación de valor sobre materias primas en origen",
         escala="nacional; manufactura (CIIU C) frente a primarios (CUCI 0-4 y 68)",
         definicion="Proporción del valor de lo que el país extrae o cosecha que se transforma físicamente dentro "
                    "de sus fronteras antes de venderse (de mineral a metal, de grano a alimento elaborado, de "
                    "crudo a petroquímica). Representa la profundidad de las cadenas de procesamiento y la "
                    "capacidad de capturar renta industrial en lugar de exportar la materia prima en bruto.",
         metricas="De facto: VAM por habitante (ODS 9.2.1); empleo manufacturero (ODS 9.2.2); peso de "
                  "exportaciones primarias (alimentos, materias primas agrícolas, combustibles, minerales y "
                  "metales) frente a manufacturas; valor agregado sobre producción de la manufactura (TiVA); peso de "
                  "alimentos y bebidas en el VAM (agroindustria). De iure: impuestos o prohibiciones a la "
                  "exportación de materia prima sin procesar (restricciones a materias primas críticas, KPI 8). "
                  "Simples: participaciones. Compuesto: índice de transformación = exportaciones manufactureras / "
                  "(manufactureras + primarias).",
         formula="vam_per_capita = VAM constante 2015 / población; exportaciones_primarias = Σ CUCI 0,1,2,3,4,68; "
                 "valor_agregado_sobre_produccion = VA / VBP de la sección C",
         favorable="VAM por habitante creciente, exportaciones primarias en baja relativa, ratio VA/VBP estable o "
                   "en alza y cadenas de procesamiento locales en los recursos dominantes.",
         desfavorable="Exportación de materias primas en bruto con importación del mismo bien procesado; ratio "
                      "VA/VBP en caída (más armado de insumos importados).",
         umbrales="ODS 9.2: duplicar para 2030 la participación de la industria en el empleo y el producto en los "
                  "países menos adelantados (meta de la ONU). Fuera de eso no hay umbral: se usan cuartiles del "
                  "año. Modelos: procesamiento de recursos (Malasia en aceite de palma, Indonesia con la prohibición "
                  "de exportar níquel en bruto desde 2020, Finlandia en forestal); exportador primario puro; "
                  "maquila (alto VAM exportado con bajo VA/VBP).",
         sesgos="El VAM está en dólares y mezcla precio y cantidad; un auge de precios del producto procesado "
                "parece 'más transformación'. Las prohibiciones de exportar en bruto pueden subir el VAM a costa de "
                "eficiencia. TiVA cubre 76 economías.",
         gobernanza="Mide si el Estado logró anclar el procesamiento cerca del recurso (energía, logística, "
                    "normas) sin destruir competitividad. Define el empleo industrial regional en provincias "
                    "mineras o agrícolas y la vulnerabilidad a precios internacionales de commodities.",
         evolucion="5 años: ciclo de precios. 10 años: inversiones en plantas de procesamiento (litio, cobre "
                   "refinado, biocombustibles). 20 años: reprimarización de América Latina desde 2003 frente a la "
                   "industrialización asiática. Señal temprana: caída de VA/VBP y del empleo manufacturero.",
         fuentes="ONUDI (MVA, ODS 9.2.1), OIT (ODS 9.2.2), Banco Mundial WDI, OCDE TiVA, UN Comtrade, "
                 "estadísticas mineras y agroindustriales nacionales.",
         temporalidad="estructural",
         vacios="Volúmenes físicos (toneladas procesadas vs exportadas en bruto por mineral o grano) requieren "
                "UN Comtrade con cantidades a 6 dígitos y estadísticas sectoriales; no se arman a escala mundial."),
    dict(n=3, nombre="Peso relativo de la manufactura de media y alta tecnología en la estructura industrial",
         escala="nacional; CIIU C20, C21, C26-C30 (sin C301) según la clasificación ONUDI/OCDE",
         definicion="Participación de las ramas intensivas en I+D y en ingeniería (química, farmacéutica, "
                    "maquinaria, equipo eléctrico, electrónica, automotriz, aeroespacial) en el valor agregado "
                    "manufacturero. Representa el contenido tecnológico de lo que se produce, no solo de lo que se "
                    "exporta.",
         metricas="De facto: VA de tecnología media-alta sobre VAM (ODS 9.b.1); composición del VAM por ramas "
                  "(maquinaria y transporte, química, alimentos, textil, otras); exportaciones de tecnología "
                  "media-alta y de alta tecnología sobre manufactureras. Simple: participación. Compuesto: índice "
                  "de intensidad tecnológica (ONUDI CIP combina VA y exportaciones de media-alta).",
         formula="va_tec_media_alta = VA(C20,C21,C26-C30 sin C301) / VAM × 100",
         favorable="Participación alta y creciente en el VA y no solo en exportaciones; coherencia entre lo que "
                   "se produce y lo que se exporta.",
         desfavorable="Participación baja o en caída; exportaciones de alta tecnología muy superiores al peso de "
                      "esas ramas en el VA (señal de ensamblaje).",
         umbrales="Sin umbral normativo. Modelos: Alemania, Japón, Corea, Suiza (mayoría del VAM en media-alta); "
                  "economías de procesamiento (alimentos y metales básicos dominan); maquila (México, Vietnam: alto "
                  "en exportaciones, menor en VA local).",
         sesgos="La clasificación es por rama, no por proceso: un ensamblador de autos cuenta como 'media-alta' "
                "aunque haga tareas simples, y una planta de alimentos muy automatizada como 'baja'. Las series "
                "ONUDI se revisan con cada base.",
         gobernanza="Indica si la política industrial empujó el escalamiento hacia ramas con mayor derrame "
                    "tecnológico y empleo calificado. Su retroceso es una de las primeras señales de "
                    "desindustrialización prematura.",
         evolucion="5 años: crisis de semiconductores 2021-2022 y transición al vehículo eléctrico. 10 años: "
                   "electrónica y baterías en Asia, química verde. 20 años: China pasa de textil a electrónica y "
                   "maquinaria. Señal temprana: caída del peso de maquinaria y transporte.",
         fuentes="ONUDI (CIP, ODS 9.b.1), OCDE (STAN, clasificación por intensidad de I+D), Banco Mundial WDI, "
                 "censos y encuestas industriales anuales.",
         temporalidad="estructural",
         vacios="Desglose a 2-4 dígitos CIIU (ONUDI INDSTAT) no accesible desde este entorno."),
    # ===================== 2. Cadenas de valor y desarrollo de proveedores =====================
    dict(n=4, nombre="Densidad y articulación de eslabonamientos productivos locales (upstream y downstream)",
         escala="nacional; matriz insumo-producto (ICIO, 45 ramas)",
         definicion="Intensidad con que las ramas manufactureras compran insumos a proveedores locales (hacia "
                    "atrás) y venden a otras ramas locales (hacia adelante). Representa la trama de relaciones "
                    "proveedor-cliente que difunde demanda, tecnología y empleo dentro del país (multiplicadores de "
                    "Hirschman y Rasmussen).",
         metricas="De facto: valor agregado sobre producción de la manufactura; contenido nacional de las "
                  "exportaciones manufactureras; servicios nacionales incorporados en ellas (TiVA). Compuestos: "
                  "multiplicadores de Leontief (suma de columnas de (I − A_d)⁻¹ con la matriz doméstica) e índices "
                  "de poder y sensibilidad de dispersión, calculables con la ICIO de la OCDE. De iure: regímenes de "
                  "contenido local o de desarrollo de proveedores (sin base comparable).",
         formula="contenido_nacional = DVA / exportaciones brutas manufactureras; multiplicador_j = Σ_i (I − A_d)⁻¹_ij; "
                 "ventana: años ICIO 1995-2022",
         favorable="Contenido nacional alto y estable con exportaciones crecientes; servicios nacionales "
                   "(ingeniería, software, logística) con peso creciente en el valor exportado.",
         desfavorable="Contenido nacional bajo y en caída; ramas que crecen sin arrastrar proveedores locales.",
         umbrales="Sin umbral: cuartiles del año entre las 76 economías TiVA. Modelos: grandes economías con "
                  "mercado interno (EE. UU., Japón, Brasil: contenido nacional alto por escala); europeas pequeñas "
                  "integradas (contenido bajo pero articuladas regionalmente); maquila (contenido muy bajo).",
         sesgos="Un contenido nacional alto puede reflejar aislamiento y no articulación virtuosa. Las ICIO "
                "suponen tecnología homogénea dentro de cada rama (exportadores y no exportadores iguales).",
         gobernanza="Muestra la capacidad del Estado de transformar inversión en tramas productivas (programas de "
                    "proveedores, compras con desarrollo local). Eslabonamientos débiles concentran beneficios en "
                    "pocas plantas y dejan regiones sin derrame.",
         evolucion="5 años: sustitución de insumos tras disrupciones (2020-2022). 10 años: servicificación de la "
                   "manufactura. 20 años: fragmentación global desde 1995 y relocalización regional reciente. Señal "
                   "temprana: caída de VA/VBP.",
         fuentes="OCDE TiVA e ICIO 2026, WIOD, Eora, matrices insumo-producto nacionales, CEPAL (matrices "
                 "regionales de América Latina).",
         temporalidad="estructural",
         vacios="Multiplicadores de Leontief propios requieren bajar la ICIO completa (varios GB); queda como "
                "cálculo para el análisis de un país."),
    dict(n=5, nombre="Profundidad del entramado de proveedores locales de piezas, partes y subconjuntos",
         escala="empresas formales (Enterprise Surveys) y manufactura (TiVA)",
         definicion="Existencia de proveedores locales capaces de fabricar piezas, partes, matrices, moldes y "
                    "subconjuntos con la calidad, el volumen y el plazo que exigen las plantas terminales. "
                    "Representa la capa 'tier 2-3' que distingue una industria integrada de una de ensamblaje.",
         metricas="De facto: proporción de insumos de origen extranjero y empresas que usan insumos importados "
                  "(Enterprise Surveys); valor agregado extranjero en exportaciones manufactureras (TiVA); "
                  "dependencia neta de bienes de capital y partes (Comtrade, KPI 7). De iure: requisitos de "
                  "integración nacional (automotriz, energía) sin base comparable. Compuesto: % de integración "
                  "nacional física = 1 − insumos importados / insumos totales.",
         formula="integracion_local_pct = 100 − insumos_origen_extranjero_pct (Enterprise Surveys, última ola)",
         favorable="Integración local alta en ramas complejas, proveedores certificados (KPI 20) y exportadores.",
         desfavorable="Insumos mayormente importados en ramas complejas; proveedores locales solo en piezas "
                      "simples.",
         umbrales="Sin umbral internacional; cuartiles por ola. Modelos: Japón y Alemania (redes densas de "
                  "proveedores, keiretsu y Mittelstand); maquila (insumo importado > 70 % es habitual en zonas "
                  "francas, según cada encuesta).",
         sesgos="Enterprise Surveys mezcla ramas y solo cubre empresas formales de 5+ empleados; la composición "
                "sectorial de la muestra cambia el promedio. Un insumo 'local' puede ser importado por un "
                "distribuidor.",
         gobernanza="Revela la eficacia de programas de desarrollo de proveedores y de compras públicas con "
                    "contenido local; su debilidad limita el empleo pyme y el arraigo de las multinacionales.",
         evolucion="5 años: rupturas de suministro (2020-2022). 10 años: nearshoring en México y Europa del Este. "
                   "20 años: consolidación de proveedores globales (tier 1 multinacionales). Señal temprana: "
                   "más insumos importados con exportaciones estables.",
         fuentes="Banco Mundial Enterprise Surveys, OCDE TiVA, cámaras de autopartistas y metalmecánicas, "
                 "ministerios de industria (registros de proveedores).",
         temporalidad="adelantado",
         vacios="No hay registro internacional de proveedores por nivel (tier) ni de integración nacional por "
                "producto; Enterprise Surveys no separa manufactura en los indicadores publicados."),
    dict(n=6, nombre="Grado de integración en cadenas regionales y globales de valor (CGV)",
         escala="nacional; manufactura y economía total (TiVA)",
         definicion="Medida en que la producción del país forma parte de procesos fragmentados entre países: "
                    "usando insumos importados para exportar (hacia atrás) o vendiendo insumos que otros "
                    "incorporan en sus exportaciones (hacia adelante). Representa la posición en la 'curva "
                    "sonrisa': ensamblaje en el medio, diseño y componentes en los extremos.",
         metricas="De facto: VA extranjero en exportaciones manufactureras (hacia atrás); VA nacional en "
                  "exportaciones de terceros (hacia adelante); servicios en exportaciones manufactureras; "
                  "empresas exportadoras directas o indirectas y % de ventas exportadas. Compuesto: índice de "
                  "posición = ln(1 + adelante) − ln(1 + atrás) (Koopman y otros). De iure: acuerdos comerciales y "
                  "regímenes de zonas francas (paso logístico y de alianzas).",
         formula="participacion = atrás + adelante (% exportaciones brutas); posicion = ln(1+adelante) − ln(1+atrás)",
         favorable="Participación alta con posición equilibrada o hacia adelante (aporta componentes y diseño); "
                   "muchas empresas pymes como exportadoras indirectas.",
         desfavorable="Participación solo hacia atrás (ensamblaje de insumos importados) o casi nula (aislamiento).",
         umbrales="Sin umbral; cuartiles TiVA. Modelos: Europa central (alta participación hacia atrás en la "
                  "cadena automotriz alemana); Corea y Taiwán (alta y hacia adelante en semiconductores); "
                  "exportadores de commodities (hacia adelante sin manufactura); grandes economías (participación "
                  "baja por escala).",
         sesgos="Más participación no es mejor por sí sola: depende de qué tarea se hace. Las ICIO suponen que "
                "exportadores y no exportadores usan la misma tecnología.",
         gobernanza="Muestra si la apertura y la promoción de inversiones se tradujeron en tareas de mayor valor; "
                    "una participación solo hacia atrás expone al país a decisiones de casas matrices.",
         evolucion="5 años: regionalización y friend-shoring. 10 años: estancamiento de la fragmentación global "
                   "desde 2011. 20 años: auge de las CGV 1995-2008. Señal temprana: caída de la participación "
                   "hacia adelante.",
         fuentes="OCDE TiVA/ICIO, OMC (comercio en valor agregado), Banco Mundial (Informe sobre el Desarrollo "
                 "Mundial 2020), UNCTAD-Eora, Enterprise Surveys.",
         temporalidad="rezagado",
         vacios="TiVA cubre 76 economías; para el resto se requiere Eora (worldmrio.com), no habilitado."),
    # ===================== 3. Autonomía de insumos y soberanía tecnológica =====================
    dict(n=7, nombre="Dependencia de importaciones de bienes de capital, maquinaria y equipos críticos",
         escala="nacional; SA capítulos 84, 85 y 90",
         definicion="Grado en que la inversión en equipamiento productivo del país depende de máquinas, equipos "
                    "eléctricos e instrumentos fabricados en el exterior. Representa la capacidad (o no) de producir "
                    "los medios de producción, núcleo del aprendizaje tecnológico de procesos.",
         metricas="De facto: importaciones y exportaciones de bienes de capital (SA 84+85+90); dependencia neta "
                  "(M−X)/(M+X); cobertura X/M; peso en las importaciones; empresas con tecnología licenciada "
                  "del exterior. De iure: aranceles a bienes de capital y regímenes de importación temporal "
                  "(sin base unificada). Simple: cobertura. Compuesto: dependencia neta.",
         formula="dependencia_neta = (M − X)/(M + X) ∈ [−1, 1]; cobertura = X / M",
         favorable="Dependencia neta baja o negativa; fabricación local de maquinaria específica para las ramas "
                   "dominantes (maquinaria agrícola, minera, alimentaria).",
         desfavorable="Dependencia neta cercana a +1 sostenida: toda la reposición del parque se importa y se "
                      "ajusta con cada restricción de divisas.",
         umbrales="Sin umbral; cuartiles del año. Modelos: Alemania, Japón, Italia, China (exportadores netos de "
                  "maquinaria); países de procesamiento (importadores netos que diseñan el proceso); maquila "
                  "(importación temporal de equipos de la casa matriz).",
         sesgos="SA 84-85 incluye bienes de consumo durable (heladeras, teléfonos) y partes: es una aproximación "
                "a bienes de capital; la clasificación BEC por uso final sería más precisa. Los valores incluyen "
                "re-exportaciones.",
         gobernanza="Revela la autonomía tecnológica de procesos y la exposición de la inversión a la "
                    "disponibilidad de divisas y a controles de exportación de terceros (equipos de litografía, "
                    "máquinas-herramienta de precisión).",
         evolucion="5 años: controles de exportación de equipos de semiconductores (2022-2025). 10 años: China "
                   "pasa a exportador neto de maquinaria. 20 años: concentración mundial de la máquina-herramienta. "
                   "Señal temprana: aumento de la dependencia con caída de la inversión.",
         fuentes="UN Comtrade, OMC, cámaras de fabricantes de máquinas, Enterprise Surveys.",
         temporalidad="adelantado",
         vacios="Antigüedad del parque de maquinaria y tasa de reposición no tienen base internacional (KPI 10)."),
    dict(n=8, nombre="Autonomía y diversificación en insumos intermedios estratégicos (semiconductores, químicos, "
                     "metales especiales)",
         escala="nacional; SA 8541-8542, 28-29, 81, 2805 y 2846",
         definicion="Capacidad del país de abastecerse de insumos sin los cuales se detienen plantas enteras: "
                    "semiconductores, químicos básicos, tierras raras y metales especiales. Representa la exposición "
                    "a cuellos de botella de pocos proveedores mundiales y a restricciones de exportación.",
         metricas="De facto: dependencia neta por grupo (semiconductores, tierras raras, químicos básicos, "
                  "metales especiales); concentración de proveedores (Herfindahl de socios, ya en el proyecto para "
                  "el total); proporción de insumos extranjeros (Enterprise Surveys). De iure: cantidad de "
                  "productos de materias primas críticas con restricción a la exportación impuesta por el propio "
                  "país (OCDE). Compuesto: índice de vulnerabilidad = dependencia neta × concentración de "
                  "proveedores.",
         formula="dependencia_neta_g = (M_g − X_g)/(M_g + X_g); vulnerabilidad_g = dependencia_neta_g × HHI_socios_g",
         favorable="Producción local o proveedores diversificados de los insumos críticos de las ramas propias; "
                   "reservas o acuerdos de abastecimiento.",
         desfavorable="Dependencia total de uno o dos proveedores; restricciones crecientes en los países de origen.",
         umbrales="Sin umbral. Referencia de política: la Ley Europea de Materias Primas Fundamentales (2024) fija "
                  "que ninguna materia estratégica dependa en más de 65 % de un solo tercer país y metas de 10 % de "
                  "extracción, 40 % de procesamiento y 25 % de reciclaje en la UE para 2030.",
         sesgos="El comercio en valor no capta stocks ni contratos de largo plazo; la dependencia neta de un "
                "país exportador puede ocultar que importa el insumo más crítico de la cadena (por ejemplo, "
                "obleas). Sin desglose por socio, la concentración por grupo queda para el análisis de un país.",
         gobernanza="Mide la soberanía de suministro y la capacidad estatal de anticipar disrupciones "
                    "(inventarios estratégicos, acuerdos con proveedores, reciclaje). Clave para defensa, energía e "
                    "infraestructura crítica.",
         evolucion="5 años: crisis de chips 2021-2022, controles chinos a galio, germanio y grafito (2023) y a "
                   "tierras raras (2025). 10 años: estrategias de minerales críticos en UE, EE. UU., Japón. 20 años: "
                   "concentración del refinado en China. Señal temprana: nuevas restricciones en países proveedores.",
         fuentes="UN Comtrade, OCDE (inventario de restricciones a la exportación de materias primas industriales), "
                 "USGS, Comisión Europea (lista de materias primas críticas), AIE (Critical Minerals Outlook).",
         temporalidad="adelantado",
         vacios="Concentración de proveedores por insumo (necesita Comtrade por socio con clave de API) y stocks "
                "estratégicos (sin fuente pública)."),
    dict(n=9, nombre="Soberanía de propiedad intelectual, patentes industriales y licencias tecnológicas",
         escala="nacional; todas las ramas (patentes) y sector empresas (I+D)",
         definicion="Grado en que el país genera, posee y licencia la tecnología que usa su industria, en lugar de "
                    "pagar por tecnología ajena. Representa la capacidad inventiva aplicada y el control sobre los "
                    "derechos que permiten fabricar.",
         metricas="De facto: solicitudes de patente de residentes por millón; autosuficiencia (residentes / "
                  "total); familias triádicas; diseños industriales de residentes y no residentes; cobros y pagos "
                  "por propiedad intelectual y su cobertura; I+D empresarial financiada desde el exterior; empresas "
                  "con tecnología licenciada del exterior. De iure: protección constitucional y legal de la "
                  "propiedad intelectual (paso jurídico), adhesión a PCT y ADPIC. Compuesto: índice de soberanía = "
                  "media normalizada de autosuficiencia, cobertura y patentes por millón.",
         formula="autosuficiencia = residentes / (residentes + no residentes) × 100; cobertura = cobros / pagos",
         favorable="Patentes de residentes altas y en ramas industriales; cobertura cercana o mayor a 1; familias "
                   "triádicas presentes.",
         desfavorable="Casi todas las patentes son de no residentes; pagos por licencias crecientes sin cobros.",
         umbrales="Sin umbral. Modelos: Corea, Japón, Alemania, China (autosuficiencia alta, cobros altos); "
                  "economías de filiales (Irlanda: cobros y pagos enormes por planificación fiscal); importadores "
                  "de tecnología (autosuficiencia < 20 % es común en América Latina, ver cuartiles).",
         sesgos="Patentes ≠ innovación aplicada: muchas industrias protegen con secreto industrial. Los flujos de "
                "regalías están distorsionados por precios de transferencia. Las patentes académicas pueden no "
                "llegar a planta (KPI 16).",
         gobernanza="Muestra si la política de ciencia y tecnología se traduce en activos propios y si el país "
                    "puede negociar acceso tecnológico; la dependencia de licencias limita la exportación (cláusulas "
                    "territoriales) y la adaptación local.",
         evolucion="5 años: patentes en baterías, hidrógeno, IA. 10 años: ascenso de China e India. 20 años: "
                   "concentración en Asia oriental. Señal temprana: caída de patentes de residentes en ramas "
                   "industriales.",
         fuentes="OMPI (IP Statistics Data Center), OCDE (MSTI, base de patentes), Banco Mundial WDI (balanza de "
                 "pagos), oficinas nacionales de patentes.",
         temporalidad="adelantado",
         vacios="Patentes por campo tecnológico OMPI y por rama CIIU (www.wipo.int, no habilitado); la base OCDE "
                "por tecnología se puede sumar en una segunda etapa."),
    # ===================== 4. Capacidad instalada, parques y equipamiento =====================
    dict(n=10, nombre="Utilización de capacidad instalada, antigüedad del parque de maquinarias y tasa de reposición",
         escala="empresas formales (Enterprise Surveys) y manufactura UE (encuesta de coyuntura)",
         definicion="Relación entre lo que las plantas producen y lo que podrían producir con su equipamiento, y "
                    "estado de ese equipamiento (edad, obsolescencia, ritmo de renovación). Representa la holgura "
                    "o saturación física del aparato productivo y su vigencia tecnológica.",
         metricas="De facto: uso de la capacidad (Enterprise Surveys, % de la producción máxima); utilización de la "
                  "capacidad en la manufactura (encuesta de coyuntura de la UE, promedio de 4 trimestres); edad "
                  "media de la maquinaria y tasa de reposición (censos o encuestas nacionales de inversión). De "
                  "iure: regímenes de amortización acelerada. Compuesto: índice de vigencia = 1 − edad media / "
                  "vida útil.",
         formula="uso_capacidad = producción efectiva / producción máxima × 100; reposición = inversión en "
                 "maquinaria / stock de maquinaria",
         favorable="Utilización en un rango sano (cerca del promedio histórico propio, sin saturar), parque joven y "
                   "reposición superior a la depreciación.",
         desfavorable="Utilización crónicamente baja (sobrecapacidad o demanda deprimida) o saturada sin "
                      "inversión; parque viejo.",
         umbrales="Sentido 0: se puntúa por distancia al rango intercuartílico de pares, no por 'más es mejor'. "
                  "Referencias: promedio de largo plazo de cada país en la encuesta de la UE; cuartiles "
                  "Enterprise Surveys.",
         sesgos="La utilización es percepción de la empresa; mezcla ciclo y estructura. Edad del parque: no hay "
                "estadística internacional comparable.",
         gobernanza="Una baja utilización persistente revela problemas de demanda, de insumos o de energía; un "
                    "parque viejo limita calidad y exportación. Orienta incentivos a la reposición.",
         evolucion="5 años: pandemia y crisis energética 2022. 10 años: sobrecapacidad china en acero y aluminio. "
                   "20 años: renovación por automatización. Señal temprana: caída sostenida de utilización.",
         fuentes="Enterprise Surveys, Comisión Europea (Business and Consumer Surveys), institutos nacionales "
                 "(INDEC en Argentina, IBGE en Brasil), censos de capital.",
         temporalidad="adelantado",
         vacios="Antigüedad del parque y tasa de reposición: sin base internacional; requieren censo económico."),
    dict(n=11, nombre="Densidad de automatización industrial, robótica e implantación de sistemas SCADA/MES",
         escala="manufactura (robots) y empresas de 10+ ocupados (IA)",
         definicion="Grado de incorporación de robots industriales, control automático de procesos (SCADA), "
                    "sistemas de ejecución de manufactura (MES) e inteligencia artificial en planta. Representa el "
                    "nivel de Industria 4.0 y la productividad potencial del capital.",
         metricas="De facto: robots industriales en operación por 1.000 ocupados en la manufactura (IFR); empresas "
                  "que usan IA en procesos de producción y robots autónomos (Eurostat). De iure: programas "
                  "nacionales de Industria 4.0 (sin base). Compuesto: índice de automatización = media normalizada "
                  "de densidad de robots, IA en producción y SCADA/MES.",
         formula="densidad_robots = stock operativo / ocupados en manufactura × 1.000 (IFR publica por 10.000)",
         favorable="Densidad alta y creciente con técnicos suficientes (KPI 26) y energía estable (KPI 12).",
         desfavorable="Densidad casi nula en ramas que compiten con países automatizados; o robots sin "
                      "mantenimiento local.",
         umbrales="IFR World Robotics 2024: promedio mundial 162 robots por 10.000 ocupados en la manufactura "
                  "(2023); Corea 1.012, Singapur 770, China 470, Alemania 429, Japón 419. Modelos: asiático "
                  "(automatización masiva en electrónica y autos); europeo (automatización con mano de obra "
                  "calificada); maquila (baja automatización, mano de obra barata).",
         sesgos="La densidad depende de la mezcla de ramas (autos y electrónica usan muchos robots). La serie de "
                "OWID cubre solo ~20 países. SCADA/MES no tiene estadística internacional.",
         gobernanza="Indica la capacidad de modernizar planta y la tensión automatización-empleo (KPI 27). Un "
                    "Estado que promueve robots sin formación técnica genera subutilización.",
         evolucion="5 años: robots colaborativos y IA en visión. 10 años: China pasa a primer mercado mundial. "
                   "20 años: de 1 millón a más de 4 millones de robots operativos. Señal temprana: instalaciones "
                   "anuales en caída.",
         fuentes="IFR (World Robotics), Eurostat (uso de TIC en empresas), AI Index (Stanford), encuestas "
                 "nacionales de tecnología.",
         temporalidad="adelantado",
         vacios="Densidad de robots IFR completa (pago); SCADA/MES y sensores IIoT por planta sin base pública."),
    dict(n=12, nombre="Calidad, dotación energética y distribución territorial de parques industriales y polos "
                      "tecnológicos",
         escala="parque y empresa; nacional como agregado",
         definicion="Disponibilidad de suelo industrial servido (energía de potencia, gas, agua, efluentes, "
                    "accesos) y la confiabilidad real de esos servicios para las plantas. Representa la "
                    "infraestructura productiva de base que condiciona dónde y cuánto se puede producir.",
         metricas="De iure: número de parques, zonas francas y polos declarados; normativa de parques. De facto: "
                  "empresas con generador propio, % de electricidad autogenerada, pérdidas por cortes sobre ventas "
                  "(Enterprise Surveys); cortes por mes y SAIFI (otros pasos); infraestructura crítica de energía "
                  "en centros urbanos (CISI, paso urbano). Compuesto: índice de confiabilidad = 1 − pérdidas "
                  "normalizadas.",
         formula="confiabilidad = media normalizada de (−generador, −autogeneración, −pérdidas, −cortes)",
         favorable="Pocas empresas con generador, pérdidas por cortes mínimas, parques con potencia firme y "
                   "distribuidos en varias regiones.",
         desfavorable="Mayoría de empresas autogenerando; pérdidas de varios puntos de las ventas; parques "
                      "concentrados en la capital.",
         umbrales="Sin umbral; cuartiles por ola de Enterprise Surveys. Modelos: zonas económicas especiales "
                  "asiáticas (Shenzhen, Penang) con infraestructura dedicada; parques sin servicios (frecuentes en "
                  "economías de ingreso bajo según las encuestas).",
         sesgos="Enterprise Surveys mide la percepción y la experiencia de empresas formales, no parques. No hay "
                "registro internacional de parques industriales.",
         gobernanza="Revela la capacidad del Estado de proveer infraestructura de soporte y ordenar la localización "
                    "industrial; cortes frecuentes destruyen competitividad de pymes intensivas en energía.",
         evolucion="5 años: crisis eléctricas (Sudáfrica 2022-2023, Pakistán, Ecuador 2024). 10 años: parques "
                   "eco-industriales. 20 años: expansión de zonas económicas especiales. Señal temprana: más "
                   "empresas comprando generadores.",
         fuentes="Enterprise Surveys, ONUDI/Banco Mundial/GIZ (Marco internacional de parques eco-industriales), "
                 "UNCTAD (Informe sobre las inversiones en el mundo, zonas económicas especiales), ministerios.",
         temporalidad="rezagado",
         vacios="Registro de parques y polos con superficie, servicios y ocupación: no hay base internacional."),
    # ===================== 5. Eficiencia energética, hídrica y descarbonización =====================
    dict(n=13, nombre="Intensidad energética por unidad física producida y eficiencia de procesos térmicos/eléctricos",
         escala="industria (B-F) y ramas intensivas (acero, cemento, química, papel)",
         definicion="Energía que la industria consume por unidad de producto (MJ por tonelada de acero, de clínker, "
                    "de papel) o, a falta de datos físicos, por unidad de valor agregado. Representa la eficiencia "
                    "técnica de los procesos y la exposición al costo energético. Incluye el uso de agua.",
         metricas="De facto: intensidad energética del sector industrial (MJ por US$ PPA, ODS 7.3.1 desagregado); "
                  "consumo final de energía de la industria (TJ, Eurostat); extracción de agua de la industria (m³ "
                  "y % del total). De iure: normas mínimas de eficiencia de motores y auditorías obligatorias "
                  "(ISO 50001). Simples: MJ/US$. Compuesto: intensidad física ponderada por rama (GJ/t).",
         formula="intensidad_industria = energía final de la industria / VA industrial (PPA); intensidad_física = "
                 "energía de la rama / producción física (t)",
         favorable="Intensidad en baja sostenida a estructura constante; procesos con recuperación de calor y "
                   "motores eficientes.",
         desfavorable="Intensidad alta o en alza sin cambio estructural; extracción de agua industrial alta en "
                      "zonas de estrés hídrico.",
         umbrales="ODS 7.3: duplicar la tasa mundial de mejora de la eficiencia energética para 2030 (meta de la "
                  "ONU; la COP28 fijó duplicarla al 4 % anual). Modelos: Japón y Alemania (baja intensidad); "
                  "industria de proceso (alta por estructura: no se compara con manufactura liviana).",
         sesgos="La intensidad por valor agregado confunde eficiencia con composición y precios; la serie mundial "
                "por sector se corta en 2012. Las ramas pesadas suben la intensidad aunque sean eficientes.",
         gobernanza="Muestra si hay política de eficiencia (normas, auditorías, financiamiento) y la "
                    "vulnerabilidad a shocks de precio de la energía, que amenaza la supervivencia de pymes "
                    "intensivas.",
         evolucion="5 años: crisis energética europea 2022 y cierre de plantas químicas. 10 años: mejora de "
                   "eficiencia por electrificación. 20 años: desacople parcial. Señal temprana: subida de "
                   "intensidad con caída de producción.",
         fuentes="AIE (World Energy Balances, Energy Efficiency Indicators), Banco Mundial y ONU (ODS 7.3.1), "
                 "Eurostat (balances energéticos), worldsteel, GCCA (cemento), FAO AQUASTAT.",
         temporalidad="rezagado",
         vacios="Intensidad física por tonelada (AIE y asociaciones sectoriales) y balances AIE: no accesibles "
                "desde este entorno; se usan Eurostat (Europa) y la serie mundial hasta 2012."),
    dict(n=14, nombre="Participación de energías renovables, cogeneración y electrificación en la matriz industrial",
         escala="industria (consumo final) y sistema eléctrico",
         definicion="Composición de la energía que usan las plantas: cuánto es electricidad (que puede venir de "
                    "fuentes limpias), cuánto renovables directas (biomasa, solar térmica), cuánto cogeneración y "
                    "cuánto combustibles fósiles. Representa la preparación de la industria para descarbonizar el "
                    "calor de proceso.",
         metricas="De facto: electrificación de la industria (% del consumo final), renovables directas, carbón "
                  "en la industria (Eurostat); electricidad renovable y energía renovable en el consumo final "
                  "(proyecto); dependencia energética importada (macro). De iure: metas de renovables y "
                  "contratos de compra de energía (PPA) habilitados. Compuesto: índice de matriz limpia = "
                  "electrificación × renovables eléctricas + renovables directas.",
         formula="electrificacion = electricidad / consumo final industria × 100; matriz_limpia = electrificación × "
                 "electricidad_renovable/100 + renovables_directas",
         favorable="Electrificación creciente con red renovable, carbón en retirada, cogeneración eficiente.",
         desfavorable="Calor de proceso basado en carbón o fuel oil, red eléctrica fósil, sin vías de PPA.",
         umbrales="Sin umbral único. Modelos: países nórdicos (electrificación alta con hidro y nuclear); "
                  "industria pesada a carbón (China, India, Polonia); países con biomasa industrial (Brasil, "
                  "Finlandia).",
         sesgos="El balance de Eurostat cubre ~40 países europeos; electricidad 'limpia' depende de la red; el "
                "calor de alta temperatura es difícil de electrificar.",
         gobernanza="Revela la coherencia entre política energética e industrial; define la exposición a ajustes "
                    "en frontera por carbono y la estabilidad de costos.",
         evolucion="5 años: bombas de calor industriales, PPA. 10 años: hidrógeno verde en acero. 20 años: "
                   "descarbonización profunda. Señal temprana: nuevos PPA y caída del carbón industrial.",
         fuentes="Eurostat (nrg_bal_c), AIE, IRENA, Banco Mundial (ODS 7), operadores eléctricos nacionales.",
         temporalidad="adelantado",
         vacios="Consumo final de la industria por fuente fuera de Europa (AIE): no accesible."),
    dict(n=15, nombre="Huella de carbono de la manufactura y preparación ante ajustes ambientales en frontera (CBAM)",
         escala="industria (combustión C+F, procesos C) y exportaciones SA",
         definicion="Emisiones de gases de efecto invernadero de la actividad industrial (por combustión y por "
                    "procesos químicos como la calcinación del clínker) en relación con lo que produce, y "
                    "exposición de sus exportaciones a mecanismos de ajuste en frontera por carbono como el CBAM "
                    "europeo. Representa el riesgo de exclusión de mercados exigentes y el costo de la transición.",
         metricas="De facto: CO2 de combustión industrial y de procesos, gases fluorados, CO2 del cemento; CO2 "
                  "industrial por unidad de VAM (aproximación al ODS 9.4.1); exportaciones de bienes CBAM (acero, "
                  "aluminio, cemento, fertilizantes) y su peso en las exportaciones. Mixto/iure: precio del carbono "
                  "ponderado por emisiones, existencia de un mercado de emisiones. Compuesto: índice de exposición "
                  "CBAM = peso de bienes CBAM × intensidad de carbono / (1 + precio local del carbono).",
         formula="co2_por_vam = (CO2 combustión + procesos) × 10⁹ / VAM constante (kg/US$); exposicion_cbam = "
                 "exportaciones SA 72,73,76,2523,2808,2814,3102,3105 / exportaciones totales × 100",
         favorable="Intensidad de carbono baja y en caída, precio del carbono doméstico (que se descuenta del "
                   "CBAM), poca exposición o productos ya descarbonizados.",
         desfavorable="Alta intensidad, exportaciones CBAM relevantes y sin sistema de medición, reporte y "
                      "verificación (MRV) ni precio local.",
         umbrales="CBAM: fase de transición octubre 2023-diciembre 2025 (solo reporte) y régimen definitivo desde "
                  "el 1 de enero de 2026 para hierro y acero, aluminio, cemento, fertilizantes, hidrógeno y "
                  "electricidad (Reglamento UE 2023/956). Modelos: productores con red limpia (Noruega, Islandia, "
                  "Canadá: aluminio bajo en carbono); productores a carbón (alta exposición).",
         sesgos="La combustión industrial del BM incluye construcción. La exposición calculada es a todo destino, "
                "no solo a la UE. El VAM en dólares mezcla precios.",
         gobernanza="Muestra si el Estado prepara a la industria (MRV, precio del carbono, financiamiento de "
                    "descarbonización) o deja a las exportadoras expuestas. Impacta empleo en regiones "
                    "siderúrgicas y cementeras.",
         evolucion="5 años: CBAM definitivo y posibles mecanismos en Reino Unido. 10 años: acero de hidrógeno y "
                   "captura de carbono. 20 años: emisiones netas cero. Señal temprana: pérdida de cuota en la UE de "
                   "productos intensivos.",
         fuentes="EDGAR (Comisión Europea) vía Banco Mundial, Global Carbon Project, Banco Mundial (Carbon Pricing "
                 "Dashboard), OWID, UN Comtrade, Comisión Europea (CBAM), AIE.",
         temporalidad="adelantado",
         vacios="Intensidad de carbono por tonelada de producto exportado (datos de instalación del CBAM): no "
                "públicos; exportaciones a la UE por producto requieren Eurostat Comext (segunda etapa)."),
    # ===================== 6. Innovación, I+D aplicada y extensión industrial =====================
    dict(n=16, nombre="Vinculación efectiva entre universidades, institutos tecnológicos y plantas industriales",
         escala="manufactura (encuestas de innovación) y sistema científico",
         definicion="Intensidad de la cooperación y del financiamiento cruzado entre empresas manufactureras y "
                    "universidades o institutos tecnológicos: proyectos conjuntos, contratos de I+D, servicios "
                    "tecnológicos, movilidad de investigadores. Representa la transferencia de conocimiento hacia "
                    "planta.",
         metricas="De facto: % de empresas manufactureras innovadoras que cooperan con universidades (total, "
                  "pymes 10-249 y grandes 250+); I+D universitaria y de institutos públicos financiada por "
                  "empresas (MSTI). De iure: leyes de vinculación tecnológica, oficinas de transferencia. "
                  "Compuesto: índice de vinculación = media normalizada de cooperación y financiamiento cruzado; "
                  "brecha pyme-grande en cooperación.",
         formula="brecha_vinculacion = cooperación grandes − cooperación pymes (puntos porcentuales)",
         favorable="Cooperación extendida también en pymes, empresas que financian I+D universitaria, institutos "
                   "tecnológicos con ingresos por servicios a la industria.",
         desfavorable="Patentes académicas sin licencias, cooperación solo de grandes empresas.",
         umbrales="Sin umbral; cuartiles. Modelos: Fraunhofer (Alemania) e ITRI (Taiwán) como institutos de "
                  "tecnología aplicada; sistemas centrados en universidades sin puente con planta.",
         sesgos="Las encuestas de innovación (CIS) cambian de cuestionario entre olas y cubren OCDE y UE; el "
                "financiamiento empresarial de la I+D universitaria es bajo en casi todos los países.",
         gobernanza="Revela si la política científica está alineada con la industrial; la desconexión produce "
                    "'paradoja europea' o 'latinoamericana': ciencia sin fábrica.",
         evolucion="5 años: centros de manufactura avanzada. 10 años: misiones de innovación. 20 años: "
                   "universidades emprendedoras. Señal temprana: caída del financiamiento empresarial de la I+D "
                   "académica.",
         fuentes="OCDE (INNOSTAT y MSTI), Eurostat (CIS), encuestas nacionales de innovación (ENDEI en Argentina, "
                 "PINTEC en Brasil), RICYT.",
         temporalidad="adelantado",
         vacios="Encuestas de innovación de América Latina, Asia y África no están armonizadas en una base pública."),
    dict(n=17, nombre="Inversión física y equipos de I+D aplicada dentro de las propias empresas manufactureras",
         escala="sector empresas (MSTI) y empresas formales (Enterprise Surveys)",
         definicion="Esfuerzo propio de las empresas en I+D (laboratorios, prototipos, plantas piloto, ingenieros "
                    "de desarrollo), en particular en la manufactura. Representa la capacidad de mejorar procesos "
                    "y productos desde la planta.",
         metricas="De facto: gasto en I+D empresarial (BERD) % del PIB; parte de la BERD que ejecuta la "
                  "manufactura; investigadores en empresas sobre el total; investigadores y técnicos en I+D por "
                  "millón; empresas que gastan en I+D e innovación de proceso (Enterprise Surveys). Compuesto: "
                  "índice de I+D empresarial = media normalizada de BERD, investigadores en empresas y empresas que "
                  "invierten.",
         formula="berd_pct_pib = BERD / PIB × 100 (relación de esfuerzo, no indicador macro)",
         favorable="BERD alta, mayoría de investigadores en empresas, gasto extendido también en pymes.",
         desfavorable="I+D concentrada en el Estado y universidades, empresas que no invierten.",
         umbrales="Referencia de política: 3 % del PIB de I+D total con dos tercios financiados por empresas "
                  "(objetivo de Barcelona 2002 y Europa 2020 de la UE). Modelos: Corea, Israel, Taiwán (BERD muy "
                  "alta); países de procesamiento (BERD baja aun con alta productividad).",
         sesgos="La BERD de multinacionales puede ser I+D global sin derrame local; Enterprise Surveys mezcla "
                "ramas.",
         gobernanza="Mide si los incentivos (fiscales y directos, KPI 29) movilizan inversión privada; sin I+D "
                    "propia, la industria queda limitada a copiar.",
         evolucion="5 años: I+D en baterías y semiconductores. 10 años: China supera a la UE en BERD. 20 años: "
                   "concentración en pocas grandes empresas. Señal temprana: caída de investigadores en empresas.",
         fuentes="OCDE (MSTI, ANBERD), UNESCO (UIS), Enterprise Surveys, RICYT.",
         temporalidad="adelantado",
         vacios="Equipamiento de laboratorios industriales (inventarios físicos): sin base."),
    dict(n=18, nombre="Cobertura y eficacia de los programas de extensión tecnológica, diagnóstico y modernización pyme",
         escala="manufactura y pymes (encuestas de innovación)",
         definicion="Alcance de los servicios públicos o mixtos que llevan diagnóstico, asistencia técnica, "
                    "metrología, ensayos y financiamiento de modernización a las pymes manufactureras (modelo MEP de "
                    "EE. UU., Fraunhofer, INTI). Representa la capacidad del Estado de difundir tecnología "
                    "existente, no solo de crear nueva.",
         metricas="Mixto: empresas innovadoras manufactureras que recibieron apoyo público (total y pymes); I+D "
                  "empresarial financiada por el Estado. De iure: presupuesto y existencia de programas de "
                  "extensión. De facto (eficacia): mejoras de productividad de las empresas asistidas frente a un "
                  "grupo de control (evaluaciones de impacto). Compuesto: cobertura = pymes atendidas / pymes "
                  "manufactureras.",
         formula="cobertura_pyme = pymes asistidas / total de pymes manufactureras × 100; eficacia = Δ "
                 "productividad asistidas − Δ productividad control",
         favorable="Cobertura amplia en pymes, evaluaciones de impacto positivas y continuidad de programas.",
         desfavorable="Apoyos capturados por grandes empresas; programas discontinuos.",
         umbrales="Sin umbral internacional; cuartiles de la encuesta. Referencia institucional: el MEP de EE. UU. "
                  "publica cada año sus clientes y resultados (NIST).",
         sesgos="El apoyo a la innovación no es lo mismo que la extensión tecnológica; la encuesta cubre solo "
                "empresas innovadoras.",
         gobernanza="Muestra la capacidad estatal de llegar al entramado pyme y reducir la brecha con las grandes "
                    "empresas; su ausencia consolida un tejido dual.",
         evolucion="5 años: diagnósticos de madurez digital. 10 años: centros de transformación digital europeos "
                   "(EDIH). 20 años: institucionalización de la extensión. Señal temprana: recorte de presupuesto.",
         fuentes="OCDE (INNOSTAT, MSTI), NIST MEP, Fraunhofer, INTI y equivalentes, evaluaciones del BID y del "
                 "Banco Mundial.",
         temporalidad="adelantado",
         vacios="Cobertura y evaluación de impacto de programas de extensión por país: no hay base comparable."),
    # ===================== 7. Infraestructura de calidad y estándares =====================
    dict(n=19, nombre="Rigor y cobertura de normas técnicas, metrología legal/industrial y laboratorios de ensayo "
                      "acreditados",
         escala="nacional (sistema nacional de calidad)",
         definicion="Solidez del sistema nacional de infraestructura de la calidad: instituto de metrología con "
                    "capacidades de medición reconocidas internacionalmente, organismo de normalización, organismo "
                    "de acreditación miembro de los acuerdos de reconocimiento mutuo y laboratorios acreditados. "
                    "Representa la capacidad de demostrar que lo fabricado cumple requisitos.",
         metricas="De iure: membresía en ISO e IEC, firma de los acuerdos ILAC e IAF, firma del CIPM MRA. De facto: "
                  "capacidades de medición y calibración (CMC) publicadas en la base KCDB del BIPM; laboratorios "
                  "acreditados por millón de habitantes; normas nacionales adoptadas; empresas con certificación "
                  "(KPI 20, proxy). Compuesto: índice de infraestructura de calidad = media normalizada de CMC, "
                  "laboratorios y adopción de normas internacionales.",
         formula="iq = media normalizada (CMC por 1.000 millones US$ de VAM, laboratorios acreditados por millón, "
                 "% de normas nacionales idénticas a ISO/IEC)",
         favorable="Instituto de metrología con CMC en las magnitudes que usan las ramas dominantes; acreditadora "
                   "firmante de ILAC/IAF; laboratorios suficientes.",
         desfavorable="Exportadores que deben ensayar en el exterior; normas obsoletas.",
         umbrales="Sin umbral numérico; referencia: Índice Global de Infraestructura de la Calidad (GQII, PTB y "
                  "otros) y ONUDI (Quality Infrastructure for Sustainable Development).",
         sesgos="Contar instituciones no mide su calidad; las CMC se concentran en países grandes.",
         gobernanza="Revela si el Estado dota a la industria de las 'reglas de medida' para acceder a mercados "
                    "exigentes; su debilidad es una barrera técnica al comercio auto-impuesta.",
         evolucion="5 años: metrología para hidrógeno y baterías. 10 años: digitalización de certificados de "
                   "calibración. 20 años: expansión de acreditación en Asia. Señal temprana: pérdida de CMC.",
         fuentes="BIPM (KCDB), ILAC, IAF, ISO, IEC, ONUDI, GQII, OMC (notificaciones OTC).",
         temporalidad="estructural",
         vacios="KCDB del BIPM (www.bipm.org), firmantes ILAC/IAF y notificaciones OTC de la OMC: dominios no "
                "habilitados; KPI sin serie propia por ahora (usa la certificación de empresas como proxy)."),
    dict(n=20, nombre="Adopción de certificaciones de gestión y calidad de planta (ISO, IATF, AS, GMP)",
         escala="empresas formales y certificados por país",
         definicion="Difusión de sistemas de gestión certificados por terceros: calidad (ISO 9001), automotriz "
                    "(IATF 16949), aeroespacial (AS9100), farmacéutica (GMP), ambiental (ISO 14001), energía (ISO "
                    "50001). Representa la disciplina organizativa de planta y la llave de entrada a cadenas "
                    "exigentes.",
         metricas="De facto: empresas con certificación de calidad reconocida internacionalmente (Enterprise "
                  "Surveys, ya en el proyecto); certificados ISO por norma por millón de habitantes o por "
                  "1.000 millones de VAM (ISO Survey). Compuesto: índice de certificación = media normalizada de "
                  "ISO 9001, 14001, 50001 e IATF por VAM.",
         formula="certificados_por_vam = certificados vigentes / VAM (miles de millones US$)",
         favorable="Certificación difundida también en pymes y en normas sectoriales exigentes (IATF, AS).",
         desfavorable="Solo filiales de multinacionales certificadas.",
         umbrales="Sin umbral; cuartiles. Modelos: Italia, Alemania, Japón y China con gran cantidad de "
                  "certificados ISO 9001 (ISO Survey).",
         sesgos="Certificar no garantiza calidad (tasa de defectos, ppm); la ISO Survey cuenta certificados "
                "informados por organismos certificadores, con variaciones metodológicas entre años.",
         gobernanza="Indica la madurez de gestión del entramado y la eficacia de programas de calidad para pymes.",
         evolucion="5 años: ISO 50001 y ciberseguridad (ISO 27001) en planta. 10 años: IATF tras la reforma 2016. "
                   "20 años: difusión masiva de ISO 9001. Señal temprana: caída de certificados.",
         fuentes="ISO Survey of Management System Standard Certifications, IATF, IAQG, Enterprise Surveys.",
         temporalidad="rezagado",
         vacios="ISO Survey (www.iso.org) no habilitado; tasas de defectos (ppm) solo dentro de empresas."),
    dict(n=21, nombre="Trazabilidad industrial física y digital (pasaporte digital de producto, serialización)",
         escala="empresa y producto",
         definicion="Capacidad de seguir cada producto, lote y componente a lo largo de la cadena (origen de "
                    "materiales, procesos, emisiones), con identificadores físicos (códigos, RFID) y registros "
                    "digitales interoperables. Representa una exigencia creciente de acceso a mercados (pasaporte "
                    "digital de producto de la UE, serialización farmacéutica, debida diligencia en minerales).",
         metricas="De iure: normas de trazabilidad obligatoria (serialización de medicamentos, Reglamento de "
                  "Ecodiseño de la UE 2024/1781 con pasaporte digital, reglamento de baterías 2023/1542). De "
                  "facto: empresas que usan RFID o IoT en logística; adhesión a estándares GS1. Compuesto: "
                  "preparación para pasaporte digital = norma vigente × adopción en exportadoras.",
         formula="sin fórmula estandarizada internacional; se propone índice 0-100 por relevamiento",
         favorable="Sistemas interoperables en ramas exportadoras y normas alineadas con la UE.",
         desfavorable="Exportadores sin capacidad de documentar origen y huella.",
         umbrales="Referencia normativa: pasaporte digital de baterías obligatorio en la UE desde febrero de 2027 "
                  "(Reglamento 2023/1542).",
         sesgos="No hay estadística comparable; lo que existe son relevamientos empresariales.",
         gobernanza="Muestra la preparación estatal para nuevas barreras técnicas; sin trazabilidad, las "
                    "exportaciones quedan fuera de mercados regulados.",
         evolucion="5 años: pasaporte de baterías y textiles. 10 años: extensión a la mayoría de productos en la "
                   "UE. 20 años: trazabilidad total de materiales. Señal temprana: exigencias de clientes.",
         fuentes="Comisión Europea (ESPR, reglamento de baterías), GS1, OMS (serialización), OCDE (debida "
                 "diligencia en minerales).",
         temporalidad="adelantado",
         vacios="KPI sin serie: requiere relevamiento propio."),
    # ===================== 8. Economía circular y gestión ambiental de planta =====================
    dict(n=22, nombre="Tasa de reutilización, remanufactura y valorización de scrap/residuos industriales",
         escala="manufactura (residuos) y economía (circularidad)",
         definicion="Proporción de los materiales que la industria vuelve a usar (chatarra, recortes, scrap, "
                    "residuos valorizables) y cantidad de residuos que genera por unidad producida. Representa la "
                    "eficiencia material y la autonomía de insumos secundarios.",
         metricas="De facto: tasa de uso circular de materiales (Eurostat); residuos de la manufactura (t) y por "
                  "1.000 US$ de VAM (OCDE); reciclaje de residuos electrónicos (ODS 12.5.1); consumo material "
                  "doméstico por unidad de producto (ODS 12.2.2). De iure: responsabilidad extendida del "
                  "productor, metas de reciclaje. Compuesto: índice de circularidad = media normalizada de uso "
                  "circular, −residuos por VAM y reciclaje.",
         formula="residuos_por_vam = residuos manufactura (t) × 1.000 / (VAM / 1.000) (kg por 1.000 US$)",
         favorable="Uso circular alto, residuos por VAM en baja, reciclaje de RAEE creciente.",
         desfavorable="Residuos crecientes, scrap exportado sin valorizar.",
         umbrales="UE: tasa de uso circular 11,8 % en 2023 y objetivo de duplicarla para 2030 (Plan de Acción de "
                  "Economía Circular). Modelos: Países Bajos (tasa alta); economías extractivas (tasa baja).",
         sesgos="Los residuos industriales se miden con métodos distintos; la tasa circular es de toda la economía.",
         gobernanza="Muestra si hay política de residuos industriales efectiva y mercados de materiales "
                    "secundarios; reduce dependencia de insumos importados (KPI 8).",
         evolucion="5 años: metas de contenido reciclado. 10 años: acero de horno eléctrico con chatarra. 20 años: "
                   "economía circular. Señal temprana: exportación creciente de chatarra.",
         fuentes="Eurostat, OCDE (residuos por sector), ONU (ODS 12), Global E-waste Monitor, agencias "
                 "ambientales.",
         temporalidad="rezagado",
         vacios="Remanufactura y scrap por rama fuera de la OCDE: sin base."),
    dict(n=23, nombre="Gestión y tratamiento de efluentes líquidos, emisiones atmosféricas y pasivos industriales",
         escala="industria y sitios",
         definicion="Capacidad de las plantas de tratar sus efluentes y controlar sus emisiones al aire, y del Estado "
                    "de fiscalizarlas y remediar pasivos (sitios contaminados). Representa la licencia social y "
                    "ambiental para operar.",
         metricas="De facto: aguas residuales industriales tratadas de forma segura (ODS 6.3.1); emisiones de "
                  "contaminantes de fuentes industriales (registros RETC/PRTR); sitios contaminados inventariados "
                  "y remediados. De iure: normas de vertido y emisión, existencia de RETC. Compuesto: índice de "
                  "gestión ambiental = media normalizada de tratamiento, reducción de emisiones y remediación.",
         formula="tratamiento = aguas industriales tratadas / aguas industriales generadas × 100",
         favorable="Tratamiento alto, RETC público y emisiones en baja.",
         desfavorable="Vertido sin tratar, pasivos sin inventario.",
         umbrales="Meta ODS 6.3: reducir a la mitad las aguas residuales sin tratar para 2030.",
         sesgos="El ODS 6.3.1 industrial tiene muy pocos países con dato; valores mayores a 100 % se descartan.",
         gobernanza="Muestra la capacidad de fiscalización ambiental; la falta de control genera conflictos "
                    "socioambientales y cierres judiciales.",
         evolucion="5 años: RETC en América Latina. 10 años: monitoreo satelital de emisiones. 20 años: "
                   "relocalización de industrias contaminantes. Señal temprana: conflictos y clausuras.",
         fuentes="ONU-Agua y ONU-Hábitat (ODS 6.3.1), registros RETC/PRTR (OCDE, E-PRTR), agencias ambientales.",
         temporalidad="rezagado",
         vacios="Emisiones de contaminantes por planta (PRTR) fuera de la UE y la OCDE; inventarios de pasivos."),
    dict(n=24, nombre="Adopción de ecodiseño, modularidad, durabilidad y reparabilidad en bienes manufacturados",
         escala="producto",
         definicion="Grado en que los productos se diseñan para durar, repararse, actualizarse y reciclarse. "
                    "Representa la sofisticación de diseño y la preparación ante normas de ecodiseño.",
         metricas="De iure: normas de ecodiseño y derecho a reparar. De facto: solicitudes de diseño industrial "
                  "(OMPI, proxy de capacidad de diseño); reciclaje de RAEE; productos con etiquetas ecológicas. "
                  "Compuesto: índice de ecodiseño por relevamiento.",
         formula="sin fórmula internacional; proxy = diseños industriales de residentes por millón",
         favorable="Normas de reparabilidad vigentes y capacidad de diseño local.",
         desfavorable="Producción de bienes de corta vida sin diseño propio.",
         umbrales="Referencia normativa: Reglamento de Ecodiseño para Productos Sostenibles de la UE 2024/1781; "
                  "índice de reparabilidad francés desde 2021.",
         sesgos="Diseños industriales miden estética y forma, no durabilidad.",
         gobernanza="Revela la alineación con mercados regulados y la capacidad de diseño propia.",
         evolucion="5 años: derecho a reparar en la UE (Directiva 2024/1799). 10 años: productos-servicio. 20 "
                   "años: economía circular. Señal temprana: exigencias de clientes europeos.",
         fuentes="OMPI, Comisión Europea, Etiqueta Ecológica de la UE, agencias nacionales.",
         temporalidad="adelantado",
         vacios="KPI sin serie comparable."),
    # ===================== 9. Tejido empresarial y capital humano técnico =====================
    dict(n=25, nombre="Densidad, supervivencia y escala del entramado pyme manufacturero y empresas gacela",
         escala="manufactura por tamaño de empresa",
         definicion="Cantidad, dinámica (altas, bajas, crecimiento) y productividad de las pequeñas y medianas "
                    "empresas manufactureras frente a las grandes. Representa la base del tejido industrial y la "
                    "brecha dual entre grandes empresas modernas y pymes rezagadas.",
         metricas="De facto: natalidad y mortalidad de empresas manufactureras, empresas de crecimiento medio-alto "
                  "(OCDE); participación de pequeñas industrias en el VAM y acceso al crédito (ODS 9.3.1 y 9.3.2); "
                  "VAM de grandes empresas y productividad por tamaño (Eurostat); informalidad del empleo "
                  "manufacturero (OIT). Compuesto: brecha de productividad pyme/grande; índice de dinamismo = "
                  "natalidad − mortalidad + alto crecimiento.",
         formula="brecha_productividad = productividad 10-19 ocupados / 250+ × 100; dinamismo = natalidad − "
                 "mortalidad",
         favorable="Pymes con productividad cercana a la de las grandes, dinamismo positivo, gacelas presentes, "
                   "informalidad baja.",
         desfavorable="Brecha de productividad profunda, mortalidad mayor que natalidad, informalidad alta.",
         umbrales="Sin umbral; cuartiles. Modelos: Alemania (Mittelstand productivo), Italia (distritos "
                  "industriales), economías duales latinoamericanas (brecha muy alta).",
         sesgos="La demografía empresarial cubre ~35 países; la informalidad no aparece en estadísticas de "
                "empresas. Eurostat por tamaño desde 2021.",
         gobernanza="Muestra si la política industrial alcanza a las pymes o solo a las grandes; la dualidad "
                    "limita empleo de calidad y desarrollo regional.",
         evolucion="5 años: pandemia y crisis energética. 10 años: digitalización desigual. 20 años: "
                   "concentración. Señal temprana: mortalidad mayor que natalidad.",
         fuentes="OCDE (SDBS), Eurostat (SBS), ONUDI (ODS 9.3), OIT, registros nacionales de empresas.",
         temporalidad="adelantado",
         vacios="Supervivencia a 3 y 5 años fuera de la OCDE; densidad de pymes por habitante."),
    dict(n=26, nombre="Disponibilidad y calidad de técnicos industriales, ingenieros y formación dual/en planta",
         escala="manufactura y sistema educativo",
         definicion="Disponibilidad de personal técnico (técnicos, ingenieros, oficiales de mantenimiento, "
                    "operadores calificados) y de formación en la empresa. Representa la capacidad de operar, "
                    "mantener y mejorar equipamiento moderno.",
         metricas="De facto: composición ocupacional dentro de la manufactura (profesionales, técnicos, oficiales, "
                  "operadores, elementales; OIT); empresas con capacitación formal y trabajadores capacitados "
                  "(Enterprise Surveys); técnicos en I+D por millón. De otros pasos: graduados en ingeniería y "
                  "formación dual (paso educativo). Compuesto: índice de capital humano técnico = profesionales + "
                  "técnicos en manufactura (%) y capacitación.",
         formula="tecnificacion = (CIUO 2 + CIUO 3) / ocupados en manufactura × 100",
         favorable="Proporción creciente de técnicos y profesionales en planta, capacitación extendida.",
         desfavorable="Predominio de ocupaciones elementales, falta de técnicos que frena la automatización.",
         umbrales="Sin umbral; cuartiles. Modelos: Alemania, Suiza, Austria (formación dual), Corea (alta "
                  "proporción de ingenieros), maquila (mayoría de operadores de baja calificación).",
         sesgos="Las encuestas de fuerza de trabajo clasifican ocupaciones con criterios distintos; la "
                "capacitación de Enterprise Surveys mezcla ramas.",
         gobernanza="Revela la coordinación entre sistema educativo e industria; la escasez de técnicos es el "
                    "cuello de botella más citado en programas de Industria 4.0.",
         evolucion="5 años: competencias digitales. 10 años: envejecimiento de técnicos. 20 años: cambio de "
                   "ocupaciones por automatización. Señal temprana: vacantes técnicas sin cubrir.",
         fuentes="OIT (ILOSTAT), Enterprise Surveys, UNESCO (UIS), OCDE (Education at a Glance), Cedefop.",
         temporalidad="adelantado",
         vacios="Vacantes técnicas no cubiertas y calidad de la formación en planta: sin base internacional."),
    dict(n=27, nombre="Productividad física por hora trabajada y tasas de seguridad e higiene industrial "
                      "(siniestralidad)",
         escala="manufactura",
         definicion="Producción por hora de trabajo en la manufactura (idealmente en unidades físicas por rama, en "
                    "su defecto valor agregado constante) y frecuencia de accidentes laborales. Representa la "
                    "eficiencia del trabajo y la calidad de las condiciones en planta.",
         metricas="De facto: VAM constante por ocupado y por hora (calculado con VAM del BM, ocupados y horas de "
                  "la OIT); lesiones mortales y no mortales en la manufactura por 100.000 trabajadores (OIT). De "
                  "iure: normas de seguridad e higiene, ratificación de convenios OIT 155 y 187 (paso jurídico). "
                  "Compuesto: productividad segura = productividad por hora × (1 − siniestralidad normalizada).",
         formula="productividad_hora = VAM constante / (ocupados × horas semanales × 52); lesiones = casos / "
                 "trabajadores asegurados × 100.000",
         favorable="Productividad en alza con siniestralidad en baja.",
         desfavorable="Productividad estancada y siniestralidad alta o subregistrada.",
         umbrales="Sin umbral; cuartiles. Modelos: alta productividad con baja siniestralidad (Europa "
                  "occidental), alta siniestralidad en economías con fiscalización débil.",
         sesgos="El VAM y el empleo vienen de fuentes distintas (cuentas nacionales y encuestas de hogares); la "
                "siniestralidad depende de la cobertura del seguro (subregistro).",
         gobernanza="Muestra la capacidad de inspección laboral y la calidad del empleo industrial; la "
                    "productividad sostiene salarios y competitividad.",
         evolucion="5 años: recuperación post pandemia. 10 años: automatización y productividad. 20 años: "
                   "convergencia asiática. Señal temprana: productividad en caída.",
         fuentes="OIT (ILOSTAT), Banco Mundial WDI, OCDE (Productivity Database, STAN), Eurostat (ESAW).",
         temporalidad="rezagado",
         vacios="Productividad física por rama (unidades por hora) solo en estudios sectoriales."),
    # ===================== 10. Gobernanza industrial, ordenamiento y resiliencia =====================
    dict(n=28, nombre="Ordenamiento territorial industrial y compatibilidad con áreas urbanas y logísticas",
         escala="ciudad y región",
         definicion="Planificación de dónde se localiza la industria respecto de viviendas, nodos logísticos y "
                    "servicios, y conflictos que genera su cercanía. Representa la sostenibilidad territorial de la "
                    "industria.",
         metricas="De iure: planes de ordenamiento con zonas industriales. De facto: superficie de zonas "
                  "industriales en centros urbanos (LCZ 10, paso urbano); conflictos ambientales por plantas. "
                  "Compuesto: índice de compatibilidad por relevamiento.",
         formula="sin fórmula internacional",
         favorable="Zonas industriales planificadas, con acceso logístico y separadas de vivienda.",
         desfavorable="Industria mezclada con vivienda, conflictos recurrentes.",
         umbrales="Sin umbral internacional.",
         sesgos="El dato satelital de zona industrial no distingue tipo de industria.",
         gobernanza="Revela la coordinación entre ordenamiento urbano y política industrial.",
         evolucion="5 años: relocalización periférica. 10 años: polos logísticos. 20 años: reconversión de "
                   "suelo industrial central. Señal temprana: conflictos vecinales.",
         fuentes="GHSL (zonas climáticas locales), planes municipales, Atlas de Justicia Ambiental (EJAtlas).",
         temporalidad="estructural",
         vacios="KPI sin serie propia; usa la del paso urbano."),
    dict(n=29, nombre="Estabilidad y coherencia de la política industrial, compras públicas tecnológicas e incentivos "
                      "sectoriales",
         escala="nacional",
         definicion="Continuidad, coherencia y escala de los instrumentos de política industrial (incentivos "
                    "fiscales y directos, aranceles, compras públicas tecnológicas, regímenes sectoriales). "
                    "Representa la capacidad del Estado de sostener una estrategia en el tiempo.",
         metricas="De iure: apoyo fiscal a la I+D (% del PIB), apoyo directo a la I+D empresarial, arancel "
                  "aplicado a manufacturas. Mixto: I+D empresarial financiada por el Estado. De facto: cambios de "
                  "regímenes por año (relevamiento). Compuesto: índice de estabilidad = 1 − variabilidad de los "
                  "instrumentos en 10 años.",
         formula="estabilidad = 1 − desviación estándar / media de los instrumentos en ventana de 10 años",
         favorable="Instrumentos estables y evaluados.",
         desfavorable="Cambios frecuentes, incentivos sin evaluación.",
         umbrales="Sin umbral.",
         sesgos="Los incentivos fiscales son de toda la economía.",
         gobernanza="Revela la calidad institucional de la política industrial.",
         evolucion="5 años: IRA y CHIPS Act de EE. UU., Ley Europea de Chips. 10 años: vuelta de la política "
                   "industrial. 20 años: Consenso de Washington a nueva política industrial.",
         fuentes="OCDE (RDTAX), Banco Mundial WDI, Global Trade Alert, NIPO (FMI), ministerios.",
         temporalidad="adelantado",
         vacios="Global Trade Alert (globaltradealert.org) y NIPO del FMI no habilitados."),
    dict(n=30, nombre="Resiliencia manufacturera ante cortes energéticos, disrupciones de insumos y shocks "
                      "geopolíticos",
         escala="nacional",
         definicion="Capacidad de la manufactura de seguir produciendo o recuperarse ante cortes eléctricos, "
                    "faltantes de insumos críticos y shocks geopolíticos. Representa la robustez del aparato "
                    "productivo.",
         metricas="De facto: pérdidas por cortes, generadores (Enterprise Surveys); dependencia neta de insumos "
                  "estratégicos (Comtrade); exposición CBAM; dependencia energética (macro). De iure: "
                  "restricciones a la exportación propias. Compuesto: índice de resiliencia = media normalizada "
                  "inversa de las vulnerabilidades.",
         formula="resiliencia = 100 − media normalizada de (pérdidas por cortes, dependencia neta de insumos, "
                 "dependencia energética, exposición CBAM)",
         favorable="Baja dependencia, suministro eléctrico confiable, proveedores diversificados.",
         desfavorable="Alta dependencia y cortes frecuentes.",
         umbrales="Sin umbral.",
         sesgos="Indicadores de exposición, no de recuperación observada.",
         gobernanza="Revela la capacidad estatal de anticipar shocks.",
         evolucion="5 años: crisis de suministro 2021-2022. 10 años: estrategias de seguridad económica. 20 años: "
                   "fragmentación geoeconómica. Señal temprana: nuevos controles de exportación.",
         fuentes="Enterprise Surveys, UN Comtrade, OCDE, AIE.",
         temporalidad="adelantado",
         vacios="Tiempos de recuperación observados ante shocks: sin base."),
]

MARCO = """
## Marco metodológico

**Unidad, clave y escalas.** El panel es país-año (clave `iso3` + `anio`, ISO 3166-1 alfa-3), igual que el resto
del proyecto. Cada variable declara su **escala** (`escala`): *manufactura* (sección C de la CIIU rev. 4 o D de la
rev. 3), *industria* (B-F, cuando la fuente no separa la manufactura: energía y emisiones), *economia* (todas las
actividades: I+D, patentes, circularidad), *empresas_formales* (Enterprise Surveys: empresas privadas formales con
5+ empleados) o *comercio_sa* (capítulos y partidas del Sistema Armonizado). La columna `ciiu` dice la
clasificación sectorial exacta. El desglose a 2-4 dígitos CIIU (por rama) y por planta queda para el análisis de un
país con su censo o encuesta industrial: a escala mundial solo hay 5 ramas (ONUDI) y la matriz insumo-producto
ICIO de la OCDE (45 ramas, 76 economías).

**De iure y de facto (siempre separados).** Cada variable lleva `plano`: *iure* (norma, plan, incentivo o
restricción formal), *facto* (capacidad instalada o resultado físico observado en planta) o *mixto* (instrumento
que solo existe si se ejecuta: apoyo público recibido, precio del carbono efectivo). El puntaje de cada dimensión se
publica en tres números: subíndice de iure, subíndice de facto y **brecha de implementación** = iure − facto (en
puntos 0-100). La mayoría de las variables de iure de la industria (planes, regímenes de proveedores, parques
declarados) no tiene base comparable: en esas dimensiones la brecha queda sin calcular y se dice.

**Tipo de dato.** *registro* (estadística oficial), *encuesta* (empresas, hogares, innovación), *cuentas*
(insumo-producto TiVA), *comercio* (aduanas por capítulo SA), *modelado* (EDGAR, AQUASTAT), *politica* (existencia o
conteo de instrumentos) e *indice* (compuesto ajeno, como el de complejidad). Se distinguen siempre: datos
observados, auditorías técnicas y de calidad (certificaciones), estimaciones modeladas y declaraciones sectoriales.
No se mezclan sin decirlo.

**Años de referencia.** Cada variable guarda su año real. Enterprise Surveys: una ola por país cada 3-6 años. TiVA:
1995-2022 con estimaciones recientes. Comtrade: 2004, 2009 y 2014-2024 (para la evolución a 5, 10 y 20 años). La
intensidad energética industrial mundial termina en 2012 y el ranking de complejidad OEC en 2016: son historia, no
dato actual. Para comparar se usa el último dato con su año visible, nunca más de 5 años para variables de
coyuntura (capacidad, cortes, comercio) ni más de 10 para estructura (composición del VAM, ocupaciones).

**Normalización a 0-100.** 1) Orientar con `sentido` (las de −1 se invierten). 2) Winsorizar en los percentiles 2,5 y
97,5 del año de referencia. 3) Min-max a 0-100 contra el rango mundial; alternativa: rango percentil. 4) Las de
sentido 0 (participación en cadenas, utilización de capacidad, composición por ramas, importaciones de bienes de
capital, aranceles, apoyo fiscal) se puntúan por **distancia al rango intercuartílico de los pares**, no por "más es
mejor": así el modelo no premia un único modelo industrial. Los cuartiles mundiales de cada variable (último dato de
cada país en los últimos 10 años) están en `variables_kpi.csv` (columnas p25, mediana, p75): son las referencias
calculadas; las publicadas se citan en cada ficha con su fuente.

**Control por perfil sectorial y escala.** Antes de comparar se controlan los factores que no son gestión: perfil
sectorial (peso de las 5 ramas ONUDI en el VAM y de las exportaciones primarias), escala de mercado (población y VAM
total), dotación energética (dependencia energética y electricidad renovable), dotación de recursos (rentas de
recursos naturales, en el panel) y etapa de industrialización (VAM por habitante). Dos vías: a) comparar solo
contra pares; b) residualizar cada variable sobre esos factores (regresión entre países del mismo año) y puntuar el
residuo, que es el desempeño "dado su perfil". Ejemplo: la intensidad energética de un país con mucha siderurgia
se compara con la de otros países siderúrgicos, no con la de uno de ensamblaje electrónico.

**Ponderación e índices compuestos.** Base: pesos iguales entre variables de un KPI y entre KPI de una dimensión, con
la regla de que de iure y de facto pesan lo mismo dentro de cada KPI cuando hay de los dos. El índice compuesto de
cada dimensión es la media de sus KPI; **no se publica un número único del país** como resultado principal: se
muestran las diez dimensiones, sus brechas de implementación, la **brecha gran empresa-pyme** (cooperación con
universidades, apoyo público, productividad por tamaño, VAM de grandes) y las contradicciones internas.

**Análisis de sensibilidad.** Se recalculan los puntajes con: (i) pesos iguales; (ii) versión conservadora (las
variables *modelado*, las de cobertura menor a un tercio de los países y las de más de 5 años pesan la mitad);
(iii) pesos por componentes principales dentro de cada dimensión; (iv) normalización por rango percentil; (v) sin
las variables de Enterprise Surveys (muestra de empresas formales). Se informa el rango de puestos de cada país en
las cinco versiones: si cambia más de un cuartil, el puntaje se marca como inestable.

**Datos faltantes, informalidad y subregistro.** No se imputan ceros. Se arrastra el último dato hasta 5 años
(coyuntura) o 10 (estructura) con marca de antigüedad. Un KPI se calcula si tiene al menos la mitad de sus
variables y al menos una de facto; una dimensión, si tiene 2 de sus 3 KPI. Informalidad: cuando el empleo informal
en la manufactura (OIT) supera el 50 %, los KPI basados en registros de empresas y encuestas a empresas formales
(5, 10, 12, 17, 20, 25, 27) llevan la advertencia "cubre solo la industria formal". Subregistro tecnológico: robots,
IA, certificaciones e I+D se miden mal en pymes y en filiales; la siniestralidad depende de la cobertura del seguro
(subregistro donde la cobertura es baja).

**Comparación internacional.** Pares = región, nivel de ingreso, etapa de industrialización (cuartil de VAM por
habitante), perfil sectorial dominante (procesamiento de recursos, manufactura diversificada, ensamblaje para
exportación) y escala (población). Modelos industriales de referencia, no tipologías a premiar: manufactura
avanzada asiática (Japón, Corea, Taiwán, China costera), manufactura avanzada europea (Alemania, Suiza, Italia del
norte), industria de proceso sobre recursos naturales (Chile, Australia, Noruega, Brasil en parte), maquila y
ensamblaje para exportación (México en zonas francas, Vietnam, Bangladesh en confección). Se informa la posición
dentro de los pares y en el mundo.

**Causalidad.** Las correlaciones entre países no prueban causalidad. Las relaciones causales del análisis sistémico
serán solo las respaldadas por literatura de economía industrial (p. ej. importación de bienes de capital →
aprendizaje de uso pero no de diseño; escasez de técnicos → subutilización de maquinaria automatizada; cortes
eléctricos → autogeneración cara → pérdida de competitividad de pymes intensivas en energía). **Ensamblaje nominal no
es manufactura compleja:** por eso las exportaciones de alta tecnología se leen siempre junto al contenido nacional
(TiVA) y la dependencia de insumos.

**Indicadores adelantados, rezagados y estructurales.** Adelantados: utilización de capacidad, importación de
bienes de capital, I+D empresarial, patentes, robots, proveedores, restricciones de insumos, precio del carbono.
Rezagados: participación en cadenas, productividad, siniestralidad, residuos, parques. Estructurales: complejidad,
composición del VAM, transformación de materias primas, infraestructura de calidad, ordenamiento territorial.

**Contradicciones a vigilar (base del futuro sistema de alertas y banderas rojas).**
1. Exportaciones de tecnología media-alta ≥ 50 % y contenido nacional < 60 %: ensamblaje de alta tecnología sin
   integración nacional (`es_ensamblaje_sin_integracion`).
2. Patentes de residentes altas y cooperación empresa-universidad baja: patentes académicas sin transferencia a
   fábrica (`es_patentes_sin_transferencia`).
3. Robots en planta y red eléctrica inestable (muchas empresas con generador): automatización sobre suelo frágil
   (las dos fuentes casi no coinciden en países: se evalúa en el análisis de cada país).
4. Densidad de robots en alza y técnicos en manufactura en baja: automatización sin capacidad de mantenimiento.
5. Exportaciones CBAM ≥ 5 % sin precio del carbono ni mercado de emisiones: riesgo de exclusión desde 2026
   (`es_cbam_sin_precio_carbono`).
6. Dependencia neta de semiconductores ≈ 1 y restricciones de exportación crecientes en proveedores.
7. Apoyo público a la innovación concentrado en grandes empresas (pymes con apoyo muy inferior).
8. VAM por habitante en baja con exportaciones primarias en alza: reprimarización.
9. Productividad por hora en alza con siniestralidad en alza: intensificación sin seguridad.
10. Utilización de capacidad baja persistente con importación de bienes de capital en baja: desinversión y
    obsolescencia.

**Lo que NO entra.** Siguiendo el pedido, no hay indicadores macroeconómicos ni financieros generales (PIB,
inflación, deuda, déficit, tasas, tipo de cambio, balanza comercial agregada, mercados financieros). El VAM aparece
solo como denominador físico-productivo (productividad, intensidad de emisiones y residuos) y como estructura
(ODS 9.2.1); el comercio aparece solo por capítulo de producto (bienes de capital, insumos críticos, bienes CBAM),
nunca como saldo agregado. "% del PIB" se usa solo como relación de esfuerzo en I+D e incentivos, que es la
convención internacional (Manual de Frascati).
"""


def _lista(x):
    return ", ".join(str(k) for k in x)


FUENTES = {"BM": "Banco Mundial", "OWID": "Our World in Data", "EUROSTAT": "Eurostat", "OCDE": "OCDE",
           "OIT": "OIT ILOSTAT"}


def tabla_variables(cobertura, panel_cols):
    filas = []

    def cob(col):
        c = cobertura.loc[col] if col in cobertura.index else None
        campos = ["paises_con_dato", "primer_anio", "ultimo_anio", "paises_dato_reciente", "p25", "mediana", "p75"]
        return {k: (None if c is None else c.get(k)) for k in campos}

    for v in VARIABLES_DESCARGA:
        filas.append({
            "kpi": _lista(v["kpi"]), "variable": v["columna"], "origen": "descarga nueva",
            "fuente": FUENTES[v["fuente"]], "codigo": v["codigo"],
            "filtro": "; ".join(f"{k}={w}" for k, w in (v.get("filtro") or {}).items()),
            "unidad": v["unidad"], "sentido": v["sentido"], "plano": v["plano"], "tipo_dato": v["tipo"],
            "escala": v["escala"], "ciiu": v["ciiu"], "tabla": v["tabla"], "descripcion": v["descripcion"],
            **cob(v["columna"])})
    for col, (kpis, tabla, unidad, sentido, formula) in CALCULADAS.items():
        comtrade = col.startswith(("importaciones_", "exportaciones_bienes", "exportaciones_semi",
                                   "exportaciones_tierras", "exportaciones_quimicos", "exportaciones_metales",
                                   "dependencia_neta", "bienes_capital", "cobertura_bienes"))
        ocup = col.endswith("_pct_empleo_manuf")
        filas.append({"kpi": _lista(kpis), "variable": col, "origen": "calculada (extraer_industria.py)",
                      "fuente": "UN Comtrade" if comtrade else ("OIT ILOSTAT" if ocup else "cálculo propio"),
                      "unidad": unidad, "sentido": sentido,
                      "plano": "facto", "tipo_dato": "comercio" if comtrade else "registro",
                      "escala": "comercio_sa" if comtrade else "manufactura", "tabla": tabla, "descripcion": formula,
                      **cob(col)})
    for col, (kpis, origen) in EXISTENTES.items():
        filas.append({"kpi": _lista(kpis), "variable": col, "origen": f"ya en el proyecto: {origen}",
                      "descripcion": "" if col in panel_cols else "AVISO: no está en el panel"})
    for concepto, (kpis, origen) in OTROS_HILOS.items():
        filas.append({"kpi": _lista(kpis), "variable": concepto, "origen": f"otro paso: {origen}"})
    for col, (kpis, unidad, sentido, formula) in DERIVADAS.items():
        filas.append({"kpi": _lista(kpis), "variable": col, "origen": "calculada (vista v_pais_industria)",
                      "unidad": unidad, "sentido": sentido, "descripcion": formula})
    t = pd.DataFrame(filas)
    t["_k"] = t.kpi.str.split(",").str[0].astype(int)
    return t.sort_values(["_k", "origen", "variable"], kind="stable").drop(columns="_k")


def tabla_kpis(variables):
    filas = []
    for k in KPIS:
        n = k["n"]
        vars_k = variables[variables.kpi.str.split(", ").apply(lambda ks: str(n) in ks)]
        nuevas = vars_k.origen.isin(["descarga nueva", "calculada (extraer_industria.py)"])
        filas.append({
            "kpi": n, "dimension": DIMENSIONES[DIMENSION_KPI[n]], "nombre": k["nombre"], "escala": k["escala"],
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
    assert [k["n"] for k in KPIS] == list(range(1, 31)), "faltan fichas"
    variables = tabla_variables(cobertura, panel_cols)
    kpis = tabla_kpis(variables)
    variables.to_csv(carpeta / "variables_kpi.csv", index=False)
    kpis.to_csv(carpeta / "matriz_maestra_30_kpi.csv", index=False)
    with pd.ExcelWriter(carpeta / "matriz_maestra_30_kpi.xlsx", engine="openpyxl") as x:
        kpis.to_excel(x, sheet_name="Matriz_30_KPI", index=False)
        variables.to_excel(x, sheet_name="Variables", index=False)
        pd.DataFrame({
            "rotulo": ["iure", "facto", "mixto", "registro", "encuesta", "cuentas", "comercio", "modelado",
                       "politica", "indice", "manufactura", "industria", "economia", "empresas_formales",
                       "comercio_sa"],
            "significado": ["norma, plan, incentivo o restricción formal", "capacidad o resultado físico observado",
                            "instrumento que existe solo si se ejecuta", "estadística oficial o administrativa",
                            "encuesta a empresas, hogares o de innovación", "insumo-producto (TiVA)",
                            "aduanas por capítulo del Sistema Armonizado", "estimación con modelo",
                            "existencia o conteo de instrumentos", "índice compuesto de otra institución",
                            "sección C de la CIIU", "secciones B-F de la CIIU", "todas las actividades",
                            "empresas privadas formales de 5+ empleados (Enterprise Surveys)",
                            "partidas del Sistema Armonizado"]}
        ).to_excel(x, sheet_name="Rotulos", index=False)
        for hoja in x.sheets.values():
            for col in hoja.columns:
                hoja.column_dimensions[col[0].column_letter].width = min(
                    60, max(10, max(len(str(c.value or "")) for c in col[:40]) * 0.9))
            hoja.freeze_panes = "B2"

    nuevas = variables.origen.isin(["descarga nueva", "calculada (extraer_industria.py)"])
    md = ["# Matriz maestra de 30 KPI industriales, manufactureros y de transformación física de valor", "",
          "Proyecto *Country Industrial, Manufacturing & Productive Intelligence*. Archivo generado por "
          "`industria_manufactura/extraer_industria.py` desde `matriz_industria.py` (no editar a mano).",
          "",
          f"- {len(kpis)} KPI en {len(DIMENSIONES)} dimensiones; {(variables.origen == 'descarga nueva').sum()} "
          f"variables nuevas descargadas, {variables.origen.str.startswith('calculada (extraer').sum()} calculadas "
          f"con ellas (incluye los agregados de Comtrade), {variables.origen.str.startswith('ya en').sum()} que el "
          f"proyecto ya tenía, {variables.origen.str.startswith('otro paso').sum()} conceptos de otros pasos y "
          f"{variables.origen.str.startswith('calculada (vista').sum()} banderas de la vista del master.",
          f"- Plano de las variables nuevas: {(variables[nuevas].plano == 'iure').sum()} de iure, "
          f"{(variables[nuevas].plano == 'facto').sum()} de facto, {(variables[nuevas].plano == 'mixto').sum()} mixtas.",
          "- Detalle por variable (código, plano, tipo, escala, clasificación CIIU/SA, países con dato, primer y "
          "último año, cuartiles mundiales): `variables_kpi.csv` y la hoja *Variables* de `matriz_maestra_30_kpi.xlsx`.",
          "- Cómo se actualiza: `python industria_manufactura/extraer_industria.py` (desde `etl/`) baja los datos a "
          "`datos/pais_ind_*_anual.csv` (clave iso3 + anio) y reescribe esta matriz; después "
          "`paso3_dimensiones_nuevas.py` los suma al panel y `modelo_unificado/construir_master.py` a la base "
          "(tablas `hecho_pais_ind_*`, vista `v_pais_industria`). La rutina mensual lo hace sola.",
          "", MARCO.strip(), "",
          "## Resumen de la matriz", "",
          "| KPI | Dimensión | Indicador | Variables (nuevas) | iure/facto/mixto | Temporalidad |",
          "|---|---|---|---|---|---|"]
    for _, r in kpis.iterrows():
        md.append(f"| {r.kpi} | {r.dimension} | {r.nombre} | {r.n_variables} ({r.n_nuevas}) | "
                  f"{r.n_iure}/{r.n_facto}/{r.n_mixto} | {r.temporalidad} |")
    md += ["", "## Fichas por KPI", ""]
    for _, r in kpis.iterrows():
        md += [f"### {r.kpi}. {r.nombre}", f"*{r.dimension}* · Escala y clasificación: {r.escala}", "",
               f"- **A. Conceptualización.** {r.A_definicion}",
               f"- **B. Variables y métricas.** {r.B_metricas} Fórmula: {r.B_formula}",
               f"- **C. Interpretación.** Favorable: {r.C_favorable} Desfavorable: {r.C_desfavorable} "
               f"Referencias y modelos industriales: {r.C_referencias_y_modelos} Limitaciones: {r.C_limitaciones}",
               f"- **D. Gobernanza y política industrial.** {r.D_gobernanza}",
               f"- **E. Evolución.** {r.E_evolucion}",
               f"- **F. Fuentes.** {r.F_fuentes}",
               f"- **Variables en la base:** `{'`, `'.join(r.variables.split(', '))}`" if r.variables else
               "- **Variables en la base:** ninguna todavía",
               f"- **Vacíos de datos:** {r.vacios_de_datos}", ""]
    (carpeta / "MATRIZ_MAESTRA_30_KPI.md").write_text("\n".join(md), encoding="utf-8")
    print(f"   -> matriz: {len(kpis)} KPI, {len(variables)} filas de variables "
          f"(MATRIZ_MAESTRA_30_KPI.md, matriz_maestra_30_kpi.csv/.xlsx, variables_kpi.csv)")
