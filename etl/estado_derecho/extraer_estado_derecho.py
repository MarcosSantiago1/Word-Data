"""
ESTADO DE DERECHO Y SEGURIDAD JURÍDICA: datos de los 30 KPI del proyecto
"Country Legal & Rule of Law Intelligence" (diciembre 2026), por país y año.

La matriz maestra (qué mide cada KPI, de iure vs. de facto, fórmulas, estándares, familias jurídicas, poder,
evolución, fuentes, alertas) está en matriz_estado_derecho.py y la escribe este mismo script en MATRIZ_MAESTRA_30_KPI.md,
matriz_maestra_30_kpi.csv, variables_kpi.csv y matriz_maestra_30_kpi.xlsx. Acá solo se bajan los datos.

Lo que el proyecto YA tenía no se vuelve a bajar: WGI (Estado de derecho, calidad regulatoria, efectividad,
control de la corrupción, voz) y los índices agregados de V-Dem de fuentes_nuevas (estado de derecho, corrupción
política, restricciones judiciales y legislativas al ejecutivo), desconfianza en la justicia (CEPAL) y las
membresías de alianzas/. La matriz los nombra por su columna.

Tablas nuevas (todas con clave iso3 + anio), en datos/:
  pais_jur_constitucional_normativo_anual.csv  KPI 1-3: edad y cambios de la constitución, tribunal
                                               constitucional, legitimados, decretos, emergencia, revisión
                                               judicial, respeto del ejecutivo, leyes predecibles, BTI
  pais_jur_judicial_procesal_anual.csv         KPI 4-9: independencia, purgas, ataques, ampliación de cortes,
                                               consejo de la magistratura, acceso a la justicia, defensa
                                               pública, duración y costo de juicios, ejecución, automatización
  pais_jur_civil_patrimonial_anual.csv         KPI 10-12 y 30: calidad de procesos, registro de la propiedad,
                                               derechos de propiedad, insolvencia, garantías, minoritarios, ADR
  pais_jur_administrativo_integridad_anual.csv KPI 13-15 y 19-21: administración imparcial, mérito, compras
                                               públicas, control legislativo, corrupción por poder, IPC,
                                               soborno, acceso a la información
  pais_jur_penal_garantias_anual.csv           KPI 16-18: homicidios, trata, presos sin condena, tortura,
                                               garantías penales, población y ocupación carcelaria
  pais_jur_derechos_humanos_anual.csv          KPI 22-24: amparo, hábeas corpus, institución nacional de DD. HH.,
                                               libertades civiles, expresión, periodistas, difamación (SLAPP),
                                               RSF, igualdad, discriminación, WBL
  pais_jur_digital_internacional_anual.csv     KPI 25-29: privacidad, protección de datos, monitoreo de redes,
                                               ciberseguridad, cortes de internet, propiedad intelectual,
                                               patentes, jerarquía de tratados, extradición

Fuentes (todas abiertas, sin clave):
  V-Dem v16 (paquete vdemdata en GitHub, raw.githubusercontent.com): el mismo .RData de fuentes_nuevas.
  Comparative Constitutions Project v5 (CCP, 1789-2023): el mismo zip de fuentes_nuevas.
  Banco Mundial (api.worldbank.org): Doing Business archivado (fuente 1), Enterprise Surveys (13), WDI (2).
  Our World in Data (ourworldindata.org): World Prison Brief, ODS 16 (ONU), Transparencia Internacional,
  Freedom House, RSF, BTI, Mujeres Empresa y el Derecho.
  World Justice Project (worldjusticeproject.org): Rule of Law Index, índice + 8 factores + 44 subfactores.
  ONU OHCHR (indicators.ohchr.org): fechas de ratificación de los 18 instrumentos de derechos humanos.
  CIADI (icsid.worldbank.org): casos registrados por Estado demandado.
  Open Budget Survey (internationalbudget.org): presupuesto abierto, supervisión y participación.

Cómo ejecutarlo (desde la carpeta etl/, después de maestros/):
    python estado_derecho/extraer_estado_derecho.py           # todo
    python estado_derecho/extraer_estado_derecho.py matriz    # solo reescribe la matriz

Cada descarga se guarda en crudos/ (no se sube a GitHub). Con ETL_REFRESCAR=1 (lo pone actualizar_mensual.py)
se vuelve a bajar todo; sin eso se reusa lo bajado. Si una fuente falla y hay copia, se usa la copia y se avisa.
Después correr paso3_dimensiones_nuevas.py (suma estas columnas al panel) y el modelo unificado.
"""

