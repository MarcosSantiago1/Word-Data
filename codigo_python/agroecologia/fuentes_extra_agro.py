"""Fuentes de conflictos, tierra e investigación para los 30 KPI agroecológicos (fuera de FAOSTAT y OWID).

EJAtlas (ejatlas.org, Atlas de Justicia Ambiental, ICTA-UAB): conflictos socioambientales documentados. La API
pública da el listado (país, categoría) y una ficha por conflicto (fecha de inicio, hechos como asesinatos o
criminalización). Se usan las categorías ligadas al agro y al territorio rural: 4 "Biomasa y tierra (bosques,
agricultura, pesca, ganadería)", 6 "Gestión del agua" y 9 "Conservación de la biodiversidad". Las fichas se guardan
en crudos/ejatlas_fichas.json.gz y solo se piden las nuevas (con ETL_REFRESCAR=1 también: una ficha vieja casi no
cambia su fecha de inicio ni sus hechos). Es una base de casos documentados, no un censo: depende de cuántos
investigadores y organizaciones cargan casos en cada país.

Land Matrix (landmatrix.org): transacciones de tierra de 200 ha o más desde 2000 (exportación pública completa,
deals.csv). Se cuentan las concluidas (contrato firmado, cambio de propiedad o acuerdo oral) por país de destino y
año de conclusión (el primero con fecha en el historial de negociación); sin fecha, no entran a la serie.

Global Witness (globalwitness.org): defensores de la tierra y el ambiente asesinados o desaparecidos desde 2012.
Publica el total por país en un gráfico Datawrapper (8Hdke) y el total por año en otro (Os5Qu): no hay serie
país-año pública, así que el total por país va en el último año de la serie anual.

ASTI (IFPRI, dataportal.asti.cgiar.org): gasto e investigadores en investigación agrícola pública (unos 100 países
de ingreso bajo y medio). Exportación Excel de la API pública (token "public"), una hoja por país.

Cada lector devuelve un DataFrame iso3, anio, valor (como los de extraer_agroecologia.py).
"""
import gzip
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

import pandas as pd
import pycountry
import requests

AQUI = Path(__file__).resolve().parent
CRUDOS = AQUI / "crudos"
REFRESCAR = os.environ.get("ETL_REFRESCAR") == "1"
UA = {"User-Agent": "word-data-etl/1.0", "Accept": "application/json"}

URL_EJ = "https://ejatlas.org/api/v1/"
CATEGORIAS_EJ = {4: "biomasa_tierra", 6: "agua", 9: "conservacion"}
HECHO_MUERTES = "Deaths"  # en la ficha: "Deaths" (asesinatos y muertes ligadas al conflicto)
HECHOS_CRIMINALIZACION = {"Criminalization of activists", "Repression"}
# Nombres de país de EJAtlas que pycountry no resuelve solo
EJ_ISO3 = {"Turkey": "TUR", "Russia": "RUS", "Bolivia": "BOL", "Venezuela": "VEN", "Iran": "IRN", "Laos": "LAO",
           "Vietnam": "VNM", "Tanzania": "TZA", "Syria": "SYR", "South Korea": "KOR", "North Korea": "PRK",
           "Democratic Republic of Congo": "COD", "Democratic Republic of the Congo": "COD", "DR Congo": "COD",
           "Congo, Rep.": "COG", "Republic of Congo": "COG", "Congo": "COG", "Ivory Coast": "CIV",
           "Cote d'Ivoire": "CIV", "Côte d'Ivoire": "CIV", "Kosovo": "XKX", "Palestine": "PSE",
           "Taiwan": "TWN", "Moldova": "MDA", "Macedonia": "MKD", "North Macedonia": "MKD", "Swaziland": "SWZ",
           "Eswatini": "SWZ", "Brunei": "BRN", "Micronesia": "FSM", "Czech Republic": "CZE", "Cape Verde": "CPV",
           "East Timor": "TLS", "Timor-Leste": "TLS", "Burma": "MMR", "Myanmar": "MMR", "United Kingdom": "GBR",
           "United States of America": "USA", "USA": "USA", "Gambia": "GMB", "The Gambia": "GMB",
           "Bahamas": "BHS", "Western Sahara": "ESH", "Sao Tome and Principe": "STP", "Vatican": "VAT",
           "Congo, Dem. Rep.": "COD", "Gambia, The": "GMB", "Iran, Islamic Rep.": "IRN", "Lao PDR": "LAO",
           "Macedonia, FYR": "MKD", "Palestine (under Israeli occupation)": "PSE", "Yemen, Rep.": "YEM"}


