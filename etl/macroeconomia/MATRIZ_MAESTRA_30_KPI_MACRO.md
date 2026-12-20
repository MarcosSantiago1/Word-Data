# Matriz maestra de 30 KPI macroeconómicos

Archivo generado por `macroeconomia/extraer_macroeconomia.py` desde `matriz_macro.py` (no editar a mano).

- 30 KPI en 6 dimensiones; 73 variables nuevas descargadas, 46 calculadas y 30 que el proyecto ya tenía.
- Detalle por variable (código, filtro, países con dato, primer y último año): `variables_kpi_macro.csv` y la hoja *Variables* de `matriz_maestra_30_kpi_macro.xlsx`.
- Cómo se actualiza: `python macroeconomia/extraer_macroeconomia.py` (desde `etl/`) baja los datos a `datos/pais_macro_*_anual.csv` (clave iso3 + anio), calcula los derivados, el semáforo y la regla de oro, y reescribe esta matriz; después `paso3_dimensiones_nuevas.py` los suma al panel y `modelo_unificado/construir_master.py` a la base (tablas `hecho_pais_macro_*`). La rutina mensual lo hace sola.

## Cómo leer esta matriz

- **Seis dimensiones, cinco KPI cada una**, con la ficha que pidió la usuaria: qué mide, por qué lo mira un economista
  senior, umbral de alerta, cruce clave con otro KPI y fuente de referencia. Debajo de cada ficha: las columnas de la
  base que lo miden (nuevas, calculadas o que el proyecto ya tenía) y los vacíos de datos.
- **Semáforo** (`datos/semaforo_kpi_macro.csv`): para cada país y regla, el último dato disponible (desde 2015), su año
  y el estado *saludable*, *intermedio* o *alerta* según el umbral de la ficha. Los umbrales que distinguen desarrollados
  y emergentes usan "ingreso alto" del Banco Mundial como desarrollado. La inflación se compara con el rango de meta
  típico (2-3 % desarrollados, 3-4,5 % emergentes), no con la meta de cada banco central.
- **Regla de oro** (`datos/test_rapido_regla_de_oro.csv`): las tres preguntas de cinco minutos (supervivencia, solvencia,
  estabilidad) con sus dos KPI cada una.
- **El error más común**: leer un KPI aislado. Cada ficha nombra su cruce; la regla de oro arma los pares clave.
- **Fuentes**: FMI (api.imf.org: WEO, Fiscal Monitor, FSI, IIP, IMTS, EER, MFS, MPFT, RSUI, ND-GAIN, ICSD,
  diversificación de exportaciones), Banco Mundial (WDI, IDS, Doing Business archivado, HCI, EdStats), OCDE (IPC
  subyacente, precios de vivienda, distribución del ingreso), OIT (informalidad, subempleo, participación salarial) y
  Penn World Table vía Our World in Data (PTF). Todas abiertas y sin clave.
- **Proyecciones del FMI**: el WEO trae proyecciones; en las tablas anuales solo quedan los años observados (hasta el
  "último dato real" que declara el FMI para cada país y serie). Las proyecciones van aparte, en
  `datos/pais_macro_proyecciones_fmi_anual.csv` (no se suman al panel).

## Resumen de la matriz

| KPI | Dimensión | Indicador | Variables (nuevas o calculadas) |
|---|---|---|---|
| 1 | Actividad, crecimiento y estructura productiva | Crecimiento del PIB real per cápita en PPA | 7 (5) |
| 2 | Actividad, crecimiento y estructura productiva | Productividad total de los factores (PTF) | 3 (3) |
| 3 | Actividad, crecimiento y estructura productiva | Formación bruta de capital fijo (% del PIB) | 6 (6) |
| 4 | Actividad, crecimiento y estructura productiva | Brecha de producto (output gap) | 3 (2) |
| 5 | Actividad, crecimiento y estructura productiva | Complejidad económica (ECI) y adopción tecnológica | 8 (5) |
| 6 | Estabilidad nominal, política monetaria y sector financiero | Inflación subyacente trimestral anualizada | 4 (4) |
| 7 | Estabilidad nominal, política monetaria y sector financiero | Tasa de interés real ex ante | 4 (4) |
| 8 | Estabilidad nominal, política monetaria y sector financiero | Brecha de expectativas de inflación (5y5y o encuesta) | 0 (0) |
| 9 | Estabilidad nominal, política monetaria y sector financiero | Brecha de crédito privado / PIB (credit-to-GDP gap) | 2 (2) |
| 10 | Estabilidad nominal, política monetaria y sector financiero | Cartera irregular neta de previsiones / capital Tier 1 | 5 (5) |
| 11 | Sostenibilidad fiscal y deuda soberana | Deuda pública bruta y neta (% del PIB) | 3 (2) |
| 12 | Sostenibilidad fiscal y deuda soberana | Balance fiscal primario estructural (% del PIB potencial) | 6 (6) |
| 13 | Sostenibilidad fiscal y deuda soberana | Diferencial tasa-crecimiento (r − g) | 5 (5) |
| 14 | Sostenibilidad fiscal y deuda soberana | Necesidades brutas de financiamiento (GFN/PIB) y vida media de la deuda | 6 (4) |
| 15 | Sostenibilidad fiscal y deuda soberana | Rigidez del gasto público e intereses / ingresos | 8 (7) |
| 16 | Sector externo, comercio y vulnerabilidad cambiaria | Cuenta corriente (% del PIB) y calidad de su financiamiento | 5 (5) |
| 17 | Sector externo, comercio y vulnerabilidad cambiaria | Concentración de exportaciones (HHI) y términos de intercambio | 8 (8) |
| 18 | Sector externo, comercio y vulnerabilidad cambiaria | Ratio Guidotti-Greenspan y reservas netas líquidas (ARA del FMI) | 4 (2) |
| 19 | Sector externo, comercio y vulnerabilidad cambiaria | Desalineación del tipo de cambio real multilateral (REER) | 2 (2) |
| 20 | Sector externo, comercio y vulnerabilidad cambiaria | Posición de inversión internacional neta (% del PIB) | 4 (4) |
| 21 | Mercado laboral, demografía y cohesión social | Informalidad laboral y subempleo | 4 (4) |
| 22 | Mercado laboral, demografía y cohesión social | Razón de dependencia demográfica y fecundidad | 4 (0) |
| 23 | Mercado laboral, demografía y cohesión social | Gini después de impuestos y transferencias (y ratio de Palma) | 6 (4) |
| 24 | Mercado laboral, demografía y cohesión social | Salario real frente a canasta básica y vivienda | 8 (5) |
| 25 | Mercado laboral, demografía y cohesión social | Capital humano ajustado por aprendizaje (HCI / PISA) | 5 (5) |
| 26 | Calidad institucional, gobernanza y riesgos estructurales y geopolíticos | Estado de derecho y derechos de propiedad | 6 (2) |
| 27 | Calidad institucional, gobernanza y riesgos estructurales y geopolíticos | Independencia del banco central y dominancia fiscal | 2 (2) |
| 28 | Calidad institucional, gobernanza y riesgos estructurales y geopolíticos | Eficiencia regulatoria y carga de cumplimiento | 9 (8) |
| 29 | Calidad institucional, gobernanza y riesgos estructurales y geopolíticos | Estabilidad política, polarización y riesgo de disrupción social | 6 (3) |
| 30 | Calidad institucional, gobernanza y riesgos estructurales y geopolíticos | Exposición geopolítica, cadenas de suministro y vulnerabilidad energética y climática | 10 (9) |

