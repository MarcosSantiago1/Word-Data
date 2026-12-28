"""
EL MUNDO POR SUBDIVISIÓN: estados, provincias, regiones y departamentos de todos los países.

Es la versión mundial de latam_subnacional/: la misma idea (una fila por subdivisión + año,
clave subdivision_iso = código ISO 3166-2 de etl/maestros/subdivisiones_maestro.csv), pero con
las fuentes que cubren muchos países con un mismo método. Las fuentes de un solo país (IBGE,
INDEC, DANE...) siguen en latam_subnacional/ y argentina_provincias/.

Fuentes (todas abiertas):
  1. Global Data Lab (Universidad de Radboud): IDH subnacional y sus componentes (esperanza de
     vida, escolaridad, ingreso), índice de género y población, 1990-2022, unas 1.800 regiones
     de 166 países. Se baja de Zenodo (registro "Global Data Lab SHDI and regions with codes").
  2. DOSE (Wenz et al., Potsdam): PIB regional informado por las oficinas de estadística, en
     moneda local y en dólares, con la parte de agro, industria y servicios, 1.660 regiones de
     83 países (Zenodo).
  3. Kummu et al. (Universidad Aalto): PIB per cápita en dólares PPA de 2021 de las unidades
     subnacionales informadas por 89 países, 1990-2024 (Zenodo).
  4. OCDE, base de estadísticas regionales: población, PIB, empleo, salud, educación,
     homicidios, temperatura... de 54 países (los 38 de la OCDE + Argentina, Brasil, China,
     India, Indonesia, Rusia, Sudáfrica, Perú, Túnez y otros).
  5. Temperatura media anual (Banco Mundial, CCKP, reanálisis ERA5) de 74 países; donde no hay,
     la de la OCDE y la de DOSE.
  6. Wikidata: población por año, superficie y capital de las 3.590 subdivisiones, y gobernantes.

Cada fuente usa sus propias unidades (regiones de encuestas, NUTS, GADM, TL2/TL3...). El paso
clave es el CRUCE de esas unidades con los códigos ISO: queda documentado unidad por unidad en
cruce_unidades_fuente.csv (cómo se cruzó cada una y si la unidad coincide con la subdivisión,
agrupa varias o no tiene equivalente).

Qué genera (en esta carpeta):
  idh_subdivision_anual.csv            subdivisión + año: IDH, salud, educación, ingreso, género (GDL)
  idh_region_gdl_anual.csv             región GDL + año: lo mismo en las regiones originales (todas)
  economia_subdivision_anual.csv       subdivisión + año: PIB regional (DOSE) y PIB pc PPA (Kummu)
  ocde_subdivision_anual.csv           subdivisión + año: indicadores regionales de la OCDE (54 países)
  temperatura_subdivision_anual.csv    subdivisión + año: temperatura media (°C) y lluvia (DOSE)
  poblacion_wikidata_subdivision_anual.csv  subdivisión + año: población según Wikidata
  datos_fijos_subdivision.csv          subdivisión: superficie y capital (Wikidata)
  gobernantes_subdivision.csv          mandato de gobernador / jefe de la subdivisión (Wikidata)
  gobierno_subdivision_anual.csv       subdivisión + año: quién gobernaba (Wikidata)
  cruce_unidades_fuente.csv            una fila por unidad de cada fuente y su código ISO
  cobertura_por_pais.csv               cuántas subdivisiones tiene cada país en cada tabla
La explicación paso a paso está en GUIA_SUBNACIONAL_MUNDO.md.

Cómo ejecutarlo (desde la carpeta etl/):
    pip install -r requirements.txt
    python subnacional_mundo/extraer_subnacional_mundo.py
Tarda unos 30 minutos la primera vez (la OCDE y Wikidata son lentas). Los archivos originales
quedan en crudos/ y no se vuelven a bajar; con ETL_REFRESCAR=1 se renuevan (y de Zenodo se
busca la última versión de cada base).
"""

import difflib
import gzip
import io
import json
import math
import os
import re
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

CARPETA = Path(__file__).resolve().parent
CRUDOS = CARPETA / "crudos"
ETL = CARPETA.parent
MAESTRO_SUBDIVISIONES = ETL / "maestros" / "subdivisiones_maestro.csv"
REFRESCAR = os.environ.get("ETL_REFRESCAR") == "1"
NAVEGADOR = {"User-Agent": "Mozilla/5.0 (proyecto educativo analista de datos)"}
AGENTE_WIKIDATA = {"Accept": "text/csv", "User-Agent": "analista-datos/1.0 (proyecto educativo)"}

# Se reutilizan las definiciones de la OCDE y de Wikidata del paso latinoamericano
sys.path.insert(0, str(ETL / "latam_subnacional"))
from extraer_latam_subnacional import (CARGOS_DESCARTADOS, CONSULTA_GOBERNANTES,  # noqa: E402
                                       FLUJOS_OCDE, INDICADORES_OCDE, SECTORES_OCDE, URL_OCDE,
                                       VIAS_CARGO)

SUB = pd.read_csv(MAESTRO_SUBDIVISIONES, keep_default_na=False, na_values=[""])  # "NA" = Namibia
NOMBRE_SUBDIVISION = dict(zip(SUB.subdivision_iso, SUB.nombre))
PAIS_DE = dict(zip(SUB.subdivision_iso, SUB.iso3))
LATAM = {"ARG", "BOL", "BRA", "CHL", "COL", "CRI", "CUB", "DOM", "ECU", "GTM", "HND", "HTI", "MEX",
         "NIC", "PAN", "PER", "PRY", "SLV", "URY", "VEN"}


# ---------------------------------------------------------------------------
# Herramientas comunes
# ---------------------------------------------------------------------------
def descargar(url, archivo, fija=False, timeout=600, encabezados=None):
    """Baja url a crudos/archivo. fija=True: no se vuelve a bajar ni con ETL_REFRESCAR."""
    destino = CRUDOS / archivo
    if destino.exists() and (fija or not REFRESCAR):
        print(f"  ya existe {archivo}, no se descarga")
        return destino
    print(f"  descargando {archivo} ...")
    try:
        for intento in range(5):  # la OCDE responde 429 si se le piden muchas cosas seguidas
            r = requests.get(url, headers=encabezados or NAVEGADOR, timeout=timeout)
            if r.status_code != 429:
                break
            time.sleep(60 * (intento + 1))
        r.raise_for_status()
    except requests.RequestException as error:
        if not destino.exists():
            raise
        print(f"  AVISO_FUENTE {archivo}: falló la descarga ({error}); se usa la copia anterior")
        return destino
    destino.write_bytes(gzip.compress(r.content) if archivo.endswith(".gz") and not url.endswith(".gz")
                        else r.content)
    return destino


def zenodo(registro, patrones):
    """Baja de Zenodo los archivos de un registro cuyo nombre cumple cada patrón (regex) y
    devuelve {nombre_local: ruta}. Zenodo da un número nuevo a cada versión: con
    ETL_REFRESCAR=1 se pregunta cuál es la última versión del registro."""
    versiones = CRUDOS / "zenodo_versiones.json"
    vistas = json.loads(versiones.read_text()) if versiones.exists() else {}
    rutas = {local: CRUDOS / local for local in patrones}
    if all(r.exists() for r in rutas.values()) and not REFRESCAR:
        for local in patrones:
            print(f"  ya existe {local}, no se descarga")
        return rutas
    try:
        r = requests.get(f"https://zenodo.org/api/records/{registro}/versions/latest", timeout=120)
        r.raise_for_status()
        info = r.json()
        for local, patron in patrones.items():
            archivo = next(f for f in info["files"] if re.search(patron, f["key"]))
            anterior = vistas.get(local, {})
            if rutas[local].exists() and anterior.get("checksum") == archivo["checksum"]:
                print(f"  {local}: sin cambios en Zenodo")
                continue
            print(f"  descargando {local} ({archivo['key']}, versión {info['id']}) ...")
            d = requests.get(archivo["links"]["self"], timeout=1800)
            d.raise_for_status()
            rutas[local].write_bytes(d.content)
            vistas[local] = {"registro": info["id"], "archivo": archivo["key"], "checksum": archivo["checksum"],
                             "version": info["metadata"].get("version"),
                             "fecha": info["metadata"].get("publication_date")}
        versiones.write_text(json.dumps(vistas, indent=1, ensure_ascii=False))
    except (requests.RequestException, StopIteration, KeyError) as error:
        if not all(r.exists() for r in rutas.values()):
            raise
        print(f"  AVISO_FUENTE Zenodo {registro}: falló la consulta ({error}); se usa la copia anterior")
    return rutas


