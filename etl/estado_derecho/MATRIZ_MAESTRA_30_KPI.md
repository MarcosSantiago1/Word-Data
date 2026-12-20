# Matriz maestra de 30 KPI jurídicos y de Estado de derecho

Proyecto *Country Legal & Rule of Law Intelligence*. Archivo generado por `estado_derecho/extraer_estado_derecho.py` desde `matriz_estado_derecho.py` (no editar a mano).

- 30 KPI en 10 dimensiones; 227 variables nuevas descargadas (74 de iure, 128 de facto, 25 mixtas), 15 que el proyecto ya tenía y 9 calculadas.
- Detalle por variable (código, plano, tipo de dato, países con dato, primer y último año): `variables_kpi.csv` y la hoja *Variables* de `matriz_maestra_30_kpi.xlsx`.
- Cómo se actualiza: `python estado_derecho/extraer_estado_derecho.py` (desde `etl/`) baja los datos a `datos/pais_jur_*_anual.csv` (clave iso3 + anio) y reescribe esta matriz; después `paso3_dimensiones_nuevas.py` los suma al panel y `modelo_unificado/construir_master.py` a la base (tablas `hecho_pais_jur_*`, vista `v_pais_estado_derecho` con las calculadas). La rutina mensual lo hace sola.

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

## Resumen de la matriz

| KPI | Dimensión | Indicador | Variables (nuevas) | iure / facto / mixto | Temporalidad |
|---|---|---|---|---|---|
| 1 | Supremacía constitucional y calidad normativa | Estabilidad constitucional y rigor del control de constitucionalidad | 16 (15) | 10 / 6 / 0 | estructural (diseño) y adelantado (cumplimiento de fallos, respeto del ejecutivo) |
| 2 | Supremacía constitucional y calidad normativa | Calidad técnica legislativa y seguridad jurídica | 8 (5) | 1 / 6 / 1 | intermedio |
| 3 | Supremacía constitucional y calidad normativa | Uso y abuso de decretos de necesidad, emergencia o facultades delegadas | 8 (6) | 5 / 3 / 0 | adelantado |
| 4 | Independencia y gobierno judicial | Independencia judicial de iure y de facto | 12 (7) | 1 / 9 / 1 | intermedio |
| 5 | Independencia y gobierno judicial | Imparcialidad y mecanismos de designación, evaluación y remoción de jueces | 9 (9) | 5 / 4 / 0 | adelantado |
| 6 | Independencia y gobierno judicial | Autarquía presupuestaria y gobierno del Poder Judicial | 5 (5) | 2 / 3 / 0 | intermedio |
| 7 | Acceso a la justicia y eficiencia procesal | Acceso efectivo a la justicia, defensa pública y litigiosidad | 11 (9) | 2 / 9 / 0 | intermedio |
| 8 | Acceso a la justicia y eficiencia procesal | Duración efectiva de procesos civiles, comerciales y laborales | 8 (7) | 0 / 2 / 6 | rezagado |
| 9 | Acceso a la justicia y eficiencia procesal | Congestión judicial, tasa de resolución (clearance rate) y ejecución de sentencias | 9 (7) | 1 / 5 / 3 | rezagado (clearance) y adelantado (automatización, gestión) |
| 10 | Derecho civil, patrimonial y contractual | Exigibilidad y cumplimiento efectivo de contratos | 6 (5) | 1 / 4 / 1 | rezagado |
| 11 | Derecho civil, patrimonial y contractual | Seguridad registral y certeza de derechos de propiedad | 15 (15) | 3 / 3 / 9 | estructural |
| 12 | Derecho civil, patrimonial y contractual | Eficacia de regímenes de insolvencia, concursos y garantías | 8 (8) | 4 / 2 / 2 | rezagado |
| 13 | Derecho administrativo y control estatal | Legalidad, previsibilidad y estabilidad regulatoria | 14 (12) | 3 / 11 / 0 | intermedio |
| 14 | Derecho administrativo y control estatal | Transparencia y competencia en contratación pública | 3 (3) | 0 / 3 / 0 | adelantado |
| 15 | Derecho administrativo y control estatal | Eficacia del control administrativo, auditorías y responsabilidad del Estado | 15 (12) | 1 / 13 / 1 | adelantado |
| 16 | Justicia penal y garantías | Eficacia de la investigación penal y tasa de impunidad | 10 (10) | 0 / 10 / 0 | rezagado |
| 17 | Justicia penal y garantías | Debido proceso, presunción de inocencia y abuso de prisión preventiva | 16 (13) | 5 / 9 / 1 | intermedio |
| 18 | Justicia penal y garantías | Capacidad penitenciaria, hacinamiento y reinserción | 7 (5) | 2 / 5 / 0 | rezagado |
| 19 | Integridad, corrupción y compliance | Independencia y eficacia de fiscalías anticorrupción | 17 (15) | 2 / 15 / 0 | intermedio |
| 20 | Integridad, corrupción y compliance | Efectividad del marco antilavado (ALA/CFT) y extinción de dominio | 0 (0) | 0 / 0 / 0 | intermedio |
| 21 | Integridad, corrupción y compliance | Protección de denunciantes y regulación de lobbies y conflictos de interés | 8 (8) | 3 / 5 / 0 | adelantado |
| 22 | Derechos humanos y tutela efectiva | Cumplimiento de garantías constitucionales y recursos de amparo/hábeas corpus | 15 (14) | 8 / 7 / 0 | intermedio |
| 23 | Derechos humanos y tutela efectiva | Libertad de expresión, prensa y protección frente al acoso judicial (SLAPP) | 14 (13) | 2 / 12 / 0 | adelantado |
| 24 | Derechos humanos y tutela efectiva | No discriminación, igualdad ante la ley y protección de minorías | 13 (12) | 4 / 9 / 0 | estructural |
| 25 | Derecho digital, privacidad e innovación legal | Marco y autoridad de protección de datos personales y privacidad | 5 (5) | 3 / 2 / 0 | adelantado |
| 26 | Derecho digital, privacidad e innovación legal | Regulación de ciberdelitos, evidencia digital y firma electrónica | 2 (2) | 0 / 2 / 0 | adelantado |
| 27 | Derecho digital, privacidad e innovación legal | Gobernanza regulatoria de tecnologías emergentes y propiedad intelectual | 4 (4) | 1 / 3 / 0 | adelantado |
| 28 | Derecho internacional y cooperación jurídica | Ratificación, jerarquía y cumplimiento de tratados y fallos internacionales | 10 (7) | 8 / 1 / 1 | estructural |
| 29 | Derecho internacional y cooperación jurídica | Eficacia de la cooperación jurídica internacional, extradición y arbitraje | 3 (3) | 1 / 2 / 0 | intermedio |
| 30 | Derecho internacional y cooperación jurídica | Seguridad jurídica para la resolución alternativa de conflictos (ADR) | 2 (2) | 1 / 1 / 0 | estructural |

## Fichas por KPI

### 1. Estabilidad constitucional y rigor del control de constitucionalidad
*Supremacía constitucional y calidad normativa*

- **A. Conceptualización.** Grado en que la constitución funciona como norma suprema estable y efectivamente aplicada: cuánto dura, con qué frecuencia y por qué vías se reforma o reemplaza, y si existe un órgano que anula normas inconstitucionales y cuyas decisiones se cumplen. Representa la 'regla de reconocimiento' del sistema (Hart): sin supremacía efectiva, el resto del ordenamiento queda a merced de la mayoría coyuntural. Es estratégico porque fija el horizonte de previsibilidad de todas las demás reglas.
- **B. Variables y métricas.** De iure: Edad del sistema constitucional, cláusulas pétreas, existencia de tribunal constitucional, control difuso o concentrado, cantidad de legitimados y acción pública de inconstitucionalidad (CCP). De facto: Revisión judicial efectiva, respeto del ejecutivo a la constitución y cumplimiento de fallos de la corte suprema (V-Dem); enmiendas en 10 años y reemplazos en 30 años (frecuencia real de cambio). Fórmulas y unidades: Edad = año - año de promulgación del sistema vigente (años). Volatilidad = años con enmienda en una ventana de 10 años; reemplazos = constituciones nuevas, interinas o reinstauradas en 30 años. Compuesto propuesto: 50 % facto (promedio normalizado de v2jureview, v2exrescon, v2juhccomp) + 25 % estabilidad (inverso de reemplazos) + 25 % diseño de iure (tribunal, legitimados, acción pública).
- **C. Interpretación.** Favorable: Constitución con décadas de vigencia, reformas por el procedimiento previsto y espaciadas, control de constitucionalidad accesible y fallos acatados por el gobierno. Desfavorable: Reemplazos frecuentes (más de uno en 30 años), suspensiones, enmiendas anuales para habilitar reelecciones o ampliar poderes, fallos ignorados. Referencias y estándares: Vida media de una constitución nacional: ~19 años (Elkins, Ginsburg y Melton, The Endurance of National Constitutions, 2009). Comisión de Venecia, Rule of Law Checklist (2016), punto II.A (supremacía y control). V-Dem: valores > 1 en la escala latente son típicos de democracias consolidadas; < -1 de autocracias. Familias jurídicas: Common Law: control difuso por la corte suprema (EE. UU.) o soberanía parlamentaria sin control fuerte (Reino Unido, con la Human Rights Act como control débil). Civil Law europeo: control concentrado kelseniano (tribunal constitucional). América Latina: sistemas mixtos (difuso + concentrado, acción pública en Colombia). Ninguno es mejor per se: se evalúa eficacia, no modelo. Limitaciones: Muchas enmiendas no implican inestabilidad (constituciones largas y detalladas, como India o Brasil, se reforman más). Una constitución vieja puede ser rígida y desactualizada. El CCP codifica texto, no práctica; V-Dem es juicio experto con incertidumbre (intervalos).
- **D. Poder y gobernabilidad.** Mide si existe un árbitro final del reparto de poderes y si el ejecutivo se somete a él. La erosión suele empezar por neutralizar el control constitucional (Hungría 2010-2013, Polonia 2015-2016). Con supremacía débil, la previsibilidad depende de quién gobierna, la legitimidad se personaliza y los conflictos se trasladan a la calle o a la reforma constitucional permanente.
- **E. Evolución histórica.** 5 años: enmiendas y cumplimiento de fallos (coyuntural). 10 años: cambio de diseño del tribunal o de su composición. 20 años: reemplazos constitucionales (estructural). Señales tempranas: caída de v2exrescon y v2juhccomp antes que la de los índices agregados; enmiendas sobre mandatos o reelección; estados de excepción prolongados.
- **F. Fuentes.** Comparative Constitutions Project (Elkins y Ginsburg, CCP v5, 1789-2023); V-Dem v16 (2025); Comisión de Venecia (opiniones por país); Constitute Project; tribunales constitucionales (estadísticas de acciones y sentencias).
- **Temporalidad:** estructural (diseño) y adelantado (cumplimiento de fallos, respeto del ejecutivo)
- **Variables en la base:** `control_judicial_constitucionalidad_vdem`, `cumplimiento_fallos_corte_suprema_vdem`, `edad_constitucion_anios`, `ejecutivo_respeta_constitucion_vdem`, `enmiendas_constitucionales_10a`, `es_accion_publica_inconstitucionalidad`, `es_anio_enmienda_constitucional`, `es_clausulas_petreas`, `es_constitucion_suspendida`, `es_control_difuso_tribunales_ordinarios`, `es_tribunal_constitucional`, `n_legitimados_inconstitucionalidad`, `reemplazos_constitucionales_30a`, `wjp_limites_al_poder_gobierno_0_1`, `wjp_transicion_poder_sujeta_ley_0_1`, `indice_democracia_liberal_0_1`
- **Vacíos de datos:** Tasa de cumplimiento de sentencias de inconstitucionalidad y cantidad de normas anuladas por año (no hay base comparada; requiere estadísticas de cada tribunal constitucional).

### 2. Calidad técnica legislativa y seguridad jurídica
*Supremacía constitucional y calidad normativa*