## Fichas por KPI

### 1. Crecimiento del PIB real per cápita en PPA
*Actividad, crecimiento y estructura productiva*

- **Qué mide.** Variación anual del PIB real dividido por la población, ajustado por paridad de poder adquisitivo.
- **Por qué lo mira un economista senior.** Desnuda el crecimiento ilusorio impulsado por la demografía o la inflación de activos: si el PIB crece 3 % y la población 3,2 %, el nivel de vida promedio empeora.
- **Umbral de alerta.** Saludable: más de 2 % anual sostenido. Alerta: menos de 0,5 % en emergentes (trampa de ingreso medio) o dos años seguidos de contracción.
- **Interdependencia clave.** #23 Gini: ver si la expansión del ingreso promedio se concentra arriba o llega a la economía real.
- **Fuente de referencia.** Banco Mundial (WDI), FMI (WEO), Penn World Table.
- **Variables en la base:** `crecimiento_pib_real_fmi_pct`, `pib_pc_ppa_constante_fmi`, `crecimiento_pib_pc_ppa_pct`, `crecimiento_pib_pc_ppa_prom5_pct`, `es_contraccion_pc_dos_anios`, `pib_pc_ppp`, `crecimiento_pib_pc_pct`
- **Vacíos de datos:** Sin vacíos relevantes.

### 2. Productividad total de los factores (PTF)
*Actividad, crecimiento y estructura productiva*

- **Qué mide.** Parte del crecimiento del producto que no explican el capital (K) ni el trabajo (L): el residuo de Solow (eficiencia, innovación, adopción tecnológica).
- **Por qué lo mira un economista senior.** Es el único motor sostenible de largo plazo; sumar capital u horas tiene rendimientos decrecientes.
- **Umbral de alerta.** Saludable: más de 1 % anual en promedio de 5 años. Alerta: caída o estancamiento (menos de 0 %) 3 años o más.
- **Interdependencia clave.** #5 I+D y economía digital: distinguir falta de capital intelectual de fricción institucional.
- **Fuente de referencia.** Conference Board (Total Economy Database), OCDE, Penn World Table.
- **Variables en la base:** `ptf_nivel_pwt_2021_1`, `crecimiento_ptf_pct`, `crecimiento_ptf_prom5_pct`
- **Vacíos de datos:** La Penn World Table 11 cubre 120 países hasta 2023 y no actualiza todos los años; el Conference Board no es de libre descarga.

### 3. Formación bruta de capital fijo (% del PIB)
*Actividad, crecimiento y estructura productiva*

- **Qué mide.** Parte del PIB que va a infraestructura, maquinaria, equipos y construcción nuevos.
- **Por qué lo mira un economista senior.** Separa el crecimiento genuino (capacidad instalada) del impulsado por consumo o gasto público improductivo; si cae, la economía se come su capital.
- **Umbral de alerta.** Saludable: más de 22 % en emergentes (25 % para convergencia rápida); 18-22 % en desarrollados. Alerta: menos de 16 % sostenido.
- **Interdependencia clave.** #4 brecha de producto: inversión alta en recesión sugiere sobreinversión estatal; inversión baja con brecha positiva anticipa cuellos de botella e inflación.
- **Fuente de referencia.** Cuentas nacionales (bancos centrales, oficinas de estadística), Banco Mundial.
- **Variables en la base:** `fbcf_pct_pib`, `fbcf_privada_pct_pib`, `formacion_bruta_capital_fmi_pct_pib`, `ahorro_nacional_bruto_pct_pib`, `stock_capital_publico_pct_pib`, `stock_capital_privado_pct_pib`
- **Vacíos de datos:** El Banco Mundial publica la FBCF bruta; la neta de depreciación no tiene serie abierta comparable.

### 4. Brecha de producto (output gap)
*Actividad, crecimiento y estructura productiva*