import gzip
import io
import json
import os
import sys
import time
import zipfile
from datetime import date
from pathlib import Path

import pandas as pd
import requests

AQUI = Path(__file__).resolve().parent
ETL = AQUI.parent
CRUDOS = AQUI / "crudos"
DATOS = AQUI / "datos"
MAESTRO = ETL / "maestros" / "paises_maestro.csv"
PANEL = ETL / "datos_procesados" / "paises_anual.csv"
CRUDOS_FUENTES_NUEVAS = ETL / "fuentes_nuevas" / "crudos"  # V-Dem y CCP ya bajados por ese paso
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(ETL / "alianzas"))
sys.dont_write_bytecode = True

import matriz_estado_derecho as mk  # noqa: E402

REFRESCAR = os.environ.get("ETL_REFRESCAR") == "1"
ANIO_INICIO = 2000
ANIO_FIN = date.today().year
NAVEGADOR = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                           "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"}

URL_BM = "https://api.worldbank.org/v2"
URL_OWID = "https://ourworldindata.org/grapher/{slug}.csv?v=1&csvType=full&useColumnShortNames=true"
URL_VDEM = "https://raw.githubusercontent.com/vdeminstitute/vdemdata/master/data/vdem.RData"
URL_CCP = "https://utexas.box.com/shared/static/cpgysqaogi1590ucv5x0wn59urqm00x3.zip"
URL_WJP = ("https://worldjusticeproject.org/rule-of-law-index/downloads/"
           "{anio}_wjp_rule_of_law_index_HISTORICAL_DATA_FILE.xlsx")
URL_OHCHR = "https://indicators.ohchr.org/webapi/dashboarddata/"  # lo que usa el panel público de ratificaciones
URL_CIADI = "https://icsid.worldbank.org/api/all/cases"  # lo que usa la base pública de casos del CIADI
URL_OBS_PAGINA = "https://internationalbudget.org/open-budget-survey/download"
CLIENTE = {"User-Agent": "word-data-etl/1.0"}  # internationalbudget.org rechaza el agente de navegador simulado


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def paises():
    return set(pd.read_csv(MAESTRO, usecols=["iso3"], keep_default_na=False).iso3)


def bajar(url, archivo, params=None, intentos=4, pausa=2, cabeceras=None):
    """Baja url a crudos/archivo.gz (o reusa la copia si no hay que refrescar) y devuelve los bytes.
    Un .xlsx tiene que ser un zip de verdad: algunos sitios contestan 200 con su página web si el archivo no existe."""
    destino = CRUDOS / f"{archivo}.gz"
    if destino.exists() and not REFRESCAR:
        return gzip.decompress(destino.read_bytes())
    for intento in range(intentos):
        try:
            r = requests.get(url, params=params, headers=cabeceras or NAVEGADOR, timeout=(20, 300))
            r.raise_for_status()
            if archivo.endswith(".json"):
                cuerpo = json.loads(r.content)
                # el BM contesta 200 con un mensaje de error cuando archiva un indicador: no se guarda
                assert not (isinstance(cuerpo, list) and len(cuerpo) == 1 and "message" in cuerpo[0]), (archivo, cuerpo)
            if archivo.endswith(".xlsx") and not r.content.startswith(b"PK"):
                raise ValueError(f"{url} no devolvió un .xlsx")
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(gzip.compress(r.content, 6))
            return r.content
        except (requests.RequestException, ValueError) as error:
            if intento == intentos - 1:
                if destino.exists():
                    print(f"   AVISO_FUENTE {archivo}: falló la descarga ({error}); se usa la copia anterior")
                    return gzip.decompress(destino.read_bytes())
                raise
            time.sleep(pausa ** (intento + 1))


def archivo_grande(url, nombre):
    """V-Dem y CCP: se reusa la copia de fuentes_nuevas/crudos si existe; si no (o con REFRESCAR), se baja acá."""
    compartido, propio = CRUDOS_FUENTES_NUEVAS / nombre, CRUDOS / nombre
    if not REFRESCAR:
        for ruta in (propio, compartido):
            if ruta.exists():
                return ruta
    try:
        r = requests.get(url, headers=NAVEGADOR, timeout=(20, 600))
        r.raise_for_status()
        propio.parent.mkdir(parents=True, exist_ok=True)
        propio.write_bytes(r.content)
        return propio
    except requests.RequestException as error:
        for ruta in (propio, compartido):
            if ruta.exists():
                print(f"   AVISO_FUENTE {nombre}: falló la descarga ({error}); se usa la copia anterior")
                return ruta
        raise


