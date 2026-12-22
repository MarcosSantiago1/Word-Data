# Matriz maestra de 30 KPI agroecológicos, regenerativos y de soberanía alimentaria

Proyecto *Country Agroecological, Regenerative & Food Sovereignty Intelligence*. Archivo generado por `agroecologia/extraer_agroecologia.py` desde `matriz_agroecologia.py` (no editar a mano).

- 30 KPI en 10 dimensiones; 191 variables nuevas descargadas, 1 calculada en la extracción, 34 que el proyecto ya tenía, 4 de otros pasos y 30 calculadas en la vista.
- Plano de las variables nuevas: 10 de iure, 162 de facto, 20 mixtas.
- Detalle por variable (código, filtro, plano, tipo, escala, países con dato, primer y último año): `variables_kpi.csv` y la hoja *Variables* de `matriz_maestra_30_kpi.xlsx`.
- Cómo se actualiza: `python agroecologia/extraer_agroecologia.py` (desde `etl/`) baja los datos a `datos/pais_agro_*_anual.csv` (clave iso3 + anio) y reescribe esta matriz; después `paso3_dimensiones_nuevas.py` los suma al panel y `modelo_unificado/construir_master.py` a la base (tablas `hecho_pais_agro_*`, vista `v_pais_agroecologia`). La rutina mensual lo hace sola.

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

## Resumen de la matriz

| KPI | Dimensión | Indicador | Variables (nuevas) | iure/facto/mixto | Temporalidad |
|---|---|---|---|---|---|
| 1 | Salud del suelo y regeneración edáfica | Materia orgánica, carbono orgánico del suelo (COS) y actividad microbiológica | 5 (4) | 0/4/0 | rezagado |
| 2 | Salud del suelo y regeneración edáfica | Tasa de erosión hídrica/eólica, compactación y reversión de la desertificación | 5 (5) | 0/5/0 | adelantado |
| 3 | Salud del suelo y regeneración edáfica | Cobertura vegetal permanente, rotación de cultivos y diversificación de rastrojos | 13 (10) | 0/10/0 | adelantado |
| 4 | Agrobiodiversidad y autonomía genética | Diversidad de cultivos, variedades locales y policultivos vs. monocultivo extensivo | 17 (14) | 0/14/0 | estructural |
| 5 | Agrobiodiversidad y autonomía genética | Conservación, acceso y circulación de semillas criollas, nativas y bancos comunitarios | 6 (5) | 1/4/0 | estructural |
| 6 | Agrobiodiversidad y autonomía genética | Integración de sistemas mixtos (agrícola-ganaderos, silvopastoriles y agroforestales) | 10 (6) | 0/6/0 | estructural |
| 7 | Autonomía de insumos y transición libre de agrotóxicos | Carga y toxicidad de plaguicidas y fertilizantes de síntesis por hectárea cultivada | 14 (11) | 0/10/1 | adelantado |
| 8 | Autonomía de insumos y transición libre de agrotóxicos | Producción local, adopción y eficacia de bioinsumos, compost y control biológico | 9 (5) | 0/5/0 | adelantado |
| 9 | Autonomía de insumos y transición libre de agrotóxicos | Presencia de residuos de agrotóxicos en alimentos, suelos y aguas superficiales/subterráneas | 11 (10) | 0/9/1 | rezagado |
| 10 | Gestión hídrica y ciclos ecológicos | Huella hídrica agrícola y eficiencia en sistemas de riego y captación de agua de lluvia | 6 (5) | 0/5/0 | adelantado |
| 11 | Gestión hídrica y ciclos ecológicos | Salud de cuencas, recarga de acuíferos y preservación de humedales en zonas productivas | 11 (10) | 1/8/1 | estructural |
| 12 | Gestión hídrica y ciclos ecológicos | Equilibrio de ciclos de nutrientes (nitrógeno, fósforo) y cierre de brechas metabólicas | 20 (18) | 0/18/0 | adelantado |
| 13 | Soberanía alimentaria y nutrición territorial | Capacidad de autoabastecimiento físico de alimentos frescos y básicos de la canasta local | 21 (14) | 0/14/0 | rezagado |
| 14 | Soberanía alimentaria y nutrición territorial | Calidad nutricional, frescura y diversidad de la oferta alimentaria generada internamente | 13 (5) | 0/5/0 | rezagado |
| 15 | Soberanía alimentaria y nutrición territorial | Tasa de pérdida y desperdicio de alimentos desde la cosecha hasta el consumo | 8 (6) | 0/6/0 | rezagado |
| 16 | Tenencia de la tierra y tejido rural | Estructura de tenencia, concentración de la tierra y seguridad jurídica campesina/indígena | 14 (10) | 1/9/0 | estructural |
| 17 | Tenencia de la tierra y tejido rural | Densidad, supervivencia y relevo generacional en la agricultura familiar y comunitaria | 20 (11) | 0/11/0 | rezagado |
| 18 | Tenencia de la tierra y tejido rural | Grado de asociativismo, cooperativismo y organización de productores agroecológicos | 3 (1) | 0/1/0 | adelantado |
| 19 | Comercialización, certificación y circuitos cortos | Peso de circuitos cortos, ferias francas, mercados locales y venta directa al consumidor | 1 (0) | 0/0/0 | adelantado |
| 20 | Comercialización, certificación y circuitos cortos | Cobertura de certificación orgánica, biodinámica y Sistemas Participativos de Garantía (SPG) | 3 (2) | 0/2/0 | rezagado |
| 21 | Comercialización, certificación y circuitos cortos | Trazabilidad territorial desde la parcela y cumplimiento de estándares libres de deforestación | 8 (7) | 0/6/1 | adelantado |
| 22 | Extensión, conocimiento y co-innovación | Cobertura y eficacia de los servicios de extensión rural con enfoque agroecológico | 5 (4) | 0/0/4 | adelantado |
| 23 | Extensión, conocimiento y co-innovación | Inversión en investigación pública participativa, mejoramiento genético local y ecología aplicada | 11 (10) | 0/0/10 | adelantado |
| 24 | Extensión, conocimiento y co-innovación | Integración de saberes ancestrales/locales con ciencia agronómica y tecnologías apropiadas | 4 (3) | 3/0/0 | estructural |
| 25 | Resiliencia climática y balance energético | Balance energético neto (energía alimentaria producida vs. energía fósil invertida / EROI) | 8 (7) | 0/7/0 | estructural |
| 26 | Resiliencia climática y balance energético | Emisiones de gases de efecto invernadero (GEI) del sector y capacidad neta de captura de carbono | 12 (9) | 0/9/0 | rezagado |
| 27 | Resiliencia climática y balance energético | Resiliencia física de los predios ante sequías, inundaciones, heladas y plagas emergentes | 12 (5) | 0/4/1 | adelantado |
| 28 | Gobernanza agroecológica y ordenamiento territorial | Ordenamiento territorial rural, protección de bosques nativos y zonas de amortiguamiento | 21 (18) | 3/14/1 | adelantado |
| 29 | Gobernanza agroecológica y ordenamiento territorial | Compras públicas sostenibles (escuelas, hospitales) y marcos regulatorios de fomento agroecológico | 11 (9) | 2/1/6 | adelantado |
| 30 | Gobernanza agroecológica y ordenamiento territorial | Conflictividad socioambiental rural y protección efectiva de defensores ambientales y bienes comunes | 15 (7) | 0/7/0 | adelantado |

## Fichas por KPI

### 1. Materia orgánica, carbono orgánico del suelo (COS) y actividad microbiológica
*Salud del suelo y regeneración edáfica* · Escala: lote y paisaje (laboratorio); nacional solo como mapa o inventario

- **A. Conceptualización.** Contenido y tendencia del carbono orgánico del suelo (COS ≈ 58 % de la materia orgánica) y de la vida biológica que lo produce y lo estabiliza (biomasa y respiración microbiana, hongos micorrícicos, lombrices). Representa la fertilidad biológica, la estructura y la capacidad de retención de agua y nutrientes: es la base física de la autonomía de insumos y de la captura de carbono. Estratégicamente es el capital natural que define cuánto puede producir un país sin fertilizantes sintéticos y con cuánta estabilidad ante la sequía.
- **B. Variables y métricas.** De facto (laboratorio): % de COS o de MOS en 0-30 cm, stock de COS en t C/ha (con densidad aparente), carbono orgánico particulado y asociado a minerales, respiración basal, carbono de biomasa microbiana. De facto (nacional): tierra degradada ODS 15.3.1 (incluye el subindicador de COS), CO₂ neto de tierras de cultivo y pastizales en los inventarios (negativo = captura), puntaje ODS 2.4.1. De iure: metas de carbono del suelo en la NDC, programa nacional de monitoreo de suelos, adhesión a la iniciativa 4 por 1000. Simple: % COS. Compuesto: tendencia anual del stock (Δ t C/ha/año) contra la línea de base. Fórmula: Δ COS (%/año) = (stock_t - stock_t0) / stock_t0 / años; captura_neta_suelos_agricolas_t_co2e = CO₂ cultivo + CO₂ pastizales (UTCUTS); ventanas de 5-10 años (el COS cambia lento)
- **C. Interpretación.** Favorable: Stock de COS estable o en aumento en suelos agrícolas; captura neta en el inventario de tierras de cultivo y pastizales; tierra degradada en descenso. Desfavorable: Pérdida sostenida de COS tras el desmonte o la agricultura continua sin rotación; emisión neta de CO₂ de los suelos agrícolas; aumento de tierra degradada. Referencias y modelos productivos: No hay un umbral universal de COS: Loveland y Webb (2003) no hallaron evidencia de un umbral crítico único (el 2 % de COS que se suele citar); el nivel 'adecuado' depende de textura, clima y uso. Referencia de política: la iniciativa '4 por 1000' (COP21, 2015) propone aumentar el stock 0,4 % anual. Se compara contra suelos de referencia del mismo bioma (bosque o pastizal natural vecino). Modelos: la agroindustria de insumos intensivos tiende a perder COS con labranza y monocultivo; la orgánica de sustitución lo mantiene si recicla estiércol o compost; la agroecología regenerativa (cobertura permanente, rotaciones con pasturas, pastoreo planificado) lo aumenta en suelos degradados, con techo de saturación. Limitaciones: Un promedio nacional mezcla biomas: suelos de turba o de pradera con mucho COS esconden la pérdida en la frontera agrícola. Muestreo a 0-30 cm subestima cambios en profundidad. Los inventarios UTCUTS usan factores por defecto (IPCC Nivel 1) en muchos países: no son mediciones.
- **D. Gobernanza y política agroalimentaria.** Revela si el Estado mide su principal capital productivo: muchos países no tienen red de monitoreo de suelos. La pérdida de COS aumenta la dependencia de fertilizantes importados, la vulnerabilidad a sequías y la emigración rural; su recuperación es empleo rural (manejo) y salud (menos insumos).
- **E. Evolución.** 5 años: señales en carbono lábil y actividad microbiana. 10 años: cambio medible de stock. 20 años: diferencia estructural entre trayectorias de manejo. Tendencia estructural de pérdida en fronteras de desmonte; recuperación en regiones con siembra directa con cobertura y pasturas. Señal temprana: caída de la estabilidad de agregados y de la infiltración.
- **F. Fuentes.** FAO GSOCmap y Red Mundial de Laboratorios de Suelos (GLOSOLAN), ISRIC SoilGrids, CNULD (ODS 15.3.1), inventarios de la CMNUCC (OCDE), Unión Europea LUCAS Soil, institutos nacionales (INTA, Embrapa), laboratorios universitarios; FAO TAPE (criterio de salud del suelo, SOCLA).
- **Variables en la base:** `captura_neta_suelos_agricolas_t_co2e`, `agricultura_sostenible_2_4_1_puntaje_1_5`, `co2_pastizales_lulucf_t`, `co2_tierras_cultivo_lulucf_t`, `tierra_degradada_pct`
- **Vacíos de datos:** Stock y % de COS por país y año: no hay serie comparable descargable (GSOCmap y SoilGrids son mapas sin serie; FAOSTAT no publica el COS como serie por país). Actividad microbiológica: solo en estudios.

