# Matriz maestra de 30 KPI urbanos, territoriales, edilicios y de habitabilidad

Proyecto *Country Urban Development, Real Estate & Spatial Intelligence*. Archivo generado por `desarrollo_urbano/extraer_desarrollo_urbano.py` desde `matriz_desarrollo_urbano.py` (no editar a mano).

- 30 KPI en 10 dimensiones; 44 variables nuevas descargadas, 46 agregados por país del GHSL (11.422 centros urbanos), 24 que el proyecto ya tenía, 5 de otros pasos, 5 bases por ciudad y 7 calculadas.
- Plano de las variables nuevas: 6 de iure, 75 de facto, 9 mixtas.
- Detalle por variable (código, plano, tipo, escala, países con dato, primer y último año): `variables_kpi.csv` y la hoja *Variables* de `matriz_maestra_30_kpi.xlsx`.
- Cómo se actualiza: `python desarrollo_urbano/extraer_desarrollo_urbano.py` (desde `etl/`) baja los datos a `datos/pais_urb_*_anual.csv` (clave iso3 + anio) y reescribe esta matriz; después `paso3_dimensiones_nuevas.py` los suma al panel y `modelo_unificado/construir_master.py` a la base (tablas `hecho_pais_urb_*`, vista `v_pais_desarrollo_urbano`). La rutina mensual lo hace sola.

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

## Resumen de la matriz

| KPI | Dimensión | Indicador | Variables (nuevas) | iure/facto/mixto | Temporalidad |
|---|---|---|---|---|---|
| 1 | Planificación, zonificación y marco normativo | Estabilidad y claridad de códigos de edificación y uso de suelo | 4 (1) | 1/0/0 | adelantado |
| 2 | Planificación, zonificación y marco normativo | Agilidad, digitalización y previsibilidad de permisos de obra y habilitaciones | 9 (8) | 0/3/5 | adelantado |
| 3 | Planificación, zonificación y marco normativo | Cobertura y rigor de planes maestros, ordenamiento territorial y reserva de suelo | 1 (1) | 1/0/0 | adelantado |
| 4 | Densidad, morfología y espacio público | Densidad poblacional óptima, compacidad vs. expansión descontrolada (urban sprawl) | 19 (13) | 0/13/0 | estructural (la forma urbana cambia lento) |
| 5 | Densidad, morfología y espacio público | Cantidad, calidad y accesibilidad a espacio público y áreas verdes por habitante | 2 (2) | 0/2/0 | estructural |
| 6 | Densidad, morfología y espacio público | Diversidad de usos del suelo (mixtura funcional) y vitalidad de corredores urbanos | 2 (2) | 0/2/0 | intermedio |
| 7 | Vivienda, habitabilidad y tenencia | Déficit habitacional cuantitativo y cualitativo (estado edilicio y hacinamiento) | 5 (4) | 0/4/0 | rezagado |
| 8 | Vivienda, habitabilidad y tenencia | Seguridad jurídica de la tenencia, regularización dominial y modernización catastral | 2 (0) | 0/0/0 | estructural |
| 9 | Vivienda, habitabilidad y tenencia | Asentamientos informales, precariedad urbana y capacidad de integración barrial | 3 (0) | 0/0/0 | rezagado |
| 10 | Infraestructura básica y servicios urbanos | Cobertura y continuidad de redes de agua potable, cloacas y drenaje pluvial | 10 (6) | 0/6/0 | intermedio |
| 11 | Infraestructura básica y servicios urbanos | Confiabilidad energética urbana, alumbrado público y soterramiento de redes | 10 (10) | 0/8/2 | intermedio |
| 12 | Infraestructura básica y servicios urbanos | Gestión integral de residuos sólidos urbanos, recolección diferenciada y disposición final | 9 (6) | 0/6/0 | intermedio |
| 13 | Movilidad urbana y accesibilidad | Cobertura, frecuencia e intermodalidad del transporte público masivo | 8 (5) | 0/5/0 | intermedio |
| 14 | Movilidad urbana y accesibilidad | Tiempos medios de desplazamiento casa-trabajo y congestión vial urbana | 2 (0) | 0/0/0 | rezagado |
| 15 | Movilidad urbana y accesibilidad | Infraestructura peatonal, accesibilidad universal y red de micromovilidad/ciclovías | 2 (1) | 0/1/0 | intermedio |
| 16 | Gobernanza metropolitana y ejecución | Coordinación institucional metropolitana y capacidad técnica municipal | 6 (2) | 2/0/0 | estructural |
| 17 | Gobernanza metropolitana y ejecución | Eficacia de captura de plusvalías y gestión pública del suelo | 1 (1) | 0/1/0 | intermedio |
| 18 | Gobernanza metropolitana y ejecución | Transparencia y agilidad en alianzas público-privadas (APP) para obra urbana | 7 (4) | 0/4/0 | intermedio |
| 19 | Calidad constructiva, innovación y patrimonio | Rigor de normas sismorresistentes, contra incendios y seguridad estructural | 9 (7) | 3/1/3 | adelantado (el control de hoy define los daños del próximo evento) |
| 20 | Calidad constructiva, innovación y patrimonio | Adopción de estándares de construcción sostenible, certificaciones y eficiencia energética | 1 (1) | 0/1/0 | intermedio |
| 21 | Calidad constructiva, innovación y patrimonio | Preservación del patrimonio arquitectónico y capacidad de rehabilitación/reciclaje edilicio | 2 (2) | 0/2/0 | estructural |
| 22 | Sostenibilidad ambiental y resiliencia climática | Exposición a inundaciones, deslizamientos y capacidad de mitigación hídrica urbana | 11 (6) | 1/5/0 | adelantado |
| 23 | Sostenibilidad ambiental y resiliencia climática | Efecto isla de calor urbano, permeabilidad del suelo y arborización vial | 7 (6) | 0/6/0 | adelantado |
| 24 | Sostenibilidad ambiental y resiliencia climática | Calidad del aire urbano y contaminación sonora/lumínica en zonas residenciales | 5 (2) | 0/2/0 | intermedio |
| 25 | Cohesión socioespacial y seguridad urbana | Grado de segregación socioespacial y fragmentación de barrios cerrados vs. ciudad abierta | 2 (0) | 0/0/0 | estructural |
| 26 | Cohesión socioespacial y seguridad urbana | Percepción y diseño de seguridad urbana (iluminación, fachadas activas, prevención situacional) | 3 (2) | 0/2/0 | rezagado |
| 27 | Cohesión socioespacial y seguridad urbana | Acceso equitativo a equipamiento social (escuelas, salud, cultura) a escala barrial | 9 (8) | 0/8/0 | intermedio |
| 28 | Transformación digital y madurez Smart City | Madurez de catastro digital, GIS abierto y modelado de información edilicia (BIM) | 1 (0) | 0/0/0 | estructural |
| 29 | Transformación digital y madurez Smart City | Conectividad digital urbana (fibra óptica, cobertura) y sensórica de servicios | 5 (2) | 0/2/0 | intermedio |
| 30 | Transformación digital y madurez Smart City | Disponibilidad de suelo apto para reconversión (brownfields) y regeneración de áreas centrales | 3 (3) | 0/3/0 | adelantado |

## Fichas por KPI

### 1. Estabilidad y claridad de códigos de edificación y uso de suelo
*Planificación, zonificación y marco normativo* · Escala: nacional (marco) y municipal (código); Doing Business mide la ciudad principal

- **A. Conceptualización.** Grado en que las reglas que dicen qué, cuánto y cómo se puede construir en cada parcela (código de edificación, código urbanístico o de planeamiento, zonificación, indicadores FOT/FOS, alturas, retiros) son públicas, inteligibles, estables en el tiempo y aplicadas de manera uniforme. Representa la previsibilidad normativa del suelo: el insumo básico de todo cálculo de factibilidad inmobiliaria y de toda planificación de infraestructura.
- **B. Variables y métricas.** De iure: índice de calidad de las regulaciones de edificación (Doing Business, 0-2: normas disponibles en línea y requisitos claros); existencia de código urbanístico vigente y digitalizado; antigüedad del código. De facto: cantidad de modificaciones, excepciones o convenios urbanísticos por año (a nivel municipal; sin base internacional); calidad regulatoria general (WGI). Simple: índice DB. Compuesto: índice de estabilidad = norma clara × (1 - tasa de excepciones). Escala: municipal; el promedio nacional es una mezcla de códigos distintos. Fórmula: estabilidad = calidad_regulaciones (0-2 → 0-100) ajustada por excepciones/año cuando hay registro municipal; es_brecha_codigo_control = norma clara con control < 10/15
- **C. Interpretación.** Favorable: Código único, publicado, consolidado, con cambios por revisión programada (cada 5-10 años) y excepciones raras y motivadas. Desfavorable: Normas dispersas, interpretaciones discrecionales, reformas frecuentes o excepciones negociadas caso por caso (urbanismo por convenio). Referencias y modelos urbanos: Sin estándar numérico internacional. Referencia práctica: DB = 2 en 89 % de los países de ingreso alto en 2019 (56 de 63; 29 % en los de ingreso bajo; cálculo propio). Modelos: Europa compacta con planes de largo plazo y códigos estables; Estados Unidos con zonificación euclidiana rígida pero predecible; megalópolis latinoamericanas y asiáticas con códigos modernos y alta tasa de excepciones o de informalidad que los vuelve parcialmente irrelevantes. Limitaciones: Doing Business evalúa la ciudad principal y un depósito estándar, no la vivienda ni las ciudades intermedias. Claridad no es calidad: un código claro puede ser excluyente (lotes mínimos grandes que encarecen la vivienda).
- **D. Gobernanza y política urbana.** Revela si el Estado local gobierna el suelo con reglas o con negociación. La inestabilidad aumenta el riesgo regulatorio de los proyectos (plazo y prima de riesgo), favorece a quienes tienen acceso a la excepción y alimenta la conflictividad vecinal y judicial.
- **E. Evolución.** Tendencia estructural a códigos de base digital y por desempeño (form-based codes); cambios coyunturales con cada gestión. Señal temprana: aumento de excepciones o de amparos judiciales contra obras.
- **F. Fuentes.** Banco Mundial Doing Business 2015-2020 y B-READY 2024 (Business Location); WGI; boletines oficiales municipales y digestos; OCDE (Land-use Governance Survey 2017); colegios profesionales.
- **Variables en la base:** `Scorecard UNDRR de 375 ciudades de +2 M (Esencial 4 desarrollo urbano y códigos; 5 servicios ecosistémicos; 8 infraestructura)`, `es_brecha_codigo_control`, `calidad_regulaciones_edificacion_0_2`, `calidad_regulatoria`
- **Vacíos de datos:** Excepciones y modificaciones de código por municipio: no hay base comparable entre países. B-READY 2024 no está en el API del Banco Mundial.

