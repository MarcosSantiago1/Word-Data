# Matriz maestra de 30 KPI logísticos, aduaneros y multimodales

Proyecto *Country Logistics, Trade & Supply Chain Intelligence*. Archivo generado por `logistica_excom/extraer_logistica_excom.py` desde `matriz_kpi.py` (no editar a mano).

- 30 KPI en 10 dimensiones; 126 variables nuevas descargadas, 21 que el proyecto ya tenía, 8 conceptos de otros pasos y 26 calculadas.
- Detalle por variable (código, filtro, plano, tipo de dato, países con dato, años, distribución mundial p25/mediana/p75): `variables_kpi.csv` y la hoja *Variables* de `matriz_maestra_30_kpi.xlsx`.
- Cómo se actualiza: `python logistica_excom/extraer_logistica_excom.py` (desde `etl/`) baja los datos a `datos/pais_logi_*_anual.csv` (clave iso3 + anio) y reescribe esta matriz; después `paso3_dimensiones_nuevas.py` los suma al panel y `modelo_unificado/construir_master.py` a la base (tablas `hecho_pais_logi_*`, vista `v_pais_logistica` con las calculadas). La rutina mensual lo hace sola.

## Marco metodológico

**Unidad, clave y corte.** País-año, clave `iso3` + `anio` (ISO 3166-1 alfa-3), la misma que el resto del
proyecto, desde 2000. Cada variable dice su alcance modal (marítimo, aéreo, terrestre o transversal), su año de
referencia (`ultimo_anio` y `paises_dato_reciente` en `variables_kpi.csv`) y su definición de corte (la de la
fuente, en la columna `descripcion`). Año de referencia recomendado para comparar: el último con dato para al
menos dos tercios de los países en cada variable. Excepciones conocidas: LPI solo en las ediciones 2007, 2010, 2012,
2014, 2016, 2018 y 2023 (se toma de la fuente 66 del Banco Mundial; el WDI rotula la de 2023 como 2022), Doing Business solo hasta 2019 y Enterprise Surveys con un año
distinto por país.

**Tipo de dato (siempre visible, nunca mezclado sin decirlo).**
- *observado*: estadística oficial de volumen o stock (TEU, t-km, km de red, emisiones de inventario);
- *telemetria*: estimación de la OCDE a partir de posiciones AIS de buques y registros de vuelos; no la
  informa el país y por eso sirve para controlar el subreporte;
- *encuesta_empresas*: lo que informan las firmas en las Enterprise Surveys (días de aduana, robo, cortes);
- *percepcion*: lo que opinan operadores logísticos de otros países (LPI); trae intervalo de confianza;
- *caso_estandarizado*: un embarque hipotético fijo medido por expertos (Doing Business); mide la norma y
  la práctica habitual del caso, no la distribución real de embarques;
- *inventario*: conteo de nodos o flota (CIA World Factbook, con el año de cada dato).

**Tres planos por KPI (normativo, operativo, estructural).** Cada variable lleva su `plano`:
*normativo* (de iure: lo que exigen las reglas y trámites), *operativo* (de facto: lo que efectivamente
pasa) y *estructural* (dotación física, que cambia en años). El scoring de cada dimensión se publica con los
tres subpuntajes por separado y su brecha: **brecha normativo-operativa = puntaje normativo - puntaje
operativo**. Una brecha positiva grande es la contradicción clásica (normas modernas que no se cumplen); una
negativa indica operadores que compensan reglas malas. Del mismo modo, **capacidad nominal no es rendimiento**:
km, puertos y aeropuertos (estructural) nunca reemplazan a volúmenes, tiempos o percepción (operativo).

**Normalización a 0-100.**
1. Escala: los volúmenes se normalizan antes de puntuar (TEU por 1.000 hab., t-km por hab., km por km² de
   tierra, CO2 por t-km); un volumen absoluto mide tamaño, no desempeño, y queda como contexto (sentido 0).
2. Orientación: las de sentido -1 se invierten; las de sentido 0 no puntúan (contexto o rango).
3. Recorte en los percentiles 2,5 y 97,5 del año de referencia (winsorización) para que un hub extremo
   (Singapur, Hong Kong, Emiratos) no aplaste al resto; las distribuciones de tiempos y costos se pasan a
   logaritmo antes de recortar porque tienen cola larga.
4. Min-max a 0-100 contra ese rango mundial; como alternativa robusta, rango percentil. Las columnas `p25`,
   `mediana` y `p75` de `variables_kpi.csv` dan la distribución mundial del año de referencia, calculada sobre
   los datos (no son umbrales inventados).

**Ponderación e índices compuestos.** Base: pesos iguales entre variables de un KPI y entre KPI de una
dimensión, y pesos iguales entre los planos normativo y operativo; el estructural se informa aparte. Versión
"ejecución real": operativo 60 %, normativo 20 %, estructural 20 % (premia lo que pasa, no lo que se promete).
Versión "conservadora": percepción (LPI) y caso estandarizado (DB) pesan la mitad. El análisis de sensibilidad
compara las tres versiones y una por componentes principales, e informa cuántos puestos se mueve cada país: si
el orden cambia mucho, el puntaje no es robusto y se informa el rango, no un número.

**Desglose modal y control por geografía.** Cada dimensión 1 a 3 es un modo; las demás se calculan además por
modo donde la variable lo permite. Se mantienen visibles las asimetrías modales (por ejemplo, marítimo alto y
terrestre bajo = puerto moderno con accesos colapsados). Antes de comparar se controla por geografía: países
sin litoral (`es_sin_litoral`) no se puntúan en lo marítimo propio sino por su acceso a puertos de tránsito;
islas pequeñas no se puntúan en ferrocarril; la densidad de red se compara entre pares de densidad poblacional.

**Comparación internacional.** Pares = mismo perfil geográfico (sin litoral, costero, insular), rol (hub de
transbordo, origen-destino, alimentador) y región del Banco Mundial; el nivel de ingreso se usa solo para
describir pares, no como variable de desempeño (el pedido excluye la macroeconomía). Se informa la posición
entre pares y en el mundo, y si los intervalos del LPI se superponen se declaran indistinguibles.

**Datos faltantes, opacidad y subreporte.** No se imputan ceros. Se arrastra el último dato hasta 5 años con
marca de antigüedad (10 para Doing Business y Enterprise Surveys, que no se repiten seguido), y el puntaje
informa la antigüedad media de sus datos. Un KPI se calcula si tiene al menos 2/3 de sus variables y al menos
una operativa; si no, queda vacío y se informa. Banderas de opacidad: (a) país sin datos operativos propios y
solo con telemetría; (b) robo, huelgas o piratería sin dato = "sin información", nunca "cero incidentes";
(c) LPI con intervalo ancho (`lpi_ancho_intervalo` en el percentil 90 o más) = pocos evaluadores.

**Causalidad.** Las correlaciones entre países no prueban causalidad. En el análisis sistémico solo se usan
relaciones causales con mecanismo operativo documentado (por ejemplo, demora en aduana → dwell time en
terminal → congestión de patio → espera en rada) y se distinguen de asociaciones estructurales (geografía).

**Indicadores adelantados y rezagados.** Adelantados: tiempos de aduana y de puerto, congestión, huelgas,
licencias, conectividad y número de navieras, sanciones, inversión y mantenimiento. Rezagados: LPI (encuesta
cada varios años), emisiones, pérdidas por robo, reciclaje. Estructurales: red, nodos, flota, geografía.

**Efectos dominó (cascading delays) que el análisis sistémico debe seguir.** Puerto (espera en rada, dwell)
→ aduana (canal rojo, licencias) → acceso terrestre (turnos de camión, ferrocarril) → depósito → última milla;
y en sentido inverso, un paro de camioneros llena los patios y frena el puerto. Las tensiones a explicitar:
más inspección aduanera vs. velocidad de despacho; concentración en un megahub (barato) vs. resiliencia;
gigantismo naval vs. calado y accesos; reserva de cabotaje (soberanía) vs. costo; descarbonización vs. costo
del flete.

**Contradicciones a vigilar (base de las futuras alertas tempranas).**
1. LPI infraestructura alto y LPI aduanas bajo (`lpi_brecha_infraestructura_menos_aduanas` en el percentil 90):
   puerto moderno con frontera lenta.
2. Pocas horas de cumplimiento en Doing Business y muchos días de despacho en Enterprise Surveys: norma
   digital, práctica discrecional.
3. Importar tarda mucho más que exportar (`db_asimetria_import_export_h` alta): barrera no arancelaria de
   procedimiento.
4. LSCI alto y transporte señalado como obstáculo grave por las empresas: conectividad marítima sin accesos
   terrestres.
5. Muchos TEU y pocas t-km ferroviarias o contenedores por tren: puerto que descarga todo al camión.
6. Carga aérea alta con capacidad carguera dedicada baja: dependencia de la bodega de pasajeros.
7. Programa OEA y control de la corrupción bajo, o pagos informales para licencias: certificación de papel.
8. Inversión en infraestructura con mantenimiento muy bajo (`razon_mantenimiento_inversion_vial` en el
   percentil 10): red nueva que se degrada.
9. Huelgas del transporte muy por encima del total de la economía: nodo crítico con conflictividad propia.
10. Mucho aparato electrónico puesto en el mercado y poca recolección: logística inversa inexistente.

**Lo que NO entra.** Siguiendo el pedido, no hay indicadores macroeconómicos ni financieros generales (PIB,
inflación, deuda, déficit, balanza comercial, IED, productividad agregada, competitividad general). La
inversión en infraestructura de transporte sí entra, como dotación física del sistema. La diversificación de
exportaciones, los términos de intercambio y ND-GAIN los baja el paso macroeconómico y acá solo se leen.

## Resumen de la matriz

