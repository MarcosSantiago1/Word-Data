# Matriz maestra de 30 KPI epidemiológicos y de salud poblacional

Proyecto *Country Epidemiological & Population Health Intelligence*. Archivo generado por `salud_epidemiologica/extraer_salud_epidemiologica.py` desde `matriz_kpi.py` (no editar a mano).

- 30 KPI en 8 dimensiones; 141 variables nuevas descargadas, 33 que el proyecto ya tenía, 8 conceptos del paso demográfico y 18 calculadas.
- Detalle por variable (código, filtro, tipo de dato, países con dato, primer y último año): `variables_kpi.csv` y la hoja *Variables* de `matriz_maestra_30_kpi.xlsx`.
- Cómo se actualiza: `python salud_epidemiologica/extraer_salud_epidemiologica.py` (desde `etl/`) baja los datos a `datos/pais_epi_*_anual.csv` (clave iso3 + anio) y reescribe esta matriz; después `paso3_dimensiones_nuevas.py` los suma al panel y `modelo_unificado/construir_master.py` a la base (tablas `hecho_pais_epi_*`, vista `v_pais_epidemiologia` con las calculadas). La rutina mensual lo hace sola.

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

## Resumen de la matriz

| KPI | Dimensión | Indicador | Variables (nuevas) | Temporalidad |
|---|---|---|---|---|
| 1 | Carga de enfermedad y mortalidad | Mortalidad general y esperanza de vida ajustada por salud | 14 (8) | rezagado |
| 2 | Carga de enfermedad y mortalidad | Mortalidad materno-infantil y neonatal | 9 (5) | rezagado (control prenatal y parto asistido: adelantados) |
| 3 | Carga de enfermedad y mortalidad | Carga de enfermedades crónicas no transmisibles (ENT) | 9 (4) | rezagado (factores de riesgo: adelantados) |
| 4 | Carga de enfermedad y mortalidad | Carga de enfermedades transmisibles, desatendidas y prevenibles | 10 (8) | intermedio (los brotes son adelantados de crisis del sistema) |
| 5 | Demografía y transición epidemiológica | Estructura etaria, envejecimiento y dependencia sanitaria | 4 (1) | adelantado (anticipa demanda) |
| 6 | Demografía y transición epidemiológica | Fecundidad, natalidad y distribución territorial de la población | 4 (0) | adelantado |
| 7 | Demografía y transición epidemiológica | Movilidad poblacional, migración y vulnerabilidad sanitaria | 5 (1) | adelantado (flujos) y rezagado (lesiones) |
| 8 | Demografía y transición epidemiológica | Salud mental, suicidio y consumo de sustancias | 9 (5) | rezagado (alcohol y violencia: adelantados) |
| 9 | Sistemas de salud y cobertura | Cobertura efectiva y acceso geográfico y financiero | 11 (9) | intermedio |
| 10 | Sistemas de salud y cobertura | Capacidad hospitalaria, cuidados críticos y dotación de insumos | 8 (7) | intermedio |
| 11 | Sistemas de salud y cobertura | Fuerza laboral sanitaria y distribución territorial | 5 (3) | adelantado (la falta de personal anticipa caída de cobertura) |
| 12 | Sistemas de salud y cobertura | Calidad asistencial, seguridad del paciente y evitabilidad | 6 (4) | rezagado |
| 13 | Vigilancia, laboratorio y respuesta | Capacidad de vigilancia epidemiológica y oportunidad de reporte | 4 (4) | adelantado |
| 14 | Vigilancia, laboratorio y respuesta | Red diagnóstica, capacidad de laboratorio y genómica | 7 (6) | adelantado |
| 15 | Vigilancia, laboratorio y respuesta | Preparación ante brotes, epidemias y emergencias sanitarias | 6 (6) | adelantado |
| 16 | Vigilancia, laboratorio y respuesta | Bioseguridad, contención y riesgo de amenazas biológicas | 4 (4) | adelantado |
| 17 | Resistencia antimicrobiana y farmacovigilancia | Resistencia a los antimicrobianos (RAM) y uso racional | 3 (3) | adelantado (anticipa letalidad futura) |
| 18 | Resistencia antimicrobiana y farmacovigilancia | Inmunización poblacional y confianza vacunal | 11 (9) | adelantado |
| 19 | Resistencia antimicrobiana y farmacovigilancia | Disponibilidad, cadena de frío y farmacovigilancia | 6 (5) | intermedio |
| 20 | Determinantes sociales y equidad en salud | Brechas socioeconómicas y geográficas en mortalidad | 23 (14) | rezagado |
| 21 | Determinantes sociales y equidad en salud | Nutrición, seguridad alimentaria y malnutrición dual | 10 (7) | adelantado (nutrición infantil predice salud adulta) |
| 22 | Determinantes sociales y equidad en salud | Agua segura, saneamiento e higiene (WASH) | 6 (6) | adelantado (anticipa diarreas y desnutrición) |
| 23 | Determinantes sociales y equidad en salud | Salud ocupacional y exposición laboral | 5 (4) | rezagado |
| 24 | Salud ambiental y One Health | Contaminación atmosférica y carga atribuible | 4 (4) | adelantado (exposición) y rezagado (mortalidad) |
| 25 | Salud ambiental y One Health | Cambio climático, eventos extremos y vectores | 6 (4) | adelantado |
| 26 | Salud ambiental y One Health | Interfaz humano-animal-ecosistema y zoonosis | 5 (5) | adelantado |
| 27 | Salud digital, información y gobernanza | Calidad de registros vitales y subregistro de mortalidad | 3 (2) | estructural (condiciona la calidad de los demás KPI) |
| 28 | Salud digital, información y gobernanza | Madurez de historia clínica, interoperabilidad y analítica sanitaria | 10 (9) | adelantado |
| 29 | Salud digital, información y gobernanza | Gobernanza sanitaria, rectoría y transparencia de datos | 9 (4) | estructural |
| 30 | Salud digital, información y gobernanza | Inserción en redes globales de alerta y cooperación sanitaria | 5 (3) | intermedio |

## Fichas por KPI

### 1. Mortalidad general y esperanza de vida ajustada por salud
*Carga de enfermedad y mortalidad*

- **A. Conceptualización.** Cuántos años vive en promedio una persona y cuántos de ellos en buena salud. La HALE descuenta de la esperanza de vida los años vividos con discapacidad (AVD), ponderados por gravedad. Resume el resultado final del sistema y de los determinantes: es el indicador de impacto por excelencia.
- **B. Variables y métricas.** HALE al nacer y a los 60 (Sullivan: Σ nLx·(1 - prevalencia ponderada de discapacidad) / lx); esperanza de vida; años vividos con mala salud = e0 - HALE; 45q15 (probabilidad de morir entre 15 y 60); % de muertes por lesiones; mortalidad vial. Simples: e0, 45q15. Compuesto: HALE. Fórmula: anios_vividos_con_mala_salud = e0(OMS) - HALE; pct_vida_con_mala_salud = 100·(e0 - HALE)/e0
- **C. Interpretación.** Favorable: HALE alta y creciente, brecha e0 - HALE estable o en baja, 45q15 baja. Desfavorable: HALE estancada con e0 en suba (más años, pero enfermos); 45q15 alta (muerte adulta prematura). Umbrales: Sin umbral absoluto: se compara con pares (región y nivel de ingreso) y contra la propia tendencia. ODS 3.6: reducir a la mitad las muertes viales (Decenio de Acción 2021-2030). Sesgos y limitaciones: HALE y e0 de la OMS son modeladas (GHE): en países sin registro vital completo dependen de modelos y no de muertes observadas. La prevalencia de discapacidad proviene del GBD y comparte su incertidumbre.
- **D. Gobernanza.** Mide el resultado agregado de la rectoría: un Ministerio que mejora cobertura pero no HALE tiene problemas de calidad o de determinantes fuera del sector. Su caída es señal de crisis sistémica (conflicto, pandemia, colapso económico).
- **E. Evolución.** Mirar variación a 5, 10 y 20 años; la caída de 2020-2021 por COVID-19 es coyuntural y debe separarse de la tendencia. Señal temprana: aumento de 45q15 masculina (violencia, alcohol, ENT).
- **F. Fuentes.** OMS Global Health Estimates (GHO WHOSIS_000001/2/4/7), IHME GBD, ONU WPP, registros vitales nacionales.
- **Variables en la base:** `anios_vividos_con_mala_salud`, `pct_vida_con_mala_salud`, `esperanza_vida_oms_nacer_anios`, `hale_60_anios`, `hale_nacer_anios`, `hale_nacer_hombres_anios`, `hale_nacer_mujeres_anios`, `mortalidad_adultos_15_60_x1000`, `mortalidad_transito_x100k`, `muertes_lesiones_pct`, `brecha de esperanza de vida por sexo y rectangularización`, `esperanza de vida a los 65 y tablas de vida (OMS LIFE_*)`, `mortalidad_general_x1000`, `esperanza_vida`
- **Vacíos de datos:** AVAD/DALY por causa y país (OMS GHE e IHME) no están en la API abierta del proyecto: se necesita habilitar vizhub.healthdata.org o el portal de la OMS.

