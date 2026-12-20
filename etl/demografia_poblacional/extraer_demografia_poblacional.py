"""
DEMOGRAFÍA Y POBLACIÓN: datos para los 30 KPI de la matriz maestra (diciembre 2026), por país y año.

La matriz (matriz_maestra_30_kpi.csv y GUIA_DEMOGRAFIA_POBLACIONAL.md) dice, para cada KPI, qué variables
usa. Lo que el proyecto YA tenía no se vuelve a bajar como columna (fecundidad total, natalidad, mortalidad
general, esperanza de vida al nacer y por sexo, supervivencia a 65, mortalidad infantil/neonatal/menores de 5,
saldo y stock migratorio, remesas, fragmentación etnocultural, población indígena). Sí se bajan algunas como
insumo de cálculos (quedan en crudos/), pero en datos/ solo salen columnas nuevas.

Tablas nuevas (clave iso3 + anio) en datos/:
  pais_demog_estructura_anual.csv           grupos de edad, dependencia, edad mediana, envejecimiento,
                                            renovación de la población activa, razón de sexos por edad,
                                            ventana demográfica, momentum (Keyfitz y variante ONU)
  pais_demog_fecundidad_familia_anual.csv   fecundidad adolescente y deseada, edad media a la maternidad,
                                            tasas bruta y neta de reproducción (aprox. y ONU), nupcialidad,
                                            uniones, hogares, anticoncepción y autonomía reproductiva
  pais_demog_mortalidad_anual.csv           mortalidad infantil y en la niñez por sexo, mortalidad adulta,
                                            esperanza de vida a 65 y 80 por sexo, sobremortalidad masculina,
                                            dispersión de la edad de muerte (rectangularización)
  pais_demog_migracion_anual.csv            emigrantes (diáspora, ONU DESA), refugiados (asilo y origen),
                                            desplazados internos, volatilidad
                                            del saldo migratorio
  pais_demog_territorio_anual.csv           urbanización (ONU y grado de urbanización armonizado), primacía,
                                            aglomeraciones, densidad, tugurios, crecimiento rural
  pais_demog_trayectorias_anual.csv         ninis, desempleo juvenil, edad de emancipación (Europa), participación
                                            laboral por edad, años de vida activa y de retiro después de los 65
  pais_demog_registro_anual.csv             registro de nacimientos y defunciones, censos y encuestas (SPI)
  pais_demog_proyecciones_anual.csv         ONU WPP 2024, 2024-2050: variante media y población en las variantes
                                            alta, baja, intervalos 80/95 %, fecundidad constante, migración cero,
                                            sin cambios y momentum
Y además (solo CSV, no va al master):
  pais_piramide_quinquenal.csv              población por sexo y grupo quinquenal (formato largo)

Fuentes: Banco Mundial (WDI, ONU WPP, UN IGME, IDMC, UNICEF, SPI), OMS (tablas de vida GHO),
ONU WPP / HMD / ONU DESA / OCDE / JRC / ACNUR vía Our World in Data, OIT (estimaciones modeladas),
ONU WPP 2024 (archivos completos de population.un.org) y Eurostat (yth_demo_030).
El Banco Mundial archivó en 2026 las series de refugiados (SM.POP.REFG, SM.POP.REFG.OR), desplazados
internos totales (VC.IDP.TOCV) y emigración terciaria (SM.EMI.TERT.ZS): las tres primeras salen de ACNUR
vía OWID; la emigración calificada queda pendiente (OCDE DIOC o ONU DESA).

Cálculos propios (fórmulas en la guía y en cada función):
  tasa bruta de reproducción  TBR = TGF × 100 / (100 + razón de sexos al nacer)
  tasa neta de reproducción   TNR ≈ TBR × l_f(edad media a la maternidad) / l_0  (tabla de vida femenina OMS)
  momentum de Keyfitz         M = b · e0 · (TNR − 1) / (TNR · ln TNR)   (si TNR = 1, M = b · e0; usa la TNR de
                              WPP y, si falta, la aproximada)
  momentum ONU                población 2100 de la variante "Momentum" de WPP / población 2023
  entropía de Keyfitz         H = e† / e0, con e† = Σ d_x · ē_x / l_0  (tabla de vida OMS, ambos sexos)
  edad de muerte p25/p50/p75  interpolación lineal de l_x; en el grupo abierto 85+, l_x exponencial con e_85
  vida activa después de 65   e65 × tasa de actividad 65+ / 100 (método de Sullivan con una sola tasa)

Cómo ejecutarlo (desde la carpeta etl/, después de maestros/):
    python demografia_poblacional/extraer_demografia_poblacional.py               # todo
    python demografia_poblacional/extraer_demografia_poblacional.py oms owid      # solo esas descargas y rearmado

Cada descarga se guarda en crudos/. Con ETL_REFRESCAR=1 (lo pone actualizar_mensual.py) se vuelve a bajar
todo; sin eso se reusa lo bajado. Si una fuente falla y hay copia, se usa la copia y se avisa (AVISO_FUENTE).
Después correr paso3_dimensiones_nuevas.py (suma estas columnas al panel) y el modelo unificado.
"""

import gzip
import io
import json
import math
import os
import sys
import time
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import requests

AQUI = Path(__file__).resolve().parent
ETL = AQUI.parent
CRUDOS = AQUI / "crudos"
DATOS = AQUI / "datos"
MAESTRO = ETL / "maestros" / "paises_maestro.csv"

REFRESCAR = os.environ.get("ETL_REFRESCAR") == "1"
ANIO_INICIO = 2000
ANIO_FIN = date.today().year
ANIO_PROYECCION_FIN = 2050
NAVEGADOR = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                           "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"}

URL_BM = "https://api.worldbank.org/v2"
URL_OMS = "https://ghoapi.azureedge.net/api"
URL_OIT = "https://rplumber.ilo.org/data/indicator/"
URL_OWID = "https://ourworldindata.org/grapher/{slug}.csv?v=1&csvType=full&useColumnShortNames=true"
URL_WPP = ("https://population.un.org/wpp/assets/Excel%20Files/1_Indicator%20(Standard)/CSV_FILES/"
           "WPP2024_Demographic_Indicators_{archivo}.csv.gz")
URL_EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/{codigo}/"