- **A. Conceptualización.** Claridad, coherencia, publicidad y estabilidad de las leyes, y su aplicación predecible. Es la dimensión formal del Estado de derecho (Fuller: generalidad, publicidad, no retroactividad, claridad, coherencia, posibilidad de cumplimiento, estabilidad, congruencia entre la regla y su aplicación). Permite saber si un ciudadano o una empresa puede conocer de antemano las consecuencias jurídicas de sus actos.
- **B. Variables y métricas.** De iure: Cláusula general de Estado de derecho o legalidad (CCP). De facto: Leyes transparentes con aplicación predecible (V-Dem v2cltrnslw); Estado de derecho BTI; WGI Estado de derecho (ya en el proyecto). Fórmulas y unidades: Simple: puntajes de cada fuente normalizados a 0-100 (min-max mundial del año de referencia). Compuesto: promedio de V-Dem v2cltrnslw, BTI y WGI RL, con la cláusula CCP como condición de iure (no suma: describe).
- **C. Interpretación.** Favorable: Leyes publicadas, codificadas o consolidadas, con técnica legislativa uniforme, sin reformas ómnibus sorpresivas, y aplicación administrativa y judicial coherente. Desfavorable: Inflación normativa, leyes contradictorias, reglamentación tardía que suspende la vigencia real, retroactividad, cambios frecuentes de reglas tributarias o regulatorias. Referencias y estándares: OCDE, Recommendation on Regulatory Policy and Governance (2012); Comisión de Venecia, Checklist II.B (seguridad jurídica: accesibilidad, previsibilidad, irretroactividad); WGI RL percentil > 75 = cuartil superior mundial. Familias jurídicas: Civil Law: códigos sistemáticos favorecen coherencia, pero la proliferación de leyes especiales y decretos la erosiona. Common Law: la seguridad descansa en el precedente (stare decisis) más que en el texto; menos codificación no implica menos certeza. Limitaciones: No hay medición global directa de calidad técnica (antinomias, reformas por año, plazos de reglamentación). Los índices combinan percepción de expertos y empresas: sesgo hacia el ambiente de negocios.
- **D. Poder y gobernabilidad.** Leyes oscuras amplían la discrecionalidad de quien las aplica (administración, policía, fiscal): transfieren poder del legislador al ejecutor. La imprevisibilidad castiga a quien no tiene acceso político y premia la búsqueda de excepciones; debilita la obediencia voluntaria a la ley.
- **E. Evolución histórica.** 5 años: cambios en v2cltrnslw tras reformas exprés. 10 años: programas de simplificación o digesto (Digesto Jurídico Argentino 2014, codificaciones). 20 años: tradición de técnica legislativa. Señal temprana: caída de previsibilidad junto con aumento de decretos (KPI 3).
- **F. Fuentes.** V-Dem v16; BTI (vía OWID); WGI (Banco Mundial); CCP; OCDE iREG; boletines oficiales y digestos nacionales.
- **Temporalidad:** intermedio
- **Variables en la base:** `es_clausula_estado_derecho`, `estado_derecho_bti_1_10`, `indice_estado_derecho_wjp_0_1`, `leyes_transparentes_aplicacion_predecible_vdem`, `wjp_leyes_y_datos_publicados_0_1`, `indice_estado_derecho_vdem_0_1`, `indice_estado_derecho`, `indice_estado_derecho_0_100`
- **Vacíos de datos:** Cantidad de normas sancionadas por año, normas vigentes, reformas por código, plazo medio de reglamentación (boletines oficiales); OCDE iREG solo para miembros.

### 3. Uso y abuso de decretos de necesidad, emergencia o facultades delegadas
*Supremacía constitucional y calidad normativa*

- **A. Conceptualización.** Capacidad del ejecutivo de legislar por decreto y declarar estados de excepción, y los controles a esa capacidad. Representa el desplazamiento de la función legislativa hacia el ejecutivo. Permite detectar 'hiperpresidencialismo' y gobierno por emergencia permanente.
- **B. Variables y métricas.** De iure: Poder de decreto del jefe de Estado o de gobierno, regulación del estado de emergencia, posibilidad de suspender derechos, cantidad de órganos que aprueban la emergencia (CCP). De facto: Poder práctico del ejecutivo para proponer legislación (V-Dem); restricciones legislativas al ejecutivo (V-Dem, ya en el proyecto). Fórmulas y unidades: Índice de iure de poder excepcional = poder de decreto (1/0) + suspensión de derechos (1/0) - controles (n.º de órganos que aprueban la emergencia, normalizado). Facto: restricciones legislativas al ejecutivo (0-1). Indicador nacional ideal: decretos con fuerza de ley / leyes sancionadas por año (%).
- **C. Interpretación.** Favorable: Decretos excepcionales, con materias vedadas (penal, tributaria, electoral), control parlamentario rápido y caducidad automática; emergencias con plazo y control judicial. Desfavorable: Decretos como vía ordinaria de legislación, emergencias prorrogadas por años, delegaciones amplias sin bases ni plazo. Referencias y estándares: Comisión de Venecia, Report on respect for democracy, human rights and the rule of law during states of emergency (2020); Pacto Internacional de Derechos Civiles y Políticos, art. 4 (derechos no suspendibles); Convención Americana, art. 27. Familias jurídicas: Presidencialismos latinoamericanos con decretos de necesidad (Argentina DNU, Brasil medidas provisórias, Colombia decretos de emergencia económica). Parlamentarismos europeos: decretos-ley (Italia, España) con convalidación parlamentaria. Common Law: legislación delegada sujeta a control parlamentario (statutory instruments). Limitaciones: La frecuencia real de decretos no tiene base comparada mundial: el KPI mide sobre todo capacidad de iure y controles. V-Dem no mide decretos directamente.
- **D. Poder y gobernabilidad.** Es el termómetro de la división de poderes: cuantos más decretos, menos deliberación y menos control. La emergencia permanente normaliza la excepción y degrada derechos; la legislación por decreto es más reversible (cambia con cada gobierno), lo que daña la previsibilidad.
- **E. Evolución histórica.** 5 años: emergencias declaradas y prorrogadas (coyuntural: pandemia 2020-2022). 10 años: reformas que limitan o amplían decretos (Argentina 1994 constitucionalizó los DNU, ley 26.122). Señal temprana: emergencia sin plazo + decretos en materias vedadas.
- **F. Fuentes.** CCP; V-Dem; Comisión de Venecia; boletines oficiales; Pandemic Backsliding Project (V-Dem, 2020-2022); estudios nacionales de decretos.
- **Temporalidad:** adelantado
- **Variables en la base:** `es_poder_decreto_ejecutivo`, `es_decreto_jefe_estado`, `es_decreto_jefe_gobierno`, `es_estado_emergencia_previsto`, `es_suspension_derechos_emergencia`, `jefe_estado_propone_leyes_vdem`, `n_actores_aprueban_emergencia`, `restricciones_legislativas_ejecutivo_0_1`
- **Vacíos de datos:** Decretos de necesidad y urgencia por año y su proporción sobre leyes (registros nacionales); días bajo estado de excepción por año (no hay base mundial abierta actualizada).

### 4. Independencia judicial de iure y de facto
*Independencia y gobierno judicial*

- **A. Conceptualización.** Capacidad de los jueces de decidir según el derecho y la prueba, sin presiones del ejecutivo, el legislativo, partidos o poderes privados. La independencia de iure (garantías formales) y la de facto (comportamiento observado) divergen mucho: es el caso típico de trasplante legal sin eficacia.
- **B. Variables y métricas.** De iure: Declaración constitucional de independencia (CCP). De facto: Independencia de la corte suprema y de tribunales inferiores (V-Dem), restricciones judiciales al ejecutivo (V-Dem, ya en el proyecto), Freedom House F, WGI RL. Fórmulas y unidades: Puntaje de iure (0-100) = garantías formales (declaración, estabilidad, salarios, consejo: KPI 4-6). Puntaje de facto (0-100) = promedio normalizado de v2juhcind y v2juncind. Brecha = iure - facto (vista: brecha_independencia_judicial_iure_facto). Compuesto.
- **C. Interpretación.** Favorable: Alta independencia de facto en ambos niveles; brecha cercana a 0 o negativa (práctica mejor que la letra, típico de democracias antiguas con poca garantía escrita). Desfavorable: Independencia de facto baja, especialmente si cae en la corte suprema y no en los inferiores (captura desde arriba); brecha positiva grande. Referencias y estándares: Principios Básicos de la ONU relativos a la Independencia de la Judicatura (1985); Carta Europea sobre el Estatuto de los Jueces (1998); Estatuto del Juez Iberoamericano (2001); Linzer y Staton (2015, índice latente LJI). Familias jurídicas: Common Law: independencia apoyada en cultura profesional, inamovibilidad y nombramientos con escrutinio. Civil Law: carrera judicial burocrática y consejos de la magistratura; la independencia interna (frente a superiores) importa tanto como la externa. Limitaciones: Las garantías escritas casi no predicen la independencia real (Melton y Ginsburg 2014). Los expertos pueden confundir independencia con resultados que les agradan.
- **D. Poder y gobernabilidad.** Es la pieza que hace exigible todo lo demás: sin jueces independientes los límites al poder son declaraciones. Su erosión anticipa captura del Estado, persecución judicial de opositores (lawfare) y pérdida de confianza en la ley.
- **E. Evolución histórica.** 5 años: cambios en v2juhcind tras reformas o cambio de gobierno. 10 años: composición de la corte. 20 años: cultura judicial. Señales tempranas: purgas, ataques retóricos y ampliación de cortes (KPI 5) preceden a la caída de independencia.
- **F. Fuentes.** V-Dem; CCP; Freedom House; WGI; WJP 1.2, 7.4 y 8.6; CEPEJ (Europa); Justice Barometer de la UE.
- **Temporalidad:** intermedio
- **Variables en la base:** `indice_estado_derecho_vdem_0_1`, `indice_estado_derecho`, `brecha_independencia_judicial_iure_facto`, `es_independencia_judicial_declarada`, `estado_derecho_freedom_house_0_16`, `independencia_corte_suprema_vdem`, `independencia_tribunales_inferiores_vdem`, `wjp_justicia_civil_sin_influencia_gobierno_0_1`, `wjp_justicia_penal_sin_influencia_gobierno_0_1`, `wjp_limites_judiciales_al_gobierno_0_1`, `desconfianza_poder_judicial_pct`, `restricciones_judiciales_ejecutivo_0_1`
- **Vacíos de datos:** EU Justice Scoreboard (percepción de independencia, solo UE). WJP sumado el 2026-12-20 (143 países, 2013-2026).

### 5. Imparcialidad y mecanismos de designación, evaluación y remoción de jueces
*Independencia y gobierno judicial*

- **A. Conceptualización.** Cómo se elige, evalúa y destituye a los jueces, y si esos mecanismos se usan con criterios técnicos o como herramienta política. Mide el 'gobierno de los jueces' visto desde la carrera: quien controla nombramientos y remociones controla la judicatura.
- **B. Variables y métricas.** De iure: Consejo de la Magistratura, su intervención en la nominación, cantidad de órganos que nominan y aprueban, destitución por 'insatisfacción general' (CCP). De facto: Purgas, ataques del gobierno, ampliación de cortes y rendición de cuentas judicial (V-Dem). Fórmulas y unidades: Diseño de iure: (consejo + consejo nomina + min(n.º nominan + n.º aprueban, 4)/4 - destitución discrecional) normalizado. Facto: promedio normalizado de v2jupurge, v2jupoatck, v2jupack, v2juaccnt. Compuesto con desglose.
- **C. Interpretación.** Favorable: Selección por concurso y mérito con participación de varios órganos, remoción solo por causas tasadas con debido proceso, sin purgas ni ampliaciones; jueces que sí responden por faltas graves. Desfavorable: Nombramientos discrecionales del ejecutivo, consejos dominados por el oficialismo, jueces interinos o subrogantes en masa, remociones masivas, ampliación de la corte. Referencias y estándares: Comisión de Venecia, Judicial Appointments (CDL-AD(2007)028): al menos la mitad del consejo elegida por los jueces; Consejo Consultivo de Jueces Europeos, Opinión 10 (2007); CIDH, Garantías para la independencia de las y los operadores de justicia (2013). Familias jurídicas: Common Law: comisiones de nombramiento (Reino Unido desde 2005) o nominación presidencial con acuerdo del Senado (EE. UU.). Civil Law: consejos de la magistratura (Italia, España, Francia, Argentina). La rendición de cuentas sin independencia degenera en disciplinamiento. Limitaciones: Los consejos pueden ser capturados (Polonia 2017). Más órganos no es siempre mejor si todos responden a la misma mayoría. V-Dem codifica purgas y ampliación por año: un solo evento pesa mucho.
- **D. Poder y gobernabilidad.** Revela el equilibrio entre independencia y rendición de cuentas. La ampliación de cortes y las purgas son las herramientas clásicas del autoritarismo competitivo; su ausencia es condición de previsibilidad para cualquier litigante con el Estado.
- **E. Evolución histórica.** 5 años: purgas y ataques (coyuntural, muy sensible a cambios de gobierno). 10 años: reformas del consejo. 20 años: profesionalización de la carrera. Señal temprana: ataques públicos del gobierno a jueces (v2jupoatck) suelen anticipar purgas en 1-3 años.
- **F. Fuentes.** V-Dem; CCP; Comisión de Venecia; consejos de la magistratura (concursos, sanciones); CEJA (Centro de Estudios de Justicia de las Américas).
- **Temporalidad:** adelantado
- **Variables en la base:** `ausencia_ampliacion_cortes_vdem`, `ausencia_ataques_gobierno_judicial_vdem`, `ausencia_purgas_judiciales_vdem`, `es_consejo_magistratura`, `es_consejo_nomina_corte_suprema`, `es_destitucion_jueces_discrecional`, `n_actores_aprobacion_corte_suprema`, `n_actores_nominacion_corte_suprema`, `rendicion_cuentas_judicial_vdem`
- **Vacíos de datos:** Porcentaje de jueces interinos o subrogantes; plazos de concursos; sanciones disciplinarias por año (consejos nacionales; CEPEJ para Europa).