- **Qué mide.** (PIB real − PIB potencial) / PIB potencial, en %.
- **Por qué lo mira un economista senior.** Ubica al país en el ciclo: evita confundir un rebote con expansión estructural y anticipa presiones inflacionarias antes de que aparezcan en el IPC.
- **Umbral de alerta.** Equilibrio: entre −0,5 % y +0,5 %. Recalentamiento: más de +1,5 %. Depresión: menos de −2 %.
- **Interdependencia clave.** #7 tasa real ex ante: brecha positiva con tasas reales negativas = política monetaria procíclica.
- **Fuente de referencia.** FMI (WEO, Fiscal Monitor), OCDE (Economic Outlook), bancos centrales.
- **Variables en la base:** `brecha_producto_fmi_pct`, `brecha_producto_hp_pct`, `crecimiento_pib_pct`
- **Vacíos de datos:** El FMI publica la brecha de solo ~30 economías; para el resto se usa la brecha por filtro HP (aproximación).

### 5. Complejidad económica (ECI) y adopción tecnológica
*Actividad, crecimiento y estructura productiva*

- **Qué mide.** Diversidad y ubicuidad de la canasta exportadora (70 % ECI) y penetración de I+D e infraestructura digital (30 %).
- **Por qué lo mira un economista senior.** Predice el techo de crecimiento a 10 años: exportar materias primas condena a la volatilidad de los términos de intercambio; exportar bienes complejos da poder de fijación de precios.
- **Umbral de alerta.** Saludable: ECI mayor a +0,5. Alerta: ECI menor a −0,5 con tendencia plana o decreciente (reprimarización).
- **Interdependencia clave.** #17 concentración de exportaciones: vulnerabilidad de la estructura productiva a un shock sectorial.
- **Fuente de referencia.** Harvard Growth Lab (Atlas of Economic Complexity), MIT (OEC), Banco Mundial (I+D).
- **Variables en la base:** `manufactura_pct_pib`, `exportaciones_alta_tecnologia_pct_manuf`, `diversificacion_exportaciones_theil`, `theil_margen_extensivo`, `theil_margen_intensivo`, `gasto_en_i_d_pct_pib`, `usuarios_internet_pct`, `banda_ancha_fija_x100`
- **Vacíos de datos:** El ECI de Harvard (dataverse.harvard.edu / atlas.hks.harvard.edu) no está habilitado en el entorno; mientras tanto se usan manufactura, exportaciones de alta tecnología, I+D, internet y el Theil de diversificación del FMI (hasta 2014). El compuesto 70/30 queda para cuando esté el ECI.

### 6. Inflación subyacente trimestral anualizada
*Estabilidad nominal, política monetaria y sector financiero*

- **Qué mide.** Variación anualizada de los últimos 3 meses del IPC sin alimentos no procesados ni energía.
- **Por qué lo mira un economista senior.** El interanual mira por el espejo retrovisor; el trimestral anualizado capta la velocidad actual sin el ruido climático o energético.
- **Umbral de alerta.** Saludable: alineada a la meta (2-3 % desarrollados, 3-4,5 % emergentes). Alerta: más de 150 pb sobre la meta dos trimestres seguidos.
- **Interdependencia clave.** #8 desanclaje de expectativas: ¿pérdida de credibilidad o shock temporal?
- **Fuente de referencia.** Bancos centrales, oficinas de estadística, FMI.
- **Variables en la base:** `inflacion_ipc_pct`, `inflacion_ipc_fmi_pct`, `inflacion_subyacente_pct`, `inflacion_subyacente_trim_anualizada_pct`
- **Vacíos de datos:** La subyacente abierta y comparable es la de la OCDE (países OCDE y G20). Para el resto queda la inflación general. El semáforo usa el rango de meta típico, no la meta de cada banco central.

### 7. Tasa de interés real ex ante
*Estabilidad nominal, política monetaria y sector financiero*

- **Qué mide.** Tasa de política nominal menos la inflación esperada a 12 meses (Fisher: (1+i)/(1+πᵉ) − 1).
- **Por qué lo mira un economista senior.** Dice si la política monetaria es contractiva o expansiva; mirar la tasa nominal sin descontar expectativas es el error más básico.
- **Umbral de alerta.** Neutral: +0,5 a +1,5 % en desarrollados; +2,5 a +4,5 % en emergentes. Alerta: tasa real negativa sostenida fuera de una recesión aguda.
- **Interdependencia clave.** #9 brecha de crédito: ¿el dinero barato infla el crédito privado?
- **Fuente de referencia.** Bancos centrales (encuestas de expectativas), Bloomberg/Consensus Economics.
- **Variables en la base:** `tasa_politica_monetaria_pct`, `tasa_interes_real_bm_pct`, `tasa_activa_pct`, `tasa_interes_real_ex_ante_pct`
- **Vacíos de datos:** Las encuestas de expectativas no tienen una base abierta multipaís: se usa la inflación del año siguiente del FMI WEO (observada para el pasado, proyectada para el último año).

### 8. Brecha de expectativas de inflación (5y5y o encuesta)
*Estabilidad nominal, política monetaria y sector financiero*

- **Qué mide.** Diferencia entre la inflación esperada a mediano plazo (5 años dentro de 5) y la meta del banco central.
- **Por qué lo mira un economista senior.** Mide la credibilidad monetaria: si las expectativas se desanclan, bajar la inflación cuesta mucho más (ratio de sacrificio).
- **Umbral de alerta.** Saludable: desvío menor a ±30 pb. Alerta: más de +100 pb.
- **Interdependencia clave.** #27 independencia del banco central: ¿dominancia fiscal o presión política?
- **Fuente de referencia.** Bonos indexados (TIPS/CER), bancos centrales, FocusEconomics.
- **Variables en la base:** ninguna todavía (ver vacíos)
- **Vacíos de datos:** No hay 5y5y ni metas de inflación en una fuente abierta multipaís. Se guarda la inflación proyectada por el FMI a 5 años (tabla de proyecciones) como ancla de mediano plazo; la brecha contra la meta queda pendiente de cargar las metas de cada banco central.