# ---------------------------------------------------------------------------
# Banco Mundial: código -> (columna, tabla). Tabla "insumo" = solo para cálculos (no sale en datos/).
# ---------------------------------------------------------------------------
INDICADORES_BM = {
    # estructura por edad y sexo
    "SP.POP.0014.TO.ZS": ("pob_0_14_pct", "estructura"),
    "SP.POP.1564.TO.ZS": ("pob_15_64_pct", "estructura"),
    "SP.POP.65UP.TO.ZS": ("pob_65_mas_pct", "estructura"),
    "SP.POP.DPND": ("dependencia_total_pct", "estructura"),
    "SP.POP.DPND.YG": ("dependencia_jovenes_pct", "estructura"),
    "SP.POP.DPND.OL": ("dependencia_mayores_pct", "estructura"),
    "SP.POP.TOTL.FE.ZS": ("poblacion_mujeres_pct", "estructura"),
    "SP.POP.TOTL.FE.IN": ("_pob_mujeres", "insumo"),
    "SP.POP.TOTL.MA.IN": ("_pob_hombres", "insumo"),
    "SP.POP.TOTL": ("_poblacion", "insumo"),
    "SP.DYN.CBRT.IN": ("_natalidad_x1000", "insumo"),
    "SP.DYN.TFRT.IN": ("_fecundidad", "insumo"),
    "SP.DYN.LE00.IN": ("_e0", "insumo"),
    "SM.POP.NETM": ("_saldo_migratorio", "insumo"),
    # fecundidad, nupcialidad y autonomía reproductiva
    "SP.ADO.TFRT": ("fecundidad_adolescente_x1000", "fecundidad"),
    "SP.DYN.WFRT": ("fecundidad_deseada_hijos_por_mujer", "fecundidad"),
    "SP.DYN.SMAM.FE": ("edad_media_primer_matrimonio_mujeres_anios", "fecundidad"),
    "SP.DYN.SMAM.MA": ("edad_media_primer_matrimonio_hombres_anios", "fecundidad"),
    "SP.M18.2024.FE.ZS": ("mujeres_unidas_antes_18_pct", "fecundidad"),
    "SP.M15.2024.FE.ZS": ("mujeres_unidas_antes_15_pct", "fecundidad"),
    "SP.DYN.CONU.ZS": ("anticoncepcion_cualquier_metodo_pct", "fecundidad"),
    "SP.DYN.CONM.ZS": ("anticoncepcion_moderna_pct", "fecundidad"),
    "SH.FPL.SATM.ZS": ("demanda_planificacion_satisfecha_pct", "fecundidad"),
    "SP.UWT.TFRT": ("necesidad_insatisfecha_anticoncepcion_pct", "fecundidad"),
    "SG.DMK.SRCR.FN.ZS": ("mujeres_deciden_salud_reproductiva_pct", "fecundidad"),
    # mortalidad por sexo
    "SP.DYN.IMRT.MA.IN": ("mortalidad_infantil_hombres_x1000", "mortalidad"),
    "SP.DYN.IMRT.FE.IN": ("mortalidad_infantil_mujeres_x1000", "mortalidad"),
    "SH.DYN.MORT.MA": ("mortalidad_menores_5_hombres_x1000", "mortalidad"),
    "SH.DYN.MORT.FE": ("mortalidad_menores_5_mujeres_x1000", "mortalidad"),
    "SP.DYN.AMRT.MA": ("mortalidad_adulta_15_60_hombres_x1000", "mortalidad"),
    "SP.DYN.AMRT.FE": ("mortalidad_adulta_15_60_mujeres_x1000", "mortalidad"),
    # migración forzada y calificada
    "SM.POP.TOTL": ("stock_inmigrantes", "migracion"),
    "VC.IDP.NWCV": ("nuevos_desplazamientos_conflicto", "migracion"),
    "VC.IDP.NWDS": ("nuevos_desplazamientos_desastres", "migracion"),
    # territorio
    "SP.URB.TOTL.IN.ZS": ("poblacion_urbana_pct", "territorio"),
    "SP.URB.GROW": ("crecimiento_urbano_pct", "territorio"),
    "SP.RUR.TOTL": ("poblacion_rural", "territorio"),
    "SP.RUR.TOTL.ZG": ("crecimiento_rural_pct", "territorio"),
    "EN.URB.LCTY.UR.ZS": ("primacia_ciudad_mayor_pct_urbana", "territorio"),
    "EN.URB.MCTY.TL.ZS": ("poblacion_aglomeraciones_1m_pct", "territorio"),
    "EN.POP.DNST": ("densidad_hab_km2", "territorio"),
    "EN.POP.SLUM.UR.ZS": ("poblacion_urbana_en_tugurios_pct", "territorio"),
    # trayectorias juveniles
    "SL.UEM.NEET.ZS": ("ninis_15_24_pct", "trayectorias"),
    "SL.UEM.NEET.MA.ZS": ("ninis_15_24_hombres_pct", "trayectorias"),
    "SL.UEM.NEET.FE.ZS": ("ninis_15_24_mujeres_pct", "trayectorias"),
    "SL.UEM.1524.ZS": ("desempleo_15_24_pct", "trayectorias"),
    # registro civil
    "SP.REG.BRTH.ZS": ("nacimientos_registrados_pct", "registro"),
    "SP.REG.BRTH.UR.ZS": ("nacimientos_registrados_urbano_pct", "registro"),
    "SP.REG.BRTH.RU.ZS": ("nacimientos_registrados_rural_pct", "registro"),
    "SP.REG.DTHS.ZS": ("defunciones_registradas_pct", "registro"),
}
GRUPOS_QUINQUENALES = ["0004", "0509", "1014", "1519", "2024", "2529", "3034", "3539", "4044", "4549",
                       "5054", "5559", "6064", "6569", "7074", "7579", "80UP"]