# ---------------------------------------------------------------------------
# Lectores por fuente: cada uno recibe la variable de la matriz y devuelve iso3, anio, valor
# ---------------------------------------------------------------------------
_VDEM = None
_CACHE = {}  # tablas ya leídas en esta corrida


def leer_vdem(v):
    global _VDEM
    if _VDEM is None:
        import pyreadr
        d = pyreadr.read_r(archivo_grande(URL_VDEM, "vdem_v16.RData"))["vdem"]
        codigos = [x["codigo"] for x in mk.VARIABLES_DESCARGA if x["fuente"] == "VDEM"]
        d = d[["country_text_id", "year"] + codigos].rename(columns={"country_text_id": "iso3", "year": "anio"})
        d["anio"] = d.anio.astype(int)
        _VDEM = d[d.anio >= ANIO_INICIO]
    return _VDEM[["iso3", "anio", v["codigo"]]].rename(columns={v["codigo"]: "valor"})


_CCP = None


def _ccp_tabla():
    """CCP v5 país-año (desde 1960 para las ventanas de 10 y 30 años), con iso3 por el cruce de alianzas/."""
    global _CCP
    if _CCP is None:
        from extraer_alianzas_internacionales import COW_CCODE_ISO3, iso3_por_nombre
        with zipfile.ZipFile(archivo_grande(URL_CCP, "ccpcnc_v5.zip")) as z:
            d = pd.read_csv(io.BytesIO(z.read("ccpcnc_v5/ccpcnc/ccpcnc_v5.csv")), encoding="latin-1",
                            low_memory=False)
        d.columns = d.columns.str.lower()
        d = d[d.year >= 1960]
        mapa = {(cc, n): None if n in ("Abkhazia", "South Ossetia") else
                COW_CCODE_ISO3[cc] if cc in COW_CCODE_ISO3 else iso3_por_nombre(n)
                for cc, n in set(zip(d.cowcode, d.country))}
        d["iso3"] = [mapa[k] for k in zip(d.cowcode, d.country)]
        d["anio"] = d.year.astype(int)
        # el año en que cambia la constitución puede tener dos filas: queda la vigente al cierre
        _CCP = d.dropna(subset=["iso3"]).sort_values(["iso3", "anio"]).drop_duplicates(["iso3", "anio"], keep="last")
    return _CCP


def _columnas_ccp(codigo):
    """'INTERP_2|JUDCRTS_2' -> [interp_2, judcrts_2]; 'SUPNOM_1-7' -> [supnom_1..supnom_7]."""
    cols = []
    for parte in codigo.lower().split("|"):
        if "-" in parte:
            base, rango = parte.rsplit("_", 1)
            a, b = rango.split("-")
            cols += [f"{base}_{i}" for i in range(int(a), int(b) + 1)]
        else:
            cols.append(parte)
    return cols


def _mapear(serie, mapa):
    return serie.map(lambda x: mapa.get(x, pd.NA) if pd.notna(x) else pd.NA)


def _ventana(d, condicion, anios):
    """Cantidad de años con `condicion` en los últimos `anios` (incluye el actual), por país."""
    marca = condicion.astype(int)
    return (marca.groupby(d.iso3).rolling(anios, min_periods=1).sum().reset_index(level=0, drop=True))


