"""
LOGÍSTICA, EXCOM Y CADENAS DE SUMINISTRO: datos de los 30 KPI del proyecto
"Country Logistics, Trade & Supply Chain Intelligence" (diciembre 2026), por país y año.

La matriz maestra (qué mide cada KPI, fórmulas, referencias, sesgos, fuentes, marco de scoring) está en
matriz_kpi.py y la escribe este mismo script en MATRIZ_MAESTRA_30_KPI.md, matriz_maestra_30_kpi.csv,
variables_kpi.csv y matriz_maestra_30_kpi.xlsx. Acá solo se bajan los datos.

Lo que el proyecto YA tenía no se vuelve a bajar (la matriz lo nombra por su columna): costa, fronteras y
vecinos (Factbook), población, urbanización, metro, mortalidad vial, internet, WGI, conflictos (UCDP),
desastres (EM-DAT), electricidad renovable, organizaciones y acuerdos. Lo que bajan otros pasos en paralelo
(ND-GAIN y diversificación de exportaciones en macroeconomia/, inversión privada en transporte y GHSL en
desarrollo_urbano/, ciberseguridad en el paso jurídico) se lee de ahí.

Tablas nuevas (todas con clave iso3 + anio), en datos/:
  pais_logi_lpi_anual.csv             Logistics Performance Index (6 componentes, intervalo, puesto) y lead
                                      times 2007-2018 (KPI 1, 4, 5, 7, 8, 10, 13, 14, 16, 25, 27)
  pais_logi_aduanas_anual.csv         Doing Business comercio transfronterizo (2006-2019) y aduana en las
                                      Enterprise Surveys (KPI 9-14, 26)
  pais_logi_maritimo_anual.csv        LSCI, TEU, contenedores y cabotaje (ITF), CO2 de buques por AIS,
                                      puertos y flota (Factbook) (KPI 1-3, 22)
  pais_logi_aereo_anual.csv           carga aérea y despegues (OACI), CO2 de vuelos cargueros y totales,
                                      aeropuertos (KPI 4-6, 22)
  pais_logi_terrestre_anual.csv       red ferroviaria y vial, t-km por modo, TEU por tren, inversión y
                                      mantenimiento (ITF/OCDE, UIC), transporte como obstáculo (KPI 7-8, 15)
  pais_logi_seguridad_anual.csv       robo en tránsito, delito, cortes eléctricos, certificación (Enterprise
                                      Surveys) y huelgas en transporte (OIT) (KPI 16-21)
  pais_logi_sostenibilidad_anual.csv  CO2 del transporte, RAEE y residuos municipales (KPI 28, 30)

Fuentes (todas abiertas, sin clave): Banco Mundial (api.worldbank.org: WDI, Doing Business, Enterprise
Surveys, LPI), OCDE / ITF (sdmx.oecd.org), OIT ILOSTAT (rplumber.ilo.org) y la copia local del CIA World
Factbook (factbook/crudos/json, foto 22-01-2026; no se baja de nuevo).

Cómo ejecutarlo (desde la carpeta etl/, después de maestros/ y factbook/):
    python logistica_excom/extraer_logistica_excom.py           # todo
    python logistica_excom/extraer_logistica_excom.py matriz    # solo reescribe la matriz

Cada descarga se guarda comprimida en crudos/ (no se sube a GitHub). Con ETL_REFRESCAR=1 (lo pone
actualizar_mensual.py) se vuelve a bajar todo; sin eso se reusa lo bajado. Si una fuente falla y hay copia,
se usa la copia y se avisa. Después correr paso3_dimensiones_nuevas.py (suma estas columnas al panel) y el
modelo unificado.
"""

import gzip
import html
import io
import json
import os
import re
import sys
import time
from datetime import date
from pathlib import Path

import pandas as pd
import pycountry
import requests

AQUI = Path(__file__).resolve().parent
ETL = AQUI.parent
CRUDOS = AQUI / "crudos"
DATOS = AQUI / "datos"
MAESTRO = ETL / "maestros" / "paises_maestro.csv"
PANEL = ETL / "datos_procesados" / "paises_anual.csv"
FACTBOOK_JSON = ETL / "factbook" / "crudos" / "json"
FACTBOOK_ENTIDADES = ETL / "factbook" / "factbook_entidades.csv"
ANIO_SNAPSHOT_FACTBOOK = 2026  # foto del 22-01-2026: año para los datos que no traen el suyo
sys.path.insert(0, str(AQUI))