### 2. Mortalidad materno-infantil y neonatal
*Carga de enfermedad y mortalidad*

- **A. Conceptualización.** Muertes de mujeres por causas del embarazo, parto y puerperio, y de niños desde la gestación tardía hasta los 5 años. Es el trazador más sensible del acceso a atención calificada y del estatus social de la mujer.
- **B. Variables y métricas.** Razón de mortalidad materna (RMM) = muertes maternas / nacidos vivos × 100.000; mortinatalidad por 1.000 nacimientos; neonatal, infantil y menores de 5 por 1.000 nacidos vivos (probabilidades de tabla de vida); bajo peso al nacer; parto asistido; control prenatal 4+. Fórmula: RMM = muertes maternas × 100.000 / nacidos vivos; razón neonatal/menores de 5 = NMR / U5MR
- **C. Interpretación.** Favorable: RMM < 70 y descendente; neonatal ≤ 12 y menores de 5 ≤ 25 por 1.000 (metas ODS 3.1 y 3.2); parto asistido > 95 %. Desfavorable: RMM alta con parto asistido alto (problema de calidad, no de acceso); peso creciente de la mortalidad neonatal dentro de la de menores de 5 sin baja del nivel. Umbrales: ODS 3.1: RMM mundial < 70 por 100.000 a 2030; ODS 3.2: neonatal ≤ 12, menores de 5 ≤ 25 por 1.000. Sesgos y limitaciones: RMM modelada (MMEIG) con intervalos muy amplios donde no hay registro; la mortalidad materna se subregistra aun con registro vital completo (mala clasificación de causa). El bajo peso al nacer se mide mal donde muchos partos no se pesan.
- **D. Gobernanza.** Revela la capacidad de garantizar una red obstétrica y neonatal con derivación oportuna. Una suba de la RMM erosiona rápidamente la confianza en el sistema público.
- **E. Evolución.** Tendencia estructural descendente en casi todo el mundo; repuntes coyunturales por COVID-19, conflictos o colapso de servicios. Señal temprana: caída del control prenatal o del parto institucional.
- **F. Fuentes.** MMEIG (OMS, UNICEF, UNFPA, BM), UN IGME, encuestas DHS/MICS, estadísticas vitales.
- **Variables en la base:** `bajo_peso_al_nacer_pct`, `control_prenatal_4_visitas_pct`, `mortalidad_materna_x100k_nacidos`, `mortinatalidad_x1000_nacimientos`, `parto_asistido_personal_calificado_pct`, `fecundidad adolescente`, `edad media a la maternidad`, `mortalidad_menores_5_por_1000_nacidos`, `mortalidad_neonatal_por_1000_nacidos`, `mortalidad_infantil`
- **Vacíos de datos:** Near miss materno y auditoría de muertes maternas: sin base comparable abierta.

### 3. Carga de enfermedades crónicas no transmisibles (ENT)
*Carga de enfermedad y mortalidad*

- **A. Conceptualización.** Peso de las enfermedades cardiovasculares, cáncer, diabetes y respiratorias crónicas, y de sus factores de riesgo. Marca el avance de la transición epidemiológica y la presión futura sobre el sistema.
- **B. Variables y métricas.** Probabilidad de morir entre 30 y 70 por las 4 ENT (ODS 3.4.1); tasa de mortalidad por ENT estandarizada por edad; prevalencias estandarizadas de tabaquismo, inactividad física, hipertensión, diabetes y obesidad; subíndice UHC de ENT. Fórmula: 30q40 (ENT) = 1 - Π(1 - 5qx) para x = 30..65 con tasas específicas por las 4 ENT
- **C. Interpretación.** Favorable: 30q40 en descenso de 1/3 entre 2015 y 2030; tabaquismo en baja relativa ≥ 30 %. Desfavorable: Mortalidad ENT estandarizada estable o en suba; obesidad y diabetes en alza simultánea. Umbrales: ODS 3.4: reducir 1/3 la mortalidad prematura por ENT (2015-2030); metas mundiales OMS: -30 % tabaco, -15 % inactividad física a 2030, detener el aumento de diabetes y obesidad. Sesgos y limitaciones: Usar siempre tasas estandarizadas para comparar países con distinta estructura etaria (la tasa cruda castiga a los países envejecidos). Las prevalencias son modeladas (NCD-RisC) con encuestas escasas.
- **D. Gobernanza.** Exige rectoría intersectorial (impuestos, etiquetado, regulación de publicidad) más que hospitalaria: indica si el Ministerio puede imponer políticas de prevención a industrias poderosas.
- **E. Evolución.** Estructural: sube con el envejecimiento; la tasa estandarizada debería bajar. Señal temprana: obesidad infantil y sedentarismo adolescente.
- **F. Fuentes.** OMS GHE y NCD-RisC, encuestas STEPS, registros de cáncer (GLOBOCAN/IARC), IHME GBD.
- **Variables en la base:** `inactividad_fisica_adultos_pct`, `mortalidad_ent_estandarizada_x100k`, `tabaquismo_estandarizado_pct`, `uhc_subindice_ent`, `diabetes_prevalencia_pct`, `hipertension_prevalencia_pct`, `muertes_ent_pct`, `obesidad_adultos_pct`, `mortalidad_ent_30_70_pct`
- **Vacíos de datos:** Mortalidad por causa específica (cardiovascular, cáncer) por país y año: en la API abierta solo hay el total ENT; el detalle necesita el portal de la OMS (data.who.int) o IHME.

### 4. Carga de enfermedades transmisibles, desatendidas y prevenibles
*Carga de enfermedad y mortalidad*