# Palabras genéricas que se sacan antes de comparar nombres ("Región de Murcia" = "Murcia")
GENERICAS = (r"departamento|department|provincia|province|provinsi|region|regiao|estado|state|"
             r"de|del|la|el|y|and|of|the|distrito|district|regional|oblast|oblysy|krai|kray|"
             r"respublika|republic|republica|governorate|gouvernorat|muhafazat|prefecture|county|"
             r"municipality|municipio|city|ciudad|autonomous|autonoma|division|voivodeship|wojewodztwo|"
             r"canton|kanton|federal|territory|capital|le|les|di|do|da|dos|das|des|du|"
             r"zone|zona|wilayah|wilaya|ilce|il|ili|shi|sheng|zizhiqu|ken|to|fu|do|ostan|vilayati|"
             r"mkoa|jihoyi|kraj|kreis|land|okrug|area|areas")


def normalizar(texto):
    """'Región de Ñuble' -> 'nuble': sin tildes, sin mayúsculas, sin palabras genéricas."""
    texto = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode().lower()
    texto = texto.replace("&", " and ").replace("-", " ").replace("'", "")
    texto = re.sub(rf"\b({GENERICAS})\b", " ", texto)
    return re.sub(r"[^a-z0-9]", "", texto)


# (iso3, nombre normalizado) -> código ISO, con el nombre limpio, el ISO y los de Wikidata
INDICE = {}
for _, s in SUB.iterrows():
    for columna in ("nombre", "nombre_iso", "nombre_es", "nombre_en"):
        if pd.notna(s[columna]) and normalizar(s[columna]):
            INDICE.setdefault((s.iso3, normalizar(s[columna])), s.subdivision_iso)
POR_PAIS = {}
for (iso3, n), codigo in INDICE.items():
    POR_PAIS.setdefault(iso3, {})[n] = codigo

# Código GADM (lo usan DOSE y otras bases) de cada subdivisión, según Wikidata (P8714) y
# código HASC (P8119, lo usa el Banco Mundial). Se consulta una vez y queda fijo en crudos/.
CONSULTA_CODIGOS = """SELECT ?iso ?gadm ?hasc WHERE { VALUES (?sub ?iso) { {valores} }
OPTIONAL { ?sub wdt:P8714 ?gadm } OPTIONAL { ?sub wdt:P8119 ?hasc } }"""

# Unidades que no se cruzan bien solas: (iso3, nombre en la fuente) -> código ISO.
# None = no tiene equivalente en el primer nivel ISO (se deja sin cruzar a propósito).
A_MANO = {
    ("MYS", "Kuala Lumpur Federal Territory"): "MY-14", ("IRQ", "Nenava"): "IQ-NI",
    ("IRQ", "Ninewa"): "IQ-NI", ("IRQ", "Kerbela"): "IQ-KA", ("IRQ", "Salahaddin"): "IQ-SD",
    ("IRQ", "Diala"): "IQ-DI", ("IRQ", "Kirkuk"): "IQ-KI", ("IRQ", "Sulaimaniya"): "IQ-KR",
    ("IRQ", "Erbil"): "IQ-KR", ("IRQ", "Dahuk"): "IQ-KR",  # las tres forman la región del Kurdistán ("IRQ", "Muthanna"): "IQ-MU",
    ("IRQ", "Qadisiyah"): "IQ-QA", ("IRQ", "Thi-Qar"): "IQ-DQ", ("IRQ", "Missan"): "IQ-MA",
    ("IRQ", "Wasit"): "IQ-WA", ("IRQ", "Babylon"): "IQ-BB", ("IRQ", "Anbar"): "IQ-AN",
    ("IRQ", "Najaf"): "IQ-NA", ("IRQ", "Basrah"): "IQ-BA", ("IRQ", "Baghdad"): "IQ-BG",
    # La fuente da "Lima" con la capital adentro: va al departamento (igual que en latam_subnacional)
    ("PER", "Lima"): "PE-LIM", ("PER", "Lima Province"): "PE-LIM",
    ("COL", "Bogota"): "CO-DC", ("COL", "Bogota D.C."): "CO-DC", ("COL", "Bogota Capital District"): "CO-DC",
    ("ARG", "Buenos Aires City"): "AR-C", ("ARG", "Ciudad de Buenos Aires"): "AR-C",
    ("ARG", "City of Buenos Aires"): "AR-C", ("ARG", "Ciudad Autonoma de Buenos Aires"): "AR-C",
    ("MEX", "Mexico City"): "MX-CMX", ("MEX", "Distrito Federal"): "MX-CMX", ("MEX", "México D.C."): "MX-CMX",
    ("MEX", "Mexico"): "MX-MEX", ("MEX", "Estado de Mexico"): "MX-MEX",
    ("BRA", "Distrito Federal"): "BR-DF", ("VEN", "Distrito Capital"): "VE-A",
    ("COL", "San Andres"): "CO-SAP", ("COL", "Cauca Valley"): "CO-VAC",
    ("CHL", "Metropolitana"): "CL-RM", ("CHL", "Santiago Metropolitan"): "CL-RM",
    ("USA", "District of Columbia"): "US-DC", ("USA", "Washington DC"): "US-DC",
    ("GBR", "England"): "GB-ENG", ("GBR", "Scotland"): "GB-SCT", ("GBR", "Wales"): "GB-WLS",
    ("GBR", "Northern Ireland"): "GB-NIR",
    ("ESP", "Comunidad de Madrid"): "ES-MD", ("ESP", "Madrid"): "ES-MD",
    ("ESP", "Comunitat Valenciana"): "ES-VC", ("ESP", "Valencia"): "ES-VC",
    ("ESP", "Basque Country"): "ES-PV", ("ESP", "Pais Vasco"): "ES-PV", ("ESP", "Navarra"): "ES-NC",
    ("ESP", "Murcia"): "ES-MC", ("ESP", "Region de Murcia"): "ES-MC",
    ("ITA", "Aosta Valley"): "IT-23", ("ITA", "Valle d'Aosta"): "IT-23",
    ("ITA", "Trentino-Alto Adige"): "IT-32", ("ITA", "Friuli-Venezia Giulia"): "IT-36",
    ("ITA", "Emilia-Romagna"): "IT-45",
    ("RUS", "Moscow"): "RU-MOW", ("RUS", "Moscow Oblast"): "RU-MOS", ("RUS", "Moskva"): "RU-MOW",
    ("RUS", "Saint Petersburg"): "RU-SPE", ("RUS", "St. Petersburg"): "RU-SPE",
    ("RUS", "Leningrad Oblast"): "RU-LEN",
    ("IND", "Delhi"): "IN-DL", ("IND", "NCT of Delhi"): "IN-DL", ("IND", "Orissa"): "IN-OD",
    ("IND", "Odisha"): "IN-OD", ("IND", "Pondicherry"): "IN-PY", ("IND", "Puducherry"): "IN-PY",
    ("IND", "Uttaranchal"): "IN-UK", ("IND", "Jammu and Kashmir"): "IN-JK",
    ("CHN", "Inner Mongolia"): "CN-NM", ("CHN", "Tibet"): "CN-XZ", ("CHN", "Xinjiang"): "CN-XJ",
    ("CHN", "Guangxi"): "CN-GX", ("CHN", "Ningxia"): "CN-NX",
    ("KOR", "Seoul"): "KR-11", ("KOR", "Busan"): "KR-26", ("KOR", "Incheon"): "KR-28",
    ("TUR", "Istanbul"): "TR-34", ("TUR", "Ankara"): "TR-06", ("TUR", "Izmir"): "TR-35",
    # Unidades que en ISO no son de primer nivel o que son de dos países / sin región
    ("PSE", "Gaza Strip"): "PS-GZA",
    ("KOR", "Chungcheong Region"): None,  # Chungcheong del Norte y del Sur juntas
    ("KOR", "Gyeongsang Region"): None, ("KOR", "Jeolla Region"): None,
}


# Unidades que son PARTE de una subdivisión ISO (la fuente usa un nivel más chico) y que no
# están en la lista ISO de segundo nivel: regiones francesas anteriores a 2016 y regiones de
# Inglaterra. (iso3, nombre) -> código ISO de la subdivisión que las contiene.
PARTE_DE_A_MANO = {
    **{("FRA", n): "FR-GES" for n in ("Champagne-Ardenne", "Lorraine", "Alsace")},
    **{("FRA", n): "FR-HDF" for n in ("Picardie", "Nord", "Nord-Pas-de-Calais")},
    **{("FRA", n): "FR-NOR" for n in ("Haute-Normandie", "Basse-Normandie")},
    **{("FRA", n): "FR-BFC" for n in ("Bourgogne", "Franche-Comte")},
    **{("FRA", n): "FR-NAQ" for n in ("Poitou-Charentes", "Aquitaine", "Limousin")},
    **{("FRA", n): "FR-OCC" for n in ("Midi-Pyrenees", "Languedoc-Roussillon")},
    **{("FRA", n): "FR-ARA" for n in ("Rhone-Alpes", "Auvergne")},
    ("FRA", "Centre"): "FR-CVL",
    # Indonesia: el primer nivel ISO son 7 grupos de islas; las provincias Maluku y Papua se
    # llaman igual que su grupo, pero son solo una parte
    ("IDN", "Maluku"): "ID-ML", ("IDN", "Papua"): "ID-PP",
    **{("GBR", n): "GB-ENG" for n in ("North East", "North West", "Yorkshire and The Humber", "East Midlands",
                                      "West Midlands", "East of England", "London", "South East", "South West")},
}