# Statistical Performance Indicators (fuente 83 del BM; la API no trae countryiso3code: se usa country.id)
INDICADORES_SPI = {
    "SPI.D4.1.1.POPU": "spi_censo_poblacion_disponible_0_1",
    "SPI.D4.2.3.CRVS": "spi_registro_civil_crvs_0_1",
    "SPI.D4.1.7.HLTH": "spi_encuesta_salud_demografia_0_1",
    "SPI.DIM4.1.CEN.INDEX": "spi_indice_censos_0_1",
    "SPI.INDEX.PIL4": "spi_pilar_fuentes_datos_0_100",
    "SPI.D4.3.GEO.first.admin.level": "spi_datos_geoespaciales_nivel1_0_1",
}
# OIT, estimaciones modeladas de tasa de actividad por edad (ambos sexos)
OIT_ACTIVIDAD = ("EAP_2WAP_SEX_AGE_RT_A", {
    "AGE_YTHADULT_Y15-24": "actividad_15_24_pct",
    "AGE_AGGREGATE_Y55-64": "actividad_55_64_pct",
    "AGE_AGGREGATE_YGE65": "actividad_65_mas_pct",
})
# OMS, tablas de vida abreviadas (2000-2021)
OMS_TABLAS_VIDA = {"LIFE_0000000031": "lx", "LIFE_0000000032": "dx", "LIFE_0000000035": "ex"}
SEXO_OMS = {"SEX_BTSX": "ambos", "SEX_MLE": "hombres", "SEX_FMLE": "mujeres"}
# Our World in Data: slug -> {columna corta: nuestra columna}
OWID = {
    "median-age": {"median_age__sex_all__age_all__variant_estimates": "edad_mediana_anios"},
    "period-average-age-of-mothers": {"mean_age_childbearing_hist": "edad_media_maternidad_anios"},
    "sex-ratio-by-age": {
        "sex_ratio__sex_all__age_0__variant_estimates": "razon_sexos_nacimiento",
        "sex_ratio__sex_all__age_20__variant_estimates": "razon_sexos_20",
        "sex_ratio__sex_all__age_40__variant_estimates": "razon_sexos_40",
        "sex_ratio__sex_all__age_60__variant_estimates": "razon_sexos_60",
        "sex_ratio__sex_all__age_80__variant_estimates": "razon_sexos_80",
    },
    "remaining-life-expectancy-at-different-ages-females": {
        "life_expectancy__sex_female__age_65__type_period": "esperanza_vida_65_mujeres_anios",
        "life_expectancy__sex_female__age_80__type_period": "esperanza_vida_80_mujeres_anios",
    },
    "remaining-life-expectancy-at-different-ages-males": {
        "life_expectancy__sex_male__age_65__type_period": "esperanza_vida_65_hombres_anios",
        "life_expectancy__sex_male__age_80__type_period": "esperanza_vida_80_hombres_anios",
    },
    "life-expectancy-at-different-ages": {
        "life_expectancy__sex_total__age_65": "esperanza_vida_65_anios",
        "life_expectancy__sex_total__age_80": "esperanza_vida_80_anios",
    },
    "gini-coefficient-of-lifespan-inequality-by-sex": {
        "life_expectancy_gini__sex_female": "gini_duracion_vida_mujeres",
        "life_expectancy_gini__sex_male": "gini_duracion_vida_hombres",
    },
    "modal-age-at-death-in-adults": {
        "modal_age_death__sex_females": "edad_modal_muerte_mujeres_anios",
        "modal_age_death__sex_males": "edad_modal_muerte_hombres_anios",
    },
    "share-of-women-married-or-in-a-union": {
        "percentage_married_union__agegroup_15_19__dataprocess_estimate": "mujeres_15_19_unidas_pct",
        "percentage_married_union__agegroup_25_29__dataprocess_estimate": "mujeres_25_29_unidas_pct",
        "percentage_married_union__agegroup_45_49__dataprocess_estimate": "mujeres_45_49_unidas_pct",
    },
    "marriage-rate-per-1000-inhabitants": {
        "value__gender_both__indicator_marriage_rate": "tasa_nupcialidad_x1000"},
    "share-of-births-outside-marriage": {"births_outside_marriage": "nacimientos_fuera_matrimonio_pct"},
    "share-of-households-by-type": {
        "one_person": "hogares_unipersonales_pct",
        "couple_only": "hogares_pareja_sola_pct",
        "couple_with_children": "hogares_pareja_con_hijos_pct",
        "single_parent_with_children": "hogares_monoparentales_pct",
        "extended_family": "hogares_familia_extendida_pct",
        "non_relatives": "hogares_no_familiares_pct",
    },
    "share-of-children-living-with-a-single-parent": {
        "value__indicator_living_with_a_single_parent": "ninos_con_un_solo_progenitor_pct"},
    "share-of-people-living-in-urban-and-rural-areas-degurba": {
        "value__metric_popshare__location_type_urban_total__data_type_estimates": "poblacion_urbana_degurba_pct"},
    "population-in-the-largest-city": {
        "urban_pop_share_largest_city_estimates": "primacia_ciudad_mayor_degurba_pct_urbana"},
    "population-census-world-bank": {"recent_census": "es_censo_reciente"},
    # El BM archivó SM.POP.REFG, SM.POP.REFG.OR y VC.IDP.TOCV (diciembre 2026): se toman de ACNUR vía OWID
    "refugee-population-by-country-or-territory-of-asylum": {"refugees": "refugiados_acogidos"},
    "refugee-population-by-country-or-territory-of-origin": {"refugees": "refugiados_originarios"},
    "internally-displaced-people-due-to-conflict": {"idps": "desplazados_internos_conflicto"},
    # ONU DESA International Migrant Stock 2024 (1990-2020 cada 5 años y 2024); gráfico con vistas: "?vista"
    "migrant-populations?metric=emigrants&unit=number": {"emigrants_all": "emigrantes"},
    "migrant-populations?metric=emigrants&unit=share": {
        "emigrants_share_of_total_population": "emigrantes_pct_poblacion"},
    "migrant-populations?metric=immigrants&unit=number": {"immigrants_all": "_inmigrantes_onu"},
}
# Proyecciones ONU WPP 2024, variante media (OWID publica solo la media; en el CSV la columna lleva "__projected")
OWID_PROYECCIONES = {
    "population-with-un-projections": {"population__sex_all__age_all__variant_medium__projected": "poblacion_proyectada"},
    "median-age": {"median_age__sex_all__age_all__variant_medium__projected": "edad_mediana_proyectada_anios"},
    "fertility-rate-with-projections": {
        "fertility_rate__sex_all__age_all__variant_medium__projected": "fecundidad_proyectada_hijos_por_mujer"},
    "age-dependency-ratio-projected-to-2100": {
        "dependency_ratio__sex_all__age_total__variant_medium__projected": "dependencia_total_proyectada_pct"},
    "population-young-working-elderly-with-projections": {
        "population__sex_all__age_0_14__variant_medium__projected": "poblacion_0_14_proyectada",
        "population__sex_all__age_15_64__variant_medium__projected": "poblacion_15_64_proyectada",
        "population__sex_all__age_65plus__variant_medium__projected": "poblacion_65_mas_proyectada",
    },
}
# ONU WPP 2024 (archivos completos): variantes de proyección -> sufijo de nuestra columna de población.
# "Momentum": fecundidad de reemplazo desde 2024, mortalidad constante y migración cero (el crecimiento que queda
# es solo inercia de la estructura por edad); las PI son intervalos probabilísticos (bayesianos) del 80 y 95 %.
WPP_VARIANTES = {
    "High": "alta", "Low": "baja", "Lower 80 PI": "ic80_inferior", "Upper 80 PI": "ic80_superior",
    "Lower 95 PI": "ic95_inferior", "Upper 95 PI": "ic95_superior", "Constant fertility": "fecundidad_constante",
    "Zero migration": "migracion_cero", "No change": "sin_cambios", "Momentum": "momentum",
}
WPP_ANIO_BASE = 2023  # último año estimado (no proyectado) de WPP 2024
# Eurostat (países europeos): edad de emancipación
EUROSTAT_GEO = {"EL": "GR", "UK": "GB", "XK": "XK"}  # códigos propios de Eurostat -> ISO 3166-1 alfa-2
TABLAS_OWID = {  # nuestra columna -> tabla de salida
    **{c: "estructura" for c in ("edad_mediana_anios", "razon_sexos_nacimiento", "razon_sexos_20",
                                 "razon_sexos_40", "razon_sexos_60", "razon_sexos_80")},
    **{c: "mortalidad" for s in ("remaining-life-expectancy-at-different-ages-females",
                                 "remaining-life-expectancy-at-different-ages-males",
                                 "life-expectancy-at-different-ages", "gini-coefficient-of-lifespan-inequality-by-sex",
                                 "modal-age-at-death-in-adults") for c in OWID[s].values()},
    **{c: "fecundidad" for s in ("period-average-age-of-mothers", "share-of-women-married-or-in-a-union",
                                 "marriage-rate-per-1000-inhabitants", "share-of-births-outside-marriage",
                                 "share-of-households-by-type", "share-of-children-living-with-a-single-parent")
       for c in OWID[s].values()},
    "poblacion_urbana_degurba_pct": "territorio", "primacia_ciudad_mayor_degurba_pct_urbana": "territorio",
    "es_censo_reciente": "registro",
    "refugiados_acogidos": "migracion", "refugiados_originarios": "migracion",
    "desplazados_internos_conflicto": "migracion", "emigrantes": "migracion", "emigrantes_pct_poblacion": "migracion",
}
ARCHIVOS = {
    "estructura": "pais_demog_estructura_anual.csv",
    "fecundidad": "pais_demog_fecundidad_familia_anual.csv",
    "mortalidad": "pais_demog_mortalidad_anual.csv",
    "migracion": "pais_demog_migracion_anual.csv",
    "territorio": "pais_demog_territorio_anual.csv",
    "trayectorias": "pais_demog_trayectorias_anual.csv",
    "registro": "pais_demog_registro_anual.csv",
    "proyecciones": "pais_demog_proyecciones_anual.csv",
}
# Conteos y 0/1 (enteros aunque haya vacíos)
ENTERAS = ["stock_inmigrantes", "emigrantes", "refugiados_acogidos", "refugiados_originarios", "desplazados_internos_conflicto",
           "nuevos_desplazamientos_conflicto", "nuevos_desplazamientos_desastres", "poblacion_rural",
           "es_ventana_demografica", "es_despoblamiento_rural", "es_censo_reciente", "poblacion_proyectada",
           "poblacion_0_14_proyectada", "poblacion_15_64_proyectada", "poblacion_65_mas_proyectada",
           *[f"poblacion_proyectada_{v}" for v in WPP_VARIANTES.values()]]


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def paises():
    return set(pd.read_csv(MAESTRO, usecols=["iso3"]).iso3)