### 2. Tasa de erosión hídrica/eólica, compactación y reversión de la desertificación
*Salud del suelo y regeneración edáfica* · Escala: lote, cuenca y región árida; nacional como % de superficie

- **A. Conceptualización.** Pérdida física de suelo por agua y viento, degradación estructural por compactación (tránsito de maquinaria, sobrepastoreo) y avance o reversión de la desertificación en tierras secas. Representa la tasa a la que se consume un recurso no renovable en escala humana. Permite saber si la producción actual hipoteca la futura.
- **B. Variables y métricas.** De facto: t de suelo/ha/año (modelo RUSLE o mediciones con parcelas), % de la superficie agrícola con erosión moderada a severa (OCDE), % con erosión hídrica severa > 10 t/ha/año (Eurostat), tierra degradada (ODS 15.3.1), tierra de montaña degradada (ODS 15.4.2); densidad aparente y resistencia a la penetración (compactación, solo en campo). De iure: ley de conservación de suelos, planes de acción nacional de la CNULD, metas de neutralidad de la degradación (NDT). Compuesto: balance neto = superficie restaurada - superficie degradada en el período. Fórmula: erosión = R × K × LS × C × P (RUSLE); % superficie con erosión ≥ moderada = Σ clases MD+HG+SV / superficie agrícola; ventana: 2000-2015-2023 (Eurostat), 2015-2019 (ODS 15.3.1)
- **C. Interpretación.** Favorable: Erosión por debajo de la tasa de formación del suelo; superficie degradada en descenso; metas de NDT con superficie restaurada verificable. Desfavorable: Erosión severa extendida; cárcavas; voladuras en tierras secas; aumento de la tierra degradada. Referencias y modelos productivos: Eurostat/JRC clasifica como severa la erosión hídrica > 10 t/ha/año. La formación de suelo en Europa se estimó en 0,3-1,4 t/ha/año (Verheijen et al., 2009): pérdidas mayores son, en la práctica, irreversibles. Meta ODS 15.3: un mundo con efecto neutro en la degradación de las tierras para 2030. Modelos: labranza convencional en pendientes y suelo desnudo erosiona más; siembra directa con cobertura y agroecología con terrazas, cortinas y pasturas la reducen. Limitaciones: Los cortes de clase de erosión de la OCDE los define cada país. La erosión eólica casi no tiene serie. La desertificación se informa como autoevaluación a la CNULD.
- **D. Gobernanza y política agroalimentaria.** Mide la capacidad del Estado para hacer cumplir prácticas de conservación (curvas de nivel, cortinas forestales). La erosión colmata embalses y rutas: el costo se socializa. La desertificación expulsa población rural y alimenta conflictos por tierra y agua.
- **E. Evolución.** 5 años: reacción a sequías y a cambios de cobertura. 10 años: efecto de programas de conservación. 20 años: avance o retroceso de la frontera de tierras secas. Señal temprana: suelo desnudo en invierno y aumento de la carga animal en pastizales naturales.
- **F. Fuentes.** CNULD (informes PRAIS, ODS 15.3.1), FAO (ODS 15.4.2), OCDE indicadores agroambientales, Eurostat y JRC (ESDAC), atlas mundial de desertificación (JRC), institutos nacionales de suelos.
- **Variables en la base:** `tierra_degradada_pct`, `siembra_directa_pct_cultivo`, `superficie_erosion_hidrica_severa_pct`, `tierra_agricola_erosion_hidrica_moderada_a_severa_pct`, `tierra_montana_degradada_pct`
- **Vacíos de datos:** Erosión eólica y compactación: sin serie internacional. Erosión hídrica medida: solo OCDE y UE.

### 3. Cobertura vegetal permanente, rotación de cultivos y diversificación de rastrojos
*Salud del suelo y regeneración edáfica* · Escala: lote y explotación; nacional como % de la tierra arable

- **A. Conceptualización.** Proporción del año y de la superficie en que el suelo está cubierto por plantas vivas o residuos, y diversidad de la secuencia de cultivos. Representa la principal práctica regenerativa: alimenta la vida del suelo, frena la erosión y corta ciclos de plagas y malezas.
- **B. Variables y métricas.** De facto: % de tierra arable con suelo desnudo en invierno, con cultivo de cobertura y con rastrojo (Eurostat); praderas y pasturas permanentes sobre tierra agrícola; cultivos permanentes; días de cobertura viva al año (satelital, NDVI). Rotación: número de especies en la secuencia de 4-5 años, % de leguminosas. De iure: condicionalidad de cobertura invernal (Política Agrícola Común, BCAM 6 y 7), programas de cultivos de servicio. Compuesto: índice de cobertura = días cubiertos / 365 × diversidad de la rotación. Fórmula: tierra_arable_cobertura_invierno_pct = 100 × (cobertura + rastrojo) / arable; tierra_arable_suelo_desnudo_invierno_pct; praderas_pct_tierra_agricola
- **C. Interpretación.** Favorable: Suelo cubierto la mayor parte del año, rotaciones de 3 o más especies con leguminosas, pasturas integradas. Desfavorable: Barbecho desnudo, monocultivo o secuencia de dos cultivos (soja-maíz o trigo-soja) sin servicios, quema de rastrojos. Referencias y modelos productivos: Sin umbral internacional. Referencia normativa: la PAC 2023-2027 exige cobertura mínima en períodos sensibles (BCAM 6) y rotación (BCAM 7). Modelos: la agroindustria tiende a secuencias cortas; la orgánica exige rotación; la regenerativa busca cobertura viva continua. Limitaciones: Eurostat solo releva 2010, 2016 y 2023 en la UE. Las pasturas permanentes incluyen pastizales naturales sobrepastoreados: más pastura no siempre es más salud del suelo.
- **D. Gobernanza y política agroalimentaria.** Muestra si la política agraria paga o exige prácticas regenerativas. La rotación diversificada sostiene más empleo por hectárea y menor riesgo económico para la agricultura familiar.
- **E. Evolución.** 5 años: adopción de cultivos de servicio. 10 años: cambio de la secuencia dominante. 20 años: simplificación o diversificación del paisaje. Señal temprana: expansión de la doble cosecha sin servicios y de la quema.
- **F. Fuentes.** Eurostat (prácticas de manejo), FAOSTAT (uso de la tierra, agricultura de conservación cuando esté habilitado), censos agropecuarios, teledetección (Sentinel-2, MODIS), FAO TAPE (diversidad).
- **Variables en la base:** `siembra_directa_pct_cultivo`, `praderas_pct_tierra_agricola`, `tierra_arable_cobertura_invierno_pct`, `tierra_arable_suelo_desnudo_invierno_pct`, `agricultura_conservacion_pct_cultivo`, `cultivos_permanentes_pct_superficie`, `praderas_pasturas_permanentes_ha`, `tierra_agricola_ha`, `tierra_arable_cultivo_cobertura_ha`, `tierra_arable_rastrojo_ha`, `tierra_arable_relevada_ha`, `tierra_arable_suelo_desnudo_invierno_ha`, `tierras_cultivo_ha`
- **Vacíos de datos:** Cobertura invernal y rotación fuera de la UE: solo censos nacionales. Agricultura de conservación (FAOSTAT uso de la tierra): la informan unos 30 países, casi todos europeos; las grandes superficies en siembra directa de América del Sur no figuran.

### 4. Diversidad de cultivos, variedades locales y policultivos vs. monocultivo extensivo
*Agrobiodiversidad y autonomía genética* · Escala: paisaje y explotación; nacional como concentración de la superficie

- **A. Conceptualización.** Cuántos cultivos y variedades ocupan el territorio y con qué equidad, frente al peso de unos pocos commodities. Representa la redundancia biológica del sistema: la diversidad amortigua plagas, clima y mercado, y sostiene polinizadores y dietas diversas.
- **B. Variables y métricas.** De facto: índice de Shannon (H') y de Simpson sobre la superficie cosechada por cultivo (FAOSTAT), peso de seis commodities (soja, maíz, trigo, arroz, caña, colza) sobre las tierras de cultivo, % de cultivos permanentes, superficie transgénica, índice de aves agrícolas (OCDE), índice de la Lista Roja. Variedades locales y policultivos: censos y encuestas. De iure: programas de diversificación, prohibición de monocultivo en zonas sensibles. Simple: n.º de cultivos. Compuesto: H' = -Σ pᵢ ln pᵢ (pᵢ = superficie del cultivo i / superficie cosechada total). Fórmula: commodities_pct_tierras_cultivo = 100 × Σ superficie cosechada (6 commodities) / tierras de cultivo; H' cuando se habilite FAOSTAT (todos los cultivos)
- **C. Interpretación.** Favorable: Superficie repartida entre muchos cultivos, policultivos y variedades locales; aves agrícolas estables o en aumento. Desfavorable: Más de la mitad de la superficie en uno o dos commodities; declive de aves de ambientes agrícolas. Referencias y modelos productivos: FAO (Estado de la biodiversidad para la alimentación y la agricultura, 2019): 9 especies vegetales aportan el 66 % de la producción mundial de cultivos. No hay umbral de H'; se compara con pares de la misma ecorregión. Modelos: agroindustria de commodities (H' bajo), orgánica de sustitución (puede ser monocultivo certificado), agroecología integral (policultivo, agroforestería). Limitaciones: La diversidad nacional puede ser alta con regiones enteras en monocultivo. La superficie cosechada cuenta dos veces con doble cultivo. Los datos por variedad casi no existen.
- **D. Gobernanza y política agroalimentaria.** Revela si la política sectorial empuja la especialización exportadora o la diversificación. El monocultivo concentra empleo estacional y renta; la diversidad sostiene más productores y mercados locales.
- **E. Evolución.** 5 años: cambios de precios relativos y de rotación. 10 años: expansión de commodities. 20 años: simplificación estructural del paisaje. Señal temprana: caída de aves agrícolas y de polinizadores.
- **F. Fuentes.** FAOSTAT (producción, superficie por cultivo), OCDE (aves agrícolas, transgénicos), UICN (Lista Roja), IPBES, CGIAR (Bioversity), censos agropecuarios.
- **Variables en la base:** `cultivos_permanentes_pct_superficie`, `tierras_cultivo_ha`, `commodities_pct_tierras_cultivo`, `transgenicos_pct_tierras_cultivo`, `cosechada_arroz_ha`, `cosechada_cana_azucar_ha`, `cosechada_colza_ha`, `cosechada_maiz_ha`, `cosechada_soja_ha`, `cosechada_trigo_ha`, `cultivo_principal_pct_cosechada`, `cultivos_transgenicos_ha`, `diversidad_cultivos_shannon`, `indice_aves_agricolas`, `indice_lista_roja`, `numero_efectivo_cultivos`, `Stock bovino`, `superficie sembrada y producción por provincia (Argentina) y por subdivisión latinoamericana`
- **Vacíos de datos:** Variedades locales y policultivos: sin base comparable (el índice de Shannon de FAOSTAT cuenta cultivos, no variedades, y trata cada lote como monocultivo).

### 5. Conservación, acceso y circulación de semillas criollas, nativas y bancos comunitarios
*Agrobiodiversidad y autonomía genética* · Escala: comunidad y país (bancos de germoplasma)