| KPI | Dimensión | Modo | Indicador | Variables (nuevas) | Planos con dato | Temporalidad |
|---|---|---|---|---|---|---|
| 1 | Infraestructura portuaria y transporte marítimo | marítimo | Conectividad marítima, calado operativo y capacidad de terminales | 15 (14) | estructural, operativo | estructural |
| 2 | Infraestructura portuaria y transporte marítimo | marítimo | Eficiencia portuaria, tiempos de atraque y rotación de contenedores | 5 (4) | normativo, operativo | adelantado |
| 3 | Infraestructura portuaria y transporte marítimo | marítimo | Resiliencia de rutas marítimas, cabotaje y exposición a shocks náuticos | 12 (10) | estructural, operativo | estructural |
| 4 | Infraestructura aeroportuaria y carga aérea | aéreo | Conectividad aérea de carga, capacidad de hubs y slots operativos | 10 (7) | estructural, operativo | adelantado |
| 5 | Infraestructura aeroportuaria y carga aérea | aéreo | Tiempo de tránsito en terminal aérea, despacho exprés y cadena de frío | 4 (4) | normativo, operativo | adelantado |
| 6 | Infraestructura aeroportuaria y carga aérea | aéreo | Fiabilidad climática, congestión de espacio aéreo y redundancia de rutas | 5 (4) | estructural, operativo | estructural |
| 7 | Transporte terrestre, corredores y multimodalidad | terrestre | Densidad, calidad física y transitabilidad de la red vial y ferroviaria | 25 (16) | estructural, operativo | estructural |
| 8 | Transporte terrestre, corredores y multimodalidad | multimodal | Intermodalidad, transferencia carga-nodo y parques logísticos | 12 (8) | operativo | estructural |
| 9 | Transporte terrestre, corredores y multimodalidad | terrestre | Fronteras terrestres, pasos internacionales y tiempos de cruce | 6 (4) | normativo | adelantado |
| 10 | Aduanas, EXCOM y facilitación del comercio | transversal | Despacho aduanero, selectividad y predictibilidad documental | 16 (12) | normativo, operativo | adelantado |
| 11 | Aduanas, EXCOM y facilitación del comercio | transversal | Ventanilla única, digitalización EXCOM y trazabilidad de origen | 14 (14) | normativo | adelantado |
| 12 | Aduanas, EXCOM y facilitación del comercio | transversal | Estabilidad de regímenes no arancelarios, licencias y compliance | 14 (10) | normativo, operativo | adelantado |
| 13 | Tiempos, confiabilidad y costos operativos logísticos | transversal | Lead time puerta a puerta y variabilidad (OTIF / confiabilidad de itinerario) | 17 (13) | normativo, operativo | rezagado |
| 14 | Tiempos, confiabilidad y costos operativos logísticos | transversal | Costo logístico modal por tonelada-kilómetro y recargos operativos | 9 (7) | normativo, operativo | adelantado |
| 15 | Tiempos, confiabilidad y costos operativos logísticos | transversal | Demoras, estadías, congestión en patios y cuellos de botella crónicos | 4 (3) | operativo | adelantado |
| 16 | Almacenamiento, distribución y última milla | transversal | Capacidad, modernización y disponibilidad de depósitos y centros de distribución | 3 (2) | operativo | estructural |
| 17 | Almacenamiento, distribución y última milla | transversal | Cadena de frío integral y manejo de cargas peligrosas y especiales | 5 (4) | normativo, operativo | estructural |
| 18 | Almacenamiento, distribución y última milla | transversal | Capilaridad de distribución urbana, congestión y última milla | 7 (2) | estructural, operativo | estructural |
| 19 | Seguridad de la carga y resiliencia operativa | transversal | Robo, merma, piratería y seguridad en corredores y terminales | 6 (3) | operativo | rezagado |
| 20 | Seguridad de la carga y resiliencia operativa | transversal | Certificaciones de seguridad (OEA/AEO, C-TPAT) y control antinarcóticos y de contrabando | 5 (3) | normativo, operativo | estructural |
| 21 | Seguridad de la carga y resiliencia operativa | transversal | Continuidad operativa ante paros, conflictos laborales y bloqueos | 6 (5) | operativo | adelantado |
| 22 | Geopolítica de rutas y exposición externa | transversal | Dependencia de hubs extranjeros, transbordos y chokepoints | 14 (8) | estructural, operativo | estructural |
| 23 | Geopolítica de rutas y exposición externa | transversal | Exposición a sanciones, restricciones de tránsito y disputas territoriales | 4 (0) | - | adelantado |
| 24 | Geopolítica de rutas y exposición externa | transversal | Diversificación de corredores alternativos y redundancia transfronteriza | 9 (5) | estructural, normativo, operativo | estructural |
| 25 | Digitalización, datos y visibilidad de cadena | transversal | Adopción de PCS (Port Community Systems), EDI, IoT y gemelos digitales | 5 (3) | normativo, operativo | adelantado |
| 26 | Digitalización, datos y visibilidad de cadena | transversal | Integridad de datos logísticos, aduanas predictivas y ciberseguridad operativa | 3 (1) | operativo | adelantado |
| 27 | Digitalización, datos y visibilidad de cadena | transversal | Transparencia en tarifas, trazabilidad end-to-end y auditoría documental | 8 (8) | normativo, operativo | rezagado |
| 28 | Sostenibilidad, energía y logística inversa | transversal | Intensidad de emisiones del transporte y combustibles alternativos | 10 (5) | estructural, operativo | rezagado |
| 29 | Sostenibilidad, energía y logística inversa | transversal | Resiliencia climática de nodos (inundaciones, sequías fluviales, tormentas) | 16 (8) | estructural, operativo | estructural |
| 30 | Sostenibilidad, energía y logística inversa | transversal | Capacidad de logística inversa, reacondicionamiento y gestión de envases | 7 (6) | operativo | rezagado |

## Fichas por KPI

### 1. Conectividad marítima, calado operativo y capacidad de terminales
*Infraestructura portuaria y transporte marítimo · marítimo*

- **A. Conceptualización.** Grado en que el país está integrado a las redes regulares de transporte marítimo de línea y cuánta capacidad física tienen sus terminales para recibir buques grandes. Representa capacidad y acceso: cuántos servicios, navieras y buques de qué tamaño llegan, y con qué profundidad (calado) y equipamiento se los atiende. Permite entender si el país es origen-destino directo, alimentador (feeder) de un hub o hub de transbordo. Es estratégico porque la conectividad de línea explica buena parte del costo del flete y de la frecuencia con que sale la carga.
- **B. Variables y métricas.** De facto: LSCI de UNCTAD (país) y PLSCI (por puerto); TEU movidos (incluye transbordo y vacíos); toneladas contenerizadas; CO2 de buques que zarpan (actividad observada por AIS). Estructural: puertos grandes y medianos, calado máximo operativo en muelle (m), longitud de muelles, grúas STS, TEU de capacidad nominal. Simples: TEU, puertos. Compuesto: LSCI (5 componentes). Fórmula: TEU por 1.000 hab. = TEU × 1.000 / población; utilización = TEU movidos / capacidad nominal (dato de cada autoridad portuaria); ventana anual (LSCI trimestral promediado). El LSCI se compara en niveles y en variación a 5 años porque su base cambió con las revisiones de UNCTAD.
- **C. Interpretación.** Favorable: LSCI alto y creciente, muchas navieras en competencia, calado ≥ 15-16 m para buques neo-Panamax o mayores y utilización por debajo del umbral de congestión. Desfavorable: Pocas navieras (riesgo de poder de mercado), servicios solo feeder, calado que obliga a alijar o a esperar marea, utilización cercana a la capacidad. Referencias: Sin umbral absoluto: el LSCI es relativo (máximo mundial = referencia). Se usan percentiles de la distribución mundial del año de referencia (columnas p25/mediana/p75 de variables_kpi.csv) y comparación entre pares de igual acceso marítimo. Limitaciones: El TEU incluye transbordo: un hub (Singapur, Panamá) mueve muchos TEU que no son comercio propio. La capacidad nominal instalada no es rendimiento efectivo. El calado publicado puede no ser el operativo (sedimentación, dragado pendiente). La serie del BM del LSCI llega a 2021.
- **D. Gobernanza y política EXCOM.** Revela la coordinación entre autoridad portuaria, concesionarios, Prefectura/guardacostas y el Estado en el dragado. Calado y accesos náuticos son decisiones públicas de largo plazo que fijan qué buques pueden venir: determinan la soberanía operativa frente a hubs vecinos.
- **E. Evolución.** 5 años: efecto de la crisis de fletes 2020-2022 y del desvío por el mar Rojo desde fines de 2023 sobre los servicios. 10 años: cascading del gigantismo naval (buques de 20.000+ TEU) y consolidación en alianzas. 20 años: contenerización de cargas antes a granel. Señal temprana: caída del número de navieras o del tamaño máximo de buque que recala.
- **F. Fuentes.** UNCTADstat (LSCI, PLSCI, tráfico portuario), Banco Mundial (IS.SHP.GCNW.XQ, IS.SHP.GOOD.TU), ITF/OCDE (contenedores), OCDE emisiones marítimas por AIS, autoridades portuarias, World Port Index (NGA), CIA World Factbook.
- **Variables en la base:** `contenedores_teu_x1000_hab`, `co2_buques_salida_internacional_t`, `conectividad_maritima_lsci`, `itf_contenedores_maritimos_miles_t`, `itf_contenedores_maritimos_teu`, `itf_inversion_maritima_eur`, `lpi_infraestructura_1a5`, `portwatch_escalas`, `portwatch_escalas_portacontenedores`, `portwatch_export_t`, `portwatch_import_t`, `puertos_grandes_medianos`, `puertos_terminal_petrolera`, `puertos_total`, `trafico_contenedores_teu`
- **Vacíos de datos:** LSCI y PLSCI posteriores a 2021, calado y capacidad por terminal: UNCTADstat y las autoridades portuarias no están habilitados en el entorno (unctadstat.unctad.org).

### 2. Eficiencia portuaria, tiempos de atraque y rotación de contenedores
*Infraestructura portuaria y transporte marítimo · marítimo*

- **A. Conceptualización.** Velocidad y regularidad con que un puerto atiende al buque y a la carga: espera en rada, tiempo atracado, productividad de grúas y permanencia del contenedor en la terminal (dwell time). Representa fricción operativa en el nodo. Permite separar un puerto con buena infraestructura de uno que la usa bien. Es estratégico porque cada día de buque o contenedor detenido es costo de capital, inventario y penalidades (demurrage).
- **B. Variables y métricas.** De facto: horas de puerto por escala (CPPI Banco Mundial-S&P), mediana de tiempo en puerto por tipo de buque (UNCTAD con AIS), movimientos por hora de grúa o de buque, dwell time de importación y exportación (días, p50 y p95), tiempo de espera en fondeo. Simples: dwell time. Compuesto: CPPI (horas por escala ajustadas por tamaño de buque y volumen). Fórmula: Tiempo en puerto = salida - llegada a la zona portuaria (AIS); productividad = movimientos / horas atracado; dwell = salida de terminal - descarga, por contenedor (p50 y p95); ventana mensual y anual. Normalización por tamaño de escala (movimientos por llamada).
- **C. Interpretación.** Favorable: Pocas horas por escala, dwell de importación de pocos días y p95 cercano a p50 (previsible). Desfavorable: Esperas en rada crecientes, dwell alto con p95 muy por encima de p50 (colas por inspecciones o falta de retiro), productividad cayendo con volumen estable. Referencias: Se compara contra la distribución del CPPI y de UNCTAD para puertos de igual tamaño de escala; no se fija un umbral único porque dependen del tipo de buque y del tamaño de llamada. Limitaciones: El promedio anual oculta picos de cosecha o de fin de año. El dwell depende también de la aduana y del importador (uso de la terminal como depósito barato). En la base hay solo proxies de actividad (TEU, AIS), no tiempos.
- **D. Gobernanza y política EXCOM.** Mide la coordinación puerto-aduana-transporte terrestre: un dwell alto suele originarse fuera del muelle (inspecciones, turnos de camión, horarios de organismos). Afecta la previsibilidad de contratos y la planificación de inventarios de toda la cadena regional.
- **E. Evolución.** 5 años: congestión pospandemia 2021-2022 y su normalización. 10 años: automatización de terminales y sistemas de turnos. 20 años: competencia entre puertos por eficiencia. Señal temprana: aumento simultáneo de espera en rada y de dwell time.
- **F. Fuentes.** Banco Mundial y S&P Global Market Intelligence (Container Port Performance Index, desde 2020), UNCTAD (Port call and performance statistics, AIS), LPI 2023 (indicadores de big data de dwell time), autoridades portuarias y terminales.
- **Variables en la base:** `contenedores_teu_x1000_hab`, `itf_contenedores_maritimos_teu`, `portwatch_escalas`, `trafico_contenedores_teu`, `untf_prearribo_pleno`
- **Vacíos de datos:** CPPI y tiempos en puerto UNCTAD: sin API abierta habilitada (unctadstat.unctad.org). El LPI 2025 (LPI 2.0, con dwell time y tiempos de puerto medidos con big data) se publica por data360api.worldbank.org, que no está habilitado; lpi.worldbank.org solo sirve la página.

### 3. Resiliencia de rutas marítimas, cabotaje y exposición a shocks náuticos
*Infraestructura portuaria y transporte marítimo · marítimo*