- **A. Conceptualización.** Incidencia y mortalidad de TB, VIH, malaria, hepatitis, ETD y enfermedades inmunoprevenibles. Indica exposición, transmisión activa y fallas de prevención.
- **B. Variables y métricas.** Incidencia de TB por 100.000; nuevas infecciones de VIH por 1.000 no infectados; incidencia de malaria por 1.000 en riesgo; prevalencia de HBsAg en menores de 5; personas que requieren intervenciones contra ETD; casos de sarampión; % de muertes transmisibles/maternas/nutricionales. Fórmula: Incidencia = casos nuevos / población expuesta (persona-tiempo) × 10ⁿ
- **C. Interpretación.** Favorable: Descensos sostenidos; sarampión en cero (eliminación); HBsAg < 0,1 % en menores de 5. Desfavorable: Brotes de inmunoprevenibles; TB estancada; malaria en suba en zonas que la habían controlado. Umbrales: Estrategia Fin de la TB: -80 % incidencia 2015-2030; malaria GTS: -90 % a 2030; hepatitis B: HBsAg ≤ 0,1 % en menores de 5 a 2030; TB de baja incidencia < 10 por 100.000. Sesgos y limitaciones: Casos notificados ≠ casos reales (subnotificación variable); la malaria solo existe para países endémicos: un vacío no es cero. Las estimaciones de VIH dependen de los modelos de ONUSIDA (Spectrum).
- **D. Gobernanza.** Brotes de enfermedades prevenibles son el mayor golpe a la legitimidad sanitaria y alimentan la desconfianza vacunal; la TB revela abandono de poblaciones vulnerables (cárceles, migrantes).
- **E. Evolución.** Estructural a la baja con desarrollo; shocks por conflictos, migraciones masivas o interrupción de programas (COVID-19 hizo caer la detección de TB). Señal temprana: caída de coberturas vacunales.
- **F. Fuentes.** OMS (Global TB Report, World Malaria Report), ONUSIDA, OMS hepatitis, OMS NTD, IHME.
- **Variables en la base:** `casos_sarampion_x_millon`, `personas_requieren_intervenciones_etd_pct`, `casos_sarampion_notificados`, `hepatitis_b_prevalencia_menores_5_pct`, `incidencia_malaria_x1000_en_riesgo`, `incidencia_tuberculosis_x100k`, `mortalidad_tuberculosis_vih_negativos_x100k`, `muertes_transmisibles_maternas_nutricionales_pct`, `nuevas_infecciones_vih_x1000_no_infectados`, `personas_requieren_intervenciones_etd`
- **Vacíos de datos:** Dengue, cólera y otras arbovirosis por país: no hay serie abierta accesible (OPS PLISA y la OMS dengue no están habilitados).

### 5. Estructura etaria, envejecimiento y dependencia sanitaria
*Demografía y transición epidemiológica*

- **A. Conceptualización.** Cómo cambia la demanda de atención con la edad. El envejecimiento multiplica la carga de ENT, multimorbilidad y dependencia funcional.
- **B. Variables y métricas.** Índice de envejecimiento, población 65+ y 80+, relación de dependencia de vejez (del paso demográfico); HALE a los 60; esperanza de vida a los 65. Fórmula: Dependencia sanitaria de vejez = población 65+ / población 15-64 × 100, ponderable por años con mala salud a los 60 (e60 - HALE60).
- **C. Interpretación.** Favorable: Envejecimiento con HALE60 en suba (compresión de la morbilidad). Desfavorable: Envejecimiento rápido con HALE60 estancada (expansión de la morbilidad). Umbrales: No hay umbral sanitario fijo; el ritmo (años para pasar de 7 % a 14 % de 65+) importa más que el nivel. Sesgos y limitaciones: Es estructura, no desempeño: no debe castigar el puntaje del sistema; se usa para ajustar y elegir pares.
- **D. Gobernanza.** Pone a prueba la planificación de cuidados de largo plazo, geriatría y financiamiento.
- **E. Evolución.** Estructural y predecible a 20 años (cohortes ya nacidas).
- **F. Fuentes.** ONU WPP, OMS GHE (HALE60), tablas de vida OMS. Lo baja el paso demografia_poblacional.
- **Variables en la base:** `hale_60_anios`, `esperanza de vida a los 65 y tablas de vida (OMS LIFE_*)`, `relaciones de dependencia joven`, `de vejez y total`, `índice de envejecimiento`, `edad mediana`, `población 65+ y 80+`
- **Vacíos de datos:** Camas de cuidados de largo plazo: solo 2017 y 31 países.

### 6. Fecundidad, natalidad y distribución territorial de la población
*Demografía y transición epidemiológica*

- **A. Conceptualización.** Nivel de reproducción y dónde vive la población: define demanda materno-infantil y la geografía del acceso.
- **B. Variables y métricas.** TGF, tasa bruta de natalidad, fecundidad adolescente, urbanización y densidad (paso demográfico). Fórmula: TGF = 5 × Σ tasas específicas de fecundidad por edad (15-49)
- **C. Interpretación.** Favorable: Fecundidad adolescente baja; población concentrada donde hay servicios (o servicios que siguen a la población dispersa). Desfavorable: Fecundidad adolescente alta (riesgo materno y perinatal); población rural dispersa sin red. Umbrales: Sin umbral sanitario; la fecundidad adolescente se compara con pares. Sesgos y limitaciones: Estructural: se usa para contexto y comparación entre pares, no para puntuar gestión.
- **D. Gobernanza.** Revela si la planificación territorial de la red de servicios acompaña a la población.
- **E. Evolución.** Estructural; caídas abruptas de natalidad (post-2015 en América Latina) cambian la demanda pediátrica.
- **F. Fuentes.** ONU WPP, estadísticas vitales, censos (paso demografia_poblacional).
- **Variables en la base:** `fecundidad adolescente`, `edad media a la maternidad`, `urbanización`, `densidad y concentración territorial`, `fecundidad_hijos_por_mujer`, `natalidad_x1000`
- **Vacíos de datos:** —

### 7. Movilidad poblacional, migración y vulnerabilidad sanitaria
*Demografía y transición epidemiológica*

- **A. Conceptualización.** Población migrante, refugiada o desplazada y su exposición a riesgos de salud (barreras de acceso, trabajo precario, brotes).
- **B. Variables y métricas.** Stock de migrantes (% de la población), saldo migratorio, refugiados y desplazados (paso demográfico); lesiones laborales fatales en migrantes y su razón respecto del total. Fórmula: razón = tasa de lesiones fatales en migrantes / tasa en el total de trabajadores
- **C. Interpretación.** Favorable: Razón cercana a 1 (sin penalidad de ser migrante). Desfavorable: Razón > 1,5; grandes flujos de desplazamiento forzado sin cobertura. Umbrales: Sin umbral internacional. Sesgos y limitaciones: ILOSTAT solo tiene la apertura migrante para un subconjunto de países (mayormente Europa).
- **D. Gobernanza.** Mide si el sistema protege a quienes no votan: indicador de equidad y de riesgo de brotes.
- **E. Evolución.** Coyuntural (crisis migratorias) sobre una base estructural.
- **F. Fuentes.** ONU DESA (stock), ACNUR, IDMC, OIT ILOSTAT (ODS 8.8.1).
- **Variables en la base:** `razon_lesiones_fatales_migrantes_total`, `lesiones_fatales_trabajo_migrantes_x100k`, `refugiados`, `desplazados internos y tasas de migración`, `saldo_migratorio_neto`, `stock_migrantes_pct_poblacion`
- **Vacíos de datos:** Cobertura sanitaria de migrantes por país: no existe serie comparable.

### 8. Salud mental, suicidio y consumo de sustancias
*Demografía y transición epidemiológica*

- **A. Conceptualización.** Carga de los trastornos mentales y por uso de sustancias y capacidad del sistema para atenderlos.
- **B. Variables y métricas.** Tasa de suicidio estandarizada por edad y por sexo (ya en el proyecto); consumo de alcohol puro por persona 15+; psiquiatras y camas de salud mental por 100.000; violencia de pareja. Fórmula: Tasa estandarizada = Σ (tasa por edad × peso de la población estándar OMS)
- **C. Interpretación.** Favorable: Suicidio estandarizado en baja de 1/3 (ODS 3.4.2); camas en hospital general más que en monovalentes (modelo comunitario). Desfavorable: Suicidio en suba con brecha por sexo creciente; alcohol en alza. Umbrales: ODS 3.4.2: -1/3 la tasa de suicidio 2015-2030; OMS: -20 % el consumo nocivo de alcohol a 2030 (vs 2010). Sesgos y limitaciones: El suicidio se subregistra donde está penalizado o estigmatizado (se clasifica como causa indeterminada). El Atlas de Salud Mental es autoinformado y no anual.
- **D. Gobernanza.** Contradicción típica: baja mortalidad infantil con crisis de salud mental adolescente. La desinstitucionalización sin red comunitaria es una señal de alarma.
- **E. Evolución.** Mirar 5 y 10 años; shocks: crisis económicas (suba masculina), pandemia.
- **F. Fuentes.** OMS GHE (MH_12), Atlas de Salud Mental OMS, OMS GISAH (alcohol), UNODC.
- **Variables en la base:** `camas_salud_mental_x100k`, `alcohol_litros_puros_per_capita`, `camas_hospital_psiquiatrico_x100k`, `camas_salud_mental_hospital_general_x100k`, `psiquiatras_x100k`, `violencia_pareja_ultimo_anio_mujeres_pct`, `suicidio_estandarizado_hombres_x100k`, `suicidio_estandarizado_mujeres_x100k`, `suicidio_estandarizado_total_x100k`
- **Vacíos de datos:** Prevalencia de depresión/ansiedad y muertes por sobredosis por país y año: IHME/UNODC no habilitados.