### 9. Brecha de crédito privado / PIB (credit-to-GDP gap)
*Estabilidad nominal, política monetaria y sector financiero*

- **Qué mide.** Desvío del crédito privado/PIB respecto de su tendencia de largo plazo (filtro Hodrick-Prescott).
- **Por qué lo mira un economista senior.** Es el mejor predictor temprano de crisis bancarias (BIS): los auges de crédito suelen terminar en mora cuando sube la tasa.
- **Umbral de alerta.** Saludable: entre −2 y +2 pp. Alerta temprana: más de +2. Alerta crítica (Basilea III): más de +10 (o menos de −10, credit crunch).
- **Interdependencia clave.** #10 mora y capital bancario: ¿qué tan expuestos están los bancos si el ciclo se da vuelta?
- **Fuente de referencia.** Bank for International Settlements (credit-to-GDP gaps).
- **Variables en la base:** `credito_privado_pct_pib`, `brecha_credito_pib_pp`
- **Vacíos de datos:** La serie oficial del BIS (data.bis.org, crédito total trimestral, 44 países) no está habilitada; se calcula con el crédito bancario al sector privado anual del Banco Mundial y el mismo filtro de una cola.

### 10. Cartera irregular neta de previsiones / capital Tier 1
*Estabilidad nominal, política monetaria y sector financiero*

- **Qué mide.** Préstamos en mora (más de 90 días) menos previsiones, sobre el capital básico del sistema bancario.
- **Por qué lo mira un economista senior.** El NPL bruto dice cuánto falla; este cociente dice cuánto patrimonio se come. Bancos subprevisionados = riesgo de congelamiento del crédito o rescate.
- **Umbral de alerta.** Saludable: NPL bruto menor a 3 % y neto/Tier 1 menor a 10 %. Alerta: más de 25 %.
- **Interdependencia clave.** #11 deuda pública: riesgo de doom loop entre bancos débiles y Estado débil.
- **Fuente de referencia.** FMI (Financial Soundness Indicators), bancos centrales y superintendencias.
- **Variables en la base:** `npl_bruto_pct`, `capital_sobre_activos_bancos_pct`, `npl_neto_previsiones_pct_tier1`, `npl_bruto_fsi_pct_capital_regulatorio`, `capital_regulatorio_pct_apr`
- **Vacíos de datos:** El FMI publica las partidas del balance bancario (FSI BSIS) de los países que reportan; el cociente se arma con ellas.

### 11. Deuda pública bruta y neta (% del PIB)
*Sostenibilidad fiscal y deuda soberana*

- **Qué mide.** Stock de deuda del gobierno general, bruta y neta de activos financieros líquidos.
- **Por qué lo mira un economista senior.** Define el espacio fiscal; con fondos soberanos o reservas grandes, 100 % bruto no es el mismo riesgo.
- **Umbral de alerta.** Desarrollados: más de 90-100 % bruta requiere vigilancia. Emergentes: más de 60 % bruta o 50 % neta.
- **Interdependencia clave.** #13 r − g: una deuda alta es manejable si crece menos que la economía.
- **Fuente de referencia.** FMI (WEO, Historical Public Debt Database).
- **Variables en la base:** `deuda_bruta_gg_pct_pib`, `deuda_neta_gg_pct_pib`, `deuda_gobierno_central_pct_pib`
- **Vacíos de datos:** Sin vacíos relevantes.

### 12. Balance fiscal primario estructural (% del PIB potencial)
*Sostenibilidad fiscal y deuda soberana*

- **Qué mide.** Resultado sin intereses, ajustado por el ciclo y por precios extraordinarios de commodities.
- **Por qué lo mira un economista senior.** Separa disciplina fiscal de suerte: el superávit con la soja o el petróleo en máximos no es estructural.
- **Umbral de alerta.** Saludable: entre −0,5 % y +1 %. Alerta: menos de −2 % en fase expansiva.
- **Interdependencia clave.** #15 rigidez del gasto: ¿hay margen político para corregir?
- **Fuente de referencia.** FMI (Fiscal Monitor), OCDE, ministerios de economía.
- **Variables en la base:** `balance_fiscal_gg_pct_pib`, `balance_primario_gg_pct_pib`, `balance_estructural_gg_pct_pib_potencial`, `balance_primario_ciclico_ajustado_pct_pib_potencial`, `intereses_gg_pct_pib`, `balance_primario_estructural_pct_pib_potencial`
- **Vacíos de datos:** El FMI publica el primario ajustado por el ciclo de ~100 países; el ajuste por commodities solo está en el resultado estructural del WEO.

### 13. Diferencial tasa-crecimiento (r − g)
*Sostenibilidad fiscal y deuda soberana*

- **Qué mide.** Tasa de interés efectiva real de la deuda soberana menos el crecimiento real del PIB.
- **Por qué lo mira un economista senior.** Gobierna la dinámica de la deuda: si r > g hace falta superávit primario solo para que no crezca.
- **Umbral de alerta.** Saludable: r − g ≤ 0. Alerta crítica: más de +200 pb junto con déficit primario.
- **Interdependencia clave.** #11 deuda: con ella sale el superávit primario estabilizador exacto.
- **Fuente de referencia.** Cálculo propio sobre FMI (WEO), tesoros nacionales, Bloomberg/Refinitiv.
- **Variables en la base:** `crecimiento_pib_nominal_pct`, `tasa_interes_efectiva_deuda_pct`, `diferencial_r_menos_g_pp`, `superavit_primario_estabilizador_pct_pib`, `brecha_superavit_estabilizador_pp`
- **Vacíos de datos:** La tasa efectiva sale de intereses / deuda del año anterior en moneda local: no incluye el efecto de una devaluación sobre la deuda en moneda extranjera, así que en países con inflación alta y deuda dolarizada (p. ej. Argentina) r − g sale muy negativo aunque la deuda/PIB suba. Leerlo junto con la variación de la deuda/PIB.

