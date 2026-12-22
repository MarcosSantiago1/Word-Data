"""
PASO 3 DEL ETL: sumar al dataset país-año las seis dimensiones nuevas
(migración y remesas, emisiones y energía, capital social, constituciones,
gobernanza, deuda y riesgo, salud crónica y tecnología), la tasa de suicidio
estandarizada por edad de la OMS y los datos demográficos y de bienestar del
documento "demographics" (crecimiento, mortalidad de menores de 5, ingreso,
sindicatos, autos y celulares, farmacéuticos, conflictos armados, multimillonarios) y las
variables de los 30 KPI demográficos (demografia_poblacional/: estructura por edad, reproducción,
mortalidad, migración forzada, territorio, trayectorias vitales y registro civil).

No descarga nada: toma las tablas por país que dejan
fuentes_nuevas/extraer_dimensiones_nuevas.py,
suicidio_estandarizado/extraer_suicidio_estandarizado.py y
datos_demograficos/extraer_datos_demograficos.py, y las une al panel del paso 1
(datos_procesados/paises_anual.csv) con la misma clave: iso3 + anio.
Se conservan exactamente las filas del panel (217 países, 2000-2024).

Queda afuera el % de población indígena, que es por censo y no por año
(fuentes_nuevas/pais_poblacion_indigena.csv).

Cómo ejecutarlo (desde la carpeta etl/, después de los pasos 1 y 2):
    python fuentes_nuevas/extraer_dimensiones_nuevas.py   # baja los datos (si no se bajaron)
    python suicidio_estandarizado/extraer_suicidio_estandarizado.py
    python datos_demograficos/extraer_datos_demograficos.py
    python demografia_poblacional/extraer_demografia_poblacional.py
    python salud_epidemiologica/extraer_salud_epidemiologica.py   # 30 KPI epidemiológicos
    python estado_derecho/extraer_estado_derecho.py               # 30 KPI jurídicos
    python macroeconomia/extraer_macroeconomia.py                 # 30 KPI macroeconómicos
    python logistica_excom/extraer_logistica_excom.py             # 30 KPI logísticos y EXCOM
    python paso3_dimensiones_nuevas.py

Se puede volver a ejecutar las veces que quieras: antes de unir, borra las
columnas que él mismo agregó la vez anterior. El paso 1 reescribe el panel,
así que después de cada paso 1 hay que volver a correr los pasos 2 y 3.
"""

from pathlib import Path

import pandas as pd

CARPETA = Path(__file__).resolve().parent
ARCHIVO_PANEL = CARPETA / "datos_procesados" / "paises_anual.csv"

# Tablas país-año (rutas desde etl/), en el orden en que quedan sus columnas en el panel
TABLAS = [
    "fuentes_nuevas/pais_migracion_anual.csv",
    "fuentes_nuevas/pais_emisiones_energia_anual.csv",
    "fuentes_nuevas/pais_capital_social_anual.csv",
    "fuentes_nuevas/pais_diversidad_cultural_anual.csv",
    "fuentes_nuevas/pais_gobernanza_anual.csv",
    "fuentes_nuevas/pais_financiero_deuda_anual.csv",
    "fuentes_nuevas/pais_salud_cronica_anual.csv",
    "fuentes_nuevas/pais_tecnologia_anual.csv",
    # tasa estandarizada por edad (OMS); la del paso 1 es la cruda del Banco Mundial
    "suicidio_estandarizado/suicidio_estandarizado_pais_anual.csv",
    # documento "demographics" (diciembre 2026)
    "datos_demograficos/datos/pais_demografia_anual.csv",
    "datos_demograficos/datos/pais_ingreso_crecimiento_anual.csv",
    "datos_demograficos/datos/pais_sindicatos_anual.csv",
    "datos_demograficos/datos/pais_consumo_bienes_anual.csv",
    "datos_demograficos/datos/pais_farmacia_anual.csv",
    "datos_demograficos/datos/pais_conflictos_anual.csv",
    "datos_demograficos/datos/pais_multimillonarios_anual.csv",
]
# 30 KPI demográficos (demografia_poblacional/, diciembre 2026). Las proyecciones 2024-2050 no van al panel.
TABLAS_DEMOGRAFIA_POBLACIONAL = [
    "demografia_poblacional/datos/pais_demog_estructura_anual.csv",
    "demografia_poblacional/datos/pais_demog_fecundidad_familia_anual.csv",
    "demografia_poblacional/datos/pais_demog_mortalidad_anual.csv",
    "demografia_poblacional/datos/pais_demog_migracion_anual.csv",
    "demografia_poblacional/datos/pais_demog_territorio_anual.csv",
    "demografia_poblacional/datos/pais_demog_trayectorias_anual.csv",
    "demografia_poblacional/datos/pais_demog_registro_anual.csv",
]
TABLAS += TABLAS_DEMOGRAFIA_POBLACIONAL
# Conteos de demografia_poblacional/ (nombres exactos: "refugiados_acogidos_x1000" no es un conteo)
ENTEROS_DEMOGRAFIA_POBLACIONAL = {"stock_inmigrantes", "refugiados_acogidos", "refugiados_originarios",
                                  "desplazados_internos_conflicto", "nuevos_desplazamientos_conflicto",
                                  "nuevos_desplazamientos_desastres", "poblacion_rural", "emigrantes"}
