# Matriz maestra de 30 KPI industriales, manufactureros y de transformación física de valor

Proyecto *Country Industrial, Manufacturing & Productive Intelligence*. Archivo generado por `industria_manufactura/extraer_industria.py` desde `matriz_industria.py` (no editar a mano).

- 30 KPI en 10 dimensiones; 95 variables nuevas descargadas, 39 calculadas con ellas (incluye los agregados de Comtrade), 23 que el proyecto ya tenía, 7 conceptos de otros pasos y 4 banderas de la vista del master.
- Plano de las variables nuevas: 4 de iure, 124 de facto, 6 mixtas.
- Detalle por variable (código, plano, tipo, escala, clasificación CIIU/SA, países con dato, primer y último año, cuartiles mundiales): `variables_kpi.csv` y la hoja *Variables* de `matriz_maestra_30_kpi.xlsx`.
- Cómo se actualiza: `python industria_manufactura/extraer_industria.py` (desde `etl/`) baja los datos a `datos/pais_ind_*_anual.csv` (clave iso3 + anio) y reescribe esta matriz; después `paso3_dimensiones_nuevas.py` los suma al panel y `modelo_unificado/construir_master.py` a la base (tablas `hecho_pais_ind_*`, vista `v_pais_industria`). La rutina mensual lo hace sola.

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

## Resumen de la matriz

| KPI | Dimensión | Indicador | Variables (nuevas) | iure/facto/mixto | Temporalidad |
|---|---|---|---|---|---|
| 1 | Complejidad y estructura de la matriz industrial | Diversificación manufacturera y complejidad tecnológica de la canasta industrial | 13 (11) | 0/11/0 | estructural |
| 2 | Complejidad y estructura de la matriz industrial | Grado de transformación física y agregación de valor sobre materias primas en origen | 11 (10) | 0/10/0 | estructural |
| 3 | Complejidad y estructura de la matriz industrial | Peso relativo de la manufactura de media y alta tecnología en la estructura industrial | 8 (7) | 0/7/0 | estructural |
| 4 | Cadenas de valor y desarrollo de proveedores | Densidad y articulación de eslabonamientos productivos locales (upstream y downstream) | 4 (3) | 0/3/0 | estructural |
| 5 | Cadenas de valor y desarrollo de proveedores | Profundidad del entramado de proveedores locales de piezas, partes y subconjuntos | 4 (4) | 0/4/0 | adelantado |
| 6 | Cadenas de valor y desarrollo de proveedores | Grado de integración en cadenas regionales y globales de valor (CGV) | 7 (5) | 0/5/0 | rezagado |
| 7 | Autonomía de insumos y soberanía tecnológica | Dependencia de importaciones de bienes de capital, maquinaria y equipos críticos | 7 (7) | 0/7/0 | adelantado |
| 8 | Autonomía de insumos y soberanía tecnológica | Autonomía y diversificación en insumos intermedios estratégicos (semiconductores, químicos, metales especiales) | 15 (14) | 1/13/0 | adelantado |
| 9 | Autonomía de insumos y soberanía tecnológica | Soberanía de propiedad intelectual, patentes industriales y licencias tecnológicas | 14 (9) | 0/9/0 | adelantado |
| 10 | Capacidad instalada, parques y equipamiento | Utilización de capacidad instalada, antigüedad del parque de maquinarias y tasa de reposición | 3 (2) | 0/2/0 | adelantado |
| 11 | Capacidad instalada, parques y equipamiento | Densidad de automatización industrial, robótica e implantación de sistemas SCADA/MES | 3 (3) | 0/3/0 | adelantado |
| 12 | Capacidad instalada, parques y equipamiento | Calidad, dotación energética y distribución territorial de parques industriales y polos tecnológicos | 10 (3) | 0/3/0 | rezagado |
| 13 | Eficiencia energética, hídrica y descarbonización | Intensidad energética por unidad física producida y eficiencia de procesos térmicos/eléctricos | 6 (5) | 0/5/0 | rezagado |
| 14 | Eficiencia energética, hídrica y descarbonización | Participación de energías renovables, cogeneración y electrificación en la matriz industrial | 10 (7) | 0/7/0 | adelantado |
| 15 | Eficiencia energética, hídrica y descarbonización | Huella de carbono de la manufactura y preparación ante ajustes ambientales en frontera (CBAM) | 14 (11) | 1/9/1 | adelantado |
| 16 | Innovación, I+D aplicada y extensión industrial | Vinculación efectiva entre universidades, institutos tecnológicos y plantas industriales | 7 (6) | 0/6/0 | adelantado |
| 17 | Innovación, I+D aplicada y extensión industrial | Inversión física y equipos de I+D aplicada dentro de las propias empresas manufactureras | 8 (7) | 0/7/0 | adelantado |
| 18 | Innovación, I+D aplicada y extensión industrial | Cobertura y eficacia de los programas de extensión tecnológica, diagnóstico y modernización pyme | 5 (5) | 0/1/4 | adelantado |
| 19 | Infraestructura de calidad y estándares | Rigor y cobertura de normas técnicas, metrología legal/industrial y laboratorios de ensayo acreditados | 1 (0) | 0/0/0 | estructural |
| 20 | Infraestructura de calidad y estándares | Adopción de certificaciones de gestión y calidad de planta (ISO, IATF, AS, GMP) | 1 (0) | 0/0/0 | rezagado |
| 21 | Infraestructura de calidad y estándares | Trazabilidad industrial física y digital (pasaporte digital de producto, serialización) | 0 (0) | 0/0/0 | adelantado |
| 22 | Economía circular y gestión ambiental de planta | Tasa de reutilización, remanufactura y valorización de scrap/residuos industriales | 6 (5) | 0/5/0 | rezagado |
| 23 | Economía circular y gestión ambiental de planta | Gestión y tratamiento de efluentes líquidos, emisiones atmosféricas y pasivos industriales | 2 (1) | 0/1/0 | rezagado |
| 24 | Economía circular y gestión ambiental de planta | Adopción de ecodiseño, modularidad, durabilidad y reparabilidad en bienes manufacturados | 4 (3) | 0/3/0 | adelantado |
| 25 | Tejido empresarial y capital humano técnico | Densidad, supervivencia y escala del entramado pyme manufacturero y empresas gacela | 14 (14) | 0/14/0 | adelantado |
| 26 | Tejido empresarial y capital humano técnico | Disponibilidad y calidad de técnicos industriales, ingenieros y formación dual/en planta | 11 (9) | 0/9/0 | adelantado |
| 27 | Tejido empresarial y capital humano técnico | Productividad física por hora trabajada y tasas de seguridad e higiene industrial (siniestralidad) | 9 (7) | 0/7/0 | rezagado |
| 28 | Gobernanza industrial, ordenamiento y resiliencia | Ordenamiento territorial industrial y compatibilidad con áreas urbanas y logísticas | 2 (0) | 0/0/0 | estructural |
| 29 | Gobernanza industrial, ordenamiento y resiliencia | Estabilidad y coherencia de la política industrial, compras públicas tecnológicas e incentivos sectoriales | 5 (4) | 2/0/2 | adelantado |
| 30 | Gobernanza industrial, ordenamiento y resiliencia | Resiliencia manufacturera ante cortes energéticos, disrupciones de insumos y shocks geopolíticos | 20 (10) | 1/9/0 | adelantado |

## Fichas por KPI

### 1. Diversificación manufacturera y complejidad tecnológica de la canasta industrial
*Complejidad y estructura de la matriz industrial* · Escala y clasificación: nacional; ramas CIIU C10-C33 y productos SA a 4-6 dígitos

- **A. Conceptualización.** Cantidad, variedad y sofisticación de las capacidades productivas que un país demuestra al fabricar y exportar bienes: cuántas ramas manufactureras tienen peso, qué tan concentrado está el valor agregado industrial y qué tan 'raros' y exigentes en conocimiento son los productos que logra vender con ventaja. Representa el acervo de saberes técnicos, proveedores y organizaciones acumulado en el tejido fabril (enfoque de complejidad económica de Hidalgo y Hausmann). Permite entender si la matriz manufacturera es una plataforma diversificada capaz de saltar a productos cercanos o un enclave mono-rama vulnerable a un solo precio o cliente.
- **B. Variables y métricas.** De facto: ranking del Índice de Complejidad Económica (OEC); exportaciones de manufacturas, de tecnología media-alta y de bienes TIC sobre el total; Theil de diversificación de exportaciones (FMI, ya en el proyecto); concentración del VAM entre ramas (Herfindahl-Hirschman sobre 5 ramas ONUDI); cobertura exportaciones/importaciones de bienes de capital. De iure: no aplica (es resultado). Simples: participaciones. Compuestos: ECI (método de reflexiones sobre la matriz país-producto con ventaja comparativa revelada ≥ 1), HHI. Unidades: puesto, %, índice 0-10.000. Fórmula: HHI_ramas = Σ (100 × s_i / Σ s)^2 sobre las 5 ramas del VAM; ECI = segundo vector propio de la matriz M̃ = D⁻¹ M U⁻¹ Mᵀ (diversidad × ubicuidad); ventana: último dato y promedio de 3 años para suavizar precios
- **C. Interpretación.** Favorable: Muchas ramas con peso, HHI bajo, puesto alto en complejidad, exportaciones manufactureras diversificadas y con participación creciente de productos de tecnología media-alta. Desfavorable: Una o dos ramas concentran el VAM (alimentos o refinación), complejidad en caída, canasta exportadora dominada por pocos productos de baja sofisticación. Referencias y modelos industriales: HHI de 5 ramas: 2.000 = cinco ramas iguales (mínimo posible) y 10.000 = una sola rama; no hay umbral internacional; se usan los cuartiles mundiales del año (variables_kpi.csv). Modelos: manufactura avanzada asiática y europea (Japón, Corea, Alemania, Suiza: ECI alto, canasta amplia en maquinaria, química y electrónica); industria de proceso sobre recursos naturales (Chile, Australia, Noruega: ECI medio-bajo con alta productividad en pocas ramas); maquila de ensamblaje (exportaciones de alta tecnología sin capacidades locales: ver KPI 4 y 6). Limitaciones: El ECI usa solo exportaciones de bienes: ignora lo que se fabrica para el mercado interno y los servicios; el ranking OEC disponible se cortó en 2016. Las 5 ramas ONUDI son muy agregadas. La re-exportación (Singapur, Países Bajos, Hong Kong) infla la diversificación. Promedio nacional que oculta enclaves.
- **D. Gobernanza y política industrial.** Revela si la política industrial logró sembrar capacidades nuevas (diversificación hacia productos 'cercanos' en el espacio de productos) o solo administró las ventajas naturales. Una matriz compleja sostiene empleo calificado, arraigo tecnológico y desarrollo regional; una concentrada expone al país a desindustrialización súbita ante un shock de precios o de un cliente, con efectos sociales localizados.
- **E. Evolución.** 5 años: cambios por precios de materias primas. 10 años: entrada o salida de ramas. 20 años: trayectorias de complejidad (Asia oriental ascendente; América Latina y África mayormente estancadas). Señal temprana: caída del número de productos con ventaja revelada y aumento del HHI.
- **F. Fuentes.** OEC/MIT y Atlas de Complejidad Económica (Harvard Growth Lab); ONUDI (CIP, INDSTAT, MVA); UN Comtrade; Banco Mundial WDI; FMI (diversificación); censos industriales nacionales.
- **Variables en la base:** `concentracion_ramas_vam_hhi`, `complejidad_economica_ranking_oec`, `exportaciones_bienes_tic_pct`, `exportaciones_manufacturas_pct_mercancias`, `exportaciones_tec_media_alta_pct_manuf`, `diversificacion_exportaciones_theil`, `va_alimentos_bebidas_tabaco_pct_vam`, `va_maquinaria_transporte_pct_vam`, `va_otras_manufacturas_pct_vam`, `va_quimica_pct_vam`, `va_textil_confeccion_pct_vam`, `exportaciones_alta_tecnologia_pct_manuf`, `cobertura_bienes_capital_x_m`
- **Vacíos de datos:** ECI actualizado (Atlas de Harvard, dataverse.harvard.edu) y ONUDI INDSTAT a 2-4 dígitos (stat.unido.org) no son accesibles desde este entorno; el ranking OEC de OWID termina en 2016.

