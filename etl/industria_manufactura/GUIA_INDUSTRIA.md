# Inteligencia industrial, manufacturera y productiva (30 KPI)

Proyecto "Country Industrial, Manufacturing & Productive Intelligence" (diciembre 2026). Primera etapa: la matriz maestra de los 30 KPI y el marco metodológico, sin analizar ningún país todavía. No incluye indicadores macroeconómicos ni financieros generales (PIB, inflación, deuda, déficit, tasas, tipo de cambio, balanza comercial agregada, mercados).

## Qué hay en la carpeta

| Archivo | Qué es |
|---|---|
| `matriz_industria.py` | Fuente única de la matriz: 10 dimensiones, 30 fichas (A conceptualización, B variables y métricas de iure y de facto, C interpretación, modelos industriales y límites, D gobernanza y política industrial, E evolución a 5, 10 y 20 años, F fuentes), variables, cálculos, contradicciones y marco metodológico |
| `extraer_industria.py` | Baja los datos (Banco Mundial, OCDE, Eurostat, OIT, OWID, UN Comtrade) y escribe la matriz |
| `MATRIZ_MAESTRA_30_KPI.md`, `matriz_maestra_30_kpi.csv` / `.xlsx`, `variables_kpi.csv` | La matriz en texto, en tabla y en Excel, con la cobertura real (países, años, cuartiles) de cada variable |
| `datos/pais_ind_*_anual.csv` | 7 tablas país-año (clave `iso3` + `anio`) |
| `crudos/` | Descargas comprimidas (fuera de GitHub) |

## Las 7 tablas

| Tabla | En el master | KPI | Fuente |
|---|---|---|---|
| `pais_ind_estructura_anual.csv` | `hecho_pais_ind_estructura` | 1, 2, 3, 25, 29 | BM WDI (VAM y ramas de ONUDI, exportaciones por tipo de UN Comtrade, aranceles), ODS 9.2.2, ranking OEC |
| `pais_ind_cadenas_valor_anual.csv` | `hecho_pais_ind_cadenas` | 2, 4-8 | OCDE TiVA edición 2026 (manufactura, contraparte mundo), Enterprise Surveys |
| `pais_ind_insumos_tecnologia_anual.csv` | `hecho_pais_ind_insumos` | 1, 7-9, 15, 24, 30 | UN Comtrade (bienes de capital SA 84/85/90, semiconductores 8541-8542, tierras raras 2805/2846, químicos básicos 28-29, metales especiales 81, bienes CBAM), OCDE (restricciones a la exportación, MSTI), OMPI vía BM |
| `pais_ind_capacidad_planta_anual.csv` | `hecho_pais_ind_capacidad` | 10-12, 30 | Enterprise Surveys, Eurostat (coyuntura industrial, IA y robots en empresas), IFR vía OWID |
| `pais_ind_energia_ambiente_anual.csv` | `hecho_pais_ind_ambiente` | 13-15, 22-24 | Eurostat (balances energéticos, uso circular, residuos), OWID (intensidad energética sectorial, agua industrial, CO2 de procesos y cemento, precio del carbono, ODS 6.3.1, 12.2.2, 12.5.1) |
| `pais_ind_innovacion_anual.csv` | `hecho_pais_ind_innovacion` | 16-18, 25, 26, 29 | OCDE MSTI, INNOSTAT (cooperación y apoyo público por tamaño), RDTAX; Enterprise Surveys |
| `pais_ind_tejido_capital_humano_anual.csv` | `hecho_pais_ind_tejido` | 25-27 | OCDE SDBS (natalidad, mortalidad, gacelas), Eurostat sbs_sc_ovw, OIT (empleo, horas, informalidad, ocupaciones CIUO y lesiones en la manufactura), ODS 9.3, Enterprise Surveys |

Cálculos en la vista `v_pais_industria` del master: autosuficiencia de patentes (residentes sobre el total, desde la tabla jurídica `hecho_pais_jur_digital`) y tres marcas de contradicción para revisar a mano: ensamblaje sin integración (exportaciones de tecnología media-alta ≥ 50 % con contenido nacional < 60 %), patentes sin transferencia (≥ 100 patentes por millón con cooperación universidad-empresa < 10 %) y exposición CBAM sin precio del carbono propio (bienes CBAM ≥ 5 % de las exportaciones, sin mercado de emisiones y con precio 0). Los umbrales son reglas de lectura de la matriz, no valores de referencia publicados; la ficha y el marco lo dicen.