def bajar(url, archivo, params=None, intentos=5, pausa=2):
    """Baja url a crudos/archivo.gz (o reusa la copia si no hay que refrescar) y devuelve los bytes.

    Las copias se guardan comprimidas: las tablas de vida de la OMS pesan ~160 MB cada una sin comprimir.
    """
    destino = CRUDOS / f"{archivo}.gz"
    if destino.exists() and not REFRESCAR:
        return gzip.decompress(destino.read_bytes())
    for intento in range(intentos):
        try:
            r = requests.get(url, params=params, headers=NAVEGADOR, timeout=(20, 120))
            r.raise_for_status()
            if archivo.endswith(".json"):
                cuerpo = json.loads(r.content)
                # el BM contesta 200 con un mensaje de error cuando archiva un indicador: no se guarda
                assert not (isinstance(cuerpo, list) and len(cuerpo) == 1 and "message" in cuerpo[0]), (archivo, cuerpo)
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(gzip.compress(r.content))
            return r.content
        except (requests.RequestException, ValueError) as error:
            if intento == intentos - 1:
                if destino.exists():
                    print(f"   AVISO_FUENTE {archivo}: falló la descarga ({error}); se usa la copia anterior")
                    return gzip.decompress(destino.read_bytes())
                raise
            time.sleep(pausa ** (intento + 1))


def guardar(tabla, clave):
    nombre = ARCHIVOS[clave]
    tabla = tabla.dropna(how="all", subset=[c for c in tabla.columns if c not in ("iso3", "anio")])
    tabla = tabla.sort_values(["iso3", "anio"]).reset_index(drop=True)
    assert not tabla.duplicated(["iso3", "anio"]).any(), nombre
    assert not any(c.startswith("_") for c in tabla.columns), nombre
    for c in ENTERAS:
        if c in tabla:
            tabla[c] = tabla[c].round().astype("Int64")
    DATOS.mkdir(parents=True, exist_ok=True)
    tabla.to_csv(DATOS / nombre, index=False)
    cols = [c for c in tabla.columns if c not in ("iso3", "anio")]
    print(f"   -> {nombre}: {len(tabla):,} filas, {tabla.iso3.nunique()} países, "
          f"{tabla.anio.min()}-{tabla.anio.max()}, {len(cols)} columnas")
    return tabla


def unir(partes):
    partes = [p for p in partes if p is not None and len(p)]
    tabla = partes[0]
    for p in partes[1:]:
        tabla = tabla.merge(p, on=["iso3", "anio"], how="outer")
    return tabla


def serie_bm(codigo, fuente=None):
    """Una serie del Banco Mundial en formato largo (iso3, anio, valor), solo países del maestro."""
    params = {"format": "json", "per_page": 20000, "date": f"{ANIO_INICIO}:{ANIO_FIN}"}
    if fuente:
        params["source"] = fuente
    datos = json.loads(bajar(f"{URL_BM}/country/all/indicator/{codigo}", f"bm/{codigo}.json", params=params))
    assert len(datos) > 1 and datos[1], (codigo, datos[0])
    assert datos[0]["pages"] == 1, codigo
    validos = paises()
    filas = [((d["countryiso3code"] or d["country"]["id"]), int(d["date"]), d["value"])
             for d in datos[1] if d["value"] is not None]
    d = pd.DataFrame(filas, columns=["iso3", "anio", "valor"])
    return d[d.iso3.isin(validos)].drop_duplicates(["iso3", "anio"])


# ---------------------------------------------------------------------------
# 1. Banco Mundial
# ---------------------------------------------------------------------------
def banco_mundial():
    """Devuelve {tabla: DataFrame ancho}; la tabla "insumo" trae las series que solo sirven para calcular."""
    largo = []
    for codigo, (columna, tema) in INDICADORES_BM.items():
        d = serie_bm(codigo).assign(variable=columna, tema=tema)
        largo.append(d)
        print(f"   {codigo:<22} {columna}: {d.iso3.nunique()} países")
    for g in GRUPOS_QUINQUENALES:
        for s, sexo in (("FE", "mujeres"), ("MA", "hombres")):
            d = serie_bm(f"SP.POP.{g}.{s}.5Y").assign(variable=f"_pct_{sexo}_{g}", tema="piramide")
            largo.append(d)
    print(f"   SP.POP.<grupo>.<sexo>.5Y  {len(GRUPOS_QUINQUENALES) * 2} series de la pirámide")
    largo = pd.concat(largo)
    tablas = {}
    for tema, grupo in largo.groupby("tema"):
        ancho = grupo.pivot_table(index=["iso3", "anio"], columns="variable", values="valor").reset_index()
        ancho.columns.name = None
        tablas[tema] = ancho
    return tablas


def spi():
    partes = []
    for codigo, columna in INDICADORES_SPI.items():
        d = serie_bm(codigo, fuente=83).rename(columns={"valor": columna})
        partes.append(d)
        print(f"   {codigo:<30} {columna}: {d.iso3.nunique()} países")
    return unir(partes)


# ---------------------------------------------------------------------------
# 2. OMS: tablas de vida abreviadas
# ---------------------------------------------------------------------------
def tablas_vida_oms():
    """Tabla larga iso3, anio, sexo, edad (inicio del grupo), lx, dx, ex."""
    validos, partes = paises(), []
    for codigo, nombre in OMS_TABLAS_VIDA.items():
        filas = json.loads(bajar(f"{URL_OMS}/{codigo}", f"oms_{codigo}.json"))["value"]
        d = pd.DataFrame(filas)
        d = d[(d.SpatialDimType == "COUNTRY") & d.SpatialDim.isin(validos)]
        edad = d.Dim2.str.extract(r"AGEGROUP_YEARS(\d+)")[0].astype(int)
        d = pd.DataFrame({"iso3": d.SpatialDim, "anio": d.TimeDim.astype(int), "sexo": d.Dim1.map(SEXO_OMS),
                          "edad": edad, nombre: d.NumericValue})
        partes.append(d.dropna().drop_duplicates(["iso3", "anio", "sexo", "edad"]))
        print(f"   {codigo:<20} {nombre}: {d.iso3.nunique()} países, {d.anio.min()}-{d.anio.max()}")
    tv = partes[0]
    for p in partes[1:]:
        tv = tv.merge(p, on=["iso3", "anio", "sexo", "edad"], how="outer")
    return tv.sort_values(["iso3", "anio", "sexo", "edad"]).reset_index(drop=True)


def edad_con_supervivientes(edades, lx, e_abierto, objetivo):
    """Edad a la que l_x cae a `objetivo` (lineal entre grupos; exponencial con e_85 en el grupo abierto)."""
    for i in range(len(edades) - 1):
        if lx[i] >= objetivo >= lx[i + 1]:
            if lx[i] == lx[i + 1]:
                return float(edades[i])
            return edades[i] + (edades[i + 1] - edades[i]) * (lx[i] - objetivo) / (lx[i] - lx[i + 1])
    if objetivo < lx[-1] and e_abierto and e_abierto > 0:
        return edades[-1] + e_abierto * math.log(lx[-1] / objetivo)
    return np.nan