### 2. Grado de transformación física y agregación de valor sobre materias primas en origen
*Complejidad y estructura de la matriz industrial* · Escala y clasificación: nacional; manufactura (CIIU C) frente a primarios (CUCI 0-4 y 68)

- **A. Conceptualización.** Proporción del valor de lo que el país extrae o cosecha que se transforma físicamente dentro de sus fronteras antes de venderse (de mineral a metal, de grano a alimento elaborado, de crudo a petroquímica). Representa la profundidad de las cadenas de procesamiento y la capacidad de capturar renta industrial en lugar de exportar la materia prima en bruto.
- **B. Variables y métricas.** De facto: VAM por habitante (ODS 9.2.1); empleo manufacturero (ODS 9.2.2); peso de exportaciones primarias (alimentos, materias primas agrícolas, combustibles, minerales y metales) frente a manufacturas; valor agregado sobre producción de la manufactura (TiVA); peso de alimentos y bebidas en el VAM (agroindustria). De iure: impuestos o prohibiciones a la exportación de materia prima sin procesar (restricciones a materias primas críticas, KPI 8). Simples: participaciones. Compuesto: índice de transformación = exportaciones manufactureras / (manufactureras + primarias). Fórmula: vam_per_capita = VAM constante 2015 / población; exportaciones_primarias = Σ CUCI 0,1,2,3,4,68; valor_agregado_sobre_produccion = VA / VBP de la sección C
- **C. Interpretación.** Favorable: VAM por habitante creciente, exportaciones primarias en baja relativa, ratio VA/VBP estable o en alza y cadenas de procesamiento locales en los recursos dominantes. Desfavorable: Exportación de materias primas en bruto con importación del mismo bien procesado; ratio VA/VBP en caída (más armado de insumos importados). Referencias y modelos industriales: ODS 9.2: duplicar para 2030 la participación de la industria en el empleo y el producto en los países menos adelantados (meta de la ONU). Fuera de eso no hay umbral: se usan cuartiles del año. Modelos: procesamiento de recursos (Malasia en aceite de palma, Indonesia con la prohibición de exportar níquel en bruto desde 2020, Finlandia en forestal); exportador primario puro; maquila (alto VAM exportado con bajo VA/VBP). Limitaciones: El VAM está en dólares y mezcla precio y cantidad; un auge de precios del producto procesado parece 'más transformación'. Las prohibiciones de exportar en bruto pueden subir el VAM a costa de eficiencia. TiVA cubre 76 economías.
- **D. Gobernanza y política industrial.** Mide si el Estado logró anclar el procesamiento cerca del recurso (energía, logística, normas) sin destruir competitividad. Define el empleo industrial regional en provincias mineras o agrícolas y la vulnerabilidad a precios internacionales de commodities.
- **E. Evolución.** 5 años: ciclo de precios. 10 años: inversiones en plantas de procesamiento (litio, cobre refinado, biocombustibles). 20 años: reprimarización de América Latina desde 2003 frente a la industrialización asiática. Señal temprana: caída de VA/VBP y del empleo manufacturero.
- **F. Fuentes.** ONUDI (MVA, ODS 9.2.1), OIT (ODS 9.2.2), Banco Mundial WDI, OCDE TiVA, UN Comtrade, estadísticas mineras y agroindustriales nacionales.
- **Variables en la base:** `exportaciones_primarias_pct_mercancias`, `empleo_manufacturero_pct_ods922`, `exportaciones_alimentos_pct_mercancias`, `exportaciones_combustibles_pct_mercancias`, `exportaciones_materias_primas_agricolas_pct`, `exportaciones_minerales_metales_pct_mercancias`, `valor_agregado_manufactura_usd2015`, `valor_agregado_sobre_produccion_manuf_pct`, `vam_per_capita_usd2015`, `manufactura_pct_pib`, `va_alimentos_bebidas_tabaco_pct_vam`
- **Vacíos de datos:** Volúmenes físicos (toneladas procesadas vs exportadas en bruto por mineral o grano) requieren UN Comtrade con cantidades a 6 dígitos y estadísticas sectoriales; no se arman a escala mundial.

### 3. Peso relativo de la manufactura de media y alta tecnología en la estructura industrial
*Complejidad y estructura de la matriz industrial* · Escala y clasificación: nacional; CIIU C20, C21, C26-C30 (sin C301) según la clasificación ONUDI/OCDE

- **A. Conceptualización.** Participación de las ramas intensivas en I+D y en ingeniería (química, farmacéutica, maquinaria, equipo eléctrico, electrónica, automotriz, aeroespacial) en el valor agregado manufacturero. Representa el contenido tecnológico de lo que se produce, no solo de lo que se exporta.
- **B. Variables y métricas.** De facto: VA de tecnología media-alta sobre VAM (ODS 9.b.1); composición del VAM por ramas (maquinaria y transporte, química, alimentos, textil, otras); exportaciones de tecnología media-alta y de alta tecnología sobre manufactureras. Simple: participación. Compuesto: índice de intensidad tecnológica (ONUDI CIP combina VA y exportaciones de media-alta). Fórmula: va_tec_media_alta = VA(C20,C21,C26-C30 sin C301) / VAM × 100
- **C. Interpretación.** Favorable: Participación alta y creciente en el VA y no solo en exportaciones; coherencia entre lo que se produce y lo que se exporta. Desfavorable: Participación baja o en caída; exportaciones de alta tecnología muy superiores al peso de esas ramas en el VA (señal de ensamblaje). Referencias y modelos industriales: Sin umbral normativo. Modelos: Alemania, Japón, Corea, Suiza (mayoría del VAM en media-alta); economías de procesamiento (alimentos y metales básicos dominan); maquila (México, Vietnam: alto en exportaciones, menor en VA local). Limitaciones: La clasificación es por rama, no por proceso: un ensamblador de autos cuenta como 'media-alta' aunque haga tareas simples, y una planta de alimentos muy automatizada como 'baja'. Las series ONUDI se revisan con cada base.
- **D. Gobernanza y política industrial.** Indica si la política industrial empujó el escalamiento hacia ramas con mayor derrame tecnológico y empleo calificado. Su retroceso es una de las primeras señales de desindustrialización prematura.
- **E. Evolución.** 5 años: crisis de semiconductores 2021-2022 y transición al vehículo eléctrico. 10 años: electrónica y baterías en Asia, química verde. 20 años: China pasa de textil a electrónica y maquinaria. Señal temprana: caída del peso de maquinaria y transporte.
- **F. Fuentes.** ONUDI (CIP, ODS 9.b.1), OCDE (STAN, clasificación por intensidad de I+D), Banco Mundial WDI, censos y encuestas industriales anuales.
- **Variables en la base:** `exportaciones_tec_media_alta_pct_manuf`, `va_alimentos_bebidas_tabaco_pct_vam`, `va_maquinaria_transporte_pct_vam`, `va_otras_manufacturas_pct_vam`, `va_quimica_pct_vam`, `va_tec_media_alta_pct_vam`, `va_textil_confeccion_pct_vam`, `exportaciones_alta_tecnologia_pct_manuf`
- **Vacíos de datos:** Desglose a 2-4 dígitos CIIU (ONUDI INDSTAT) no accesible desde este entorno.

### 4. Densidad y articulación de eslabonamientos productivos locales (upstream y downstream)
*Cadenas de valor y desarrollo de proveedores* · Escala y clasificación: nacional; matriz insumo-producto (ICIO, 45 ramas)

- **A. Conceptualización.** Intensidad con que las ramas manufactureras compran insumos a proveedores locales (hacia atrás) y venden a otras ramas locales (hacia adelante). Representa la trama de relaciones proveedor-cliente que difunde demanda, tecnología y empleo dentro del país (multiplicadores de Hirschman y Rasmussen).
- **B. Variables y métricas.** De facto: valor agregado sobre producción de la manufactura; contenido nacional de las exportaciones manufactureras; servicios nacionales incorporados en ellas (TiVA). Compuestos: multiplicadores de Leontief (suma de columnas de (I − A_d)⁻¹ con la matriz doméstica) e índices de poder y sensibilidad de dispersión, calculables con la ICIO de la OCDE. De iure: regímenes de contenido local o de desarrollo de proveedores (sin base comparable). Fórmula: contenido_nacional = DVA / exportaciones brutas manufactureras; multiplicador_j = Σ_i (I − A_d)⁻¹_ij; ventana: años ICIO 1995-2022
- **C. Interpretación.** Favorable: Contenido nacional alto y estable con exportaciones crecientes; servicios nacionales (ingeniería, software, logística) con peso creciente en el valor exportado. Desfavorable: Contenido nacional bajo y en caída; ramas que crecen sin arrastrar proveedores locales. Referencias y modelos industriales: Sin umbral: cuartiles del año entre las 76 economías TiVA. Modelos: grandes economías con mercado interno (EE. UU., Japón, Brasil: contenido nacional alto por escala); europeas pequeñas integradas (contenido bajo pero articuladas regionalmente); maquila (contenido muy bajo). Limitaciones: Un contenido nacional alto puede reflejar aislamiento y no articulación virtuosa. Las ICIO suponen tecnología homogénea dentro de cada rama (exportadores y no exportadores iguales).
- **D. Gobernanza y política industrial.** Muestra la capacidad del Estado de transformar inversión en tramas productivas (programas de proveedores, compras con desarrollo local). Eslabonamientos débiles concentran beneficios en pocas plantas y dejan regiones sin derrame.
- **E. Evolución.** 5 años: sustitución de insumos tras disrupciones (2020-2022). 10 años: servicificación de la manufactura. 20 años: fragmentación global desde 1995 y relocalización regional reciente. Señal temprana: caída de VA/VBP.
- **F. Fuentes.** OCDE TiVA e ICIO 2026, WIOD, Eora, matrices insumo-producto nacionales, CEPAL (matrices regionales de América Latina).
- **Variables en la base:** `valor_agregado_sobre_produccion_manuf_pct`, `es_ensamblaje_sin_integracion`, `contenido_nacional_export_manuf_pct`, `servicios_nacionales_en_export_manuf_pct`
- **Vacíos de datos:** Multiplicadores de Leontief propios requieren bajar la ICIO completa (varios GB); queda como cálculo para el análisis de un país.

### 5. Profundidad del entramado de proveedores locales de piezas, partes y subconjuntos
*Cadenas de valor y desarrollo de proveedores* · Escala y clasificación: empresas formales (Enterprise Surveys) y manufactura (TiVA)

