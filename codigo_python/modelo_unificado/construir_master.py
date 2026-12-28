"""
Master unificado de países y provincias/estados (base relacional normalizada).

Junta en UNA base SQLite todo lo que el proyecto fue construyendo por separado:

    maestros/paises_maestro.csv            251 países y territorios (códigos ISO, nombres, capital)
    maestros/subdivisiones_maestro.csv     3.590 subdivisiones ISO 3166-2 de primer nivel
    datos_procesados/paises_anual.csv      panel país-año (pasos 1 y 2)
    alianzas/*.csv                          membresías, tratados, pactos militares
    argentina_provincias/*.csv              20 tablas provincia-año (o provincia-año-rama, etc.)
    factbook/*.csv                          CIA World Factbook (foto de enero 2026): perfil, fronteras,
                                            religiones/etnias/idiomas y socios comerciales

Las maestras son la base de las dimensiones; acá se les agrega lo que faltaba para un modelo
relacional: ids numéricos, la jerarquía de regiones de la ONU (M49: continente > subregión),
el tipo de entidad (Estado, territorio dependiente...) con su soberano, reclamos territoriales,
regiones EPH de Argentina y tablas de equivalencias (cómo llama cada fuente a cada país).

Orden de ejecución: pasos 1 y 2, alianzas, argentina_provincias, maestros y por último este
(factbook/extraer_factbook.py se corre una sola vez: el Factbook ya no se publica):

    cd etl/modelo_unificado
    python construir_master.py

Salidas (en esta carpeta):
    master_paises_provincias.sqlite   la base completa (dimensiones + hechos + vistas)
    esquema.sql                       el DDL (CREATE TABLE / VIEW) para llevarlo a otro motor
    tablas/*.csv                      dimensiones, tablas puente, catálogo y diccionario

Los identificadores son estables entre corridas: pais_id = código ISO numérico (900+ para
Kosovo e Islas del Canal, que no tienen); subdivision_id se guarda en tablas/dim_subdivision.csv
y se reutiliza, así que una subdivisión nueva recibe un id nuevo sin mover los anteriores.
"""

import json
import os
import re
import sqlite3
import sys
import unicodedata
from pathlib import Path

import pandas as pd
import pycountry
import pyreadr
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from codigos_propios import CODIGOS_PROPIOS, a_propio, recodificar_arbol  # Malvinas: MALV en vez de FLK

MASTER = Path(__file__).resolve().parent
ETL = MASTER.parent
CRUDOS = MASTER / "crudos"
TABLAS = MASTER / "tablas"
BASE = MASTER / "master_paises_provincias.sqlite"
PROV = ETL / "argentina_provincias"
MAESTROS = ETL / "maestros"
ALI = ETL / "alianzas"
FB = ETL / "factbook"
NUEVAS = ETL / "fuentes_nuevas"
SOCIALES = ETL / "indicadores_sociales_digitales"
SUICIDIO = ETL / "suicidio_estandarizado"
METRO = ETL / "metro_ciudades" / "datos"
DEMO = ETL / "datos_demograficos" / "datos"
DEMOG_POB = ETL / "demografia_poblacional" / "datos"  # 30 KPI demográficos
SALUD_EPI = ETL / "salud_epidemiologica" / "datos"  # 30 KPI epidemiológicos
ESTADO_DERECHO = ETL / "estado_derecho" / "datos"  # 30 KPI jurídicos
MACRO = ETL / "macroeconomia" / "datos"  # 30 KPI macroeconómicos
LOGISTICA = ETL / "logistica_excom" / "datos"  # 30 KPI logísticos y EXCOM
DESARROLLO_URBANO = ETL / "desarrollo_urbano" / "datos"  # 30 KPI urbanos y territoriales
AGROECOLOGIA = ETL / "agroecologia" / "datos"  # 30 KPI agroecológicos y de soberanía alimentaria
INDUSTRIA = ETL / "industria_manufactura" / "datos"  # 30 KPI industriales y manufactureros
EDUCACION_SISTEMA = ETL / "educacion_sistema" / "datos"  # 30 KPI del sistema educativo

# Reutilizamos los diccionarios que ya viven en los otros scripts (una sola fuente de verdad)
sys.dont_write_bytecode = True  # no dejar __pycache__ en las carpetas de los otros pasos
sys.path[:0] = [str(ETL), str(PROV), str(ALI)]
from extraer_alianzas_internacionales import COW_CCODE_ISO3, iso3_por_nombre  # noqa: E402
from extraer_argentina_provincias import (CODIGO_CCKP, CODIGO_INDEC,  # noqa: E402
                                          REGION_DE_PROVINCIA, REGION_EPH)
from paso2_distribucion_precios_bienestar import (ISO3_ILO_A_BANCO_MUNDIAL,  # noqa: E402
                                                  NOMBRES_WHR_A_ISO3)

# Namibia es "NA": sin keep_default_na pandas lo lee como dato faltante
LEER = dict(keep_default_na=False, na_values=[""])

URL_BM_PAISES = "https://api.worldbank.org/v2/country?format=json&per_page=400"
URL_M49 = ("https://raw.githubusercontent.com/lukes/ISO-3166-Countries-with-Regional-Codes/"
           "master/all/all.csv")

# ---------------------------------------------------------------------------
# Convenciones de nombres
# ---------------------------------------------------------------------------
# Tablas: dim_ (catálogos), hecho_ (medidas por año), rel_ (relaciones muchos a muchos),
#         ref_ (documentación), v_ (vistas listas para el dashboard).
# Columnas: snake_case, en español, sin tildes ni espacios; la unidad va al final
#           (_pct, _x1000, _mill_pesos_2004, _usd, ...). El año siempre es "anio".


def snake(texto):
    texto = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", texto.lower()).strip("_")


# ---------------------------------------------------------------------------
# Traducciones y casos especiales cargados a mano
# ---------------------------------------------------------------------------
REGION_M49_ES = {
    "Africa": "África", "Americas": "América", "Asia": "Asia", "Europe": "Europa",
    "Oceania": "Oceanía",
    "Northern Africa": "Norte de África", "Sub-Saharan Africa": "África subsahariana",
    "Latin America and the Caribbean": "América Latina y el Caribe",
    "Northern America": "América del Norte (EE. UU., Canadá y otros)",
    "Central Asia": "Asia Central", "Eastern Asia": "Asia Oriental",
    "South-eastern Asia": "Sudeste Asiático", "Southern Asia": "Asia Meridional",
    "Western Asia": "Asia Occidental", "Eastern Europe": "Europa Oriental",
    "Northern Europe": "Europa del Norte", "Southern Europe": "Europa del Sur",
    "Western Europe": "Europa Occidental", "Australia and New Zealand": "Australia y Nueva Zelanda",
    "Melanesia": "Melanesia", "Micronesia": "Micronesia", "Polynesia": "Polinesia",
    "Caribbean": "Caribe", "Central America": "América Central", "South America": "América del Sur",
    "Eastern Africa": "África Oriental", "Middle Africa": "África Central",
    "Southern Africa": "África Austral", "Western Africa": "África Occidental",
}
REGION_BM_ES = {
    "EAS": "Asia Oriental y el Pacífico", "ECS": "Europa y Asia Central",
    "LCN": "América Latina y el Caribe",
    "MEA": "Oriente Medio, Norte de África, Afganistán y Pakistán",
    "NAC": "América del Norte", "SAS": "Asia Meridional", "SSF": "África subsahariana",
}
NIVEL_INGRESO = [  # código, nombre_en, nombre_es, orden
    ("LIC", "Low income", "Ingreso bajo", 1),
    ("LMC", "Lower middle income", "Ingreso mediano bajo", 2),
    ("UMC", "Upper middle income", "Ingreso mediano alto", 3),
    ("HIC", "High income", "Ingreso alto", 4),
]

# Códigos del Banco Mundial que no existen en ISO 3166-1: id en el rango 900-999 (reservado por ISO
# para uso propio). Tampoco están en M49, igual que Taiwán: se ubican a mano para poder agrupar.
ID_NO_ISO = {"XKX": 901, "CHI": 902}
REGION_M49_MANUAL = {"TWN": "Eastern Asia", "XKX": "Southern Europe", "CHI": "Northern Europe"}

# Territorios que no son Estados: tipo de entidad y quién ejerce la soberanía
DEPENDENCIAS = {
    # territorio: (soberano, tipo)
    "ABW": ("NLD", "pais_constituyente"), "CUW": ("NLD", "pais_constituyente"),
    "SXM": ("NLD", "pais_constituyente"), "BES": ("NLD", "municipio_especial"),
    "AIA": ("GBR", "territorio_dependiente"), "BMU": ("GBR", "territorio_dependiente"),
    "CYM": ("GBR", "territorio_dependiente"), "MALV": ("GBR", "territorio_dependiente"),
    "GIB": ("GBR", "territorio_dependiente"), "IOT": ("GBR", "territorio_dependiente"),
    "MSR": ("GBR", "territorio_dependiente"), "PCN": ("GBR", "territorio_dependiente"),
    "SGS": ("GBR", "territorio_dependiente"), "SHN": ("GBR", "territorio_dependiente"),
    "TCA": ("GBR", "territorio_dependiente"), "VGB": ("GBR", "territorio_dependiente"),
    "GGY": ("GBR", "dependencia_de_la_corona"), "JEY": ("GBR", "dependencia_de_la_corona"),
    "IMN": ("GBR", "dependencia_de_la_corona"), "CHI": ("GBR", "agrupacion_estadistica"),
    "ASM": ("USA", "territorio_dependiente"), "GUM": ("USA", "territorio_dependiente"),
    "MNP": ("USA", "territorio_dependiente"), "PRI": ("USA", "territorio_dependiente"),
    "VIR": ("USA", "territorio_dependiente"), "UMI": ("USA", "territorio_dependiente"),
    "GLP": ("FRA", "departamento_de_ultramar"), "GUF": ("FRA", "departamento_de_ultramar"),
    "MTQ": ("FRA", "departamento_de_ultramar"), "REU": ("FRA", "departamento_de_ultramar"),
    "MYT": ("FRA", "departamento_de_ultramar"), "BLM": ("FRA", "territorio_dependiente"),
    "MAF": ("FRA", "territorio_dependiente"), "NCL": ("FRA", "territorio_dependiente"),
    "PYF": ("FRA", "territorio_dependiente"), "SPM": ("FRA", "territorio_dependiente"),
    "WLF": ("FRA", "territorio_dependiente"), "ATF": ("FRA", "territorio_dependiente"),
    "CCK": ("AUS", "territorio_dependiente"), "CXR": ("AUS", "territorio_dependiente"),
    "HMD": ("AUS", "territorio_dependiente"), "NFK": ("AUS", "territorio_dependiente"),
    "TKL": ("NZL", "territorio_dependiente"), "COK": ("NZL", "estado_libre_asociado"),
    "NIU": ("NZL", "estado_libre_asociado"), "BVT": ("NOR", "territorio_dependiente"),
    "SJM": ("NOR", "territorio_dependiente"), "FRO": ("DNK", "pais_constituyente"),
    "GRL": ("DNK", "pais_constituyente"), "ALA": ("FIN", "region_autonoma"),
    "HKG": ("CHN", "region_administrativa_especial"), "MAC": ("CHN", "region_administrativa_especial"),
}
OTROS_TIPOS = {
    "VAT": "estado_observador_onu", "PSE": "estado_observador_onu",
    "TWN": "estado_reconocimiento_limitado", "XKX": "estado_reconocimiento_limitado",
    "ESH": "territorio_en_disputa", "ATA": "territorio_internacional",
}
# Reclamos de soberanía que conviene tener a mano (sobre todo los argentinos)
RECLAMOS = [
    # territorio, reclamante, subdivisión del reclamante, descripción
    ("MALV", "ARG", "AR-V", "Islas Malvinas: Argentina las considera parte de Tierra del Fuego, "
                           "Antártida e Islas del Atlántico Sur"),
    ("SGS", "ARG", "AR-V", "Islas Georgias del Sur y Sandwich del Sur"),
    ("ATA", "ARG", "AR-V", "Antártida Argentina (sector 25° O - 74° O)"),
    ("ATA", "CHL", "CL-MA", "Territorio Chileno Antártico (región de Magallanes)"),
    ("ATA", "GBR", None, "Territorio Antártico Británico"),
    ("ATA", "AUS", None, "Territorio Antártico Australiano"),
    ("ATA", "NZL", None, "Dependencia Ross"),
    ("ATA", "NOR", None, "Tierra de la Reina Maud e isla Pedro I"),
    ("ATA", "FRA", None, "Tierra Adelia"),
    ("ESH", "MAR", None, "Sahara Occidental: administrado mayormente por Marruecos; "
                         "la RASD lo reclama como Estado"),
    ("TWN", "CHN", "CN-TW", "La República Popular China lo considera una provincia (CN-TW en ISO 3166-2)"),
]
# Nombres con que cada fuente argentina escribe algunas provincias (para la tabla de equivalencias)
ALIAS_PROVINCIA = {
    "AR-C": ["CABA", "Capital Federal", "Ciudad Autónoma de Buenos Aires"],
    "AR-V": ["Tierra del Fuego, Antártida e Islas del Atlántico Sur"],
}


# ---------------------------------------------------------------------------
# Descargas de referencia (una sola vez)
# ---------------------------------------------------------------------------
def bajar(url, nombre):
    # Con ETL_REFRESCAR=1 (actualizar_mensual.py) se baja de nuevo; si falla, queda la copia anterior
    destino = CRUDOS / nombre
    if not destino.exists() or os.environ.get("ETL_REFRESCAR") == "1":
        CRUDOS.mkdir(parents=True, exist_ok=True)
        print(f"Descargando {nombre} ...")
        try:
            r = requests.get(url, timeout=120)
            r.raise_for_status()
        except requests.RequestException as error:
            if not destino.exists():
                raise
            print(f"  AVISO_FUENTE {nombre}: falló la descarga ({error}); se usa la copia anterior")
            return destino
        destino.write_bytes(r.content)
    return destino


# ---------------------------------------------------------------------------
# 1. Dimensiones geográficas
# ---------------------------------------------------------------------------
def regiones_m49():
    m49 = pd.read_csv(bajar(URL_M49, "iso3166_regiones_m49.csv"), dtype=str, **LEER)
    m49.columns = [snake(c) for c in m49.columns]
    filas, hoja = {}, {}  # hoja: alfa-3 -> región más específica
    for r in m49.itertuples():
        padre = None
        for nivel, (nombre, codigo) in enumerate([(r.region, r.region_code), (r.sub_region, r.sub_region_code),
                                                  (r.intermediate_region, r.intermediate_region_code)], start=1):
            if isinstance(nombre, str):
                filas[int(codigo)] = dict(region_geografica_id=int(codigo), nombre_es=REGION_M49_ES[nombre],
                                          nombre_en=nombre, nivel=nivel, region_padre_id=padre)
                padre = hoja[a_propio(r.alpha_3)] = int(codigo)
    tabla = pd.DataFrame(filas.values()).sort_values(["nivel", "region_geografica_id"])
    por_nombre = dict(zip(tabla.nombre_en, tabla.region_geografica_id))
    for iso3, nombre in REGION_M49_MANUAL.items():
        hoja[iso3] = por_nombre[nombre]
    return tabla, hoja


def paises_banco_mundial():
    datos = json.loads(bajar(URL_BM_PAISES, "bm_paises.json").read_text())[1]
    bm = pd.json_normalize(datos)
    bm = bm[bm["region.id"] != "NA"]  # fuera los agregados (regiones, grupos de ingreso)
    return bm.assign(**{c: bm[c].str.strip() for c in ["name", "region.value", "capitalCity"]})


def dim_pais(region_hoja, bm):
    """Parte de maestros/paises_maestro.csv y le agrega ids, M49, tipo de entidad y soberano."""
    m = pd.read_csv(MAESTROS / "paises_maestro.csv", dtype={"iso_numerico": str}, **LEER)
    oficial = {a_propio(c.alpha_3): getattr(c, "official_name", c.name) for c in pycountry.countries}
    codigo_region = dict(zip(bm["region.value"], bm["region.id"]))
    codigo_ingreso = dict(zip(bm["incomeLevel.value"], bm["incomeLevel.id"]))
    pais = pd.DataFrame({
        "pais_id": [int(n) if isinstance(n, str) else ID_NO_ISO[i] for i, n in zip(m.iso3, m.iso_numerico)],
        "iso3": m.iso3, "iso2": m.iso2, "iso_numerico": m.iso_numerico,
        "codigo_banco_mundial": m.iso3.where(m.iso3.isin(bm.id)),
        "nombre_es": m.nombre_es, "nombre_en": m.nombre_en,
        "nombre_oficial_en": m.nombre_oficial_en.fillna(m.iso3.map(oficial)).fillna(m.nombre_en),
        "nombre_es_banco_mundial": m.nombre_es_banco_mundial,
        "region_geografica_id": m.iso3.map(region_hoja).astype("Int64"),
        "region_bm_codigo": m.region_bm.str.strip().map(codigo_region),
        "nivel_ingreso_codigo": m.nivel_ingreso_bm.map(codigo_ingreso),
        "capital": m.capital, "latitud_capital": m.latitud_capital, "longitud_capital": m.longitud_capital,
    })
    tipo = {iso3: t for iso3, (_, t) in DEPENDENCIAS.items()} | OTROS_TIPOS
    pais["tipo_entidad"] = pais.iso3.map(tipo).fillna("estado_miembro_onu")
    pais["es_miembro_onu"] = (pais.tipo_entidad == "estado_miembro_onu").astype(int)
    id_de = dict(zip(pais.iso3, pais.pais_id))
    pais["pais_soberano_id"] = pais.iso3.map({t: id_de[s] for t, (s, _) in DEPENDENCIAS.items()}).astype("Int64")
    pais["en_panel_bm"] = m.en_panel.astype(int)
    assert pais.es_miembro_onu.sum() == 193, pais.es_miembro_onu.sum()
    assert pais.pais_id.is_unique and pais.iso3.is_unique
    assert pais.region_bm_codigo.notna().sum() == m.region_bm.notna().sum()
    return pais.sort_values("iso3").reset_index(drop=True)


def dim_subdivision(pais):
    """Parte de maestros/subdivisiones_maestro.csv (primer nivel ISO 3166-2) y agrega ids y región EPH."""
    m = pd.read_csv(MAESTROS / "subdivisiones_maestro.csv", **LEER)
    id_de = dict(zip(pais.iso3, pais.pais_id))
    sub = pd.DataFrame({
        "codigo": m.subdivision_iso, "pais_id": m.iso3.map(id_de), "nombre": m.nombre,
        "nombre_iso": m.nombre_iso, "nombre_es": m.nombre_es, "nombre_en": m.nombre_en,
        "tipo_iso": m.tipo_iso, "tipo_es": m.tipo_es, "nivel": 1,
        "latitud": m.latitud, "longitud": m.longitud, "wikidata_id": m.wikidata_id,
        "es_iso_3166_2": 1, "pais_equivalente_id": m.tambien_pais_iso3.map(id_de).astype("Int64"),
    })
    # La producción de hidrocarburos en el mar figura como "Estado Nacional": no es una provincia
    offshore = dict(codigo="AR-offshore", pais_id=id_de["ARG"], nombre="Plataforma continental (Estado Nacional)",
                    tipo_es="zona marítima de jurisdicción nacional", nivel=1, es_iso_3166_2=0)
    sub = pd.concat([sub, pd.DataFrame([offshore])], ignore_index=True)
    region_id = {nombre: codigo for codigo, nombre in REGION_EPH.items()}
    sub["region_subnacional_id"] = sub.nombre.where(sub.pais_id == id_de["ARG"]).map(
        REGION_DE_PROVINCIA).map(region_id).astype("Int64")
    assert sub.region_subnacional_id.notna().sum() == 24

    # IDs estables: se reutilizan los de la corrida anterior; una subdivisión nueva recibe el siguiente
    registro = TABLAS / "dim_subdivision.csv"
    previos = {}
    if registro.exists():
        r = pd.read_csv(registro, usecols=["codigo", "subdivision_id"], **LEER)
        previos = dict(zip(r.codigo, r.subdivision_id.astype(int)))
    sub = sub.sort_values(["pais_id", "codigo"]).reset_index(drop=True)
    siguiente = max(previos.values(), default=0) + 1
    ids = []
    for codigo in sub.codigo:
        if codigo not in previos:
            previos[codigo], siguiente = siguiente, siguiente + 1
        ids.append(previos[codigo])
    sub["subdivision_id"] = ids
    sub["subdivision_padre_id"] = pd.array([None] * len(sub), dtype="Int64")  # para un futuro 2.º nivel
    columnas = ["subdivision_id", "pais_id", "codigo", "nombre", "nombre_iso", "nombre_es", "nombre_en",
                "tipo_iso", "tipo_es", "nivel", "subdivision_padre_id", "region_subnacional_id",
                "latitud", "longitud", "wikidata_id", "es_iso_3166_2", "pais_equivalente_id"]
    assert sub.codigo.is_unique and sub.pais_id.notna().all()
    return sub[columnas]