### 14. Necesidades brutas de financiamiento (GFN/PIB) y vida media de la deuda
*Sostenibilidad fiscal y deuda soberana*

- **Qué mide.** Déficit total más vencimientos de capital de los próximos 12 meses sobre el PIB, con la madurez promedio y el % en moneda extranjera.
- **Por qué lo mira un economista senior.** Un país no quiebra por el stock sino por no poder refinanciar (rollover).
- **Umbral de alerta.** Saludable: GFN menor a 10 % (emergentes) o 15 % (desarrollados) y vida media de más de 6 años. Alerta: GFN más de 15 % / 20 %, peor si más del 40 % es en moneda extranjera.
- **Interdependencia clave.** #18 reservas / deuda de corto plazo: capacidad de pagar en dólares sin mercado.
- **Fuente de referencia.** FMI (análisis de sostenibilidad de la deuda), ministerios de hacienda.
- **Variables en la base:** `balance_fiscal_gg_pct_pib`, `vencimiento_promedio_nueva_deuda_externa_anios`, `amortizacion_deuda_externa_publica_pct_pib`, `necesidades_financiamiento_aprox_pct_pib`, `spread_embi_pb`, `deuda_externa_corto_plazo_pct`
- **Vacíos de datos:** El GFN y la vida media del FMI están en los informes de cada país (DSA), no en una base abierta. Se arma una cota inferior (déficit + amortizaciones externas públicas) y el vencimiento promedio de la deuda externa nueva.

### 15. Rigidez del gasto público e intereses / ingresos
*Sostenibilidad fiscal y deuda soberana*

- **Qué mide.** Porcentaje del gasto primario indexado o inelástico (salarios, jubilaciones, transferencias) y carga de intereses sobre ingresos (50/50).
- **Por qué lo mira un economista senior.** Mide la flexibilidad real: si 85 % del presupuesto no se puede tocar y 20 % de lo que se recauda va a intereses, el ajuste cae sobre la inversión o sobre impuestos distorsivos.
- **Umbral de alerta.** Saludable: intereses/ingresos menor a 10 % y gasto rígido menor a 65 %. Alerta: intereses/ingresos más de 15-20 % o gasto rígido más de 80 %.
- **Interdependencia clave.** #22 dependencia demográfica: ¿la rigidez previsional empeora en la próxima década?
- **Fuente de referencia.** FMI (GFS), Banco Mundial (BOOST), leyes de presupuesto.
- **Variables en la base:** `ingresos_gg_pct_pib`, `gasto_gg_pct_pib`, `remuneraciones_pct_gasto`, `subsidios_transferencias_pct_gasto`, `intereses_pct_gasto`, `gasto_rigido_aprox_pct_gasto`, `intereses_gg_pct_ingresos_gg`, `intereses_pct_ingresos_fiscales`
- **Vacíos de datos:** El gasto rígido es una aproximación (remuneraciones + transferencias + intereses del gobierno central); la indexación legal de cada partida no está en una base abierta.

### 16. Cuenta corriente (% del PIB) y calidad de su financiamiento
*Sector externo, comercio y vulnerabilidad cambiaria*

- **Qué mide.** Saldo de bienes, servicios, rentas y transferencias, cruzado con la IED neta (balance básico = CC + IED).
- **Por qué lo mira un economista senior.** Un déficit financiado con IED es sano; financiado con capital de corto plazo es letal ante el primer susto global.
- **Umbral de alerta.** Saludable: balance básico ≥ 0. Alerta: déficit de cuenta corriente de más de 4 % del PIB financiado con cartera o préstamos de corto plazo.
- **Interdependencia clave.** #19 tipo de cambio real: déficit creciente con moneda apreciada = receta de sudden stop.
- **Fuente de referencia.** FMI (Balance of Payments Statistics), bancos centrales.
- **Variables en la base:** `cuenta_corriente_pct_pib`, `ied_entrada_neta_pct_pib`, `ied_neta_pct_pib`, `cartera_neta_pct_pib`, `balance_basico_pct_pib`
- **Vacíos de datos:** Sin vacíos relevantes.

### 17. Concentración de exportaciones (HHI) y términos de intercambio
*Sector externo, comercio y vulnerabilidad cambiaria*

- **Qué mide.** Concentración de las exportaciones por producto o mercado (HHI 0-1) y precios de exportación sobre precios de importación.
- **Por qué lo mira un economista senior.** Cuantifica la vulnerabilidad a un solo shock de precio o de demanda externa.
- **Umbral de alerta.** Saludable: HHI menor a 0,15. Alerta: HHI mayor a 0,35 o caída interanual de los términos de intercambio de más de 10 %.
- **Interdependencia clave.** #5 complejidad: ¿puede el país sustituir exportaciones si colapsa un precio?
- **Fuente de referencia.** UNCTAD, OMC, Banco Mundial (WITS).
- **Variables en la base:** `diversificacion_exportaciones_theil`, `theil_margen_extensivo`, `theil_margen_intensivo`, `terminos_intercambio_indice_2015`, `precio_neto_commodities_indice`, `hhi_exportaciones_socios`, `principal_destino_exportaciones_pct`, `variacion_terminos_intercambio_pct`
- **Vacíos de datos:** El HHI por producto de la UNCTAD (unctadstat-api.unctad.org) y WITS no están habilitados; se calcula el HHI por mercado de destino con el FMI (IMTS) y se suma el Theil por producto del FMI (hasta 2014).