### 6. Autarquía presupuestaria y gobierno del Poder Judicial
*Independencia y gobierno judicial*

- **A. Conceptualización.** Autonomía financiera y administrativa del Poder Judicial: si fija y ejecuta su presupuesto, si los salarios están protegidos y quién gobierna la administración de los tribunales. La asfixia presupuestaria es una forma silenciosa de dependencia.
- **B. Variables y métricas.** De iure: Salarios judiciales protegidos, fallos del máximo tribunal definitivos (CCP). De facto: Reformas judiciales del año (V-Dem: reducen o amplían competencias), corrupción judicial (V-Dem). Fórmulas y unidades: Indicador ideal: presupuesto judicial / gasto público total (%) y presupuesto judicial por habitante (USD PPA). Con lo disponible: índice de iure (salarios + definitividad) y facto (v2jureform, v2jucorrdc) normalizados.
- **C. Interpretación.** Favorable: Presupuesto estable por ley o fórmula, sin recortes discrecionales, con ejecución propia; reformas que amplían capacidades; corrupción judicial rara. Desfavorable: Recortes en represalia por fallos, salarios congelados o licuados por inflación, administración judicial en manos del ministerio de justicia sin garantías. Referencias y estándares: CEPEJ (Europa): presupuesto judicial medio ≈ 0,3 % del PIB y ~ 80 EUR por habitante (European judicial systems, ciclo 2024). Algunas constituciones fijan un piso (p. ej. Costa Rica 6 % del presupuesto ordinario, art. 177). Familias jurídicas: Modelo de ministerio de justicia que administra (Alemania, Francia) vs. consejo o corte que administra (Italia, América Latina). En Common Law es habitual la administración por agencias de tribunales (HM Courts & Tribunals Service). Limitaciones: No hay base mundial abierta de presupuesto judicial; el KPI queda débil fuera de Europa y América Latina. Mayor presupuesto no implica eficiencia.
- **D. Poder y gobernabilidad.** El control del presupuesto es una palanca del ejecutivo y del legislativo sobre los jueces. La autarquía sin control puede generar corporativismo: se evalúa junto con rendición de cuentas.
- **E. Evolución histórica.** 5 años: ejecución presupuestaria y salarios reales. 10 años: reformas de gobierno judicial. Señal temprana: recortes concentrados en tribunales que fallaron contra el gobierno.
- **F. Fuentes.** CCP; V-Dem; CEPEJ (European judicial systems, bienal); CEJA; leyes de presupuesto.
- **Temporalidad:** intermedio
- **Variables en la base:** `ausencia_corrupcion_judicial_vdem`, `es_fallos_corte_suprema_definitivos`, `es_salarios_judiciales_protegidos`, `reforma_judicial_vdem`, `wjp_ausencia_corrupcion_judicial_0_1`
- **Vacíos de datos:** Presupuesto judicial (% del gasto, por habitante) y jueces por 100.000 habitantes: CEPEJ (www.coe.int) y UNODC (dataunodc.un.org), ambos por habilitar.

### 7. Acceso efectivo a la justicia, defensa pública y litigiosidad
*Acceso a la justicia y eficiencia procesal*

- **A. Conceptualización.** Posibilidad real de las personas de llevar un conflicto ante un tribunal o autoridad y obtener respuesta: costos, distancia, información, asistencia letrada gratuita y confianza. Abarca la justicia civil y penal y la 'brecha de justicia' (necesidades legales no resueltas).
- **B. Variables y métricas.** De iure: Derecho a abogado y defensa pública gratuita (CCP). De facto: Acceso a la justicia para hombres y mujeres (V-Dem), denuncia de delitos a la policía (ODS 16.3.1), desconfianza en el poder judicial (CEPAL, ya en el proyecto). Fórmulas y unidades: Facto = promedio normalizado de acceso a la justicia V-Dem y tasa de denuncia; brecha de género = hombres - mujeres (vista). Indicadores ideales: defensores públicos por 100.000 hab.; % de la población con un problema legal que lo resolvió (WJP Global Insights on Access to Justice).
- **C. Interpretación.** Favorable: Defensa pública con presupuesto y autonomía, tasas judiciales bajas o exenciones, alta tasa de denuncia, sin brechas por género, zona o ingreso. Desfavorable: Justicia lejana, cara o en otro idioma; bajas tasas de denuncia (desconfianza), brechas grandes de género o territorio. Referencias y estándares: ODS 16.3 ('garantizar la igualdad de acceso a la justicia'); Reglas de Brasilia sobre acceso a la justicia de personas en condición de vulnerabilidad (2008, actualizadas 2018); Principios y directrices de la ONU sobre asistencia jurídica en la justicia penal (2012). WJP estima que 1.400 millones de personas tienen necesidades de justicia no resueltas (2019). Familias jurídicas: Civil Law: proceso más inquisitivo, menor costo de prueba, defensa pública institucional. Common Law: proceso adversarial más caro; peso del legal aid y de los honorarios de éxito. Limitaciones: Más litigiosidad puede reflejar acceso o conflictividad; baja denuncia puede ser desconfianza o baja victimización. Las encuestas de victimización son escasas y no comparables entre países.
- **D. Poder y gobernabilidad.** El acceso desigual convierte al derecho en un privilegio: quien no puede litigar no tiene derechos exigibles. Su déficit alimenta la justicia por mano propia y la conflictividad social.
- **E. Evolución histórica.** 5 años: tasas de denuncia y litigiosidad. 10 años: creación o fortalecimiento de defensorías. 20 años: reformas procesales (oralidad). Señal temprana: brecha de género o territorial creciente; caída de la denuncia junto con suba de homicidios.
- **F. Fuentes.** V-Dem; CCP; ONU (ODS 16.3.1, encuestas de victimización); WJP; UNODC; CEJA; defensorías públicas nacionales.
- **Temporalidad:** intermedio
- **Variables en la base:** `desconfianza_poder_judicial_pct`, `acceso_justicia_brecha_genero_vdem`, `acceso_justicia_hombres_vdem`, `acceso_justicia_mujeres_vdem`, `denuncia_robo_pct`, `denuncia_violencia_fisica_pct`, `es_defensa_publica_gratuita`, `es_derecho_abogado`, `indice_acceso_justicia_vdem_0_1`, `wjp_justicia_civil_accesible_asequible_0_1`, `wjp_justicia_civil_sin_discriminacion_0_1`
- **Vacíos de datos:** Defensores públicos y abogados por 100.000 hab. (UNODC CTS: el sitio no responde a este entorno); encuesta de necesidades legales del WJP; casos ingresados por 100 habitantes (CEPEJ, CEJA).

### 8. Duración efectiva de procesos civiles, comerciales y laborales
*Acceso a la justicia y eficiencia procesal*

- **A. Conceptualización.** Tiempo que tarda un proceso desde la demanda hasta la sentencia firme y su cobro. La demora es en sí una denegación de justicia (plazo razonable, art. 6 CEDH, art. 8 CADH) y un costo que cambia el valor de los derechos.
- **B. Variables y métricas.** De iure: (Se completa con KPI 9: gestión de casos y estructura procesal.) De facto: Tiempo total, tiempo de juicio y sentencia, de presentación y notificación; costo, honorarios y tasas (Doing Business, caso de disputa comercial estándar). Fórmulas y unidades: Tiempo total (días) = presentación y notificación + juicio y sentencia + ejecución. Costo (% del reclamo) = honorarios + tasas + ejecución. Indicador CEPEJ ideal: disposition time = (casos pendientes al cierre / casos resueltos) × 365. Simples.
- **C. Interpretación.** Favorable: Menos de 1 año hasta el cobro; costo < 20 % del monto reclamado. Desfavorable: Más de 3 años (1.095 días); costos que superan un tercio del reclamo. Referencias y estándares: Doing Business 2020: promedio OCDE de altos ingresos 589 días y 21,5 % del reclamo; América Latina 774 días y 31,4 %. TEDH: plazos superiores a ~3 años por instancia suelen considerarse irrazonables según complejidad (jurisprudencia de plazo razonable). Familias jurídicas: Common Law con case management fuerte (Singapur, Reino Unido) suele ser más rápido; Civil Law escrito tradicional más lento; las reformas a la oralidad acortan plazos en ambos. Limitaciones: Doing Business mide un caso hipotético en la ciudad comercial principal, con abogados encuestados: no es estadística judicial. Serie discontinuada en 2021 (datos hasta 2019) tras revisar irregularidades en ediciones 2018-2020; B-READY la reemplaza con otra metodología.
- **D. Poder y gobernabilidad.** La lentitud favorece al deudor y al litigante poderoso que puede esperar; induce acuerdos desventajosos y desalienta el uso de la justicia. También reduce la sanción efectiva al Estado incumplidor.
- **E. Evolución histórica.** 5 años: efectos de digitalización y pandemia. 10 años: reformas procesales. 20 años: cultura litigiosa. Señal temprana: crecimiento de pendientes (backlog) por encima de los resueltos.
- **F. Fuentes.** Banco Mundial, Doing Business (2004-2020, fuente 1 de la API); CEPEJ; EU Justice Scoreboard; CEJA; estadísticas de cortes supremas.
- **Temporalidad:** rezagado
- **Variables en la base:** `contratos_tiempo_juicio_pct_total`, `contratos_costo_pct_reclamo`, `contratos_honorarios_abogado_pct_reclamo`, `contratos_tasas_judiciales_pct_reclamo`, `contratos_tiempo_juicio_sentencia_dias`, `contratos_tiempo_presentacion_notificacion_dias`, `contratos_tiempo_total_dias`, `wjp_justicia_civil_sin_demoras_0_1`
- **Vacíos de datos:** Disposition time y clearance rate reales por materia (CEPEJ, por habilitar www.coe.int); B-READY 2024 (pilar Dispute Resolution) cuando se habilite su descarga; laboral no tiene base comparada.

### 9. Congestión judicial, tasa de resolución (clearance rate) y ejecución de sentencias
*Acceso a la justicia y eficiencia procesal*