_malos = {v for v in list(A_MANO.values()) + list(PARTE_DE_A_MANO.values()) if v and v not in NOMBRE_SUBDIVISION}
assert not _malos, f"A_MANO con códigos que no están en el maestro: {_malos}"


def indice_segundo_nivel():
    """(iso3, nombre normalizado) -> subdivisión ISO de primer nivel que la contiene, para las
    unidades de segundo nivel de la norma ISO 3166-2 (provincias de Indonesia dentro de las islas,
    distritos de Bangladés dentro de las divisiones, departamentos franceses dentro de las
    regiones...). Los padres salen del paquete pycountry; los nombres en inglés y español, de
    Wikidata (P300, fijo en crudos/)."""
    import pycountry
    archivo = CRUDOS / "wikidata_nombres_iso_3166_2.csv"
    if not archivo.exists():
        consulta = ('SELECT ?code ?en ?es WHERE { ?x wdt:P300 ?code . '
                    'OPTIONAL { ?x rdfs:label ?en FILTER(lang(?en)="en") } '
                    'OPTIONAL { ?x rdfs:label ?es FILTER(lang(?es)="es") } }')
        r = requests.post("https://query.wikidata.org/sparql", data={"query": consulta},
                          headers=AGENTE_WIKIDATA, timeout=300)
        r.raise_for_status()
        archivo.write_text(r.text)
    nombres = pd.read_csv(archivo, keep_default_na=False, na_values=[""])
    padre = {s.code: s.parent_code for s in pycountry.subdivisions}
    indice = {}
    for s in pycountry.subdivisions:
        if s.code in NOMBRE_SUBDIVISION:
            continue
        arriba = padre.get(s.code)
        while arriba and arriba not in NOMBRE_SUBDIVISION:
            arriba = padre.get(arriba)
        if not arriba:
            continue
        iso3 = PAIS_DE[arriba]
        extra = nombres[nombres.code == s.code]
        for n in [s.name] + list(extra.en.dropna()) + list(extra.es.dropna()):
            if normalizar(n) and (iso3, normalizar(n)) not in INDICE:
                indice.setdefault((iso3, normalizar(n)), set()).add(arriba)
    # Un nombre que aparece bajo dos subdivisiones distintas no sirve para decidir
    return {k: next(iter(v)) for k, v in indice.items() if len(v) == 1}


SEGUNDO_NIVEL = {}  # se llena la primera vez que se usa (necesita crudos/)


def cruzar(iso3, nombre, gadm=None, gadm_a_iso=None):
    """(código ISO, método) de una unidad: a mano, por código GADM, por nombre o por parecido.
    Si la unidad es más chica que la subdivisión ISO (segundo nivel), devuelve la subdivisión que
    la contiene con un método que empieza con "parte de"."""
    if (iso3, nombre) in A_MANO:
        return A_MANO[(iso3, nombre)], "a mano"
    if (iso3, nombre) in PARTE_DE_A_MANO:
        return PARTE_DE_A_MANO[(iso3, nombre)], "parte de (a mano)"
    if gadm and gadm_a_iso and gadm in gadm_a_iso:
        return gadm_a_iso[gadm], "código GADM (Wikidata)"
    n = normalizar(nombre)
    if (iso3, n) in INDICE:
        return INDICE[(iso3, n)], "nombre"
    if not SEGUNDO_NIVEL:
        SEGUNDO_NIVEL.update(indice_segundo_nivel())
    if (iso3, n) in SEGUNDO_NIVEL:
        return SEGUNDO_NIVEL[(iso3, n)], "parte de (segundo nivel ISO)"
    candidatos = POR_PAIS.get(iso3, {})
    if len(n) >= 5:
        parecido = difflib.get_close_matches(n, list(candidatos), n=1, cutoff=0.86)
        if parecido:
            return candidatos[parecido[0]], "nombre parecido"
    return None, None


def es_parte(metodo):
    return isinstance(metodo, str) and metodo.startswith("parte de")


def codigos_wikidata():
    """Tabla subdivision_iso -> código GADM y HASC (Wikidata), fija en crudos/."""
    destino = CRUDOS / "wikidata_codigos_gadm_hasc.csv"
    if not destino.exists():
        print("  consultando en Wikidata los códigos GADM y HASC ...")
        con_q = SUB.dropna(subset=["wikidata_id"])
        partes = []
        for i in range(0, len(con_q), 500):
            b = con_q.iloc[i:i + 500]
            valores = " ".join(f'(wd:{q} "{c}")' for q, c in zip(b.wikidata_id, b.subdivision_iso))
            r = requests.post("https://query.wikidata.org/sparql", headers=AGENTE_WIKIDATA, timeout=300,
                              data={"query": CONSULTA_CODIGOS.replace("{valores}", valores)})
            r.raise_for_status()
            partes.append(pd.read_csv(io.StringIO(r.text)))
        pd.concat(partes).to_csv(destino, index=False)
    return pd.read_csv(destino)


CRUCES = []  # se va llenando con cada fuente y se guarda al final


def registrar_cruce(fuente, tabla):
    """tabla: iso3, codigo_fuente, nombre_fuente, subdivision_iso, relacion, metodo."""
    CRUCES.append(tabla.assign(fuente=fuente)[["fuente", "iso3", "codigo_fuente", "nombre_fuente",
                                               "subdivision_iso", "relacion", "metodo"]])


def guardar(tabla, archivo, orden):
    """Agrega nombre e iso3 de la subdivisión, ordena y guarda en esta carpeta."""
    desconocidos = set(tabla.subdivision_iso) - set(NOMBRE_SUBDIVISION)
    if desconocidos:
        raise ValueError(f"{archivo}: códigos que no están en el maestro: {sorted(desconocidos)[:20]}")
    tabla = tabla.copy()
    if "subdivision" not in tabla:
        tabla.insert(1, "subdivision", tabla.subdivision_iso.map(NOMBRE_SUBDIVISION))
    if "iso3" not in tabla:
        tabla.insert(0, "iso3", tabla.subdivision_iso.map(PAIS_DE))
    tabla = tabla.sort_values(orden)
    tabla.to_csv(CARPETA / archivo, index=False)
    return tabla


def unico_por_subdivision(cruce):
    """Si dos unidades de la fuente caen en la misma subdivisión, vale la que se cruzó mejor
    (a mano > código > nombre > parecido); si empatan, la subdivisión queda sin cruzar."""
    rango = {"a mano": 0, "código GADM (Wikidata)": 1, "código HASC (Wikidata)": 1, "nombre": 2,
             "nombre parecido": 3, "nombre del componente": 4}
    c = cruce.copy()
    c["rango"] = c.metodo.map(rango)
    ok = c.dropna(subset=["subdivision_iso"])
    ok = ok[~ok.metodo.map(es_parte).astype(bool)]  # varias partes de una subdivisión no son una ambigüedad
    mejor = ok.groupby("subdivision_iso").rango.transform("min")
    ok = ok[ok.rango == mejor]
    repetidas = ok.subdivision_iso.duplicated(keep=False)
    c.loc[ok[repetidas].index, ["subdivision_iso", "relacion"]] = [None, "ambigua (varias unidades)"]
    perdedoras = c.subdivision_iso.notna() & ~c.metodo.map(es_parte).astype(bool) & ~c.index.isin(ok.index)
    c.loc[perdedoras, ["subdivision_iso", "relacion"]] = [None, "descartada (otra unidad cruzó mejor)"]
    partes = c.metodo.map(es_parte).astype(bool) & c.subdivision_iso.notna()
    c.loc[partes, "relacion"] = "la unidad es parte de " + c.loc[partes, "subdivision_iso"]
    return c.drop(columns="rango")


# ---------------------------------------------------------------------------
# 1. Índice de desarrollo humano subnacional (Global Data Lab)
# ---------------------------------------------------------------------------
# GDL arma el IDH de cada región con encuestas de hogares (DHS, MICS, censos) y lo ajusta a
# los totales nacionales del PNUD. Sus regiones son las de las encuestas: a veces una
# provincia, a veces un grupo ("Central (Kabul, Wardak, Kapisa, Logar...)"). Por eso:
#   - región = una subdivisión ISO          -> el dato va tal cual ("propia")
#   - región que agrupa varias subdivisiones -> cada una recibe el valor del grupo (se marca)
#   - varias regiones en una subdivisión    -> promedio ponderado por población
REGISTRO_GDL = 17467221
COLUMNAS_GDL = {
    "shdi": "idh", "healthindex": "indice_salud", "edindex": "indice_educacion", "incindex": "indice_ingreso",
    "lifexp": "esperanza_vida_anios", "lifexpf": "esperanza_vida_mujeres_anios",
    "lifexpm": "esperanza_vida_hombres_anios", "esch": "anios_esperados_escolaridad",
    "msch": "anios_promedio_escolaridad", "sgdi": "indice_desarrollo_genero",
    "shdif": "idh_mujeres", "shdim": "idh_hombres", "pop": "poblacion_miles",
}


