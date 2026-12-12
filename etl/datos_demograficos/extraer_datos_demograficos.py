"""
DATOS DEMOGRÁFICOS Y DE BIENESTAR DEL DOCUMENTO "demographics" (diciembre 2026), por país y año.

La usuaria pasó una lista de ideas. Lo que el proyecto YA tenía no se vuelve a bajar:
  PIB (pib_usd, pib_pc_ppp), esperanza de vida, mortalidad infantil (< 1 año), kilómetros de
  subte (metro_ciudades/) y % del PIB mundial del G7 (pib_grupos/).

Lo nuevo, una tabla por tema (todas con clave iso3 + anio):
  pais_demografia_anual.csv          crecimiento de la población, natalidad, mortalidad general,
                                     fecundidad, esperanza de vida por sexo, supervivencia hasta los
                                     65, mortalidad de menores de 5 y neonatal (Banco Mundial)
  pais_ingreso_crecimiento_anual.csv crecimiento del PIB y del PIB per cápita, ingreso nacional
                                     per cápita, consumo de los hogares per cápita (Banco Mundial) e
                                     ingreso/consumo medio y mediano de las encuestas (Banco Mundial PIP)
  pais_sindicatos_anual.csv          afiliación sindical, cobertura de la negociación colectiva (2000-2020,
                                     la OIT no publicó años más nuevos) e incumplimiento de la libertad
                                     sindical, ODS 8.8.2 (2015 en adelante) (OIT)
  pais_consumo_bienes_anual.csv      suscripciones de celular (Banco Mundial/UIT) e importaciones de
                                     autos y de teléfonos celulares en US$ y unidades (UN Comtrade)
  pais_farmacia_anual.csv            farmacéuticos por 10.000 hab. y total (OMS, cuentas de personal de salud)
  pais_conflictos_anual.csv          conflictos armados en curso en el país, por tipo, y muertes
                                     (UCDP, Uppsala, vía Our World in Data)
  pais_multimillonarios_anual.csv    multimillonarios de Forbes por país de ciudadanía
                                     (Wikipedia, "List of countries by number of billionaires")

Lo que NO se pudo sumar:
  - Relación de sueldo CEO / trabajador: la serie conocida (20 a 1 en 1965, ~300 a 1 hoy) es del
    Economic Policy Institute y solo para Estados Unidos; www.epi.org está bloqueado en la red del
    entorno. Habilitarlo y sumar el paso.
  - Distancia promedio a una farmacia: ninguna fuente abierta la publica por país. Se usa como
    aproximación la densidad de farmacéuticos (OMS).

Cómo ejecutarlo (desde la carpeta etl/, después de maestros/):
    python datos_demograficos/extraer_datos_demograficos.py            # todo
    python datos_demograficos/extraer_datos_demograficos.py oit owid   # solo esos pasos

Cada descarga se guarda en crudos/. Con ETL_REFRESCAR=1 (lo pone actualizar_mensual.py) se vuelve a
bajar todo; sin eso se reusa lo bajado. Si una fuente falla y hay copia, se usa la copia y se avisa.
Después correr paso3_dimensiones_nuevas.py (suma estas columnas al panel) y el modelo unificado.
"""

import io
import json
import os
import sys
import time
from datetime import date
from pathlib import Path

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
NAVEGADOR = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                           "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"}
UA_WIKI = {"User-Agent": "word-data-etl/1.0 (proyecto de datos abiertos; python-requests)"}