### 9. Cobertura efectiva y acceso geográfico y financiero
*Sistemas de salud y cobertura*

- **A. Conceptualización.** Si la población recibe los servicios esenciales que necesita sin empobrecerse.
- **B. Variables y métricas.** Índice de cobertura de servicios esenciales (ODS 3.8.1) y sus subíndices; gasto de bolsillo % del gasto en salud; gasto catastrófico > 10 % y > 25 % (ODS 3.8.2); gasto en salud per cápita. Fórmula: Índice UHC = media geométrica de 14 indicadores trazadores en 4 subíndices
- **C. Interpretación.** Favorable: Índice UHC ≥ 80; gasto de bolsillo < 15-20 % del gasto en salud; gasto catastrófico en baja. Desfavorable: Cobertura alta con gasto catastrófico alto (acceso que empobrece). Umbrales: OMS (Informe 2010): el gasto catastrófico se vuelve raro cuando el gasto de bolsillo es < 15-20 %. Sesgos y limitaciones: El índice UHC mide cobertura de intervenciones, no calidad (cobertura nominal vs efectiva). El gasto catastrófico viene de encuestas de hogares cada 3-5 años.
- **D. Gobernanza.** Núcleo de la legitimidad del sistema: el gasto de bolsillo alto es una fuente directa de malestar social.
- **E. Evolución.** Tendencia estructural lenta; shocks: devaluaciones, pandemia.
- **F. Fuentes.** OMS/BM Tracking UHC, OMS GHED, encuestas de ingresos y gastos.
- **Variables en la base:** `gasto_bolsillo_pct_gasto_salud`, `gasto_catastrofico_10_pct_poblacion`, `gasto_catastrofico_25_pct_poblacion`, `gasto_salud_per_capita_usd`, `indice_cobertura_uhc`, `riesgo_gasto_catastrofico_cirugia_pct`, `uhc_subindice_capacidad_acceso`, `uhc_subindice_infecciosas`, `uhc_subindice_materno_infantil`, `gasto_salud_pct_gasto_pub`, `gasto_salud_pct_pib`
- **Vacíos de datos:** Distancia/tiempo al establecimiento más cercano: sin serie mundial abierta.

### 10. Capacidad hospitalaria, cuidados críticos y dotación de insumos
*Sistemas de salud y cobertura*

- **A. Conceptualización.** Infraestructura física y tecnológica para internar, operar y diagnosticar.
- **B. Variables y métricas.** Camas por 10.000 (OMS) y por 1.000 (BM); tomógrafos y resonadores por millón; procedimientos quirúrgicos por 100.000; SPAR C8 (prestación de servicios) y C8.3 (continuidad). Fórmula: Densidad = recursos / población × 10ⁿ
- **C. Interpretación.** Favorable: Volumen quirúrgico ≥ 5.000 por 100.000 (Lancet Commission on Global Surgery); continuidad SPAR ≥ 80. Desfavorable: Muchas camas con baja ocupación y poca tecnología (modelo hospitalocéntrico ineficiente) o muy pocas camas con ocupación crónica > 90 %. Umbrales: No hay norma OMS de camas por habitante; se compara con pares. Sesgos y limitaciones: Camas: sentido ambiguo (más no siempre es mejor). Datos de equipos: encuesta OMS esporádica.
- **D. Gobernanza.** Indica capacidad de absorber picos (pandemias, desastres) y de sostener servicios esenciales.
- **E. Evolución.** Estructural; la caída de camas por habitante puede ser eficiencia (ambulatorización) o deterioro.
- **F. Fuentes.** OMS (GHO WHS6_102, DEVICES), BM, Lancet Commission on Global Surgery, OCDE.
- **Variables en la base:** `uhc_subindice_capacidad_acceso`, `camas_hospital_oms_x10000`, `procedimientos_quirurgicos_x100k`, `resonadores_x_millon`, `spar_c08_3_continuidad_servicios_esenciales`, `spar_c08_prestacion_servicios`, `tomografos_x_millon`, `camas_hospital_x1000`
- **Vacíos de datos:** Camas de cuidados intensivos por país: solo OCDE/estudios puntuales, sin serie mundial abierta.

### 11. Fuerza laboral sanitaria y distribución territorial
*Sistemas de salud y cobertura*

- **A. Conceptualización.** Disponibilidad de médicos, enfermería, partería, farmacia y especialistas quirúrgicos.
- **B. Variables y métricas.** Médicos por 1.000; enfermería y partería por 10.000; farmacéuticos; cirujanos/anestesistas/obstetras por 100.000; SPAR C6 (recursos humanos y refuerzo). Fórmula: Umbral ODS = (médicos + enfermería + partería) por 10.000
- **C. Interpretación.** Favorable: ≥ 44,5 médicos + enfermería + partería por 10.000; ≥ 20 especialistas quirúrgicos por 100.000. Desfavorable: Razón enfermería/médico < 1 (sistema médico-céntrico); emigración de personal. Umbrales: OMS, Estrategia Mundial de RRHH 2030: 44,5 por 10.000 (índice ODS); Lancet: 20 SAO por 100.000. Sesgos y limitaciones: Cuentas nacionales de personal: cuentan registrados, no activos; la distribución territorial interna no está en las bases mundiales.
- **D. Gobernanza.** Capacidad de retener y distribuir personal: termómetro de las condiciones laborales del sector.
- **E. Evolución.** Estructural; shocks: migración de enfermería a países ricos, burnout post-pandemia.
- **F. Fuentes.** OMS National Health Workforce Accounts, BM, OCDE.
- **Variables en la base:** `cirujanos_especialistas_x100k`, `enfermeria_parteria_x10000`, `spar_c06_recursos_humanos`, `farmaceuticos_cada_10000_hab`, `medicos_x1000`
- **Vacíos de datos:** Distribución urbano-rural del personal: solo nacional (para Argentina hay datos por provincia en el proyecto).

### 12. Calidad asistencial, seguridad del paciente y evitabilidad
*Sistemas de salud y cobertura*

- **A. Conceptualización.** Si la atención que se recibe logra los resultados esperables y sin daño.
- **B. Variables y métricas.** Mortalidad ENT 30-70 como aproximación a mortalidad evitable; razón mortalidad/incidencia de TB (letalidad aproximada); % de cesáreas; SPAR C9 (PCI) y C9.2 (vigilancia de IAAS). Fórmula: Letalidad aproximada TB = mortalidad TB / incidencia TB × 100
- **C. Interpretación.** Favorable: Cesáreas entre 10 y 15 %; letalidad TB < 10 %; PCI ≥ 80. Desfavorable: Cesáreas > 30 % (sobremedicalización) o < 5 % (falta de acceso); letalidad TB > 15 %. Umbrales: OMS: tasa de cesáreas poblacional 10-15 %; meta Fin de la TB: letalidad ≤ 6,5 % a 2025. Sesgos y limitaciones: La mortalidad evitable propiamente dicha (HAQ, OCDE) no está disponible en abierto; la razón TB es una aproximación (numerador solo sin VIH).
- **D. Gobernanza.** Revela capacidad regulatoria (acreditación, auditoría). Las fallas de calidad generan litigios y desconfianza aun con buena cobertura.
- **E. Evolución.** Lenta; mirar 10 años.
- **F. Fuentes.** OMS (GHO, SPAR), IHME HAQ Index, OCDE Health Care Quality Indicators.
- **Variables en la base:** `mortalidad_ent_30_70_pct`, `mortalidad_tuberculosis_vih_negativos_x100k`, `razon_mortalidad_incidencia_tuberculosis_pct`, `cesareas_pct`, `spar_c09_2_vigilancia_iaas`, `spar_c09_prevencion_control_infecciones`
- **Vacíos de datos:** Índice HAQ e infecciones asociadas a la atención por país: no habilitados.