def leer_ccp(v):
    d = _ccp_tabla()
    regla, cols = v["regla"], _columnas_ccp(v["codigo"])
    tipo = d.evnttype
    if regla == "edad":
        valor = d.anio - d.systyear
    elif regla == "enmienda":
        valor = tipo.isin([1, 6]).astype(int)
    elif regla == "enmiendas_10a":
        valor = _ventana(d, tipo.isin([1, 6]), 10)
    elif regla == "reemplazos_30a":
        valor = _ventana(d, tipo.isin([2, 3, 5]), 30)
    elif regla == "suspension":
        valor = (tipo == 7).astype(int)
    elif regla in ("alguno", "cuenta"):
        bloque = d[cols].where(d[cols].isin([0, 1]))  # 99 = pregunta no aplicable -> vacío
        valor = (bloque == 1).sum(axis=1) if regla == "cuenta" else (bloque == 1).any(axis=1).astype(int)
        valor = valor.where(bloque.notna().any(axis=1))
    else:
        mapas = {
            "si_no": {1: 1, 2: 0, 3: 0, 98: 0},
            "tratados": {1: 1, 2: 0, 3: 0, 90: 0, 98: 0, 99: 0},  # 99 = no menciona tratados
            "censura": {1: 1, 2: 0.5, 3: 0},
            "extradicion": {1: 1, 3: 1, 2: 0},
            "expropiacion": {1: 1, 2: 1, 3: 1, 4: 1, 90: 0, 98: 0},
            "procurador": {1: 1, 2: 1, 3: 1, 4: 1, 5: 1, 6: 0},
        }
        valor = _mapear(d[cols[0]], mapas[regla])
    return pd.DataFrame({"iso3": d.iso3, "anio": d.anio, "valor": pd.to_numeric(valor, errors="coerce")})


def leer_bm(v):
    codigo, fuente = v["codigo"], v.get("fuente_bm", 2)
    datos = json.loads(bajar(f"{URL_BM}/country/all/indicator/{codigo}", f"bm_{codigo}.json",
                             params={"format": "json", "per_page": 20000, "date": f"{ANIO_INICIO}:{ANIO_FIN}",
                                     "source": fuente}))
    assert len(datos) > 1 and datos[1], (codigo, datos[0])
    assert datos[0]["pages"] == 1, codigo
    filas = [((d["countryiso3code"] or d["country"]["id"]), int(d["date"]), d["value"], d["country"]["value"])
             for d in datos[1] if d["value"] is not None]
    d = pd.DataFrame(filas, columns=["iso3", "anio", "valor", "nombre"])
    # Doing Business relevó dos ciudades en 11 países (Brasil, EE. UU., China, India, México...): el API devuelve
    # también las filas de cada ciudad con el iso3 del país. Se queda la fila nacional.
    repetidas = d.duplicated(["iso3", "anio"], keep=False)
    if repetidas.any():
        nacional = _nombres_bm()
        d = d[~repetidas | (d.nombre == d.iso3.map(nacional))]
        assert not d.duplicated(["iso3", "anio"]).any(), (codigo, d[d.duplicated(["iso3", "anio"])].head())
    return d.drop(columns="nombre")


def _nombres_bm():
    """iso3 -> nombre del país en el API del Banco Mundial (para separar la fila nacional de las de ciudades)."""
    if "bm_paises" not in _CACHE:
        datos = json.loads(bajar(f"{URL_BM}/country", "bm_paises.json", params={"format": "json", "per_page": 400}))
        _CACHE["bm_paises"] = {p["id"]: p["name"] for p in datos[1]}
    return _CACHE["bm_paises"]


def leer_owid(v):
    d = pd.read_csv(io.BytesIO(bajar(URL_OWID.format(slug=v["codigo"]), f"owid_{v['codigo']}.csv")))
    col = v["columna_owid"]
    if col == "AUTO":  # la única columna de valores del gráfico
        resto = [c for c in d.columns if c not in ("entity", "code", "year", "owid_region")]
        assert len(resto) == 1, (v["codigo"], resto)
        col = resto[0]
    assert col in d.columns, (v["codigo"], col, list(d.columns))
    valor = d[col].map(v["categorias"]) if v.get("categorias") else pd.to_numeric(d[col], errors="coerce")
    if v.get("categorias"):
        sin_mapa = set(d[col].dropna()) - set(v["categorias"])
        assert not sin_mapa, (v["codigo"], sin_mapa)
    return pd.DataFrame({"iso3": d.code, "anio": d.year, "valor": valor})


# --- Fuentes habilitadas el 2026-12-20: WJP, OHCHR, CIADI y Open Budget Survey ---


def _primero_que_baje(urls, archivo):
    """Prueba URLs en orden (la edición más nueva primero) y guarda la primera que da un .xlsx válido.
    Sin REFRESCAR reusa la copia de crudos/; si ninguna URL responde, usa la copia y avisa."""
    destino = CRUDOS / f"{archivo}.gz"
    if destino.exists() and not REFRESCAR:
        return gzip.decompress(destino.read_bytes())
    for url in urls:
        try:
            r = requests.get(url, headers=NAVEGADOR, timeout=(20, 300))
        except requests.RequestException:
            continue
        if r.ok and r.content.startswith(b"PK"):
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(gzip.compress(r.content, 6))
            return r.content
    if destino.exists():
        print(f"   AVISO_FUENTE {archivo}: ninguna URL respondió; se usa la copia anterior")
        return gzip.decompress(destino.read_bytes())
    raise RuntimeError(f"{archivo}: ninguna URL respondió ({urls[0]} ...)")