# 30 KPI epidemiológicos (salud_epidemiologica/, diciembre 2026)
TABLAS_SALUD_EPI = [
    "salud_epidemiologica/datos/pais_epi_carga_mortalidad_anual.csv",
    "salud_epidemiologica/datos/pais_epi_salud_mental_anual.csv",
    "salud_epidemiologica/datos/pais_epi_sistema_salud_anual.csv",
    "salud_epidemiologica/datos/pais_epi_rsi_spar_anual.csv",
    "salud_epidemiologica/datos/pais_epi_inmunizacion_ram_anual.csv",
    "salud_epidemiologica/datos/pais_epi_determinantes_anual.csv",
    "salud_epidemiologica/datos/pais_epi_ambiente_one_health_anual.csv",
    "salud_epidemiologica/datos/pais_epi_informacion_gobernanza_anual.csv",
]
TABLAS += TABLAS_SALUD_EPI
# 30 KPI jurídicos y de Estado de derecho (estado_derecho/, diciembre 2026)
TABLAS_ESTADO_DERECHO = [
    "estado_derecho/datos/pais_jur_constitucional_normativo_anual.csv",
    "estado_derecho/datos/pais_jur_judicial_procesal_anual.csv",
    "estado_derecho/datos/pais_jur_civil_patrimonial_anual.csv",
    "estado_derecho/datos/pais_jur_administrativo_integridad_anual.csv",
    "estado_derecho/datos/pais_jur_penal_garantias_anual.csv",
    "estado_derecho/datos/pais_jur_derechos_humanos_anual.csv",
    "estado_derecho/datos/pais_jur_digital_internacional_anual.csv",
]
TABLAS += TABLAS_ESTADO_DERECHO
# 30 KPI macroeconómicos (macroeconomia/, diciembre 2026). Las proyecciones del FMI no van al panel.
TABLAS_MACRO = [
    "macroeconomia/datos/pais_macro_actividad_anual.csv",
    "macroeconomia/datos/pais_macro_monetario_financiero_anual.csv",
    "macroeconomia/datos/pais_macro_fiscal_anual.csv",
    "macroeconomia/datos/pais_macro_externo_anual.csv",
    "macroeconomia/datos/pais_macro_laboral_social_anual.csv",
    "macroeconomia/datos/pais_macro_institucional_riesgo_anual.csv",
]
TABLAS += TABLAS_MACRO
# 30 KPI logísticos, aduaneros y multimodales (logistica_excom/, diciembre 2026)
TABLAS_LOGISTICA = [
    "logistica_excom/datos/pais_logi_lpi_anual.csv",
    "logistica_excom/datos/pais_logi_aduanas_anual.csv",
    "logistica_excom/datos/pais_logi_maritimo_anual.csv",
    "logistica_excom/datos/pais_logi_aereo_anual.csv",
    "logistica_excom/datos/pais_logi_terrestre_anual.csv",
    "logistica_excom/datos/pais_logi_seguridad_anual.csv",
    "logistica_excom/datos/pais_logi_sostenibilidad_anual.csv",
]
TABLAS += TABLAS_LOGISTICA
# 30 KPI urbanos y territoriales (desarrollo_urbano/extraer_desarrollo_urbano.py; el GHSL trae épocas 1975-2025,
# al panel solo entran los años que ya tiene)
TABLAS_URBANO = [
    "desarrollo_urbano/datos/pais_urb_normativa_permisos_anual.csv",
    "desarrollo_urbano/datos/pais_urb_servicios_infraestructura_anual.csv",
    "desarrollo_urbano/datos/pais_urb_ods11_habitat_anual.csv",
    "desarrollo_urbano/datos/pais_urb_habitabilidad_europa_anual.csv",
    "desarrollo_urbano/datos/pais_urb_forma_urbana_ghsl_anual.csv",
]
TABLAS += TABLAS_URBANO
# 30 KPI agroecológicos y de soberanía alimentaria (agroecologia/extraer_agroecologia.py, diciembre 2026)
TABLAS_AGRO = [
    "agroecologia/datos/pais_agro_suelo_tierra_anual.csv",
    "agroecologia/datos/pais_agro_agrobiodiversidad_anual.csv",
    "agroecologia/datos/pais_agro_insumos_nutrientes_anual.csv",
    "agroecologia/datos/pais_agro_agua_anual.csv",
    "agroecologia/datos/pais_agro_alimentacion_anual.csv",
    "agroecologia/datos/pais_agro_rural_conocimiento_anual.csv",
    "agroecologia/datos/pais_agro_clima_territorio_anual.csv",
]
TABLAS += TABLAS_AGRO
# 30 KPI industriales y manufactureros (industria_manufactura/extraer_industria.py, diciembre 2026)
TABLAS_INDUSTRIA = [
    "industria_manufactura/datos/pais_ind_estructura_anual.csv",
    "industria_manufactura/datos/pais_ind_cadenas_valor_anual.csv",
    "industria_manufactura/datos/pais_ind_insumos_tecnologia_anual.csv",
    "industria_manufactura/datos/pais_ind_capacidad_planta_anual.csv",
    "industria_manufactura/datos/pais_ind_energia_ambiente_anual.csv",
    "industria_manufactura/datos/pais_ind_innovacion_anual.csv",
    "industria_manufactura/datos/pais_ind_tejido_capital_humano_anual.csv",
]
TABLAS += TABLAS_INDUSTRIA
# 30 KPI del sistema educativo (educacion_sistema/extraer_educacion_sistema.py, diciembre 2026)
TABLAS_EDUCACION_SISTEMA = [
    "educacion_sistema/datos/pais_edu_aprendizajes_anual.csv",
    "educacion_sistema/datos/pais_edu_trayectorias_anual.csv",
    "educacion_sistema/datos/pais_edu_equidad_anual.csv",
    "educacion_sistema/datos/pais_edu_docencia_anual.csv",
    "educacion_sistema/datos/pais_edu_infraestructura_anual.csv",
    "educacion_sistema/datos/pais_edu_pertinencia_gobernanza_anual.csv",
]
TABLAS += TABLAS_EDUCACION_SISTEMA
# Conteos de educacion_sistema/ (ataques contra la educación, evaluaciones nacionales aplicadas 1/0)
ENTEROS_DEMOGRAFIA_POBLACIONAL |= {"ataques_contra_educacion", "evaluacion_nacional_grado_2_3_lectura",
                                   "evaluacion_nacional_fin_primaria_lectura",
                                   "evaluacion_nacional_fin_primaria_matematica",
                                   "evaluacion_nacional_fin_secundaria_baja_lectura",
                                   "evaluacion_nacional_fin_secundaria_baja_matematica"}
