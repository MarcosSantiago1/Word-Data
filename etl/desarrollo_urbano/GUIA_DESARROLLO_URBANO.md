# Desarrollo urbano, vivienda e inteligencia espacial (30 KPI)

Proyecto "Country Urban Development, Real Estate & Spatial Intelligence" (diciembre 2026). Primera etapa: la matriz maestra de los 30 KPI y el marco metodológico, sin analizar ningún país todavía. No incluye indicadores macroeconómicos ni financieros generales.

## Qué hay en la carpeta

| Archivo | Qué es |
|---|---|
| `matriz_desarrollo_urbano.py` | Fuente única de la matriz: 10 dimensiones, 30 fichas (A conceptualización, B variables y métricas de iure y de facto, C interpretación y límites, D gobernanza, E evolución a 5, 10 y 20 años, F fuentes), variables, cálculos y marco metodológico |
| `extraer_desarrollo_urbano.py` | Baja los datos (Banco Mundial, OWID, Eurostat), agrega el GHSL por país y escribe la matriz |
| `MATRIZ_MAESTRA_30_KPI.md`, `matriz_maestra_30_kpi.csv` / `.xlsx`, `variables_kpi.csv` | La matriz en texto, en tabla y en Excel (hojas Matriz_30_KPI, Variables, Rotulos) |
| `datos/pais_urb_*_anual.csv` | 5 tablas país-año (clave `iso3` + `anio`) |
| `crudos/` | Descargas comprimidas (fuera de GitHub) |

## Las 5 tablas

| Tabla | En el master | KPI | Fuente |
|---|---|---|---|
| `pais_urb_normativa_permisos_anual.csv` | `hecho_pais_urb_normativa` | 1, 2, 17, 18, 19 | Doing Business (permisos de construcción y control de calidad de la edificación, 2005-2019), Enterprise Surveys, PPI |
| `pais_urb_servicios_infraestructura_anual.csv` | `hecho_pais_urb_servicios` | 10, 11, 26 | JMP (agua y saneamiento seguros urbanos), electricidad, SAIDI/SAIFI, Enterprise Surveys |
| `pais_urb_ods11_habitat_anual.csv` | `hecho_pais_urb_ods11` | 3, 7, 12, 13, 16, 21, 22 | ODS 11.1.1, 11.2.1, 11.4.1, 11.6.1, 11.a.1 y 13.1.3 vía Our World in Data |
| `pais_urb_habitabilidad_europa_anual.csv` | `hecho_pais_urb_europa` | 7, 12, 24, 26 | Eurostat EU-SILC en ciudades (DEG1) y residuos municipales |
| `pais_urb_forma_urbana_ghsl_anual.csv` | `hecho_pais_urb_forma` | 4-6, 9, 13, 19-23, 27, 29, 30 | GHSL Urban Centre Database R2024A, 11.422 centros urbanos agregados por país |

Cálculos en la vista `v_pais_desarrollo_urbano` del master: brecha entre los días de permiso que declaran las empresas y los del Doing Business, brecha saneamiento contra agua segura, brecha de acceso a hospitales entre la ciudad principal y el resto, % de residuos reciclados y en relleno, inversión privada en infraestructura urbana y la marca de norma clara con control débil.

## Reglas que conviene saber

- **De iure y de facto van separados.** Cada variable lleva `plano` (iure, facto, mixto), `sentido` (+1, −1, 0), `tipo` (caso estandarizado, encuesta, registro, satelital, modelado, política, autoevaluación) y `escala` (ciudad principal, centros urbanos, urbana nacional, ciudades, nacional).
- **Doing Business terminó en 2019** y mide la ciudad principal (en 11 países, las dos mayores). La API devuelve también filas de ciudades (Río, São Paulo, Los Ángeles, Nueva York, Delhi, Mumbai...) con el código del país: el script se queda con la fila nacional.
- **GHSL: los años son épocas** (1975-2025 de a 5; el calor UTCI de a 10). Altura, dosel arbóreo e infraestructura crítica solo en 2020; zonas climáticas locales, accesos a hospitales, red vial y antigüedad de lo construido solo en 2025. El panel (2000-2024) toma solo las épocas dentro de ese rango: lo de 2025 está en el master y en la base absoluta.
- **ODS 11.3.1** se calcula de nuevo desde el GHSL: tasa de consumo de suelo / tasa de crecimiento de la población; queda vacío si la población crece menos de 0,1 % por año.
- **Descartadas por poco confiables:** el verdor GR_SHB_GRN (unidades inconsistentes) y la zona climática 7 "liviana baja" (≈0 en todos los países, también en India).
- **Residuos:** la serie de Eurostat se llama `residuos_municipales_generados_kg_hab`; la de la OCDE ya estaba en la tabla logística como `residuos_municipales_kg_hab`.
- **Lo que ya estaba no se vuelve a bajar:** urbanización, primacía y tugurios (demografía), agua y saneamiento básicos y PM2.5 (epidemiología), registro de la propiedad (jurídico), metro, red vial y ferroviaria (logística), las 375 ciudades del scorecard y los enfoques urbanos. La matriz los nombra en `EXISTENTES`, `OTROS_HILOS` y `CIUDADES`.

## Cómo correrlo

Desde `etl/`, después de `maestros/` y de `riesgo_ciudades_mundo/bajar_ghsl.py` (el GHSL R2024A es una versión fija):

```
python desarrollo_urbano/extraer_desarrollo_urbano.py           # datos + matriz
python desarrollo_urbano/extraer_desarrollo_urbano.py matriz    # solo la matriz
python paso3_dimensiones_nuevas.py                              # al panel
python modelo_unificado/construir_master.py                     # al master
python base_absoluta/construir_base_absoluta.py                 # a la base absoluta
```

En la rutina mensual es el paso `desarrollo_urbano`, antes del paso 3. Con `ETL_REFRESCAR=1` vuelve a bajar todo; si una fuente falla, usa la copia de `crudos/` y lo avisa con `AVISO_FUENTE`.

## Vacíos sin fuente accesible desde este entorno

Espacio público abierto ODS 11.7.1 (unstats.un.org, data.unhabitat.org), lista de sitios de Patrimonio Mundial (whc.unesco.org) y códigos de eficiencia energética en edificios RISE (rise.esmap.org): esos dominios no están habilitados. Planes de ordenamiento, captura de plusvalías, gobierno metropolitano, segregación intraurbana y catastro digital/BIM no tienen serie abierta comparable entre países: la matriz los deja como relevamiento propio o como dato por ciudad.