URL_BM = "https://api.worldbank.org/v2"
URL_PIP = "https://api.worldbank.org/pip/v1/pip"
URL_OIT = "https://rplumber.ilo.org/data/indicator/"
URL_OMS = "https://ghoapi.azureedge.net/api"
URL_COMTRADE = "https://comtradeapi.un.org/public/v1/preview/C/A/HS"
URL_COMTRADE_REPORTEROS = "https://comtradeapi.un.org/files/v1/app/reference/Reporters.json"
URL_OWID = "https://ourworldindata.org/grapher/{slug}.csv?v=1&csvType=full&useColumnShortNames=true"
URL_WIKI_MULTIMILLONARIOS = "https://en.wikipedia.org/wiki/List_of_countries_by_number_of_billionaires"
# para chequear_fuentes.py (devuelve JSON; la página en sí es HTML y el chequeo la tomaría por error)
URL_WIKI_REVISION = ("https://en.wikipedia.org/w/api.php?action=parse&page=List_of_countries_by_number_of_billionaires"
                     "&prop=revid&format=json")

# Banco Mundial: código -> (columna, tabla)
INDICADORES_BM = {
    "SP.POP.GROW": ("crecimiento_poblacion_pct", "demografia"),
    "SP.DYN.CBRT.IN": ("natalidad_x1000", "demografia"),
    "SP.DYN.CDRT.IN": ("mortalidad_general_x1000", "demografia"),
    "SP.DYN.TFRT.IN": ("fecundidad_hijos_por_mujer", "demografia"),
    "SP.DYN.LE00.MA.IN": ("esperanza_vida_hombres_anios", "demografia"),
    "SP.DYN.LE00.FE.IN": ("esperanza_vida_mujeres_anios", "demografia"),
    "SP.DYN.TO65.MA.ZS": ("supervivencia_hasta_65_hombres_pct", "demografia"),
    "SP.DYN.TO65.FE.ZS": ("supervivencia_hasta_65_mujeres_pct", "demografia"),
    "SH.DYN.MORT": ("mortalidad_menores_5_por_1000_nacidos", "demografia"),
    "SH.DYN.NMRT": ("mortalidad_neonatal_por_1000_nacidos", "demografia"),
    "NY.GDP.MKTP.KD.ZG": ("crecimiento_pib_pct", "ingreso"),
    "NY.GDP.PCAP.KD.ZG": ("crecimiento_pib_pc_pct", "ingreso"),
    "NY.GNP.PCAP.CD": ("ingreso_nacional_pc_atlas_usd", "ingreso"),
    "NY.GNP.PCAP.PP.CD": ("ingreso_nacional_pc_ppa", "ingreso"),
    "NE.CON.PRVT.PC.KD": ("consumo_hogares_pc_usd_constantes_2015", "ingreso"),
    "IT.CEL.SETS.P2": ("suscripciones_celular_x100_hab", "consumo"),
}
# OIT (ILOSTAT): indicador -> columna
INDICADORES_OIT = {
    "ILR_TUMT_NOC_RT_A": "afiliacion_sindical_pct",
    "ILR_CBCT_NOC_RT_A": "cobertura_negociacion_colectiva_pct",
    # ODS 8.8.2: incumplimiento de la libertad sindical y la negociación colectiva (0 = pleno respeto, 10 = peor)
    "SDG_0882_NOC_RT_A": "incumplimiento_libertad_sindical_0_10",
}
# OMS (cuentas nacionales de personal de salud)
INDICADORES_OMS = {"HWF_0014": "farmaceuticos_cada_10000_hab", "HWF_0015": "farmaceuticos_total"}
# Comtrade: autos de pasajeros (HS 8703, igual en todas las versiones del SA) y teléfonos para redes
# celulares (851712 en SA 2007-2017; desde SA 2022 se abre en 851713 smartphones y 851714 los demás).
# Antes de 2007 los celulares estaban mezclados con radios (852520): la serie empieza en 2007.
PRODUCTOS_COMTRADE = {"autos": ("8703", ANIO_INICIO), "celulares": ("851712,851713,851714", 2007)}
UNIDADES_ITEMS = 5  # qtyUnitCode de Comtrade para "número de artículos"
# UCDP vía OWID: columna corta -> nuestra columna. Cada conflicto cuenta en el país donde ocurrió.
CONFLICTOS_OWID = {
    "number_ongoing_conflicts__conflict_type_interstate": "n_conflictos_interestatales",
    "number_ongoing_conflicts__conflict_type_intrastate": "n_conflictos_intraestatales",
    "number_ongoing_conflicts__conflict_type_extrasystemic": "n_conflictos_extrasistemicos",
    "number_ongoing_conflicts__conflict_type_non_state_conflict": "n_conflictos_no_estatales",
    "number_ongoing_conflicts__conflict_type_one_sided_violence": "n_violencia_unilateral",
}
MUERTES_OWID = {"number_deaths_ongoing_conflicts__conflict_type_all": "muertes_conflictos_armados"}
# Nombres de Wikipedia que no coinciden con nombre_en del maestro
WIKI_A_ISO3 = {
    "United States": "USA", "Russia": "RUS", "South Korea": "KOR", "Taiwan": "TWN", "Hong Kong": "HKG",
    "Czech Republic": "CZE", "Czechia": "CZE", "Turkey": "TUR", "Vietnam": "VNM", "Egypt": "EGY",
    "Venezuela": "VEN", "Iran": "IRN", "Slovakia": "SVK", "Macau": "MAC", "Macao": "MAC",
    "Eswatini": "SWZ", "Ivory Coast": "CIV", "Côte d'Ivoire": "CIV", "Kyrgyzstan": "KGZ",
    "Georgia (country)": "GEO", "Republic of Ireland": "IRL", "Saint Kitts and Nevis": "KNA",
    "Guernsey": "GGY", "Monaco": "MCO", "Liechtenstein": "LIE", "Cyprus": "CYP", "Bahamas": "BHS",
    "The Bahamas": "BHS", "Laos": "LAO", "North Korea": "PRK", "Syria": "SYR", "Brunei": "BRN",
    "Tanzania": "TZA", "Moldova": "MDA", "DR Congo": "COD", "Republic of the Congo": "COG",
    "Palestine": "PSE", "State of Palestine": "PSE", "Micronesia": "FSM", "Bolivia": "BOL",
}


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def paises():
    return set(pd.read_csv(MAESTRO, usecols=["iso3"]).iso3)