- **A. Conceptualización.** Existencia de proveedores locales capaces de fabricar piezas, partes, matrices, moldes y subconjuntos con la calidad, el volumen y el plazo que exigen las plantas terminales. Representa la capa 'tier 2-3' que distingue una industria integrada de una de ensamblaje.
- **B. Variables y métricas.** De facto: proporción de insumos de origen extranjero y empresas que usan insumos importados (Enterprise Surveys); valor agregado extranjero en exportaciones manufactureras (TiVA); dependencia neta de bienes de capital y partes (Comtrade, KPI 7). De iure: requisitos de integración nacional (automotriz, energía) sin base comparable. Compuesto: % de integración nacional física = 1 − insumos importados / insumos totales. Fórmula: integracion_local_pct = 100 − insumos_origen_extranjero_pct (Enterprise Surveys, última ola)
- **C. Interpretación.** Favorable: Integración local alta en ramas complejas, proveedores certificados (KPI 20) y exportadores. Desfavorable: Insumos mayormente importados en ramas complejas; proveedores locales solo en piezas simples. Referencias y modelos industriales: Sin umbral internacional; cuartiles por ola. Modelos: Japón y Alemania (redes densas de proveedores, keiretsu y Mittelstand); maquila (insumo importado > 70 % es habitual en zonas francas, según cada encuesta). Limitaciones: Enterprise Surveys mezcla ramas y solo cubre empresas formales de 5+ empleados; la composición sectorial de la muestra cambia el promedio. Un insumo 'local' puede ser importado por un distribuidor.
- **D. Gobernanza y política industrial.** Revela la eficacia de programas de desarrollo de proveedores y de compras públicas con contenido local; su debilidad limita el empleo pyme y el arraigo de las multinacionales.
- **E. Evolución.** 5 años: rupturas de suministro (2020-2022). 10 años: nearshoring en México y Europa del Este. 20 años: consolidación de proveedores globales (tier 1 multinacionales). Señal temprana: más insumos importados con exportaciones estables.
- **F. Fuentes.** Banco Mundial Enterprise Surveys, OCDE TiVA, cámaras de autopartistas y metalmecánicas, ministerios de industria (registros de proveedores).
- **Variables en la base:** `contenido_nacional_export_manuf_pct`, `empresas_insumos_importados_pct`, `insumos_origen_extranjero_pct`, `participacion_cgv_hacia_atras_manuf_pct`
- **Vacíos de datos:** No hay registro internacional de proveedores por nivel (tier) ni de integración nacional por producto; Enterprise Surveys no separa manufactura en los indicadores publicados.

### 6. Grado de integración en cadenas regionales y globales de valor (CGV)
*Cadenas de valor y desarrollo de proveedores* · Escala y clasificación: nacional; manufactura y economía total (TiVA)

- **A. Conceptualización.** Medida en que la producción del país forma parte de procesos fragmentados entre países: usando insumos importados para exportar (hacia atrás) o vendiendo insumos que otros incorporan en sus exportaciones (hacia adelante). Representa la posición en la 'curva sonrisa': ensamblaje en el medio, diseño y componentes en los extremos.
- **B. Variables y métricas.** De facto: VA extranjero en exportaciones manufactureras (hacia atrás); VA nacional en exportaciones de terceros (hacia adelante); servicios en exportaciones manufactureras; empresas exportadoras directas o indirectas y % de ventas exportadas. Compuesto: índice de posición = ln(1 + adelante) − ln(1 + atrás) (Koopman y otros). De iure: acuerdos comerciales y regímenes de zonas francas (paso logístico y de alianzas). Fórmula: participacion = atrás + adelante (% exportaciones brutas); posicion = ln(1+adelante) − ln(1+atrás)
- **C. Interpretación.** Favorable: Participación alta con posición equilibrada o hacia adelante (aporta componentes y diseño); muchas empresas pymes como exportadoras indirectas. Desfavorable: Participación solo hacia atrás (ensamblaje de insumos importados) o casi nula (aislamiento). Referencias y modelos industriales: Sin umbral; cuartiles TiVA. Modelos: Europa central (alta participación hacia atrás en la cadena automotriz alemana); Corea y Taiwán (alta y hacia adelante en semiconductores); exportadores de commodities (hacia adelante sin manufactura); grandes economías (participación baja por escala). Limitaciones: Más participación no es mejor por sí sola: depende de qué tarea se hace. Las ICIO suponen que exportadores y no exportadores usan la misma tecnología.
- **D. Gobernanza y política industrial.** Muestra si la apertura y la promoción de inversiones se tradujeron en tareas de mayor valor; una participación solo hacia atrás expone al país a decisiones de casas matrices.
- **E. Evolución.** 5 años: regionalización y friend-shoring. 10 años: estancamiento de la fragmentación global desde 2011. 20 años: auge de las CGV 1995-2008. Señal temprana: caída de la participación hacia adelante.
- **F. Fuentes.** OCDE TiVA/ICIO, OMC (comercio en valor agregado), Banco Mundial (Informe sobre el Desarrollo Mundial 2020), UNCTAD-Eora, Enterprise Surveys.
- **Variables en la base:** `es_ensamblaje_sin_integracion`, `servicios_nacionales_en_export_manuf_pct`, `empresas_exportadoras_directas_indirectas_pct`, `participacion_cgv_hacia_adelante_manuf_pct`, `participacion_cgv_hacia_atras_manuf_pct`, `ventas_exportadas_directamente_pct`, `desempeño logístico`, `tiempos de aduana`, `conectividad marítima y aérea (LPI`, `Doing Business comercio)`
- **Vacíos de datos:** TiVA cubre 76 economías; para el resto se requiere Eora (worldmrio.com), no habilitado.

### 7. Dependencia de importaciones de bienes de capital, maquinaria y equipos críticos
*Autonomía de insumos y soberanía tecnológica* · Escala y clasificación: nacional; SA capítulos 84, 85 y 90

- **A. Conceptualización.** Grado en que la inversión en equipamiento productivo del país depende de máquinas, equipos eléctricos e instrumentos fabricados en el exterior. Representa la capacidad (o no) de producir los medios de producción, núcleo del aprendizaje tecnológico de procesos.
- **B. Variables y métricas.** De facto: importaciones y exportaciones de bienes de capital (SA 84+85+90); dependencia neta (M−X)/(M+X); cobertura X/M; peso en las importaciones; empresas con tecnología licenciada del exterior. De iure: aranceles a bienes de capital y regímenes de importación temporal (sin base unificada). Simple: cobertura. Compuesto: dependencia neta. Fórmula: dependencia_neta = (M − X)/(M + X) ∈ [−1, 1]; cobertura = X / M
- **C. Interpretación.** Favorable: Dependencia neta baja o negativa; fabricación local de maquinaria específica para las ramas dominantes (maquinaria agrícola, minera, alimentaria). Desfavorable: Dependencia neta cercana a +1 sostenida: toda la reposición del parque se importa y se ajusta con cada restricción de divisas. Referencias y modelos industriales: Sin umbral; cuartiles del año. Modelos: Alemania, Japón, Italia, China (exportadores netos de maquinaria); países de procesamiento (importadores netos que diseñan el proceso); maquila (importación temporal de equipos de la casa matriz). Limitaciones: SA 84-85 incluye bienes de consumo durable (heladeras, teléfonos) y partes: es una aproximación a bienes de capital; la clasificación BEC por uso final sería más precisa. Los valores incluyen re-exportaciones.
- **D. Gobernanza y política industrial.** Revela la autonomía tecnológica de procesos y la exposición de la inversión a la disponibilidad de divisas y a controles de exportación de terceros (equipos de litografía, máquinas-herramienta de precisión).
- **E. Evolución.** 5 años: controles de exportación de equipos de semiconductores (2022-2025). 10 años: China pasa a exportador neto de maquinaria. 20 años: concentración mundial de la máquina-herramienta. Señal temprana: aumento de la dependencia con caída de la inversión.
- **F. Fuentes.** UN Comtrade, OMC, cámaras de fabricantes de máquinas, Enterprise Surveys.
- **Variables en la base:** `empresas_insumos_importados_pct`, `bienes_capital_pct_importaciones`, `cobertura_bienes_capital_x_m`, `dependencia_neta_bienes_capital`, `exportaciones_bienes_capital_usd`, `importaciones_bienes_capital_usd`, `empresas_tecnologia_licenciada_extranjera_pct`
- **Vacíos de datos:** Antigüedad del parque de maquinaria y tasa de reposición no tienen base internacional (KPI 10).

### 8. Autonomía y diversificación en insumos intermedios estratégicos (semiconductores, químicos, metales especiales)
*Autonomía de insumos y soberanía tecnológica* · Escala y clasificación: nacional; SA 8541-8542, 28-29, 81, 2805 y 2846

- **A. Conceptualización.** Capacidad del país de abastecerse de insumos sin los cuales se detienen plantas enteras: semiconductores, químicos básicos, tierras raras y metales especiales. Representa la exposición a cuellos de botella de pocos proveedores mundiales y a restricciones de exportación.
- **B. Variables y métricas.** De facto: dependencia neta por grupo (semiconductores, tierras raras, químicos básicos, metales especiales); concentración de proveedores (Herfindahl de socios, ya en el proyecto para el total); proporción de insumos extranjeros (Enterprise Surveys). De iure: cantidad de productos de materias primas críticas con restricción a la exportación impuesta por el propio país (OCDE). Compuesto: índice de vulnerabilidad = dependencia neta × concentración de proveedores. Fórmula: dependencia_neta_g = (M_g − X_g)/(M_g + X_g); vulnerabilidad_g = dependencia_neta_g × HHI_socios_g
- **C. Interpretación.** Favorable: Producción local o proveedores diversificados de los insumos críticos de las ramas propias; reservas o acuerdos de abastecimiento. Desfavorable: Dependencia total de uno o dos proveedores; restricciones crecientes en los países de origen. Referencias y modelos industriales: Sin umbral. Referencia de política: la Ley Europea de Materias Primas Fundamentales (2024) fija que ninguna materia estratégica dependa en más de 65 % de un solo tercer país y metas de 10 % de extracción, 40 % de procesamiento y 25 % de reciclaje en la UE para 2030. Limitaciones: El comercio en valor no capta stocks ni contratos de largo plazo; la dependencia neta de un país exportador puede ocultar que importa el insumo más crítico de la cadena (por ejemplo, obleas). Sin desglose por socio, la concentración por grupo queda para el análisis de un país.
- **D. Gobernanza y política industrial.** Mide la soberanía de suministro y la capacidad estatal de anticipar disrupciones (inventarios estratégicos, acuerdos con proveedores, reciclaje). Clave para defensa, energía e infraestructura crítica.
- **E. Evolución.** 5 años: crisis de chips 2021-2022, controles chinos a galio, germanio y grafito (2023) y a tierras raras (2025). 10 años: estrategias de minerales críticos en UE, EE. UU., Japón. 20 años: concentración del refinado en China. Señal temprana: nuevas restricciones en países proveedores.
- **F. Fuentes.** UN Comtrade, OCDE (inventario de restricciones a la exportación de materias primas industriales), USGS, Comisión Europea (lista de materias primas críticas), AIE (Critical Minerals Outlook).
- **Variables en la base:** `insumos_origen_extranjero_pct`, `dependencia_neta_metales_especiales`, `dependencia_neta_quimicos_basicos`, `dependencia_neta_semiconductores`, `dependencia_neta_tierras_raras`, `exportaciones_metales_especiales_usd`, `exportaciones_quimicos_basicos_usd`, `exportaciones_semiconductores_usd`, `exportaciones_tierras_raras_usd`, `importaciones_metales_especiales_usd`, `importaciones_quimicos_basicos_usd`, `importaciones_semiconductores_usd`, `importaciones_tierras_raras_usd`, `restricciones_export_materias_primas_criticas_n`, `hhi_importaciones_socios`
- **Vacíos de datos:** Concentración de proveedores por insumo (necesita Comtrade por socio con clave de API) y stocks estratégicos (sin fuente pública).

