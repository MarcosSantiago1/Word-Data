# Códigos de Python del proyecto

Esta carpeta junta los 39 scripts de Python del proyecto, con las mismas subcarpetas que en `etl/`.

**Es una copia.** Los originales siguen en `etl/` porque la actualización mensual (día 16) los
corre desde ahí y porque los scripts se importan entre sí y buscan sus datos en su propia carpeta.
Por eso:

- Para **leer o compartir** el código, usá esta carpeta.
- Para **correr o editar** un script, hacelo en `etl/`. Si corrés una copia de acá, va a buscar
  (y escribir) los datos dentro de `codigo_python/` y no los va a encontrar.
- Si se edita un script en `etl/`, esta copia queda vieja. Para rehacerla, desde `/mnt/project-files`:

  ```bash
  python codigo_python/actualizar_copia.py
  ```

  Borra las copias anteriores, vuelve a copiar cada `.py` y `requirements.txt`, y no toca este README.

Librerías necesarias: `pip install -r requirements.txt` (requests, pandas, openpyxl, xlrd, pyreadr, pycountry, lxml; statsmodels y scikit-learn para las regresiones y los k-means; pyogrio, shapely y pyproj para las ciudades).

## Orden de ejecución

Cada paso usa lo que dejaron los anteriores. Es el mismo orden que sigue `actualizar_mensual.py`.