def equivalencias_pais(pais, bm):
    filas = []
    for r in pais.itertuples():
        for sistema, valor in [("nombre_en", r.nombre_en), ("nombre_oficial_en", r.nombre_oficial_en),
                               ("nombre_es_banco_mundial", r.nombre_es_banco_mundial), ("nombre_es", r.nombre_es)]:
            if isinstance(valor, str):
                filas.append((r.pais_id, sistema, "nombre", valor))
    id_de = dict(zip(pais.iso3, pais.pais_id))
    for r in bm.itertuples():  # nombre en inglés del panel (columna "pais" de paises_anual.csv)
        filas.append((id_de[r.id], "nombre_banco_mundial_en", "nombre", r.name))
    for nombre, iso3 in NOMBRES_WHR_A_ISO3.items():
        filas.append((id_de[iso3], "nombre_world_happiness_report", "nombre", nombre))
    for codigo, iso3 in ISO3_ILO_A_BANCO_MUNDIAL.items():
        filas.append((id_de[iso3], "codigo_ilostat", "codigo", codigo))
    for iso3_iso, propio in CODIGOS_PROPIOS.items():  # código ISO de los países con código propio (FLK -> MALV)
        filas.append((id_de[propio], "iso3_oficial", "codigo", iso3_iso))
    for r in bm.itertuples():  # iso2 del Banco Mundial (difiere de ISO en Kosovo e Islas del Canal)
        filas.append((id_de[r.id], "iso2_banco_mundial", "codigo", r.iso2Code))
    fb = pd.read_csv(FB / "factbook_entidades.csv", **LEER).dropna(subset=["iso3"])
    for r in fb.itertuples():  # código y nombre de la CIA (Palestina tiene dos: Cisjordania y Gaza)
        filas.append((id_de[r.iso3], "codigo_gec_cia_factbook", "codigo", r.codigo_gec))
        filas.append((id_de[r.iso3], "nombre_cia_factbook", "nombre", r.nombre_factbook))
    estados = pyreadr.read_r(ALI / "crudos" / "cow_estados.rda")["cow_states"].drop_duplicates("ccode")
    for r in estados.itertuples():
        cc = int(r.ccode)
        iso3 = COW_CCODE_ISO3[cc] if cc in COW_CCODE_ISO3 else iso3_por_nombre(r.statenme)
        if iso3 in id_de:
            filas.append((id_de[iso3], "codigo_correlates_of_war", "codigo", str(cc)))
            filas.append((id_de[iso3], "abreviatura_correlates_of_war", "codigo", r.stateabb))
    eq = pd.DataFrame(filas, columns=["pais_id", "sistema", "tipo", "valor"]).drop_duplicates()
    return eq.drop_duplicates(["sistema", "valor"]).sort_values(["pais_id", "sistema"])


def equivalencias_subdivision(sub):
    ar = sub[sub.region_subnacional_id.notna()].set_index("nombre").subdivision_id
    filas = [(ar[n], "codigo_indec", "codigo", f"{c:02d}") for c, n in CODIGO_INDEC.items()]
    filas += [(ar[n], "codigo_gaul1_cckp", "codigo", f"ARG.12{c}") for n, c in CODIGO_CCKP.items()]
    por_codigo = dict(zip(sub.codigo, sub.subdivision_id))
    for codigo, alias in ALIAS_PROVINCIA.items():
        filas += [(por_codigo[codigo], "nombre_en_fuentes", "nombre", a) for a in alias]
    filas.append((por_codigo["AR-offshore"], "nombre_en_fuentes", "nombre", "Estado Nacional"))
    return pd.DataFrame(filas, columns=["subdivision_id", "sistema", "tipo", "valor"]).sort_values(
        ["subdivision_id", "sistema"])


# ---------------------------------------------------------------------------
# 2. Hechos: se leen los CSV de los pasos anteriores y se cambian los códigos por ids
# ---------------------------------------------------------------------------
# archivo -> (tabla, columnas de la clave además de subdivision_id, renombres)
TABLAS_PROVINCIA = {
    "poblacion_provincia_anual.csv": ("hecho_subdivision_poblacion", ["anio"], {}),
    "indicadores_provincia_anual.csv": ("hecho_subdivision_economia", ["anio"],
                                        {"poblacion": "poblacion_implicita_vab"}),
    "vab_provincia_sector_largo.csv": ("hecho_subdivision_vab_rama", ["anio", "rama_nro"], {}),
    "petroleo_gas_provincia_anual.csv": ("hecho_subdivision_hidrocarburos", ["anio"], {}),
    "agricultura_provincia_anual.csv": ("hecho_subdivision_agricultura", ["anio_cosecha", "cultivo"], {}),
    "ganaderia_bovinos_provincia_anual.csv": ("hecho_subdivision_ganaderia", ["anio"], {}),
    "censo_vivienda_servicios_educacion.csv": ("hecho_subdivision_censo", ["anio_censo"], {}),
    "turismo_hoteles_provincia_anual.csv": ("hecho_subdivision_turismo", ["anio"], {}),
    "temperatura_provincia_anual.csv": ("hecho_subdivision_clima", ["anio"], {}),
    "salud_provincia_anual.csv": ("hecho_subdivision_salud", ["anio"], {}),
    "empresas_con_empleados_provincia_anual.csv": ("hecho_subdivision_empresas", ["anio"], {}),
    "pymes_provincia.csv": ("hecho_subdivision_pymes", ["anio"], {}),
    "carga_impositiva_provincia_anual.csv": ("hecho_subdivision_fiscal", ["anio"], {}),
    "alicuotas_ingresos_brutos_provincia.csv": ("hecho_subdivision_alicuota_iibb", ["anio", "actividad"], {}),
    "salarios_provincia_anual.csv": ("hecho_subdivision_salarios", ["anio"], {}),
    "canastas_provincia_anual.csv": ("hecho_subdivision_canastas", ["anio"], {}),
    "pobreza_gini_provincia_anual.csv": ("hecho_subdivision_pobreza", ["anio"], {}),
    "gobierno_provincial_anual.csv": ("hecho_subdivision_gobierno", ["anio"], {}),
    "gobernadores_elecciones.csv": ("hecho_subdivision_eleccion_gobernador", ["anio_eleccion"], {}),
    "legisladores_nacionales_provincia_anual.csv": ("hecho_subdivision_legisladores", ["anio", "camara"], {}),
}
FUENTE_PROVINCIA = {
    "hecho_subdivision_poblacion": "INDEC, proyecciones de población base Censo 2010",
    "hecho_subdivision_economia": "CEPAL-MECON (VAB 52 ramas) y Argendata (PBG per cápita)",
    "hecho_subdivision_vab_rama": "CEPAL-MECON, VAB por jurisdicción y 52 ramas",
    "hecho_subdivision_hidrocarburos": "Secretaría de Energía (SESCO + Capítulo IV)",
    "hecho_subdivision_agricultura": "MAGyP, estimaciones agrícolas",
    "hecho_subdivision_ganaderia": "MAGyP / SENASA, stock bovino al 31-12",
    "hecho_subdivision_censo": "INDEC, censos 2010 y 2022",
    "hecho_subdivision_turismo": "INDEC-Turismo, Encuesta de Ocupación Hotelera (piso, no total provincial)",
    "hecho_subdivision_clima": "Banco Mundial CCKP, ERA5",
    "hecho_subdivision_salud": "Ministerio de Salud (vacunación SRP, médicos matriculados)",
    "hecho_subdivision_empresas": "OEDE Ministerio de Trabajo y CEP XXI",
    "hecho_subdivision_pymes": "Registro MiPyME (foto al 23-12-2024)",
    "hecho_subdivision_fiscal": "DNAP Ministerio de Economía (recaudación propia) + cálculo propio",
    "hecho_subdivision_alicuota_iibb": "DNAP, alícuotas teóricas de Ingresos Brutos",
    "hecho_subdivision_salarios": "OEDE Ministerio de Trabajo (SIPA, privados registrados)",
    "hecho_subdivision_canastas": "INDEC CBA/CBT por región EPH (estimado por región)",
    "hecho_subdivision_pobreza": "Cálculo propio con microdatos EPH-INDEC (31 aglomerados)",
    "hecho_subdivision_gobierno": "electorAr + carga manual",
    "hecho_subdivision_eleccion_gobernador": "electorAr (Atlas Electoral) + carga manual",
    "hecho_subdivision_legisladores": "HCDN (diputados) y Senado de la Nación",
}


# Seis dimensiones nuevas (fuentes_nuevas/extraer_dimensiones_nuevas.py): archivo -> (tabla, clave extra, fuente)
TABLAS_PAIS_NUEVAS = {
    "pais_migracion_anual.csv": ("hecho_pais_migracion_anual", ["anio"],
                                 "Banco Mundial (ONU WPP 2024; remesas de balanza de pagos FMI)"),
    "pais_emisiones_energia_anual.csv": ("hecho_pais_emisiones", ["anio"],
                                         "Banco Mundial (EDGAR, SE4All), OWID (Ember/Energy Institute, EM-DAT)"),
    "pais_capital_social_anual.csv": ("hecho_pais_capital_social", ["anio"],
                                      "CEPALSTAT (Latinobarómetro), OWID (World Values Survey), V-Dem v16"),
    "pais_diversidad_cultural_anual.csv": ("hecho_pais_diversidad_cultural", ["anio"],
                                           "Comparative Constitutions Project v5"),
    "pais_poblacion_indigena.csv": ("hecho_pais_poblacion_indigena", ["decada_censal"],
                                    "CEPALSTAT / CELADE, censos de población"),
    "pais_gobernanza_anual.csv": ("hecho_pais_institucional_gobernanza", ["anio"],
                                  "Banco Mundial WGI, V-Dem v16, BID DPI 2020"),
    "pais_financiero_deuda_anual.csv": ("hecho_pais_financiero_deuda", ["anio"],
                                        "Banco Mundial (IDS, QEDS al 4.º trimestre), BCRP (EMBIG de J.P. Morgan)"),
    "pais_salud_cronica_anual.csv": ("hecho_pais_salud_cronica", ["anio"],
                                     "Banco Mundial, OMS GHO, OMS GHE 2021 vía OWID (AVAD)"),
    "pais_tecnologia_anual.csv": ("hecho_pais_tecnologia", ["anio"], "Banco Mundial (UIT, UNESCO), OCDE ICT hogares"),
}
# Indicadores sociales y digitales (indicadores_sociales_digitales/extraer_indicadores_sociales.py)
TABLAS_PAIS_SOCIALES = {
    "pais_educacion_anual.csv": ("hecho_pais_educacion", ["anio"],
                                 "Banco Mundial (UNESCO-UIS: alfabetización, nivel alcanzado; Índice de Capital Humano)"),
    "pais_digital_ocio_anual.csv": ("hecho_pais_digital_ocio", ["anio"],
                                    "OCDE, ICT Access and Usage by Individuals (16-74 y 16-24 años)"),
    "pais_empleo_sectorial_anual.csv": ("hecho_pais_empleo_sectorial", ["anio"],
                                        "OIT (estimaciones modeladas; encuestas de hogares a 2 dígitos CIIU rev. 4)"),
    "pais_gasto_cultura_anual.csv": ("hecho_pais_gasto_cultura", ["anio"],
                                     "FMI GFS COFOG; OCDE Government at a Glance (Chile, Colombia y US$ PPA)"),
    "pais_deporte_olimpico.csv": ("hecho_pais_deporte_olimpico", ["anio"],
                                  "Olympedia: medallero y atletas por edición (verano en años pares de JJ. OO., "
                                  "invierno en los otros; Tokio 2020 se jugó en 2021)"),
    "pais_consolas_comercio_anual.csv": ("hecho_pais_consolas_comercio", ["anio"],
                                         "UN Comtrade, consolas de videojuegos HS 950450 (HS 950410 hasta 2011)"),
}
# Suicidio (suicidio_estandarizado/extraer_suicidio_estandarizado.py): archivo -> (tabla, clave extra, fuente, columnas)
TABLAS_PAIS_SUICIDIO = {
    "suicidio_estandarizado_largo.csv": (
        "hecho_pais_suicidio", ["anio", "sexo"],
        "OMS GHO: MH_12 (tasa estandarizada por edad, con intervalo) y SDGSUICIDE (tasa cruda)",
        {"tasa_estandarizada_x100k": "suicidio_estandarizado_x100k",
         "ic_bajo_estandarizada": "suicidio_estandarizado_ic_bajo_x100k",
         "ic_alto_estandarizada": "suicidio_estandarizado_ic_alto_x100k",
         "tasa_cruda_x100k": "suicidio_crudo_oms_x100k"}),
    "suicidio_por_edad_largo.csv": (
        "hecho_pais_suicidio_edad", ["anio", "sexo", "grupo_edad"],
        "OMS GHO: SDGSUICIDE por grupo de edad (solo 2021; los grupos se superponen: 15-29 incluye 15-19)",
        {"tasa_x100k": "suicidio_x100k"}),
}
# Metro / subte (metro_ciudades/extraer_metro.py): archivo -> (tabla, clave extra, fuente)
TABLAS_PAIS_METRO = {
    "pais_metro_anual.csv": ("hecho_pais_metro", ["anio"],
                             "Wikipedia, List of metro systems (foto anual del largo de cada red)"),
}
# 30 KPI demográficos (demografia_poblacional/extraer_demografia_poblacional.py): archivo -> (tabla, clave extra, fuente)
TABLAS_PAIS_DEMOG_POBLACIONAL = {
    "pais_demog_estructura_anual.csv": ("hecho_pais_demog_estructura", ["anio"],
                                        "Banco Mundial (ONU WPP: grupos de edad, dependencia, pirámide quinquenal) y "
                                        "ONU WPP 2024 vía OWID (edad mediana, razón de sexos) y archivos de WPP 2024 "
                                        "(momentum ONU); cálculos propios"),
    "pais_demog_fecundidad_familia_anual.csv": ("hecho_pais_demog_fecundidad_familia", ["anio"],
                                                "Banco Mundial (ONU WPP, UNFPA, DHS, MICS, UNICEF) y ONU DESA / OCDE / "
                                                "HFD vía OWID (edad a la maternidad, uniones, hogares), ONU WPP 2024 (tasa "
                                                "neta de reproducción); cálculos propios"),
    "pais_demog_mortalidad_anual.csv": ("hecho_pais_demog_mortalidad", ["anio"],
                                        "Banco Mundial (UN IGME, ONU WPP), HMD y ONU WPP vía OWID (e65, e80, Gini de "
                                        "la duración de la vida) y tablas de vida de la OMS (cálculos propios)"),
    "pais_demog_migracion_anual.csv": ("hecho_pais_demog_migracion", ["anio"],
                                       "ACNUR vía OWID (refugiados, desplazados internos por conflicto), ONU DESA "
                                       "International Migrant Stock 2024 vía OWID (emigrantes) y Banco "
                                       "Mundial (IDMC nuevos desplazamientos, ONU DESA stock de inmigrantes); "
                                       "volatilidad: cálculo propio"),
    "pais_demog_territorio_anual.csv": ("hecho_pais_demog_territorio", ["anio"],
                                       "Banco Mundial (ONU WUP, ONU-Hábitat) y Comisión Europea JRC (grado de "
                                       "urbanización) vía OWID"),
    "pais_demog_trayectorias_anual.csv": ("hecho_pais_demog_trayectorias", ["anio"],
                                          "Banco Mundial (OIT: ninis, desempleo juvenil), OIT estimaciones modeladas "
                                          "(actividad por edad), Eurostat yth_demo_030 (edad de emancipación, Europa); "
                                          "años de retiro: cálculo propio (Sullivan)"),
    "pais_demog_registro_anual.csv": ("hecho_pais_demog_registro", ["anio"],
                                      "Banco Mundial (UNICEF registro de nacimientos, ONU registro de defunciones, "
                                      "Statistical Performance Indicators) y UNSD vía OWID (censo reciente)"),
    "pais_demog_proyecciones_anual.csv": ("hecho_pais_demog_proyecciones", ["anio"],
                                          "ONU World Population Prospects 2024 (2024-2050): variante media vía OWID; "
                                          "variantes alta, baja, intervalos 80/95 % y otras desde population.un.org"),
}
# 30 KPI epidemiológicos (salud_epidemiologica/extraer_salud_epidemiologica.py): archivo -> (tabla, clave extra, fuente)
TABLAS_PAIS_SALUD_EPI = {
    "pais_epi_carga_mortalidad_anual.csv": ("hecho_pais_epi_carga", ["anio"],
                                            "OMS GHO (GHE: HALE, 45q15, ENT, tránsito; TB, VIH, malaria, hepatitis, "
                                            "ETD, sarampión) y Banco Mundial (MMEIG, UNICEF-OMS, OMS GHE)"),
    "pais_epi_salud_mental_anual.csv": ("hecho_pais_epi_salud_mental", ["anio"],
                                        "OMS Atlas de Salud Mental y ODS 5.2.1, Banco Mundial (alcohol, OMS GISAH), "
                                        "OIT ILOSTAT (ODS 8.8.1, trabajadores migrantes)"),
    "pais_epi_sistema_salud_anual.csv": ("hecho_pais_epi_sistema", ["anio"],
                                         "OMS GHO (índice UHC, protección financiera, camas, dispositivos, personal) "
                                         "y Banco Mundial (OMS GHED, Lancet Commission on Global Surgery)"),
    "pais_epi_rsi_spar_anual.csv": ("hecho_pais_epi_rsi", ["anio"],
                                    "OMS e-SPAR: autoevaluación anual del Reglamento Sanitario Internacional "
                                    "(2.ª edición desde 2021; series 2010-2017 y 2018-2020)"),
    "pais_epi_inmunizacion_ram_anual.csv": ("hecho_pais_epi_inmunizacion_ram", ["anio"],
                                            "OMS/UNICEF WUENIC (vacunas), OMS GLASS (ODS 3.d.2) y encuesta OMS de "
                                            "capacidad en ENT (medicamentos)"),
    "pais_epi_determinantes_anual.csv": ("hecho_pais_epi_determinantes", ["anio"],
                                         "OMS/UNICEF JMP (WASH), UNICEF/OMS/BM JME y encuestas (nutrición), NCD-RisC, "
                                         "FAO vía Banco Mundial, OIT ILOSTAT (ODS 8.8.1), OMS (ODS 3.8.2, 3.9.2, 3.9.3)"),
    "pais_epi_ambiente_one_health_anual.csv": ("hecho_pais_epi_ambiente", ["anio"],
                                               "OMS GHO (PM2.5, ODS 3.9.1, desastres, rabia, endemias ETD) y Banco "
                                               "Mundial (combustibles limpios, Climate Change Knowledge Portal)"),
    "pais_epi_informacion_gobernanza_anual.csv": ("hecho_pais_epi_informacion", ["anio"],
                                                  "OMS (causas mal definidas, datos UHC, Global Observatory for eHealth "
                                                  "2015, legislación UHC, ODS 3.b.2) y Banco Mundial (SPI, OMS GHED)"),
}
ENTEROS_SALUD_EPI = {"casos_sarampion_notificados", "tecnicos_laboratorio", "trabajadores_salud_ambiental_ocupacional"}
# 30 KPI macroeconómicos (macroeconomia/extraer_macroeconomia.py): archivo -> (tabla, clave extra, fuente)
TABLAS_PAIS_MACRO = {
    "pais_macro_actividad_anual.csv": ("hecho_pais_macro_actividad", ["anio"],
                                       "Banco Mundial (WDI), FMI (WEO, ICSD, diversificación de exportaciones), "
                                       "Penn World Table 11 vía OWID (PTF); brechas HP calculadas"),
    "pais_macro_monetario_financiero_anual.csv": ("hecho_pais_macro_monetario_financiero", ["anio"],
                                                  "FMI (WEO, MFS tasas, FSI balance bancario), OCDE (IPC subyacente), "
                                                  "Banco Mundial (WDI); tasa real ex ante y brecha de crédito calculadas"),
    "pais_macro_fiscal_anual.csv": ("hecho_pais_macro_fiscal", ["anio"],
                                    "FMI (WEO, Fiscal Monitor), Banco Mundial (WDI, International Debt Statistics); "
                                    "r - g, superávit estabilizador y necesidades de financiamiento calculadas"),
    "pais_macro_externo_anual.csv": ("hecho_pais_macro_externo", ["anio"],
                                     "Banco Mundial (WDI, IDS), FMI (IMTS por socio, EER, IIP, CTOT); HHI, balance "
                                     "básico, Guidotti-Greenspan y desalineación del TCRE calculados"),
    "pais_macro_laboral_social_anual.csv": ("hecho_pais_macro_laboral_social", ["anio"],
                                            "OIT ILOSTAT (informalidad, subempleo, participación salarial), OCDE "
                                            "(distribución del ingreso, precios de vivienda), Banco Mundial (HCI, PISA)"),
    "pais_macro_institucional_riesgo_anual.csv": ("hecho_pais_macro_institucional_riesgo", ["anio"],
                                                  "Banco Mundial (Doing Business archivado, WDI), FMI (MPFT, RSUI, "
                                                  "ND-GAIN); percentiles WGI e índice de exposición calculados"),
    "pais_macro_proyecciones_fmi_anual.csv": ("hecho_pais_macro_proyecciones_fmi", ["anio"],
                                              "FMI World Economic Outlook y Fiscal Monitor: años posteriores al "
                                              "último dato real de cada país y serie"),
}
# 30 KPI jurídicos y de Estado de derecho (estado_derecho/extraer_estado_derecho.py): archivo -> (tabla, clave, fuente)
TABLAS_PAIS_ESTADO_DERECHO = {
    "pais_jur_constitucional_normativo_anual.csv": ("hecho_pais_jur_constitucional", ["anio"],
                                                    "Comparative Constitutions Project v5 (texto constitucional), "
                                                    "V-Dem v16, BTI vía OWID y World Justice Project"),
    "pais_jur_judicial_procesal_anual.csv": ("hecho_pais_jur_judicial", ["anio"],
                                             "V-Dem v16, CCP v5, Freedom House (vía V-Dem), Banco Mundial (Doing "
                                             "Business 2004-2020 y Enterprise Surveys), ONU ODS 16.3.1 vía OWID, "
                                             "World Justice Project"),
    "pais_jur_civil_patrimonial_anual.csv": ("hecho_pais_jur_civil", ["anio"],
                                             "Banco Mundial (Doing Business 2004-2020, CPIA), V-Dem v16, CCP v5, "
                                             "ONU ODS 1.4.2 vía OWID, World Justice Project"),
    "pais_jur_administrativo_integridad_anual.csv": ("hecho_pais_jur_administrativo", ["anio"],
                                                     "V-Dem v16, CCP v5, Banco Mundial (Enterprise Surveys, CPIA), "
                                                     "Transparencia Internacional y ONU ODS 16 vía OWID, "
                                                     "World Justice Project, Open Budget Survey (IBP)"),
    "pais_jur_penal_garantias_anual.csv": ("hecho_pais_jur_penal", ["anio"],
                                           "World Prison Brief e ONU ODS 16 vía OWID, UNODC vía Banco Mundial, "
                                           "V-Dem v16, CCP v5, World Justice Project, OHCHR (ratificaciones)"),
    "pais_jur_derechos_humanos_anual.csv": ("hecho_pais_jur_derechos", ["anio"],
                                            "V-Dem v16 (incl. Digital Society Project), CCP v5, Freedom House, RSF, "
                                            "GANHRI (ODS 16.a.1), Banco Mundial WBL y ONU ODS vía OWID, World Justice Project, "
                                            "OHCHR (ratificaciones)"),
    "pais_jur_digital_internacional_anual.csv": ("hecho_pais_jur_digital", ["anio"],
                                                 "V-Dem v16 (Digital Society Project), CCP v5, OMPI vía Banco Mundial, "
                                                 "World Justice Project, OHCHR (ratificaciones), CIADI (casos)"),
}
ENTEROS_ESTADO_DERECHO = {"edad_constitucion_anios", "enmiendas_constitucionales_10a",
                          "reemplazos_constitucionales_30a", "patentes_residentes", "patentes_no_residentes",
                          "victimas_trata_detectadas", "n_legitimados_inconstitucionalidad",
                          "n_actores_aprueban_emergencia", "n_actores_nominacion_corte_suprema",
                          "n_actores_aprobacion_corte_suprema", "n_grupos_protegidos_constitucion",
                          "n_tratados_ddhh_ratificados", "n_tratados_ddhh_nucleo_ratificados",
                          "n_casos_ciadi_demandado", "n_casos_ciadi_demandado_10a"}