def partes_region(region):
    """'Central (Kabul, Wardak and Logar)' -> ('Central', ['Kabul', 'Wardak', 'Logar'])."""
    m = re.match(r"^(.*?)\s*\((.*?)(\))?\s*$", str(region))
    if not m:
        return str(region), []
    componentes = [p.strip() for p in re.split(r",|;|\band\b|&|/|\+", m[2]) if p.strip()]
    if not m[3]:  # GDL corta los nombres en 50 letras: el último componente quedó cortado
        componentes = componentes[:-1]
    return m[1], componentes


def procesar_idh():
    rutas = zenodo(REGISTRO_GDL, {"gdl_shdi.csv": r"Subnational HDI Data.*\.csv$",
                                  "gdl_codigos.xlsx": r"GDL Codes.*\.xlsx$"})
    d = pd.read_csv(rutas["gdl_shdi.csv"], low_memory=False)
    d = d[d.level == "Subnat"].copy()
    # El ingreso viene en logaritmo (ln del INB per cápita en dólares PPA de 2017)
    d["inb_pc_usd_ppa_2017"] = d.lgnic.map(lambda x: round(math.exp(x)) if pd.notna(x) else None)
    d = d.rename(columns=COLUMNAS_GDL)
    valores = list(COLUMNAS_GDL.values()) + ["inb_pc_usd_ppa_2017"]

    # Cruce de cada región GDL con ISO
    regiones = d[["isocode3", "gdlcode", "region"]].drop_duplicates("gdlcode")
    filas = []
    for _, r in regiones.iterrows():
        principal, componentes = partes_region(r.region)
        if not componentes and "," in principal:  # Bangladés: " Barisal, Jhalokati, Pirojpur"
            lista = [p.strip() for p in principal.split(",") if p.strip()]
            if sum(cruzar(r.isocode3, c)[0] is not None for c in lista) >= 2:
                principal, componentes = "", lista
        # Con componentes entre paréntesis se cruza solo el nombre principal (sin parecidos)
        if componentes:
            codigo, metodo = cruzar(r.isocode3, principal) if principal else (None, None)
            if metodo == "nombre parecido":
                codigo, metodo = None, None
        else:
            codigo, metodo = cruzar(r.isocode3, principal)
        cruces = [cruzar(r.isocode3, c) for c in componentes]
        if not codigo and len(componentes) == 1 and cruces[0][0] and not es_parte(cruces[0][1]):
            codigo, metodo = cruces[0]  # "Zone 1 (N'Djamena)"
        directos = sorted({h for h, m in cruces if h and not es_parte(m)})
        padres = sorted({h for h, m in cruces if h and es_parte(m)})
        fila = {"codigo_fuente": r.gdlcode, "iso3": r.isocode3, "nombre_fuente": r.region, "hijos": [],
                "subdivision_iso": None, "metodo": metodo}
        if codigo and not es_parte(metodo) and len(directos) <= 1:
            fila.update(subdivision_iso=codigo, relacion="la región es la subdivisión")
        elif codigo and es_parte(metodo):
            fila.update(subdivision_iso=codigo, relacion=f"la región es parte de {codigo}")
        elif padres and len(set(directos) | set(padres)) == 1:  # "Kurigram, Lalmonirhat, Rangpur"
            fila.update(subdivision_iso=padres[0], metodo="parte de (componentes de segundo nivel ISO)",
                        relacion=f"la región es parte de {padres[0]}")
        elif directos and not padres:
            completo = len(directos) == len(componentes)
            fila.update(hijos=directos, metodo="nombre del componente",
                        relacion=("la región agrupa " if completo else "la región agrupa (al menos) ")
                        + ", ".join(directos))
        elif len(padres) == 1:
            fila.update(subdivision_iso=padres[0], metodo="parte de (componentes de segundo nivel ISO)",
                        relacion=f"la región es parte de {padres[0]}")
        elif padres or directos:
            fila.update(relacion="sin equivalente ISO (abarca partes de "
                        + ", ".join(sorted(set(directos) | set(padres))) + ")")
        else:
            fila.update(relacion="sin equivalente ISO")
        filas.append(fila)
    cruce = pd.DataFrame(filas)
    registrar_cruce("Global Data Lab (SHDI)", cruce.drop(columns="hijos"))

    # Tabla en las regiones originales (todas, con su código ISO si lo tiene)
    original = d.merge(cruce[["codigo_fuente", "subdivision_iso", "relacion"]],
                       left_on="gdlcode", right_on="codigo_fuente").drop(columns="codigo_fuente")
    original = original.rename(columns={"isocode3": "iso3", "gdlcode": "codigo_gdl", "region": "region_gdl",
                                        "year": "anio", "datasource": "fuente_dato"})
    original = original[["iso3", "codigo_gdl", "region_gdl", "subdivision_iso", "relacion", "anio",
                         "fuente_dato"] + valores]
    original.sort_values(["iso3", "codigo_gdl", "anio"]).to_csv(CARPETA / "idh_region_gdl_anual.csv", index=False)

    # Tabla por subdivisión ISO
    directas = original.dropna(subset=["subdivision_iso"])
    n_por_sub = directas.groupby("subdivision_iso").codigo_gdl.nunique()
    simples = directas[directas.subdivision_iso.map(n_por_sub) == 1].assign(unidad_fuente="propia")
    # Varias regiones GDL dentro de una misma subdivisión: promedio ponderado por población
    varias = directas[directas.subdivision_iso.map(n_por_sub) > 1]
    agregadas = []
    for (codigo, anio), g in varias.groupby(["subdivision_iso", "anio"]):
        peso = g.poblacion_miles
        fila = {"subdivision_iso": codigo, "anio": anio, "unidad_fuente":
                f"promedio de {len(g)} regiones GDL ponderado por población"}
        for v in valores:
            ok = g[v].notna() & peso.notna()
            if v == "poblacion_miles":
                fila[v] = g[v].sum(min_count=1)
            elif ok.any():
                fila[v] = round((g.loc[ok, v] * peso[ok]).sum() / peso[ok].sum(), 3)
        agregadas.append(fila)
    # Regiones que agrupan varias subdivisiones: cada una recibe el valor del grupo (menos la población)
    prestadas = []
    ya = set(directas.subdivision_iso)
    for _, c in cruce[cruce.hijos.str.len() > 0].iterrows():
        g = original[original.codigo_gdl == c.codigo_fuente]
        for hijo in c.hijos:
            if hijo in ya:
                continue
            prestadas.append(g.assign(subdivision_iso=hijo, poblacion_miles=None,
                                      unidad_fuente=f"valor de la región GDL que la agrupa: {c.nombre_fuente}"))
    # Si una subdivisión quedó en dos grupos, vale el primero
    tabla = pd.concat([simples, pd.DataFrame(agregadas)] + prestadas, ignore_index=True)
    tabla = tabla.drop_duplicates(["subdivision_iso", "anio"], keep="first")
    tabla["anio"] = tabla.anio.astype(int)
    tabla = tabla[["subdivision_iso", "anio", "unidad_fuente"] + valores].assign(
        fuente="Global Data Lab, Subnational HDI")
    tabla = guardar(tabla, "idh_subdivision_anual.csv", ["iso3", "subdivision_iso", "anio"])
    print(f"  IDH: {tabla.subdivision_iso.nunique():,} subdivisiones de {tabla.iso3.nunique()} países, "
          f"{tabla.anio.min()}-{tabla.anio.max()} ({(tabla.unidad_fuente == 'propia').mean():.0%} con región propia)")
    return tabla


# ---------------------------------------------------------------------------
# 2. PIB regional: DOSE (informado, moneda local y dólares, por sector) y Kummu (PPA 2021)
# ---------------------------------------------------------------------------
REGISTRO_DOSE = 24525752
REGISTRO_KUMMU = 18429133