- **A. Conceptualización.** Capacidad del sistema de resolver al menos tantos casos como ingresan y de hacer cumplir lo que decide. Un fallo que no se ejecuta es una promesa incumplida del Estado.
- **B. Variables y métricas.** De iure: Gestión de casos, automatización y estructura de tribunales (Doing Business, índices de buenas prácticas legales). De facto: Tiempo de ejecución de sentencia (DB), cumplimiento de fallos de la corte suprema (V-Dem), empresas que ven a los tribunales como restricción grave (Enterprise Surveys). Fórmulas y unidades: Clearance rate = casos resueltos / casos ingresados × 100 (CEPEJ). Ejecución = días de ejecución / días totales (vista contratos_tiempo_ejecucion_pct_total). Compuesto propuesto: clearance, pendientes por 100 hab., ejecución y cumplimiento de fallos.
- **C. Interpretación.** Favorable: Clearance ≥ 100 % sostenido; ejecución rápida; tribunales automatizados con gestión de casos. Desfavorable: Clearance < 95 % varios años (acumulación), sentencias contra el Estado que no se pagan, ejecución que dura más que el juicio. Referencias y estándares: CEPEJ: clearance rate de 100 % es el umbral de equilibrio; disposition time europeo de primera instancia civil ~ 240 días. Doing Business 2020: ejecución media mundial ~ 160 días. Familias jurídicas: Common Law: ejecución con oficiales de justicia privados o agencias (bailiffs) y desacato (contempt). Civil Law: ejecución judicial con oficiales públicos; mayor formalismo. Limitaciones: Sin estadística judicial comparada fuera de Europa y América Latina; DB es un caso tipo. Clearance > 100 % puede venir de archivar causas sin resolverlas.
- **D. Poder y gobernabilidad.** El incumplimiento de fallos por el propio Estado (sentencias previsionales, expropiaciones) mide su sometimiento a la ley; la congestión desplaza conflictos hacia arreglos informales.
- **E. Evolución histórica.** 5 años: acumulación de causas tras crisis (pandemia, crisis económicas que disparan litigios). 10 años: digitalización (expediente electrónico). Señal temprana: clearance < 100 % tres años seguidos.
- **F. Fuentes.** Doing Business; V-Dem; Enterprise Surveys (Banco Mundial); CEPEJ; CEJA; poderes judiciales.
- **Temporalidad:** rezagado (clearance) y adelantado (automatización, gestión)
- **Variables en la base:** `cumplimiento_fallos_corte_suprema_vdem`, `contratos_tiempo_juicio_pct_total`, `contratos_tiempo_ejecucion_pct_total`, `contratos_automatizacion_tribunales_0_4`, `contratos_estructura_tribunales_0_5`, `contratos_gestion_casos_0_6`, `contratos_tiempo_ejecucion_sentencia_dias`, `empresas_tribunales_restriccion_grave_pct`, `wjp_justicia_civil_ejecucion_efectiva_0_1`
- **Vacíos de datos:** Clearance rate y pendientes por 100 habitantes (CEPEJ, por habilitar); pago de sentencias contra el Estado (presupuestos nacionales).

### 10. Exigibilidad y cumplimiento efectivo de contratos
*Derecho civil, patrimonial y contractual*

- **A. Conceptualización.** Probabilidad de que un contrato se cumpla o, si no, de que un tribunal lo haga cumplir a costo y tiempo razonables. Es la base del intercambio impersonal (North): sin ella, solo se contrata con quien se conoce.
- **B. Variables y métricas.** De iure: Calidad de los procesos judiciales (índice 0-18 de Doing Business). De facto: Trámites, tiempo y costo (KPI 8), corrupción del sector público (V-Dem), WGI RL. Fórmulas y unidades: Compuesto: 40 % calidad de procesos (0-18 → 0-100), 40 % tiempo y costo normalizados (KPI 8), 20 % ausencia de corrupción. Escala 0-100.
- **C. Interpretación.** Favorable: Procesos con calidad ≥ 12/18, tiempo < 1 año y costo < 20 %, poca corrupción. Desfavorable: Calidad < 6/18, ejecución incierta, sobornos para acelerar o torcer fallos. Referencias y estándares: UNIDROIT, Principios sobre los contratos comerciales internacionales (2016); Doing Business 2020: mejor práctica en calidad 18/18; puntaje medio mundial ≈ 8,8. Familias jurídicas: Common Law: amplia libertad contractual, remedios en dinero, ejecución específica excepcional. Civil Law: buena fe objetiva y normas supletorias de códigos; ejecución específica como regla. La eficacia depende más del tribunal que de la familia. Limitaciones: Doing Business evalúa contratos comerciales entre empresas en la ciudad principal; no cubre consumidores, Estado ni zonas rurales.
- **D. Poder y gobernabilidad.** Cuando el contrato no es exigible, los actores con poder (económico o político) imponen condiciones; la previsibilidad se reemplaza por relaciones personales o protección política.
- **E. Evolución histórica.** 5 años: reformas procesales comerciales. 10 años: tribunales comerciales especializados. Señal temprana: aumento de cláusulas de arbitraje extranjero (huida de la jurisdicción local).
- **F. Fuentes.** Doing Business; V-Dem; WGI; WJP factor 7 (justicia civil); Enterprise Surveys.
- **Temporalidad:** rezagado
- **Variables en la base:** `indice_estado_derecho`, `contratos_calidad_procesos_judiciales_0_18`, `contratos_tramites_n`, `indice_corrupcion_sector_publico_vdem_0_1`, `wjp_justicia_civil_0_1`, `wjp_justicia_civil_sin_corrupcion_0_1`
- **Vacíos de datos:** Serie posterior a 2019: B-READY 2024-2026 (Banco Mundial); el WJP 7 la cubre desde 2013 como percepción.

### 11. Seguridad registral y certeza de derechos de propiedad
*Derecho civil, patrimonial y contractual*

- **A. Conceptualización.** Grado en que la titularidad de inmuebles (y bienes registrables) está documentada, es pública, confiable y oponible, y en que el Estado respeta la propiedad. Mide la certeza sobre quién es dueño de qué y la protección frente a expropiaciones arbitrarias.
- **B. Variables y métricas.** De iure: Derecho constitucional de propiedad, indemnización en la expropiación (CCP); igualdad de acceso (DB). De facto: Calidad de la administración de tierras y sus componentes (infraestructura, transparencia, cobertura, disputas), tiempo, costo y trámites del registro (DB); derechos de propiedad (V-Dem, CPIA); tenencia documentada (ODS 1.4.2). Fórmulas y unidades: Índice de calidad de la administración de tierras 0-30 = infraestructura (0-8) + transparencia (0-6) + cobertura (0-8) + disputas (0-8) + igualdad (-2-0). Compuesto propuesto: 50 % calidad, 25 % derechos de propiedad V-Dem, 25 % tiempo y costo (inversos).
- **C. Interpretación.** Favorable: Registro y catastro digitalizados, vinculados y con cobertura total; transferencia en días a costo bajo; propiedad respetada; mayoría de adultos con títulos. Desfavorable: Cobertura parcial (tierras sin registrar), superposición de títulos, conflictos de tierra sin resolver, expropiaciones sin indemnización. Referencias y estándares: Doing Business 2020: mejor puntaje en calidad 30 (pocos países ≥ 25); promedio mundial ≈ 14. Directrices Voluntarias de la FAO sobre la Gobernanza Responsable de la Tenencia (2012). ODS 1.4.2. Familias jurídicas: Registro de derechos con fe pública (sistema Torrens, Alemania, España) vs. registro de documentos (Francia, EE. UU. con seguro de título). El primero da más certeza estatal; el segundo traslada el riesgo al mercado de seguros. Limitaciones: DB mide un inmueble urbano en la ciudad principal; la informalidad rural queda afuera. La encuesta ODS 1.4.2 cubre pocos países.
- **D. Poder y gobernabilidad.** Sin seguridad registral, la propiedad depende del poder de hecho (ocupación, violencia, conexiones). La expropiación arbitraria es un indicador clásico de captura del Estado.
- **E. Evolución histórica.** 5 años: digitalización de registros. 10 años: catastros multifinalitarios y programas de titulación. 20 años: formalización de la tenencia. Señal temprana: aumento de conflictos de tierras y expropiaciones sin indemnización.
- **F. Fuentes.** Doing Business; V-Dem; CPIA (Banco Mundial); ONU (ODS 1.4.2, vía OWID); CCP; Prindex (encuesta de percepción de seguridad de tenencia).
- **Temporalidad:** estructural
- **Variables en la base:** `cpia_derechos_propiedad_1_6`, `derechos_tierra_documentados_pct`, `es_derecho_propiedad_constitucional`, `es_expropiacion_con_indemnizacion`, `indice_derechos_propiedad_vdem_0_1`, `registro_propiedad_calidad_administracion_tierras_0_30`, `registro_propiedad_cobertura_geografica_0_8`, `registro_propiedad_confiabilidad_infraestructura_0_8`, `registro_propiedad_costo_pct_valor`, `registro_propiedad_igualdad_acceso_menos2_0`, `registro_propiedad_resolucion_disputas_0_8`, `registro_propiedad_tiempo_dias`, `registro_propiedad_tramites_n`, `registro_propiedad_transparencia_0_6`, `wjp_sin_expropiacion_sin_indemnizacion_0_1`
- **Vacíos de datos:** Prindex (percepción de inseguridad de la tenencia, 140 países); International Property Rights Index; B-READY.

### 12. Eficacia de regímenes de insolvencia, concursos y garantías
*Derecho civil, patrimonial y contractual*

- **A. Conceptualización.** Capacidad del derecho concursal y de garantías de resolver la insolvencia de forma ordenada: preservar empresas viables, liquidar rápido las inviables, respetar la prelación de acreedores y proteger a minoritarios.
- **B. Variables y métricas.** De iure: Solidez del marco de insolvencia (0-16), derechos legales de garantías (0-12), protección de minoritarios (DB). De facto: Tasa de recupero, tiempo, costo y resultado (empresa en marcha vs. venta por partes) (DB). Fórmulas y unidades: Recupero (centavos por dólar) = valor presente de lo cobrado por acreedores garantizados, neto de costos y tiempo. Compuesto DB original: 50 % recupero + 50 % solidez. Escala 0-100.
- **C. Interpretación.** Favorable: Recupero > 70 centavos, proceso < 1,5 años, empresa continúa, marco ≥ 12/16. Desfavorable: Recupero < 20 centavos, procesos > 4 años, liquidación por partes, marco débil. Referencias y estándares: Doing Business 2020: OCDE altos ingresos recupero ≈ 70,2 centavos, 1,7 años; América Latina ≈ 31 centavos, 2,9 años. Guía Legislativa de la CNUDMI sobre el Régimen de la Insolvencia (2004); Principios del Banco Mundial (ICR Principles, 2021). Familias jurídicas: Common Law (Chapter 11 EE. UU., schemes británicos): orientación a la reorganización y al acreedor. Civil Law: tradición más protectora del deudor o del empleo, con mayor intervención judicial. Limitaciones: Caso hipotético de un hotel en la ciudad principal; no refleja insolvencia de personas ni pymes rurales.
- **D. Poder y gobernabilidad.** Regímenes débiles trasladan el costo del fracaso a acreedores y trabajadores, encarecen el crédito y facilitan el vaciamiento de empresas. La protección de minoritarios mide cuánto controlan los insiders.
- **E. Evolución histórica.** 5 años: reformas concursales poscrisis. 10 años: tribunales especializados. Señal temprana: suba de concursos junto con caída del recupero.
- **F. Fuentes.** Doing Business; CNUDMI; Banco Mundial (ICR); B-READY (pilar Business Insolvency).
- **Temporalidad:** rezagado
- **Variables en la base:** `garantias_derechos_legales_0_12`, `insolvencia_continuidad_empresa`, `insolvencia_costo_pct_patrimonio`, `insolvencia_solidez_marco_0_16`, `insolvencia_tasa_recupero_centavos_dolar`, `insolvencia_tiempo_anios`, `minoritarios_facilidad_demandas_0_10`, `minoritarios_proteccion_0_50`
- **Vacíos de datos:** Serie posterior a 2019 (B-READY, por habilitar); estadísticas nacionales de concursos.

### 13. Legalidad, previsibilidad y estabilidad regulatoria
*Derecho administrativo y control estatal*