# 30 KPI logísticos, aduaneros y multimodales (logistica_excom/extraer_logistica_excom.py): archivo -> (tabla, clave, fuente)
TABLAS_PAIS_LOGISTICA = {
    "pais_logi_lpi_anual.csv": ("hecho_pais_logi_lpi", ["anio"],
                                "Banco Mundial, Logistics Performance Index (ediciones 2007-2023, fuente 66 y WDI)"),
    "pais_logi_aduanas_anual.csv": ("hecho_pais_logi_aduanas", ["anio"],
                                    "Banco Mundial: Doing Business, comercio transfronterizo (2006-2019) y "
                                    "Enterprise Surveys (aduana, licencias), Encuesta Global ONU de Facilitación "
                                    "del Comercio (2015-2025) y OMC, base del AFC (implementación de compromisos)"),
    "pais_logi_maritimo_anual.csv": ("hecho_pais_logi_maritimo", ["anio"],
                                     "UNCTAD vía Banco Mundial (LSCI, TEU), ITF/OCDE (contenedores, cabotaje), OCDE "
                                     "emisiones marítimas por AIS, CIA World Factbook (puertos, flota) y FMI "
                                     "PortWatch (escalas y toneladas por AIS, cuando su servidor responde)"),
    "pais_logi_aereo_anual.csv": ("hecho_pais_logi_aereo", ["anio"],
                                  "OACI vía Banco Mundial, OCDE emisiones de aviación y CIA World Factbook"),
    "pais_logi_terrestre_anual.csv": ("hecho_pais_logi_terrestre", ["anio"],
                                      "ITF/OCDE (red, t-km por modo, inversión y mantenimiento), UIC vía Banco "
                                      "Mundial, CIA World Factbook y Enterprise Surveys"),
    "pais_logi_seguridad_anual.csv": ("hecho_pais_logi_seguridad", ["anio"],
                                      "Banco Mundial Enterprise Surveys (robo, delito, cortes, certificación) y OIT "
                                      "ILOSTAT (huelgas en transporte y almacenamiento)"),
    "pais_logi_sostenibilidad_anual.csv": ("hecho_pais_logi_sostenibilidad", ["anio"],
                                           "EDGAR vía Banco Mundial (CO2 del transporte) y OCDE (RAEE, residuos "
                                           "municipales)"),
}
ENTEROS_LOGISTICA = {"lpi_general_puesto", "db_documentos_export_n", "db_documentos_import_n",
                     "trafico_contenedores_teu", "itf_contenedores_maritimos_teu", "itf_contenedores_ferroviarios_teu",
                     "puertos_total", "puertos_grandes_medianos", "puertos_terminal_petrolera",
                     "flota_mercante_buques", "flota_mercante_portacontenedores", "despegues_aerolineas_registradas",
                     "aeropuertos_n", "helipuertos_n", "huelgas_transporte_cantidad",
                     "huelgas_transporte_dias_no_trabajados"}
# 30 KPI urbanos y territoriales (desarrollo_urbano/extraer_desarrollo_urbano.py): archivo -> (tabla, clave, fuente)
TABLAS_PAIS_URBANO = {
    "pais_urb_normativa_permisos_anual.csv": ("hecho_pais_urb_normativa", ["anio"],
                                              "Banco Mundial: Doing Business, permisos de construcción y control de "
                                              "calidad de la edificación (2005-2019), Enterprise Surveys y PPI"),
    "pais_urb_servicios_infraestructura_anual.csv": ("hecho_pais_urb_servicios", ["anio"],
                                                     "Banco Mundial (OMS/UNICEF JMP, electricidad, Doing Business "
                                                     "SAIDI/SAIFI, Enterprise Surveys)"),
    "pais_urb_ods11_habitat_anual.csv": ("hecho_pais_urb_ods11", ["anio"],
                                         "ONU ODS 11 y 13.1.3 (ONU-Hábitat, UNDRR, UNESCO) vía Our World in Data"),
    "pais_urb_habitabilidad_europa_anual.csv": ("hecho_pais_urb_europa", ["anio"],
                                                "Eurostat EU-SILC por grado de urbanización (ciudades) y env_wasmun"),
    "pais_urb_forma_urbana_ghsl_anual.csv": ("hecho_pais_urb_forma", ["anio"],
                                             "Comisión Europea JRC, GHSL Urban Centre Database R2024A (11.422 centros "
                                             "urbanos agregados por país; años = épocas GHSL 1975-2025)"),
}
ENTEROS_URBANO = {"n_centros_urbanos", "poblacion_centros_urbanos"}
# 30 KPI agroecológicos y de soberanía alimentaria (agroecologia/extraer_agroecologia.py): archivo -> (tabla, clave,
# fuente)
TABLAS_PAIS_AGRO = {
    "pais_agro_suelo_tierra_anual.csv": ("hecho_pais_agro_suelo", ["anio"],
                                         "CNULD y FAO (ODS 15.3.1, 15.4.2, 2.4.1) y FAOSTAT vía Our World in Data, "
                                         "OCDE (erosión, CO2 de suelos agrícolas), Eurostat (erosión, cobertura "
                                         "invernal), Banco Mundial"),
    "pais_agro_agrobiodiversidad_anual.csv": ("hecho_pais_agro_biodiversidad", ["anio"],
                                              "FAOSTAT y ODS 2.5 y 15.6.1 vía Our World in Data, OCDE (aves "
                                              "agrícolas, transgénicos, estiércol), Eurostat (explotaciones mixtas)"),
    "pais_agro_insumos_nutrientes_anual.csv": ("hecho_pais_agro_insumos", ["anio"],
                                               "FAOSTAT vía Our World in Data, OCDE (balance de nutrientes, "
                                               "plaguicidas en aguas, apoyo a insumos), Eurostat (balance de "
                                               "nutrientes), AEMA, Lassaletta et al. (2014), West et al. (2014), "
                                               "Mulchandani et al. (2023)"),
    "pais_agro_agua_anual.csv": ("hecho_pais_agro_agua", ["anio"],
                                 "FAO AQUASTAT y ODS 6.4.2, 6.5.1, 6.6.1 y 15.1.2 vía Our World in Data, OCDE"),
    "pais_agro_alimentacion_anual.csv": ("hecho_pais_agro_alimentacion", ["anio"],
                                         "FAOSTAT (hojas de balance) y ODS 12.3.1 y 2.c.1 vía Our World in Data, "
                                         "Banco Mundial"),
    "pais_agro_rural_conocimiento_anual.csv": ("hecho_pais_agro_rural", ["anio"],
                                               "Lowder et al. (2016), FAO (ODS 2.3, 5.a, 2.a), Banco Mundial y "
                                               "ONU-Hábitat (ODS 1.4.2), OIT, Eurostat (edad de los jefes), OCDE "
                                               "(apoyo a la agricultura: PSE y GSSE), Wuepper et al. (2024)"),
    "pais_agro_clima_territorio_anual.csv": ("hecho_pais_agro_clima", ["anio"],
                                             "FAOSTAT y FAO FRA, Global Forest Watch, Singh y Persson (2026), "
                                             "Climate Watch, Global Carbon Budget, Crippa et al. (2021), "
                                             "PNUMA-WCMC, UICN vía Our World in Data; OCDE (energía en finca)"),
}
# 30 KPI industriales y manufactureros (industria_manufactura/extraer_industria.py): archivo -> (tabla, clave, fuente)
TABLAS_PAIS_INDUSTRIA = {
    "pais_ind_estructura_anual.csv": ("hecho_pais_ind_estructura", ["anio"],
                                      "Banco Mundial WDI (ONUDI: VAM y ramas; UN Comtrade: exportaciones por tipo), "
                                      "ODS 9.2.2 vía Our World in Data, OEC (ranking de complejidad)"),
    "pais_ind_cadenas_valor_anual.csv": ("hecho_pais_ind_cadenas", ["anio"],
                                         "OCDE TiVA edición 2026 (contenido nacional y participación en cadenas globales "
                                         "de la manufactura) y Enterprise Surveys del Banco Mundial"),
    "pais_ind_insumos_tecnologia_anual.csv": ("hecho_pais_ind_insumos", ["anio"],
                                              "UN Comtrade (bienes de capital SA 84/85/90, semiconductores, tierras "
                                              "raras, químicos básicos, metales especiales, bienes CBAM), OCDE "
                                              "(restricciones a la exportación de materias primas, MSTI), Banco "
                                              "Mundial (OMPI, propiedad intelectual, Enterprise Surveys)"),
    "pais_ind_capacidad_planta_anual.csv": ("hecho_pais_ind_capacidad", ["anio"],
                                            "Enterprise Surveys del Banco Mundial, Eurostat (encuesta de coyuntura "
                                            "industrial, uso de IA y robots), IFR vía Our World in Data"),
    "pais_ind_energia_ambiente_anual.csv": ("hecho_pais_ind_ambiente", ["anio"],
                                            "Eurostat (balances energéticos, uso circular de materiales, residuos), "
                                            "Our World in Data (AIE, FAO AQUASTAT, Global Carbon Budget, Banco "
                                            "Mundial precio del carbono, ODS 6.3.1, 9.4.1, 12.2.2, 12.5.1)"),
    "pais_ind_innovacion_anual.csv": ("hecho_pais_ind_innovacion", ["anio"],
                                      "OCDE (MSTI, encuesta de innovación INNOSTAT, apoyo fiscal a la I+D RDTAX) y "
                                      "Enterprise Surveys del Banco Mundial"),
    "pais_ind_tejido_capital_humano_anual.csv": ("hecho_pais_ind_tejido", ["anio"],
                                                 "OCDE (demografía empresarial SDBS), Eurostat (sbs_sc_ovw), OIT "
                                                 "ILOSTAT (empleo, horas, informalidad, ocupaciones y lesiones en "
                                                 "la manufactura), ODS 9.3 vía Our World in Data, Banco Mundial"),
}
ENTEROS_INDUSTRIA = {"restricciones_export_materias_primas_criticas_n", "disenos_industriales_residentes",
                     "disenos_industriales_no_residentes", "familias_patentes_triadicas",
                     "complejidad_economica_ranking_oec"}
# 30 KPI del sistema educativo (educacion_sistema/extraer_educacion_sistema.py): archivo -> (tabla, clave, fuente)
TABLAS_PAIS_EDUCACION_SISTEMA = {
    "pais_edu_aprendizajes_anual.csv": ("hecho_pais_edu_aprendizajes", ["anio"],
                                        "UNESCO UIS (ODS 4.1.1 nivel mínimo de competencia, ODS 4.4.1 competencias "
                                        "digitales) y Banco Mundial (EdStats: TIMSS, PIRLS, LLECE, PISA; pobreza de "
                                        "aprendizaje; puntaje armonizado del Índice de Capital Humano)"),
    "pais_edu_trayectorias_anual.csv": ("hecho_pais_edu_trayectorias", ["anio"],
                                        "UNESCO UIS (matrícula inicial, finalización ODS 4.1.2, supervivencia, "
                                        "sobreedad, no escolarización, repitencia, educación superior)"),
    "pais_edu_equidad_anual.csv": ("hecho_pais_edu_equidad", ["anio"],
                                   "UNESCO UIS (finalización y aprendizaje por quintil, ubicación, discapacidad y "
                                   "sexo; graduados STEM; matrícula privada)"),
    "pais_edu_docencia_anual.csv": ("hecho_pais_edu_docencia", ["anio"],
                                    "UNESCO UIS (docentes calificados ODS 4.c.1, alumnos por docente) y OCDE "
                                    "Education at a Glance (horas obligatorias de instrucción, tamaño de clase)"),
    "pais_edu_infraestructura_anual.csv": ("hecho_pais_edu_infraestructura", ["anio"],
                                           "UNESCO UIS (ODS 4.a.1: electricidad, agua, saneamiento, lavado de "
                                           "manos, internet y computadoras pedagógicas en las escuelas)"),
    "pais_edu_pertinencia_gobernanza_anual.csv": ("hecho_pais_edu_pertinencia", ["anio"],
                                                  "UNESCO UIS (ETP, ODS 4.3.3, ataques contra la educación, "
                                                  "evaluaciones nacionales aplicadas), OCDE (ETP dual) y Banco "
                                                  "Mundial (EdStats: acoso escolar ODS 4.a.2)"),
}
ENTEROS_EDUCACION_SISTEMA = {"ataques_contra_educacion", "evaluacion_nacional_grado_2_3_lectura",
                             "evaluacion_nacional_fin_primaria_lectura", "evaluacion_nacional_fin_primaria_matematica",
                             "evaluacion_nacional_fin_secundaria_baja_lectura",
                             "evaluacion_nacional_fin_secundaria_baja_matematica"}
# Documento "demographics" (datos_demograficos/extraer_datos_demograficos.py): archivo -> (tabla, clave extra, fuente)
TABLAS_PAIS_DEMOGRAFIA = {
    "pais_demografia_anual.csv": ("hecho_pais_demografia", ["anio"],
                                  "Banco Mundial (ONU WPP; UN IGME para mortalidad de menores de 5 y neonatal)"),
    "pais_ingreso_crecimiento_anual.csv": ("hecho_pais_ingreso_crecimiento", ["anio"],
                                           "Banco Mundial (cuentas nacionales) y Poverty and Inequality "
                                           "Platform (encuestas de hogares, US$ PPA 2021)"),
    "pais_sindicatos_anual.csv": ("hecho_pais_sindicatos", ["anio"],
                                  "OIT, ILOSTAT (relaciones laborales IRdata y ODS 8.8.2)"),
    "pais_consumo_bienes_anual.csv": ("hecho_pais_consumo_bienes", ["anio"],
                                      "Banco Mundial (UIT) y UN Comtrade (importaciones HS 8703 autos; "
                                      "851712/851713/851714 celulares)"),
    "pais_farmacia_anual.csv": ("hecho_pais_farmacia", ["anio"],
                                "OMS, National Health Workforce Accounts (HWF_0014, HWF_0015)"),
    "pais_conflictos_anual.csv": ("hecho_pais_conflictos", ["anio"],
                                  "UCDP (Uppsala) vía Our World in Data; cada conflicto cuenta en el país donde ocurre"),
    "pais_multimillonarios_anual.csv": ("hecho_pais_multimillonarios", ["anio"],
                                        "Forbes, lista anual de multimillonarios, vía Wikipedia (List of countries "
                                        "by number of billionaires)"),
}
TABLAS_SUBDIVISION_NUEVAS = {
    "subdivision_deuda_anual.csv": ("hecho_subdivision_financiero", ["anio"],
                                    "Coordinación Fiscal Provincial, stock al 31-12 y servicios devengados"),
    "subdivision_finanzas_publicas_anual.csv": ("hecho_subdivision_finanzas_publicas", ["anio"],
                                                "Coordinación Fiscal Provincial, esquema Ahorro-Inversión-Financiamiento"),
    "subdivision_emisiones_anual.csv": ("hecho_subdivision_ambiental", ["anio"],
                                        "OCDE, emisiones regionales (TL2) de 6 países de América Latina"),
    "subdivision_internet_anual.csv": ("hecho_subdivision_tecnologia", ["anio"],
                                       "ENACOM, accesos a internet fijo (último trimestre del año)"),
}
# Columnas que en el CSV quedan como decimales por los vacíos pero son conteos o 0/1
ENTEROS = ("es_", "saldo_", "medallas_", "atletas_", "personas_", "muertes_", "veto_", "avad_total", "spread_embi_meses",
           "internet_fijo_trimestre", "decada_censal", "n_conflictos_", "n_violencia_", "multimillonarios_",
           "importaciones_autos_unidades", "importaciones_celulares_unidades", "farmaceuticos_total")


# Conteos de demografia_poblacional/ (nombres exactos: "refugiados_acogidos_x1000" no es un conteo)
ENTEROS_DEMOG_POBLACIONAL = {"stock_inmigrantes", "refugiados_acogidos", "refugiados_originarios",
                             "desplazados_internos_conflicto", "nuevos_desplazamientos_conflicto",
                             "nuevos_desplazamientos_desastres", "poblacion_rural", "emigrantes", "poblacion_proyectada",
                             "poblacion_0_14_proyectada", "poblacion_15_64_proyectada", "poblacion_65_mas_proyectada"}
# población de las variantes de WPP 2024 (alta, baja, intervalos 80/95 %, momentum...)
ENTEROS_DEMOG_POBLACIONAL |= {f"poblacion_proyectada_{v}" for v in (
    "alta", "baja", "ic80_inferior", "ic80_superior", "ic95_inferior", "ic95_superior", "fecundidad_constante", "migracion_cero", "sin_cambios", "momentum")}
ENTEROS_DEMOG_POBLACIONAL |= ENTEROS_SALUD_EPI  # conteos de salud_epidemiologica/
ENTEROS_DEMOG_POBLACIONAL |= ENTEROS_ESTADO_DERECHO  # conteos de estado_derecho/
ENTEROS_DEMOG_POBLACIONAL |= ENTEROS_LOGISTICA  # conteos de logistica_excom/
ENTEROS_DEMOG_POBLACIONAL |= ENTEROS_URBANO  # conteos de desarrollo_urbano/
ENTEROS_DEMOG_POBLACIONAL |= ENTEROS_INDUSTRIA  # conteos y ranking de industria_manufactura/
ENTEROS_DEMOG_POBLACIONAL |= ENTEROS_EDUCACION_SISTEMA  # conteos de educacion_sistema/


def enteros(d):
    for c in d.columns:
        if (c.startswith(ENTEROS) or c in ENTEROS_DEMOG_POBLACIONAL) and pd.api.types.is_float_dtype(d[c]):
            d[c] = d[c].round().astype("Int64")
    return d