def procesar_economia():
    rutas = zenodo(REGISTRO_DOSE, {"dose.csv": r"^DOSE_V[\d.]+\.csv$"})
    dose = pd.read_csv(rutas["dose.csv"], encoding="utf-8-sig", low_memory=False)
    gadm_a_iso = dict(codigos_wikidata().dropna(subset=["gadm"])[["gadm", "iso"]].values)
    unidades = dose[["GID_0", "GID_1", "region"]].drop_duplicates("GID_1")
    filas = []
    for _, u in unidades.iterrows():
        codigo, metodo = cruzar(u.GID_0, u.region, u.GID_1, gadm_a_iso)
        filas.append({"iso3": u.GID_0, "codigo_fuente": u.GID_1, "nombre_fuente": u.region,
                      "subdivision_iso": codigo, "metodo": metodo,
                      "relacion": "la unidad es la subdivisión" if codigo else "sin equivalente ISO"})
    cruce = pd.DataFrame(filas)
    final = unico_por_subdivision(cruce)
    # Dos códigos GADM con el mismo nombre (Tanzania, Vietnam) son la misma subdivisión antes y
    # después de un cambio de límites: si sus años no se superponen, valen las dos
    anios = dose.groupby("GID_1").year.apply(set)
    for codigo, g in cruce[final.relacion.str.startswith("ambigua")].groupby("subdivision_iso"):
        conjuntos = [anios[c] for c in g.codigo_fuente]
        if sum(len(a) for a in conjuntos) == len(set().union(*conjuntos)):
            final.loc[g.index, ["subdivision_iso", "relacion"]] = [codigo, "la unidad es la subdivisión (otro período)"]
    cruce = final
    registrar_cruce("DOSE", cruce)
    d = dose.merge(cruce[["codigo_fuente", "subdivision_iso", "metodo"]], left_on="GID_1", right_on="codigo_fuente")
    d = d.dropna(subset=["subdivision_iso"])
    # Unidades que son parte de una subdivisión ISO (provincias de Indonesia, condados de
    # Irlanda...): se suman PIB y población; los per cápita se recalculan ponderando por
    # población. Solo los años en que están todas las partes que la fuente tiene de esa subdivisión.
    partes = d[d.metodo.map(es_parte).astype(bool)].copy()
    d = d[~d.metodo.map(es_parte).astype(bool)].assign(unidad_fuente="propia")
    if len(partes):
        n_partes = partes.groupby("subdivision_iso").GID_1.nunique()
        pc = ["grp_pc_lcu", "ag_grp_pc_lcu", "man_grp_pc_lcu", "serv_grp_pc_lcu", "grp_pc_usd", "grp_pc_usd_2015",
              "T_a", "P_a"]
        for c in pc:
            partes[c + "_x_pop"] = partes[c] * partes["pop"]
        suma = partes.groupby(["subdivision_iso", "year"]).agg(
            n=("GID_1", "nunique"), grp_lcu=("grp_lcu", lambda v: v.sum(min_count=1)),
            pop=("pop", lambda v: v.sum(min_count=1)),
            **{c + "_x_pop": (c + "_x_pop", lambda v: v.sum(min_count=1)) for c in pc}).reset_index()
        suma = suma[suma.n == suma.subdivision_iso.map(n_partes)]
        for c in pc:
            suma[c] = suma[c + "_x_pop"] / suma["pop"]
        suma["unidad_fuente"] = "suma de " + suma.n.astype(str) + " unidades DOSE"
        suma = suma[~suma.subdivision_iso.isin(d.subdivision_iso)]  # si la subdivisión tiene unidad propia, vale esa
        d = pd.concat([d, suma[["subdivision_iso", "year", "grp_lcu", "pop", "unidad_fuente"] + pc]],
                      ignore_index=True)
    # Parte de cada sector = PIB per cápita del sector / PIB per cápita total (en moneda local)
    eco = pd.DataFrame({
        "subdivision_iso": d.subdivision_iso, "anio": d.year, "unidad_fuente_dose": d.unidad_fuente,
        "pib_regional_millones_moneda_local": (d.grp_lcu / 1e6).round(2),
        "poblacion_dose": d["pop"],
        "pib_pc_moneda_local": d.grp_pc_lcu.round(0),
        "pib_pc_usd_corriente": d.grp_pc_usd.round(0),
        "pib_pc_usd_2015": d.grp_pc_usd_2015.round(0),
        "pct_pib_agro": (100 * d.ag_grp_pc_lcu / d.grp_pc_lcu).round(2),
        "pct_pib_industria": (100 * d.man_grp_pc_lcu / d.grp_pc_lcu).round(2),
        "pct_pib_servicios": (100 * d.serv_grp_pc_lcu / d.grp_pc_lcu).round(2),
    })
    clima_dose = pd.DataFrame({"subdivision_iso": d.subdivision_iso, "anio": d.year,
                               "temperatura_media_c": d.T_a.round(2), "precipitacion_mm": d.P_a.round(0)})

    rutas = zenodo(REGISTRO_KUMMU, {"kummu_adm1_pib_pc.csv": r"^tabulated_adm1_gdp_perCapita\.csv$",
                                    "kummu_adm1_metadatos.csv": r"^adm1_metaData\.csv$"})
    # El archivo viene en latin-1 (Alt�tting); los países sin datos subnacionales tienen una sola fila
    k = pd.read_csv(rutas["kummu_adm1_pib_pc.csv"], encoding="latin-1")
    k = k[k.groupby("iso3").iso3.transform("size") > 1]
    filas = []
    for _, u in k.iterrows():
        codigo, metodo = cruzar(u.iso3, u.Subnat)
        filas.append({"iso3": u.iso3, "codigo_fuente": str(int(u.GID_nmbr)), "nombre_fuente": u.Subnat,
                      "subdivision_iso": codigo, "metodo": metodo,
                      "relacion": "la unidad es la subdivisión" if codigo
                      else "sin equivalente ISO (unidad más chica o distinta)"})
    cruce = unico_por_subdivision(pd.DataFrame(filas))
    # Si casi ninguna unidad del país cruzó, la fuente usa otro nivel (condados, áreas
    # metropolitanas): las pocas que cruzan por nombre son casualidades y se descartan
    tasa = cruce.groupby("iso3").subdivision_iso.apply(lambda s: s.notna().mean())
    otro_nivel = cruce.iso3.map(tasa) < 0.5
    cruce.loc[otro_nivel & cruce.subdivision_iso.notna(), "relacion"] = "descartada (el país usa otro nivel)"
    cruce.loc[otro_nivel, "subdivision_iso"] = None
    # Sin población no se pueden sumar las partes de una subdivisión: quedan fuera
    partes = cruce.metodo.map(es_parte).astype(bool) & cruce.subdivision_iso.notna()
    cruce.loc[partes, "relacion"] = cruce.loc[partes, "relacion"] + " (no se usa: sin población para sumar)"
    cruce.loc[partes, "subdivision_iso"] = None
    registrar_cruce("Kummu et al. (PIB pc PPA)", cruce)
    k["codigo_fuente"] = k.GID_nmbr.astype(int).astype(str)
    k = k.merge(cruce[["codigo_fuente", "subdivision_iso"]], on="codigo_fuente").dropna(subset=["subdivision_iso"])
    anios = [c for c in k.columns if c.isdigit()]
    kummu = k.melt(id_vars="subdivision_iso", value_vars=anios, var_name="anio", value_name="pib_pc_usd_ppa_2021")
    kummu["anio"] = kummu.anio.astype(int)

    tabla = eco.merge(kummu.dropna(), on=["subdivision_iso", "anio"], how="outer")
    tabla = tabla.dropna(how="all", subset=[c for c in tabla.columns if c not in ("subdivision_iso", "anio")])
    tabla = guardar(tabla, "economia_subdivision_anual.csv", ["iso3", "subdivision_iso", "anio"])
    print(f"  Economía: {tabla.subdivision_iso.nunique():,} subdivisiones de {tabla.iso3.nunique()} países "
          f"(DOSE {eco.subdivision_iso.nunique()}, Kummu {kummu.subdivision_iso.nunique()}), "
          f"{tabla.anio.min()}-{tabla.anio.max()}")
    return clima_dose