- **A. Conceptualización.** Capacidad del sistema marítimo del país para seguir operando si se cierra una ruta, un puerto o un acceso náutico, y peso del cabotaje y la navegación fluvial propios. Representa riesgo y redundancia. Permite saber si el país tiene puertos alternativos y flota o servicios propios para mover carga interna. Es estratégico porque un accidente o un bajo calado de río corta el abastecimiento de regiones enteras.
- **B. Variables y métricas.** Estructural: número de puertos y dispersión a lo largo de la costa; costa en km; flota mercante propia; país sin litoral (1/0). De facto: cabotaje en t-km; CO2 de navegación nacional (actividad AIS); días de cierre de puerto por clima; restricciones de calado fluvial. Fórmula: Concentración portuaria = participación del puerto principal en los TEU nacionales (HHI de puertos); días de cierre / 365; ventana anual y 5 años para eventos.
- **C. Interpretación.** Favorable: Varios puertos con capacidad comparable, cabotaje activo, accesos náuticos con mantenimiento. Desfavorable: Un solo puerto concentra la carga; vía navegable sin dragado; país sin litoral dependiente de un único corredor de tránsito. Referencias: HHI portuario > 0,25 = concentración alta (umbral habitual de concentración de mercados). Resto por percentiles del panel. Limitaciones: El cabotaje solo se publica para unos 50 países (ITF). Contar puertos sin tamaño exagera la redundancia: muchos son muy pequeños.
- **D. Gobernanza y política EXCOM.** Muestra si el Estado planifica una red portuaria o deja que un nodo concentre todo; las reglas de reserva de cabotaje (bandera nacional) y su costo forman parte de la tensión entre soberanía y eficiencia.
- **E. Evolución.** 5 años: bajantes extremas (Paraná 2021-2022, Rin 2018 y 2022, Misisipi 2022). 10 años: cambios en concesiones de dragado. 20 años: transición a buques de mayor calado. Señal temprana: más días de restricción de calado por año.
- **F. Fuentes.** ITF/OCDE (cabotaje), OCDE emisiones marítimas por AIS, CIA World Factbook (puertos, flota), autoridades portuarias e hidrovías, prefecturas y guardacostas.
- **Variables en la base:** `co2_buques_salida_internacional_t`, `puertos_total`, `es_sin_litoral`, `co2_navegacion_nacional_t`, `flota_mercante_buques`, `flota_mercante_portacontenedores`, `itf_cabotaje_millones_tkm`, `portwatch_hhi_puertos`, `portwatch_participacion_puerto_principal_pct`, `portwatch_puertos_activos`, `costa_km`, `portwatch_disrupciones`
- **Vacíos de datos:** Días de cierre por puerto: sin base abierta. IMF PortWatch (escalas, toneladas, concentración entre puertos y disrupciones) ya tiene lector, pero el servidor ArcGIS que lo sirve rechaza las consultas por cupo compartido con todos sus usuarios; se reintenta en cada corrida mensual.

### 4. Conectividad aérea de carga, capacidad de hubs y slots operativos
*Infraestructura aeroportuaria y carga aérea · aéreo*

- **A. Conceptualización.** Cuánta carga aérea mueve el país, con qué capacidad (bodega de pasajeros más cargueros dedicados) y qué tan conectados están sus aeropuertos a la red mundial. Representa capacidad y acceso para cargas urgentes, de alto valor y perecederas. Permite saber si el país depende de la bodega de vuelos de pasajeros (que desaparece en una crisis, como en 2020) o tiene cargueros.
- **B. Variables y métricas.** De facto: t-km de carga de aerolíneas registradas; toneladas por aeropuerto; despegues; CO2 de cargueros que despegan (proxy de capacidad dedicada). Estructural: aeropuertos, pistas largas, slots disponibles en hub. Simples: t-km, despegues. Compuesto: índice de conectividad aérea (IATA, pago). Fórmula: Carga por habitante = t-km × 10⁶ / población; participación carguera = CO2 cargueros / CO2 total de vuelos internacionales de salida; ventana anual.
- **C. Interpretación.** Favorable: Capacidad carguera dedicada relevante, varios aeropuertos con operación internacional de carga, crecimiento estable. Desfavorable: Carga concentrada en bodega de pasajeros y en un solo aeropuerto saturado. Referencias: Percentiles del panel entre pares de tamaño y rol de hub; no hay umbral normativo. Limitaciones: Las t-km del BM son de aerolíneas registradas en el país, donde sea que vuelen (una aerolínea hub como Emirates infla a su país). Los cargueros extranjeros no aparecen ahí: por eso se suma el CO2 por aeropuerto de salida (telemetría).
- **D. Gobernanza y política EXCOM.** Revela la coordinación entre autoridad aeronáutica, operador aeroportuario y aduana, y la política de cielos abiertos o de quinta libertad para cargueros extranjeros.
- **E. Evolución.** 5 años: caída de la bodega de pasajeros en 2020 y salto de los cargueros; boom del comercio electrónico transfronterizo. 10-20 años: hubs del Golfo y de Asia. Señal temprana: baja de la participación carguera o de despegues internacionales.
- **F. Fuentes.** OACI vía Banco Mundial (IS.AIR.*), OCDE emisiones de aviación, ACI (tráfico por aeropuerto), IATA (pago), ADS-B (OpenSky), CIA World Factbook (aeropuertos).
- **Variables en la base:** `lpi_infraestructura_1a5`, `carga_aerea_tkm_por_hab`, `pct_co2_vuelos_cargueros_internacional`, `aeropuertos_n`, `carga_aerea_millones_tkm`, `co2_vuelos_carga_salida_internacional_t`, `co2_vuelos_salida_internacional_t`, `despegues_aerolineas_registradas`, `itf_inversion_aeroportuaria_eur`, `poblacion`
- **Vacíos de datos:** Toneladas por aeropuerto (ACI) y slots no son abiertos.

### 5. Tiempo de tránsito en terminal aérea, despacho exprés y cadena de frío
*Infraestructura aeroportuaria y carga aérea · aéreo*

- **A. Conceptualización.** Horas que tarda la carga aérea desde que aterriza hasta que el consignatario la retira, y capacidad de la terminal para cargas exprés y refrigeradas (farma, perecederos). Representa fricción en el nodo aéreo. Es estratégico porque la carga aérea paga por velocidad: si la terminal o la aduana retienen días, se pierde el valor del modo.
- **B. Variables y métricas.** De facto: tiempo de despacho aéreo (horas, p50 y p95), regímenes de despacho exprés y umbral de minimis, metros cúbicos de frío en terminal, certificación CEIV Pharma de IATA. Se usa como proxy el LPI general y el componente de aduanas. Fórmula: Tiempo de liberación = hora de liberación - hora de arribo (Time Release Study de la OMA).
- **C. Interpretación.** Favorable: Despacho en horas con preaviso electrónico; frío con certificación; régimen exprés operativo. Desfavorable: Inspección física generalizada, almacenes sin frío en pista, despacho exprés inexistente. Referencias: El Acuerdo de Facilitación del Comercio de la OMC (art. 7.8) pide procedimientos para envíos urgentes; la Guía del Time Release Study de la OMA da el método para medir. Limitaciones: Casi no hay datos comparables entre países: los TRS son estudios puntuales y no periódicos.
- **D. Gobernanza y política EXCOM.** Muestra si aduana, sanidad (ANMAT, FDA, etc.) y terminal comparten ventanilla y horarios.
- **E. Evolución.** Crecimiento del comercio electrónico y de la farma (vacunas 2021) exigió más frío y exprés.
- **F. Fuentes.** OMA (Time Release Study), OMC (Acuerdo de Facilitación, art. 7.8), IATA (CEIV Pharma), aduanas nacionales, operadores de terminal.
- **Variables en la base:** `afc_envios_urgentes_pct`, `untf_envios_expresos_pleno`, `lpi_aduanas_1a5`, `lpi_general_1a5`
- **Vacíos de datos:** Tiempos de terminal aérea y frío: sin dato abierto por país. Lo normativo ya tiene dato: envíos expresos en la Encuesta ONU y AFC art. 7.8.

### 6. Fiabilidad climática, congestión de espacio aéreo y redundancia de rutas
*Infraestructura aeroportuaria y carga aérea · aéreo*

- **A. Conceptualización.** Probabilidad de que la operación aérea se interrumpa por clima, cierre de espacio aéreo o saturación, y existencia de aeropuertos y rutas alternativas. Representa riesgo y redundancia del modo aéreo.
- **B. Variables y métricas.** Estructural: aeropuertos y helipuertos; aeropuertos con pista pavimentada > 2.400 m. De facto: despegues y su variabilidad, cancelaciones y desvíos (ADS-B), cierres de espacio aéreo (NOTAM), actividad doméstica (CO2 de vuelos nacionales). Fórmula: Variabilidad = desvío estándar mensual de despegues / media; redundancia = aeropuertos con operación internacional de carga a < 300 km del principal.
- **C. Interpretación.** Favorable: Alternativas cercanas y operación estable todo el año. Desfavorable: Un único aeropuerto internacional expuesto a niebla, ceniza volcánica o cierres. Referencias: Percentiles del panel. Limitaciones: Contar aeropuertos incluye pistas de tierra sin servicio de carga.
- **D. Gobernanza y política EXCOM.** Coordinación entre autoridad aeronáutica, control de tránsito aéreo y defensa (cierres).
- **E. Evolución.** Cierre del espacio aéreo ruso para aerolíneas occidentales desde 2022 alargó rutas Europa-Asia; eventos volcánicos (Eyjafjallajökull 2010).
- **F. Fuentes.** OACI, Eurocontrol, ADS-B (OpenSky Network), CIA World Factbook, OCDE emisiones de aviación.
- **Variables en la base:** `pct_co2_vuelos_cargueros_internacional`, `aeropuertos_n`, `despegues_aerolineas_registradas`, `co2_vuelos_nacionales_t`, `helipuertos_n`
- **Vacíos de datos:** Cancelaciones y desvíos por país no están en una fuente abierta habilitada.

### 7. Densidad, calidad física y transitabilidad de la red vial y ferroviaria
*Transporte terrestre, corredores y multimodalidad · terrestre*

- **A. Conceptualización.** Cuántos km de ruta y ferrocarril tiene el país por superficie, en qué estado están y si se pueden transitar todo el año. Representa capacidad estructural y su degradación. Permite ver si los puertos y aeropuertos tienen accesos o si la carga queda atrapada tierra adentro.
- **B. Variables y métricas.** Estructural: red ferroviaria (km), vías electrificadas, red vial, autopistas, % pavimentado, IRI (índice de rugosidad), inversión y mantenimiento. De facto: LPI infraestructura (percepción), empresas que señalan el transporte como obstáculo, mortalidad vial. Simples: km. Compuesto: densidad ponderada por calidad. Fórmula: Densidad ferroviaria = km × 1.000 / km² de tierra; vial = km × 100 / km² de tierra; razón mantenimiento / inversión; ventana anual.
- **C. Interpretación.** Favorable: Densidad acorde a la población y la producción, mantenimiento sostenido, baja percepción de obstáculo. Desfavorable: Red extensa pero deteriorada (inversión nueva sin mantenimiento), cortes estacionales. Referencias: Percentiles por pares de superficie y densidad poblacional; la densidad absoluta no sirve para comparar un país desértico con uno compacto. Limitaciones: Km de red no dice estado ni capacidad portante. La red vial solo está para ~50 países (ITF).
- **D. Gobernanza y política EXCOM.** Revela la capacidad del Estado (vialidad nacional, provincial) y de las concesionarias de sostener la red; el desvío de mantenimiento a obra nueva es una señal política clásica.
- **E. Evolución.** 5-10 años: mantenimiento diferido; 20 años: autopistas y abandono de ramales ferroviarios.
- **F. Fuentes.** ITF/OCDE (infraestructura, inversión), UIC vía Banco Mundial (ferrocarril), CIA World Factbook, IRF World Road Statistics (pago), Enterprise Surveys, LPI.
- **Variables en la base:** `lpi_infraestructura_1a5`, `poblacion`, `densidad_ferroviaria_km_x1000km2`, `densidad_vial_km_x100km2`, `pct_vias_ferreas_electrificadas`, `razon_mantenimiento_inversion_ferroviaria`, `razon_mantenimiento_inversion_vial`, `carga_ferroviaria_millones_tkm`, `empresas_transporte_mayor_obstaculo_pct`, `empresas_transporte_obstaculo_grave_pct`, `itf_autopistas_km`, `itf_inversion_ferroviaria_eur`, `itf_inversion_transporte_interior_eur`, `itf_inversion_vial_eur`, `itf_mantenimiento_ferroviario_eur`, `itf_mantenimiento_vial_eur`, `itf_red_vial_km`, `itf_vias_ferreas_electrificadas_km`, `itf_vias_ferreas_km`, `itf_vias_navegables_km`, `red_ferroviaria_km`, `red_ferroviaria_km_factbook`, `superficie_tierra_km2`, `mortalidad_transito_x100k`, `lpi_brecha_infraestructura_menos_aduanas`
- **Vacíos de datos:** % pavimentado e IRI comparables: IRF es pago; el BM solo los tiene para África.