def indicadores_tabla_vida(tv):
    """Por país-año-sexo: entropía de Keyfitz, cuartiles de edad de muerte, l_x (para la TNR)."""
    filas = []
    for (iso3, anio, sexo), g in tv.groupby(["iso3", "anio", "sexo"]):
        g = g.dropna(subset=["lx", "dx", "ex"]).sort_values("edad")
        if len(g) < 15 or g.edad.iloc[0] != 0:
            continue
        edades, lx, dx, ex = g.edad.to_numpy(), g.lx.to_numpy(), g.dx.to_numpy(), g.ex.to_numpy()
        l0, e0 = lx[0], ex[0]
        # e† (años de vida perdidos por muerte, promedio): cada muerte del intervalo pierde ~ la media de e_x
        # entre el inicio y el final del intervalo; en el grupo abierto, e_85
        e_media = np.append((ex[:-1] + ex[1:]) / 2, ex[-1])
        e_daga = float((dx * e_media).sum() / l0)
        p25 = edad_con_supervivientes(edades, lx, ex[-1], 0.75 * l0)
        p50 = edad_con_supervivientes(edades, lx, ex[-1], 0.50 * l0)
        p75 = edad_con_supervivientes(edades, lx, ex[-1], 0.25 * l0)
        filas.append({"iso3": iso3, "anio": anio, "sexo": sexo, "e0_oms": e0, "e_daga": e_daga,
                      "entropia": e_daga / e0, "p25": p25, "p50": p50, "p75": p75})
    return pd.DataFrame(filas)


def supervivencia_femenina_a(tv, edad_por_pais_anio):
    """l_f(edad)/l_0 interpolada; si el año no tiene tabla de vida, usa la del último año previo (hasta 3)."""
    fem = tv[tv.sexo == "mujeres"].dropna(subset=["lx"])
    curvas = {k: (g.edad.to_numpy(), g.lx.to_numpy() / g.lx.iloc[0])
              for k, g in fem.sort_values("edad").groupby(["iso3", "anio"]) if g.edad.iloc[0] == 0}
    salida = []
    for (iso3, anio), edad in edad_por_pais_anio.items():
        curva = next((curvas[(iso3, a)] for a in range(anio, anio - 4, -1) if (iso3, a) in curvas), None)
        salida.append(np.interp(edad, *curva) if curva is not None and pd.notna(edad) else np.nan)
    return pd.Series(salida, index=pd.MultiIndex.from_tuples(edad_por_pais_anio.keys(), names=["iso3", "anio"]))


# ---------------------------------------------------------------------------
# 3. Our World in Data (ONU WPP, HMD, ONU DESA, OCDE, JRC)
# ---------------------------------------------------------------------------
def owid(catalogo, anio_min, anio_max):
    validos, partes = paises(), []
    for slug, columnas in catalogo.items():
        base, _, vista = slug.partition("?")  # gráficos con varias vistas: la vista va como parámetros extra
        url = URL_OWID.format(slug=base) + (f"&{vista}" if vista else "")
        nombre = base + ("__" + vista.replace("&", "_").replace("=", "-") if vista else "")
        d = pd.read_csv(io.BytesIO(bajar(url, f"owid/{nombre}.csv")))
        faltan = set(columnas) - set(d.columns)
        assert not faltan, (slug, faltan)
        d = d[d.code.isin(validos) & d.year.between(anio_min, anio_max)]
        d = d.rename(columns={"code": "iso3", "year": "anio"} | columnas)[["iso3", "anio", *columnas.values()]]
        for c in columnas.values():  # OWID publica algunas marcas como texto ("Yes"/"No")
            if d[c].dtype == object or str(d[c].dtype).startswith("str"):
                d[c] = d[c].map({"Yes": 1, "No": 0}) if set(d[c].dropna()) <= {"Yes", "No"} else pd.to_numeric(d[c])
        partes.append(d.dropna(how="all", subset=list(columnas.values())))
        print(f"   {slug:<58} {d.iso3.nunique()} países")
    return unir(partes)


# ---------------------------------------------------------------------------
# 4. OIT: tasa de actividad por edad (estimaciones modeladas)
# ---------------------------------------------------------------------------
def oit():
    codigo, edades = OIT_ACTIVIDAD
    d = pd.read_csv(io.BytesIO(bajar(URL_OIT, f"oit_{codigo}.csv",
                                     params={"id": codigo, "type": "code", "format": ".csv"})), low_memory=False)
    d["iso3"] = d.ref_area.replace({"KOS": "XKX"})
    # años hasta el anterior al actual: los más nuevos de la serie modelada son proyecciones de la OIT
    d = d[d.iso3.isin(paises()) & (d.sex == "SEX_T") & d.classif1.isin(edades) & d.time.between(ANIO_INICIO, ANIO_FIN - 1)]
    ancho = d.pivot_table(index=["iso3", "time"], columns="classif1", values="obs_value").reset_index()
    ancho.columns.name = None
    ancho = ancho.rename(columns={"time": "anio"} | edades)
    print(f"   {codigo:<22} tasa de actividad por edad: {ancho.iso3.nunique()} países")
    return ancho


# ---------------------------------------------------------------------------
# 5. ONU WPP 2024: tasa neta de reproducción oficial, variantes de proyección y momentum
# ---------------------------------------------------------------------------
def bajar_wpp(archivo, columnas, variantes=None):
    """Baja un archivo de indicadores de WPP 2024 (16-75 MB) y guarda en crudos/ solo lo que se usa."""
    destino = CRUDOS / f"wpp_{archivo.lower()}.csv.gz"
    if destino.exists() and not REFRESCAR:
        return pd.read_csv(destino)
    try:
        cuerpo = bajar(URL_WPP.format(archivo=archivo), f"_temporal_wpp_{archivo}.csv")
        d = pd.read_csv(io.BytesIO(gzip.decompress(cuerpo)), usecols=columnas, low_memory=False)
    except (requests.RequestException, ValueError, OSError) as error:
        if destino.exists():
            print(f"   AVISO_FUENTE WPP {archivo}: falló la descarga ({error}); se usa la copia anterior")
            return pd.read_csv(destino)
        raise
    finally:
        (CRUDOS / f"_temporal_wpp_{archivo}.csv.gz").unlink(missing_ok=True)
    anios = d.Time.between(ANIO_INICIO, ANIO_PROYECCION_FIN)
    if variantes:  # la variante "Momentum" se guarda hasta 2100: el momentum se mide cuando la población se estabiliza
        anios |= d.Variant.eq("Momentum") & d.Time.eq(2100)
        d = d[d.Variant.isin(variantes)]
        anios = anios[d.index]
    d = d[d.ISO3_code.isin(paises()) & anios]
    d.to_csv(destino, index=False, compression="gzip")
    return d


def wpp():
    """Devuelve (medio, variantes) con iso3 y anio; población en personas (WPP publica miles)."""
    medio = bajar_wpp("Medium", ["ISO3_code", "Time", "TPopulation1July", "NRR"])
    variantes = bajar_wpp("OtherVariants", ["ISO3_code", "Variant", "Time", "TPopulation1July", "TFR"],
                          list(WPP_VARIANTES))
    for d in (medio, variantes):
        d.rename(columns={"ISO3_code": "iso3", "Time": "anio"}, inplace=True)
        d["poblacion"] = pd.to_numeric(d.pop("TPopulation1July"), errors="coerce") * 1000
    print(f"   WPP 2024: variante media {medio.iso3.nunique()} países, "
          f"{variantes.Variant.nunique()} variantes de proyección")
    return medio, variantes


def momentum_onu(medio, variantes):
    """Momentum poblacional (Keyfitz): población de la variante "Momentum" en 2100 / población de 2023.

    La variante lleva la fecundidad al reemplazo en 2024, deja la mortalidad constante y la migración en cero:
    en 2100 la población ya es casi estacionaria, y el cociente mide cuánto crecería (o caería) solo por su
    estructura por edad. Un solo valor por país, en la fila del año base (2023).
    """
    base = medio[medio.anio == WPP_ANIO_BASE].set_index("iso3").poblacion
    final = variantes[(variantes.Variant == "Momentum") & (variantes.anio == 2100)].set_index("iso3").poblacion
    r = (final / base).dropna().rename("momentum_onu").reset_index()
    r["anio"] = WPP_ANIO_BASE
    return r