### 13. Capacidad de vigilancia epidemiológica y oportunidad de reporte
*Vigilancia, laboratorio y respuesta*

- **A. Conceptualización.** Capacidad del país para detectar, verificar e informar eventos de salud pública a tiempo.
- **B. Variables y métricas.** SPAR C5 (vigilancia), C5.1 (alerta temprana), C5.2 (gestión de eventos); promedio SPAR. Fórmula: Puntaje SPAR = nivel 1-5 de cada atributo → 0-100; capacidad = promedio de sus indicadores
- **C. Interpretación.** Favorable: Nivel 4-5 (61-100) en C5. Desfavorable: ≤ 40 (niveles 1-2): detección tardía; eventos que se conocen por medios antes que por el sistema. Umbrales: SPAR: 5 niveles (1: ≤ 20; 2: 21-40; 3: 41-60; 4: 61-80; 5: 81-100). Métrica 7-1-7 (detectar en 7 días, notificar en 1, responder en 7) como referencia operativa. Sesgos y limitaciones: Autoevaluación del propio Estado (sesgo de deseabilidad); no mide oportunidad real.
- **D. Gobernanza.** Es el corazón de la seguridad sanitaria nacional y del cumplimiento del RSI (2005).
- **E. Evolución.** Desde 2021 (SPAR 2.ª ed.); series previas 2010-2020 no son comparables 1 a 1.
- **F. Fuentes.** OMS e-SPAR, Evaluaciones Externas Conjuntas (JEE), CDC/ECDC.
- **Variables en la base:** `spar_c05_1_alerta_temprana`, `spar_c05_2_gestion_eventos`, `spar_c05_vigilancia`, `spar_totl_promedio_15_capacidades`
- **Vacíos de datos:** Oportunidad real (7-1-7) por país: no hay base pública.

### 14. Red diagnóstica, capacidad de laboratorio y genómica
*Vigilancia, laboratorio y respuesta*

- **A. Conceptualización.** Capacidad para confirmar diagnósticos, transportar muestras y secuenciar patógenos.
- **B. Variables y métricas.** SPAR C4 y sus subindicadores (transporte de muestras, calidad, modalidades, red diagnóstica); técnicos de laboratorio por 100.000. Fórmula: Densidad = técnicos × 10⁵ / población
- **C. Interpretación.** Favorable: C4 ≥ 80; red diagnóstica con laboratorios de referencia acreditados. Desfavorable: C4.1 bajo (las muestras no llegan) aunque haya laboratorio central bueno. Umbrales: Niveles SPAR (ver KPI 13). Sesgos y limitaciones: Autoevaluación. La capacidad genómica no tiene indicador oficial por país.
- **D. Gobernanza.** Sin laboratorio no hay vigilancia confirmada: base de la soberanía diagnóstica.
- **E. Evolución.** Salto de capacidad 2020-2022 (COVID-19); señal de deterioro: pérdida de esa capacidad.
- **F. Fuentes.** OMS e-SPAR, JEE, GISAID/NCBI (secuencias), redes GISRS y GLASS.
- **Variables en la base:** `tecnicos_laboratorio_x100k`, `spar_c04_1_transporte_muestras`, `spar_c04_3_calidad_laboratorio`, `spar_c04_4_modalidades_diagnostico`, `spar_c04_5_red_diagnostica`, `spar_c04_laboratorio`, `tecnicos_laboratorio`
- **Vacíos de datos:** Secuencias genómicas depositadas por país (GISAID/NCBI): no habilitado.

### 15. Preparación ante brotes, epidemias y emergencias sanitarias
*Vigilancia, laboratorio y respuesta*

- **A. Conceptualización.** Capacidad de planificar, financiar, coordinar y comunicar la respuesta a emergencias.
- **B. Variables y métricas.** Promedio SPAR de las 15 capacidades; C3 financiamiento; C7 gestión de emergencias; C10 comunicación de riesgos; series 2010-2017 y 2018-2020. Fórmula: SPAR total = promedio simple de las 15 capacidades
- **C. Interpretación.** Favorable: ≥ 80 con capacidades parejas (sin eslabones débiles). Desfavorable: Promedio aceptable con alguna capacidad ≤ 40 (el eslabón débil define la respuesta). Umbrales: Niveles SPAR. El GHS Index 2021 sirve de contraste externo (no habilitado). Sesgos y limitaciones: Puntajes altos no predijeron el desempeño en COVID-19: deben leerse junto a resultados.
- **D. Gobernanza.** Mide la capacidad ejecutiva del Ministerio en crisis y su coordinación con otras áreas.
- **E. Evolución.** Comparar dentro de cada edición; mirar cambios post-pandemia.
- **F. Fuentes.** OMS e-SPAR (GHO SDGIHR2021, SDGIHR2018, SDGIHR), JEE, GHS Index.
- **Variables en la base:** `spar_totl_promedio_15_capacidades`, `rsi_cuestionario_2010_2017_promedio`, `spar_1ra_edicion_promedio_13_capacidades`, `spar_c03_financiamiento`, `spar_c07_gestion_emergencias`, `spar_c10_comunicacion_riesgos`
- **Vacíos de datos:** GHS Index y JEE: no habilitados en la red del entorno.

### 16. Bioseguridad, contención y riesgo de amenazas biológicas
*Vigilancia, laboratorio y respuesta*

- **A. Conceptualización.** Capacidad de evitar liberaciones accidentales o deliberadas de agentes biológicos y de contener eventos químicos, radiológicos y en fronteras.
- **B. Variables y métricas.** SPAR C4.2 (bioseguridad y bioprotección de laboratorio), C11 (puntos de entrada), C14 (químicos), C15 (radiológicos). Fórmula: Promedio de las 4 capacidades (subíndice de contención)
- **C. Interpretación.** Favorable: C4.2 ≥ 80 y C11 ≥ 80. Desfavorable: Laboratorios de alta contención con C4.2 bajo. Umbrales: Niveles SPAR. Sesgos y limitaciones: Autoevaluación; no hay registro público de laboratorios BSL-3/4 por país.
- **D. Gobernanza.** Seguridad nacional y diplomacia sanitaria (Convención de Armas Biológicas).
- **E. Evolución.** Estructural; mirar cambios bruscos entre ediciones.
- **F. Fuentes.** OMS e-SPAR, JEE, Global BioLabs, GHS Index.
- **Variables en la base:** `spar_c04_2_bioseguridad_laboratorio`, `spar_c11_puntos_entrada`, `spar_c14_eventos_quimicos`, `spar_c15_emergencias_radiologicas`
- **Vacíos de datos:** Laboratorios BSL-4 por país (Global BioLabs): no habilitado.

### 17. Resistencia a los antimicrobianos (RAM) y uso racional
*Resistencia antimicrobiana y farmacovigilancia*