- **A. Conceptualización.** Capacidad de un país y de sus agricultores para conservar, usar, intercambiar y mejorar su propia semilla. Representa la autonomía genética: quien controla la semilla controla qué y cómo se produce.
- **B. Variables y métricas.** De facto: accesiones conservadas en bancos (ODS 2.5.1.a), razas locales en riesgo (ODS 2.5.2) y con material conservado (2.5.1.b), % de semilla de uso propio o de intercambio, n.º de bancos y casas de semillas comunitarias, superficie transgénica (dependencia de semilla patentada). De iure: parte del TIRFAA (derechos del agricultor), régimen de protección de variedades (UPOV 78 o 91), leyes de semillas que permiten o criminalizan el intercambio, registro de variedades locales. Fórmula: accesiones por cada 1.000 ha cultivadas; % de razas locales en riesgo; marca iure = TIRFAA y ley que reconoce el uso propio
- **C. Interpretación.** Favorable: Bancos nacionales y comunitarios activos y conectados; razas locales con material conservado; marco legal que reconoce el derecho a guardar e intercambiar semilla. Desfavorable: Pérdida de razas y variedades; dependencia total de semilla comercial; leyes que restringen el intercambio. Referencias y modelos productivos: Sin umbral numérico. Referencia normativa: TIRFAA art. 9 (derechos del agricultor), Declaración de la ONU sobre los Derechos de los Campesinos (UNDROP, 2018, art. 19). Modelos: la agroindustria compra semilla cada campaña; la agroecología combina semilla local mejorada participativamente. Limitaciones: Las accesiones en bancos ex situ no muestran la conservación en finca (in situ). El riesgo de razas tiene muchos casos 'desconocido'.
- **D. Gobernanza y política agroalimentaria.** Revela la tensión entre propiedad intelectual sobre variedades y derechos del agricultor. Afecta la autonomía de la agricultura familiar y la capacidad de adaptación local al clima.
- **E. Evolución.** 5 años: cambios en leyes de semillas. 10 años: erosión o recuperación de variedades. 20 años: base genética disponible para adaptación. Señal temprana: abandono de cultivos tradicionales.
- **F. Fuentes.** FAO WIEWS y DAD-IS (ODS 2.5), TIRFAA, UPOV, Crop Trust, redes de semillas (p. ej. Red de Semillas Libres), organizaciones campesinas, CGIAR.
- **Variables en la base:** `transgenicos_pct_tierras_cultivo`, `cultivos_transgenicos_ha`, `es_parte_tirfaa`, `razas_locales_material_conservado_n`, `razas_locales_riesgo_extincion_pct`, `recursos_geneticos_vegetales_accesiones_n`
- **Vacíos de datos:** Bancos comunitarios, uso propio de semilla y régimen UPOV por país: sin base descargable habilitada.

### 6. Integración de sistemas mixtos (agrícola-ganaderos, silvopastoriles y agroforestales)
*Agrobiodiversidad y autonomía genética* · Escala: explotación y paisaje

- **A. Conceptualización.** Grado en que cultivos, ganado y árboles se integran en la misma explotación o paisaje, cerrando ciclos (estiércol que vuelve al suelo, pasturas en la rotación, sombra y forraje de árboles). Representa la sinergia que reemplaza insumos externos por procesos ecológicos.
- **B. Variables y métricas.** De facto: % de la SAU en explotaciones mixtas (Eurostat, tipos FT6-FT8), bovinos por hectárea agrícola, praderas sobre tierra agrícola, N del estiércol producido frente al N mineral usado (desacople), superficie agroforestal y silvopastoril (teledetección de árboles en tierra agrícola). De iure: programas de pago por sistemas silvopastoriles, normas de feedlot. Compuesto: relación N mineral / N de estiércol (alto = ganadería y agricultura separadas). Fórmula: sau_explotaciones_mixtas_pct; bovinos_por_ha_agricola; relacion_n_mineral_estiercol
- **C. Interpretación.** Favorable: Explotaciones mixtas, rotación agrícola-ganadera, árboles en potreros, estiércol reciclado. Desfavorable: Agricultura sin ganado (todo N mineral) y ganadería concentrada sin tierra (feedlots con estiércol como residuo). Referencias y modelos productivos: Sin umbral internacional. La Directiva de Nitratos de la UE limita a 170 kg N/ha/año el N de estiércol en zonas vulnerables: muestra el problema de la concentración. Modelos: especialización (agroindustria), integración (agroecología, silvopastoril). Limitaciones: Bovinos por hectárea no distingue pastoreo extensivo de confinamiento. La agroforestería no tiene serie anual por país.
- **D. Gobernanza y política agroalimentaria.** Muestra si la política separa cadenas (granos y carne industrial) o promueve integración. Los sistemas mixtos sostienen más empleo y diversifican el ingreso familiar.
- **E. Evolución.** 5 años: confinamiento o retorno al pastoreo. 10 años: especialización regional. 20 años: separación estructural agricultura-ganadería. Señal temprana: crecimiento de feedlots.
- **F. Fuentes.** Eurostat (tipología de explotaciones), FAOSTAT (existencias), OCDE (balance de nutrientes), ICRAF (árboles en tierras agrícolas), censos agropecuarios.
- **Variables en la base:** `praderas_pct_tierra_agricola`, `praderas_pasturas_permanentes_ha`, `Stock bovino`, `superficie sembrada y producción por provincia (Argentina) y por subdivisión latinoamericana`, `bovinos_por_ha_agricola`, `sau_explotaciones_mixtas_pct`, `bovinos_cabezas`, `estiercol_produccion_n_t`, `pasturas_naturales_pct_permanentes`, `sau_explotaciones_mixtas_ha`, `sau_relevada_ha`
- **Vacíos de datos:** Agroforestería y silvopastoril por país: sin serie habilitada. Explotaciones mixtas fuera de la UE: solo censos.

### 7. Carga y toxicidad de plaguicidas y fertilizantes de síntesis por hectárea cultivada
*Autonomía de insumos y transición libre de agrotóxicos* · Escala: nacional por hectárea de tierra de cultivo; lote en registros de aplicación

- **A. Conceptualización.** Cantidad de ingrediente activo de plaguicidas y de nutrientes minerales aplicados por hectárea, ponderados por su toxicidad cuando hay datos. Representa la dependencia química del sistema y la presión sobre la salud humana y los ecosistemas.
- **B. Variables y métricas.** De facto: kg de ingrediente activo/ha (FAOSTAT), kg de N+P₂O₅+K₂O/ha, kg N/ha, kg P₂O₅/ha; carga tóxica ponderada (toxicidad aplicada total, indicador de riesgo armonizado HRI-1 de la UE); % de plaguicidas altamente peligrosos (FAO/OMS). De iure: prohibición de plaguicidas altamente peligrosos, adhesión a los convenios de Rotterdam y Estocolmo, metas de reducción. Mixto: pagos basados en uso de insumos como % del apoyo al productor (OCDE). Compuesto: índice de carga = Σ (kg i.a./ha × factor de toxicidad). Fórmula: plaguicidas_kg_ha_cultivo; fertilizantes_kg_ha_cultivo; fertilizante_p2o5_kg_ha_cultivo = 1000 × t / ha; ventanas de 3 años móviles para suavizar compras
- **C. Interpretación.** Favorable: Carga baja y decreciente con rendimientos estables; plaguicidas altamente peligrosos prohibidos; subsidios a insumos en baja. Desfavorable: Carga creciente por hectárea, uso de plaguicidas prohibidos en otros países, subsidios a fertilizantes y agroquímicos. Referencias y modelos productivos: Metas publicadas: Pacto Verde Europeo / Farm to Fork (2020): -50 % uso y riesgo de plaguicidas químicos y -20 % fertilizantes a 2030; Marco Mundial de Biodiversidad Kunming-Montreal (2022), meta 7: reducir a la mitad el riesgo general de los plaguicidas y el exceso de nutrientes. El valor de comparación es la mediana de pares (calculada en la base). Modelos: agroindustria (alta), orgánica de sustitución (insumos permitidos, cobre y azufre incluidos), agroecología (manejo preventivo, cargas mínimas). Limitaciones: FAOSTAT mide kg sin toxicidad: un kg de glifosato no equivale a un kg de un neonicotinoide. Datos de venta, no de aplicación. Los promedios por hectárea ocultan la concentración en cultivos intensivos (frutihorticultura).
- **D. Gobernanza y política agroalimentaria.** Revela la capacidad del Estado para registrar, restringir y fiscalizar productos y para no subsidiarlos. Afecta la salud de trabajadores rurales y poblaciones fumigadas y la licencia social de la producción.
- **E. Evolución.** 5 años: crisis de precios de fertilizantes (2021-2022) y cambios de registro. 10 años: resistencia de malezas y plagas que eleva dosis. 20 años: trayectoria de dependencia. Señal temprana: aumento de dosis por hectárea sin aumento de rendimiento.
- **F. Fuentes.** FAOSTAT (uso de plaguicidas y fertilizantes), OCDE (ventas de plaguicidas, apoyo a insumos), Eurostat (ventas e indicadores de riesgo), FAO/OMS (Código de Conducta, plaguicidas altamente peligrosos), PNUMA (convenios), PAN International, registros nacionales (SENASA, ANVISA).
- **Variables en la base:** `agricultura_sostenible_2_4_1_puntaje_1_5`, `fertilizante_p2o5_kg_ha_cultivo`, `apoyo_basado_uso_insumos_pct_pse`, `fertilizante_k2o_t`, `fertilizante_n_kg_ha_cultivo`, `fertilizante_n_t`, `fertilizante_p2o5_t`, `fertilizantes_kg_ha_cultivo`, `fungicidas_kg_ha_cultivo`, `herbicidas_kg_ha_cultivo`, `insecticidas_kg_ha_cultivo`, `plaguicidas_kg_ha_cultivo`, `Producción de fertilizantes y agroquímicos como industria (valor agregado`, `comercio de insumos estratégicos)`, `es_organico_alto_y_plaguicidas_altos`
- **Vacíos de datos:** Toxicidad ponderada y % de plaguicidas altamente peligrosos por país: sin base habilitada.

### 8. Producción local, adopción y eficacia de bioinsumos, compost y control biológico
*Autonomía de insumos y transición libre de agrotóxicos* · Escala: explotación y región; nacional por registro de productos

- **A. Conceptualización.** Peso de los insumos biológicos y de origen local (biofertilizantes, inoculantes, biocontroladores, compost, estiércol, fijación biológica de N) frente a los de síntesis. Representa la sustitución de insumos y, en su forma más profunda, el rediseño del sistema para que el suelo y la biodiversidad aporten la fertilidad y el control de plagas.
- **B. Variables y métricas.** De facto: N de fijación biológica, de fertilizantes orgánicos y de estiércol como % de las entradas de N (OCDE); superficie con control biológico; n.º de bioinsumos registrados y plantas productoras (registros nacionales); superficie con inoculantes. De iure: marco regulatorio específico para bioinsumos (p. ej. Programa Nacional de Bioinsumos de Brasil, 2020), registro simplificado. Compuesto: aportes_organicos_pct_entradas_n. Fórmula: fijacion_biologica_pct_entradas_n = 100 × B1 / I0; aportes_organicos_pct_entradas_n = 100 × (F12 + M1 + B1) / I0
- **C. Interpretación.** Favorable: Proporción creciente de N biológico y orgánico, industria local de bioinsumos con registro ágil y control de calidad. Desfavorable: N casi todo mineral, bioinsumos informales sin control de eficacia o registro inexistente. Referencias y modelos productivos: Sin umbral internacional. Modelos: agroindustria (N mineral dominante), orgánica de sustitución (bioinsumos comprados en lugar de químicos), agroecología (fijación biológica y reciclaje interno). Limitaciones: El balance de nutrientes de la OCDE solo cubre unos 55 países. 'Bioinsumo' no garantiza bajo impacto: su eficacia depende de calidad y contexto.
- **D. Gobernanza y política agroalimentaria.** Revela si el Estado regula y fomenta una industria nacional de insumos (soberanía) o depende de importaciones. La producción local de bioinsumos genera empleo rural calificado.
- **E. Evolución.** 5 años: crecimiento rápido del mercado de bioinsumos tras la crisis de fertilizantes. 10 años: escala de la producción en finca. 20 años: cambio de la matriz de fertilización. Señal temprana: nuevos registros y plantas.
- **F. Fuentes.** OCDE (balance de nutrientes), Eurostat, registros nacionales (MAPA Brasil, SENASA Argentina), CGIAR, FAO TAPE (reciclaje, eficiencia).
- **Variables en la base:** `Producción de fertilizantes y agroquímicos como industria (valor agregado`, `comercio de insumos estratégicos)`, `aportes_organicos_pct_entradas_n`, `fijacion_biologica_pct_entradas_n`, `relacion_n_mineral_estiercol`, `biopesticidas_pct_plaguicidas`, `estiercol_aporte_neto_n_t`, `fertilizantes_organicos_n_t`, `fijacion_biologica_n_t`, `n_organico_pct_entradas`
- **Vacíos de datos:** Mercado y adopción de bioinsumos por país: sin base internacional.

### 9. Presencia de residuos de agrotóxicos en alimentos, suelos y aguas superficiales/subterráneas
*Autonomía de insumos y transición libre de agrotóxicos* · Escala: sitio de monitoreo (aguas), muestra de alimentos; nacional como % de sitios o muestras

