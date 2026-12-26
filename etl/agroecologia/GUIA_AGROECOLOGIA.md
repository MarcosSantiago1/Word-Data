# Agroecología, agricultura regenerativa y soberanía alimentaria (30 KPI)

Proyecto "Country Agroecological, Regenerative & Food Sovereignty Intelligence" (diciembre 2026). Primera etapa: la
matriz maestra de los 30 KPI y el marco metodológico, sin analizar ningún país todavía. No incluye indicadores
macroeconómicos ni financieros generales (PIB, inflación, deuda, déficit, tasas, tipo de cambio, balanza comercial).

## Qué hay en la carpeta

| Archivo | Qué es |
|---|---|
| `matriz_agroecologia.py` | Fuente única de la matriz: 10 dimensiones, 30 fichas (A conceptualización, B variables y métricas de iure y de facto, C interpretación, referencias y modelos productivos, D gobernanza, E evolución a 5, 10 y 20 años, F fuentes), variables, cálculos, contradicciones y marco metodológico |
| `extraer_agroecologia.py` | Baja los datos (FAOSTAT, OWID, OCDE, Eurostat, Banco Mundial, EJAtlas, Land Matrix, Global Witness, ASTI), calcula la volatilidad del rendimiento y escribe la matriz |
| `fao_agroecologia.py` | Cálculos sobre las descargas masivas de FAOSTAT (diversidad de cultivos, autoabastecimiento, pérdidas, nutrientes, plaguicidas por tipo, energía, emisiones por producto) |
| `fuentes_extra_agro.py` | Lectores de EJAtlas, Land Matrix, Global Witness y ASTI |
| `MATRIZ_MAESTRA_30_KPI.md`, `matriz_maestra_30_kpi.csv` / `.xlsx`, `variables_kpi.csv` | La matriz en texto, en tabla y en Excel (hojas Matriz_30_KPI, Variables, Rotulos) |
| `datos/pais_agro_*_anual.csv` | 7 tablas país-año (clave `iso3` + `anio`) |
| `crudos/` | Descargas comprimidas (fuera de GitHub) |

## Las 7 tablas

| Tabla | En el master | KPI | Fuente principal |
|---|---|---|---|
| `pais_agro_suelo_tierra_anual.csv` | `hecho_pais_agro_suelo` | 1-3, 28 | CNULD/FAO (ODS 15.3.1, 15.4.2, 2.4.1), FAOSTAT, OCDE (erosión, CO₂ de suelos), Eurostat (erosión, cobertura invernal) |
| `pais_agro_agrobiodiversidad_anual.csv` | `hecho_pais_agro_biodiversidad` | 4-6, 24 | FAOSTAT (superficie de 6 commodities, bovinos), ODS 2.5 y 15.6.1, OCDE (aves agrícolas, transgénicos, estiércol), Eurostat (explotaciones mixtas) |
| `pais_agro_insumos_nutrientes_anual.csv` | `hecho_pais_agro_insumos` | 7-9, 12 | FAOSTAT (fertilizantes, plaguicidas), OCDE y Eurostat (balance de N y P, fijación biológica, plaguicidas en aguas), AEMA (nitrato), estudios publicados |
| `pais_agro_agua_anual.csv` | `hecho_pais_agro_agua` | 10-11 | FAO AQUASTAT, ODS 6.4.2, 6.5.1, 6.6.1, 15.1.2, OCDE |
| `pais_agro_alimentacion_anual.csv` | `hecho_pais_agro_alimentacion` | 13-15, 27 | FAOSTAT (hojas de balance), ODS 12.3.1.b (desperdicio) y 2.c.1 |
| `pais_agro_rural_conocimiento_anual.csv` | `hecho_pais_agro_rural` | 16-18, 22-23, 29-30 | Lowder et al. (2016), FAO (ODS 2.3, 5.a.2), ODS 1.4.2, OIT, Eurostat (edad de los jefes), OCDE (PSE y GSSE), Wuepper et al. (2024) |
| `pais_agro_clima_territorio_anual.csv` | `hecho_pais_agro_clima` | 20-21, 25-28 | FAOSTAT y FAO FRA, Global Forest Watch, Singh y Persson (2026), Climate Watch, Global Carbon Budget, PNUMA-WCMC, UICN, OCDE |