def bajar(url, archivo, params=None, cabeceras=None, intentos=4, pausa=2):
    """Baja url a crudos/archivo (o reusa la copia si no hay que refrescar) y devuelve los bytes."""
    destino = CRUDOS / archivo
    if destino.exists() and not REFRESCAR:
        return destino.read_bytes()
    for intento in range(intentos):
        try:
            r = requests.get(url, params=params, headers=cabeceras or NAVEGADOR, timeout=300)
            if r.status_code in (403, 429) and "quota" in r.text.lower() and intento < intentos - 1:
                print(f"   cupo agotado, espero 3 min ({archivo})")
                time.sleep(180)
                continue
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
            time.sleep(pausa ** (intento + 1))


def guardar(tabla, nombre, enteras=()):
    tabla = tabla.sort_values(["iso3", "anio"]).reset_index(drop=True)
    assert not tabla.duplicated(["iso3", "anio"]).any(), nombre
    for c in enteras:
        if c in tabla:
            tabla[c] = tabla[c].round().astype("Int64")
    DATOS.mkdir(parents=True, exist_ok=True)
    tabla.to_csv(DATOS / nombre, index=False)
    cols = [c for c in tabla.columns if c not in ("iso3", "anio")]
    print(f"   -> {nombre}: {len(tabla):,} filas, {tabla.iso3.nunique()} países, "
          f"{tabla.anio.min()}-{tabla.anio.max()}, {len(cols)} columnas")
    return tabla