def _iso3_nombre(nombre):
    if nombre in EJ_ISO3:
        return EJ_ISO3[nombre]
    try:
        return pycountry.countries.lookup(nombre).alpha_3
    except LookupError:
        try:
            return pycountry.countries.search_fuzzy(nombre)[0].alpha_3
        except LookupError:
            return None


def _get_json(url, intentos=4, timeout=120):
    for intento in range(intentos):
        try:
            r = requests.get(url, headers=UA, timeout=(20, timeout))
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError):
            if intento == intentos - 1:
                raise
            time.sleep(2 ** (intento + 1))


def _ficha(slug, locale):
    try:
        return slug, _get_json(f"{URL_EJ}conflicts/{slug}/{locale}/", intentos=3, timeout=60)
    except (requests.RequestException, ValueError):
        return slug, None


def _anio(texto):
    m = re.search(r"(1[89]\d\d|20\d\d)", texto or "")
    return int(m.group(1)) if m else None


@lru_cache(maxsize=None)
def conflictos_ejatlas():
    """Un conflicto por fila: slug, iso3, categoria, anio_inicio, con_muertes, con_criminalizacion."""
    destino_lista = CRUDOS / "ejatlas_conflictos.geojson.gz"
    destino_fichas = CRUDOS / "ejatlas_fichas.json.gz"
    try:
        lista = _get_json(URL_EJ + "conflicts/?format=geojson", timeout=300)
        destino_lista.parent.mkdir(parents=True, exist_ok=True)
        destino_lista.write_bytes(gzip.compress(json.dumps(lista).encode(), 6))
    except (requests.RequestException, ValueError) as error:
        if not destino_lista.exists():
            raise
        print(f"   AVISO_FUENTE EJAtlas: falló el listado ({error}); se usa la copia anterior")
        lista = json.loads(gzip.decompress(destino_lista.read_bytes()))
    props = [f["properties"] for f in lista["features"] if f["properties"].get("category") in CATEGORIAS_EJ]
    fichas = json.loads(gzip.decompress(destino_fichas.read_bytes())) if destino_fichas.exists() else {}
    faltan = [(p["slug"], p.get("locale") or "en") for p in props if p["slug"] not in fichas]
    if faltan:
        print(f"   EJAtlas: {len(faltan)} fichas nuevas para bajar")
        with ThreadPoolExecutor(6) as ex:
            for i, (slug, ficha) in enumerate(ex.map(lambda a: _ficha(*a), faltan), 1):
                if i % 200 == 0:  # guarda el avance: si se corta, la próxima corrida sigue desde acá
                    destino_fichas.write_bytes(gzip.compress(json.dumps(fichas).encode(), 6))
                if ficha is not None:
                    det = ficha.get("details_and_actors") or {}
                    out = ficha.get("outcome") or {}
                    fichas[slug] = {
                        "pais": ((ficha.get("basic_data") or {}).get("country") or {}).get("name"),
                        "inicio": det.get("start_date") or "",
                        "hechos": [e.get("name") for e in out.get("conflict_event") or []],
                    }
        destino_fichas.write_bytes(gzip.compress(json.dumps(fichas).encode(), 6))
    filas = []
    for p in props:
        f = fichas.get(p["slug"])
        if not f:
            continue
        hechos = set(f["hechos"])
        filas.append({"slug": p["slug"], "iso3": _iso3_nombre(f["pais"]) if f["pais"] else None,
                      "categoria": CATEGORIAS_EJ[p["category"]], "anio_inicio": _anio(f["inicio"]),
                      "con_muertes": HECHO_MUERTES in hechos,
                      "con_criminalizacion": bool(hechos & HECHOS_CRIMINALIZACION)})
    d = pd.DataFrame(filas)
    sin_pais = d.iso3.isna().sum()
    if sin_pais:
        print(f"   EJAtlas: {sin_pais} conflictos sin país reconocido")
    return d.dropna(subset=["iso3"])


def ejatlas(medida, anio_inicio, anio_fin):
    """Conflictos acumulados (iniciados hasta cada año) por país. medida: total | con_muertes |
    con_criminalizacion | biomasa_tierra | agua | conservacion. Los conflictos sin fecha de inicio no entran."""
    d = conflictos_ejatlas().dropna(subset=["anio_inicio"])
    if medida in CATEGORIAS_EJ.values():
        d = d[d.categoria == medida]
    elif medida != "total":
        d = d[d[medida]]
    nuevos = d.groupby(["iso3", "anio_inicio"]).size().unstack(fill_value=0)
    nuevos = nuevos.reindex(columns=range(int(d.anio_inicio.min()), anio_fin + 1), fill_value=0)
    acum = nuevos.cumsum(axis=1).loc[:, anio_inicio:anio_fin]
    out = acum.stack().rename("valor").reset_index()
    out.columns = ["iso3", "anio", "valor"]
    return out