### 9. Soberanía de propiedad intelectual, patentes industriales y licencias tecnológicas
*Autonomía de insumos y soberanía tecnológica* · Escala y clasificación: nacional; todas las ramas (patentes) y sector empresas (I+D)

- **A. Conceptualización.** Grado en que el país genera, posee y licencia la tecnología que usa su industria, en lugar de pagar por tecnología ajena. Representa la capacidad inventiva aplicada y el control sobre los derechos que permiten fabricar.
- **B. Variables y métricas.** De facto: solicitudes de patente de residentes por millón; autosuficiencia (residentes / total); familias triádicas; diseños industriales de residentes y no residentes; cobros y pagos por propiedad intelectual y su cobertura; I+D empresarial financiada desde el exterior; empresas con tecnología licenciada del exterior. De iure: protección constitucional y legal de la propiedad intelectual (paso jurídico), adhesión a PCT y ADPIC. Compuesto: índice de soberanía = media normalizada de autosuficiencia, cobertura y patentes por millón. Fórmula: autosuficiencia = residentes / (residentes + no residentes) × 100; cobertura = cobros / pagos
- **C. Interpretación.** Favorable: Patentes de residentes altas y en ramas industriales; cobertura cercana o mayor a 1; familias triádicas presentes. Desfavorable: Casi todas las patentes son de no residentes; pagos por licencias crecientes sin cobros. Referencias y modelos industriales: Sin umbral. Modelos: Corea, Japón, Alemania, China (autosuficiencia alta, cobros altos); economías de filiales (Irlanda: cobros y pagos enormes por planificación fiscal); importadores de tecnología (autosuficiencia < 20 % es común en América Latina, ver cuartiles). Limitaciones: Patentes ≠ innovación aplicada: muchas industrias protegen con secreto industrial. Los flujos de regalías están distorsionados por precios de transferencia. Las patentes académicas pueden no llegar a planta (KPI 16).
- **D. Gobernanza y política industrial.** Muestra si la política de ciencia y tecnología se traduce en activos propios y si el país puede negociar acceso tecnológico; la dependencia de licencias limita la exportación (cláusulas territoriales) y la adaptación local.
- **E. Evolución.** 5 años: patentes en baterías, hidrógeno, IA. 10 años: ascenso de China e India. 20 años: concentración en Asia oriental. Señal temprana: caída de patentes de residentes en ramas industriales.
- **F. Fuentes.** OMPI (IP Statistics Data Center), OCDE (MSTI, base de patentes), Banco Mundial WDI (balanza de pagos), oficinas nacionales de patentes.
- **Variables en la base:** `empresas_tecnologia_licenciada_extranjera_pct`, `cobertura_propiedad_intelectual_cobros_pagos`, `autosuficiencia_patentes_pct`, `es_patentes_sin_transferencia`, `berd_financiado_exterior_pct`, `cobros_propiedad_intelectual_usd`, `disenos_industriales_no_residentes`, `disenos_industriales_residentes`, `familias_patentes_triadicas`, `pagos_propiedad_intelectual_usd`, `patentes_solicitudes_por_millon_hab`, `patentes_no_residentes`, `patentes_residentes`, `calidad regulatoria`, `Estado de derecho`, `cumplimiento de contratos y propiedad intelectual en la constitución`
- **Vacíos de datos:** Patentes por campo tecnológico OMPI y por rama CIIU (www.wipo.int, no habilitado); la base OCDE por tecnología se puede sumar en una segunda etapa.

### 10. Utilización de capacidad instalada, antigüedad del parque de maquinarias y tasa de reposición
*Capacidad instalada, parques y equipamiento* · Escala y clasificación: empresas formales (Enterprise Surveys) y manufactura UE (encuesta de coyuntura)

- **A. Conceptualización.** Relación entre lo que las plantas producen y lo que podrían producir con su equipamiento, y estado de ese equipamiento (edad, obsolescencia, ritmo de renovación). Representa la holgura o saturación física del aparato productivo y su vigencia tecnológica.
- **B. Variables y métricas.** De facto: uso de la capacidad (Enterprise Surveys, % de la producción máxima); utilización de la capacidad en la manufactura (encuesta de coyuntura de la UE, promedio de 4 trimestres); edad media de la maquinaria y tasa de reposición (censos o encuestas nacionales de inversión). De iure: regímenes de amortización acelerada. Compuesto: índice de vigencia = 1 − edad media / vida útil. Fórmula: uso_capacidad = producción efectiva / producción máxima × 100; reposición = inversión en maquinaria / stock de maquinaria
- **C. Interpretación.** Favorable: Utilización en un rango sano (cerca del promedio histórico propio, sin saturar), parque joven y reposición superior a la depreciación. Desfavorable: Utilización crónicamente baja (sobrecapacidad o demanda deprimida) o saturada sin inversión; parque viejo. Referencias y modelos industriales: Sentido 0: se puntúa por distancia al rango intercuartílico de pares, no por 'más es mejor'. Referencias: promedio de largo plazo de cada país en la encuesta de la UE; cuartiles Enterprise Surveys. Limitaciones: La utilización es percepción de la empresa; mezcla ciclo y estructura. Edad del parque: no hay estadística internacional comparable.
- **D. Gobernanza y política industrial.** Una baja utilización persistente revela problemas de demanda, de insumos o de energía; un parque viejo limita calidad y exportación. Orienta incentivos a la reposición.
- **E. Evolución.** 5 años: pandemia y crisis energética 2022. 10 años: sobrecapacidad china en acero y aluminio. 20 años: renovación por automatización. Señal temprana: caída sostenida de utilización.
- **F. Fuentes.** Enterprise Surveys, Comisión Europea (Business and Consumer Surveys), institutos nacionales (INDEC en Argentina, IBGE en Brasil), censos de capital.
- **Variables en la base:** `utilizacion_capacidad_instalada_pct`, `utilizacion_capacidad_manuf_eurostat_pct`, `formacion_bruta_capital_fmi_pct_pib`
- **Vacíos de datos:** Antigüedad del parque y tasa de reposición: sin base internacional; requieren censo económico.

### 11. Densidad de automatización industrial, robótica e implantación de sistemas SCADA/MES
*Capacidad instalada, parques y equipamiento* · Escala y clasificación: manufactura (robots) y empresas de 10+ ocupados (IA)

- **A. Conceptualización.** Grado de incorporación de robots industriales, control automático de procesos (SCADA), sistemas de ejecución de manufactura (MES) e inteligencia artificial en planta. Representa el nivel de Industria 4.0 y la productividad potencial del capital.
- **B. Variables y métricas.** De facto: robots industriales en operación por 1.000 ocupados en la manufactura (IFR); empresas que usan IA en procesos de producción y robots autónomos (Eurostat). De iure: programas nacionales de Industria 4.0 (sin base). Compuesto: índice de automatización = media normalizada de densidad de robots, IA en producción y SCADA/MES. Fórmula: densidad_robots = stock operativo / ocupados en manufactura × 1.000 (IFR publica por 10.000)
- **C. Interpretación.** Favorable: Densidad alta y creciente con técnicos suficientes (KPI 26) y energía estable (KPI 12). Desfavorable: Densidad casi nula en ramas que compiten con países automatizados; o robots sin mantenimiento local. Referencias y modelos industriales: IFR World Robotics 2024: promedio mundial 162 robots por 10.000 ocupados en la manufactura (2023); Corea 1.012, Singapur 770, China 470, Alemania 429, Japón 419. Modelos: asiático (automatización masiva en electrónica y autos); europeo (automatización con mano de obra calificada); maquila (baja automatización, mano de obra barata). Limitaciones: La densidad depende de la mezcla de ramas (autos y electrónica usan muchos robots). La serie de OWID cubre solo ~20 países. SCADA/MES no tiene estadística internacional.
- **D. Gobernanza y política industrial.** Indica la capacidad de modernizar planta y la tensión automatización-empleo (KPI 27). Un Estado que promueve robots sin formación técnica genera subutilización.
- **E. Evolución.** 5 años: robots colaborativos y IA en visión. 10 años: China pasa a primer mercado mundial. 20 años: de 1 millón a más de 4 millones de robots operativos. Señal temprana: instalaciones anuales en caída.
- **F. Fuentes.** IFR (World Robotics), Eurostat (uso de TIC en empresas), AI Index (Stanford), encuestas nacionales de tecnología.
- **Variables en la base:** `densidad_robots_por_1000_ocupados`, `empresas_ia_procesos_produccion_pct`, `empresas_robots_autonomos_ia_pct`
- **Vacíos de datos:** Densidad de robots IFR completa (pago); SCADA/MES y sensores IIoT por planta sin base pública.

### 12. Calidad, dotación energética y distribución territorial de parques industriales y polos tecnológicos
*Capacidad instalada, parques y equipamiento* · Escala y clasificación: parque y empresa; nacional como agregado

- **A. Conceptualización.** Disponibilidad de suelo industrial servido (energía de potencia, gas, agua, efluentes, accesos) y la confiabilidad real de esos servicios para las plantas. Representa la infraestructura productiva de base que condiciona dónde y cuánto se puede producir.
- **B. Variables y métricas.** De iure: número de parques, zonas francas y polos declarados; normativa de parques. De facto: empresas con generador propio, % de electricidad autogenerada, pérdidas por cortes sobre ventas (Enterprise Surveys); cortes por mes y SAIFI (otros pasos); infraestructura crítica de energía en centros urbanos (CISI, paso urbano). Compuesto: índice de confiabilidad = 1 − pérdidas normalizadas. Fórmula: confiabilidad = media normalizada de (−generador, −autogeneración, −pérdidas, −cortes)
- **C. Interpretación.** Favorable: Pocas empresas con generador, pérdidas por cortes mínimas, parques con potencia firme y distribuidos en varias regiones. Desfavorable: Mayoría de empresas autogenerando; pérdidas de varios puntos de las ventas; parques concentrados en la capital. Referencias y modelos industriales: Sin umbral; cuartiles por ola de Enterprise Surveys. Modelos: zonas económicas especiales asiáticas (Shenzhen, Penang) con infraestructura dedicada; parques sin servicios (frecuentes en economías de ingreso bajo según las encuestas). Limitaciones: Enterprise Surveys mide la percepción y la experiencia de empresas formales, no parques. No hay registro internacional de parques industriales.
- **D. Gobernanza y política industrial.** Revela la capacidad del Estado de proveer infraestructura de soporte y ordenar la localización industrial; cortes frecuentes destruyen competitividad de pymes intensivas en energía.
- **E. Evolución.** 5 años: crisis eléctricas (Sudáfrica 2022-2023, Pakistán, Ecuador 2024). 10 años: parques eco-industriales. 20 años: expansión de zonas económicas especiales. Señal temprana: más empresas comprando generadores.
- **F. Fuentes.** Enterprise Surveys, ONUDI/Banco Mundial/GIZ (Marco internacional de parques eco-industriales), UNCTAD (Informe sobre las inversiones en el mundo, zonas económicas especiales), ministerios.
- **Variables en la base:** `electricidad_de_generador_propio_pct`, `empresas_con_generador_pct`, `perdidas_por_cortes_electricos_pct_ventas`, `obtener electricidad`, `SAIDI/SAIFI`, `infraestructura crítica (CISI) y zonas industriales urbanas (LCZ 10)`, `saifi_cortes_cliente_anio`, `conexion_electrica_dias`, `cisi_energia`, `empresas_cortes_electricos_pct`, `empresas_cortes_electricos_por_mes`, `empresas_duracion_corte_electrico_h`
- **Vacíos de datos:** Registro de parques y polos con superficie, servicios y ocupación: no hay base internacional.