### 8. Intermodalidad, transferencia carga-nodo y parques logísticos
*Transporte terrestre, corredores y multimodalidad · multimodal*

- **A. Conceptualización.** Capacidad de combinar modos (barco-tren, tren-camión, barcaza) con transferencias rápidas y baratas, y existencia de parques y plataformas logísticas. Representa eficiencia de la red, no de un modo. Es estratégico porque la dependencia exclusiva del camión encarece y emite más.
- **B. Variables y métricas.** De facto: reparto modal de t-km interiores (carretera, ferrocarril, fluvial, ductos), TEU por ferrocarril, LPI competencia logística. Estructural: terminales intermodales y puertos secos, parques logísticos (m²). Fórmula: % modal = t-km del modo / t-km interiores totales; ventana anual.
- **C. Interpretación.** Favorable: Participación ferroviaria o fluvial relevante en cargas masivas y TEU por tren crecientes. Desfavorable: Más del 80-90 % de las t-km por camión en un país extenso. Referencias: Referencia de política: el Libro Blanco del Transporte de la UE (2011) propuso pasar a ferrocarril o barco el 30 % del transporte de mercancías por carretera de más de 300 km para 2030. Resto por percentiles. Limitaciones: El reparto modal depende de la geografía y del tipo de carga (granos y minerales favorecen el tren); no es una medida de gestión por sí solo.
- **D. Gobernanza y política EXCOM.** Muestra si hay coordinación entre ferrocarril, puertos y rutas o silos sectoriales.
- **E. Evolución.** Puertos secos y corredores bioceánicos; contenedor ferroviario Asia-Europa (corredor medio).
- **F. Fuentes.** ITF/OCDE (t-km por modo, contenedores por tren), UIC, LPI, cámaras de operadores logísticos.
- **Variables en la base:** `carga_ferroviaria_millones_tkm`, `pct_carga_interior_carretera`, `pct_carga_interior_ferrocarril`, `pct_carga_interior_fluvial`, `itf_carga_carretera_millones_tkm`, `itf_carga_ductos_millones_tkm`, `itf_carga_ferroviaria_millones_tkm`, `itf_carga_fluvial_millones_tkm`, `itf_carga_interior_millones_tkm`, `itf_contenedores_ferroviarios_teu`, `lpi_competencia_logistica_1a5`, `inversión con participación privada en transporte (IE.PPI.TRAN) - paso desarrollo_urbano`
- **Vacíos de datos:** Inventario de terminales intermodales y parques logísticos: no hay base abierta comparable.

### 9. Fronteras terrestres, pasos internacionales y tiempos de cruce
*Transporte terrestre, corredores y multimodalidad · terrestre*

- **A. Conceptualización.** Cuántos vecinos y km de frontera tiene el país, cuántos pasos de carga operan y cuánto tarda un camión en cruzar. Representa fricción y redundancia transfronteriza.
- **B. Variables y métricas.** Estructural: vecinos, km de frontera. Normativo: horas de cumplimiento fronterizo del caso estándar (DB). De facto: tiempos de espera en pasos (GPS de camiones), cierres por clima (pasos cordilleranos), controles integrados. Fórmula: Tiempo de cruce = salida del paso - llegada a la cola (p50 y p95), por paso y mes.
- **C. Interpretación.** Favorable: Pasos con control integrado, horarios 24 h y tiempos estables. Desfavorable: Cierres recurrentes, controles duplicados a cada lado, colas de días. Referencias: Percentiles del panel y del propio paso. Limitaciones: El DB mide el cruce con el socio principal, no todos los pasos; el GPS de flotas no es abierto.
- **D. Gobernanza y política EXCOM.** Revela acuerdos bilaterales de control integrado y la coordinación con fuerzas de seguridad.
- **E. Evolución.** Cierres de 2020 por la pandemia; acuerdos de control integrado (Mercosur, UE).
- **F. Fuentes.** Factbook (fronteras), Doing Business, CEPAL, autoridades de pasos fronterizos, cámaras de transporte de carga.
- **Variables en la base:** `afc_transito_pct`, `db_tiempo_export_frontera_h`, `db_tiempo_import_frontera_h`, `untf_cooperacion_institucional_pct`, `fronteras_terrestres_km`, `n_paises_limitrofes`
- **Vacíos de datos:** Tiempos de cruce por paso: sin fuente abierta habilitada.

### 10. Despacho aduanero, selectividad y predictibilidad documental
*Aduanas, EXCOM y facilitación del comercio · transversal*

- **A. Conceptualización.** Tiempo y costo de cumplir con la aduana y las agencias de frontera, proporción de cargas inspeccionadas (canal rojo) y previsibilidad del resultado. Representa la fricción regulatoria en frontera. Es el punto donde el desempeño normativo (lo que dice la norma) y el operativo (lo que pasa) más se separan.
- **B. Variables y métricas.** Normativo: horas de cumplimiento documental y fronterizo (DB 2014-2019). De facto: días de despacho que informan las empresas (Enterprise Surveys), LPI aduanas (percepción), % de canal rojo, tiempo de liberación (Time Release Study). Fórmula: Tiempo total DB = documental + fronterizo (horas); asimetría = importación - exportación; tasa de inspección física = declaraciones en canal rojo / declaraciones totales.
- **C. Interpretación.** Favorable: Pocas horas, selectividad por riesgo (inspección física baja y dirigida), percepción y tiempo de las empresas coherentes con la norma. Desfavorable: Norma rápida pero empresas que reportan días; canal rojo masivo; asimetría import > export (barrera de procedimiento). Referencias: Metodología DB16-20: el mejor desempeño posible (puntaje 100) correspondía a 1 hora y 0 USD; la OMA recomienda selectividad por gestión de riesgo (Convenio de Kioto Revisado). Resto por percentiles. Limitaciones: Doing Business se discontinuó en 2021 tras irregularidades en los datos de algunas ediciones; mide un caso hipotético por la ciudad principal. Enterprise Surveys solo cubre firmas formales que comercian, con muestras chicas.
- **D. Gobernanza y política EXCOM.** Revela captura o discrecionalidad: normas digitales con criterios arbitrarios en canal rojo son una contradicción típica. Afecta inventarios de seguridad y contratos con penalidades.
- **E. Evolución.** DB 2006-2015 y 2016-2019 no son comparables entre sí (cambió el caso). B-READY (Banco Mundial, primer informe 2024) es el sucesor.
- **F. Fuentes.** Banco Mundial (Doing Business, Enterprise Surveys, LPI, B-READY), OMA, OMC (Acuerdo de Facilitación), OCDE (Trade Facilitation Indicators), aduanas nacionales.
- **Variables en la base:** `db_tiempo_export_frontera_h`, `db_tiempo_import_frontera_h`, `db_tiempo_export_total_h`, `db_tiempo_import_total_h`, `empresas_dias_despacho_import_menos_export`, `lpi_brecha_infraestructura_menos_aduanas`, `afc_gestion_riesgo_pct`, `db_puntaje_comercio_transfronterizo`, `db_tiempo_export_documental_h`, `db_tiempo_import_documental_h`, `empresas_dias_despacho_export`, `empresas_dias_despacho_import`, `lpi_aduanas_1a5`, `untf_formalidades_pct`, `untf_gestion_riesgo_plena`, `untf_prearribo_pleno`
- **Vacíos de datos:** B-READY, % de canal rojo y OCDE TFI no están en una API habilitada.

### 11. Ventanilla única, digitalización EXCOM y trazabilidad de origen
*Aduanas, EXCOM y facilitación del comercio · transversal*

- **A. Conceptualización.** Si los trámites de comercio exterior se hacen en un solo punto electrónico, con documentos digitales intercambiables entre países y certificados de origen verificables. Representa capacidad institucional digital (de iure) y su uso real.
- **B. Variables y métricas.** Normativo: existencia y alcance de la ventanilla única, aceptación de documentos electrónicos, certificado de origen electrónico, implementación de medidas de comercio sin papel (Encuesta ONU). Proxy: documentos exigidos (DB 2006-2015), horas de cumplimiento documental. Fórmula: % de implementación = medidas implementadas / medidas evaluadas (Encuesta Global ONU de Facilitación del Comercio Digital y Sostenible).
- **C. Interpretación.** Favorable: Ventanilla única integral con intercambio transfronterizo (ej. eCO, ePhyto). Desfavorable: Ventanilla 'electrónica' que exige papel en paralelo. Referencias: Encuesta ONU: escala de implementación total, parcial, piloto, en planificación, nula. Limitaciones: Lo que el gobierno informa (de iure) puede no reflejar el uso.
- **D. Gobernanza y política EXCOM.** Mide la coordinación entre aduana, sanidad, agricultura y el sector privado.
- **E. Evolución.** Crecimiento de ePhyto (CIPF) y certificados de origen digitales desde 2015.
- **F. Fuentes.** Encuesta Global ONU (untfsurvey.org), OMC base del Acuerdo de Facilitación (tfadatabase.org), OCDE TFI, Doing Business.
- **Variables en la base:** `db_tiempo_export_documental_h`, `db_tiempo_import_documental_h`, `afc_implementacion_pct`, `afc_ventanilla_unica_pct`, `db_documentos_export_n`, `db_documentos_import_n`, `untf_certificado_origen_electronico_pleno`, `untf_puntaje_general_pct`, `untf_sin_papel_pct`, `untf_sin_papel_transfronterizo_pct`, `untf_ventanilla_unica_plena`, `db_costo_export_documental_usd`, `db_costo_import_documental_usd`, `untf_certificado_sanitario_electronico_pleno`
- **Vacíos de datos:** Cubierto: Encuesta ONU (180 países, 2015-2025) y AFC de la OMC (127 miembros en desarrollo). Falta el uso real de la ventanilla única (lo declarado no es lo usado).

### 12. Estabilidad de regímenes no arancelarios, licencias y compliance
*Aduanas, EXCOM y facilitación del comercio · transversal*