- **A. Conceptualización.** Detección y nivel de residuos de plaguicidas, nitratos y antimicrobianos en agua, suelo y alimentos. Representa la exposición real de la población y los ecosistemas: es la consecuencia medida de la carga química (KPI 7).
- **B. Variables y métricas.** De facto (medición): % de sitios de agua subterránea y superficial en zonas agrícolas con plaguicidas detectados y sobre el límite de agua potable (OCDE); nitrato medio en agua subterránea y ríos (AEMA); % de muestras de alimentos con residuos > límite máximo (EFSA, programas nacionales); antimicrobianos en ganadería. De iure: límites máximos de residuos, programas de monitoreo obligatorio, capacidad de inocuidad (RSI, autoevaluación). Mixto: gasto en inspección y control (OCDE). Fórmula: % de sitios con detección = sitios con ≥ 1 plaguicida / sitios monitoreados; ventanas anuales con la red de sitios declarada
- **C. Interpretación.** Favorable: Pocos sitios con detección y ninguno sobre el límite; monitoreo extendido y público. Desfavorable: Detección generalizada, superaciones del límite, monitoreo inexistente (la ausencia de dato no es ausencia de residuos). Referencias y modelos productivos: UE: 0,1 µg/l por plaguicida y 0,5 µg/l total en agua subterránea y potable (Directivas 2006/118 y 98/83); OMS: 50 mg/l de nitrato en agua de bebida. Codex Alimentarius: límites máximos de residuos por producto. Limitaciones: Los países que más monitorean muestran más detecciones. Las redes cambian de sitios. Muy pocos países fuera de la OCDE publican.
- **D. Gobernanza y política agroalimentaria.** Revela la capacidad del Estado para medir y comunicar riesgos y proteger la salud pública. Los residuos en agua y alimentos minan la licencia social y el acceso a mercados exigentes.
- **E. Evolución.** 5 años: ampliación de monitoreos y nuevas moléculas. 10 años: contaminación persistente de acuíferos (lenta de revertir). 20 años: legado de moléculas prohibidas. Señal temprana: detecciones en pozos de agua potable rural.
- **F. Fuentes.** OCDE (calidad del agua agrícola), AEMA (Waterbase), EFSA (informe anual de residuos), Codex, programas nacionales de residuos, laboratorios universitarios, OMS (RSI).
- **Variables en la base:** `agricultura_pct_emisiones_nitrato_agua`, `antimicrobianos_ganaderia_mg_pcu`, `inspeccion_plagas_enfermedades_usd`, `lixiviacion_n_kg_ha`, `nitrato_agua_subterranea_mg_l`, `nitrato_rios_mg_l`, `sitios_agua_subterranea_con_plaguicidas_pct`, `sitios_agua_subterranea_plaguicidas_sobre_limite_pct`, `sitios_agua_superficial_con_plaguicidas_pct`, `sitios_agua_superficial_plaguicidas_sobre_limite_pct`, `spar_c13_inocuidad_alimentos`
- **Vacíos de datos:** Residuos en alimentos y suelos por país: sin base habilitada (EFSA solo UE, no habilitada).

### 10. Huella hídrica agrícola y eficiencia en sistemas de riego y captación de agua de lluvia
*Gestión hídrica y ciclos ecológicos* · Escala: cuenca y sistema de riego; nacional como volumen y proporción

- **A. Conceptualización.** Cuánta agua dulce extrae la agricultura, para cuánta superficie y producción, y con qué eficiencia la usa (riego, cosecha de lluvia). Representa la presión del sistema agroalimentario sobre el recurso más limitante en muchas regiones.
- **B. Variables y métricas.** De facto: m³ extraídos por la agricultura, % de la extracción total, % de tierra irrigada, m³ por ha irrigada, estrés hídrico ODS 6.4.2, huella hídrica azul/verde/gris por kg (Mekonnen y Hoekstra); eficiencia de riego (goteo/gravedad). De iure: asignaciones y derechos de agua, tarifas, medición obligatoria. Compuesto: productividad del agua = kg o kcal / m³. Fórmula: agua_agricola_m3_por_ha_irrigada = extracción / (tierra agrícola × % irrigada); estrés = extracción / (recursos renovables - caudal ambiental)
- **C. Interpretación.** Favorable: Extracción estable o decreciente con producción sostenida; riego eficiente; estrés < 25 %. Desfavorable: Estrés alto o crítico; riego por gravedad ineficiente sobre acuíferos en descenso. Referencias y modelos productivos: FAO (ODS 6.4.2): < 25 % sin estrés, 25-50 % bajo, 50-75 % medio, 75-100 % alto, > 100 % crítico. La agricultura usa cerca del 70 % de las extracciones mundiales de agua dulce (AQUASTAT). Referencias de huella (Mekonnen y Hoekstra, 2011-2012): ~1.800 m³/t de trigo y ~15.400 m³/t de carne bovina (promedios mundiales, incluyen agua verde). Limitaciones: El riego eficiente puede aumentar el consumo total (paradoja de Jevons) si se amplía la superficie. Los volúmenes son estimados y con años faltantes.
- **D. Gobernanza y política agroalimentaria.** Revela la capacidad de asignar agua entre usos y de medir extracciones. Los conflictos por agua entre agronegocio, comunidades y ciudades son un riesgo de estabilidad territorial.
- **E. Evolución.** 5 años: sequías y restricciones. 10 años: expansión del riego. 20 años: agotamiento de acuíferos y redistribución por cambio climático. Señal temprana: descenso de napas.
- **F. Fuentes.** FAO AQUASTAT, ODS 6.4.1 y 6.4.2, OCDE (agua agrícola), Water Footprint Network, autoridades de cuenca.
- **Variables en la base:** `agua_agricola_m3_por_ha_irrigada`, `agua_agricola_pct_extraccion`, `estres_hidrico_pct`, `extraccion_agua_agricola_m3`, `riego_efectivo_pct_agricola`, `tierra_agricola_irrigada_pct`
- **Vacíos de datos:** Eficiencia de uso del agua agrícola (ODS 6.4.1 por sector) y huella por producto por país: no habilitadas.

### 11. Salud de cuencas, recarga de acuíferos y preservación de humedales en zonas productivas
*Gestión hídrica y ciclos ecológicos* · Escala: cuenca y acuífero

- **A. Conceptualización.** Estado de los ecosistemas que regulan el agua: humedales, bosques de ribera, acuíferos y su recarga. Representa la infraestructura natural de la que depende el riego y el agua potable rural.
- **B. Variables y métricas.** De facto: extensión de humedales (ODS 6.6.1), % de extracción agrícola de origen subterráneo, nitrato en agua subterránea, recursos renovables por habitante, tendencias de napas (GRACE). De iure: grado de gestión integrada de recursos hídricos (ODS 6.5.1, autoevaluación), sitios Ramsar, áreas clave de biodiversidad de agua dulce protegidas. Fórmula: agua_agricola_subterranea_pct = 100 × subterránea / total (OCDE)
- **C. Interpretación.** Favorable: Humedales conservados, extracción subterránea por debajo de la recarga, cuencas con gestión integrada efectiva. Desfavorable: Drenaje de humedales para cultivo, acuíferos sobreexplotados, cuencas sin organismo de gestión. Referencias y modelos productivos: Ramsar (Perspectiva Mundial sobre los Humedales, 2018): se perdió alrededor del 35 % de los humedales entre 1970 y 2015. No hay umbral nacional; se compara contra la línea de base. Limitaciones: La extensión de humedales del ODS 6.6.1 es casi solo de 2017. La GIRH es autoevaluación.
- **D. Gobernanza y política agroalimentaria.** Revela si el ordenamiento protege los humedales frente a la expansión agrícola. La pérdida de humedales aumenta inundaciones y sequías, con impacto directo en la estabilidad rural.
- **E. Evolución.** 5 años: drenajes y canalizaciones. 10 años: descenso de napas. 20 años: pérdida de capacidad de regulación. Señal temprana: canales clandestinos y quema de humedales.
- **F. Fuentes.** PNUMA (ODS 6.6.1 y 6.5.1), Ramsar, AEMA, OCDE, NASA GRACE, autoridades de cuenca.
- **Variables en la base:** `nitrato_agua_subterranea_mg_l`, `nitrato_rios_mg_l`, `estres_hidrico_pct`, `agua_agricola_subterranea_pct`, `agua_agricola_subterranea_m3`, `agua_agricola_total_ocde_m3`, `agua_renovable_interna_m3_hab`, `conflictos_ejatlas_agua_acum_n`, `gestion_integrada_recursos_hidricos_0_100`, `humedales_pct_superficie`, `kba_agua_dulce_protegidas_pct`
- **Vacíos de datos:** Recarga de acuíferos y tendencia de napas por país: sin serie habilitada.

### 12. Equilibrio de ciclos de nutrientes (nitrógeno, fósforo) y cierre de brechas metabólicas
*Gestión hídrica y ciclos ecológicos* · Escala: explotación (balance en puerta) y nacional (balance de superficie)

- **A. Conceptualización.** Diferencia entre lo que entra (fertilizantes, estiércol, fijación, deposición) y lo que sale con las cosechas. Representa la eficiencia y las fugas del sistema: un excedente se pierde al agua y al aire; un déficit agota el suelo (minería de nutrientes). La brecha metabólica es la ruptura del retorno de nutrientes entre el campo y la ciudad o entre países.
- **B. Variables y métricas.** De facto: balance bruto de N y de P por ha (OCDE, Eurostat), eficiencia de uso del N (NUE), N y P en exceso por ha (West et al.), amoníaco agrícola, participación de la agricultura en el nitrato del agua, relación N mineral / N de estiércol. De iure: Directiva de Nitratos, zonas vulnerables, planes de fertilización obligatorios. Compuesto: NUE = salidas / entradas. Fórmula: balance = entradas - salidas (kg/ha); NUE = salidas / entradas × 100
- **C. Interpretación.** Favorable: Excedente moderado y NUE alta; P equilibrado; retorno de residuos orgánicos urbanos al campo. Desfavorable: Excedente alto (contaminación) o déficit sostenido (minería de nutrientes en suelos pobres). Referencias y modelos productivos: Panel de Expertos en Nitrógeno de la UE (2015): NUE deseable entre 50 % y 90 % y excedente de N < 80 kg/ha/año. Kunming-Montreal, meta 7: reducir a la mitad el exceso de nutrientes perdidos al ambiente para 2030. Modelos: agroindustria intensiva (excedente alto), agricultura de subsistencia sin insumos (déficit), agroecología (reciclaje con balance cercano a cero). Limitaciones: Los balances dependen de coeficientes técnicos por país. El balance nacional mezcla regiones con excedente (lechería, feedlots) y con déficit.
- **D. Gobernanza y política agroalimentaria.** Revela la capacidad de regular la fertilización y el manejo del estiércol. Los excedentes afectan agua potable, pesca y salud; los déficits, la seguridad alimentaria futura.
- **E. Evolución.** 5 años: respuesta a precios de fertilizantes. 10 años: efecto de regulaciones de nitratos. 20 años: legado de P acumulado en suelos y aguas. Señal temprana: eutrofización recurrente.
- **F. Fuentes.** OCDE y Eurostat (balance bruto de nutrientes), FAOSTAT (presupuesto de nutrientes del suelo, al habilitarlo), Lassaletta et al. (2014), West et al. (2014), Panel de Expertos en Nitrógeno.
- **Variables en la base:** `estiercol_produccion_n_t`, `fertilizante_n_kg_ha_cultivo`, `fijacion_biologica_pct_entradas_n`, `relacion_n_mineral_estiercol`, `estiercol_aporte_neto_n_t`, `fijacion_biologica_n_t`, `n_organico_pct_entradas`, `agricultura_pct_emisiones_nitrato_agua`, `lixiviacion_n_kg_ha`, `amoniaco_agricola_t`, `balance_n_fao_kg_ha`, `balance_n_kg_ha`, `balance_p_fao_kg_ha`, `balance_p_kg_ha`, `eficiencia_uso_n_fao_pct`, `eficiencia_uso_n_pct`, `eficiencia_uso_p_fao_pct`, `entradas_n_t`, `exceso_n_kg_ha`, `exceso_p_kg_ha`
- **Vacíos de datos:** Balances de N y P medidos en finca: no hay; los de FAOSTAT, OCDE y Eurostat son modelados con coeficientes (ojo al comparar países).