# ---------------------------------------------------------------------------
# 3. OCDE, estadísticas regionales de los 54 países que cubre
# ---------------------------------------------------------------------------
# La OCDE tiene dos niveles: TL2 (grandes regiones) y TL3 (más chicas). Según el país, el
# primer nivel ISO coincide con uno u otro (Japón: prefecturas = TL3; Alemania: Länder = TL2).
# Se elige, país por país, el nivel cuyas regiones cruzan con más subdivisiones ISO.
def regiones_ocde():
    archivo = descargar(URL_OCDE.format(flujo="DSD_REG_DEMO@DF_POP_BROAD", clave="A.TL2+TL3.._Z.POP._T._T.PS",
                                        desde=2015), "ocde_regiones_tl2_tl3.csv.gz")
    r = pd.read_csv(archivo, low_memory=False)
    r = r[["COUNTRY", "TERRITORIAL_LEVEL", "REF_AREA", "Reference area"]].drop_duplicates("REF_AREA")
    r = r[~r.REF_AREA.str.endswith("ZZ")]  # "no regionalizado"
    r[["subdivision_iso", "metodo"]] = [cruzar(p, n) for p, n in zip(r.COUNTRY, r["Reference area"])]
    elegido = {}
    for pais, g in r.groupby("COUNTRY"):
        directas = g.dropna(subset=["subdivision_iso"])
        directas = directas[~directas.metodo.map(es_parte).astype(bool)]
        cruzan = directas.groupby("TERRITORIAL_LEVEL").subdivision_iso.nunique()
        elegido[pais] = cruzan.idxmax() if len(cruzan) else "TL2"
        if len(cruzan) > 1 and cruzan.get("TL2", 0) == cruzan.get("TL3", 0):
            elegido[pais] = "TL2"
    r = r[r.TERRITORIAL_LEVEL == r.COUNTRY.map(elegido)].copy()
    r = r.rename(columns={"COUNTRY": "iso3", "REF_AREA": "codigo_fuente", "Reference area": "nombre_fuente"})
    r["relacion"] = r.subdivision_iso.notna().map({True: "la región es la subdivisión", False: "sin equivalente ISO"})
    cruce = unico_por_subdivision(r)
    # Las regiones que son parte de una subdivisión no se suman (muchas series son tasas)
    partes = cruce.metodo.map(es_parte).astype(bool) & cruce.subdivision_iso.notna()
    cruce.loc[partes, "relacion"] = cruce.loc[partes, "relacion"] + " (no se usa: no se suman tasas)"
    cruce.loc[partes, "subdivision_iso"] = None
    cruce["metodo"] = cruce.metodo.where(cruce.metodo.isna(), cruce.TERRITORIAL_LEVEL + ", " + cruce.metodo.astype(str))
    registrar_cruce("OCDE (estadísticas regionales)", cruce)
    return cruce.dropna(subset=["subdivision_iso"])


# Solo las medidas que van a la tabla (en latam_subnacional se bajan todas: acá serían millones de filas)
MEDIDAS_OCDE = {"economia": "GDP+GVA", "demografia": "POP+LAND_AREA+LFEXP+MORT_INFANT+FERT_RATIO",
                "trabajo": "UNE_RATE+LF_RATE", "sociedad": "HOMIC+VEH_STOCK_TOTAL+VOTERS_RATE",
                "salud": "DOC+HB", "educacion": "NEAC_SHARE_EA", "clima": "AIR_TEMP2M"}


def procesar_ocde():
    regiones = regiones_ocde()
    codigos = sorted(regiones.codigo_fuente)
    partes = []
    for tema, (flujo, dimensiones) in FLUJOS_OCDE.items():
        trozos = []
        for i in range(0, len(codigos), 250):  # la URL no puede ser muy larga
            # Dimensiones: frecuencia.nivel.región.tipología.medida.(el resto, todas)
            clave = ("A.TL2+TL3." + "+".join(codigos[i:i + 250]) + ".." + MEDIDAS_OCDE[tema]
                     + "." * (dimensiones - 5))
            archivo = descargar(URL_OCDE.format(flujo=flujo, clave=clave, desde=1990), f"ocde_{tema}_{i // 250}.csv.gz")
            texto = gzip.decompress(archivo.read_bytes()) if archivo.suffix == ".gz" else archivo.read_bytes()
            if texto.strip():  # sin datos para ese grupo de regiones la OCDE responde vacío
                trozos.append(pd.read_csv(io.BytesIO(texto), low_memory=False))
            time.sleep(3)
        d = pd.concat(trozos, ignore_index=True)
        etiquetas = {c: d.columns[i + 1] for i, c in enumerate(d.columns[:-1])
                     if c.isupper() and not d.columns[i + 1].isupper()}
        desagregar = [c for c in ("ACTIVITY", "AGE", "SEX", "EDUCATION_LEV", "PRICES") if c in d]
        # Desagregación como texto (vacío si es el total), igual que en latam_subnacional
        texto = pd.Series("", index=d.index)
        for c in desagregar:
            parte = d[etiquetas[c]].astype(str).where(~d[c].isin(["_T", "_Z", "T", "Y_GE0", "_X"]), "")
            texto = texto.str.cat(parte, sep="; ")
        d["desagregacion"] = texto.str.replace(r"^(; )+|(; )+$", "", regex=True).str.replace(r"(; )+", "; ", regex=True)
        partes.append(pd.DataFrame({
            "codigo_fuente": d.REF_AREA, "anio": d.TIME_PERIOD, "tema": tema, "medida": d.Measure,
            "desagregacion": d.desagregacion, "unidad": d["Unit of measure"],
            "multiplicador": 10 ** d.UNIT_MULT.fillna(0).astype(int) if "UNIT_MULT" in d else 1,
            "valor": d.OBS_VALUE}))
        print(f"  OCDE {tema}: {len(d):,} datos")
    largo = pd.concat(partes, ignore_index=True).dropna(subset=["valor"])
    largo = largo.merge(regiones[["codigo_fuente", "subdivision_iso"]], on="codigo_fuente")
    largo["desagregacion"] = largo.desagregacion.fillna("")
    columnas = []
    for columna, tema, medida, unidad, desagregacion in INDICADORES_OCDE:
        sel = largo[(largo.tema == tema) & (largo.medida == medida) & (largo.unidad == unidad)
                    & (largo.desagregacion == desagregacion)]
        valor = sel.valor * (sel.multiplicador / 1e6 if "millones" in columna else 1)
        columnas.append(sel.assign(valor=valor).drop_duplicates(["subdivision_iso", "anio"])
                        .set_index(["subdivision_iso", "anio"]).valor.rename(columna))
    vab = largo[(largo.medida == "Value added, gross") & (largo.unidad == "National currency")
                & largo.desagregacion.str.endswith("Current prices")]
    vab = vab.assign(sector=vab.desagregacion.str.removesuffix("Current prices").str.rstrip("; "))
    total = vab[vab.sector == ""].drop_duplicates(["subdivision_iso", "anio"]).set_index(["subdivision_iso", "anio"]).valor
    for sector, corto in SECTORES_OCDE.items():
        parte = vab[vab.sector == sector].drop_duplicates(["subdivision_iso", "anio"]).set_index(["subdivision_iso", "anio"]).valor
        columnas.append((100 * parte / total).round(2).rename(f"pct_vab_{corto}"))
    tabla = pd.concat(columnas, axis=1).reset_index().dropna(how="all", subset=[c.name for c in columnas])
    tabla = guardar(tabla, "ocde_subdivision_anual.csv", ["iso3", "subdivision_iso", "anio"])
    print(f"  OCDE: {tabla.subdivision_iso.nunique():,} subdivisiones de {tabla.iso3.nunique()} países, "
          f"{tabla.anio.min()}-{tabla.anio.max()}")
    return tabla


# ---------------------------------------------------------------------------
# 4. Temperatura media anual (Banco Mundial CCKP; si no, OCDE; si no, DOSE)
# ---------------------------------------------------------------------------
# Igual que en latam_subnacional: el portal identifica cada subdivisión con "ISO3." + código
# GAUL del país + código GAUL de la subdivisión. Los de la subdivisión salen de la base
# "Subnational Population" del Banco Mundial (102 países); los del país no se publican y se
# averiguaron probando (crudos/cckp_codigo_gaul_pais.json, 74 países: buscar_codigos_gaul()).
URL_CCKP = ("https://cckpapi.worldbank.org/cckp/v1/era5-x0.25_timeseries_tas_timeseries_annual_"
            "1950-2024_mean_historical_era5_x0.25_mean/{codigos}?_format=json")
URL_BM_SUBNACIONAL = "https://api.worldbank.org/v2/sources/50/country?format=json&per_page=5000"


def unidades_bm():
    archivo = descargar(URL_BM_SUBNACIONAL, "bm_subnational_population_unidades.json", fija=True)
    unidades = json.loads(archivo.read_text(encoding="utf-8-sig"))["source"][0]["concept"][0]["variable"]
    filas = []
    for u in unidades:
        m = re.match(r"^([A-Z]{3})_.*?_([A-Z]{2}\.[A-Z0-9]{2})?_?(\d+)(?:_[A-Z]{3}\d+)?$", u["id"])
        if m:
            filas.append({"iso3": m[1], "hasc": m[2], "gaul": int(m[3]), "codigo_bm": u["id"],
                          "nombre_fuente": u["value"].split(", ", 1)[1].removeprefix("RB, ")})
    return pd.DataFrame(filas)


def buscar_codigos_gaul():
    """Prueba códigos de país 1-319 hasta que el portal devuelve datos (solo hace falta una vez)."""
    u = unidades_bm()
    hallados = {}
    for iso3, g in u.groupby("iso3"):
        gaul = int(g.gaul.median())
        for desde in range(0, 320, 40):
            prueba = [f"{iso3}.{a}{gaul}" for a in range(max(desde, 1), desde + 40)]
            datos = requests.get(URL_CCKP.format(codigos=",".join(prueba)), timeout=120).json()["data"] or {}
            if datos:
                hallados[iso3] = int(next(iter(datos)).split(".")[1][:-len(str(gaul))])
                break
    (CRUDOS / "cckp_codigo_gaul_pais.json").write_text(json.dumps(hallados, indent=0, sort_keys=True))