- **A. Conceptualización.** Cuántas licencias, permisos y medidas no arancelarias se exigen y cuán seguido cambian. Representa riesgo regulatorio para el operador: no el arancel, sino el permiso.
- **B. Variables y métricas.** De facto: días para obtener una licencia de importación, empresas que ven la aduana como obstáculo grave, pedidos de pagos informales para licencias (Enterprise Surveys); asimetría import-export. Normativo: número de medidas no arancelarias notificadas (UNCTAD TRAINS). Fórmula: Rotación normativa = medidas nuevas + derogadas por año / stock de medidas.
- **C. Interpretación.** Favorable: Pocas licencias, plazos fijos, cambios anunciados con antelación (art. 2 del AFC: consulta). Desfavorable: Licencias no automáticas discrecionales y cambios por resolución sin aviso. Referencias: Percentiles del panel. Limitaciones: Las empresas que no comercian no sufren el obstáculo y no lo reportan.
- **D. Gobernanza y política EXCOM.** Muestra el uso del permiso como herramienta de política (control de importaciones).
- **E. Evolución.** Episodios de licencias no automáticas y su desmonte; controles de exportación de 2020-2022.
- **F. Fuentes.** Enterprise Surveys, UNCTAD TRAINS (medidas no arancelarias), OMC (notificaciones), Doing Business.
- **Variables en la base:** `empresas_dias_despacho_import_menos_export`, `db_puntaje_comercio_transfronterizo`, `afc_implementacion_pct`, `db_documentos_export_n`, `db_documentos_import_n`, `db_asimetria_import_export_h`, `afc_categoria_a_pct`, `empresas_aduana_mayor_obstaculo_pct`, `empresas_aduana_obstaculo_grave_pct`, `empresas_dias_licencia_import`, `empresas_regalo_licencia_import_pct`, `calidad_regulatoria`, `efectividad_gobierno`, `untf_transparencia_pct`
- **Vacíos de datos:** TRAINS: sin acceso abierto habilitado.

### 13. Lead time puerta a puerta y variabilidad (OTIF / confiabilidad de itinerario)
*Tiempos, confiabilidad y costos operativos logísticos · transversal*

- **A. Conceptualización.** Tiempo total desde que la carga sale del origen hasta que llega al destino, y su dispersión. Representa la confiabilidad de la cadena, que importa más que la velocidad media: con alta variabilidad hay que tener más inventario.
- **B. Variables y métricas.** De facto: LPI puntualidad, lead time mediano de exportación e importación (2007-2018), días de despacho de empresas; confiabilidad de itinerario de navieras (Sea-Intelligence, pago); OTIF de operadores. Normativo: tiempo total del caso DB. Fórmula: Variabilidad = (p95 - p50) / p50; OTIF = pedidos a tiempo y completos / pedidos.
- **C. Interpretación.** Favorable: Lead time corto y p95 cercano a p50; LPI puntualidad alto con intervalo estrecho. Desfavorable: Variabilidad alta aunque la media sea aceptable. Referencias: Percentiles del panel; el LPI publica intervalos de confianza: si se superponen, dos países no son distinguibles. Limitaciones: El LPI es percepción de operadores extranjeros y depende de cuántos evalúan al país.
- **D. Gobernanza y política EXCOM.** Afecta la previsibilidad de contratos y el capital de trabajo inmovilizado.
- **E. Evolución.** Caída de confiabilidad de itinerarios en 2021 y recuperación desde 2023.
- **F. Fuentes.** LPI del Banco Mundial, Enterprise Surveys, Doing Business, navieras y Sea-Intelligence (pago).
- **Variables en la base:** `db_tiempo_export_total_h`, `db_tiempo_import_total_h`, `empresas_dias_despacho_export`, `empresas_dias_despacho_import`, `lpi_ancho_intervalo`, `lpi_brecha_puntualidad_menos_general`, `afc_tiempos_liberacion_pct`, `db_tiempo_export_dias_2006_2015`, `db_tiempo_import_dias_2006_2015`, `lead_time_export_mediana_dias`, `lead_time_import_mediana_dias`, `lpi_general_1a5`, `lpi_general_lim_inf`, `lpi_general_lim_sup`, `lpi_general_puesto`, `lpi_puntualidad_1a5`, `untf_publica_tiempos_liberacion`
- **Vacíos de datos:** Confiabilidad de itinerario por país: pago.

### 14. Costo logístico modal por tonelada-kilómetro y recargos operativos
*Tiempos, confiabilidad y costos operativos logísticos · transversal*

- **A. Conceptualización.** Cuánto cuesta mover una tonelada un km en cada modo, más los costos de frontera y los recargos (combustible, congestión, peajes). Representa la fricción económica de la logística, sin entrar en precios generales.
- **B. Variables y métricas.** Normativo: costo documental y fronterizo del caso DB (USD). De facto: LPI envíos a precios competitivos, tarifas de flete (índices de mercado), costo de transporte y seguro sobre el valor CIF (OCDE ITIC). Fórmula: Costo por t-km = tarifa / (toneladas × km); ad valorem = (CIF - FOB) / FOB.
- **C. Interpretación.** Favorable: Costos bajos y estables con competencia entre transportistas. Desfavorable: Recargos opacos, costos fronterizos altos o crecientes. Referencias: Percentiles del panel; los costos DB están en USD corrientes del caso, no por tonelada. Limitaciones: Las tarifas varían por ruta y temporada; los índices de flete (Drewry, Freightos) son por ruta.
- **D. Gobernanza y política EXCOM.** Revela poder de mercado (cartelización del transporte, gremios) y costos regulatorios.
- **E. Evolución.** Fletes de contenedor 2021-2022 varias veces los de 2019 y normalización posterior.
- **F. Fuentes.** Doing Business, LPI, OCDE ITIC, índices Drewry WCI y Freightos FBX, cámaras de transporte.
- **Variables en la base:** `db_costo_export_total_usd`, `db_costo_import_total_usd`, `db_costo_export_contenedor_usd_2006_2015`, `db_costo_export_documental_usd`, `db_costo_export_frontera_usd`, `db_costo_import_contenedor_usd_2006_2015`, `db_costo_import_documental_usd`, `db_costo_import_frontera_usd`, `lpi_envios_internacionales_1a5`
- **Vacíos de datos:** ITIC (OCDE) es bilateral por producto: integrarlo exige un desarrollo aparte.

### 15. Demoras, estadías, congestión en patios y cuellos de botella crónicos
*Tiempos, confiabilidad y costos operativos logísticos · transversal*

- **A. Conceptualización.** Tiempo que la carga y los equipos esperan sin moverse: demurrage y detention, colas de camiones, patios saturados. Representa fricción crónica y señales de saturación.
- **B. Variables y métricas.** De facto: empresas que eligen el transporte como su mayor obstáculo; dwell time; espera en rada; colas de camiones (GPS). Costos de demurrage y detention (estudios de mercado). Fórmula: Índice de congestión = espera media / tiempo de servicio; ventana mensual.
- **C. Interpretación.** Favorable: Esperas bajas y estables. Desfavorable: Congestión recurrente en temporada (cosecha) que no se resuelve. Referencias: Percentiles del panel y del propio nodo. Limitaciones: Los promedios anuales ocultan picos estacionales.
- **D. Gobernanza y política EXCOM.** Coordinación de turnos, horarios y espacio de patio entre terminal, aduana y transporte.
- **E. Evolución.** Congestión 2021-2022 en los puertos de la costa oeste de EE. UU. y en China.
- **F. Fuentes.** Enterprise Surveys, CPPI, UNCTAD, IMF PortWatch, autoridades portuarias.
- **Variables en la base:** `empresas_transporte_mayor_obstaculo_pct`, `empresas_dias_despacho_import`, `efectividad_gobierno`, `lead_time_import_mediana_dias`
- **Vacíos de datos:** Esperas en rada y colas de camiones: sin fuente abierta. IMF PortWatch (escalas, toneladas, concentración entre puertos y disrupciones) ya tiene lector, pero el servidor ArcGIS que lo sirve rechaza las consultas por cupo compartido con todos sus usuarios; se reintenta en cada corrida mensual.

### 16. Capacidad, modernización y disponibilidad de depósitos y centros de distribución
*Almacenamiento, distribución y última milla · transversal*

- **A. Conceptualización.** Stock de superficie logística cubierta (depósitos, centros de distribución, depósitos fiscales), su vacancia, antigüedad y estándar técnico (altura libre, pisos, muelles, sistemas de gestión), y la competencia de los operadores que la gestionan. Representa capacidad de almacenamiento y calidad del servicio en los nodos interiores. Es estratégico porque sin depósitos modernos cerca de puertos y ciudades la cadena compensa con más inventario o más viajes.
- **B. Variables y métricas.** De facto: LPI competencia y calidad logística (percepción), empresas con certificación de calidad internacional (Enterprise Surveys). Estructural: m² de depósitos clase A, vacancia, edad media del stock, depósitos fiscales habilitados. Simples: m², vacancia. Compuesto: índice de modernización (clase A / stock total). Fórmula: Vacancia = m² disponibles / m² totales (trimestral); m² por habitante urbano; ventana anual.
- **C. Interpretación.** Favorable: Vacancia moderada (hay oferta sin sobreconstrucción), stock moderno, operadores certificados en competencia. Desfavorable: Vacancia casi nula (escasez que encarece alquileres y fuerza a usar terminales como depósito) o stock obsoleto. Referencias: Percentiles del panel; la vacancia de equilibrio es la que publican las consultoras para cada mercado (no hay estándar internacional). Limitaciones: Los datos inmobiliarios son privados y cubren las ciudades principales; la certificación de calidad de las empresas es un proxy general, no logístico.
- **D. Gobernanza y política EXCOM.** Zonificación urbana, permisos, regímenes de depósito fiscal y zonas francas: revela si el Estado facilita o traba la localización logística cerca de la demanda.
- **E. Evolución.** 5 años: expansión por comercio electrónico 2020-2022 y luego ajuste. 10-20 años: automatización (sistemas AS/RS) y relocalización cerca de mercados (nearshoring). Señal temprana: vacancia que cae bajo el nivel histórico con alquileres en suba.
- **F. Fuentes.** LPI, Enterprise Surveys, consultoras inmobiliarias (CBRE, JLL, Cushman & Wakefield), cámaras de operadores logísticos, aduanas (depósitos fiscales).
- **Variables en la base:** `lpi_competencia_logistica_1a5`, `inversión con participación privada en transporte (IE.PPI.TRAN) - paso desarrollo_urbano`, `empresas_certificacion_calidad_pct`
- **Vacíos de datos:** m², vacancia y stock clase A: fuentes privadas, no hay base abierta comparable.

### 17. Cadena de frío integral y manejo de cargas peligrosas y especiales
*Almacenamiento, distribución y última milla · transversal*

- **A. Conceptualización.** Capacidad de mantener la temperatura de punta a punta (alimentos, farma, vacunas) y de manipular mercancías peligrosas y sobredimensionadas con seguridad y cumplimiento. Representa capacidad técnica especializada y riesgo de pérdida o accidente. Es estratégico para exportadores de perecederos y para la seguridad sanitaria.
- **B. Variables y métricas.** Proxy de facto: empresas con cortes eléctricos, cortes por mes y duración (la energía es la primera condición del frío). Estructural: m³ de cámaras de frío, enchufes reefer en terminales, certificaciones (CEIV Pharma de IATA, buenas prácticas de distribución). Normativo: adhesión al Código IMDG (OMI) y al ADR o equivalente para carretera. Simples: cortes. Compuesto: índice de capacidad de frío. Fórmula: Pérdida en frío = producto descartado por quiebre de temperatura / producto despachado; horas de corte por mes = cortes × duración; ventana anual.
- **C. Interpretación.** Favorable: Suministro eléctrico estable, cámaras y reefer suficientes, certificaciones, cumplimiento de normas de mercancías peligrosas. Desfavorable: Cortes frecuentes y largos, frío solo en la ciudad principal, accidentes con peligrosas. Referencias: Percentiles del panel; las normas técnicas (IMDG, ADR, buenas prácticas de la OMS para productos sensibles a la temperatura) fijan requisitos, no promedios nacionales. Limitaciones: Los cortes eléctricos son proxy indirecto y vienen de encuestas a empresas con años distintos por país.
- **D. Gobernanza y política EXCOM.** Coordinación entre agencias sanitarias, energía, aduana y operadores; revela si las cadenas críticas (vacunas, alimentos) tienen respaldo.
- **E. Evolución.** Vacunas COVID-19 en 2021: prueba de estrés mundial de la cadena de frío (ultrafrío). 10-20 años: crecimiento de la farma biológica y de los perecederos de alto valor.
- **F. Fuentes.** Enterprise Surveys, Global Cold Chain Alliance, OMS (buenas prácticas), FAO (pérdidas de alimentos), OMI (Código IMDG), CEPE (ADR), IATA (CEIV Pharma).
- **Variables en la base:** `empresas_cortes_electricos_pct`, `empresas_cortes_electricos_por_mes`, `empresas_duracion_corte_electrico_h`, `untf_certificado_sanitario_electronico_pleno`, `Doing Business 'obtener electricidad' y confiabilidad del suministro (SAIDI/SAIFI) - paso desarrollo_urbano`
- **Vacíos de datos:** Capacidad de frío y accidentes con mercancías peligrosas por país: sin base abierta.

