# Siglas y variables repetidas en el comparador integral

Pedido de la usuaria (2026-12-26): identificar variables con siglas y explicar las variables que aparecen en más de una vista.

## Siglas en los nombres de variables

Revisé las ~1.750 variables únicas que usan las siete matrices de 30 KPI y la base absoluta. Estas son las siglas que aparecen adentro del nombre de la variable (no cuento las que solo están en la fuente o la descripción), de más a menos frecuente:

| Sigla | Qué significa | Variables |
|---|---|---|
| PIB | Producto Interno Bruto | 72 |
| V-Dem | Varieties of Democracy (proyecto académico de medición de la democracia) | 52 |
| CO2 | Dióxido de carbono | 22 |
| ITF | International Transport Forum (OCDE) | 21 |
| PPA | Paridad de Poder Adquisitivo | 16 |
| LPI | Logistics Performance Index (Banco Mundial) | 13 |
| FMI | Fondo Monetario Internacional | 13 |
| SPI | Statistical Performance Indicators (Banco Mundial) | 9 |
| Gini | Coeficiente de Gini (no es sigla; lleva el nombre de Corrado Gini) | 8 |
| HALE | Healthy Life Expectancy, esperanza de vida ajustada por salud (OMS) | 5 |
| PISA | Programme for International Student Assessment (OCDE) | 4 |
| OCDE | Organización para la Cooperación y el Desarrollo Económicos | 4 |
| TIMSS | Trends in International Mathematics and Science Study | 3 |
| IPC | Índice de Precios al Consumidor (inflación) | 3 |
| OMS | Organización Mundial de la Salud | 3 |
| LLECE | Laboratorio Latinoamericano de Evaluación de la Calidad de la Educación (UNESCO-OREALC) | 2 |
| BM | Banco Mundial | 2 |
| CPIA | Country Policy and Institutional Assessment (Banco Mundial) | 2 |
| PM2,5 | Partículas finas en el aire, de 2,5 micrones o menos | 2 |
| PIRLS | Progress in International Reading Literacy Study | 1 |
| ODS | Objetivos de Desarrollo Sostenible (ONU) | 1 |
| IDS | International Debt Statistics (Banco Mundial) | 1 |
| BTI | Bertelsmann Transformation Index | 1 |
| CCP | Comparative Constitutions Project | 1 |
| RSF | Reporteros Sin Fronteras | 1 |
| PWT | Penn World Table | 1 |
| CH4 | Metano | 1 |
| N2O | Óxido nitroso | 1 |

No encontré otras siglas sueltas en los nombres (sí aparecen muchas más en las columnas de fuente y descripción: OIT, UNESCO, UIS, ACNUR, UNDRR, GHSL, JMP, UCDP, Forbes, etc., pero esas no están codificadas dentro del nombre de la variable).

### Sufijos de unidad (no son siglas de una fuente, van al final del nombre de la variable)

La usuaria preguntó puntualmente por estos cuatro (2026-12-26):

| Sufijo | Qué significa | Dónde aparece |
|---|---|---|
| `_pct` | Porcentaje (%) | 622 variables, el más común |
| `_ugm3` | µg/m³ (microgramos por metro cúbico), concentración en el aire | 2 variables (PM2,5) |
| `_pm25` | Mismo PM2,5 de la tabla de arriba | las mismas 2 |
| `_upm` | No aparece en ninguna variable del comparador. En estadística suele ser "Unidad Primaria de Muestreo" (diseño de encuestas de hogares), pero acá no se usa | 0 |

Otros sufijos de unidad que la página ya traduce al mostrar el nombre: `_usd` (US$), `_ppa` (Paridad de Poder Adquisitivo), `_x100k` (por 100.000), `_x1000` (por 1.000), `_x100` (por 100).

**Qué arreglé:** dos variables (`pm25_exposicion_urbana_ugm3`, `pm25_exposicion_media_ugm3`) se repiten en salud y en urbano (ver la tabla de variables repetidas más abajo); en salud tenían una descripción bien escrita, pero en el archivo de variables de urbano les faltaba, así que ahí se mostraban con el nombre crudo de la variable ("...ugm3" sin traducir). Dos cambios en `exportar_comparador_integral.py`: 1) agregué `construir_desc_global()`, que junta la mejor descripción y unidad de cualquier vista antes de armar cada una, así una variable repetida nunca pierde su descripción solo porque en esa vista el archivo no la tiene. 2) agregué "ugm3" → "(µg/m³)" al diccionario de acentos (`ACENTOS`) como respaldo, por si alguna variable con ese sufijo no tiene descripción en ninguna vista.