# ---------------------------------------------------------------------------
# 1. Banco Mundial (indicadores) y PIP (encuestas de hogares)
# ---------------------------------------------------------------------------
def banco_mundial():
    validos = paises()
    filas = []
    for codigo, (columna, tema) in INDICADORES_BM.items():
        datos = json.loads(bajar(f"{URL_BM}/country/all/indicator/{codigo}", f"bm_{codigo}.json",
                                 params={"format": "json", "per_page": 20000,
                                         "date": f"{ANIO_INICIO}:{ANIO_FIN}"}))
        assert len(datos) > 1 and datos[1], (codigo, datos[0])
        assert datos[0]["pages"] == 1, codigo
        for d in datos[1]:
            if d["value"] is not None and d["countryiso3code"] in validos:
                filas.append((d["countryiso3code"], int(d["date"]), tema, columna, d["value"]))
        print(f"   {codigo:<20} {columna}")
    largo = pd.DataFrame(filas, columns=["iso3", "anio", "tema", "variable", "valor"])
    tablas = {}
    for tema, grupo in largo.groupby("tema"):
        cols = [c for c, t in INDICADORES_BM.values() if t == tema]
        ancho = grupo.pivot_table(index=["iso3", "anio"], columns="variable", values="valor").reset_index()
        ancho.columns.name = None
        tablas[tema] = ancho[["iso3", "anio"] + [c for c in cols if c in ancho]]
    return tablas


def pip():
    """Ingreso (o consumo) medio y mediano por persona y por día, en US$ PPA de 2021, de las encuestas.

    Un país-año puede tener varias filas: nacional/urbana/rural (Argentina solo tiene urbana) o ingreso y
    consumo. Se elige nacional > urbana > rural y, si hay dos, ingreso antes que consumo.
    """
    datos = json.loads(bajar(URL_PIP, "pip_todos.json",
                             params={"country": "all", "year": "all", "povline": 3.0, "ppp_version": 2021,
                                     "fill_gaps": "false", "format": "json"}))
    d = pd.DataFrame(datos)
    d = d[d.country_code.isin(paises())]
    d["_nivel"] = d.reporting_level.map({"national": 0, "urban": 1, "rural": 2})
    d["_tipo"] = d.welfare_type.map({"income": 0, "consumption": 1})
    d = d.sort_values(["country_code", "reporting_year", "_nivel", "_tipo"]).drop_duplicates(
        ["country_code", "reporting_year"])
    return pd.DataFrame({
        "iso3": d.country_code, "anio": d.reporting_year.astype(int),
        "ingreso_medio_encuesta_ppa_dia": d["mean"], "ingreso_mediano_encuesta_ppa_dia": d["median"],
        "encuesta_mide": d.welfare_type.map({"income": "ingreso", "consumption": "consumo"}),
        "encuesta_cobertura": d.reporting_level.map({"national": "nacional", "urban": "urbana", "rural": "rural"}),
    })


# ---------------------------------------------------------------------------
# 2. OIT: sindicatos
# ---------------------------------------------------------------------------
def oit():
    validos, tabla = paises(), None
    for codigo, columna in INDICADORES_OIT.items():
        d = pd.read_csv(io.BytesIO(bajar(URL_OIT, f"oit_{codigo}.csv",
                                         params={"id": codigo, "type": "code", "format": ".csv"})))
        d["iso3"] = d.ref_area.replace({"KOS": "XKX"})
        d = d[d.iso3.isin(validos)]
        # Si un país-año tiene dos fuentes, ILOSTAT las lista a las dos: queda la primera que publica
        d = d.drop_duplicates(["iso3", "time"])[["iso3", "time", "obs_value"]]
        d = d.rename(columns={"time": "anio", "obs_value": columna})
        tabla = d if tabla is None else tabla.merge(d, on=["iso3", "anio"], how="outer")
        print(f"   {codigo:<20} {columna}: {d.iso3.nunique()} países")
    return guardar(tabla, "pais_sindicatos_anual.csv")