import matriz_kpi as mk  # noqa: E402

REFRESCAR = os.environ.get("ETL_REFRESCAR") == "1"
ANIO_INICIO = 2000
ANIO_FIN = date.today().year
NAVEGADOR = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                           "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"}

URL_BM = "https://api.worldbank.org/v2"
URL_OCDE = "https://sdmx.oecd.org/public/rest/data"
URL_OIT = "https://rplumber.ilo.org/data/indicator/"

ARCHIVO_TABLA = {
    "lpi": "pais_logi_lpi_anual.csv",
    "aduanas": "pais_logi_aduanas_anual.csv",
    "maritimo": "pais_logi_maritimo_anual.csv",
    "aereo": "pais_logi_aereo_anual.csv",
    "terrestre": "pais_logi_terrestre_anual.csv",
    "seguridad": "pais_logi_seguridad_anual.csv",
    "sostenibilidad": "pais_logi_sostenibilidad_anual.csv",
}

# Doing Business midió dos ciudades en 11 economías grandes y publica además el promedio nacional
# (ponderado por población): queda solo la fila nacional.
CIUDADES_DB = {"Beijing", "Shanghai", "Chittagong", "Dhaka", "Delhi", "Mumbai", "Jakarta", "Surabaya", "Kano",
               "Lagos", "Karachi", "Lahore", "Los Angeles", "New York", "Mexico City", "Monterrey", "Moscow",
               "St. Petersburg", "Osaka", "Tokyo", "Rio de Janeiro", "Sao Paulo"}


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def paises():
    return set(pd.read_csv(MAESTRO, usecols=["iso3"], keep_default_na=False).iso3)


def bajar(url, archivo, params=None, intentos=4, pausa=3, timeout=(20, 300)):
    """Baja url a crudos/archivo.gz (o reusa la copia si no hay que refrescar) y devuelve los bytes."""
    destino = CRUDOS / f"{archivo}.gz"
    if destino.exists() and not REFRESCAR:
        return gzip.decompress(destino.read_bytes())
    for intento in range(intentos):
        try:
            r = requests.get(url, params=params, headers=NAVEGADOR, timeout=timeout)
            r.raise_for_status()
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(gzip.compress(r.content, 6))
            return r.content
        except requests.RequestException as error:
            if intento == intentos - 1:
                if destino.exists():
                    print(f"   AVISO_FUENTE {archivo}: falló la descarga ({error}); se usa la copia anterior")
                    return gzip.decompress(destino.read_bytes())
                raise
            time.sleep(pausa ** (intento + 1))


# ---------------------------------------------------------------------------
# Lectores por fuente: cada uno devuelve un DataFrame iso3, anio, valor
# ---------------------------------------------------------------------------
def leer_bm(v):
    codigo, fuente = v["codigo"], v["fuente_bm"]
    filas = []
    pagina, paginas = 1, 1
    while pagina <= paginas:
        crudo = bajar(f"{URL_BM}/country/all/indicator/{codigo}", f"bm{fuente}_{codigo}_p{pagina}.json",
                      params={"format": "json", "per_page": 20000, "date": f"{ANIO_INICIO}:{ANIO_FIN}",
                              "source": fuente})
        datos = json.loads(crudo.decode("utf-8-sig"))
        assert len(datos) > 1 and datos[1], (codigo, datos[0])
        paginas = datos[0]["pages"]
        filas += [(d["countryiso3code"], int(d["date"]), d["value"], d["country"]["value"]) for d in datos[1]
                  if d["value"] is not None and d["countryiso3code"]]
        pagina += 1
    d = pd.DataFrame(filas, columns=["iso3", "anio", "valor", "nombre"])
    if fuente == 1:
        d = d[~d.nombre.isin(CIUDADES_DB)]
    return d.drop(columns="nombre")


_cache_ocde = {}


def ocde_tabla(flujo):
    if flujo not in _cache_ocde:
        nombre = flujo.split("@")[1]
        crudo = bajar(f"{URL_OCDE}/{flujo}/all", f"ocde_{nombre}.csv",
                      params={"startPeriod": ANIO_INICIO, "format": "csvfile"}, timeout=(30, 900))
        d = pd.read_csv(io.BytesIO(crudo), low_memory=False)
        d["TIME_PERIOD"] = d.TIME_PERIOD.astype(str)
        _cache_ocde[flujo] = d[d.TIME_PERIOD.str.fullmatch(r"\d{4}")]  # solo datos anuales
    return _cache_ocde[flujo]