### 13. Capacidad de autoabastecimiento físico de alimentos frescos y básicos de la canasta local
*Soberanía alimentaria y nutrición territorial* · Escala: nacional y regional (cuenca alimentaria)

- **A. Conceptualización.** Proporción del consumo interno de alimentos básicos que el país produce, y capacidad de su sistema para abastecer a la población sin depender de importaciones críticas. Representa la soberanía alimentaria en su dimensión física, distinta del excedente exportable.
- **B. Variables y métricas.** De facto: autoabastecimiento y dependencia de importación de cereales (FAO), oferta de calorías, % de cereales a forraje, índice de producción de alimentos, subalimentación e inseguridad alimentaria (existentes), alimentos como % de las importaciones de mercancías (existente). Por grupo (hortalizas, legumbres, lácteos) con FAOSTAT habilitado. De iure: ley de soberanía alimentaria, reservas estratégicas. Compuesto: índice de autoabastecimiento ponderado por la canasta local. Fórmula: autoabastecimiento = 100 × producción / (producción + importaciones - exportaciones); dependencia = 100 × importaciones / (producción + importaciones - exportaciones) (FAO)
- **C. Interpretación.** Favorable: Autoabastecimiento cercano o superior al 100 % en básicos de la canasta local con baja subalimentación. Desfavorable: Dependencia alta de importaciones de básicos; o excedente exportable con hambre interna (es_exportador_cereales_con_subalimentacion). Referencias y modelos productivos: Sin umbral único: un país chico o árido puede ser seguro importando. La lectura se hace junto a subalimentación (ODS 2.1.1) e inseguridad (ODS 2.1.2). Modelos: agroexportador de commodities (alto en granos, bajo en frescos), importador neto, soberanía territorial (diversificada). Limitaciones: Toneladas de grano no son nutrición: buena parte va a forraje o biocombustible. El balance nacional oculta regiones deficitarias.
- **D. Gobernanza y política agroalimentaria.** Revela la capacidad del Estado para asegurar el abastecimiento en crisis (2008, 2022). La dependencia de importaciones expone a shocks de precios y de logística.
- **E. Evolución.** 5 años: shocks de precios y sequías. 10 años: cambio de la matriz productiva. 20 años: crecimiento poblacional frente a la capacidad productiva. Señal temprana: aumento de la dependencia de importación en básicos.
- **F. Fuentes.** FAOSTAT (hojas de balance de alimentos), FAO SOFI, Banco Mundial, OCDE-FAO Perspectivas Agrícolas.
- **Variables en la base:** `Stock bovino`, `superficie sembrada y producción por provincia (Argentina) y por subdivisión latinoamericana`, `autoabastecimiento_cereales_pct`, `dependencia_importacion_cereales_pct`, `es_exportador_cereales_con_subalimentacion`, `autoabastecimiento_aceites_vegetales_pct`, `autoabastecimiento_carne_pct`, `autoabastecimiento_frutas_pct`, `autoabastecimiento_hortalizas_pct`, `autoabastecimiento_leche_pct`, `autoabastecimiento_legumbres_pct`, `autoabastecimiento_raices_pct`, `cereales_destino_forraje_pct`, `cereales_exportaciones_t`, `cereales_importaciones_t`, `indice_produccion_alimentos`, `oferta_calorias_kcal_dia`, `produccion_cereales_t`, `rendimiento_cereales_t_ha`, `importaciones_alimentos_pct_mercancias`, `inseguridad_alimentaria_moderada_grave_pct`, `subalimentacion_pct`
- **Vacíos de datos:** Hojas de balance de FAOSTAT solo desde 2010 (la serie vieja tiene otra metodología). Autoabastecimiento regional (cuenca alimentaria): solo en el análisis de un país.

### 14. Calidad nutricional, frescura y diversidad de la oferta alimentaria generada internamente
*Soberanía alimentaria y nutrición territorial* · Escala: nacional y hogar

- **A. Conceptualización.** Diversidad y calidad de los alimentos disponibles y consumidos (frutas, hortalizas, legumbres, proteínas) y su relación con la malnutrición en todas sus formas. Representa la capacidad del sistema de nutrir, no solo de llenar calorías.
- **B. Variables y métricas.** De facto: g/día de frutas y hortalizas disponibles, % de energía de cereales, raíces y tubérculos, proteína animal y vegetal, retraso del crecimiento, anemia, obesidad y % que no puede pagar una dieta saludable (existentes); diversidad dietaria mínima de mujeres (MDD-W). De iure: guías alimentarias, etiquetado frontal, impuestos a bebidas azucaradas. Fórmula: frutas_hortalizas_g_dia = (kg frutas + kg hortalizas) × 1000 / 365
- **C. Interpretación.** Favorable: Oferta de frutas y hortalizas ≥ 400 g/día, energía de básicos amiláceos moderada, malnutrición baja. Desfavorable: Dieta monótona dominada por cereales o por ultraprocesados; doble carga de malnutrición. Referencias y modelos productivos: OMS: consumir al menos 400 g/día de frutas y hortalizas. La oferta FAOSTAT incluye pérdidas y desperdicio en el hogar, por eso se exige más de 400 g de oferta. Limitaciones: La oferta nacional no es consumo individual ni distribución entre hogares. No distingue producción interna de importada (se cruza con KPI 13).
- **D. Gobernanza y política agroalimentaria.** Revela si la política alimentaria prioriza diversidad y acceso. La malnutrición afecta productividad, salud pública y gasto sanitario a largo plazo.
- **E. Evolución.** 5 años: efecto de precios en la dieta. 10 años: transición nutricional hacia ultraprocesados. 20 años: carga de enfermedades crónicas. Señal temprana: aumento de la obesidad infantil.
- **F. Fuentes.** FAOSTAT (hojas de balance y seguridad alimentaria), FAO SOFI, OMS, UNICEF, Global Dietary Database.
- **Variables en la base:** `frutas_hortalizas_g_dia`, `proteina_animal_pct`, `energia_cereales_raices_tuberculos_pct`, `oferta_frutas_kg_hab`, `oferta_hortalizas_kg_hab`, `proteina_animal_g_dia`, `proteina_vegetal_g_dia`, `dieta_saludable_ppa_dia`, `pct_no_puede_pagar_dieta_saludable`, `retraso_crecimiento_rural_pct`, `anemia_mujeres_15_49_pct`, `obesidad_adultos_pct`, `retraso_crecimiento_menores_5_pct`
- **Vacíos de datos:** Diversidad dietaria individual (MDD-W) y consumo de ultraprocesados por país: sin serie habilitada.

### 15. Tasa de pérdida y desperdicio de alimentos desde la cosecha hasta el consumo
*Soberanía alimentaria y nutrición territorial* · Escala: cadena (poscosecha, comercio, hogar)

- **A. Conceptualización.** Proporción de los alimentos producidos que se pierde entre la cosecha y el comercio minorista (pérdida) y que se desecha en el comercio, los servicios y los hogares (desperdicio). Representa ineficiencia ecológica: tierra, agua y energía usadas para nada.
- **B. Variables y métricas.** De facto: kg/hab/año desperdiciados en hogares, comercio y servicios (ODS 12.3.1.b, PNUMA); % de pérdida poscosecha (ODS 12.3.1.a, FAO, por región). De iure: leyes contra el desperdicio y de donación de alimentos, metas nacionales. Fórmula: desperdicio_total_kg_hab = hogares + minorista + servicios
- **C. Interpretación.** Favorable: Desperdicio bajo y decreciente, cadenas de frío y circuitos cortos que reducen pérdidas. Desfavorable: Pérdidas poscosecha altas (falta de almacenamiento) o desperdicio alto en hogares. Referencias y modelos productivos: ODS 12.3: reducir a la mitad el desperdicio por habitante en comercio y consumo y reducir las pérdidas para 2030. Índice de Desperdicio de Alimentos 2024 (PNUMA): 132 kg/hab/año en 2022, 79 de ellos en hogares. Limitaciones: Muchos valores del ODS 12.3.1.b son modelados (no medidos en el país). La pérdida por país no está publicada en series comparables.
- **D. Gobernanza y política agroalimentaria.** Revela la calidad de la infraestructura poscosecha y de la política de consumo. Reducir pérdidas mejora el ingreso de los pequeños productores.
- **E. Evolución.** 5 años: leyes de donación. 10 años: infraestructura de frío. 20 años: cambio de hábitos. Señal temprana: pérdidas de cosecha por eventos climáticos.
- **F. Fuentes.** PNUMA (Índice de Desperdicio de Alimentos), FAO (Índice de Pérdida de Alimentos), FAOSTAT (pérdidas en hojas de balance), WRAP.
- **Variables en la base:** `desperdicio_total_kg_hab`, `desperdicio_hogares_kg_hab`, `desperdicio_minorista_kg_hab`, `desperdicio_servicios_comida_kg_hab`, `perdidas_cereales_pct_oferta`, `perdidas_frutas_hortalizas_pct_oferta`, `perdidas_raices_pct_oferta`, `Logística de cadenas de frío y desempeño logístico (LPI)`
- **Vacíos de datos:** Índice de pérdida de alimentos ODS 12.3.1.a por país: FAO solo publica agregados regionales; se usa la fila de pérdidas de las hojas de balance, que muchos países estiman con coeficientes fijos.

### 16. Estructura de tenencia, concentración de la tierra y seguridad jurídica campesina/indígena
*Tenencia de la tierra y tejido rural* · Escala: catastro y censo agropecuario

- **A. Conceptualización.** Cómo se distribuye la tierra entre explotaciones, quién tiene derechos seguros y si los pueblos indígenas y campesinos tienen sus territorios reconocidos. Representa la base social de la agroecología: sin tierra segura no se invierte en suelo a largo plazo.
- **B. Variables y métricas.** De facto: Gini de la tierra (censos), tamaño medio, % de explotaciones y de tierra en explotaciones < 2 ha (Lowder et al.), mujeres propietarias, adultos que perciben seguros sus derechos (ODS 1.4.2.b), derechos documentados (existente), grandes adquisiciones de tierra (Land Matrix). De iure: marco legal de derechos de las mujeres a la tierra (ODS 5.a.2), derechos indígenas en la constitución (existente), Convenio 169 de la OIT, calidad del registro de la propiedad (existente). Compuesto: brecha iure-facto de tenencia. Fórmula: Gini = 1 - Σ (X_k - X_k-1)(Y_k + Y_k-1) sobre clases de tamaño del censo; % tierra < 2 ha
- **C. Interpretación.** Favorable: Tierra distribuida, derechos documentados y percibidos seguros, territorios indígenas reconocidos. Desfavorable: Alta concentración, acaparamiento, inseguridad de la tenencia, desalojos. Referencias y modelos productivos: Oxfam (2016, 'Desterrados'): en América Latina el 1 % de las explotaciones más grandes ocupa más de la mitad de la tierra agrícola (Gini ≈ 0,79). Lowder et al. (2016): las explotaciones de menos de 2 ha son el 84 % del total mundial y operan ~12 % de la tierra. Normativa: Directrices Voluntarias sobre la Gobernanza Responsable de la Tenencia (FAO, 2012). Limitaciones: Los censos son de cada 10 años o más; Lowder et al. usan la ronda 1990-2000. La tenencia consuetudinaria no figura en el catastro.
- **D. Gobernanza y política agroalimentaria.** Revela la capacidad del Estado de garantizar derechos y regular el mercado de tierras. La concentración expulsa población rural y alimenta la conflictividad (KPI 30).
- **E. Evolución.** 5 años: titulaciones o desalojos. 10 años: concentración por arrendamiento. 20 años: cambio de la estructura agraria. Señal temprana: compras masivas de tierra y conflictos.
- **F. Fuentes.** FAO (Censo Agropecuario Mundial, base de género y tierra), Lowder et al. (2016, 2021), Land Matrix, LandMark, Prindex (ODS 1.4.2), Banco Mundial, catastros nacionales.
- **Variables en la base:** `adultos_derechos_tierra_seguros_pct`, `conflictos_ejatlas_tierra_biomasa_acum_n`, `explotaciones_menores_2ha_pct`, `marco_legal_derechos_tierra_mujeres_1_6`, `propietarias_tierra_agricola_mujeres_pct`, `tamano_medio_explotacion_ha`, `tierra_explotaciones_menores_2ha_pct`, `tierra_transacciones_con_conflicto_acum_n`, `tierra_transacciones_pct_agricola`, `tierra_transacciones_transnacionales_ha_acum`, `es_derechos_indigenas_constitucion`, `registro_propiedad_calidad_administracion_tierras_0_30`, `registro_propiedad_resolucion_disputas_0_8`, `derechos_tierra_documentados_pct`
- **Vacíos de datos:** Gini de la tierra por país: sin serie comparable (sale de censos agropecuarios con años distintos). Land Matrix cubre transacciones de 200 ha o más desde 2000, sobre todo en países de ingreso bajo y medio: no mide la concentración heredada.

