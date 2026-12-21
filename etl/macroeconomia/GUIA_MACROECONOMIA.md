# Guía: 30 KPI macroeconómicos (`etl/macroeconomia/`)

Sistema de 30 indicadores macroeconómicos en 6 bloques de 5 (actividad; estabilidad nominal, monetaria y
financiera; fiscal; externo; laboral y social; institucional y riesgos), con la ficha de cada KPI, el semáforo
y la Regla de Oro. La matriz completa, con las fichas y las columnas que miden cada KPI, está en
`MATRIZ_MAESTRA_30_KPI_MACRO.md` (y en `.csv`/`.xlsx`).

## Cómo se corre

Desde `etl/`:

```bash
python macroeconomia/extraer_macroeconomia.py           # baja, calcula y escribe todo
python macroeconomia/extraer_macroeconomia.py matriz    # solo reescribe la matriz (sin bajar)
python paso3_dimensiones_nuevas.py                      # suma las 6 tablas al panel paises_anual.csv
python modelo_unificado/construir_master.py             # tablas hecho_pais_macro_* en el master
python base_absoluta/construir_base_absoluta.py         # base absoluta
```

Las descargas se guardan comprimidas en `crudos/` (fuera de git) y se reusan; con `ETL_REFRESCAR=1` se vuelven a
bajar (si una fuente falla, sigue con la copia anterior). La rutina mensual lo corre en el paso `macroeconomia`,
antes de `panel_paso3`.

## Archivos

| Archivo | Qué tiene |
|---|---|
| `matriz_macro.py` | Definición de todo: variables a bajar (fuente, código, unidad), variables calculadas, columnas que el proyecto ya tenía, las 30 fichas, umbrales del semáforo y la Regla de Oro. Fuente de verdad. |
| `extraer_macroeconomia.py` | Descarga (FMI, Banco Mundial, OCDE, OIT, OWID), cálculos (filtro HP, r−g, balance básico, HHI, etc.), tablas, semáforo y matriz. |
| `datos/pais_macro_{actividad,monetario_financiero,fiscal,externo,laboral_social,institucional_riesgo}_anual.csv` | Una tabla por bloque, clave `iso3` + `anio`, 2000-2025, solo años observados. Master: `hecho_pais_macro_*`. |
| `datos/pais_macro_proyecciones_fmi_anual.csv` | Proyecciones del WEO y del Fiscal Monitor (columnas `_proyeccion`). Master: `hecho_pais_macro_proyecciones_fmi`. No va al panel ni a `v_pais_anual`. |
| `datos/semaforo_kpi_macro.csv` | Último dato desde 2015 de cada regla, por país, con estado saludable / intermedio / alerta. |
| `datos/test_rapido_regla_de_oro.csv` | Supervivencia (necesidades de financiamiento + Guidotti-Greenspan), solvencia (r−g + balance primario estructural), estabilidad (desalineación del TCR + cuenta corriente). Peor estado entre los datos disponibles; `_completa` = 1 si estaban los dos. |

## Fuentes y trucos verificados

- **FMI** por SDMX 2.1: `https://api.imf.org/external/sdmx/2.1/data/{agencia},{flujo},latest/{clave}?detail=dataonly`
  con `Accept: application/vnd.sdmx.data+csv;version=1.0.0`. `detail=nodata` devuelve los atributos de la serie: el
  WEO trae `LATEST_ACTUAL_ANNUAL_DATA` (último año real por país y serie, a veces "FY2025/26"), que separa lo
  observado de lo proyectado. Flujos: WEO, FM (balance primario estructural), FSIBSIS (sector S12CFSI: mora,
  previsiones, capital Tier 1, APR), MFS_IR (tasa de política), EER (TCR, ~92 países, sin Argentina), IIP, IMTS
  (comercio por socio), CTOT (términos de intercambio: usar `H_RW_IX` anual, los `R_*` son mensuales), NDGAIN,
  RSUI (disturbios: mensual, se suma solo con 12 meses), MPFT (índices 2007 = 100 de cada país: **no comparables
  entre países**, sin semáforo).
- **Fiscal Monitor** trae proyecciones sin marca: se corta en el último año real del WEO para el balance fiscal.
- **Banco Mundial**: WDI normal; Doing Business con `source=1`; deuda externa pública (IDS) solo con la API avanzada
  `/v2/sources/6/country/all/series/{código}/counterpart-area/WLD/time/all` (los códigos WDI viejos están archivados).
  `BN.KLT.DINV.CD` es activos − pasivos: la IED recibida es el valor con signo cambiado.
- **OCDE** (sdmx.oecd.org, `format=csvfile`): IPC sin alimentos ni energía (México no está), distribución del ingreso
  IDD (`INC_DISP_GINI`, `INC_MRKT_GINI`, `PAL_INC_DISP`, filtros `AGE=_T`, `METHODOLOGY=METH2012`, `DEFINITION=D_CUR`),
  precios de vivienda.
- **OIT** (rplumber): informalidad, subempleo, subutilización; se descarta el año en curso (estimaciones modeladas).
- **PTF**: Penn World Table 11 vía OWID (`total-factor-productivity`, columna `rtfpna`).
- **Filtro HP**: brecha de producto con HP de dos colas λ = 100 sobre log del PIB real (≥ 15 años); brecha de
  crédito/PIB con HP de una cola λ = 1.562,5 (equivalente anual del 400.000 trimestral del BIS) y 10 años previos.
  Es una aproximación: la oficial del BIS es trimestral y usa crédito total al sector privado no financiero.
- **r − g** usa la tasa efectiva (intereses / deuda del año anterior) y el crecimiento nominal en moneda local. No
  incluye el efecto de la devaluación sobre deuda en dólares, por eso da muy negativo en países de inflación alta
  (Argentina 2024: −29,5 pp).

## Vacíos (sin fuente abierta habilitada)

ECI de Harvard (atlas.hks.harvard.edu y dataverse bloqueados), expectativas 5y5y y metas de inflación por banco
central, brecha de crédito oficial del BIS (data.bis.org bloqueado), HHI de exportaciones por producto (UNCTAD),
métrica ARA del FMI, nivel de independencia del banco central (Garriga, Romelli), B-READY, SWIID, WJP Rule of Law
Index. Cada ficha de la matriz lista sus vacíos y el sustituto usado.

## Reparto con otros hilos

- Estado de derecho (`estado_derecho/`, `hecho_pais_jur_*`) es dueño de WGI reusado, V-Dem y Doing Business judicial;
  acá quedan independencia del banco central, apertura de empresas, permisos, impuestos.
- Logística (`logistica_excom/`, `hecho_pais_logi_*`) lee ND-GAIN de `hecho_pais_macro_institucional_riesgo`
  (`nd_gain_fmi_indice`, `nd_gain_vulnerabilidad`, `nd_gain_preparacion`).