def leer_subdivisiones_nuevas(sub):
    id_sub = dict(zip(sub.codigo, sub.subdivision_id))
    hechos = {}
    for archivo, (tabla, clave, _) in TABLAS_SUBDIVISION_NUEVAS.items():
        d = enteros(pd.read_csv(NUEVAS / archivo))
        faltan = set(d.subdivision_iso) - set(id_sub)
        assert not faltan, (archivo, faltan)
        d.insert(0, "subdivision_id", d.pop("subdivision_iso").map(id_sub))
        assert not d.duplicated(["subdivision_id"] + clave).any(), tabla
        hechos[tabla] = (d, ["subdivision_id"] + clave)
    return hechos


def leer_provincias(sub):
    id_sub = dict(zip(sub.codigo, sub.subdivision_id))
    hechos, extra = {}, {}
    for archivo, (tabla, clave, renombres) in TABLAS_PROVINCIA.items():
        d = pd.read_csv(PROV / archivo)
        faltan = set(d.provincia_iso) - set(id_sub)
        assert not faltan, (archivo, faltan)
        d.insert(0, "subdivision_id", d.provincia_iso.map(id_sub))
        d = d.drop(columns=["provincia_iso", "provincia"]).rename(columns=renombres)
        d.columns = [snake(c) for c in d.columns]
        if tabla == "hecho_subdivision_canastas":
            # la región ya está en dim_subdivision: se controla y se borra la copia
            region = sub.set_index("subdivision_id").region_subnacional_id.map(REGION_EPH)
            assert (d.subdivision_id.map(region) == d.region).all()
            d = d.drop(columns="region")
        if tabla == "hecho_subdivision_vab_rama":
            extra["dim_rama_cepal"] = (d[["rama_nro", "rama", "grupo"]].drop_duplicates()
                                       .sort_values("rama_nro").rename(columns={"grupo": "grupo_sector"}))
            assert extra["dim_rama_cepal"].rama_nro.is_unique
            d = d.drop(columns=["rama", "grupo"])
        assert not d.duplicated(["subdivision_id"] + clave).any(), tabla
        hechos[tabla] = (d, ["subdivision_id"] + clave)
    return hechos, extra


def leer_paises(pais):
    id_de = dict(zip(pais.iso3, pais.pais_id))
    hechos, extra = {}, {}

    panel = pd.read_csv(ETL / "datos_procesados" / "paises_anual.csv")
    # paso3_dimensiones_nuevas.py copia al panel las columnas de las dimensiones nuevas para quien use el CSV;
    # en la base viven solo en sus tablas: se apartan acá y se controla abajo que coincidan
    de_tablas_nuevas = {c for a, (_, clave, _) in TABLAS_PAIS_NUEVAS.items() if clave == ["anio"]
                        for c in pd.read_csv(NUEVAS / a, nrows=0).columns if c not in ("iso3", "anio")}
    de_tablas_nuevas |= {c for a in TABLAS_PAIS_DEMOGRAFIA if (DEMO / a).exists()
                         for c in pd.read_csv(DEMO / a, nrows=0).columns if c not in ("iso3", "anio")}
    de_tablas_nuevas |= {c for a in TABLAS_PAIS_DEMOG_POBLACIONAL if (DEMOG_POB / a).exists()
                         for c in pd.read_csv(DEMOG_POB / a, nrows=0).columns if c not in ("iso3", "anio")}
    de_tablas_nuevas |= {c for a in TABLAS_PAIS_SALUD_EPI if (SALUD_EPI / a).exists()
                         for c in pd.read_csv(SALUD_EPI / a, nrows=0).columns if c not in ("iso3", "anio")}
    de_tablas_nuevas |= {c for a in TABLAS_PAIS_ESTADO_DERECHO if (ESTADO_DERECHO / a).exists()
                         for c in pd.read_csv(ESTADO_DERECHO / a, nrows=0).columns if c not in ("iso3", "anio")}
    de_tablas_nuevas |= {c for a in TABLAS_PAIS_MACRO if (MACRO / a).exists()
                         for c in pd.read_csv(MACRO / a, nrows=0).columns if c not in ("iso3", "anio")}
    de_tablas_nuevas |= {c for a in TABLAS_PAIS_LOGISTICA if (LOGISTICA / a).exists()
                         for c in pd.read_csv(LOGISTICA / a, nrows=0).columns if c not in ("iso3", "anio")}
    de_tablas_nuevas |= {c for a in TABLAS_PAIS_URBANO if (DESARROLLO_URBANO / a).exists()
                         for c in pd.read_csv(DESARROLLO_URBANO / a, nrows=0).columns if c not in ("iso3", "anio")}
    de_tablas_nuevas |= {c for a in TABLAS_PAIS_AGRO if (AGROECOLOGIA / a).exists()
                         for c in pd.read_csv(AGROECOLOGIA / a, nrows=0).columns if c not in ("iso3", "anio")}
    de_tablas_nuevas |= {c for a in TABLAS_PAIS_INDUSTRIA if (INDUSTRIA / a).exists()
                         for c in pd.read_csv(INDUSTRIA / a, nrows=0).columns if c not in ("iso3", "anio")}
    de_tablas_nuevas |= {c for a in TABLAS_PAIS_EDUCACION_SISTEMA if (EDUCACION_SISTEMA / a).exists()
                         for c in pd.read_csv(EDUCACION_SISTEMA / a, nrows=0).columns if c not in ("iso3", "anio")}
    copias = panel[["iso3", "anio"] + [c for c in panel.columns if c in de_tablas_nuevas]]
    panel = panel.drop(columns=copias.columns[2:])
    # el paso 3 también copia el suicidio de la OMS en formato ancho; en la base vive en hecho_pais_suicidio
    panel = panel.drop(columns=[c for c in panel.columns
                                if c.startswith(("suicidio_estandarizado_", "suicidio_crudo_oms_"))])
    vacias = [c for c in panel.columns if panel[c].isna().all()]  # p. ej. felicidad_fuente
    panel = panel.drop(columns=["pais", "region", "nivel_ingreso"] + vacias)
    panel.insert(0, "pais_id", panel.pop("iso3").map(id_de))
    hechos["hecho_pais_anual"] = (panel, ["pais_id", "anio"])
    extra["columnas_vacias_descartadas"] = vacias

    # Membresías: catálogo de organizaciones + relación país-organización
    mem = pd.read_csv(ALI / "membresias_organizaciones.csv")
    org = (mem[["organizacion", "organizacion_nombre", "tipo"]].drop_duplicates()
           .rename(columns={"organizacion": "organizacion_codigo", "organizacion_nombre": "nombre"}))
    assert org.organizacion_codigo.is_unique
    extra["dim_organizacion"] = org.sort_values("organizacion_codigo")
    rel = mem.drop(columns=["pais", "organizacion_nombre", "tipo", "en_panel"]).rename(
        columns={"organizacion": "organizacion_codigo"})
    rel.insert(0, "pais_id", rel.pop("iso3").map(id_de))
    hechos["rel_pais_organizacion"] = (rel, ["pais_id", "organizacion_codigo", "anio_ingreso"])

    # Tratados: los datos del acuerdo van a su catálogo; el año de adhesión de cada país, a la relación
    tra = pd.read_csv(ALI / "tratados_comerciales_pais.csv")
    acu = (tra[["acuerdo_id", "acuerdo", "tipo", "region", "listado_omc"]].drop_duplicates()
           .rename(columns={"acuerdo": "nombre", "region": "region_acuerdo"}))
    assert acu.acuerdo_id.is_unique
    extra["dim_acuerdo_comercial"] = acu.sort_values("acuerdo_id")
    rel = tra[["iso3", "acuerdo_id", "via", "anio_firma", "anio_entrada_vigor", "anio_salida"]].copy()
    rel.insert(0, "pais_id", rel.pop("iso3").map(id_de))
    hechos["rel_pais_acuerdo_comercial"] = (rel, ["pais_id", "acuerdo_id"])

    dia = pd.read_csv(ALI / "alianzas_militares_diadas.csv").drop(columns=["pais_a", "pais_b"])
    dia.insert(0, "pais_a_id", dia.pop("iso3_a").map(id_de))
    dia.insert(1, "pais_b_id", dia.pop("iso3_b").map(id_de))
    hechos["rel_alianza_militar_anual"] = (dia, ["pais_a_id", "pais_b_id", "anio"])

    # Del país-año de alianzas guardamos solo lo que NO se puede recalcular desde las membresías
    ali = pd.read_csv(ALI / "alianzas_pais_anual.csv")
    extra["alianzas_pais_anual_original"] = ali
    propios = ["n_igos_cow_total", "n_acuerdos_comerciales_en_vigor", "n_aliados_defensa",
               "n_aliados_cualquier_pacto"]
    rel_anual = ali[["iso3", "anio"] + propios].copy()
    rel_anual.insert(0, "pais_id", rel_anual.pop("iso3").map(id_de))
    hechos["hecho_pais_relaciones_anual"] = (rel_anual, ["pais_id", "anio"])

    # CIA World Factbook: foto del 22-01-2026. La clave lleva codigo_gec porque Palestina son dos
    # entidades en el Factbook (Cisjordania "we" y Gaza "gz")
    a_id = lambda serie: serie.map(id_de).astype("Int64")  # noqa: E731
    perfil = pd.read_csv(FB / "factbook_perfil_pais.csv", **LEER)
    perfil.insert(0, "pais_id", a_id(perfil.pop("iso3")))
    perfil = perfil.astype({"edad_minima_voto": "Int64", "es_voto_obligatorio": "Int64"})
    hechos["hecho_pais_perfil_factbook"] = (perfil, ["pais_id", "codigo_gec"])
    fro = pd.read_csv(FB / "factbook_fronteras.csv", **LEER)
    fro.insert(0, "pais_id", a_id(fro.pop("iso3")))
    fro.insert(2, "vecino_pais_id", a_id(fro.pop("vecino_iso3")))
    hechos["rel_pais_frontera"] = (fro, ["pais_id", "codigo_gec", "vecino_nombre_factbook"])
    com = pd.read_csv(FB / "factbook_composicion.csv", **LEER)
    com.insert(0, "pais_id", a_id(com.pop("iso3")))
    com = com.astype({"es_cota_superior": "Int64", "es_oficial": "Int64"})
    hechos["rel_pais_composicion"] = (com, ["pais_id", "codigo_gec", "dimension", "orden"])
    soc = pd.read_csv(FB / "factbook_socios_comerciales.csv", **LEER)
    soc.insert(0, "pais_id", a_id(soc.pop("iso3")))
    soc.insert(5, "socio_pais_id", a_id(soc.pop("socio_iso3")))
    hechos["rel_pais_socio_comercial"] = (soc, ["pais_id", "codigo_gec", "flujo", "rango"])
    assert fro.vecino_pais_id.notna().all() and soc.socio_pais_id.notna().all()

    for archivo, (tabla, clave, _) in ({NUEVAS / a: v for a, v in TABLAS_PAIS_NUEVAS.items()}
                                       | {SOCIALES / a: v for a, v in TABLAS_PAIS_SOCIALES.items()}
                                       | {METRO / a: v for a, v in TABLAS_PAIS_METRO.items()
                                          if (METRO / a).exists()}
                                       | {DEMO / a: v for a, v in TABLAS_PAIS_DEMOGRAFIA.items()
                                          if (DEMO / a).exists()}
                                       | {DEMOG_POB / a: v for a, v in TABLAS_PAIS_DEMOG_POBLACIONAL.items()
                                          if (DEMOG_POB / a).exists()}
                                       | {SALUD_EPI / a: v for a, v in TABLAS_PAIS_SALUD_EPI.items()
                                          if (SALUD_EPI / a).exists()}
                                       | {ESTADO_DERECHO / a: v for a, v in TABLAS_PAIS_ESTADO_DERECHO.items()
                                          if (ESTADO_DERECHO / a).exists()}
                                       | {MACRO / a: v for a, v in TABLAS_PAIS_MACRO.items()
                                          if (MACRO / a).exists()}
                                       | {LOGISTICA / a: v for a, v in TABLAS_PAIS_LOGISTICA.items()
                                          if (LOGISTICA / a).exists()}
                                       | {DESARROLLO_URBANO / a: v for a, v in TABLAS_PAIS_URBANO.items()
                                          if (DESARROLLO_URBANO / a).exists()}
                                       | {AGROECOLOGIA / a: v for a, v in TABLAS_PAIS_AGRO.items()
                                          if (AGROECOLOGIA / a).exists()}
                                       | {INDUSTRIA / a: v for a, v in TABLAS_PAIS_INDUSTRIA.items()
                                          if (INDUSTRIA / a).exists()}
                                       | {EDUCACION_SISTEMA / a: v for a, v in TABLAS_PAIS_EDUCACION_SISTEMA.items()
                                          if (EDUCACION_SISTEMA / a).exists()}).items():
        d = enteros(pd.read_csv(archivo))
        faltan = set(d.iso3) - set(id_de)
        assert not faltan, (archivo, faltan)
        d.insert(0, "pais_id", d.pop("iso3").map(id_de))
        hechos[tabla] = (d, ["pais_id"] + clave)

    for archivo, (tabla, clave, _, nombres) in TABLAS_PAIS_SUICIDIO.items():
        d = pd.read_csv(SUICIDIO / archivo).drop(columns=["nombre_es", "region_bm_es"]).rename(columns=nombres)
        faltan = set(d.iso3) - set(id_de)
        assert not faltan, (archivo, faltan)
        d.insert(0, "pais_id", d.pop("iso3").map(id_de))
        hechos[tabla] = (d, ["pais_id"] + clave)

    copias = copias.assign(pais_id=copias.iso3.map(id_de)).drop(columns="iso3")
    for archivo, (tabla, clave, _) in (TABLAS_PAIS_NUEVAS | TABLAS_PAIS_DEMOGRAFIA
                                       | TABLAS_PAIS_DEMOG_POBLACIONAL | TABLAS_PAIS_SALUD_EPI
                                       | TABLAS_PAIS_ESTADO_DERECHO | TABLAS_PAIS_MACRO | TABLAS_PAIS_LOGISTICA
                                       | TABLAS_PAIS_URBANO | TABLAS_PAIS_AGRO | TABLAS_PAIS_INDUSTRIA
                                       | TABLAS_PAIS_EDUCACION_SISTEMA).items():
        if tabla not in hechos:
            continue
        d = hechos[tabla][0]
        cols = [c for c in d.columns if c in copias.columns and c not in ("pais_id", "anio")]
        if not cols:
            continue
        m = copias[["pais_id", "anio"] + cols].merge(d[["pais_id", "anio"] + cols], on=["pais_id", "anio"],
                                                     how="left", suffixes=("", "_tabla"))
        for c in cols:
            if not pd.api.types.is_numeric_dtype(d[c]):
                assert (m[c].isna() & m[f"{c}_tabla"].isna() | (m[c] == m[f"{c}_tabla"])).all(), (tabla, c)
                continue
            a, b = m[c].astype(float), m[f"{c}_tabla"].astype(float)
            assert ((a.isna() & b.isna()) | ((a - b).abs() <= 1e-9 * (1 + b.abs()))).all(), (tabla, c)
    extra["columnas_panel_en_tablas_nuevas"] = len(copias.columns) - 2

    for tabla, (d, clave) in hechos.items():
        for c in clave:
            assert d[c].notna().all(), (tabla, c)
        assert not d.duplicated(clave).any(), tabla
    return hechos, extra


# ---------------------------------------------------------------------------
# 3. Escritura en SQLite con claves primarias y foráneas
# ---------------------------------------------------------------------------
def tipo_sql(serie):
    if pd.api.types.is_bool_dtype(serie) or pd.api.types.is_integer_dtype(serie):
        return "INTEGER"
    if pd.api.types.is_float_dtype(serie):
        no_nulos = serie.dropna()
        return "INTEGER" if len(no_nulos) and (no_nulos == no_nulos.round()).all() and serie.name.startswith(
            ("anio", "n_", "rama_nro")) else "REAL"
    return "TEXT"


FK = {
    "pais_id": "dim_pais(pais_id)", "pais_a_id": "dim_pais(pais_id)", "pais_b_id": "dim_pais(pais_id)",
    "vecino_pais_id": "dim_pais(pais_id)", "socio_pais_id": "dim_pais(pais_id)",
    "subdivision_id": "dim_subdivision(subdivision_id)", "rama_nro": "dim_rama_cepal(rama_nro)",
    "organizacion_codigo": "dim_organizacion(organizacion_codigo)",
    "acuerdo_id": "dim_acuerdo_comercial(acuerdo_id)",
}

DDL_DIMENSIONES = """
CREATE TABLE dim_region_geografica (       -- jerarquía M49 de la ONU: continente > subregión > región intermedia
    region_geografica_id INTEGER PRIMARY KEY,   -- código M49 (19 = América, 419 = América Latina y el Caribe...)
    nombre_es            TEXT NOT NULL,
    nombre_en            TEXT NOT NULL,
    nivel                INTEGER NOT NULL CHECK (nivel IN (1, 2, 3)),
    region_padre_id      INTEGER REFERENCES dim_region_geografica(region_geografica_id)
);
CREATE TABLE dim_region_bm (               -- regiones del Banco Mundial
    region_bm_codigo TEXT PRIMARY KEY,     -- LCN, ECS, ...
    nombre_en        TEXT NOT NULL,
    nombre_es        TEXT NOT NULL
);
CREATE TABLE dim_nivel_ingreso (           -- clasificación vigente del Banco Mundial
    nivel_ingreso_codigo TEXT PRIMARY KEY, -- LIC, LMC, UMC, HIC
    nombre_en            TEXT NOT NULL,
    nombre_es            TEXT NOT NULL,
    orden                INTEGER NOT NULL UNIQUE
);
CREATE TABLE dim_pais (
    pais_id               INTEGER PRIMARY KEY,   -- = ISO 3166-1 numérico (901 Kosovo, 902 Islas del Canal)
    iso3                  TEXT NOT NULL UNIQUE CHECK (length(iso3) IN (3, 4)),  -- 4: código propio (MALV)
    iso2                  TEXT NOT NULL UNIQUE CHECK (length(iso2) = 2),
    iso_numerico          TEXT UNIQUE,           -- '032'; NULL si no es ISO
    codigo_banco_mundial  TEXT UNIQUE,           -- NULL si el BM no publica datos del territorio
    nombre_es             TEXT NOT NULL,
    nombre_en             TEXT NOT NULL,
    nombre_oficial_en     TEXT NOT NULL,
    nombre_es_banco_mundial TEXT,
    region_geografica_id  INTEGER REFERENCES dim_region_geografica(region_geografica_id),
    region_bm_codigo      TEXT REFERENCES dim_region_bm(region_bm_codigo),
    nivel_ingreso_codigo  TEXT REFERENCES dim_nivel_ingreso(nivel_ingreso_codigo),
    capital               TEXT,
    latitud_capital       REAL,
    longitud_capital      REAL,
    tipo_entidad          TEXT NOT NULL,
    es_miembro_onu        INTEGER NOT NULL CHECK (es_miembro_onu IN (0, 1)),
    pais_soberano_id      INTEGER REFERENCES dim_pais(pais_id),
    en_panel_bm           INTEGER NOT NULL CHECK (en_panel_bm IN (0, 1))
);
CREATE TABLE dim_region_subnacional (      -- agrupaciones de provincias (regiones EPH del INDEC)
    region_subnacional_id INTEGER PRIMARY KEY,   -- código de región de la EPH
    pais_id               INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    sistema               TEXT NOT NULL,
    nombre                TEXT NOT NULL,
    UNIQUE (pais_id, sistema, nombre)
);
CREATE TABLE dim_subdivision (             -- provincias, estados, regiones... (ISO 3166-2)
    subdivision_id        INTEGER PRIMARY KEY,
    pais_id               INTEGER NOT NULL REFERENCES dim_pais(pais_id),     -- relación 1:N
    codigo                TEXT NOT NULL UNIQUE,  -- 'AR-B' (ISO 3166-2)
    nombre                TEXT NOT NULL,         -- nombre corto, el mismo que usan las tablas del proyecto
    nombre_iso            TEXT,                  -- nombre oficial ISO, en el idioma local
    nombre_es             TEXT,                  -- etiqueta de Wikidata en español
    nombre_en             TEXT,
    tipo_iso              TEXT,
    tipo_es               TEXT,
    nivel                 INTEGER NOT NULL CHECK (nivel >= 1),          -- hoy solo primer nivel
    subdivision_padre_id  INTEGER REFERENCES dim_subdivision(subdivision_id),
    region_subnacional_id INTEGER REFERENCES dim_region_subnacional(region_subnacional_id),
    latitud               REAL,
    longitud              REAL,
    wikidata_id           TEXT,
    es_iso_3166_2         INTEGER NOT NULL CHECK (es_iso_3166_2 IN (0, 1)),
    pais_equivalente_id   INTEGER REFERENCES dim_pais(pais_id)  -- US-PR -> PRI: no sumar dos veces
);
CREATE TABLE pais_equivalencia (           -- cómo llama cada fuente a cada país
    pais_id INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    sistema TEXT NOT NULL,
    tipo    TEXT NOT NULL CHECK (tipo IN ('codigo', 'nombre')),
    valor   TEXT NOT NULL,
    PRIMARY KEY (sistema, valor)
);
CREATE TABLE subdivision_equivalencia (
    subdivision_id INTEGER NOT NULL REFERENCES dim_subdivision(subdivision_id),
    sistema        TEXT NOT NULL,
    tipo           TEXT NOT NULL CHECK (tipo IN ('codigo', 'nombre')),
    valor          TEXT NOT NULL,
    PRIMARY KEY (sistema, valor)
);
CREATE TABLE rel_reclamo_territorial (
    pais_id                    INTEGER NOT NULL REFERENCES dim_pais(pais_id),      -- territorio
    pais_reclamante_id         INTEGER NOT NULL REFERENCES dim_pais(pais_id),
    subdivision_reclamante_id  INTEGER REFERENCES dim_subdivision(subdivision_id),
    descripcion                TEXT NOT NULL,
    PRIMARY KEY (pais_id, pais_reclamante_id)
);
CREATE TABLE dim_organizacion (
    organizacion_codigo TEXT PRIMARY KEY,  -- 'MERCOSUR', 'OTAN', ...
    nombre              TEXT NOT NULL,
    tipo                TEXT NOT NULL
);
CREATE TABLE dim_acuerdo_comercial (
    acuerdo_id     INTEGER PRIMARY KEY,    -- número DESTA
    nombre         TEXT NOT NULL,
    tipo           TEXT,
    region_acuerdo TEXT,
    listado_omc    INTEGER
);
CREATE TABLE dim_rama_cepal (
    rama_nro     INTEGER PRIMARY KEY,
    rama         TEXT NOT NULL,
    grupo_sector TEXT NOT NULL
);
CREATE TABLE ref_catalogo_tabla (
    tabla        TEXT PRIMARY KEY,
    tipo         TEXT NOT NULL,
    grano        TEXT NOT NULL,
    fuente       TEXT,
    archivo_origen TEXT,
    filas        INTEGER,
    anio_min     INTEGER,
    anio_max     INTEGER
);
CREATE TABLE ref_diccionario_columna (
    tabla    TEXT NOT NULL REFERENCES ref_catalogo_tabla(tabla),
    columna  TEXT NOT NULL,
    tipo_sql TEXT NOT NULL,
    unidad   TEXT,
    pct_nulos REAL,
    PRIMARY KEY (tabla, columna)
);
"""