# Conteos y ranking de industria_manufactura/
ENTEROS_DEMOGRAFIA_POBLACIONAL |= {"restricciones_export_materias_primas_criticas_n", "disenos_industriales_residentes",
                                   "disenos_industriales_no_residentes", "familias_patentes_triadicas",
                                   "complejidad_economica_ranking_oec"}
# Conteos de desarrollo_urbano/ (centros urbanos GHSL y su población)
ENTEROS_DEMOGRAFIA_POBLACIONAL |= {"n_centros_urbanos", "poblacion_centros_urbanos"}
# Conteos de salud_epidemiologica/ que no empiezan con un prefijo de ENTEROS
ENTEROS_DEMOGRAFIA_POBLACIONAL |= {"casos_sarampion_notificados", "tecnicos_laboratorio",
                                   "trabajadores_salud_ambiental_ocupacional"}
# Conteos de estado_derecho/ (años, eventos, actores, patentes)
ENTEROS_DEMOGRAFIA_POBLACIONAL |= {"edad_constitucion_anios", "enmiendas_constitucionales_10a",
                                   "reemplazos_constitucionales_30a", "patentes_residentes", "patentes_no_residentes",
                                   "victimas_trata_detectadas", "n_legitimados_inconstitucionalidad",
                                   "n_actores_aprueban_emergencia", "n_actores_nominacion_corte_suprema",
                                   "n_actores_aprobacion_corte_suprema", "n_grupos_protegidos_constitucion",
                                   "n_tratados_ddhh_ratificados", "n_tratados_ddhh_nucleo_ratificados",
                                   "n_casos_ciadi_demandado", "n_casos_ciadi_demandado_10a"}