def leer_ocde(v):
    d = ocde_tabla(v["codigo"])
    for k, w in v["filtro"].items():
        d = d[d[k].astype(str) == w]
    if "UNIT_MULT" in d and len(d):
        assert d.UNIT_MULT.nunique() == 1, (v["columna"], d.UNIT_MULT.unique())
    d = d.dropna(subset=["OBS_VALUE"])
    assert not d.duplicated(["REF_AREA", "TIME_PERIOD"]).any(), (v["columna"], "filtro incompleto")
    return pd.DataFrame({"iso3": d.REF_AREA, "anio": d.TIME_PERIOD.astype(int), "valor": d.OBS_VALUE.astype(float)})


def leer_oit(v):
    d = pd.read_csv(io.BytesIO(bajar(URL_OIT, f"oit_{v['codigo']}.csv",
                                     params={"id": v["codigo"], "type": "code", "format": ".csv"})))
    prioridad = v["filtro"]["classif1"]
    d = d[d.classif1.isin(prioridad)].assign(_p=lambda x: x.classif1.map(prioridad.index),
                                             iso3=lambda x: x.ref_area.replace({"KOS": "XKX"}))
    # Por país-año: la clasificación preferida (CIIU 4 antes que CIIU 3) y la primera fuente que publica
    d = d.dropna(subset=["obs_value"]).sort_values(["iso3", "time", "_p"]).drop_duplicates(["iso3", "time"])
    return pd.DataFrame({"iso3": d.iso3, "anio": d.time.astype(int), "valor": d.obs_value.astype(float)})


def _numero_y_anio(texto):
    """'17,866 km (2018)' -> (17866.0, 2018); '201 (2023)' -> (201.0, 2023); '1' -> (1.0, None)."""
    if not texto:
        return None, None
    m = re.match(r"\s*([\d,\.]+)", texto)
    if not m:
        return None, None
    anio = re.search(r"\((\d{4})\)", texto)
    return float(m.group(1).replace(",", "")), int(anio.group(1)) if anio else None


_cache_factbook = None


def factbook_transporte():
    """Lee la sección Transportation de la copia local del Factbook: iso3 -> dict de campos."""
    global _cache_factbook
    if _cache_factbook is None:
        ent = pd.read_csv(FACTBOOK_ENTIDADES, keep_default_na=False)
        gec_iso3 = {r.codigo_gec: r.iso3 for r in ent.itertuples() if r.iso3}
        _cache_factbook = {}
        for archivo in FACTBOOK_JSON.glob("*/*.json"):
            iso3 = gec_iso3.get(archivo.stem)
            if iso3:
                _cache_factbook[iso3] = json.loads(archivo.read_text(encoding="utf-8")).get("Transportation", {})
    return _cache_factbook


def leer_factbook(v):
    campo = v["codigo"]
    filas = []
    for iso3, t in factbook_transporte().items():
        valor, anio = None, None
        if campo in ("Airports", "Heliports"):
            valor, anio = _numero_y_anio(t.get(campo, {}).get("text"))
        elif campo == "Railways/total":
            valor, anio = _numero_y_anio(t.get("Railways", {}).get("total", {}).get("text"))
        elif campo == "Merchant marine/total":
            valor, anio = _numero_y_anio(t.get("Merchant marine", {}).get("total", {}).get("text"))
        elif campo == "Merchant marine/by type:container ship":
            mm = t.get("Merchant marine", {})
            _, anio = _numero_y_anio(mm.get("total", {}).get("text"))
            texto = mm.get("by type", {}).get("text")
            if texto is not None:
                m = re.search(r"container ship (\d+)", texto)
                valor = float(m.group(1)) if m else 0.0
        elif campo.startswith("Ports/"):
            p = t.get("Ports", {})
            _, anio = _numero_y_anio(p.get("total ports", {}).get("text"))
            partes = campo.split("/", 1)[1].split("+")
            nums = [_numero_y_anio(p.get(x, {}).get("text"))[0] for x in partes]
            if any(n is not None for n in nums):
                valor = sum(n or 0 for n in nums)
        if valor is not None:
            filas.append((iso3, anio or ANIO_SNAPSHOT_FACTBOOK, valor))
    return pd.DataFrame(filas, columns=["iso3", "anio", "valor"])


# ----- Encuesta Global ONU de Facilitación del Comercio (una página por economía) -----
URL_UNTF = "https://www.untfsurvey.org/economy"
_cache_untf = None