GRANO_DIM = {
    "dim_region_geografica": "region_geografica_id (código M49)", "dim_region_bm": "region_bm_codigo",
    "dim_nivel_ingreso": "nivel_ingreso_codigo", "dim_pais": "pais_id (también único: iso3, iso2)",
    "dim_region_subnacional": "region_subnacional_id", "dim_subdivision": "subdivision_id (también único: codigo)",
    "pais_equivalencia": "sistema, valor", "subdivision_equivalencia": "sistema, valor",
    "rel_reclamo_territorial": "pais_id, pais_reclamante_id", "dim_organizacion": "organizacion_codigo",
    "dim_acuerdo_comercial": "acuerdo_id", "dim_rama_cepal": "rama_nro",
}


def ddl_hecho(tabla, d, clave):
    lineas = []
    for c in d.columns:
        linea = f"    {c} {tipo_sql(d[c])}"
        if c in clave:
            linea += " NOT NULL"
        if c in FK:
            linea += f" REFERENCES {FK[c]}"
        lineas.append(linea)
    lineas.append(f"    PRIMARY KEY ({', '.join(clave)})")
    if tabla == "rel_alianza_militar_anual":
        lineas.append("    CHECK (pais_a_id <> pais_b_id)")
    return f"CREATE TABLE {tabla} (\n" + ",\n".join(lineas) + "\n);"


def insertar(con, tabla, d):
    d = d.astype(object).where(d.notna(), None)
    marcas = ", ".join("?" * len(d.columns))
    con.executemany(f"INSERT INTO {tabla} ({', '.join(d.columns)}) VALUES ({marcas})",
                    d.itertuples(index=False, name=None))


UNIDADES = [  # sufijo -> unidad (se usa la primera que coincide)
    ("_por_1000_nacidos", "por 1.000 nacidos vivos"), ("_hijos_por_mujer", "hijos por mujer"),
    ("_0_10", "índice 0-10"), ("_usd_constantes_2015", "US$ constantes de 2015"),
    ("_miles_personas", "miles de personas"), ("_usd_ppa_millones", "millones de US$ PPA"),
    ("_lcu_millones", "millones de moneda local"), ("_anios", "años"), ("_pct_gasto_publico", "% del gasto público"),
    ("_pct_pib", "% del PIB"), ("_pct_pbg_estimado", "% del PBG (estimado)"), ("_pct", "%"),
    ("_x1000", "por 1.000 hab."), ("_x100k", "por 100.000 hab."), ("_cada_1000_hab", "por 1.000 hab."),
    ("_cada_10000_hab", "por 10.000 hab."), ("_mill_pesos_2004", "millones de $ de 2004"),
    ("_mill_pesos", "millones de $ corrientes"), ("_pesos_2024", "$ de 2024"), ("_pesos_2004", "$ de 2004"),
    ("_pesos", "$ corrientes"), ("_usd_mes", "US$ por mes"), ("_usd", "US$"), ("_lcu_dia", "moneda local por día"),
    ("_lcu_mes", "moneda local por mes"), ("_lcu", "moneda local"), ("_ppa_dia", "US$ PPA por día"),
    ("_ppa", "US$ PPA"), ("_ha", "hectáreas"), ("_tn", "toneladas"), ("_kg_ha", "kg por hectárea"),
    ("_m3", "m³"), ("_miles_m3", "miles de m³"), ("_c", "°C"), ("_km2", "km²"), ("_por_millon_hab", "por millón de hab."), ("_km", "km"),
    ("_m", "metros"), ("_mtco2e", "millones de t de CO2 equivalente"), ("_tco2e", "t de CO2 equivalente"),
    ("_pb", "puntos básicos"), ("_x100_hogares", "por 100 hogares"), ("_x100_hab", "por 100 hab."),
    ("_x100", "por 100 hab."), ("_0_100", "índice 0-100"), ("_0_1", "índice 0-1"),
]


def unidad(columna):
    for sufijo, u in UNIDADES:
        if columna.endswith(sufijo) or f"{sufijo}_" in columna:
            return u
    if columna.startswith(("pct_", "participacion")):
        return "%" if columna.startswith("pct_") else "proporción (0-1)"
    if columna.startswith(("latitud", "longitud")):
        return "grados decimales"
    if columna.startswith(("miembro_", "es_", "en_")):
        return "0/1"
    return None


VISTAS = """
CREATE VIEW v_pais AS
SELECT p.pais_id, p.iso3, p.iso2, p.iso_numerico, p.nombre_es, p.nombre_en, p.nombre_oficial_en,
       COALESCE(r1.nombre_es, r2.nombre_es, r3.nombre_es) AS continente,
       CASE WHEN r3.nivel = 2 THEN r3.nombre_es WHEN r2.nivel = 2 THEN r2.nombre_es END AS subregion,
       CASE WHEN r3.nivel = 3 THEN r3.nombre_es END AS region_intermedia,
       b.nombre_es AS region_bm, i.nombre_es AS nivel_ingreso, p.capital, p.latitud_capital, p.longitud_capital,
       p.tipo_entidad, p.es_miembro_onu, s.iso3 AS soberano_iso3, p.en_panel_bm,
       (SELECT COUNT(*) FROM dim_subdivision d WHERE d.pais_id = p.pais_id AND d.nivel = 1 AND d.es_iso_3166_2 = 1) AS n_subdivisiones_nivel1
FROM dim_pais p
LEFT JOIN dim_region_geografica r3 ON r3.region_geografica_id = p.region_geografica_id
LEFT JOIN dim_region_geografica r2 ON r2.region_geografica_id = r3.region_padre_id
LEFT JOIN dim_region_geografica r1 ON r1.region_geografica_id = r2.region_padre_id
LEFT JOIN dim_region_bm b ON b.region_bm_codigo = p.region_bm_codigo
LEFT JOIN dim_nivel_ingreso i ON i.nivel_ingreso_codigo = p.nivel_ingreso_codigo
LEFT JOIN dim_pais s ON s.pais_id = p.pais_soberano_id;

CREATE VIEW v_subdivision AS
SELECT d.subdivision_id, p.iso3, p.nombre_es AS pais, d.codigo, d.nombre, d.nombre_es, d.tipo_es, d.nivel,
       padre.codigo AS codigo_padre, r.nombre AS region_subnacional, d.latitud, d.longitud,
       d.es_iso_3166_2, eq.iso3 AS tambien_es_pais_iso3
FROM dim_subdivision d
JOIN dim_pais p ON p.pais_id = d.pais_id
LEFT JOIN dim_subdivision padre ON padre.subdivision_id = d.subdivision_padre_id
LEFT JOIN dim_region_subnacional r ON r.region_subnacional_id = d.region_subnacional_id
LEFT JOIN dim_pais eq ON eq.pais_id = d.pais_equivalente_id;

-- Membresía por año (formato largo) recalculada desde los episodios: reemplaza las 48 columnas miembro_*
CREATE VIEW v_pais_membresia_anual AS
WITH RECURSIVE anios(anio) AS (SELECT 1945 UNION ALL SELECT anio + 1 FROM anios WHERE anio < CAST(strftime('%Y', 'now') AS INTEGER))
SELECT m.pais_id, a.anio, m.organizacion_codigo, o.tipo, m.estado
FROM rel_pais_organizacion m
JOIN dim_organizacion o ON o.organizacion_codigo = m.organizacion_codigo
JOIN anios a ON a.anio >= m.anio_ingreso AND (m.anio_salida IS NULL OR a.anio < m.anio_salida);

CREATE VIEW v_vab_provincia_grupo AS
SELECT v.subdivision_id, v.anio, v.estado_dato, r.grupo_sector,
       SUM(v.vab_mill_pesos_2004) AS vab_mill_pesos_2004,
       ROUND(SUM(v.participacion_en_provincia), 4) AS participacion_en_provincia
FROM hecho_subdivision_vab_rama v JOIN dim_rama_cepal r ON r.rama_nro = v.rama_nro
GROUP BY v.subdivision_id, v.anio, v.estado_dato, r.grupo_sector;

-- Control de coherencia: la suma de las provincias contra el dato nacional del Banco Mundial
CREATE VIEW v_control_poblacion_pais_vs_subdivisiones AS
SELECT p.iso3, h.anio, h.poblacion AS poblacion_banco_mundial, SUM(s.habitantes) AS suma_subdivisiones,
       ROUND(100.0 * SUM(s.habitantes) / h.poblacion - 100, 2) AS diferencia_pct
FROM hecho_subdivision_poblacion s
JOIN dim_subdivision d ON d.subdivision_id = s.subdivision_id
JOIN dim_pais p ON p.pais_id = d.pais_id
JOIN hecho_pais_anual h ON h.pais_id = p.pais_id AND h.anio = s.anio
GROUP BY p.iso3, h.anio, h.poblacion;

-- ===== Seis dimensiones nuevas: cocientes que no se guardan =====
CREATE VIEW v_pais_migracion_anual AS
SELECT p.iso3, m.pais_id, m.anio, m.saldo_migratorio_neto, h.poblacion,
       ROUND(1000.0 * m.saldo_migratorio_neto / h.poblacion, 3) AS tasa_migracion_neta_x1000,
       m.stock_migrantes_pct_poblacion, m.remesas_recibidas_usd, m.remesas_recibidas_pct_pib,
       m.remesas_enviadas_usd, ROUND(100.0 * m.remesas_enviadas_usd / f.pib_usd, 4) AS remesas_enviadas_pct_pib,
       m.remesas_recibidas_usd - m.remesas_enviadas_usd AS remesas_netas_usd
FROM hecho_pais_migracion_anual m
JOIN dim_pais p ON p.pais_id = m.pais_id
LEFT JOIN hecho_pais_anual h ON h.pais_id = m.pais_id AND h.anio = m.anio
LEFT JOIN hecho_pais_financiero_deuda f ON f.pais_id = m.pais_id AND f.anio = m.anio;

-- deuda_externa_usd es la QEDS (todos los países); deuda_externa_ids_usd, la de IDS (países en desarrollo)
CREATE VIEW v_pais_financiero_deuda AS
SELECT p.iso3, f.*,
       ROUND(100.0 * COALESCE(f.deuda_externa_usd, f.deuda_externa_ids_usd) / f.pib_usd, 2) AS deuda_externa_pct_pib,
       ROUND(100.0 * f.reservas_internacionales_usd / COALESCE(f.deuda_externa_usd, f.deuda_externa_ids_usd), 2)
           AS reservas_pct_deuda_externa,
       ROUND(100.0 * f.prestamos_comprometidos_usd / f.pib_usd, 3) AS prestamos_comprometidos_pct_pib,
       ROUND(100.0 * f.credito_fmi_usd / f.pib_usd, 3) AS credito_fmi_pct_pib,
       ROUND(100.0 * f.servicio_deuda_publica_usd / f.pib_usd, 3) AS servicio_deuda_publica_pct_pib
FROM hecho_pais_financiero_deuda f
JOIN dim_pais p ON p.pais_id = f.pais_id;

-- Latinobarómetro publica desconfianza en jueces y en partidos/congreso: se promedian las dos
CREATE VIEW v_pais_capital_social AS
SELECT p.iso3, c.*,
       ROUND((c.desconfianza_poder_judicial_pct + c.desconfianza_partidos_congreso_pct) / 2.0, 1)
           AS desconfianza_instituciones_pct
FROM hecho_pais_capital_social c
JOIN dim_pais p ON p.pais_id = c.pais_id;

-- Fragmentación = 1 - suma de las participaciones al cuadrado (probabilidad de que dos personas al azar
-- sean de grupos distintos). Si los porcentajes suman más de 101 (idiomas que se superponen) queda NULL.
CREATE VIEW v_pais_diversidad_cultural AS
WITH grupos AS (
    SELECT pais_id, codigo_gec, dimension, SUM(poblacion_pct) AS pct_cubierta,
           1 - SUM(poblacion_pct * poblacion_pct) / 10000.0 AS fragmentacion
    FROM rel_pais_composicion
    WHERE poblacion_pct IS NOT NULL
    GROUP BY pais_id, codigo_gec, dimension
), indices AS (
    SELECT pais_id, codigo_gec,
           MAX(CASE WHEN dimension = 'etnia' AND pct_cubierta <= 101 THEN ROUND(fragmentacion, 4) END)
               AS indice_fragmentacion_etnica_0_1,
           MAX(CASE WHEN dimension = 'idioma' AND pct_cubierta <= 101 THEN ROUND(fragmentacion, 4) END)
               AS indice_fragmentacion_linguistica_0_1,
           MAX(CASE WHEN dimension = 'religion' AND pct_cubierta <= 101 THEN ROUND(fragmentacion, 4) END)
               AS indice_fragmentacion_religiosa_0_1,
           MAX(CASE WHEN dimension = 'etnia' THEN ROUND(pct_cubierta, 1) END) AS pct_composicion_etnica_cubierta,
           MAX(CASE WHEN dimension = 'idioma' THEN ROUND(pct_cubierta, 1) END) AS pct_composicion_linguistica_cubierta
    FROM grupos GROUP BY pais_id, codigo_gec
), constitucion AS (
    SELECT * FROM hecho_pais_diversidad_cultural c
    WHERE anio = (SELECT MAX(anio) FROM hecho_pais_diversidad_cultural x WHERE x.pais_id = c.pais_id)
), indigena AS (
    SELECT * FROM hecho_pais_poblacion_indigena i
    WHERE decada_censal = (SELECT MAX(decada_censal) FROM hecho_pais_poblacion_indigena x WHERE x.pais_id = i.pais_id)
)
SELECT p.iso3, p.pais_id, i.codigo_gec, i.indice_fragmentacion_etnica_0_1, i.indice_fragmentacion_linguistica_0_1,
       i.indice_fragmentacion_religiosa_0_1, i.pct_composicion_etnica_cubierta,
       i.pct_composicion_linguistica_cubierta, c.anio AS anio_constitucion_ccp,
       c.es_proteccion_lenguas_constitucion, c.es_derechos_indigenas_constitucion,
       c.es_derechos_culturales_constitucion, ind.decada_censal, ind.poblacion_indigena_pct
FROM dim_pais p
LEFT JOIN indices i ON i.pais_id = p.pais_id
LEFT JOIN constitucion c ON c.pais_id = p.pais_id
LEFT JOIN indigena ind ON ind.pais_id = p.pais_id
WHERE i.pais_id IS NOT NULL OR c.pais_id IS NOT NULL OR ind.pais_id IS NOT NULL;

CREATE VIEW v_pais_salud_cronica AS
SELECT p.iso3, s.*, ROUND(100000.0 * s.avad_total / h.poblacion, 0) AS avad_x100k
FROM hecho_pais_salud_cronica s
JOIN dim_pais p ON p.pais_id = s.pais_id
LEFT JOIN hecho_pais_anual h ON h.pais_id = s.pais_id AND h.anio = s.anio;

-- ===== Indicadores sociales y digitales: participaciones que no se guardan =====
-- Cada participación usa el total de su misma fuente: construcción con el empleo modelado,
-- cultura y apuestas con el total de la misma encuesta.
CREATE VIEW v_pais_indicadores_sociales AS
WITH claves AS (
    SELECT pais_id, anio FROM hecho_pais_educacion UNION SELECT pais_id, anio FROM hecho_pais_digital_ocio
    UNION SELECT pais_id, anio FROM hecho_pais_empleo_sectorial UNION SELECT pais_id, anio FROM hecho_pais_gasto_cultura
    UNION SELECT pais_id, anio FROM hecho_pais_deporte_olimpico UNION SELECT pais_id, anio FROM hecho_pais_consolas_comercio
)
SELECT p.iso3, p.nombre_es AS pais, k.anio,
       e.alfabetizacion_adultos_pct, e.alfabetizacion_jovenes_15_24_pct,
       ROUND(e.alfabetizacion_adultos_hombres_pct - e.alfabetizacion_adultos_mujeres_pct, 2)
           AS brecha_alfabetizacion_hombres_menos_mujeres_pp,
       e.nivel_alcanzado_secundaria_alta_pct, e.nivel_alcanzado_licenciatura_pct,
       e.escolaridad_promedio_25mas_anios, e.escolaridad_esperada_anios,
       d.usa_redes_sociales_16_74_pct, d.compro_online_videojuegos_software_16_74_pct,
       ROUND(100.0 * s.empleo_construccion_modelado_miles_personas / s.empleo_total_modelado_miles_personas, 3)
           AS empleo_construccion_pct,
       CASE WHEN COALESCE(s.empleo_artes_espectaculos_miles_personas,
                          s.empleo_bibliotecas_museos_patrimonio_miles_personas) IS NOT NULL
            THEN ROUND(100.0 * (COALESCE(s.empleo_artes_espectaculos_miles_personas, 0)
                                + COALESCE(s.empleo_bibliotecas_museos_patrimonio_miles_personas, 0))
                       / s.empleo_total_encuesta_miles_personas, 3) END AS empleo_cultura_pct,
       ROUND(100.0 * s.empleo_juegos_azar_apuestas_miles_personas / s.empleo_total_encuesta_miles_personas, 3)
           AS empleo_juegos_azar_apuestas_pct,
       g.gasto_recreacion_cultura_religion_pct_pib, g.gasto_servicios_culturales_pct_pib,
       g.gasto_servicios_culturales_gob_central_pct_pib, g.fuente_gobierno_general,
       o.juegos_olimpicos, o.atletas_participantes, o.medallas_oro + o.medallas_plata + o.medallas_bronce AS medallas_total,
       ROUND(1e6 * (o.medallas_oro + o.medallas_plata + o.medallas_bronce) / h.poblacion, 3) AS medallas_por_millon_hab,
       ROUND(100.0 * o.atletas_mujeres / o.atletas_participantes, 1) AS atletas_mujeres_pct,
       c.importaciones_consolas_usd, ROUND(c.importaciones_consolas_usd / h.poblacion, 3) AS importaciones_consolas_usd_por_hab,
       c.importaciones_consolas_usd - COALESCE(c.exportaciones_consolas_usd, 0) AS importaciones_netas_consolas_usd
FROM claves k
JOIN dim_pais p ON p.pais_id = k.pais_id
LEFT JOIN hecho_pais_educacion e ON e.pais_id = k.pais_id AND e.anio = k.anio
LEFT JOIN hecho_pais_digital_ocio d ON d.pais_id = k.pais_id AND d.anio = k.anio
LEFT JOIN hecho_pais_empleo_sectorial s ON s.pais_id = k.pais_id AND s.anio = k.anio
LEFT JOIN hecho_pais_gasto_cultura g ON g.pais_id = k.pais_id AND g.anio = k.anio
LEFT JOIN hecho_pais_deporte_olimpico o ON o.pais_id = k.pais_id AND o.anio = k.anio
LEFT JOIN hecho_pais_consolas_comercio c ON c.pais_id = k.pais_id AND c.anio = k.anio
LEFT JOIN hecho_pais_anual h ON h.pais_id = k.pais_id AND h.anio = k.anio;

CREATE VIEW v_subdivision_financiero AS
SELECT s.codigo, s.nombre, d.*,
       ROUND(100.0 * (d.servicio_deuda_amortizacion_mill_pesos + d.servicio_deuda_intereses_mill_pesos)
             / f.ingresos_corrientes_mill_pesos, 2) AS servicio_deuda_pct_ingresos_corrientes,
       ROUND(100.0 * f.intereses_deuda_mill_pesos / f.ingresos_corrientes_mill_pesos, 2)
           AS intereses_pct_ingresos_corrientes,
       ROUND(100.0 * d.deuda_stock_mill_pesos / f.ingresos_totales_mill_pesos, 1) AS deuda_pct_ingresos_totales
FROM hecho_subdivision_financiero d
JOIN dim_subdivision s ON s.subdivision_id = d.subdivision_id
LEFT JOIN hecho_subdivision_finanzas_publicas f ON f.subdivision_id = d.subdivision_id AND f.anio = d.anio;

-- Transferencias automáticas = coparticipación y demás tributos de origen nacional;
-- discrecionales = transferencias corrientes y de capital que manda la Nación (y otros)
CREATE VIEW v_subdivision_federalismo_fiscal AS
SELECT s.codigo, s.nombre, f.subdivision_id, f.anio,
       ROUND(100.0 * f.tributarios_origen_nacional_mill_pesos / f.ingresos_totales_mill_pesos, 1)
           AS pct_ingresos_por_transferencias_automaticas,
       ROUND(100.0 * f.tributarios_origen_provincial_mill_pesos / f.gasto_total_mill_pesos, 1)
           AS indice_autonomia_financiera_subnacional,
       ROUND(100.0 * (f.transferencias_corrientes_recibidas_mill_pesos + f.transferencias_capital_recibidas_mill_pesos)
             / f.gasto_total_mill_pesos, 1) AS transferencias_discrecionales_pct_gasto,
       ROUND(100.0 * f.regalias_mill_pesos / f.ingresos_totales_mill_pesos, 1) AS regalias_pct_ingresos,
       ROUND(100.0 * f.resultado_financiero_mill_pesos / f.ingresos_totales_mill_pesos, 1)
           AS resultado_financiero_pct_ingresos
FROM hecho_subdivision_finanzas_publicas f
JOIN dim_subdivision s ON s.subdivision_id = f.subdivision_id;
"""