### 13. Intensidad energética por unidad física producida y eficiencia de procesos térmicos/eléctricos
*Eficiencia energética, hídrica y descarbonización* · Escala y clasificación: industria (B-F) y ramas intensivas (acero, cemento, química, papel)

- **A. Conceptualización.** Energía que la industria consume por unidad de producto (MJ por tonelada de acero, de clínker, de papel) o, a falta de datos físicos, por unidad de valor agregado. Representa la eficiencia técnica de los procesos y la exposición al costo energético. Incluye el uso de agua.
- **B. Variables y métricas.** De facto: intensidad energética del sector industrial (MJ por US$ PPA, ODS 7.3.1 desagregado); consumo final de energía de la industria (TJ, Eurostat); extracción de agua de la industria (m³ y % del total). De iure: normas mínimas de eficiencia de motores y auditorías obligatorias (ISO 50001). Simples: MJ/US$. Compuesto: intensidad física ponderada por rama (GJ/t). Fórmula: intensidad_industria = energía final de la industria / VA industrial (PPA); intensidad_física = energía de la rama / producción física (t)
- **C. Interpretación.** Favorable: Intensidad en baja sostenida a estructura constante; procesos con recuperación de calor y motores eficientes. Desfavorable: Intensidad alta o en alza sin cambio estructural; extracción de agua industrial alta en zonas de estrés hídrico. Referencias y modelos industriales: ODS 7.3: duplicar la tasa mundial de mejora de la eficiencia energética para 2030 (meta de la ONU; la COP28 fijó duplicarla al 4 % anual). Modelos: Japón y Alemania (baja intensidad); industria de proceso (alta por estructura: no se compara con manufactura liviana). Limitaciones: La intensidad por valor agregado confunde eficiencia con composición y precios; la serie mundial por sector se corta en 2012. Las ramas pesadas suben la intensidad aunque sean eficientes.
- **D. Gobernanza y política industrial.** Muestra si hay política de eficiencia (normas, auditorías, financiamiento) y la vulnerabilidad a shocks de precio de la energía, que amenaza la supervivencia de pymes intensivas.
- **E. Evolución.** 5 años: crisis energética europea 2022 y cierre de plantas químicas. 10 años: mejora de eficiencia por electrificación. 20 años: desacople parcial. Señal temprana: subida de intensidad con caída de producción.
- **F. Fuentes.** AIE (World Energy Balances, Energy Efficiency Indicators), Banco Mundial y ONU (ODS 7.3.1), Eurostat (balances energéticos), worldsteel, GCCA (cemento), FAO AQUASTAT.
- **Variables en la base:** `energia_final_industria_tj`, `extraccion_agua_industria_m3`, `extraccion_agua_industria_pct`, `intensidad_energetica_industria_mj_usd`, `uso de fertilizantes y plaguicidas`, `agua de riego`, `emisiones agrícolas (la producción de fertilizantes entra acá como química)`, `co2_industrial_por_vam_kg_usd`
- **Vacíos de datos:** Intensidad física por tonelada (AIE y asociaciones sectoriales) y balances AIE: no accesibles desde este entorno; se usan Eurostat (Europa) y la serie mundial hasta 2012.

### 14. Participación de energías renovables, cogeneración y electrificación en la matriz industrial
*Eficiencia energética, hídrica y descarbonización* · Escala y clasificación: industria (consumo final) y sistema eléctrico

- **A. Conceptualización.** Composición de la energía que usan las plantas: cuánto es electricidad (que puede venir de fuentes limpias), cuánto renovables directas (biomasa, solar térmica), cuánto cogeneración y cuánto combustibles fósiles. Representa la preparación de la industria para descarbonizar el calor de proceso.
- **B. Variables y métricas.** De facto: electrificación de la industria (% del consumo final), renovables directas, carbón en la industria (Eurostat); electricidad renovable y energía renovable en el consumo final (proyecto); dependencia energética importada (macro). De iure: metas de renovables y contratos de compra de energía (PPA) habilitados. Compuesto: índice de matriz limpia = electrificación × renovables eléctricas + renovables directas. Fórmula: electrificacion = electricidad / consumo final industria × 100; matriz_limpia = electrificación × electricidad_renovable/100 + renovables_directas
- **C. Interpretación.** Favorable: Electrificación creciente con red renovable, carbón en retirada, cogeneración eficiente. Desfavorable: Calor de proceso basado en carbón o fuel oil, red eléctrica fósil, sin vías de PPA. Referencias y modelos industriales: Sin umbral único. Modelos: países nórdicos (electrificación alta con hidro y nuclear); industria pesada a carbón (China, India, Polonia); países con biomasa industrial (Brasil, Finlandia). Limitaciones: El balance de Eurostat cubre ~40 países europeos; electricidad 'limpia' depende de la red; el calor de alta temperatura es difícil de electrificar.
- **D. Gobernanza y política industrial.** Revela la coherencia entre política energética e industrial; define la exposición a ajustes en frontera por carbono y la estabilidad de costos.
- **E. Evolución.** 5 años: bombas de calor industriales, PPA. 10 años: hidrógeno verde en acero. 20 años: descarbonización profunda. Señal temprana: nuevos PPA y caída del carbón industrial.
- **F. Fuentes.** Eurostat (nrg_bal_c), AIE, IRENA, Banco Mundial (ODS 7), operadores eléctricos nacionales.
- **Variables en la base:** `energia_final_industria_tj`, `carbon_industria_pct`, `electrificacion_industria_pct`, `renovables_directas_industria_pct`, `energia_final_industria_carbon_tj`, `energia_final_industria_electricidad_tj`, `energia_final_industria_renovables_tj`, `electricidad_renovable_pct`, `energia_renovable_pct_consumo_final`, `importaciones_netas_energia_pct_uso`
- **Vacíos de datos:** Consumo final de la industria por fuente fuera de Europa (AIE): no accesible.

### 15. Huella de carbono de la manufactura y preparación ante ajustes ambientales en frontera (CBAM)
*Eficiencia energética, hídrica y descarbonización* · Escala y clasificación: industria (combustión C+F, procesos C) y exportaciones SA

- **A. Conceptualización.** Emisiones de gases de efecto invernadero de la actividad industrial (por combustión y por procesos químicos como la calcinación del clínker) en relación con lo que produce, y exposición de sus exportaciones a mecanismos de ajuste en frontera por carbono como el CBAM europeo. Representa el riesgo de exclusión de mercados exigentes y el costo de la transición.
- **B. Variables y métricas.** De facto: CO2 de combustión industrial y de procesos, gases fluorados, CO2 del cemento; CO2 industrial por unidad de VAM (aproximación al ODS 9.4.1); exportaciones de bienes CBAM (acero, aluminio, cemento, fertilizantes) y su peso en las exportaciones. Mixto/iure: precio del carbono ponderado por emisiones, existencia de un mercado de emisiones. Compuesto: índice de exposición CBAM = peso de bienes CBAM × intensidad de carbono / (1 + precio local del carbono). Fórmula: co2_por_vam = (CO2 combustión + procesos) × 10⁹ / VAM constante (kg/US$); exposicion_cbam = exportaciones SA 72,73,76,2523,2808,2814,3102,3105 / exportaciones totales × 100
- **C. Interpretación.** Favorable: Intensidad de carbono baja y en caída, precio del carbono doméstico (que se descuenta del CBAM), poca exposición o productos ya descarbonizados. Desfavorable: Alta intensidad, exportaciones CBAM relevantes y sin sistema de medición, reporte y verificación (MRV) ni precio local. Referencias y modelos industriales: CBAM: fase de transición octubre 2023-diciembre 2025 (solo reporte) y régimen definitivo desde el 1 de enero de 2026 para hierro y acero, aluminio, cemento, fertilizantes, hidrógeno y electricidad (Reglamento UE 2023/956). Modelos: productores con red limpia (Noruega, Islandia, Canadá: aluminio bajo en carbono); productores a carbón (alta exposición). Limitaciones: La combustión industrial del BM incluye construcción. La exposición calculada es a todo destino, no solo a la UE. El VAM en dólares mezcla precios.
- **D. Gobernanza y política industrial.** Muestra si el Estado prepara a la industria (MRV, precio del carbono, financiamiento de descarbonización) o deja a las exportadoras expuestas. Impacta empleo en regiones siderúrgicas y cementeras.
- **E. Evolución.** 5 años: CBAM definitivo y posibles mecanismos en Reino Unido. 10 años: acero de hidrógeno y captura de carbono. 20 años: emisiones netas cero. Señal temprana: pérdida de cuota en la UE de productos intensivos.
- **F. Fuentes.** EDGAR (Comisión Europea) vía Banco Mundial, Global Carbon Project, Banco Mundial (Carbon Pricing Dashboard), OWID, UN Comtrade, Comisión Europea (CBAM), AIE.
- **Variables en la base:** `uso de fertilizantes y plaguicidas`, `agua de riego`, `emisiones agrícolas (la producción de fertilizantes entra acá como química)`, `carbon_industria_pct`, `co2_industrial_por_vam_kg_usd`, `co2_industrial_total_mt`, `exportaciones_bienes_cbam_pct`, `exportaciones_bienes_cbam_usd`, `es_cbam_sin_precio_carbono`, `co2_cemento_t`, `co2_combustion_industrial_mt`, `co2_procesos_industriales_mt`, `es_mercado_emisiones_ets`, `gases_fluorados_procesos_industriales_mtco2e`, `precio_carbono_ponderado_usd_t`, `emisiones_gei_total_mtco2e`
- **Vacíos de datos:** Intensidad de carbono por tonelada de producto exportado (datos de instalación del CBAM): no públicos; exportaciones a la UE por producto requieren Eurostat Comext (segunda etapa).

### 16. Vinculación efectiva entre universidades, institutos tecnológicos y plantas industriales
*Innovación, I+D aplicada y extensión industrial* · Escala y clasificación: manufactura (encuestas de innovación) y sistema científico

- **A. Conceptualización.** Intensidad de la cooperación y del financiamiento cruzado entre empresas manufactureras y universidades o institutos tecnológicos: proyectos conjuntos, contratos de I+D, servicios tecnológicos, movilidad de investigadores. Representa la transferencia de conocimiento hacia planta.
- **B. Variables y métricas.** De facto: % de empresas manufactureras innovadoras que cooperan con universidades (total, pymes 10-249 y grandes 250+); I+D universitaria y de institutos públicos financiada por empresas (MSTI). De iure: leyes de vinculación tecnológica, oficinas de transferencia. Compuesto: índice de vinculación = media normalizada de cooperación y financiamiento cruzado; brecha pyme-grande en cooperación. Fórmula: brecha_vinculacion = cooperación grandes − cooperación pymes (puntos porcentuales)
- **C. Interpretación.** Favorable: Cooperación extendida también en pymes, empresas que financian I+D universitaria, institutos tecnológicos con ingresos por servicios a la industria. Desfavorable: Patentes académicas sin licencias, cooperación solo de grandes empresas. Referencias y modelos industriales: Sin umbral; cuartiles. Modelos: Fraunhofer (Alemania) e ITRI (Taiwán) como institutos de tecnología aplicada; sistemas centrados en universidades sin puente con planta. Limitaciones: Las encuestas de innovación (CIS) cambian de cuestionario entre olas y cubren OCDE y UE; el financiamiento empresarial de la I+D universitaria es bajo en casi todos los países.
- **D. Gobernanza y política industrial.** Revela si la política científica está alineada con la industrial; la desconexión produce 'paradoja europea' o 'latinoamericana': ciencia sin fábrica.
- **E. Evolución.** 5 años: centros de manufactura avanzada. 10 años: misiones de innovación. 20 años: universidades emprendedoras. Señal temprana: caída del financiamiento empresarial de la I+D académica.
- **F. Fuentes.** OCDE (INNOSTAT y MSTI), Eurostat (CIS), encuestas nacionales de innovación (ENDEI en Argentina, PINTEC en Brasil), RICYT.
- **Variables en la base:** `es_patentes_sin_transferencia`, `brecha_cooperacion_universidad_grandes_pymes_pp`, `empresas_innovadoras_cooperan_universidades_pct`, `goverd_financiado_empresas_pct`, `grandes_innovadoras_cooperan_universidades_pct`, `herd_financiado_empresas_pct`, `pymes_innovadoras_cooperan_universidades_pct`
- **Vacíos de datos:** Encuestas de innovación de América Latina, Asia y África no están armonizadas en una base pública.