### 2. Agilidad, digitalización y previsibilidad de permisos de obra y habilitaciones
*Planificación, zonificación y marco normativo* · Escala: ciudad principal (DB) y nacional (encuesta a empresas)

- **A. Conceptualización.** Tiempo, costo y cantidad de pasos para pasar de un proyecto a una obra habilitada y conectada, y qué tan predecible es ese plazo. Es el principal cuello de botella operativo del desarrollo inmobiliario y una medida directa de la capacidad administrativa municipal.
- **B. Variables y métricas.** De iure/caso estandarizado: días, trámites y costo (% del valor) del permiso de obra y de la conexión eléctrica (Doing Business). De facto: días que informan las empresas (Enterprise Surveys), % de empresas a las que se pidió un pago informal por el permiso, % que ve las licencias como obstáculo. Métrica compuesta de previsibilidad: dispersión de plazos (P90/P50) cuando hay registro municipal de expedientes. Brecha de implementación = días encuesta - días DB. Fórmula: brecha_permiso_obra_encuesta_menos_db_dias = días (empresas) - días (DB); puntaje DB 0-100
- **C. Interpretación.** Favorable: Cuartil más rápido del mundo en Doing Business 2019 (≤ 102 días y ≤ 12 trámites, cálculo propio sobre 185 países), ventanilla única digital con plazos legales y silencio positivo controlado; brecha encuesta-DB cercana a cero. Desfavorable: Cuartil más lento (≥ 184 días o ≥ 17 trámites en 2019), trámites secuenciales en varias agencias, pagos informales frecuentes, plazos impredecibles. Referencias y modelos urbanos: Sin estándar internacional: se compara con la mediana de pares (región, ingreso) en el último relevamiento DB, calculada en la base. Agilidad sin control es un riesgo: leer siempre junto al KPI 19. Limitaciones: El caso DB es un depósito de dos pisos, no un edificio de vivienda en altura ni un loteo. Doing Business se discontinuó en 2021 por irregularidades en ediciones 2018-2020: usar como serie histórica, no como dato actual. Enterprise Surveys solo encuesta empresas formales.
- **D. Gobernanza y política urbana.** Mide la capacidad técnica y la digitalización del municipio. Plazos largos encarecen el suelo (costo financiero), empujan a la informalidad y a la construcción sin permiso, y concentran el mercado en desarrolladores grandes que pueden absorber la demora.
- **E. Evolución.** Reformas de ventanilla única en 2005-2019 redujeron plazos en muchos países; la pandemia aceleró la tramitación digital. Señal temprana: aumento de expedientes en trámite o de obras clausuradas.
- **F. Fuentes.** Banco Mundial Doing Business (IC.CNST.*, IC.ELC.TIME), Enterprise Surveys (IC.FRM.REG.BUS3, CORR8, BUS5), B-READY; registros municipales de expedientes; portales de trámites.
- **Variables en la base:** `brecha_permiso_obra_encuesta_menos_db_dias`, `empresas_licencias_permisos_obstaculo_pct`, `empresas_soborno_permiso_obra_pct`, `permiso_obra_costo_pct_valor`, `permiso_obra_dias`, `permiso_obra_dias_encuesta_empresas`, `permiso_obra_puntaje_db_0_100`, `permiso_obra_tramites`, `conexion_electrica_dias`
- **Vacíos de datos:** Plazos reales por municipio y por tipo de obra (vivienda): solo registros locales.

### 3. Cobertura y rigor de planes maestros, ordenamiento territorial y reserva de suelo
*Planificación, zonificación y marco normativo* · Escala: nacional (ley y política), metropolitana y municipal (planes)

- **A. Conceptualización.** Existencia, vigencia y cumplimiento de instrumentos que ordenan dónde y cómo crece la ciudad: ley nacional de ordenamiento territorial, política urbana nacional, planes metropolitanos y municipales con perímetro urbano, reserva de suelo para vivienda social, equipamiento, infraestructura y protección ambiental.
- **B. Variables y métricas.** De iure: política urbana nacional (ODS 11.a.1, 1/0); ley de ordenamiento territorial; % de municipios con plan aprobado y vigente (< 10 años). De facto: ratio consumo de suelo / crecimiento poblacional (ODS 11.3.1, KPI 4) como prueba de si el plan contiene la expansión; % de suelo urbanizado fuera del perímetro previsto (requiere SIG municipal). Compuesto: índice de cobertura × cumplimiento. Fórmula: cobertura_planes = municipios con plan vigente / municipios; cumplimiento = 1 - expansión fuera del perímetro / expansión total
- **C. Interpretación.** Favorable: Política urbana nacional activa, planes metropolitanos con fuerza legal y expansión contenida (ratio ODS 11.3.1 ≤ 1). Desfavorable: Planes desactualizados o meramente indicativos; urbanización que precede al plan; reserva de suelo inexistente. Referencias y modelos urbanos: ONU-Hábitat recomienda planificar la extensión urbana con anticipación (trazado de arterias y reservas antes de la ocupación). Modelos: Europa (planes vinculantes, cinturones verdes); Estados Unidos (planes locales, expansión por mercado); América Latina y Asia (planes formales con baja capacidad de control). Limitaciones: Tener un plan no es aplicarlo: el ODS 11.a.1 es una autodeclaración 1/0 y casi todos los países declaran tenerla.
- **D. Gobernanza y política urbana.** Muestra si el Estado anticipa o persigue al crecimiento. Sin reserva de suelo, la vivienda social se localiza en la periferia barata, se encarece la infraestructura y se profundiza la segregación (KPI 25).
- **E. Evolución.** Ola de políticas urbanas nacionales tras Hábitat III (2016). Señal temprana: aprobación de loteos fuera de plan o rezonificaciones masivas.
- **F. Fuentes.** ONU-Hábitat/OCDE Global State of National Urban Policy; ODS 11.a.1 (UNSD vía OWID); leyes nacionales; secretarías de planeamiento; Lincoln Institute; Atlas of Urban Expansion.
- **Variables en la base:** `es_politica_urbana_nacional`
- **Vacíos de datos:** % de municipios con plan vigente: no hay base internacional; ODS 11.3.2 (participación en la planificación) requiere unstats.un.org.

### 4. Densidad poblacional óptima, compacidad vs. expansión descontrolada (urban sprawl)
*Densidad, morfología y espacio público* · Escala: centro urbano (GHSL), agregada al país; barrio y manzana en análisis local

- **A. Conceptualización.** Cuánta gente vive por unidad de suelo urbanizado y cómo cambia esa relación cuando la ciudad crece. Representa la eficiencia con que se usa el suelo y la infraestructura: densidades muy bajas encarecen redes y transporte; muy altas sin servicios saturan la infraestructura y el espacio público.
- **B. Variables y métricas.** De facto (satelital): densidad de los centros urbanos (hab/km²), densidad neta construida (hab/ha construida), m² construidos por habitante, tasa de consumo de suelo, ratio ODS 11.3.1, altura media y % de superficie residencial en 8+ o 1-2 pisos, peso de ciudades intermedias. Contexto: % urbano, primacía y aglomeraciones de +1 M (hilo demográfico). Simple: densidad. Compuesto: índice de compacidad (densidad, ratio 11.3.1 y verticalización). Fórmula: LCR = ln(Urb_t/Urb_t-10)/10; PGR = ln(Pob_t/Pob_t-10)/10; ODS 11.3.1 = LCR/PGR; densidad = Pob/km²
- **C. Interpretación.** Favorable: Densidad media-alta con espacio público suficiente; ratio 11.3.1 cercano a 1 o menor; densificación en corredores de transporte. Desfavorable: Ratio 11.3.1 > 1,5 sostenido (el suelo crece mucho más rápido que la población) o caída continua de la densidad; también densidad extrema sin redes (hacinamiento). Referencias y modelos urbanos: ONU-Hábitat (cinco principios del barrio sostenible, 2014): al menos 15.000 hab/km² (150 hab/ha). ODS 11.3.1: 1 = equilibrio. Modelos: ciudad compacta europea (densidad media, alta continuidad); expansión estadounidense (densidad baja, suburbio monofuncional); megalópolis asiáticas (densidad muy alta y verticalización); latinoamericanas con centro denso y periferias extensas de baja altura. Los valores de cada modelo se leen en la base (GHSL), no se fijan a priori. Limitaciones: El GHSL usa límites de centro urbano fijos en 2025: la serie mide densificación dentro de ese límite, no la expansión hacia afuera (para eso, el ratio 11.3.1). La densidad media oculta barrios hacinados y vacíos urbanos. El ratio 11.3.1 es inestable si la población casi no crece.
- **D. Gobernanza y política urbana.** Revela si el Estado orienta el crecimiento (DOT, infill) o lo deja al mercado de suelo barato. La expansión dispersa traslada costos a futuro (redes, transporte, mantenimiento) y erosiona el suelo productivo y los ecosistemas periurbanos.
- **E. Evolución.** Tendencia estructural mundial a la caída de la densidad (Atlas of Urban Expansion, Lincoln Institute/NYU); verticalización en Asia y en centros latinoamericanos. Señal temprana: aceleración de la superficie construida sin crecimiento poblacional.
- **F. Fuentes.** GHSL Urban Centre Database R2024A (JRC); ONU WPP; ODS 11.3.1 (ONU-Hábitat); Atlas of Urban Expansion; censos; catastros municipales.
- **Variables en la base:** `altura_media_edificacion_m`, `construido_2015_2025_pct`, `consumo_suelo_tasa_anual_pct`, `crecimiento_poblacion_centros_tasa_anual_pct`, `densidad_centros_urbanos_hab_km2`, `densidad_neta_construida_hab_ha`, `n_centros_urbanos`, `poblacion_centros_intermedios_pct`, `poblacion_centros_urbanos`, `ratio_consumo_suelo_crecimiento_poblacion`, `residencial_1_2_pisos_pct`, `residencial_8_pisos_o_mas_pct`, `superficie_construida_m2_hab`, `crecimiento_urbano_pct`, `poblacion_aglomeraciones_1m_pct`, `primacia_ciudad_mayor_pct_urbana`, `poblacion_urbana_pct`, `poblacion_urbana_degurba_pct`, `densidad_hab_km2`
- **Vacíos de datos:** Densidad por barrio y manzana: requiere censo georreferenciado de cada país.