### 18. Capilaridad de distribución urbana, congestión y última milla
*Almacenamiento, distribución y última milla · transversal*

- **A. Conceptualización.** Facilidad y costo para llegar al consumidor o comercio final en ciudades densas: red vial urbana, congestión, ventanas de carga, alternativas (microhubs, bicicletas de carga, lockers) y cobertura postal. Representa el tramo más caro y contaminante por unidad.
- **B. Variables y métricas.** Contexto: población urbana y en aglomeraciones de más de 1 millón, km de metro, densidad y red vial urbana (paso desarrollo_urbano). De facto: empresas que ven el transporte como obstáculo, índices de tráfico (TomTom, pago), desempeño postal (UPU 2IPD). Simples: congestión. Compuesto: capilaridad = puntos de entrega accesibles por km² y hora. Fórmula: Velocidad media de reparto = km recorridos / horas de reparto; tiempo perdido por congestión = tiempo real / tiempo a flujo libre - 1.
- **C. Interpretación.** Favorable: Congestión moderada, regulación clara de carga y descarga, red postal confiable. Desfavorable: Congestión alta con restricciones de horario sin alternativas. Referencias: Percentiles del panel entre países de urbanización comparable. Limitaciones: Los promedios nacionales ocultan las diferencias entre ciudades; la última milla rural tiene otro problema (distancia, no congestión).
- **D. Gobernanza y política EXCOM.** Gobiernos locales (ordenanzas de carga, zonas de bajas emisiones) y coordinación con la política nacional; afecta el abasto urbano.
- **E. Evolución.** Comercio electrónico 2020-2022, microhubs y vehículos eléctricos de reparto.
- **F. Fuentes.** Banco Mundial, paso desarrollo_urbano (GHSL), metro_ciudades, Unión Postal Universal (2IPD), TomTom Traffic Index (pago).
- **Variables en la base:** `poblacion`, `helipuertos_n`, `empresas_transporte_obstaculo_grave_pct`, `densidad urbana, red vial urbana y exposición a inundaciones (GHSL) - paso desarrollo_urbano`, `poblacion_aglomeraciones_1m_pct`, `metro_km`, `poblacion_urbana_pct`
- **Vacíos de datos:** 2IPD de la UPU y tráfico urbano: no habilitados.

### 19. Robo, merma, piratería y seguridad en corredores y terminales
*Seguridad de la carga y resiliencia operativa · transversal*

- **A. Conceptualización.** Probabilidad y magnitud de pérdida de carga por delito en tránsito, en nodos o en el mar (robo de camiones, robo en depósitos, piratería y robo armado contra buques). Representa riesgo operativo que se paga en seguros, custodia, rutas más largas e inventario extra.
- **B. Variables y métricas.** De facto: valor perdido por robo en envíos al mercado interno (% del valor), empresas con pérdidas por robo, delito como obstáculo grave (Enterprise Surveys); incidentes de piratería y robo armado en aguas del país (IMB, ReCAAP); mortalidad vial (seguridad del corredor). Simples: tasas. Compuesto: índice de riesgo de corredor. Fórmula: Tasa de pérdida = valor robado / valor despachado; incidentes marítimos por 1.000 escalas; ventana anual con promedio móvil de 3 años (eventos raros).
- **C. Interpretación.** Favorable: Pérdidas bajas y estables, sin incidentes marítimos. Desfavorable: Pérdidas altas o en suba, robo con violencia en rutas, incidentes en fondeaderos. Referencias: Percentiles del panel; la OMI y el IMB clasifican incidentes, no fijan umbrales. Limitaciones: Subreporte fuerte: muchos robos no se denuncian para no encarecer seguros; las encuestas a empresas tienen años distintos por país.
- **D. Gobernanza y política EXCOM.** Capacidad de fuerzas de seguridad, justicia y prefecturas; revela si los corredores logísticos tienen control territorial.
- **E. Evolución.** Piratería somalí 2008-2012 y su reaparición desde 2023; golfo de Guinea; robo de carga en corredores urbanos latinoamericanos. Señal temprana: suba de primas y de pedidos de custodia.
- **F. Fuentes.** Enterprise Surveys, IMB Piracy Reporting Centre, ReCAAP ISC, OMI (GISIS), TT Club y BSI (pago), estadísticas criminales nacionales.
- **Variables en la base:** `mortalidad_transito_x100k`, `empresas_con_perdidas_robo_pct`, `empresas_delito_obstaculo_grave_pct`, `empresas_perdida_robo_envios_pct`, `muertes_conflictos_armados`, `indice_estado_derecho`
- **Vacíos de datos:** Incidentes de piratería por país (IMB, GISIS): no habilitados.

### 20. Certificaciones de seguridad (OEA/AEO, C-TPAT) y control antinarcóticos y de contrabando
*Seguridad de la carga y resiliencia operativa · transversal*

- **A. Conceptualización.** Existencia, alcance y reconocimiento mutuo de programas de Operador Económico Autorizado (OEA) y de seguridad de la cadena (C-TPAT en EE. UU.), y eficacia del control de drogas y contrabando. Representa la confianza entre aduanas y operadores: más OEA permite inspeccionar menos a los confiables y concentrar el control en el riesgo.
- **B. Variables y métricas.** Normativo: programa OEA vigente (1/0), acuerdos de reconocimiento mutuo firmados (número y con qué socios). De facto: empresas certificadas OEA y su peso en el comercio; incautaciones (UNODC); control de la corrupción y estado de derecho (WGI); empresas con certificación de calidad (contexto). Compuesto: cobertura OEA ponderada por comercio. Fórmula: Cobertura OEA = comercio declarado por OEA / comercio total; ARM cubiertos = comercio con socios con ARM / comercio total.
- **C. Interpretación.** Favorable: Programa OEA maduro con ARM con los principales socios y alta participación del comercio. Desfavorable: Sin programa, o programa de papel con pocas empresas; corrupción en frontera. Referencias: Marco normativo SAFE de la OMA (2005, actualizado) como estándar de referencia. Limitaciones: Contar empresas OEA no dice volumen; las incautaciones dependen del esfuerzo de control, no solo del flujo ilícito.
- **D. Gobernanza y política EXCOM.** Revela cooperación aduanera internacional y confianza público-privada; la tensión central es seguridad (más control) frente a velocidad.
- **E. Evolución.** C-TPAT desde 2001, Marco SAFE desde 2005, primer ARM (EE. UU.-Nueva Zelanda) en 2007; contaminación de contenedores con cocaína en puertos sudamericanos y europeos como tendencia de la última década.
- **F. Fuentes.** OMA (Compendio de programas OEA), CBP (C-TPAT y ARM), UNODC (incautaciones), WGI (ya en el proyecto), aduanas nacionales.
- **Variables en la base:** `empresas_certificacion_calidad_pct`, `indice_estado_derecho`, `afc_oea_pct`, `untf_oea_pleno`, `indice_control_corrupcion`
- **Vacíos de datos:** Programa OEA: cubierto lo normativo (Encuesta ONU y AFC art. 7.7). Faltan empresas certificadas y ARM (compendio de la OMA, wcoomd.org) e incautaciones (UNODC): no habilitados.

### 21. Continuidad operativa ante paros, conflictos laborales y bloqueos
*Seguridad de la carga y resiliencia operativa · transversal*

- **A. Conceptualización.** Frecuencia, duración y alcance de huelgas y cierres patronales en transporte y almacenamiento (portuarios, camioneros, ferroviarios, controladores aéreos) y bloqueos de rutas. Representa riesgo de interrupción por conflicto social.
- **B. Variables y métricas.** De facto: días no trabajados por 1.000 trabajadores en transporte (OIT), cantidad de huelgas, días no trabajados totales, razón transporte / toda la economía; bloqueos de rutas (ACLED). Simples: tasas y conteos. Compuesto: días de interrupción ponderados por el nodo afectado. Fórmula: Días no trabajados × 1.000 / trabajadores del sector; razón = tasa del transporte / tasa total; ventana anual con promedio de 3 años.
- **C. Interpretación.** Favorable: Conflictividad baja y negociación institucionalizada (servicios mínimos acordados). Desfavorable: Paros recurrentes en puertos o transporte y bloqueos frecuentes. Referencias: Percentiles; razón transporte / total > 1 indica un sector más conflictivo que el promedio. Limitaciones: Cobertura OIT limitada y con definiciones nacionales distintas (umbral de huelga a registrar); CIIU 3 I incluye comunicaciones.
- **D. Gobernanza y política EXCOM.** Relaciones laborales, capacidad de mediación del Estado y poder de los gremios en nodos críticos (un paro portuario corta la cadena aunque el resto funcione).
- **E. Evolución.** Paros portuarios en la costa este de EE. UU. (2024) y del Pacífico; paros de camioneros (Brasil 2018). Señal temprana: negociaciones colectivas vencidas en puertos clave.
- **F. Fuentes.** OIT ILOSTAT (STR_*), ACLED (bloqueos, requiere clave), sindicatos y cámaras.
- **Variables en la base:** `empresas_cortes_electricos_pct`, `huelgas_transporte_sobre_total`, `huelgas_total_dias_x1000`, `huelgas_transporte_cantidad`, `huelgas_transporte_dias_no_trabajados`, `huelgas_transporte_dias_x1000`
- **Vacíos de datos:** ACLED requiere clave; datos OIT de transporte recientes en ~40 países.

### 22. Dependencia de hubs extranjeros, transbordos y chokepoints
*Geopolítica de rutas y exposición externa · transversal*