# Cálculos sobre las tablas del documento "demographics". La población es la del panel (hecho_pais_anual);
# para años sin población todavía (p. ej. la lista de Forbes del año en curso) se usa la última publicada.
VISTA_DEMOGRAFIA = """
CREATE VIEW v_pais_demografia_bienestar AS
WITH base AS (
    SELECT pais_id, anio FROM hecho_pais_demografia UNION SELECT pais_id, anio FROM hecho_pais_ingreso_crecimiento
    UNION SELECT pais_id, anio FROM hecho_pais_consumo_bienes UNION SELECT pais_id, anio FROM hecho_pais_conflictos
    UNION SELECT pais_id, anio FROM hecho_pais_multimillonarios UNION SELECT pais_id, anio FROM hecho_pais_farmacia
), pob AS (
    SELECT b.pais_id, b.anio,
           (SELECT h.poblacion FROM hecho_pais_anual h WHERE h.pais_id = b.pais_id AND h.anio <= b.anio
              AND h.poblacion IS NOT NULL ORDER BY h.anio DESC LIMIT 1) AS poblacion
    FROM base b
)
SELECT p.iso3, b.pais_id, b.anio,
       100 - d.mortalidad_menores_5_por_1000_nacidos / 10.0 AS supervivencia_hasta_los_5_pct,
       d.esperanza_vida_mujeres_anios - d.esperanza_vida_hombres_anios AS brecha_esperanza_vida_mujeres_menos_hombres_anios,
       h.esperanza_vida - h2000.esperanza_vida AS esperanza_vida_ganada_desde_2000_anios,
       d.natalidad_x1000 - d.mortalidad_general_x1000 AS crecimiento_natural_x1000,
       m.multimillonarios_forbes * 1e7 / pob.poblacion AS multimillonarios_por_10_millones_hab,
       c.importaciones_autos_unidades * 1000.0 / pob.poblacion AS autos_importados_x1000,
       c.importaciones_celulares_unidades * 100.0 / pob.poblacion AS celulares_importados_x100_hab,
       k.muertes_conflictos_armados * 1e5 / pob.poblacion AS muertes_conflictos_armados_x100k,
       k.n_conflictos_interestatales + k.n_conflictos_intraestatales + k.n_conflictos_extrasistemicos
           AS n_conflictos_estatales,
       CASE WHEN k.muertes_conflictos_armados >= 1000 THEN 1 WHEN k.muertes_conflictos_armados IS NOT NULL THEN 0 END
           AS es_anio_con_mas_de_1000_muertes_en_conflictos
FROM base b
JOIN dim_pais p ON p.pais_id = b.pais_id
JOIN pob ON pob.pais_id = b.pais_id AND pob.anio = b.anio
LEFT JOIN hecho_pais_demografia d ON d.pais_id = b.pais_id AND d.anio = b.anio
LEFT JOIN hecho_pais_anual h ON h.pais_id = b.pais_id AND h.anio = b.anio
LEFT JOIN hecho_pais_anual h2000 ON h2000.pais_id = b.pais_id AND h2000.anio = 2000
LEFT JOIN hecho_pais_multimillonarios m ON m.pais_id = b.pais_id AND m.anio = b.anio
LEFT JOIN hecho_pais_consumo_bienes c ON c.pais_id = b.pais_id AND c.anio = b.anio
LEFT JOIN hecho_pais_conflictos k ON k.pais_id = b.pais_id AND k.anio = b.anio;
"""


# Cálculos sobre las tablas de los 30 KPI epidemiológicos (salud_epidemiologica/matriz_kpi.py, DERIVADAS).
# Población: la del panel; si falta el año, la última publicada.
VISTA_SALUD_EPI = """
CREATE VIEW v_pais_epidemiologia AS
WITH base AS (
    SELECT pais_id, anio FROM hecho_pais_epi_carga UNION SELECT pais_id, anio FROM hecho_pais_epi_salud_mental
    UNION SELECT pais_id, anio FROM hecho_pais_epi_sistema UNION SELECT pais_id, anio FROM hecho_pais_epi_rsi
    UNION SELECT pais_id, anio FROM hecho_pais_epi_inmunizacion_ram
    UNION SELECT pais_id, anio FROM hecho_pais_epi_determinantes
), pob AS (
    SELECT b.pais_id, b.anio,
           (SELECT h.poblacion FROM hecho_pais_anual h WHERE h.pais_id = b.pais_id AND h.anio <= b.anio
              AND h.poblacion IS NOT NULL ORDER BY h.anio DESC LIMIT 1) AS poblacion
    FROM base b
)
SELECT p.iso3, b.pais_id, b.anio,
       c.esperanza_vida_oms_nacer_anios - c.hale_nacer_anios AS anios_vividos_con_mala_salud,
       100.0 * (c.esperanza_vida_oms_nacer_anios - c.hale_nacer_anios) / c.esperanza_vida_oms_nacer_anios
           AS pct_vida_con_mala_salud,
       c.hale_nacer_mujeres_anios - c.hale_nacer_hombres_anios AS brecha_hale_mujeres_menos_hombres_anios,
       100.0 * c.mortalidad_tuberculosis_vih_negativos_x100k / NULLIF(c.incidencia_tuberculosis_x100k, 0)
           AS razon_mortalidad_incidencia_tuberculosis_pct,
       c.casos_sarampion_notificados * 1e6 / pob.poblacion AS casos_sarampion_x_millon,
       100.0 * c.personas_requieren_intervenciones_etd / pob.poblacion AS personas_requieren_intervenciones_etd_pct,
       i.vacuna_sarampion_1ra_dosis_pct - i.vacuna_sarampion_2da_dosis_pct AS abandono_sarampion_mcv1_mcv2_pp,
       s.tecnicos_laboratorio * 1e5 / pob.poblacion AS tecnicos_laboratorio_x100k,
       s.trabajadores_salud_ambiental_ocupacional * 1e5 / pob.poblacion
           AS trabajadores_salud_ambiental_ocupacional_x100k,
       m.camas_salud_mental_hospital_general_x100k + m.camas_hospital_psiquiatrico_x100k AS camas_salud_mental_x100k,
       m.lesiones_fatales_trabajo_migrantes_x100k / NULLIF(d.lesiones_fatales_trabajo_x100k, 0)
           AS razon_lesiones_fatales_migrantes_total,
       d.agua_basica_urbana_pct - d.agua_basica_rural_pct AS brecha_agua_basica_urbano_rural_pp,
       d.saneamiento_basico_urbano_pct - d.saneamiento_basico_rural_pct AS brecha_saneamiento_basico_urbano_rural_pp,
       d.retraso_crecimiento_quintil_mas_pobre_pct / NULLIF(d.retraso_crecimiento_quintil_mas_rico_pct, 0)
           AS razon_retraso_crecimiento_pobre_rico,
       d.retraso_crecimiento_rural_pct - d.retraso_crecimiento_urbano_pct AS brecha_retraso_crecimiento_rural_urbano_pp,
       d.gasto_catastrofico_10_rural_pct - d.gasto_catastrofico_10_urbano_pct
           AS brecha_gasto_catastrofico_rural_urbano_pp,
       CASE WHEN (d.retraso_crecimiento_menores_5_pct IS NULL AND d.emaciacion_menores_5_pct IS NULL)
              OR (d.sobrepeso_mujeres_adultas_pct IS NULL AND d.sobrepeso_menores_5_pct IS NULL) THEN NULL
            WHEN (d.retraso_crecimiento_menores_5_pct >= 30 OR d.emaciacion_menores_5_pct >= 15)
             AND (d.sobrepeso_mujeres_adultas_pct >= 20 OR d.sobrepeso_menores_5_pct >= 15) THEN 1 ELSE 0 END
           AS es_doble_carga_malnutricion,
       CASE WHEN b.anio >= 2021 THEN (r.spar_totl_promedio_15_capacidades IS NOT NULL) END AS es_informo_spar
FROM base b
JOIN dim_pais p ON p.pais_id = b.pais_id
JOIN pob ON pob.pais_id = b.pais_id AND pob.anio = b.anio
LEFT JOIN hecho_pais_epi_carga c ON c.pais_id = b.pais_id AND c.anio = b.anio
LEFT JOIN hecho_pais_epi_salud_mental m ON m.pais_id = b.pais_id AND m.anio = b.anio
LEFT JOIN hecho_pais_epi_sistema s ON s.pais_id = b.pais_id AND s.anio = b.anio
LEFT JOIN hecho_pais_epi_rsi r ON r.pais_id = b.pais_id AND r.anio = b.anio
LEFT JOIN hecho_pais_epi_inmunizacion_ram i ON i.pais_id = b.pais_id AND i.anio = b.anio
LEFT JOIN hecho_pais_epi_determinantes d ON d.pais_id = b.pais_id AND d.anio = b.anio;
"""


# Cálculos sobre las tablas de los 30 KPI jurídicos (estado_derecho/matriz_estado_derecho.py, DERIVADAS)
VISTA_ESTADO_DERECHO = """
CREATE VIEW v_pais_estado_derecho AS
WITH base AS (
    SELECT pais_id, anio FROM hecho_pais_jur_constitucional UNION SELECT pais_id, anio FROM hecho_pais_jur_judicial
    UNION SELECT pais_id, anio FROM hecho_pais_jur_penal UNION SELECT pais_id, anio FROM hecho_pais_jur_derechos
)
SELECT p.iso3, b.pais_id, b.anio,
       j.es_independencia_judicial_declarada
           - MIN(1.0, MAX(0.0, (j.independencia_corte_suprema_vdem + 3) / 6.0))
           AS brecha_independencia_judicial_iure_facto,
       (pe.es_presuncion_inocencia + pe.es_juicio_justo + pe.es_juicio_rapido) / 3.0
           - (1 - pe.presos_sin_condena_pct / 100.0) AS brecha_debido_proceso_iure_facto,
       100.0 * j.contratos_tiempo_juicio_sentencia_dias / NULLIF(j.contratos_tiempo_total_dias, 0)
           AS contratos_tiempo_juicio_pct_total,
       100.0 * j.contratos_tiempo_ejecucion_sentencia_dias / NULLIF(j.contratos_tiempo_total_dias, 0)
           AS contratos_tiempo_ejecucion_pct_total,
       j.acceso_justicia_hombres_vdem - j.acceso_justicia_mujeres_vdem AS acceso_justicia_brecha_genero_vdem,
       pe.presos_x100k * pe.presos_sin_condena_pct / 100.0 AS presos_sin_condena_x100k,
       CASE WHEN pe.ocupacion_carcelaria_pct IS NULL THEN NULL
            WHEN pe.ocupacion_carcelaria_pct > 120 THEN 1 ELSE 0 END AS es_hacinamiento_critico,
       CASE WHEN c.es_decreto_jefe_estado IS NULL AND c.es_decreto_jefe_gobierno IS NULL THEN NULL
            WHEN COALESCE(c.es_decreto_jefe_estado, 0) = 1 OR COALESCE(c.es_decreto_jefe_gobierno, 0) = 1 THEN 1
            ELSE 0 END AS es_poder_decreto_ejecutivo,
       pe.es_presuncion_inocencia + pe.es_juicio_justo + pe.es_juicio_rapido + pe.es_libertad_durante_proceso
           + d.es_habeas_corpus + j.es_derecho_abogado AS garantias_penales_constitucion_0_6
FROM base b
JOIN dim_pais p ON p.pais_id = b.pais_id
LEFT JOIN hecho_pais_jur_constitucional c ON c.pais_id = b.pais_id AND c.anio = b.anio
LEFT JOIN hecho_pais_jur_judicial j ON j.pais_id = b.pais_id AND j.anio = b.anio
LEFT JOIN hecho_pais_jur_penal pe ON pe.pais_id = b.pais_id AND pe.anio = b.anio
LEFT JOIN hecho_pais_jur_derechos d ON d.pais_id = b.pais_id AND d.anio = b.anio;
"""


# Cálculos sobre las tablas de los 30 KPI logísticos (logistica_excom/matriz_kpi.py, DERIVADAS).
# Población: la del panel; si falta el año, la última publicada. Superficie y costa: Factbook (foto 2026; Palestina
# tiene dos entradas, Cisjordania y Gaza, que se suman).
VISTA_LOGISTICA = """
CREATE VIEW v_pais_logistica AS
WITH base AS (
    SELECT pais_id, anio FROM hecho_pais_logi_lpi UNION SELECT pais_id, anio FROM hecho_pais_logi_aduanas
    UNION SELECT pais_id, anio FROM hecho_pais_logi_maritimo UNION SELECT pais_id, anio FROM hecho_pais_logi_aereo
    UNION SELECT pais_id, anio FROM hecho_pais_logi_terrestre UNION SELECT pais_id, anio FROM hecho_pais_logi_seguridad
    UNION SELECT pais_id, anio FROM hecho_pais_logi_sostenibilidad
), pob AS (
    SELECT b.pais_id, b.anio,
           (SELECT h.poblacion FROM hecho_pais_anual h WHERE h.pais_id = b.pais_id AND h.anio <= b.anio
              AND h.poblacion IS NOT NULL ORDER BY h.anio DESC LIMIT 1) AS poblacion
    FROM base b
)
SELECT p.iso3, b.pais_id, b.anio,
       l.lpi_general_lim_sup - l.lpi_general_lim_inf AS lpi_ancho_intervalo,
       l.lpi_infraestructura_1a5 - l.lpi_aduanas_1a5 AS lpi_brecha_infraestructura_menos_aduanas,
       l.lpi_puntualidad_1a5 - l.lpi_general_1a5 AS lpi_brecha_puntualidad_menos_general,
       a.db_tiempo_export_frontera_h + a.db_tiempo_export_documental_h AS db_tiempo_export_total_h,
       a.db_tiempo_import_frontera_h + a.db_tiempo_import_documental_h AS db_tiempo_import_total_h,
       a.db_costo_export_frontera_usd + a.db_costo_export_documental_usd AS db_costo_export_total_usd,
       a.db_costo_import_frontera_usd + a.db_costo_import_documental_usd AS db_costo_import_total_usd,
       (a.db_tiempo_import_frontera_h + a.db_tiempo_import_documental_h)
           - (a.db_tiempo_export_frontera_h + a.db_tiempo_export_documental_h) AS db_asimetria_import_export_h,
       a.empresas_dias_despacho_import - a.empresas_dias_despacho_export
           AS empresas_dias_despacho_import_menos_export,
       m.trafico_contenedores_teu * 1000.0 / pob.poblacion AS contenedores_teu_x1000_hab,
       ae.carga_aerea_millones_tkm * 1e6 / pob.poblacion AS carga_aerea_tkm_por_hab,
       100.0 * ae.co2_vuelos_carga_salida_internacional_t / NULLIF(ae.co2_vuelos_salida_internacional_t, 0)
           AS pct_co2_vuelos_cargueros_internacional,
       100.0 * ae.co2_vuelos_carga_salida_extranjeras_t / NULLIF(ae.co2_vuelos_carga_salida_internacional_t, 0)
           AS pct_co2_carga_aerea_operada_extranjeras,
       100.0 * m.co2_buques_salida_operadores_extranjeros_t / NULLIF(m.co2_buques_salida_internacional_t, 0)
           AS pct_co2_buques_operados_extranjeros,
       COALESCE(t.red_ferroviaria_km, t.red_ferroviaria_km_factbook) * 1000.0 / NULLIF(f.superficie_tierra_km2, 0)
           AS densidad_ferroviaria_km_x1000km2,
       t.itf_red_vial_km * 100.0 / NULLIF(f.superficie_tierra_km2, 0) AS densidad_vial_km_x100km2,
       100.0 * t.itf_vias_ferreas_electrificadas_km / NULLIF(t.itf_vias_ferreas_km, 0) AS pct_vias_ferreas_electrificadas,
       100.0 * t.itf_carga_ferroviaria_millones_tkm / NULLIF(t.itf_carga_carretera_millones_tkm
           + t.itf_carga_ferroviaria_millones_tkm + COALESCE(t.itf_carga_fluvial_millones_tkm, 0), 0)
           AS pct_carga_interior_ferrocarril,
       100.0 * t.itf_carga_carretera_millones_tkm / NULLIF(t.itf_carga_carretera_millones_tkm
           + t.itf_carga_ferroviaria_millones_tkm + COALESCE(t.itf_carga_fluvial_millones_tkm, 0), 0)
           AS pct_carga_interior_carretera,
       100.0 * t.itf_carga_fluvial_millones_tkm / NULLIF(t.itf_carga_carretera_millones_tkm
           + t.itf_carga_ferroviaria_millones_tkm + t.itf_carga_fluvial_millones_tkm, 0)
           AS pct_carga_interior_fluvial,
       t.itf_mantenimiento_vial_eur / NULLIF(t.itf_inversion_vial_eur, 0) AS razon_mantenimiento_inversion_vial,
       t.itf_mantenimiento_ferroviario_eur / NULLIF(t.itf_inversion_ferroviaria_eur, 0)
           AS razon_mantenimiento_inversion_ferroviaria,
       s.huelgas_transporte_dias_x1000 / NULLIF(s.huelgas_total_dias_x1000, 0) AS huelgas_transporte_sobre_total,
       so.co2_transporte_mt * 1e6 / pob.poblacion AS co2_transporte_t_por_hab,
       100.0 * so.raee_recolectados_kg_hab / NULLIF(so.raee_puestos_en_mercado_kg_hab, 0) AS raee_tasa_recoleccion_pct,
       CASE WHEN f.costa_km IS NULL THEN NULL WHEN f.costa_km = 0 THEN 1 ELSE 0 END AS es_sin_litoral
FROM base b
JOIN dim_pais p ON p.pais_id = b.pais_id
JOIN pob ON pob.pais_id = b.pais_id AND pob.anio = b.anio
LEFT JOIN (SELECT pais_id, SUM(superficie_tierra_km2) AS superficie_tierra_km2, SUM(costa_km) AS costa_km
           FROM hecho_pais_perfil_factbook GROUP BY pais_id) f ON f.pais_id = b.pais_id
LEFT JOIN hecho_pais_logi_lpi l ON l.pais_id = b.pais_id AND l.anio = b.anio
LEFT JOIN hecho_pais_logi_aduanas a ON a.pais_id = b.pais_id AND a.anio = b.anio
LEFT JOIN hecho_pais_logi_maritimo m ON m.pais_id = b.pais_id AND m.anio = b.anio
LEFT JOIN hecho_pais_logi_aereo ae ON ae.pais_id = b.pais_id AND ae.anio = b.anio
LEFT JOIN hecho_pais_logi_terrestre t ON t.pais_id = b.pais_id AND t.anio = b.anio
LEFT JOIN hecho_pais_logi_seguridad s ON s.pais_id = b.pais_id AND s.anio = b.anio
LEFT JOIN hecho_pais_logi_sostenibilidad so ON so.pais_id = b.pais_id AND so.anio = b.anio;
"""