# ---------------------------------------------------------------------------
# 6. Eurostat: edad de emancipación (solo Europa)
# (Eurostat no publica la edad del padre: demo_fagec es por edad de la madre; la paternidad queda pendiente)
# ---------------------------------------------------------------------------
def eurostat(codigo, desde=ANIO_INICIO):
    d = pd.read_csv(io.BytesIO(bajar(URL_EUROSTAT.format(codigo=codigo), f"eurostat_{codigo}.csv",
                                     params={"format": "SDMX-CSV", "compressed": "false",
                                             "startPeriod": str(desde)})))
    iso2 = pd.read_csv(MAESTRO, usecols=["iso3", "iso2"], keep_default_na=False).set_index("iso2").iso3
    d["iso3"] = d.geo.replace(EUROSTAT_GEO).map(iso2)  # agregados (EU27_2020, EA20...) quedan sin iso3
    d = d[d.iso3.notna() & d.OBS_VALUE.notna()].rename(columns={"TIME_PERIOD": "anio"})
    d["anio"] = d.anio.astype(int)
    return d


def emancipacion():
    d = eurostat("yth_demo_030")
    d = d[d.unit == "AVG"]
    ancho = d.pivot_table(index=["iso3", "anio"], columns="sex", values="OBS_VALUE").reset_index()
    ancho = ancho.rename(columns={"T": "edad_emancipacion_anios", "M": "edad_emancipacion_hombres_anios",
                                  "F": "edad_emancipacion_mujeres_anios"})
    ancho.columns.name = None
    print(f"   yth_demo_030 edad de emancipación: {ancho.iso3.nunique()} países")
    return ancho


# ---------------------------------------------------------------------------
# 7. Armado de las tablas
# ---------------------------------------------------------------------------
def piramide(bm):
    """Población por sexo y grupo quinquenal (personas) en formato largo + agregados para la estructura."""
    p = bm["piramide"].merge(bm["insumo"][["iso3", "anio", "_pob_mujeres", "_pob_hombres"]], on=["iso3", "anio"])
    filas = []
    for g in GRUPOS_QUINQUENALES:
        etiqueta = "80+" if g == "80UP" else f"{int(g[:2])}-{int(g[2:])}"
        for sexo, total in (("mujeres", "_pob_mujeres"), ("hombres", "_pob_hombres")):
            filas.append(pd.DataFrame({"iso3": p.iso3, "anio": p.anio, "sexo": sexo, "grupo_edad": etiqueta,
                                       "poblacion": (p[f"_pct_{sexo}_{g}"] / 100 * p[total]).round()}))
    largo = pd.concat(filas).dropna()
    largo["poblacion"] = largo.poblacion.astype("Int64")
    largo = largo.sort_values(["iso3", "anio", "sexo", "grupo_edad"])
    DATOS.mkdir(parents=True, exist_ok=True)
    largo.to_csv(DATOS / "pais_piramide_quinquenal.csv", index=False)
    print(f"   -> pais_piramide_quinquenal.csv: {len(largo):,} filas, {largo.iso3.nunique()} países")

    def suma(sexos, grupos):
        cols = [f"_pct_{s}_{g}" for s in sexos for g in grupos]
        tot = {"mujeres": "_pob_mujeres", "hombres": "_pob_hombres"}
        return sum(p[c] / 100 * p[tot[c.split("_")[2]]] for c in cols)

    ambos = ("mujeres", "hombres")
    agregados = pd.DataFrame({"iso3": p.iso3, "anio": p.anio})
    total = p._pob_mujeres + p._pob_hombres
    agregados["pob_80_mas_pct"] = 100 * suma(ambos, ["80UP"]) / total
    agregados["indice_renovacion_activa"] = 100 * suma(ambos, ["2024", "2529"]) / suma(ambos, ["5559", "6064"])
    agregados["razon_masculinidad_total"] = 100 * p._pob_hombres / p._pob_mujeres
    for nombre, grupos in (("0_14", ["0004", "0509", "1014"]),
                           ("15_49", ["1519", "2024", "2529", "3034", "3539", "4044", "4549"]),
                           ("65_mas", ["6569", "7074", "7579", "80UP"])):
        agregados[f"razon_masculinidad_{nombre}"] = 100 * suma(["hombres"], grupos) / suma(["mujeres"], grupos)
    return agregados


def tabla_estructura(bm, agregados, ow, reproduccion, momentum):
    e = unir([bm["estructura"], agregados, ow[["iso3", "anio"] + [c for c, t in TABLAS_OWID.items()
                                                                     if t == "estructura" and c in ow]],
              reproduccion[["iso3", "anio", "momentum_keyfitz"]], momentum])
    e["indice_envejecimiento"] = 100 * e.pob_65_mas_pct / e.pob_0_14_pct
    e["razon_soporte_potencial"] = e.pob_15_64_pct / e.pob_65_mas_pct
    # Ventana demográfica (definición de ONU DESA): menores de 15 < 30 % y 65+ < 15 %
    e["es_ventana_demografica"] = ((e.pob_0_14_pct < 30) & (e.pob_65_mas_pct < 15)).astype("Int64").where(
        e.pob_0_14_pct.notna() & e.pob_65_mas_pct.notna())
    # Primer dividendo (aproximación): cambio anual (%) de la proporción en edad de trabajar
    e = e.sort_values(["iso3", "anio"])
    e["cambio_proporcion_edad_activa_pct"] = 100 * e.groupby("iso3").pob_15_64_pct.pct_change(fill_method=None)
    orden = ["pob_0_14_pct", "pob_15_64_pct", "pob_65_mas_pct", "pob_80_mas_pct", "edad_mediana_anios",
             "indice_envejecimiento", "dependencia_total_pct", "dependencia_jovenes_pct", "dependencia_mayores_pct",
             "razon_soporte_potencial", "es_ventana_demografica", "cambio_proporcion_edad_activa_pct",
             "momentum_keyfitz", "momentum_onu", "indice_renovacion_activa", "poblacion_mujeres_pct", "razon_masculinidad_total",
             "razon_masculinidad_0_14", "razon_masculinidad_15_49", "razon_masculinidad_65_mas",
             "razon_sexos_nacimiento", "razon_sexos_20", "razon_sexos_40", "razon_sexos_60", "razon_sexos_80"]
    return e[["iso3", "anio"] + [c for c in orden if c in e]]


def reproduccion_y_momentum(bm, ow, tv, medio):
    """Tasas bruta y neta de reproducción (la neta aproximada y la oficial de WPP) y momentum de Keyfitz.

    El momentum usa la TNR de WPP (suma por edad de f_x·L_x) y, si falta, la aproximada.
    """
    r = bm["insumo"][["iso3", "anio", "_fecundidad", "_natalidad_x1000", "_e0"]].merge(
        ow[["iso3", "anio", "razon_sexos_nacimiento", "edad_media_maternidad_anios"]], on=["iso3", "anio"], how="left")
    r["tasa_bruta_reproduccion"] = r._fecundidad * 100 / (100 + r.razon_sexos_nacimiento)
    edades = dict(zip(zip(r.iso3, r.anio), r.edad_media_maternidad_anios))
    lmac = supervivencia_femenina_a(tv, edades)
    r["supervivencia_mujeres_a_edad_maternidad"] = r.set_index(["iso3", "anio"]).index.map(lmac)
    r["tasa_neta_reproduccion"] = r.tasa_bruta_reproduccion * r.supervivencia_mujeres_a_edad_maternidad
    onu = medio[medio.anio <= WPP_ANIO_BASE][["iso3", "anio", "NRR"]].rename(columns={"NRR": "tasa_neta_reproduccion_onu"})
    r = r.merge(onu, on=["iso3", "anio"], how="left")
    b, e0, tnr = r._natalidad_x1000 / 1000, r._e0, r.tasa_neta_reproduccion_onu.fillna(r.tasa_neta_reproduccion)
    factor = np.where((tnr - 1).abs() < 1e-6, 1.0, (tnr - 1) / (tnr * np.log(tnr)))
    r["momentum_keyfitz"] = b * e0 * factor
    return r[["iso3", "anio", "tasa_bruta_reproduccion", "tasa_neta_reproduccion", "tasa_neta_reproduccion_onu",
              "momentum_keyfitz"]]