# ---------------------------------------------------------------------------
# Land Matrix
# ---------------------------------------------------------------------------
URL_LM = "https://landmatrix.org/api/legacy_export/?format=csv"
LM_ISO3 = {"Russian Federation": "RUS", "Lao People's Democratic Republic": "LAO", "Viet Nam": "VNM",
           "Bolivia (Plurinational State of)": "BOL", "Venezuela (Bolivarian Republic of)": "VEN",
           "Tanzania, United Republic of": "TZA", "United Republic of Tanzania": "TZA",
           "Congo, The Democratic Republic of the": "COD", "Democratic Republic of the Congo": "COD",
           "Côte d'Ivoire": "CIV", "Turkey": "TUR", "Türkiye": "TUR", "Congo, Dem. Rep.": "COD",
           "Egypt, Arab Rep.": "EGY", "Gambia, The": "GMB", "Lao PDR": "LAO", "Venezuela, RB": "VEN"}


def _bajar_binario(url, archivo, intentos=4, timeout=600):
    destino = CRUDOS / archivo
    if destino.exists() and not REFRESCAR:
        return destino.read_bytes()
    for intento in range(intentos):
        try:
            r = requests.get(url, headers={"User-Agent": UA["User-Agent"]}, timeout=(20, timeout))
            r.raise_for_status()
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(r.content)
            return r.content
        except requests.RequestException as error:
            if intento == intentos - 1:
                if destino.exists():
                    print(f"   AVISO_FUENTE {archivo}: falló la descarga ({error}); se usa la copia anterior")
                    return destino.read_bytes()
                raise
            time.sleep(2 ** (intento + 1))


@lru_cache(maxsize=None)
def transacciones_tierra():
    import io
    import zipfile
    z = zipfile.ZipFile(io.BytesIO(_bajar_binario(URL_LM, "landmatrix_export.zip")))
    d = pd.read_csv(z.open("deals.csv"), sep=";", low_memory=False)
    d = d[d["Current negotiation status"].fillna("").str.startswith("Concluded")].copy()

    def anio(hist):
        if not isinstance(hist, str):
            return None
        anios = [int(m.group(1)) for parte in hist.split("|") if "Concluded" in parte
                 for m in [re.match(r"(\d{4})", parte)] if m]
        return min(anios) if anios else None

    d["anio"] = d["Negotiation status"].map(anio)
    d["ha"] = pd.to_numeric(d["Current size under contract"], errors="coerce").fillna(
        pd.to_numeric(d["Deal size"], errors="coerce"))
    nombres = {n: _iso3_lm(n) for n in d["Target country"].dropna().unique()}
    d["iso3"] = d["Target country"].map(nombres)
    sin = sorted(n for n, i in nombres.items() if i is None)
    if sin:
        print(f"   Land Matrix: países sin ISO3: {sin}")
    return d.dropna(subset=["iso3", "anio"])


def _iso3_lm(nombre):
    return LM_ISO3.get(nombre) or _iso3_nombre(nombre)


def landmatrix(medida, anio_inicio, anio_fin):
    """Acumulado por país de destino hasta cada año. medida: ha_transnacional | ha_total | con_conflicto_n."""
    d = transacciones_tierra()
    if medida == "ha_transnacional":
        d, valor = d[d["Deal scope"] == "transnational"], "ha"
    elif medida == "ha_total":
        valor = "ha"
    else:
        d, valor = d[d["Presence of land conflicts"] == "Yes"].assign(n=1), "n"
    nuevos = d.groupby(["iso3", "anio"])[valor].sum().unstack(fill_value=0)
    nuevos = nuevos.reindex(columns=range(int(min(nuevos.columns)), anio_fin + 1), fill_value=0)
    acum = nuevos.cumsum(axis=1).loc[:, anio_inicio:anio_fin]
    out = acum.stack().rename("valor").reset_index()
    out.columns = ["iso3", "anio", "valor"]
    return out


def landmatrix_pct_agricola(anio_inicio, anio_fin):
    """Superficie acumulada en transacciones concluidas / tierra agrícola (FAOSTAT) × 100."""
    import fao_agroecologia as fao
    ha = landmatrix("ha_total", anio_inicio, anio_fin).set_index(["iso3", "anio"]).valor
    agr = fao.tabla("RL")
    agr = agr[(agr.Item == "Agricultural land") & (agr.Element == "Area")].groupby(["iso3", "anio"]).valor.sum() * 1000
    pct = (100 * ha / agr.where(agr > 0).reindex(ha.index)).dropna()
    return pct.rename("valor").reset_index()