def _texto_html(contenido):
    t = re.sub(r"<(script|style).*?</\1>", " ", contenido, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    return html.unescape(re.sub(r"\s+", " ", t))


def untf_economias():
    """iso3 -> {"puntajes": {anio: {grupo: %}}, "medidas": {medida: {anio: estado}}}."""
    global _cache_untf
    if _cache_untf is not None:
        return _cache_untf
    indice = bajar(URL_UNTF, "untf_indice").decode("utf-8")
    _cache_untf = {}
    for iso3 in sorted(set(re.findall(r"/economy\?id=([A-Z]{3})", indice))):
        t = _texto_html(bajar(URL_UNTF, f"untf_{iso3}", params={"id": iso3}).decode("utf-8"))
        puntajes = {}
        for m in re.finditer(r"(20\d\d) Trade facilitation score of ([\d.]+)% (.*?)\.(?= 20\d\d Trade| Measure)", t):
            grupos = {"general": float(m.group(2))}
            for g, x in re.findall(r"([A-Za-z\- ]+?): ([\d.]+)%", m.group(3)):
                grupos[g.strip()] = float(x)
            puntajes[int(m.group(1))] = grupos
        medidas = {}
        cab = re.search(r"Measure((?: Survey 20\d\d)+) Change", t)
        if cab:
            anios = [int(a) for a in re.findall(r"20\d\d", cab.group(1))]
            estado = r"(Fully implemented|Partially implemented|Pilot stage|Planning stage|Not implemented|" \
                     r"Not available|Don't know|Not applicable)"
            for nombre in {c.split(":", 1)[1] for c in mk_codigos_untf()}:
                m = re.search(re.escape(nombre) + r" \*? ?" + " ".join([estado] * len(anios)), t)
                if m:
                    medidas[nombre] = dict(zip(anios, m.groups()))
        _cache_untf[iso3] = {"puntajes": puntajes, "medidas": medidas}
        time.sleep(0.3)
    return _cache_untf


def mk_codigos_untf():
    return [v["codigo"] for v in mk.VARIABLES_DESCARGA if v["fuente"] == "UNTF" and v["codigo"].startswith("medida:")]


def leer_untf(v):
    filas = []
    for iso3, e in untf_economias().items():
        if v["codigo"].startswith("medida:"):
            for anio, estado in e["medidas"].get(v["codigo"].split(":", 1)[1], {}).items():
                if estado not in ("Not available", "Don't know", "Not applicable"):
                    filas.append((iso3, anio, 1.0 if estado == "Fully implemented" else 0.0))
        else:
            for anio, grupos in e["puntajes"].items():
                if v["codigo"] in grupos:
                    filas.append((iso3, anio, grupos[v["codigo"]]))
    return pd.DataFrame(filas, columns=["iso3", "anio", "valor"])


# ----- OMC, base del Acuerdo de Facilitación del Comercio (matriz de tasas de implementación) -----
URL_TFA = "https://tfadatabase.org/en/implementation/matrix/rate-implementation-commitments"
TFA_ISO3 = {"Bahrain, Kingdom of": "BHR", "Democratic Republic of the Congo": "COD", "Gambia, The": "GMB",
            "Hong Kong, China": "HKG", "Kuwait, the State of": "KWT", "Macao, China": "MAC",
            "Saudi Arabia, Kingdom of": "SAU", "Taipei, Chinese": "TWN", "Chinese Taipei": "TWN"}


def leer_tfa(v):
    contenido = bajar(URL_TFA, f"tfa_matriz_{ANIO_FIN}").decode("utf-8")
    datos = json.loads(re.search(r'<script[^>]*type="application/json"[^>]*>(.*?)</script>', contenido, re.S).group(1))
    articulo, _, categoria = v["codigo"].partition(":")
    filas = []
    for r in datos:
        iso3 = TFA_ISO3.get(r["name"])
        if iso3 is None:
            try:
                iso3 = pycountry.countries.lookup(r["name"]).alpha_3
            except LookupError:
                iso3 = pycountry.countries.search_fuzzy(r["name"])[0].alpha_3
        for p in r["percentages"]:
            if (p["article_slug"] or "total") == articulo:
                x = p[f"percent_implemented_{categoria}"] if categoria else p["percent_today"]
                if x is not None:
                    filas.append((iso3, ANIO_FIN, float(x)))
    return pd.DataFrame(filas, columns=["iso3", "anio", "valor"])


# ----- FMI PortWatch (servicios ArcGIS públicos; cuota compartida por minuto: se reintenta) -----
URL_PORTWATCH = "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services"
_cache_portwatch = None


def arcgis(capa, params, archivo):
    """Consulta una capa (con paginación) y guarda el JSON combinado en crudos; reintenta ante el 429 de cuota."""
    destino = CRUDOS / f"{archivo}.json.gz"
    if destino.exists() and not REFRESCAR:
        return json.loads(gzip.decompress(destino.read_bytes()))
    filas, desde = [], 0
    while True:
        for intento in range(3):
            r = requests.get(f"{URL_PORTWATCH}/{capa}/FeatureServer/0/query", headers=NAVEGADOR, timeout=(20, 300),
                             params={**params, "f": "json", "resultOffset": desde, "resultRecordCount": 2000})
            d = r.json()
            if "error" not in d:
                break
            if intento == 2:
                raise RuntimeError(f"PortWatch {capa}: {d['error'].get('message')}")
            time.sleep(65)  # la cuota de ArcGIS (compartida con todos sus usuarios) se mide por minuto
        filas += [f["attributes"] for f in d.get("features", [])]
        if not d.get("exceededTransferLimit"):
            break
        desde += 2000
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(gzip.compress(json.dumps(filas).encode(), 6))
    return filas


def portwatch_anual():
    """Por iso3 y año: escalas, toneladas, puertos activos, concentración entre puertos y disrupciones."""
    global _cache_portwatch
    if isinstance(_cache_portwatch, Exception):  # ya falló en esta corrida: no se reintenta por cada variable
        raise _cache_portwatch
    if _cache_portwatch is not None:
        return _cache_portwatch
    try:
        _cache_portwatch = _portwatch_anual()
    except Exception as error:
        _cache_portwatch = error
        raise
    return _cache_portwatch


def _portwatch_anual():
    sumas = ["portcalls", "portcalls_container", "import", "export"]
    estad = [{"statisticType": "sum", "onStatisticField": c, "outStatisticFieldName": c} for c in sumas]
    partes = []
    for anio in range(2019, ANIO_FIN):  # el año en curso está incompleto
        filas = arcgis("Daily_Ports_Data", {"where": f"year={anio}", "groupByFieldsForStatistics": "ISO3,portid",
                                            "outStatistics": json.dumps(estad)}, f"portwatch_puertos_{anio}")
        partes.append(pd.DataFrame(filas).assign(anio=anio))
    p = pd.concat(partes, ignore_index=True).rename(columns={"ISO3": "iso3"})
    p["ton"] = p["import"].fillna(0) + p["export"].fillna(0)
    activos = p[p.portcalls > 0]
    g = activos.groupby(["iso3", "anio"])
    tabla = g[sumas].sum()
    tabla["puertos_activos"] = g.portid.nunique()
    cuota = activos.ton / activos.groupby(["iso3", "anio"]).ton.transform("sum")
    tabla["hhi"] = (cuota ** 2).groupby([activos.iso3, activos.anio]).sum()
    tabla["principal"] = cuota.groupby([activos.iso3, activos.anio]).max() * 100
    total_ton = g.ton.sum()
    tabla.loc[total_ton == 0, ["hhi", "principal"]] = float("nan")

    eventos = arcgis("disruptions_with_ports", {"where": "1=1", "outFields": "portid,eventid,fromdate"},
                     "portwatch_disrupciones")
    e = pd.DataFrame(eventos)
    puerto_pais = p.drop_duplicates("portid").set_index("portid").iso3
    e["iso3"] = e.portid.map(puerto_pais)
    e["anio"] = pd.to_datetime(e.fromdate, unit="ms", errors="coerce").dt.year
    e = e.dropna(subset=["iso3", "anio"])
    e = e[e.anio < ANIO_FIN]
    tabla["disrupciones"] = e.groupby(["iso3", e.anio.astype(int)]).eventid.nunique()
    tabla["disrupciones"] = tabla.disrupciones.fillna(0)
    return tabla.reset_index()


def leer_portwatch(v):
    t = portwatch_anual()
    return t[["iso3", "anio", v["codigo"]]].rename(columns={v["codigo"]: "valor"})


LECTORES = {"BM": leer_bm, "OCDE": leer_ocde, "OIT": leer_oit, "FACTBOOK": leer_factbook, "UNTF": leer_untf,
            "TFA": leer_tfa, "PORTWATCH": leer_portwatch}


# ---------------------------------------------------------------------------
# Armado de las tablas
# ---------------------------------------------------------------------------
def bajar_todo():
    validos = paises()
    largo = []
    for v in mk.VARIABLES_DESCARGA:
        try:
            d = LECTORES[v["fuente"]](v)
        except Exception as error:  # una serie caída no tira abajo el resto; se avisa en el log
            print(f"   AVISO_FUENTE {v['fuente']} {v['codigo']} ({v['columna']}): {error}")
            continue
        d = d[d.iso3.isin(validos) & d.anio.between(ANIO_INICIO, ANIO_FIN)].dropna()
        d = d.drop_duplicates(["iso3", "anio"])
        if v.get("escala"):
            d["valor"] = d.valor * v["escala"]
        d["tabla"], d["variable"] = v["tabla"], v["columna"]
        largo.append(d)
        print(f"   {v['fuente']:<9}{v['codigo'][:40]:<42}{v['columna']:<46}{d.iso3.nunique():>4} países "
              f"{d.anio.min() if len(d) else '-'}-{d.anio.max() if len(d) else '-'}")
    largo = pd.concat(largo, ignore_index=True)

    DATOS.mkdir(parents=True, exist_ok=True)
    for tabla, archivo in ARCHIVO_TABLA.items():
        cols = [v["columna"] for v in mk.VARIABLES_DESCARGA if v["tabla"] == tabla]
        g = largo[largo.tabla == tabla]
        ancho = g.pivot_table(index=["iso3", "anio"], columns="variable", values="valor", aggfunc="first")
        ancho = ancho.reset_index()
        ancho.columns.name = None
        ancho = ancho[["iso3", "anio"] + [c for c in cols if c in ancho]].sort_values(["iso3", "anio"])
        assert not ancho.duplicated(["iso3", "anio"]).any(), tabla
        ancho.to_csv(DATOS / archivo, index=False)
        print(f"   -> {archivo}: {len(ancho):,} filas, {ancho.iso3.nunique()} países, "
              f"{ancho.anio.min()}-{ancho.anio.max()}, {len(ancho.columns) - 2} columnas")
    return largo


def cobertura(largo=None):
    """Por variable: países con dato, primer y último año, países con dato reciente, año de referencia
    (el más reciente, dentro de los últimos 10, con al menos 2/3 de los países del mejor año) y p25 / mediana / p75 mundiales ahí."""
    if largo is None:
        partes = []
        for archivo in ARCHIVO_TABLA.values():
            d = pd.read_csv(DATOS / archivo, keep_default_na=False, na_values=[""])
            partes.append(d.melt(["iso3", "anio"], var_name="variable", value_name="valor").dropna())
        largo = pd.concat(partes)
    reciente = ANIO_FIN - 6
    filas = {}
    for var, g in largo.groupby("variable"):
        por_anio = g[g.anio >= g.anio.max() - 9].groupby("anio").iso3.nunique()
        ref = por_anio[por_anio >= por_anio.max() * 2 / 3].index.max()
        x = g[g.anio == ref].valor
        filas[var] = {"paises_con_dato": g.iso3.nunique(), "primer_anio": g.anio.min(),
                      "ultimo_anio": g.anio.max(), "paises_dato_reciente": g[g.anio >= reciente].iso3.nunique(),
                      "anio_referencia": ref, "paises_anio_referencia": len(x),
                      "p25": round(x.quantile(.25), 3), "mediana": round(x.median(), 3),
                      "p75": round(x.quantile(.75), 3)}
    t = pd.DataFrame.from_dict(filas, orient="index")
    enteros = ["paises_con_dato", "primer_anio", "ultimo_anio", "paises_dato_reciente", "anio_referencia",
               "paises_anio_referencia"]
    t[enteros] = t[enteros].astype("Int64")
    return t


def main():
    CRUDOS.mkdir(parents=True, exist_ok=True)
    pasos = sys.argv[1:] or ["datos", "matriz"]
    largo = None
    if "datos" in pasos:
        print("== Descarga (Banco Mundial, OCDE/ITF, OIT, CIA World Factbook local)")
        largo = bajar_todo()
    if "matriz" in pasos:
        print("== Matriz maestra de los 30 KPI")
        panel_cols = set(pd.read_csv(PANEL, nrows=0).columns) if PANEL.exists() else set()
        mk.escribir_matriz(AQUI, cobertura(largo), panel_cols)


if __name__ == "__main__":
    main()