def tabla_fecundidad(bm, ow, reproduccion):
    f = unir([bm["fecundidad"], reproduccion[["iso3", "anio", "tasa_bruta_reproduccion", "tasa_neta_reproduccion",
                                                      "tasa_neta_reproduccion_onu"]],
              ow[["iso3", "anio"] + [c for c, t in TABLAS_OWID.items() if t == "fecundidad" and c in ow]]])
    f = f.merge(bm["insumo"][["iso3", "anio", "_fecundidad"]], on=["iso3", "anio"], how="left")
    # Brecha entre fecundidad observada y deseada (encuestas DHS): >0 = más hijos que los deseados
    f["brecha_fecundidad_observada_menos_deseada"] = f._fecundidad - f.fecundidad_deseada_hijos_por_mujer
    orden = ["edad_media_maternidad_anios", "fecundidad_adolescente_x1000", "tasa_bruta_reproduccion",
             "tasa_neta_reproduccion", "tasa_neta_reproduccion_onu", "fecundidad_deseada_hijos_por_mujer",
             "brecha_fecundidad_observada_menos_deseada", "edad_media_primer_matrimonio_mujeres_anios",
             "edad_media_primer_matrimonio_hombres_anios", "mujeres_15_19_unidas_pct", "mujeres_25_29_unidas_pct",
             "mujeres_45_49_unidas_pct", "mujeres_unidas_antes_18_pct", "mujeres_unidas_antes_15_pct",
             "tasa_nupcialidad_x1000", "nacimientos_fuera_matrimonio_pct", "hogares_unipersonales_pct",
             "hogares_pareja_sola_pct", "hogares_pareja_con_hijos_pct", "hogares_monoparentales_pct",
             "hogares_familia_extendida_pct", "hogares_no_familiares_pct", "ninos_con_un_solo_progenitor_pct",
             "anticoncepcion_cualquier_metodo_pct", "anticoncepcion_moderna_pct",
             "demanda_planificacion_satisfecha_pct", "necesidad_insatisfecha_anticoncepcion_pct",
             "mujeres_deciden_salud_reproductiva_pct"]
    return f[["iso3", "anio"] + [c for c in orden if c in f]]


def tabla_mortalidad(bm, ow, indicadores_tv):
    m = unir([bm["mortalidad"], ow[["iso3", "anio"] + [c for c, t in TABLAS_OWID.items() if t == "mortalidad" and c in ow]]])
    # OWID publica "life expectancy at 65/80" como edad media a la muerte de quien llegó a esa edad (p. ej. 87 en
    # Japón): los años que quedan por vivir (e65, e80 de la tabla de vida) son ese valor menos 65 u 80
    for edad in (65, 80):
        for c in [c for c in m.columns if c.startswith(f"esperanza_vida_{edad}")]:
            m[c] = m[c] - edad
    ancho = indicadores_tv.pivot_table(index=["iso3", "anio"], columns="sexo",
                                       values=["entropia", "e_daga", "p25", "p50", "p75"]).reset_index()
    ancho.columns = ["_".join(c).strip("_") for c in ancho.columns]
    tv = pd.DataFrame({"iso3": ancho.iso3, "anio": ancho.anio,
                       "entropia_keyfitz": ancho.entropia_ambos, "dispersion_edad_muerte_anios": ancho.e_daga_ambos,
                       "edad_mediana_muerte_anios": ancho.p50_ambos,
                       "rango_intercuartil_edad_muerte_anios": ancho.p75_ambos - ancho.p25_ambos,
                       "entropia_keyfitz_hombres": ancho.entropia_hombres,
                       "entropia_keyfitz_mujeres": ancho.entropia_mujeres})
    m = unir([m, tv])
    m["razon_sobremortalidad_masculina_15_60"] = (m.mortalidad_adulta_15_60_hombres_x1000
                                                  / m.mortalidad_adulta_15_60_mujeres_x1000)
    m["razon_sobremortalidad_masculina_menores_5"] = (m.mortalidad_menores_5_hombres_x1000
                                                      / m.mortalidad_menores_5_mujeres_x1000)
    m["brecha_esperanza_vida_65_mujeres_menos_hombres_anios"] = (m.esperanza_vida_65_mujeres_anios
                                                                 - m.esperanza_vida_65_hombres_anios)
    orden = ["mortalidad_infantil_hombres_x1000", "mortalidad_infantil_mujeres_x1000",
             "mortalidad_menores_5_hombres_x1000", "mortalidad_menores_5_mujeres_x1000",
             "razon_sobremortalidad_masculina_menores_5", "mortalidad_adulta_15_60_hombres_x1000",
             "mortalidad_adulta_15_60_mujeres_x1000", "razon_sobremortalidad_masculina_15_60",
             "esperanza_vida_65_anios", "esperanza_vida_65_hombres_anios", "esperanza_vida_65_mujeres_anios",
             "brecha_esperanza_vida_65_mujeres_menos_hombres_anios", "esperanza_vida_80_anios",
             "esperanza_vida_80_hombres_anios", "esperanza_vida_80_mujeres_anios", "edad_mediana_muerte_anios",
             "rango_intercuartil_edad_muerte_anios", "dispersion_edad_muerte_anios", "entropia_keyfitz",
             "entropia_keyfitz_hombres", "entropia_keyfitz_mujeres", "gini_duracion_vida_hombres",
             "gini_duracion_vida_mujeres", "edad_modal_muerte_hombres_anios", "edad_modal_muerte_mujeres_anios"]
    return m[["iso3", "anio"] + [c for c in orden if c in m]]


def tabla_migracion(bm, ow):
    g = unir([bm["migracion"], ow[["iso3", "anio", "_inmigrantes_onu"]
                                  + [c for c, t in TABLAS_OWID.items() if t == "migracion" and c in ow]]])
    # Diáspora frente a inmigración (misma fuente y año, ONU DESA): >1 = país de emigración neta acumulada
    g["razon_emigrantes_inmigrantes"] = g.emigrantes / g._inmigrantes_onu.where(g._inmigrantes_onu > 0)
    g = g.merge(bm["insumo"][["iso3", "anio", "_poblacion", "_saldo_migratorio"]],
                              on=["iso3", "anio"], how="left")
    for c in ("refugiados_acogidos", "refugiados_originarios", "desplazados_internos_conflicto"):
        g[f"{c}_x1000"] = 1000 * g[c] / g._poblacion
    # Volatilidad: desvío estándar de la tasa de migración neta (por 1.000) en los últimos 10 años (mín. 5)
    tasa = (bm["insumo"].assign(t=lambda d: 1000 * d._saldo_migratorio / d._poblacion)
            .sort_values(["iso3", "anio"])[["iso3", "anio", "t"]])
    tasa["volatilidad_migratoria_10a"] = tasa.groupby("iso3").t.transform(lambda s: s.rolling(10, min_periods=5).std())
    g = g.merge(tasa[["iso3", "anio", "volatilidad_migratoria_10a"]], on=["iso3", "anio"], how="left")
    orden = ["stock_inmigrantes", "emigrantes", "emigrantes_pct_poblacion", "razon_emigrantes_inmigrantes",
             "refugiados_acogidos", "refugiados_acogidos_x1000", "refugiados_originarios",
             "refugiados_originarios_x1000", "desplazados_internos_conflicto", "desplazados_internos_conflicto_x1000",
             "nuevos_desplazamientos_conflicto", "nuevos_desplazamientos_desastres", "volatilidad_migratoria_10a"]
    return g[["iso3", "anio"] + [c for c in orden if c in g]]