def _wjp_tabla():
    if "wjp" not in _CACHE:
        urls = [URL_WJP.format(anio=a) for a in range(ANIO_FIN + 1, 2023, -1)]
        d = pd.read_excel(io.BytesIO(_primero_que_baje(urls, "wjp_historico.xlsx")), sheet_name="Historical Data")
        d = d.rename(columns={"Unnamed: 1": "edicion", "Unnamed: 3": "iso3"})
        d = d[d.edicion.astype(str) != "Year"]  # la primera fila repite los nombres largos
        # ediciones "2012-2013" y "2017-2018": se asigna el segundo año
        d["anio"] = d.edicion.astype(str).str[-4:].astype(int)
        _CACHE["wjp"] = d
    return _CACHE["wjp"]


def leer_wjp(v):
    d = _wjp_tabla()
    assert v["codigo"] in d.columns, v["codigo"]
    return pd.DataFrame({"iso3": d.iso3, "anio": d.anio, "valor": pd.to_numeric(d[v["codigo"]], errors="coerce")})


NUCLEO_OHCHR = {1, 3, 6, 7, 9, 10, 12, 13, 17}  # 9 tratados principales; el resto son protocolos


def _ohchr_partes():
    """Año en que cada país pasó a ser Estado parte de cada instrumento (país x tratado)."""
    if "ohchr" not in _CACHE:
        paises_ohchr = json.loads(bajar(URL_OHCHR + "GetCountries", "ohchr_paises.json"))
        rat = json.loads(bajar(URL_OHCHR + "GetCountryRatifications", "ohchr_ratificaciones.json"))
        iso = {p["Id"]: p["AreaId"] for p in paises_ohchr}
        filas = []
        for r in rat:
            anio = int(r["StatePartyDate"][-4:])  # fecha dd/mm/aaaa; 1753 = sin fecha (no es parte)
            if r["CountryStatus"] == 2 and anio > 1753:
                filas.append((iso[r["CountryId"]], r["RatificationId"], anio))
        _CACHE["ohchr"] = (sorted(set(iso.values())), pd.DataFrame(filas, columns=["iso3", "tratado", "desde"]))
        assert len(filas) > 2000, len(filas)
    return _CACHE["ohchr"]


def leer_ohchr(v):
    todos, partes = _ohchr_partes()
    if v["codigo"] == "NUCLEO":
        partes = partes[partes.tratado.isin(NUCLEO_OHCHR)]
    elif v["codigo"] != "TODOS":
        partes = partes[partes.tratado == int(v["codigo"])]
    anios = range(ANIO_INICIO, ANIO_FIN + 1)
    base = pd.MultiIndex.from_product([todos, anios], names=["iso3", "anio"]).to_frame(index=False)
    cruce = base.merge(partes, on="iso3", how="left")
    cruce["parte"] = (cruce.desde <= cruce.anio).astype(int)
    valor = cruce.groupby(["iso3", "anio"]).parte.sum()
    if v["codigo"] not in ("TODOS", "NUCLEO"):
        valor = valor.clip(upper=1)
    return valor.rename("valor").reset_index()


# Demandados del CIADI: nombres que pycountry no resuelve bien
CIADI_NOMBRES = {
    "Democratic Republic of the Congo": "COD", "Republic of Congo": "COG", "People's Republic of the Congo": "COG",
    "Republic of Korea": "KOR", "Republic of Kosovo": "XKX", "Republic of Turkey": "TUR",
    "Lao People's Democratic Republic": "LAO", "Macedonia, former Yugoslav Republic of": "MKD",
    "Co-operative Republic of Guyana": "GUY", "Commonwealth of Australia": "AUS",
    "Republic of the Union of Myanmar": "MMR", "Federation of St. Kitts and Nevis": "KNA",
    "People's Revolutionary Republic of Guinea": "GIN", "Republic of Trinidad & Tobago": "TTO",
    "People's Republic of China": "CHN", "Republic of Côte d'Ivoire": "CIV", "Republic of Türkiye": "TUR",
}
_PREFIJO_ESTADO = (r"^(the )?(Independent State|Democratic Socialist Republic|Socialist Republic|Kingdom|State|"
                   r"Federal Republic|Islamic Republic|Arab Republic|Bolivarian Republic|Plurinational State|"
                   r"Oriental Republic|Democratic Republic|Hashemite Kingdom|Sultanate|Principality|United Republic|"
                   r"People's Democratic Republic|People's Republic|Republic) of (the )?")


