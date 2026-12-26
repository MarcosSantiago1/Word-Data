"""
MATRIZ MAESTRA DE LOS 30 KPI AGROECOLÓGICOS, REGENERATIVOS Y DE SOBERANÍA ALIMENTARIA (fuente única de verdad).

Proyecto "Country Agroecological, Regenerative & Food Sovereignty Intelligence" (diciembre 2026). Primera
instrucción del pedido: la matriz maestra y un marco metodológico reproducible, sin analizar todavía un país.
Exclusión explícita del pedido: nada de PIB, inflación, deuda, déficit, tasas, tipo de cambio, balanza comercial
agregada ni mercados financieros. El apoyo público a la agricultura (OCDE) entra como instrumento de política
agraria sectorial, no como indicador fiscal general.

De acá salen:
  - VARIABLES_DESCARGA: lo que baja extraer_agroecologia.py de FAO y la ONU vía Our World in Data (OWID), de la
    OCDE (indicadores agroambientales y de apoyo a la agricultura), de Eurostat y del Banco Mundial.
  - CALCULADAS_EXTRACCION: variables que la extracción calcula con series ya bajadas (p. ej. volatilidad del
    rendimiento de cereales).
  - EXISTENTES / OTROS_HILOS: variables que el KPI usa y ya están en el proyecto: se nombran, no se duplican.
  - DERIVADAS: las que calcula la vista v_pais_agroecologia del master.
  - KPIS: la ficha de cada KPI (A conceptualización, B variables y métricas, C interpretación, D gobernanza y
    política agroalimentaria, E evolución, F fuentes), su escala y sus vacíos de datos.
  - MARCO: marco metodológico (scoring 0-100, de iure / de facto, control por bioma, sensibilidad, alertas).
  - escribir_matriz(): MATRIZ_MAESTRA_30_KPI.md, matriz_maestra_30_kpi.csv, variables_kpi.csv y
    matriz_maestra_30_kpi.xlsx (con la cobertura real de cada variable).

Convenciones de cada variable:
  plano    iure  = norma, compromiso o designación formal (ley, tratado, área protegida declarada, política);
           facto = resultado biofísico, productivo o social observado en el territorio;
           mixto = instrumento de política ejecutado (gasto, apoyo pagado) o evaluación que combina ambos.
  sentido  +1 = más es mejor para un sistema agroalimentario regenerativo y soberano; -1 = más es peor;
           0 = depende del contexto o es denominador (se interpreta con la ficha, no se puntúa directo).
  tipo     registro (estadística oficial o censal), encuesta (hogares o productores), medicion (monitoreo de
           laboratorio o de campo: aguas, aves), satelital (teledetección), modelado (estimación con modelo o
           balance), politica (existencia de norma o adhesión: 1/0 o escala), autoevaluacion (lo informa el
           propio Estado a un organismo internacional).
  escala   nacional (promedio o total del país), muestra_monitoreo (red de sitios de monitoreo), relevamiento
           (encuesta de estructura de explotaciones de la UE: unidades sobre el umbral estadístico).
"""

from pathlib import Path

import pandas as pd