# ---------------------------------------------------------------------------
# Global Witness (Datawrapper)
# ---------------------------------------------------------------------------
URL_DW = "https://datawrapper.dwcdn.net/{id}/"


def _datawrapper(grafico):
    """CSV de la última versión publicada de un gráfico Datawrapper."""
    import io
    pagina = requests.get(URL_DW.format(id=grafico), headers={"User-Agent": UA["User-Agent"]}, timeout=60).text
    m = re.search(rf"dwcdn\.net/{grafico}/(\d+)/", pagina)
    version = m.group(1) if m else "1"
    contenido = _bajar_binario(URL_DW.format(id=grafico) + f"{version}/dataset.csv", f"globalwitness_{grafico}.csv")
    return pd.read_csv(io.BytesIO(contenido))


def defensores_asesinados(anio_inicio, anio_fin):
    por_pais = _datawrapper("8Hdke")
    por_anio = _datawrapper("Os5Qu")
    col = [c for c in por_pais.columns if c.lower() == "count"][0]
    total_paises, total_anios = por_pais[col].sum(), por_anio[por_anio.columns[1]].sum()
    if abs(total_paises - total_anios) > 0.02 * total_anios:
        print(f"   AVISO Global Witness: total por país {total_paises} ≠ total por año {total_anios}")
    ultimo = int(por_anio[por_anio.columns[0]].max())
    nombres = {n: _iso3_nombre(n) for n in por_pais.event_country}
    sin = sorted(n for n, i in nombres.items() if i is None)
    if sin:
        print(f"   Global Witness: países sin ISO3: {sin}")
    out = pd.DataFrame({"iso3": por_pais.event_country.map(nombres), "anio": ultimo, "valor": por_pais[col]})
    return out.dropna(subset=["iso3"])


# ---------------------------------------------------------------------------
# ASTI (IFPRI)
# ---------------------------------------------------------------------------
URL_ASTI = "https://dataportal.asti.cgiar.org/api/public/"


@lru_cache(maxsize=None)
def _asti(indicadores):
    """Exportación Excel por país (la de muchos países juntos sale cortada) → largo (iso3, codigo, anio, valor)."""
    import io
    paises = _get_json(URL_ASTI + "countries/list?token=public&version=2")["data"]
    lista = _get_json(URL_ASTI + "indicators/list?token=public&version=2&language=en")["data"]
    rotulo = {x["data_download_label"]: x["code"] for x in lista if x["code"] in indicadores}
    validos = {c.alpha_3 for c in pycountry.countries}
    isos = sorted({p["iso3"] for p in paises if p["iso3"] in validos})
    filas = []
    for iso3 in isos:
        url = (URL_ASTI + "indicators/export?token=public&version=2&format=excel&download=data_download"
               f"&countries[]={iso3}" + "".join(f"&indicators[]={c}" for c in indicadores))
        try:
            libro = pd.read_excel(io.BytesIO(_bajar_binario(url, f"asti/{iso3}.xlsx")), sheet_name=None,
                                  header=None)
        except (requests.RequestException, ValueError) as error:
            print(f"   AVISO_FUENTE ASTI {iso3}: {error}")
            continue
        for t in libro.values():
            for i in range(len(t) - 1):
                etiqueta = t.iat[i, 0]
                primero = t.iat[i, 1] if t.shape[1] > 1 else None
                if etiqueta in rotulo and isinstance(primero, (int, float)) and 1900 < primero < 2100:
                    for j in range(1, t.shape[1]):
                        anio, valor = t.iat[i, j], t.iat[i + 1, j]
                        if pd.notna(anio) and pd.notna(valor):
                            filas.append((iso3, rotulo[etiqueta], int(anio), float(valor)))
    return pd.DataFrame(filas, columns=["iso3", "codigo", "anio", "valor"])


INDICADORES_ASTI = ("EXP.TOT.ARI.AGGDP", "EXP.TOT.PPP.FTE", "RES.TOT.FTE", "RES.TOT.ARI.FARMERS",
                    "RES.FEMALE.TOT.SHRE", "RES.PHD.TOT.SHRE")


def asti(codigo):
    d = _asti(INDICADORES_ASTI)
    return d[d.codigo == codigo][["iso3", "anio", "valor"]]


LECTORES_EXTRA = {
    "EJATLAS": lambda v, a0, a1: ejatlas(v["codigo"], a0, a1),
    "LANDMATRIX": lambda v, a0, a1: (landmatrix_pct_agricola(a0, a1) if v["codigo"] == "pct_agricola"
                                     else landmatrix(v["codigo"], a0, a1)),
    "GLOBALWITNESS": lambda v, a0, a1: defensores_asesinados(a0, a1),
    "ASTI": lambda v, a0, a1: asti(v["codigo"]),
}