### 17. Densidad, supervivencia y relevo generacional en la agricultura familiar y comunitaria
*Tenencia de la tierra y tejido rural* · Escala: explotación y territorio rural

- **A. Conceptualización.** Cantidad de explotaciones familiares, su permanencia entre censos, la edad de quienes las dirigen y la llegada de jóvenes. Representa la continuidad del tejido rural que sostiene la producción diversa y el arraigo.
- **B. Variables y métricas.** De facto: n.º de explotaciones (y su cambio intercensal), jefes < 40 y ≥ 65 años e índice de relevo (Eurostat), empleo agrícola y empleo agrícola de mujeres, productividad e ingreso de los pequeños productores y su brecha con los grandes (ODS 2.3), población rural y despoblamiento (existentes). De iure: leyes de agricultura familiar, registros de agricultores familiares, programas para jóvenes rurales. Fórmula: indice_relevo_generacional = jefes < 40 / jefes ≥ 65; tasa de supervivencia = explotaciones_t / explotaciones_t-10
- **C. Interpretación.** Favorable: Explotaciones estables, índice de relevo cercano o superior a 1, ingreso de pequeños productores en convergencia. Desfavorable: Desaparición de explotaciones, envejecimiento, brecha de ingreso creciente. Referencias y modelos productivos: Sin umbral internacional; se usa la mediana de pares. Década de la Agricultura Familiar de la ONU (2019-2028) como marco. Limitaciones: Eurostat solo cubre Europa; fuera de ella hay que usar censos nacionales. La OIT modela el empleo agrícola en muchos países.
- **D. Gobernanza y política agroalimentaria.** Revela si la política rural sostiene la agricultura familiar. El envejecimiento sin relevo lleva a concentración y pérdida de saberes.
- **E. Evolución.** 5 años: ingreso y migración de jóvenes. 10 años: cambio intercensal. 20 años: estructura agraria futura. Señal temprana: caída del ingreso de pequeños productores.
- **F. Fuentes.** Eurostat (estructura de explotaciones), FAO (ODS 2.3), OIT, Lowder et al., censos nacionales.
- **Variables en la base:** `retraso_crecimiento_rural_pct`, `explotaciones_menores_2ha_pct`, `brecha_ingreso_pequenos_grandes_ratio`, `indice_relevo_generacional`, `jefes_65_mas_pct`, `jefes_menores_40_pct`, `empleo_agricola_mujeres_pct_ocupadas`, `empleo_agricola_pct`, `explotaciones_agropecuarias_n`, `explotaciones_jefe_65_mas_n`, `explotaciones_jefe_menor_40_n`, `explotaciones_total_n`, `ingreso_grandes_productores_ppa`, `ingreso_pequenos_productores_ppa`, `ocupados_agricultura_n`, `productividad_pequenos_productores_ppa`, `cambio_poblacion_rural_10a_pct`, `es_despoblamiento_rural`, `poblacion_rural`, `agua_basica_rural_pct`
- **Vacíos de datos:** Supervivencia y edad de productores fuera de Europa: sin base comparable.

### 18. Grado de asociativismo, cooperativismo y organización de productores agroecológicos
*Tenencia de la tierra y tejido rural* · Escala: organización y territorio

- **A. Conceptualización.** Proporción de productores que participan en cooperativas, asociaciones, redes y movimientos, y su capacidad para comprar, vender, crear conocimiento e incidir en la política. Representa capital social: la escala colectiva que permite a la agricultura familiar competir y transicionar.
- **B. Variables y métricas.** De facto: % de productores asociados, n.º de cooperativas agropecuarias y sus socios, % de la producción comercializada por cooperativas, informalidad del empleo agrícola (proxy inverso), participación de la sociedad civil (existente, V-Dem). De iure: ley de cooperativas, registro y beneficios fiscales para cooperativas, consejos consultivos con representación campesina. Fórmula: % asociados = productores en organizaciones / total de explotaciones (censo)
- **C. Interpretación.** Favorable: Alta asociación, cooperativas con peso en comercialización, organizaciones con voz en la política. Desfavorable: Productores aislados frente a intermediarios concentrados, alta informalidad. Referencias y modelos productivos: Sin umbral internacional. Marco: principios cooperativos de la Alianza Cooperativa Internacional. Limitaciones: La informalidad no mide organización directamente; se usa solo como contexto.
- **D. Gobernanza y política agroalimentaria.** Revela si el Estado reconoce y fortalece a las organizaciones rurales. La organización mejora precios, acceso a crédito y defensa territorial.
- **E. Evolución.** 5 años: creación de redes. 10 años: consolidación de cooperativas. 20 años: poder de mercado colectivo. Señal temprana: nuevas ferias y cooperativas de comercialización.
- **F. Fuentes.** Censos agropecuarios, Alianza Cooperativa Internacional (World Cooperative Monitor), OIT (estadísticas de cooperativas), V-Dem, FAO TAPE (valores humanos y sociales).
- **Variables en la base:** `informalidad_empleo_agricola_pct`, `indice_sociedad_civil_0_1`, `sociedad_civil_participacion_vdem`
- **Vacíos de datos:** Cooperativismo agropecuario por país: sin base habilitada (ica.coop no habilitado).

### 19. Peso de circuitos cortos, ferias francas, mercados locales y venta directa al consumidor
*Comercialización, certificación y circuitos cortos* · Escala: territorio y mercado local

- **A. Conceptualización.** Proporción de la producción que llega al consumidor con uno o ningún intermediario (ferias, venta directa, mercados territoriales, compras públicas locales). Representa el control de los productores sobre el precio y la relación campo-ciudad.
- **B. Variables y métricas.** De facto: % de explotaciones con venta directa (censos; UE), n.º de ferias y mercados de productores, % del gasto alimentario en circuitos cortos. De iure: normativa de ferias, habilitación sanitaria de pequeña escala, compras públicas locales. Fórmula: % explotaciones con venta directa = explotaciones que venden directo / total
- **C. Interpretación.** Favorable: Red densa de ferias y mercados locales, normativa sanitaria proporcional a la escala. Desfavorable: Comercialización concentrada en pocas cadenas, normas que excluyen la producción artesanal. Referencias y modelos productivos: Sin umbral internacional. Marco: Comité de Seguridad Alimentaria Mundial (CSA, 2016) sobre mercados territoriales. Limitaciones: La venta directa informal no se registra.
- **D. Gobernanza y política agroalimentaria.** Revela si las normas sanitarias y comerciales permiten la escala local. Los circuitos cortos retienen valor en el territorio y empleo.
- **E. Evolución.** 5 años: ferias y plataformas digitales. 10 años: peso en el gasto. 20 años: estructura del comercio alimentario. Señal temprana: nuevas ferias municipales.
- **F. Fuentes.** Censos agropecuarios, Eurostat (encuesta de estructura), estudios municipales, CSA, FAO.
- **Variables en la base:** `Logística de cadenas de frío y desempeño logístico (LPI)`
- **Vacíos de datos:** Sin base internacional comparable: el KPI se completa en el análisis de un país.

### 20. Cobertura de certificación orgánica, biodinámica y Sistemas Participativos de Garantía (SPG)
*Comercialización, certificación y circuitos cortos* · Escala: nacional y explotación

- **A. Conceptualización.** Superficie y productores bajo certificación orgánica de tercera parte, biodinámica y SPG. Representa la parte formalmente reconocida de la transición, con mercados diferenciados.
- **B. Variables y métricas.** De facto: % y hectáreas de tierra agrícola orgánica (FAOSTAT con FiBL-IFOAM), productores certificados, SPG y productores en SPG (IFOAM). De iure: ley orgánica nacional, reconocimiento legal de los SPG, equivalencias con mercados de destino. Fórmula: superficie_organica_pct_agricola; contradicción es_organico_alto_y_plaguicidas_altos
- **C. Interpretación.** Favorable: Superficie orgánica creciente orientada también al mercado interno; SPG reconocidos. Desfavorable: Orgánico solo de exportación junto a agricultura convencional intensiva para el consumo interno. Referencias y modelos productivos: Farm to Fork (UE, 2020): 25 % de la tierra agrícola en orgánico para 2030. Mundo: alrededor de 2 % de la tierra agrícola (FiBL-IFOAM, 2023). Australia lidera en superficie por pastizales extensivos certificados: hectáreas no equivalen a transición. Limitaciones: La agroecología no certificada (la mayoría en la agricultura familiar) queda fuera. Los pastizales extensivos inflan la superficie.
- **D. Gobernanza y política agroalimentaria.** Revela si el Estado reconoce garantías participativas o solo la certificación costosa de tercera parte. Afecta el acceso de la agricultura familiar a mercados diferenciados.
- **E. Evolución.** 5 años: crecimiento de superficie y productores. 10 años: consolidación de mercados internos. 20 años: peso en el sistema. Señal temprana: nuevas leyes de SPG.
- **F. Fuentes.** FiBL-IFOAM (The World of Organic Agriculture), FAOSTAT, Eurostat, IFOAM (mapa de SPG), autoridades nacionales de certificación.
- **Variables en la base:** `es_organico_alto_y_plaguicidas_altos`, `superficie_organica_ha`, `superficie_organica_pct_agricola`
- **Vacíos de datos:** SPG por país: IFOAM y FiBL no publican descarga abierta (FiBL exige su base interactiva).

### 21. Trazabilidad territorial desde la parcela y cumplimiento de estándares libres de deforestación
*Comercialización, certificación y circuitos cortos* · Escala: parcela georreferenciada y cadena

- **A. Conceptualización.** Capacidad de demostrar desde qué parcela proviene un producto y que no causó deforestación ni degradación. Representa el acceso a mercados con regulación libre de deforestación y la responsabilidad territorial de las cadenas.
- **B. Variables y métricas.** De facto: deforestación atribuida a ganado, soja, palma, cacao y café (DeDuCE), pérdida arbórea por agricultura permanente, deforestación incorporada en el comercio neto, bosque certificado (ODS 15.2.1). De iure: sistemas nacionales de trazabilidad (registro de parcelas georreferenciadas), moratorias (soja amazónica), compromisos de cadena. Fórmula: deforestacion_commodities_pct_perdida = 100 × pérdida por agricultura permanente / pérdida total
- **C. Interpretación.** Favorable: Trazabilidad georreferenciada operativa y deforestación de commodities en descenso. Desfavorable: Deforestación ligada a exportaciones sin trazabilidad; riesgo de exclusión de mercados. Referencias y modelos productivos: Reglamento de la UE 2023/1115 sobre productos libres de deforestación: fecha de corte 31-12-2020, siete materias primas (ganado, cacao, café, palma, caucho, soja, madera); su aplicación fue postergada (verificar la fecha vigente en cada análisis). Limitaciones: La atribución a commodities es modelada. La certificación forestal no cubre agricultura.
- **D. Gobernanza y política agroalimentaria.** Revela la capacidad del Estado para monitorear su territorio y la de sus cadenas para cumplir normas externas. La exclusión comercial golpea primero a pequeños productores sin registro.
- **E. Evolución.** 5 años: aplicación de la regulación europea. 10 años: reconfiguración de cadenas. 20 años: frontera agrícola estabilizada o no. Señal temprana: desmonte en áreas de nuevo cultivo.
- **F. Fuentes.** Global Forest Watch, Singh y Persson (2026, DeDuCE), Trase, FAO (ODS 15.2.1), sistemas nacionales (PRODES, CAR en Brasil; Ley de Bosques en Argentina).
- **Variables en la base:** `deforestacion_commodities_pct_perdida`, `bosque_certificado_pct`, `deforestacion_cacao_cafe_ha`, `deforestacion_ganado_ha`, `deforestacion_neta_comerciada_ha`, `deforestacion_palma_ha`, `deforestacion_soja_ha`, `perdida_arborea_agricultura_permanente_ha`
- **Vacíos de datos:** Cobertura de trazabilidad georreferenciada por cadena y país: sin base internacional habilitada.