def procesar_temperatura(clima_dose, ocde):
    codigos_pais = CRUDOS / "cckp_codigo_gaul_pais.json"
    if not codigos_pais.exists():
        buscar_codigos_gaul()
    gaul_pais = json.loads(codigos_pais.read_text())
    u = unidades_bm()
    u = u[u.iso3.isin(gaul_pais)].copy()
    hasc_a_iso = dict(codigos_wikidata().dropna(subset=["hasc"])[["hasc", "iso"]].values)
    cruce = []
    for _, x in u.iterrows():
        # Primero el nombre exacto: algunos códigos HASC del Banco Mundial están corridos
        # (Paraíba viene con el de Paraná)
        codigo, metodo = cruzar(x.iso3, x.nombre_fuente)
        if metodo not in ("a mano", "nombre") and x.hasc in hasc_a_iso and PAIS_DE.get(hasc_a_iso[x.hasc]) == x.iso3:
            codigo, metodo = hasc_a_iso[x.hasc], "código HASC (Wikidata)"
        cruce.append({"iso3": x.iso3, "codigo_fuente": f"{x.iso3}.{gaul_pais[x.iso3]}{x.gaul}",
                      "nombre_fuente": x.nombre_fuente, "subdivision_iso": codigo, "metodo": metodo,
                      "relacion": "la unidad es la subdivisión" if codigo else "sin equivalente ISO"})
    cruce = unico_por_subdivision(pd.DataFrame(cruce))
    # Las partes no se promedian acá (haría falta la superficie de cada una); la República
    # Dominicana, único caso grande, ya está promediada por superficie en latam_subnacional/
    partes = cruce.metodo.map(es_parte).astype(bool) & cruce.subdivision_iso.notna()
    cruce.loc[partes, "relacion"] = cruce.loc[partes, "relacion"] + " (no se usa)"
    cruce.loc[partes, "subdivision_iso"] = None
    registrar_cruce("Banco Mundial CCKP (temperatura)", cruce)
    destino = CRUDOS / "cckp_temperatura_mundo.json"
    datos = json.loads(destino.read_text()) if destino.exists() and not REFRESCAR else {}
    lista = [c for c in cruce.dropna(subset=["subdivision_iso"]).codigo_fuente if c not in datos]
    if destino.exists() and not lista:
        print(f"  ya existe {destino.name}, no se descarga")
    try:
        for i in range(0, len(lista), 40):  # de a 40 códigos por consulta (solo los que faltan)
            r = requests.get(URL_CCKP.format(codigos=",".join(lista[i:i + 40])), timeout=300)
            r.raise_for_status()
            datos.update(r.json()["data"] or {})
        if lista:
            destino.write_text(json.dumps(datos))
    except requests.RequestException as error:
        if not destino.exists():
            raise
        print(f"  AVISO_FUENTE CCKP: falló la descarga ({error}); se usa la copia anterior")
        datos = json.loads(destino.read_text())
    cckp = pd.DataFrame([{"codigo_fuente": c, "anio": int(f[:4]), "temperatura_media_c": round(t, 2)}
                         for c, s in datos.items() for f, t in s.items() if t is not None])
    cckp = cckp.merge(cruce[["codigo_fuente", "subdivision_iso"]], on="codigo_fuente").dropna(subset=["subdivision_iso"])
    cckp = cckp[["subdivision_iso", "anio", "temperatura_media_c"]].assign(fuente="Banco Mundial CCKP (ERA5)")
    tienen = set(cckp.subdivision_iso)
    o = ocde[["subdivision_iso", "anio", "temperatura_media_c_ocde"]].dropna()
    o = o[~o.subdivision_iso.isin(tienen)].rename(columns={"temperatura_media_c_ocde": "temperatura_media_c"})
    o = o.assign(temperatura_media_c=o.temperatura_media_c.round(2), fuente="OCDE (ERA5)")
    tienen |= set(o.subdivision_iso)
    ds = clima_dose[~clima_dose.subdivision_iso.isin(tienen)].dropna(subset=["temperatura_media_c"])
    temp = pd.concat([cckp, o, ds[["subdivision_iso", "anio", "temperatura_media_c"]].assign(fuente="DOSE (ERA5)")],
                     ignore_index=True)
    # La lluvia solo la trae DOSE: se suma para todas las subdivisiones que la tienen
    temp = temp.merge(clima_dose[["subdivision_iso", "anio", "precipitacion_mm"]].dropna(),
                      on=["subdivision_iso", "anio"], how="outer")
    temp["fuente"] = temp.fuente.fillna("DOSE (ERA5), solo lluvia")
    temp = guardar(temp, "temperatura_subdivision_anual.csv", ["iso3", "subdivision_iso", "anio"])
    print(f"  Temperatura: {temp.dropna(subset=['temperatura_media_c']).subdivision_iso.nunique():,} subdivisiones de "
          f"{temp.iso3.nunique()} países ({temp.groupby('fuente').subdivision_iso.nunique().to_dict()})")


# ---------------------------------------------------------------------------
# 5. Wikidata: población por año, superficie, capital y gobernantes
# ---------------------------------------------------------------------------
CONSULTA_POBLACION = """SELECT ?iso ?poblacion ?fecha WHERE { VALUES (?sub ?iso) { {valores} }
?sub p:P1082 ?st . ?st ps:P1082 ?poblacion . OPTIONAL { ?st pq:P585 ?fecha } }"""
CONSULTA_FIJOS = """SELECT ?iso ?superficie ?unidad ?capitalLabel ?capital WHERE { VALUES (?sub ?iso) { {valores} }
OPTIONAL { ?sub p:P2046/psv:P2046 [ wikibase:quantityAmount ?superficie ; wikibase:quantityUnit ?unidad ] }
OPTIONAL { ?sub wdt:P36 ?capital }
SERVICE wikibase:label { bd:serviceParam wikibase:language "es,en". } }"""


def _sparql(consulta, lote):
    """Corre la consulta para un lote de subdivisiones. Si Wikidata corta por tiempo (pasa con
    países de muchas subdivisiones), parte el lote en dos y prueba otra vez."""
    valores = " ".join(f'(wd:{q} "{c}")' for q, c in zip(lote.wikidata_id, lote.subdivision_iso))
    for intento in range(3):
        try:
            r = requests.post("https://query.wikidata.org/sparql", headers=AGENTE_WIKIDATA, timeout=300,
                              data={"query": consulta.replace("{valores}", valores)})
        except requests.RequestException:
            time.sleep(20)
            continue
        if r.status_code == 429:  # demasiadas consultas: esperar
            time.sleep(int(r.headers.get("Retry-After", 60)))
            continue
        cortada = r.status_code >= 500 or "java.lang." in r.text[-20000:]
        if not cortada:
            r.raise_for_status()
            return [pd.read_csv(io.StringIO(r.text), keep_default_na=False, na_values=[""])]
        if len(lote) > 1:
            mitad = len(lote) // 2
            return _sparql(consulta, lote.iloc[:mitad]) + _sparql(consulta, lote.iloc[mitad:])
        time.sleep(10)
    print(f"  AVISO_FUENTE Wikidata: sin respuesta para {', '.join(lote.subdivision_iso)}")
    return []


def consultar_wikidata(consulta, archivo, tamanio=300, por_pais=False):
    """Corre la consulta para todas las subdivisiones, de a 'tamanio' (o por país) y guarda el CSV."""
    destino = CRUDOS / archivo
    if destino.exists() and not REFRESCAR:
        print(f"  ya existe {archivo}, no se descarga")
        return pd.read_csv(destino, keep_default_na=False, na_values=[""])
    print(f"  consultando Wikidata -> {archivo} ...")
    con_q = SUB.dropna(subset=["wikidata_id"])
    lotes = ([g for _, g in con_q.groupby("iso3")] if por_pais
             else [con_q.iloc[i:i + tamanio] for i in range(0, len(con_q), tamanio)])
    partes, sin_respuesta = [], 0
    # Wikidata acepta hasta 5 consultas a la vez por usuario: se usan 4
    with ThreadPoolExecutor(max_workers=4) as grupo:
        for i, resultado in enumerate(grupo.map(lambda lote: _sparql(consulta, lote), lotes)):
            sin_respuesta += not resultado
            partes += resultado
            if (i + 1) % 25 == 0:
                print(f"    {i + 1} de {len(lotes)} consultas", flush=True)
    if not partes or (sin_respuesta > len(lotes) / 5 and destino.exists()):
        if not destino.exists():
            raise requests.RequestException(f"Wikidata no respondió para {archivo}")
        print(f"  AVISO_FUENTE {archivo}: {sin_respuesta} consultas sin respuesta; se usa la copia anterior")
        return pd.read_csv(destino, keep_default_na=False, na_values=[""])
    tabla = pd.concat(partes, ignore_index=True)
    tabla.to_csv(destino, index=False)
    return tabla