# Cálculos sobre las tablas de los 30 KPI urbanos (desarrollo_urbano/matriz_desarrollo_urbano.py, DERIVADAS).
# Permiso de obra: la encuesta de empresas se compara con el Doing Business del mismo año o, si no hay, con el último
# publicado antes (Doing Business termina en 2019).
VISTA_DESARROLLO_URBANO = """
CREATE VIEW v_pais_desarrollo_urbano AS
WITH base AS (
    SELECT pais_id, anio FROM hecho_pais_urb_normativa UNION SELECT pais_id, anio FROM hecho_pais_urb_servicios
    UNION SELECT pais_id, anio FROM hecho_pais_urb_ods11 UNION SELECT pais_id, anio FROM hecho_pais_urb_europa
    UNION SELECT pais_id, anio FROM hecho_pais_urb_forma
), db AS (
    SELECT b.pais_id, b.anio,
           (SELECT x.permiso_obra_dias FROM hecho_pais_urb_normativa x WHERE x.pais_id = b.pais_id
              AND x.anio <= b.anio AND x.permiso_obra_dias IS NOT NULL ORDER BY x.anio DESC LIMIT 1)
               AS permiso_obra_dias_db
    FROM base b
)
SELECT p.iso3, b.pais_id, b.anio,
       n.permiso_obra_dias_encuesta_empresas - db.permiso_obra_dias_db AS brecha_permiso_obra_encuesta_menos_db_dias,
       s.agua_gestion_segura_urbana_pct - s.saneamiento_gestion_segura_urbano_pct
           AS brecha_saneamiento_vs_agua_segura_urbana_pp,
       f.acceso_hospital_ciudad_principal_pct - f.acceso_hospital_resto_centros_pct
           AS brecha_acceso_hospital_principal_resto_pp,
       100.0 * e.residuos_municipales_reciclados_kg_hab / NULLIF(e.residuos_municipales_generados_kg_hab, 0)
           AS residuos_municipales_reciclados_pct,
       100.0 * e.residuos_municipales_relleno_kg_hab / NULLIF(e.residuos_municipales_generados_kg_hab, 0)
           AS residuos_municipales_relleno_pct,
       CASE WHEN n.inversion_privada_transporte_usd IS NULL AND n.inversion_privada_agua_saneamiento_usd IS NULL
                 AND n.inversion_privada_energia_usd IS NULL THEN NULL
            ELSE COALESCE(n.inversion_privada_transporte_usd, 0) + COALESCE(n.inversion_privada_agua_saneamiento_usd, 0)
                 + COALESCE(n.inversion_privada_energia_usd, 0) END AS inversion_privada_infraestructura_urbana_usd,
       CASE WHEN n.calidad_regulaciones_edificacion_0_2 IS NULL OR n.control_calidad_edificacion_0_15 IS NULL THEN NULL
            WHEN n.calidad_regulaciones_edificacion_0_2 = 2 AND n.control_calidad_edificacion_0_15 < 10 THEN 1
            ELSE 0 END AS es_brecha_codigo_control
FROM base b
JOIN dim_pais p ON p.pais_id = b.pais_id
JOIN db ON db.pais_id = b.pais_id AND db.anio = b.anio
LEFT JOIN hecho_pais_urb_normativa n ON n.pais_id = b.pais_id AND n.anio = b.anio
LEFT JOIN hecho_pais_urb_servicios s ON s.pais_id = b.pais_id AND s.anio = b.anio
LEFT JOIN hecho_pais_urb_europa e ON e.pais_id = b.pais_id AND e.anio = b.anio
LEFT JOIN hecho_pais_urb_forma f ON f.pais_id = b.pais_id AND f.anio = b.anio;
"""


# Cálculos sobre las tablas de los 30 KPI del sistema educativo (educacion_sistema/matriz_educacion.py, DERIVADAS).
# Años de escolaridad perdidos: años esperados y LAYS del Índice de Capital Humano (hecho_pais_educacion).
VISTA_EDUCACION_SISTEMA = """
CREATE VIEW v_pais_educacion_sistema AS
WITH base AS (
    SELECT pais_id, anio FROM hecho_pais_edu_aprendizajes UNION SELECT pais_id, anio FROM hecho_pais_edu_trayectorias
    UNION SELECT pais_id, anio FROM hecho_pais_edu_equidad UNION SELECT pais_id, anio FROM hecho_pais_edu_docencia
    UNION SELECT pais_id, anio FROM hecho_pais_edu_infraestructura
    UNION SELECT pais_id, anio FROM hecho_pais_edu_pertinencia
)
SELECT p.iso3, b.pais_id, b.anio,
       e.escolaridad_esperada_anios - e.escolaridad_ajustada_aprendizaje_anios
           AS anios_escolaridad_perdidos_por_aprendizaje,
       t.finalizacion_primaria_pct - a.nivel_minimo_lectura_fin_primaria_pct
           AS brecha_asistencia_vs_aprendizaje_primaria_pp,
       q.finalizacion_secundaria_alta_quintil_rico_pct - q.finalizacion_secundaria_alta_quintil_pobre_pct
           AS brecha_finalizacion_secundaria_alta_rico_pobre_pp,
       q.nivel_minimo_matematica_secundaria_nse_alto_pct - q.nivel_minimo_matematica_secundaria_nse_bajo_pct
           AS brecha_matematica_nse_alto_bajo_pp,
       q.finalizacion_secundaria_alta_urbana_pct - q.finalizacion_secundaria_alta_rural_pct
           AS brecha_finalizacion_secundaria_alta_urbano_rural_pp,
       q.finalizacion_primaria_sin_discapacidad_pct - q.finalizacion_primaria_con_discapacidad_pct
           AS brecha_finalizacion_primaria_discapacidad_pp,
       MIN(i.escuelas_primarias_con_electricidad_pct, i.escuelas_primarias_con_agua_basica_pct,
           i.escuelas_primarias_con_saneamiento_basico_pct, i.escuelas_primarias_con_lavado_manos_pct)
           AS escuelas_primarias_servicios_basicos_minimo_pct,
       g.evaluacion_nacional_grado_2_3_lectura + g.evaluacion_nacional_fin_primaria_lectura
           + g.evaluacion_nacional_fin_primaria_matematica + g.evaluacion_nacional_fin_secundaria_baja_lectura
           + g.evaluacion_nacional_fin_secundaria_baja_matematica AS evaluaciones_nacionales_aplicadas_0_5
FROM base b
JOIN dim_pais p ON p.pais_id = b.pais_id
LEFT JOIN hecho_pais_edu_aprendizajes a ON a.pais_id = b.pais_id AND a.anio = b.anio
LEFT JOIN hecho_pais_edu_trayectorias t ON t.pais_id = b.pais_id AND t.anio = b.anio
LEFT JOIN hecho_pais_edu_equidad q ON q.pais_id = b.pais_id AND q.anio = b.anio
LEFT JOIN hecho_pais_edu_infraestructura i ON i.pais_id = b.pais_id AND i.anio = b.anio
LEFT JOIN hecho_pais_edu_pertinencia g ON g.pais_id = b.pais_id AND g.anio = b.anio
LEFT JOIN hecho_pais_educacion e ON e.pais_id = b.pais_id AND e.anio = b.anio;
"""


# Cálculos sobre las tablas de los 30 KPI agroecológicos (agroecologia/matriz_agroecologia.py, DERIVADAS).
# Subalimentación para la contradicción "exportador con hambre": hecho_pais_epi_determinantes (salud_epidemiologica).
VISTA_AGROECOLOGIA = """
CREATE VIEW v_pais_agroecologia AS
WITH base AS (
    SELECT pais_id, anio FROM hecho_pais_agro_suelo UNION SELECT pais_id, anio FROM hecho_pais_agro_biodiversidad
    UNION SELECT pais_id, anio FROM hecho_pais_agro_insumos UNION SELECT pais_id, anio FROM hecho_pais_agro_agua
    UNION SELECT pais_id, anio FROM hecho_pais_agro_alimentacion UNION SELECT pais_id, anio FROM hecho_pais_agro_rural
    UNION SELECT pais_id, anio FROM hecho_pais_agro_clima
), c AS (
    SELECT b.pais_id, b.anio,
           100.0 * a.produccion_cereales_t
               / NULLIF(a.produccion_cereales_t + a.cereales_importaciones_t - a.cereales_exportaciones_t, 0)
               AS autoabastecimiento_cereales_pct,
           100.0 * a.cereales_importaciones_t
               / NULLIF(a.produccion_cereales_t + a.cereales_importaciones_t - a.cereales_exportaciones_t, 0)
               AS dependencia_importacion_cereales_pct,
           (SELECT e.subalimentacion_pct FROM hecho_pais_epi_determinantes e WHERE e.pais_id = b.pais_id
              AND e.anio = b.anio) AS subalimentacion_pct
    FROM base b
    LEFT JOIN hecho_pais_agro_alimentacion a ON a.pais_id = b.pais_id AND a.anio = b.anio
)
SELECT p.iso3, b.pais_id, b.anio,
       100.0 * s.tierra_arable_suelo_desnudo_invierno_ha / NULLIF(s.tierra_arable_relevada_ha, 0)
           AS tierra_arable_suelo_desnudo_invierno_pct,
       100.0 * (COALESCE(s.tierra_arable_cultivo_cobertura_ha, 0) + s.tierra_arable_rastrojo_ha)
           / NULLIF(s.tierra_arable_relevada_ha, 0) AS tierra_arable_cobertura_invierno_pct,
       100.0 * s.praderas_pasturas_permanentes_ha / NULLIF(s.tierra_agricola_ha, 0) AS praderas_pct_tierra_agricola,
       CASE WHEN COALESCE(bi.cosechada_soja_ha, bi.cosechada_maiz_ha, bi.cosechada_trigo_ha, bi.cosechada_arroz_ha,
                          bi.cosechada_cana_azucar_ha, bi.cosechada_colza_ha) IS NULL THEN NULL
            ELSE 100.0 * (COALESCE(bi.cosechada_soja_ha, 0) + COALESCE(bi.cosechada_maiz_ha, 0)
                          + COALESCE(bi.cosechada_trigo_ha, 0) + COALESCE(bi.cosechada_arroz_ha, 0)
                          + COALESCE(bi.cosechada_cana_azucar_ha, 0) + COALESCE(bi.cosechada_colza_ha, 0))
                 / NULLIF(s.tierras_cultivo_ha, 0) END AS commodities_pct_tierras_cultivo,
       100.0 * bi.cultivos_transgenicos_ha / NULLIF(s.tierras_cultivo_ha, 0) AS transgenicos_pct_tierras_cultivo,
       bi.bovinos_cabezas / NULLIF(s.tierra_agricola_ha, 0) AS bovinos_por_ha_agricola,
       100.0 * bi.sau_explotaciones_mixtas_ha / NULLIF(bi.sau_relevada_ha, 0) AS sau_explotaciones_mixtas_pct,
       100.0 * i.fijacion_biologica_n_t / NULLIF(i.entradas_n_t, 0) AS fijacion_biologica_pct_entradas_n,
       100.0 * (COALESCE(i.fertilizantes_organicos_n_t, 0) + COALESCE(i.estiercol_aporte_neto_n_t, 0)
                + i.fijacion_biologica_n_t) / NULLIF(i.entradas_n_t, 0) AS aportes_organicos_pct_entradas_n,
       1000.0 * i.fertilizante_p2o5_t / NULLIF(s.tierras_cultivo_ha, 0) AS fertilizante_p2o5_kg_ha_cultivo,
       i.fertilizante_n_t / NULLIF(bi.estiercol_produccion_n_t, 0) AS relacion_n_mineral_estiercol,
       ag.extraccion_agua_agricola_m3 / NULLIF(s.tierra_agricola_ha * ag.tierra_agricola_irrigada_pct / 100.0, 0)
           AS agua_agricola_m3_por_ha_irrigada,
       100.0 * ag.agua_agricola_subterranea_m3 / NULLIF(ag.agua_agricola_total_ocde_m3, 0)
           AS agua_agricola_subterranea_pct,
       c.autoabastecimiento_cereales_pct, c.dependencia_importacion_cereales_pct,
       (a.oferta_frutas_kg_hab + a.oferta_hortalizas_kg_hab) * 1000.0 / 365 AS frutas_hortalizas_g_dia,
       100.0 * a.proteina_animal_g_dia / NULLIF(a.proteina_animal_g_dia + a.proteina_vegetal_g_dia, 0)
           AS proteina_animal_pct,
       a.desperdicio_hogares_kg_hab + a.desperdicio_minorista_kg_hab + a.desperdicio_servicios_comida_kg_hab
           AS desperdicio_total_kg_hab,
       r.ingreso_pequenos_productores_ppa / NULLIF(r.ingreso_grandes_productores_ppa, 0)
           AS brecha_ingreso_pequenos_grandes_ratio,
       100.0 * r.explotaciones_jefe_menor_40_n / NULLIF(r.explotaciones_total_n, 0) AS jefes_menores_40_pct,
       100.0 * r.explotaciones_jefe_65_mas_n / NULLIF(r.explotaciones_total_n, 0) AS jefes_65_mas_pct,
       1.0 * r.explotaciones_jefe_menor_40_n / NULLIF(r.explotaciones_jefe_65_mas_n, 0) AS indice_relevo_generacional,
       r.sistema_conocimiento_innovacion_agricola_usd / NULLIF(r.ocupados_agricultura_n, 0)
           AS conocimiento_agricola_usd_por_ocupado,
       k.energia_directa_finca_tep * 41.868 / NULLIF(s.tierra_agricola_ha, 0) AS energia_directa_gj_por_ha,
       (k.metano_agricola_t_co2e + k.oxido_nitroso_agricola_t_co2e) / NULLIF(s.tierra_agricola_ha, 0)
           AS emisiones_ch4_n2o_agricolas_t_co2e_ha,
       s.co2_tierras_cultivo_lulucf_t + s.co2_pastizales_lulucf_t AS captura_neta_suelos_agricolas_t_co2e,
       100.0 * k.bosque_plantado_ha / NULLIF(k.bosque_plantado_ha + k.bosque_regeneracion_natural_ha, 0)
           AS bosque_plantado_pct,
       100.0 * k.perdida_arborea_agricultura_permanente_ha / NULLIF(k.perdida_cobertura_arborea_ha, 0)
           AS deforestacion_commodities_pct_perdida,
       CASE WHEN k.superficie_organica_pct_agricola IS NULL OR i.plaguicidas_kg_ha_cultivo IS NULL THEN NULL
            WHEN k.superficie_organica_pct_agricola >= 10 AND i.plaguicidas_kg_ha_cultivo >= 5 THEN 1
            ELSE 0 END AS es_organico_alto_y_plaguicidas_altos,
       CASE WHEN c.autoabastecimiento_cereales_pct IS NULL OR c.subalimentacion_pct IS NULL THEN NULL
            WHEN c.autoabastecimiento_cereales_pct > 120 AND c.subalimentacion_pct >= 5 THEN 1
            ELSE 0 END AS es_exportador_cereales_con_subalimentacion
FROM base b
JOIN dim_pais p ON p.pais_id = b.pais_id
JOIN c ON c.pais_id = b.pais_id AND c.anio = b.anio
LEFT JOIN hecho_pais_agro_suelo s ON s.pais_id = b.pais_id AND s.anio = b.anio
LEFT JOIN hecho_pais_agro_biodiversidad bi ON bi.pais_id = b.pais_id AND bi.anio = b.anio
LEFT JOIN hecho_pais_agro_insumos i ON i.pais_id = b.pais_id AND i.anio = b.anio
LEFT JOIN hecho_pais_agro_agua ag ON ag.pais_id = b.pais_id AND ag.anio = b.anio
LEFT JOIN hecho_pais_agro_alimentacion a ON a.pais_id = b.pais_id AND a.anio = b.anio
LEFT JOIN hecho_pais_agro_rural r ON r.pais_id = b.pais_id AND r.anio = b.anio
LEFT JOIN hecho_pais_agro_clima k ON k.pais_id = b.pais_id AND k.anio = b.anio;
"""


# Cálculos sobre las tablas de los 30 KPI industriales (industria_manufactura/matriz_industria.py, DERIVADAS).
# Patentes de residentes y no residentes: hecho_pais_jur_digital (estado_derecho). Las tres marcas es_* son
# contradicciones que la matriz pide revisar a mano (umbrales explicados en el marco metodológico de la matriz).
VISTA_INDUSTRIA = """
CREATE VIEW v_pais_industria AS
WITH base AS (
    SELECT pais_id, anio FROM hecho_pais_ind_estructura UNION SELECT pais_id, anio FROM hecho_pais_ind_cadenas
    UNION SELECT pais_id, anio FROM hecho_pais_ind_insumos UNION SELECT pais_id, anio FROM hecho_pais_ind_capacidad
    UNION SELECT pais_id, anio FROM hecho_pais_ind_ambiente UNION SELECT pais_id, anio FROM hecho_pais_ind_innovacion
    UNION SELECT pais_id, anio FROM hecho_pais_ind_tejido
)
SELECT p.iso3, b.pais_id, b.anio,
       100.0 * j.patentes_residentes / NULLIF(j.patentes_residentes + j.patentes_no_residentes, 0)
           AS autosuficiencia_patentes_pct,
       CASE WHEN e.exportaciones_tec_media_alta_pct_manuf IS NULL OR c.contenido_nacional_export_manuf_pct IS NULL
                 THEN NULL
            WHEN e.exportaciones_tec_media_alta_pct_manuf >= 50 AND c.contenido_nacional_export_manuf_pct < 60 THEN 1
            ELSE 0 END AS es_ensamblaje_sin_integracion,
       CASE WHEN i.patentes_solicitudes_por_millon_hab IS NULL OR n.empresas_innovadoras_cooperan_universidades_pct IS NULL
                 THEN NULL
            WHEN i.patentes_solicitudes_por_millon_hab >= 100 AND n.empresas_innovadoras_cooperan_universidades_pct < 10
                 THEN 1
            ELSE 0 END AS es_patentes_sin_transferencia,
       CASE WHEN i.exportaciones_bienes_cbam_pct IS NULL OR a.es_mercado_emisiones_ets IS NULL
                 OR a.precio_carbono_ponderado_usd_t IS NULL THEN NULL
            WHEN i.exportaciones_bienes_cbam_pct >= 5 AND a.es_mercado_emisiones_ets = 0
                 AND a.precio_carbono_ponderado_usd_t = 0 THEN 1
            ELSE 0 END AS es_cbam_sin_precio_carbono
FROM base b
JOIN dim_pais p ON p.pais_id = b.pais_id
LEFT JOIN hecho_pais_ind_estructura e ON e.pais_id = b.pais_id AND e.anio = b.anio
LEFT JOIN hecho_pais_ind_cadenas c ON c.pais_id = b.pais_id AND c.anio = b.anio
LEFT JOIN hecho_pais_ind_insumos i ON i.pais_id = b.pais_id AND i.anio = b.anio
LEFT JOIN hecho_pais_ind_ambiente a ON a.pais_id = b.pais_id AND a.anio = b.anio
LEFT JOIN hecho_pais_ind_innovacion n ON n.pais_id = b.pais_id AND n.anio = b.anio
LEFT JOIN hecho_pais_jur_digital j ON j.pais_id = b.pais_id AND j.anio = b.anio;
"""


def vista_pais_anual(hechos):
    cols_h = [c for c in hechos["hecho_pais_anual"][0].columns if c not in ("pais_id", "anio")]
    cols_r = [c for c in hechos["hecho_pais_relaciones_anual"][0].columns if c not in ("pais_id", "anio")]
    # las tablas país-año de las dimensiones nuevas también van a la vista ancha (como en paises_anual.csv).
    # SQLite admite como máximo 64 tablas en un JOIN: desde agroecologia/ (TABLAS_PAIS_AGRO) las tablas nuevas ya no
    # entran a v_pais_anual; se leen en su tabla hecho_*, en su vista propia (v_pais_agroecologia) o en el panel CSV.
    nuevas = [t for t, clave, _ in (TABLAS_PAIS_NUEVAS | TABLAS_PAIS_DEMOGRAFIA
                                    | TABLAS_PAIS_DEMOG_POBLACIONAL | TABLAS_PAIS_SALUD_EPI
                                    | TABLAS_PAIS_ESTADO_DERECHO | TABLAS_PAIS_MACRO | TABLAS_PAIS_LOGISTICA
                                    | TABLAS_PAIS_URBANO).values()
              if clave == ["anio"] and t in hechos
              and t not in ("hecho_pais_demog_proyecciones", "hecho_pais_macro_proyecciones_fmi")]
    cols_n = [f"n{i}.{c}" for i, t in enumerate(nuevas) for c in hechos[t][0].columns if c not in ("pais_id", "anio")]
    joins_n = "".join(f"\nLEFT JOIN {t} n{i} ON n{i}.pais_id = h.pais_id AND n{i}.anio = h.anio"
                      for i, t in enumerate(nuevas))
    sel = ", ".join([f"h.{c}" for c in cols_h] + [f"r.{c}" for c in cols_r] + cols_n)
    return f"""
CREATE VIEW v_pais_anual AS
SELECT v.iso3, v.nombre_es AS pais, v.continente, v.region_bm, v.nivel_ingreso, h.anio, {sel},
       (SELECT COUNT(*) FROM v_pais_membresia_anual m
         WHERE m.pais_id = h.pais_id AND m.anio = h.anio AND m.estado = 'pleno') AS n_organizaciones_clave
FROM hecho_pais_anual h
JOIN v_pais v ON v.pais_id = h.pais_id
LEFT JOIN hecho_pais_relaciones_anual r ON r.pais_id = h.pais_id AND r.anio = h.anio{joins_n};"""