### 18. Ratio Guidotti-Greenspan y reservas netas líquidas (ARA del FMI)
*Sector externo, comercio y vulnerabilidad cambiaria*

- **Qué mide.** Reservas líquidas propias (sin préstamos, swaps ni encajes) sobre la deuda externa que vence en 12 meses.
- **Por qué lo mira un economista senior.** Es el seguro contra corridas: reservas brutas abultadas con pasivos detrás no son munición real.
- **Umbral de alerta.** Saludable: Guidotti-Greenspan ≥ 1 y ARA del FMI entre 100 y 150 %. Alerta: menos de 0,8 o reservas netas negativas.
- **Interdependencia clave.** #14 necesidades de financiamiento en moneda extranjera.
- **Fuente de referencia.** FMI (Assessing Reserve Adequacy), bancos centrales.
- **Variables en la base:** `deuda_corto_plazo_pct_reservas`, `ratio_guidotti_greenspan`, `reservas_internacionales_usd`, `reservas_internacionales_meses_importacion`
- **Vacíos de datos:** Las reservas netas (sin swaps ni encajes) y el ARA no tienen base abierta multipaís; se usan reservas brutas y deuda externa de corto plazo por plazo original (IDS, solo países que informan al Banco Mundial).

### 19. Desalineación del tipo de cambio real multilateral (REER)
*Sector externo, comercio y vulnerabilidad cambiaria*

- **Qué mide.** Desvío del tipo de cambio real efectivo respecto de su promedio de largo plazo o su equilibrio estimado.
- **Por qué lo mira un economista senior.** Detecta atrasos cambiarios antes de que exploten: la moneda apreciada da sensación de riqueza y destruye la competitividad.
- **Umbral de alerta.** Saludable: dentro de ±10 %. Alerta: sobrevaluación real de más de 15 % durante más de 12 meses (peor con déficit de cuenta corriente).
- **Interdependencia clave.** #6 inflación subyacente y #16 cuenta corriente: ¿apreciación por productividad (Balassa-Samuelson) o atraso?
- **Fuente de referencia.** BIS (tipos de cambio efectivos), FMI (External Sector Report), Bruegel.
- **Variables en la base:** `tcre_indice_2010`, `desalineacion_tcre_10a_pct`
- **Vacíos de datos:** El equilibrio estimado del External Sector Report no es una serie abierta; se usa el desvío contra el promedio de los 10 años anteriores. El FMI publica el REER de ~93 países.

### 20. Posición de inversión internacional neta (% del PIB)
*Sector externo, comercio y vulnerabilidad cambiaria*

- **Qué mide.** Activos financieros externos de los residentes menos sus pasivos externos, sobre el PIB.
- **Por qué lo mira un economista senior.** Es el balance patrimonial del país frente al mundo: muestra la vulnerabilidad acumulada a subas de tasas globales.
- **Umbral de alerta.** Saludable: mayor a −30 % del PIB. Alerta: menor a −50 %, sobre todo si los pasivos son deuda en moneda dura y no capital o IED.
- **Interdependencia clave.** #13 r − g: peso de las rentas e intereses en la balanza de pagos.
- **Fuente de referencia.** FMI (IIP Statistics), bancos centrales.
- **Variables en la base:** `piin_pct_pib`, `activos_externos_pct_pib`, `pasivos_externos_pct_pib`, `pasivos_ied_pct_pasivos_externos`
- **Vacíos de datos:** Sin vacíos relevantes.

### 21. Informalidad laboral y subempleo
*Mercado laboral, demografía y cohesión social*

- **Qué mide.** Ocupados sin seguridad social ni contrato formal, más quienes quieren y pueden trabajar más horas.
- **Por qué lo mira un economista senior.** Un desempleo bajo puede esconder un mercado laboral destruido; además achica la base tributaria y previsional.
- **Umbral de alerta.** Saludable: menos de 15 % (desarrollados) o 30 % (emergentes de ingreso medio-alto). Alerta: más de 45 %.
- **Interdependencia clave.** #2 PTF y #15 rigidez del gasto (menos aportantes = más déficit previsional).
- **Fuente de referencia.** OIT (ILOSTAT), encuestas de hogares, Banco Mundial.
- **Variables en la base:** `informalidad_pct`, `subempleo_horario_pct`, `tasa_subutilizacion_lu2_pct`, `desempleo_pct`
- **Vacíos de datos:** Sin vacíos relevantes.

### 22. Razón de dependencia demográfica y fecundidad
*Mercado laboral, demografía y cohesión social*

- **Qué mide.** Personas menores de 15 y mayores de 65 por cada 100 en edad de trabajar, junto con la fecundidad.
- **Por qué lo mira un economista senior.** La demografía es destino: bono demográfico o invierno demográfico que comprime el crecimiento potencial y quiebra los sistemas de retiro.
- **Umbral de alerta.** Reemplazo: 2,1 hijos por mujer. Alerta: fecundidad menor a 1,4 o dependencia mayor a 65 % con tendencia alcista.
- **Interdependencia clave.** #1 PIB per cápita y #15 rigidez del gasto.
- **Fuente de referencia.** ONU (World Population Prospects), Banco Mundial.
- **Variables en la base:** `dependencia_total_pct`, `dependencia_mayores_pct`, `fecundidad_hijos_por_mujer`, `es_ventana_demografica`
- **Vacíos de datos:** Ya está en el proyecto (paso demografia_poblacional, con proyecciones 2024-2050): no se baja de nuevo.

### 23. Gini después de impuestos y transferencias (y ratio de Palma)
*Mercado laboral, demografía y cohesión social*