# ---------------------------------------------------------------------------
# 3. OMS: farmacéuticos
# ---------------------------------------------------------------------------
def oms():
    validos, tabla = paises(), None
    for codigo, columna in INDICADORES_OMS.items():
        filas = json.loads(bajar(f"{URL_OMS}/{codigo}", f"oms_{codigo}.json"))["value"]
        d = pd.DataFrame(filas)
        d = d[(d.SpatialDimType == "COUNTRY") & d.SpatialDim.isin(validos)]
        d = pd.DataFrame({"iso3": d.SpatialDim, "anio": d.TimeDim.astype(int), columna: d.NumericValue})
        d = d.dropna().drop_duplicates(["iso3", "anio"])
        tabla = d if tabla is None else tabla.merge(d, on=["iso3", "anio"], how="outer")
        print(f"   {codigo:<20} {columna}: {d.iso3.nunique()} países")
    return guardar(tabla, "pais_farmacia_anual.csv", enteras=["farmaceuticos_total"])


# ---------------------------------------------------------------------------
# 4. Comtrade: autos y celulares importados (aproximación al mercado de consumo)
# ---------------------------------------------------------------------------
def comtrade():
    reporteros = json.loads(bajar(URL_COMTRADE_REPORTEROS, "comtrade_reporteros.json"))["results"]
    iso = {r.get("reporterCode", r.get("PartnerCode")): r.get("reporterCodeIsoAlpha3", r.get("PartnerCodeIsoAlpha3"))
           for r in reporteros if not r["isGroup"]}
    validos, filas = paises(), []
    for producto, (codigos, desde) in PRODUCTOS_COMTRADE.items():
        for anio in range(desde, ANIO_FIN):
            ya_estaba = (CRUDOS / f"comtrade/{producto}_{anio}_M.json").exists() and not REFRESCAR
            cuerpo = json.loads(bajar(URL_COMTRADE, f"comtrade/{producto}_{anio}_M.json", pausa=4,
                                      params={"period": anio, "cmdCode": codigos, "flowCode": "M",
                                              "partnerCode": 0, "partner2Code": 0, "customsCode": "C00",
                                              "motCode": 0}))
            assert not cuerpo.get("error"), cuerpo.get("error")
            datos = cuerpo["data"]
            assert len(datos) < 500, (producto, anio)  # tope de la API pública: faltarían países
            for f in datos:
                unidades = f["qty"] if f.get("qtyUnitCode") == UNIDADES_ITEMS and f.get("qty") else None
                filas.append({"iso3": iso.get(f["reporterCode"]), "anio": anio, "producto": producto,
                              "usd": f["primaryValue"], "unidades": unidades})
            if not ya_estaba:
                time.sleep(2)  # la API pública limita la frecuencia de pedidos
    d = pd.DataFrame(filas)
    d = d[d.iso3.isin(validos)]
    # celulares: se suman 851712/851713/851714 (un país informa en una sola versión del SA por año).
    # min_count=1: si ninguna fila trae unidades, queda vacío y no 0
    d = d.groupby(["iso3", "anio", "producto"]).agg(usd=("usd", "sum"),
                                                     unidades=("unidades", lambda s: s.sum(min_count=1)))
    ancho = d.unstack("producto")
    ancho.columns = [f"importaciones_{p}_{m}" for m, p in ancho.columns]
    ancho = ancho.reset_index()
    orden = ["importaciones_autos_usd", "importaciones_autos_unidades",
             "importaciones_celulares_usd", "importaciones_celulares_unidades"]
    return ancho[["iso3", "anio"] + [c for c in orden if c in ancho]]


def consumo_bienes(bm):
    tabla = bm["consumo"]
    try:
        tabla = tabla.merge(comtrade(), on=["iso3", "anio"], how="outer")
    except (requests.RequestException, AssertionError, KeyError) as error:
        anterior = DATOS / "pais_consumo_bienes_anual.csv"
        if not anterior.exists():
            raise
        print(f"   AVISO_FUENTE Comtrade: {error}; se conservan las columnas de Comtrade anteriores")
        viejo = pd.read_csv(anterior)
        tabla = tabla.merge(viejo[[c for c in viejo.columns if c.startswith("importaciones_") or
                                   c in ("iso3", "anio")]], on=["iso3", "anio"], how="outer")
    return guardar(tabla, "pais_consumo_bienes_anual.csv",
                   enteras=["importaciones_autos_unidades", "importaciones_celulares_unidades"])