- **A. Conceptualización.** Sujeción de la administración a la ley (principio de legalidad), imparcialidad en su aplicación, mérito en el servicio civil y estabilidad de las reglas sectoriales. Mide si la regulación es un marco estable o una herramienta discrecional.
- **B. Variables y métricas.** De iure: Servicio civil meritocrático, agencias regulatorias independientes, tribunales contencioso-administrativos (CCP). De facto: Administración imparcial, meritocracia en la administración (V-Dem), respeto del ejecutivo a la constitución, leyes predecibles (V-Dem), calidad regulatoria y efectividad del gobierno (WGI, ya en el proyecto). Fórmulas y unidades: Compuesto: promedio normalizado de v2clrspct, v2stcritrecadm, v2cltrnslw y WGI RQ; capa de iure separada.
- **C. Interpretación.** Favorable: Administración profesional, reglas estables con consulta pública y análisis de impacto, control judicial de actos administrativos. Desfavorable: Cambios regulatorios sorpresivos, aplicación selectiva, funcionarios designados por lealtad, agencias capturadas. Referencias y estándares: OCDE, Recommendation on Regulatory Policy and Governance (2012) e iREG; Carta Iberoamericana de la Función Pública (CLAD 2003); Banco Mundial, Global Indicators of Regulatory Governance. Familias jurídicas: Civil Law: derecho administrativo codificado y jurisdicción contencioso-administrativa separada (modelo francés). Common Law: control por tribunales ordinarios y judicial review de agencias; doctrina de deferencia (Chevron, revocada en 2024 por Loper Bright en EE. UU.). Limitaciones: WGI RQ mide sobre todo amistad con el mercado; la imparcialidad V-Dem es juicio experto.
- **D. Poder y gobernabilidad.** Regulación imprevisible = poder discrecional del gobierno sobre empresas y ciudadanos; facilita la captura regulatoria y el clientelismo.
- **E. Evolución histórica.** 5 años: cambios en v2clrspct tras cambios de gobierno. 10 años: reformas del servicio civil. Señal temprana: despidos masivos o designaciones políticas en agencias técnicas.
- **F. Fuentes.** V-Dem; CCP; WGI; OCDE iREG; Banco Mundial GIRG.
- **Temporalidad:** intermedio
- **Variables en la base:** `ejecutivo_respeta_constitucion_vdem`, `leyes_transparentes_aplicacion_predecible_vdem`, `administracion_publica_imparcial_vdem`, `es_agencias_regulatorias_independientes`, `es_servicio_civil_meritocratico`, `es_tribunales_contencioso_administrativos`, `meritocracia_administracion_vdem`, `wjp_cumplimiento_regulatorio_0_1`, `wjp_debido_proceso_administrativo_0_1`, `wjp_procedimientos_admin_sin_demora_0_1`, `wjp_regulacion_sin_influencia_indebida_0_1`, `wjp_regulaciones_aplicadas_0_1`, `calidad_regulatoria`, `efectividad_gobierno`
- **Vacíos de datos:** Banco Mundial Global Indicators of Regulatory Governance (consulta pública, análisis de impacto); WJP factor 6 (cumplimiento regulatorio).

### 14. Transparencia y competencia en contratación pública
*Derecho administrativo y control estatal*

- **A. Conceptualización.** Grado en que las compras del Estado se adjudican por procedimientos abiertos, competitivos y publicados, sin sobornos ni direccionamiento.
- **B. Variables y métricas.** De iure: (Ley de compras, portal y estándar de datos abiertos: no hay base global codificada.) De facto: Empresas que esperan dar regalos para obtener un contrato y valor del regalo (Enterprise Surveys); malversación en el ejecutivo (V-Dem). Fórmulas y unidades: Indicadores ideales: % de licitaciones con un solo oferente (single bidding), % adjudicado por procedimiento abierto, plazo medio de adjudicación, % publicado en formato OCDS. Con lo disponible: promedio normalizado de regalos esperados (inverso) y v2exembez.
- **C. Interpretación.** Favorable: < 10 % de empresas esperan pagar; licitaciones abiertas con varios oferentes y datos abiertos. Desfavorable: > 30 % de empresas esperan pagar; contrataciones directas por emergencia; un solo oferente en la mayoría de los procesos. Referencias y estándares: Convención de la ONU contra la Corrupción (UNCAC) art. 9; Ley Modelo de la CNUDMI sobre Contratación Pública (2011); Acuerdo sobre Contratación Pública de la OMC; Open Contracting Data Standard (OCDS); Single Market Scoreboard de la UE (single bidding < 10 % = bueno). Familias jurídicas: La familia jurídica importa poco: la diferencia está en la publicidad de datos y en el control (tribunales de cuentas en Civil Law; inspectores generales y False Claims Act en Common Law). Limitaciones: Enterprise Surveys tiene rondas espaciadas y no cubre países de altos ingresos sistemáticamente. Percepción de sobornos no es incidencia medida.
- **D. Poder y gobernabilidad.** La contratación es el principal canal de renta estatal hacia privados: su opacidad financia redes políticas y captura del Estado.
- **E. Evolución histórica.** 5 años: emergencias que justifican compras directas (pandemia). 10 años: portales y OCDS. Señal temprana: aumento de contrataciones directas y de un solo oferente.
- **F. Fuentes.** Enterprise Surveys (Banco Mundial); V-Dem; Open Contracting Partnership; Opentender (UE); Global Data Barometer.
- **Temporalidad:** adelantado
- **Variables en la base:** `ausencia_malversacion_ejecutivo_vdem`, `empresas_regalo_contrato_publico_pct`, `empresas_valor_regalo_contrato_pct`
- **Vacíos de datos:** Single bidding y procedimientos abiertos (Opentender, portales OCDS); Global Data Barometer; requieren habilitar sus sitios.

### 15. Eficacia del control administrativo, auditorías y responsabilidad del Estado
*Derecho administrativo y control estatal*