- **Qué mide.** Desigualdad del ingreso disponible (0 a 1) después de la intervención fiscal; Palma = 10 % más rico / 40 % más pobre.
- **Por qué lo mira un economista senior.** Mide la efectividad redistributiva del Estado y el riesgo de fractura social.
- **Umbral de alerta.** Saludable: Gini disponible menor a 0,32 (OCDE) o 0,40 (emergentes). Alerta: más de 0,45 o reducción de menos del 10 % respecto del Gini de mercado.
- **Interdependencia clave.** #29 conflictividad social y estabilidad política.
- **Fuente de referencia.** OCDE (Income Distribution Database), SWIID, Banco Mundial.
- **Variables en la base:** `gini_disponible_ocde`, `gini_mercado_ocde`, `palma_ocde`, `reduccion_gini_redistribucion_pct`, `gini`, `ratio_palma`
- **Vacíos de datos:** El Gini de mercado y disponible está en la OCDE (~40 países); el del Banco Mundial (panel) mezcla ingreso y consumo. SWIID está en dataverse.harvard.edu (no habilitado).

### 24. Salario real frente a canasta básica y vivienda
*Mercado laboral, demografía y cohesión social*

- **Qué mide.** Variación del salario real medio y relación precio de la vivienda / ingreso (o % del ingreso al alquiler).
- **Por qué lo mira un economista senior.** El IPC promedio subestima el estrés de la clase media: si la vivienda consume más del 45 % del ingreso, el consumo discrecional colapsa.
- **Umbral de alerta.** Saludable: vivienda menos de 30 % del ingreso disponible; salario real creciendo como la productividad. Alerta: alquiler o hipoteca más de 40 % del ingreso o pérdida salarial real acumulada de más de 10 % en dos años.
- **Interdependencia clave.** #6 inflación subyacente y #9 brecha de crédito (el crédito tapa la pérdida de poder adquisitivo).
- **Fuente de referencia.** OIT, Numbeo/OCDE (Affordable Housing Database), estadísticas nacionales.
- **Variables en la base:** `participacion_salarial_pib_pct`, `precio_vivienda_ingreso_indice_2015`, `precio_real_vivienda_indice_2015`, `variacion_salario_real_pct`, `variacion_salario_real_2a_pct`, `salario_promedio_mensual_lcu`, `salario_promedio_mensual_ppa`, `dieta_saludable_ppa_dia`
- **Vacíos de datos:** El % del ingreso destinado a vivienda (OCDE Affordable Housing Database) no está en la API SDMX; se usa el índice precio/ingreso de la OCDE (2015 = 100). Numbeo no tiene licencia abierta.

### 25. Capital humano ajustado por aprendizaje (HCI / PISA)
*Mercado laboral, demografía y cohesión social*

- **Qué mide.** Productividad futura de un niño nacido hoy: años de escolaridad ajustados por aprendizaje y salud.
- **Por qué lo mira un economista senior.** La matrícula no sirve si no hay comprensión lectora ni matemática básica: define si el país puede subirse a los servicios de alto valor agregado.
- **Umbral de alerta.** Saludable: HCI mayor a 0,70 o más de 480 puntos PISA. Alerta: HCI menor a 0,55 o caída persistente en PISA.
- **Interdependencia clave.** #2 PTF: sin capital humano la inversión en tecnología no rinde.
- **Fuente de referencia.** Banco Mundial (Human Capital Index), OCDE (PISA).
- **Variables en la base:** `indice_capital_humano`, `anios_escolaridad_ajustados_aprendizaje`, `pisa_matematica`, `pisa_lectura`, `pisa_ciencias`
- **Vacíos de datos:** El HCI del Banco Mundial llega hasta 2020; PISA 2022 no está en la API del Banco Mundial (queda 2000-2018).

### 26. Estado de derecho y derechos de propiedad
*Calidad institucional, gobernanza y riesgos estructurales y geopolíticos*

- **Qué mide.** Percepción y evidencia de que las leyes se aplican por igual, los contratos se cumplen y la justicia es independiente.
- **Por qué lo mira un economista senior.** Es el cimiento de la tasa de descuento: sin seguridad jurídica nadie invierte a 15 años.
- **Umbral de alerta.** Percentil WGI: saludable más de 70. Alerta: menos de 40 o caída de más de 10 puntos en 5 años.
- **Interdependencia clave.** #3 FBCF y #16 IED: la inversión es el primer termómetro del miedo jurídico.
- **Fuente de referencia.** Banco Mundial (WGI), World Justice Project.
- **Variables en la base:** `estado_derecho_percentil`, `cambio_estado_derecho_percentil_5a`, `indice_estado_derecho`, `indice_estado_derecho_0_100`, `indice_estado_derecho_vdem_0_1`, `restricciones_judiciales_ejecutivo_0_1`
- **Vacíos de datos:** WGI y V-Dem ya están en el proyecto (fuentes_nuevas) y el hilo de los 30 KPI jurídicos suma V-Dem completo y los indicadores judiciales del Doing Business: no se bajan acá. World Justice Project no está habilitado.

### 27. Independencia del banco central y dominancia fiscal
*Calidad institucional, gobernanza y riesgos estructurales y geopolíticos*