## Reglas que conviene saber

- **De iure y de facto van separados.** Cada variable lleva `plano` (iure, facto, mixto), `sentido` (+1, −1, 0), `tipo` (registro, encuesta, cuentas, comercio, modelado, política, índice), `escala` (manufactura, industria, economía, empresas formales, comercio SA) y `ciiu` (sección o rama CIIU rev. 4, o capítulo SA).
- **Ensamblaje no es manufactura compleja.** Exportar alta tecnología con poco contenido nacional (TiVA) se lee junto con la cadena y los proveedores, nunca solo.
- **OCDE TiVA (edición 2026)** sale de la base `sti-public` (la pública da error 500), contraparte "W" (mundo), actividad C. En la tabla quedan 83 economías con dato 2000-2024.
- **INNOSTAT**: el corte por tamaño solo existe para el agregado de la encuesta (BTE_G46_H_J_K_M71T73); las unidades son PT_ENT_INN_SUB (cooperación) y PT_ENT_SUB (apoyo). Si un año de referencia sale en dos ediciones, queda la más nueva.
- **Eurostat**: la utilización de capacidad (ei_bsin_q_r2, BS-ICU-PC) es trimestral; el promedio anual solo se calcula con los 4 trimestres. El uso de IA es de todas las actividades (isoc_eb_ai).
- **UN Comtrade** usa la API pública de vista previa (tope de 500 filas por consulta): una consulta por año, grupo de hasta 2 códigos y flujo, con todos los informantes y socio "mundo". Años 2004, 2009 y 2014-2024; los años con más de 3 de antigüedad no se vuelven a bajar.
- **Enterprise Surveys** es una ola cada 3-6 años y mezcla manufactura, comercio y servicios en varios indicadores; el año es el de la ola.
- **Densidad de robots**: OWID publica instalaciones y stock IFR para pocos países; la densidad completa del IFR es paga. Las referencias citadas en la ficha (162 robots por 10.000 empleados en el promedio mundial 2023, Corea 1.012) son del informe IFR 2024, no se calculan acá.
- **Lo que ya estaba no se vuelve a bajar** (`EXISTENTES`): manufactura % PIB, alta tecnología, Theil y HHI de comercio, I+D % PIB, patentes residentes y no residentes, certificación de calidad, cortes eléctricos, CISI, renovables, emisiones totales, RAEE, lesiones laborales totales. Lo de otros hilos (`OTROS_HILOS`): graduados STEM y ETP (educativo), fertilizantes y riego (agroecológico), LPI y aduanas (logística), Estado de derecho (jurídico), electricidad y zonas industriales urbanas (urbano).

## Cómo correrlo

Desde `etl/`, después de `maestros/` y del panel:

```
python industria_manufactura/extraer_industria.py           # datos + matriz
python industria_manufactura/extraer_industria.py matriz    # solo la matriz
python paso3_dimensiones_nuevas.py                          # al panel
python modelo_unificado/construir_master.py                 # al master
python base_absoluta/construir_base_absoluta.py             # a la base absoluta
```

En la rutina mensual es el paso `industria_manufactura`, antes del paso 3. Con `ETL_REFRESCAR=1` vuelve a bajar todo; si una fuente falla, usa la copia de `crudos/` y lo avisa con `AVISO_FUENTE`. La primera corrida de Comtrade tarda unos 20 minutos.

## Vacíos sin fuente accesible desde este entorno

ONUDI INDSTAT a 2-4 dígitos (stat.unido.org), ECI del Atlas de Harvard (dataverse.harvard.edu), patentes por campo tecnológico (www.wipo.int), ISO Survey de certificaciones (www.iso.org), capacidades de medición del BIPM (www.bipm.org), intervenciones de política industrial de Global Trade Alert (globaltradealert.org), Eora y balances de la AIE: esos dominios no están habilitados. KPI 19-21 (infraestructura de calidad y trazabilidad), 24 (ecodiseño) y 28 (ordenamiento industrial) no tienen serie propia comparable: usan variables de otros pasos o quedan como relevamiento propio. Antigüedad del parque de maquinaria, parques industriales y programas de extensión no tienen base internacional.