# ---------------------------------------------------------------------------
# 5. UCDP vía Our World in Data: conflictos armados y muertes
# ---------------------------------------------------------------------------
def owid():
    validos = paises()
    partes = []
    for slug, columnas in [("number-of-armed-conflicts", CONFLICTOS_OWID),
                           ("countries-in-conflict-data", MUERTES_OWID)]:
        d = pd.read_csv(io.BytesIO(bajar(URL_OWID.format(slug=slug), f"owid_{slug}.csv")))
        faltan = set(columnas) - set(d.columns)
        assert not faltan, (slug, faltan)
        d = d[d.code.isin(validos)].rename(columns={"code": "iso3", "year": "anio"} | columnas)
        partes.append(d[["iso3", "anio"] + list(columnas.values())])
    tabla = partes[0].merge(partes[1], on=["iso3", "anio"], how="outer")
    return guardar(tabla, "pais_conflictos_anual.csv",
                   enteras=list(CONFLICTOS_OWID.values()) + list(MUERTES_OWID.values()))


# ---------------------------------------------------------------------------
# 6. Wikipedia: multimillonarios de Forbes por país
# ---------------------------------------------------------------------------
def multimillonarios():
    """La página trae los dos últimos años de la lista de Forbes. Cada corrida suma los años nuevos y
    conserva los que ya estaban en datos/ (la página va borrando los viejos)."""
    html = bajar(URL_WIKI_MULTIMILLONARIOS, "wikipedia_multimillonarios.html", cabeceras=UA_WIKI).decode()
    tablas = pd.read_html(io.StringIO(html))
    principal = next(t for t in tablas if isinstance(t.columns, pd.MultiIndex)
                     and any(a == "Billionaires" and str(b).isdigit() for a, b in t.columns))
    pais_col = next(c for c in principal.columns if c[0].startswith("Country"))
    anios = [c for c in principal.columns if c[0] == "Billionaires" and str(c[1]).isdigit()]
    nombres = principal[pais_col].astype(str).str.replace(r"\[.*?\]", "", regex=True).str.strip()
    m = pd.read_csv(MAESTRO, usecols=["iso3", "nombre_en"])
    a_iso = dict(zip(m.nombre_en, m.iso3)) | WIKI_A_ISO3
    iso3 = nombres.map(a_iso)
    sin = sorted(set(nombres[iso3.isna()]) - {"World"})
    assert not sin, f"Países de Wikipedia sin código: {sin} (sumarlos a WIKI_A_ISO3)"
    filas = [{"iso3": i, "anio": int(c[1]), "multimillonarios_forbes": pd.to_numeric(v, errors="coerce")}
             for c in anios for i, v in zip(iso3, principal[c]) if isinstance(i, str)]
    nuevo = pd.DataFrame(filas).dropna()
    anterior = DATOS / "pais_multimillonarios_anual.csv"
    if anterior.exists():
        viejo = pd.read_csv(anterior)
        nuevo = pd.concat([viejo[~viejo.anio.isin(nuevo.anio)], nuevo])
    return guardar(nuevo, "pais_multimillonarios_anual.csv", enteras=["multimillonarios_forbes"])


# ---------------------------------------------------------------------------
def demografia_e_ingreso():
    bm = banco_mundial()
    guardar(bm["demografia"], "pais_demografia_anual.csv")
    ingreso = bm["ingreso"].merge(pip(), on=["iso3", "anio"], how="outer")
    guardar(ingreso, "pais_ingreso_crecimiento_anual.csv")
    consumo_bienes(bm)


PASOS = {"banco_mundial": demografia_e_ingreso, "oit": oit, "oms": oms, "owid": owid,
         "multimillonarios": multimillonarios}


def main():
    CRUDOS.mkdir(parents=True, exist_ok=True)
    for nombre in sys.argv[1:] or list(PASOS):
        print(f"== {nombre}")
        PASOS[nombre]()


if __name__ == "__main__":
    main()