### 22. Cobertura y eficacia de los servicios de extensión rural con enfoque agroecológico
*Extensión, conocimiento y co-innovación* · Escala: nacional y territorio

- **A. Conceptualización.** Alcance de la asistencia técnica pública o asociativa a los productores, y cuánto de ella trabaja con enfoque agroecológico y participativo. Representa la capacidad del Estado de acompañar la transición en el campo.
- **B. Variables y métricas.** Mixto: gasto público en transferencia de conocimiento agrícola y extensión como % del apoyo a servicios generales (OCDE), conocimiento agrícola por ocupado. De facto: extensionistas por cada 1.000 explotaciones, % de productores con asistencia técnica (censos). De iure: programas de extensión con enfoque agroecológico (p. ej. leyes de ATER). Fórmula: conocimiento_agricola_usd_por_ocupado = gasto GSSE en conocimiento / ocupados agrícolas
- **C. Interpretación.** Favorable: Gasto en extensión estable o creciente; alta cobertura de productores familiares; metodologías participativas. Desfavorable: Extensión desmantelada o privatizada en manos de vendedores de insumos. Referencias y modelos productivos: Sin umbral internacional; se compara con pares. Limitaciones: El GSSE de la OCDE cubre 54 países (la UE como bloque). No mide el enfoque agroecológico.
- **D. Gobernanza y política agroalimentaria.** Revela la presencia del Estado en el territorio. Sin extensión, la asistencia la dan los proveedores de insumos.
- **E. Evolución.** 5 años: recortes o expansión de programas. 10 años: cobertura. 20 años: capacidad institucional. Señal temprana: cierre de agencias de extensión.
- **F. Fuentes.** OCDE (Agricultural Policy Monitoring), censos agropecuarios, GFRAS, IFPRI ASTI, institutos nacionales (INTA, Emater).
- **Variables en la base:** `conocimiento_agricola_usd_por_ocupado`, `extension_rural_pct_gsse`, `investigadores_agricolas_por_100k_productores`, `sistema_conocimiento_innovacion_agricola_usd`, `transferencia_conocimiento_agricola_usd`
- **Vacíos de datos:** Extensionistas por productor y cobertura: sin base habilitada.

### 23. Inversión en investigación pública participativa, mejoramiento genético local y ecología aplicada
*Extensión, conocimiento y co-innovación* · Escala: nacional

- **A. Conceptualización.** Recursos públicos dedicados a investigación agropecuaria, y qué parte va a mejoramiento local, ecología aplicada y diseño participativo. Representa la capacidad de generar soluciones propias.
- **B. Variables y métricas.** Mixto: gasto público en generación de conocimiento agrícola (OCDE), índice de orientación agrícola del gasto público (ODS 2.a.1), flujos oficiales recibidos (ODS 2.a.2). De facto: investigadores agrícolas por cada 100.000 ocupados y gasto en I+D agrícola como % del valor agregado agrícola (ASTI). De iure: programas nacionales de mejoramiento participativo. Fórmula: índice de orientación = (gasto agrícola / gasto total) / (VA agrícola / VA total) (FAO)
- **C. Interpretación.** Favorable: Gasto en investigación estable, índice de orientación cercano a 1 o mayor, programas participativos. Desfavorable: Investigación pública en retroceso, dependencia de investigación privada de insumos. Referencias y modelos productivos: ASTI propone como referencia que el gasto en I+D agrícola sea al menos 1 % del valor agregado agrícola (meta de la Unión Africana); se usa solo como referencia regional. Limitaciones: Los gastos no distinguen el enfoque (agroecológico o de insumos). El índice de orientación depende del peso del sector.
- **D. Gobernanza y política agroalimentaria.** Revela si el Estado financia bienes públicos de conocimiento o deja la agenda a la industria.
- **E. Evolución.** 5 años: presupuesto. 10 años: variedades y prácticas liberadas. 20 años: capacidad científica. Señal temprana: recortes en institutos de investigación.
- **F. Fuentes.** OCDE (GSSE), FAO (ODS 2.a), IFPRI ASTI, CGIAR, institutos nacionales.
- **Variables en la base:** `conocimiento_agricola_usd_por_ocupado`, `investigadores_agricolas_por_100k_productores`, `sistema_conocimiento_innovacion_agricola_usd`, `flujos_oficiales_agricultura_usd`, `generacion_conocimiento_agricola_usd`, `indice_orientacion_agricola_gasto`, `investigacion_agricola_gasto_musd_ppa2011`, `investigacion_agricola_gasto_pct_pib_agricola`, `investigadoras_agricolas_pct`, `investigadores_agricolas_doctorado_pct`, `investigadores_agricolas_eti`
- **Vacíos de datos:** ASTI cubre unos 90 países de ingreso bajo y medio y llega a 2021; para los de ingreso alto se usa el gasto en conocimiento e innovación de la OCDE (GSSE). Peso de la investigación participativa y agroecológica dentro del gasto: sin base.

### 24. Integración de saberes ancestrales/locales con ciencia agronómica y tecnologías apropiadas
*Extensión, conocimiento y co-innovación* · Escala: comunidad y territorio

- **A. Conceptualización.** Reconocimiento y uso de los conocimientos de pueblos indígenas y comunidades locales en la investigación, la extensión y la política, con protección frente a la apropiación indebida. Representa el diálogo de saberes que sostiene sistemas adaptados a cada lugar.
- **B. Variables y métricas.** De iure: parte del Protocolo de Nagoya y del TIRFAA, medidas de acceso y participación en los beneficios informadas, derechos indígenas en la constitución (existente), Convenio 169 de la OIT. De facto: sistemas agrícolas reconocidos como SIPAM (FAO), proyectos de co-innovación. Mixto: programas de investigación participativa. Fórmula: índice iure = suma de adhesiones y medidas (0-4); de facto: SIPAM por país
- **C. Interpretación.** Favorable: Marco que reconoce y protege saberes; proyectos de co-innovación con comunidades. Desfavorable: Saberes invisibilizados o apropiados sin consentimiento. Referencias y modelos productivos: Sin umbral. Marco: Protocolo de Nagoya (2010), UNDROP (2018), Convenio 169 de la OIT. Limitaciones: Las adhesiones a tratados no prueban práctica. La co-innovación no tiene registro internacional.
- **D. Gobernanza y política agroalimentaria.** Revela el grado de reconocimiento de pueblos indígenas y campesinos como actores de la política agroalimentaria.
- **E. Evolución.** 5 años: protocolos comunitarios. 10 años: programas de co-innovación. 20 años: pérdida o transmisión de saberes. Señal temprana: abandono de prácticas tradicionales.
- **F. Fuentes.** CDB (Nagoya, Centro de Intercambio ABS), TIRFAA, FAO (SIPAM), OIT, IPBES (valores de la naturaleza).
- **Variables en la base:** `es_parte_tirfaa`, `es_derechos_indigenas_constitucion`, `es_parte_protocolo_nagoya`, `medidas_acceso_beneficios_abs_n`
- **Vacíos de datos:** SIPAM y proyectos de co-innovación por país: sin base habilitada.

### 25. Balance energético neto (energía alimentaria producida vs. energía fósil invertida / EROI)
*Resiliencia climática y balance energético* · Escala: explotación, cadena y nacional

- **A. Conceptualización.** Relación entre la energía contenida en los alimentos producidos y la energía fósil invertida (combustibles, electricidad, fertilizantes, plaguicidas, maquinaria). Representa la dependencia energética del sistema y su vulnerabilidad a crisis de combustibles.
- **B. Variables y métricas.** De facto: consumo directo de energía en finca (OCDE), % del consumo final en agro, silvicultura y pesca, energía directa por ha. Compuesto: EROI = energía alimentaria producida / energía fósil directa + indirecta. De iure: metas de eficiencia energética en el agro. Fórmula: EROI = Σ (producción × kcal) / (energía directa + energía incorporada en N, P, K, plaguicidas); energia_directa_gj_por_ha = tep × 41,868 / ha
- **C. Interpretación.** Favorable: EROI mayor que 1 en la finca, consumo directo por ha bajo, energías renovables en finca. Desfavorable: Alta energía fósil por unidad de alimento; dependencia de N sintético (gas natural). Referencias y modelos productivos: Heller y Keoleian (2000) estimaron unas 7 unidades de energía fósil por unidad de energía alimentaria consumida en el sistema alimentario de EE. UU. (de la finca al plato). No hay umbral internacional; se compara entre modelos productivos. Limitaciones: El cálculo completo requiere producción en kcal y energía incorporada en insumos (no hay serie internacional armada). La energía directa no incluye la de los fertilizantes.
- **D. Gobernanza y política agroalimentaria.** Revela la exposición del sistema a crisis de combustibles y fertilizantes (2022).
- **E. Evolución.** 5 años: precios de energía. 10 años: electrificación y renovables en finca. 20 años: transición energética del agro. Señal temprana: aumento de la energía por hectárea.
- **F. Fuentes.** OCDE (energía agrícola), ONU (estadísticas de energía), FAOSTAT (uso de energía en el agro, al habilitarlo), estudios de balance energético.
- **Variables en la base:** `energia_directa_gj_por_ha`, `energia_agricola_derivados_petroleo_pct`, `energia_agricola_gj_ha_cultivo`, `energia_agricola_tj`, `energia_alimentaria_produccion_tj`, `energia_directa_finca_tep`, `energia_final_agro_silvicultura_pesca_pct`, `eroi_energia_directa`
- **Vacíos de datos:** Energía indirecta (fertilizantes, plaguicidas, maquinaria) por país: sin serie; el EROI calculado solo usa la energía directa y sobreestima el rendimiento energético.

### 26. Emisiones de gases de efecto invernadero (GEI) del sector y capacidad neta de captura de carbono
*Resiliencia climática y balance energético* · Escala: nacional (inventario) y explotación

- **A. Conceptualización.** Emisiones de metano y óxido nitroso de la agricultura, CO₂ por cambio de uso del suelo y captura en suelos y biomasa. Representa la contribución del sistema agroalimentario al cambio climático y su potencial de mitigación.
- **B. Variables y métricas.** De facto: CH₄ y N₂O agrícolas (Climate Watch), CO₂ por cambio de uso del suelo (Global Carbon Budget), CO₂ neto de tierras de cultivo y pastizales (OCDE), emisiones del sistema alimentario como % del total (Crippa), emisiones por ha. De iure: metas agrícolas en la NDC, Compromiso Mundial sobre el Metano. Fórmula: emisiones_ch4_n2o_agricolas_t_co2e_ha; captura_neta_suelos_agricolas_t_co2e
- **C. Interpretación.** Favorable: Emisiones por hectárea y por unidad de alimento en descenso; captura neta en suelos. Desfavorable: Emisiones crecientes por deforestación y ganadería intensiva. Referencias y modelos productivos: IPCC AR6 (GT III): agricultura, silvicultura y otros usos del suelo, 13-21 % de las emisiones antropógenas (2010-2019). Crippa et al. (2021): el sistema alimentario, 34 % de las emisiones mundiales en 2015. Limitaciones: Los inventarios usan factores por defecto. Las emisiones por ha favorecen la extensificación y las emisiones por unidad de producto la intensificación: se muestran ambas.
- **D. Gobernanza y política agroalimentaria.** Revela el compromiso climático del sector. La deforestación es el componente más sensible políticamente.
- **E. Evolución.** 5 años: cambios de la deforestación. 10 años: cambio de la matriz ganadera. 20 años: trayectoria de cero neto. Señal temprana: aumento del desmonte.
- **F. Fuentes.** CMNUCC (inventarios), Climate Watch, Global Carbon Budget, FAOSTAT (emisiones), EDGAR-FOOD, OCDE.
- **Variables en la base:** `captura_neta_suelos_agricolas_t_co2e`, `co2_pastizales_lulucf_t`, `co2_tierras_cultivo_lulucf_t`, `emisiones_ch4_n2o_agricolas_t_co2e_ha`, `co2_cambio_uso_suelo_t`, `emisiones_sistema_alimentario_pct_total`, `intensidad_emisiones_carne_vacuna_kg_co2e_kg`, `intensidad_emisiones_cereales_kg_co2e_kg`, `intensidad_emisiones_leche_vacuna_kg_co2e_kg`, `metano_agricola_t_co2e`, `oxido_nitroso_agricola_t_co2e`, `emisiones_gei_total_mtco2e`
- **Vacíos de datos:** Captura de carbono en suelos agrícolas medida (no modelada): sin serie internacional.