- **A. Conceptualización.** Proporción de infecciones causadas por bacterias resistentes y calidad del uso de antibióticos.
- **B. Variables y métricas.** % de bacteriemias por E. coli resistente a cefalosporinas de 3.ª generación y por SARM (ODS 3.d.2); SPAR C9 (PCI). Fórmula: % resistente = aislamientos resistentes / aislamientos testeados × 100
- **C. Interpretación.** Favorable: Valores bajos y estables con vigilancia de cobertura amplia. Desfavorable: E. coli resistente > 40 % (opciones terapéuticas agotadas) o en suba rápida. Umbrales: Declaración política ONU 2024: -10 % muertes asociadas a RAM a 2030 y ≥ 70 % del consumo humano de antibióticos del grupo Access (AWaRe). Sesgos y limitaciones: Vigilancia hospitalaria: sesga hacia casos graves; pocos aislamientos dan proporciones inestables; un país sin dato no es un país sin resistencia.
- **D. Gobernanza.** Revela capacidad regulatoria sobre venta de antibióticos y uso veterinario (One Health).
- **E. Evolución.** Riesgo estructural a 10 años; mirar pendiente, no nivel de un año.
- **F. Fuentes.** OMS GLASS, ECDC EARS-Net, TrACSS (FAO-OMS-WOAH), IHME/GRAM.
- **Variables en la base:** `spar_c09_prevencion_control_infecciones`, `ram_e_coli_resistente_cefalosporinas_pct`, `ram_staphylococcus_meticilino_resistente_pct`
- **Vacíos de datos:** Consumo de antibióticos AWaRe (GLASS-AMU) y TrACSS: no están en la API abierta.

### 18. Inmunización poblacional y confianza vacunal
*Resistencia antimicrobiana y farmacovigilancia*

- **A. Conceptualización.** Cobertura de vacunas del calendario y su sostenibilidad.
- **B. Variables y métricas.** DTP3, MCV1, MCV2, neumococo, hepatitis B3, rotavirus, BCG, VPH (WUENIC); abandono MCV1-MCV2; casos de sarampión por millón. Fórmula: Abandono = MCV1 - MCV2 (puntos); cobertura = vacunados / cohorte objetivo
- **C. Interpretación.** Favorable: ≥ 90 % nacional en todas; MCV2 ≥ 95 % (inmunidad de rebaño del sarampión). Desfavorable: Cobertura alta con brotes (falla de cadena de frío, bolsones sin vacunar o sobreestimación del denominador). Umbrales: Agenda de Inmunización 2030: 90 % de cobertura; sarampión: ≥ 95 % con dos dosis. Sesgos y limitaciones: WUENIC combina datos administrativos (denominador incierto, puede superar 100 %) y encuestas.
- **D. Gobernanza.** Caídas de cobertura son la señal más temprana de pérdida de confianza institucional.
- **E. Evolución.** Mirar 5 años; COVID-19 provocó el mayor retroceso en 30 años.
- **F. Fuentes.** OMS/UNICEF WUENIC, OPS, Vaccine Confidence Project, Wellcome Global Monitor.
- **Variables en la base:** `casos_sarampion_x_millon`, `casos_sarampion_notificados`, `abandono_sarampion_mcv1_mcv2_pp`, `vacuna_bcg_pct`, `vacuna_dtp3_pct`, `vacuna_hepatitis_b3_pct`, `vacuna_neumococo_pct`, `vacuna_rotavirus_pct`, `vacuna_sarampion_1ra_dosis_pct`, `vacuna_sarampion_2da_dosis_pct`, `vacuna_vph_ninas_pct`
- **Vacíos de datos:** Confianza vacunal por país (Vaccine Confidence Project, Wellcome): no habilitado.

### 19. Disponibilidad, cadena de frío y farmacovigilancia
*Resistencia antimicrobiana y farmacovigilancia*

- **A. Conceptualización.** Si los medicamentos y vacunas esenciales están disponibles, se conservan y se vigilan sus efectos.
- **B. Variables y métricas.** Disponibilidad en el sector público de insulina, estatinas, metformina y morfina oral (1/0); SPAR C7.3 (logística y suministros); farmacéuticos por 10.000. Fórmula: Índice de disponibilidad = promedio de los 1/0 de medicamentos trazadores × 100
- **C. Interpretación.** Favorable: Todos los trazadores disponibles; C7.3 ≥ 80. Desfavorable: Falta de insulina o de morfina oral (falla grave de acceso a ENT y cuidados paliativos). Umbrales: Meta OMS (Plan ENT): 80 % de disponibilidad de medicamentos esenciales para ENT. Sesgos y limitaciones: Encuesta de capacidad ENT es autoinformada y binaria (disponibilidad 'general').
- **D. Gobernanza.** Revela capacidad de compra pública, regulación y logística.
- **E. Evolución.** Esporádica (encuestas 2013-2021).
- **F. Fuentes.** OMS NCD Country Capacity Survey, OMS e-SPAR, Programa de Monitoreo Internacional de Medicamentos (Uppsala).
- **Variables en la base:** `farmaceuticos_cada_10000_hab`, `es_estatinas_disponibles_sector_publico`, `es_insulina_disponible_sector_publico`, `es_metformina_disponible_sector_publico`, `es_morfina_oral_disponible_sector_publico`, `spar_c07_3_logistica_suministros`
- **Vacíos de datos:** Cadena de frío (evaluaciones EVM) y miembros del programa de farmacovigilancia de la OMS: sin API abierta.

### 20. Brechas socioeconómicas y geográficas en mortalidad
*Determinantes sociales y equidad en salud*

- **A. Conceptualización.** Desigualdad en resultados y acceso entre ricos y pobres, zonas urbanas y rurales, y sexos.
- **B. Variables y métricas.** Retraso de crecimiento quintil 1 vs quintil 5 y rural vs urbano; agua y saneamiento urbano vs rural; gasto catastrófico rural vs urbano; brecha de HALE por sexo; Gini y Palma. Fórmula: Brecha absoluta = Q1 - Q5 (o rural - urbano); brecha relativa = Q1 / Q5
- **C. Interpretación.** Favorable: Razón Q1/Q5 cercana a 1; brechas en reducción. Desfavorable: Mejora del promedio con brecha creciente (progreso que deja afuera a los pobres). Umbrales: Sin umbral; se sigue la tendencia (OMS Health Inequality Monitor). Sesgos y limitaciones: Datos desagregados solo en años de encuesta (DHS/MICS); la razón es inestable con prevalencias bajas.
- **D. Gobernanza.** La desigualdad visible en salud deteriora la cohesión social y la legitimidad.
- **E. Evolución.** Mirar 10 y 20 años.
- **F. Fuentes.** OMS Health Inequality Data Repository, JMP, DHS/MICS, BM.
- **Variables en la base:** `hale_nacer_hombres_anios`, `hale_nacer_mujeres_anios`, `brecha de esperanza de vida por sexo y rectangularización`, `violencia_pareja_ultimo_anio_mujeres_pct`, `brecha_agua_basica_urbano_rural_pp`, `brecha_gasto_catastrofico_rural_urbano_pp`, `brecha_hale_mujeres_menos_hombres_anios`, `brecha_retraso_crecimiento_rural_urbano_pp`, `brecha_saneamiento_basico_urbano_rural_pp`, `razon_retraso_crecimiento_pobre_rico`, `agua_basica_rural_pct`, `agua_basica_urbana_pct`, `gasto_catastrofico_10_rural_pct`, `gasto_catastrofico_10_urbano_pct`, `retraso_crecimiento_quintil_mas_pobre_pct`, `retraso_crecimiento_quintil_mas_rico_pct`, `retraso_crecimiento_rural_pct`, `retraso_crecimiento_urbano_pct`, `saneamiento_basico_rural_pct`, `saneamiento_basico_urbano_pct`, `gini`, `ratio_palma`, `pm25_exposicion_urbana_ugm3`
- **Vacíos de datos:** Mortalidad infantil por quintil de riqueza y mortalidad por nivel educativo: no están en la API abierta.

### 21. Nutrición, seguridad alimentaria y malnutrición dual
*Determinantes sociales y equidad en salud*

