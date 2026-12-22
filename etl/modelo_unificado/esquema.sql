-- Generado por construir_master.py

CREATE TABLE dim_region_geografica (       -- jerarquía M49 de la ONU: continente > subregión > región intermedia
    region_geografica_id INTEGER PRIMARY KEY,   -- código M49 (19 = América, 419 = América Latina y el Caribe...)
    nombre_es            TEXT NOT NULL,
    nombre_en            TEXT NOT NULL,
    nivel                INTEGER NOT NULL CHECK (nivel IN (1, 2, 3)),
    region_padre_id      INTEGER REFERENCES dim_region_geografica(region_geografica_id)
);

CREATE TABLE dim_region_bm (               -- regiones del Banco Mundial
    region_bm_codigo TEXT PRIMARY KEY,     -- LCN, ECS, ...
    nombre_en        TEXT NOT NULL,
    nombre_es        TEXT NOT NULL
);

CREATE TABLE dim_nivel_ingreso (           -- clasificación vigente del Banco Mundial
    nivel_ingreso_codigo TEXT PRIMARY KEY, -- LIC, LMC, UMC, HIC
    nombre_en            TEXT NOT NULL,
    nombre_es            TEXT NOT NULL,
    orden                INTEGER NOT NULL UNIQUE
);

CREATE TABLE dim_pais (
    pais_id               INTEGER PRIMARY KEY,   -- = ISO 3166-1 numérico (901 Kosovo, 902 Islas del Canal)
    iso3                  TEXT NOT NULL UNIQUE CHECK (length(iso3) = 3),
    iso2                  TEXT NOT NULL UNIQUE CHECK (length(iso2) = 2),
    iso_numerico          TEXT UNIQUE,           -- '032'; NULL si no es ISO
    codigo_banco_mundial  TEXT UNIQUE,           -- NULL si el BM no publica datos del territorio
    nombre_es             TEXT NOT NULL,
    nombre_en             TEXT NOT NULL,
    nombre_oficial_en     TEXT NOT NULL,
    nombre_es_banco_mundial TEXT,
    region_geografica_id  INTEGER REFERENCES dim_region_geografica(region_geografica_id),
    region_bm_codigo      TEXT REFERENCES dim_region_bm(region_bm_codigo),
    nivel_ingreso_codigo  TEXT REFERENCES dim_nivel_ingreso(nivel_ingreso_codigo),
    capital               TEXT,
    latitud_capital       REAL,
    longitud_capital      REAL,
    tipo_entidad          TEXT NOT NULL,
    es_miembro_onu        INTEGER NOT NULL CHECK (es_miembro_onu IN (0, 1)),
    pais_soberano_id      INTEGER REFERENCES dim_pais(pais_id),
    en_panel_bm           INTEGER NOT NULL CHECK (en_panel_bm IN (0, 1))
);

CREATE TABLE dim_region_subnacional (      -- agrupaciones de provincias (regiones EPH del INDEC)
    region_subnacional_id INTEGER PRIMARY KEY,   -- código de región de la EPH
    pais_id               INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    sistema               TEXT NOT NULL,
    nombre                TEXT NOT NULL,
    UNIQUE (pais_id, sistema, nombre)
);

CREATE TABLE dim_subdivision (             -- provincias, estados, regiones... (ISO 3166-2)
    subdivision_id        INTEGER PRIMARY KEY,
    pais_id               INTEGER NOT NULL REFERENCES dim_pais(pais_id),     -- relación 1:N
    codigo                TEXT NOT NULL UNIQUE,  -- 'AR-B' (ISO 3166-2)
    nombre                TEXT NOT NULL,         -- nombre corto, el mismo que usan las tablas del proyecto
    nombre_iso            TEXT,                  -- nombre oficial ISO, en el idioma local
    nombre_es             TEXT,                  -- etiqueta de Wikidata en español
    nombre_en             TEXT,
    tipo_iso              TEXT,
    tipo_es               TEXT,
    nivel                 INTEGER NOT NULL CHECK (nivel >= 1),          -- hoy solo primer nivel
    subdivision_padre_id  INTEGER REFERENCES dim_subdivision(subdivision_id),
    region_subnacional_id INTEGER REFERENCES dim_region_subnacional(region_subnacional_id),
    latitud               REAL,
    longitud              REAL,
    wikidata_id           TEXT,
    es_iso_3166_2         INTEGER NOT NULL CHECK (es_iso_3166_2 IN (0, 1)),
    pais_equivalente_id   INTEGER REFERENCES dim_pais(pais_id)  -- US-PR -> PRI: no sumar dos veces
);

CREATE TABLE pais_equivalencia (           -- cómo llama cada fuente a cada país
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    sistema TEXT NOT NULL,
    tipo    TEXT NOT NULL CHECK (tipo IN ('codigo', 'nombre')),
    valor   TEXT NOT NULL,
    PRIMARY KEY (sistema, valor)
);

CREATE TABLE subdivision_equivalencia (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    sistema        TEXT NOT NULL,
    tipo           TEXT NOT NULL CHECK (tipo IN ('codigo', 'nombre')),
    valor          TEXT NOT NULL,
    PRIMARY KEY (sistema, valor)
);

CREATE TABLE rel_reclamo_territorial (
    pais_id                    INTEGER NOT NULL REFERENCES dim_pais(pais_id),      -- territorio
    pais_reclamante_id         INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    subdivision_reclamante_id  INTEGER REFERENCES dim_subdivision(subdivision_id),
    descripcion                TEXT NOT NULL,
    PRIMARY KEY (pais_id, pais_reclamante_id)
);

CREATE TABLE dim_organizacion (
    organizacion_codigo TEXT PRIMARY KEY,  -- 'MERCOSUR', 'OTAN', ...
    nombre              TEXT NOT NULL,
    tipo                TEXT NOT NULL
);

CREATE TABLE dim_acuerdo_comercial (
    acuerdo_id     INTEGER PRIMARY KEY,    -- número DESTA
    nombre         TEXT NOT NULL,
    tipo           TEXT,
    region_acuerdo TEXT,
    listado_omc    INTEGER
);

CREATE TABLE dim_rama_cepal (
    rama_nro     INTEGER PRIMARY KEY,
    rama         TEXT NOT NULL,
    grupo_sector TEXT NOT NULL
);

CREATE TABLE ref_catalogo_tabla (
    tabla        TEXT PRIMARY KEY,
    tipo         TEXT NOT NULL,
    grano        TEXT NOT NULL,
    fuente       TEXT,
    archivo_origen TEXT,
    filas        INTEGER,
    anio_min     INTEGER,
    anio_max     INTEGER
);

CREATE TABLE ref_diccionario_columna (
    tabla    TEXT NOT NULL REFERENCES ref_catalogo_tabla(tabla),
    columna  TEXT NOT NULL,
    tipo_sql TEXT NOT NULL,
    unidad   TEXT,
    pct_nulos REAL,
    PRIMARY KEY (tabla, columna)
);