def tabla_territorio(bm, ow):
    t = unir([bm["territorio"], ow[["iso3", "anio"] + [c for c, v in TABLAS_OWID.items() if v == "territorio" and c in ow]]])
    t["es_despoblamiento_rural"] = (t.crecimiento_rural_pct < 0).astype("Int64").where(t.crecimiento_rural_pct.notna())
    t = t.sort_values(["iso3", "anio"])
    # cambio de la población rural en 10 años (%): vaciamiento sostenido y no de un año
    t["cambio_poblacion_rural_10a_pct"] = 100 * t.groupby("iso3").poblacion_rural.pct_change(10, fill_method=None)
    orden = ["poblacion_urbana_pct", "poblacion_urbana_degurba_pct", "crecimiento_urbano_pct",
             "primacia_ciudad_mayor_pct_urbana", "primacia_ciudad_mayor_degurba_pct_urbana",
             "poblacion_aglomeraciones_1m_pct", "densidad_hab_km2", "poblacion_urbana_en_tugurios_pct",
             "poblacion_rural", "crecimiento_rural_pct", "cambio_poblacion_rural_10a_pct", "es_despoblamiento_rural"]
    return t[["iso3", "anio"] + [c for c in orden if c in t]]


def tabla_trayectorias(bm, actividad, mortalidad, emancipa):
    t = unir([bm["trayectorias"], actividad, emancipa])
    t = t.merge(mortalidad[["iso3", "anio", "esperanza_vida_65_anios"]], on=["iso3", "anio"], how="left")
    t["anios_vida_activa_despues_65"] = t.esperanza_vida_65_anios * t.actividad_65_mas_pct / 100
    t["anios_retiro_esperados_despues_65"] = t.esperanza_vida_65_anios - t.anios_vida_activa_despues_65
    orden = ["ninis_15_24_pct", "ninis_15_24_hombres_pct", "ninis_15_24_mujeres_pct", "desempleo_15_24_pct",
             "edad_emancipacion_anios", "edad_emancipacion_hombres_anios", "edad_emancipacion_mujeres_anios",
             "actividad_15_24_pct", "actividad_55_64_pct", "actividad_65_mas_pct", "anios_vida_activa_despues_65",
             "anios_retiro_esperados_despues_65"]
    return t[["iso3", "anio"] + [c for c in orden if c in t]]


def tabla_registro(bm, spi_tabla, ow):
    r = unir([bm["registro"], spi_tabla, ow[["iso3", "anio", "es_censo_reciente"]]])
    r["brecha_registro_nacimientos_urbano_rural_pp"] = (r.nacimientos_registrados_urbano_pct
                                                       - r.nacimientos_registrados_rural_pct)
    orden = ["nacimientos_registrados_pct", "nacimientos_registrados_urbano_pct", "nacimientos_registrados_rural_pct",
             "brecha_registro_nacimientos_urbano_rural_pp", "defunciones_registradas_pct", "es_censo_reciente",
             *INDICADORES_SPI.values()]
    return r[["iso3", "anio"] + [c for c in orden if c in r]]


def tabla_proyecciones(medio, variantes):
    p = owid(OWID_PROYECCIONES, ANIO_FIN - 2, ANIO_PROYECCION_FIN)
    p = p[p.anio > WPP_ANIO_BASE]
    v = variantes[variantes.anio.between(WPP_ANIO_BASE + 1, ANIO_PROYECCION_FIN)]
    pob = v.pivot_table(index=["iso3", "anio"], columns="Variant", values="poblacion").reset_index()
    pob = pob.rename(columns={k: f"poblacion_proyectada_{s}" for k, s in WPP_VARIANTES.items()})
    tgf = v[v.Variant.isin(["High", "Low"])].pivot_table(index=["iso3", "anio"], columns="Variant", values="TFR")
    tgf = tgf.rename(columns={"High": "fecundidad_proyectada_alta", "Low": "fecundidad_proyectada_baja"}).reset_index()
    tnr = medio[medio.anio > WPP_ANIO_BASE][["iso3", "anio", "NRR"]].rename(
        columns={"NRR": "tasa_neta_reproduccion_proyectada"})
    p = unir([p, pob, tgf, tnr])
    p.columns.name = None
    p["dependencia_mayores_proyectada_pct"] = 100 * p.poblacion_65_mas_proyectada / p.poblacion_15_64_proyectada
    p["pob_65_mas_proyectada_pct"] = 100 * p.poblacion_65_mas_proyectada / p.poblacion_proyectada
    # amplitud del intervalo probabilístico del 80 % como % de la variante media: incertidumbre de la proyección
    p["incertidumbre_ic80_pct"] = (100 * (p.poblacion_proyectada_ic80_superior - p.poblacion_proyectada_ic80_inferior)
                                   / p.poblacion_proyectada)
    orden = ["poblacion_proyectada", *[f"poblacion_proyectada_{s}" for s in WPP_VARIANTES.values()],
             "incertidumbre_ic80_pct", "fecundidad_proyectada_hijos_por_mujer", "fecundidad_proyectada_alta",
             "fecundidad_proyectada_baja", "tasa_neta_reproduccion_proyectada", "edad_mediana_proyectada_anios",
             "dependencia_total_proyectada_pct", "poblacion_0_14_proyectada", "poblacion_15_64_proyectada",
             "poblacion_65_mas_proyectada", "dependencia_mayores_proyectada_pct", "pob_65_mas_proyectada_pct"]
    assert set(orden) == set(p.columns) - {"iso3", "anio"}, set(p.columns) ^ set(orden)
    return p[["iso3", "anio"] + orden]


def main():
    pedidos = set(sys.argv[1:])
    print("Banco Mundial (WDI)...")
    bm = banco_mundial()
    print("Banco Mundial (SPI)...")
    spi_tabla = spi()
    print("OMS (tablas de vida)...")
    tv = tablas_vida_oms()
    ind_tv = indicadores_tabla_vida(tv)
    print("Our World in Data...")
    ow = owid(OWID, ANIO_INICIO, ANIO_FIN)
    print("OIT...")
    actividad = oit()
    print("ONU WPP 2024 (archivos completos)...")
    medio, variantes = wpp()
    print("Eurostat...")
    emancipa = emancipacion()
    if pedidos:
        print(f"(pasos pedidos: {', '.join(sorted(pedidos))}; igual se rearman todas las tablas con lo bajado)")

    print("Armando tablas...")
    agregados = piramide(bm)
    reproduccion = reproduccion_y_momentum(bm, ow, tv, medio)
    guardar(tabla_estructura(bm, agregados, ow, reproduccion, momentum_onu(medio, variantes)), "estructura")
    guardar(tabla_fecundidad(bm, ow, reproduccion), "fecundidad")
    mortalidad = guardar(tabla_mortalidad(bm, ow, ind_tv), "mortalidad")
    guardar(tabla_migracion(bm, ow), "migracion")
    guardar(tabla_territorio(bm, ow), "territorio")
    guardar(tabla_trayectorias(bm, actividad, mortalidad, emancipa), "trayectorias")
    guardar(tabla_registro(bm, spi_tabla, ow), "registro")
    print("Proyecciones (ONU WPP 2024: variante media, variantes alta/baja/otras e intervalos 80 y 95 %)...")
    guardar(tabla_proyecciones(medio, variantes), "proyecciones")


if __name__ == "__main__":
    main()