### 27. Resiliencia física de los predios ante sequías, inundaciones, heladas y plagas emergentes
*Resiliencia climática y balance energético* · Escala: predio, cuenca y nacional

- **A. Conceptualización.** Capacidad de los sistemas productivos de resistir, recuperarse y adaptarse a eventos extremos y plagas. Representa la estabilidad del abastecimiento y del ingreso rural.
- **B. Variables y métricas.** De facto: volatilidad del rendimiento de cereales (10 años), anomalías de precios de alimentos (ODS 2.c.1), personas afectadas por desastres y desplazados (existentes), vulnerabilidad y preparación ND-GAIN (existentes), tierra irrigada. Mixto: gasto en inspección y control de plagas (OCDE). De iure: seguros agrícolas, sistemas de alerta temprana. Fórmula: volatilidad = desvío estándar (Δ ln rendimiento) × 100 en 10 años
- **C. Interpretación.** Favorable: Rendimientos estables, recuperación rápida, diversificación y reservas. Desfavorable: Caídas abruptas por sequía o inundación, plagas emergentes sin vigilancia. Referencias y modelos productivos: Sin umbral internacional; se compara con pares de la misma ecorregión y régimen hídrico. Limitaciones: La volatilidad de cereales no refleja otros cultivos. La irrigación aumenta la estabilidad pero puede agotar acuíferos (KPI 10-11).
- **D. Gobernanza y política agroalimentaria.** Revela la capacidad de gestión del riesgo agropecuario. Las pérdidas recurrentes empobrecen y expulsan a la agricultura familiar.
- **E. Evolución.** 5 años: eventos extremos (El Niño, La Niña). 10 años: adaptación. 20 años: cambio de la geografía productiva. Señal temprana: aumento de la volatilidad.
- **F. Fuentes.** FAOSTAT, FAO (ODS 2.c.1), EM-DAT, ND-GAIN, OCDE, sistemas nacionales de emergencia agropecuaria.
- **Variables en la base:** `inspeccion_plagas_enfermedades_usd`, `tierra_agricola_irrigada_pct`, `rendimiento_cereales_t_ha`, `volatilidad_rendimiento_cereales_10a_pct`, `anomalias_precios_alimentos_ifpa`, `Pérdidas por desastres en 16 ciudades latinoamericanas y exposición GHSL de centros urbanos`, `nuevos_desplazamientos_desastres`, `muertes_desastres_climaticos`, `personas_afectadas_desastres_climaticos`, `nd_gain_preparacion`, `nd_gain_vulnerabilidad`, `dias_indice_calor_mayor_35`
- **Vacíos de datos:** Pérdidas agrícolas por desastre por país (FAO, ODS 1.5.2 agrícola): sin serie habilitada.

### 28. Ordenamiento territorial rural, protección de bosques nativos y zonas de amortiguamiento
*Gobernanza agroecológica y ordenamiento territorial* · Escala: territorio y cuenca

- **A. Conceptualización.** Existencia y cumplimiento de planes que definen dónde se puede producir, conservar o restaurar, y estado de los bosques y áreas protegidas. Representa la capacidad de contener la frontera agrícola.
- **B. Variables y métricas.** De facto: bosque como % de la superficie, cambio neto, deforestación anual, pérdida de cobertura arbórea, bosque plantado frente a natural, índice de Lista Roja. De iure: áreas protegidas terrestres, áreas clave de biodiversidad protegidas, bosque en áreas protegidas, GIRH, leyes de ordenamiento de bosques nativos (p. ej. Ley 26.331 en Argentina). Fórmula: brecha iure-facto = % protegido creciente con deforestación sostenida
- **C. Interpretación.** Favorable: Áreas protegidas efectivas, deforestación en descenso, zonas de amortiguamiento respetadas. Desfavorable: Parques de papel, deforestación dentro de áreas protegidas, ordenamientos desactualizados. Referencias y modelos productivos: Marco Mundial Kunming-Montreal (2022), meta 3: conservar el 30 % de la tierra para 2030; meta 2: restaurar el 30 % de los ecosistemas degradados. Limitaciones: La superficie protegida es designación, no efectividad. Los bosques plantados suman superficie forestal sin biodiversidad equivalente.
- **D. Gobernanza y política agroalimentaria.** Revela la capacidad de fiscalizar el territorio. La deforestación ilegal está asociada a conflictos y violencia (KPI 30).
- **E. Evolución.** 5 años: tasa de desmonte. 10 años: consolidación del ordenamiento. 20 años: frontera estabilizada. Señal temprana: aumento de incendios en áreas protegidas.
- **F. Fuentes.** FAO (FRA), Global Forest Watch, PNUMA-WCMC (WDPA), UICN, sistemas nacionales de monitoreo.
- **Variables en la base:** `tierra_agricola_ha`, `indice_lista_roja`, `pasturas_naturales_pct_permanentes`, `gestion_integrada_recursos_hidricos_0_100`, `tierra_transacciones_pct_agricola`, `deforestacion_commodities_pct_perdida`, `perdida_arborea_agricultura_permanente_ha`, `co2_cambio_uso_suelo_t`, `bosque_plantado_pct`, `areas_protegidas_terrestres_pct`, `bosque_cambio_neto_anual_pct`, `bosque_en_areas_protegidas_pct`, `bosque_pct_superficie`, `bosque_plantado_ha`, `bosque_regeneracion_natural_ha`, `bosque_regeneracion_natural_pct`, `deforestacion_anual_ha`, `kba_terrestres_protegidas_pct`, `perdida_cobertura_arborea_ha`, `tierra_agricola_pct_superficie`, `calidad_regulatoria`
- **Vacíos de datos:** Planes de ordenamiento rural y su cumplimiento: sin base internacional.

### 29. Compras públicas sostenibles (escuelas, hospitales) y marcos regulatorios de fomento agroecológico
*Gobernanza agroecológica y ordenamiento territorial* · Escala: nacional y municipal

- **A. Conceptualización.** Uso del poder de compra del Estado (alimentación escolar, hospitales, comedores) para comprar a la agricultura familiar y agroecológica, y existencia de leyes y programas de fomento. Representa el compromiso del Estado más allá del discurso.
- **B. Variables y métricas.** De iure: políticas agroambientales vigentes y su intensidad (Wuepper et al.), ley nacional de agroecología, programas de compras públicas a la agricultura familiar (p. ej. PNAE en Brasil exige al menos 30 % del presupuesto federal de alimentación escolar en compras a la agricultura familiar). Mixto: composición del apoyo (servicios generales, pagos con criterios no productivos, condicionalidad ambiental, % PSE) y orientación agrícola del gasto. De facto: ODS 2.4.1. Fórmula: % compras públicas locales = compras a agricultura familiar / presupuesto de alimentación pública
- **C. Interpretación.** Favorable: Leyes de agroecología con presupuesto, compras públicas con cuotas y apoyo condicionado a prácticas. Desfavorable: Apoyo concentrado en precios e insumos, compras públicas a grandes proveedores. Referencias y modelos productivos: Referencia nacional: Brasil, Ley 11.947/2009 (PNAE), mínimo 30 % a la agricultura familiar. Sin umbral internacional. Limitaciones: El conteo de políticas no mide aplicación. El PSE se interpreta por su composición.
- **D. Gobernanza y política agroalimentaria.** Revela si el Estado usa su presupuesto para crear mercados agroecológicos.
- **E. Evolución.** 5 años: nuevas leyes y programas. 10 años: escala de las compras. 20 años: cambio estructural de la demanda. Señal temprana: ordenanzas municipales de alimentación escolar.
- **F. Fuentes.** OCDE (PSE, GSSE), FAOLEX, Wuepper et al. (2024), FAO (ODS 2.4.1), programas nacionales.
- **Variables en la base:** `agricultura_sostenible_2_4_1_puntaje_1_5`, `apoyo_basado_uso_insumos_pct_pse`, `indice_orientacion_agricola_gasto`, `calidad_regulatoria`, `apoyo_con_restricciones_insumos_pct_pse`, `apoyo_criterios_no_productivos_pct_pse`, `apoyo_productores_pct_ingresos_brutos`, `politicas_agroambientales_intensidad`, `politicas_agroambientales_n`, `servicios_generales_pct_apoyo_total`, `efectividad_gobierno`
- **Vacíos de datos:** Compras públicas a la agricultura familiar por país: sin base internacional.

### 30. Conflictividad socioambiental rural y protección efectiva de defensores ambientales y bienes comunes
*Gobernanza agroecológica y ordenamiento territorial* · Escala: territorio y nacional

- **A. Conceptualización.** Frecuencia e intensidad de los conflictos por tierra, agua, bosques y contaminación, y protección real de quienes defienden el ambiente y los territorios. Representa la licencia social del modelo y la estabilidad rural.
- **B. Variables y métricas.** De facto: conflictos registrados en el Atlas de Justicia Ambiental (EJAtlas), asesinatos de defensores (Global Witness), conflictos no estatales y desplazados (existentes, UCDP e IDMC), homicidios y asesinatos políticos (existentes, UNODC y V-Dem). De iure: adhesión al Acuerdo de Escazú (art. 9 sobre defensores), derechos indígenas en la constitución (existente), mecanismos nacionales de protección. Fórmula: tasa de defensores asesinados por millón de habitantes rurales; conflictos activos por millón de ha
- **C. Interpretación.** Favorable: Pocos conflictos, resolución institucional, defensores protegidos. Desfavorable: Conflictos crecientes, violencia contra defensores, impunidad. Referencias y modelos productivos: Global Witness (2024): 196 personas defensoras de la tierra y el ambiente asesinadas en 2023 y más de 2.100 desde 2012, la mayoría en América Latina. Limitaciones: El registro depende de organizaciones civiles: hay subregistro en países cerrados.
- **D. Gobernanza y política agroalimentaria.** Revela el Estado de derecho en el territorio rural y la capacidad de proteger bienes comunes.
- **E. Evolución.** 5 años: nuevos proyectos extractivos. 10 años: escalada o resolución. 20 años: estabilidad territorial. Señal temprana: criminalización de protestas.
- **F. Fuentes.** EJAtlas, Global Witness, UCDP, IDMC, V-Dem, CEPAL (Acuerdo de Escazú).
- **Variables en la base:** `conflictos_ejatlas_agua_acum_n`, `conflictos_ejatlas_tierra_biomasa_acum_n`, `tierra_transacciones_con_conflicto_acum_n`, `es_derechos_indigenas_constitucion`, `registro_propiedad_resolucion_disputas_0_8`, `indice_sociedad_civil_0_1`, `conflictos_ejatlas_con_asesinatos_acum_n`, `conflictos_ejatlas_con_criminalizacion_acum_n`, `conflictos_ejatlas_rurales_acum_n`, `defensores_asesinados_desde_2012_n`, `desplazados_internos_conflicto`, `n_conflictos_no_estatales`, `ausencia_asesinatos_politicos_vdem`, `indice_integridad_fisica_vdem_0_1`, `homicidios_intencionales_x100k`
- **Vacíos de datos:** Global Witness publica el total por país desde 2012, no la serie anual por país. EJAtlas es una base de casos documentados: un país con más investigadores u organizaciones registra más conflictos.