### 5. Cantidad, calidad y accesibilidad a espacio público y áreas verdes por habitante
*Densidad, morfología y espacio público* · Escala: centro urbano (satelital), barrio (accesibilidad a 300 m)

- **A. Conceptualización.** Superficie de plazas, parques, calles y espacios abiertos de uso público, su calidad (sombra, equipamiento, mantenimiento) y la proporción de población que llega caminando. Sostiene la salud, la regulación térmica y la vida social del barrio.
- **B. Variables y métricas.** De facto: verdor medio (NDVI) del área construida y % de población en zonas de verdor alto (GHSL). Normativo: % de suelo cedido para espacio público en loteos. Métricas de referencia: m² de verde público por habitante; % de la población a ≤ 300 m de un espacio verde de 0,5-1 ha; ODS 11.7.1 (% del área construida que es espacio abierto público). Fórmula: m² verde/hab = superficie de espacios verdes públicos / población; accesibilidad = pob a ≤ 300 m / pob
- **C. Interpretación.** Favorable: Verdor alto y bien distribuido; acceso peatonal universal a un espacio verde cercano. Desfavorable: Déficit concentrado en barrios densos o informales; espacio verde privado (no público). Referencias y modelos urbanos: OMS Europa (2016): acceso a un espacio verde de al menos 0,5-1 ha a ≤ 300 m lineales. Regla 3-30-300 (Konijnendijk, 2021). ONU-Hábitat: 15-20 % del suelo urbano para espacio abierto público y 30 % para calles. El '9 m²/hab de la OMS' citado con frecuencia no es una norma de la OMS. Limitaciones: El NDVI mide vegetación, no acceso público (incluye jardines privados, campos de golf y baldíos). Clima: en zonas áridas el NDVI es bajo aunque haya plazas; comparar dentro de zonas climáticas.
- **D. Gobernanza y política urbana.** Mide la capacidad de exigir cesiones de suelo y de mantener lo público. El déficit se correlaciona con la segregación (KPI 25) y con la isla de calor (KPI 23).
- **E. Evolución.** Pérdida de verde en las periferias que se densifican; programas de parques lineales y renaturalización post-pandemia. Señal temprana: ocupación de espacios verdes por vivienda o estacionamiento.
- **F. Fuentes.** GHSL (verdor, R2024A), ODS 11.7.1 (ONU-Hábitat, unstats.un.org), OMS Europa, OpenStreetMap, catastros de espacios verdes municipales.
- **Variables en la base:** `poblacion_zonas_verdor_alto_pct`, `verdor_medio_ndvi`
- **Vacíos de datos:** ODS 11.7.1 (espacio abierto público) requiere habilitar unstats.un.org; m² de verde público por habitante solo en registros municipales.

### 6. Diversidad de usos del suelo (mixtura funcional) y vitalidad de corredores urbanos
*Densidad, morfología y espacio público* · Escala: barrio y corredor (ideal), centro urbano (aproximación satelital)

- **A. Conceptualización.** Convivencia de vivienda, comercio, servicios, oficinas y equipamiento en un mismo tejido. La mixtura reduce viajes, da vitalidad a las calles (fachadas activas) y sostiene la ciudad de proximidad o de 15 minutos.
- **B. Variables y métricas.** De facto: % de superficie construida no residencial y m² no residenciales por habitante (GHSL); índice de entropía de usos (Shannon normalizado) por celda o barrio; % de planta baja con uso comercial en corredores. De iure: % del suelo zonificado como uso mixto. Fórmula: Entropía H = -Σ p_j·ln(p_j) / ln(k), con p_j = superficie del uso j y k usos (0 = monofuncional, 1 = mezcla perfecta)
- **C. Interpretación.** Favorable: Mezcla equilibrada (entropía alta a escala de barrio); corredores con planta baja activa. Desfavorable: Zonificación monofuncional: dormitorios periféricos y centros que se vacían de noche. Referencias y modelos urbanos: ONU-Hábitat (2014): al menos 40 % de la superficie construida para usos económicos y bloques monofuncionales < 10 %. Modelos: centro europeo mixto; suburbio estadounidense monofuncional; ciudades latinoamericanas con mixtura informal alta. Limitaciones: La proporción residencial/no residencial del GHSL es una aproximación gruesa (no distingue comercio de industria ni el uso por piso). Óptimo intermedio: ni 0 ni 100.
- **D. Gobernanza y política urbana.** Revela el paradigma del código (euclidiano vs mixto). La mixtura sostiene comercio local y empleo cercano; la monofuncionalidad multiplica viajes y congestión.
- **E. Evolución.** Vaciamiento de áreas de oficinas post-pandemia y reconversión a vivienda. Señal temprana: locales vacíos en corredores.
- **F. Fuentes.** GHSL (superficie residencial/no residencial), catastros con uso por parcela, OpenStreetMap, registros de habilitaciones comerciales.
- **Variables en la base:** `construido_no_residencial_pct`, `superficie_no_residencial_m2_hab`
- **Vacíos de datos:** Entropía de usos por barrio: requiere catastro con uso por parcela o OSM procesado por ciudad.

### 7. Déficit habitacional cuantitativo y cualitativo (estado edilicio y hacinamiento)
*Vivienda, habitabilidad y tenencia* · Escala: hogar y vivienda (censo, encuesta), agregado urbano nacional

- **A. Conceptualización.** Viviendas que faltan para que cada hogar tenga la suya (cuantitativo) y viviendas existentes que requieren mejora, ampliación o servicios (cualitativo). Mide la brecha entre parque y necesidades, y su asequibilidad.
- **B. Variables y métricas.** De facto: déficit cuantitativo (hogares - viviendas aptas, incluye allegamiento y viviendas irrecuperables); cualitativo (materiales precarios, sin servicios, hacinamiento > 3 personas por cuarto); % de población urbana en vivienda inadecuada (ODS 11.1.1); en Europa hacinamiento, privación severa y sobrecarga del costo (> 40 % del ingreso) en ciudades. Unidades: viviendas, % de hogares. Fórmula: Déficit cuantitativo = hogares + hogares allegados - viviendas aptas; cualitativo = viviendas recuperables con al menos una carencia
- **C. Interpretación.** Favorable: Déficit en descenso y concentrado en lo cualitativo (mejorable); sobrecarga de costo baja. Desfavorable: Déficit cuantitativo creciente, allegamiento, alquileres que superan el 40 % del ingreso. Referencias y modelos urbanos: ONU-Hábitat: hacinamiento = más de 3 personas por cuarto habitable. Eurostat: sobrecarga = gasto en vivienda > 40 % del ingreso disponible. Limitaciones: Cada país define déficit a su manera (no comparable sin armonizar); los censos son decenales. El promedio nacional oculta que el déficit se concentra en periferias y asentamientos.
- **D. Gobernanza y política urbana.** Mide la eficacia de la política habitacional y del mercado de suelo. Déficit alto alimenta ocupaciones, informalidad y conflictividad; la sobrecarga de costo desplaza hogares (gentrificación).
- **E. Evolución.** Crisis de asequibilidad desde 2015 en grandes ciudades de ingreso alto; en América Latina el déficit cualitativo pesa más que el cuantitativo. Señal temprana: aumento del alquiler / ingreso.
- **F. Fuentes.** Censos de población y vivienda, encuestas de hogares, BID (déficit habitacional en América Latina), ONU-Hábitat (ODS 11.1.1), Eurostat EU-SILC, OCDE Affordable Housing Database.
- **Variables en la base:** `Tugurios y déficit habitacional por municipio (Brasil`, `Colombia`, `México`, `Perú`, `CABA)`, `hacinamiento_ciudades_pct`, `privacion_severa_vivienda_ciudades_pct`, `sobrecarga_costo_vivienda_ciudades_pct`, `vivienda_inadecuada_urbana_pct`
- **Vacíos de datos:** Déficit cuantitativo armonizado entre países: no existe; la base municipal del proyecto cubre Brasil, Colombia, México, Perú y CABA.

### 8. Seguridad jurídica de la tenencia, regularización dominial y modernización catastral
*Vivienda, habitabilidad y tenencia* · Escala: nacional (registro y catastro); parcela

- **A. Conceptualización.** Certeza de que el ocupante puede usar, transferir e hipotecar su inmueble, y calidad del sistema que lo documenta (registro de la propiedad y catastro). Condición para el crédito, la inversión y la captura de valor del suelo.
- **B. Variables y métricas.** De iure: calidad de la administración de tierras (DB 0-30) y sus subíndices (confiabilidad de la infraestructura, transparencia, cobertura geográfica, resolución de disputas, igualdad de acceso). De facto: % de adultos con documentación de tenencia que percibe su derecho como seguro (ODS 1.4.2); % de parcelas urbanas registradas y mapeadas; tiempo y costo de registrar. Fórmula: cobertura catastral = parcelas mapeadas y registradas / parcelas totales
- **C. Interpretación.** Favorable: Cobertura total de parcelas privadas registradas y mapeadas en la ciudad principal y en el país; registro digital y público. Desfavorable: Registro parcial, superposición de títulos, disputas largas; tenencia informal masiva. Referencias y modelos urbanos: DB: cobertura geográfica 8/8 = todas las parcelas privadas registradas y mapeadas. Limitaciones: Variables bajadas por el hilo jurídico (registro_propiedad_*): no se duplican acá. DB mide la ciudad principal.
- **D. Gobernanza y política urbana.** Revela la capacidad de administrar el territorio y cobrar impuestos sobre la propiedad. La inseguridad de la tenencia frena la inversión en vivienda, alimenta desalojos y conflictos.
- **E. Evolución.** Digitalización de registros y catastros desde 2000; programas de titulación masiva. Señal temprana: aumento de disputas o de ventas sin escritura.
- **F. Fuentes.** Banco Mundial Doing Business (Registering property), ODS 1.4.2 (Prindex/UN-Habitat), registros de la propiedad, catastros nacionales, FIG.
- **Variables en la base:** `documentación de la tenencia de la tierra (ODS 1.4.2)`, `registro_propiedad_* (calidad de la administración de tierras 0-30`, `confiabilidad de la infraestructura registral y catastral 0-8`, `transparencia de la información 0-6`, `cobertura geográfica 0-8`, `resolución de disputas de tierras 0-8`, `igualdad de acceso`, `tiempo`, `costo y trámites)`
- **Vacíos de datos:** % de parcelas urbanas registradas por país: no hay base comparable abierta.