CREATE TABLE hecho_pais_anual (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    poblacion INTEGER,
    pib_pc_ppp REAL,
    esperanza_vida REAL,
    mortalidad_infantil REAL,
    camas_hospital_x1000 REAL,
    medicos_x1000 REAL,
    suicidio_total_x100k REAL,
    suicidio_hombres_x100k REAL,
    suicidio_mujeres_x100k REAL,
    gasto_salud_pct_pib REAL,
    gasto_salud_pct_gasto_pub REAL,
    gasto_educacion_pct_pib REAL,
    tipo_cambio_lcu_por_usd REAL,
    ppa_lcu_por_usd_intl REAL,
    gini REAL,
    ingreso_decil1_pct REAL,
    ingreso_quintil1_pct REAL,
    ingreso_quintil2_pct REAL,
    ingreso_quintil3_pct REAL,
    ingreso_quintil4_pct REAL,
    ingreso_quintil5_pct REAL,
    ingreso_decil10_pct REAL,
    lorenz_acum_10 REAL,
    lorenz_acum_20 REAL,
    lorenz_acum_40 REAL,
    lorenz_acum_60 REAL,
    lorenz_acum_80 REAL,
    lorenz_acum_90 REAL,
    gini_aprox_desde_lorenz REAL,
    ratio_quintil5_quintil1 REAL,
    ratio_palma REAL,
    dieta_saludable_lcu_dia REAL,
    dieta_saludable_ppa_dia REAL,
    pct_no_puede_pagar_dieta_saludable REAL,
    dieta_saludable_usd_mes REAL,
    dieta_saludable_lcu_mes REAL,
    salario_promedio_mensual_lcu REAL,
    salario_promedio_mensual_usd REAL,
    salario_promedio_mensual_ppa REAL,
    felicidad REAL,
    felicidad_ranking REAL,
    momentum_onu REAL,
    tasa_neta_reproduccion_onu REAL,
    emigrantes REAL,
    emigrantes_pct_poblacion REAL,
    razon_emigrantes_inmigrantes REAL,
    edad_emancipacion_anios REAL,
    edad_emancipacion_hombres_anios REAL,
    edad_emancipacion_mujeres_anios REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE rel_pais_organizacion (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    organizacion_codigo TEXT NOT NULL REFERENCES dim_organizacion(organizacion_codigo),
    estado TEXT,
    anio_ingreso INTEGER NOT NULL,
    anio_salida INTEGER,
    fuente TEXT,
    nota TEXT,
    PRIMARY KEY (pais_id, organizacion_codigo, anio_ingreso)
);

CREATE TABLE rel_pais_acuerdo_comercial (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    acuerdo_id INTEGER NOT NULL REFERENCES dim_acuerdo_comercial(acuerdo_id),
    via TEXT,
    anio_firma INTEGER,
    anio_entrada_vigor INTEGER,
    anio_salida INTEGER,
    PRIMARY KEY (pais_id, acuerdo_id)
);

CREATE TABLE rel_alianza_militar_anual (
    pais_a_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    pais_b_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    defensa INTEGER,
    ofensiva INTEGER,
    neutralidad INTEGER,
    no_agresion INTEGER,
    consulta INTEGER,
    PRIMARY KEY (pais_a_id, pais_b_id, anio),
    CHECK (pais_a_id <> pais_b_id)
);

CREATE TABLE hecho_pais_relaciones_anual (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    n_igos_cow_total INTEGER,
    n_acuerdos_comerciales_en_vigor INTEGER,
    n_aliados_defensa INTEGER,
    n_aliados_cualquier_pacto INTEGER,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_perfil_factbook (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    codigo_gec TEXT NOT NULL,
    fecha_snapshot TEXT,
    superficie_total_km2 REAL,
    superficie_tierra_km2 REAL,
    superficie_agua_km2 REAL,
    costa_km REAL,
    fronteras_terrestres_km REAL,
    n_paises_limitrofes INTEGER,
    punto_mas_alto TEXT,
    elevacion_maxima_m REAL,
    elevacion_minima_m REAL,
    elevacion_media_m REAL,
    clima TEXT,
    terreno TEXT,
    recursos_naturales TEXT,
    tipo_gobierno TEXT,
    sistema_legal TEXT,
    independencia TEXT,
    anio_independencia INTEGER,
    sufragio TEXT,
    edad_minima_voto INTEGER,
    es_voto_obligatorio INTEGER,
    servicio_militar TEXT,
    exportaciones_productos TEXT,
    importaciones_productos TEXT,
    PRIMARY KEY (pais_id, codigo_gec)
);

CREATE TABLE rel_pais_frontera (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    codigo_gec TEXT NOT NULL,
    vecino_pais_id INTEGER REFERENCES dim_pais(pais_id),
    vecino_codigo_gec TEXT,
    vecino_nombre_factbook TEXT NOT NULL,
    frontera_km REAL,
    nota TEXT,
    PRIMARY KEY (pais_id, codigo_gec, vecino_nombre_factbook)
);

CREATE TABLE rel_pais_composicion (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    codigo_gec TEXT NOT NULL,
    dimension TEXT NOT NULL,
    orden INTEGER NOT NULL,
    grupo TEXT,
    poblacion_pct REAL,
    es_cota_superior INTEGER,
    es_oficial INTEGER,
    detalle TEXT,
    anio_estimacion INTEGER,
    PRIMARY KEY (pais_id, codigo_gec, dimension, orden)
);

CREATE TABLE rel_pais_socio_comercial (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    codigo_gec TEXT NOT NULL,
    flujo TEXT NOT NULL,
    rango INTEGER NOT NULL,
    socio_nombre_factbook TEXT,
    socio_pais_id INTEGER REFERENCES dim_pais(pais_id),
    participacion_pct REAL,
    anio INTEGER,
    PRIMARY KEY (pais_id, codigo_gec, flujo, rango)
);

CREATE TABLE hecho_pais_migracion_anual (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    saldo_migratorio_neto INTEGER,
    stock_migrantes_pct_poblacion REAL,
    remesas_recibidas_usd REAL,
    remesas_recibidas_pct_pib REAL,
    remesas_enviadas_usd REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_emisiones (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    emisiones_gei_per_capita_tco2e REAL,
    emisiones_gei_total_mtco2e REAL,
    emisiones_co2_per_capita_tco2e REAL,
    energia_renovable_pct_consumo_final REAL,
    electricidad_renovable_pct REAL,
    electricidad_hidro_pct REAL,
    electricidad_solar_eolica_pct REAL,
    personas_afectadas_desastres_climaticos INTEGER,
    muertes_desastres_climaticos INTEGER,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_capital_social (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    confianza_interpersonal_pct REAL,
    desconfianza_poder_judicial_pct REAL,
    desconfianza_partidos_congreso_pct REAL,
    confianza_policia_pct REAL,
    confianza_interpersonal_wvs_pct REAL,
    indice_sociedad_civil_0_1 REAL,
    sociedad_civil_participacion_vdem REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_diversidad_cultural (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    es_proteccion_lenguas_constitucion INTEGER,
    es_derechos_indigenas_constitucion INTEGER,
    es_derechos_culturales_constitucion INTEGER,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_poblacion_indigena (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    decada_censal INTEGER NOT NULL,
    poblacion_indigena_pct REAL,
    PRIMARY KEY (pais_id, decada_censal)
);

CREATE TABLE hecho_pais_institucional_gobernanza (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    indice_control_corrupcion REAL,
    indice_control_corrupcion_0_100 REAL,
    indice_estado_derecho REAL,
    indice_estado_derecho_0_100 REAL,
    estabilidad_politica_ausencia_violencia REAL,
    efectividad_gobierno REAL,
    calidad_regulatoria REAL,
    voz_rendicion_cuentas REAL,
    veto_players_count INTEGER,
    indice_democracia_electoral_0_1 REAL,
    indice_democracia_liberal_0_1 REAL,
    indice_estado_derecho_vdem_0_1 REAL,
    indice_corrupcion_politica_vdem_0_1 REAL,
    restricciones_judiciales_ejecutivo_0_1 REAL,
    restricciones_legislativas_ejecutivo_0_1 REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_financiero_deuda (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    pib_usd REAL,
    deuda_externa_ids_usd REAL,
    deuda_externa_pct_ingreso_nacional REAL,
    deuda_externa_corto_plazo_pct REAL,
    servicio_deuda_pct_exportaciones REAL,
    servicio_deuda_pct_ingreso_nacional REAL,
    deuda_gobierno_central_pct_pib REAL,
    intereses_pct_ingresos_fiscales REAL,
    reservas_internacionales_usd REAL,
    reservas_internacionales_meses_importacion REAL,
    deuda_externa_usd REAL,
    prestamos_comprometidos_usd REAL,
    prestamos_comprometidos_multilaterales_usd REAL,
    prestamos_comprometidos_bilaterales_usd REAL,
    prestamos_comprometidos_privados_usd REAL,
    desembolsos_deuda_publica_usd REAL,
    servicio_deuda_publica_usd REAL,
    credito_fmi_usd REAL,
    spread_embi_pb REAL,
    spread_embi_meses INTEGER,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_salud_cronica (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    diabetes_prevalencia_pct REAL,
    mortalidad_ent_30_70_pct REAL,
    muertes_ent_pct INTEGER,
    hipertension_prevalencia_pct REAL,
    obesidad_adultos_pct REAL,
    avad_total INTEGER,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_tecnologia (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    banda_ancha_fija_x100 REAL,
    usuarios_internet_pct REAL,
    gasto_en_i_d_pct_pib REAL,
    hogares_con_conectividad_pct REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_educacion (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    alfabetizacion_adultos_pct REAL,
    alfabetizacion_adultos_mujeres_pct REAL,
    alfabetizacion_adultos_hombres_pct REAL,
    alfabetizacion_jovenes_15_24_pct REAL,
    nivel_alcanzado_primaria_pct REAL,
    nivel_alcanzado_secundaria_baja_pct REAL,
    nivel_alcanzado_secundaria_alta_pct REAL,
    nivel_alcanzado_postsecundaria_pct REAL,
    nivel_alcanzado_terciaria_ciclo_corto_pct REAL,
    nivel_alcanzado_licenciatura_pct REAL,
    nivel_alcanzado_maestria_pct REAL,
    nivel_alcanzado_doctorado_pct REAL,
    escolaridad_promedio_25mas_anios REAL,
    escolaridad_esperada_anios REAL,
    escolaridad_ajustada_aprendizaje_anios REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_digital_ocio (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    usa_redes_sociales_16_74_pct REAL,
    usa_redes_sociales_16_24_pct REAL,
    compro_online_videojuegos_software_16_74_pct REAL,
    compro_online_videojuegos_software_16_24_pct REAL,
    compro_online_algo_16_74_pct REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_empleo_sectorial (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    empleo_total_modelado_miles_personas REAL,
    empleo_construccion_modelado_miles_personas REAL,
    empleo_total_encuesta_miles_personas REAL,
    empleo_artes_espectaculos_miles_personas REAL,
    empleo_bibliotecas_museos_patrimonio_miles_personas REAL,
    empleo_juegos_azar_apuestas_miles_personas REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_gasto_cultura (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    gasto_recreacion_cultura_religion_pct_pib REAL,
    gasto_recreacion_cultura_religion_pct_gasto_publico REAL,
    gasto_servicios_culturales_pct_pib REAL,
    gasto_servicios_culturales_pct_gasto_publico REAL,
    gasto_recreacion_cultura_religion_gob_central_pct_pib REAL,
    gasto_servicios_culturales_gob_central_pct_pib REAL,
    gasto_recreacion_cultura_religion_usd_ppa_millones REAL,
    fuente_gobierno_general TEXT,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_deporte_olimpico (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    juegos_olimpicos TEXT,
    atletas_participantes INTEGER,
    atletas_mujeres INTEGER,
    medallas_oro INTEGER,
    medallas_plata INTEGER,
    medallas_bronce INTEGER,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_consolas_comercio (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    importaciones_consolas_usd REAL,
    exportaciones_consolas_usd REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_metro (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    metro_km REAL,
    metro_sistemas INTEGER,
    metro_m INTEGER,
    metro_km_por_millon_hab REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_demografia (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    crecimiento_poblacion_pct REAL,
    natalidad_x1000 REAL,
    mortalidad_general_x1000 REAL,
    fecundidad_hijos_por_mujer REAL,
    esperanza_vida_hombres_anios REAL,
    esperanza_vida_mujeres_anios REAL,
    supervivencia_hasta_65_hombres_pct REAL,
    supervivencia_hasta_65_mujeres_pct REAL,
    mortalidad_menores_5_por_1000_nacidos REAL,
    mortalidad_neonatal_por_1000_nacidos REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_ingreso_crecimiento (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    crecimiento_pib_pct REAL,
    crecimiento_pib_pc_pct REAL,
    ingreso_nacional_pc_atlas_usd REAL,
    ingreso_nacional_pc_ppa REAL,
    consumo_hogares_pc_usd_constantes_2015 REAL,
    ingreso_medio_encuesta_ppa_dia REAL,
    ingreso_mediano_encuesta_ppa_dia REAL,
    encuesta_mide TEXT,
    encuesta_cobertura TEXT,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_sindicatos (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    afiliacion_sindical_pct REAL,
    cobertura_negociacion_colectiva_pct REAL,
    incumplimiento_libertad_sindical_0_10 REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_consumo_bienes (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    suscripciones_celular_x100_hab REAL,
    importaciones_autos_usd REAL,
    importaciones_autos_unidades INTEGER,
    importaciones_celulares_usd REAL,
    importaciones_celulares_unidades INTEGER,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_farmacia (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    farmaceuticos_cada_10000_hab REAL,
    farmaceuticos_total INTEGER,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_conflictos (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    n_conflictos_interestatales INTEGER,
    n_conflictos_intraestatales INTEGER,
    n_conflictos_extrasistemicos INTEGER,
    n_conflictos_no_estatales INTEGER,
    n_violencia_unilateral INTEGER,
    muertes_conflictos_armados INTEGER,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_multimillonarios (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    multimillonarios_forbes INTEGER,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_demog_estructura (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    pob_0_14_pct REAL,
    pob_15_64_pct REAL,
    pob_65_mas_pct REAL,
    pob_80_mas_pct REAL,
    edad_mediana_anios REAL,
    indice_envejecimiento REAL,
    dependencia_total_pct REAL,
    dependencia_jovenes_pct REAL,
    dependencia_mayores_pct REAL,
    razon_soporte_potencial REAL,
    es_ventana_demografica INTEGER,
    cambio_proporcion_edad_activa_pct REAL,
    momentum_keyfitz REAL,
    indice_renovacion_activa REAL,
    poblacion_mujeres_pct REAL,
    razon_masculinidad_total REAL,
    razon_masculinidad_0_14 REAL,
    razon_masculinidad_15_49 REAL,
    razon_masculinidad_65_mas REAL,
    razon_sexos_nacimiento REAL,
    razon_sexos_20 REAL,
    razon_sexos_40 REAL,
    razon_sexos_60 REAL,
    razon_sexos_80 REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_demog_fecundidad_familia (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    edad_media_maternidad_anios REAL,
    fecundidad_adolescente_x1000 REAL,
    tasa_bruta_reproduccion REAL,
    tasa_neta_reproduccion REAL,
    fecundidad_deseada_hijos_por_mujer REAL,
    brecha_fecundidad_observada_menos_deseada REAL,
    edad_media_primer_matrimonio_mujeres_anios REAL,
    edad_media_primer_matrimonio_hombres_anios REAL,
    mujeres_15_19_unidas_pct REAL,
    mujeres_25_29_unidas_pct REAL,
    mujeres_45_49_unidas_pct REAL,
    mujeres_unidas_antes_18_pct REAL,
    mujeres_unidas_antes_15_pct REAL,
    tasa_nupcialidad_x1000 REAL,
    nacimientos_fuera_matrimonio_pct REAL,
    hogares_unipersonales_pct REAL,
    hogares_pareja_sola_pct REAL,
    hogares_pareja_con_hijos_pct REAL,
    hogares_monoparentales_pct REAL,
    hogares_familia_extendida_pct REAL,
    hogares_no_familiares_pct REAL,
    ninos_con_un_solo_progenitor_pct REAL,
    anticoncepcion_cualquier_metodo_pct REAL,
    anticoncepcion_moderna_pct REAL,
    demanda_planificacion_satisfecha_pct REAL,
    necesidad_insatisfecha_anticoncepcion_pct REAL,
    mujeres_deciden_salud_reproductiva_pct REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_demog_mortalidad (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    mortalidad_infantil_hombres_x1000 REAL,
    mortalidad_infantil_mujeres_x1000 REAL,
    mortalidad_menores_5_hombres_x1000 REAL,
    mortalidad_menores_5_mujeres_x1000 REAL,
    razon_sobremortalidad_masculina_menores_5 REAL,
    mortalidad_adulta_15_60_hombres_x1000 REAL,
    mortalidad_adulta_15_60_mujeres_x1000 REAL,
    razon_sobremortalidad_masculina_15_60 REAL,
    esperanza_vida_65_anios REAL,
    esperanza_vida_65_hombres_anios REAL,
    esperanza_vida_65_mujeres_anios REAL,
    brecha_esperanza_vida_65_mujeres_menos_hombres_anios REAL,
    esperanza_vida_80_anios REAL,
    esperanza_vida_80_hombres_anios REAL,
    esperanza_vida_80_mujeres_anios REAL,
    edad_mediana_muerte_anios REAL,
    rango_intercuartil_edad_muerte_anios REAL,
    dispersion_edad_muerte_anios REAL,
    entropia_keyfitz REAL,
    entropia_keyfitz_hombres REAL,
    entropia_keyfitz_mujeres REAL,
    gini_duracion_vida_hombres REAL,
    gini_duracion_vida_mujeres REAL,
    edad_modal_muerte_hombres_anios REAL,
    edad_modal_muerte_mujeres_anios REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_demog_migracion (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    stock_inmigrantes INTEGER,
    refugiados_acogidos INTEGER,
    refugiados_acogidos_x1000 REAL,
    refugiados_originarios INTEGER,
    refugiados_originarios_x1000 REAL,
    desplazados_internos_conflicto INTEGER,
    desplazados_internos_conflicto_x1000 REAL,
    nuevos_desplazamientos_conflicto INTEGER,
    nuevos_desplazamientos_desastres INTEGER,
    volatilidad_migratoria_10a REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_demog_territorio (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    poblacion_urbana_pct REAL,
    poblacion_urbana_degurba_pct REAL,
    crecimiento_urbano_pct REAL,
    primacia_ciudad_mayor_pct_urbana REAL,
    primacia_ciudad_mayor_degurba_pct_urbana REAL,
    poblacion_aglomeraciones_1m_pct REAL,
    densidad_hab_km2 REAL,
    poblacion_urbana_en_tugurios_pct REAL,
    poblacion_rural INTEGER,
    crecimiento_rural_pct REAL,
    cambio_poblacion_rural_10a_pct REAL,
    es_despoblamiento_rural INTEGER,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_demog_trayectorias (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    ninis_15_24_pct REAL,
    ninis_15_24_hombres_pct REAL,
    ninis_15_24_mujeres_pct REAL,
    desempleo_15_24_pct REAL,
    actividad_15_24_pct REAL,
    actividad_55_64_pct REAL,
    actividad_65_mas_pct REAL,
    anios_vida_activa_despues_65 REAL,
    anios_retiro_esperados_despues_65 REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_demog_registro (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    nacimientos_registrados_pct REAL,
    nacimientos_registrados_urbano_pct REAL,
    nacimientos_registrados_rural_pct REAL,
    brecha_registro_nacimientos_urbano_rural_pp REAL,
    defunciones_registradas_pct REAL,
    es_censo_reciente INTEGER,
    spi_censo_poblacion_disponible_0_1 REAL,
    spi_registro_civil_crvs_0_1 REAL,
    spi_encuesta_salud_demografia_0_1 REAL,
    spi_indice_censos_0_1 REAL,
    spi_pilar_fuentes_datos_0_100 REAL,
    spi_datos_geoespaciales_nivel1_0_1 REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_demog_proyecciones (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    poblacion_proyectada INTEGER,
    edad_mediana_proyectada_anios REAL,
    fecundidad_proyectada_hijos_por_mujer REAL,
    dependencia_total_proyectada_pct REAL,
    poblacion_0_14_proyectada INTEGER,
    poblacion_15_64_proyectada INTEGER,
    poblacion_65_mas_proyectada INTEGER,
    dependencia_mayores_proyectada_pct REAL,
    pob_65_mas_proyectada_pct REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_epi_carga (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    hale_nacer_anios REAL,
    hale_nacer_hombres_anios REAL,
    hale_nacer_mujeres_anios REAL,
    hale_60_anios REAL,
    esperanza_vida_oms_nacer_anios REAL,
    mortalidad_adultos_15_60_x1000 REAL,
    muertes_lesiones_pct INTEGER,
    mortalidad_transito_x100k REAL,
    mortalidad_materna_x100k_nacidos REAL,
    mortinatalidad_x1000_nacimientos REAL,
    bajo_peso_al_nacer_pct REAL,
    parto_asistido_personal_calificado_pct REAL,
    control_prenatal_4_visitas_pct REAL,
    mortalidad_ent_estandarizada_x100k REAL,
    tabaquismo_estandarizado_pct REAL,
    inactividad_fisica_adultos_pct REAL,
    incidencia_tuberculosis_x100k REAL,
    mortalidad_tuberculosis_vih_negativos_x100k REAL,
    nuevas_infecciones_vih_x1000_no_infectados REAL,
    incidencia_malaria_x1000_en_riesgo REAL,
    hepatitis_b_prevalencia_menores_5_pct REAL,
    personas_requieren_intervenciones_etd INTEGER,
    casos_sarampion_notificados INTEGER,
    muertes_transmisibles_maternas_nutricionales_pct INTEGER,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_epi_salud_mental (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    lesiones_fatales_trabajo_migrantes_x100k REAL,
    alcohol_litros_puros_per_capita REAL,
    psiquiatras_x100k REAL,
    camas_salud_mental_hospital_general_x100k REAL,
    camas_hospital_psiquiatrico_x100k REAL,
    violencia_pareja_ultimo_anio_mujeres_pct REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_epi_sistema (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    uhc_subindice_ent REAL,
    indice_cobertura_uhc REAL,
    uhc_subindice_materno_infantil REAL,
    uhc_subindice_infecciosas REAL,
    uhc_subindice_capacidad_acceso REAL,
    gasto_bolsillo_pct_gasto_salud REAL,
    gasto_salud_per_capita_usd REAL,
    gasto_catastrofico_10_pct_poblacion REAL,
    gasto_catastrofico_25_pct_poblacion REAL,
    riesgo_gasto_catastrofico_cirugia_pct REAL,
    camas_hospital_oms_x10000 REAL,
    tomografos_x_millon REAL,
    resonadores_x_millon REAL,
    procedimientos_quirurgicos_x100k REAL,
    enfermeria_parteria_x10000 REAL,
    cirujanos_especialistas_x100k REAL,
    tecnicos_laboratorio INTEGER,
    trabajadores_salud_ambiental_ocupacional INTEGER,
    cesareas_pct REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_epi_rsi (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    spar_totl_promedio_15_capacidades REAL,
    spar_c01_instrumentos_legales REAL,
    spar_c02_coordinacion_cne REAL,
    spar_c03_financiamiento REAL,
    spar_c04_laboratorio REAL,
    spar_c04_1_transporte_muestras REAL,
    spar_c04_2_bioseguridad_laboratorio REAL,
    spar_c04_3_calidad_laboratorio REAL,
    spar_c04_4_modalidades_diagnostico REAL,
    spar_c04_5_red_diagnostica REAL,
    spar_c05_vigilancia REAL,
    spar_c05_1_alerta_temprana REAL,
    spar_c05_2_gestion_eventos REAL,
    spar_c06_recursos_humanos REAL,
    spar_c07_gestion_emergencias REAL,
    spar_c07_3_logistica_suministros REAL,
    spar_c08_prestacion_servicios REAL,
    spar_c08_3_continuidad_servicios_esenciales REAL,
    spar_c09_prevencion_control_infecciones REAL,
    spar_c09_2_vigilancia_iaas REAL,
    spar_c10_comunicacion_riesgos REAL,
    spar_c11_puntos_entrada REAL,
    spar_c12_zoonosis REAL,
    spar_c13_inocuidad_alimentos REAL,
    spar_c14_eventos_quimicos REAL,
    spar_c15_emergencias_radiologicas REAL,
    spar_1ra_edicion_promedio_13_capacidades REAL,
    rsi_cuestionario_2010_2017_promedio REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_epi_inmunizacion_ram (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    ram_e_coli_resistente_cefalosporinas_pct REAL,
    ram_staphylococcus_meticilino_resistente_pct REAL,
    vacuna_dtp3_pct REAL,
    vacuna_sarampion_1ra_dosis_pct REAL,
    vacuna_sarampion_2da_dosis_pct REAL,
    vacuna_neumococo_pct REAL,
    vacuna_hepatitis_b3_pct REAL,
    vacuna_rotavirus_pct REAL,
    vacuna_bcg_pct REAL,
    vacuna_vph_ninas_pct REAL,
    es_insulina_disponible_sector_publico INTEGER,
    es_estatinas_disponibles_sector_publico INTEGER,
    es_morfina_oral_disponible_sector_publico INTEGER,
    es_metformina_disponible_sector_publico INTEGER,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_epi_determinantes (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    gasto_catastrofico_10_rural_pct REAL,
    gasto_catastrofico_10_urbano_pct REAL,
    retraso_crecimiento_quintil_mas_pobre_pct REAL,
    retraso_crecimiento_quintil_mas_rico_pct REAL,
    retraso_crecimiento_rural_pct REAL,
    retraso_crecimiento_urbano_pct REAL,
    agua_basica_urbana_pct REAL,
    agua_basica_rural_pct REAL,
    saneamiento_basico_urbano_pct REAL,
    saneamiento_basico_rural_pct REAL,
    retraso_crecimiento_menores_5_pct REAL,
    emaciacion_menores_5_pct REAL,
    sobrepeso_menores_5_pct REAL,
    sobrepeso_mujeres_adultas_pct REAL,
    anemia_mujeres_15_49_pct REAL,
    subalimentacion_pct REAL,
    inseguridad_alimentaria_moderada_grave_pct REAL,
    agua_basica_pct REAL,
    agua_gestion_segura_pct REAL,
    saneamiento_basico_pct REAL,
    saneamiento_gestion_segura_pct REAL,
    higiene_basica_pct REAL,
    mortalidad_wash_inseguro_x100k REAL,
    lesiones_fatales_trabajo_x100k REAL,
    lesiones_no_fatales_trabajo_x100k REAL,
    mortalidad_intoxicacion_no_intencional_x100k REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_epi_ambiente (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    pm25_exposicion_media_ugm3 REAL,
    pm25_exposicion_urbana_ugm3 REAL,
    mortalidad_contaminacion_aire_estandarizada_x100k REAL,
    combustibles_limpios_cocina_pct REAL,
    mortalidad_desastres_x100k REAL,
    dias_indice_calor_mayor_35 REAL,
    grados_dia_refrigeracion REAL,
    muertes_rabia_humana INTEGER,
    es_endemica_leishmaniasis_visceral INTEGER,
    es_endemica_taenia_solium INTEGER,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_epi_informacion (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    causas_muerte_mal_definidas_pct REAL,
    disponibilidad_datos_uhc_pct REAL,
    es_historia_clinica_electronica_nacional INTEGER,
    es_ley_historia_clinica_electronica INTEGER,
    es_estrategia_salud_digital INTEGER,
    es_politica_sistema_informacion_salud INTEGER,
    es_politica_telesalud INTEGER,
    es_politica_big_data_salud INTEGER,
    spi_puntaje_general REAL,
    spi_pilar1_uso_datos REAL,
    spi_pilar5_infraestructura_datos REAL,
    es_ley_cobertura_universal INTEGER,
    gasto_externo_salud_pct REAL,
    ayuda_oficial_salud_recibida_per_capita_usd REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_jur_constitucional (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    edad_constitucion_anios INTEGER,
    es_anio_enmienda_constitucional INTEGER,
    enmiendas_constitucionales_10a INTEGER,
    reemplazos_constitucionales_30a INTEGER,
    es_constitucion_suspendida INTEGER,
    es_clausulas_petreas INTEGER,
    es_tribunal_constitucional INTEGER,
    es_control_difuso_tribunales_ordinarios INTEGER,
    n_legitimados_inconstitucionalidad INTEGER,
    es_accion_publica_inconstitucionalidad INTEGER,
    es_clausula_estado_derecho INTEGER,
    control_judicial_constitucionalidad_vdem REAL,
    ejecutivo_respeta_constitucion_vdem REAL,
    cumplimiento_fallos_corte_suprema_vdem REAL,
    leyes_transparentes_aplicacion_predecible_vdem REAL,
    estado_derecho_bti_1_10 REAL,
    es_decreto_jefe_estado INTEGER,
    es_decreto_jefe_gobierno INTEGER,
    es_estado_emergencia_previsto INTEGER,
    es_suspension_derechos_emergencia INTEGER,
    n_actores_aprueban_emergencia INTEGER,
    jefe_estado_propone_leyes_vdem REAL,
    indice_estado_derecho_wjp_0_1 REAL,
    wjp_limites_al_poder_gobierno_0_1 REAL,
    wjp_transicion_poder_sujeta_ley_0_1 REAL,
    wjp_leyes_y_datos_publicados_0_1 REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_jur_judicial (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    es_independencia_judicial_declarada INTEGER,
    independencia_corte_suprema_vdem REAL,
    independencia_tribunales_inferiores_vdem REAL,
    estado_derecho_freedom_house_0_16 REAL,
    ausencia_purgas_judiciales_vdem REAL,
    ausencia_ataques_gobierno_judicial_vdem REAL,
    ausencia_ampliacion_cortes_vdem REAL,
    rendicion_cuentas_judicial_vdem REAL,
    es_consejo_magistratura INTEGER,
    es_consejo_nomina_corte_suprema INTEGER,
    n_actores_nominacion_corte_suprema INTEGER,
    n_actores_aprobacion_corte_suprema INTEGER,
    es_destitucion_jueces_discrecional INTEGER,
    es_salarios_judiciales_protegidos INTEGER,
    es_fallos_corte_suprema_definitivos INTEGER,
    reforma_judicial_vdem REAL,
    ausencia_corrupcion_judicial_vdem REAL,
    acceso_justicia_hombres_vdem REAL,
    acceso_justicia_mujeres_vdem REAL,
    indice_acceso_justicia_vdem_0_1 REAL,
    es_derecho_abogado INTEGER,
    es_defensa_publica_gratuita INTEGER,
    denuncia_violencia_fisica_pct REAL,
    denuncia_robo_pct REAL,
    contratos_tiempo_total_dias REAL,
    contratos_tiempo_juicio_sentencia_dias REAL,
    contratos_tiempo_presentacion_notificacion_dias REAL,
    contratos_costo_pct_reclamo REAL,
    contratos_honorarios_abogado_pct_reclamo REAL,
    contratos_tasas_judiciales_pct_reclamo REAL,
    contratos_tiempo_ejecucion_sentencia_dias REAL,
    contratos_gestion_casos_0_6 REAL,
    contratos_automatizacion_tribunales_0_4 REAL,
    contratos_estructura_tribunales_0_5 REAL,
    empresas_tribunales_restriccion_grave_pct REAL,
    wjp_limites_judiciales_al_gobierno_0_1 REAL,
    wjp_ausencia_corrupcion_judicial_0_1 REAL,
    wjp_justicia_civil_accesible_asequible_0_1 REAL,
    wjp_justicia_civil_sin_discriminacion_0_1 REAL,
    wjp_justicia_civil_sin_influencia_gobierno_0_1 REAL,
    wjp_justicia_civil_sin_demoras_0_1 REAL,
    wjp_justicia_civil_ejecucion_efectiva_0_1 REAL,
    wjp_justicia_penal_sin_influencia_gobierno_0_1 REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_jur_civil (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    contratos_calidad_procesos_judiciales_0_18 REAL,
    contratos_tramites_n REAL,
    indice_corrupcion_sector_publico_vdem_0_1 REAL,
    registro_propiedad_calidad_administracion_tierras_0_30 REAL,
    registro_propiedad_confiabilidad_infraestructura_0_8 REAL,
    registro_propiedad_transparencia_0_6 REAL,
    registro_propiedad_cobertura_geografica_0_8 REAL,
    registro_propiedad_resolucion_disputas_0_8 REAL,
    registro_propiedad_igualdad_acceso_menos2_0 REAL,
    registro_propiedad_tiempo_dias REAL,
    registro_propiedad_costo_pct_valor REAL,
    registro_propiedad_tramites_n REAL,
    indice_derechos_propiedad_vdem_0_1 REAL,
    cpia_derechos_propiedad_1_6 REAL,
    derechos_tierra_documentados_pct REAL,
    es_derecho_propiedad_constitucional INTEGER,
    es_expropiacion_con_indemnizacion INTEGER,
    insolvencia_tasa_recupero_centavos_dolar REAL,
    insolvencia_tiempo_anios REAL,
    insolvencia_costo_pct_patrimonio REAL,
    insolvencia_solidez_marco_0_16 REAL,
    insolvencia_continuidad_empresa REAL,
    garantias_derechos_legales_0_12 REAL,
    minoritarios_proteccion_0_50 REAL,
    minoritarios_facilidad_demandas_0_10 REAL,
    contratos_resolucion_alternativa_0_3 REAL,
    wjp_sin_expropiacion_sin_indemnizacion_0_1 REAL,
    wjp_justicia_civil_0_1 REAL,
    wjp_justicia_civil_sin_corrupcion_0_1 REAL,
    wjp_adr_accesible_imparcial_efectivo_0_1 REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_jur_administrativo (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    administracion_publica_imparcial_vdem REAL,
    meritocracia_administracion_vdem REAL,
    es_servicio_civil_meritocratico INTEGER,
    es_agencias_regulatorias_independientes INTEGER,
    es_tribunales_contencioso_administrativos INTEGER,
    empresas_regalo_contrato_publico_pct REAL,
    empresas_valor_regalo_contrato_pct REAL,
    ausencia_malversacion_ejecutivo_vdem REAL,
    control_legislativo_ejecutivo_vdem REAL,
    investigaciones_legislativas_vdem REAL,
    rendicion_cuentas_horizontal_vdem REAL,
    es_defensor_pueblo INTEGER,
    cpia_transparencia_rendicion_1_6 REAL,
    satisfaccion_servicios_publicos_pct REAL,
    ausencia_soborno_ejecutivo_vdem REAL,
    ausencia_corrupcion_legislativa_vdem REAL,
    indice_corrupcion_ejecutivo_vdem_0_1 REAL,
    es_comision_anticorrupcion_constitucional INTEGER,
    es_procurador_general_constitucional INTEGER,
    indice_percepcion_corrupcion_ti_0_100 REAL,
    soborno_prevalencia_pct REAL,
    empresas_soborno_incidencia_pct REAL,
    es_declaracion_patrimonial_legisladores INTEGER,
    es_derecho_acceso_informacion_constitucional INTEGER,
    es_garantias_acceso_informacion INTEGER,
    wjp_limites_legislativos_al_gobierno_0_1 REAL,
    wjp_control_auditoria_independiente_0_1 REAL,
    wjp_sancion_funcionarios_mala_conducta_0_1 REAL,
    wjp_ausencia_corrupcion_0_1 REAL,
    wjp_ausencia_corrupcion_ejecutivo_0_1 REAL,
    wjp_ausencia_corrupcion_policia_fuerzas_0_1 REAL,
    wjp_ausencia_corrupcion_legislativo_0_1 REAL,
    wjp_gobierno_abierto_0_1 REAL,
    wjp_derecho_informacion_0_1 REAL,
    wjp_mecanismos_reclamo_0_1 REAL,
    wjp_cumplimiento_regulatorio_0_1 REAL,
    wjp_regulaciones_aplicadas_0_1 REAL,
    wjp_regulacion_sin_influencia_indebida_0_1 REAL,
    wjp_procedimientos_admin_sin_demora_0_1 REAL,
    wjp_debido_proceso_administrativo_0_1 REAL,
    indice_presupuesto_abierto_obs_0_100 REAL,
    supervision_legislativa_presupuesto_obs_0_100 REAL,
    supervision_efs_presupuesto_obs_0_100 REAL,
    participacion_publica_presupuesto_obs_0_100 REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_jur_penal (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    homicidios_intencionales_x100k REAL,
    victimas_trata_detectadas INTEGER,
    ausencia_asesinatos_politicos_vdem REAL,
    presos_sin_condena_pct REAL,
    presos_prision_preventiva_wpb_pct REAL,
    ausencia_tortura_vdem REAL,
    es_presuncion_inocencia INTEGER,
    es_juicio_justo INTEGER,
    es_juicio_rapido INTEGER,
    es_libertad_durante_proceso INTEGER,
    es_regulacion_prueba INTEGER,
    presos_x100k REAL,
    ocupacion_carcelaria_pct REAL,
    es_registro_publico_presos INTEGER,
    wjp_debido_proceso_0_1 REAL,
    wjp_orden_seguridad_0_1 REAL,
    wjp_delito_controlado_0_1 REAL,
    wjp_conflicto_civil_limitado_0_1 REAL,
    wjp_violencia_no_aceptada_0_1 REAL,
    wjp_justicia_penal_0_1 REAL,
    wjp_investigacion_penal_efectiva_0_1 REAL,
    wjp_juzgamiento_penal_oportuno_0_1 REAL,
    wjp_sistema_penitenciario_efectivo_0_1 REAL,
    wjp_justicia_penal_imparcial_0_1 REAL,
    wjp_justicia_penal_sin_corrupcion_0_1 REAL,
    wjp_debido_proceso_acusado_0_1 REAL,
    es_parte_protocolo_contra_tortura INTEGER,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_jur_derechos (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    es_habeas_corpus INTEGER,
    es_amparo INTEGER,
    es_comision_derechos_humanos_constitucional INTEGER,
    indice_libertades_civiles_vdem_0_1 REAL,
    indice_integridad_fisica_vdem_0_1 REAL,
    libertades_civiles_freedom_house_0_60 REAL,
    institucion_nacional_ddhh_paris REAL,
    indice_libertad_expresion_vdem_0_1 REAL,
    ausencia_censura_medios_vdem REAL,
    ausencia_hostigamiento_periodistas_vdem REAL,
    ausencia_autocensura_medios_vdem REAL,
    ausencia_abuso_difamacion_vdem REAL,
    ausencia_arrestos_contenido_online_vdem REAL,
    libertad_prensa_rsf_0_100 REAL,
    es_libertad_prensa_constitucional INTEGER,
    prohibicion_censura_constitucion REAL,
    indice_proteccion_igualitaria_vdem_0_1 REAL,
    indice_igualdad_ante_ley_vdem_0_1 REAL,
    igualdad_civil_grupos_sociales_vdem REAL,
    igualdad_civil_genero_vdem REAL,
    es_igualdad_ante_ley_constitucional INTEGER,
    n_grupos_protegidos_constitucion INTEGER,
    mujeres_empresa_ley_wbl_0_100 REAL,
    marco_legal_violencia_mujeres_0_100 REAL,
    discriminacion_percibida_pct REAL,
    mujeres_judicatura_razon REAL,
    wjp_controles_no_gubernamentales_0_1 REAL,
    wjp_participacion_civica_0_1 REAL,
    wjp_derechos_fundamentales_0_1 REAL,
    wjp_igualdad_trato_no_discriminacion_0_1 REAL,
    wjp_derecho_vida_seguridad_0_1 REAL,
    wjp_libertad_opinion_expresion_0_1 REAL,
    wjp_libertad_creencia_religion_0_1 REAL,
    wjp_libertad_reunion_asociacion_0_1 REAL,
    wjp_derechos_laborales_0_1 REAL,
    es_parte_convencion_desaparicion_forzada INTEGER,
    es_parte_protocolo_denuncias_pidcp INTEGER,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_jur_digital (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    es_derecho_privacidad_constitucional INTEGER,
    proteccion_datos_existe_vdem REAL,
    proteccion_datos_frente_gobierno_vdem REAL,
    ausencia_monitoreo_redes_gobierno_vdem REAL,
    capacidad_ciberseguridad_gobierno_vdem REAL,
    ausencia_cortes_internet_vdem REAL,
    capacidad_regular_contenido_online_vdem REAL,
    es_propiedad_intelectual_constitucional INTEGER,
    patentes_residentes INTEGER,
    patentes_no_residentes INTEGER,
    es_derecho_internacional_en_constitucion INTEGER,
    es_tratados_supralegales INTEGER,
    es_derecho_consuetudinario_internacional INTEGER,
    legislativo_aprueba_tratados_vdem REAL,
    extradicion_constitucion REAL,
    wjp_privacidad_sin_injerencia_arbitraria_0_1 REAL,
    n_tratados_ddhh_ratificados INTEGER,
    n_tratados_ddhh_nucleo_ratificados INTEGER,
    n_casos_ciadi_demandado INTEGER,
    n_casos_ciadi_demandado_10a INTEGER,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_macro_actividad (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    crecimiento_pib_real_fmi_pct REAL,
    pib_pc_ppa_constante_fmi REAL,
    ptf_nivel_pwt_2021_1 REAL,
    fbcf_pct_pib REAL,
    fbcf_privada_pct_pib REAL,
    formacion_bruta_capital_fmi_pct_pib REAL,
    ahorro_nacional_bruto_pct_pib REAL,
    stock_capital_publico_pct_pib REAL,
    stock_capital_privado_pct_pib REAL,
    brecha_producto_fmi_pct REAL,
    manufactura_pct_pib REAL,
    exportaciones_alta_tecnologia_pct_manuf REAL,
    diversificacion_exportaciones_theil REAL,
    theil_margen_extensivo REAL,
    theil_margen_intensivo REAL,
    crecimiento_pib_pc_ppa_pct REAL,
    crecimiento_pib_pc_ppa_prom5_pct REAL,
    es_contraccion_pc_dos_anios INTEGER,
    crecimiento_ptf_pct REAL,
    crecimiento_ptf_prom5_pct REAL,
    brecha_producto_hp_pct REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_macro_monetario_financiero (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    inflacion_ipc_pct REAL,
    inflacion_ipc_fmi_pct REAL,
    tasa_politica_monetaria_pct REAL,
    tasa_interes_real_bm_pct REAL,
    tasa_activa_pct REAL,
    credito_privado_pct_pib REAL,
    npl_bruto_pct REAL,
    capital_sobre_activos_bancos_pct REAL,
    inflacion_subyacente_pct REAL,
    inflacion_subyacente_trim_anualizada_pct REAL,
    tasa_interes_real_ex_ante_pct REAL,
    brecha_credito_pib_pp REAL,
    npl_neto_previsiones_pct_tier1 REAL,
    npl_bruto_fsi_pct_capital_regulatorio REAL,
    capital_regulatorio_pct_apr REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_macro_fiscal (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    deuda_bruta_gg_pct_pib REAL,
    deuda_neta_gg_pct_pib REAL,
    balance_fiscal_gg_pct_pib REAL,
    balance_primario_gg_pct_pib REAL,
    balance_estructural_gg_pct_pib_potencial REAL,
    balance_primario_ciclico_ajustado_pct_pib_potencial REAL,
    ingresos_gg_pct_pib REAL,
    gasto_gg_pct_pib REAL,
    vencimiento_promedio_nueva_deuda_externa_anios REAL,
    remuneraciones_pct_gasto REAL,
    subsidios_transferencias_pct_gasto REAL,
    intereses_pct_gasto REAL,
    intereses_gg_pct_pib REAL,
    balance_primario_estructural_pct_pib_potencial REAL,
    crecimiento_pib_nominal_pct REAL,
    tasa_interes_efectiva_deuda_pct REAL,
    diferencial_r_menos_g_pp REAL,
    superavit_primario_estabilizador_pct_pib REAL,
    brecha_superavit_estabilizador_pp REAL,
    amortizacion_deuda_externa_publica_pct_pib REAL,
    necesidades_financiamiento_aprox_pct_pib REAL,
    gasto_rigido_aprox_pct_gasto REAL,
    intereses_gg_pct_ingresos_gg REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_macro_externo (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    cuenta_corriente_pct_pib REAL,
    ied_entrada_neta_pct_pib REAL,
    terminos_intercambio_indice_2015 REAL,
    precio_neto_commodities_indice REAL,
    deuda_corto_plazo_pct_reservas REAL,
    tcre_indice_2010 REAL,
    ied_neta_pct_pib REAL,
    cartera_neta_pct_pib REAL,
    balance_basico_pct_pib REAL,
    hhi_exportaciones_socios REAL,
    principal_destino_exportaciones_pct REAL,
    variacion_terminos_intercambio_pct REAL,
    ratio_guidotti_greenspan REAL,
    desalineacion_tcre_10a_pct REAL,
    piin_pct_pib REAL,
    activos_externos_pct_pib REAL,
    pasivos_externos_pct_pib REAL,
    pasivos_ied_pct_pasivos_externos REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_macro_laboral_social (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    informalidad_pct REAL,
    subempleo_horario_pct REAL,
    tasa_subutilizacion_lu2_pct REAL,
    desempleo_pct REAL,
    gini_disponible_ocde REAL,
    gini_mercado_ocde REAL,
    palma_ocde REAL,
    participacion_salarial_pib_pct REAL,
    precio_vivienda_ingreso_indice_2015 REAL,
    precio_real_vivienda_indice_2015 REAL,
    indice_capital_humano REAL,
    anios_escolaridad_ajustados_aprendizaje REAL,
    pisa_matematica REAL,
    pisa_lectura REAL,
    pisa_ciencias REAL,
    reduccion_gini_redistribucion_pct REAL,
    variacion_salario_real_pct REAL,
    variacion_salario_real_2a_pct REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_macro_institucional_riesgo (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    bc_independencia_rendicion_indice_2007 REAL,
    bc_marco_politica_monetaria_indice_2007 REAL,
    facilidad_negocios_puntaje_db REAL,
    apertura_empresa_dias REAL,
    apertura_empresa_procedimientos REAL,
    permisos_construccion_dias REAL,
    pago_impuestos_horas_anio REAL,
    pagos_impuestos_por_anio REAL,
    carga_tributaria_total_pct_ganancias REAL,
    indice_malestar_social_rsui REAL,
    eventos_malestar_social_rsui REAL,
    importaciones_netas_energia_pct_uso REAL,
    importaciones_combustibles_pct_mercancias REAL,
    importaciones_alimentos_pct_mercancias REAL,
    nd_gain_fmi_indice REAL,
    nd_gain_vulnerabilidad REAL,
    nd_gain_preparacion REAL,
    estado_derecho_percentil REAL,
    cambio_estado_derecho_percentil_5a REAL,
    calidad_regulatoria_percentil REAL,
    estabilidad_politica_percentil REAL,
    hhi_importaciones_socios REAL,
    principal_proveedor_importaciones_pct REAL,
    indice_exposicion_geoeconomica REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_macro_proyecciones_fmi (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    ahorro_nacional_bruto_pct_pib_proyeccion REAL,
    aux_pib_nominal_moneda_local_proyeccion REAL,
    balance_estructural_gg_pct_pib_potencial_proyeccion REAL,
    balance_fiscal_gg_pct_pib_proyeccion REAL,
    balance_primario_ciclico_ajustado_pct_pib_potencial_proyeccion REAL,
    balance_primario_gg_pct_pib_proyeccion REAL,
    brecha_producto_fmi_pct_proyeccion REAL,
    crecimiento_pib_real_fmi_pct_proyeccion REAL,
    deuda_bruta_gg_pct_pib_proyeccion REAL,
    deuda_neta_gg_pct_pib_proyeccion REAL,
    formacion_bruta_capital_fmi_pct_pib_proyeccion REAL,
    gasto_gg_pct_pib_proyeccion REAL,
    inflacion_ipc_fmi_pct_proyeccion REAL,
    ingresos_gg_pct_pib_proyeccion REAL,
    pib_pc_ppa_constante_fmi_proyeccion REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_logi_lpi (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    lpi_general_1a5 REAL,
    lpi_general_lim_inf REAL,
    lpi_general_lim_sup REAL,
    lpi_general_puesto INTEGER,
    lpi_aduanas_1a5 REAL,
    lpi_infraestructura_1a5 REAL,
    lpi_envios_internacionales_1a5 REAL,
    lpi_competencia_logistica_1a5 REAL,
    lpi_rastreo_1a5 REAL,
    lpi_puntualidad_1a5 REAL,
    lead_time_export_mediana_dias REAL,
    lead_time_import_mediana_dias REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_logi_aduanas (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    db_tiempo_export_frontera_h REAL,
    db_tiempo_import_frontera_h REAL,
    db_tiempo_export_documental_h REAL,
    db_tiempo_import_documental_h REAL,
    db_costo_export_frontera_usd REAL,
    db_costo_import_frontera_usd REAL,
    db_costo_export_documental_usd REAL,
    db_costo_import_documental_usd REAL,
    db_puntaje_comercio_transfronterizo REAL,
    db_documentos_export_n INTEGER,
    db_documentos_import_n INTEGER,
    db_tiempo_export_dias_2006_2015 REAL,
    db_tiempo_import_dias_2006_2015 REAL,
    db_costo_export_contenedor_usd_2006_2015 REAL,
    db_costo_import_contenedor_usd_2006_2015 REAL,
    empresas_dias_despacho_export REAL,
    empresas_dias_despacho_import REAL,
    empresas_dias_licencia_import REAL,
    empresas_aduana_obstaculo_grave_pct REAL,
    empresas_aduana_mayor_obstaculo_pct REAL,
    empresas_regalo_licencia_import_pct REAL,
    untf_puntaje_general_pct REAL,
    untf_transparencia_pct REAL,
    untf_formalidades_pct REAL,
    untf_cooperacion_institucional_pct REAL,
    untf_sin_papel_pct REAL,
    untf_sin_papel_transfronterizo_pct REAL,
    untf_ventanilla_unica_plena REAL,
    untf_gestion_riesgo_plena REAL,
    untf_prearribo_pleno REAL,
    untf_publica_tiempos_liberacion REAL,
    untf_oea_pleno REAL,
    untf_envios_expresos_pleno REAL,
    untf_certificado_sanitario_electronico_pleno REAL,
    untf_certificado_origen_electronico_pleno REAL,
    afc_implementacion_pct REAL,
    afc_categoria_a_pct REAL,
    afc_publicacion_pct REAL,
    afc_gestion_riesgo_pct REAL,
    afc_tiempos_liberacion_pct REAL,
    afc_oea_pct REAL,
    afc_envios_urgentes_pct REAL,
    afc_ventanilla_unica_pct REAL,
    afc_transito_pct REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_logi_maritimo (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    conectividad_maritima_lsci REAL,
    trafico_contenedores_teu INTEGER,
    itf_contenedores_maritimos_teu INTEGER,
    itf_contenedores_maritimos_miles_t REAL,
    itf_cabotaje_millones_tkm REAL,
    co2_buques_salida_internacional_t REAL,
    co2_navegacion_nacional_t REAL,
    co2_buques_salida_operadores_extranjeros_t REAL,
    puertos_total INTEGER,
    puertos_grandes_medianos INTEGER,
    puertos_terminal_petrolera INTEGER,
    flota_mercante_buques INTEGER,
    flota_mercante_portacontenedores INTEGER,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_logi_aereo (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    carga_aerea_millones_tkm REAL,
    despegues_aerolineas_registradas INTEGER,
    co2_vuelos_carga_salida_internacional_t REAL,
    co2_vuelos_salida_internacional_t REAL,
    co2_vuelos_nacionales_t REAL,
    co2_vuelos_carga_salida_extranjeras_t REAL,
    aeropuertos_n INTEGER,
    helipuertos_n INTEGER,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_logi_terrestre (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    red_ferroviaria_km REAL,
    carga_ferroviaria_millones_tkm REAL,
    red_ferroviaria_km_factbook REAL,
    itf_red_vial_km REAL,
    itf_autopistas_km REAL,
    itf_vias_ferreas_km REAL,
    itf_vias_ferreas_electrificadas_km REAL,
    itf_vias_navegables_km REAL,
    itf_carga_carretera_millones_tkm REAL,
    itf_carga_ferroviaria_millones_tkm REAL,
    itf_carga_fluvial_millones_tkm REAL,
    itf_carga_ductos_millones_tkm REAL,
    itf_carga_interior_millones_tkm REAL,
    itf_contenedores_ferroviarios_teu INTEGER,
    itf_inversion_transporte_interior_eur REAL,
    itf_inversion_vial_eur REAL,
    itf_mantenimiento_vial_eur REAL,
    itf_mantenimiento_ferroviario_eur REAL,
    itf_inversion_ferroviaria_eur REAL,
    itf_inversion_maritima_eur REAL,
    itf_inversion_aeroportuaria_eur REAL,
    empresas_transporte_obstaculo_grave_pct REAL,
    empresas_transporte_mayor_obstaculo_pct REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_logi_seguridad (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    empresas_perdida_robo_envios_pct REAL,
    empresas_con_perdidas_robo_pct REAL,
    empresas_delito_obstaculo_grave_pct REAL,
    empresas_cortes_electricos_pct REAL,
    empresas_cortes_electricos_por_mes REAL,
    empresas_duracion_corte_electrico_h REAL,
    empresas_certificacion_calidad_pct REAL,
    huelgas_transporte_dias_x1000 REAL,
    huelgas_transporte_dias_no_trabajados INTEGER,
    huelgas_transporte_cantidad INTEGER,
    huelgas_total_dias_x1000 REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_logi_sostenibilidad (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    co2_transporte_mt REAL,
    raee_puestos_en_mercado_kg_hab REAL,
    raee_recolectados_kg_hab REAL,
    raee_reciclados_kg_hab REAL,
    raee_generados_kg_hab REAL,
    residuos_municipales_kg_hab REAL,
    residuos_municipales_reciclaje_pct REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_urb_normativa (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    calidad_regulaciones_edificacion_0_2 REAL,
    permiso_obra_dias REAL,
    permiso_obra_tramites REAL,
    permiso_obra_costo_pct_valor REAL,
    permiso_obra_puntaje_db_0_100 REAL,
    permiso_obra_dias_encuesta_empresas REAL,
    empresas_soborno_permiso_obra_pct REAL,
    empresas_licencias_permisos_obstaculo_pct REAL,
    empresas_acceso_suelo_principal_obstaculo_pct REAL,
    inversion_privada_transporte_usd REAL,
    inversion_privada_agua_saneamiento_usd REAL,
    inversion_privada_energia_usd REAL,
    control_calidad_edificacion_0_15 REAL,
    control_calidad_antes_obra_0_1 REAL,
    control_calidad_durante_obra_0_3 REAL,
    control_calidad_despues_obra_0_3 REAL,
    regimen_responsabilidad_seguros_0_2 REAL,
    certificacion_profesional_0_4 REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_urb_servicios (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    agua_gestion_segura_urbana_pct REAL,
    saneamiento_gestion_segura_urbano_pct REAL,
    empresas_falta_agua_pct REAL,
    electricidad_acceso_urbano_pct REAL,
    perdidas_transmision_distribucion_pct REAL,
    saidi_horas_cliente_anio REAL,
    saifi_cortes_cliente_anio REAL,
    confiabilidad_suministro_tarifas_0_8 REAL,
    conexion_electrica_dias REAL,
    empresas_cortes_electricos_mes REAL,
    empresas_delito_obstaculo_pct REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_urb_ods11 (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    vivienda_inadecuada_urbana_pct REAL,
    acceso_conveniente_transporte_publico_pct REAL,
    poblacion_servida_recoleccion_residuos_pct REAL,
    gasto_patrimonio_cultural_natural_usd_ppa_hab REAL,
    es_politica_urbana_nacional INTEGER,
    gobiernos_locales_estrategia_riesgo_pct REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_urb_europa (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    hacinamiento_ciudades_pct REAL,
    privacion_severa_vivienda_ciudades_pct REAL,
    sobrecarga_costo_vivienda_ciudades_pct REAL,
    ruido_vecinos_calle_ciudades_pct REAL,
    contaminacion_suciedad_ciudades_pct REAL,
    delito_vandalismo_zona_ciudades_pct REAL,
    residuos_municipales_generados_kg_hab REAL,
    residuos_municipales_reciclados_kg_hab REAL,
    residuos_municipales_relleno_kg_hab REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_urb_forma (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    n_centros_urbanos INTEGER,
    poblacion_centros_urbanos INTEGER,
    densidad_centros_urbanos_hab_km2 REAL,
    densidad_neta_construida_hab_ha REAL,
    superficie_construida_m2_hab REAL,
    consumo_suelo_tasa_anual_pct REAL,
    crecimiento_poblacion_centros_tasa_anual_pct REAL,
    ratio_consumo_suelo_crecimiento_poblacion REAL,
    altura_media_edificacion_m REAL,
    residencial_8_pisos_o_mas_pct REAL,
    residencial_1_2_pisos_pct REAL,
    construido_no_residencial_pct REAL,
    superficie_no_residencial_m2_hab REAL,
    verdor_medio_ndvi REAL,
    poblacion_zonas_verdor_alto_pct REAL,
    altura_dosel_arboreo_m REAL,
    dias_estres_termico_utci32 REAL,
    lcz_compacto_pct REAL,
    lcz_abierto_bajo_pct REAL,
    lcz_pavimentado_pct REAL,
    lcz_arbolado_pct REAL,
    lcz_industria_pesada_pct REAL,
    construido_antes_1975_pct REAL,
    construido_2015_2025_pct REAL,
    poblacion_inundacion_fluvial_100a_pct REAL,
    poblacion_inundacion_fluvial_10a_pct REAL,
    construido_inundacion_fluvial_100a_pct REAL,
    poblacion_inundacion_costera_100a_pct REAL,
    poblacion_cota_menor_10m_pct REAL,
    poblacion_sismo_mmi6_pct REAL,
    poblacion_acceso_hospital_1km_pct REAL,
    poblacion_acceso_farmacia_1km_pct REAL,
    hospitales_x100k_hab_centros REAL,
    acceso_hospital_ciudad_principal_pct REAL,
    acceso_hospital_resto_centros_pct REAL,
    poblacion_centros_intermedios_pct REAL,
    densidad_vial_km_km2 REAL,
    cisi_infraestructura_critica REAL,
    cisi_energia REAL,
    cisi_transporte REAL,
    cisi_agua REAL,
    cisi_residuos REAL,
    cisi_telecomunicaciones REAL,
    cisi_salud REAL,
    cisi_educacion REAL,
    co2_residencial_t_hab_centros REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_agro_suelo (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    tierra_degradada_pct REAL,
    tierra_montana_degradada_pct REAL,
    tierra_agricola_erosion_hidrica_moderada_a_severa_pct REAL,
    superficie_erosion_hidrica_severa_pct REAL,
    co2_tierras_cultivo_lulucf_t REAL,
    co2_pastizales_lulucf_t REAL,
    tierra_arable_relevada_ha REAL,
    tierra_arable_suelo_desnudo_invierno_ha REAL,
    tierra_arable_cultivo_cobertura_ha REAL,
    tierra_arable_rastrojo_ha REAL,
    tierras_cultivo_ha REAL,
    tierra_agricola_ha REAL,
    praderas_pasturas_permanentes_ha REAL,
    cultivos_permanentes_pct_superficie REAL,
    tierra_agricola_pct_superficie REAL,
    agricultura_sostenible_2_4_1_puntaje_1_5 REAL,
    agricultura_conservacion_pct_cultivo REAL,
    siembra_directa_pct_cultivo REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_agro_biodiversidad (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    cosechada_soja_ha REAL,
    cosechada_maiz_ha REAL,
    cosechada_trigo_ha REAL,
    cosechada_arroz_ha REAL,
    cosechada_cana_azucar_ha REAL,
    cosechada_colza_ha REAL,
    cultivos_transgenicos_ha REAL,
    indice_aves_agricolas REAL,
    recursos_geneticos_vegetales_accesiones_n REAL,
    razas_locales_riesgo_extincion_pct REAL,
    razas_locales_material_conservado_n REAL,
    es_parte_tirfaa INTEGER,
    es_parte_protocolo_nagoya INTEGER,
    medidas_acceso_beneficios_abs_n REAL,
    bovinos_cabezas REAL,
    estiercol_produccion_n_t REAL,
    sau_relevada_ha REAL,
    sau_explotaciones_mixtas_ha REAL,
    diversidad_cultivos_shannon REAL,
    numero_efectivo_cultivos REAL,
    cultivo_principal_pct_cosechada REAL,
    pasturas_naturales_pct_permanentes REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_agro_insumos (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    fertilizantes_kg_ha_cultivo REAL,
    fertilizante_n_kg_ha_cultivo REAL,
    fertilizante_n_t REAL,
    fertilizante_p2o5_t REAL,
    fertilizante_k2o_t REAL,
    plaguicidas_kg_ha_cultivo REAL,
    fertilizantes_organicos_n_t REAL,
    fijacion_biologica_n_t REAL,
    entradas_n_t REAL,
    estiercol_aporte_neto_n_t REAL,
    balance_n_kg_ha REAL,
    balance_p_kg_ha REAL,
    eficiencia_uso_n_pct REAL,
    exceso_n_kg_ha REAL,
    exceso_p_kg_ha REAL,
    amoniaco_agricola_t REAL,
    sitios_agua_subterranea_con_plaguicidas_pct REAL,
    sitios_agua_superficial_con_plaguicidas_pct REAL,
    sitios_agua_subterranea_plaguicidas_sobre_limite_pct REAL,
    sitios_agua_superficial_plaguicidas_sobre_limite_pct REAL,
    agricultura_pct_emisiones_nitrato_agua REAL,
    nitrato_agua_subterranea_mg_l REAL,
    nitrato_rios_mg_l REAL,
    antimicrobianos_ganaderia_mg_pcu REAL,
    herbicidas_kg_ha_cultivo REAL,
    insecticidas_kg_ha_cultivo REAL,
    fungicidas_kg_ha_cultivo REAL,
    biopesticidas_pct_plaguicidas REAL,
    balance_n_fao_kg_ha REAL,
    eficiencia_uso_n_fao_pct REAL,
    balance_p_fao_kg_ha REAL,
    eficiencia_uso_p_fao_pct REAL,
    lixiviacion_n_kg_ha REAL,
    n_organico_pct_entradas REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_agro_agua (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    extraccion_agua_agricola_m3 REAL,
    agua_agricola_pct_extraccion REAL,
    tierra_agricola_irrigada_pct REAL,
    estres_hidrico_pct REAL,
    agua_renovable_interna_m3_hab REAL,
    agua_agricola_subterranea_m3 REAL,
    agua_agricola_total_ocde_m3 REAL,
    humedales_pct_superficie REAL,
    gestion_integrada_recursos_hidricos_0_100 REAL,
    kba_agua_dulce_protegidas_pct REAL,
    riego_efectivo_pct_agricola REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_agro_alimentacion (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    oferta_calorias_kcal_dia REAL,
    produccion_cereales_t REAL,
    cereales_importaciones_t REAL,
    cereales_exportaciones_t REAL,
    cereales_destino_forraje_pct REAL,
    indice_produccion_alimentos REAL,
    oferta_frutas_kg_hab REAL,
    oferta_hortalizas_kg_hab REAL,
    proteina_animal_g_dia REAL,
    proteina_vegetal_g_dia REAL,
    energia_cereales_raices_tuberculos_pct REAL,
    desperdicio_hogares_kg_hab REAL,
    desperdicio_minorista_kg_hab REAL,
    desperdicio_servicios_comida_kg_hab REAL,
    anomalias_precios_alimentos_ifpa REAL,
    autoabastecimiento_legumbres_pct REAL,
    autoabastecimiento_hortalizas_pct REAL,
    autoabastecimiento_frutas_pct REAL,
    autoabastecimiento_raices_pct REAL,
    autoabastecimiento_carne_pct REAL,
    autoabastecimiento_leche_pct REAL,
    autoabastecimiento_aceites_vegetales_pct REAL,
    perdidas_cereales_pct_oferta REAL,
    perdidas_frutas_hortalizas_pct_oferta REAL,
    perdidas_raices_pct_oferta REAL,
    energia_alimentaria_produccion_tj REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_agro_rural (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    apoyo_basado_uso_insumos_pct_pse REAL,
    tamano_medio_explotacion_ha REAL,
    explotaciones_menores_2ha_pct REAL,
    tierra_explotaciones_menores_2ha_pct REAL,
    explotaciones_agropecuarias_n REAL,
    propietarias_tierra_agricola_mujeres_pct REAL,
    marco_legal_derechos_tierra_mujeres_1_6 REAL,
    adultos_derechos_tierra_seguros_pct REAL,
    empleo_agricola_pct REAL,
    ocupados_agricultura_n REAL,
    empleo_agricola_mujeres_pct_ocupadas REAL,
    productividad_pequenos_productores_ppa REAL,
    ingreso_pequenos_productores_ppa REAL,
    ingreso_grandes_productores_ppa REAL,
    explotaciones_total_n REAL,
    explotaciones_jefe_menor_40_n REAL,
    explotaciones_jefe_65_mas_n REAL,
    informalidad_empleo_agricola_pct REAL,
    transferencia_conocimiento_agricola_usd REAL,
    extension_rural_pct_gsse REAL,
    generacion_conocimiento_agricola_usd REAL,
    sistema_conocimiento_innovacion_agricola_usd REAL,
    inspeccion_plagas_enfermedades_usd REAL,
    servicios_generales_pct_apoyo_total REAL,
    apoyo_criterios_no_productivos_pct_pse REAL,
    apoyo_con_restricciones_insumos_pct_pse REAL,
    apoyo_productores_pct_ingresos_brutos REAL,
    indice_orientacion_agricola_gasto REAL,
    flujos_oficiales_agricultura_usd REAL,
    politicas_agroambientales_n REAL,
    politicas_agroambientales_intensidad REAL,
    conflictos_ejatlas_rurales_acum_n REAL,
    conflictos_ejatlas_tierra_biomasa_acum_n REAL,
    conflictos_ejatlas_agua_acum_n REAL,
    conflictos_ejatlas_con_asesinatos_acum_n REAL,
    conflictos_ejatlas_con_criminalizacion_acum_n REAL,
    defensores_asesinados_desde_2012_n REAL,
    tierra_transacciones_transnacionales_ha_acum REAL,
    tierra_transacciones_pct_agricola REAL,
    tierra_transacciones_con_conflicto_acum_n REAL,
    investigacion_agricola_gasto_pct_pib_agricola REAL,
    investigacion_agricola_gasto_musd_ppa2011 REAL,
    investigadores_agricolas_eti REAL,
    investigadores_agricolas_por_100k_productores REAL,
    investigadoras_agricolas_pct REAL,
    investigadores_agricolas_doctorado_pct REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_agro_clima (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    superficie_organica_pct_agricola REAL,
    superficie_organica_ha REAL,
    bosque_certificado_pct REAL,
    perdida_arborea_agricultura_permanente_ha REAL,
    deforestacion_ganado_ha REAL,
    deforestacion_soja_ha REAL,
    deforestacion_palma_ha REAL,
    deforestacion_cacao_cafe_ha REAL,
    deforestacion_neta_comerciada_ha REAL,
    energia_final_agro_silvicultura_pesca_pct REAL,
    energia_directa_finca_tep REAL,
    metano_agricola_t_co2e REAL,
    oxido_nitroso_agricola_t_co2e REAL,
    co2_cambio_uso_suelo_t REAL,
    emisiones_sistema_alimentario_pct_total REAL,
    bosque_pct_superficie REAL,
    bosque_cambio_neto_anual_pct REAL,
    deforestacion_anual_ha REAL,
    bosque_regeneracion_natural_ha REAL,
    bosque_plantado_ha REAL,
    perdida_cobertura_arborea_ha REAL,
    areas_protegidas_terrestres_pct REAL,
    kba_terrestres_protegidas_pct REAL,
    bosque_en_areas_protegidas_pct REAL,
    indice_lista_roja REAL,
    energia_agricola_tj REAL,
    energia_agricola_gj_ha_cultivo REAL,
    energia_agricola_derivados_petroleo_pct REAL,
    eroi_energia_directa REAL,
    intensidad_emisiones_cereales_kg_co2e_kg REAL,
    intensidad_emisiones_carne_vacuna_kg_co2e_kg REAL,
    intensidad_emisiones_leche_vacuna_kg_co2e_kg REAL,
    bosque_regeneracion_natural_pct REAL,
    rendimiento_cereales_t_ha REAL,
    volatilidad_rendimiento_cereales_10a_pct REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_ind_estructura (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    complejidad_economica_ranking_oec INTEGER,
    exportaciones_manufacturas_pct_mercancias REAL,
    exportaciones_tec_media_alta_pct_manuf REAL,
    exportaciones_bienes_tic_pct REAL,
    valor_agregado_manufactura_usd2015 REAL,
    vam_per_capita_usd2015 REAL,
    empleo_manufacturero_pct_ods922 REAL,
    exportaciones_alimentos_pct_mercancias REAL,
    exportaciones_materias_primas_agricolas_pct REAL,
    exportaciones_combustibles_pct_mercancias REAL,
    exportaciones_minerales_metales_pct_mercancias REAL,
    va_tec_media_alta_pct_vam REAL,
    va_maquinaria_transporte_pct_vam REAL,
    va_quimica_pct_vam REAL,
    va_alimentos_bebidas_tabaco_pct_vam REAL,
    va_textil_confeccion_pct_vam REAL,
    va_otras_manufacturas_pct_vam REAL,
    arancel_aplicado_manufacturas_pct REAL,
    exportaciones_primarias_pct_mercancias REAL,
    concentracion_ramas_vam_hhi REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_ind_cadenas (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    valor_agregado_sobre_produccion_manuf_pct REAL,
    contenido_nacional_export_manuf_pct REAL,
    servicios_nacionales_en_export_manuf_pct REAL,
    participacion_cgv_hacia_atras_manuf_pct REAL,
    participacion_cgv_hacia_adelante_manuf_pct REAL,
    empresas_insumos_importados_pct REAL,
    insumos_origen_extranjero_pct REAL,
    empresas_exportadoras_directas_indirectas_pct REAL,
    ventas_exportadas_directamente_pct REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_ind_insumos (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    empresas_tecnologia_licenciada_extranjera_pct REAL,
    restricciones_export_materias_primas_criticas_n INTEGER,
    pagos_propiedad_intelectual_usd REAL,
    cobros_propiedad_intelectual_usd REAL,
    patentes_solicitudes_por_millon_hab REAL,
    disenos_industriales_residentes INTEGER,
    disenos_industriales_no_residentes INTEGER,
    familias_patentes_triadicas INTEGER,
    berd_financiado_exterior_pct REAL,
    cobertura_propiedad_intelectual_cobros_pagos REAL,
    importaciones_bienes_capital_usd REAL,
    exportaciones_bienes_capital_usd REAL,
    dependencia_neta_bienes_capital REAL,
    importaciones_semiconductores_usd REAL,
    exportaciones_semiconductores_usd REAL,
    dependencia_neta_semiconductores REAL,
    importaciones_tierras_raras_usd REAL,
    exportaciones_tierras_raras_usd REAL,
    dependencia_neta_tierras_raras REAL,
    importaciones_quimicos_basicos_usd REAL,
    exportaciones_quimicos_basicos_usd REAL,
    dependencia_neta_quimicos_basicos REAL,
    importaciones_metales_especiales_usd REAL,
    exportaciones_metales_especiales_usd REAL,
    dependencia_neta_metales_especiales REAL,
    exportaciones_bienes_cbam_usd REAL,
    exportaciones_bienes_cbam_pct REAL,
    bienes_capital_pct_importaciones REAL,
    cobertura_bienes_capital_x_m REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_ind_capacidad (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    utilizacion_capacidad_instalada_pct REAL,
    utilizacion_capacidad_manuf_eurostat_pct REAL,
    densidad_robots_por_1000_ocupados REAL,
    empresas_ia_procesos_produccion_pct REAL,
    empresas_robots_autonomos_ia_pct REAL,
    empresas_con_generador_pct REAL,
    electricidad_de_generador_propio_pct REAL,
    perdidas_por_cortes_electricos_pct_ventas REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_ind_ambiente (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    intensidad_energetica_industria_mj_usd REAL,
    energia_final_industria_tj REAL,
    energia_final_industria_electricidad_tj REAL,
    energia_final_industria_renovables_tj REAL,
    energia_final_industria_carbon_tj REAL,
    extraccion_agua_industria_pct REAL,
    extraccion_agua_industria_m3 REAL,
    co2_combustion_industrial_mt REAL,
    co2_procesos_industriales_mt REAL,
    gases_fluorados_procesos_industriales_mtco2e REAL,
    co2_cemento_t REAL,
    precio_carbono_ponderado_usd_t REAL,
    es_mercado_emisiones_ets INTEGER,
    tasa_uso_circular_materiales_pct REAL,
    residuos_manufactura_t REAL,
    raee_tasa_reciclaje_pct REAL,
    consumo_material_domestico_kg_usd REAL,
    aguas_residuales_industriales_tratadas_pct REAL,
    electrificacion_industria_pct REAL,
    renovables_directas_industria_pct REAL,
    carbon_industria_pct REAL,
    co2_industrial_total_mt REAL,
    co2_industrial_por_vam_kg_usd REAL,
    residuos_manufactura_kg_por_1000usd_vam REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_ind_innovacion (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    empresas_innovadoras_cooperan_universidades_pct REAL,
    pymes_innovadoras_cooperan_universidades_pct REAL,
    grandes_innovadoras_cooperan_universidades_pct REAL,
    herd_financiado_empresas_pct REAL,
    goverd_financiado_empresas_pct REAL,
    berd_pct_pib REAL,
    berd_manufactura_pct_berd REAL,
    investigadores_empresas_pct_total REAL,
    investigadores_id_por_millon REAL,
    tecnicos_id_por_millon REAL,
    empresas_gastan_id_pct REAL,
    empresas_innovacion_proceso_pct REAL,
    empresas_apoyo_publico_innovacion_pct REAL,
    pymes_apoyo_publico_innovacion_pct REAL,
    grandes_apoyo_publico_innovacion_pct REAL,
    berd_financiado_estado_pct REAL,
    apoyo_fiscal_id_pct_pib REAL,
    apoyo_directo_id_empresas_pct_pib REAL,
    brecha_cooperacion_universidad_grandes_pymes_pp REAL,
    brecha_apoyo_publico_grandes_pymes_pp REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_ind_tejido (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    pequenas_industrias_pct_va_industrial REAL,
    pequenas_industrias_con_credito_pct REAL,
    tasa_natalidad_empresas_manuf_pct REAL,
    tasa_mortalidad_empresas_manuf_pct REAL,
    empresas_alto_crecimiento_manuf_pct REAL,
    va_manuf_grandes_empresas_pct REAL,
    productividad_manuf_grandes_miles_eur REAL,
    productividad_manuf_pymes_10_49_miles_eur REAL,
    informalidad_empleo_manufactura_pct REAL,
    empleo_manufactura_miles REAL,
    horas_semanales_manufactura REAL,
    lesiones_fatales_manufactura_x100k REAL,
    lesiones_no_fatales_manufactura_x100k REAL,
    empresas_capacitacion_formal_pct REAL,
    trabajadores_con_capacitacion_formal_pct REAL,
    productividad_manuf_brecha_pymes_grandes_pct REAL,
    va_manuf_pymes_pct REAL,
    productividad_manuf_por_ocupado_usd2015 REAL,
    productividad_manuf_por_hora_usd2015 REAL,
    profesionales_pct_empleo_manuf REAL,
    tecnicos_pct_empleo_manuf REAL,
    oficiales_operarios_pct_empleo_manuf REAL,
    operadores_maquinas_pct_empleo_manuf REAL,
    ocupaciones_elementales_pct_empleo_manuf REAL,
    PRIMARY KEY (pais_id, anio)
);

CREATE TABLE hecho_pais_suicidio (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    sexo TEXT NOT NULL,
    suicidio_estandarizado_x100k REAL,
    suicidio_estandarizado_ic_bajo_x100k REAL,
    suicidio_estandarizado_ic_alto_x100k REAL,
    suicidio_crudo_oms_x100k REAL,
    PRIMARY KEY (pais_id, anio, sexo)
);

CREATE TABLE hecho_pais_suicidio_edad (
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    anio INTEGER NOT NULL,
    sexo TEXT NOT NULL,
    grupo_edad TEXT NOT NULL,
    suicidio_x100k REAL,
    PRIMARY KEY (pais_id, anio, sexo, grupo_edad)
);

CREATE TABLE hecho_subdivision_poblacion (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    anio INTEGER NOT NULL,
    habitantes INTEGER,
    varones INTEGER,
    mujeres INTEGER,
    PRIMARY KEY (subdivision_id, anio)
);

CREATE TABLE hecho_subdivision_economia (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    anio INTEGER NOT NULL,
    estado_dato TEXT,
    vab_total_mill_pesos_2004 REAL,
    pct_vab_adm_publica REAL,
    pct_vab_ensenanza_publica REAL,
    pct_vab_salud_publica REAL,
    pct_vab_hoteles REAL,
    pct_vab_restaurantes REAL,
    pct_vab_sector_publico REAL,
    pct_vab_turismo REAL,
    pbg_per_capita_pesos_2004 REAL,
    poblacion_implicita_vab REAL,
    PRIMARY KEY (subdivision_id, anio)
);

CREATE TABLE hecho_subdivision_vab_rama (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    anio INTEGER NOT NULL,
    estado_dato TEXT,
    rama_nro INTEGER NOT NULL REFERENCES dim_rama_cepal(rama_nro),
    vab_mill_pesos_2004 REAL,
    participacion_en_provincia REAL,
    PRIMARY KEY (subdivision_id, anio, rama_nro)
);

CREATE TABLE hecho_subdivision_hidrocarburos (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    anio INTEGER NOT NULL,
    petroleo_m3_convencional REAL,
    petroleo_m3_no_convencional REAL,
    petroleo_m3_total REAL,
    gas_miles_m3_convencional REAL,
    gas_miles_m3_no_convencional REAL,
    gas_miles_m3_total REAL,
    meses_con_dato INTEGER,
    PRIMARY KEY (subdivision_id, anio)
);

CREATE TABLE hecho_subdivision_agricultura (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    campania TEXT,
    anio_cosecha INTEGER NOT NULL,
    cultivo TEXT NOT NULL,
    sup_sembrada_ha INTEGER,
    sup_cosechada_ha INTEGER,
    produccion_tn INTEGER,
    rendimiento_kg_ha REAL,
    PRIMARY KEY (subdivision_id, anio_cosecha, cultivo)
);

CREATE TABLE hecho_subdivision_ganaderia (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    anio INTEGER NOT NULL,
    vacas REAL,
    vaquillonas REAL,
    novillos REAL,
    novillitos REAL,
    terneros REAL,
    terneras REAL,
    toros REAL,
    toritos INTEGER,
    bueyes TEXT,
    total_cabezas REAL,
    PRIMARY KEY (subdivision_id, anio)
);

CREATE TABLE hecho_subdivision_censo (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    anio_censo INTEGER NOT NULL,
    hogares INTEGER,
    habitantes INTEGER,
    pct_hogares_inquilino REAL,
    pct_hogares_otra_tenencia REAL,
    pct_hogares_prestada_o_cedida REAL,
    pct_hogares_propietario REAL,
    pct_hogares_agua_de_red REAL,
    pct_hogares_cloaca REAL,
    pct_hogares_gas_de_red REAL,
    pct_hogares_con_nbi REAL,
    pct_personas_escuela_asiste REAL,
    pct_personas_escuela_asistio REAL,
    pct_personas_escuela_nunca_asistio REAL,
    pct_personas_max_nivel_primario REAL,
    pct_personas_max_nivel_secundario REAL,
    pct_personas_max_nivel_sin_primario REAL,
    pct_personas_max_nivel_superior REAL,
    pct_personas_salud_obra_social_o_prepaga REAL,
    pct_personas_salud_sin_cobertura REAL,
    pct_personas_salud_solo_plan_estatal REAL,
    PRIMARY KEY (subdivision_id, anio_censo)
);

CREATE TABLE hecho_subdivision_turismo (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    anio INTEGER NOT NULL,
    pernoctes_no_residentes REAL,
    pernoctes_residentes REAL,
    pernoctes_total REAL,
    meses_con_dato INTEGER,
    localidades_relevadas INTEGER,
    viajeros_no_residentes REAL,
    viajeros_residentes REAL,
    viajeros_total REAL,
    PRIMARY KEY (subdivision_id, anio)
);

CREATE TABLE hecho_subdivision_clima (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    anio INTEGER NOT NULL,
    temperatura_media_c REAL,
    PRIMARY KEY (subdivision_id, anio)
);

CREATE TABLE hecho_subdivision_salud (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    anio INTEGER NOT NULL,
    pct_vacuna_srp_1ra_dosis_12_meses REAL,
    pct_vacuna_srp_2da_dosis_ingreso_escolar REAL,
    medicos INTEGER,
    medicos_cada_10000_hab REAL,
    PRIMARY KEY (subdivision_id, anio)
);

CREATE TABLE hecho_subdivision_empresas (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    anio INTEGER NOT NULL,
    empresas_con_empleados INTEGER,
    empresas_cada_1000_hab REAL,
    empresas_grandes_ind_com_serv REAL,
    empresas_medianas_ind_com_serv REAL,
    empresas_pequenas_ind_com_serv REAL,
    empresas_micro_ind_com_serv REAL,
    cep_empresas_con_empleados REAL,
    cep_locales_1_a_9_empleados REAL,
    cep_locales_10_a_49_empleados REAL,
    cep_locales_50_a_199_empleados REAL,
    cep_locales_200_a_499_empleados REAL,
    cep_locales_500_o_mas_empleados REAL,
    PRIMARY KEY (subdivision_id, anio)
);

CREATE TABLE hecho_subdivision_pymes (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    anio INTEGER NOT NULL,
    fecha_corte TEXT,
    pymes_total INTEGER,
    pymes_micro INTEGER,
    pymes_pequenas INTEGER,
    pymes_medianas_tramo1 INTEGER,
    pymes_medianas_tramo2 INTEGER,
    pymes_cada_1000_hab REAL,
    PRIMARY KEY (subdivision_id, anio)
);

CREATE TABLE hecho_subdivision_fiscal (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    anio INTEGER NOT NULL,
    recaudacion_propia_mill_pesos REAL,
    recaudacion_automotores_mill_pesos REAL,
    recaudacion_ingresos_brutos_mill_pesos REAL,
    recaudacion_inmobiliario_mill_pesos REAL,
    recaudacion_otros_mill_pesos REAL,
    recaudacion_sellos_mill_pesos REAL,
    pct_ingresos_brutos_en_total REAL,
    presion_tributaria_pct_pbg_estimado REAL,
    recaudacion_por_habitante_pesos_2024 REAL,
    alicuota_iibb_comercio_pct REAL,
    alicuota_iibb_industria_pct REAL,
    PRIMARY KEY (subdivision_id, anio)
);

CREATE TABLE hecho_subdivision_alicuota_iibb (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    anio INTEGER NOT NULL,
    actividad TEXT NOT NULL,
    alicuota_pct REAL,
    alicuota_texto TEXT,
    PRIMARY KEY (subdivision_id, anio, actividad)
);

CREATE TABLE hecho_subdivision_salarios (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    anio INTEGER NOT NULL,
    salario_promedio_mensual_pesos REAL,
    salario_promedio_mensual_pesos_2024 REAL,
    puestos_asalariados_privados_registrados REAL,
    PRIMARY KEY (subdivision_id, anio)
);

CREATE TABLE hecho_subdivision_canastas (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    anio INTEGER NOT NULL,
    cba_adulto_equivalente_pesos_estimado_por_region REAL,
    cbt_adulto_equivalente_pesos_estimado_por_region REAL,
    meses_con_dato INTEGER,
    cbt_hogar_tipo_4_personas_pesos_estimado_por_region REAL,
    PRIMARY KEY (subdivision_id, anio)
);

CREATE TABLE hecho_subdivision_pobreza (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    anio INTEGER NOT NULL,
    trimestres_con_dato INTEGER,
    pct_personas_pobres_estimado REAL,
    pct_personas_indigentes_estimado REAL,
    gini_ingreso_per_capita_familiar_estimado_grandes_ciudades REAL,
    casos_encuestados INTEGER,
    PRIMARY KEY (subdivision_id, anio)
);

CREATE TABLE hecho_subdivision_gobierno (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    anio INTEGER NOT NULL,
    familia_politica_gobierno TEXT,
    ganador_ultima_eleccion TEXT,
    anio_ultima_eleccion INTEGER,
    PRIMARY KEY (subdivision_id, anio)
);

CREATE TABLE hecho_subdivision_eleccion_gobernador (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    anio_eleccion INTEGER NOT NULL,
    lista_ganadora TEXT,
    pct_votos_ganador REAL,
    segunda_vuelta INTEGER,
    fuente TEXT,
    familia_politica TEXT,
    aclaracion TEXT,
    PRIMARY KEY (subdivision_id, anio_eleccion)
);

CREATE TABLE hecho_subdivision_legisladores (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    anio INTEGER NOT NULL,
    camara TEXT NOT NULL,
    bancas INTEGER,
    bancas_la_libertad_avanza INTEGER,
    bancas_pro_juntos_por_el_cambio INTEGER,
    bancas_izquierda INTEGER,
    bancas_otros INTEGER,
    bancas_partido_provincial INTEGER,
    bancas_peronismo INTEGER,
    bancas_radicalismo INTEGER,
    familia_mayoritaria TEXT,
    bloque_o_partido_mayoritario TEXT,
    PRIMARY KEY (subdivision_id, anio, camara)
);

CREATE TABLE hecho_subdivision_financiero (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    anio INTEGER NOT NULL,
    deuda_stock_mill_pesos REAL,
    deuda_gobierno_nacional_mill_pesos REAL,
    deuda_fffir_mill_pesos REAL,
    deuda_ffdp_mill_pesos REAL,
    deuda_bancos_mill_pesos REAL,
    deuda_consolidada_mill_pesos REAL,
    deuda_bonos_mill_pesos REAL,
    deuda_organismos_internacionales_mill_pesos REAL,
    servicio_deuda_amortizacion_mill_pesos REAL,
    servicio_deuda_intereses_mill_pesos REAL,
    PRIMARY KEY (subdivision_id, anio)
);

CREATE TABLE hecho_subdivision_finanzas_publicas (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    anio INTEGER NOT NULL,
    ingresos_corrientes_mill_pesos REAL,
    tributarios_mill_pesos REAL,
    tributarios_origen_provincial_mill_pesos REAL,
    tributarios_origen_nacional_mill_pesos REAL,
    coparticipacion_neta_mill_pesos REAL,
    contribuciones_seguridad_social_mill_pesos REAL,
    regalias_mill_pesos REAL,
    transferencias_corrientes_recibidas_mill_pesos REAL,
    gasto_corriente_mill_pesos REAL,
    gasto_personal_mill_pesos REAL,
    intereses_deuda_mill_pesos REAL,
    transferencias_capital_recibidas_mill_pesos REAL,
    inversion_real_directa_mill_pesos REAL,
    ingresos_totales_mill_pesos REAL,
    gasto_total_mill_pesos REAL,
    resultado_financiero_mill_pesos REAL,
    PRIMARY KEY (subdivision_id, anio)
);

CREATE TABLE hecho_subdivision_ambiental (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    anio INTEGER NOT NULL,
    emisiones_gei_per_capita_tco2e REAL,
    emisiones_gei_total_tco2e REAL,
    emisiones_gei_electricidad_tco2e REAL,
    emisiones_gei_industria_tco2e REAL,
    emisiones_gei_transporte_tco2e REAL,
    emisiones_gei_edificios_tco2e REAL,
    emisiones_gei_agro_tco2e REAL,
    emisiones_gei_residuos_tco2e REAL,
    PRIMARY KEY (subdivision_id, anio)
);

CREATE TABLE hecho_subdivision_tecnologia (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    anio INTEGER NOT NULL,
    internet_fijo_accesos_x100_hogares REAL,
    internet_fijo_accesos_x100_hab REAL,
    internet_fijo_trimestre INTEGER,
    PRIMARY KEY (subdivision_id, anio)
);

CREATE VIEW v_pais AS
SELECT p.pais_id, p.iso3, p.iso2, p.iso_numerico, p.nombre_es, p.nombre_en, p.nombre_oficial_en,
       COALESCE(r1.nombre_es, r2.nombre_es, r3.nombre_es) AS continente,
       CASE WHEN r3.nivel = 2 THEN r3.nombre_es WHEN r2.nivel = 2 THEN r2.nombre_es END AS subregion,
       CASE WHEN r3.nivel = 3 THEN r3.nombre_es END AS region_intermedia,
       b.nombre_es AS region_bm, i.nombre_es AS nivel_ingreso, p.capital, p.latitud_capital, p.longitud_capital,
       p.tipo_entidad, p.es_miembro_onu, s.iso3 AS soberano_iso3, p.en_panel_bm,
       (SELECT COUNT(*) FROM dim_subdivision d WHERE d.pais_id = p.pais_id AND d.nivel = 1 AND d.es_iso_3166_2 = 1) AS n_subdivisiones_nivel1
FROM dim_pais p
LEFT JOIN dim_region_geografica r3 ON r3.region_geografica_id = p.region_geografica_id
LEFT JOIN dim_region_geografica r2 ON r2.region_geografica_id = r3.region_padre_id
LEFT JOIN dim_region_geografica r1 ON r1.region_geografica_id = r2.region_padre_id
LEFT JOIN dim_region_bm b ON b.region_bm_codigo = p.region_bm_codigo
LEFT JOIN dim_nivel_ingreso i ON i.nivel_ingreso_codigo = p.nivel_ingreso_codigo
LEFT JOIN dim_pais s ON s.pais_id = p.pais_soberano_id;

CREATE VIEW v_subdivision AS
SELECT d.subdivision_id, p.iso3, p.nombre_es AS pais, d.codigo, d.nombre, d.nombre_es, d.tipo_es, d.nivel,
       padre.codigo AS codigo_padre, r.nombre AS region_subnacional, d.latitud, d.longitud,
       d.es_iso_3166_2, eq.iso3 AS tambien_es_pais_iso3
FROM dim_subdivision d
JOIN dim_pais p ON p.pais_id = d.pais_id
LEFT JOIN dim_subdivision padre ON padre.subdivision_id = d.subdivision_padre_id
LEFT JOIN dim_region_subnacional r ON r.region_subnacional_id = d.region_subnacional_id
LEFT JOIN dim_pais eq ON eq.pais_id = d.pais_equivalente_id;

CREATE VIEW v_pais_membresia_anual AS
WITH RECURSIVE anios(anio) AS (SELECT 1945 UNION ALL SELECT anio + 1 FROM anios WHERE anio < CAST(strftime('%Y', 'now') AS INTEGER))
SELECT m.pais_id, a.anio, m.organizacion_codigo, o.tipo, m.estado
FROM rel_pais_organizacion m
JOIN dim_organizacion o ON o.organizacion_codigo = m.organizacion_codigo
JOIN anios a ON a.anio >= m.anio_ingreso AND (m.anio_salida IS NULL OR a.anio < m.anio_salida);

CREATE VIEW v_vab_provincia_grupo AS
SELECT v.subdivision_id, v.anio, v.estado_dato, r.grupo_sector,
       SUM(v.vab_mill_pesos_2004) AS vab_mill_pesos_2004,
       ROUND(SUM(v.participacion_en_provincia), 4) AS participacion_en_provincia
FROM hecho_subdivision_vab_rama v JOIN dim_rama_cepal r ON r.rama_nro = v.rama_nro
GROUP BY v.subdivision_id, v.anio, v.estado_dato, r.grupo_sector;

CREATE VIEW v_control_poblacion_pais_vs_subdivisiones AS
SELECT p.iso3, h.anio, h.poblacion AS poblacion_banco_mundial, SUM(s.habitantes) AS suma_subdivisiones,
       ROUND(100.0 * SUM(s.habitantes) / h.poblacion - 100, 2) AS diferencia_pct
FROM hecho_subdivision_poblacion s
JOIN dim_subdivision d ON d.subdivision_id = s.subdivision_id
JOIN dim_pais p ON p.pais_id = d.pais_id
JOIN hecho_pais_anual h ON h.pais_id = p.pais_id AND h.anio = s.anio
GROUP BY p.iso3, h.anio, h.poblacion;

CREATE VIEW v_pais_migracion_anual AS
SELECT p.iso3, m.pais_id, m.anio, m.saldo_migratorio_neto, h.poblacion,
       ROUND(1000.0 * m.saldo_migratorio_neto / h.poblacion, 3) AS tasa_migracion_neta_x1000,
       m.stock_migrantes_pct_poblacion, m.remesas_recibidas_usd, m.remesas_recibidas_pct_pib,
       m.remesas_enviadas_usd, ROUND(100.0 * m.remesas_enviadas_usd / f.pib_usd, 4) AS remesas_enviadas_pct_pib,
       m.remesas_recibidas_usd - m.remesas_enviadas_usd AS remesas_netas_usd
FROM hecho_pais_migracion_anual m
JOIN dim_pais p ON p.pais_id = m.pais_id
LEFT JOIN hecho_pais_anual h ON h.pais_id = m.pais_id AND h.anio = m.anio
LEFT JOIN hecho_pais_financiero_deuda f ON f.pais_id = m.pais_id AND f.anio = m.anio;

CREATE VIEW v_pais_financiero_deuda AS
SELECT p.iso3, f.*,
       ROUND(100.0 * COALESCE(f.deuda_externa_usd, f.deuda_externa_ids_usd) / f.pib_usd, 2) AS deuda_externa_pct_pib,
       ROUND(100.0 * f.reservas_internacionales_usd / COALESCE(f.deuda_externa_usd, f.deuda_externa_ids_usd), 2)
           AS reservas_pct_deuda_externa,
       ROUND(100.0 * f.prestamos_comprometidos_usd / f.pib_usd, 3) AS prestamos_comprometidos_pct_pib,
       ROUND(100.0 * f.credito_fmi_usd / f.pib_usd, 3) AS credito_fmi_pct_pib,
       ROUND(100.0 * f.servicio_deuda_publica_usd / f.pib_usd, 3) AS servicio_deuda_publica_pct_pib
FROM hecho_pais_financiero_deuda f
JOIN dim_pais p ON p.pais_id = f.pais_id;

CREATE VIEW v_pais_capital_social AS
SELECT p.iso3, c.*,
       ROUND((c.desconfianza_poder_judicial_pct + c.desconfianza_partidos_congreso_pct) / 2.0, 1)
           AS desconfianza_instituciones_pct
FROM hecho_pais_capital_social c
JOIN dim_pais p ON p.pais_id = c.pais_id;

CREATE VIEW v_pais_diversidad_cultural AS
WITH grupos AS (
    SELECT pais_id, codigo_gec, dimension, SUM(poblacion_pct) AS pct_cubierta,
           1 - SUM(poblacion_pct * poblacion_pct) / 10000.0 AS fragmentacion
    FROM rel_pais_composicion
    WHERE poblacion_pct IS NOT NULL
    GROUP BY pais_id, codigo_gec, dimension
), indices AS (
    SELECT pais_id, codigo_gec,
           MAX(CASE WHEN dimension = 'etnia' AND pct_cubierta <= 101 THEN ROUND(fragmentacion, 4) END)
               AS indice_fragmentacion_etnica_0_1,
           MAX(CASE WHEN dimension = 'idioma' AND pct_cubierta <= 101 THEN ROUND(fragmentacion, 4) END)
               AS indice_fragmentacion_linguistica_0_1,
           MAX(CASE WHEN dimension = 'religion' AND pct_cubierta <= 101 THEN ROUND(fragmentacion, 4) END)
               AS indice_fragmentacion_religiosa_0_1,
           MAX(CASE WHEN dimension = 'etnia' THEN ROUND(pct_cubierta, 1) END) AS pct_composicion_etnica_cubierta,
           MAX(CASE WHEN dimension = 'idioma' THEN ROUND(pct_cubierta, 1) END) AS pct_composicion_linguistica_cubierta
    FROM grupos GROUP BY pais_id, codigo_gec
), constitucion AS (
    SELECT * FROM hecho_pais_diversidad_cultural c
    WHERE anio = (SELECT MAX(anio) FROM hecho_pais_diversidad_cultural x WHERE x.pais_id = c.pais_id)
), indigena AS (
    SELECT * FROM hecho_pais_poblacion_indigena i
    WHERE decada_censal = (SELECT MAX(decada_censal) FROM hecho_pais_poblacion_indigena x WHERE x.pais_id = i.pais_id)
)
SELECT p.iso3, p.pais_id, i.codigo_gec, i.indice_fragmentacion_etnica_0_1, i.indice_fragmentacion_linguistica_0_1,
       i.indice_fragmentacion_religiosa_0_1, i.pct_composicion_etnica_cubierta,
       i.pct_composicion_linguistica_cubierta, c.anio AS anio_constitucion_ccp,
       c.es_proteccion_lenguas_constitucion, c.es_derechos_indigenas_constitucion,
       c.es_derechos_culturales_constitucion, ind.decada_censal, ind.poblacion_indigena_pct
FROM dim_pais p
LEFT JOIN indices i ON i.pais_id = p.pais_id
LEFT JOIN constitucion c ON c.pais_id = p.pais_id
LEFT JOIN indigena ind ON ind.pais_id = p.pais_id
WHERE i.pais_id IS NOT NULL OR c.pais_id IS NOT NULL OR ind.pais_id IS NOT NULL;

CREATE VIEW v_pais_salud_cronica AS
SELECT p.iso3, s.*, ROUND(100000.0 * s.avad_total / h.poblacion, 0) AS avad_x100k
FROM hecho_pais_salud_cronica s
JOIN dim_pais p ON p.pais_id = s.pais_id
LEFT JOIN hecho_pais_anual h ON h.pais_id = s.pais_id AND h.anio = s.anio;

CREATE VIEW v_pais_indicadores_sociales AS
WITH claves AS (
    SELECT pais_id, anio FROM hecho_pais_educacion UNION SELECT pais_id, anio FROM hecho_pais_digital_ocio
    UNION SELECT pais_id, anio FROM hecho_pais_empleo_sectorial UNION SELECT pais_id, anio FROM hecho_pais_gasto_cultura
    UNION SELECT pais_id, anio FROM hecho_pais_deporte_olimpico UNION SELECT pais_id, anio FROM hecho_pais_consolas_comercio
)
SELECT p.iso3, p.nombre_es AS pais, k.anio,
       e.alfabetizacion_adultos_pct, e.alfabetizacion_jovenes_15_24_pct,
       ROUND(e.alfabetizacion_adultos_hombres_pct - e.alfabetizacion_adultos_mujeres_pct, 2)
           AS brecha_alfabetizacion_hombres_menos_mujeres_pp,
       e.nivel_alcanzado_secundaria_alta_pct, e.nivel_alcanzado_licenciatura_pct,
       e.escolaridad_promedio_25mas_anios, e.escolaridad_esperada_anios,
       d.usa_redes_sociales_16_74_pct, d.compro_online_videojuegos_software_16_74_pct,
       ROUND(100.0 * s.empleo_construccion_modelado_miles_personas / s.empleo_total_modelado_miles_personas, 3)
           AS empleo_construccion_pct,
       CASE WHEN COALESCE(s.empleo_artes_espectaculos_miles_personas,
                          s.empleo_bibliotecas_museos_patrimonio_miles_personas) IS NOT NULL
            THEN ROUND(100.0 * (COALESCE(s.empleo_artes_espectaculos_miles_personas, 0)
                                + COALESCE(s.empleo_bibliotecas_museos_patrimonio_miles_personas, 0))
                       / s.empleo_total_encuesta_miles_personas, 3) END AS empleo_cultura_pct,
       ROUND(100.0 * s.empleo_juegos_azar_apuestas_miles_personas / s.empleo_total_encuesta_miles_personas, 3)
           AS empleo_juegos_azar_apuestas_pct,
       g.gasto_recreacion_cultura_religion_pct_pib, g.gasto_servicios_culturales_pct_pib,
       g.gasto_servicios_culturales_gob_central_pct_pib, g.fuente_gobierno_general,
       o.juegos_olimpicos, o.atletas_participantes, o.medallas_oro + o.medallas_plata + o.medallas_bronce AS medallas_total,
       ROUND(1e6 * (o.medallas_oro + o.medallas_plata + o.medallas_bronce) / h.poblacion, 3) AS medallas_por_millon_hab,
       ROUND(100.0 * o.atletas_mujeres / o.atletas_participantes, 1) AS atletas_mujeres_pct,
       c.importaciones_consolas_usd, ROUND(c.importaciones_consolas_usd / h.poblacion, 3) AS importaciones_consolas_usd_por_hab,
       c.importaciones_consolas_usd - COALESCE(c.exportaciones_consolas_usd, 0) AS importaciones_netas_consolas_usd
FROM claves k
JOIN dim_pais p ON p.pais_id = k.pais_id
LEFT JOIN hecho_pais_educacion e ON e.pais_id = k.pais_id AND e.anio = k.anio
LEFT JOIN hecho_pais_digital_ocio d ON d.pais_id = k.pais_id AND d.anio = k.anio
LEFT JOIN hecho_pais_empleo_sectorial s ON s.pais_id = k.pais_id AND s.anio = k.anio
LEFT JOIN hecho_pais_gasto_cultura g ON g.pais_id = k.pais_id AND g.anio = k.anio
LEFT JOIN hecho_pais_deporte_olimpico o ON o.pais_id = k.pais_id AND o.anio = k.anio
LEFT JOIN hecho_pais_consolas_comercio c ON c.pais_id = k.pais_id AND c.anio = k.anio
LEFT JOIN hecho_pais_anual h ON h.pais_id = k.pais_id AND h.anio = k.anio;

CREATE VIEW v_subdivision_financiero AS
SELECT s.codigo, s.nombre, d.*,
       ROUND(100.0 * (d.servicio_deuda_amortizacion_mill_pesos + d.servicio_deuda_intereses_mill_pesos)
             / f.ingresos_corrientes_mill_pesos, 2) AS servicio_deuda_pct_ingresos_corrientes,
       ROUND(100.0 * f.intereses_deuda_mill_pesos / f.ingresos_corrientes_mill_pesos, 2)
           AS intereses_pct_ingresos_corrientes,
       ROUND(100.0 * d.deuda_stock_mill_pesos / f.ingresos_totales_mill_pesos, 1) AS deuda_pct_ingresos_totales
FROM hecho_subdivision_financiero d
JOIN dim_subdivision s ON s.subdivision_id = d.subdivision_id
LEFT JOIN hecho_subdivision_finanzas_publicas f ON f.subdivision_id = d.subdivision_id AND f.anio = d.anio;

CREATE VIEW v_subdivision_federalismo_fiscal AS
SELECT s.codigo, s.nombre, f.subdivision_id, f.anio,
       ROUND(100.0 * f.tributarios_origen_nacional_mill_pesos / f.ingresos_totales_mill_pesos, 1)
           AS pct_ingresos_por_transferencias_automaticas,
       ROUND(100.0 * f.tributarios_origen_provincial_mill_pesos / f.gasto_total_mill_pesos, 1)
           AS indice_autonomia_financiera_subnacional,
       ROUND(100.0 * (f.transferencias_corrientes_recibidas_mill_pesos + f.transferencias_capital_recibidas_mill_pesos)
             / f.gasto_total_mill_pesos, 1) AS transferencias_discrecionales_pct_gasto,
       ROUND(100.0 * f.regalias_mill_pesos / f.ingresos_totales_mill_pesos, 1) AS regalias_pct_ingresos,
       ROUND(100.0 * f.resultado_financiero_mill_pesos / f.ingresos_totales_mill_pesos, 1)
           AS resultado_financiero_pct_ingresos
FROM hecho_subdivision_finanzas_publicas f
JOIN dim_subdivision s ON s.subdivision_id = f.subdivision_id;

CREATE VIEW v_pais_anual AS
SELECT v.iso3, v.nombre_es AS pais, v.continente, v.region_bm, v.nivel_ingreso, h.anio, h.poblacion, h.pib_pc_ppp, h.esperanza_vida, h.mortalidad_infantil, h.camas_hospital_x1000, h.medicos_x1000, h.suicidio_total_x100k, h.suicidio_hombres_x100k, h.suicidio_mujeres_x100k, h.gasto_salud_pct_pib, h.gasto_salud_pct_gasto_pub, h.gasto_educacion_pct_pib, h.tipo_cambio_lcu_por_usd, h.ppa_lcu_por_usd_intl, h.gini, h.ingreso_decil1_pct, h.ingreso_quintil1_pct, h.ingreso_quintil2_pct, h.ingreso_quintil3_pct, h.ingreso_quintil4_pct, h.ingreso_quintil5_pct, h.ingreso_decil10_pct, h.lorenz_acum_10, h.lorenz_acum_20, h.lorenz_acum_40, h.lorenz_acum_60, h.lorenz_acum_80, h.lorenz_acum_90, h.gini_aprox_desde_lorenz, h.ratio_quintil5_quintil1, h.ratio_palma, h.dieta_saludable_lcu_dia, h.dieta_saludable_ppa_dia, h.pct_no_puede_pagar_dieta_saludable, h.dieta_saludable_usd_mes, h.dieta_saludable_lcu_mes, h.salario_promedio_mensual_lcu, h.salario_promedio_mensual_usd, h.salario_promedio_mensual_ppa, h.felicidad, h.felicidad_ranking, h.momentum_onu, h.tasa_neta_reproduccion_onu, h.emigrantes, h.emigrantes_pct_poblacion, h.razon_emigrantes_inmigrantes, h.edad_emancipacion_anios, h.edad_emancipacion_hombres_anios, h.edad_emancipacion_mujeres_anios, r.n_igos_cow_total, r.n_acuerdos_comerciales_en_vigor, r.n_aliados_defensa, r.n_aliados_cualquier_pacto, n0.saldo_migratorio_neto, n0.stock_migrantes_pct_poblacion, n0.remesas_recibidas_usd, n0.remesas_recibidas_pct_pib, n0.remesas_enviadas_usd, n1.emisiones_gei_per_capita_tco2e, n1.emisiones_gei_total_mtco2e, n1.emisiones_co2_per_capita_tco2e, n1.energia_renovable_pct_consumo_final, n1.electricidad_renovable_pct, n1.electricidad_hidro_pct, n1.electricidad_solar_eolica_pct, n1.personas_afectadas_desastres_climaticos, n1.muertes_desastres_climaticos, n2.confianza_interpersonal_pct, n2.desconfianza_poder_judicial_pct, n2.desconfianza_partidos_congreso_pct, n2.confianza_policia_pct, n2.confianza_interpersonal_wvs_pct, n2.indice_sociedad_civil_0_1, n2.sociedad_civil_participacion_vdem, n3.es_proteccion_lenguas_constitucion, n3.es_derechos_indigenas_constitucion, n3.es_derechos_culturales_constitucion, n4.indice_control_corrupcion, n4.indice_control_corrupcion_0_100, n4.indice_estado_derecho, n4.indice_estado_derecho_0_100, n4.estabilidad_politica_ausencia_violencia, n4.efectividad_gobierno, n4.calidad_regulatoria, n4.voz_rendicion_cuentas, n4.veto_players_count, n4.indice_democracia_electoral_0_1, n4.indice_democracia_liberal_0_1, n4.indice_estado_derecho_vdem_0_1, n4.indice_corrupcion_politica_vdem_0_1, n4.restricciones_judiciales_ejecutivo_0_1, n4.restricciones_legislativas_ejecutivo_0_1, n5.pib_usd, n5.deuda_externa_ids_usd, n5.deuda_externa_pct_ingreso_nacional, n5.deuda_externa_corto_plazo_pct, n5.servicio_deuda_pct_exportaciones, n5.servicio_deuda_pct_ingreso_nacional, n5.deuda_gobierno_central_pct_pib, n5.intereses_pct_ingresos_fiscales, n5.reservas_internacionales_usd, n5.reservas_internacionales_meses_importacion, n5.deuda_externa_usd, n5.prestamos_comprometidos_usd, n5.prestamos_comprometidos_multilaterales_usd, n5.prestamos_comprometidos_bilaterales_usd, n5.prestamos_comprometidos_privados_usd, n5.desembolsos_deuda_publica_usd, n5.servicio_deuda_publica_usd, n5.credito_fmi_usd, n5.spread_embi_pb, n5.spread_embi_meses, n6.diabetes_prevalencia_pct, n6.mortalidad_ent_30_70_pct, n6.muertes_ent_pct, n6.hipertension_prevalencia_pct, n6.obesidad_adultos_pct, n6.avad_total, n7.banda_ancha_fija_x100, n7.usuarios_internet_pct, n7.gasto_en_i_d_pct_pib, n7.hogares_con_conectividad_pct, n8.crecimiento_poblacion_pct, n8.natalidad_x1000, n8.mortalidad_general_x1000, n8.fecundidad_hijos_por_mujer, n8.esperanza_vida_hombres_anios, n8.esperanza_vida_mujeres_anios, n8.supervivencia_hasta_65_hombres_pct, n8.supervivencia_hasta_65_mujeres_pct, n8.mortalidad_menores_5_por_1000_nacidos, n8.mortalidad_neonatal_por_1000_nacidos, n9.crecimiento_pib_pct, n9.crecimiento_pib_pc_pct, n9.ingreso_nacional_pc_atlas_usd, n9.ingreso_nacional_pc_ppa, n9.consumo_hogares_pc_usd_constantes_2015, n9.ingreso_medio_encuesta_ppa_dia, n9.ingreso_mediano_encuesta_ppa_dia, n9.encuesta_mide, n9.encuesta_cobertura, n10.afiliacion_sindical_pct, n10.cobertura_negociacion_colectiva_pct, n10.incumplimiento_libertad_sindical_0_10, n11.suscripciones_celular_x100_hab, n11.importaciones_autos_usd, n11.importaciones_autos_unidades, n11.importaciones_celulares_usd, n11.importaciones_celulares_unidades, n12.farmaceuticos_cada_10000_hab, n12.farmaceuticos_total, n13.n_conflictos_interestatales, n13.n_conflictos_intraestatales, n13.n_conflictos_extrasistemicos, n13.n_conflictos_no_estatales, n13.n_violencia_unilateral, n13.muertes_conflictos_armados, n14.multimillonarios_forbes, n15.pob_0_14_pct, n15.pob_15_64_pct, n15.pob_65_mas_pct, n15.pob_80_mas_pct, n15.edad_mediana_anios, n15.indice_envejecimiento, n15.dependencia_total_pct, n15.dependencia_jovenes_pct, n15.dependencia_mayores_pct, n15.razon_soporte_potencial, n15.es_ventana_demografica, n15.cambio_proporcion_edad_activa_pct, n15.momentum_keyfitz, n15.indice_renovacion_activa, n15.poblacion_mujeres_pct, n15.razon_masculinidad_total, n15.razon_masculinidad_0_14, n15.razon_masculinidad_15_49, n15.razon_masculinidad_65_mas, n15.razon_sexos_nacimiento, n15.razon_sexos_20, n15.razon_sexos_40, n15.razon_sexos_60, n15.razon_sexos_80, n16.edad_media_maternidad_anios, n16.fecundidad_adolescente_x1000, n16.tasa_bruta_reproduccion, n16.tasa_neta_reproduccion, n16.fecundidad_deseada_hijos_por_mujer, n16.brecha_fecundidad_observada_menos_deseada, n16.edad_media_primer_matrimonio_mujeres_anios, n16.edad_media_primer_matrimonio_hombres_anios, n16.mujeres_15_19_unidas_pct, n16.mujeres_25_29_unidas_pct, n16.mujeres_45_49_unidas_pct, n16.mujeres_unidas_antes_18_pct, n16.mujeres_unidas_antes_15_pct, n16.tasa_nupcialidad_x1000, n16.nacimientos_fuera_matrimonio_pct, n16.hogares_unipersonales_pct, n16.hogares_pareja_sola_pct, n16.hogares_pareja_con_hijos_pct, n16.hogares_monoparentales_pct, n16.hogares_familia_extendida_pct, n16.hogares_no_familiares_pct, n16.ninos_con_un_solo_progenitor_pct, n16.anticoncepcion_cualquier_metodo_pct, n16.anticoncepcion_moderna_pct, n16.demanda_planificacion_satisfecha_pct, n16.necesidad_insatisfecha_anticoncepcion_pct, n16.mujeres_deciden_salud_reproductiva_pct, n17.mortalidad_infantil_hombres_x1000, n17.mortalidad_infantil_mujeres_x1000, n17.mortalidad_menores_5_hombres_x1000, n17.mortalidad_menores_5_mujeres_x1000, n17.razon_sobremortalidad_masculina_menores_5, n17.mortalidad_adulta_15_60_hombres_x1000, n17.mortalidad_adulta_15_60_mujeres_x1000, n17.razon_sobremortalidad_masculina_15_60, n17.esperanza_vida_65_anios, n17.esperanza_vida_65_hombres_anios, n17.esperanza_vida_65_mujeres_anios, n17.brecha_esperanza_vida_65_mujeres_menos_hombres_anios, n17.esperanza_vida_80_anios, n17.esperanza_vida_80_hombres_anios, n17.esperanza_vida_80_mujeres_anios, n17.edad_mediana_muerte_anios, n17.rango_intercuartil_edad_muerte_anios, n17.dispersion_edad_muerte_anios, n17.entropia_keyfitz, n17.entropia_keyfitz_hombres, n17.entropia_keyfitz_mujeres, n17.gini_duracion_vida_hombres, n17.gini_duracion_vida_mujeres, n17.edad_modal_muerte_hombres_anios, n17.edad_modal_muerte_mujeres_anios, n18.stock_inmigrantes, n18.refugiados_acogidos, n18.refugiados_acogidos_x1000, n18.refugiados_originarios, n18.refugiados_originarios_x1000, n18.desplazados_internos_conflicto, n18.desplazados_internos_conflicto_x1000, n18.nuevos_desplazamientos_conflicto, n18.nuevos_desplazamientos_desastres, n18.volatilidad_migratoria_10a, n19.poblacion_urbana_pct, n19.poblacion_urbana_degurba_pct, n19.crecimiento_urbano_pct, n19.primacia_ciudad_mayor_pct_urbana, n19.primacia_ciudad_mayor_degurba_pct_urbana, n19.poblacion_aglomeraciones_1m_pct, n19.densidad_hab_km2, n19.poblacion_urbana_en_tugurios_pct, n19.poblacion_rural, n19.crecimiento_rural_pct, n19.cambio_poblacion_rural_10a_pct, n19.es_despoblamiento_rural, n20.ninis_15_24_pct, n20.ninis_15_24_hombres_pct, n20.ninis_15_24_mujeres_pct, n20.desempleo_15_24_pct, n20.actividad_15_24_pct, n20.actividad_55_64_pct, n20.actividad_65_mas_pct, n20.anios_vida_activa_despues_65, n20.anios_retiro_esperados_despues_65, n21.nacimientos_registrados_pct, n21.nacimientos_registrados_urbano_pct, n21.nacimientos_registrados_rural_pct, n21.brecha_registro_nacimientos_urbano_rural_pp, n21.defunciones_registradas_pct, n21.es_censo_reciente, n21.spi_censo_poblacion_disponible_0_1, n21.spi_registro_civil_crvs_0_1, n21.spi_encuesta_salud_demografia_0_1, n21.spi_indice_censos_0_1, n21.spi_pilar_fuentes_datos_0_100, n21.spi_datos_geoespaciales_nivel1_0_1, n22.hale_nacer_anios, n22.hale_nacer_hombres_anios, n22.hale_nacer_mujeres_anios, n22.hale_60_anios, n22.esperanza_vida_oms_nacer_anios, n22.mortalidad_adultos_15_60_x1000, n22.muertes_lesiones_pct, n22.mortalidad_transito_x100k, n22.mortalidad_materna_x100k_nacidos, n22.mortinatalidad_x1000_nacimientos, n22.bajo_peso_al_nacer_pct, n22.parto_asistido_personal_calificado_pct, n22.control_prenatal_4_visitas_pct, n22.mortalidad_ent_estandarizada_x100k, n22.tabaquismo_estandarizado_pct, n22.inactividad_fisica_adultos_pct, n22.incidencia_tuberculosis_x100k, n22.mortalidad_tuberculosis_vih_negativos_x100k, n22.nuevas_infecciones_vih_x1000_no_infectados, n22.incidencia_malaria_x1000_en_riesgo, n22.hepatitis_b_prevalencia_menores_5_pct, n22.personas_requieren_intervenciones_etd, n22.casos_sarampion_notificados, n22.muertes_transmisibles_maternas_nutricionales_pct, n23.lesiones_fatales_trabajo_migrantes_x100k, n23.alcohol_litros_puros_per_capita, n23.psiquiatras_x100k, n23.camas_salud_mental_hospital_general_x100k, n23.camas_hospital_psiquiatrico_x100k, n23.violencia_pareja_ultimo_anio_mujeres_pct, n24.uhc_subindice_ent, n24.indice_cobertura_uhc, n24.uhc_subindice_materno_infantil, n24.uhc_subindice_infecciosas, n24.uhc_subindice_capacidad_acceso, n24.gasto_bolsillo_pct_gasto_salud, n24.gasto_salud_per_capita_usd, n24.gasto_catastrofico_10_pct_poblacion, n24.gasto_catastrofico_25_pct_poblacion, n24.riesgo_gasto_catastrofico_cirugia_pct, n24.camas_hospital_oms_x10000, n24.tomografos_x_millon, n24.resonadores_x_millon, n24.procedimientos_quirurgicos_x100k, n24.enfermeria_parteria_x10000, n24.cirujanos_especialistas_x100k, n24.tecnicos_laboratorio, n24.trabajadores_salud_ambiental_ocupacional, n24.cesareas_pct, n25.spar_totl_promedio_15_capacidades, n25.spar_c01_instrumentos_legales, n25.spar_c02_coordinacion_cne, n25.spar_c03_financiamiento, n25.spar_c04_laboratorio, n25.spar_c04_1_transporte_muestras, n25.spar_c04_2_bioseguridad_laboratorio, n25.spar_c04_3_calidad_laboratorio, n25.spar_c04_4_modalidades_diagnostico, n25.spar_c04_5_red_diagnostica, n25.spar_c05_vigilancia, n25.spar_c05_1_alerta_temprana, n25.spar_c05_2_gestion_eventos, n25.spar_c06_recursos_humanos, n25.spar_c07_gestion_emergencias, n25.spar_c07_3_logistica_suministros, n25.spar_c08_prestacion_servicios, n25.spar_c08_3_continuidad_servicios_esenciales, n25.spar_c09_prevencion_control_infecciones, n25.spar_c09_2_vigilancia_iaas, n25.spar_c10_comunicacion_riesgos, n25.spar_c11_puntos_entrada, n25.spar_c12_zoonosis, n25.spar_c13_inocuidad_alimentos, n25.spar_c14_eventos_quimicos, n25.spar_c15_emergencias_radiologicas, n25.spar_1ra_edicion_promedio_13_capacidades, n25.rsi_cuestionario_2010_2017_promedio, n26.ram_e_coli_resistente_cefalosporinas_pct, n26.ram_staphylococcus_meticilino_resistente_pct, n26.vacuna_dtp3_pct, n26.vacuna_sarampion_1ra_dosis_pct, n26.vacuna_sarampion_2da_dosis_pct, n26.vacuna_neumococo_pct, n26.vacuna_hepatitis_b3_pct, n26.vacuna_rotavirus_pct, n26.vacuna_bcg_pct, n26.vacuna_vph_ninas_pct, n26.es_insulina_disponible_sector_publico, n26.es_estatinas_disponibles_sector_publico, n26.es_morfina_oral_disponible_sector_publico, n26.es_metformina_disponible_sector_publico, n27.gasto_catastrofico_10_rural_pct, n27.gasto_catastrofico_10_urbano_pct, n27.retraso_crecimiento_quintil_mas_pobre_pct, n27.retraso_crecimiento_quintil_mas_rico_pct, n27.retraso_crecimiento_rural_pct, n27.retraso_crecimiento_urbano_pct, n27.agua_basica_urbana_pct, n27.agua_basica_rural_pct, n27.saneamiento_basico_urbano_pct, n27.saneamiento_basico_rural_pct, n27.retraso_crecimiento_menores_5_pct, n27.emaciacion_menores_5_pct, n27.sobrepeso_menores_5_pct, n27.sobrepeso_mujeres_adultas_pct, n27.anemia_mujeres_15_49_pct, n27.subalimentacion_pct, n27.inseguridad_alimentaria_moderada_grave_pct, n27.agua_basica_pct, n27.agua_gestion_segura_pct, n27.saneamiento_basico_pct, n27.saneamiento_gestion_segura_pct, n27.higiene_basica_pct, n27.mortalidad_wash_inseguro_x100k, n27.lesiones_fatales_trabajo_x100k, n27.lesiones_no_fatales_trabajo_x100k, n27.mortalidad_intoxicacion_no_intencional_x100k, n28.pm25_exposicion_media_ugm3, n28.pm25_exposicion_urbana_ugm3, n28.mortalidad_contaminacion_aire_estandarizada_x100k, n28.combustibles_limpios_cocina_pct, n28.mortalidad_desastres_x100k, n28.dias_indice_calor_mayor_35, n28.grados_dia_refrigeracion, n28.muertes_rabia_humana, n28.es_endemica_leishmaniasis_visceral, n28.es_endemica_taenia_solium, n29.causas_muerte_mal_definidas_pct, n29.disponibilidad_datos_uhc_pct, n29.es_historia_clinica_electronica_nacional, n29.es_ley_historia_clinica_electronica, n29.es_estrategia_salud_digital, n29.es_politica_sistema_informacion_salud, n29.es_politica_telesalud, n29.es_politica_big_data_salud, n29.spi_puntaje_general, n29.spi_pilar1_uso_datos, n29.spi_pilar5_infraestructura_datos, n29.es_ley_cobertura_universal, n29.gasto_externo_salud_pct, n29.ayuda_oficial_salud_recibida_per_capita_usd, n30.edad_constitucion_anios, n30.es_anio_enmienda_constitucional, n30.enmiendas_constitucionales_10a, n30.reemplazos_constitucionales_30a, n30.es_constitucion_suspendida, n30.es_clausulas_petreas, n30.es_tribunal_constitucional, n30.es_control_difuso_tribunales_ordinarios, n30.n_legitimados_inconstitucionalidad, n30.es_accion_publica_inconstitucionalidad, n30.es_clausula_estado_derecho, n30.control_judicial_constitucionalidad_vdem, n30.ejecutivo_respeta_constitucion_vdem, n30.cumplimiento_fallos_corte_suprema_vdem, n30.leyes_transparentes_aplicacion_predecible_vdem, n30.estado_derecho_bti_1_10, n30.es_decreto_jefe_estado, n30.es_decreto_jefe_gobierno, n30.es_estado_emergencia_previsto, n30.es_suspension_derechos_emergencia, n30.n_actores_aprueban_emergencia, n30.jefe_estado_propone_leyes_vdem, n30.indice_estado_derecho_wjp_0_1, n30.wjp_limites_al_poder_gobierno_0_1, n30.wjp_transicion_poder_sujeta_ley_0_1, n30.wjp_leyes_y_datos_publicados_0_1, n31.es_independencia_judicial_declarada, n31.independencia_corte_suprema_vdem, n31.independencia_tribunales_inferiores_vdem, n31.estado_derecho_freedom_house_0_16, n31.ausencia_purgas_judiciales_vdem, n31.ausencia_ataques_gobierno_judicial_vdem, n31.ausencia_ampliacion_cortes_vdem, n31.rendicion_cuentas_judicial_vdem, n31.es_consejo_magistratura, n31.es_consejo_nomina_corte_suprema, n31.n_actores_nominacion_corte_suprema, n31.n_actores_aprobacion_corte_suprema, n31.es_destitucion_jueces_discrecional, n31.es_salarios_judiciales_protegidos, n31.es_fallos_corte_suprema_definitivos, n31.reforma_judicial_vdem, n31.ausencia_corrupcion_judicial_vdem, n31.acceso_justicia_hombres_vdem, n31.acceso_justicia_mujeres_vdem, n31.indice_acceso_justicia_vdem_0_1, n31.es_derecho_abogado, n31.es_defensa_publica_gratuita, n31.denuncia_violencia_fisica_pct, n31.denuncia_robo_pct, n31.contratos_tiempo_total_dias, n31.contratos_tiempo_juicio_sentencia_dias, n31.contratos_tiempo_presentacion_notificacion_dias, n31.contratos_costo_pct_reclamo, n31.contratos_honorarios_abogado_pct_reclamo, n31.contratos_tasas_judiciales_pct_reclamo, n31.contratos_tiempo_ejecucion_sentencia_dias, n31.contratos_gestion_casos_0_6, n31.contratos_automatizacion_tribunales_0_4, n31.contratos_estructura_tribunales_0_5, n31.empresas_tribunales_restriccion_grave_pct, n31.wjp_limites_judiciales_al_gobierno_0_1, n31.wjp_ausencia_corrupcion_judicial_0_1, n31.wjp_justicia_civil_accesible_asequible_0_1, n31.wjp_justicia_civil_sin_discriminacion_0_1, n31.wjp_justicia_civil_sin_influencia_gobierno_0_1, n31.wjp_justicia_civil_sin_demoras_0_1, n31.wjp_justicia_civil_ejecucion_efectiva_0_1, n31.wjp_justicia_penal_sin_influencia_gobierno_0_1, n32.contratos_calidad_procesos_judiciales_0_18, n32.contratos_tramites_n, n32.indice_corrupcion_sector_publico_vdem_0_1, n32.registro_propiedad_calidad_administracion_tierras_0_30, n32.registro_propiedad_confiabilidad_infraestructura_0_8, n32.registro_propiedad_transparencia_0_6, n32.registro_propiedad_cobertura_geografica_0_8, n32.registro_propiedad_resolucion_disputas_0_8, n32.registro_propiedad_igualdad_acceso_menos2_0, n32.registro_propiedad_tiempo_dias, n32.registro_propiedad_costo_pct_valor, n32.registro_propiedad_tramites_n, n32.indice_derechos_propiedad_vdem_0_1, n32.cpia_derechos_propiedad_1_6, n32.derechos_tierra_documentados_pct, n32.es_derecho_propiedad_constitucional, n32.es_expropiacion_con_indemnizacion, n32.insolvencia_tasa_recupero_centavos_dolar, n32.insolvencia_tiempo_anios, n32.insolvencia_costo_pct_patrimonio, n32.insolvencia_solidez_marco_0_16, n32.insolvencia_continuidad_empresa, n32.garantias_derechos_legales_0_12, n32.minoritarios_proteccion_0_50, n32.minoritarios_facilidad_demandas_0_10, n32.contratos_resolucion_alternativa_0_3, n32.wjp_sin_expropiacion_sin_indemnizacion_0_1, n32.wjp_justicia_civil_0_1, n32.wjp_justicia_civil_sin_corrupcion_0_1, n32.wjp_adr_accesible_imparcial_efectivo_0_1, n33.administracion_publica_imparcial_vdem, n33.meritocracia_administracion_vdem, n33.es_servicio_civil_meritocratico, n33.es_agencias_regulatorias_independientes, n33.es_tribunales_contencioso_administrativos, n33.empresas_regalo_contrato_publico_pct, n33.empresas_valor_regalo_contrato_pct, n33.ausencia_malversacion_ejecutivo_vdem, n33.control_legislativo_ejecutivo_vdem, n33.investigaciones_legislativas_vdem, n33.rendicion_cuentas_horizontal_vdem, n33.es_defensor_pueblo, n33.cpia_transparencia_rendicion_1_6, n33.satisfaccion_servicios_publicos_pct, n33.ausencia_soborno_ejecutivo_vdem, n33.ausencia_corrupcion_legislativa_vdem, n33.indice_corrupcion_ejecutivo_vdem_0_1, n33.es_comision_anticorrupcion_constitucional, n33.es_procurador_general_constitucional, n33.indice_percepcion_corrupcion_ti_0_100, n33.soborno_prevalencia_pct, n33.empresas_soborno_incidencia_pct, n33.es_declaracion_patrimonial_legisladores, n33.es_derecho_acceso_informacion_constitucional, n33.es_garantias_acceso_informacion, n33.wjp_limites_legislativos_al_gobierno_0_1, n33.wjp_control_auditoria_independiente_0_1, n33.wjp_sancion_funcionarios_mala_conducta_0_1, n33.wjp_ausencia_corrupcion_0_1, n33.wjp_ausencia_corrupcion_ejecutivo_0_1, n33.wjp_ausencia_corrupcion_policia_fuerzas_0_1, n33.wjp_ausencia_corrupcion_legislativo_0_1, n33.wjp_gobierno_abierto_0_1, n33.wjp_derecho_informacion_0_1, n33.wjp_mecanismos_reclamo_0_1, n33.wjp_cumplimiento_regulatorio_0_1, n33.wjp_regulaciones_aplicadas_0_1, n33.wjp_regulacion_sin_influencia_indebida_0_1, n33.wjp_procedimientos_admin_sin_demora_0_1, n33.wjp_debido_proceso_administrativo_0_1, n33.indice_presupuesto_abierto_obs_0_100, n33.supervision_legislativa_presupuesto_obs_0_100, n33.supervision_efs_presupuesto_obs_0_100, n33.participacion_publica_presupuesto_obs_0_100, n34.homicidios_intencionales_x100k, n34.victimas_trata_detectadas, n34.ausencia_asesinatos_politicos_vdem, n34.presos_sin_condena_pct, n34.presos_prision_preventiva_wpb_pct, n34.ausencia_tortura_vdem, n34.es_presuncion_inocencia, n34.es_juicio_justo, n34.es_juicio_rapido, n34.es_libertad_durante_proceso, n34.es_regulacion_prueba, n34.presos_x100k, n34.ocupacion_carcelaria_pct, n34.es_registro_publico_presos, n34.wjp_debido_proceso_0_1, n34.wjp_orden_seguridad_0_1, n34.wjp_delito_controlado_0_1, n34.wjp_conflicto_civil_limitado_0_1, n34.wjp_violencia_no_aceptada_0_1, n34.wjp_justicia_penal_0_1, n34.wjp_investigacion_penal_efectiva_0_1, n34.wjp_juzgamiento_penal_oportuno_0_1, n34.wjp_sistema_penitenciario_efectivo_0_1, n34.wjp_justicia_penal_imparcial_0_1, n34.wjp_justicia_penal_sin_corrupcion_0_1, n34.wjp_debido_proceso_acusado_0_1, n34.es_parte_protocolo_contra_tortura, n35.es_habeas_corpus, n35.es_amparo, n35.es_comision_derechos_humanos_constitucional, n35.indice_libertades_civiles_vdem_0_1, n35.indice_integridad_fisica_vdem_0_1, n35.libertades_civiles_freedom_house_0_60, n35.institucion_nacional_ddhh_paris, n35.indice_libertad_expresion_vdem_0_1, n35.ausencia_censura_medios_vdem, n35.ausencia_hostigamiento_periodistas_vdem, n35.ausencia_autocensura_medios_vdem, n35.ausencia_abuso_difamacion_vdem, n35.ausencia_arrestos_contenido_online_vdem, n35.libertad_prensa_rsf_0_100, n35.es_libertad_prensa_constitucional, n35.prohibicion_censura_constitucion, n35.indice_proteccion_igualitaria_vdem_0_1, n35.indice_igualdad_ante_ley_vdem_0_1, n35.igualdad_civil_grupos_sociales_vdem, n35.igualdad_civil_genero_vdem, n35.es_igualdad_ante_ley_constitucional, n35.n_grupos_protegidos_constitucion, n35.mujeres_empresa_ley_wbl_0_100, n35.marco_legal_violencia_mujeres_0_100, n35.discriminacion_percibida_pct, n35.mujeres_judicatura_razon, n35.wjp_controles_no_gubernamentales_0_1, n35.wjp_participacion_civica_0_1, n35.wjp_derechos_fundamentales_0_1, n35.wjp_igualdad_trato_no_discriminacion_0_1, n35.wjp_derecho_vida_seguridad_0_1, n35.wjp_libertad_opinion_expresion_0_1, n35.wjp_libertad_creencia_religion_0_1, n35.wjp_libertad_reunion_asociacion_0_1, n35.wjp_derechos_laborales_0_1, n35.es_parte_convencion_desaparicion_forzada, n35.es_parte_protocolo_denuncias_pidcp, n36.es_derecho_privacidad_constitucional, n36.proteccion_datos_existe_vdem, n36.proteccion_datos_frente_gobierno_vdem, n36.ausencia_monitoreo_redes_gobierno_vdem, n36.capacidad_ciberseguridad_gobierno_vdem, n36.ausencia_cortes_internet_vdem, n36.capacidad_regular_contenido_online_vdem, n36.es_propiedad_intelectual_constitucional, n36.patentes_residentes, n36.patentes_no_residentes, n36.es_derecho_internacional_en_constitucion, n36.es_tratados_supralegales, n36.es_derecho_consuetudinario_internacional, n36.legislativo_aprueba_tratados_vdem, n36.extradicion_constitucion, n36.wjp_privacidad_sin_injerencia_arbitraria_0_1, n36.n_tratados_ddhh_ratificados, n36.n_tratados_ddhh_nucleo_ratificados, n36.n_casos_ciadi_demandado, n36.n_casos_ciadi_demandado_10a, n37.crecimiento_pib_real_fmi_pct, n37.pib_pc_ppa_constante_fmi, n37.ptf_nivel_pwt_2021_1, n37.fbcf_pct_pib, n37.fbcf_privada_pct_pib, n37.formacion_bruta_capital_fmi_pct_pib, n37.ahorro_nacional_bruto_pct_pib, n37.stock_capital_publico_pct_pib, n37.stock_capital_privado_pct_pib, n37.brecha_producto_fmi_pct, n37.manufactura_pct_pib, n37.exportaciones_alta_tecnologia_pct_manuf, n37.diversificacion_exportaciones_theil, n37.theil_margen_extensivo, n37.theil_margen_intensivo, n37.crecimiento_pib_pc_ppa_pct, n37.crecimiento_pib_pc_ppa_prom5_pct, n37.es_contraccion_pc_dos_anios, n37.crecimiento_ptf_pct, n37.crecimiento_ptf_prom5_pct, n37.brecha_producto_hp_pct, n38.inflacion_ipc_pct, n38.inflacion_ipc_fmi_pct, n38.tasa_politica_monetaria_pct, n38.tasa_interes_real_bm_pct, n38.tasa_activa_pct, n38.credito_privado_pct_pib, n38.npl_bruto_pct, n38.capital_sobre_activos_bancos_pct, n38.inflacion_subyacente_pct, n38.inflacion_subyacente_trim_anualizada_pct, n38.tasa_interes_real_ex_ante_pct, n38.brecha_credito_pib_pp, n38.npl_neto_previsiones_pct_tier1, n38.npl_bruto_fsi_pct_capital_regulatorio, n38.capital_regulatorio_pct_apr, n39.deuda_bruta_gg_pct_pib, n39.deuda_neta_gg_pct_pib, n39.balance_fiscal_gg_pct_pib, n39.balance_primario_gg_pct_pib, n39.balance_estructural_gg_pct_pib_potencial, n39.balance_primario_ciclico_ajustado_pct_pib_potencial, n39.ingresos_gg_pct_pib, n39.gasto_gg_pct_pib, n39.vencimiento_promedio_nueva_deuda_externa_anios, n39.remuneraciones_pct_gasto, n39.subsidios_transferencias_pct_gasto, n39.intereses_pct_gasto, n39.intereses_gg_pct_pib, n39.balance_primario_estructural_pct_pib_potencial, n39.crecimiento_pib_nominal_pct, n39.tasa_interes_efectiva_deuda_pct, n39.diferencial_r_menos_g_pp, n39.superavit_primario_estabilizador_pct_pib, n39.brecha_superavit_estabilizador_pp, n39.amortizacion_deuda_externa_publica_pct_pib, n39.necesidades_financiamiento_aprox_pct_pib, n39.gasto_rigido_aprox_pct_gasto, n39.intereses_gg_pct_ingresos_gg, n40.cuenta_corriente_pct_pib, n40.ied_entrada_neta_pct_pib, n40.terminos_intercambio_indice_2015, n40.precio_neto_commodities_indice, n40.deuda_corto_plazo_pct_reservas, n40.tcre_indice_2010, n40.ied_neta_pct_pib, n40.cartera_neta_pct_pib, n40.balance_basico_pct_pib, n40.hhi_exportaciones_socios, n40.principal_destino_exportaciones_pct, n40.variacion_terminos_intercambio_pct, n40.ratio_guidotti_greenspan, n40.desalineacion_tcre_10a_pct, n40.piin_pct_pib, n40.activos_externos_pct_pib, n40.pasivos_externos_pct_pib, n40.pasivos_ied_pct_pasivos_externos, n41.informalidad_pct, n41.subempleo_horario_pct, n41.tasa_subutilizacion_lu2_pct, n41.desempleo_pct, n41.gini_disponible_ocde, n41.gini_mercado_ocde, n41.palma_ocde, n41.participacion_salarial_pib_pct, n41.precio_vivienda_ingreso_indice_2015, n41.precio_real_vivienda_indice_2015, n41.indice_capital_humano, n41.anios_escolaridad_ajustados_aprendizaje, n41.pisa_matematica, n41.pisa_lectura, n41.pisa_ciencias, n41.reduccion_gini_redistribucion_pct, n41.variacion_salario_real_pct, n41.variacion_salario_real_2a_pct, n42.bc_independencia_rendicion_indice_2007, n42.bc_marco_politica_monetaria_indice_2007, n42.facilidad_negocios_puntaje_db, n42.apertura_empresa_dias, n42.apertura_empresa_procedimientos, n42.permisos_construccion_dias, n42.pago_impuestos_horas_anio, n42.pagos_impuestos_por_anio, n42.carga_tributaria_total_pct_ganancias, n42.indice_malestar_social_rsui, n42.eventos_malestar_social_rsui, n42.importaciones_netas_energia_pct_uso, n42.importaciones_combustibles_pct_mercancias, n42.importaciones_alimentos_pct_mercancias, n42.nd_gain_fmi_indice, n42.nd_gain_vulnerabilidad, n42.nd_gain_preparacion, n42.estado_derecho_percentil, n42.cambio_estado_derecho_percentil_5a, n42.calidad_regulatoria_percentil, n42.estabilidad_politica_percentil, n42.hhi_importaciones_socios, n42.principal_proveedor_importaciones_pct, n42.indice_exposicion_geoeconomica, n43.lpi_general_1a5, n43.lpi_general_lim_inf, n43.lpi_general_lim_sup, n43.lpi_general_puesto, n43.lpi_aduanas_1a5, n43.lpi_infraestructura_1a5, n43.lpi_envios_internacionales_1a5, n43.lpi_competencia_logistica_1a5, n43.lpi_rastreo_1a5, n43.lpi_puntualidad_1a5, n43.lead_time_export_mediana_dias, n43.lead_time_import_mediana_dias, n44.db_tiempo_export_frontera_h, n44.db_tiempo_import_frontera_h, n44.db_tiempo_export_documental_h, n44.db_tiempo_import_documental_h, n44.db_costo_export_frontera_usd, n44.db_costo_import_frontera_usd, n44.db_costo_export_documental_usd, n44.db_costo_import_documental_usd, n44.db_puntaje_comercio_transfronterizo, n44.db_documentos_export_n, n44.db_documentos_import_n, n44.db_tiempo_export_dias_2006_2015, n44.db_tiempo_import_dias_2006_2015, n44.db_costo_export_contenedor_usd_2006_2015, n44.db_costo_import_contenedor_usd_2006_2015, n44.empresas_dias_despacho_export, n44.empresas_dias_despacho_import, n44.empresas_dias_licencia_import, n44.empresas_aduana_obstaculo_grave_pct, n44.empresas_aduana_mayor_obstaculo_pct, n44.empresas_regalo_licencia_import_pct, n44.untf_puntaje_general_pct, n44.untf_transparencia_pct, n44.untf_formalidades_pct, n44.untf_cooperacion_institucional_pct, n44.untf_sin_papel_pct, n44.untf_sin_papel_transfronterizo_pct, n44.untf_ventanilla_unica_plena, n44.untf_gestion_riesgo_plena, n44.untf_prearribo_pleno, n44.untf_publica_tiempos_liberacion, n44.untf_oea_pleno, n44.untf_envios_expresos_pleno, n44.untf_certificado_sanitario_electronico_pleno, n44.untf_certificado_origen_electronico_pleno, n44.afc_implementacion_pct, n44.afc_categoria_a_pct, n44.afc_publicacion_pct, n44.afc_gestion_riesgo_pct, n44.afc_tiempos_liberacion_pct, n44.afc_oea_pct, n44.afc_envios_urgentes_pct, n44.afc_ventanilla_unica_pct, n44.afc_transito_pct, n45.conectividad_maritima_lsci, n45.trafico_contenedores_teu, n45.itf_contenedores_maritimos_teu, n45.itf_contenedores_maritimos_miles_t, n45.itf_cabotaje_millones_tkm, n45.co2_buques_salida_internacional_t, n45.co2_navegacion_nacional_t, n45.co2_buques_salida_operadores_extranjeros_t, n45.puertos_total, n45.puertos_grandes_medianos, n45.puertos_terminal_petrolera, n45.flota_mercante_buques, n45.flota_mercante_portacontenedores, n46.carga_aerea_millones_tkm, n46.despegues_aerolineas_registradas, n46.co2_vuelos_carga_salida_internacional_t, n46.co2_vuelos_salida_internacional_t, n46.co2_vuelos_nacionales_t, n46.co2_vuelos_carga_salida_extranjeras_t, n46.aeropuertos_n, n46.helipuertos_n, n47.red_ferroviaria_km, n47.carga_ferroviaria_millones_tkm, n47.red_ferroviaria_km_factbook, n47.itf_red_vial_km, n47.itf_autopistas_km, n47.itf_vias_ferreas_km, n47.itf_vias_ferreas_electrificadas_km, n47.itf_vias_navegables_km, n47.itf_carga_carretera_millones_tkm, n47.itf_carga_ferroviaria_millones_tkm, n47.itf_carga_fluvial_millones_tkm, n47.itf_carga_ductos_millones_tkm, n47.itf_carga_interior_millones_tkm, n47.itf_contenedores_ferroviarios_teu, n47.itf_inversion_transporte_interior_eur, n47.itf_inversion_vial_eur, n47.itf_mantenimiento_vial_eur, n47.itf_mantenimiento_ferroviario_eur, n47.itf_inversion_ferroviaria_eur, n47.itf_inversion_maritima_eur, n47.itf_inversion_aeroportuaria_eur, n47.empresas_transporte_obstaculo_grave_pct, n47.empresas_transporte_mayor_obstaculo_pct, n48.empresas_perdida_robo_envios_pct, n48.empresas_con_perdidas_robo_pct, n48.empresas_delito_obstaculo_grave_pct, n48.empresas_cortes_electricos_pct, n48.empresas_cortes_electricos_por_mes, n48.empresas_duracion_corte_electrico_h, n48.empresas_certificacion_calidad_pct, n48.huelgas_transporte_dias_x1000, n48.huelgas_transporte_dias_no_trabajados, n48.huelgas_transporte_cantidad, n48.huelgas_total_dias_x1000, n49.co2_transporte_mt, n49.raee_puestos_en_mercado_kg_hab, n49.raee_recolectados_kg_hab, n49.raee_reciclados_kg_hab, n49.raee_generados_kg_hab, n49.residuos_municipales_kg_hab, n49.residuos_municipales_reciclaje_pct, n50.calidad_regulaciones_edificacion_0_2, n50.permiso_obra_dias, n50.permiso_obra_tramites, n50.permiso_obra_costo_pct_valor, n50.permiso_obra_puntaje_db_0_100, n50.permiso_obra_dias_encuesta_empresas, n50.empresas_soborno_permiso_obra_pct, n50.empresas_licencias_permisos_obstaculo_pct, n50.empresas_acceso_suelo_principal_obstaculo_pct, n50.inversion_privada_transporte_usd, n50.inversion_privada_agua_saneamiento_usd, n50.inversion_privada_energia_usd, n50.control_calidad_edificacion_0_15, n50.control_calidad_antes_obra_0_1, n50.control_calidad_durante_obra_0_3, n50.control_calidad_despues_obra_0_3, n50.regimen_responsabilidad_seguros_0_2, n50.certificacion_profesional_0_4, n51.agua_gestion_segura_urbana_pct, n51.saneamiento_gestion_segura_urbano_pct, n51.empresas_falta_agua_pct, n51.electricidad_acceso_urbano_pct, n51.perdidas_transmision_distribucion_pct, n51.saidi_horas_cliente_anio, n51.saifi_cortes_cliente_anio, n51.confiabilidad_suministro_tarifas_0_8, n51.conexion_electrica_dias, n51.empresas_cortes_electricos_mes, n51.empresas_delito_obstaculo_pct, n52.vivienda_inadecuada_urbana_pct, n52.acceso_conveniente_transporte_publico_pct, n52.poblacion_servida_recoleccion_residuos_pct, n52.gasto_patrimonio_cultural_natural_usd_ppa_hab, n52.es_politica_urbana_nacional, n52.gobiernos_locales_estrategia_riesgo_pct, n53.hacinamiento_ciudades_pct, n53.privacion_severa_vivienda_ciudades_pct, n53.sobrecarga_costo_vivienda_ciudades_pct, n53.ruido_vecinos_calle_ciudades_pct, n53.contaminacion_suciedad_ciudades_pct, n53.delito_vandalismo_zona_ciudades_pct, n53.residuos_municipales_generados_kg_hab, n53.residuos_municipales_reciclados_kg_hab, n53.residuos_municipales_relleno_kg_hab, n54.n_centros_urbanos, n54.poblacion_centros_urbanos, n54.densidad_centros_urbanos_hab_km2, n54.densidad_neta_construida_hab_ha, n54.superficie_construida_m2_hab, n54.consumo_suelo_tasa_anual_pct, n54.crecimiento_poblacion_centros_tasa_anual_pct, n54.ratio_consumo_suelo_crecimiento_poblacion, n54.altura_media_edificacion_m, n54.residencial_8_pisos_o_mas_pct, n54.residencial_1_2_pisos_pct, n54.construido_no_residencial_pct, n54.superficie_no_residencial_m2_hab, n54.verdor_medio_ndvi, n54.poblacion_zonas_verdor_alto_pct, n54.altura_dosel_arboreo_m, n54.dias_estres_termico_utci32, n54.lcz_compacto_pct, n54.lcz_abierto_bajo_pct, n54.lcz_pavimentado_pct, n54.lcz_arbolado_pct, n54.lcz_industria_pesada_pct, n54.construido_antes_1975_pct, n54.construido_2015_2025_pct, n54.poblacion_inundacion_fluvial_100a_pct, n54.poblacion_inundacion_fluvial_10a_pct, n54.construido_inundacion_fluvial_100a_pct, n54.poblacion_inundacion_costera_100a_pct, n54.poblacion_cota_menor_10m_pct, n54.poblacion_sismo_mmi6_pct, n54.poblacion_acceso_hospital_1km_pct, n54.poblacion_acceso_farmacia_1km_pct, n54.hospitales_x100k_hab_centros, n54.acceso_hospital_ciudad_principal_pct, n54.acceso_hospital_resto_centros_pct, n54.poblacion_centros_intermedios_pct, n54.densidad_vial_km_km2, n54.cisi_infraestructura_critica, n54.cisi_energia, n54.cisi_transporte, n54.cisi_agua, n54.cisi_residuos, n54.cisi_telecomunicaciones, n54.cisi_salud, n54.cisi_educacion, n54.co2_residencial_t_hab_centros,
       (SELECT COUNT(*) FROM v_pais_membresia_anual m
         WHERE m.pais_id = h.pais_id AND m.anio = h.anio AND m.estado = 'pleno') AS n_organizaciones_clave
FROM hecho_pais_anual h
JOIN v_pais v ON v.pais_id = h.pais_id
LEFT JOIN hecho_pais_relaciones_anual r ON r.pais_id = h.pais_id AND r.anio = h.anio
LEFT JOIN hecho_pais_migracion_anual n0 ON n0.pais_id = h.pais_id AND n0.anio = h.anio
LEFT JOIN hecho_pais_emisiones n1 ON n1.pais_id = h.pais_id AND n1.anio = h.anio
LEFT JOIN hecho_pais_capital_social n2 ON n2.pais_id = h.pais_id AND n2.anio = h.anio
LEFT JOIN hecho_pais_diversidad_cultural n3 ON n3.pais_id = h.pais_id AND n3.anio = h.anio
LEFT JOIN hecho_pais_institucional_gobernanza n4 ON n4.pais_id = h.pais_id AND n4.anio = h.anio
LEFT JOIN hecho_pais_financiero_deuda n5 ON n5.pais_id = h.pais_id AND n5.anio = h.anio
LEFT JOIN hecho_pais_salud_cronica n6 ON n6.pais_id = h.pais_id AND n6.anio = h.anio
LEFT JOIN hecho_pais_tecnologia n7 ON n7.pais_id = h.pais_id AND n7.anio = h.anio
LEFT JOIN hecho_pais_demografia n8 ON n8.pais_id = h.pais_id AND n8.anio = h.anio
LEFT JOIN hecho_pais_ingreso_crecimiento n9 ON n9.pais_id = h.pais_id AND n9.anio = h.anio
LEFT JOIN hecho_pais_sindicatos n10 ON n10.pais_id = h.pais_id AND n10.anio = h.anio
LEFT JOIN hecho_pais_consumo_bienes n11 ON n11.pais_id = h.pais_id AND n11.anio = h.anio
LEFT JOIN hecho_pais_farmacia n12 ON n12.pais_id = h.pais_id AND n12.anio = h.anio
LEFT JOIN hecho_pais_conflictos n13 ON n13.pais_id = h.pais_id AND n13.anio = h.anio
LEFT JOIN hecho_pais_multimillonarios n14 ON n14.pais_id = h.pais_id AND n14.anio = h.anio
LEFT JOIN hecho_pais_demog_estructura n15 ON n15.pais_id = h.pais_id AND n15.anio = h.anio
LEFT JOIN hecho_pais_demog_fecundidad_familia n16 ON n16.pais_id = h.pais_id AND n16.anio = h.anio
LEFT JOIN hecho_pais_demog_mortalidad n17 ON n17.pais_id = h.pais_id AND n17.anio = h.anio
LEFT JOIN hecho_pais_demog_migracion n18 ON n18.pais_id = h.pais_id AND n18.anio = h.anio
LEFT JOIN hecho_pais_demog_territorio n19 ON n19.pais_id = h.pais_id AND n19.anio = h.anio
LEFT JOIN hecho_pais_demog_trayectorias n20 ON n20.pais_id = h.pais_id AND n20.anio = h.anio
LEFT JOIN hecho_pais_demog_registro n21 ON n21.pais_id = h.pais_id AND n21.anio = h.anio
LEFT JOIN hecho_pais_epi_carga n22 ON n22.pais_id = h.pais_id AND n22.anio = h.anio
LEFT JOIN hecho_pais_epi_salud_mental n23 ON n23.pais_id = h.pais_id AND n23.anio = h.anio
LEFT JOIN hecho_pais_epi_sistema n24 ON n24.pais_id = h.pais_id AND n24.anio = h.anio
LEFT JOIN hecho_pais_epi_rsi n25 ON n25.pais_id = h.pais_id AND n25.anio = h.anio
LEFT JOIN hecho_pais_epi_inmunizacion_ram n26 ON n26.pais_id = h.pais_id AND n26.anio = h.anio
LEFT JOIN hecho_pais_epi_determinantes n27 ON n27.pais_id = h.pais_id AND n27.anio = h.anio
LEFT JOIN hecho_pais_epi_ambiente n28 ON n28.pais_id = h.pais_id AND n28.anio = h.anio
LEFT JOIN hecho_pais_epi_informacion n29 ON n29.pais_id = h.pais_id AND n29.anio = h.anio
LEFT JOIN hecho_pais_jur_constitucional n30 ON n30.pais_id = h.pais_id AND n30.anio = h.anio
LEFT JOIN hecho_pais_jur_judicial n31 ON n31.pais_id = h.pais_id AND n31.anio = h.anio
LEFT JOIN hecho_pais_jur_civil n32 ON n32.pais_id = h.pais_id AND n32.anio = h.anio
LEFT JOIN hecho_pais_jur_administrativo n33 ON n33.pais_id = h.pais_id AND n33.anio = h.anio
LEFT JOIN hecho_pais_jur_penal n34 ON n34.pais_id = h.pais_id AND n34.anio = h.anio
LEFT JOIN hecho_pais_jur_derechos n35 ON n35.pais_id = h.pais_id AND n35.anio = h.anio
LEFT JOIN hecho_pais_jur_digital n36 ON n36.pais_id = h.pais_id AND n36.anio = h.anio
LEFT JOIN hecho_pais_macro_actividad n37 ON n37.pais_id = h.pais_id AND n37.anio = h.anio
LEFT JOIN hecho_pais_macro_monetario_financiero n38 ON n38.pais_id = h.pais_id AND n38.anio = h.anio
LEFT JOIN hecho_pais_macro_fiscal n39 ON n39.pais_id = h.pais_id AND n39.anio = h.anio
LEFT JOIN hecho_pais_macro_externo n40 ON n40.pais_id = h.pais_id AND n40.anio = h.anio
LEFT JOIN hecho_pais_macro_laboral_social n41 ON n41.pais_id = h.pais_id AND n41.anio = h.anio
LEFT JOIN hecho_pais_macro_institucional_riesgo n42 ON n42.pais_id = h.pais_id AND n42.anio = h.anio
LEFT JOIN hecho_pais_logi_lpi n43 ON n43.pais_id = h.pais_id AND n43.anio = h.anio
LEFT JOIN hecho_pais_logi_aduanas n44 ON n44.pais_id = h.pais_id AND n44.anio = h.anio
LEFT JOIN hecho_pais_logi_maritimo n45 ON n45.pais_id = h.pais_id AND n45.anio = h.anio
LEFT JOIN hecho_pais_logi_aereo n46 ON n46.pais_id = h.pais_id AND n46.anio = h.anio
LEFT JOIN hecho_pais_logi_terrestre n47 ON n47.pais_id = h.pais_id AND n47.anio = h.anio
LEFT JOIN hecho_pais_logi_seguridad n48 ON n48.pais_id = h.pais_id AND n48.anio = h.anio
LEFT JOIN hecho_pais_logi_sostenibilidad n49 ON n49.pais_id = h.pais_id AND n49.anio = h.anio
LEFT JOIN hecho_pais_urb_normativa n50 ON n50.pais_id = h.pais_id AND n50.anio = h.anio
LEFT JOIN hecho_pais_urb_servicios n51 ON n51.pais_id = h.pais_id AND n51.anio = h.anio
LEFT JOIN hecho_pais_urb_ods11 n52 ON n52.pais_id = h.pais_id AND n52.anio = h.anio
LEFT JOIN hecho_pais_urb_europa n53 ON n53.pais_id = h.pais_id AND n53.anio = h.anio
LEFT JOIN hecho_pais_urb_forma n54 ON n54.pais_id = h.pais_id AND n54.anio = h.anio;

CREATE VIEW v_subdivision_anual AS
WITH esqueleto AS (
    SELECT subdivision_id, anio FROM hecho_subdivision_poblacion
    UNION SELECT subdivision_id, anio FROM hecho_subdivision_economia
    UNION SELECT subdivision_id, anio FROM hecho_subdivision_hidrocarburos
    UNION SELECT subdivision_id, anio FROM hecho_subdivision_ganaderia
    UNION SELECT subdivision_id, anio FROM hecho_subdivision_turismo
    UNION SELECT subdivision_id, anio FROM hecho_subdivision_clima
    UNION SELECT subdivision_id, anio FROM hecho_subdivision_salud
    UNION SELECT subdivision_id, anio FROM hecho_subdivision_empresas
    UNION SELECT subdivision_id, anio FROM hecho_subdivision_pymes
    UNION SELECT subdivision_id, anio FROM hecho_subdivision_fiscal
    UNION SELECT subdivision_id, anio FROM hecho_subdivision_salarios
    UNION SELECT subdivision_id, anio FROM hecho_subdivision_canastas
    UNION SELECT subdivision_id, anio FROM hecho_subdivision_pobreza
    UNION SELECT subdivision_id, anio FROM hecho_subdivision_gobierno
    UNION SELECT subdivision_id, anio FROM hecho_subdivision_financiero
    UNION SELECT subdivision_id, anio FROM hecho_subdivision_finanzas_publicas
    UNION SELECT subdivision_id, anio FROM hecho_subdivision_ambiental
    UNION SELECT subdivision_id, anio FROM hecho_subdivision_tecnologia
)
SELECT s.iso3, s.codigo, s.nombre AS subdivision, s.region_subnacional, e.anio,
       t0.habitantes AS habitantes,
       t0.varones AS varones,
       t0.mujeres AS mujeres,
       t1.estado_dato AS estado_dato,
       t1.vab_total_mill_pesos_2004 AS vab_total_mill_pesos_2004,
       t1.pct_vab_adm_publica AS pct_vab_adm_publica,
       t1.pct_vab_ensenanza_publica AS pct_vab_ensenanza_publica,
       t1.pct_vab_salud_publica AS pct_vab_salud_publica,
       t1.pct_vab_hoteles AS pct_vab_hoteles,
       t1.pct_vab_restaurantes AS pct_vab_restaurantes,
       t1.pct_vab_sector_publico AS pct_vab_sector_publico,
       t1.pct_vab_turismo AS pct_vab_turismo,
       t1.pbg_per_capita_pesos_2004 AS pbg_per_capita_pesos_2004,
       t1.poblacion_implicita_vab AS poblacion_implicita_vab,
       t2.petroleo_m3_convencional AS petroleo_m3_convencional,
       t2.petroleo_m3_no_convencional AS petroleo_m3_no_convencional,
       t2.petroleo_m3_total AS petroleo_m3_total,
       t2.gas_miles_m3_convencional AS gas_miles_m3_convencional,
       t2.gas_miles_m3_no_convencional AS gas_miles_m3_no_convencional,
       t2.gas_miles_m3_total AS gas_miles_m3_total,
       t2.meses_con_dato AS hidrocarburos_meses_con_dato,
       t3.vacas AS vacas,
       t3.vaquillonas AS vaquillonas,
       t3.novillos AS novillos,
       t3.novillitos AS novillitos,
       t3.terneros AS terneros,
       t3.terneras AS terneras,
       t3.toros AS toros,
       t3.toritos AS toritos,
       t3.bueyes AS bueyes,
       t3.total_cabezas AS total_cabezas,
       t4.pernoctes_no_residentes AS pernoctes_no_residentes,
       t4.pernoctes_residentes AS pernoctes_residentes,
       t4.pernoctes_total AS pernoctes_total,
       t4.meses_con_dato AS turismo_meses_con_dato,
       t4.localidades_relevadas AS localidades_relevadas,
       t4.viajeros_no_residentes AS viajeros_no_residentes,
       t4.viajeros_residentes AS viajeros_residentes,
       t4.viajeros_total AS viajeros_total,
       t5.temperatura_media_c AS temperatura_media_c,
       t6.pct_vacuna_srp_1ra_dosis_12_meses AS pct_vacuna_srp_1ra_dosis_12_meses,
       t6.pct_vacuna_srp_2da_dosis_ingreso_escolar AS pct_vacuna_srp_2da_dosis_ingreso_escolar,
       t6.medicos AS medicos,
       t6.medicos_cada_10000_hab AS medicos_cada_10000_hab,
       t7.empresas_con_empleados AS empresas_con_empleados,
       t7.empresas_cada_1000_hab AS empresas_cada_1000_hab,
       t7.empresas_grandes_ind_com_serv AS empresas_grandes_ind_com_serv,
       t7.empresas_medianas_ind_com_serv AS empresas_medianas_ind_com_serv,
       t7.empresas_pequenas_ind_com_serv AS empresas_pequenas_ind_com_serv,
       t7.empresas_micro_ind_com_serv AS empresas_micro_ind_com_serv,
       t7.cep_empresas_con_empleados AS cep_empresas_con_empleados,
       t7.cep_locales_1_a_9_empleados AS cep_locales_1_a_9_empleados,
       t7.cep_locales_10_a_49_empleados AS cep_locales_10_a_49_empleados,
       t7.cep_locales_50_a_199_empleados AS cep_locales_50_a_199_empleados,
       t7.cep_locales_200_a_499_empleados AS cep_locales_200_a_499_empleados,
       t7.cep_locales_500_o_mas_empleados AS cep_locales_500_o_mas_empleados,
       t8.fecha_corte AS fecha_corte,
       t8.pymes_total AS pymes_total,
       t8.pymes_micro AS pymes_micro,
       t8.pymes_pequenas AS pymes_pequenas,
       t8.pymes_medianas_tramo1 AS pymes_medianas_tramo1,
       t8.pymes_medianas_tramo2 AS pymes_medianas_tramo2,
       t8.pymes_cada_1000_hab AS pymes_cada_1000_hab,
       t9.recaudacion_propia_mill_pesos AS recaudacion_propia_mill_pesos,
       t9.recaudacion_automotores_mill_pesos AS recaudacion_automotores_mill_pesos,
       t9.recaudacion_ingresos_brutos_mill_pesos AS recaudacion_ingresos_brutos_mill_pesos,
       t9.recaudacion_inmobiliario_mill_pesos AS recaudacion_inmobiliario_mill_pesos,
       t9.recaudacion_otros_mill_pesos AS recaudacion_otros_mill_pesos,
       t9.recaudacion_sellos_mill_pesos AS recaudacion_sellos_mill_pesos,
       t9.pct_ingresos_brutos_en_total AS pct_ingresos_brutos_en_total,
       t9.presion_tributaria_pct_pbg_estimado AS presion_tributaria_pct_pbg_estimado,
       t9.recaudacion_por_habitante_pesos_2024 AS recaudacion_por_habitante_pesos_2024,
       t9.alicuota_iibb_comercio_pct AS alicuota_iibb_comercio_pct,
       t9.alicuota_iibb_industria_pct AS alicuota_iibb_industria_pct,
       t10.salario_promedio_mensual_pesos AS salario_promedio_mensual_pesos,
       t10.salario_promedio_mensual_pesos_2024 AS salario_promedio_mensual_pesos_2024,
       t10.puestos_asalariados_privados_registrados AS puestos_asalariados_privados_registrados,
       t11.cba_adulto_equivalente_pesos_estimado_por_region AS cba_adulto_equivalente_pesos_estimado_por_region,
       t11.cbt_adulto_equivalente_pesos_estimado_por_region AS cbt_adulto_equivalente_pesos_estimado_por_region,
       t11.meses_con_dato AS canastas_meses_con_dato,
       t11.cbt_hogar_tipo_4_personas_pesos_estimado_por_region AS cbt_hogar_tipo_4_personas_pesos_estimado_por_region,
       t12.trimestres_con_dato AS trimestres_con_dato,
       t12.pct_personas_pobres_estimado AS pct_personas_pobres_estimado,
       t12.pct_personas_indigentes_estimado AS pct_personas_indigentes_estimado,
       t12.gini_ingreso_per_capita_familiar_estimado_grandes_ciudades AS gini_ingreso_per_capita_familiar_estimado_grandes_ciudades,
       t12.casos_encuestados AS casos_encuestados,
       t13.familia_politica_gobierno AS familia_politica_gobierno,
       t13.ganador_ultima_eleccion AS ganador_ultima_eleccion,
       t13.anio_ultima_eleccion AS anio_ultima_eleccion,
       t14.deuda_stock_mill_pesos AS deuda_stock_mill_pesos,
       t14.deuda_gobierno_nacional_mill_pesos AS deuda_gobierno_nacional_mill_pesos,
       t14.deuda_fffir_mill_pesos AS deuda_fffir_mill_pesos,
       t14.deuda_ffdp_mill_pesos AS deuda_ffdp_mill_pesos,
       t14.deuda_bancos_mill_pesos AS deuda_bancos_mill_pesos,
       t14.deuda_consolidada_mill_pesos AS deuda_consolidada_mill_pesos,
       t14.deuda_bonos_mill_pesos AS deuda_bonos_mill_pesos,
       t14.deuda_organismos_internacionales_mill_pesos AS deuda_organismos_internacionales_mill_pesos,
       t14.servicio_deuda_amortizacion_mill_pesos AS servicio_deuda_amortizacion_mill_pesos,
       t14.servicio_deuda_intereses_mill_pesos AS servicio_deuda_intereses_mill_pesos,
       t15.ingresos_corrientes_mill_pesos AS ingresos_corrientes_mill_pesos,
       t15.tributarios_mill_pesos AS tributarios_mill_pesos,
       t15.tributarios_origen_provincial_mill_pesos AS tributarios_origen_provincial_mill_pesos,
       t15.tributarios_origen_nacional_mill_pesos AS tributarios_origen_nacional_mill_pesos,
       t15.coparticipacion_neta_mill_pesos AS coparticipacion_neta_mill_pesos,
       t15.contribuciones_seguridad_social_mill_pesos AS contribuciones_seguridad_social_mill_pesos,
       t15.regalias_mill_pesos AS regalias_mill_pesos,
       t15.transferencias_corrientes_recibidas_mill_pesos AS transferencias_corrientes_recibidas_mill_pesos,
       t15.gasto_corriente_mill_pesos AS gasto_corriente_mill_pesos,
       t15.gasto_personal_mill_pesos AS gasto_personal_mill_pesos,
       t15.intereses_deuda_mill_pesos AS intereses_deuda_mill_pesos,
       t15.transferencias_capital_recibidas_mill_pesos AS transferencias_capital_recibidas_mill_pesos,
       t15.inversion_real_directa_mill_pesos AS inversion_real_directa_mill_pesos,
       t15.ingresos_totales_mill_pesos AS ingresos_totales_mill_pesos,
       t15.gasto_total_mill_pesos AS gasto_total_mill_pesos,
       t15.resultado_financiero_mill_pesos AS resultado_financiero_mill_pesos,
       t16.emisiones_gei_per_capita_tco2e AS emisiones_gei_per_capita_tco2e,
       t16.emisiones_gei_total_tco2e AS emisiones_gei_total_tco2e,
       t16.emisiones_gei_electricidad_tco2e AS emisiones_gei_electricidad_tco2e,
       t16.emisiones_gei_industria_tco2e AS emisiones_gei_industria_tco2e,
       t16.emisiones_gei_transporte_tco2e AS emisiones_gei_transporte_tco2e,
       t16.emisiones_gei_edificios_tco2e AS emisiones_gei_edificios_tco2e,
       t16.emisiones_gei_agro_tco2e AS emisiones_gei_agro_tco2e,
       t16.emisiones_gei_residuos_tco2e AS emisiones_gei_residuos_tco2e,
       t17.internet_fijo_accesos_x100_hogares AS internet_fijo_accesos_x100_hogares,
       t17.internet_fijo_accesos_x100_hab AS internet_fijo_accesos_x100_hab,
       t17.internet_fijo_trimestre AS internet_fijo_trimestre
FROM esqueleto e
JOIN v_subdivision s ON s.subdivision_id = e.subdivision_id
LEFT JOIN hecho_subdivision_poblacion t0 ON t0.subdivision_id = e.subdivision_id AND t0.anio = e.anio
LEFT JOIN hecho_subdivision_economia t1 ON t1.subdivision_id = e.subdivision_id AND t1.anio = e.anio
LEFT JOIN hecho_subdivision_hidrocarburos t2 ON t2.subdivision_id = e.subdivision_id AND t2.anio = e.anio
LEFT JOIN hecho_subdivision_ganaderia t3 ON t3.subdivision_id = e.subdivision_id AND t3.anio = e.anio
LEFT JOIN hecho_subdivision_turismo t4 ON t4.subdivision_id = e.subdivision_id AND t4.anio = e.anio
LEFT JOIN hecho_subdivision_clima t5 ON t5.subdivision_id = e.subdivision_id AND t5.anio = e.anio
LEFT JOIN hecho_subdivision_salud t6 ON t6.subdivision_id = e.subdivision_id AND t6.anio = e.anio
LEFT JOIN hecho_subdivision_empresas t7 ON t7.subdivision_id = e.subdivision_id AND t7.anio = e.anio
LEFT JOIN hecho_subdivision_pymes t8 ON t8.subdivision_id = e.subdivision_id AND t8.anio = e.anio
LEFT JOIN hecho_subdivision_fiscal t9 ON t9.subdivision_id = e.subdivision_id AND t9.anio = e.anio
LEFT JOIN hecho_subdivision_salarios t10 ON t10.subdivision_id = e.subdivision_id AND t10.anio = e.anio
LEFT JOIN hecho_subdivision_canastas t11 ON t11.subdivision_id = e.subdivision_id AND t11.anio = e.anio
LEFT JOIN hecho_subdivision_pobreza t12 ON t12.subdivision_id = e.subdivision_id AND t12.anio = e.anio
LEFT JOIN hecho_subdivision_gobierno t13 ON t13.subdivision_id = e.subdivision_id AND t13.anio = e.anio
LEFT JOIN hecho_subdivision_financiero t14 ON t14.subdivision_id = e.subdivision_id AND t14.anio = e.anio
LEFT JOIN hecho_subdivision_finanzas_publicas t15 ON t15.subdivision_id = e.subdivision_id AND t15.anio = e.anio
LEFT JOIN hecho_subdivision_ambiental t16 ON t16.subdivision_id = e.subdivision_id AND t16.anio = e.anio
LEFT JOIN hecho_subdivision_tecnologia t17 ON t17.subdivision_id = e.subdivision_id AND t17.anio = e.anio;

CREATE VIEW v_pais_demografia_bienestar AS
WITH base AS (
    SELECT pais_id, anio FROM hecho_pais_demografia UNION SELECT pais_id, anio FROM hecho_pais_ingreso_crecimiento
    UNION SELECT pais_id, anio FROM hecho_pais_consumo_bienes UNION SELECT pais_id, anio FROM hecho_pais_conflictos
    UNION SELECT pais_id, anio FROM hecho_pais_multimillonarios UNION SELECT pais_id, anio FROM hecho_pais_farmacia
), pob AS (
    SELECT b.pais_id, b.anio,
           (SELECT h.poblacion FROM hecho_pais_anual h WHERE h.pais_id = b.pais_id AND h.anio <= b.anio
              AND h.poblacion IS NOT NULL ORDER BY h.anio DESC LIMIT 1) AS poblacion
    FROM base b
)
SELECT p.iso3, b.pais_id, b.anio,
       100 - d.mortalidad_menores_5_por_1000_nacidos / 10.0 AS supervivencia_hasta_los_5_pct,
       d.esperanza_vida_mujeres_anios - d.esperanza_vida_hombres_anios AS brecha_esperanza_vida_mujeres_menos_hombres_anios,
       h.esperanza_vida - h2000.esperanza_vida AS esperanza_vida_ganada_desde_2000_anios,
       d.natalidad_x1000 - d.mortalidad_general_x1000 AS crecimiento_natural_x1000,
       m.multimillonarios_forbes * 1e7 / pob.poblacion AS multimillonarios_por_10_millones_hab,
       c.importaciones_autos_unidades * 1000.0 / pob.poblacion AS autos_importados_x1000,
       c.importaciones_celulares_unidades * 100.0 / pob.poblacion AS celulares_importados_x100_hab,
       k.muertes_conflictos_armados * 1e5 / pob.poblacion AS muertes_conflictos_armados_x100k,
       k.n_conflictos_interestatales + k.n_conflictos_intraestatales + k.n_conflictos_extrasistemicos
           AS n_conflictos_estatales,
       CASE WHEN k.muertes_conflictos_armados >= 1000 THEN 1 WHEN k.muertes_conflictos_armados IS NOT NULL THEN 0 END
           AS es_anio_con_mas_de_1000_muertes_en_conflictos
FROM base b
JOIN dim_pais p ON p.pais_id = b.pais_id
JOIN pob ON pob.pais_id = b.pais_id AND pob.anio = b.anio
LEFT JOIN hecho_pais_demografia d ON d.pais_id = b.pais_id AND d.anio = b.anio
LEFT JOIN hecho_pais_anual h ON h.pais_id = b.pais_id AND h.anio = b.anio
LEFT JOIN hecho_pais_anual h2000 ON h2000.pais_id = b.pais_id AND h2000.anio = 2000
LEFT JOIN hecho_pais_multimillonarios m ON m.pais_id = b.pais_id AND m.anio = b.anio
LEFT JOIN hecho_pais_consumo_bienes c ON c.pais_id = b.pais_id AND c.anio = b.anio
LEFT JOIN hecho_pais_conflictos k ON k.pais_id = b.pais_id AND k.anio = b.anio;

CREATE VIEW v_pais_epidemiologia AS
WITH base AS (
    SELECT pais_id, anio FROM hecho_pais_epi_carga UNION SELECT pais_id, anio FROM hecho_pais_epi_salud_mental
    UNION SELECT pais_id, anio FROM hecho_pais_epi_sistema UNION SELECT pais_id, anio FROM hecho_pais_epi_rsi
    UNION SELECT pais_id, anio FROM hecho_pais_epi_inmunizacion_ram
    UNION SELECT pais_id, anio FROM hecho_pais_epi_determinantes
), pob AS (
    SELECT b.pais_id, b.anio,
           (SELECT h.poblacion FROM hecho_pais_anual h WHERE h.pais_id = b.pais_id AND h.anio <= b.anio
              AND h.poblacion IS NOT NULL ORDER BY h.anio DESC LIMIT 1) AS poblacion
    FROM base b
)
SELECT p.iso3, b.pais_id, b.anio,
       c.esperanza_vida_oms_nacer_anios - c.hale_nacer_anios AS anios_vividos_con_mala_salud,
       100.0 * (c.esperanza_vida_oms_nacer_anios - c.hale_nacer_anios) / c.esperanza_vida_oms_nacer_anios
           AS pct_vida_con_mala_salud,
       c.hale_nacer_mujeres_anios - c.hale_nacer_hombres_anios AS brecha_hale_mujeres_menos_hombres_anios,
       100.0 * c.mortalidad_tuberculosis_vih_negativos_x100k / NULLIF(c.incidencia_tuberculosis_x100k, 0)
           AS razon_mortalidad_incidencia_tuberculosis_pct,
       c.casos_sarampion_notificados * 1e6 / pob.poblacion AS casos_sarampion_x_millon,
       100.0 * c.personas_requieren_intervenciones_etd / pob.poblacion AS personas_requieren_intervenciones_etd_pct,
       i.vacuna_sarampion_1ra_dosis_pct - i.vacuna_sarampion_2da_dosis_pct AS abandono_sarampion_mcv1_mcv2_pp,
       s.tecnicos_laboratorio * 1e5 / pob.poblacion AS tecnicos_laboratorio_x100k,
       s.trabajadores_salud_ambiental_ocupacional * 1e5 / pob.poblacion
           AS trabajadores_salud_ambiental_ocupacional_x100k,
       m.camas_salud_mental_hospital_general_x100k + m.camas_hospital_psiquiatrico_x100k AS camas_salud_mental_x100k,
       m.lesiones_fatales_trabajo_migrantes_x100k / NULLIF(d.lesiones_fatales_trabajo_x100k, 0)
           AS razon_lesiones_fatales_migrantes_total,
       d.agua_basica_urbana_pct - d.agua_basica_rural_pct AS brecha_agua_basica_urbano_rural_pp,
       d.saneamiento_basico_urbano_pct - d.saneamiento_basico_rural_pct AS brecha_saneamiento_basico_urbano_rural_pp,
       d.retraso_crecimiento_quintil_mas_pobre_pct / NULLIF(d.retraso_crecimiento_quintil_mas_rico_pct, 0)
           AS razon_retraso_crecimiento_pobre_rico,
       d.retraso_crecimiento_rural_pct - d.retraso_crecimiento_urbano_pct AS brecha_retraso_crecimiento_rural_urbano_pp,
       d.gasto_catastrofico_10_rural_pct - d.gasto_catastrofico_10_urbano_pct
           AS brecha_gasto_catastrofico_rural_urbano_pp,
       CASE WHEN (d.retraso_crecimiento_menores_5_pct IS NULL AND d.emaciacion_menores_5_pct IS NULL)
              OR (d.sobrepeso_mujeres_adultas_pct IS NULL AND d.sobrepeso_menores_5_pct IS NULL) THEN NULL
            WHEN (d.retraso_crecimiento_menores_5_pct >= 30 OR d.emaciacion_menores_5_pct >= 15)
             AND (d.sobrepeso_mujeres_adultas_pct >= 20 OR d.sobrepeso_menores_5_pct >= 15) THEN 1 ELSE 0 END
           AS es_doble_carga_malnutricion,
       CASE WHEN b.anio >= 2021 THEN (r.spar_totl_promedio_15_capacidades IS NOT NULL) END AS es_informo_spar
FROM base b
JOIN dim_pais p ON p.pais_id = b.pais_id
JOIN pob ON pob.pais_id = b.pais_id AND pob.anio = b.anio
LEFT JOIN hecho_pais_epi_carga c ON c.pais_id = b.pais_id AND c.anio = b.anio
LEFT JOIN hecho_pais_epi_salud_mental m ON m.pais_id = b.pais_id AND m.anio = b.anio
LEFT JOIN hecho_pais_epi_sistema s ON s.pais_id = b.pais_id AND s.anio = b.anio
LEFT JOIN hecho_pais_epi_rsi r ON r.pais_id = b.pais_id AND r.anio = b.anio
LEFT JOIN hecho_pais_epi_inmunizacion_ram i ON i.pais_id = b.pais_id AND i.anio = b.anio
LEFT JOIN hecho_pais_epi_determinantes d ON d.pais_id = b.pais_id AND d.anio = b.anio;

CREATE VIEW v_pais_estado_derecho AS
WITH base AS (
    SELECT pais_id, anio FROM hecho_pais_jur_constitucional UNION SELECT pais_id, anio FROM hecho_pais_jur_judicial
    UNION SELECT pais_id, anio FROM hecho_pais_jur_penal UNION SELECT pais_id, anio FROM hecho_pais_jur_derechos
)
SELECT p.iso3, b.pais_id, b.anio,
       j.es_independencia_judicial_declarada
           - MIN(1.0, MAX(0.0, (j.independencia_corte_suprema_vdem + 3) / 6.0))
           AS brecha_independencia_judicial_iure_facto,
       (pe.es_presuncion_inocencia + pe.es_juicio_justo + pe.es_juicio_rapido) / 3.0
           - (1 - pe.presos_sin_condena_pct / 100.0) AS brecha_debido_proceso_iure_facto,
       100.0 * j.contratos_tiempo_juicio_sentencia_dias / NULLIF(j.contratos_tiempo_total_dias, 0)
           AS contratos_tiempo_juicio_pct_total,
       100.0 * j.contratos_tiempo_ejecucion_sentencia_dias / NULLIF(j.contratos_tiempo_total_dias, 0)
           AS contratos_tiempo_ejecucion_pct_total,
       j.acceso_justicia_hombres_vdem - j.acceso_justicia_mujeres_vdem AS acceso_justicia_brecha_genero_vdem,
       pe.presos_x100k * pe.presos_sin_condena_pct / 100.0 AS presos_sin_condena_x100k,
       CASE WHEN pe.ocupacion_carcelaria_pct IS NULL THEN NULL
            WHEN pe.ocupacion_carcelaria_pct > 120 THEN 1 ELSE 0 END AS es_hacinamiento_critico,
       CASE WHEN c.es_decreto_jefe_estado IS NULL AND c.es_decreto_jefe_gobierno IS NULL THEN NULL
            WHEN COALESCE(c.es_decreto_jefe_estado, 0) = 1 OR COALESCE(c.es_decreto_jefe_gobierno, 0) = 1 THEN 1
            ELSE 0 END AS es_poder_decreto_ejecutivo,
       pe.es_presuncion_inocencia + pe.es_juicio_justo + pe.es_juicio_rapido + pe.es_libertad_durante_proceso
           + d.es_habeas_corpus + j.es_derecho_abogado AS garantias_penales_constitucion_0_6
FROM base b
JOIN dim_pais p ON p.pais_id = b.pais_id
LEFT JOIN hecho_pais_jur_constitucional c ON c.pais_id = b.pais_id AND c.anio = b.anio
LEFT JOIN hecho_pais_jur_judicial j ON j.pais_id = b.pais_id AND j.anio = b.anio
LEFT JOIN hecho_pais_jur_penal pe ON pe.pais_id = b.pais_id AND pe.anio = b.anio
LEFT JOIN hecho_pais_jur_derechos d ON d.pais_id = b.pais_id AND d.anio = b.anio;

CREATE VIEW v_pais_logistica AS
WITH base AS (
    SELECT pais_id, anio FROM hecho_pais_logi_lpi UNION SELECT pais_id, anio FROM hecho_pais_logi_aduanas
    UNION SELECT pais_id, anio FROM hecho_pais_logi_maritimo UNION SELECT pais_id, anio FROM hecho_pais_logi_aereo
    UNION SELECT pais_id, anio FROM hecho_pais_logi_terrestre UNION SELECT pais_id, anio FROM hecho_pais_logi_seguridad
    UNION SELECT pais_id, anio FROM hecho_pais_logi_sostenibilidad
), pob AS (
    SELECT b.pais_id, b.anio,
           (SELECT h.poblacion FROM hecho_pais_anual h WHERE h.pais_id = b.pais_id AND h.anio <= b.anio
              AND h.poblacion IS NOT NULL ORDER BY h.anio DESC LIMIT 1) AS poblacion
    FROM base b
)
SELECT p.iso3, b.pais_id, b.anio,
       l.lpi_general_lim_sup - l.lpi_general_lim_inf AS lpi_ancho_intervalo,
       l.lpi_infraestructura_1a5 - l.lpi_aduanas_1a5 AS lpi_brecha_infraestructura_menos_aduanas,
       l.lpi_puntualidad_1a5 - l.lpi_general_1a5 AS lpi_brecha_puntualidad_menos_general,
       a.db_tiempo_export_frontera_h + a.db_tiempo_export_documental_h AS db_tiempo_export_total_h,
       a.db_tiempo_import_frontera_h + a.db_tiempo_import_documental_h AS db_tiempo_import_total_h,
       a.db_costo_export_frontera_usd + a.db_costo_export_documental_usd AS db_costo_export_total_usd,
       a.db_costo_import_frontera_usd + a.db_costo_import_documental_usd AS db_costo_import_total_usd,
       (a.db_tiempo_import_frontera_h + a.db_tiempo_import_documental_h)
           - (a.db_tiempo_export_frontera_h + a.db_tiempo_export_documental_h) AS db_asimetria_import_export_h,
       a.empresas_dias_despacho_import - a.empresas_dias_despacho_export
           AS empresas_dias_despacho_import_menos_export,
       m.trafico_contenedores_teu * 1000.0 / pob.poblacion AS contenedores_teu_x1000_hab,
       ae.carga_aerea_millones_tkm * 1e6 / pob.poblacion AS carga_aerea_tkm_por_hab,
       100.0 * ae.co2_vuelos_carga_salida_internacional_t / NULLIF(ae.co2_vuelos_salida_internacional_t, 0)
           AS pct_co2_vuelos_cargueros_internacional,
       100.0 * ae.co2_vuelos_carga_salida_extranjeras_t / NULLIF(ae.co2_vuelos_carga_salida_internacional_t, 0)
           AS pct_co2_carga_aerea_operada_extranjeras,
       100.0 * m.co2_buques_salida_operadores_extranjeros_t / NULLIF(m.co2_buques_salida_internacional_t, 0)
           AS pct_co2_buques_operados_extranjeros,
       COALESCE(t.red_ferroviaria_km, t.red_ferroviaria_km_factbook) * 1000.0 / NULLIF(f.superficie_tierra_km2, 0)
           AS densidad_ferroviaria_km_x1000km2,
       t.itf_red_vial_km * 100.0 / NULLIF(f.superficie_tierra_km2, 0) AS densidad_vial_km_x100km2,
       100.0 * t.itf_vias_ferreas_electrificadas_km / NULLIF(t.itf_vias_ferreas_km, 0) AS pct_vias_ferreas_electrificadas,
       100.0 * t.itf_carga_ferroviaria_millones_tkm / NULLIF(t.itf_carga_carretera_millones_tkm
           + t.itf_carga_ferroviaria_millones_tkm + COALESCE(t.itf_carga_fluvial_millones_tkm, 0), 0)
           AS pct_carga_interior_ferrocarril,
       100.0 * t.itf_carga_carretera_millones_tkm / NULLIF(t.itf_carga_carretera_millones_tkm
           + t.itf_carga_ferroviaria_millones_tkm + COALESCE(t.itf_carga_fluvial_millones_tkm, 0), 0)
           AS pct_carga_interior_carretera,
       100.0 * t.itf_carga_fluvial_millones_tkm / NULLIF(t.itf_carga_carretera_millones_tkm
           + t.itf_carga_ferroviaria_millones_tkm + t.itf_carga_fluvial_millones_tkm, 0)
           AS pct_carga_interior_fluvial,
       t.itf_mantenimiento_vial_eur / NULLIF(t.itf_inversion_vial_eur, 0) AS razon_mantenimiento_inversion_vial,
       t.itf_mantenimiento_ferroviario_eur / NULLIF(t.itf_inversion_ferroviaria_eur, 0)
           AS razon_mantenimiento_inversion_ferroviaria,
       s.huelgas_transporte_dias_x1000 / NULLIF(s.huelgas_total_dias_x1000, 0) AS huelgas_transporte_sobre_total,
       so.co2_transporte_mt * 1e6 / pob.poblacion AS co2_transporte_t_por_hab,
       100.0 * so.raee_recolectados_kg_hab / NULLIF(so.raee_puestos_en_mercado_kg_hab, 0) AS raee_tasa_recoleccion_pct,
       CASE WHEN f.costa_km IS NULL THEN NULL WHEN f.costa_km = 0 THEN 1 ELSE 0 END AS es_sin_litoral
FROM base b
JOIN dim_pais p ON p.pais_id = b.pais_id
JOIN pob ON pob.pais_id = b.pais_id AND pob.anio = b.anio
LEFT JOIN (SELECT pais_id, SUM(superficie_tierra_km2) AS superficie_tierra_km2, SUM(costa_km) AS costa_km
           FROM hecho_pais_perfil_factbook GROUP BY pais_id) f ON f.pais_id = b.pais_id
LEFT JOIN hecho_pais_logi_lpi l ON l.pais_id = b.pais_id AND l.anio = b.anio
LEFT JOIN hecho_pais_logi_aduanas a ON a.pais_id = b.pais_id AND a.anio = b.anio
LEFT JOIN hecho_pais_logi_maritimo m ON m.pais_id = b.pais_id AND m.anio = b.anio
LEFT JOIN hecho_pais_logi_aereo ae ON ae.pais_id = b.pais_id AND ae.anio = b.anio
LEFT JOIN hecho_pais_logi_terrestre t ON t.pais_id = b.pais_id AND t.anio = b.anio
LEFT JOIN hecho_pais_logi_seguridad s ON s.pais_id = b.pais_id AND s.anio = b.anio
LEFT JOIN hecho_pais_logi_sostenibilidad so ON so.pais_id = b.pais_id AND so.anio = b.anio;

CREATE VIEW v_pais_desarrollo_urbano AS
WITH base AS (
    SELECT pais_id, anio FROM hecho_pais_urb_normativa UNION SELECT pais_id, anio FROM hecho_pais_urb_servicios
    UNION SELECT pais_id, anio FROM hecho_pais_urb_ods11 UNION SELECT pais_id, anio FROM hecho_pais_urb_europa
    UNION SELECT pais_id, anio FROM hecho_pais_urb_forma
), db AS (
    SELECT b.pais_id, b.anio,
           (SELECT x.permiso_obra_dias FROM hecho_pais_urb_normativa x WHERE x.pais_id = b.pais_id
              AND x.anio <= b.anio AND x.permiso_obra_dias IS NOT NULL ORDER BY x.anio DESC LIMIT 1)
               AS permiso_obra_dias_db
    FROM base b
)
SELECT p.iso3, b.pais_id, b.anio,
       n.permiso_obra_dias_encuesta_empresas - db.permiso_obra_dias_db AS brecha_permiso_obra_encuesta_menos_db_dias,
       s.agua_gestion_segura_urbana_pct - s.saneamiento_gestion_segura_urbano_pct
           AS brecha_saneamiento_vs_agua_segura_urbana_pp,
       f.acceso_hospital_ciudad_principal_pct - f.acceso_hospital_resto_centros_pct
           AS brecha_acceso_hospital_principal_resto_pp,
       100.0 * e.residuos_municipales_reciclados_kg_hab / NULLIF(e.residuos_municipales_generados_kg_hab, 0)
           AS residuos_municipales_reciclados_pct,
       100.0 * e.residuos_municipales_relleno_kg_hab / NULLIF(e.residuos_municipales_generados_kg_hab, 0)
           AS residuos_municipales_relleno_pct,
       CASE WHEN n.inversion_privada_transporte_usd IS NULL AND n.inversion_privada_agua_saneamiento_usd IS NULL
                 AND n.inversion_privada_energia_usd IS NULL THEN NULL
            ELSE COALESCE(n.inversion_privada_transporte_usd, 0) + COALESCE(n.inversion_privada_agua_saneamiento_usd, 0)
                 + COALESCE(n.inversion_privada_energia_usd, 0) END AS inversion_privada_infraestructura_urbana_usd,
       CASE WHEN n.calidad_regulaciones_edificacion_0_2 IS NULL OR n.control_calidad_edificacion_0_15 IS NULL THEN NULL
            WHEN n.calidad_regulaciones_edificacion_0_2 = 2 AND n.control_calidad_edificacion_0_15 < 10 THEN 1
            ELSE 0 END AS es_brecha_codigo_control
FROM base b
JOIN dim_pais p ON p.pais_id = b.pais_id
JOIN db ON db.pais_id = b.pais_id AND db.anio = b.anio
LEFT JOIN hecho_pais_urb_normativa n ON n.pais_id = b.pais_id AND n.anio = b.anio
LEFT JOIN hecho_pais_urb_servicios s ON s.pais_id = b.pais_id AND s.anio = b.anio
LEFT JOIN hecho_pais_urb_europa e ON e.pais_id = b.pais_id AND e.anio = b.anio
LEFT JOIN hecho_pais_urb_forma f ON f.pais_id = b.pais_id AND f.anio = b.anio;

CREATE VIEW v_pais_agroecologia AS
WITH base AS (
    SELECT pais_id, anio FROM hecho_pais_agro_suelo UNION SELECT pais_id, anio FROM hecho_pais_agro_biodiversidad
    UNION SELECT pais_id, anio FROM hecho_pais_agro_insumos UNION SELECT pais_id, anio FROM hecho_pais_agro_agua
    UNION SELECT pais_id, anio FROM hecho_pais_agro_alimentacion UNION SELECT pais_id, anio FROM hecho_pais_agro_rural
    UNION SELECT pais_id, anio FROM hecho_pais_agro_clima
), c AS (
    SELECT b.pais_id, b.anio,
           100.0 * a.produccion_cereales_t
               / NULLIF(a.produccion_cereales_t + a.cereales_importaciones_t - a.cereales_exportaciones_t, 0)
               AS autoabastecimiento_cereales_pct,
           100.0 * a.cereales_importaciones_t
               / NULLIF(a.produccion_cereales_t + a.cereales_importaciones_t - a.cereales_exportaciones_t, 0)
               AS dependencia_importacion_cereales_pct,
           (SELECT e.subalimentacion_pct FROM hecho_pais_epi_determinantes e WHERE e.pais_id = b.pais_id
              AND e.anio = b.anio) AS subalimentacion_pct
    FROM base b
    LEFT JOIN hecho_pais_agro_alimentacion a ON a.pais_id = b.pais_id AND a.anio = b.anio
)
SELECT p.iso3, b.pais_id, b.anio,
       100.0 * s.tierra_arable_suelo_desnudo_invierno_ha / NULLIF(s.tierra_arable_relevada_ha, 0)
           AS tierra_arable_suelo_desnudo_invierno_pct,
       100.0 * (COALESCE(s.tierra_arable_cultivo_cobertura_ha, 0) + s.tierra_arable_rastrojo_ha)
           / NULLIF(s.tierra_arable_relevada_ha, 0) AS tierra_arable_cobertura_invierno_pct,
       100.0 * s.praderas_pasturas_permanentes_ha / NULLIF(s.tierra_agricola_ha, 0) AS praderas_pct_tierra_agricola,
       CASE WHEN COALESCE(bi.cosechada_soja_ha, bi.cosechada_maiz_ha, bi.cosechada_trigo_ha, bi.cosechada_arroz_ha,
                          bi.cosechada_cana_azucar_ha, bi.cosechada_colza_ha) IS NULL THEN NULL
            ELSE 100.0 * (COALESCE(bi.cosechada_soja_ha, 0) + COALESCE(bi.cosechada_maiz_ha, 0)
                          + COALESCE(bi.cosechada_trigo_ha, 0) + COALESCE(bi.cosechada_arroz_ha, 0)
                          + COALESCE(bi.cosechada_cana_azucar_ha, 0) + COALESCE(bi.cosechada_colza_ha, 0))
                 / NULLIF(s.tierras_cultivo_ha, 0) END AS commodities_pct_tierras_cultivo,
       100.0 * bi.cultivos_transgenicos_ha / NULLIF(s.tierras_cultivo_ha, 0) AS transgenicos_pct_tierras_cultivo,
       bi.bovinos_cabezas / NULLIF(s.tierra_agricola_ha, 0) AS bovinos_por_ha_agricola,
       100.0 * bi.sau_explotaciones_mixtas_ha / NULLIF(bi.sau_relevada_ha, 0) AS sau_explotaciones_mixtas_pct,
       100.0 * i.fijacion_biologica_n_t / NULLIF(i.entradas_n_t, 0) AS fijacion_biologica_pct_entradas_n,
       100.0 * (COALESCE(i.fertilizantes_organicos_n_t, 0) + COALESCE(i.estiercol_aporte_neto_n_t, 0)
                + i.fijacion_biologica_n_t) / NULLIF(i.entradas_n_t, 0) AS aportes_organicos_pct_entradas_n,
       1000.0 * i.fertilizante_p2o5_t / NULLIF(s.tierras_cultivo_ha, 0) AS fertilizante_p2o5_kg_ha_cultivo,
       i.fertilizante_n_t / NULLIF(bi.estiercol_produccion_n_t, 0) AS relacion_n_mineral_estiercol,
       ag.extraccion_agua_agricola_m3 / NULLIF(s.tierra_agricola_ha * ag.tierra_agricola_irrigada_pct / 100.0, 0)
           AS agua_agricola_m3_por_ha_irrigada,
       100.0 * ag.agua_agricola_subterranea_m3 / NULLIF(ag.agua_agricola_total_ocde_m3, 0)
           AS agua_agricola_subterranea_pct,
       c.autoabastecimiento_cereales_pct, c.dependencia_importacion_cereales_pct,
       (a.oferta_frutas_kg_hab + a.oferta_hortalizas_kg_hab) * 1000.0 / 365 AS frutas_hortalizas_g_dia,
       100.0 * a.proteina_animal_g_dia / NULLIF(a.proteina_animal_g_dia + a.proteina_vegetal_g_dia, 0)
           AS proteina_animal_pct,
       a.desperdicio_hogares_kg_hab + a.desperdicio_minorista_kg_hab + a.desperdicio_servicios_comida_kg_hab
           AS desperdicio_total_kg_hab,
       r.ingreso_pequenos_productores_ppa / NULLIF(r.ingreso_grandes_productores_ppa, 0)
           AS brecha_ingreso_pequenos_grandes_ratio,
       100.0 * r.explotaciones_jefe_menor_40_n / NULLIF(r.explotaciones_total_n, 0) AS jefes_menores_40_pct,
       100.0 * r.explotaciones_jefe_65_mas_n / NULLIF(r.explotaciones_total_n, 0) AS jefes_65_mas_pct,
       1.0 * r.explotaciones_jefe_menor_40_n / NULLIF(r.explotaciones_jefe_65_mas_n, 0) AS indice_relevo_generacional,
       r.sistema_conocimiento_innovacion_agricola_usd / NULLIF(r.ocupados_agricultura_n, 0)
           AS conocimiento_agricola_usd_por_ocupado,
       k.energia_directa_finca_tep * 41.868 / NULLIF(s.tierra_agricola_ha, 0) AS energia_directa_gj_por_ha,
       (k.metano_agricola_t_co2e + k.oxido_nitroso_agricola_t_co2e) / NULLIF(s.tierra_agricola_ha, 0)
           AS emisiones_ch4_n2o_agricolas_t_co2e_ha,
       s.co2_tierras_cultivo_lulucf_t + s.co2_pastizales_lulucf_t AS captura_neta_suelos_agricolas_t_co2e,
       100.0 * k.bosque_plantado_ha / NULLIF(k.bosque_plantado_ha + k.bosque_regeneracion_natural_ha, 0)
           AS bosque_plantado_pct,
       100.0 * k.perdida_arborea_agricultura_permanente_ha / NULLIF(k.perdida_cobertura_arborea_ha, 0)
           AS deforestacion_commodities_pct_perdida,
       CASE WHEN k.superficie_organica_pct_agricola IS NULL OR i.plaguicidas_kg_ha_cultivo IS NULL THEN NULL
            WHEN k.superficie_organica_pct_agricola >= 10 AND i.plaguicidas_kg_ha_cultivo >= 5 THEN 1
            ELSE 0 END AS es_organico_alto_y_plaguicidas_altos,
       CASE WHEN c.autoabastecimiento_cereales_pct IS NULL OR c.subalimentacion_pct IS NULL THEN NULL
            WHEN c.autoabastecimiento_cereales_pct > 120 AND c.subalimentacion_pct >= 5 THEN 1
            ELSE 0 END AS es_exportador_cereales_con_subalimentacion
FROM base b
JOIN dim_pais p ON p.pais_id = b.pais_id
JOIN c ON c.pais_id = b.pais_id AND c.anio = b.anio
LEFT JOIN hecho_pais_agro_suelo s ON s.pais_id = b.pais_id AND s.anio = b.anio
LEFT JOIN hecho_pais_agro_biodiversidad bi ON bi.pais_id = b.pais_id AND bi.anio = b.anio
LEFT JOIN hecho_pais_agro_insumos i ON i.pais_id = b.pais_id AND i.anio = b.anio
LEFT JOIN hecho_pais_agro_agua ag ON ag.pais_id = b.pais_id AND ag.anio = b.anio
LEFT JOIN hecho_pais_agro_alimentacion a ON a.pais_id = b.pais_id AND a.anio = b.anio
LEFT JOIN hecho_pais_agro_rural r ON r.pais_id = b.pais_id AND r.anio = b.anio
LEFT JOIN hecho_pais_agro_clima k ON k.pais_id = b.pais_id AND k.anio = b.anio;

CREATE VIEW v_pais_industria AS
WITH base AS (
    SELECT pais_id, anio FROM hecho_pais_ind_estructura UNION SELECT pais_id, anio FROM hecho_pais_ind_cadenas
    UNION SELECT pais_id, anio FROM hecho_pais_ind_insumos UNION SELECT pais_id, anio FROM hecho_pais_ind_capacidad
    UNION SELECT pais_id, anio FROM hecho_pais_ind_ambiente UNION SELECT pais_id, anio FROM hecho_pais_ind_innovacion
    UNION SELECT pais_id, anio FROM hecho_pais_ind_tejido
)
SELECT p.iso3, b.pais_id, b.anio,
       100.0 * j.patentes_residentes / NULLIF(j.patentes_residentes + j.patentes_no_residentes, 0)
           AS autosuficiencia_patentes_pct,
       CASE WHEN e.exportaciones_tec_media_alta_pct_manuf IS NULL OR c.contenido_nacional_export_manuf_pct IS NULL
                 THEN NULL
            WHEN e.exportaciones_tec_media_alta_pct_manuf >= 50 AND c.contenido_nacional_export_manuf_pct < 60 THEN 1
            ELSE 0 END AS es_ensamblaje_sin_integracion,
       CASE WHEN i.patentes_solicitudes_por_millon_hab IS NULL OR n.empresas_innovadoras_cooperan_universidades_pct IS NULL
                 THEN NULL
            WHEN i.patentes_solicitudes_por_millon_hab >= 100 AND n.empresas_innovadoras_cooperan_universidades_pct < 10
                 THEN 1
            ELSE 0 END AS es_patentes_sin_transferencia,
       CASE WHEN i.exportaciones_bienes_cbam_pct IS NULL OR a.es_mercado_emisiones_ets IS NULL
                 OR a.precio_carbono_ponderado_usd_t IS NULL THEN NULL
            WHEN i.exportaciones_bienes_cbam_pct >= 5 AND a.es_mercado_emisiones_ets = 0
                 AND a.precio_carbono_ponderado_usd_t = 0 THEN 1
            ELSE 0 END AS es_cbam_sin_precio_carbono
FROM base b
JOIN dim_pais p ON p.pais_id = b.pais_id
LEFT JOIN hecho_pais_ind_estructura e ON e.pais_id = b.pais_id AND e.anio = b.anio
LEFT JOIN hecho_pais_ind_cadenas c ON c.pais_id = b.pais_id AND c.anio = b.anio
LEFT JOIN hecho_pais_ind_insumos i ON i.pais_id = b.pais_id AND i.anio = b.anio
LEFT JOIN hecho_pais_ind_ambiente a ON a.pais_id = b.pais_id AND a.anio = b.anio
LEFT JOIN hecho_pais_ind_innovacion n ON n.pais_id = b.pais_id AND n.anio = b.anio
LEFT JOIN hecho_pais_jur_digital j ON j.pais_id = b.pais_id AND j.anio = b.anio;