**Qué hice con esto:** con el cambio de hoy, el botón "i" y el título de cada gráfico de "A lo largo del tiempo" ya muestran, al pasar el mouse, el nombre completo del indicador, su unidad, el KPI al que entra, la fuente y el nombre técnico de la variable en la base — así la sigla queda explicada ahí mismo, sin tener que buscarla.

## Variables que aparecen en más de una vista

Un mismo dato de la base absoluta puede ser parte del KPI de varias matrices distintas, porque le importa a más de un tema. Son 29 variables en ese caso (de ~1.750). No son errores ni datos distintos con el mismo nombre: es la misma columna de la base, mostrada en cada vista donde es relevante.

| Variable | Vistas donde aparece | Por qué está en cada una |
|---|---|---|
| `mortalidad_transito_x100k` | salud, logística, urbano | Salud: carga de muertes evitables. Logística: seguridad vial del transporte terrestre. Urbano: seguridad del espacio público y la movilidad |
| `fecundidad_hijos_por_mujer` | salud, macro | Salud: dinámica demográfica y salud reproductiva. Macro: insumo de las proyecciones de población activa |
| `agua_basica_urbana_pct`, `saneamiento_basico_urbano_pct` | salud, urbano | Salud: determinante directo de enfermedad. Urbano: cobertura de servicios urbanos (ODS 11) |
| `gini` | salud, macro, urbano | Salud: determinante social de la salud. Macro: distribución del ingreso. Urbano: desigualdad dentro de las ciudades |
| `ratio_palma` | salud, macro | Mismo motivo que el Gini: otra medida de desigualdad de ingresos |
| `mortalidad_contaminacion_aire_estandarizada_x100k`, `pm25_exposicion_media_ugm3`, `pm25_exposicion_urbana_ugm3`, `dias_indice_calor_mayor_35` | salud, urbano | Salud: carga de enfermedad ambiental. Urbano: calidad ambiental de la ciudad |
| `muertes_desastres_climaticos`, `personas_afectadas_desastres_climaticos` | salud, logística, urbano | Salud: impacto humano. Logística: interrupción de infraestructura y cadenas de suministro. Urbano: riesgo y resiliencia territorial |
| `usuarios_internet_pct` | salud, macro, logística, urbano, educación | Es una variable de infraestructura general: telesalud, economía digital, logística de datos, servicios urbanos y educación a distancia la usan cada una para su propio KPI |
| `calidad_regulatoria`, `efectividad_gobierno`, `indice_control_corrupcion`, `voz_rendicion_cuentas` | salud, derecho, logística, urbano (según cuál) | Son los Worldwide Governance Indicators (Banco Mundial): gobernanza general que afecta la salud pública, es la base del "Estado de derecho", condiciona la facilitación del comercio y la gestión urbana |
| `n_organizaciones_clave` | salud, derecho, logística | Capacidad institucional, mirada desde la salud (RSI), el Estado de derecho y el comercio exterior |
| `indice_estado_derecho_vdem_0_1`, `indice_estado_derecho`, `indice_estado_derecho_0_100`, `restricciones_judiciales_ejecutivo_0_1` | derecho, macro (y logística en un caso) | Derecho: es su tema central. Macro: la calidad institucional explica el riesgo país y la inversión. Logística: el cumplimiento de contratos en el comercio |
| `homicidios_intencionales_x100k` | derecho, urbano | Derecho: sistema penal y seguridad ciudadana. Urbano: seguridad en el espacio urbano |
| `pisa_matematica`, `pisa_lectura`, `pisa_ciencias` | macro, educación | Macro: capital humano como insumo de la productividad. Educación: resultado de aprendizaje en sí mismo |
| `banda_ancha_fija_x100` | macro, logística, urbano | Infraestructura digital: productividad (macro), logística de datos y comercio (logística), servicios urbanos (urbano) |
| `poblacion_aglomeraciones_1m_pct`, `poblacion_urbana_pct` | logística, urbano | Logística: tamaño del mercado y la demanda de transporte. Urbano: su tema central, el grado de urbanización |

En algunos casos (por ejemplo `mortalidad_transito_x100k` o `pisa_matematica`) la matriz que la suma después no repite la unidad en su propio archivo `variables_kpi.csv`: la página igual la muestra bien porque, si falta, toma la unidad del diccionario general de la base absoluta. No es una inconsistencia de datos, sólo una columna que una matriz completó y otra no.