- **A. Conceptualización.** Capacidad de los órganos de control (legislativo, entidades fiscalizadoras, defensor del pueblo, justicia) de detectar irregularidades del ejecutivo y producir consecuencias, y de que el Estado responda por los daños que causa.
- **B. Variables y métricas.** De iure: Defensor del Pueblo (CCP). De facto: Control del legislativo sobre el ejecutivo, investigaciones legislativas, rendición de cuentas horizontal (V-Dem); CPIA transparencia; satisfacción con servicios públicos (ODS 16.6.2); restricciones legislativas y voz y rendición de cuentas (ya en el proyecto). Fórmulas y unidades: Compuesto: promedio normalizado de v2lgotovst, v2lginvstp y v2x_horacc; ideal: Open Budget Survey, pilar supervisión (0-100) y % de recomendaciones de auditoría implementadas.
- **C. Interpretación.** Favorable: Entidad fiscalizadora independiente que publica informes, legislativo que investiga, condenas al Estado que se pagan. Desfavorable: Informes de auditoría secretos o sin consecuencias, comisiones investigadoras bloqueadas. Referencias y estándares: Declaración de Lima (INTOSAI 1977) y de México (2007) sobre independencia de las EFS; Open Budget Survey: supervisión 'adecuada' ≥ 61/100. Familias jurídicas: Tribunales de cuentas con funciones jurisdiccionales (Francia, España, Italia, Brasil) vs. auditor general dependiente del parlamento (Westminster). Limitaciones: La medición de facto es experta; no hay base global de recomendaciones implementadas.
- **D. Poder y gobernabilidad.** Es la rendición de cuentas horizontal (O'Donnell): sin control efectivo el ejecutivo actúa sin costos; su debilitamiento precede al de la independencia judicial en muchos casos.
- **E. Evolución histórica.** 5 años: bloqueos de comisiones y auditorías. 10 años: reformas de EFS. Señal temprana: remoción de auditores o recortes a la EFS.
- **F. Fuentes.** V-Dem; CCP; CPIA; ONU (ODS 16.6.2); Open Budget Survey (International Budget Partnership); INTOSAI.
- **Temporalidad:** adelantado
- **Variables en la base:** `restricciones_legislativas_ejecutivo_0_1`, `efectividad_gobierno`, `control_legislativo_ejecutivo_vdem`, `cpia_transparencia_rendicion_1_6`, `es_defensor_pueblo`, `indice_presupuesto_abierto_obs_0_100`, `investigaciones_legislativas_vdem`, `rendicion_cuentas_horizontal_vdem`, `satisfaccion_servicios_publicos_pct`, `supervision_efs_presupuesto_obs_0_100`, `supervision_legislativa_presupuesto_obs_0_100`, `wjp_control_auditoria_independiente_0_1`, `wjp_limites_legislativos_al_gobierno_0_1`, `wjp_mecanismos_reclamo_0_1`, `voz_rendicion_cuentas`
- **Vacíos de datos:** SAI PMF de INTOSAI (no comparable entre países). Open Budget Survey sumado el 2026-12-20 (128 países, bienal 2006-2025).

### 16. Eficacia de la investigación penal y tasa de impunidad
*Justicia penal y garantías*

- **A. Conceptualización.** Capacidad del sistema penal (policía, fiscalía, tribunales) de esclarecer delitos y sancionar a sus autores. La impunidad es la proporción de delitos sin respuesta penal.
- **B. Variables y métricas.** De iure: (Código procesal acusatorio, autonomía de la fiscalía: sin base global codificada.) De facto: Homicidios intencionales por 100.000 (resultado), víctimas de trata detectadas, ausencia de asesinatos políticos (V-Dem). Fórmulas y unidades: Impunidad en homicidios = 1 - (personas condenadas por homicidio / víctimas de homicidio). Índice Global de Impunidad (UDLAP): compuesto de estructura y funcionamiento. Con lo disponible: homicidios (resultado) y detección de trata.
- **C. Interpretación.** Favorable: Homicidios < 2 por 100.000; más del 60 % de los homicidios con condena. Desfavorable: Homicidios > 20 por 100.000; menos del 20 % con condena; asesinatos políticos impunes. Referencias y estándares: UNODC, Global Study on Homicide (media mundial ≈ 5,8 por 100.000 en 2021; Europa ≈ 2,2; América ≈ 15). OMS considera epidemia > 10 por 100.000. UNODC estima ~43 condenas por 100 homicidios a nivel mundial (las Américas ~24). Familias jurídicas: Sistemas acusatorios (Common Law y reformas latinoamericanas) vs. inquisitivos: lo que mide la eficacia es la capacidad investigativa, no el modelo. Limitaciones: El homicidio es el delito mejor registrado; los demás tienen cifra negra alta. Más víctimas de trata detectadas puede reflejar mejor detección.
- **D. Poder y gobernabilidad.** La impunidad selectiva (castiga a unos, protege a otros) es un indicador de captura del sistema penal; la impunidad generalizada erosiona la legitimidad del Estado y alimenta la violencia privada.
- **E. Evolución histórica.** 5 años: homicidios y esclarecimiento (coyuntural: crimen organizado). 10 años: reformas procesales penales. Señal temprana: suba de homicidios con caída de condenas.
- **F. Fuentes.** UNODC (vía Banco Mundial y OWID); V-Dem; Índice Global de Impunidad (UDLAP); fiscalías y poderes judiciales.
- **Temporalidad:** rezagado
- **Variables en la base:** `ausencia_asesinatos_politicos_vdem`, `homicidios_intencionales_x100k`, `victimas_trata_detectadas`, `wjp_conflicto_civil_limitado_0_1`, `wjp_delito_controlado_0_1`, `wjp_investigacion_penal_efectiva_0_1`, `wjp_justicia_penal_0_1`, `wjp_juzgamiento_penal_oportuno_0_1`, `wjp_orden_seguridad_0_1`, `wjp_violencia_no_aceptada_0_1`
- **Vacíos de datos:** Condenados por homicidio por 100 víctimas y personas en contacto formal con el sistema penal (UNODC CTS: el sitio no responde a este entorno).

### 17. Debido proceso, presunción de inocencia y abuso de prisión preventiva
*Justicia penal y garantías*

- **A. Conceptualización.** Respeto de las garantías del imputado (defensa, juicio justo, plazo razonable, presunción de inocencia, prohibición de tortura) y uso excepcional de la prisión preventiva.
- **B. Variables y métricas.** De iure: Presunción de inocencia, juicio justo, juicio rápido, libertad durante el proceso, regulación de la prueba (CCP). De facto: Presos sin condena (ODS 16.3.2) y en prisión preventiva (World Prison Brief), ausencia de tortura (V-Dem), Freedom House F. Fórmulas y unidades: Presos sin condena (%) = detenidos sin sentencia / población penal × 100. Brecha ley-práctica = garantías escritas (0-1) - (1 - presos sin condena / 100) (vista). Compuesto.
- **C. Interpretación.** Favorable: Presos sin condena < 20 %; garantías escritas y aplicadas; sin tortura. Desfavorable: Presos sin condena > 50 % (la prisión preventiva funciona como pena anticipada); confesiones bajo coacción. Referencias y estándares: Reglas de Tokio (ONU, 1990) sobre medidas no privativas; CIDH, Informe sobre el uso de la prisión preventiva en las Américas (2013): excepcionalidad. Media mundial ≈ 30 % (World Prison Brief, World Pre-trial/Remand Imprisonment List). Familias jurídicas: Common Law: fianza (bail) y jurado; Civil Law: juez de garantías y plazos máximos legales. América Latina reformó hacia el sistema acusatorio sin bajar siempre la preventiva. Limitaciones: Los porcentajes dependen de la duración de las condenas y de cómo se cuentan los procesados con sentencia no firme.
- **D. Poder y gobernabilidad.** El abuso de la preventiva y la tortura afectan sobre todo a pobres y minorías; el debido proceso es la frontera entre persecución penal y persecución política.
- **E. Evolución histórica.** 5 años: leyes de 'mano dura' y emergencias de seguridad. 10 años: reformas procesales. Señal temprana: suba de presos sin condena con población carcelaria en alza.
- **F. Fuentes.** ONU (ODS 16.3.2); World Prison Brief (ICPR, vía OWID); V-Dem; CCP; Freedom House; CIDH; Comité contra la Tortura.
- **Temporalidad:** intermedio
- **Variables en la base:** `estado_derecho_freedom_house_0_16`, `brecha_debido_proceso_iure_facto`, `garantias_penales_constitucion_0_6`, `presos_sin_condena_x100k`, `ausencia_tortura_vdem`, `es_juicio_justo`, `es_juicio_rapido`, `es_libertad_durante_proceso`, `es_presuncion_inocencia`, `es_regulacion_prueba`, `presos_prision_preventiva_wpb_pct`, `presos_sin_condena_pct`, `wjp_debido_proceso_0_1`, `wjp_debido_proceso_acusado_0_1`, `wjp_justicia_penal_imparcial_0_1`, `wjp_justicia_penal_sin_corrupcion_0_1`
- **Vacíos de datos:** Duración media de la prisión preventiva.

### 18. Capacidad penitenciaria, hacinamiento y reinserción
*Justicia penal y garantías*

- **A. Conceptualización.** Relación entre población carcelaria y capacidad, condiciones de detención y capacidad de reinserción. La cárcel es el último eslabón del sistema penal y el lugar donde el Estado tiene control total sobre la persona.
- **B. Variables y métricas.** De iure: Registro público de personas detenidas (CCP). De facto: Presos por 100.000 hab. y nivel de ocupación (World Prison Brief). Fórmulas y unidades: Ocupación (%) = población penal / capacidad oficial × 100; hacinamiento crítico si > 120 % (vista es_hacinamiento_critico). Tasa de encarcelamiento = presos × 100.000 / población.
- **C. Interpretación.** Favorable: Ocupación ≤ 100 %; tasa de encarcelamiento moderada; programas de trabajo y educación. Desfavorable: Ocupación > 120 %; autogobierno de los presos; muertes bajo custodia; reincidencia alta. Referencias y estándares: Reglas Nelson Mandela (ONU, 2015); Comité Europeo para la Prevención de la Tortura: > 120 % = hacinamiento crítico. Tasa mundial ≈ 140 por 100.000 (World Prison Brief, 13.ª edición). Familias jurídicas: Common Law (EE. UU.) con tasas muy altas por penas largas y negociación de culpabilidad; Europa continental con penas más cortas y alternativas. Limitaciones: La capacidad oficial la define cada Estado (criterios distintos); la reincidencia no se mide de forma comparable.
- **D. Poder y gobernabilidad.** El hacinamiento genera gobierno criminal dentro de las cárceles (control de pandillas) que se extiende afuera; las violaciones masivas generan condenas internacionales.
- **E. Evolución histórica.** 5 años: crecimiento de la población penal tras leyes punitivas. 10 años: construcción de plazas. Señal temprana: ocupación en alza > 5 puntos por año.
- **F. Fuentes.** World Prison Brief (ICPR, vía OWID); UNODC; CCP; comités de prevención de la tortura.
- **Temporalidad:** rezagado
- **Variables en la base:** `presos_sin_condena_x100k`, `es_hacinamiento_critico`, `es_parte_protocolo_contra_tortura`, `es_registro_publico_presos`, `ocupacion_carcelaria_pct`, `presos_x100k`, `wjp_sistema_penitenciario_efectivo_0_1`
- **Vacíos de datos:** Reincidencia, muertes bajo custodia, presos por personal penitenciario (UNODC CTS, por habilitar; World Prison Brief directo).

### 19. Independencia y eficacia de fiscalías anticorrupción
*Integridad, corrupción y compliance*

- **A. Conceptualización.** Capacidad del Estado de investigar y sancionar la corrupción de alto nivel mediante fiscalías o agencias independientes, y nivel de corrupción en los tres poderes.
- **B. Variables y métricas.** De iure: Comisión anticorrupción y Procurador General con rango constitucional (CCP). De facto: Soborno y malversación en el ejecutivo, corrupción legislativa y judicial (V-Dem); IPC de Transparencia Internacional; prevalencia de soborno (ODS 16.5.1, 16.5.2); control de la corrupción WGI (ya en el proyecto). Fórmulas y unidades: Compuesto de corrupción por poder (ejecutivo, legislativo, judicial) normalizado 0-100; indicador ideal de eficacia: condenas por corrupción / investigaciones abiertas.
- **C. Interpretación.** Favorable: IPC > 70; soborno < 5 %; agencias independientes con condenas a altos funcionarios. Desfavorable: IPC < 30; agencias capturadas o disueltas; corrupción judicial alta. Referencias y estándares: UNCAC arts. 6 y 36 (órganos especializados independientes); Principios de Yakarta para agencias anticorrupción (2012). IPC 2024: media mundial 43. Familias jurídicas: No depende de la familia jurídica; sí del modelo de fiscalía (autónoma vs. dependiente del ejecutivo) y de figuras como la colaboración eficaz y la responsabilidad penal de empresas. Limitaciones: El IPC mide percepción; los escándalos aumentan la percepción aun cuando la lucha anticorrupción mejora.
- **D. Poder y gobernabilidad.** Agencias anticorrupción pueden usarse contra opositores (persecución selectiva). La impunidad de la corrupción de alto nivel es el indicador más directo de captura del Estado.
- **E. Evolución histórica.** 5 años: grandes casos (Lava Jato) y reacciones (disolución de la CICIG 2019). 10 años: creación de agencias. Señal temprana: remoción del fiscal o cambios a la ley de la fiscalía.
- **F. Fuentes.** V-Dem; Transparencia Internacional (vía OWID); ONU (ODS 16.5); Enterprise Surveys; CCP; Mecanismo de examen de la UNCAC; GRECO (Consejo de Europa); MESICIC (OEA).
- **Temporalidad:** intermedio
- **Variables en la base:** `ausencia_corrupcion_judicial_vdem`, `wjp_ausencia_corrupcion_judicial_0_1`, `ausencia_corrupcion_legislativa_vdem`, `ausencia_soborno_ejecutivo_vdem`, `empresas_soborno_incidencia_pct`, `es_comision_anticorrupcion_constitucional`, `es_procurador_general_constitucional`, `indice_corrupcion_ejecutivo_vdem_0_1`, `indice_percepcion_corrupcion_ti_0_100`, `soborno_prevalencia_pct`, `wjp_ausencia_corrupcion_0_1`, `wjp_ausencia_corrupcion_ejecutivo_0_1`, `wjp_ausencia_corrupcion_legislativo_0_1`, `wjp_ausencia_corrupcion_policia_fuerzas_0_1`, `wjp_sancion_funcionarios_mala_conducta_0_1`, `indice_corrupcion_politica_vdem_0_1`, `indice_control_corrupcion`
- **Vacíos de datos:** Condenas por corrupción y casos de alto nivel (no hay base comparada); informes GRECO y MESICIC por país.

### 20. Efectividad del marco antilavado (ALA/CFT) y extinción de dominio
*Integridad, corrupción y compliance*

- **A. Conceptualización.** Cumplimiento técnico de las 40 Recomendaciones del GAFI y efectividad de los 11 resultados inmediatos (detección, investigación, decomiso), más la existencia de extinción de dominio o decomiso sin condena.
- **B. Variables y métricas.** De iure: Calificaciones de cumplimiento técnico del GAFI (C, LC, PC, NC); ley de extinción de dominio. De facto: Calificaciones de efectividad del GAFI (alto, sustancial, moderado, bajo); Basel AML Index; inclusión en listas gris o negra. Fórmulas y unidades: Cumplimiento técnico = % de recomendaciones C o LC; efectividad = % de resultados inmediatos altos o sustanciales; Basel AML Index 0-10 (más = más riesgo).
- **C. Interpretación.** Favorable: ≥ 80 % de recomendaciones C/LC y ≥ 6 de 11 resultados sustanciales; fuera de listas. Desfavorable: Lista gris (seguimiento reforzado) o negra; efectividad baja en investigación y decomiso. Referencias y estándares: Recomendaciones del GAFI (2012, actualizadas); Convenciones de Viena (1988), Palermo (2000) y Mérida (2003). Familias jurídicas: Common Law: decomiso civil (civil forfeiture) arraigado. Civil Law: decomiso penal con condena; América Latina adoptó la extinción de dominio (Colombia 1996, Argentina 2019). Limitaciones: Evaluaciones mutuas cada ~10 años: fotos espaciadas. El Basel AML Index combina corrupción y transparencia fiscal.
- **D. Poder y gobernabilidad.** Sin control del lavado, el crimen organizado y la corrupción financian política; la lista gris tiene costos de reputación y financieros.
- **E. Evolución histórica.** 5 años: entradas y salidas de la lista gris. 10 años: rondas de evaluación mutua. Señal temprana: deterioro en el seguimiento posevaluación.
- **F. Fuentes.** GAFI / FATF (evaluaciones mutuas y calificaciones consolidadas); GAFILAT; Basel Institute on Governance (Basel AML Index).
- **Temporalidad:** intermedio
- **Variables en la base:** ``
- **Vacíos de datos:** Todo el KPI: www.fatf-gafi.org rechaza la descarga aun habilitado (403) e index.baselgovernance.org exige cuenta registrada. Cargar a mano la lista gris/negra del GAFI.

### 21. Protección de denunciantes y regulación de lobbies y conflictos de interés
*Integridad, corrupción y compliance*

- **A. Conceptualización.** Normas e instituciones que permiten denunciar irregularidades sin represalias, que hacen visibles los intereses que influyen en decisiones públicas y que obligan a declarar patrimonio y conflictos de interés.
- **B. Variables y métricas.** De iure: Declaración patrimonial de legisladores y derecho de acceso a la información en la constitución (CCP); garantías de acceso a la información (ODS 16.10.2). De facto: (Uso efectivo de canales de denuncia, registros de lobby consultables: sin base comparada.) Fórmulas y unidades: Índice de iure = acceso a la información + declaración patrimonial + ley de denunciantes + registro de lobby (0-4). Facto ideal: RTI Rating (0-150) y solicitudes de información respondidas en plazo.
- **C. Interpretación.** Favorable: Ley de denunciantes con protección laboral y canales anónimos; registro de lobby público; declaraciones patrimoniales verificadas y publicadas. Desfavorable: Sin ley o con ley que no protege; represalias a denunciantes; declaraciones secretas. Referencias y estándares: UNCAC arts. 8, 13 y 33; Directiva (UE) 2019/1937 sobre protección de denunciantes; OCDE, Recommendation on Transparency and Integrity in Lobbying (2010, revisada 2024); RTI Rating (Access Info Europe y CLD). Familias jurídicas: Common Law pionero en whistleblowing (EE. UU., Reino Unido) y lobby registrado; Civil Law con avances recientes por la directiva europea y la Ley Modelo Interamericana. Limitaciones: La existencia de la ley dice poco de su aplicación; casi no hay indicadores de facto.
- **D. Poder y gobernabilidad.** Mide cuánto se puede conocer y cuestionar la influencia privada sobre el Estado; su ausencia favorece la captura regulatoria.
- **E. Evolución histórica.** 5 años: transposición de la directiva europea y leyes de acceso. 10 años: consolidación de oficinas de ética. Señal temprana: represalias públicas a denunciantes o periodistas.
- **F. Fuentes.** CCP; ONU (ODS 16.10.2, vía OWID); RTI Rating; OCDE; Transparency International.
- **Temporalidad:** adelantado
- **Variables en la base:** `indice_presupuesto_abierto_obs_0_100`, `satisfaccion_servicios_publicos_pct`, `es_declaracion_patrimonial_legisladores`, `es_derecho_acceso_informacion_constitucional`, `es_garantias_acceso_informacion`, `participacion_publica_presupuesto_obs_0_100`, `wjp_derecho_informacion_0_1`, `wjp_gobierno_abierto_0_1`
- **Vacíos de datos:** RTI Rating (www.rti-rating.org no responde a este entorno) y leyes de denunciantes y lobby (OCDE).

### 22. Cumplimiento de garantías constitucionales y recursos de amparo/hábeas corpus
*Derechos humanos y tutela efectiva*

- **A. Conceptualización.** Existencia y eficacia de los recursos rápidos para proteger derechos (amparo, hábeas corpus, tutela), de instituciones de derechos humanos y respeto real de la integridad física y las libertades civiles.
- **B. Variables y métricas.** De iure: Hábeas corpus, amparo, comisión de derechos humanos, acción pública (CCP); institución nacional de derechos humanos acreditada (Principios de París). De facto: Libertades civiles e integridad física (V-Dem), Freedom House libertades civiles. Fórmulas y unidades: Garantías escritas 0-6 (vista garantias_penales_constitucion_0_6) + institución acreditada (1/0,5/0); facto: promedio normalizado de v2x_civlib y Freedom House.
- **C. Interpretación.** Favorable: Recursos de amparo resueltos en días, institución nacional clase A, libertades civiles altas. Desfavorable: Recursos que no se resuelven o no se acatan, desapariciones, institución sin estatus. Referencias y estándares: Convención Americana art. 25 (protección judicial) y Opinión Consultiva OC-9/87 (hábeas y amparo no suspendibles); Principios de París (ONU 1993); Freedom House: libertades civiles ≥ 50/60 = 'libre'. Familias jurídicas: Amparo y tutela: creación latinoamericana (México 1841) adoptada en España y Colombia. Common Law: writs (habeas corpus, mandamus) y judicial review. Limitaciones: Sin estadística comparada de amparos presentados y resueltos; la acreditación de la institución nacional es formal.
- **D. Poder y gobernabilidad.** Los recursos rápidos son la defensa inmediata frente al abuso del poder; su ineficacia deja a las personas sin protección frente a la arbitrariedad.
- **E. Evolución histórica.** 5 años: estados de excepción y suspensión de garantías. 10 años: creación de instituciones. Señal temprana: caída de v2x_clphy y aumento de detenciones arbitrarias.
- **F. Fuentes.** CCP; V-Dem; Freedom House (vía OWID); GANHRI/ONU (ODS 16.a.1); CIDH; Corte IDH; TEDH.
- **Temporalidad:** intermedio
- **Variables en la base:** `es_accion_publica_inconstitucionalidad`, `garantias_penales_constitucion_0_6`, `es_parte_protocolo_contra_tortura`, `es_amparo`, `es_comision_derechos_humanos_constitucional`, `es_habeas_corpus`, `es_parte_convencion_desaparicion_forzada`, `es_parte_protocolo_denuncias_pidcp`, `indice_integridad_fisica_vdem_0_1`, `indice_libertades_civiles_vdem_0_1`, `institucion_nacional_ddhh_paris`, `libertades_civiles_freedom_house_0_60`, `wjp_derecho_vida_seguridad_0_1`, `wjp_derechos_fundamentales_0_1`, `wjp_derechos_laborales_0_1`
- **Vacíos de datos:** Amparos y hábeas presentados y resueltos (poderes judiciales).

### 23. Libertad de expresión, prensa y protección frente al acoso judicial (SLAPP)
*Derechos humanos y tutela efectiva*

- **A. Conceptualización.** Posibilidad de informar, opinar y criticar al poder sin censura, violencia ni represalias legales, incluido el uso abusivo de demandas por difamación (SLAPP: demandas estratégicas contra la participación pública).
- **B. Variables y métricas.** De iure: Libertad de prensa y prohibición de censura en la constitución (CCP). De facto: Libertad de expresión, censura, hostigamiento a periodistas, autocensura, abuso de leyes de difamación, arrestos por contenido en línea (V-Dem); RSF. Fórmulas y unidades: Compuesto: promedio normalizado de v2x_freexp, v2mecenefm, v2meharjrn, v2smdefabu; RSF como contraste. Indicador SLAPP ideal: casos documentados por millón de habitantes (CASE coalition).
- **C. Interpretación.** Favorable: Expresión libre, periodistas seguros, difamación despenalizada o solo civil. Desfavorable: Censura, cierre de medios, periodistas asesinados, demandas millonarias contra periodistas, cárcel por publicaciones en redes. Referencias y estándares: PIDCP art. 19; CADH art. 13; Declaración de Principios sobre Libertad de Expresión de la CIDH (2000); Directiva (UE) 2024/1069 anti-SLAPP; Recomendación CM/Rec(2024)2 del Consejo de Europa. Familias jurídicas: Common Law: protección fuerte en EE. UU. (New York Times v. Sullivan, leyes anti-SLAPP estatales); Reino Unido históricamente favorable al demandante por difamación. Civil Law: difamación penal aún vigente en muchos países. Limitaciones: La escala RSF cambió en 2022 (la serie vieja llega a 2021 y es inversa: más = peor). V-Dem es juicio experto.
- **D. Poder y gobernabilidad.** La libertad de prensa es control vertical del poder; su erosión antecede casi siempre a la de elecciones y tribunales.
- **E. Evolución histórica.** 5 años: leyes de medios y de 'desinformación'. 10 años: concentración de medios. Señal temprana: hostigamiento y uso de la difamación contra periodistas (v2meharjrn, v2smdefabu).
- **F. Fuentes.** V-Dem (incluido el Digital Society Project); RSF (vía OWID); CCP; UNESCO (periodistas asesinados, ODS 16.10.1); CPJ; CASE (Coalition Against SLAPPs in Europe).
- **Temporalidad:** adelantado
- **Variables en la base:** `voz_rendicion_cuentas`, `ausencia_abuso_difamacion_vdem`, `ausencia_arrestos_contenido_online_vdem`, `ausencia_autocensura_medios_vdem`, `ausencia_censura_medios_vdem`, `ausencia_hostigamiento_periodistas_vdem`, `es_libertad_prensa_constitucional`, `indice_libertad_expresion_vdem_0_1`, `libertad_prensa_rsf_0_100`, `prohibicion_censura_constitucion`, `wjp_controles_no_gubernamentales_0_1`, `wjp_libertad_opinion_expresion_0_1`, `wjp_libertad_reunion_asociacion_0_1`, `wjp_participacion_civica_0_1`
- **Vacíos de datos:** RSF 2022-2026 con la escala nueva (rsf.org, por habilitar); casos SLAPP (CASE, solo Europa).

### 24. No discriminación, igualdad ante la ley y protección de minorías
*Derechos humanos y tutela efectiva*

- **A. Conceptualización.** Igualdad formal (prohibición de discriminación) y material (todos los grupos gozan de los mismos derechos y del mismo acceso a la justicia).
- **B. Variables y métricas.** De iure: Igualdad ante la ley y motivos de discriminación prohibidos (CCP); Mujeres, Empresa y el Derecho; marco legal contra la violencia hacia las mujeres (ODS 5.1.1). De facto: Protección igualitaria, igualdad ante la ley, igualdad entre grupos sociales y de género (V-Dem); discriminación percibida (ODS 16.b.1); juezas respecto de su peso en la población (ODS 16.7.1). Fórmulas y unidades: Iure: n.º de motivos protegidos (0-16) normalizado + WBL (0-100). Facto: promedio normalizado de v2xeg_eqprotec y v2clsocgrp; discriminación percibida (inversa).
- **C. Interpretación.** Favorable: Igualdad jurídica plena (WBL ≥ 90), protección igualitaria alta, < 10 % se siente discriminado. Desfavorable: Leyes que discriminan por género, religión u orientación; minorías sin acceso a la justicia. Referencias y estándares: PIDCP art. 26; CEDAW; Convención Internacional sobre la Eliminación de todas las Formas de Discriminación Racial; Convenio 169 de la OIT. WBL 2024: media mundial ≈ 77. Familias jurídicas: Common Law y Civil Law convergen en igualdad formal; la diferencia está en las acciones afirmativas y en sistemas plurales con derecho religioso o consuetudinario (familia, sucesiones). Limitaciones: La igualdad escrita no mide discriminación indirecta; las encuestas de discriminación percibida son escasas.
- **D. Poder y gobernabilidad.** La exclusión jurídica de grupos genera conflictividad identitaria y deslegitima al Estado ante esos grupos.
- **E. Evolución histórica.** 5 años: reformas de igualdad de género. 10 años: matrimonio igualitario, leyes antidiscriminación. Señal temprana: leyes que restringen derechos de minorías.
- **F. Fuentes.** V-Dem; CCP; Banco Mundial (WBL, vía OWID); ONU (ODS 5.1.1, 16.7.1, 16.b.1).
- **Temporalidad:** estructural
- **Variables en la base:** `acceso_justicia_brecha_genero_vdem`, `discriminacion_percibida_pct`, `es_igualdad_ante_ley_constitucional`, `igualdad_civil_genero_vdem`, `igualdad_civil_grupos_sociales_vdem`, `indice_igualdad_ante_ley_vdem_0_1`, `indice_proteccion_igualitaria_vdem_0_1`, `marco_legal_violencia_mujeres_0_100`, `mujeres_empresa_ley_wbl_0_100`, `mujeres_judicatura_razon`, `n_grupos_protegidos_constitucion`, `wjp_igualdad_trato_no_discriminacion_0_1`, `wjp_libertad_creencia_religion_0_1`
- **Vacíos de datos:** Indicadores de discriminación en el sistema penal (sobrerrepresentación de minorías en cárceles).

### 25. Marco y autoridad de protección de datos personales y privacidad
*Derecho digital, privacidad e innovación legal*

- **A. Conceptualización.** Existencia de un régimen legal de protección de datos con una autoridad de control independiente y límites al acceso estatal a datos personales y a la vigilancia.
- **B. Variables y métricas.** De iure: Derecho a la privacidad en la constitución (CCP); existencia y contenido del marco de protección de datos en línea (V-Dem, Digital Society Project). De facto: Monitoreo gubernamental de redes sociales (V-Dem). Fórmulas y unidades: Iure: privacidad constitucional + ley de datos + autoridad independiente (0-3). Facto: v2smgovsmmon y v2smprivcon normalizados; ideal: sanciones aplicadas por la autoridad.
- **C. Interpretación.** Favorable: Ley integral tipo RGPD, autoridad independiente con poder sancionatorio, acceso estatal con orden judicial, sin vigilancia masiva. Desfavorable: Sin ley o con autoridad dependiente; vigilancia masiva de redes; datos de opositores usados por el Estado. Referencias y estándares: RGPD (UE 2016/679); Convenio 108+ del Consejo de Europa (2018); Estándares de Protección de Datos de la Red Iberoamericana (2017). Decisiones de adecuación de la Comisión Europea (Argentina, Uruguay, Japón, etc.). Familias jurídicas: Modelo europeo (derecho fundamental, autoridad única) vs. modelo sectorial estadounidense (leyes por sector y estados, FTC). Limitaciones: V-Dem codifica el marco online; no mide la actividad sancionatoria. La existencia de la ley no indica enforcement.
- **D. Poder y gobernabilidad.** Los datos son poder: sin límites, el Estado y las grandes plataformas pueden vigilar y perfilar; la privacidad protege la disidencia.
- **E. Evolución histórica.** 5 años: leyes nuevas y autoridades. 10 años: adecuación al RGPD. Señal temprana: leyes de retención de datos o acceso sin orden judicial.
- **F. Fuentes.** CCP; V-Dem (Digital Society Project); UNCTAD (Data Protection and Privacy Legislation Worldwide); Consejo de Europa (Convenio 108+); autoridades nacionales.
- **Temporalidad:** adelantado
- **Variables en la base:** `ausencia_monitoreo_redes_gobierno_vdem`, `es_derecho_privacidad_constitucional`, `proteccion_datos_existe_vdem`, `proteccion_datos_frente_gobierno_vdem`, `wjp_privacidad_sin_injerencia_arbitraria_0_1`
- **Vacíos de datos:** Ley de protección de datos y autoridad (UNCTAD Global Cyberlaw Tracker, unctad.org por habilitar); sanciones aplicadas.

### 26. Regulación de ciberdelitos, evidencia digital y firma electrónica
*Derecho digital, privacidad e innovación legal*

- **A. Conceptualización.** Existencia de leyes de ciberdelito y de transacciones electrónicas (firma, documento electrónico), reglas sobre evidencia digital y cooperación (Convenio de Budapest), y capacidad estatal de ciberseguridad.
- **B. Variables y métricas.** De iure: Leyes de ciberdelito y transacciones electrónicas (UNCTAD); ratificación del Convenio de Budapest. De facto: Capacidad gubernamental de ciberseguridad (V-Dem); cortes de internet ordenados por el gobierno (V-Dem). Fórmulas y unidades: Iure: ley de ciberdelito + ley de firma/transacciones + Budapest (0-3). Facto: v2smgovcapsec normalizado; ITU Global Cybersecurity Index (pilar legal).
- **C. Interpretación.** Favorable: Marco completo, Budapest ratificado, equipos de respuesta (CSIRT) y fiscalías especializadas. Desfavorable: Sin ley de ciberdelito o con tipos penales amplios usados contra la expresión; cortes de internet. Referencias y estándares: Convenio de Budapest (2001) y su Segundo Protocolo (2022); Convención de la ONU contra la Ciberdelincuencia (2024); Ley Modelo de la CNUDMI sobre Firmas Electrónicas (2001). Familias jurídicas: Convergencia por tratados; en Common Law la admisibilidad de evidencia digital sigue reglas de autenticación; en Civil Law, libre valoración con peritajes. Limitaciones: La medición de facto es indirecta (capacidad, no eficacia en casos).
- **D. Poder y gobernabilidad.** Las leyes de ciberdelito con tipos vagos pueden convertirse en herramientas de censura; la capacidad de ciberseguridad protege infraestructura y elecciones.
- **E. Evolución histórica.** 5 años: ratificaciones de Budapest y de la convención ONU. 10 años: fiscalías especializadas. Señal temprana: cortes de internet en elecciones o protestas.
- **F. Fuentes.** V-Dem; UNCTAD Global Cyberlaw Tracker; Consejo de Europa (Budapest); UIT (Global Cybersecurity Index, lo toma el hilo de logística si lo usa).
- **Temporalidad:** adelantado
- **Variables en la base:** `ausencia_cortes_internet_vdem`, `capacidad_ciberseguridad_gobierno_vdem`
- **Vacíos de datos:** UNCTAD cyberlaw tracker (unctad.org) y tabla de ratificaciones de Budapest (www.coe.int), por habilitar.

### 27. Gobernanza regulatoria de tecnologías emergentes y propiedad intelectual
*Derecho digital, privacidad e innovación legal*

- **A. Conceptualización.** Capacidad del ordenamiento de proteger la propiedad intelectual y de regular tecnologías nuevas (inteligencia artificial, plataformas, biotecnología) con reglas claras y proporcionadas.
- **B. Variables y métricas.** De iure: Propiedad intelectual en la constitución (CCP). De facto: Solicitudes de patente de residentes y no residentes (OMPI vía Banco Mundial); capacidad del gobierno para regular contenido en línea (V-Dem). Fórmulas y unidades: Uso del sistema = patentes por millón de habitantes (vista, con población); protección = IPRI (pilar de PI) o WIPO; gobernanza de IA = existencia de ley o estrategia (OECD.AI).
- **C. Interpretación.** Favorable: Protección de PI con tribunales especializados, regulación de IA basada en riesgo y con sandboxes, patentamiento de residentes en alza. Desfavorable: Piratería tolerada, regulación inexistente o prohibitiva, cambios abruptos de reglas para plataformas. Referencias y estándares: ADPIC/TRIPS (OMC 1994); Ley de IA de la UE (Reglamento 2024/1689); Recomendación de la OCDE sobre IA (2019, revisada 2024); Convenio Marco del Consejo de Europa sobre IA (2024). Familias jurídicas: La PI está armonizada por tratados; la regulación de IA diverge: UE basada en riesgo, EE. UU. sectorial y por órdenes ejecutivas, China por registro de algoritmos. Limitaciones: Las patentes reflejan innovación y tamaño económico más que calidad jurídica: se usan como uso efectivo del sistema, no como puntaje normativo directo.
- **D. Poder y gobernabilidad.** La regulación de tecnologías define quién captura el valor (Estado, plataformas, usuarios); la falta de reglas deja a los ciudadanos sin remedios.
- **E. Evolución histórica.** 5 años: leyes de IA. 10 años: tribunales de PI. Señal temprana: regulaciones de emergencia sobre plataformas sin consulta.
- **F. Fuentes.** CCP; Banco Mundial (OMPI); V-Dem; OECD.AI Policy Observatory; WIPO Global Innovation Index.
- **Temporalidad:** adelantado
- **Variables en la base:** `capacidad_regular_contenido_online_vdem`, `es_propiedad_intelectual_constitucional`, `patentes_no_residentes`, `patentes_residentes`
- **Vacíos de datos:** International Property Rights Index; existencia de ley o estrategia de IA (OECD.AI).

### 28. Ratificación, jerarquía y cumplimiento de tratados y fallos internacionales
*Derecho internacional y cooperación jurídica*

- **A. Conceptualización.** Grado de integración del país al derecho internacional: qué tratados ratificó, qué jerarquía les da su constitución y si cumple las sentencias de tribunales internacionales.
- **B. Variables y métricas.** De iure: Regulación del derecho internacional en la constitución, jerarquía supralegal de los tratados, remisión al derecho consuetudinario (CCP); aprobación legislativa de tratados (V-Dem). De facto: Membresía en el Consejo de Europa y la OEA (alianzas, ya en el proyecto); cumplimiento de fallos internacionales (sin base abierta). Fórmulas y unidades: Ratificación = tratados de DD. HH. ratificados / 18 principales (OHCHR). Cumplimiento = sentencias del TEDH o la Corte IDH cumplidas / dictadas. Jerarquía: 1 supralegal / 0 otra.
- **C. Interpretación.** Favorable: Ratificación amplia, tratados con jerarquía supralegal o constitucional, fallos cumplidos. Desfavorable: Denuncia de tratados (retiro de la CADH o de la Corte Penal Internacional), fallos ignorados. Referencias y estándares: Convención de Viena sobre el Derecho de los Tratados (1969) arts. 26-27 (pacta sunt servanda, no invocar derecho interno); Consejo de Europa, Department for the Execution of Judgments (HUDOC-EXEC). Familias jurídicas: Monismo (Países Bajos, gran parte de América Latina con bloque de constitucionalidad) vs. dualismo (Reino Unido, países nórdicos, que requieren ley de incorporación). Limitaciones: El CCP codifica texto; la jerarquía real depende de la jurisprudencia. Sin espejo abierto de ratificaciones en los sitios permitidos.
- **D. Poder y gobernabilidad.** Los tratados funcionan como compromiso externo que limita al poder de turno; el retiro es una señal de desinstitucionalización.
- **E. Evolución histórica.** 5 años: denuncias de tratados. 10 años: reformas que dan jerarquía constitucional (Argentina 1994). Señal temprana: desacato a medidas provisionales de tribunales internacionales.
- **F. Fuentes.** CCP; V-Dem; alianzas del proyecto; OHCHR (ratificaciones); HUDOC-EXEC; Corte IDH (supervisión de cumplimiento).
- **Temporalidad:** estructural
- **Variables en la base:** `es_parte_protocolo_denuncias_pidcp`, `es_derecho_consuetudinario_internacional`, `es_derecho_internacional_en_constitucion`, `es_tratados_supralegales`, `legislativo_aprueba_tratados_vdem`, `n_tratados_ddhh_nucleo_ratificados`, `n_tratados_ddhh_ratificados`, `miembro_oea`, `miembro_consejo_europa`, `n_organizaciones_clave`
- **Vacíos de datos:** Ejecución de sentencias del TEDH (HUDOC-EXEC) y de la Corte IDH (sin base descargable). Ratificaciones OHCHR sumadas el 2026-12-20.

### 29. Eficacia de la cooperación jurídica internacional, extradición y arbitraje
*Derecho internacional y cooperación jurídica*

- **A. Conceptualización.** Capacidad de cooperar con otros Estados en materia judicial (exhortos, asistencia penal, extradición) y de respetar el arbitraje internacional de inversiones y comercial.
- **B. Variables y métricas.** De iure: Regulación constitucional de la extradición (CCP). De facto: Casos CIADI registrados contra el Estado por año y en 10 años (CIADI); laudos cumplidos y extradiciones concedidas: sin base abierta. Fórmulas y unidades: Membresía CIADI y Convención de Nueva York (1/0); casos CIADI como demandado por década; % de laudos cumplidos; tiempo medio de respuesta a exhortos.
- **C. Interpretación.** Favorable: Miembro de CIADI y Nueva York, laudos cumplidos, cooperación penal ágil. Desfavorable: Laudos impagos, denuncia del CIADI (Bolivia 2007, Ecuador 2009, Venezuela 2012), negativa sistemática a extraditar. Referencias y estándares: Convención de Nueva York (1958); Convenio CIADI (1965); Convención Interamericana sobre Asistencia Mutua en Materia Penal (1992). Familias jurídicas: Common Law: extradición con control judicial fuerte (prima facie). Civil Law: control de legalidad y doble incriminación; muchas constituciones prohíben extraditar nacionales. Limitaciones: Sin base global abierta en los sitios permitidos.
- **D. Poder y gobernabilidad.** Mide el sometimiento del Estado a compromisos frente a inversores y otros Estados; los laudos impagos elevan el riesgo jurídico percibido.
- **E. Evolución histórica.** 5 años: casos y laudos. 10 años: denuncias o reingresos al CIADI (Ecuador 2021). Señal temprana: incumplimiento de laudos firmes.
- **F. Fuentes.** CCP; CIADI (icsid.worldbank.org); CNUDMI (estado de la Convención de Nueva York); UNCTAD Investment Policy Hub.
- **Temporalidad:** intermedio
- **Variables en la base:** `extradicion_constitucion`, `n_casos_ciadi_demandado`, `n_casos_ciadi_demandado_10a`
- **Vacíos de datos:** Membresía CIADI, Convención de Nueva York (uncitral.un.org y unctad.org rechazan la descarga desde este entorno) y cumplimiento de laudos. Casos CIADI sumados el 2026-12-20.

### 30. Seguridad jurídica para la resolución alternativa de conflictos (ADR)
*Derecho internacional y cooperación jurídica*

- **A. Conceptualización.** Marco legal y práctica del arbitraje, la mediación y la conciliación: reconocimiento de acuerdos, ejecución de laudos, independencia de centros y control judicial limitado.
- **B. Variables y métricas.** De iure: Índice de resolución alternativa de disputas (Doing Business, 0-3: arbitraje regulado, mediación voluntaria, incentivos). De facto: (Uso de ADR y tiempo de ejecución de laudos: sin base comparada.) Fórmulas y unidades: Índice ADR 0-3 normalizado; ideal: adopción de la Ley Modelo CNUDMI de arbitraje (1/0) y Convención de Singapur sobre mediación (1/0).
- **C. Interpretación.** Favorable: Ley de arbitraje basada en la Ley Modelo, Nueva York y Singapur ratificadas, mediación con incentivos. Desfavorable: Sin ley de arbitraje moderna; anulación frecuente de laudos por tribunales locales. Referencias y estándares: Ley Modelo de la CNUDMI sobre Arbitraje Comercial Internacional (1985, 2006); Convención de Singapur sobre Mediación (2019). Familias jurídicas: Common Law con fuerte tradición arbitral (Londres, Singapur, Nueva York); Civil Law con centros consolidados (París, Ginebra) y adopción creciente de la Ley Modelo. Limitaciones: El índice DB es binario por componentes y se discontinuó en 2019.
- **D. Poder y gobernabilidad.** El ADR descongestiona tribunales pero puede privatizar la justicia y excluir a quien no puede pagarla; su seguridad depende del respaldo judicial.
- **E. Evolución histórica.** 5 años: leyes de mediación. 10 años: adopción de la Ley Modelo. Señal temprana: anulaciones de laudos por motivos de orden público ampliados.
- **F. Fuentes.** Doing Business; CNUDMI (estado de los textos); centros de arbitraje.
- **Temporalidad:** estructural
- **Variables en la base:** `contratos_resolucion_alternativa_0_3`, `wjp_adr_accesible_imparcial_efectivo_0_1`
- **Vacíos de datos:** Adopción de la Ley Modelo y Convención de Singapur (uncitral.un.org, por habilitar).