### 17. Inversión física y equipos de I+D aplicada dentro de las propias empresas manufactureras
*Innovación, I+D aplicada y extensión industrial* · Escala y clasificación: sector empresas (MSTI) y empresas formales (Enterprise Surveys)

- **A. Conceptualización.** Esfuerzo propio de las empresas en I+D (laboratorios, prototipos, plantas piloto, ingenieros de desarrollo), en particular en la manufactura. Representa la capacidad de mejorar procesos y productos desde la planta.
- **B. Variables y métricas.** De facto: gasto en I+D empresarial (BERD) % del PIB; parte de la BERD que ejecuta la manufactura; investigadores en empresas sobre el total; investigadores y técnicos en I+D por millón; empresas que gastan en I+D e innovación de proceso (Enterprise Surveys). Compuesto: índice de I+D empresarial = media normalizada de BERD, investigadores en empresas y empresas que invierten. Fórmula: berd_pct_pib = BERD / PIB × 100 (relación de esfuerzo, no indicador macro)
- **C. Interpretación.** Favorable: BERD alta, mayoría de investigadores en empresas, gasto extendido también en pymes. Desfavorable: I+D concentrada en el Estado y universidades, empresas que no invierten. Referencias y modelos industriales: Referencia de política: 3 % del PIB de I+D total con dos tercios financiados por empresas (objetivo de Barcelona 2002 y Europa 2020 de la UE). Modelos: Corea, Israel, Taiwán (BERD muy alta); países de procesamiento (BERD baja aun con alta productividad). Limitaciones: La BERD de multinacionales puede ser I+D global sin derrame local; Enterprise Surveys mezcla ramas.
- **D. Gobernanza y política industrial.** Mide si los incentivos (fiscales y directos, KPI 29) movilizan inversión privada; sin I+D propia, la industria queda limitada a copiar.
- **E. Evolución.** 5 años: I+D en baterías y semiconductores. 10 años: China supera a la UE en BERD. 20 años: concentración en pocas grandes empresas. Señal temprana: caída de investigadores en empresas.
- **F. Fuentes.** OCDE (MSTI, ANBERD), UNESCO (UIS), Enterprise Surveys, RICYT.
- **Variables en la base:** `berd_manufactura_pct_berd`, `berd_pct_pib`, `empresas_gastan_id_pct`, `empresas_innovacion_proceso_pct`, `investigadores_empresas_pct_total`, `investigadores_id_por_millon`, `tecnicos_id_por_millon`, `gasto_en_i_d_pct_pib`
- **Vacíos de datos:** Equipamiento de laboratorios industriales (inventarios físicos): sin base.

### 18. Cobertura y eficacia de los programas de extensión tecnológica, diagnóstico y modernización pyme
*Innovación, I+D aplicada y extensión industrial* · Escala y clasificación: manufactura y pymes (encuestas de innovación)

- **A. Conceptualización.** Alcance de los servicios públicos o mixtos que llevan diagnóstico, asistencia técnica, metrología, ensayos y financiamiento de modernización a las pymes manufactureras (modelo MEP de EE. UU., Fraunhofer, INTI). Representa la capacidad del Estado de difundir tecnología existente, no solo de crear nueva.
- **B. Variables y métricas.** Mixto: empresas innovadoras manufactureras que recibieron apoyo público (total y pymes); I+D empresarial financiada por el Estado. De iure: presupuesto y existencia de programas de extensión. De facto (eficacia): mejoras de productividad de las empresas asistidas frente a un grupo de control (evaluaciones de impacto). Compuesto: cobertura = pymes atendidas / pymes manufactureras. Fórmula: cobertura_pyme = pymes asistidas / total de pymes manufactureras × 100; eficacia = Δ productividad asistidas − Δ productividad control
- **C. Interpretación.** Favorable: Cobertura amplia en pymes, evaluaciones de impacto positivas y continuidad de programas. Desfavorable: Apoyos capturados por grandes empresas; programas discontinuos. Referencias y modelos industriales: Sin umbral internacional; cuartiles de la encuesta. Referencia institucional: el MEP de EE. UU. publica cada año sus clientes y resultados (NIST). Limitaciones: El apoyo a la innovación no es lo mismo que la extensión tecnológica; la encuesta cubre solo empresas innovadoras.
- **D. Gobernanza y política industrial.** Muestra la capacidad estatal de llegar al entramado pyme y reducir la brecha con las grandes empresas; su ausencia consolida un tejido dual.
- **E. Evolución.** 5 años: diagnósticos de madurez digital. 10 años: centros de transformación digital europeos (EDIH). 20 años: institucionalización de la extensión. Señal temprana: recorte de presupuesto.
- **F. Fuentes.** OCDE (INNOSTAT, MSTI), NIST MEP, Fraunhofer, INTI y equivalentes, evaluaciones del BID y del Banco Mundial.
- **Variables en la base:** `brecha_apoyo_publico_grandes_pymes_pp`, `berd_financiado_estado_pct`, `empresas_apoyo_publico_innovacion_pct`, `grandes_apoyo_publico_innovacion_pct`, `pymes_apoyo_publico_innovacion_pct`
- **Vacíos de datos:** Cobertura y evaluación de impacto de programas de extensión por país: no hay base comparable.

### 19. Rigor y cobertura de normas técnicas, metrología legal/industrial y laboratorios de ensayo acreditados
*Infraestructura de calidad y estándares* · Escala y clasificación: nacional (sistema nacional de calidad)

- **A. Conceptualización.** Solidez del sistema nacional de infraestructura de la calidad: instituto de metrología con capacidades de medición reconocidas internacionalmente, organismo de normalización, organismo de acreditación miembro de los acuerdos de reconocimiento mutuo y laboratorios acreditados. Representa la capacidad de demostrar que lo fabricado cumple requisitos.
- **B. Variables y métricas.** De iure: membresía en ISO e IEC, firma de los acuerdos ILAC e IAF, firma del CIPM MRA. De facto: capacidades de medición y calibración (CMC) publicadas en la base KCDB del BIPM; laboratorios acreditados por millón de habitantes; normas nacionales adoptadas; empresas con certificación (KPI 20, proxy). Compuesto: índice de infraestructura de calidad = media normalizada de CMC, laboratorios y adopción de normas internacionales. Fórmula: iq = media normalizada (CMC por 1.000 millones US$ de VAM, laboratorios acreditados por millón, % de normas nacionales idénticas a ISO/IEC)
- **C. Interpretación.** Favorable: Instituto de metrología con CMC en las magnitudes que usan las ramas dominantes; acreditadora firmante de ILAC/IAF; laboratorios suficientes. Desfavorable: Exportadores que deben ensayar en el exterior; normas obsoletas. Referencias y modelos industriales: Sin umbral numérico; referencia: Índice Global de Infraestructura de la Calidad (GQII, PTB y otros) y ONUDI (Quality Infrastructure for Sustainable Development). Limitaciones: Contar instituciones no mide su calidad; las CMC se concentran en países grandes.
- **D. Gobernanza y política industrial.** Revela si el Estado dota a la industria de las 'reglas de medida' para acceder a mercados exigentes; su debilidad es una barrera técnica al comercio auto-impuesta.
- **E. Evolución.** 5 años: metrología para hidrógeno y baterías. 10 años: digitalización de certificados de calibración. 20 años: expansión de acreditación en Asia. Señal temprana: pérdida de CMC.
- **F. Fuentes.** BIPM (KCDB), ILAC, IAF, ISO, IEC, ONUDI, GQII, OMC (notificaciones OTC).
- **Variables en la base:** `empresas_certificacion_calidad_pct`
- **Vacíos de datos:** KCDB del BIPM (www.bipm.org), firmantes ILAC/IAF y notificaciones OTC de la OMC: dominios no habilitados; KPI sin serie propia por ahora (usa la certificación de empresas como proxy).

### 20. Adopción de certificaciones de gestión y calidad de planta (ISO, IATF, AS, GMP)
*Infraestructura de calidad y estándares* · Escala y clasificación: empresas formales y certificados por país

- **A. Conceptualización.** Difusión de sistemas de gestión certificados por terceros: calidad (ISO 9001), automotriz (IATF 16949), aeroespacial (AS9100), farmacéutica (GMP), ambiental (ISO 14001), energía (ISO 50001). Representa la disciplina organizativa de planta y la llave de entrada a cadenas exigentes.
- **B. Variables y métricas.** De facto: empresas con certificación de calidad reconocida internacionalmente (Enterprise Surveys, ya en el proyecto); certificados ISO por norma por millón de habitantes o por 1.000 millones de VAM (ISO Survey). Compuesto: índice de certificación = media normalizada de ISO 9001, 14001, 50001 e IATF por VAM. Fórmula: certificados_por_vam = certificados vigentes / VAM (miles de millones US$)
- **C. Interpretación.** Favorable: Certificación difundida también en pymes y en normas sectoriales exigentes (IATF, AS). Desfavorable: Solo filiales de multinacionales certificadas. Referencias y modelos industriales: Sin umbral; cuartiles. Modelos: Italia, Alemania, Japón y China con gran cantidad de certificados ISO 9001 (ISO Survey). Limitaciones: Certificar no garantiza calidad (tasa de defectos, ppm); la ISO Survey cuenta certificados informados por organismos certificadores, con variaciones metodológicas entre años.
- **D. Gobernanza y política industrial.** Indica la madurez de gestión del entramado y la eficacia de programas de calidad para pymes.
- **E. Evolución.** 5 años: ISO 50001 y ciberseguridad (ISO 27001) en planta. 10 años: IATF tras la reforma 2016. 20 años: difusión masiva de ISO 9001. Señal temprana: caída de certificados.
- **F. Fuentes.** ISO Survey of Management System Standard Certifications, IATF, IAQG, Enterprise Surveys.
- **Variables en la base:** `empresas_certificacion_calidad_pct`
- **Vacíos de datos:** ISO Survey (www.iso.org) no habilitado; tasas de defectos (ppm) solo dentro de empresas.

### 21. Trazabilidad industrial física y digital (pasaporte digital de producto, serialización)
*Infraestructura de calidad y estándares* · Escala y clasificación: empresa y producto