DIMENSIONES = {
    1: "Salud del suelo y regeneración edáfica",
    2: "Agrobiodiversidad y autonomía genética",
    3: "Autonomía de insumos y transición libre de agrotóxicos",
    4: "Gestión hídrica y ciclos ecológicos",
    5: "Soberanía alimentaria y nutrición territorial",
    6: "Tenencia de la tierra y tejido rural",
    7: "Comercialización, certificación y circuitos cortos",
    8: "Extensión, conocimiento y co-innovación",
    9: "Resiliencia climática y balance energético",
    10: "Gobernanza agroecológica y ordenamiento territorial",
}
DIMENSION_KPI = {k: (k - 1) // 3 + 1 for k in range(1, 31)}

# Tablas de salida (archivo en datos/ -> tabla del master hecho_pais_agro_<clave>)
ARCHIVO_TABLA = {
    "suelo": "pais_agro_suelo_tierra_anual.csv",
    "biodiversidad": "pais_agro_agrobiodiversidad_anual.csv",
    "insumos": "pais_agro_insumos_nutrientes_anual.csv",
    "agua": "pais_agro_agua_anual.csv",
    "alimentacion": "pais_agro_alimentacion_anual.csv",
    "rural": "pais_agro_rural_conocimiento_anual.csv",
    "clima": "pais_agro_clima_territorio_anual.csv",
}


def _v(kpi, columna, fuente, codigo, tabla, unidad, sentido, tipo, plano, descripcion, escala="nacional", **extra):
    return {"kpi": kpi if isinstance(kpi, list) else [kpi], "columna": columna, "fuente": fuente,
            "codigo": codigo, "tabla": tabla, "unidad": unidad, "sentido": sentido, "tipo": tipo,
            "plano": plano, "escala": escala, "descripcion": descripcion, **extra}


def _owid(kpi, columna, slug, columna_owid, tabla, unidad, sentido, tipo, plano, descripcion, **extra):
    """Series de FAOSTAT, de la base mundial de los ODS (UNSD) y de estudios publicados, vía Our World in Data."""
    return _v(kpi, columna, "OWID", slug, tabla, unidad, sentido, tipo, plano, descripcion,
              columna_owid=columna_owid, **extra)


def _aei(kpi, columna, medida, tabla, unidad, sentido, tipo, plano, descripcion, filtros=None, **extra):
    """OCDE, indicadores agroambientales (DSD_AGRI_ENV@DF_AEI): países OCDE y algunos socios.
    filtros: dimensión -> lista de códigos; si la lista tiene varios, se suman (p. ej. niveles de erosión)."""
    return _v(kpi, columna, "OCDE", medida, tabla, unidad, sentido, tipo, plano, descripcion,
              flujo="OECD.TAD.ARP,DSD_AGRI_ENV@DF_AEI,", filtros=filtros or {}, **extra)


def _pse(kpi, columna, medida, unidad, sentido, descripcion, filtros=None):
    """OCDE, seguimiento de políticas agrícolas (DSD_AGR_POLIND@DF_MONEVA): 54 países (UE como bloque) con
    estimaciones de apoyo al productor (PSE) y de servicios generales (GSSE). Plano mixto: gasto ejecutado."""
    return _v(kpi, columna, "OCDE", medida, "rural", unidad, sentido, "registro", "mixto", descripcion,
              flujo="OECD.TAD.ARP,DSD_AGR_POLIND@DF_MONEVA,", filtros=filtros or {})


def _eu(kpi, columna, dataset, filtro, tabla, unidad, sentido, descripcion, tipo="registro", escala="relevamiento",
        plano="facto"):
    """Eurostat (UE, AELC y candidatos; geo en ISO-2 de Eurostat). Un filtro con lista de códigos se suma."""
    return _v(kpi, columna, "EUROSTAT", dataset, tabla, unidad, sentido, tipo, plano, descripcion, escala=escala,
              filtro=filtro)


def _bm(kpi, columna, codigo, tabla, unidad, sentido, tipo, plano, descripcion):
    """Banco Mundial, Indicadores del Desarrollo Mundial (WDI)."""
    return _v(kpi, columna, "BM", codigo, tabla, unidad, sentido, tipo, plano, descripcion)


def _fao(kpi, columna, dataset, calculo, args, tabla, unidad, sentido, tipo, plano, descripcion, escala="nacional"):
    """FAOSTAT, descarga masiva (bulks-faostat.fao.org): cálculo de fao_agroecologia.py sobre el dataset."""
    return _v(kpi, columna, "FAO", dataset, tabla, unidad, sentido, tipo, plano, descripcion, escala=escala,
              calculo=calculo, args=args)


# ---------------------------------------------------------------------------
# Variables que se bajan
# ---------------------------------------------------------------------------
VARIABLES_DESCARGA = [
    # ===== Dimensión 1: suelo =====
    _owid([1, 2], "tierra_degradada_pct", "share-degraded-land", "_15_3_1__ag_lnd_dgrd", "suelo", "% de la superficie",
          -1, "autoevaluacion", "facto",
          "ODS 15.3.1 (CNULD): proporción de tierra degradada (cambios en cobertura, productividad primaria neta y "
          "carbono orgánico del suelo), informada por cada país"),
    _owid(2, "tierra_montana_degradada_pct", "share-of-mountain-land-that-is-degraded",
          "_15_4_2__er_mtn_dgrdp__total", "suelo", "% de la superficie de montaña", -1, "satelital", "facto",
          "ODS 15.4.2 (FAO): proporción de la superficie de montaña degradada"),
    _aei(2, "tierra_agricola_erosion_hidrica_moderada_a_severa_pct", "WATER_SOIL", "suelo",
         "% de la superficie agrícola", -1, "modelado", "facto",
         "OCDE: superficie agrícola con riesgo de erosión hídrica moderado, alto o severo (suma de las clases MD, "
         "HG y SV; cada país define los cortes en t/ha/año)",
         filtros={"EROSION_LEVEL": ["MD", "HG", "SV"]}),
    _eu(2, "superficie_erosion_hidrica_severa_pct", "sdg_15_50", {"unit": "PC"}, "suelo", "% de la superficie",
        -1, "Eurostat/JRC (ODS 15.50): superficie natural y agrícola con erosión hídrica severa (> 10 t/ha/año, "
            "modelo RUSLE)", tipo="modelado", escala="nacional"),
    _aei([1, 26], "co2_tierras_cultivo_lulucf_t", "CL_CO2", "suelo", "t CO₂e", -1, "modelado", "facto",
         "OCDE (inventarios CMNUCC): CO₂ neto de las tierras de cultivo (UTCUTS). Negativo = captura neta "
         "(aumento de carbono en suelo y biomasa); positivo = pérdida"),
    _aei([1, 26], "co2_pastizales_lulucf_t", "GL_CO2", "suelo", "t CO₂e", -1, "modelado", "facto",
         "OCDE (inventarios CMNUCC): CO₂ neto de los pastizales (UTCUTS). Negativo = captura neta"),
    _eu(3, "tierra_arable_relevada_ha", "ef_mp_soil",
        {"soil_cov": "ARA", "farmtype": "TOTAL", "arable": "TOTAL", "crop_rot": "TOTAL", "statinfo": "TOTAL",
         "unit": "HA"}, "suelo", "ha", 0,
        "Eurostat, encuesta de estructura de explotaciones (prácticas de manejo): tierra arable relevada "
        "(denominador de la cobertura invernal)"),
    _eu(3, "tierra_arable_suelo_desnudo_invierno_ha", "ef_mp_soil",
        {"soil_cov": "SC_BARE", "farmtype": "TOTAL", "arable": "TOTAL", "crop_rot": "TOTAL", "statinfo": "TOTAL",
         "unit": "HA"}, "suelo", "ha", -1, "Eurostat: tierra arable con suelo desnudo en invierno"),
    _eu(3, "tierra_arable_cultivo_cobertura_ha", "ef_mp_soil",
        {"soil_cov": "SC_COV_INTCR", "farmtype": "TOTAL", "arable": "TOTAL", "crop_rot": "TOTAL",
         "statinfo": "TOTAL", "unit": "HA"}, "suelo", "ha", +1,
        "Eurostat: tierra arable con cultivo de cobertura o intermedio en invierno"),
    _eu(3, "tierra_arable_rastrojo_ha", "ef_mp_soil",
        {"soil_cov": "SC_PLRES", "farmtype": "TOTAL", "arable": "TOTAL", "crop_rot": "TOTAL", "statinfo": "TOTAL",
         "unit": "HA"}, "suelo", "ha", +1, "Eurostat: tierra arable cubierta con residuos de cosecha en invierno"),
    _owid([3, 4], "tierras_cultivo_ha", "cropland-area", "cropland__00006620__area__005110__hectares", "suelo",
          "ha", 0, "registro", "facto",
          "FAOSTAT: tierras de cultivo (arables + cultivos permanentes); denominador de las cargas por hectárea"),
    _owid([3, 28], "tierra_agricola_ha", "agricultural-land", "agricultural_land__00006610__area__005110__hectares",
          "suelo", "ha", 0, "registro", "facto", "FAOSTAT: tierra agrícola (cultivos + praderas y pasturas permanentes)"),
    _owid([3, 6], "praderas_pasturas_permanentes_ha", "area-of-permanent-meadows-and-pastures",
          "permanent_meadows_and_pastures__00006655__area__005110__hectares", "suelo", "ha", 0, "registro", "facto",
          "FAOSTAT: praderas y pasturas permanentes (cobertura perenne; incluye pastizales naturales)"),
    _bm([3, 4], "cultivos_permanentes_pct_superficie", "AG.LND.CROP.ZS", "suelo", "% de la superficie", 0,
        "registro", "facto", "FAO vía Banco Mundial: cultivos permanentes (frutales, café, cacao, palma, vid)"),
    _owid([28], "tierra_agricola_pct_superficie", "share-of-land-area-used-for-agriculture", "ag_lnd_agri_zs",
          "suelo", "% de la superficie", 0, "registro", "facto", "FAO: tierra agrícola como % de la superficie"),
    _owid([1, 7, 29], "agricultura_sostenible_2_4_1_puntaje_1_5", "progress-toward-productive-and-sustainable-agriculture",
          "_2_4_1__ag_lnd_sust_prxts", "suelo", "puntaje 1-5", +1, "modelado", "facto",
          "ODS 2.4.1 (FAO, indicador sustituto): puntaje de tendencia hacia una agricultura productiva y "
          "sostenible (combina subindicadores de suelo, agua, nutrientes, plaguicidas, biodiversidad y "
          "productividad; 5 = mejor)"),

    # ===== Dimensión 2: agrobiodiversidad =====
    *[_owid(4, f"cosechada_{nombre}_ha", "land-area-per-crop-type", col, "biodiversidad", "ha", 0, "registro",
            "facto", f"FAOSTAT: superficie cosechada de {etiqueta}")
      for nombre, col, etiqueta in [
          ("soja", "soybeans__00000236__area_harvested__005312__hectares", "soja"),
          ("maiz", "maize__00000056__area_harvested__005312__hectares", "maíz"),
          ("trigo", "wheat__00000015__area_harvested__005312__hectares", "trigo"),
          ("arroz", "rice__00000027__area_harvested__005312__hectares", "arroz"),
          ("cana_azucar", "sugar_cane__00000156__area_harvested__005312__hectares", "caña de azúcar"),
          ("colza", "rapeseed__00000270__area_harvested__005312__hectares", "colza")]],
    _aei([4, 5], "cultivos_transgenicos_ha", "T_CROP", "biodiversidad", "ha", 0, "registro", "facto",
         "OCDE: superficie con cultivos transgénicos (indicador de dependencia de semilla patentada y de "
         "simplificación varietal, no de inocuidad)"),
    _aei(4, "indice_aves_agricolas", "BIRDS", "biodiversidad", "índice (año base del país = 100)", +1, "medicion",
         "facto", "OCDE: índice de poblaciones de aves de ambientes agrícolas (monitoreo de campo)",
         escala="muestra_monitoreo"),
    _owid(5, "recursos_geneticos_vegetales_accesiones_n", "number-of-accessions-of-plant-genetic-resources-secured-in-conservation-facilities",
          "_2_5_1__er_grf_plntstor", "biodiversidad", "número de accesiones", +1, "registro", "facto",
          "ODS 2.5.1.a (FAO WIEWS): accesiones de recursos fitogenéticos conservadas a mediano o largo plazo"),
    _owid(5, "razas_locales_riesgo_extincion_pct", "proportion-of-local-breeds-at-risk-of-extinction",
          "_2_5_2__er_rsk_lbreds", "biodiversidad", "% de las razas locales con riesgo conocido", -1,
          "autoevaluacion", "facto", "ODS 2.5.2 (FAO DAD-IS): razas locales de ganado en riesgo de extinción"),
    _owid(5, "razas_locales_material_conservado_n", "proportion-of-animal-breeds-genetic-conservation",
          "_2_5_1__er_grf_animrcntn", "biodiversidad", "número de razas", +1, "autoevaluacion", "facto",
          "ODS 2.5.1.b (FAO DAD-IS): razas locales con material genético conservado suficiente para reconstituirlas"),
    _owid([5, 24], "es_parte_tirfaa", "countries-to-the-international-treaty-on-plant-genetic-resources",
          "_15_6_1__er_cbd_ptypgrfa", "biodiversidad", "1/0", +1, "politica", "iure",
          "ODS 15.6.1: parte del Tratado Internacional sobre los Recursos Fitogenéticos para la Alimentación y la "
          "Agricultura (TIRFAA, reconoce los derechos del agricultor, art. 9)"),
    _owid(24, "es_parte_protocolo_nagoya", "countries-that-are-parties-to-the-nagoya-protocol",
          "_15_6_1__er_cbd_nagoya", "biodiversidad", "1/0", +1, "politica", "iure",
          "ODS 15.6.1: parte del Protocolo de Nagoya (acceso a recursos genéticos y conocimientos tradicionales "
          "asociados, y participación en los beneficios)"),
    _owid(24, "medidas_acceso_beneficios_abs_n", "countries-to-access-and-benefit-sharing-clearing-house",
          "_15_6_1__er_cbd_absclrhs", "biodiversidad", "número de medidas", +1, "politica", "iure",
          "ODS 15.6.1: medidas legislativas, administrativas o de política sobre acceso y participación en los "
          "beneficios informadas al Centro de Intercambio (CDB)"),
    _owid(6, "bovinos_cabezas", "cattle-livestock-count-heads", "cattle__00000866__stocks__005111__animals",
          "biodiversidad", "cabezas", 0, "registro", "facto", "FAOSTAT: existencias de ganado bovino"),
    _aei([6, 12], "estiercol_produccion_n_t", "A1", "biodiversidad", "t de N", 0, "modelado", "facto",
         "OCDE (balance de nutrientes): nitrógeno contenido en el estiércol producido por el ganado",
         filtros={"NUTRIENTS": ["NITROGEN"]}),
    _eu(6, "sau_relevada_ha", "ef_lus_main",
        {"crops": "UAA", "farmtype": "TOTAL", "so_eur": "TOTAL", "uaarea": "TOTAL", "statinfo": "TOTAL",
         "unit": "HA"}, "biodiversidad", "ha", 0, "Eurostat: superficie agrícola utilizada (SAU) relevada"),
    _eu(6, "sau_explotaciones_mixtas_ha", "ef_lus_main",
        {"crops": "UAA", "farmtype": ["FT6", "FT7", "FT8"], "so_eur": "TOTAL", "uaarea": "TOTAL",
         "statinfo": "TOTAL", "unit": "HA"}, "biodiversidad", "ha", +1,
        "Eurostat: SAU de explotaciones mixtas (policultivo, ganadería mixta y agrícola-ganaderas: tipos FT6-FT8)"),

    # ===== Dimensión 3: insumos =====
    _owid(7, "fertilizantes_kg_ha_cultivo", "fertilizer-use-per-hectare-of-cropland", "all_fertilizers_per_cropland",
          "insumos", "kg de nutrientes (N+P₂O₅+K₂O)/ha", -1, "registro", "facto",
          "FAOSTAT: uso agrícola de fertilizantes minerales por hectárea de tierra de cultivo"),
    _owid([7, 12], "fertilizante_n_kg_ha_cultivo", "nitrogen-fertilizer-application-per-hectare-of-cropland",
          "nutrient_nitrogen_n__total__00003102__use_per_area_of_cropland__005159__kilograms_per_hectare", "insumos",
          "kg N/ha", -1, "registro", "facto", "FAOSTAT: nitrógeno mineral por hectárea de tierra de cultivo"),
    _owid(7, "fertilizante_n_t", "fertilizer-use-nutrient",
          "nutrient_nitrogen_n__total__00003102__agricultural_use__005157__tonnes", "insumos", "t de N", 0, "registro",
          "facto", "FAOSTAT: uso agrícola de nitrógeno mineral"),
    _owid(7, "fertilizante_p2o5_t", "fertilizer-use-nutrient",
          "nutrient_phosphate_p2o5__total__00003103__agricultural_use__005157__tonnes", "insumos", "t de P₂O₅", 0,
          "registro", "facto", "FAOSTAT: uso agrícola de fosfato"),
    _owid(7, "fertilizante_k2o_t", "fertilizer-use-nutrient",
          "nutrient_potash_k2o__total__00003104__agricultural_use__005157__tonnes", "insumos", "t de K₂O", 0,
          "registro", "facto", "FAOSTAT: uso agrícola de potasio"),
    _owid(7, "plaguicidas_kg_ha_cultivo", "pesticide-use-per-hectare-of-cropland",
          "pesticides__total__00001357__use_per_area_of_cropland__005159__kilograms_per_hectare", "insumos",
          "kg de ingrediente activo/ha", -1, "registro", "facto",
          "FAOSTAT: uso de plaguicidas (ingrediente activo) por hectárea de tierra de cultivo; no pondera toxicidad"),
    _pse([7, 29], "apoyo_basado_uso_insumos_pct_pse", "PISH", "% del PSE", -1,
         "OCDE: pagos basados en el uso de insumos (fertilizantes, energía, crédito, semillas) como % del apoyo "
         "al productor: subsidio a la dependencia de insumos"),
    _aei(8, "fertilizantes_organicos_n_t", "F12", "insumos", "t de N", +1, "modelado", "facto",
         "OCDE (balance de nutrientes): N en fertilizantes orgánicos sin contar estiércol (compost, biosólidos)",
         filtros={"NUTRIENTS": ["NITROGEN"]}),
    _aei([8, 12], "fijacion_biologica_n_t", "B1", "insumos", "t de N", +1, "modelado", "facto",
         "OCDE (balance de nutrientes): N aportado por fijación biológica (leguminosas, pasturas consociadas)",
         filtros={"NUTRIENTS": ["NITROGEN"]}),
    _aei(12, "entradas_n_t", "I0", "insumos", "t de N", 0, "modelado", "facto",
         "OCDE (balance de nutrientes): entradas totales de N (denominador de las proporciones)",
         filtros={"NUTRIENTS": ["NITROGEN"]}),
    _aei([8, 12], "estiercol_aporte_neto_n_t", "M1", "insumos", "t de N", 0, "modelado", "facto",
         "OCDE (balance de nutrientes): aporte neto de N por estiércol (reciclaje interno de nutrientes)",
         filtros={"NUTRIENTS": ["NITROGEN"]}),
    _aei(12, "balance_n_kg_ha", "B0_H", "insumos", "kg N/ha de tierra agrícola", -1, "modelado", "facto",
         "OCDE: balance bruto de nitrógeno (entradas - salidas) por hectárea; completa con Eurostat (aei_pr_gnb) "
         "en países de la UE fuera de la OCDE",
         filtros={"NUTRIENTS": ["NITROGEN"]},
         completar_con=_eu(12, "balance_n_kg_ha", "aei_pr_gnb", {"nutrient": "N", "indic_ag": "BAL_UAA"}, "insumos",
                           "kg N/ha", -1, "", tipo="modelado", escala="nacional")),
    _aei(12, "balance_p_kg_ha", "B0_H", "insumos", "kg P/ha de tierra agrícola", -1, "modelado", "facto",
         "OCDE: balance bruto de fósforo por hectárea; completa con Eurostat en la UE fuera de la OCDE",
         filtros={"NUTRIENTS": ["PHOSPHORUS"]},
         completar_con=_eu(12, "balance_p_kg_ha", "aei_pr_gnb", {"nutrient": "P", "indic_ag": "BAL_UAA"}, "insumos",
                           "kg P/ha", -1, "", tipo="modelado", escala="nacional")),
    _owid(12, "eficiencia_uso_n_pct", "nitrogen-use-efficiency", "nitrogen_efficiency", "insumos",
          "% del N aplicado que sale en la cosecha", 0, "modelado", "facto",
          "Lassaletta et al. (2014): eficiencia de uso del nitrógeno en tierras de cultivo (serie hasta 2014)"),
    _owid(12, "exceso_n_kg_ha", "excess-nitrogen-per-hectare", "excess_nitrogen_per_ha", "insumos", "kg N/ha", -1,
          "modelado", "facto", "West et al. (2014): N aplicado por encima de lo que absorben los cultivos (año ~2000)"),
    _owid(12, "exceso_p_kg_ha", "excess-phosphorous-per-hectare", "excess_phosphorous_per_ha", "insumos", "kg P/ha",
          -1, "modelado", "facto", "West et al. (2014): P aplicado por encima de lo que absorben los cultivos"),
    _aei(12, "amoniaco_agricola_t", "NH3AGR", "insumos", "t de NH₃", -1, "modelado", "facto",
         "OCDE: emisiones de amoníaco de origen agrícola (pérdida de N del estiércol y la urea)"),
    _aei(9, "sitios_agua_subterranea_con_plaguicidas_pct", "AGPEST", "insumos", "% de los sitios monitoreados", -1,
         "medicion", "facto", "OCDE: sitios de monitoreo de agua subterránea en zonas agrícolas con uno o más "
         "plaguicidas detectados", filtros={"WATER_TYPE": ["GW"]}, escala="muestra_monitoreo"),
    _aei(9, "sitios_agua_superficial_con_plaguicidas_pct", "AGPEST", "insumos", "% de los sitios monitoreados", -1,
         "medicion", "facto", "OCDE: sitios de agua superficial en zonas agrícolas con uno o más plaguicidas",
         filtros={"WATER_TYPE": ["SW"]}, escala="muestra_monitoreo"),
    _aei(9, "sitios_agua_subterranea_plaguicidas_sobre_limite_pct", "MONITSITEPEST", "insumos",
         "% de los sitios monitoreados", -1, "medicion", "facto",
         "OCDE: sitios de agua subterránea en zonas agrícolas que superan el límite recomendado para agua potable",
         filtros={"WATER_TYPE": ["GW"]}, escala="muestra_monitoreo"),
    _aei(9, "sitios_agua_superficial_plaguicidas_sobre_limite_pct", "MONITSITEPEST", "insumos",
         "% de los sitios monitoreados", -1, "medicion", "facto",
         "OCDE: sitios de agua superficial en zonas agrícolas que superan el límite recomendado para agua potable",
         filtros={"WATER_TYPE": ["SW"]}, escala="muestra_monitoreo"),
    _aei([9, 12], "agricultura_pct_emisiones_nitrato_agua", "AGN", "insumos", "% de las emisiones de nitrato", -1,
         "modelado", "facto", "OCDE: participación de la agricultura en las emisiones de nitrato al agua superficial"),
    _owid([9, 11], "nitrato_agua_subterranea_mg_l", "average-nitrate-concentration-in-freshwater",
          "meanvalue__water_body_category_groundwater__indicator_nitrate__unit_mg_l", "insumos", "mg NO₃/l", -1,
          "medicion", "facto", "Agencia Europea de Medio Ambiente: nitrato medio en agua subterránea",
          escala="muestra_monitoreo"),
    _owid([9, 11], "nitrato_rios_mg_l", "average-nitrate-concentration-in-freshwater",
          "meanvalue__water_body_category_rivers__indicator_nitrate__unit_mg_l", "insumos", "mg NO₃/l", -1,
          "medicion", "facto", "Agencia Europea de Medio Ambiente: nitrato medio en ríos", escala="muestra_monitoreo"),
    _owid(9, "antimicrobianos_ganaderia_mg_pcu", "antibiotic-usage-in-livestock", "livestock_antimicrobial_usage_mgpcu",
          "insumos", "mg por kg de peso vivo (PCU)", -1, "modelado", "facto",
          "Mulchandani et al. (2023): uso de antimicrobianos en ganadería por unidad de biomasa animal (2020)"),

    # ===== Dimensión 4: agua =====
    _owid(10, "extraccion_agua_agricola_m3", "agricultural-water-withdrawals", "agricultural_water_withdrawal", "agua",
          "m³/año", 0, "registro", "facto", "FAO AQUASTAT: agua extraída para riego, ganado y acuicultura"),
    _owid(10, "agua_agricola_pct_extraccion", "agricultural-water-as-a-share-of-total-water-withdrawals",
          "er_h2o_fwag_zs", "agua", "% de la extracción de agua dulce", 0, "registro", "facto",
          "FAO AQUASTAT: agricultura como % de la extracción total de agua dulce"),
    _owid([10, 27], "tierra_agricola_irrigada_pct", "agricultural-land-irrigation", "ag_lnd_irig_ag_zs", "agua",
          "% de la tierra agrícola", 0, "registro", "facto", "FAO: tierra agrícola efectivamente irrigada"),
    _owid([10, 11], "estres_hidrico_pct", "freshwater-withdrawals-as-a-share-of-internal-resources",
          "_6_4_2__er_h2o_stress__no_breakdown", "agua", "% de los recursos renovables disponibles", -1, "registro",
          "facto", "ODS 6.4.2 (FAO): extracción de agua dulce sobre recursos renovables menos caudal ambiental"),
    _owid(11, "agua_renovable_interna_m3_hab", "renewable-water-resources-per-capita", "er_h2o_intr_pc", "agua",
          "m³/hab/año", +1, "registro", "facto", "FAO AQUASTAT: recursos hídricos renovables internos por habitante "
          "(dotación estructural, no gestión)"),
    _aei(11, "agua_agricola_subterranea_m3", "TOTFRESHAG", "agua", "m³", 0, "registro", "facto",
         "OCDE: extracción agrícola de agua subterránea", filtros={"WATER_TYPE": ["GW"]}),
    _aei(11, "agua_agricola_total_ocde_m3", "TOTFRESHAG", "agua", "m³", 0, "registro", "facto",
         "OCDE: extracción agrícola total de agua dulce (denominador de la proporción subterránea)",
         filtros={"WATER_TYPE": ["_T"]}),
    _owid(11, "humedales_pct_superficie", "coverage-of-wetlands", "_6_6_1__en_wbe_wtlp", "agua", "% de la superficie",
          +1, "satelital", "facto", "ODS 6.6.1 (PNUMA): extensión de humedales (línea de base 2017)"),
    _owid([11, 28], "gestion_integrada_recursos_hidricos_0_100", "implementation-of-integrated-water-resource-management",
          "_6_5_1__er_h2o_iwrmd", "agua", "puntaje 0-100", +1, "autoevaluacion", "mixto",
          "ODS 6.5.1 (PNUMA): grado de implementación de la gestión integrada de recursos hídricos (cuencas)"),
    _owid(11, "kba_agua_dulce_protegidas_pct", "proportion-of-important-sites-for-freshwater-biodiversity-covered-by-protected-areas",
          "_15_1_2__er_ptd_frhwtr", "agua", "% de la superficie de las áreas clave", +1, "registro", "iure",
          "ODS 15.1.2 (UICN, BirdLife, PNUMA-WCMC): áreas clave de biodiversidad de agua dulce cubiertas por "
          "áreas protegidas"),

    # ===== Dimensión 5: soberanía alimentaria =====
    _owid(13, "oferta_calorias_kcal_dia", "daily-per-capita-caloric-supply", "daily_calories", "alimentacion",
          "kcal/hab/día", 0, "registro", "facto", "FAOSTAT (hojas de balance): oferta de energía alimentaria"),
    _owid(13, "produccion_cereales_t", "cereal-production", "cereals__00001717__production__005510__tonnes",
          "alimentacion", "t", 0, "registro", "facto", "FAOSTAT: producción de cereales"),
    _owid(13, "cereales_importaciones_t", "cereals-imports-vs-exports",
          "cereals__excluding_beer__00002905__imports__005611__tonnes", "alimentacion", "t", 0, "registro", "facto",
          "FAOSTAT (hojas de balance): importaciones de cereales"),
    _owid(13, "cereales_exportaciones_t", "cereals-imports-vs-exports",
          "cereals__excluding_beer__00002905__exports__005911__tonnes", "alimentacion", "t", 0, "registro", "facto",
          "FAOSTAT (hojas de balance): exportaciones de cereales"),
    _owid(13, "cereales_destino_forraje_pct", "share-cereals-animal-feed", "share_of_cereals_allocated_to_animal_feed",
          "alimentacion", "% del uso interno de cereales", 0, "registro", "facto",
          "FAOSTAT: cereales destinados a alimentación animal"),
    _bm(13, "indice_produccion_alimentos", "AG.PRD.FOOD.XD", "alimentacion", "índice 2014-2016 = 100", 0, "registro",
        "facto", "FAO vía Banco Mundial: índice de producción de alimentos comestibles con valor nutritivo"),
    _owid(14, "oferta_frutas_kg_hab", "fruit-consumption-per-capita",
          "fruit__00002919__food_available_for_consumption__0645pc__kilograms_per_year_per_capita", "alimentacion",
          "kg/hab/año", +1, "registro", "facto", "FAOSTAT: frutas disponibles para consumo"),
    _owid(14, "oferta_hortalizas_kg_hab", "vegetable-consumption-per-capita",
          "vegetables__00002918__food_available_for_consumption__0645pc__kilograms_per_year_per_capita",
          "alimentacion", "kg/hab/año", +1, "registro", "facto", "FAOSTAT: hortalizas disponibles para consumo"),
    _owid(14, "proteina_animal_g_dia", "daily-protein-supply-from-animal-and-plant-based-foods",
          "animal_products__00002941__food_available_for_consumption__0674pc__grams_of_protein_per_day_per_capita",
          "alimentacion", "g/hab/día", 0, "registro", "facto", "FAOSTAT: oferta de proteína de origen animal"),
    _owid(14, "proteina_vegetal_g_dia", "daily-protein-supply-from-animal-and-plant-based-foods",
          "vegetal_products__00002903__food_available_for_consumption__0674pc__grams_of_protein_per_day_per_capita",
          "alimentacion", "g/hab/día", 0, "registro", "facto", "FAOSTAT: oferta de proteína de origen vegetal"),
    _owid(14, "energia_cereales_raices_tuberculos_pct", "share-of-energy-from-cereals-roots-and-tubers-vs-gdp-per-capita",
          "share_of_dietary_energy_supply_derived_from_cereals__roots_and_tubers__percent__3_year_average__00021012__value__006121__percent",
          "alimentacion", "% de la energía alimentaria", -1, "registro", "facto",
          "FAOSTAT (seguridad alimentaria): energía de la dieta que proviene de cereales, raíces y tubérculos "
          "(promedio de 3 años; alto = dieta poco diversa)"),
    _owid(15, "desperdicio_hogares_kg_hab", "food-waste-per-capita", "_12_3_1__ag_food_wst_pc__households",
          "alimentacion", "kg/hab/año", -1, "modelado", "facto",
          "ODS 12.3.1.b (Índice de Desperdicio de Alimentos, PNUMA): desperdicio en hogares"),
    _owid(15, "desperdicio_minorista_kg_hab", "food-waste-per-capita", "_12_3_1__ag_food_wst_pc__retail",
          "alimentacion", "kg/hab/año", -1, "modelado", "facto", "ODS 12.3.1.b (PNUMA): desperdicio en el comercio minorista"),
    _owid(15, "desperdicio_servicios_comida_kg_hab", "food-waste-per-capita",
          "_12_3_1__ag_food_wst_pc__out_of_home_consumption", "alimentacion", "kg/hab/año", -1, "modelado", "facto",
          "ODS 12.3.1.b (PNUMA): desperdicio en servicios de comida"),
    _owid(27, "anomalias_precios_alimentos_ifpa", "food-price-anomalies", "_2_c_1__ag_fpa_cfpi", "alimentacion",
          "índice (> 1 = anomalía alta)", -1, "registro", "facto",
          "ODS 2.c.1 (FAO): indicador de anomalías de precios de los alimentos al consumidor (señal de shock de "
          "abastecimiento, no inflación general)"),

    # ===== Dimensión 6 y 8: tierra, tejido rural, conocimiento =====
    _owid(16, "tamano_medio_explotacion_ha", "average-farm-size", "average_farm_size_ha", "rural", "ha", 0, "registro",
          "facto", "Lowder et al. (2016), censos agropecuarios (ronda 1990-2000): tamaño medio de las explotaciones"),
    _owid([16, 17], "explotaciones_menores_2ha_pct", "share-farms-smallholders", "share_farms_under2ha_number", "rural",
          "% de las explotaciones", 0, "registro", "facto", "Lowder et al. (2016): explotaciones de menos de 2 ha"),
    _owid(16, "tierra_explotaciones_menores_2ha_pct", "share-agriculture-smallholder-farms", "share_farms_under2ha_area",
          "rural", "% de la tierra agrícola", +1, "registro", "facto",
          "Lowder et al. (2016): tierra agrícola operada por explotaciones de menos de 2 ha"),
    _owid(17, "explotaciones_agropecuarias_n", "number-of-farms", "all_sizes_number", "rural", "número", 0, "registro",
          "facto", "Lowder et al. (2016): cantidad de explotaciones según el último censo disponible"),
    _owid(16, "propietarias_tierra_agricola_mujeres_pct", "share-of-agricultural-landowners-who-are-female",
          "share_of_landowners_which_are_female__pct__fao__2017", "rural", "% de los propietarios", +1, "encuesta",
          "facto", "FAO (base de género y derecho a la tierra): mujeres entre los propietarios de tierra agrícola"),
    _owid(16, "marco_legal_derechos_tierra_mujeres_1_6", "degree-to-which-the-legal-framework-guarantees-womens-equal-rights-to-land-ownership-andor-control",
          "_5_a_2__sg_lgl_lndfemod", "rural", "escala 1-6", +1, "politica", "iure",
          "ODS 5.a.2 (FAO): grado en que el marco legal garantiza a las mujeres iguales derechos a la propiedad y "
          "el control de la tierra"),
    _owid(16, "adultos_derechos_tierra_seguros_pct", "share-of-adults-who-perceive-their-rights-to-land-as-secure",
          "_1_4_2__sp_lgl_lndsec__both_sexes", "rural", "% de los adultos", +1, "encuesta", "facto",
          "ODS 1.4.2.b (Banco Mundial y ONU-Hábitat): adultos que perciben seguros sus derechos sobre la tierra"),
    _owid(17, "empleo_agricola_pct", "share-of-employment-in-agriculture", "share_employed_agriculture", "rural",
          "% del empleo", 0, "modelado", "facto", "OIT (estimaciones modeladas) vía Banco Mundial: empleo en "
          "agricultura, silvicultura y pesca"),
    _owid(17, "ocupados_agricultura_n", "number-of-people-employed-in-agriculture", "number_employed_agriculture",
          "rural", "personas", 0, "modelado", "facto", "OIT vía Banco Mundial: personas ocupadas en agricultura"),
    _bm(17, "empleo_agricola_mujeres_pct_ocupadas", "SL.AGR.EMPL.FE.ZS", "rural", "% del empleo femenino", 0,
        "modelado", "facto", "OIT vía Banco Mundial: mujeres ocupadas en agricultura como % del empleo femenino"),
    _owid(17, "productividad_pequenos_productores_ppa", "productivity-of-small-scale-food-producers",
          "_2_3_1__pd_agr_ssfp__both_sexes", "rural", "PPA 2017 por día de trabajo", +1, "encuesta", "facto",
          "ODS 2.3.1 (FAO): volumen de producción por día de trabajo de los productores de pequeña escala"),
    _owid(17, "ingreso_pequenos_productores_ppa", "income-small-scale-food-producers", "_2_3_2__si_agr_ssfp__both_sexes",
          "rural", "PPA 2017 por año", +1, "encuesta", "facto",
          "ODS 2.3.2 (FAO): ingreso medio de los productores de alimentos de pequeña escala"),
    _owid(17, "ingreso_grandes_productores_ppa", "income-large-scale-food-producers", "_2_3_2__si_agr_lsfp__both_sexes",
          "rural", "PPA 2017 por año", 0, "encuesta", "facto",
          "ODS 2.3.2 (FAO): ingreso medio de los productores de gran escala (referencia de la brecha)"),
    _eu(17, "explotaciones_total_n", "ef_m_farmang",
        {"age": "TOTAL", "sex": "T", "so_eur": "TOTAL", "uaarea": "TOTAL", "statinfo": "TOTAL", "unit": "HLD"},
        "rural", "explotaciones", 0, "Eurostat (encuesta de estructura): explotaciones con jefe identificado"),
    _eu(17, "explotaciones_jefe_menor_40_n", "ef_m_farmang",
        {"age": ["Y_LT25", "Y25-34", "Y35-39"], "sex": "T", "so_eur": "TOTAL", "uaarea": "TOTAL", "statinfo": "TOTAL",
         "unit": "HLD"}, "rural", "explotaciones", +1, "Eurostat: explotaciones con jefe de menos de 40 años"),
    _eu(17, "explotaciones_jefe_65_mas_n", "ef_m_farmang",
        {"age": "Y_GE65", "sex": "T", "so_eur": "TOTAL", "uaarea": "TOTAL", "statinfo": "TOTAL", "unit": "HLD"},
        "rural", "explotaciones", -1, "Eurostat: explotaciones con jefe de 65 años o más"),
    _owid(18, "informalidad_empleo_agricola_pct", "informal-employment-in-agriculture",
          "_8_3_1__sl_isv_ifem__agriculture__forestry_and_fishing__both_sexes", "rural", "% del empleo agrícola", -1,
          "encuesta", "facto", "ODS 8.3.1 (OIT): empleo informal en agricultura, silvicultura y pesca"),
    _pse(22, "transferencia_conocimiento_agricola_usd", "GSSEHB", "US$ corrientes", +1,
         "OCDE (GSSE): gasto público en transferencia de conocimiento agrícola (extensión rural y educación "
         "agraria)", filtros={"UNIT_MEASURE": ["USD"]}),
    _pse(22, "extension_rural_pct_gsse", "GSSEHBEXTSH", "% del GSSE", +1,
         "OCDE: servicios de extensión rural como % del apoyo a servicios generales del sector"),
    _pse(23, "generacion_conocimiento_agricola_usd", "GSSEHA", "US$ corrientes", +1,
         "OCDE (GSSE): gasto público en generación de conocimiento agrícola (investigación y desarrollo)",
         filtros={"UNIT_MEASURE": ["USD"]}),
    _pse([22, 23], "sistema_conocimiento_innovacion_agricola_usd", "GSSEH", "US$ corrientes", +1,
         "OCDE (GSSE): sistema de conocimiento e innovación agrícola (generación + transferencia)",
         filtros={"UNIT_MEASURE": ["USD"]}),
    _pse([9, 27], "inspeccion_plagas_enfermedades_usd", "GSSEIB", "US$ corrientes", +1,
         "OCDE (GSSE): gasto público en inspección y control de plagas y enfermedades",
         filtros={"UNIT_MEASURE": ["USD"]}),
    _pse(29, "servicios_generales_pct_apoyo_total", "GSSESH", "% del TSE", +1,
         "OCDE: apoyo a servicios generales (conocimiento, sanidad, infraestructura) como % del apoyo total al "
         "sector; alto = el Estado invierte en bienes públicos más que en subsidiar producción"),
    _pse(29, "apoyo_criterios_no_productivos_pct_pse", "PNSH", "% del PSE", +1,
         "OCDE: pagos basados en criterios no vinculados a mercancías (retiro de tierras, recursos específicos, "
         "pagos agroambientales por superficie)"),
    _pse(29, "apoyo_con_restricciones_insumos_pct_pse", "BPICSH", "% del PSE", +1,
         "OCDE: apoyo condicionado a restricciones obligatorias o voluntarias sobre insumos o prácticas "
         "(condicionalidad ambiental)"),
    _pse(29, "apoyo_productores_pct_ingresos_brutos", "PSEP", "% de los ingresos brutos de las explotaciones", 0,
         "OCDE: estimación de apoyo al productor (%PSE). Se interpreta según su composición, no por su nivel"),
    _owid([23, 29], "indice_orientacion_agricola_gasto", "agriculture-orientation-index",
          "_2_a_1_agriculture_orientation_index_for_government_expenditures__000000000024022__value__006125", "rural",
          "índice (1 = proporcional al peso del sector)", +1, "registro", "mixto",
          "ODS 2.a.1 (FAO): participación de la agricultura en el gasto público dividida por su participación en "
          "el valor agregado"),
    _owid(23, "flujos_oficiales_agricultura_usd", "total-financial-assistance-and-flows-for-agriculture-by-recipient",
          "_2_a_2__dc_tof_agrl", "rural", "US$ constantes", 0, "registro", "mixto",
          "ODS 2.a.2 (OCDE): flujos oficiales totales (AOD y otros) recibidos para la agricultura"),
    _owid(29, "politicas_agroambientales_n", "number-agri-environmental-policies", "number_policies_eu", "rural",
          "número de políticas", +1, "politica", "iure",
          "Wuepper et al. (2024): políticas agroambientales vigentes relevadas en la base FAOLEX/ECOLEX (2022)"),
    _owid(29, "politicas_agroambientales_intensidad", "agri-environmental-policies-intensity", "agri_policy_intensity",
          "rural", "índice 0-100", +1, "politica", "iure",
          "Wuepper et al. (2024): políticas agroambientales ponderadas por su intensidad regulatoria (2022)"),

    # ===== Dimensiones 7, 9 y 10: certificación, clima, territorio =====
    _owid(20, "superficie_organica_pct_agricola", "share-of-arable-land-which-is-organic",
          "agriculture_area_under_organic_agric__00006671__share_in_agricultural_land__007208__percent", "clima",
          "% de la tierra agrícola", +1, "registro", "facto",
          "FAOSTAT (con datos de FiBL-IFOAM): superficie bajo agricultura orgánica certificada o en conversión"),
    _owid(20, "superficie_organica_ha", "organic-agricultural-area",
          "agriculture_area_under_organic_agric__00006671__area__005110__hectares", "clima", "ha", +1, "registro",
          "facto", "FAOSTAT: superficie orgánica certificada y en conversión"),
    _owid(21, "bosque_certificado_pct", "proportion-of-forest-area-certified-under-an-independently-verified-certification-scheme",
          "_15_2_1__ag_lnd_frstcert", "clima", "% de la superficie forestal", +1, "registro", "mixto",
          "ODS 15.2.1 (FAO): bosque certificado por esquemas verificados independientemente (FSC, PEFC)"),
    _owid([21, 28], "perdida_arborea_agricultura_permanente_ha", "commodity-driven-deforestation",
          "tree_cover_loss_ha__category_permanent_agriculture", "clima", "ha/año", -1, "satelital", "facto",
          "Global Forest Watch (2025): pérdida de cobertura arbórea cuyo factor dominante es la agricultura permanente"),
    *[_owid(21, f"deforestacion_{nombre}_ha", "drivers-deforestation-commodity", col, "clima", "ha/año", -1,
            "satelital", "facto", f"Singh y Persson (2026, modelo DeDuCE): deforestación atribuida a {etiqueta}")
      for nombre, col, etiqueta in [("ganado", "cattle", "ganadería bovina"), ("soja", "soy", "soja"),
                                    ("palma", "palm_oil", "palma aceitera"),
                                    ("cacao_cafe", "cocoa_and_coffee", "cacao y café")]],
    _owid(21, "deforestacion_neta_comerciada_ha", "deforestation-embedded-trade", "net_traded_deforestation_ha", "clima",
          "ha/año", 0, "modelado", "facto",
          "Singh et al. (2026): deforestación incorporada en el comercio neto de productos agrícolas y forestales "
          "(el signo distingue al país que la importa del que la exporta)"),
    _owid(25, "energia_final_agro_silvicultura_pesca_pct", "share-of-total-energy-used-in-agriculture-and-forestry",
          "share_of_final_energy_consumed_by_agriculture_forestry_and_fishing", "clima", "% del consumo final", 0,
          "registro", "facto", "ONU (estadísticas de energía): consumo final de energía de agro, silvicultura y pesca"),
    _aei(25, "energia_directa_finca_tep", "TOTNRJAG", "clima", "tep", -1, "registro", "facto",
         "OCDE: consumo directo de energía en las explotaciones (combustibles, electricidad); no incluye la energía "
         "incorporada en fertilizantes y plaguicidas"),
    _owid(26, "metano_agricola_t_co2e", "methane-emissions-agriculture", "agriculture_ch4_emissions", "clima",
          "t CO₂e", -1, "modelado", "facto", "Climate Watch (2026): metano de la agricultura (fermentación entérica, "
          "estiércol, arroz, quema de residuos)"),
    _owid(26, "oxido_nitroso_agricola_t_co2e", "nitrous-oxide-agriculture", "agriculture_n2o_emissions", "clima",
          "t CO₂e", -1, "modelado", "facto", "Climate Watch (2026): óxido nitroso de la agricultura (fertilización "
          "nitrogenada y estiércol)"),
    _owid([26, 28], "co2_cambio_uso_suelo_t", "co2-land-use", "emissions_from_land_use_change", "clima", "t CO₂", -1,
          "modelado", "facto", "Global Carbon Budget (2026): CO₂ por cambio de uso del suelo (deforestación, "
          "neto de rebrote)"),
    _owid(26, "emisiones_sistema_alimentario_pct_total", "food-share-total-emissions",
          "foods_share_of_total_emissions__incl__lulufc", "clima", "% de las emisiones nacionales", 0, "modelado",
          "facto", "Crippa et al. (2021, EDGAR-FOOD): emisiones del sistema alimentario sobre el total (hasta 2015)"),
    _owid(28, "bosque_pct_superficie", "forest-area-as-share-of-land-area", "forest_share", "clima",
          "% de la superficie", +1, "registro", "facto", "FAO (FRA): bosque como % de la superficie terrestre"),
    _owid(28, "bosque_cambio_neto_anual_pct", "forest-area-net-change-rate", "_15_2_1__ag_lnd_frstchg", "clima",
          "% anual", +1, "registro", "facto", "ODS 15.2.1 (FAO): tasa anual de cambio neto del área de bosque"),
    _owid(28, "deforestacion_anual_ha", "annual-deforestation", "_1d_deforestation", "clima", "ha/año", -1,
          "registro", "facto", "FAO (FRA 2020): deforestación bruta anual (promedio de cada quinquenio)"),
    _owid(28, "bosque_regeneracion_natural_ha", "forest-area-primary-planted",
          "naturally_regenerating_forest__00006717__area__005110__hectares", "clima", "ha", +1, "registro", "facto",
          "FAO (FRA): bosque de regeneración natural (incluye primario)"),
    _owid(28, "bosque_plantado_ha", "forest-area-primary-planted", "planted_forest__00006716__area__005110__hectares",
          "clima", "ha", 0, "registro", "facto", "FAO (FRA): bosque plantado (monocultivos forestales incluidos)"),
    _owid(28, "perdida_cobertura_arborea_ha", "tree-cover-loss", "tree_cover_loss_ha__category_total", "clima",
          "ha/año", -1, "satelital", "facto", "Global Forest Watch (2025): pérdida total de cobertura arbórea"),
    _owid(28, "areas_protegidas_terrestres_pct", "terrestrial-protected-areas", "er_lnd_ptld_zs", "clima",
          "% de la superficie", +1, "registro", "iure",
          "PNUMA-WCMC (WDPA y OECM): superficie terrestre en áreas protegidas y otras medidas de conservación"),
    _owid(28, "kba_terrestres_protegidas_pct", "protected-terrestrial-biodiversity-sites", "_15_1_2__er_ptd_terr",
          "clima", "% de la superficie de las áreas clave", +1, "registro", "iure",
          "ODS 15.1.2: áreas clave de biodiversidad terrestre cubiertas por áreas protegidas"),
    _owid(28, "bosque_en_areas_protegidas_pct", "proportion-of-forest-area-within-legally-established-protected-areas",
          "_15_2_1__ag_lnd_frstprct", "clima", "% de la superficie forestal", +1, "registro", "iure",
          "ODS 15.2.1 (FAO): bosque dentro de áreas protegidas legalmente establecidas"),
    _owid([4, 28], "indice_lista_roja", "red-list-index", "_15_5_1__er_rsk_lst", "clima", "índice 0-1", +1, "modelado",
          "facto", "ODS 15.5.1 (UICN, BirdLife): índice de la Lista Roja (1 = ninguna especie amenazada)"),
]

# FAOSTAT directo (habilitado el 2026-12-22): diversidad, autoabastecimiento por grupo, pérdidas, nutrientes fuera
# de la OCDE, plaguicidas por tipo, energía en el agro, intensidad de emisiones
VARIABLES_DESCARGA += [
    # suelo
    _fao(3, "agricultura_conservacion_pct_cultivo", "RL", "tierra_cuota",
         [["Cropland area under conservation tillage", "Cropland area under zero or no tillage"], "Cropland"],
         "suelo", "% de la tierra de cultivo", +1, "registro", "facto",
         "FAOSTAT uso de la tierra: tierra de cultivo con labranza de conservación o labranza cero (pocos países "
         "informan, sobre todo de la UE)"),
    _fao([2, 3], "siembra_directa_pct_cultivo", "RL", "tierra_cuota",
         ["Cropland area under zero or no tillage", "Cropland"], "suelo", "% de la tierra de cultivo", +1,
         "registro", "facto", "FAOSTAT uso de la tierra: tierra de cultivo con labranza cero o siembra directa"),
    # agrobiodiversidad
    _fao(4, "diversidad_cultivos_shannon", "QCL", "diversidad_cultivos", ["shannon"], "biodiversidad",
         "índice de Shannon (nats)", +1, "registro", "facto",
         "FAOSTAT producción: índice de Shannon de la superficie cosechada de todos los cultivos primarios "
         "(H = -Σ p·ln p, p = participación de cada cultivo; sin agregados)"),
    _fao(4, "numero_efectivo_cultivos", "QCL", "diversidad_cultivos", ["efectivo"], "biodiversidad",
         "cultivos equivalentes", +1, "registro", "facto",
         "exp(Shannon): cantidad de cultivos de igual superficie que darían la misma diversidad (número de Hill "
         "de orden 1)"),
    _fao(4, "cultivo_principal_pct_cosechada", "QCL", "diversidad_cultivos", ["principal"], "biodiversidad",
         "% de la superficie cosechada", -1, "registro", "facto",
         "FAOSTAT producción: participación del cultivo con más superficie cosechada (dominancia del monocultivo)"),
    _fao([6, 28], "pasturas_naturales_pct_permanentes", "RL", "tierra_cuota",
         ["Perm. meadows & pastures - Nat. growing", "Permanent meadows and pastures"], "biodiversidad",
         "% de las praderas y pasturas permanentes", +1, "registro", "facto",
         "FAOSTAT uso de la tierra: pastizales naturales sobre el total de praderas y pasturas permanentes"),
    # insumos
    _fao(7, "herbicidas_kg_ha_cultivo", "RP", "plaguicidas_kg_ha", [["Herbicides"]], "insumos", "kg/ha de cultivo",
         -1, "registro", "facto", "FAOSTAT plaguicidas: herbicidas (ingrediente activo) por hectárea de tierra de "
                                  "cultivo"),
    _fao(7, "insecticidas_kg_ha_cultivo", "RP", "plaguicidas_kg_ha", [["Insecticides"]], "insumos",
         "kg/ha de cultivo", -1, "registro", "facto",
         "FAOSTAT plaguicidas: insecticidas (ingrediente activo) por hectárea de tierra de cultivo"),
    _fao(7, "fungicidas_kg_ha_cultivo", "RP", "plaguicidas_kg_ha", [["Fungicides and Bactericides"]], "insumos",
         "kg/ha de cultivo", -1, "registro", "facto",
         "FAOSTAT plaguicidas: fungicidas y bactericidas (ingrediente activo) por hectárea de tierra de cultivo"),
    _fao(8, "biopesticidas_pct_plaguicidas", "RP", "biopesticidas_pct", [], "insumos", "% del uso de plaguicidas",
         +1, "registro", "facto",
         "FAOSTAT plaguicidas: biopesticidas (insecticidas, fungicidas y herbicidas biológicos) sobre el total; solo "
         "países que informan la categoría (sin dato no es cero)"),
    _fao(12, "balance_n_fao_kg_ha", "ESB", "nutrientes", ["Nutrient balance", "Cropland nitrogen per unit area"],
         "insumos", "kg N/ha de cultivo", -1, "modelado", "facto",
         "FAOSTAT balance de nutrientes de las tierras de cultivo: entradas (fertilizante, estiércol, fijación, "
         "deposición) - salidas (cosecha y residuos) por hectárea; cubre casi todos los países"),
    _fao(12, "eficiencia_uso_n_fao_pct", "ESB", "nutrientes",
         ["Nutrient balance", "Cropland nitrogen use efficiency"], "insumos", "% (salidas / entradas de N)", 0,
         "modelado", "facto",
         "FAOSTAT: eficiencia de uso del nitrógeno en tierras de cultivo. Se lee contra el rango 50-90 % del Panel "
         "de Expertos en Nitrógeno de la UE (menos = pérdidas; más = minado del suelo)"),
    _fao(12, "balance_p_fao_kg_ha", "ESB", "nutrientes", ["Nutrient balance", "Cropland phosphorus per unit area"],
         "insumos", "kg P/ha de cultivo", 0, "modelado", "facto",
         "FAOSTAT: balance de fósforo de las tierras de cultivo por hectárea (negativo = minado del suelo; positivo "
         "persistente = acumulación y riesgo de eutrofización)"),
    _fao(12, "eficiencia_uso_p_fao_pct", "ESB", "nutrientes",
         ["Nutrient balance", "Cropland phosphorus use efficiency"], "insumos", "% (salidas / entradas de P)", 0,
         "modelado", "facto", "FAOSTAT: eficiencia de uso del fósforo en tierras de cultivo (> 100 % = minado)"),
    _fao([9, 12], "lixiviacion_n_kg_ha", "ESB", "nutrientes", ["Leaching", "Cropland nitrogen per unit area"],
         "insumos", "kg N/ha de cultivo", -1, "modelado", "facto",
         "FAOSTAT: nitrógeno lixiviado desde las tierras de cultivo por hectárea (estimado con factores IPCC)"),
    _fao([8, 12], "n_organico_pct_entradas", "ESB", "n_organico_pct_entradas", [], "insumos",
         "% de las entradas de N", +1, "modelado", "facto",
         "FAOSTAT: estiércol aplicado + fijación biológica sobre las entradas totales de N a las tierras de cultivo"),
    # agua
    _fao(10, "riego_efectivo_pct_agricola", "RL", "tierra_elemento",
         ["Agriculture area actually irrigated", "Share in Agricultural land"], "agua", "% de la tierra agrícola", 0,
         "registro", "facto", "FAOSTAT uso de la tierra: superficie agrícola efectivamente regada"),
    # soberanía alimentaria (hojas de balance desde 2010)
    *[_fao(13, f"autoabastecimiento_{nombre}_pct", "FBS", "autoabastecimiento", [codigo], "alimentacion",
           "% (producción / oferta interna)", 0, "registro", "facto",
           f"FAOSTAT hojas de balance: tasa de autosuficiencia de {texto} = producción / (producción + "
           f"importación - exportación) × 100")
      for nombre, codigo, texto in [("legumbres", 2911, "legumbres"), ("hortalizas", 2918, "hortalizas"),
                                    ("frutas", 2919, "frutas (sin vino)"), ("raices", 2907, "raíces y tubérculos"),
                                    ("carne", 2943, "carne"), ("leche", 2948, "leche (sin manteca)"),
                                    ("aceites_vegetales", 2914, "aceites vegetales")]],
    _fao(15, "perdidas_cereales_pct_oferta", "FBS", "perdidas", [[2905]], "alimentacion", "% de la oferta interna",
         -1, "modelado", "facto",
         "FAOSTAT hojas de balance: pérdidas (de la cosecha a la venta minorista, sin consumo) de cereales sobre la "
         "oferta interna; muchos países las estiman con coeficientes fijos"),
    _fao(15, "perdidas_frutas_hortalizas_pct_oferta", "FBS", "perdidas", [[2918, 2919]], "alimentacion",
         "% de la oferta interna", -1, "modelado", "facto",
         "FAOSTAT hojas de balance: pérdidas de frutas y hortalizas sobre la oferta interna"),
    _fao(15, "perdidas_raices_pct_oferta", "FBS", "perdidas", [[2907]], "alimentacion", "% de la oferta interna",
         -1, "modelado", "facto", "FAOSTAT hojas de balance: pérdidas de raíces y tubérculos sobre la oferta interna"),
    _fao(25, "energia_alimentaria_produccion_tj", "FBS", "energia_alimentaria_produccion", [], "alimentacion", "TJ",
         0, "modelado", "facto",
         "Energía alimentaria de la producción interna: producción de cada ítem de la hoja de balance × su contenido "
         "energético implícito (kcal de la oferta / toneladas de alimento); ítems sin uso alimentario quedan afuera"),
    # clima y energía
    _fao(25, "energia_agricola_tj", "GN", "energia", [], "clima", "TJ", 0, "modelado", "facto",
         "FAOSTAT: energía directa usada en la agricultura (combustibles, electricidad, calor; sin la energía "
         "contenida en fertilizantes y maquinaria)"),
    _fao(25, "energia_agricola_gj_ha_cultivo", "GN", "energia_gj_ha", [], "clima", "GJ/ha de cultivo", -1,
         "modelado", "facto", "FAOSTAT: energía directa usada en la agricultura por hectárea de tierra de cultivo"),
    _fao(25, "energia_agricola_derivados_petroleo_pct", "GN", "energia_cuota", ["Petroleum products"], "clima",
         "% de la energía directa", -1, "modelado", "facto",
         "FAOSTAT: derivados del petróleo sobre la energía directa usada en la agricultura"),
    _fao(25, "eroi_energia_directa", "GN", "eroi_directo", [], "clima", "TJ alimento / TJ energía directa", +1,
         "modelado", "facto",
         "Energía alimentaria producida / energía directa usada en la agricultura (FAOSTAT). No es un EROI completo: "
         "falta la energía indirecta (fertilizantes, plaguicidas, maquinaria), que suele ser la mayor parte"),
    _fao(26, "intensidad_emisiones_cereales_kg_co2e_kg", "EI", "intensidad_emisiones", ["Cereals excluding rice"],
         "clima", "kg CO₂e/kg", -1, "modelado", "facto",
         "FAOSTAT: emisiones en finca por kg de cereales (sin arroz), GWP AR5"),
    _fao(26, "intensidad_emisiones_carne_vacuna_kg_co2e_kg", "EI", "intensidad_emisiones",
         ["Meat of cattle with the bone, fresh or chilled"], "clima", "kg CO₂e/kg", -1, "modelado", "facto",
         "FAOSTAT: emisiones en finca por kg de carne vacuna, GWP AR5 (no incluye cambio de uso del suelo)"),
    _fao(26, "intensidad_emisiones_leche_vacuna_kg_co2e_kg", "EI", "intensidad_emisiones", ["Raw milk of cattle"],
         "clima", "kg CO₂e/kg", -1, "modelado", "facto", "FAOSTAT: emisiones en finca por kg de leche vacuna, GWP AR5"),
    _fao(28, "bosque_regeneracion_natural_pct", "RL", "tierra_elemento",
         ["Naturally regenerating forest", "Share in Forest land"], "clima", "% de la superficie de bosque", +1,
         "registro", "facto",
         "FAO FRA vía FAOSTAT: bosque de regeneración natural (no plantado) sobre el total de bosque"),
]

# Conflictos, tierra e investigación (fuentes_extra_agro.py; habilitadas el 2026-12-22)
_EJ = ("EJAtlas (ICTA-UAB): conflictos socioambientales documentados iniciados hasta cada año (acumulado; los sin "
       "fecha de inicio no entran). Base de casos, no censo: depende de cuánto se documenta en cada país. ")
VARIABLES_DESCARGA += [
    _v(30, "conflictos_ejatlas_rurales_acum_n", "EJATLAS", "total", "rural", "conflictos", -1, "registro", "facto",
       _EJ + "Categorías biomasa y tierra, gestión del agua y conservación de la biodiversidad"),
    _v([16, 30], "conflictos_ejatlas_tierra_biomasa_acum_n", "EJATLAS", "biomasa_tierra", "rural", "conflictos", -1,
       "registro", "facto", _EJ + "Categoría biomasa y tierra (bosques, agricultura, pesca, ganadería)"),
    _v([11, 30], "conflictos_ejatlas_agua_acum_n", "EJATLAS", "agua", "rural", "conflictos", -1, "registro",
       "facto", _EJ + "Categoría gestión del agua"),
    _v(30, "conflictos_ejatlas_con_asesinatos_acum_n", "EJATLAS", "con_muertes", "rural", "conflictos", -1,
       "registro", "facto", _EJ + "Conflictos de esas categorías con asesinatos o muertes registrados"),
    _v(30, "conflictos_ejatlas_con_criminalizacion_acum_n", "EJATLAS", "con_criminalizacion", "rural", "conflictos",
       -1, "registro", "facto", _EJ + "Conflictos de esas categorías con criminalización de activistas o represión"),
    _v(30, "defensores_asesinados_desde_2012_n", "GLOBALWITNESS", "8Hdke", "rural", "personas", -1, "registro",
       "facto",
       "Global Witness: defensores de la tierra y el ambiente asesinados o desaparecidos desde 2012 (total por país, "
       "en el último año publicado; no hay serie anual por país). Subregistro reconocido por la propia fuente"),
    _v(16, "tierra_transacciones_transnacionales_ha_acum", "LANDMATRIX", "ha_transnacional", "rural", "ha", -1,
       "registro", "facto",
       "Land Matrix: superficie bajo contrato en transacciones transnacionales concluidas (≥ 200 ha, desde 2000), "
       "acumulada por año de conclusión"),
    _v([16, 28], "tierra_transacciones_pct_agricola", "LANDMATRIX", "pct_agricola", "rural", "% de la tierra agrícola",
       -1, "registro", "facto",
       "Land Matrix: superficie acumulada en transacciones concluidas (nacionales y transnacionales) sobre la tierra "
       "agrícola de FAOSTAT. Cubre sobre todo países de ingreso bajo y medio"),
    _v([16, 30], "tierra_transacciones_con_conflicto_acum_n", "LANDMATRIX", "con_conflicto_n", "rural",
       "transacciones", -1, "registro", "facto",
       "Land Matrix: transacciones concluidas con conflicto por la tierra registrado (acumulado)"),
    _v(23, "investigacion_agricola_gasto_pct_pib_agricola", "ASTI", "EXP.TOT.ARI.AGGDP", "rural",
       "% del valor agregado agrícola", +1, "registro", "mixto",
       "ASTI (IFPRI): gasto público en investigación agrícola sobre el valor agregado agrícola (intensidad); unos "
       "90 países de ingreso bajo y medio"),
    _v(23, "investigacion_agricola_gasto_musd_ppa2011", "ASTI", "EXP.TOT.PPP.FTE", "rural",
       "millones de US$ PPA de 2011", 0, "registro", "mixto", "ASTI: gasto público total en investigación agrícola"),
    _v(23, "investigadores_agricolas_eti", "ASTI", "RES.TOT.FTE", "rural", "equivalentes a tiempo completo", 0,
       "registro", "mixto", "ASTI: investigadores agrícolas públicos (gobierno, universidades, sin fines de lucro)"),
    _v([22, 23], "investigadores_agricolas_por_100k_productores", "ASTI", "RES.TOT.ARI.FARMERS", "rural",
       "ETC por 100.000 productores", +1, "registro", "mixto",
       "ASTI: investigadores agrícolas públicos por 100.000 productores agropecuarios"),
    _v(23, "investigadoras_agricolas_pct", "ASTI", "RES.FEMALE.TOT.SHRE", "rural", "% de los investigadores", +1,
       "registro", "mixto", "ASTI: mujeres entre los investigadores agrícolas públicos"),
    _v(23, "investigadores_agricolas_doctorado_pct", "ASTI", "RES.PHD.TOT.SHRE", "rural", "% de los investigadores",
       +1, "registro", "mixto", "ASTI: investigadores agrícolas públicos con doctorado"),
]

# Calculadas en la extracción con series ya bajadas (van a la tabla indicada)
CALCULADAS_EXTRACCION = [
    _v(27, "volatilidad_rendimiento_cereales_10a_pct", "CALCULADA", "rendimiento_cereales_t_ha", "clima",
       "% (desvío estándar)", -1, "registro", "facto",
       "Desvío estándar de la variación anual (log) del rendimiento de cereales en los últimos 10 años × 100: "
       "inestabilidad productiva ante sequías, inundaciones y plagas"),
]
# Serie auxiliar para el cálculo anterior (también queda en la tabla)
VARIABLES_DESCARGA.append(
    _owid([13, 27], "rendimiento_cereales_t_ha", "cereal-yield", "cereals__00001717__yield__005412__tonnes_per_hectare",
          "clima", "t/ha", 0, "registro", "facto",
          "FAOSTAT: rendimiento de cereales (no mide salud del suelo ni nutrición; se usa para la volatilidad)"))

# Variables que el proyecto ya tiene en el panel (no se bajan): columna -> (KPI, paso de origen)
EXISTENTES = {
    "subalimentacion_pct": ([13], "salud_epidemiologica (FAO, ODS 2.1.1)"),
    "inseguridad_alimentaria_moderada_grave_pct": ([13], "salud_epidemiologica (FAO FIES, ODS 2.1.2)"),
    "importaciones_alimentos_pct_mercancias": ([13], "macroeconomia (Banco Mundial)"),
    "retraso_crecimiento_menores_5_pct": ([14], "salud_epidemiologica (OMS/UNICEF, ODS 2.2.1)"),
    "retraso_crecimiento_rural_pct": ([14, 17], "salud_epidemiologica"),
    "anemia_mujeres_15_49_pct": ([14], "salud_epidemiologica (OMS)"),
    "obesidad_adultos_pct": ([14], "salud_epidemiologica (OMS)"),
    "pct_no_puede_pagar_dieta_saludable": ([14], "paso 2 (FAO/Banco Mundial, costo de una dieta saludable)"),
    "dieta_saludable_ppa_dia": ([14], "paso 2"),
    "spar_c13_inocuidad_alimentos": ([9], "salud_epidemiologica (OMS, autoevaluación RSI)"),
    "poblacion_rural": ([17], "demografia_poblacional (ONU WPP)"),
    "cambio_poblacion_rural_10a_pct": ([17], "demografia_poblacional"),
    "es_despoblamiento_rural": ([17], "demografia_poblacional"),
    "agua_basica_rural_pct": ([17], "salud_epidemiologica (JMP)"),
    "derechos_tierra_documentados_pct": ([16], "estado_derecho (ODS 1.4.2.a)"),
    "registro_propiedad_calidad_administracion_tierras_0_30": ([16], "estado_derecho (Doing Business)"),
    "registro_propiedad_resolucion_disputas_0_8": ([16, 30], "estado_derecho (Doing Business)"),
    "es_derechos_indigenas_constitucion": ([16, 24, 30], "estado_derecho (Comparative Constitutions Project)"),
    "indice_sociedad_civil_0_1": ([18, 30], "fuentes_nuevas (V-Dem)"),
    "sociedad_civil_participacion_vdem": ([18], "fuentes_nuevas (V-Dem)"),
    "ausencia_asesinatos_politicos_vdem": ([30], "estado_derecho (V-Dem)"),
    "indice_integridad_fisica_vdem_0_1": ([30], "estado_derecho (V-Dem)"),
    "homicidios_intencionales_x100k": ([30], "panel (UNODC)"),
    "n_conflictos_no_estatales": ([30], "datos_demograficos (UCDP)"),
    "desplazados_internos_conflicto": ([30], "datos_demograficos (IDMC)"),
    "nuevos_desplazamientos_desastres": ([27], "datos_demograficos (IDMC)"),
    "emisiones_gei_total_mtco2e": ([26], "fuentes_nuevas (emisiones y clima)"),
    "personas_afectadas_desastres_climaticos": ([27], "fuentes_nuevas (EM-DAT)"),
    "muertes_desastres_climaticos": ([27], "fuentes_nuevas (EM-DAT)"),
    "nd_gain_vulnerabilidad": ([27], "macroeconomia (ND-GAIN)"),
    "nd_gain_preparacion": ([27], "macroeconomia (ND-GAIN)"),
    "dias_indice_calor_mayor_35": ([27], "salud_epidemiologica"),
    "efectividad_gobierno": ([29], "fuentes_nuevas (WGI)"),
    "calidad_regulatoria": ([28, 29], "fuentes_nuevas (WGI)"),
}

# Conceptos de tablas de otros pasos (no se bajan acá)
OTROS_HILOS = {
    "Producción de fertilizantes y agroquímicos como industria (valor agregado, comercio de insumos "
    "estratégicos)": ([7, 8], "industria_manufactura (hecho_pais_ind_*, otro hilo)"),
    "Stock bovino, superficie sembrada y producción por provincia (Argentina) y por subdivisión latinoamericana":
        ([4, 6, 13], "argentina_provincias y latam_subnacional (agro/ganado comunes)"),
    "Pérdidas por desastres en 16 ciudades latinoamericanas y exposición GHSL de centros urbanos":
        ([27], "riesgo_ciudades y desarrollo_urbano"),
    "Logística de cadenas de frío y desempeño logístico (LPI)": ([15, 19], "logistica_excom"),
}

# Calculadas por la vista v_pais_agroecologia del master: columna -> (KPI, unidad, sentido, fórmula)
DERIVADAS = {
    "tierra_arable_suelo_desnudo_invierno_pct": (
        [3], "% de la tierra arable", -1, "100 × tierra_arable_suelo_desnudo_invierno_ha / tierra_arable_relevada_ha"),
    "tierra_arable_cobertura_invierno_pct": (
        [3], "% de la tierra arable", +1, "100 × (cultivo de cobertura + rastrojo) / tierra arable relevada (Eurostat)"),
    "praderas_pct_tierra_agricola": (
        [3, 6], "% de la tierra agrícola", 0, "100 × praderas_pasturas_permanentes_ha / tierra_agricola_ha"),
    "commodities_pct_tierras_cultivo": (
        [4], "% (cosechado / tierras de cultivo)", -1,
        "100 × (soja + maíz + trigo + arroz + caña + colza cosechados) / tierras_cultivo_ha: peso de los seis "
        "grandes commodities; puede superar 100 con doble cultivo"),
    "transgenicos_pct_tierras_cultivo": ([4, 5], "% de las tierras de cultivo", 0,
                                         "100 × cultivos_transgenicos_ha / tierras_cultivo_ha"),
    "bovinos_por_ha_agricola": ([6], "cabezas/ha", 0, "bovinos_cabezas / tierra_agricola_ha"),
    "sau_explotaciones_mixtas_pct": ([6], "% de la SAU", +1, "100 × sau_explotaciones_mixtas_ha / sau_relevada_ha"),
    "fijacion_biologica_pct_entradas_n": ([8, 12], "% de las entradas de N", +1,
                                          "100 × fijacion_biologica_n_t / entradas_n_t"),
    "aportes_organicos_pct_entradas_n": (
        [8], "% de las entradas de N", +1,
        "100 × (fertilizantes orgánicos + estiércol neto + fijación biológica) / entradas de N"),
    "fertilizante_p2o5_kg_ha_cultivo": ([7], "kg P₂O₅/ha", -1, "1000 × fertilizante_p2o5_t / tierras_cultivo_ha"),
    "relacion_n_mineral_estiercol": ([8, 12], "ratio", -1,
                                     "fertilizante_n_t / estiercol_produccion_n_t (desacople agricultura-ganadería)"),
    "agua_agricola_m3_por_ha_irrigada": (
        [10], "m³/ha irrigada/año", -1,
        "extraccion_agua_agricola_m3 / (tierra_agricola_ha × tierra_agricola_irrigada_pct / 100)"),
    "agua_agricola_subterranea_pct": ([11], "% de la extracción agrícola", -1,
                                      "100 × agua_agricola_subterranea_m3 / agua_agricola_total_ocde_m3"),
    "autoabastecimiento_cereales_pct": (
        [13], "%", 0, "FAO: 100 × producción / (producción + importaciones - exportaciones); > 100 = excedente "
                      "exportable (no implica nutrición adecuada)"),
    "dependencia_importacion_cereales_pct": (
        [13], "%", -1, "FAO: 100 × importaciones / (producción + importaciones - exportaciones)"),
    "frutas_hortalizas_g_dia": ([14], "g/hab/día", +1,
                                "(oferta_frutas_kg_hab + oferta_hortalizas_kg_hab) × 1000 / 365 (OMS: ≥ 400 g/día de "
                                "consumo; la oferta incluye desperdicio)"),
    "proteina_animal_pct": ([14], "% de la proteína", 0, "100 × animal / (animal + vegetal)"),
    "desperdicio_total_kg_hab": ([15], "kg/hab/año", -1, "hogares + minorista + servicios de comida"),
    "brecha_ingreso_pequenos_grandes_ratio": ([17], "ratio", +1,
                                              "ingreso_pequenos_productores_ppa / ingreso_grandes_productores_ppa"),
    "jefes_menores_40_pct": ([17], "% de las explotaciones", +1, "100 × jefe < 40 años / total (Eurostat)"),
    "jefes_65_mas_pct": ([17], "% de las explotaciones", -1, "100 × jefe ≥ 65 años / total (Eurostat)"),
    "indice_relevo_generacional": ([17], "ratio", +1, "explotaciones con jefe < 40 / con jefe ≥ 65"),
    "conocimiento_agricola_usd_por_ocupado": (
        [22, 23], "US$ por ocupado agrícola", +1, "sistema_conocimiento_innovacion_agricola_usd / ocupados_agricultura_n"),
    "energia_directa_gj_por_ha": ([25], "GJ/ha de tierra agrícola", -1,
                                  "energia_directa_finca_tep × 41,868 / tierra_agricola_ha"),
    "emisiones_ch4_n2o_agricolas_t_co2e_ha": ([26], "t CO₂e/ha de tierra agrícola", -1,
                                              "(metano + óxido nitroso agrícolas) / tierra_agricola_ha"),
    "captura_neta_suelos_agricolas_t_co2e": (
        [1, 26], "t CO₂e (negativo = captura)", -1, "co2_tierras_cultivo_lulucf_t + co2_pastizales_lulucf_t"),
    "bosque_plantado_pct": ([28], "% del bosque", 0,
                            "100 × bosque_plantado_ha / (bosque_plantado_ha + bosque_regeneracion_natural_ha)"),
    "deforestacion_commodities_pct_perdida": (
        [21, 28], "% de la pérdida arbórea", -1,
        "100 × perdida_arborea_agricultura_permanente_ha / perdida_cobertura_arborea_ha"),
    "es_organico_alto_y_plaguicidas_altos": (
        [20, 7], "1/0", -1, "1 si superficie orgánica ≥ 10 % y plaguicidas ≥ 5 kg/ha: certificación de nicho junto a "
                            "agricultura convencional intensiva (contradicción del pedido)"),
    "es_exportador_cereales_con_subalimentacion": (
        [13], "1/0", -1, "1 si autoabastecimiento de cereales > 120 % y subalimentación ≥ 5 %: excedente "
                         "exportable con hambre interna"),
}

# ---------------------------------------------------------------------------
# Fichas de los 30 KPI
# ---------------------------------------------------------------------------
# Campos: n, nombre, escala, A definicion / fenomeno / estrategia, B metricas (iure / facto, simples / compuestos),
# formula, C favorable / desfavorable / umbrales y modelos productivos / sesgos, D gobernanza, E evolucion,
# F fuentes, temporalidad (adelantado / rezagado / estructural), vacios.
KPIS = [
    dict(n=1, nombre="Materia orgánica, carbono orgánico del suelo (COS) y actividad microbiológica",
         escala="lote y paisaje (laboratorio); nacional solo como mapa o inventario",
         definicion="Contenido y tendencia del carbono orgánico del suelo (COS ≈ 58 % de la materia orgánica) y de "
                    "la vida biológica que lo produce y lo estabiliza (biomasa y respiración microbiana, hongos "
                    "micorrícicos, lombrices). Representa la fertilidad biológica, la estructura y la capacidad de "
                    "retención de agua y nutrientes: es la base física de la autonomía de insumos y de la captura "
                    "de carbono. Estratégicamente es el capital natural que define cuánto puede producir un país "
                    "sin fertilizantes sintéticos y con cuánta estabilidad ante la sequía.",
         metricas="De facto (laboratorio): % de COS o de MOS en 0-30 cm, stock de COS en t C/ha (con densidad "
                  "aparente), carbono orgánico particulado y asociado a minerales, respiración basal, carbono de "
                  "biomasa microbiana. De facto (nacional): tierra degradada ODS 15.3.1 (incluye el subindicador de "
                  "COS), CO₂ neto de tierras de cultivo y pastizales en los inventarios (negativo = captura), "
                  "puntaje ODS 2.4.1. De iure: metas de carbono del suelo en la NDC, programa nacional de "
                  "monitoreo de suelos, adhesión a la iniciativa 4 por 1000. Simple: % COS. Compuesto: tendencia "
                  "anual del stock (Δ t C/ha/año) contra la línea de base.",
         formula="Δ COS (%/año) = (stock_t - stock_t0) / stock_t0 / años; captura_neta_suelos_agricolas_t_co2e = "
                 "CO₂ cultivo + CO₂ pastizales (UTCUTS); ventanas de 5-10 años (el COS cambia lento)",
         favorable="Stock de COS estable o en aumento en suelos agrícolas; captura neta en el inventario de tierras "
                   "de cultivo y pastizales; tierra degradada en descenso.",
         desfavorable="Pérdida sostenida de COS tras el desmonte o la agricultura continua sin rotación; emisión neta "
                      "de CO₂ de los suelos agrícolas; aumento de tierra degradada.",
         umbrales="No hay un umbral universal de COS: Loveland y Webb (2003) no hallaron evidencia de un umbral "
                  "crítico único (el 2 % de COS que se suele citar); el nivel 'adecuado' depende de textura, clima y "
                  "uso. Referencia de política: la iniciativa '4 por 1000' (COP21, 2015) propone aumentar el stock "
                  "0,4 % anual. Se compara contra suelos de referencia del mismo bioma (bosque o pastizal natural "
                  "vecino). Modelos: la agroindustria de insumos intensivos tiende a perder COS con labranza y "
                  "monocultivo; la orgánica de sustitución lo mantiene si recicla estiércol o compost; la "
                  "agroecología regenerativa (cobertura permanente, rotaciones con pasturas, pastoreo planificado) "
                  "lo aumenta en suelos degradados, con techo de saturación.",
         sesgos="Un promedio nacional mezcla biomas: suelos de turba o de pradera con mucho COS esconden la pérdida "
                "en la frontera agrícola. Muestreo a 0-30 cm subestima cambios en profundidad. Los inventarios "
                "UTCUTS usan factores por defecto (IPCC Nivel 1) en muchos países: no son mediciones.",
         gobernanza="Revela si el Estado mide su principal capital productivo: muchos países no tienen red de "
                    "monitoreo de suelos. La pérdida de COS aumenta la dependencia de fertilizantes importados, la "
                    "vulnerabilidad a sequías y la emigración rural; su recuperación es empleo rural (manejo) y "
                    "salud (menos insumos).",
         evolucion="5 años: señales en carbono lábil y actividad microbiana. 10 años: cambio medible de stock. "
                   "20 años: diferencia estructural entre trayectorias de manejo. Tendencia estructural de pérdida en "
                   "fronteras de desmonte; recuperación en regiones con siembra directa con cobertura y pasturas. "
                   "Señal temprana: caída de la estabilidad de agregados y de la infiltración.",
         fuentes="FAO GSOCmap y Red Mundial de Laboratorios de Suelos (GLOSOLAN), ISRIC SoilGrids, CNULD (ODS 15.3.1), "
                 "inventarios de la CMNUCC (OCDE), Unión Europea LUCAS Soil, institutos nacionales (INTA, Embrapa), "
                 "laboratorios universitarios; FAO TAPE (criterio de salud del suelo, SOCLA).",
         temporalidad="rezagado",
         vacios="Stock y % de COS por país y año: no hay serie comparable descargable (GSOCmap y SoilGrids son mapas "
                "sin serie; FAOSTAT no publica el COS como serie por país). Actividad microbiológica: solo en "
                "estudios."),
    dict(n=2, nombre="Tasa de erosión hídrica/eólica, compactación y reversión de la desertificación",
         escala="lote, cuenca y región árida; nacional como % de superficie",
         definicion="Pérdida física de suelo por agua y viento, degradación estructural por compactación (tránsito de "
                    "maquinaria, sobrepastoreo) y avance o reversión de la desertificación en tierras secas. "
                    "Representa la tasa a la que se consume un recurso no renovable en escala humana. Permite "
                    "saber si la producción actual hipoteca la futura.",
         metricas="De facto: t de suelo/ha/año (modelo RUSLE o mediciones con parcelas), % de la superficie agrícola "
                  "con erosión moderada a severa (OCDE), % con erosión hídrica severa > 10 t/ha/año (Eurostat), tierra "
                  "degradada (ODS 15.3.1), tierra de montaña degradada (ODS 15.4.2); densidad aparente y resistencia "
                  "a la penetración (compactación, solo en campo). De iure: ley de conservación de suelos, planes de "
                  "acción nacional de la CNULD, metas de neutralidad de la degradación (NDT). Compuesto: balance "
                  "neto = superficie restaurada - superficie degradada en el período.",
         formula="erosión = R × K × LS × C × P (RUSLE); % superficie con erosión ≥ moderada = Σ clases MD+HG+SV / "
                 "superficie agrícola; ventana: 2000-2015-2023 (Eurostat), 2015-2019 (ODS 15.3.1)",
         favorable="Erosión por debajo de la tasa de formación del suelo; superficie degradada en descenso; metas de "
                   "NDT con superficie restaurada verificable.",
         desfavorable="Erosión severa extendida; cárcavas; voladuras en tierras secas; aumento de la tierra degradada.",
         umbrales="Eurostat/JRC clasifica como severa la erosión hídrica > 10 t/ha/año. La formación de suelo en "
                  "Europa se estimó en 0,3-1,4 t/ha/año (Verheijen et al., 2009): pérdidas mayores son, en la "
                  "práctica, irreversibles. Meta ODS 15.3: un mundo con efecto neutro en la degradación de las "
                  "tierras para 2030. Modelos: labranza convencional en pendientes y suelo desnudo erosiona más; "
                  "siembra directa con cobertura y agroecología con terrazas, cortinas y pasturas la reducen.",
         sesgos="Los cortes de clase de erosión de la OCDE los define cada país. La erosión eólica casi no tiene "
                "serie. La desertificación se informa como autoevaluación a la CNULD.",
         gobernanza="Mide la capacidad del Estado para hacer cumplir prácticas de conservación (curvas de nivel, "
                    "cortinas forestales). La erosión colmata embalses y rutas: el costo se socializa. La "
                    "desertificación expulsa población rural y alimenta conflictos por tierra y agua.",
         evolucion="5 años: reacción a sequías y a cambios de cobertura. 10 años: efecto de programas de "
                   "conservación. 20 años: avance o retroceso de la frontera de tierras secas. Señal temprana: "
                   "suelo desnudo en invierno y aumento de la carga animal en pastizales naturales.",
         fuentes="CNULD (informes PRAIS, ODS 15.3.1), FAO (ODS 15.4.2), OCDE indicadores agroambientales, Eurostat "
                 "y JRC (ESDAC), atlas mundial de desertificación (JRC), institutos nacionales de suelos.",
         temporalidad="adelantado",
         vacios="Erosión eólica y compactación: sin serie internacional. Erosión hídrica medida: solo OCDE y UE."),
    dict(n=3, nombre="Cobertura vegetal permanente, rotación de cultivos y diversificación de rastrojos",
         escala="lote y explotación; nacional como % de la tierra arable",
         definicion="Proporción del año y de la superficie en que el suelo está cubierto por plantas vivas o "
                    "residuos, y diversidad de la secuencia de cultivos. Representa la principal práctica "
                    "regenerativa: alimenta la vida del suelo, frena la erosión y corta ciclos de plagas y malezas.",
         metricas="De facto: % de tierra arable con suelo desnudo en invierno, con cultivo de cobertura y con "
                  "rastrojo (Eurostat); praderas y pasturas permanentes sobre tierra agrícola; cultivos permanentes; "
                  "días de cobertura viva al año (satelital, NDVI). Rotación: número de especies en la secuencia de "
                  "4-5 años, % de leguminosas. De iure: condicionalidad de cobertura invernal (Política Agrícola Común, "
                  "BCAM 6 y 7), programas de cultivos de servicio. Compuesto: índice de cobertura = días cubiertos / "
                  "365 × diversidad de la rotación.",
         formula="tierra_arable_cobertura_invierno_pct = 100 × (cobertura + rastrojo) / arable; "
                 "tierra_arable_suelo_desnudo_invierno_pct; praderas_pct_tierra_agricola",
         favorable="Suelo cubierto la mayor parte del año, rotaciones de 3 o más especies con leguminosas, pasturas "
                   "integradas.",
         desfavorable="Barbecho desnudo, monocultivo o secuencia de dos cultivos (soja-maíz o trigo-soja) sin "
                      "servicios, quema de rastrojos.",
         umbrales="Sin umbral internacional. Referencia normativa: la PAC 2023-2027 exige cobertura mínima en "
                  "períodos sensibles (BCAM 6) y rotación (BCAM 7). Modelos: la agroindustria tiende a secuencias "
                  "cortas; la orgánica exige rotación; la regenerativa busca cobertura viva continua.",
         sesgos="Eurostat solo releva 2010, 2016 y 2023 en la UE. Las pasturas permanentes incluyen pastizales "
                "naturales sobrepastoreados: más pastura no siempre es más salud del suelo.",
         gobernanza="Muestra si la política agraria paga o exige prácticas regenerativas. La rotación diversificada "
                    "sostiene más empleo por hectárea y menor riesgo económico para la agricultura familiar.",
         evolucion="5 años: adopción de cultivos de servicio. 10 años: cambio de la secuencia dominante. 20 años: "
                   "simplificación o diversificación del paisaje. Señal temprana: expansión de la doble cosecha "
                   "sin servicios y de la quema.",
         fuentes="Eurostat (prácticas de manejo), FAOSTAT (uso de la tierra, agricultura de conservación cuando esté "
                 "habilitado), censos agropecuarios, teledetección (Sentinel-2, MODIS), FAO TAPE (diversidad).",
         temporalidad="adelantado",
         vacios="Cobertura invernal y rotación fuera de la UE: solo censos nacionales. Agricultura de conservación "
                "(FAOSTAT uso de la tierra): la informan unos 30 países, casi todos europeos; las grandes "
                "superficies en siembra directa de América del Sur no figuran."),
    dict(n=4, nombre="Diversidad de cultivos, variedades locales y policultivos vs. monocultivo extensivo",
         escala="paisaje y explotación; nacional como concentración de la superficie",
         definicion="Cuántos cultivos y variedades ocupan el territorio y con qué equidad, frente al peso de unos "
                    "pocos commodities. Representa la redundancia biológica del sistema: la diversidad amortigua "
                    "plagas, clima y mercado, y sostiene polinizadores y dietas diversas.",
         metricas="De facto: índice de Shannon (H') y de Simpson sobre la superficie cosechada por cultivo (FAOSTAT), "
                  "peso de seis commodities (soja, maíz, trigo, arroz, caña, colza) sobre las tierras de cultivo, "
                  "% de cultivos permanentes, superficie transgénica, índice de aves agrícolas (OCDE), índice de la "
                  "Lista Roja. Variedades locales y policultivos: censos y encuestas. De iure: programas de "
                  "diversificación, prohibición de monocultivo en zonas sensibles. Simple: n.º de cultivos. "
                  "Compuesto: H' = -Σ pᵢ ln pᵢ (pᵢ = superficie del cultivo i / superficie cosechada total).",
         formula="commodities_pct_tierras_cultivo = 100 × Σ superficie cosechada (6 commodities) / tierras de "
                 "cultivo; H' cuando se habilite FAOSTAT (todos los cultivos)",
         favorable="Superficie repartida entre muchos cultivos, policultivos y variedades locales; aves agrícolas "
                   "estables o en aumento.",
         desfavorable="Más de la mitad de la superficie en uno o dos commodities; declive de aves de ambientes "
                      "agrícolas.",
         umbrales="FAO (Estado de la biodiversidad para la alimentación y la agricultura, 2019): 9 especies "
                  "vegetales aportan el 66 % de la producción mundial de cultivos. No hay umbral de H'; se compara "
                  "con pares de la misma ecorregión. Modelos: agroindustria de commodities (H' bajo), orgánica de "
                  "sustitución (puede ser monocultivo certificado), agroecología integral (policultivo, "
                  "agroforestería).",
         sesgos="La diversidad nacional puede ser alta con regiones enteras en monocultivo. La superficie cosechada "
                "cuenta dos veces con doble cultivo. Los datos por variedad casi no existen.",
         gobernanza="Revela si la política sectorial empuja la especialización exportadora o la diversificación. "
                    "El monocultivo concentra empleo estacional y renta; la diversidad sostiene más productores y "
                    "mercados locales.",
         evolucion="5 años: cambios de precios relativos y de rotación. 10 años: expansión de commodities. 20 años: "
                   "simplificación estructural del paisaje. Señal temprana: caída de aves agrícolas y de "
                   "polinizadores.",
         fuentes="FAOSTAT (producción, superficie por cultivo), OCDE (aves agrícolas, transgénicos), UICN (Lista Roja), "
                 "IPBES, CGIAR (Bioversity), censos agropecuarios.",
         temporalidad="estructural",
         vacios="Variedades locales y policultivos: sin base comparable (el índice de Shannon de FAOSTAT cuenta "
                "cultivos, no variedades, y trata cada lote como monocultivo)."),
    dict(n=5, nombre="Conservación, acceso y circulación de semillas criollas, nativas y bancos comunitarios",
         escala="comunidad y país (bancos de germoplasma)",
         definicion="Capacidad de un país y de sus agricultores para conservar, usar, intercambiar y mejorar su "
                    "propia semilla. Representa la autonomía genética: quien controla la semilla controla qué y "
                    "cómo se produce.",
         metricas="De facto: accesiones conservadas en bancos (ODS 2.5.1.a), razas locales en riesgo (ODS 2.5.2) y con "
                  "material conservado (2.5.1.b), % de semilla de uso propio o de intercambio, n.º de bancos y "
                  "casas de semillas comunitarias, superficie transgénica (dependencia de semilla patentada). De iure: "
                  "parte del TIRFAA (derechos del agricultor), régimen de protección de variedades (UPOV 78 o 91), "
                  "leyes de semillas que permiten o criminalizan el intercambio, registro de variedades locales.",
         formula="accesiones por cada 1.000 ha cultivadas; % de razas locales en riesgo; marca iure = TIRFAA y ley "
                 "que reconoce el uso propio",
         favorable="Bancos nacionales y comunitarios activos y conectados; razas locales con material conservado; "
                   "marco legal que reconoce el derecho a guardar e intercambiar semilla.",
         desfavorable="Pérdida de razas y variedades; dependencia total de semilla comercial; leyes que restringen el "
                      "intercambio.",
         umbrales="Sin umbral numérico. Referencia normativa: TIRFAA art. 9 (derechos del agricultor), Declaración de "
                  "la ONU sobre los Derechos de los Campesinos (UNDROP, 2018, art. 19). Modelos: la agroindustria "
                  "compra semilla cada campaña; la agroecología combina semilla local mejorada participativamente.",
         sesgos="Las accesiones en bancos ex situ no muestran la conservación en finca (in situ). El riesgo de razas "
                "tiene muchos casos 'desconocido'.",
         gobernanza="Revela la tensión entre propiedad intelectual sobre variedades y derechos del agricultor. "
                    "Afecta la autonomía de la agricultura familiar y la capacidad de adaptación local al clima.",
         evolucion="5 años: cambios en leyes de semillas. 10 años: erosión o recuperación de variedades. 20 años: "
                   "base genética disponible para adaptación. Señal temprana: abandono de cultivos tradicionales.",
         fuentes="FAO WIEWS y DAD-IS (ODS 2.5), TIRFAA, UPOV, Crop Trust, redes de semillas (p. ej. Red de Semillas "
                 "Libres), organizaciones campesinas, CGIAR.",
         temporalidad="estructural",
         vacios="Bancos comunitarios, uso propio de semilla y régimen UPOV por país: sin base descargable habilitada."),
    dict(n=6, nombre="Integración de sistemas mixtos (agrícola-ganaderos, silvopastoriles y agroforestales)",
         escala="explotación y paisaje",
         definicion="Grado en que cultivos, ganado y árboles se integran en la misma explotación o paisaje, cerrando "
                    "ciclos (estiércol que vuelve al suelo, pasturas en la rotación, sombra y forraje de árboles). "
                    "Representa la sinergia que reemplaza insumos externos por procesos ecológicos.",
         metricas="De facto: % de la SAU en explotaciones mixtas (Eurostat, tipos FT6-FT8), bovinos por hectárea "
                  "agrícola, praderas sobre tierra agrícola, N del estiércol producido frente al N mineral usado "
                  "(desacople), superficie agroforestal y silvopastoril (teledetección de árboles en tierra "
                  "agrícola). De iure: programas de pago por sistemas silvopastoriles, normas de feedlot. Compuesto: "
                  "relación N mineral / N de estiércol (alto = ganadería y agricultura separadas).",
         formula="sau_explotaciones_mixtas_pct; bovinos_por_ha_agricola; relacion_n_mineral_estiercol",
         favorable="Explotaciones mixtas, rotación agrícola-ganadera, árboles en potreros, estiércol reciclado.",
         desfavorable="Agricultura sin ganado (todo N mineral) y ganadería concentrada sin tierra (feedlots con "
                      "estiércol como residuo).",
         umbrales="Sin umbral internacional. La Directiva de Nitratos de la UE limita a 170 kg N/ha/año el N de "
                  "estiércol en zonas vulnerables: muestra el problema de la concentración. Modelos: "
                  "especialización (agroindustria), integración (agroecología, silvopastoril).",
         sesgos="Bovinos por hectárea no distingue pastoreo extensivo de confinamiento. La agroforestería no tiene "
                "serie anual por país.",
         gobernanza="Muestra si la política separa cadenas (granos y carne industrial) o promueve integración. Los "
                    "sistemas mixtos sostienen más empleo y diversifican el ingreso familiar.",
         evolucion="5 años: confinamiento o retorno al pastoreo. 10 años: especialización regional. 20 años: "
                   "separación estructural agricultura-ganadería. Señal temprana: crecimiento de feedlots.",
         fuentes="Eurostat (tipología de explotaciones), FAOSTAT (existencias), OCDE (balance de nutrientes), ICRAF "
                 "(árboles en tierras agrícolas), censos agropecuarios.",
         temporalidad="estructural",
         vacios="Agroforestería y silvopastoril por país: sin serie habilitada. Explotaciones mixtas fuera de la UE: "
                "solo censos."),
    dict(n=7, nombre="Carga y toxicidad de plaguicidas y fertilizantes de síntesis por hectárea cultivada",
         escala="nacional por hectárea de tierra de cultivo; lote en registros de aplicación",
         definicion="Cantidad de ingrediente activo de plaguicidas y de nutrientes minerales aplicados por hectárea, "
                    "ponderados por su toxicidad cuando hay datos. Representa la dependencia química del sistema y "
                    "la presión sobre la salud humana y los ecosistemas.",
         metricas="De facto: kg de ingrediente activo/ha (FAOSTAT), kg de N+P₂O₅+K₂O/ha, kg N/ha, kg P₂O₅/ha; carga "
                  "tóxica ponderada (toxicidad aplicada total, indicador de riesgo armonizado HRI-1 de la UE); % de "
                  "plaguicidas altamente peligrosos (FAO/OMS). De iure: prohibición de plaguicidas altamente "
                  "peligrosos, adhesión a los convenios de Rotterdam y Estocolmo, metas de reducción. Mixto: pagos "
                  "basados en uso de insumos como % del apoyo al productor (OCDE). Compuesto: índice de carga = "
                  "Σ (kg i.a./ha × factor de toxicidad).",
         formula="plaguicidas_kg_ha_cultivo; fertilizantes_kg_ha_cultivo; fertilizante_p2o5_kg_ha_cultivo = 1000 × "
                 "t / ha; ventanas de 3 años móviles para suavizar compras",
         favorable="Carga baja y decreciente con rendimientos estables; plaguicidas altamente peligrosos "
                   "prohibidos; subsidios a insumos en baja.",
         desfavorable="Carga creciente por hectárea, uso de plaguicidas prohibidos en otros países, subsidios a "
                      "fertilizantes y agroquímicos.",
         umbrales="Metas publicadas: Pacto Verde Europeo / Farm to Fork (2020): -50 % uso y riesgo de plaguicidas "
                  "químicos y -20 % fertilizantes a 2030; Marco Mundial de Biodiversidad Kunming-Montreal (2022), "
                  "meta 7: reducir a la mitad el riesgo general de los plaguicidas y el exceso de nutrientes. El "
                  "valor de comparación es la mediana de pares (calculada en la base). Modelos: agroindustria "
                  "(alta), orgánica de sustitución (insumos permitidos, cobre y azufre incluidos), agroecología "
                  "(manejo preventivo, cargas mínimas).",
         sesgos="FAOSTAT mide kg sin toxicidad: un kg de glifosato no equivale a un kg de un neonicotinoide. Datos "
                "de venta, no de aplicación. Los promedios por hectárea ocultan la concentración en cultivos "
                "intensivos (frutihorticultura).",
         gobernanza="Revela la capacidad del Estado para registrar, restringir y fiscalizar productos y para no "
                    "subsidiarlos. Afecta la salud de trabajadores rurales y poblaciones fumigadas y la licencia "
                    "social de la producción.",
         evolucion="5 años: crisis de precios de fertilizantes (2021-2022) y cambios de registro. 10 años: "
                   "resistencia de malezas y plagas que eleva dosis. 20 años: trayectoria de dependencia. Señal "
                   "temprana: aumento de dosis por hectárea sin aumento de rendimiento.",
         fuentes="FAOSTAT (uso de plaguicidas y fertilizantes), OCDE (ventas de plaguicidas, apoyo a insumos), "
                 "Eurostat (ventas e indicadores de riesgo), FAO/OMS (Código de Conducta, plaguicidas altamente "
                 "peligrosos), PNUMA (convenios), PAN International, registros nacionales (SENASA, ANVISA).",
         temporalidad="adelantado",
         vacios="Toxicidad ponderada y % de plaguicidas altamente peligrosos por país: sin base habilitada."),
    dict(n=8, nombre="Producción local, adopción y eficacia de bioinsumos, compost y control biológico",
         escala="explotación y región; nacional por registro de productos",
         definicion="Peso de los insumos biológicos y de origen local (biofertilizantes, inoculantes, "
                    "biocontroladores, compost, estiércol, fijación biológica de N) frente a los de síntesis. "
                    "Representa la sustitución de insumos y, en su forma más profunda, el rediseño del sistema para "
                    "que el suelo y la biodiversidad aporten la fertilidad y el control de plagas.",
         metricas="De facto: N de fijación biológica, de fertilizantes orgánicos y de estiércol como % de las entradas "
                  "de N (OCDE); superficie con control biológico; n.º de bioinsumos registrados y plantas productoras "
                  "(registros nacionales); superficie con inoculantes. De iure: marco regulatorio específico para "
                  "bioinsumos (p. ej. Programa Nacional de Bioinsumos de Brasil, 2020), registro simplificado. "
                  "Compuesto: aportes_organicos_pct_entradas_n.",
         formula="fijacion_biologica_pct_entradas_n = 100 × B1 / I0; aportes_organicos_pct_entradas_n = 100 × (F12 + "
                 "M1 + B1) / I0",
         favorable="Proporción creciente de N biológico y orgánico, industria local de bioinsumos con registro ágil "
                   "y control de calidad.",
         desfavorable="N casi todo mineral, bioinsumos informales sin control de eficacia o registro inexistente.",
         umbrales="Sin umbral internacional. Modelos: agroindustria (N mineral dominante), orgánica de sustitución "
                  "(bioinsumos comprados en lugar de químicos), agroecología (fijación biológica y reciclaje "
                  "interno).",
         sesgos="El balance de nutrientes de la OCDE solo cubre unos 55 países. 'Bioinsumo' no garantiza bajo "
                "impacto: su eficacia depende de calidad y contexto.",
         gobernanza="Revela si el Estado regula y fomenta una industria nacional de insumos (soberanía) o depende de "
                    "importaciones. La producción local de bioinsumos genera empleo rural calificado.",
         evolucion="5 años: crecimiento rápido del mercado de bioinsumos tras la crisis de fertilizantes. 10 años: "
                   "escala de la producción en finca. 20 años: cambio de la matriz de fertilización. Señal temprana: "
                   "nuevos registros y plantas.",
         fuentes="OCDE (balance de nutrientes), Eurostat, registros nacionales (MAPA Brasil, SENASA Argentina), "
                 "CGIAR, FAO TAPE (reciclaje, eficiencia).",
         temporalidad="adelantado",
         vacios="Mercado y adopción de bioinsumos por país: sin base internacional."),
    dict(n=9, nombre="Presencia de residuos de agrotóxicos en alimentos, suelos y aguas superficiales/subterráneas",
         escala="sitio de monitoreo (aguas), muestra de alimentos; nacional como % de sitios o muestras",
         definicion="Detección y nivel de residuos de plaguicidas, nitratos y antimicrobianos en agua, suelo y "
                    "alimentos. Representa la exposición real de la población y los ecosistemas: es la "
                    "consecuencia medida de la carga química (KPI 7).",
         metricas="De facto (medición): % de sitios de agua subterránea y superficial en zonas agrícolas con "
                  "plaguicidas detectados y sobre el límite de agua potable (OCDE); nitrato medio en agua subterránea "
                  "y ríos (AEMA); % de muestras de alimentos con residuos > límite máximo (EFSA, programas "
                  "nacionales); antimicrobianos en ganadería. De iure: límites máximos de residuos, programas de "
                  "monitoreo obligatorio, capacidad de inocuidad (RSI, autoevaluación). Mixto: gasto en inspección y "
                  "control (OCDE).",
         formula="% de sitios con detección = sitios con ≥ 1 plaguicida / sitios monitoreados; ventanas anuales "
                 "con la red de sitios declarada",
         favorable="Pocos sitios con detección y ninguno sobre el límite; monitoreo extendido y público.",
         desfavorable="Detección generalizada, superaciones del límite, monitoreo inexistente (la ausencia de dato no "
                      "es ausencia de residuos).",
         umbrales="UE: 0,1 µg/l por plaguicida y 0,5 µg/l total en agua subterránea y potable (Directivas 2006/118 "
                  "y 98/83); OMS: 50 mg/l de nitrato en agua de bebida. Codex Alimentarius: límites máximos de "
                  "residuos por producto.",
         sesgos="Los países que más monitorean muestran más detecciones. Las redes cambian de sitios. Muy pocos "
                "países fuera de la OCDE publican.",
         gobernanza="Revela la capacidad del Estado para medir y comunicar riesgos y proteger la salud pública. Los "
                    "residuos en agua y alimentos minan la licencia social y el acceso a mercados exigentes.",
         evolucion="5 años: ampliación de monitoreos y nuevas moléculas. 10 años: contaminación persistente de "
                   "acuíferos (lenta de revertir). 20 años: legado de moléculas prohibidas. Señal temprana: "
                   "detecciones en pozos de agua potable rural.",
         fuentes="OCDE (calidad del agua agrícola), AEMA (Waterbase), EFSA (informe anual de residuos), Codex, "
                 "programas nacionales de residuos, laboratorios universitarios, OMS (RSI).",
         temporalidad="rezagado",
         vacios="Residuos en alimentos y suelos por país: sin base habilitada (EFSA solo UE, no habilitada)."),
    dict(n=10, nombre="Huella hídrica agrícola y eficiencia en sistemas de riego y captación de agua de lluvia",
         escala="cuenca y sistema de riego; nacional como volumen y proporción",
         definicion="Cuánta agua dulce extrae la agricultura, para cuánta superficie y producción, y con qué "
                    "eficiencia la usa (riego, cosecha de lluvia). Representa la presión del sistema "
                    "agroalimentario sobre el recurso más limitante en muchas regiones.",
         metricas="De facto: m³ extraídos por la agricultura, % de la extracción total, % de tierra irrigada, m³ por "
                  "ha irrigada, estrés hídrico ODS 6.4.2, huella hídrica azul/verde/gris por kg (Mekonnen y "
                  "Hoekstra); eficiencia de riego (goteo/gravedad). De iure: asignaciones y derechos de agua, "
                  "tarifas, medición obligatoria. Compuesto: productividad del agua = kg o kcal / m³.",
         formula="agua_agricola_m3_por_ha_irrigada = extracción / (tierra agrícola × % irrigada); estrés = extracción "
                 "/ (recursos renovables - caudal ambiental)",
         favorable="Extracción estable o decreciente con producción sostenida; riego eficiente; estrés < 25 %.",
         desfavorable="Estrés alto o crítico; riego por gravedad ineficiente sobre acuíferos en descenso.",
         umbrales="FAO (ODS 6.4.2): < 25 % sin estrés, 25-50 % bajo, 50-75 % medio, 75-100 % alto, > 100 % crítico. "
                  "La agricultura usa cerca del 70 % de las extracciones mundiales de agua dulce (AQUASTAT). "
                  "Referencias de huella (Mekonnen y Hoekstra, 2011-2012): ~1.800 m³/t de trigo y ~15.400 m³/t de "
                  "carne bovina (promedios mundiales, incluyen agua verde).",
         sesgos="El riego eficiente puede aumentar el consumo total (paradoja de Jevons) si se amplía la superficie. "
                "Los volúmenes son estimados y con años faltantes.",
         gobernanza="Revela la capacidad de asignar agua entre usos y de medir extracciones. Los conflictos por agua "
                    "entre agronegocio, comunidades y ciudades son un riesgo de estabilidad territorial.",
         evolucion="5 años: sequías y restricciones. 10 años: expansión del riego. 20 años: agotamiento de acuíferos "
                   "y redistribución por cambio climático. Señal temprana: descenso de napas.",
         fuentes="FAO AQUASTAT, ODS 6.4.1 y 6.4.2, OCDE (agua agrícola), Water Footprint Network, autoridades de "
                 "cuenca.",
         temporalidad="adelantado",
         vacios="Eficiencia de uso del agua agrícola (ODS 6.4.1 por sector) y huella por producto por país: no "
                "habilitadas."),
    dict(n=11, nombre="Salud de cuencas, recarga de acuíferos y preservación de humedales en zonas productivas",
         escala="cuenca y acuífero",
         definicion="Estado de los ecosistemas que regulan el agua: humedales, bosques de ribera, acuíferos y su "
                    "recarga. Representa la infraestructura natural de la que depende el riego y el agua potable "
                    "rural.",
         metricas="De facto: extensión de humedales (ODS 6.6.1), % de extracción agrícola de origen subterráneo, "
                  "nitrato en agua subterránea, recursos renovables por habitante, tendencias de napas (GRACE). De "
                  "iure: grado de gestión integrada de recursos hídricos (ODS 6.5.1, autoevaluación), sitios Ramsar, "
                  "áreas clave de biodiversidad de agua dulce protegidas.",
         formula="agua_agricola_subterranea_pct = 100 × subterránea / total (OCDE)",
         favorable="Humedales conservados, extracción subterránea por debajo de la recarga, cuencas con gestión "
                   "integrada efectiva.",
         desfavorable="Drenaje de humedales para cultivo, acuíferos sobreexplotados, cuencas sin organismo de gestión.",
         umbrales="Ramsar (Perspectiva Mundial sobre los Humedales, 2018): se perdió alrededor del 35 % de los "
                  "humedales entre 1970 y 2015. No hay umbral nacional; se compara contra la línea de base.",
         sesgos="La extensión de humedales del ODS 6.6.1 es casi solo de 2017. La GIRH es autoevaluación.",
         gobernanza="Revela si el ordenamiento protege los humedales frente a la expansión agrícola. La pérdida de "
                    "humedales aumenta inundaciones y sequías, con impacto directo en la estabilidad rural.",
         evolucion="5 años: drenajes y canalizaciones. 10 años: descenso de napas. 20 años: pérdida de capacidad de "
                   "regulación. Señal temprana: canales clandestinos y quema de humedales.",
         fuentes="PNUMA (ODS 6.6.1 y 6.5.1), Ramsar, AEMA, OCDE, NASA GRACE, autoridades de cuenca.",
         temporalidad="estructural",
         vacios="Recarga de acuíferos y tendencia de napas por país: sin serie habilitada."),
    dict(n=12, nombre="Equilibrio de ciclos de nutrientes (nitrógeno, fósforo) y cierre de brechas metabólicas",
         escala="explotación (balance en puerta) y nacional (balance de superficie)",
         definicion="Diferencia entre lo que entra (fertilizantes, estiércol, fijación, deposición) y lo que sale "
                    "con las cosechas. Representa la eficiencia y las fugas del sistema: un excedente se pierde al "
                    "agua y al aire; un déficit agota el suelo (minería de nutrientes). La brecha metabólica es la "
                    "ruptura del retorno de nutrientes entre el campo y la ciudad o entre países.",
         metricas="De facto: balance bruto de N y de P por ha (OCDE, Eurostat), eficiencia de uso del N (NUE), N y P en "
                  "exceso por ha (West et al.), amoníaco agrícola, participación de la agricultura en el nitrato del "
                  "agua, relación N mineral / N de estiércol. De iure: Directiva de Nitratos, zonas vulnerables, "
                  "planes de fertilización obligatorios. Compuesto: NUE = salidas / entradas.",
         formula="balance = entradas - salidas (kg/ha); NUE = salidas / entradas × 100",
         favorable="Excedente moderado y NUE alta; P equilibrado; retorno de residuos orgánicos urbanos al campo.",
         desfavorable="Excedente alto (contaminación) o déficit sostenido (minería de nutrientes en suelos pobres).",
         umbrales="Panel de Expertos en Nitrógeno de la UE (2015): NUE deseable entre 50 % y 90 % y excedente de N "
                  "< 80 kg/ha/año. Kunming-Montreal, meta 7: reducir a la mitad el exceso de nutrientes perdidos al "
                  "ambiente para 2030. Modelos: agroindustria intensiva (excedente alto), agricultura de "
                  "subsistencia sin insumos (déficit), agroecología (reciclaje con balance cercano a cero).",
         sesgos="Los balances dependen de coeficientes técnicos por país. El balance nacional mezcla regiones con "
                "excedente (lechería, feedlots) y con déficit.",
         gobernanza="Revela la capacidad de regular la fertilización y el manejo del estiércol. Los excedentes "
                    "afectan agua potable, pesca y salud; los déficits, la seguridad alimentaria futura.",
         evolucion="5 años: respuesta a precios de fertilizantes. 10 años: efecto de regulaciones de nitratos. 20 "
                   "años: legado de P acumulado en suelos y aguas. Señal temprana: eutrofización recurrente.",
         fuentes="OCDE y Eurostat (balance bruto de nutrientes), FAOSTAT (presupuesto de nutrientes del suelo, al "
                 "habilitarlo), Lassaletta et al. (2014), West et al. (2014), Panel de Expertos en Nitrógeno.",
         temporalidad="adelantado",
         vacios="Balances de N y P medidos en finca: no hay; los de FAOSTAT, OCDE y Eurostat son modelados con "
                "coeficientes (ojo al comparar países)."),
    dict(n=13, nombre="Capacidad de autoabastecimiento físico de alimentos frescos y básicos de la canasta local",
         escala="nacional y regional (cuenca alimentaria)",
         definicion="Proporción del consumo interno de alimentos básicos que el país produce, y capacidad de su "
                    "sistema para abastecer a la población sin depender de importaciones críticas. Representa la "
                    "soberanía alimentaria en su dimensión física, distinta del excedente exportable.",
         metricas="De facto: autoabastecimiento y dependencia de importación de cereales (FAO), oferta de "
                  "calorías, % de cereales a forraje, índice de producción de alimentos, subalimentación e "
                  "inseguridad alimentaria (existentes), alimentos como % de las importaciones de mercancías "
                  "(existente). Por grupo (hortalizas, legumbres, lácteos) con FAOSTAT habilitado. De iure: ley de "
                  "soberanía alimentaria, reservas estratégicas. Compuesto: índice de autoabastecimiento ponderado "
                  "por la canasta local.",
         formula="autoabastecimiento = 100 × producción / (producción + importaciones - exportaciones); dependencia = "
                 "100 × importaciones / (producción + importaciones - exportaciones) (FAO)",
         favorable="Autoabastecimiento cercano o superior al 100 % en básicos de la canasta local con baja "
                   "subalimentación.",
         desfavorable="Dependencia alta de importaciones de básicos; o excedente exportable con hambre interna "
                      "(es_exportador_cereales_con_subalimentacion).",
         umbrales="Sin umbral único: un país chico o árido puede ser seguro importando. La lectura se hace junto a "
                  "subalimentación (ODS 2.1.1) e inseguridad (ODS 2.1.2). Modelos: agroexportador de commodities "
                  "(alto en granos, bajo en frescos), importador neto, soberanía territorial (diversificada).",
         sesgos="Toneladas de grano no son nutrición: buena parte va a forraje o biocombustible. El balance "
                "nacional oculta regiones deficitarias.",
         gobernanza="Revela la capacidad del Estado para asegurar el abastecimiento en crisis (2008, 2022). La "
                    "dependencia de importaciones expone a shocks de precios y de logística.",
         evolucion="5 años: shocks de precios y sequías. 10 años: cambio de la matriz productiva. 20 años: "
                   "crecimiento poblacional frente a la capacidad productiva. Señal temprana: aumento de la "
                   "dependencia de importación en básicos.",
         fuentes="FAOSTAT (hojas de balance de alimentos), FAO SOFI, Banco Mundial, OCDE-FAO Perspectivas Agrícolas.",
         temporalidad="rezagado",
         vacios="Hojas de balance de FAOSTAT solo desde 2010 (la serie vieja tiene otra metodología). Autoabastecimiento "
                "regional (cuenca alimentaria): solo en el análisis de un país."),
    dict(n=14, nombre="Calidad nutricional, frescura y diversidad de la oferta alimentaria generada internamente",
         escala="nacional y hogar",
         definicion="Diversidad y calidad de los alimentos disponibles y consumidos (frutas, hortalizas, legumbres, "
                    "proteínas) y su relación con la malnutrición en todas sus formas. Representa la capacidad del "
                    "sistema de nutrir, no solo de llenar calorías.",
         metricas="De facto: g/día de frutas y hortalizas disponibles, % de energía de cereales, raíces y tubérculos, "
                  "proteína animal y vegetal, retraso del crecimiento, anemia, obesidad y % que no puede pagar una "
                  "dieta saludable (existentes); diversidad dietaria mínima de mujeres (MDD-W). De iure: guías "
                  "alimentarias, etiquetado frontal, impuestos a bebidas azucaradas.",
         formula="frutas_hortalizas_g_dia = (kg frutas + kg hortalizas) × 1000 / 365",
         favorable="Oferta de frutas y hortalizas ≥ 400 g/día, energía de básicos amiláceos moderada, malnutrición "
                   "baja.",
         desfavorable="Dieta monótona dominada por cereales o por ultraprocesados; doble carga de malnutrición.",
         umbrales="OMS: consumir al menos 400 g/día de frutas y hortalizas. La oferta FAOSTAT incluye pérdidas y "
                  "desperdicio en el hogar, por eso se exige más de 400 g de oferta.",
         sesgos="La oferta nacional no es consumo individual ni distribución entre hogares. No distingue producción "
                "interna de importada (se cruza con KPI 13).",
         gobernanza="Revela si la política alimentaria prioriza diversidad y acceso. La malnutrición afecta "
                    "productividad, salud pública y gasto sanitario a largo plazo.",
         evolucion="5 años: efecto de precios en la dieta. 10 años: transición nutricional hacia ultraprocesados. 20 "
                   "años: carga de enfermedades crónicas. Señal temprana: aumento de la obesidad infantil.",
         fuentes="FAOSTAT (hojas de balance y seguridad alimentaria), FAO SOFI, OMS, UNICEF, Global Dietary Database.",
         temporalidad="rezagado",
         vacios="Diversidad dietaria individual (MDD-W) y consumo de ultraprocesados por país: sin serie habilitada."),
    dict(n=15, nombre="Tasa de pérdida y desperdicio de alimentos desde la cosecha hasta el consumo",
         escala="cadena (poscosecha, comercio, hogar)",
         definicion="Proporción de los alimentos producidos que se pierde entre la cosecha y el comercio minorista "
                    "(pérdida) y que se desecha en el comercio, los servicios y los hogares (desperdicio). "
                    "Representa ineficiencia ecológica: tierra, agua y energía usadas para nada.",
         metricas="De facto: kg/hab/año desperdiciados en hogares, comercio y servicios (ODS 12.3.1.b, PNUMA); % de "
                  "pérdida poscosecha (ODS 12.3.1.a, FAO, por región). De iure: leyes contra el desperdicio y de "
                  "donación de alimentos, metas nacionales.",
         formula="desperdicio_total_kg_hab = hogares + minorista + servicios",
         favorable="Desperdicio bajo y decreciente, cadenas de frío y circuitos cortos que reducen pérdidas.",
         desfavorable="Pérdidas poscosecha altas (falta de almacenamiento) o desperdicio alto en hogares.",
         umbrales="ODS 12.3: reducir a la mitad el desperdicio por habitante en comercio y consumo y reducir las "
                  "pérdidas para 2030. Índice de Desperdicio de Alimentos 2024 (PNUMA): 132 kg/hab/año en 2022, 79 "
                  "de ellos en hogares.",
         sesgos="Muchos valores del ODS 12.3.1.b son modelados (no medidos en el país). La pérdida por país no está "
                "publicada en series comparables.",
         gobernanza="Revela la calidad de la infraestructura poscosecha y de la política de consumo. Reducir "
                    "pérdidas mejora el ingreso de los pequeños productores.",
         evolucion="5 años: leyes de donación. 10 años: infraestructura de frío. 20 años: cambio de hábitos. Señal "
                   "temprana: pérdidas de cosecha por eventos climáticos.",
         fuentes="PNUMA (Índice de Desperdicio de Alimentos), FAO (Índice de Pérdida de Alimentos), FAOSTAT "
                 "(pérdidas en hojas de balance), WRAP.",
         temporalidad="rezagado",
         vacios="Índice de pérdida de alimentos ODS 12.3.1.a por país: FAO solo publica agregados regionales; se usa la "
                "fila de pérdidas de las hojas de balance, que muchos países estiman con coeficientes fijos."),
    dict(n=16, nombre="Estructura de tenencia, concentración de la tierra y seguridad jurídica campesina/indígena",
         escala="catastro y censo agropecuario",
         definicion="Cómo se distribuye la tierra entre explotaciones, quién tiene derechos seguros y si los pueblos "
                    "indígenas y campesinos tienen sus territorios reconocidos. Representa la base social de la "
                    "agroecología: sin tierra segura no se invierte en suelo a largo plazo.",
         metricas="De facto: Gini de la tierra (censos), tamaño medio, % de explotaciones y de tierra en "
                  "explotaciones < 2 ha (Lowder et al.), mujeres propietarias, adultos que perciben seguros sus "
                  "derechos (ODS 1.4.2.b), derechos documentados (existente), grandes adquisiciones de tierra (Land "
                  "Matrix). De iure: marco legal de derechos de las mujeres a la tierra (ODS 5.a.2), derechos "
                  "indígenas en la constitución (existente), Convenio 169 de la OIT, calidad del registro de la "
                  "propiedad (existente). Compuesto: brecha iure-facto de tenencia.",
         formula="Gini = 1 - Σ (X_k - X_k-1)(Y_k + Y_k-1) sobre clases de tamaño del censo; % tierra < 2 ha",
         favorable="Tierra distribuida, derechos documentados y percibidos seguros, territorios indígenas reconocidos.",
         desfavorable="Alta concentración, acaparamiento, inseguridad de la tenencia, desalojos.",
         umbrales="Oxfam (2016, 'Desterrados'): en América Latina el 1 % de las explotaciones más grandes ocupa más "
                  "de la mitad de la tierra agrícola (Gini ≈ 0,79). Lowder et al. (2016): las explotaciones de menos "
                  "de 2 ha son el 84 % del total mundial y operan ~12 % de la tierra. Normativa: Directrices "
                  "Voluntarias sobre la Gobernanza Responsable de la Tenencia (FAO, 2012).",
         sesgos="Los censos son de cada 10 años o más; Lowder et al. usan la ronda 1990-2000. La tenencia "
                "consuetudinaria no figura en el catastro.",
         gobernanza="Revela la capacidad del Estado de garantizar derechos y regular el mercado de tierras. La "
                    "concentración expulsa población rural y alimenta la conflictividad (KPI 30).",
         evolucion="5 años: titulaciones o desalojos. 10 años: concentración por arrendamiento. 20 años: cambio de "
                   "la estructura agraria. Señal temprana: compras masivas de tierra y conflictos.",
         fuentes="FAO (Censo Agropecuario Mundial, base de género y tierra), Lowder et al. (2016, 2021), Land Matrix, "
                 "LandMark, Prindex (ODS 1.4.2), Banco Mundial, catastros nacionales.",
         temporalidad="estructural",
         vacios="Gini de la tierra por país: sin serie comparable (sale de censos agropecuarios con años distintos). "
                "Land Matrix cubre transacciones de 200 ha o más desde 2000, sobre todo en países de ingreso bajo y "
                "medio: no mide la concentración heredada."),
    dict(n=17, nombre="Densidad, supervivencia y relevo generacional en la agricultura familiar y comunitaria",
         escala="explotación y territorio rural",
         definicion="Cantidad de explotaciones familiares, su permanencia entre censos, la edad de quienes las "
                    "dirigen y la llegada de jóvenes. Representa la continuidad del tejido rural que sostiene la "
                    "producción diversa y el arraigo.",
         metricas="De facto: n.º de explotaciones (y su cambio intercensal), jefes < 40 y ≥ 65 años e índice de "
                  "relevo (Eurostat), empleo agrícola y empleo agrícola de mujeres, productividad e ingreso de los "
                  "pequeños productores y su brecha con los grandes (ODS 2.3), población rural y despoblamiento "
                  "(existentes). De iure: leyes de agricultura familiar, registros de agricultores familiares, "
                  "programas para jóvenes rurales.",
         formula="indice_relevo_generacional = jefes < 40 / jefes ≥ 65; tasa de supervivencia = explotaciones_t / "
                 "explotaciones_t-10",
         favorable="Explotaciones estables, índice de relevo cercano o superior a 1, ingreso de pequeños productores "
                   "en convergencia.",
         desfavorable="Desaparición de explotaciones, envejecimiento, brecha de ingreso creciente.",
         umbrales="Sin umbral internacional; se usa la mediana de pares. Década de la Agricultura Familiar de la ONU "
                  "(2019-2028) como marco.",
         sesgos="Eurostat solo cubre Europa; fuera de ella hay que usar censos nacionales. La OIT modela el empleo "
                "agrícola en muchos países.",
         gobernanza="Revela si la política rural sostiene la agricultura familiar. El envejecimiento sin relevo lleva "
                    "a concentración y pérdida de saberes.",
         evolucion="5 años: ingreso y migración de jóvenes. 10 años: cambio intercensal. 20 años: estructura "
                   "agraria futura. Señal temprana: caída del ingreso de pequeños productores.",
         fuentes="Eurostat (estructura de explotaciones), FAO (ODS 2.3), OIT, Lowder et al., censos nacionales.",
         temporalidad="rezagado",
         vacios="Supervivencia y edad de productores fuera de Europa: sin base comparable."),
    dict(n=18, nombre="Grado de asociativismo, cooperativismo y organización de productores agroecológicos",
         escala="organización y territorio",
         definicion="Proporción de productores que participan en cooperativas, asociaciones, redes y movimientos, y "
                    "su capacidad para comprar, vender, crear conocimiento e incidir en la política. Representa "
                    "capital social: la escala colectiva que permite a la agricultura familiar competir y "
                    "transicionar.",
         metricas="De facto: % de productores asociados, n.º de cooperativas agropecuarias y sus socios, % de la "
                  "producción comercializada por cooperativas, informalidad del empleo agrícola (proxy inverso), "
                  "participación de la sociedad civil (existente, V-Dem). De iure: ley de cooperativas, registro y "
                  "beneficios fiscales para cooperativas, consejos consultivos con representación campesina.",
         formula="% asociados = productores en organizaciones / total de explotaciones (censo)",
         favorable="Alta asociación, cooperativas con peso en comercialización, organizaciones con voz en la política.",
         desfavorable="Productores aislados frente a intermediarios concentrados, alta informalidad.",
         umbrales="Sin umbral internacional. Marco: principios cooperativos de la Alianza Cooperativa Internacional.",
         sesgos="La informalidad no mide organización directamente; se usa solo como contexto.",
         gobernanza="Revela si el Estado reconoce y fortalece a las organizaciones rurales. La organización mejora "
                    "precios, acceso a crédito y defensa territorial.",
         evolucion="5 años: creación de redes. 10 años: consolidación de cooperativas. 20 años: poder de mercado "
                   "colectivo. Señal temprana: nuevas ferias y cooperativas de comercialización.",
         fuentes="Censos agropecuarios, Alianza Cooperativa Internacional (World Cooperative Monitor), OIT "
                 "(estadísticas de cooperativas), V-Dem, FAO TAPE (valores humanos y sociales).",
         temporalidad="adelantado",
         vacios="Cooperativismo agropecuario por país: sin base habilitada (ica.coop no habilitado)."),
    dict(n=19, nombre="Peso de circuitos cortos, ferias francas, mercados locales y venta directa al consumidor",
         escala="territorio y mercado local",
         definicion="Proporción de la producción que llega al consumidor con uno o ningún intermediario (ferias, "
                    "venta directa, mercados territoriales, compras públicas locales). Representa el control de "
                    "los productores sobre el precio y la relación campo-ciudad.",
         metricas="De facto: % de explotaciones con venta directa (censos; UE), n.º de ferias y mercados de "
                  "productores, % del gasto alimentario en circuitos cortos. De iure: normativa de ferias, "
                  "habilitación sanitaria de pequeña escala, compras públicas locales.",
         formula="% explotaciones con venta directa = explotaciones que venden directo / total",
         favorable="Red densa de ferias y mercados locales, normativa sanitaria proporcional a la escala.",
         desfavorable="Comercialización concentrada en pocas cadenas, normas que excluyen la producción artesanal.",
         umbrales="Sin umbral internacional. Marco: Comité de Seguridad Alimentaria Mundial (CSA, 2016) sobre "
                  "mercados territoriales.",
         sesgos="La venta directa informal no se registra.",
         gobernanza="Revela si las normas sanitarias y comerciales permiten la escala local. Los circuitos cortos "
                    "retienen valor en el territorio y empleo.",
         evolucion="5 años: ferias y plataformas digitales. 10 años: peso en el gasto. 20 años: estructura del "
                   "comercio alimentario. Señal temprana: nuevas ferias municipales.",
         fuentes="Censos agropecuarios, Eurostat (encuesta de estructura), estudios municipales, CSA, FAO.",
         temporalidad="adelantado",
         vacios="Sin base internacional comparable: el KPI se completa en el análisis de un país."),
    dict(n=20, nombre="Cobertura de certificación orgánica, biodinámica y Sistemas Participativos de Garantía (SPG)",
         escala="nacional y explotación",
         definicion="Superficie y productores bajo certificación orgánica de tercera parte, biodinámica y SPG. "
                    "Representa la parte formalmente reconocida de la transición, con mercados diferenciados.",
         metricas="De facto: % y hectáreas de tierra agrícola orgánica (FAOSTAT con FiBL-IFOAM), productores "
                  "certificados, SPG y productores en SPG (IFOAM). De iure: ley orgánica nacional, reconocimiento "
                  "legal de los SPG, equivalencias con mercados de destino.",
         formula="superficie_organica_pct_agricola; contradicción es_organico_alto_y_plaguicidas_altos",
         favorable="Superficie orgánica creciente orientada también al mercado interno; SPG reconocidos.",
         desfavorable="Orgánico solo de exportación junto a agricultura convencional intensiva para el consumo "
                      "interno.",
         umbrales="Farm to Fork (UE, 2020): 25 % de la tierra agrícola en orgánico para 2030. Mundo: alrededor de 2 % "
                  "de la tierra agrícola (FiBL-IFOAM, 2023). Australia lidera en superficie por pastizales "
                  "extensivos certificados: hectáreas no equivalen a transición.",
         sesgos="La agroecología no certificada (la mayoría en la agricultura familiar) queda fuera. Los pastizales "
                "extensivos inflan la superficie.",
         gobernanza="Revela si el Estado reconoce garantías participativas o solo la certificación costosa de "
                    "tercera parte. Afecta el acceso de la agricultura familiar a mercados diferenciados.",
         evolucion="5 años: crecimiento de superficie y productores. 10 años: consolidación de mercados internos. 20 "
                   "años: peso en el sistema. Señal temprana: nuevas leyes de SPG.",
         fuentes="FiBL-IFOAM (The World of Organic Agriculture), FAOSTAT, Eurostat, IFOAM (mapa de SPG), autoridades "
                 "nacionales de certificación.",
         temporalidad="rezagado",
         vacios="SPG por país: IFOAM y FiBL no publican descarga abierta (FiBL exige su base interactiva)."),
    dict(n=21, nombre="Trazabilidad territorial desde la parcela y cumplimiento de estándares libres de deforestación",
         escala="parcela georreferenciada y cadena",
         definicion="Capacidad de demostrar desde qué parcela proviene un producto y que no causó deforestación ni "
                    "degradación. Representa el acceso a mercados con regulación libre de deforestación y la "
                    "responsabilidad territorial de las cadenas.",
         metricas="De facto: deforestación atribuida a ganado, soja, palma, cacao y café (DeDuCE), pérdida arbórea por "
                  "agricultura permanente, deforestación incorporada en el comercio neto, bosque certificado (ODS "
                  "15.2.1). De iure: sistemas nacionales de trazabilidad (registro de parcelas georreferenciadas), "
                  "moratorias (soja amazónica), compromisos de cadena.",
         formula="deforestacion_commodities_pct_perdida = 100 × pérdida por agricultura permanente / pérdida total",
         favorable="Trazabilidad georreferenciada operativa y deforestación de commodities en descenso.",
         desfavorable="Deforestación ligada a exportaciones sin trazabilidad; riesgo de exclusión de mercados.",
         umbrales="Reglamento de la UE 2023/1115 sobre productos libres de deforestación: fecha de corte 31-12-2020, "
                  "siete materias primas (ganado, cacao, café, palma, caucho, soja, madera); su aplicación fue "
                  "postergada (verificar la fecha vigente en cada análisis).",
         sesgos="La atribución a commodities es modelada. La certificación forestal no cubre agricultura.",
         gobernanza="Revela la capacidad del Estado para monitorear su territorio y la de sus cadenas para cumplir "
                    "normas externas. La exclusión comercial golpea primero a pequeños productores sin registro.",
         evolucion="5 años: aplicación de la regulación europea. 10 años: reconfiguración de cadenas. 20 años: "
                   "frontera agrícola estabilizada o no. Señal temprana: desmonte en áreas de nuevo cultivo.",
         fuentes="Global Forest Watch, Singh y Persson (2026, DeDuCE), Trase, FAO (ODS 15.2.1), sistemas nacionales "
                 "(PRODES, CAR en Brasil; Ley de Bosques en Argentina).",
         temporalidad="adelantado",
         vacios="Cobertura de trazabilidad georreferenciada por cadena y país: sin base internacional habilitada."),
    dict(n=22, nombre="Cobertura y eficacia de los servicios de extensión rural con enfoque agroecológico",
         escala="nacional y territorio",
         definicion="Alcance de la asistencia técnica pública o asociativa a los productores, y cuánto de ella "
                    "trabaja con enfoque agroecológico y participativo. Representa la capacidad del Estado de "
                    "acompañar la transición en el campo.",
         metricas="Mixto: gasto público en transferencia de conocimiento agrícola y extensión como % del apoyo a "
                  "servicios generales (OCDE), conocimiento agrícola por ocupado. De facto: extensionistas por cada "
                  "1.000 explotaciones, % de productores con asistencia técnica (censos). De iure: programas de "
                  "extensión con enfoque agroecológico (p. ej. leyes de ATER).",
         formula="conocimiento_agricola_usd_por_ocupado = gasto GSSE en conocimiento / ocupados agrícolas",
         favorable="Gasto en extensión estable o creciente; alta cobertura de productores familiares; metodologías "
                   "participativas.",
         desfavorable="Extensión desmantelada o privatizada en manos de vendedores de insumos.",
         umbrales="Sin umbral internacional; se compara con pares.",
         sesgos="El GSSE de la OCDE cubre 54 países (la UE como bloque). No mide el enfoque agroecológico.",
         gobernanza="Revela la presencia del Estado en el territorio. Sin extensión, la asistencia la dan los "
                    "proveedores de insumos.",
         evolucion="5 años: recortes o expansión de programas. 10 años: cobertura. 20 años: capacidad institucional. "
                   "Señal temprana: cierre de agencias de extensión.",
         fuentes="OCDE (Agricultural Policy Monitoring), censos agropecuarios, GFRAS, IFPRI ASTI, institutos "
                 "nacionales (INTA, Emater).",
         temporalidad="adelantado",
         vacios="Extensionistas por productor y cobertura: sin base habilitada."),
    dict(n=23, nombre="Inversión en investigación pública participativa, mejoramiento genético local y ecología aplicada",
         escala="nacional",
         definicion="Recursos públicos dedicados a investigación agropecuaria, y qué parte va a mejoramiento local, "
                    "ecología aplicada y diseño participativo. Representa la capacidad de generar soluciones "
                    "propias.",
         metricas="Mixto: gasto público en generación de conocimiento agrícola (OCDE), índice de orientación agrícola "
                  "del gasto público (ODS 2.a.1), flujos oficiales recibidos (ODS 2.a.2). De facto: investigadores "
                  "agrícolas por cada 100.000 ocupados y gasto en I+D agrícola como % del valor agregado agrícola "
                  "(ASTI). De iure: programas nacionales de mejoramiento participativo.",
         formula="índice de orientación = (gasto agrícola / gasto total) / (VA agrícola / VA total) (FAO)",
         favorable="Gasto en investigación estable, índice de orientación cercano a 1 o mayor, programas "
                   "participativos.",
         desfavorable="Investigación pública en retroceso, dependencia de investigación privada de insumos.",
         umbrales="ASTI propone como referencia que el gasto en I+D agrícola sea al menos 1 % del valor agregado "
                  "agrícola (meta de la Unión Africana); se usa solo como referencia regional.",
         sesgos="Los gastos no distinguen el enfoque (agroecológico o de insumos). El índice de orientación depende "
                "del peso del sector.",
         gobernanza="Revela si el Estado financia bienes públicos de conocimiento o deja la agenda a la industria.",
         evolucion="5 años: presupuesto. 10 años: variedades y prácticas liberadas. 20 años: capacidad científica. "
                   "Señal temprana: recortes en institutos de investigación.",
         fuentes="OCDE (GSSE), FAO (ODS 2.a), IFPRI ASTI, CGIAR, institutos nacionales.",
         temporalidad="adelantado",
         vacios="ASTI cubre unos 90 países de ingreso bajo y medio y llega a 2021; para los de ingreso alto se usa el "
                "gasto en conocimiento e innovación de la OCDE (GSSE). Peso de la investigación participativa y "
                "agroecológica dentro del gasto: sin base."),
    dict(n=24, nombre="Integración de saberes ancestrales/locales con ciencia agronómica y tecnologías apropiadas",
         escala="comunidad y territorio",
         definicion="Reconocimiento y uso de los conocimientos de pueblos indígenas y comunidades locales en la "
                    "investigación, la extensión y la política, con protección frente a la apropiación indebida. "
                    "Representa el diálogo de saberes que sostiene sistemas adaptados a cada lugar.",
         metricas="De iure: parte del Protocolo de Nagoya y del TIRFAA, medidas de acceso y participación en los "
                  "beneficios informadas, derechos indígenas en la constitución (existente), Convenio 169 de la OIT. "
                  "De facto: sistemas agrícolas reconocidos como SIPAM (FAO), proyectos de co-innovación. Mixto: "
                  "programas de investigación participativa.",
         formula="índice iure = suma de adhesiones y medidas (0-4); de facto: SIPAM por país",
         favorable="Marco que reconoce y protege saberes; proyectos de co-innovación con comunidades.",
         desfavorable="Saberes invisibilizados o apropiados sin consentimiento.",
         umbrales="Sin umbral. Marco: Protocolo de Nagoya (2010), UNDROP (2018), Convenio 169 de la OIT.",
         sesgos="Las adhesiones a tratados no prueban práctica. La co-innovación no tiene registro internacional.",
         gobernanza="Revela el grado de reconocimiento de pueblos indígenas y campesinos como actores de la "
                    "política agroalimentaria.",
         evolucion="5 años: protocolos comunitarios. 10 años: programas de co-innovación. 20 años: pérdida o "
                   "transmisión de saberes. Señal temprana: abandono de prácticas tradicionales.",
         fuentes="CDB (Nagoya, Centro de Intercambio ABS), TIRFAA, FAO (SIPAM), OIT, IPBES (valores de la "
                 "naturaleza).",
         temporalidad="estructural",
         vacios="SIPAM y proyectos de co-innovación por país: sin base habilitada."),
    dict(n=25, nombre="Balance energético neto (energía alimentaria producida vs. energía fósil invertida / EROI)",
         escala="explotación, cadena y nacional",
         definicion="Relación entre la energía contenida en los alimentos producidos y la energía fósil invertida "
                    "(combustibles, electricidad, fertilizantes, plaguicidas, maquinaria). Representa la "
                    "dependencia energética del sistema y su vulnerabilidad a crisis de combustibles.",
         metricas="De facto: consumo directo de energía en finca (OCDE), % del consumo final en agro, silvicultura y "
                  "pesca, energía directa por ha. Compuesto: EROI = energía alimentaria producida / energía fósil "
                  "directa + indirecta. De iure: metas de eficiencia energética en el agro.",
         formula="EROI = Σ (producción × kcal) / (energía directa + energía incorporada en N, P, K, plaguicidas); "
                 "energia_directa_gj_por_ha = tep × 41,868 / ha",
         favorable="EROI mayor que 1 en la finca, consumo directo por ha bajo, energías renovables en finca.",
         desfavorable="Alta energía fósil por unidad de alimento; dependencia de N sintético (gas natural).",
         umbrales="Heller y Keoleian (2000) estimaron unas 7 unidades de energía fósil por unidad de energía "
                  "alimentaria consumida en el sistema alimentario de EE. UU. (de la finca al plato). No hay umbral "
                  "internacional; se compara entre modelos productivos.",
         sesgos="El cálculo completo requiere producción en kcal y energía incorporada en insumos (no hay serie "
                "internacional armada). La energía directa no incluye la de los fertilizantes.",
         gobernanza="Revela la exposición del sistema a crisis de combustibles y fertilizantes (2022).",
         evolucion="5 años: precios de energía. 10 años: electrificación y renovables en finca. 20 años: "
                   "transición energética del agro. Señal temprana: aumento de la energía por hectárea.",
         fuentes="OCDE (energía agrícola), ONU (estadísticas de energía), FAOSTAT (uso de energía en el agro, al "
                 "habilitarlo), estudios de balance energético.",
         temporalidad="estructural",
         vacios="Energía indirecta (fertilizantes, plaguicidas, maquinaria) por país: sin serie; el EROI calculado solo "
                "usa la energía directa y sobreestima el rendimiento energético."),
    dict(n=26, nombre="Emisiones de gases de efecto invernadero (GEI) del sector y capacidad neta de captura de carbono",
         escala="nacional (inventario) y explotación",
         definicion="Emisiones de metano y óxido nitroso de la agricultura, CO₂ por cambio de uso del suelo y "
                    "captura en suelos y biomasa. Representa la contribución del sistema agroalimentario al cambio "
                    "climático y su potencial de mitigación.",
         metricas="De facto: CH₄ y N₂O agrícolas (Climate Watch), CO₂ por cambio de uso del suelo (Global Carbon "
                  "Budget), CO₂ neto de tierras de cultivo y pastizales (OCDE), emisiones del sistema alimentario "
                  "como % del total (Crippa), emisiones por ha. De iure: metas agrícolas en la NDC, Compromiso "
                  "Mundial sobre el Metano.",
         formula="emisiones_ch4_n2o_agricolas_t_co2e_ha; captura_neta_suelos_agricolas_t_co2e",
         favorable="Emisiones por hectárea y por unidad de alimento en descenso; captura neta en suelos.",
         desfavorable="Emisiones crecientes por deforestación y ganadería intensiva.",
         umbrales="IPCC AR6 (GT III): agricultura, silvicultura y otros usos del suelo, 13-21 % de las emisiones "
                  "antropógenas (2010-2019). Crippa et al. (2021): el sistema alimentario, 34 % de las emisiones "
                  "mundiales en 2015.",
         sesgos="Los inventarios usan factores por defecto. Las emisiones por ha favorecen la extensificación y las "
                "emisiones por unidad de producto la intensificación: se muestran ambas.",
         gobernanza="Revela el compromiso climático del sector. La deforestación es el componente más sensible "
                    "políticamente.",
         evolucion="5 años: cambios de la deforestación. 10 años: cambio de la matriz ganadera. 20 años: "
                   "trayectoria de cero neto. Señal temprana: aumento del desmonte.",
         fuentes="CMNUCC (inventarios), Climate Watch, Global Carbon Budget, FAOSTAT (emisiones), EDGAR-FOOD, OCDE.",
         temporalidad="rezagado",
         vacios="Captura de carbono en suelos agrícolas medida (no modelada): sin serie internacional."),
    dict(n=27, nombre="Resiliencia física de los predios ante sequías, inundaciones, heladas y plagas emergentes",
         escala="predio, cuenca y nacional",
         definicion="Capacidad de los sistemas productivos de resistir, recuperarse y adaptarse a eventos extremos y "
                    "plagas. Representa la estabilidad del abastecimiento y del ingreso rural.",
         metricas="De facto: volatilidad del rendimiento de cereales (10 años), anomalías de precios de alimentos (ODS "
                  "2.c.1), personas afectadas por desastres y desplazados (existentes), vulnerabilidad y preparación "
                  "ND-GAIN (existentes), tierra irrigada. Mixto: gasto en inspección y control de plagas (OCDE). De "
                  "iure: seguros agrícolas, sistemas de alerta temprana.",
         formula="volatilidad = desvío estándar (Δ ln rendimiento) × 100 en 10 años",
         favorable="Rendimientos estables, recuperación rápida, diversificación y reservas.",
         desfavorable="Caídas abruptas por sequía o inundación, plagas emergentes sin vigilancia.",
         umbrales="Sin umbral internacional; se compara con pares de la misma ecorregión y régimen hídrico.",
         sesgos="La volatilidad de cereales no refleja otros cultivos. La irrigación aumenta la estabilidad pero "
                "puede agotar acuíferos (KPI 10-11).",
         gobernanza="Revela la capacidad de gestión del riesgo agropecuario. Las pérdidas recurrentes empobrecen y "
                    "expulsan a la agricultura familiar.",
         evolucion="5 años: eventos extremos (El Niño, La Niña). 10 años: adaptación. 20 años: cambio de la "
                   "geografía productiva. Señal temprana: aumento de la volatilidad.",
         fuentes="FAOSTAT, FAO (ODS 2.c.1), EM-DAT, ND-GAIN, OCDE, sistemas nacionales de emergencia agropecuaria.",
         temporalidad="adelantado",
         vacios="Pérdidas agrícolas por desastre por país (FAO, ODS 1.5.2 agrícola): sin serie habilitada."),
    dict(n=28, nombre="Ordenamiento territorial rural, protección de bosques nativos y zonas de amortiguamiento",
         escala="territorio y cuenca",
         definicion="Existencia y cumplimiento de planes que definen dónde se puede producir, conservar o restaurar, "
                    "y estado de los bosques y áreas protegidas. Representa la capacidad de contener la frontera "
                    "agrícola.",
         metricas="De facto: bosque como % de la superficie, cambio neto, deforestación anual, pérdida de cobertura "
                  "arbórea, bosque plantado frente a natural, índice de Lista Roja. De iure: áreas protegidas "
                  "terrestres, áreas clave de biodiversidad protegidas, bosque en áreas protegidas, GIRH, leyes de "
                  "ordenamiento de bosques nativos (p. ej. Ley 26.331 en Argentina).",
         formula="brecha iure-facto = % protegido creciente con deforestación sostenida",
         favorable="Áreas protegidas efectivas, deforestación en descenso, zonas de amortiguamiento respetadas.",
         desfavorable="Parques de papel, deforestación dentro de áreas protegidas, ordenamientos desactualizados.",
         umbrales="Marco Mundial Kunming-Montreal (2022), meta 3: conservar el 30 % de la tierra para 2030; meta 2: "
                  "restaurar el 30 % de los ecosistemas degradados.",
         sesgos="La superficie protegida es designación, no efectividad. Los bosques plantados suman superficie "
                "forestal sin biodiversidad equivalente.",
         gobernanza="Revela la capacidad de fiscalizar el territorio. La deforestación ilegal está asociada a "
                    "conflictos y violencia (KPI 30).",
         evolucion="5 años: tasa de desmonte. 10 años: consolidación del ordenamiento. 20 años: frontera "
                   "estabilizada. Señal temprana: aumento de incendios en áreas protegidas.",
         fuentes="FAO (FRA), Global Forest Watch, PNUMA-WCMC (WDPA), UICN, sistemas nacionales de monitoreo.",
         temporalidad="adelantado",
         vacios="Planes de ordenamiento rural y su cumplimiento: sin base internacional."),
    dict(n=29, nombre="Compras públicas sostenibles (escuelas, hospitales) y marcos regulatorios de fomento agroecológico",
         escala="nacional y municipal",
         definicion="Uso del poder de compra del Estado (alimentación escolar, hospitales, comedores) para comprar a "
                    "la agricultura familiar y agroecológica, y existencia de leyes y programas de fomento. "
                    "Representa el compromiso del Estado más allá del discurso.",
         metricas="De iure: políticas agroambientales vigentes y su intensidad (Wuepper et al.), ley nacional de "
                  "agroecología, programas de compras públicas a la agricultura familiar (p. ej. PNAE en Brasil exige "
                  "al menos 30 % del presupuesto federal de alimentación escolar en compras a la agricultura "
                  "familiar). Mixto: composición del apoyo (servicios generales, pagos con criterios no productivos, "
                  "condicionalidad ambiental, % PSE) y orientación agrícola del gasto. De facto: ODS 2.4.1.",
         formula="% compras públicas locales = compras a agricultura familiar / presupuesto de alimentación pública",
         favorable="Leyes de agroecología con presupuesto, compras públicas con cuotas y apoyo condicionado a "
                   "prácticas.",
         desfavorable="Apoyo concentrado en precios e insumos, compras públicas a grandes proveedores.",
         umbrales="Referencia nacional: Brasil, Ley 11.947/2009 (PNAE), mínimo 30 % a la agricultura familiar. Sin "
                  "umbral internacional.",
         sesgos="El conteo de políticas no mide aplicación. El PSE se interpreta por su composición.",
         gobernanza="Revela si el Estado usa su presupuesto para crear mercados agroecológicos.",
         evolucion="5 años: nuevas leyes y programas. 10 años: escala de las compras. 20 años: cambio estructural "
                   "de la demanda. Señal temprana: ordenanzas municipales de alimentación escolar.",
         fuentes="OCDE (PSE, GSSE), FAOLEX, Wuepper et al. (2024), FAO (ODS 2.4.1), programas nacionales.",
         temporalidad="adelantado",
         vacios="Compras públicas a la agricultura familiar por país: sin base internacional."),
    dict(n=30, nombre="Conflictividad socioambiental rural y protección efectiva de defensores ambientales y bienes comunes",
         escala="territorio y nacional",
         definicion="Frecuencia e intensidad de los conflictos por tierra, agua, bosques y contaminación, y "
                    "protección real de quienes defienden el ambiente y los territorios. Representa la licencia "
                    "social del modelo y la estabilidad rural.",
         metricas="De facto: conflictos registrados en el Atlas de Justicia Ambiental (EJAtlas), asesinatos de "
                  "defensores (Global Witness), conflictos no estatales y desplazados (existentes, UCDP e IDMC), "
                  "homicidios y asesinatos políticos (existentes, UNODC y V-Dem). De iure: adhesión al Acuerdo de "
                  "Escazú (art. 9 sobre defensores), derechos indígenas en la constitución (existente), mecanismos "
                  "nacionales de protección.",
         formula="tasa de defensores asesinados por millón de habitantes rurales; conflictos activos por millón de ha",
         favorable="Pocos conflictos, resolución institucional, defensores protegidos.",
         desfavorable="Conflictos crecientes, violencia contra defensores, impunidad.",
         umbrales="Global Witness (2024): 196 personas defensoras de la tierra y el ambiente asesinadas en 2023 y "
                  "más de 2.100 desde 2012, la mayoría en América Latina.",
         sesgos="El registro depende de organizaciones civiles: hay subregistro en países cerrados.",
         gobernanza="Revela el Estado de derecho en el territorio rural y la capacidad de proteger bienes comunes.",
         evolucion="5 años: nuevos proyectos extractivos. 10 años: escalada o resolución. 20 años: estabilidad "
                   "territorial. Señal temprana: criminalización de protestas.",
         fuentes="EJAtlas, Global Witness, UCDP, IDMC, V-Dem, CEPAL (Acuerdo de Escazú).",
         temporalidad="adelantado",
         vacios="Global Witness publica el total por país desde 2012, no la serie anual por país. EJAtlas es una base de "
                "casos documentados: un país con más investigadores u organizaciones registra más conflictos."),
]

MARCO = """
## Marco metodológico

**Unidad, clave y escalas.** El panel es país-año (clave `iso3` + `anio`, ISO 3166-1 alfa-3), como el resto del
proyecto. Pero la agroecología ocurre en el lote, la explotación, la cuenca y el paisaje: cada variable declara su
**escala** (`nacional`, `muestra_monitoreo` para redes de sitios de aguas o aves, `relevamiento` para la encuesta de
estructura de explotaciones de la UE). Las escalas de lote, explotación y cuenca no tienen fuente comparable entre
países: se nombran en las fichas y quedan para el análisis de un país concreto (censos agropecuarios, laboratorios,
catastros, TAPE de la FAO). Las bases subnacionales del proyecto (Argentina por provincia, Latinoamérica por
subdivisión) alimentan ese análisis y no se mezclan con el promedio nacional.

**De iure y de facto (siempre separados).** Cada variable lleva `plano`: *iure* (ley, tratado, área protegida
declarada, política), *facto* (resultado biofísico, productivo o social observado) o *mixto* (gasto o apoyo
ejecutado). El puntaje de cada dimensión se publica en tres números: subíndice de iure, subíndice de facto y
**brecha de implementación** = iure - facto (puntos 0-100). Una brecha grande y positiva es la contradicción típica
del pedido: "leyes de bosques y agroecología avanzadas con nula fiscalización".

**Tipo de dato.** *registro* (estadística oficial), *encuesta*, *medicion* (laboratorio o monitoreo de campo),
*satelital*, *modelado* (balances, inventarios con factores por defecto, estimaciones), *politica* (adhesión o
norma), *autoevaluacion* (lo informa el Estado a un organismo internacional). No se mezclan sin decirlo: en el
análisis de sensibilidad las *modelado* y *autoevaluacion* pesan menos.

**Años de referencia.** FAOSTAT y ODS: anuales con 1-2 años de rezago; censos agropecuarios: cada 10 años (Lowder et
al. usan la ronda 1990-2000); Eurostat estructura: 2010, 2013, 2016, 2020, 2023; OCDE balances: anuales hasta 2022-
2023; series fijas (West 2009, Lassaletta hasta 2014, Wuepper 2022, humedales 2017). Para comparar se usa el último
dato disponible con su año visible, nunca más de 10 años para variables de gestión y sin límite para variables
estructurales (tenencia, humedales, exceso de nutrientes), con marca de antigüedad.

**Normalización a 0-100.** 1) Orientar con `sentido` (las de -1 se invierten). 2) Winsorizar en los percentiles 2,5
y 97,5 del año de referencia. 3) Min-max a 0-100 contra el rango mundial; alternativa: rango percentil. 4) Las de
sentido 0 (rendimiento, autoabastecimiento, tamaño de explotación, carga animal, % de riego) no se puntúan por "más
es mejor": se interpretan con la ficha o por **distancia a un rango de referencia explícito** solo cuando hay uno
publicado (p. ej. NUE 50-90 % y excedente de N < 80 kg/ha, Panel de Expertos en Nitrógeno de la UE; estrés hídrico
< 25 %, FAO). 5) **Normalización por hectárea, cuenca o unidad productiva:** las cargas (fertilizantes,
plaguicidas, energía, emisiones) se expresan por hectárea de tierra de cultivo o agrícola, y además por unidad de
producto cuando hay datos, porque por hectárea favorece la extensificación y por producto la intensificación.

**Control por bioma, régimen hídrico y escala.** Antes de comparar se controlan los factores que no son gestión:
bioma o ecorregión dominante, régimen hídrico (recursos renovables por habitante, % de tierras secas, % irrigado),
superficie agrícola total y tamaño medio de las explotaciones, y etapa de transición agraria (% de empleo
agrícola). Dos vías: a) comparar solo contra pares (misma región del Banco Mundial, tramo de recursos hídricos,
tramo de % de tierra agrícola y de empleo agrícola); b) residualizar la variable sobre esos factores y puntuar el
residuo (desempeño "dado su contexto"). Se informan ambas. El bioma dominante por país (ecorregiones de Dinerstein
et al., 2017) queda como vacío a cargar con la próxima habilitación de fuentes.

**Ponderación e índices compuestos.** Base: pesos iguales entre variables de un KPI y entre KPI de una dimensión,
con de iure y de facto pesando lo mismo dentro de cada KPI. El índice de cada dimensión es la media de sus KPI. **No
se agrega un número único del país** como resultado principal: se muestran las diez dimensiones, sus brechas
iure-facto, la brecha entre la agricultura familiar y el agronegocio (variables de pequeños productores frente a
grandes, explotaciones < 2 ha, ingreso por escala) y las contradicciones internas.

**Análisis de sensibilidad.** Se recalculan los puntajes con: (i) pesos iguales; (ii) versión conservadora (las
variables *autoevaluacion*, *modelado* con cobertura < 2/3 de los países y los datos con más de 5 años pesan la
mitad); (iii) pesos por componentes principales dentro de cada dimensión; (iv) normalización por rango percentil.
Se informa el rango de puestos que ocupa cada país en las cuatro versiones: si cambia más de un cuartil, el
puntaje se marca como inestable.

**Datos faltantes, informalidad rural y subregistro.** No se imputan ceros. Se arrastra el último dato hasta 5
años (gestión, insumos) o 10 años (estructura) con marca de antigüedad. Un KPI se calcula si tiene al menos la mitad
de sus variables y al menos una de facto; una dimensión, si tiene 2 de sus 3 KPI. **Subregistro de la agroecología
no certificada:** la mayor parte de la agroecología campesina no aparece en estadísticas de certificación ni en
censos; cuando el empleo agrícola informal supera el 70 % o las explotaciones < 2 ha superan el 50 %, los KPI 18-20
llevan la advertencia "subestima la agroecología no certificada". La ausencia de monitoreo (KPI 9) no es ausencia de
contaminación: se puntúa como dato faltante, nunca como 100.

**Comparación internacional.** Pares = región, ecorregión dominante, tramo de recursos hídricos, estructura agraria
(tamaño medio y % de tierra en explotaciones chicas) y dotación de suelos (tierra degradada, % arable). Modelos
productivos de referencia (no tipologías a premiar): agroindustria de insumos intensivos, orgánica de sustitución de
insumos, agroecología integral regenerativa, agricultura campesina de bajos insumos. Se informa la posición dentro
de los pares y en el mundo.

**Causalidad.** Las correlaciones entre países no prueban causalidad. Las relaciones causales del análisis sistémico
serán solo las respaldadas por la literatura agronómica y ecológica (p. ej. pérdida de COS → menor retención de agua
y mayor dependencia de N mineral; simplificación del paisaje → más plagas → más plaguicidas; excedente de N → nitrato
en acuíferos). Producción bruta en toneladas ≠ salud ecosistémica ni nutrición: por eso el rendimiento tiene
sentido 0.

**Indicadores adelantados, rezagados y estructurales.** Adelantados: cobertura del suelo, erosión, cargas de
insumos, balances de nutrientes, deforestación, extensión, compras públicas, conflictos. Rezagados: COS, residuos en
aguas, malnutrición, autoabastecimiento, emisiones, relevo generacional. Estructurales: tenencia, diversidad de
cultivos, recursos genéticos, humedales, saberes.

**Contradicciones a vigilar (base del futuro sistema de alertas tempranas).**
1. Autoabastecimiento de cereales > 120 % y subalimentación ≥ 5 %: excedente exportable con hambre interna
   (`es_exportador_cereales_con_subalimentacion`).
2. Superficie orgánica ≥ 10 % y plaguicidas ≥ 5 kg/ha: certificación de nicho junto a agricultura intensiva
   (`es_organico_alto_y_plaguicidas_altos`).
3. Áreas protegidas en aumento y deforestación sostenida: parques de papel.
4. Excedente de N > 80 kg/ha y nitrato en agua subterránea en aumento: fertilización sin control.
5. Rendimiento creciente con fertilizante por hectárea creciendo más rápido: eficiencia en caída.
6. Commodities > 60 % de las tierras de cultivo e índice de aves agrícolas en caída: simplificación del paisaje.
7. Políticas agroambientales numerosas y apoyo basado en insumos alto: incentivos contradictorios.
8. Estrés hídrico > 75 % y tierra irrigada creciente: expansión sobre agua que no hay.
9. Relevo generacional < 0,3 (jefes < 40 / ≥ 65) y concentración de la tierra creciente.
10. Deforestación de commodities exportados sin sistema de trazabilidad georreferenciada: riesgo de exclusión
    comercial (Reglamento UE 2023/1115).

**Lo que NO entra.** Siguiendo el pedido, no hay indicadores macroeconómicos ni financieros generales (PIB,
inflación, deuda, déficit, tasas, tipo de cambio, balanza comercial agregada, mercados financieros). El apoyo
público a la agricultura (OCDE) y el gasto público agrícola entran como instrumentos de política sectorial; los
flujos de cereales, como balance físico (toneladas), no como comercio en valor.
"""


def _lista(x):
    return ", ".join(str(k) for k in x)


FUENTES = {"FAO": "FAOSTAT (descarga masiva)", "BM": "Banco Mundial (WDI)", "OWID": "FAO / ONU (ODS) / estudios vía Our World in Data",
           "EUROSTAT": "Eurostat", "OCDE": "OCDE", "EJATLAS": "EJAtlas (ICTA-UAB)",
           "LANDMATRIX": "Land Matrix", "GLOBALWITNESS": "Global Witness", "ASTI": "ASTI (IFPRI)", "CALCULADA": "calculada en la extracción"}


def tabla_variables(cobertura, panel_cols):
    filas = []
    for v in VARIABLES_DESCARGA + CALCULADAS_EXTRACCION:
        c = cobertura.loc[v["columna"]] if v["columna"] in cobertura.index else None
        filtros = v.get("filtro") or v.get("filtros") or {}
        filas.append({
            "kpi": _lista(v["kpi"]), "variable": v["columna"],
            "origen": "calculada en la extracción" if v["fuente"] == "CALCULADA" else "descarga nueva",
            "fuente": FUENTES[v["fuente"]] + (" (completa con Eurostat)" if v.get("completar_con") else ""),
            "codigo": v["codigo"],
            "filtro": "; ".join(f"{k}={'+'.join(w) if isinstance(w, list) else w}" for k, w in filtros.items()),
            "unidad": v["unidad"], "sentido": v["sentido"], "plano": v["plano"], "tipo_dato": v["tipo"],
            "escala": v["escala"], "tabla": f"hecho_pais_agro_{v['tabla']}", "descripcion": v["descripcion"],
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
    for col, (kpis, unidad, sentido, formula) in DERIVADAS.items():
        filas.append({"kpi": _lista(kpis), "variable": col, "origen": "calculada (vista v_pais_agroecologia)",
                      "unidad": unidad, "sentido": sentido, "descripcion": formula})
    t = pd.DataFrame(filas)
    t["_k"] = t.kpi.str.split(",").str[0].astype(int)
    return t.sort_values(["_k", "origen", "variable"], kind="stable").drop(columns="_k")


def tabla_kpis(variables):
    filas = []
    for k in KPIS:
        n = k["n"]
        vars_k = variables[variables.kpi.str.split(", ").apply(lambda ks: str(n) in ks)]
        nuevas = vars_k.origen.isin(["descarga nueva", "calculada en la extracción"])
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
    variables = tabla_variables(cobertura, panel_cols)
    kpis = tabla_kpis(variables)
    assert len(kpis) == 30 and kpis.kpi.tolist() == list(range(1, 31))
    variables.to_csv(carpeta / "variables_kpi.csv", index=False)
    kpis.to_csv(carpeta / "matriz_maestra_30_kpi.csv", index=False)
    with pd.ExcelWriter(carpeta / "matriz_maestra_30_kpi.xlsx", engine="openpyxl") as x:
        kpis.to_excel(x, sheet_name="Matriz_30_KPI", index=False)
        variables.to_excel(x, sheet_name="Variables", index=False)
        pd.DataFrame({
            "rotulo": ["iure", "facto", "mixto", "registro", "encuesta", "medicion", "satelital", "modelado",
                       "politica", "autoevaluacion", "nacional", "muestra_monitoreo", "relevamiento"],
            "significado": ["ley, tratado, designación o política formal", "resultado observado en el territorio",
                            "gasto o apoyo ejecutado; evaluación mixta", "estadística oficial o censal",
                            "hogares o productores", "laboratorio o monitoreo de campo", "teledetección",
                            "balance, inventario o estimación con modelo", "adhesión o norma (1/0 o escala)",
                            "lo informa el Estado", "promedio o total del país", "red de sitios de monitoreo",
                            "encuesta de estructura de explotaciones (UE)"]}
        ).to_excel(x, sheet_name="Rotulos", index=False)
        for hoja in x.sheets.values():
            for col in hoja.columns:
                hoja.column_dimensions[col[0].column_letter].width = min(
                    60, max(10, max(len(str(c.value or "")) for c in col[:40]) * 0.9))
            hoja.freeze_panes = "B2"

    nuevas = variables.origen.isin(["descarga nueva", "calculada en la extracción"])
    md = ["# Matriz maestra de 30 KPI agroecológicos, regenerativos y de soberanía alimentaria", "",
          "Proyecto *Country Agroecological, Regenerative & Food Sovereignty Intelligence*. Archivo generado por "
          "`agroecologia/extraer_agroecologia.py` desde `matriz_agroecologia.py` (no editar a mano).", "",
          f"- {len(kpis)} KPI en {len(DIMENSIONES)} dimensiones; {(variables.origen == 'descarga nueva').sum()} "
          f"variables nuevas descargadas, {(variables.origen == 'calculada en la extracción').sum()} calculada en la "
          f"extracción, {variables.origen.str.startswith('ya en').sum()} que el proyecto ya tenía, "
          f"{variables.origen.str.startswith('otro paso').sum()} de otros pasos y "
          f"{variables.origen.str.startswith('calculada (vista').sum()} calculadas en la vista.",
          f"- Plano de las variables nuevas: {(variables[nuevas].plano == 'iure').sum()} de iure, "
          f"{(variables[nuevas].plano == 'facto').sum()} de facto, {(variables[nuevas].plano == 'mixto').sum()} mixtas.",
          "- Detalle por variable (código, filtro, plano, tipo, escala, países con dato, primer y último año): "
          "`variables_kpi.csv` y la hoja *Variables* de `matriz_maestra_30_kpi.xlsx`.",
          "- Cómo se actualiza: `python agroecologia/extraer_agroecologia.py` (desde `etl/`) baja los datos a "
          "`datos/pais_agro_*_anual.csv` (clave iso3 + anio) y reescribe esta matriz; después "
          "`paso3_dimensiones_nuevas.py` los suma al panel y `modelo_unificado/construir_master.py` a la base "
          "(tablas `hecho_pais_agro_*`, vista `v_pais_agroecologia`). La rutina mensual lo hace sola.",
          "", MARCO.strip(), "",
          "## Resumen de la matriz", "",
          "| KPI | Dimensión | Indicador | Variables (nuevas) | iure/facto/mixto | Temporalidad |",
          "|---|---|---|---|---|---|"]
    for _, r in kpis.iterrows():
        md.append(f"| {r.kpi} | {r.dimension} | {r.nombre} | {r.n_variables} ({r.n_nuevas}) | "
                  f"{r.n_iure}/{r.n_facto}/{r.n_mixto} | {r.temporalidad} |")
    md += ["", "## Fichas por KPI", ""]
    for _, r in kpis.iterrows():
        md += [f"### {r.kpi}. {r.nombre}", f"*{r.dimension}* · Escala: {r.escala}", "",
               f"- **A. Conceptualización.** {r.A_definicion}",
               f"- **B. Variables y métricas.** {r.B_metricas} Fórmula: {r.B_formula}",
               f"- **C. Interpretación.** Favorable: {r.C_favorable} Desfavorable: {r.C_desfavorable} "
               f"Referencias y modelos productivos: {r.C_referencias_y_modelos} Limitaciones: {r.C_limitaciones}",
               f"- **D. Gobernanza y política agroalimentaria.** {r.D_gobernanza}",
               f"- **E. Evolución.** {r.E_evolucion}",
               f"- **F. Fuentes.** {r.F_fuentes}",
               f"- **Variables en la base:** `{'`, `'.join(r.variables.split(', '))}`" if r.variables else
               "- **Variables en la base:** ninguna todavía",
               f"- **Vacíos de datos:** {r.vacios_de_datos}", ""]
    (carpeta / "MATRIZ_MAESTRA_30_KPI.md").write_text("\n".join(md), encoding="utf-8")
    print(f"   -> matriz: {len(kpis)} KPI, {len(variables)} filas de variables "
          f"(MATRIZ_MAESTRA_30_KPI.md, matriz_maestra_30_kpi.csv/.xlsx, variables_kpi.csv)")