### 9. Asentamientos informales, precariedad urbana y capacidad de integración barrial
*Vivienda, habitabilidad y tenencia* · Escala: urbana nacional (ODS 11.1.1), centro urbano (satelital), barrio

- **A. Conceptualización.** Población que vive en barrios surgidos fuera de la norma (tierra sin título, sin trazado ni servicios formales) o en tugurios, y capacidad del Estado de integrarlos con infraestructura, regularización y equipamiento sin expulsar a sus habitantes.
- **B. Variables y métricas.** De facto: % de población urbana en tugurios (ODS 11.1.1; hilo demográfico); conteo de barrios y hogares en registros nacionales (p. ej. RENABAP en Argentina, favelas IBGE). De iure: ley de integración socio-urbana, presupuesto de mejoramiento de barrios. Fórmula: Tugurio (ONU-Hábitat) = hogar urbano que carece de al menos uno de: agua mejorada, saneamiento mejorado, espacio suficiente (≤ 3 personas por cuarto), vivienda durable, tenencia segura
- **C. Interpretación.** Favorable: Proporción baja y en caída por integración (no por desalojo); programas con continuidad. Desfavorable: Crecimiento de la mancha informal en zonas de riesgo (KPI 22); desalojos sin relocalización. Referencias y modelos urbanos: ODS 11.1: asegurar acceso a vivienda adecuada y mejorar los barrios marginales a 2030. Limitaciones: El ODS 11.1.1 es modelado con encuestas espaciadas. La zona climática local 'construcción liviana de baja altura' (LCZ 7) se probó como aproximación satelital y se descartó: el mapa mundial casi no la detecta (0 % en India). La informalidad se subregistra en censos y catastros.
- **D. Gobernanza y política urbana.** Mide la brecha entre ciudad formal e informal y la capacidad de urbanizar ex post. Afecta la cohesión social, la salud y el riesgo de desastres; también la viabilidad de proyectos vecinos.
- **E. Evolución.** Proporción mundial en caída lenta, números absolutos en alza en África y el sur de Asia. Señal temprana: nuevas tomas en suelo vacante o inundable.
- **F. Fuentes.** ONU-Hábitat (ODS 11.1.1), GHSL LCZ (Demuzere et al. 2022), censos, RENABAP, IBGE, DANE, Slum Dwellers International, enfoques_urbanos del proyecto.
- **Variables en la base:** `Tugurios y déficit habitacional por municipio (Brasil`, `Colombia`, `México`, `Perú`, `CABA)`, `Índices de enfoques urbanos (producción del riesgo`, `vulnerabilidad`, `metabolismo`, `gobernanza) y subíndice de precariedad habitacional`, `poblacion_urbana_en_tugurios_pct`
- **Vacíos de datos:** Mapeo de asentamientos informales armonizado: no existe a escala mundial.

### 10. Cobertura y continuidad de redes de agua potable, cloacas y drenaje pluvial
*Infraestructura básica y servicios urbanos* · Escala: urbana nacional (JMP), centro urbano (CISI), barrio

- **A. Conceptualización.** Proporción de la población urbana conectada a agua segura y a saneamiento con tratamiento, continuidad del servicio y capacidad de evacuar la lluvia. Es la infraestructura que habilita o bloquea la densificación.
- **B. Variables y métricas.** De facto: agua y saneamiento gestionados de forma segura en zonas urbanas (JMP, %); servicios básicos (ya en el proyecto); % de empresas con faltantes de agua; CISI agua. Brecha saneamiento vs agua (puntos). Métricas locales: horas de servicio por día, km de red pluvial por km², % de aguas residuales tratadas (ODS 6.3.1). Fórmula: brecha = agua segura urbana - saneamiento seguro urbano (pp)
- **C. Interpretación.** Favorable: Agua y saneamiento seguros cerca del acceso universal (meta ODS 6.1 y 6.2), servicio continuo (24 h), tratamiento de efluentes. Desfavorable: Cloacas rezagadas respecto del agua (efluentes a napas y cursos), cortes estacionales. Referencias y modelos urbanos: ODS 6.1 y 6.2: acceso universal a 2030. JMP define 'gestión segura' por escalera de servicio. Limitaciones: La serie 'gestión segura' falta en muchos países (requiere datos de calidad de agua); CISI mide densidad de activos en OpenStreetMap, no servicio.
- **D. Gobernanza y política urbana.** Revela capacidad de inversión y de operación de los prestadores; condiciona la factibilidad de nuevos desarrollos (cupo de conexión).
- **E. Evolución.** Aumento de cobertura de agua más rápido que de cloacas; estrés hídrico creciente. Señal temprana: restricciones de conexión para obras nuevas.
- **F. Fuentes.** OMS/UNICEF JMP vía Banco Mundial, Enterprise Surveys, GHSL CISI (Nirandjan et al. 2022), entes reguladores de agua, IBNET.
- **Variables en la base:** `Scorecard UNDRR de 375 ciudades de +2 M (Esencial 4 desarrollo urbano y códigos; 5 servicios ecosistémicos; 8 infraestructura)`, `cisi_agua`, `cisi_infraestructura_critica`, `brecha_saneamiento_vs_agua_segura_urbana_pp`, `agua_gestion_segura_urbana_pct`, `empresas_falta_agua_pct`, `saneamiento_gestion_segura_urbano_pct`, `agua_basica_urbana_pct`, `saneamiento_basico_urbano_pct`, `inversion_privada_agua_saneamiento_usd`
- **Vacíos de datos:** Continuidad (horas/día) y drenaje pluvial: sin base internacional; IBNET no habilitado.

### 11. Confiabilidad energética urbana, alumbrado público y soterramiento de redes
*Infraestructura básica y servicios urbanos* · Escala: ciudad principal (DB SAIDI/SAIFI), urbana nacional

- **A. Conceptualización.** Acceso, frecuencia y duración de cortes eléctricos, pérdidas de red y calidad del alumbrado y del tendido (aéreo o soterrado). Determina la habitabilidad, la seguridad nocturna y la viabilidad de edificios en altura y de actividades productivas.
- **B. Variables y métricas.** De facto: acceso urbano a electricidad (%), SAIDI (horas/cliente/año), SAIFI (cortes/cliente/año), pérdidas de transmisión y distribución (%), cortes por mes que informan las empresas, CISI energía. Mixto: índice de confiabilidad y transparencia de tarifas (DB 0-8), días para conectar. Locales: % de alumbrado LED, km de red soterrada / total. Fórmula: SAIDI = Σ duración de interrupciones × clientes afectados / clientes totales; SAIFI = Σ clientes interrumpidos / clientes totales (IEEE 1366)
- **C. Interpretación.** Favorable: SAIDI y SAIFI bajos y estables, pérdidas en descenso, acceso urbano universal. Desfavorable: Cortes frecuentes, pérdidas altas (conexiones irregulares), dependencia de generadores. Referencias y modelos urbanos: Sin umbral internacional único: se compara con la mediana de pares; los reguladores europeos (CEER) publican series comparables de SAIDI/SAIFI. ODS 7.1: acceso universal. Limitaciones: DB mide la ciudad principal; el interior suele estar peor. Pérdidas mezclan técnica y robo.
- **D. Gobernanza y política urbana.** Revela la salud del sector y la regulación. Afecta el costo de operación de edificios y la seguridad (alumbrado).
- **E. Evolución.** Electrificación casi universal en ciudades de ingreso medio; aumento de demanda por refrigeración. Señal temprana: cortes en picos de calor.
- **F. Fuentes.** Banco Mundial (Doing Business Getting electricity, WDI, Enterprise Surveys), entes reguladores, GHSL CISI.
- **Variables en la base:** `cisi_infraestructura_critica`, `cisi_energia`, `conexion_electrica_dias`, `confiabilidad_suministro_tarifas_0_8`, `electricidad_acceso_urbano_pct`, `empresas_cortes_electricos_mes`, `perdidas_transmision_distribucion_pct`, `saidi_horas_cliente_anio`, `saifi_cortes_cliente_anio`, `inversion_privada_energia_usd`
- **Vacíos de datos:** Alumbrado público y soterramiento: solo datos municipales.

### 12. Gestión integral de residuos sólidos urbanos, recolección diferenciada y disposición final
*Infraestructura básica y servicios urbanos* · Escala: nacional y municipal

- **A. Conceptualización.** Cobertura de recolección, separación en origen, reciclaje y disposición final controlada de los residuos municipales. Afecta salud, inundaciones (bocas de tormenta tapadas), suelo y clima.
- **B. Variables y métricas.** De facto: población servida por recolección (ODS 11.6.1); kg/hab generados, reciclados y en relleno (Eurostat); CISI residuos. Locales: % en disposición controlada vs basural a cielo abierto, % de recolección diferenciada. Fórmula: % reciclado = reciclado / generado; ODS 11.6.1 = residuos recolectados y gestionados en instalaciones controladas / generados
- **C. Interpretación.** Favorable: Recolección universal, reciclaje > 50 % y relleno en baja (jerarquía de residuos). Desfavorable: Basurales abiertos, quema, recolección parcial en barrios informales. Referencias y modelos urbanos: UE: 55 % de preparación para reutilización y reciclaje de residuos municipales a 2025, 65 % a 2035 (Directiva 2018/851); ≤ 10 % a relleno en 2035 (Directiva 2018/850). Limitaciones: Definición de residuo municipal varía; datos fuera de Europa escasos y autoinformados.
- **D. Gobernanza y política urbana.** Mide capacidad operativa municipal y coordinación metropolitana (rellenos compartidos).
- **E. Evolución.** Generación per cápita creciente con el ingreso. Señal temprana: saturación del relleno.
- **F. Fuentes.** ODS 11.6.1 (UNSD vía OWID), Eurostat env_wasmun, Banco Mundial What a Waste 2.0, GHSL CISI.
- **Variables en la base:** `cisi_infraestructura_critica`, `cisi_residuos`, `residuos_municipales_reciclados_pct`, `residuos_municipales_relleno_pct`, `poblacion_servida_recoleccion_residuos_pct`, `residuos_municipales_generados_kg_hab`, `residuos_municipales_reciclados_kg_hab`, `residuos_municipales_relleno_kg_hab`, `residuos_municipales_kg_hab (OCDE`, `países fuera de la UE)`
- **Vacíos de datos:** What a Waste 2.0 (Banco Mundial) no está en el API habilitado; % de disposición controlada fuera de Europa.