- **A. Conceptualización.** Coexistencia de desnutrición (retraso, emaciación, anemia) y exceso de peso.
- **B. Variables y métricas.** Retraso de crecimiento, emaciación y sobrepeso en menores de 5; sobrepeso en mujeres adultas; obesidad adulta; anemia en mujeres 15-49; subalimentación; inseguridad alimentaria (FIES); bandera de doble carga. Fórmula: Doble carga = (retraso ≥ 30 % o emaciación ≥ 15 %) y (sobrepeso mujeres ≥ 20 % o menores de 5 ≥ 15 %)
- **C. Interpretación.** Favorable: Retraso < 10 %, emaciación < 5 %, sobrepeso infantil < 5 %, anemia < 20 %. Desfavorable: Doble carga presente; anemia ≥ 40 % (problema grave). Umbrales: OMS-UNICEF (de Onis 2019) retraso: < 2,5 muy bajo, 2,5-10 bajo, 10-20 medio, 20-30 alto, ≥ 30 muy alto; emaciación: ≥ 15 % muy alto; anemia: 20-40 moderado, ≥ 40 grave. Sesgos y limitaciones: Emaciación solo en años de encuesta y muy estacional. Doble carga simplificada (sin delgadez).
- **D. Gobernanza.** Política alimentaria intersectorial (agro, comercio, educación, etiquetado).
- **E. Evolución.** Estructural; shocks por precios de alimentos y conflictos.
- **F. Fuentes.** UNICEF/OMS/BM JME, NCD-RisC, FAO (SOFI), OMS (anemia).
- **Variables en la base:** `obesidad_adultos_pct`, `es_doble_carga_malnutricion`, `anemia_mujeres_15_49_pct`, `emaciacion_menores_5_pct`, `inseguridad_alimentaria_moderada_grave_pct`, `retraso_crecimiento_menores_5_pct`, `sobrepeso_menores_5_pct`, `sobrepeso_mujeres_adultas_pct`, `subalimentacion_pct`, `pct_no_puede_pagar_dieta_saludable`
- **Vacíos de datos:** —

### 22. Agua segura, saneamiento e higiene (WASH)
*Determinantes sociales y equidad en salud*

- **A. Conceptualización.** Acceso a agua potable, saneamiento y lavado de manos, y su carga de enfermedad.
- **B. Variables y métricas.** Agua básica y gestionada de forma segura; saneamiento básico y seguro; higiene básica; mortalidad atribuida a WASH inseguro (ODS 3.9.2). Fórmula: Escalera JMP: sin mejorar < limitado < básico < gestionado de forma segura
- **C. Interpretación.** Favorable: Gestión segura universal (ODS 6.1 y 6.2 a 2030). Desfavorable: Básico alto con gestionado seguro bajo (agua que llega pero contaminada). Umbrales: ODS 6: acceso universal gestionado de forma segura a 2030. Sesgos y limitaciones: Estimaciones JMP interpoladas entre encuestas; el 'gestionado de forma seguro' falta en muchos países.
- **D. Gobernanza.** Infraestructura municipal y provincial: depende de rectoría fuera del Ministerio de Salud.
- **E. Evolución.** Estructural lenta.
- **F. Fuentes.** OMS/UNICEF JMP, OMS (carga atribuible).
- **Variables en la base:** `agua_basica_pct`, `agua_gestion_segura_pct`, `higiene_basica_pct`, `mortalidad_wash_inseguro_x100k`, `saneamiento_basico_pct`, `saneamiento_gestion_segura_pct`
- **Vacíos de datos:** —

### 23. Salud ocupacional y exposición laboral
*Determinantes sociales y equidad en salud*

- **A. Conceptualización.** Lesiones y muertes vinculadas al trabajo y exposición a tóxicos.
- **B. Variables y métricas.** Lesiones ocupacionales mortales y no mortales por 100.000 trabajadores (ODS 8.8.1); mortalidad por intoxicación no intencional (ODS 3.9.3); profesionales de salud ocupacional por 100.000. Fórmula: Tasa = lesiones / trabajadores cubiertos × 100.000
- **C. Interpretación.** Favorable: Lesiones mortales bajas y descendentes con registro amplio. Desfavorable: Lesiones no mortales muy bajas con mortales altas (subregistro de las no mortales). Umbrales: Sin umbral internacional. Sesgos y limitaciones: Registros de seguros de riesgos del trabajo: excluyen informalidad (subestiman en países con alta informalidad).
- **D. Gobernanza.** Capacidad de inspección laboral y regulación química.
- **E. Evolución.** Estructural.
- **F. Fuentes.** OIT ILOSTAT, OMS/OIT estimaciones conjuntas, OMS GHE.
- **Variables en la base:** `trabajadores_salud_ambiental_ocupacional_x100k`, `lesiones_fatales_trabajo_x100k`, `lesiones_no_fatales_trabajo_x100k`, `mortalidad_intoxicacion_no_intencional_x100k`, `trabajadores_salud_ambiental_ocupacional`
- **Vacíos de datos:** Carga de enfermedad ocupacional OMS/OIT por país y año: no en la API abierta.

### 24. Contaminación atmosférica y carga atribuible
*Salud ambiental y One Health*

- **A. Conceptualización.** Exposición a material particulado fino y muertes atribuibles al aire contaminado.
- **B. Variables y métricas.** PM2.5 media anual ponderada por población (total y urbana); mortalidad atribuible a contaminación ambiental y doméstica estandarizada (ODS 3.9.1); combustibles limpios para cocinar. Fórmula: Fracción atribuible poblacional = Σ P(RR - 1) / [Σ P(RR - 1) + 1]
- **C. Interpretación.** Favorable: PM2.5 ≤ 5 µg/m³ (guía OMS 2021); combustibles limpios ≈ 100 %. Desfavorable: PM2.5 > 35 (por encima de la meta intermedia 1). Umbrales: Guía OMS 2021: 5 µg/m³ anual; metas intermedias 35, 25, 15 y 10. Sesgos y limitaciones: PM2.5 modelada por satélite; la carga atribuible depende de funciones exposición-respuesta.
- **D. Gobernanza.** Regulación ambiental, energía y transporte: rectoría compartida.
- **E. Evolución.** Estructural; shocks por incendios forestales.
- **F. Fuentes.** OMS (GHO SDGPM25, SDGAIRBODA), BM, IHME, State of Global Air.
- **Variables en la base:** `combustibles_limpios_cocina_pct`, `mortalidad_contaminacion_aire_estandarizada_x100k`, `pm25_exposicion_media_ugm3`, `pm25_exposicion_urbana_ugm3`
- **Vacíos de datos:** —

### 25. Cambio climático, eventos extremos y vectores
*Salud ambiental y One Health*

- **A. Conceptualización.** Exposición a calor extremo, desastres y expansión de enfermedades transmitidas por vectores.
- **B. Variables y métricas.** Muertes por desastres por 100.000 (ODS 13.1.1); días con índice de calor > 35 °C; grados-día de refrigeración; muertes y afectados por desastres climáticos (EM-DAT, ya en el proyecto); incidencia de malaria. Fórmula: Exceso de mortalidad por calor = observadas - esperadas (requiere serie diaria: fuera de alcance)
- **C. Interpretación.** Favorable: Mortalidad por desastres en baja (Marco de Sendai). Desfavorable: Días de calor extremo en suba con sistema sin plan de calor. Umbrales: Sendai meta A: reducir la mortalidad por desastres 2020-2030 respecto de 2005-2015. Sesgos y limitaciones: Desastres: años con un gran evento distorsionan los promedios; usar medias de 5-10 años.
- **D. Gobernanza.** Integración del sector salud en planes de adaptación.
- **E. Evolución.** Estructural a 20 años (proyecciones IPCC).
- **F. Fuentes.** EM-DAT, OMS, BM Climate Change Knowledge Portal, Lancet Countdown.
- **Variables en la base:** `incidencia_malaria_x1000_en_riesgo`, `dias_indice_calor_mayor_35`, `grados_dia_refrigeracion`, `mortalidad_desastres_x100k`, `muertes_desastres_climaticos`, `personas_afectadas_desastres_climaticos`
- **Vacíos de datos:** Dengue y otras arbovirosis por país y año: no habilitado (OPS PLISA).