| # | Script | Qué hace | Lee de pasos anteriores |
|---|---|---|---|
| 1 | `paso1_extraer_banco_mundial.py` | Baja 12 indicadores del Banco Mundial y arma el panel país-año `datos_procesados/paises_anual.csv` (217 países, 2000-2024). | — |
| 2 | `paso2_distribucion_precios_bienestar.py` | Suma al panel tipo de cambio, PPA, Gini, curva de Lorenz, costo de la dieta saludable, salario (ILOSTAT) y felicidad (WHR 2025). | 1 |
| 3 | `maestros/crear_maestros.py --descargar` | Tablas maestras de países (códigos ISO, nombres, región, ingreso) y de subdivisiones de primer nivel (ISO 3166-2). | 1 |
| 4 | `alianzas/extraer_alianzas_internacionales.py` | Membresías en organizaciones, tratados comerciales (DESTA) y pactos militares (ATOP) por país y año. | — |
| 5 | `argentina_provincias/extraer_argentina_provincias.py` | Argentina por provincia: VAB por rama (CEPAL), petróleo y gas, agricultura, ganado, censos, impuestos, gobernadores y más. | — |
| 6 | `latam_subnacional/extraer_latam_subnacional.py` | Estados, departamentos y regiones de 20 países de Latinoamérica (OCDE, temperatura, gobernadores, fuentes de Brasil y Colombia). | 3, 5 |
| 7 | `fuentes_nuevas/extraer_dimensiones_nuevas.py` | Seis dimensiones nuevas: migración, clima y energía, capital social, gobernanza, deuda y federalismo fiscal provincial. | 3, 4, 5, 6 |
| 8 | `indicadores_sociales_digitales/extraer_indicadores_sociales.py` | Alfabetización, nivel de estudios alcanzado, redes sociales, compra de videojuegos (OCDE y consolas de UN Comtrade), empleo en construcción, cultura y apuestas, gasto público en cultura (FMI), medallero olímpico (Olympedia). | 3 |
| 9 | `factbook/extraer_factbook.py` | CIA World Factbook (foto del 22-01-2026): perfil, fronteras, religiones, etnias, idiomas y socios comerciales. Se corre una sola vez: ya no se publica. | — |
| 10 | `modelo_unificado/construir_master.py` | Junta todo en una base SQLite normalizada (`master_paises_provincias.sqlite`). Va siempre al final de la extracción. | 1 a 9 |
| 11 | `kpis/calcular_kpis.py` | Corre los 5 KPIs multidimensionales del SQL sobre la base y guarda `kpis/resultados/*.csv`. | 10 |
| 12 | `graficos_progreso/preparar_datos_progreso.py` | Prepara los datos y la página del gráfico "Progreso en el tiempo". | 1, 2, 3, 5, 6 |
| 13 | `bases_regionales/construir_bases_regionales.py` | Separa todo en tres bases SQLite: Argentina (país + provincias), Latinoamérica (países + subdivisiones) y mundial. No baja nada: filtra el master y suma las tablas de Latam, festivales y KPIs. | 6, 10, 11 |
| 14 | `base_absoluta/construir_base_absoluta.py` | Pone toda la información en una sola tabla: país, provincia/departamento, variable y una columna por año (`base_absoluta.csv` y `.sqlite`, más `diccionario_variables.csv`). No baja nada. | 5, 6, 10, 11 |
| 15 | `regresiones/regresiones_exploratorias.py` | Ejemplos de regresión lineal (felicidad), logística (democracia) y panel con efectos fijos sobre `datos_procesados/paises_anual.csv`. Guarda `regresiones/resultados/*.csv`. Explicación en `regresiones/GUIA_REGRESIONES.md`. No es parte de la actualización mensual. | 1, 2 |
| 16 | `riesgo_ciudades/extraer_riesgo_ciudades.py` + `riesgo_ciudades/cruce_scorecard.py` | Pérdidas por desastres (DesInventar, atlas S2iD de Brasil, UNGRD) y gasto municipal en gestión del riesgo (SICONFI, CUIPO) de las 16 ciudades de los scorecards UNDRR, y el cruce con sus puntajes. Explicación en `riesgo_ciudades/GUIA_RIESGO_CIUDADES.md`. | — |
| 17 | `riesgo_ciudades_mundo/actualizar_mundo.py` | Scorecard UNDRR de las 375 ciudades del mundo de más de 2 millones (gobierno local): baja el GHSL de la Comisión Europea y los sismos del USGS, arma los indicadores del país y recalcula los puntajes del modelo y el resumen. El código del modelo está en `consultas/scorecard_undrr/mundo/herramientas/`; explicación en `consultas/scorecard_undrr/mundo/GUIA_SCORECARD_MUNDO.md`. | 1, 2, 3 |
| 18 | `metro_ciudades/extraer_metro.py` | Kilómetros de subte/metro por ciudad (las 375 del scorecard), por país y por provincia en Latinoamérica, desde la lista de metros de Wikipedia y Wikidata. Lo suma el modelo unificado (paso 10) a la base. Explicación en `metro_ciudades/GUIA_METRO.md`. | 1, 3, 17 |
| 19 | `pib_grupos/sumar_pib_grupos.py` | Suma el PIB (US$ corrientes y PPA en dólares internacionales de 2021) de cada grupo internacional (G7, G20, UE, BRICS, OCDE, OTAN, Mercosur, ASEAN y 40 más), año por año, contando solo a los miembros plenos de ese año, y su % del total mundial. Deja `pib_por_grupo_anual.csv` y `pib_por_grupo_resumen.csv`. No baja nada. | 1, 2, 4 |
| 20 | `datos_demograficos/extraer_datos_demograficos.py` | Lo nuevo del documento "demographics": crecimiento de la población y del PIB, esperanza de vida por sexo, mortalidad de menores de 5 y neonatal, ingreso nacional y de las encuestas (PIP), sindicatos (OIT), celulares y autos importados (UIT, UN Comtrade), farmacéuticos (OMS), conflictos armados (UCDP vía OWID) y multimillonarios (Forbes vía Wikipedia). Lo suman el paso 3 al panel y el modelo unificado a la base. En la rutina mensual va antes del paso 3. Explicación en `datos_demograficos/GUIA_DATOS_DEMOGRAFICOS.md`. | 3 |
| 21 | `comparador_paises/exportar_comparador.py` | Arma los datos y la página "Comparar países" (hasta 6 países lado a lado: 48 indicadores clave con puesto mundial, mediana y evolución desde 2000, más el último dato de otras 168 variables). Deja `datos_comparador.json` y `comparador_paises.html`. No baja nada. Explicación en `comparador_paises/GUIA_COMPARADOR.md`. | 14 |
| 22 | `demografia_poblacional/extraer_demografia_poblacional.py` | Datos de los 30 KPI demográficos (matriz en `demografia_poblacional/matriz_maestra_30_kpi.csv`): estructura por edad y pirámide quinquenal, dependencia, ventana demográfica, momentum, tasas bruta y neta de reproducción, edad media a la maternidad, uniones y hogares, autonomía reproductiva, mortalidad por sexo, e65/e80 y rectangularización (tablas de vida OMS), refugiados y desplazados, urbanización y primacía, ninis y años de retiro, registro civil y censos (SPI), y proyecciones ONU WPP 2024-2050. Fuentes: Banco Mundial, OMS, OWID (ONU WPP, HMD, ACNUR, JRC), OIT. Lo suman el paso 3 al panel y el modelo unificado a la base. En la rutina mensual va antes del paso 3. Explicación en `demografia_poblacional/GUIA_DEMOGRAFIA_POBLACIONAL.md`. | 3 |
| 23 | `salud_epidemiologica/extraer_salud_epidemiologica.py` (+ `matriz_kpi.py`) | 30 KPI epidemiológicos y de salud poblacional en 8 dimensiones: HALE, mortalidad materna, ENT, TB/VIH/malaria/hepatitis, cobertura UHC y gasto catastrófico, camas y personal, las 15 capacidades del Reglamento Sanitario Internacional (SPAR), resistencia antimicrobiana (GLASS), 8 vacunas (WUENIC), nutrición, agua y saneamiento, lesiones laborales, PM2.5, calor, zoonosis, causas de muerte mal definidas, salud digital y SPI (OMS GHO, Banco Mundial, OIT). Escribe también la matriz maestra (`MATRIZ_MAESTRA_30_KPI.md`, `.csv`, `.xlsx`, `variables_kpi.csv`). Lo suman el paso 3 al panel y el modelo unificado a la base (vista `v_pais_epidemiologia`). En la rutina mensual va antes del paso 3. | 3 |
| 24 | `estado_derecho/extraer_estado_derecho.py` (+ `matriz_estado_derecho.py`) | 30 KPI jurídicos y de Estado de derecho en 10 dimensiones, separando lo que dice la norma (de iure) de lo que pasa (de facto): estabilidad constitucional y control de constitucionalidad, decretos y emergencia, independencia judicial y designación de jueces, acceso a la justicia, duración y costo de juicios, ejecución de sentencias, registro de la propiedad, insolvencia y garantías, administración imparcial, compras públicas, control legislativo, corrupción por poder, homicidios, presos sin condena y hacinamiento, garantías penales, amparo y hábeas corpus, libertad de expresión y abuso de la difamación (SLAPP), igualdad, protección de datos, ciberseguridad, propiedad intelectual y jerarquía de tratados (V-Dem v16, Constituciones Comparadas CCP v5, Banco Mundial: Doing Business archivado, Enterprise Surveys, CPIA; OWID: World Prison Brief, ODS 16, IPC, Freedom House, RSF, BTI; World Justice Project con sus 44 subfactores; ratificaciones de tratados de derechos humanos de la ONU (OHCHR); casos CIADI por Estado demandado; Open Budget Survey). Escribe también la matriz maestra (`MATRIZ_MAESTRA_30_KPI.md`, `.csv`, `.xlsx`, `variables_kpi.csv`). Lo suman el paso 3 al panel y el modelo unificado a la base (vista `v_pais_estado_derecho`). En la rutina mensual va antes del paso 3. | 3 |
| 25 | `macroeconomia/extraer_macroeconomia.py` (+ `matriz_macro.py`) | 30 KPI macroeconómicos en 6 bloques (actividad, monetario y financiero, fiscal, externo, laboral y social, institucional y riesgos): crecimiento del PIB pc PPA, PTF (Penn World Table vía OWID), inversión, brecha de producto (Hodrick-Prescott), inflación subyacente anualizada, tasa real ex ante, brecha de crédito/PIB (HP de una cola al estilo BIS), mora neta de previsiones sobre capital (FMI FSI), deuda bruta y neta, balance primario estructural, r−g y superávit estabilizador, necesidades de financiamiento y vencimientos, rigidez del gasto, balance básico, concentración de exportaciones e importaciones por socio, términos de intercambio, Guidotti-Greenspan, desalineación del tipo de cambio real, posición de inversión internacional, informalidad, Gini y Palma, salario real, Estado de derecho, eficiencia regulatoria, estabilidad política y disturbios, y exposición geoeconómica (FMI SDMX: WEO, Fiscal Monitor, FSI, IFS, EER, IIP, IMTS, CTOT, ND-GAIN, RSUI; Banco Mundial WDI, Doing Business, IDS; OCDE; OIT; OWID). Escribe la matriz maestra (`MATRIZ_MAESTRA_30_KPI_MACRO.md`, `.csv`, `.xlsx`, `variables_kpi_macro.csv`), el semáforo por KPI y el test rápido de la Regla de Oro. Lo suman el paso 3 al panel y el modelo unificado a la base (tablas `hecho_pais_macro_*`, con proyecciones del FMI aparte). En la rutina mensual va antes del paso 3. Explicación en `macroeconomia/GUIA_MACROECONOMIA.md`. | 3 |

## Scripts de mantenimiento

| Script | Qué hace |
|---|---|
| `actualizar_mensual.py` | Corre los pasos 1 a 8, el 10, el 13, el 14, el 16, el 17, el 18, el 19, el 21, el 22, el 23, el 24 y el 25 con datos frescos en una carpeta temporal, compara con la versión anterior y publica solo lo que salió bien (guarda la versión vieja en `etl/historial/`). `--prueba` corre sin publicar. |
| `chequear_fuentes.py` | Prueba si cada una de las 39 fuentes que se renuevan sigue respondiendo y avisa cuáles podrían estar discontinuadas. Lo llama la actualización mensual; también se corre solo. |
| `actualizar_copia.py` | Rehace esta carpeta (solo existe acá, no en `etl/`). |

Cada script tiene al principio una explicación más larga de qué baja, de dónde y qué archivos deja.
Las guías paso a paso (`GUIA_*.md`) siguen en `etl/` y sus subcarpetas.