- **A. Conceptualización.** Qué parte del movimiento internacional del país depende de operadores, hubs de transbordo o estrechos que no controla (Suez, Panamá, Malaca, Ormuz, Bab el-Mandeb, Bósforo, Gibraltar). Representa exposición externa de la red. Permite saber si un cierre lejano corta el abastecimiento propio. Es estratégico porque la concentración en un megahub abarata en tiempos normales y amplifica el daño cuando falla.
- **B. Variables y métricas.** De facto: % del CO2 de salida marítima operado por buques no residentes y % de la carga aérea carguera operada por aerolíneas extranjeras (telemetría OCDE); LSCI; flota propia; país sin litoral (1/0). Con PortWatch: participación del comercio que cruza cada chokepoint y puertos de transbordo. Simples: % operado por extranjeros. Compuesto: exposición = Σ (participación por chokepoint × probabilidad histórica de disrupción). Fórmula: pct extranjeros = 100 × CO2 no residentes / CO2 total de salida (ventana anual); exposición a chokepoints = Σ_c (t que cruzan c / t totales del país) en la ventana de los últimos 12 meses.
- **C. Interpretación.** Favorable: Rutas y operadores diversificados, transbordo repartido entre más de un hub, flota o servicios propios para cargas críticas. Desfavorable: Un estrecho o un hub extranjero concentra la carga; país sin litoral con un solo puerto de tránsito. Referencias: Sin umbral normativo. Un porcentaje alto de operadores extranjeros es normal en países chicos: se compara entre pares de igual tamaño y acceso marítimo; la alerta es su suba con caída de LSCI. Limitaciones: El CO2 por residencia del operador es un proxy de actividad (depende del tamaño y velocidad de los buques), no de toneladas. La bandera de conveniencia separa bandera, propietario y operador.
- **D. Gobernanza y política EXCOM.** Toca la soberanía operativa: reserva de cargas, acuerdos de tránsito con vecinos (países sin litoral, Convención de Nueva York de 1965 sobre comercio de tránsito), estrategia de hub propio frente a ser feeder.
- **E. Evolución.** 5 años: encallamiento del Ever Given (marzo 2021, Suez cerrado 6 días), sequía del canal de Panamá 2023-2024 (cupos de tránsito), ataques en el mar Rojo desde noviembre 2023 (desvío por el Cabo de Buena Esperanza). 10-20 años: ascenso de hubs de transbordo en el Mediterráneo, el Golfo y Asia. Señal temprana: más días de tránsito por desvíos y concentración del transbordo.
- **F. Fuentes.** OCDE (emisiones marítimas y aéreas por residencia, con AIS), IMF PortWatch (chokepoints y puertos), UNCTAD (Review of Maritime Transport, LSCI), CIA World Factbook.
- **Variables en la base:** `conectividad_maritima_lsci`, `puertos_total`, `es_sin_litoral`, `flota_mercante_buques`, `flota_mercante_portacontenedores`, `portwatch_hhi_puertos`, `portwatch_participacion_puerto_principal_pct`, `costa_km`, `pct_co2_buques_operados_extranjeros`, `pct_co2_carga_aerea_operada_extranjeras`, `co2_buques_salida_operadores_extranjeros_t`, `co2_vuelos_carga_salida_extranjeras_t`, `dependencia de importaciones de energía y alimentos - paso macroeconomia`, `diversificación y concentración de exportaciones (Theil, FMI) - paso macroeconomia`
- **Vacíos de datos:** Comercio por chokepoint: sin fuente abierta habilitada. IMF PortWatch (escalas, toneladas, concentración entre puertos y disrupciones) ya tiene lector, pero el servidor ArcGIS que lo sirve rechaza las consultas por cupo compartido con todos sus usuarios; se reintenta en cada corrida mensual.

### 23. Exposición a sanciones, restricciones de tránsito y disputas territoriales
*Geopolítica de rutas y exposición externa · transversal*

- **A. Conceptualización.** Riesgo de que sanciones (propias o de terceros), conflictos armados, cierres de espacio aéreo o disputas de límites bloqueen rutas, encarezcan seguros o impidan operar con ciertos socios. Representa riesgo geopolítico sobre el flujo físico y documental (bancos, navieras y aseguradoras se retiran ante el riesgo de cumplimiento).
- **B. Variables y métricas.** De facto: conflictos armados y muertes (UCDP), conflictos interestatales; reclamos territoriales (master); sanciones vigentes como país objetivo o como emisor (OpenSanctions, Global Sanctions Data Base); zonas de riesgo de guerra declaradas por aseguradoras (Joint War Committee). Normativo: regímenes de control de exportaciones. Simples: 1/0 y conteos. Compuesto: índice de exposición ponderado por la participación del socio sancionado en el comercio. Fórmula: Exposición = Σ_s (comercio con socio s / comercio total) × 1[s sancionado o en conflicto]; ventana anual, con marca de inicio y fin de cada medida.
- **C. Interpretación.** Favorable: Sin sanciones relevantes, sin conflictos en sus corredores, disputas limítrofes resueltas. Desfavorable: Sanciones sectoriales sobre transporte o finanzas del comercio; conflicto activo en una ruta principal. Referencias: Variables binarias y conteos: no se puntúan por percentiles sino por presencia y duración. Limitaciones: Las sanciones tienen alcances muy distintos (individuos, sectores, embargos totales): contarlas sin ponderar engaña. Los reclamos territoriales son una carga manual del master.
- **D. Gobernanza y política EXCOM.** Política exterior y cumplimiento: el país puede quedar expuesto por sanciones de terceros (efecto extraterritorial) aunque no sea objetivo. Afecta la estabilidad del abasto de energía, granos y fertilizantes.
- **E. Evolución.** Sanciones a Rusia desde 2022 y tope al precio del petróleo; cierre del espacio aéreo ruso; controles de exportación de semiconductores desde 2022. Señal temprana: primas de seguro de guerra y desvío de navieras.
- **F. Fuentes.** UCDP vía OWID (ya en el proyecto), reclamos territoriales del master, OpenSanctions, Global Sanctions Data Base (Drexel), OFAC, UE, ONU, Joint War Committee.
- **Variables en la base:** `muertes_conflictos_armados`, `reclamos territoriales (rel_reclamo_territorial, carga manual del master)`, `n_organizaciones_clave`, `n_conflictos_interestatales`
- **Vacíos de datos:** Base de sanciones abierta (opensanctions.org): no habilitada.

### 24. Diversificación de corredores alternativos y redundancia transfronteriza
*Geopolítica de rutas y exposición externa · transversal*

- **A. Conceptualización.** Cantidad y capacidad de rutas alternativas para el comercio: otros puertos, otros pasos fronterizos, otros modos y otros vecinos. Representa capacidad de recuperación (MTTR: tiempo medio de recuperación) ante el cierre de un corredor.
- **B. Variables y métricas.** Estructural: vecinos y km de frontera, puertos, aeropuertos, acuerdos regionales de comercio y tránsito, país sin litoral. De facto: LSCI, número de navieras, reparto modal. Compuesto: índice de redundancia = número efectivo de corredores (1 / HHI de participación por corredor). Fórmula: Corredores efectivos = 1 / Σ_c (participación del corredor c)²; MTTR = días hasta recuperar el volumen previo tras una disrupción (series mensuales).
- **C. Interpretación.** Favorable: Varios corredores con capacidad comparable y acuerdos de tránsito vigentes. Desfavorable: Un único corredor domina; alternativas solo nominales (sin capacidad ni servicios). Referencias: Corredores efectivos < 2 = dependencia alta (equivale a un corredor con más de ~70 % de la carga). Resto por percentiles. Limitaciones: Una alternativa que existe en el mapa no es capacidad disponible: hay que mirar servicios y tiempos. Sin datos por corredor, la base solo tiene los componentes estructurales.
- **D. Gobernanza y política EXCOM.** Integración regional (acuerdos de tránsito, controles integrados, corredores bioceánicos) y planificación de contingencias; un país sin redundancia tiene menor poder de negociación con el operador dominante.
- **E. Evolución.** 20 años: corredores bioceánicos sudamericanos, corredor medio transcaspiano, puentes terrestres. Coyuntura: cierres de frontera de 2020 y por conflictos. Señal temprana: concentración creciente en un corredor.
- **F. Fuentes.** CIA World Factbook (fronteras, puertos, aeropuertos), alianzas del proyecto (acuerdos), UNCTAD (LSCI), ITF, IMF PortWatch.
- **Variables en la base:** `conectividad_maritima_lsci`, `es_sin_litoral`, `portwatch_hhi_puertos`, `portwatch_puertos_activos`, `afc_transito_pct`, `untf_cooperacion_institucional_pct`, `fronteras_terrestres_km`, `n_paises_limitrofes`, `n_organizaciones_clave`
- **Vacíos de datos:** Participación de la carga por corredor: sin fuente abierta (PortWatch cubriría la parte marítima).

### 25. Adopción de PCS (Port Community Systems), EDI, IoT y gemelos digitales
*Digitalización, datos y visibilidad de cadena · transversal*

- **A. Conceptualización.** Grado en que puertos, aduanas, transportistas y depósitos intercambian datos de forma electrónica y estandarizada (PCS, EDI, mensajes UN/EDIFACT, API), y uso de sensores (IoT) y gemelos digitales para planificar. Representa capacidad digital de la comunidad logística. Es estratégico porque sin intercambio de datos cada actor reingresa información y la cadena se vuelve opaca.
- **B. Variables y métricas.** De facto: LPI rastreo (percepción), usuarios de internet y banda ancha (contexto). Normativo: PCS operativo en el puerto principal (1/0), implementación de comercio sin papel (Encuesta ONU). Simples: 1/0. Compuesto: madurez digital (escala de 0 a 4 por componente). Fórmula: Madurez = promedio de componentes (PCS, ventanilla única, EDI con navieras, IoT en terminales) en escala 0-4; ventana bienal (Encuesta ONU).
- **C. Interpretación.** Favorable: PCS integrado con aduana y ventanilla única; rastreo en tiempo real de contenedores. Desfavorable: Comunicación por correo y papel; sistemas aislados por organismo. Referencias: Encuesta ONU: implementación total / parcial / piloto / planificada / nula. Limitaciones: La existencia de un PCS no dice su uso ni su cobertura de actores; internet es solo contexto.
- **D. Gobernanza y política EXCOM.** Revela quién gobierna los datos (autoridad portuaria, aduana, privados) y si hay interoperabilidad; el PCS es un bien club que necesita coordinación público-privada.
- **E. Evolución.** 10-20 años: de EDI a API y plataformas; fracaso de TradeLens (cerrada en 2023) muestra el límite de las plataformas privadas. Señal temprana: proyectos de ventanilla única portuaria (obligatoria en la UE desde 2025, Reglamento 2019/1239 de la EMSWe).
- **F. Fuentes.** LPI, Encuesta Global ONU de Facilitación del Comercio Digital y Sostenible, IPCSA (asociación de PCS), UNCTAD, UIT (ya en el proyecto: internet y banda ancha).
- **Variables en la base:** `untf_sin_papel_pct`, `untf_sin_papel_transfronterizo_pct`, `lpi_rastreo_1a5`, `banda_ancha_fija_x100`, `usuarios_internet_pct`
- **Vacíos de datos:** Inventario de PCS por puerto e IoT: sin base abierta. La Encuesta ONU (sin papel y sin papel transfronterizo) cubre la parte de iure.

### 26. Integridad de datos logísticos, aduanas predictivas y ciberseguridad operativa
*Digitalización, datos y visibilidad de cadena · transversal*

- **A. Conceptualización.** Calidad y confiabilidad de los datos que mueve la cadena (declaraciones, manifiestos), uso de análisis de riesgo predictivo en aduana y capacidad para resistir ciberataques a puertos, navieras y aduanas. Representa riesgo informacional y su gobernanza.
- **B. Variables y métricas.** De facto: pedidos de pagos informales para licencias de importación (señal de manipulación del dato y del trámite), control de la corrupción (WGI). Normativo: Global Cybersecurity Index de la UIT (pendiente, ver vacíos), leyes de ciberdelito y firma electrónica. De facto: incidentes cibernéticos en logística (bases de incidentes). Fórmula: Brecha de integridad = diferencia entre valores declarados de exportación del socio e importación propia (estadística espejo) / comercio total.
- **C. Interpretación.** Favorable: Gestión de riesgo con datos de calidad, baja brecha espejo, protocolos de ciberseguridad. Desfavorable: Alta brecha espejo (subfacturación o contrabando), pagos informales, sin protocolos. Referencias: Percentiles; la brecha espejo tiene ruido normal por CIF/FOB y tiempos de tránsito. Limitaciones: La estadística espejo mezcla errores, tiempos y fraude: es una señal, no una prueba.
- **D. Gobernanza y política EXCOM.** Revela la capacidad de la aduana de detectar fraude sin inspeccionar todo (selectividad basada en datos) y la exposición de la cadena a ataques.
- **E. Evolución.** Ataque NotPetya a Maersk (2017) y ataques a puertos (2021-2023) mostraron la fragilidad digital. Señal temprana: nuevos incidentes y paralización de terminales.
- **F. Fuentes.** Enterprise Surveys, WGI (ya en el proyecto), UIT (GCI), OMA (gestión de riesgo), UN Comtrade (estadística espejo).
- **Variables en la base:** `empresas_regalo_licencia_import_pct`, `indice_control_corrupcion`, `leyes de ciberdelito, protección de datos y firma electrónica - paso juridico`
- **Vacíos de datos:** Global Cybersecurity Index de la UIT (www.itu.int, no habilitado) y estadística espejo bilateral (UN Comtrade): pendientes.