## Variables que conviene combinar

Pedido de la usuaria (2026-12-26): "hace una lista de variables que conviene combinar", siguiendo el KPI/rol que ya tiene marcado cada variable en las matrices (columna `kpi`/`kpis` de cada `variables_kpi*.csv`), no una búsqueda aparte entre vistas.

Agrupé las variables de cada vista por su propio número de KPI y, dentro de cada grupo, busqué pares cuyo nombre comparte casi todas las palabras. Esto separa dos casos muy distintos que caen en el mismo KPI:

- **La mayoría**: son sub-indicadores complementarios, no la misma cosa con otra fuente. Por ejemplo, dentro de un mismo KPI de vacunación hay una variable por cada vacuna; dentro de un KPI de huelgas de transporte hay cantidad, días y porcentaje del total; dentro de "control de calidad de la obra" hay antes/durante/después. Combinarlas perdería información, no la gana. No van en esta lista.
- **Una minoría real**: dos o más variables que miden exactamente el mismo concepto, tomado de fuentes distintas (o de la misma fuente en otra escala), así que conviene combinarlas con un orden de prioridad para ganar cobertura de países y años donde a una fuente le falta el dato y a la otra no — en vez de promediarlas, porque no son dos cosas a promediar sino una sola medida con dos proveedores.

Candidatas a combinar (orden de prioridad sugerido, de la fuente más completa/confiable a la de respaldo):

| Concepto | Variables | Vista(s) / KPI | Fuentes |
|---|---|---|---|
| Estado de derecho (índice general) | `indice_estado_derecho_vdem_0_1` → `indice_estado_derecho_wjp_0_1` → `estado_derecho_bti_1_10` → `indice_estado_derecho_0_100` → `indice_estado_derecho` | derecho (y macro) | V-Dem, WJP, BTI y otra fuente agregada — cuatro mediciones del mismo concepto |
| Inflación (IPC) | `inflacion_ipc_pct` → `inflacion_ipc_fmi_pct` | macro | Banco Mundial vs. FMI |
| PIB per cápita (nivel/crecimiento, PPA) | `pib_pc_ppa_constante_fmi` → `pib_pc_ppp` → `crecimiento_pib_pc_pct` / `crecimiento_pib_real_fmi_pct` | macro | Distinta fuente y vintage (BM/FMI) para el mismo concepto |
| Camas de hospital | `camas_hospital_oms_x10000` → `camas_hospital_x1000` | salud | OMS vs. otra fuente, misma medida en otra escala |
| Red ferroviaria (extensión) | `red_ferroviaria_km` → `red_ferroviaria_km_factbook` | logística | ITF/fuente de transporte vs. CIA World Factbook |
| Tráfico portuario de contenedores | `itf_contenedores_maritimos_teu` → `trafico_contenedores_teu` → `contenedores_teu_x1000_hab` (esta última ya normalizada por habitante, no la combinaría con las dos crudas) | logística | ITF vs. otra fuente de tráfico marítimo |
| Residuos municipales generados (kg/hab) | `residuos_municipales_generados_kg_hab` (Eurostat, países UE) → `residuos_municipales_kg_hab` (OCDE, países fuera de la UE) | urbano | Mismo concepto, cobertura de países que no se superpone (UE vs. resto OCDE): es casi un caso de "completar", no de elegir la mejor |

No agregué código para combinarlas: es una lista para decidir. Si la usuaria quiere que se implemente, lo natural es sumar en `base_absoluta` (o en el exportador del comparador) una variable "coalescida" por fila (`COALESCE` en el orden de la tabla), dejando las originales como están para quien quiera ver la fuente exacta.

## Cómo rehacer este chequeo

```python
import pandas as pd
archivos = {
    "salud": "salud_epidemiologica/variables_kpi.csv",
    "derecho": "estado_derecho/variables_kpi.csv",
    "macro": "macroeconomia/variables_kpi_macro.csv",
    "logistica": "logistica_excom/variables_kpi.csv",
    "urbano": "desarrollo_urbano/variables_kpi.csv",
    "educacion": "educacion_sistema/variables_kpi.csv",
}
# demografía no tiene variables_kpi.csv: sus variables salen de matriz_maestra_30_kpi.csv (columna variables_base)
```
Juntar la columna `variable`/`columna` de cada archivo, contar cuántas vistas distintas usan cada nombre, y comparar con el diccionario de siglas de arriba.