def _iso_demandado(nombre):
    """ISO3 del Estado demandado; None si el demandado es solo una empresa u otro ente."""
    import re
    from extraer_alianzas_internacionales import iso3_por_nombre
    nombre = " ".join(nombre.replace("’", "'").split())
    if nombre not in CIADI_NOMBRES:
        nombre = re.split(r" and |, ", nombre)[0]  # "Estado X and empresa estatal Y" -> el Estado
    if nombre in CIADI_NOMBRES:
        return CIADI_NOMBRES[nombre]
    return iso3_por_nombre(re.sub(_PREFIJO_ESTADO, "", nombre, flags=re.I))


def _ciadi_casos():
    if "ciadi" not in _CACHE:
        casos = json.loads(bajar(URL_CIADI, "ciadi_casos.json"))["data"]["GetAllCasesResult"]
        filas, sin_pais = [], {}
        for c in casos:
            fechas = [p.get("dateregistered") for p in c.get("caseproceedings") or [] if p.get("dateregistered")]
            if not fechas:
                continue
            anio = int(fechas[0].split()[0].split("/")[-1])  # m/d/aaaa hh:mm:ss
            iso = _iso_demandado(c["respondent"])
            if iso is None:
                sin_pais[c["respondent"]] = sin_pais.get(c["respondent"], 0) + 1
                continue
            filas.append((iso, anio))
        print(f"   CIADI: {len(filas)} casos con Estado demandado; {sum(sin_pais.values())} sin país "
              f"(empresas estatales u otros): {sorted(sin_pais)[:6]}...")
        assert len(filas) > 900, len(filas)
        _CACHE["ciadi"] = pd.DataFrame(filas, columns=["iso3", "anio"])
    return _CACHE["ciadi"]


def leer_ciadi(v):
    casos = _ciadi_casos()
    anios = range(1970, ANIO_FIN + 1)
    # ceros solo para los países del panel (no para territorios como Aruba o la Antártida)
    del_panel = pd.read_csv(MAESTRO, usecols=["iso3", "en_panel"], keep_default_na=False)
    del_panel = sorted(set(del_panel.loc[del_panel.en_panel.astype(str) == "1", "iso3"]) | set(casos.iso3))
    base = pd.MultiIndex.from_product([del_panel, anios], names=["iso3", "anio"])
    n = casos.groupby(["iso3", "anio"]).size().reindex(base, fill_value=0)
    if v["codigo"] == "DIEZ":
        n = n.groupby(level="iso3").transform(lambda s: s.rolling(10, min_periods=1).sum())
    return n.rename("valor").reset_index()


def _obs_tabla():
    if "obs" not in _CACHE:
        import re
        pagina = bajar(URL_OBS_PAGINA, "obs_pagina_descarga.html", cabeceras=CLIENTE).decode("utf-8", "ignore")
        enlaces = re.findall(r'href="([^"]*OBS_Full_Timeseries[^"]*\.xlsx)"', pagina)
        assert enlaces, "no se encontró el archivo de la serie completa en la página de descarga del OBS"
        url = enlaces[0] if enlaces[0].startswith("http") else "https:" + enlaces[0]
        d = pd.read_excel(io.BytesIO(bajar(url, "obs_serie_completa.xlsx", cabeceras=CLIENTE)),
                          sheet_name="OBS_Data_AllYears",
                          header=3)
        _CACHE["obs"] = d.rename(columns={"ISO": "iso3", "Year": "anio"})
    return _CACHE["obs"]


def leer_obs(v):
    d = _obs_tabla()
    assert v["codigo"] in d.columns, (v["codigo"], list(d.columns)[:12])
    return pd.DataFrame({"iso3": d.iso3, "anio": pd.to_numeric(d.anio, errors="coerce"),
                         "valor": pd.to_numeric(d[v["codigo"]], errors="coerce")})


LECTORES = {"VDEM": leer_vdem, "CCP": leer_ccp, "BM": leer_bm, "OWID": leer_owid, "WJP": leer_wjp,
            "OHCHR": leer_ohchr, "CIADI": leer_ciadi, "OBS": leer_obs}