- **A. Conceptualización.** Capacidad de seguir cada producto, lote y componente a lo largo de la cadena (origen de materiales, procesos, emisiones), con identificadores físicos (códigos, RFID) y registros digitales interoperables. Representa una exigencia creciente de acceso a mercados (pasaporte digital de producto de la UE, serialización farmacéutica, debida diligencia en minerales).
- **B. Variables y métricas.** De iure: normas de trazabilidad obligatoria (serialización de medicamentos, Reglamento de Ecodiseño de la UE 2024/1781 con pasaporte digital, reglamento de baterías 2023/1542). De facto: empresas que usan RFID o IoT en logística; adhesión a estándares GS1. Compuesto: preparación para pasaporte digital = norma vigente × adopción en exportadoras. Fórmula: sin fórmula estandarizada internacional; se propone índice 0-100 por relevamiento
- **C. Interpretación.** Favorable: Sistemas interoperables en ramas exportadoras y normas alineadas con la UE. Desfavorable: Exportadores sin capacidad de documentar origen y huella. Referencias y modelos industriales: Referencia normativa: pasaporte digital de baterías obligatorio en la UE desde febrero de 2027 (Reglamento 2023/1542). Limitaciones: No hay estadística comparable; lo que existe son relevamientos empresariales.
- **D. Gobernanza y política industrial.** Muestra la preparación estatal para nuevas barreras técnicas; sin trazabilidad, las exportaciones quedan fuera de mercados regulados.
- **E. Evolución.** 5 años: pasaporte de baterías y textiles. 10 años: extensión a la mayoría de productos en la UE. 20 años: trazabilidad total de materiales. Señal temprana: exigencias de clientes.
- **F. Fuentes.** Comisión Europea (ESPR, reglamento de baterías), GS1, OMS (serialización), OCDE (debida diligencia en minerales).
- **Variables en la base:** ninguna todavía
- **Vacíos de datos:** KPI sin serie: requiere relevamiento propio.

### 22. Tasa de reutilización, remanufactura y valorización de scrap/residuos industriales
*Economía circular y gestión ambiental de planta* · Escala y clasificación: manufactura (residuos) y economía (circularidad)

- **A. Conceptualización.** Proporción de los materiales que la industria vuelve a usar (chatarra, recortes, scrap, residuos valorizables) y cantidad de residuos que genera por unidad producida. Representa la eficiencia material y la autonomía de insumos secundarios.
- **B. Variables y métricas.** De facto: tasa de uso circular de materiales (Eurostat); residuos de la manufactura (t) y por 1.000 US$ de VAM (OCDE); reciclaje de residuos electrónicos (ODS 12.5.1); consumo material doméstico por unidad de producto (ODS 12.2.2). De iure: responsabilidad extendida del productor, metas de reciclaje. Compuesto: índice de circularidad = media normalizada de uso circular, −residuos por VAM y reciclaje. Fórmula: residuos_por_vam = residuos manufactura (t) × 1.000 / (VAM / 1.000) (kg por 1.000 US$)
- **C. Interpretación.** Favorable: Uso circular alto, residuos por VAM en baja, reciclaje de RAEE creciente. Desfavorable: Residuos crecientes, scrap exportado sin valorizar. Referencias y modelos industriales: UE: tasa de uso circular 11,8 % en 2023 y objetivo de duplicarla para 2030 (Plan de Acción de Economía Circular). Modelos: Países Bajos (tasa alta); economías extractivas (tasa baja). Limitaciones: Los residuos industriales se miden con métodos distintos; la tasa circular es de toda la economía.
- **D. Gobernanza y política industrial.** Muestra si hay política de residuos industriales efectiva y mercados de materiales secundarios; reduce dependencia de insumos importados (KPI 8).
- **E. Evolución.** 5 años: metas de contenido reciclado. 10 años: acero de horno eléctrico con chatarra. 20 años: economía circular. Señal temprana: exportación creciente de chatarra.
- **F. Fuentes.** Eurostat, OCDE (residuos por sector), ONU (ODS 12), Global E-waste Monitor, agencias ambientales.
- **Variables en la base:** `residuos_manufactura_kg_por_1000usd_vam`, `consumo_material_domestico_kg_usd`, `raee_tasa_reciclaje_pct`, `residuos_manufactura_t`, `tasa_uso_circular_materiales_pct`, `raee_reciclados_kg_hab`
- **Vacíos de datos:** Remanufactura y scrap por rama fuera de la OCDE: sin base.

### 23. Gestión y tratamiento de efluentes líquidos, emisiones atmosféricas y pasivos industriales
*Economía circular y gestión ambiental de planta* · Escala y clasificación: industria y sitios

- **A. Conceptualización.** Capacidad de las plantas de tratar sus efluentes y controlar sus emisiones al aire, y del Estado de fiscalizarlas y remediar pasivos (sitios contaminados). Representa la licencia social y ambiental para operar.
- **B. Variables y métricas.** De facto: aguas residuales industriales tratadas de forma segura (ODS 6.3.1); emisiones de contaminantes de fuentes industriales (registros RETC/PRTR); sitios contaminados inventariados y remediados. De iure: normas de vertido y emisión, existencia de RETC. Compuesto: índice de gestión ambiental = media normalizada de tratamiento, reducción de emisiones y remediación. Fórmula: tratamiento = aguas industriales tratadas / aguas industriales generadas × 100
- **C. Interpretación.** Favorable: Tratamiento alto, RETC público y emisiones en baja. Desfavorable: Vertido sin tratar, pasivos sin inventario. Referencias y modelos industriales: Meta ODS 6.3: reducir a la mitad las aguas residuales sin tratar para 2030. Limitaciones: El ODS 6.3.1 industrial tiene muy pocos países con dato; valores mayores a 100 % se descartan.
- **D. Gobernanza y política industrial.** Muestra la capacidad de fiscalización ambiental; la falta de control genera conflictos socioambientales y cierres judiciales.
- **E. Evolución.** 5 años: RETC en América Latina. 10 años: monitoreo satelital de emisiones. 20 años: relocalización de industrias contaminantes. Señal temprana: conflictos y clausuras.
- **F. Fuentes.** ONU-Agua y ONU-Hábitat (ODS 6.3.1), registros RETC/PRTR (OCDE, E-PRTR), agencias ambientales.
- **Variables en la base:** `aguas_residuales_industriales_tratadas_pct`, `PM2.5 y mortalidad por contaminación del aire`
- **Vacíos de datos:** Emisiones de contaminantes por planta (PRTR) fuera de la UE y la OCDE; inventarios de pasivos.

### 24. Adopción de ecodiseño, modularidad, durabilidad y reparabilidad en bienes manufacturados
*Economía circular y gestión ambiental de planta* · Escala y clasificación: producto

- **A. Conceptualización.** Grado en que los productos se diseñan para durar, repararse, actualizarse y reciclarse. Representa la sofisticación de diseño y la preparación ante normas de ecodiseño.
- **B. Variables y métricas.** De iure: normas de ecodiseño y derecho a reparar. De facto: solicitudes de diseño industrial (OMPI, proxy de capacidad de diseño); reciclaje de RAEE; productos con etiquetas ecológicas. Compuesto: índice de ecodiseño por relevamiento. Fórmula: sin fórmula internacional; proxy = diseños industriales de residentes por millón
- **C. Interpretación.** Favorable: Normas de reparabilidad vigentes y capacidad de diseño local. Desfavorable: Producción de bienes de corta vida sin diseño propio. Referencias y modelos industriales: Referencia normativa: Reglamento de Ecodiseño para Productos Sostenibles de la UE 2024/1781; índice de reparabilidad francés desde 2021. Limitaciones: Diseños industriales miden estética y forma, no durabilidad.
- **D. Gobernanza y política industrial.** Revela la alineación con mercados regulados y la capacidad de diseño propia.
- **E. Evolución.** 5 años: derecho a reparar en la UE (Directiva 2024/1799). 10 años: productos-servicio. 20 años: economía circular. Señal temprana: exigencias de clientes europeos.
- **F. Fuentes.** OMPI, Comisión Europea, Etiqueta Ecológica de la UE, agencias nacionales.
- **Variables en la base:** `disenos_industriales_no_residentes`, `disenos_industriales_residentes`, `raee_tasa_reciclaje_pct`, `raee_reciclados_kg_hab`
- **Vacíos de datos:** KPI sin serie comparable.

### 25. Densidad, supervivencia y escala del entramado pyme manufacturero y empresas gacela
*Tejido empresarial y capital humano técnico* · Escala y clasificación: manufactura por tamaño de empresa

- **A. Conceptualización.** Cantidad, dinámica (altas, bajas, crecimiento) y productividad de las pequeñas y medianas empresas manufactureras frente a las grandes. Representa la base del tejido industrial y la brecha dual entre grandes empresas modernas y pymes rezagadas.
- **B. Variables y métricas.** De facto: natalidad y mortalidad de empresas manufactureras, empresas de crecimiento medio-alto (OCDE); participación de pequeñas industrias en el VAM y acceso al crédito (ODS 9.3.1 y 9.3.2); VAM de grandes empresas y productividad por tamaño (Eurostat); informalidad del empleo manufacturero (OIT). Compuesto: brecha de productividad pyme/grande; índice de dinamismo = natalidad − mortalidad + alto crecimiento. Fórmula: brecha_productividad = productividad 10-19 ocupados / 250+ × 100; dinamismo = natalidad − mortalidad
- **C. Interpretación.** Favorable: Pymes con productividad cercana a la de las grandes, dinamismo positivo, gacelas presentes, informalidad baja. Desfavorable: Brecha de productividad profunda, mortalidad mayor que natalidad, informalidad alta. Referencias y modelos industriales: Sin umbral; cuartiles. Modelos: Alemania (Mittelstand productivo), Italia (distritos industriales), economías duales latinoamericanas (brecha muy alta). Limitaciones: La demografía empresarial cubre ~35 países; la informalidad no aparece en estadísticas de empresas. Eurostat por tamaño desde 2021.
- **D. Gobernanza y política industrial.** Muestra si la política industrial alcanza a las pymes o solo a las grandes; la dualidad limita empleo de calidad y desarrollo regional.
- **E. Evolución.** 5 años: pandemia y crisis energética. 10 años: digitalización desigual. 20 años: concentración. Señal temprana: mortalidad mayor que natalidad.
- **F. Fuentes.** OCDE (SDBS), Eurostat (SBS), ONUDI (ODS 9.3), OIT, registros nacionales de empresas.
- **Variables en la base:** `empleo_manufacturero_pct_ods922`, `brecha_cooperacion_universidad_grandes_pymes_pp`, `brecha_apoyo_publico_grandes_pymes_pp`, `productividad_manuf_brecha_pymes_grandes_pct`, `va_manuf_pymes_pct`, `empresas_alto_crecimiento_manuf_pct`, `informalidad_empleo_manufactura_pct`, `pequenas_industrias_con_credito_pct`, `pequenas_industrias_pct_va_industrial`, `productividad_manuf_grandes_miles_eur`, `productividad_manuf_pymes_10_49_miles_eur`, `tasa_mortalidad_empresas_manuf_pct`, `tasa_natalidad_empresas_manuf_pct`, `va_manuf_grandes_empresas_pct`
- **Vacíos de datos:** Supervivencia a 3 y 5 años fuera de la OCDE; densidad de pymes por habitante.

### 26. Disponibilidad y calidad de técnicos industriales, ingenieros y formación dual/en planta
*Tejido empresarial y capital humano técnico* · Escala y clasificación: manufactura y sistema educativo