### 13. Cobertura, frecuencia e intermodalidad del transporte público masivo
*Movilidad urbana y accesibilidad* · Escala: ciudad (ODS 11.2.1), red (metro), país

- **A. Conceptualización.** Proporción de población que vive cerca de una parada de transporte público, extensión de redes de alta capacidad (metro, tren, BRT) y su integración tarifaria y física. Base de la densificación orientada al transporte (DOT).
- **B. Variables y métricas.** De facto: acceso conveniente al transporte público (ODS 11.2.1, %); km de metro por millón de habitantes (metro_ciudades); CISI transporte; inversión privada en transporte. Locales: frecuencia en hora pico, km de BRT, integración tarifaria (1/0). Fórmula: ODS 11.2.1 = población a ≤ 500 m de parada de baja capacidad o ≤ 1 km de alta capacidad / población
- **C. Interpretación.** Favorable: Acceso en el cuartil superior de sus pares, con frecuencias altas e integración tarifaria. Desfavorable: Cobertura alta en papel con frecuencias bajas, o redes radiales que no sirven a la periferia. Referencias y modelos urbanos: ONU-Hábitat (ODS 11.2.1). Modelos: Europa y Asia oriental con redes densas; ciudades estadounidenses dependientes del auto; América Latina con buses informales y BRT. Limitaciones: 11.2.1 mide proximidad, no frecuencia ni calidad. Informalidad de transporte no está mapeada.
- **D. Gobernanza y política urbana.** Revela coordinación metropolitana (KPI 16) y capacidad de inversión. Habilita o impide la densificación.
- **E. Evolución.** Expansión de metros en Asia; BRT en América Latina. Señal temprana: caída de pasajeros.
- **F. Fuentes.** ODS 11.2.1 (ONU-Hábitat vía OWID), Wikipedia/UITP (metro_ciudades), GTFS, ITDP.
- **Variables en la base:** `cisi_infraestructura_critica`, `cisi_transporte`, `densidad_vial_km_km2`, `Metro por ciudad (km`, `estaciones`, `pasajeros)`, `acceso_conveniente_transporte_publico_pct`, `red vial y ferroviaria nacional`, `Doing Business comercio y LPI`, `km de metro/subte por país y por millón de habitantes`, `inversion_privada_transporte_usd`
- **Vacíos de datos:** Frecuencias y viajes (GTFS por ciudad): no agregados por país.

### 14. Tiempos medios de desplazamiento casa-trabajo y congestión vial urbana
*Movilidad urbana y accesibilidad* · Escala: ciudad y región metropolitana

- **A. Conceptualización.** Duración del viaje diario al trabajo y demoras por congestión. Integra el resultado de la forma urbana, la localización del empleo y el sistema de transporte.
- **B. Variables y métricas.** De facto: minutos promedio por viaje (encuestas origen-destino, censos); relación tiempo en transporte público / auto; índice de congestión (% de tiempo extra); mortalidad vial (ya en el proyecto) como costo de la movilidad motorizada. Fórmula: Relación TP/auto = tiempo medio TP / tiempo medio auto para el mismo par origen-destino
- **C. Interpretación.** Favorable: Viajes dentro del presupuesto de Marchetti (una hora diaria, unos 30 minutos por tramo) y tiempos en transporte público cercanos a los del auto. Desfavorable: Viajes que duplican ese presupuesto en la periferia; transporte público mucho más lento que el auto (castiga a quien no tiene auto). Referencias y modelos urbanos: Constante de Marchetti: alrededor de una hora diaria de viaje como presupuesto estable. Limitaciones: Datos privados (TomTom, Moovit, Google) con muestras sesgadas; encuestas OD poco frecuentes.
- **D. Gobernanza y política urbana.** Mide la coordinación suelo-transporte; tiempos largos reducen acceso al empleo.
- **E. Evolución.** Teletrabajo post-pandemia redujo viajes en algunas ciudades. Señal temprana: aumento del parque automotor sin oferta de TP.
- **F. Fuentes.** Encuestas OD, censos, OCDE (modo de transporte al trabajo en FUA), TomTom Traffic Index.
- **Variables en la base:** `red vial y ferroviaria nacional`, `Doing Business comercio y LPI`, `mortalidad_transito_x100k`
- **Vacíos de datos:** Sin base abierta comparable por país: OCDE FUA cubre países miembros; TomTom no es abierto.

### 15. Infraestructura peatonal, accesibilidad universal y red de micromovilidad/ciclovías
*Movilidad urbana y accesibilidad* · Escala: calle y barrio

- **A. Conceptualización.** Calidad y continuidad de veredas, cruces, rampas y ciclovías; accesibilidad para personas con discapacidad. Determina la ciudad caminable y de proximidad.
- **B. Variables y métricas.** De facto: km de ciclovías por 100.000 hab; % de calles con vereda; densidad vial (km/km², GHSL) como estructura de la trama; mortalidad de peatones y ciclistas. De iure: norma de accesibilidad universal. Fórmula: densidad vial = largo de calles / superficie; intersecciones por km² (conectividad)
- **C. Interpretación.** Favorable: Trama fina (alta conectividad), veredas continuas, red ciclista conectada. Desfavorable: Super-manzanas cerradas, autopistas urbanas, veredas inexistentes en periferias. Referencias y modelos urbanos: ONU-Hábitat (2014): 18 km de calles por km² y 30 % del suelo para calles. Limitaciones: OpenStreetMap varía en completitud entre países.
- **D. Gobernanza y política urbana.** Revela prioridades de inversión (auto vs peatón) y equidad.
- **E. Evolución.** Expansión de ciclovías post-2020. Señal temprana: siniestralidad de vulnerables.
- **F. Fuentes.** GHSL (red vial OSM), OpenStreetMap, OMS (mortalidad vial), ITDP.
- **Variables en la base:** `densidad_vial_km_km2`, `mortalidad_transito_x100k`
- **Vacíos de datos:** Ciclovías y veredas por país: no hay base comparable.

### 16. Coordinación institucional metropolitana y capacidad técnica municipal
*Gobernanza metropolitana y ejecución* · Escala: metropolitana y municipal

- **A. Conceptualización.** Existencia de autoridades o acuerdos que gestionan en conjunto transporte, agua, residuos y suelo de una metrópoli fragmentada en varios municipios, y capacidad técnica de esos gobiernos.
- **B. Variables y métricas.** De iure: política urbana nacional (11.a.1), estrategias locales de riesgo (13.1.3), existencia de autoridad metropolitana. De facto: efectividad del gobierno (WGI), primacía urbana, % de presupuesto municipal ejecutado; personal técnico por 10.000 hab. Fórmula: fragmentación = municipios por cada 100.000 hab. de la metrópoli
- **C. Interpretación.** Favorable: Autoridad metropolitana con competencias y recursos; municipios con planta técnica. Desfavorable: Metrópoli partida en jurisdicciones que compiten por inversiones y externalizan costos. Referencias y modelos urbanos: OCDE (2015, Governing the City): la fragmentación reduce la productividad y la calidad de vida. Limitaciones: WGI es nacional; capacidad municipal muy heterogénea.
- **D. Gobernanza y política urbana.** Es la dimensión de gobernanza en sí misma.
- **E. Evolución.** Creación de autoridades de transporte metropolitano. Señal temprana: conflictos interjurisdiccionales por rellenos o cuencas.
- **F. Fuentes.** OCDE Metropolitan Governance Survey, ONU-Hábitat, WGI, enfoques_urbanos (gobernanza).
- **Variables en la base:** `es_politica_urbana_nacional`, `primacia_ciudad_mayor_pct_urbana`, `Índices de enfoques urbanos (producción del riesgo`, `vulnerabilidad`, `metabolismo`, `gobernanza) y subíndice de precariedad habitacional`, `efectividad_gobierno`, `Pérdidas por desastres y gasto municipal en gestión del riesgo (16 ciudades latinoamericanas)`, `gobiernos_locales_estrategia_riesgo_pct`
- **Vacíos de datos:** Autoridad metropolitana por país: no hay base; OCDE solo países miembros.

### 17. Eficacia de captura de plusvalías y gestión pública del suelo
*Gobernanza metropolitana y ejecución* · Escala: nacional (marco) y municipal (aplicación)

- **A. Conceptualización.** Capacidad del Estado de recuperar parte del aumento de valor del suelo que generan sus decisiones (rezonificación, obra pública) y de gestionar suelo propio (bancos de tierra, reajuste de terrenos) para financiar infraestructura y vivienda.
- **B. Variables y métricas.** De iure: instrumentos vigentes (contribución por mejoras, participación en plusvalías, venta de derechos de edificación, reajuste de terrenos). De facto: recaudación por instrumento; % de empresas que ven el acceso al suelo como principal obstáculo. Fórmula: recaudación de captura de valor / inversión municipal en infraestructura
- **C. Interpretación.** Favorable: Instrumentos aplicados de forma regular y transparente. Desfavorable: Valorización apropiada privadamente; suelo público vendido sin estrategia. Referencias y modelos urbanos: OCDE/Lincoln Institute, Global Compendium of Land Value Capture Policies (2022). Limitaciones: Recaudación por instrumento rara vez publicada.
- **D. Gobernanza y política urbana.** Revela si la ciudad financia su crecimiento o lo subsidia.
- **E. Evolución.** Difusión de instrumentos en América Latina (Colombia, Brasil). Señal temprana: grandes rezonificaciones sin contrapartida.
- **F. Fuentes.** OCDE/Lincoln Institute Compendium, OCDE Revenue Statistics, Enterprise Surveys.
- **Variables en la base:** `empresas_acceso_suelo_principal_obstaculo_pct`
- **Vacíos de datos:** Compendio OCDE/Lincoln: sin API; recaudación por instrumento: sin base.

### 18. Transparencia y agilidad en alianzas público-privadas (APP) para obra urbana
*Gobernanza metropolitana y ejecución* · Escala: nacional (marco de APP) y proyecto

