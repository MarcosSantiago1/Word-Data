# Guía: 30 KPI demográficos y poblacionales

Esta carpeta suma a la base los datos que faltaban para la matriz maestra de 30 KPI demográficos
(pedido de diciembre de 2026). La matriz completa está en `matriz_maestra_30_kpi.csv`: una fila por KPI con
dimensión, definición, métrica principal, fórmula, unidad, señal (adelantado/rezagado), referencias, tipo de
dato, fuente, variables de la base y limitaciones.

Exclusión: no entra ningún indicador macroeconómico o financiero (PIB, inflación, deuda, comercio...).

## Cómo correrlo

```
cd etl
python demografia_poblacional/extraer_demografia_poblacional.py   # baja y arma las tablas
python paso3_dimensiones_nuevas.py                                  # suma las columnas al panel
python modelo_unificado/construir_master.py                         # tablas hecho_pais_demog_* en el master
python base_absoluta/construir_base_absoluta.py                     # base absoluta
```

La actualización mensual (`actualizar_mensual.py`) ya tiene el paso `demografia_poblacional`, antes de
`panel_paso3`. Con `ETL_REFRESCAR=1` se vuelve a bajar todo; si una fuente falla se usa la copia de `crudos/`.

## Qué sale

| Archivo (datos/) | Tabla del master | Qué tiene |
| --- | --- | --- |
| pais_demog_estructura_anual.csv | hecho_pais_demog_estructura | 0-14, 15-64, 65+, 80+, edad mediana, envejecimiento, dependencia, soporte potencial, ventana demográfica, momentum (Keyfitz y ONU), renovación activa, razón de sexos por edad |
| pais_demog_fecundidad_familia_anual.csv | hecho_pais_demog_fecundidad_familia | edad media a la maternidad, fecundidad adolescente y deseada, TBR, TNR (aproximada y oficial WPP), nupcialidad, uniones, hogares, anticoncepción, ODS 5.6.1 |
| pais_demog_mortalidad_anual.csv | hecho_pais_demog_mortalidad | mortalidad infantil, menores de 5 y adulta por sexo, e65 y e80, sobremortalidad masculina, entropía de Keyfitz, rango intercuartil de la edad de muerte, Gini de la duración de la vida |
| pais_demog_migracion_anual.csv | hecho_pais_demog_migracion | stock de inmigrantes, emigrantes (diáspora, ONU DESA 2000-2024 cada 5 años) y emigrantes por inmigrante, refugiados (asilo y origen), desplazados internos, nuevos desplazamientos, volatilidad migratoria |
| pais_demog_territorio_anual.csv | hecho_pais_demog_territorio | urbanización (ONU y armonizada JRC), primacía, aglomeraciones, densidad, tugurios, población rural y su cambio |
| pais_demog_trayectorias_anual.csv | hecho_pais_demog_trayectorias | ninis, desempleo juvenil, edad de emancipación (34 países europeos, Eurostat), actividad 15-24 / 55-64 / 65+, años activos y de retiro después de los 65 |
| pais_demog_registro_anual.csv | hecho_pais_demog_registro | nacimientos y defunciones registrados, censo reciente, puntajes SPI de censos, CRVS y encuestas |
| pais_demog_proyecciones_anual.csv | hecho_pais_demog_proyecciones | ONU WPP 2024, 2024-2050 (no va al panel): variante media y población en las variantes alta, baja, intervalos probabilísticos 80/95 %, fecundidad constante, migración cero, sin cambios y momentum; TGF alta/baja; TNR proyectada; amplitud del intervalo 80 % |
| pais_piramide_quinquenal.csv | (solo CSV) | población por sexo y grupo de 5 años |

## Cálculos propios

| Variable | Fórmula | Supuesto |
| --- | --- | --- |
| tasa_bruta_reproduccion | TGF × 100 / (100 + razón de sexos al nacer) | |
| tasa_neta_reproduccion | TBR × l_f(EMM) / l_0 (control; la principal es tasa_neta_reproduccion_onu de WPP) | supervivencia femenina hasta la edad media a la maternidad (tabla de vida OMS; si falta el año, la del último año previo, hasta 3) |
| momentum_keyfitz | b · e0 · (TNR − 1) / (TNR · ln TNR) | población estable; si TNR = 1, b · e0; usa la TNR de WPP y si falta la aproximada |
| momentum_onu | población 2100 variante Momentum / población 2023 (WPP 2024) | fecundidad de reemplazo desde 2024, mortalidad constante, migración cero; un valor por país (fila 2023) |
| razon_emigrantes_inmigrantes | emigrantes / inmigrantes (ONU DESA, mismo año) | |
| incertidumbre_ic80_pct | (IC80 superior − IC80 inferior) / variante media × 100 | |
| entropia_keyfitz | e† / e0, e† = Σ d_x · ē_x / l_0 | tabla abreviada, grupo abierto 85+ con e_85 |
| rango_intercuartil_edad_muerte_anios | edad con l = 25 % − edad con l = 75 % | lineal entre grupos; exponencial con e_85 en 85+ |
| indice_envejecimiento | P65+ / P0-14 × 100 | |
| indice_renovacion_activa | P20-29 / P55-64 × 100 | pirámide quinquenal del BM |
| es_ventana_demografica | P0-14 < 30 % y P65+ < 15 % | definición de ONU DESA |
| volatilidad_migratoria_10a | desvío estándar de la tasa de migración neta en 10 años (mínimo 5) | |
| anios_retiro_esperados_despues_65 | e65 × (1 − actividad 65+ / 100) | Sullivan con una sola tasa |

## Pendientes (sin fuente abierta alcanzable)

- KPI 30, índice de Whipple y de Myers: población censal por edad simple. data.un.org cambió de plataforma en
  2026 y ya no sirve las descargas del Demographic Yearbook; los anuarios están en unstats.un.org (no habilitado
  en el entorno). WPP viene suavizado y no sirve.
- KPI 14, emigración calificada: el Banco Mundial archivó SM.EMI.TERT.ZS; OCDE DIOC no tiene API abierta y
  www.un.org responde 403 desde el propio sitio.
- KPI 3, edad media a la paternidad: Eurostat solo publica nacimientos por edad de la madre (demo_fagec).
- KPI 23, segregación residencial: no hay base internacional; requiere microdatos censales por radio.

Fuentes de diciembre 2026 (tras habilitar population.un.org y ec.europa.eu): archivos completos de WPP 2024
(`WPP2024_Demographic_Indicators_Medium/OtherVariants.csv.gz`; en crudos/ se guarda solo lo usado), Eurostat
`yth_demo_030` (API SDMX-CSV) y emigrantes de ONU DESA vía OWID (`migrant-populations` con `metric=emigrants`).

## Reparto con el hilo de indicadores epidemiológicos

HALE, mortalidad materna, causas de muerte, AVAD, sistema de salud y % de causas de muerte mal definidas están
en `etl/salud_epidemiologica/` (tablas `hecho_pais_epi_*`). Esta carpeta no las vuelve a bajar.