- **A. Conceptualización.** Disponibilidad de personal técnico (técnicos, ingenieros, oficiales de mantenimiento, operadores calificados) y de formación en la empresa. Representa la capacidad de operar, mantener y mejorar equipamiento moderno.
- **B. Variables y métricas.** De facto: composición ocupacional dentro de la manufactura (profesionales, técnicos, oficiales, operadores, elementales; OIT); empresas con capacitación formal y trabajadores capacitados (Enterprise Surveys); técnicos en I+D por millón. De otros pasos: graduados en ingeniería y formación dual (paso educativo). Compuesto: índice de capital humano técnico = profesionales + técnicos en manufactura (%) y capacitación. Fórmula: tecnificacion = (CIUO 2 + CIUO 3) / ocupados en manufactura × 100
- **C. Interpretación.** Favorable: Proporción creciente de técnicos y profesionales en planta, capacitación extendida. Desfavorable: Predominio de ocupaciones elementales, falta de técnicos que frena la automatización. Referencias y modelos industriales: Sin umbral; cuartiles. Modelos: Alemania, Suiza, Austria (formación dual), Corea (alta proporción de ingenieros), maquila (mayoría de operadores de baja calificación). Limitaciones: Las encuestas de fuerza de trabajo clasifican ocupaciones con criterios distintos; la capacitación de Enterprise Surveys mezcla ramas.
- **D. Gobernanza y política industrial.** Revela la coordinación entre sistema educativo e industria; la escasez de técnicos es el cuello de botella más citado en programas de Industria 4.0.
- **E. Evolución.** 5 años: competencias digitales. 10 años: envejecimiento de técnicos. 20 años: cambio de ocupaciones por automatización. Señal temprana: vacantes técnicas sin cubrir.
- **F. Fuentes.** OIT (ILOSTAT), Enterprise Surveys, UNESCO (UIS), OCDE (Education at a Glance), Cedefop.
- **Variables en la base:** `tecnicos_id_por_millon`, `ocupaciones_elementales_pct_empleo_manuf`, `oficiales_operarios_pct_empleo_manuf`, `operadores_maquinas_pct_empleo_manuf`, `profesionales_pct_empleo_manuf`, `tecnicos_pct_empleo_manuf`, `empleo_manufactura_miles`, `empresas_capacitacion_formal_pct`, `trabajadores_con_capacitacion_formal_pct`, `matrícula secundaria técnico-profesional (matricula_secundaria_tecnico_profesional_pct) y formación dual escuela-empresa (etp_secundaria_alta_con_trabajo_pct)`, `graduados terciarios en ingeniería`, `manufactura y construcción (graduados_terciarios_ingenieria_manufactura_construccion_pct) y en ciencias (graduados_terciarios_ciencias_matematica_estadistica_pct)`
- **Vacíos de datos:** Vacantes técnicas no cubiertas y calidad de la formación en planta: sin base internacional.

### 27. Productividad física por hora trabajada y tasas de seguridad e higiene industrial (siniestralidad)
*Tejido empresarial y capital humano técnico* · Escala y clasificación: manufactura

- **A. Conceptualización.** Producción por hora de trabajo en la manufactura (idealmente en unidades físicas por rama, en su defecto valor agregado constante) y frecuencia de accidentes laborales. Representa la eficiencia del trabajo y la calidad de las condiciones en planta.
- **B. Variables y métricas.** De facto: VAM constante por ocupado y por hora (calculado con VAM del BM, ocupados y horas de la OIT); lesiones mortales y no mortales en la manufactura por 100.000 trabajadores (OIT). De iure: normas de seguridad e higiene, ratificación de convenios OIT 155 y 187 (paso jurídico). Compuesto: productividad segura = productividad por hora × (1 − siniestralidad normalizada). Fórmula: productividad_hora = VAM constante / (ocupados × horas semanales × 52); lesiones = casos / trabajadores asegurados × 100.000
- **C. Interpretación.** Favorable: Productividad en alza con siniestralidad en baja. Desfavorable: Productividad estancada y siniestralidad alta o subregistrada. Referencias y modelos industriales: Sin umbral; cuartiles. Modelos: alta productividad con baja siniestralidad (Europa occidental), alta siniestralidad en economías con fiscalización débil. Limitaciones: El VAM y el empleo vienen de fuentes distintas (cuentas nacionales y encuestas de hogares); la siniestralidad depende de la cobertura del seguro (subregistro).
- **D. Gobernanza y política industrial.** Muestra la capacidad de inspección laboral y la calidad del empleo industrial; la productividad sostiene salarios y competitividad.
- **E. Evolución.** 5 años: recuperación post pandemia. 10 años: automatización y productividad. 20 años: convergencia asiática. Señal temprana: productividad en caída.
- **F. Fuentes.** OIT (ILOSTAT), Banco Mundial WDI, OCDE (Productivity Database, STAN), Eurostat (ESAW).
- **Variables en la base:** `productividad_manuf_brecha_pymes_grandes_pct`, `empleo_manufactura_miles`, `productividad_manuf_por_hora_usd2015`, `productividad_manuf_por_ocupado_usd2015`, `horas_semanales_manufactura`, `lesiones_fatales_manufactura_x100k`, `lesiones_no_fatales_manufactura_x100k`, `lesiones_fatales_trabajo_x100k`, `lesiones_no_fatales_trabajo_x100k`
- **Vacíos de datos:** Productividad física por rama (unidades por hora) solo en estudios sectoriales.

### 28. Ordenamiento territorial industrial y compatibilidad con áreas urbanas y logísticas
*Gobernanza industrial, ordenamiento y resiliencia* · Escala y clasificación: ciudad y región

- **A. Conceptualización.** Planificación de dónde se localiza la industria respecto de viviendas, nodos logísticos y servicios, y conflictos que genera su cercanía. Representa la sostenibilidad territorial de la industria.
- **B. Variables y métricas.** De iure: planes de ordenamiento con zonas industriales. De facto: superficie de zonas industriales en centros urbanos (LCZ 10, paso urbano); conflictos ambientales por plantas. Compuesto: índice de compatibilidad por relevamiento. Fórmula: sin fórmula internacional
- **C. Interpretación.** Favorable: Zonas industriales planificadas, con acceso logístico y separadas de vivienda. Desfavorable: Industria mezclada con vivienda, conflictos recurrentes. Referencias y modelos industriales: Sin umbral internacional. Limitaciones: El dato satelital de zona industrial no distingue tipo de industria.
- **D. Gobernanza y política industrial.** Revela la coordinación entre ordenamiento urbano y política industrial.
- **E. Evolución.** 5 años: relocalización periférica. 10 años: polos logísticos. 20 años: reconversión de suelo industrial central. Señal temprana: conflictos vecinales.
- **F. Fuentes.** GHSL (zonas climáticas locales), planes municipales, Atlas de Justicia Ambiental (EJAtlas).
- **Variables en la base:** `obtener electricidad`, `SAIDI/SAIFI`, `infraestructura crítica (CISI) y zonas industriales urbanas (LCZ 10)`, `lcz_industria_pesada_pct`
- **Vacíos de datos:** KPI sin serie propia; usa la del paso urbano.

### 29. Estabilidad y coherencia de la política industrial, compras públicas tecnológicas e incentivos sectoriales
*Gobernanza industrial, ordenamiento y resiliencia* · Escala y clasificación: nacional

- **A. Conceptualización.** Continuidad, coherencia y escala de los instrumentos de política industrial (incentivos fiscales y directos, aranceles, compras públicas tecnológicas, regímenes sectoriales). Representa la capacidad del Estado de sostener una estrategia en el tiempo.
- **B. Variables y métricas.** De iure: apoyo fiscal a la I+D (% del PIB), apoyo directo a la I+D empresarial, arancel aplicado a manufacturas. Mixto: I+D empresarial financiada por el Estado. De facto: cambios de regímenes por año (relevamiento). Compuesto: índice de estabilidad = 1 − variabilidad de los instrumentos en 10 años. Fórmula: estabilidad = 1 − desviación estándar / media de los instrumentos en ventana de 10 años
- **C. Interpretación.** Favorable: Instrumentos estables y evaluados. Desfavorable: Cambios frecuentes, incentivos sin evaluación. Referencias y modelos industriales: Sin umbral. Limitaciones: Los incentivos fiscales son de toda la economía.
- **D. Gobernanza y política industrial.** Revela la calidad institucional de la política industrial.
- **E. Evolución.** 5 años: IRA y CHIPS Act de EE. UU., Ley Europea de Chips. 10 años: vuelta de la política industrial. 20 años: Consenso de Washington a nueva política industrial.
- **F. Fuentes.** OCDE (RDTAX), Banco Mundial WDI, Global Trade Alert, NIPO (FMI), ministerios.
- **Variables en la base:** `berd_financiado_estado_pct`, `apoyo_directo_id_empresas_pct_pib`, `apoyo_fiscal_id_pct_pib`, `arancel_aplicado_manufacturas_pct`, `calidad regulatoria`, `Estado de derecho`, `cumplimiento de contratos y propiedad intelectual en la constitución`
- **Vacíos de datos:** Global Trade Alert (globaltradealert.org) y NIPO del FMI no habilitados.

### 30. Resiliencia manufacturera ante cortes energéticos, disrupciones de insumos y shocks geopolíticos
*Gobernanza industrial, ordenamiento y resiliencia* · Escala y clasificación: nacional

- **A. Conceptualización.** Capacidad de la manufactura de seguir produciendo o recuperarse ante cortes eléctricos, faltantes de insumos críticos y shocks geopolíticos. Representa la robustez del aparato productivo.
- **B. Variables y métricas.** De facto: pérdidas por cortes, generadores (Enterprise Surveys); dependencia neta de insumos estratégicos (Comtrade); exposición CBAM; dependencia energética (macro). De iure: restricciones a la exportación propias. Compuesto: índice de resiliencia = media normalizada inversa de las vulnerabilidades. Fórmula: resiliencia = 100 − media normalizada de (pérdidas por cortes, dependencia neta de insumos, dependencia energética, exposición CBAM)
- **C. Interpretación.** Favorable: Baja dependencia, suministro eléctrico confiable, proveedores diversificados. Desfavorable: Alta dependencia y cortes frecuentes. Referencias y modelos industriales: Sin umbral. Limitaciones: Indicadores de exposición, no de recuperación observada.
- **D. Gobernanza y política industrial.** Revela la capacidad estatal de anticipar shocks.
- **E. Evolución.** 5 años: crisis de suministro 2021-2022. 10 años: estrategias de seguridad económica. 20 años: fragmentación geoeconómica. Señal temprana: nuevos controles de exportación.
- **F. Fuentes.** Enterprise Surveys, UN Comtrade, OCDE, AIE.
- **Variables en la base:** `desempeño logístico`, `tiempos de aduana`, `conectividad marítima y aérea (LPI`, `Doing Business comercio)`, `dependencia_neta_bienes_capital`, `dependencia_neta_metales_especiales`, `dependencia_neta_quimicos_basicos`, `dependencia_neta_semiconductores`, `dependencia_neta_tierras_raras`, `restricciones_export_materias_primas_criticas_n`, `hhi_importaciones_socios`, `electricidad_de_generador_propio_pct`, `empresas_con_generador_pct`, `perdidas_por_cortes_electricos_pct_ventas`, `obtener electricidad`, `SAIDI/SAIFI`, `infraestructura crítica (CISI) y zonas industriales urbanas (LCZ 10)`, `saifi_cortes_cliente_anio`, `cisi_energia`, `empresas_cortes_electricos_pct`, `empresas_cortes_electricos_por_mes`, `empresas_duracion_corte_electrico_h`, `exportaciones_bienes_cbam_pct`, `es_cbam_sin_precio_carbono`, `importaciones_netas_energia_pct_uso`
- **Vacíos de datos:** Tiempos de recuperación observados ante shocks: sin base.