- **A. Conceptualización.** Calidad del marco legal e institucional y del proceso (preparación, licitación, gestión del contrato) con que el Estado asocia capital privado a transporte, agua, energía y renovación urbana, y volumen de obra que efectivamente se ejecuta por esa vía.
- **B. Variables y métricas.** De facto: inversión comprometida con participación privada en transporte, agua y saneamiento y energía (base PPI del Banco Mundial, US$; suma = infraestructura urbana); % de empresas a las que se pidió un pago informal por un permiso de obra; control de la corrupción (WGI). De iure: ley de APP, unidad especializada, publicación de contratos (Benchmarking Infrastructure Development). Locales: plazo entre la iniciativa y el cierre financiero, % de contratos renegociados. Fórmula: inversion_privada_infraestructura_urbana_usd = transporte + agua y saneamiento + energía (PPI)
- **C. Interpretación.** Favorable: Cartera regular de proyectos licitados de forma competitiva, contratos publicados y pocas renegociaciones. Desfavorable: Inversión espasmódica, adjudicaciones directas, renegociaciones frecuentes que trasladan riesgo al Estado. Referencias y modelos urbanos: Banco Mundial, Benchmarking Infrastructure Development (2020) y Marco de Divulgación de APP; OCDE, Principios para la gobernanza pública de las APP (2012). Sin umbral numérico de inversión: la variable tiene sentido 0 (más inversión privada no es por sí mejor). Limitaciones: PPI registra compromisos al cierre financiero, no obra terminada ni calidad; omite APP subnacionales chicas. Los US$ corrientes no son comparables sin escalar por población.
- **D. Gobernanza y política urbana.** Revela la capacidad de estructurar y supervisar contratos largos. Afecta plazos de obra, costo de las tarifas y riesgo de captura; la opacidad en APP es fuente recurrente de conflictividad.
- **E. Evolución.** Ciclos ligados a reformas sectoriales y al acceso a financiamiento. Señal temprana: proyectos que no llegan al cierre financiero o renegociaciones tempranas.
- **F. Fuentes.** Banco Mundial PPI (IE.PPI.*), Benchmarking Infrastructure Development, WGI, Enterprise Surveys, portales de contrataciones abiertas (OCDS).
- **Variables en la base:** `calidad_regulatoria`, `empresas_soborno_permiso_obra_pct`, `inversion_privada_infraestructura_urbana_usd`, `inversion_privada_agua_saneamiento_usd`, `inversion_privada_energia_usd`, `inversion_privada_transporte_usd`, `indice_control_corrupcion`
- **Vacíos de datos:** Benchmarking Infrastructure Development y renegociaciones: sin API abierta.

### 19. Rigor de normas sismorresistentes, contra incendios y seguridad estructural
*Calidad constructiva, innovación y patrimonio* · Escala: nacional (norma técnica) y ciudad principal (control en obra, Doing Business)

- **A. Conceptualización.** Exigencia técnica de las normas estructurales, sismorresistentes y de protección contra incendios, y sobre todo su fiscalización efectiva antes, durante y después de la obra, en relación con la amenaza a la que está expuesta la población. Es el KPI donde la brecha entre el papel y la obra cuesta vidas.
- **B. Variables y métricas.** Mixto: índice de control de calidad de la edificación (DB 0-15) y sus subíndices: revisión de planos (0-1), inspecciones durante la obra (0-3), inspección final (0-3), responsabilidad y seguro por defectos (0-2), certificación de profesionales (0-4). Contexto de amenaza: % de la población de los centros expuesta a intensidad sísmica MMI ≥ 6 (GHSL). Compuesto: brecha de rigor = exposición alta (≥ 25 % de la población) y control < 10/15. Locales: año de la norma sísmica vigente, % de edificios con certificado final, inspecciones por obra. Fórmula: índice de control (0-15) → 0-100; es_brecha_codigo_control = calidad de regulaciones 2/2 y control < 10/15
- **C. Interpretación.** Favorable: Control en el cuartil superior de 2019 (≥ 13/15, cálculo propio) con exposición sísmica alta: inspecciones por terceros calificados, seguro decenal, certificado final exigido para habitar. Desfavorable: Exposición alta con control bajo; normas modernas sin inspecciones en obra (lo que agrava los daños de un sismo más que la falta de norma). Referencias y modelos urbanos: Normas de referencia: Eurocódigo 8 (sismo), ASCE 7 e International Building Code (EE. UU.), NFPA (incendio); en América Latina NCh 433 (Chile), NSR-10 (Colombia), INPRES-CIRSOC 103 (Argentina). Modelos: Japón y Chile con norma exigente y control alto; megalópolis con autoconstrucción fuera de todo control. Limitaciones: DB mide un depósito en la ciudad principal: no capta la autoconstrucción ni las ciudades intermedias. La exposición del GHSL es amenaza, no riesgo (no mide vulnerabilidad del edificio).
- **D. Gobernanza y política urbana.** Revela la capacidad de fiscalizar y el peso de los colegios profesionales. Tensión explícita con el KPI 2: agilizar permisos eliminando inspecciones baja plazos y sube el riesgo. Un colapso estructural tiene costo político, judicial y de reputación del mercado entero.
- **E. Evolución.** Las normas se endurecen después de los grandes sismos e incendios (México 1985 y 2017, Chile 2010, Turquía 2023, Grenfell 2017). Señal temprana: amnistías de construcciones sin permiso.
- **F. Fuentes.** Banco Mundial Doing Business (IC.DCP.BQC, IC.CNST.*), GHSL (exposición sísmica, Global Earthquake Model), normas técnicas nacionales, colegios de ingenieros, USGS.
- **Variables en la base:** `Scorecard UNDRR de 375 ciudades de +2 M (Esencial 4 desarrollo urbano y códigos; 5 servicios ecosistémicos; 8 infraestructura)`, `es_brecha_codigo_control`, `poblacion_sismo_mmi6_pct`, `certificacion_profesional_0_4`, `control_calidad_antes_obra_0_1`, `control_calidad_despues_obra_0_3`, `control_calidad_durante_obra_0_3`, `control_calidad_edificacion_0_15`, `regimen_responsabilidad_seguros_0_2`
- **Vacíos de datos:** Año y versión de la norma sísmica vigente por país: no hay base comparable abierta.

### 20. Adopción de estándares de construcción sostenible, certificaciones y eficiencia energética
*Calidad constructiva, innovación y patrimonio* · Escala: nacional (código energético) y edificio (certificación)

- **A. Conceptualización.** Medida en que las normas exigen desempeño energético y ambiental de los edificios (aislación, orientación, energía incorporada) y en que el mercado adopta certificaciones voluntarias. Los edificios explican alrededor de un tercio del uso final de energía en el mundo.
- **B. Variables y métricas.** De facto: emisiones de CO₂ del sector residencial por habitante de los centros urbanos (GHSL/EDGAR, t/hab). De iure: existencia y obligatoriedad del código energético de edificios (RISE, Banco Mundial); etiquetado energético obligatorio. Mercado: edificios o m² certificados (LEED, BREEAM, EDGE) por millón de habitantes. Fórmula: co2_residencial_t_hab_centros = CO₂ residencial / población de los centros
- **C. Interpretación.** Favorable: Código energético obligatorio y actualizado, emisiones residenciales por habitante en baja. Desfavorable: Sin código o voluntario; parque nuevo que repite los estándares del pasado. Referencias y modelos urbanos: UE: directiva de eficiencia energética de edificios (EPBD, refundición 2024): edificios nuevos de emisión cero desde 2030. Modelos: Europa del norte con códigos estrictos; países cálidos con demanda creciente de refrigeración. Limitaciones: Las emisiones residenciales dependen del clima (calefacción) y de la matriz eléctrica, no solo del edificio: comparar dentro de zonas climáticas. Las certificaciones se concentran en oficinas de alta gama.
- **D. Gobernanza y política urbana.** Revela si la política climática llega al código de edificación. Afecta costo de obra, valor de reventa y riesgo de obsolescencia ('activos varados') de los edificios.
- **E. Evolución.** Expansión de certificaciones desde 2010; exigencias de emisión cero en Europa. Señal temprana: pérdida de valor de edificios de baja calificación.
- **F. Fuentes.** GHSL/EDGAR v8 (emisiones por centro urbano), Banco Mundial RISE, IEA, GlobalABC, USGBC, BRE, IFC EDGE.
- **Variables en la base:** `co2_residencial_t_hab_centros`
- **Vacíos de datos:** RISE (código energético de edificios) requiere habilitar rise.esmap.org; certificaciones por país sin base abierta.

### 21. Preservación del patrimonio arquitectónico y capacidad de rehabilitación/reciclaje edilicio
*Calidad constructiva, innovación y patrimonio* · Escala: nacional (gasto) y centro histórico (inventario)

- **A. Conceptualización.** Protección, mantenimiento y reutilización del parque edilicio histórico y del paisaje urbano. La rehabilitación evita demoliciones (carbono incorporado) y sostiene la identidad de los centros, pero puede chocar con la densificación.
- **B. Variables y métricas.** De facto: gasto público y privado en patrimonio por habitante (ODS 11.4.1, US$ PPA); % de la superficie construida anterior a 1975 (GHSL: tamaño del parque antiguo a preservar o renovar). De iure: inventario y catálogo de protección, incentivos fiscales a la rehabilitación. Locales: licencias de rehabilitación / obra nueva. Fórmula: tasa de rehabilitación = m² rehabilitados / m² de obra nueva (por año, municipal)
- **C. Interpretación.** Favorable: Gasto sostenido, catálogo vigente y rehabilitación como práctica corriente. Desfavorable: Parque antiguo deteriorado sin inversión, demoliciones por abandono, o protección tan rígida que congela barrios enteros. Referencias y modelos urbanos: UNESCO: Convención del Patrimonio Mundial (1972) y Recomendación sobre el Paisaje Urbano Histórico (2011). Modelos: centros europeos rehabilitados; centros latinoamericanos con despoblamiento y deterioro. Limitaciones: El ODS 11.4.1 cubre pocos países. 'Antes de 1975' es época dominante de la celda, no catálogo patrimonial.
- **D. Gobernanza y política urbana.** Revela el equilibrio entre densificación y preservación, y el riesgo de gentrificación y turistificación de los centros históricos.
- **E. Evolución.** Rehabilitación creciente por razones climáticas (renovation wave europea). Señal temprana: vacancia y edificios en ruina en el centro.
- **F. Fuentes.** UNSD (ODS 11.4.1) vía OWID, GHSL (edad del construido), UNESCO, inventarios nacionales.
- **Variables en la base:** `construido_antes_1975_pct`, `gasto_patrimonio_cultural_natural_usd_ppa_hab`
- **Vacíos de datos:** Sitios de Patrimonio Mundial por país requiere whc.unesco.org; catálogos nacionales sin base común.