### 26. Interfaz humano-animal-ecosistema y zoonosis
*Salud ambiental y One Health*

- **A. Conceptualización.** Riesgo de zoonosis y capacidad One Health de prevenirlas.
- **B. Variables y métricas.** SPAR C12 (zoonosis) y C13 (inocuidad de alimentos); muertes humanas por rabia; endemicidad de leishmaniasis visceral y de Taenia solium. Fórmula: Subíndice One Health = promedio C12, C13
- **C. Interpretación.** Favorable: C12 ≥ 80; cero muertes por rabia transmitida por perros. Desfavorable: Muertes por rabia (falla de vacunación canina y profilaxis post-exposición). Umbrales: Zero by 30: cero muertes humanas por rabia transmitida por perros a 2030. Sesgos y limitaciones: Notificación de rabia muy incompleta en Asia y África.
- **D. Gobernanza.** Coordinación salud-agricultura-ambiente (cuadripartita FAO-OMS-WOAH-PNUMA).
- **E. Evolución.** Estructural; brotes coyunturales (influenza aviar H5N1).
- **F. Fuentes.** OMS e-SPAR, OMS NTD, WOAH WAHIS, FAO.
- **Variables en la base:** `es_endemica_leishmaniasis_visceral`, `es_endemica_taenia_solium`, `muertes_rabia_humana`, `spar_c12_zoonosis`, `spar_c13_inocuidad_alimentos`
- **Vacíos de datos:** Brotes animales (WOAH WAHIS) y gripe aviar en humanos: no habilitados.

### 27. Calidad de registros vitales y subregistro de mortalidad
*Salud digital, información y gobernanza*

- **A. Conceptualización.** Si las muertes se registran y con causa útil.
- **B. Variables y métricas.** % de causas mal definidas (códigos basura); disponibilidad de datos para el índice UHC; % de defunciones registradas (paso demográfico). Fórmula: % mal definidas = muertes con códigos R00-R99 / muertes registradas × 100
- **C. Interpretación.** Favorable: Completitud ≥ 90 % y mal definidas < 10 % (calidad alta, Mathers y col. 2005). Desfavorable: Mal definidas > 20 %: toda la carga por causa es poco confiable. Umbrales: Mathers y col. (Bull WHO 2005): calidad alta = completitud ≥ 90 % y mal definidas < 10 %. Sesgos y limitaciones: La serie de mal definidas de la API abierta llega a 2016.
- **D. Gobernanza.** Sin estadísticas vitales la rectoría planifica a ciegas: condición de todo lo demás.
- **E. Evolución.** Lenta; mirar 10-20 años.
- **F. Fuentes.** OMS Mortality Database, ONU (registro civil), BM SPI.
- **Variables en la base:** `causas_muerte_mal_definidas_pct`, `disponibilidad_datos_uhc_pct`, `nacimientos y defunciones registrados (% del registro civil)`, `SPI pilares 2-4`
- **Vacíos de datos:** Completitud de causas de muerte reciente (OMS Mortality Database): no habilitado.

### 28. Madurez de historia clínica, interoperabilidad y analítica sanitaria
*Salud digital, información y gobernanza*

- **A. Conceptualización.** Grado de digitalización del sistema de salud y de uso de los datos.
- **B. Variables y métricas.** Historia clínica electrónica nacional, ley de HCE, estrategia de salud digital, política de sistema de información, telesalud y big data (encuesta OMS 2015); SPI general, pilar 1 (uso de datos) y 5 (infraestructura); usuarios de internet. Fórmula: Índice de madurez digital = promedio de los 1/0 de política × 100 (complementado con SPI)
- **C. Interpretación.** Favorable: HCE nacional con ley y estándares de interoperabilidad. Desfavorable: Estrategia sin ley ni HCE (madurez en papel). Umbrales: Sin umbral; modelo de madurez OPS IS4H como referencia. Sesgos y limitaciones: La encuesta OMS de salud digital es de 2015 (foto vieja); el SPI mide el sistema estadístico general.
- **D. Gobernanza.** Interoperabilidad depende de rectoría sobre prestadores privados y provincias.
- **E. Evolución.** Saltos rápidos post-pandemia que la base 2015 no capta.
- **F. Fuentes.** OMS Global Observatory for eHealth, BM SPI, OPS IS4H, Global Digital Health Monitor.
- **Variables en la base:** `es_estrategia_salud_digital`, `es_historia_clinica_electronica_nacional`, `es_ley_historia_clinica_electronica`, `es_politica_big_data_salud`, `es_politica_sistema_informacion_salud`, `es_politica_telesalud`, `spi_pilar1_uso_datos`, `spi_pilar5_infraestructura_datos`, `spi_puntaje_general`, `usuarios_internet_pct`
- **Vacíos de datos:** Global Digital Health Monitor (2023+): no habilitado.

### 29. Gobernanza sanitaria, rectoría y transparencia de datos
*Salud digital, información y gobernanza*

- **A. Conceptualización.** Calidad institucional del Estado aplicada al sector salud.
- **B. Variables y métricas.** Efectividad del gobierno, control de la corrupción, voz y rendición de cuentas, calidad regulatoria (WGI); SPAR C1 (marco legal) y C2 (coordinación); ley de cobertura universal; gasto en salud % del gasto público; SPI general. Fórmula: Índice compuesto = promedio de componentes normalizados
- **C. Interpretación.** Favorable: WGI > 0 y en suba; marco legal SPAR ≥ 80. Desfavorable: Corrupción alta con gasto en salud alto (fuga de recursos). Umbrales: WGI: escala -2,5 a 2,5 (0 = promedio mundial). Sesgos y limitaciones: WGI son percepciones agregadas; no específicas del sector salud.
- **D. Gobernanza.** Es la dimensión de gobernanza en sí misma.
- **E. Evolución.** Lenta; quiebres por cambios de régimen.
- **F. Fuentes.** BM WGI, OMS e-SPAR, OMS (legislación UHC), BM SPI, Open Data Inventory.
- **Variables en la base:** `gasto_salud_pct_gasto_pub`, `spi_puntaje_general`, `es_ley_cobertura_universal`, `spar_c01_instrumentos_legales`, `spar_c02_coordinacion_cne`, `calidad_regulatoria`, `efectividad_gobierno`, `indice_control_corrupcion`, `voz_rendicion_cuentas`
- **Vacíos de datos:** Open Data Inventory: no habilitado.

### 30. Inserción en redes globales de alerta y cooperación sanitaria
*Salud digital, información y gobernanza*

- **A. Conceptualización.** Participación del país en el RSI, redes de vigilancia y cooperación.
- **B. Variables y métricas.** Presentación anual del SPAR (cumplimiento del RSI); SPAR C2 (Centro Nacional de Enlace); gasto externo en salud (% del gasto); ayuda oficial recibida para salud; organizaciones internacionales de las que es miembro. Fórmula: Cumplimiento = años con SPAR presentado / años desde 2021
- **C. Interpretación.** Favorable: SPAR presentado todos los años; dependencia externa baja salvo en países de ingreso bajo. Desfavorable: Años sin informe; dependencia externa > 30 % del gasto en salud (vulnerable a recortes de donantes). Umbrales: Sin umbral internacional. Sesgos y limitaciones: Participación formal ≠ cooperación efectiva.
- **D. Gobernanza.** Diplomacia sanitaria y acceso a contramedidas en emergencias.
- **E. Evolución.** Shocks por recortes de cooperación (2025).
- **F. Fuentes.** OMS e-SPAR, OMS GHED, OCDE CRS, membresías (alianzas/ del proyecto).
- **Variables en la base:** `spar_c02_coordinacion_cne`, `es_informo_spar`, `ayuda_oficial_salud_recibida_per_capita_usd`, `gasto_externo_salud_pct`, `n_organizaciones_clave`
- **Vacíos de datos:** Membresía en GOARN, GISRS y GLASS por país: no hay base descargable.