La vista `v_pais_agroecologia` del master calcula 30 variables: cobertura invernal, peso de los commodities, fijación
biológica y aportes orgánicos sobre las entradas de N, autoabastecimiento y dependencia de importación de cereales,
frutas y hortalizas en g/día, relevo generacional, conocimiento agrícola por ocupado, energía y emisiones por hectárea,
captura neta de suelos agrícolas y dos marcas de contradicción (`es_exportador_cereales_con_subalimentacion`,
`es_organico_alto_y_plaguicidas_altos`).

## Reglas que conviene saber

- **De iure, de facto y mixto van separados.** Cada variable lleva `plano`, `sentido` (+1, −1, 0), `tipo` (registro,
  encuesta, medición, satelital, modelado, política, autoevaluación) y `escala` (nacional, muestra de monitoreo,
  relevamiento de explotaciones de la UE).
- **Rendimiento y toneladas tienen sentido 0**: producción bruta no es salud del suelo ni nutrición.
- **OCDE**: el balance de nutrientes, las aves agrícolas y los plaguicidas en aguas cubren unos 20-55 países; el
  apoyo a la agricultura (PSE, GSSE) cubre 54 países con la UE como bloque (sus miembros no tienen dato propio). Los
  valores en US$ vienen con multiplicador (`UNIT_MULT`), que el script aplica.
- **Balance de N y P**: OCDE primero; Eurostat (`aei_pr_gnb`) completa solo los país-año que faltan.
- **Erosión OCDE**: suma de las clases moderada, alta y severa; cada país define los cortes.
- **Series fijas**: West et al. (exceso de N y P, ~2000), Lassaletta (NUE hasta 2014), Lowder (censos 1990-2005),
  Wuepper (políticas 2022), humedales (2017), antimicrobianos (2020).
- **Las tablas `hecho_pais_agro_*` no entran a `v_pais_anual`**: SQLite admite como máximo 64 tablas por JOIN.
  Están en el panel CSV, en la base absoluta y en `v_pais_agroecologia`.

## Segunda tanda (22-12-2026, con los dominios habilitados)

- **FAOSTAT directo** (36 variables): índice de Shannon y número efectivo de cultivos sobre toda la superficie cosechada, dominancia del cultivo principal, pastizales naturales, agricultura de conservación (solo unos 30 países), herbicidas, insecticidas y fungicidas por ha, biopesticidas, balance y eficiencia de N y P para unos 193 países, lixiviación de N, N orgánico sobre las entradas, riego efectivo, autoabastecimiento de legumbres, hortalizas, frutas, raíces, carne, leche y aceites, pérdidas por grupo, energía directa en el agro, EROI de energía directa (sin energía indirecta), intensidad de emisiones de cereales, carne y leche vacuna, bosque de regeneración natural.
- **EJAtlas**: conflictos rurales (tierra y biomasa, agua, conservación) acumulados por año de inicio, con asesinatos y con criminalización. Las fichas se guardan en `crudos/ejatlas_fichas.json.gz` y solo se bajan las nuevas (la primera vez tarda unos 20 minutos).
- **Land Matrix**: superficie en transacciones de tierra concluidas (transnacionales en ha y todas como % de la tierra agrícola) y transacciones con conflicto.
- **Global Witness**: defensores asesinados o desaparecidos desde 2012, total por país (en el año 2025; no hay serie país-año pública).
- **ASTI**: gasto en investigación agrícola pública (% del valor agregado agrícola, US$ PPA), investigadores, por 100.000 productores, % mujeres y % con doctorado (91 países, hasta 2021). Se baja un Excel por país: el de todos juntos sale cortado.

## Vacíos

FiBL e IFOAM (SPG) no tienen descarga abierta; ICA (cooperativas) no habilitado. El índice ODS 12.3.1.a de pérdidas
solo existe como agregado regional. Sin base internacional: bioinsumos, circuitos cortos, compras públicas,
extensionistas, COS por país, energía indirecta del agro.

## Cómo correrlo

    python agroecologia/extraer_agroecologia.py    # desde etl/
    python paso3_dimensiones_nuevas.py
    python modelo_unificado/construir_master.py
    python base_absoluta/construir_base_absoluta.py

La rutina mensual lo hace sola (paso `agroecologia`, antes de `panel_paso3`).