### 22. Exposición a inundaciones, deslizamientos y capacidad de mitigación hídrica urbana
*Sostenibilidad ambiental y resiliencia climática* · Escala: centro urbano (GHSL) y gobierno local (estrategias de riesgo)

- **A. Conceptualización.** Cuánta población y cuánta edificación están en zonas inundables (fluvial, costera, baja cota) y qué capacidad tienen las ciudades de mitigarlo con planificación, drenaje e infraestructura verde y azul.
- **B. Variables y métricas.** De facto: % de la población y de lo construido expuestos a inundación fluvial de 10 y 100 años, % expuesto a inundación costera de 100 años, % en cota < 10 m (GHSL); muertes y afectados por desastres (EM-DAT, ya en el proyecto). De iure: % de gobiernos locales con estrategia de reducción del riesgo (ODS 13.1.3). Ciudad: scorecard UNDRR (Esenciales 4, 5 y 8). Fórmula: % expuesto = población en la mancha de inundación / población de los centros
- **C. Interpretación.** Favorable: Exposición baja o en descenso (la ciudad deja de crecer en zona inundable); estrategias locales generalizadas. Desfavorable: La exposición crece más rápido que la población: urbanización de planicies y humedales. Referencias y modelos urbanos: Marco de Sendai 2015-2030 (meta E: estrategias nacionales y locales). Período de retorno de 100 años es el estándar habitual de diseño de defensas. Limitaciones: Modelos globales de inundación con resolución gruesa; no consideran defensas existentes (sobreestiman en Países Bajos, por ejemplo). Deslizamientos sin serie utilizable por país.
- **D. Gobernanza y política urbana.** Revela si el uso del suelo controla el riesgo. Afecta seguros, crédito hipotecario, costo de obra (cota de piso, drenaje) y conflictividad por relocalizaciones.
- **E. Evolución.** 209 de 365 ciudades grandes del proyecto crecieron hacia la zona inundable (enfoques_urbanos). Señal temprana: nueva urbanización en planicie de inundación.
- **F. Fuentes.** GHSL R2024A (exposición), Sendai Framework Monitor (ODS 13.1.3 vía OWID), EM-DAT, scorecard UNDRR del proyecto.
- **Variables en la base:** `Scorecard UNDRR de 375 ciudades de +2 M (Esencial 4 desarrollo urbano y códigos; 5 servicios ecosistémicos; 8 infraestructura)`, `Índices de enfoques urbanos (producción del riesgo`, `vulnerabilidad`, `metabolismo`, `gobernanza) y subíndice de precariedad habitacional`, `construido_inundacion_fluvial_100a_pct`, `poblacion_cota_menor_10m_pct`, `poblacion_inundacion_costera_100a_pct`, `poblacion_inundacion_fluvial_100a_pct`, `poblacion_inundacion_fluvial_10a_pct`, `Pérdidas por desastres y gasto municipal en gestión del riesgo (16 ciudades latinoamericanas)`, `gobiernos_locales_estrategia_riesgo_pct`, `muertes_desastres_climaticos`, `personas_afectadas_desastres_climaticos`
- **Vacíos de datos:** Deslizamientos y drenaje pluvial por país: sin base comparable.

### 23. Efecto isla de calor urbano, permeabilidad del suelo y arborización vial
*Sostenibilidad ambiental y resiliencia climática* · Escala: centro urbano y zona climática local

- **A. Conceptualización.** Calentamiento adicional de la ciudad respecto de su entorno por materiales, falta de verde y geometría urbana, y capacidad de mitigarlo con arbolado, suelos permeables y diseño bioclimático.
- **B. Variables y métricas.** De facto: días por año con UTCI > 32 °C; % del área de los centros en zonas climáticas locales compactas (LCZ 1-3), abiertas de baja altura (LCZ 6), pavimentadas (LCZ E) y arboladas (LCZ A-B); altura del dosel arbóreo (GHSL). Locales: intensidad de isla de calor (°C), % de cobertura arbórea, árboles por km de calle. Fórmula: intensidad de isla de calor = T superficie urbana - T superficie rural de referencia (°C)
- **C. Interpretación.** Favorable: Cobertura arbórea alta, poca superficie impermeable, días de estrés térmico estables. Desfavorable: Tejidos compactos sin verde o pavimentados, días de estrés térmico en aumento. Referencias y modelos urbanos: Regla 3-30-300 (Konijnendijk, 2021): 30 % de cobertura arbórea por barrio. Modelos: ciudades tropicales densas con estrés térmico casi permanente; ciudades europeas con olas de calor nuevas. Limitaciones: El UTCI depende sobre todo del clima regional, no de la gestión: usar como exposición y comparar con pares climáticos (Köppen). Las LCZ son clasificación satelital con errores locales.
- **D. Gobernanza y política urbana.** Revela si el código y la gestión del arbolado incorporan clima. Afecta salud (mortalidad por calor), demanda eléctrica (KPI 11) y valor de las propiedades.
- **E. Evolución.** Aumento de días de calor en todas las regiones desde 1970 (GHSL). Señal temprana: picos de demanda eléctrica y cortes en olas de calor.
- **F. Fuentes.** GHSL R2024A (UTCI, LCZ de Demuzere et al. 2022, dosel arbóreo), OCDE (isla de calor por FUA), Copernicus.
- **Variables en la base:** `altura_dosel_arboreo_m`, `dias_estres_termico_utci32`, `lcz_abierto_bajo_pct`, `lcz_arbolado_pct`, `lcz_compacto_pct`, `lcz_pavimentado_pct`, `dias_indice_calor_mayor_35`
- **Vacíos de datos:** Intensidad de isla de calor por país: la OCDE la publica solo para áreas funcionales de países miembros.

### 24. Calidad del aire urbano y contaminación sonora/lumínica en zonas residenciales
*Sostenibilidad ambiental y resiliencia climática* · Escala: urbana nacional (PM2.5) y ciudades (Eurostat)

- **A. Conceptualización.** Exposición de la población urbana a material particulado y otros contaminantes, al ruido del tránsito y la actividad, y a la luz artificial nocturna.
- **B. Variables y métricas.** De facto: PM2.5 anual en zonas urbanas ponderado por población (OMS, ODS 11.6.2) y mortalidad atribuible (ya en el proyecto); % de población de ciudades que declara ruido o contaminación en su zona (Eurostat). Locales: Lden de mapas de ruido estratégicos, radiancia nocturna. Fórmula: PM2.5 ponderado = Σ (concentración_i × población_i) / Σ población_i
- **C. Interpretación.** Favorable: PM2.5 cerca de la guía de la OMS; ruido percibido bajo. Desfavorable: PM2.5 varias veces la guía; corredores residenciales sobre vías rápidas. Referencias y modelos urbanos: OMS (2021): PM2.5 anual 5 µg/m³, objetivos intermedios 35-25-15-10. OMS Europa (2018): ruido vial Lden 53 dB y Lnight 45 dB. Limitaciones: PM2.5 es modelado (satélite + estaciones); ruido solo con encuesta europea; luz nocturna sin serie por país.
- **D. Gobernanza y política urbana.** Revela regulación ambiental y política de movilidad. Afecta la salud y el valor residencial.
- **E. Evolución.** Mejoras en Europa, América del Norte y China desde 2013; deterioro en el sur de Asia. Señal temprana: aumento del parque automotor y de la quema de residuos.
- **F. Fuentes.** OMS (GHO), Banco Mundial, Eurostat EU-SILC, Agencia Europea de Medio Ambiente, VIIRS.
- **Variables en la base:** `contaminacion_suciedad_ciudades_pct`, `ruido_vecinos_calle_ciudades_pct`, `mortalidad_contaminacion_aire_estandarizada_x100k`, `pm25_exposicion_media_ugm3`, `pm25_exposicion_urbana_ugm3`
- **Vacíos de datos:** Ruido y contaminación lumínica fuera de Europa: sin base comparable.

### 25. Grado de segregación socioespacial y fragmentación de barrios cerrados vs. ciudad abierta
*Cohesión socioespacial y seguridad urbana* · Escala: barrio y radio censal (exige datos intraurbanos)

- **A. Conceptualización.** Separación residencial entre grupos sociales en el espacio de la ciudad y fragmentación por urbanizaciones cerradas. Condiciona el acceso a oportunidades, la cohesión y el derecho a la ciudad.
- **B. Variables y métricas.** De facto: índice de disimilitud (Duncan), índice de aislamiento, autocorrelación espacial (I de Moran) del nivel educativo o del ingreso por radio censal; % del suelo urbanizado en barrios cerrados. Contexto nacional: Gini (no es segregación espacial). Fórmula: D = ½ Σ |a_i/A - b_i/B| (0 = sin segregación, 1 = segregación total); aislamiento = Σ (a_i/A)(a_i/t_i)
- **C. Interpretación.** Favorable: D < 0,3 y barrios mixtos; nueva vivienda social bien localizada. Desfavorable: D > 0,6; expansión por barrios cerrados y conjuntos de vivienda social periféricos. Referencias y modelos urbanos: Convención de la literatura: D < 0,3 baja, 0,3-0,6 moderada, > 0,6 alta. Limitaciones: El índice depende del tamaño de las unidades (problema de la unidad espacial modificable); un promedio nacional de segregación casi no tiene sentido: se calcula por ciudad.
- **D. Gobernanza y política urbana.** Revela los efectos acumulados de la política de suelo y vivienda. La segregación se retroalimenta con inseguridad (KPI 26) y déficit de equipamiento (KPI 27).
- **E. Evolución.** Barrios cerrados en expansión en América Latina desde los noventa; gentrificación en centros. Señal temprana: aumento del precio del suelo en barrios populares bien ubicados.
- **F. Fuentes.** Censos georreferenciados (radios censales), encuestas de hogares, catastros, OCDE (segregación en ciudades), enfoques_urbanos (vulnerabilidad socioespacial).
- **Variables en la base:** `Índices de enfoques urbanos (producción del riesgo`, `vulnerabilidad`, `metabolismo`, `gobernanza) y subíndice de precariedad habitacional`, `gini`
- **Vacíos de datos:** Índices de segregación comparables por país: no existen; requieren microdatos censales por ciudad.