ENTERAS = ("es_", "n_", "edad_constitucion_anios", "enmiendas_", "reemplazos_", "patentes_", "victimas_")


# ---------------------------------------------------------------------------
# Armado de las tablas
# ---------------------------------------------------------------------------
def bajar_todo():
    validos = paises()
    columnas = [v["columna"] for v in mk.VARIABLES_DESCARGA]
    assert len(columnas) == len(set(columnas)), "columna repetida en la matriz"
    if PANEL.exists():  # que ninguna columna nueva pise una que el panel ya tiene de otro paso
        propias = set()
        for archivo in mk.ARCHIVO_TABLA.values():
            if (DATOS / archivo).exists():
                propias |= set(pd.read_csv(DATOS / archivo, nrows=0).columns)
        choque = (set(columnas) & set(pd.read_csv(PANEL, nrows=0).columns)) - propias
        assert not choque, f"columnas que ya existen en el panel: {sorted(choque)}"
    largo = []
    for v in mk.VARIABLES_DESCARGA:
        d = LECTORES[v["fuente"]](v)
        d = d[d.iso3.isin(validos) & d.anio.between(ANIO_INICIO, ANIO_FIN)].dropna()
        d = d.drop_duplicates(["iso3", "anio"])
        d["tabla"], d["variable"] = v["tabla"], v["columna"]
        largo.append(d)
        print(f"   {v['fuente']:<5}{v['codigo'][:34]:<35}{v['columna'][:52]:<53}{d.iso3.nunique():>4} países "
              f"{d.anio.min() if len(d) else '-'}-{d.anio.max() if len(d) else '-'}")
        assert len(d), f"{v['columna']}: sin datos"
    largo = pd.concat(largo, ignore_index=True)

    DATOS.mkdir(parents=True, exist_ok=True)
    for tabla, archivo in mk.ARCHIVO_TABLA.items():
        cols = [v["columna"] for v in mk.VARIABLES_DESCARGA if v["tabla"] == tabla]
        g = largo[largo.tabla == tabla]
        ancho = g.pivot_table(index=["iso3", "anio"], columns="variable", values="valor", aggfunc="first")
        ancho = ancho.reset_index()
        ancho.columns.name = None
        ancho = ancho[["iso3", "anio"] + [c for c in cols if c in ancho]].sort_values(["iso3", "anio"])
        for c in ancho.columns:
            if c.startswith(ENTERAS):
                ancho[c] = ancho[c].round().astype("Int64")
        assert not ancho.duplicated(["iso3", "anio"]).any(), tabla
        ancho.to_csv(DATOS / archivo, index=False)
        print(f"   -> {archivo}: {len(ancho):,} filas, {ancho.iso3.nunique()} países, "
              f"{ancho.anio.min()}-{ancho.anio.max()}, {len(ancho.columns) - 2} columnas")
    return largo


def cobertura(largo=None):
    """Por variable: países con dato, primer y último año, y países con dato en los últimos 6 años."""
    if largo is None:
        partes = []
        for archivo in mk.ARCHIVO_TABLA.values():
            d = pd.read_csv(DATOS / archivo, keep_default_na=False, na_values=[""])
            partes.append(d.melt(["iso3", "anio"], var_name="variable", value_name="valor").dropna())
        largo = pd.concat(partes)
    reciente = ANIO_FIN - 6
    g = largo.groupby("variable")
    return pd.DataFrame({
        "paises_con_dato": g.iso3.nunique(),
        "primer_anio": g.anio.min(),
        "ultimo_anio": g.anio.max(),
        "paises_dato_reciente": largo[largo.anio >= reciente].groupby("variable").iso3.nunique(),
    }).fillna({"paises_dato_reciente": 0}).astype("Int64")


def main():
    CRUDOS.mkdir(parents=True, exist_ok=True)
    pasos = sys.argv[1:] or ["datos", "matriz"]
    largo = None
    if "datos" in pasos:
        print("== Descarga (V-Dem, CCP, Banco Mundial, Our World in Data)")
        largo = bajar_todo()
    if "matriz" in pasos:
        print("== Matriz maestra de los 30 KPI")
        panel_cols = set(pd.read_csv(PANEL, nrows=0).columns) if PANEL.exists() else set()
        mk.escribir_matriz(AQUI, cobertura(largo), panel_cols)


if __name__ == "__main__":
    main()