- **Qué mide.** Autonomía legal y de hecho del banco central para fijar tasas y negarse a financiar al Tesoro (50 % legal, 50 % rotación anormal de autoridades).
- **Por qué lo mira un economista senior.** Un banco central subordinado destruye la moneda: riesgo de monetizar déficits en años electorales.
- **Umbral de alerta.** Índice CBI (Garriga/Cukierman, 0 a 1): saludable más de 0,75. Alerta: menos de 0,50 o remoción política de autoridades.
- **Interdependencia clave.** #8 expectativas y #12 balance estructural.
- **Fuente de referencia.** Garriga CBI Dataset, FMI (Central Bank Transparency Code), calificadoras.
- **Variables en la base:** `bc_independencia_rendicion_indice_2007`, `bc_marco_politica_monetaria_indice_2007`
- **Vacíos de datos:** Falta el nivel comparable: el índice de Garriga (sites.google.com) y el CBIE de Romelli (cbidata.org) no están habilitados en el entorno, y la rotación de gobernadores no tiene base abierta. Mientras tanto se guarda la evolución del índice de independencia y rendición de cuentas del FMI (MPFT, 49 países, 2007-2018, 2007 = 100), que muestra reformas o retrocesos de cada país pero no compara países. Sin semáforo hasta tener el nivel.

### 28. Eficiencia regulatoria y carga de cumplimiento
*Calidad institucional, gobernanza y riesgos estructurales y geopolíticos*

- **Qué mide.** Tiempo y costo de abrir una empresa, tramitar permisos, importar y pagar impuestos (sin corrupción).
- **Por qué lo mira un economista senior.** La burocracia es un impuesto invisible que expulsa a las pymes a la informalidad.
- **Umbral de alerta.** Saludable: cuartil superior de los índices globales. Alerta: más de 200 horas por año para impuestos o más de 30 días para permisos básicos.
- **Interdependencia clave.** #21 informalidad: cuando formalizarse es caro y lento, la economía sumergida es el refugio racional.
- **Fuente de referencia.** Banco Mundial (B-READY, sucesor del Doing Business), Heritage, IMD.
- **Variables en la base:** `facilidad_negocios_puntaje_db`, `apertura_empresa_dias`, `apertura_empresa_procedimientos`, `permisos_construccion_dias`, `pago_impuestos_horas_anio`, `pagos_impuestos_por_anio`, `carga_tributaria_total_pct_ganancias`, `calidad_regulatoria_percentil`, `calidad_regulatoria`
- **Vacíos de datos:** Doing Business se discontinuó en 2021 (datos hasta 2019-2020); B-READY 2024 se publica en archivos que no están en la API. El comercio exterior del Doing Business lo baja el hilo logístico (hecho_pais_logi_aduanas).

### 29. Estabilidad política, polarización y riesgo de disrupción social
*Calidad institucional, gobernanza y riesgos estructurales y geopolíticos*

- **Qué mide.** Riesgo de violencia política, cambios abruptos de régimen, bloqueos legislativos y protestas masivas.
- **Por qué lo mira un economista senior.** Los mercados odian la incertidumbre institucional más que las malas noticias económicas.
- **Umbral de alerta.** Percentil WGI: saludable más de 65. Alerta: menos de 35 o caída acelerada con fragmentación parlamentaria.
- **Interdependencia clave.** #23 Gini y #24 salario real vs vivienda.
- **Fuente de referencia.** Banco Mundial (WGI), EIU, PRS Group (ICRG).
- **Variables en la base:** `indice_malestar_social_rsui`, `eventos_malestar_social_rsui`, `estabilidad_politica_percentil`, `estabilidad_politica_ausencia_violencia`, `veto_players_count`, `n_conflictos_intraestatales`
- **Vacíos de datos:** EIU e ICRG son pagos. Se suman el índice de malestar social del FMI (RSUI, 133 países, mensual) y los actores con veto ya cargados.

### 30. Exposición geopolítica, cadenas de suministro y vulnerabilidad energética y climática
*Calidad institucional, gobernanza y riesgos estructurales y geopolíticos*

- **Qué mide.** Dependencia neta de importaciones estratégicas, alineamiento en bloques en tensión y exposición climática (40 % dependencia energética/alimentaria, 30 % fragmentación/sanciones, 30 % vulnerabilidad climática).
- **Por qué lo mira un economista senior.** Con la fragmentación geoeconómica, la seguridad de abastecimiento pesa más que el costo (friend-shoring).
- **Umbral de alerta.** Saludable: autosuficiencia energética/alimentaria mayor a 70 % o proveedores diversificados y bajo riesgo ND-GAIN. Alerta: más del 50 % de un insumo estratégico de un único proveedor.
- **Interdependencia clave.** #17 concentración de exportaciones: ¿el shock pega por los dos lados?
- **Fuente de referencia.** ND-GAIN, FMI (fragmentación geoeconómica), Agencia Internacional de Energía.
- **Variables en la base:** `importaciones_netas_energia_pct_uso`, `importaciones_combustibles_pct_mercancias`, `importaciones_alimentos_pct_mercancias`, `nd_gain_fmi_indice`, `nd_gain_vulnerabilidad`, `nd_gain_preparacion`, `hhi_importaciones_socios`, `principal_proveedor_importaciones_pct`, `indice_exposicion_geoeconomica`, `emisiones_co2_per_capita_tco2e`
- **Vacíos de datos:** La dependencia de un proveedor por producto estratégico (energía, semiconductores) y los datos de sanciones no tienen fuente abierta habilitada; el componente de fragmentación usa el peso del primer proveedor de todas las importaciones de bienes.

## Regla de oro (test rápido de 5 minutos)

- **Supervivencia.** ¿Tiene liquidez para pagar lo que vence en 12 meses sin quebrar ni devaluar? `necesidades_financiamiento_aprox_pct_pib` + `ratio_guidotti_greenspan`
- **Solvencia.** ¿La deuda se paga sola con el crecimiento o es una bola de nieve? `diferencial_r_menos_g_pp` + `balance_primario_estructural_pct_pib_potencial`
- **Estabilidad.** ¿Los precios relativos están en equilibrio o hay un atraso cambiario a punto de corregirse? `desalineacion_tcre_10a_pct` + `cuenta_corriente_pct_pib`