# Conteos de logistica_excom/ (puestos, documentos, TEU, nodos, flota, despegues, huelgas)
ENTEROS_DEMOGRAFIA_POBLACIONAL |= {"lpi_general_puesto", "db_documentos_export_n", "db_documentos_import_n",
                                   "trafico_contenedores_teu", "itf_contenedores_maritimos_teu",
                                   "itf_contenedores_ferroviarios_teu", "puertos_total", "puertos_grandes_medianos",
                                   "puertos_terminal_petrolera", "flota_mercante_buques",
                                   "flota_mercante_portacontenedores", "despegues_aerolineas_registradas",
                                   "aeropuertos_n", "helipuertos_n", "huelgas_transporte_cantidad",
                                   "huelgas_transporte_dias_no_trabajados"}
# Conteos y 0/1: enteros aunque falten datos
ENTEROS = ("es_", "saldo_", "personas_", "muertes_", "veto_", "avad_total", "spread_embi_meses", "n_conflictos_",
           "n_violencia_", "multimillonarios_", "importaciones_autos_unidades", "importaciones_celulares_unidades",
           "farmaceuticos_total")


def columnas_nuevas():
    return [c for t in TABLAS for c in pd.read_csv(CARPETA / t, nrows=0).columns if c not in ("iso3", "anio")]


def main():
    faltan = [t for t in TABLAS if not (CARPETA / t).exists()]
    assert not faltan, f"Faltan {faltan}: correr antes el script que arma cada una"
    nuevas = columnas_nuevas()

    panel = pd.read_csv(ARCHIVO_PANEL)
    panel["poblacion"] = panel["poblacion"].astype("Int64")
    for c in ("felicidad_ranking",):
        if c in panel:
            panel[c] = panel[c].astype("Int64")
    panel = panel.drop(columns=[c for c in nuevas if c in panel.columns])
    filas = len(panel)
    print(f"Panel de los pasos 1 y 2: {filas} filas, {panel.shape[1]} columnas")

    for t in TABLAS:
        d = pd.read_csv(CARPETA / t)
        assert not d.duplicated(["iso3", "anio"]).any(), t
        # LEFT JOIN: conservamos exactamente las filas del panel
        panel = panel.merge(d, on=["iso3", "anio"], how="left")
        print(f"   + {Path(t).name}: {d.shape[1] - 2} columnas")
    assert len(panel) == filas
    for c in nuevas:
        if c.startswith(ENTEROS) or c in ENTEROS_DEMOGRAFIA_POBLACIONAL:
            panel[c] = panel[c].round().astype("Int64")

    panel.to_csv(ARCHIVO_PANEL, index=False)
    print(f"\nListo: {len(panel)} filas x {panel.shape[1]} columnas -> {ARCHIVO_PANEL}")
    print("\nPaíses con al menos un dato, por variable nueva:")
    print(panel.groupby("iso3")[nuevas].count().gt(0).sum().to_string())


if __name__ == "__main__":
    main()