### 26. Percepción y diseño de seguridad urbana (iluminación, fachadas activas, prevención situacional)
*Cohesión socioespacial y seguridad urbana* · Escala: urbana nacional y barrio

- **A. Conceptualización.** Seguridad objetiva (delito violento) y percibida en el espacio público, y cuánto el diseño urbano la favorece: iluminación, fachadas activas, mezcla de usos, 'ojos en la calle'.
- **B. Variables y métricas.** De facto: homicidios por 100.000 (ya en el proyecto); % de población de ciudades que declara delito o vandalismo en su zona (Eurostat); % de empresas que ven el delito como obstáculo (Enterprise Surveys). Locales: % de calles iluminadas, % de fachadas activas, victimización por barrio. Fórmula: tasa de homicidios = homicidios × 10⁵ / población
- **C. Interpretación.** Favorable: Homicidios bajos y en baja; percepción de inseguridad baja. Desfavorable: Inseguridad que vacía el espacio público y empuja a barrios cerrados. Referencias y modelos urbanos: CPTED (Jeffery, 1971; Newman, 1972); Jane Jacobs (1961). Sin umbral internacional de percepción. Limitaciones: Subdenuncia; la percepción depende de medios y no solo del riesgo. Homicidios es nacional.
- **D. Gobernanza y política urbana.** Revela la articulación entre urbanismo y seguridad. Afecta el uso del espacio público, la vitalidad comercial y el valor inmobiliario.
- **E. Evolución.** Variaciones fuertes y locales. Señal temprana: cierre de comercios en corredores.
- **F. Fuentes.** UNODC vía Banco Mundial, Eurostat EU-SILC, Enterprise Surveys, encuestas de victimización.
- **Variables en la base:** `delito_vandalismo_zona_ciudades_pct`, `empresas_delito_obstaculo_pct`, `homicidios_intencionales_x100k`
- **Vacíos de datos:** Percepción comparable (Gallup 'se siente seguro caminando de noche') no es abierta.

### 27. Acceso equitativo a equipamiento social (escuelas, salud, cultura) a escala barrial
*Cohesión socioespacial y seguridad urbana* · Escala: centro urbano (GHSL, acceso a 1 km) y barrio

- **A. Conceptualización.** Proporción de la población que llega caminando a servicios básicos y cuán pareja es esa llegada entre la ciudad principal y las intermedias y entre barrios. Base de la ciudad de proximidad.
- **B. Variables y métricas.** De facto: % de la población de los centros a ≤ 1 km de un hospital y de una farmacia; hospitales por 100.000 hab.; CISI salud y educación; brecha de acceso entre la ciudad principal y el resto (pp). Locales: % a ≤ 15 minutos a pie de escuela, centro de salud y biblioteca. Fórmula: acceso = población a ≤ 1 km / población; brecha = acceso principal - acceso resto
- **C. Interpretación.** Favorable: Acceso alto y parejo entre ciudades y barrios. Desfavorable: Equipamiento concentrado en la ciudad principal o en el centro; periferias desprovistas. Referencias y modelos urbanos: Ciudad de 15 minutos (Moreno et al., 2021) como referencia conceptual, no norma. Limitaciones: Hospitales y farmacias vienen de OpenStreetMap/healthsites.io: completitud desigual entre países (menos datos parecen menos acceso). No hay escuelas en el GHSL.
- **D. Gobernanza y política urbana.** Revela la equidad territorial de la inversión pública. La falta de equipamiento empuja a viajes largos (KPI 14) y desvaloriza barrios.
- **E. Evolución.** Brechas persistentes entre centro y periferia. Señal temprana: nuevos barrios habitados sin escuela ni centro de salud.
- **F. Fuentes.** GHSL R2024A (salud e infraestructura crítica), healthsites.io, OpenStreetMap, ministerios de educación y salud (padrones georreferenciados).
- **Variables en la base:** `cisi_infraestructura_critica`, `acceso_hospital_ciudad_principal_pct`, `acceso_hospital_resto_centros_pct`, `cisi_educacion`, `cisi_salud`, `hospitales_x100k_hab_centros`, `poblacion_acceso_farmacia_1km_pct`, `poblacion_acceso_hospital_1km_pct`, `brecha_acceso_hospital_principal_resto_pp`
- **Vacíos de datos:** Escuelas y equipamiento cultural georreferenciados a escala mundial: sin base armonizada.

### 28. Madurez de catastro digital, GIS abierto y modelado de información edilicia (BIM)
*Transformación digital y madurez Smart City* · Escala: nacional (registro y catastro) y ciudad principal

- **A. Conceptualización.** Grado en que la información del territorio (parcelas, planos, redes, normas) está digitalizada, georreferenciada, vinculada entre registro y catastro y abierta al público, y en que la obra pública exige BIM.
- **B. Variables y métricas.** Mixto: confiabilidad de la infraestructura registral y catastral (DB 0-8: registro y catastro digitales, base de datos única, identificación única de parcela) y transparencia de la información (DB 0-6), del hilo jurídico. De iure: obligación de BIM en obra pública. Locales: portal de datos geográficos abiertos (1/0), capas publicadas. Fórmula: índice 0-8 → 0-100
- **C. Interpretación.** Favorable: Registro y catastro digitales, vinculados y abiertos; BIM obligatorio en obra pública. Desfavorable: Catastro en papel o desactualizado, sin vínculo con el registro. Referencias y modelos urbanos: UN-GGIM (marco integrado de información geoespacial); FIG. Ejemplos de mandato BIM: Reino Unido (2016), Chile (Planbim). Limitaciones: DB mide la ciudad principal. El catastro puede ser digital y desactualizado a la vez.
- **D. Gobernanza y política urbana.** Revela la capacidad de gestionar el suelo y cobrar el impuesto inmobiliario; reduce costos de transacción y conflictos.
- **E. Evolución.** Digitalización de catastros desde 2000. Señal temprana: valuaciones fiscales desfasadas del mercado.
- **F. Fuentes.** Banco Mundial Doing Business (Registering property, en estado_derecho), UN-GGIM, catastros nacionales.
- **Variables en la base:** `registro_propiedad_* (calidad de la administración de tierras 0-30`, `confiabilidad de la infraestructura registral y catastral 0-8`, `transparencia de la información 0-6`, `cobertura geográfica 0-8`, `resolución de disputas de tierras 0-8`, `igualdad de acceso`, `tiempo`, `costo y trámites)`
- **Vacíos de datos:** Mandatos BIM y portales GIS abiertos por país: sin base.

### 29. Conectividad digital urbana (fibra óptica, cobertura) y sensórica de servicios
*Transformación digital y madurez Smart City* · Escala: nacional y centro urbano

- **A. Conceptualización.** Disponibilidad de banda ancha fija y móvil de calidad en las ciudades y uso de sensores en servicios (agua, tránsito, alumbrado, residuos).
- **B. Variables y métricas.** De facto: suscripciones de banda ancha fija por 100 hab., usuarios de internet (%), celulares por 100 hab. (ya en el proyecto); CISI telecomunicaciones (GHSL). Locales: % de hogares con fibra, velocidad mediana, sensores por km². Fórmula: banda ancha fija por 100 = suscripciones × 100 / población
- **C. Interpretación.** Favorable: Fibra extendida, cobertura 4G/5G urbana completa, servicios con telemetría. Desfavorable: Brecha digital entre barrios; servicios sin medición. Referencias y modelos urbanos: UIT/Comisión de la Banda Ancha: metas de asequibilidad y uso. Limitaciones: Datos nacionales que no separan lo urbano; CISI mide activos en OpenStreetMap.
- **D. Gobernanza y política urbana.** Revela inversión y regulación de telecomunicaciones; habilita la gestión inteligente.
- **E. Evolución.** Despliegue de fibra desde 2015. Señal temprana: barrios sin oferta de fibra.
- **F. Fuentes.** UIT vía Banco Mundial, GHSL CISI, OCDE (velocidad de internet por FUA).
- **Variables en la base:** `cisi_infraestructura_critica`, `cisi_telecomunicaciones`, `banda_ancha_fija_x100`, `suscripciones_celular_x100_hab`, `usuarios_internet_pct`
- **Vacíos de datos:** Fibra y velocidad urbana por país: OCDE solo países miembros; UIT DataHub bloquea el acceso.

### 30. Disponibilidad de suelo apto para reconversión (brownfields) y regeneración de áreas centrales
*Transformación digital y madurez Smart City* · Escala: centro urbano (aproximación satelital) y parcela (inventario)

- **A. Conceptualización.** Stock de suelo ya urbanizado, subutilizado o abandonado (industrial, ferroviario, portuario, edificios vacíos) que puede reconvertirse sin consumir suelo nuevo, y capacidad de regenerarlo.
- **B. Variables y métricas.** De facto: % del área de los centros en zona de industria pesada (LCZ 10); % del construido anterior a 1975; % construido 2015-2025 (renovación o expansión reciente). Locales: inventario de brownfields (ha), vacancia de viviendas y oficinas (%), ha regeneradas por año. Fórmula: potencial de reconversión = ha subutilizadas / ha urbanizadas
- **C. Interpretación.** Favorable: Inventario público de suelo subutilizado con instrumentos de regeneración activos. Desfavorable: Suelo central ocioso mientras la ciudad se expande en la periferia. Referencias y modelos urbanos: UE: 'ningún consumo neto de suelo para 2050' (Hoja de ruta de eficiencia de recursos, 2011). Limitaciones: LCZ 10 incluye industria activa, no solo abandonada; sin inventario oficial la medición es indirecta.
- **D. Gobernanza y política urbana.** Revela la capacidad de gestión del suelo y de articulación público-privada (KPI 17 y 18). La regeneración puede expulsar población (gentrificación).
- **E. Evolución.** Reconversión de áreas portuarias e industriales; post-pandemia, oficinas a vivienda. Señal temprana: vacancia de oficinas.
- **F. Fuentes.** GHSL R2024A (LCZ y edad del construido), inventarios nacionales de brownfields, catastros.
- **Variables en la base:** `construido_2015_2025_pct`, `construido_antes_1975_pct`, `lcz_industria_pesada_pct`
- **Vacíos de datos:** Inventarios de brownfields y vacancia por país: sin base comparable.