def vista_subdivision_anual(hechos):
    """Une todas las tablas provincia-año (las de una fila por subdivisión y año) en una vista ancha."""
    anuales = [t for t, (d, clave) in hechos.items() if t.startswith("hecho_subdivision") and clave == ["subdivision_id", "anio"]]
    # una columna que aparece en dos tablas (p. ej. meses_con_dato) lleva el tema como prefijo en ambas
    repetidas = pd.Series([c for t in anuales for c in hechos[t][0].columns]).value_counts()
    selects, joins = [], []
    for i, t in enumerate(anuales):
        alias = f"t{i}"
        prefijo = t.replace("hecho_subdivision_", "")
        for c in hechos[t][0].columns:
            if c in ("subdivision_id", "anio"):
                continue
            nombre = c if repetidas[c] == 1 else f"{prefijo}_{c}"
            selects.append(f"{alias}.{c} AS {nombre}")
        joins.append(f"LEFT JOIN {t} {alias} ON {alias}.subdivision_id = e.subdivision_id AND {alias}.anio = e.anio")
    union = "\n    UNION ".join(f"SELECT subdivision_id, anio FROM {t}" for t in anuales)
    return (f"CREATE VIEW v_subdivision_anual AS\nWITH esqueleto AS (\n    {union}\n)\n"
            f"SELECT s.iso3, s.codigo, s.nombre AS subdivision, s.region_subnacional, e.anio,\n       "
            + ",\n       ".join(selects)
            + "\nFROM esqueleto e\nJOIN v_subdivision s ON s.subdivision_id = e.subdivision_id\n"
            + "\n".join(joins) + ";")


def validar_membresias(con, pais, original):
    """La vista larga tiene que reproducir exactamente las columnas miembro_* de alianzas_pais_anual.csv."""
    larga = pd.read_sql("SELECT pais_id, anio, organizacion_codigo FROM v_pais_membresia_anual "
                        "WHERE estado = 'pleno' AND anio >= 2000", con)
    larga["iso3"] = larga.pais_id.map(dict(zip(pais.pais_id, pais.iso3)))
    larga = larga[larga.iso3.isin(original.iso3)]
    miembro = [c for c in original.columns if c.startswith("miembro_")]
    ancha = original.melt(id_vars=["iso3", "anio"], value_vars=miembro, var_name="org", value_name="v")
    ancha = ancha[ancha.v == 1]
    org_de_col = {f"miembro_{snake(o)}": o for o in larga.organizacion_codigo.unique()}
    ancha["organizacion_codigo"] = ancha.org.map(org_de_col)
    assert ancha.organizacion_codigo.notna().all(), set(ancha[ancha.organizacion_codigo.isna()].org)
    a = set(zip(ancha.iso3, ancha.anio, ancha.organizacion_codigo))
    b = set(zip(larga.iso3, larga.anio, larga.organizacion_codigo))
    return len(a), len(a - b), len(b - a)


def main():
    TABLAS.mkdir(exist_ok=True)
    # Las tablas de cada paso salen con el código ISO de la fuente; desde acá, códigos propios (MALV)
    recodificar_arbol(ETL)
    print("1. Dimensiones geográficas")
    regiones, region_hoja = regiones_m49()
    bm = paises_banco_mundial()
    pais = dim_pais(region_hoja, bm)
    sub = dim_subdivision(pais)
    region_bm = (bm[["region.id", "region.value"]].drop_duplicates()
                 .rename(columns={"region.id": "region_bm_codigo", "region.value": "nombre_en"}))
    region_bm["nombre_es"] = region_bm.region_bm_codigo.map(REGION_BM_ES)
    ingreso = pd.DataFrame(NIVEL_INGRESO, columns=["nivel_ingreso_codigo", "nombre_en", "nombre_es", "orden"])
    id_ar = int(pais.loc[pais.iso3 == "ARG", "pais_id"].iloc[0])
    region_sub = pd.DataFrame([dict(region_subnacional_id=c, pais_id=id_ar, sistema="Regiones EPH (INDEC)",
                                    nombre=n) for c, n in REGION_EPH.items()])
    id_de = dict(zip(pais.iso3, pais.pais_id))
    id_sub = dict(zip(sub.codigo, sub.subdivision_id))
    reclamos = pd.DataFrame([dict(pais_id=id_de[t], pais_reclamante_id=id_de[r],
                                  subdivision_reclamante_id=id_sub.get(s), descripcion=d)
                             for t, r, s, d in RECLAMOS])
    eq_pais = equivalencias_pais(pais, bm)
    eq_sub = equivalencias_subdivision(sub)
    print(f"   {len(pais)} países/territorios, {len(sub)} subdivisiones, {len(eq_pais)} equivalencias de país")

    print("2. Hechos")
    hechos_p, extra_p = leer_paises(pais)
    hechos_s, extra_s = leer_provincias(sub)
    hechos = hechos_p | hechos_s | leer_subdivisiones_nuevas(sub)

    print("3. Base SQLite")
    BASE.unlink(missing_ok=True)
    con = sqlite3.connect(BASE)
    con.execute("PRAGMA foreign_keys = ON")
    ddl_hechos = [ddl_hecho(t, d, clave) for t, (d, clave) in hechos.items()]
    con.executescript(DDL_DIMENSIONES + "\n".join(ddl_hechos))
    dims = {
        "dim_region_geografica": regiones, "dim_region_bm": region_bm, "dim_nivel_ingreso": ingreso,
        "dim_pais": pais, "dim_region_subnacional": region_sub, "dim_subdivision": sub,
        "pais_equivalencia": eq_pais, "subdivision_equivalencia": eq_sub, "rel_reclamo_territorial": reclamos,
        "dim_organizacion": extra_p["dim_organizacion"], "dim_acuerdo_comercial": extra_p["dim_acuerdo_comercial"],
        "dim_rama_cepal": extra_s["dim_rama_cepal"],
    }
    # dim_pais y dim_subdivision se apuntan a sí mismas: se cargan sin chequeo y se valida al final
    con.execute("PRAGMA foreign_keys = OFF")
    for t, d in dims.items():
        insertar(con, t, d)
    for t, (d, _) in hechos.items():
        insertar(con, t, d)
    con.executescript(VISTAS + vista_pais_anual(hechos) + "\n" + vista_subdivision_anual(hechos))
    if all(t in hechos for t, _, _ in TABLAS_PAIS_DEMOGRAFIA.values()):
        con.executescript(VISTA_DEMOGRAFIA)
    if all(t in hechos for t, _, _ in TABLAS_PAIS_SALUD_EPI.values()):
        con.executescript(VISTA_SALUD_EPI)
    if all(t in hechos for t, _, _ in TABLAS_PAIS_ESTADO_DERECHO.values()):
        con.executescript(VISTA_ESTADO_DERECHO)
    if all(t in hechos for t, _, _ in TABLAS_PAIS_LOGISTICA.values()):
        con.executescript(VISTA_LOGISTICA)
    if all(t in hechos for t, _, _ in TABLAS_PAIS_URBANO.values()):
        con.executescript(VISTA_DESARROLLO_URBANO)
    if all(t in hechos for t, _, _ in TABLAS_PAIS_AGRO.values()):
        con.executescript(VISTA_AGROECOLOGIA)
    if all(t in hechos for t, _, _ in TABLAS_PAIS_INDUSTRIA.values()) and "hecho_pais_jur_digital" in hechos:
        con.executescript(VISTA_INDUSTRIA)
    if all(t in hechos for t, _, _ in TABLAS_PAIS_EDUCACION_SISTEMA.values()) and "hecho_pais_educacion" in hechos:
        con.executescript(VISTA_EDUCACION_SISTEMA)
    errores = con.execute("PRAGMA foreign_key_check").fetchall()
    assert not errores, errores[:10]

    # Catálogo y diccionario
    archivos = {v[0]: f"argentina_provincias/{k}" for k, v in TABLAS_PROVINCIA.items()} | {
        "hecho_pais_anual": "datos_procesados/paises_anual.csv",
        "rel_pais_organizacion": "alianzas/membresias_organizaciones.csv",
        "rel_pais_acuerdo_comercial": "alianzas/tratados_comerciales_pais.csv",
        "rel_alianza_militar_anual": "alianzas/alianzas_militares_diadas.csv",
        "hecho_pais_relaciones_anual": "alianzas/alianzas_pais_anual.csv",
        "hecho_pais_perfil_factbook": "factbook/factbook_perfil_pais.csv",
        "rel_pais_frontera": "factbook/factbook_fronteras.csv",
        "rel_pais_composicion": "factbook/factbook_composicion.csv",
        "rel_pais_socio_comercial": "factbook/factbook_socios_comerciales.csv",
    } | {t: f"fuentes_nuevas/{a}" for a, (t, _, _) in (TABLAS_PAIS_NUEVAS | TABLAS_SUBDIVISION_NUEVAS).items()} | {
        t: f"indicadores_sociales_digitales/{a}" for a, (t, _, _) in TABLAS_PAIS_SOCIALES.items()} | {
        t: f"suicidio_estandarizado/{a}" for a, (t, _, _, _) in TABLAS_PAIS_SUICIDIO.items()} | {
        t: f"metro_ciudades/datos/{a}" for a, (t, _, _) in TABLAS_PAIS_METRO.items()} | {
        t: f"datos_demograficos/datos/{a}" for a, (t, _, _) in TABLAS_PAIS_DEMOGRAFIA.items()} | {
        t: f"demografia_poblacional/datos/{a}" for a, (t, _, _) in TABLAS_PAIS_DEMOG_POBLACIONAL.items()} | {
        t: f"salud_epidemiologica/datos/{a}" for a, (t, _, _) in TABLAS_PAIS_SALUD_EPI.items()} | {
        t: f"estado_derecho/datos/{a}" for a, (t, _, _) in TABLAS_PAIS_ESTADO_DERECHO.items()} | {
        t: f"macroeconomia/datos/{a}" for a, (t, _, _) in TABLAS_PAIS_MACRO.items()} | {
        t: f"logistica_excom/datos/{a}" for a, (t, _, _) in TABLAS_PAIS_LOGISTICA.items()} | {
        t: f"desarrollo_urbano/datos/{a}" for a, (t, _, _) in TABLAS_PAIS_URBANO.items()} | {
        t: f"agroecologia/datos/{a}" for a, (t, _, _) in TABLAS_PAIS_AGRO.items()} | {
        t: f"industria_manufactura/datos/{a}" for a, (t, _, _) in TABLAS_PAIS_INDUSTRIA.items()} | {
        t: f"educacion_sistema/datos/{a}" for a, (t, _, _) in TABLAS_PAIS_EDUCACION_SISTEMA.items()}
    fuentes = FUENTE_PROVINCIA | {
        "hecho_pais_anual": "Banco Mundial, OMS, ILOSTAT, World Happiness Report (pasos 1 y 2)",
        "rel_pais_organizacion": "COW IGO v3 + carga manual verificada con Wikidata",
        "rel_pais_acuerdo_comercial": "DESTA 2.0", "rel_alianza_militar_anual": "ATOP 5.1",
        "hecho_pais_relaciones_anual": "COW IGO, DESTA, ATOP (conteos)",
        "hecho_pais_perfil_factbook": "CIA World Factbook, foto del 22-01-2026 (factbook/factbook.json en GitHub)",
        "rel_pais_frontera": "CIA World Factbook, foto del 22-01-2026",
        "rel_pais_composicion": "CIA World Factbook, foto del 22-01-2026 (religiones, etnias, idiomas)",
        "rel_pais_socio_comercial": "CIA World Factbook, foto del 22-01-2026 (5 principales socios)",
        "dim_pais": "maestros/paises_maestro.csv (ISO 3166-1, Banco Mundial, Wikidata) + dependencias a mano",
        "dim_subdivision": "maestros/subdivisiones_maestro.csv (ISO 3166-2, Wikidata) + regiones EPH",
        "dim_region_geografica": "ONU M49 (lukes/ISO-3166-Countries-with-Regional-Codes)",
        "dim_region_bm": "Banco Mundial API", "dim_nivel_ingreso": "Banco Mundial API",
        "dim_organizacion": "alianzas/membresias_organizaciones.csv",
        "dim_acuerdo_comercial": "DESTA 2.0", "dim_rama_cepal": "CEPAL-MECON",
        "dim_region_subnacional": "INDEC, regiones de la EPH",
        "pais_equivalencia": "maestros, Banco Mundial, WHR (paso 2), ILOSTAT (paso 2), Correlates of War, "
                             "CIA World Factbook",
        "subdivision_equivalencia": "códigos INDEC y GAUL del script de provincias + nombres en las fuentes",
        "rel_reclamo_territorial": "carga manual",
    } | {t: f for t, _, f in (TABLAS_PAIS_NUEVAS | TABLAS_SUBDIVISION_NUEVAS | TABLAS_PAIS_SOCIALES
                             | TABLAS_PAIS_METRO | TABLAS_PAIS_DEMOGRAFIA
                             | TABLAS_PAIS_DEMOG_POBLACIONAL | TABLAS_PAIS_SALUD_EPI
                             | TABLAS_PAIS_ESTADO_DERECHO | TABLAS_PAIS_MACRO | TABLAS_PAIS_LOGISTICA
                             | TABLAS_PAIS_URBANO | TABLAS_PAIS_AGRO | TABLAS_PAIS_INDUSTRIA
                             | TABLAS_PAIS_EDUCACION_SISTEMA).values()} | {
        t: f for t, _, f, _ in TABLAS_PAIS_SUICIDIO.values()}
    catalogo, diccionario = [], []
    for t in list(dims) + list(hechos):
        d = dims[t] if t in dims else hechos[t][0]
        tipo = t.split("_")[0] if t.split("_")[0] in ("dim", "hecho", "rel") else "puente"
        grano = ", ".join(hechos[t][1]) if t in hechos else GRANO_DIM[t]
        anio = next((c for c in ("anio", "decada_censal", "anio_cosecha", "anio_censo", "anio_eleccion", "anio_ingreso",
                                 "anio_entrada_vigor") if c in d), None)
        catalogo.append(dict(tabla=t, tipo=tipo, grano=grano, fuente=fuentes.get(t), archivo_origen=archivos.get(t),
                             filas=len(d), anio_min=int(d[anio].min()) if anio else None,
                             anio_max=int(d[anio].max()) if anio else None))
        for c in d.columns:
            diccionario.append(dict(tabla=t, columna=c, tipo_sql=tipo_sql(d[c]), unidad=unidad(c),
                                    pct_nulos=round(100 * d[c].isna().mean(), 1)))
    insertar(con, "ref_catalogo_tabla", pd.DataFrame(catalogo))
    insertar(con, "ref_diccionario_columna", pd.DataFrame(diccionario))
    con.commit()

    print("4. Controles")
    total, faltan, sobran = validar_membresias(con, pais, extra_p["alianzas_pais_anual_original"])
    print(f"   membresías país-año recalculadas: {total} en el CSV; faltan {faltan}, sobran {sobran}")
    assert faltan == 0 and sobran == 0
    ali = extra_p["alianzas_pais_anual_original"]
    n = pd.read_sql("SELECT iso3, anio, n_organizaciones_clave FROM v_pais_anual", con)
    m = ali[["iso3", "anio", "n_organizaciones_clave"]].merge(n, on=["iso3", "anio"], suffixes=("", "_vista"))
    assert (m.n_organizaciones_clave == m.n_organizaciones_clave_vista).all()
    grupos = pd.read_csv(PROV / "vab_provincia_grupos_largo.csv")
    vista = pd.read_sql("SELECT d.codigo AS provincia_iso, g.anio, g.grupo_sector AS grupo, g.vab_mill_pesos_2004 "
                        "FROM v_vab_provincia_grupo g JOIN dim_subdivision d USING (subdivision_id)", con)
    m = grupos.merge(vista, on=["provincia_iso", "anio", "grupo"], suffixes=("", "_vista"))
    assert len(m) == len(grupos) and (m.vab_mill_pesos_2004 - m.vab_mill_pesos_2004_vista).abs().max() < 1e-3
    print("   VAB por grupo recalculado desde las 52 ramas: coincide con vab_provincia_grupos_largo.csv")
    print(pd.read_sql("SELECT * FROM v_control_poblacion_pais_vs_subdivisiones WHERE anio IN (2010, 2022, 2024)", con)
          .to_string(index=False))
    # Dimensiones nuevas: tres cruces entre fuentes independientes
    c = pd.read_sql("""SELECT f.anio, SUM(f.tributarios_origen_provincial_mill_pesos) AS aif,
                              SUM(r.recaudacion_propia_mill_pesos) AS dnap
                       FROM hecho_subdivision_finanzas_publicas f
                       JOIN hecho_subdivision_fiscal r USING (subdivision_id, anio) GROUP BY f.anio""", con)
    print("   recaudación propia, AIF / DNAP: entre "
          f"{(c.aif / c.dnap).min():.3f} y {(c.aif / c.dnap).max():.3f} ({c.anio.min()}-{c.anio.max()})")
    c = pd.read_sql("""SELECT d.anio, SUM(d.servicio_deuda_intereses_mill_pesos) AS deuda,
                              SUM(f.intereses_deuda_mill_pesos) AS aif
                       FROM hecho_subdivision_financiero d
                       JOIN hecho_subdivision_finanzas_publicas f USING (subdivision_id, anio)
                       WHERE d.servicio_deuda_intereses_mill_pesos IS NOT NULL GROUP BY d.anio""", con)
    print("   intereses de deuda provincial, planilla de servicios / AIF: entre "
          f"{(c.deuda / c.aif).min():.3f} y {(c.deuda / c.aif).max():.3f}")
    assert ((c.deuda / c.aif - 1).abs() < 0.05).all()
    c = pd.read_sql("""SELECT p.iso3, a.anio, SUM(a.emisiones_gei_total_tco2e) / 1e6 AS regiones,
                              e.emisiones_gei_total_mtco2e AS nacional
                       FROM hecho_subdivision_ambiental a
                       JOIN dim_subdivision d USING (subdivision_id) JOIN dim_pais p ON p.pais_id = d.pais_id
                       JOIN hecho_pais_emisiones e ON e.pais_id = p.pais_id AND e.anio = a.anio
                       WHERE a.anio = 2022 GROUP BY p.iso3, a.anio""", con)
    c["regiones_sobre_nacional"] = (c.regiones / c.nacional).round(3)
    print("   emisiones 2022, suma de regiones OCDE / dato nacional BM:",
          dict(zip(c.iso3, c.regiones_sobre_nacional)))
    print(f"   {extra_p['columnas_panel_en_tablas_nuevas']} columnas de paises_anual.csv (paso 3) coinciden con sus "
          "tablas de dimensiones nuevas: van solo a esas tablas y a v_pais_anual")
    if extra_p["columnas_vacias_descartadas"]:
        print("   columnas vacías descartadas del panel:", extra_p["columnas_vacias_descartadas"])

    print("5. Exportando")
    (MASTER / "esquema.sql").write_text(
        "-- Generado por construir_master.py\n\n" + "\n\n".join(
            r[0] + ";" for r in con.execute("SELECT sql FROM sqlite_master WHERE sql IS NOT NULL ORDER BY "
                                            "CASE type WHEN 'table' THEN 0 ELSE 1 END, rowid")))
    for t, d in dims.items():
        d.to_csv(TABLAS / f"{t}.csv", index=False)
    pd.read_sql("SELECT * FROM v_pais", con).to_csv(TABLAS / "v_pais.csv", index=False)
    pd.read_sql("SELECT * FROM ref_catalogo_tabla", con).to_csv(TABLAS / "ref_catalogo_tabla.csv", index=False)
    pd.read_sql("SELECT * FROM ref_diccionario_columna", con).to_csv(TABLAS / "ref_diccionario_columna.csv", index=False)
    con.execute("VACUUM")
    con.close()
    print(f"   {BASE.name}: {BASE.stat().st_size / 1e6:.1f} MB, {len(dims) + len(hechos) + 2} tablas")


if __name__ == "__main__":
    main()