### 27. Transparencia en tarifas, trazabilidad end-to-end y auditoría documental
*Digitalización, datos y visibilidad de cadena · transversal*

- **A. Conceptualización.** Si las tarifas de puertos, terminales y servicios están publicadas y son previsibles, si la carga se puede seguir de punta a punta, y si los documentos se pueden auditar. Representa transparencia y reduce asimetrías de información entre usuarios y operadores.
- **B. Variables y métricas.** De facto: LPI rastreo. Normativo: publicación de tarifas y regulaciones (art. 1 del AFC de la OMC), horas y costo de cumplimiento documental (DB). Simples: 1/0 de publicación. Compuesto: transparencia = publicación + consulta previa + resoluciones anticipadas. Fórmula: Índice = promedio de medidas de transparencia implementadas (art. 1 a 5 del AFC) en escala 0-1.
- **C. Interpretación.** Favorable: Tarifas publicadas, consulta previa a cambios, resoluciones anticipadas, rastreo completo. Desfavorable: Recargos no publicados, cambios sin aviso, documentos no auditables. Referencias: Notificaciones de implementación del AFC (categorías A, B y C). Limitaciones: Publicar no garantiza cumplir; el rastreo depende de operadores privados.
- **D. Gobernanza y política EXCOM.** Muestra el equilibrio de poder entre operadores y usuarios, y la calidad regulatoria.
- **E. Evolución.** El AFC de la OMC entró en vigor el 22 de febrero de 2017; los países notifican plazos.
- **F. Fuentes.** LPI, OMC (base del AFC), Doing Business, OCDE (TFI: información disponible, participación de la comunidad comercial, resoluciones anticipadas).
- **Variables en la base:** `db_tiempo_export_documental_h`, `db_tiempo_import_documental_h`, `afc_implementacion_pct`, `untf_puntaje_general_pct`, `untf_publica_tiempos_liberacion`, `lpi_rastreo_1a5`, `afc_publicacion_pct`, `untf_transparencia_pct`
- **Vacíos de datos:** Cubierto en lo normativo: AFC art. 1.1 y transparencia de la Encuesta ONU. Falta medir si las tarifas publicadas se cumplen.

### 28. Intensidad de emisiones del transporte y combustibles alternativos
*Sostenibilidad, energía y logística inversa · transversal*

- **A. Conceptualización.** Cuánto CO2 emite el transporte del país y por unidad de actividad, y cuánto avanza la electrificación y los combustibles alternativos. Representa la huella climática de la logística y su riesgo de transición (regulación, costos de carbono).
- **B. Variables y métricas.** De facto: CO2 del transporte (inventario), CO2 de buques y aviones de salida (telemetría), CO2 de navegación y vuelos nacionales; vías electrificadas; reparto modal (más tren y barco = menor intensidad). Intensidad = CO2 / t-km. Contexto: electricidad renovable. Fórmula: Intensidad modal = CO2 del modo / t-km del modo; CO2 por habitante = CO2 transporte / población; ventana anual y variación a 5 y 10 años.
- **C. Interpretación.** Favorable: Intensidad en baja con actividad estable o en suba (desacople); electrificación ferroviaria. Desfavorable: Emisiones en suba por más camión; dependencia total de combustibles fósiles. Referencias: OMI (estrategia 2023): cero emisiones netas del transporte marítimo hacia 2050, con puntos de control de -20 a -30 % en 2030 y -70 a -80 % en 2040 respecto de 2008. OACI: meta aspiracional de cero neto en 2050 (2022) y CORSIA. Limitaciones: El CO2 por habitante castiga a países de tránsito o con hubs aéreos; el inventario nacional excluye búnker internacional.
- **D. Gobernanza y política EXCOM.** Riesgo regulatorio: el mercado de carbono de la UE incluye el transporte marítimo desde 2024 y el mecanismo de ajuste en frontera; afecta la competitividad de las rutas.
- **E. Evolución.** 10-20 años: combustibles alternativos (GNL, metanol, amoníaco), camiones eléctricos y de hidrógeno; 5 años: caída de 2020 y rebote.
- **F. Fuentes.** EDGAR vía Banco Mundial, OCDE (emisiones marítimas y aéreas), ITF, OMI, OACI.
- **Variables en la base:** `co2_navegacion_nacional_t`, `co2_vuelos_salida_internacional_t`, `co2_vuelos_nacionales_t`, `pct_vias_ferreas_electrificadas`, `itf_vias_ferreas_electrificadas_km`, `pct_carga_interior_carretera`, `pct_carga_interior_ferrocarril`, `co2_transporte_t_por_hab`, `co2_transporte_mt`, `electricidad_renovable_pct`
- **Vacíos de datos:** Combustibles alternativos por país: sin base abierta comparable.

### 29. Resiliencia climática de nodos (inundaciones, sequías fluviales, tormentas)
*Sostenibilidad, energía y logística inversa · transversal*

- **A. Conceptualización.** Exposición de puertos, vías navegables, rutas, puentes y aeropuertos a eventos climáticos extremos (inundación, bajante de ríos, ciclones, calor extremo) y capacidad de volver a operar rápido. Representa riesgo físico de la red y su tendencia con el cambio climático. Es estratégico porque las bajantes y las tormentas ya cortan corredores enteros (granos, combustibles) y porque la infraestructura que se construye hoy opera en el clima de 2050.
- **B. Variables y métricas.** De facto: personas afectadas y muertes por desastres climáticos (EM-DAT, ya en el proyecto); carga fluvial y km de vías navegables (sensibles a bajantes); días de cierre de puerto. Estructural: puertos con terminal petrolera (exposición a tormentas y derrames), razón mantenimiento / inversión. Compuesto: ND-GAIN vulnerabilidad y preparación (paso macroeconómico). Simples: eventos y afectados. Compuesto: exposición de activos. Fórmula: Exposición = activos logísticos en zona de amenaza / activos totales; MTTR = días hasta recuperar el volumen mensual previo al evento; afectados por 100.000 hab. con promedio móvil de 5 años (los desastres son eventos raros y una ventana anual engaña).
- **C. Interpretación.** Favorable: Baja exposición, redundancia de nodos, mantenimiento y planes de adaptación con presupuesto. Desfavorable: Nodos críticos expuestos sin alternativa, eventos recurrentes con MTTR largo, mantenimiento diferido. Referencias: Sin umbral internacional para nodos logísticos; percentiles del panel con promedio de 5 años. ND-GAIN tiene su propia escala. Limitaciones: EM-DAT registra desastres a escala país y con umbral de impacto (sesgo hacia eventos grandes y países con buen registro); no indica qué nodo se afectó.
- **D. Gobernanza y política EXCOM.** Planificación territorial, códigos de diseño, seguros y presupuestos de adaptación; revela si el Estado anticipa o reacciona. Afecta la estabilidad del abasto regional (combustibles, alimentos) y el orden territorial (aislamiento de regiones).
- **E. Evolución.** 5 años: bajantes del Paraná (2021-2022), del Rin (2018 y 2022) y del Misisipi (2022); sequía del canal de Panamá (2023-2024); colapso del puente Key de Baltimore (2024, no climático pero muestra el efecto de un nodo único). 20 años: más frecuencia de extremos. Señal temprana: más días de restricción de calado o de cierre por año.
- **F. Fuentes.** EM-DAT (CRED, ya en el proyecto), ND-GAIN (paso macroeconómico), ITF/OCDE, autoridades portuarias e hidrovías, IMF PortWatch (disrupciones por puerto).
- **Variables en la base:** `puertos_terminal_petrolera`, `razon_mantenimiento_inversion_ferroviaria`, `razon_mantenimiento_inversion_vial`, `itf_inversion_transporte_interior_eur`, `itf_inversion_vial_eur`, `itf_mantenimiento_ferroviario_eur`, `itf_mantenimiento_vial_eur`, `itf_vias_navegables_km`, `pct_carga_interior_fluvial`, `itf_carga_fluvial_millones_tkm`, `densidad urbana, red vial urbana y exposición a inundaciones (GHSL) - paso desarrollo_urbano`, `dependencia de importaciones de energía y alimentos - paso macroeconomia`, `portwatch_disrupciones`, `ND-GAIN (nd_gain_vulnerabilidad, nd_gain_preparacion en hecho_pais_macro_institucional_riesgo) - paso macroeconomia`, `muertes_desastres_climaticos`, `personas_afectadas_desastres_climaticos`
- **Vacíos de datos:** Exposición por nodo y días de cierre: sin base abierta. IMF PortWatch (escalas, toneladas, concentración entre puertos y disrupciones) ya tiene lector, pero el servidor ArcGIS que lo sirve rechaza las consultas por cupo compartido con todos sus usuarios; se reintenta en cada corrida mensual.

### 30. Capacidad de logística inversa, reacondicionamiento y gestión de envases
*Sostenibilidad, energía y logística inversa · transversal*

- **A. Conceptualización.** Capacidad del país para recuperar productos al final de su uso, envases y residuos y devolverlos a la cadena (reuso, reacondicionamiento, reciclaje). Representa los flujos físicos de retorno, que tienen su propia red de recolección, consolidación y tratamiento. Es estratégico por la regulación de responsabilidad extendida del productor y porque los materiales recuperados reducen dependencia de insumos importados.
- **B. Variables y métricas.** De facto: aparatos eléctricos y electrónicos puestos en el mercado y RAEE recolectados, reciclados y generados (kg por hab., OCDE); residuos municipales por habitante y % reciclado. Normativo: leyes de responsabilidad extendida del productor y sistemas de depósito y retorno de envases (1/0). Simples: kg por hab. Compuesto: tasa de recolección y de reciclaje. Fórmula: Tasa de recolección de RAEE = recolectados / puestos en el mercado (la directiva UE 2012/19 usa el promedio de los 3 años previos en el denominador); % reciclaje = reciclado / tratado; ventana anual.
- **C. Interpretación.** Favorable: Tasas de recolección y reciclaje altas y crecientes, reuso en aumento, sistemas de retorno operativos. Desfavorable: Mucho puesto en el mercado y poco recolectado; disposición en relleno; sin regulación. Referencias: Directiva UE de RAEE (2012/19/UE): recolección mínima del 65 % del peso promedio puesto en el mercado en los tres años anteriores (desde 2019). Resto por percentiles. Limitaciones: La OCDE cubre unos 50 países (sesgo hacia ingresos altos); el reciclaje informal no se registra y subestima la logística inversa en países en desarrollo.
- **D. Gobernanza y política EXCOM.** Revela la capacidad de coordinar productores, municipios y recicladores (sistemas colectivos de gestión) y de fiscalizar exportaciones de residuos (Convenio de Basilea).
- **E. Evolución.** 10-20 años: directivas de RAEE y envases en la UE, prohibición china de importar residuos (2018) que redirigió flujos a otros países de Asia. Señal temprana: aumento de lo puesto en el mercado sin aumento de la recolección.
- **F. Fuentes.** OCDE (Waste - e-waste, Municipal waste), Global E-waste Monitor (UNITAR-UIT), Convenio de Basilea (informes nacionales), Eurostat.
- **Variables en la base:** `raee_tasa_recoleccion_pct`, `raee_generados_kg_hab`, `raee_puestos_en_mercado_kg_hab`, `raee_reciclados_kg_hab`, `raee_recolectados_kg_hab`, `residuos_municipales_kg_hab`, `residuos_municipales_reciclaje_pct`
- **Vacíos de datos:** Global E-waste Monitor (cobertura mundial): no habilitado; solo OCDE.