def procesar_wikidata():
    p = consultar_wikidata(CONSULTA_POBLACION, "wikidata_poblacion_subdivisiones.csv")
    p = p.dropna(subset=["fecha"])
    p["anio"] = pd.to_numeric(p.fecha.str[:4], errors="coerce")
    p = p.dropna(subset=["anio"])
    p = p[(p.anio >= 1900) & (p.anio <= pd.Timestamp.today().year)]
    p["poblacion"] = pd.to_numeric(p.poblacion, errors="coerce")
    p = p[p.iso.isin(NOMBRE_SUBDIVISION) & (p.poblacion > 0)]
    # Si hay dos cifras para el mismo año (censo y estimación), la mediana
    p = p.groupby(["iso", "anio"], as_index=False).poblacion.median().rename(columns={"iso": "subdivision_iso"})
    p = p.assign(anio=p.anio.astype(int), poblacion_wikidata=p.poblacion.round().astype("Int64")).drop(columns="poblacion")
    p = guardar(p, "poblacion_wikidata_subdivision_anual.csv", ["iso3", "subdivision_iso", "anio"])
    print(f"  Población Wikidata: {p.subdivision_iso.nunique():,} subdivisiones, {len(p):,} datos")

    f = consultar_wikidata(CONSULTA_FIJOS, "wikidata_superficie_capital.csv")
    f = f[f.iso.isin(NOMBRE_SUBDIVISION)].copy()
    km2 = f.unidad.astype(str).str.endswith("Q712226")  # kilómetro cuadrado
    ha = f.unidad.astype(str).str.endswith("Q35852")    # hectárea
    m2 = f.unidad.astype(str).str.endswith("Q25343")    # metro cuadrado
    mi2 = f.unidad.astype(str).str.endswith("Q232291")  # milla cuadrada
    f["superficie_km2"] = (pd.to_numeric(f.superficie, errors="coerce")
                           * km2.map({True: 1}).fillna(ha.map({True: 0.01})).fillna(m2.map({True: 1e-6}))
                           .fillna(mi2.map({True: 2.58999})))
    sup = f.dropna(subset=["superficie_km2"]).groupby("iso").superficie_km2.max().round(1)
    cap = (f.dropna(subset=["capitalLabel"]).groupby("iso")
           .agg(capital=("capitalLabel", lambda s: " / ".join(sorted(set(s)))),
                capital_wikidata=("capital", lambda s: " ".join(sorted({x.rsplit("/", 1)[-1] for x in s})))))
    fijos = pd.concat([sup, cap], axis=1).reset_index().rename(columns={"iso": "subdivision_iso"})
    fijos = fijos.merge(SUB[["subdivision_iso", "tipo_es", "latitud", "longitud", "wikidata_id"]], on="subdivision_iso")
    fijos = guardar(fijos, "datos_fijos_subdivision.csv", ["iso3", "subdivision_iso"])
    print(f"  Superficie y capital: {fijos.superficie_km2.notna().sum():,} con superficie, "
          f"{fijos.capital.notna().sum():,} con capital")


def procesar_gobernantes():
    """Igual que latam_subnacional (mismas tres vías de Wikidata y mismos filtros), para el mundo."""
    partes = []
    for nombre_via, via in VIAS_CARGO.items():
        consulta = CONSULTA_GOBERNANTES.replace("{via}", via).replace("{nombre_via}", nombre_via)
        partes.append(consultar_wikidata(consulta, f"wikidata_gobernantes_{nombre_via.replace(' ', '_')}.csv",
                                         por_pais=True))
    crudo = pd.concat(partes, ignore_index=True)
    g = crudo[~crudo.cargoLabel.str.contains(CARGOS_DESCARTADOS, case=False, na=False)].copy()
    compartidos = g[g.via == "cargo de la subdivision"].groupby("cargo").iso.nunique()
    g = g[~((g.via == "cargo de la subdivision") & g.cargo.isin(compartidos[compartidos > 1].index))]
    g = g[g.iso.isin(NOMBRE_SUBDIVISION)]
    # Fechas antiguas (gobernadores de provincias romanas, año -243) no entran en el tipo fecha
    moderna = r"^(1[89]|20)\d\d-"
    g = g[g.inicio.astype(str).str.match(moderna)].copy()
    g["fin"] = g.fin.where(g.fin.astype(str).str.match(moderna))
    g["inicio"] = pd.to_datetime(g.inicio, errors="coerce", utc=True).dt.date
    g["fin"] = pd.to_datetime(g.fin, errors="coerce", utc=True).dt.date
    g = g.dropna(subset=["inicio"])
    g["persona_wikidata"] = g.persona.str.rsplit("/", n=1).str[-1]
    g = (g.groupby(["iso", "persona_wikidata", "personaLabel", "cargoLabel", "inicio"], as_index=False)
         .agg(fin=("fin", "max")))
    g = g.rename(columns={"iso": "subdivision_iso", "personaLabel": "persona", "cargoLabel": "cargo"})
    g = g[g.inicio >= pd.Timestamp("1900-01-01").date()]
    g = guardar(g, "gobernantes_subdivision.csv", ["iso3", "subdivision_iso", "inicio"])
    filas = []
    for anio in range(1980, pd.Timestamp.today().year + 1):
        corte = pd.Timestamp(anio, 7, 1).date()
        vigentes = g[(g.inicio <= corte) & (g.fin.isna() | (g.fin >= corte))]
        vigentes = vigentes[vigentes.fin.notna() | (vigentes.inicio >= pd.Timestamp(anio - 8, 7, 1).date())]
        for codigo, v in vigentes.sort_values("inicio").groupby("subdivision_iso"):
            u = v.iloc[-1]
            filas.append({"subdivision_iso": codigo, "anio": anio, "gobernante": u.persona,
                          "persona_wikidata": u.persona_wikidata, "cargo": u.cargo})
    anual = guardar(pd.DataFrame(filas), "gobierno_subdivision_anual.csv", ["iso3", "subdivision_iso", "anio"])
    print(f"  Gobernantes: {len(g):,} mandatos en {g.subdivision_iso.nunique():,} subdivisiones de "
          f"{g.iso3.nunique()} países; {anual.subdivision_iso.nunique():,} con dato por año")


# ---------------------------------------------------------------------------
# 6. Cruce y cobertura
# ---------------------------------------------------------------------------
TABLAS_COBERTURA = {
    "idh": "idh_subdivision_anual.csv", "economia": "economia_subdivision_anual.csv",
    "ocde": "ocde_subdivision_anual.csv", "temperatura": "temperatura_subdivision_anual.csv",
    "poblacion_wikidata": "poblacion_wikidata_subdivision_anual.csv",
    "gobierno": "gobierno_subdivision_anual.csv", "superficie_capital": "datos_fijos_subdivision.csv",
}


def guardar_cruce_y_cobertura():
    cruce = pd.concat(CRUCES, ignore_index=True)
    cruce.sort_values(["fuente", "iso3", "nombre_fuente"]).to_csv(CARPETA / "cruce_unidades_fuente.csv", index=False)
    cob = SUB.groupby("iso3").size().rename("subdivisiones_iso").to_frame()
    for nombre, archivo in TABLAS_COBERTURA.items():
        if (CARPETA / archivo).exists():
            t = pd.read_csv(CARPETA / archivo, usecols=["iso3", "subdivision_iso"], keep_default_na=False, na_values=[""])
            cob[nombre] = t.groupby("iso3").subdivision_iso.nunique()
    cob = cob.fillna(0).astype(int).reset_index()
    cob.to_csv(CARPETA / "cobertura_por_pais.csv", index=False)
    con_algo = (cob.drop(columns=["iso3", "subdivisiones_iso", "superficie_capital", "poblacion_wikidata"],
                         errors="ignore").max(axis=1) > 0).sum()
    print(f"  Cruce: {len(cruce):,} unidades de {cruce.fuente.nunique()} fuentes "
          f"({cruce.subdivision_iso.notna().mean():.0%} con código ISO propio). "
          f"Países con alguna serie por subdivisión: {con_algo}")


if __name__ == "__main__":
    CRUDOS.mkdir(exist_ok=True)
    print("1. IDH subnacional (Global Data Lab)")
    procesar_idh()
    print("2. PIB regional (DOSE y Kummu et al.)")
    clima_dose = procesar_economia()
    print("3. OCDE, estadísticas regionales (54 países)")
    ocde = procesar_ocde()
    print("4. Temperatura (CCKP, OCDE, DOSE)")
    procesar_temperatura(clima_dose, ocde)
    print("5. Wikidata: población, superficie y capital")
    procesar_wikidata()
    print("6. Wikidata: gobernantes")
    procesar_gobernantes()
    print("7. Cruce de unidades y cobertura por país")
    guardar_cruce_y_cobertura()
