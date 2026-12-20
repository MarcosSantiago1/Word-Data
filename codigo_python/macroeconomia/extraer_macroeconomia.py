"""
MACROECONOMÍA: datos de los 30 KPI macroeconómicos que pidió la usuaria (diciembre 2026), por país y año.

La matriz maestra (qué mide cada KPI, por qué importa, umbrales, cruces, fuentes, vacíos) está en matriz_macro.py
y la escribe este mismo script en MATRIZ_MAESTRA_30_KPI_MACRO.md, matriz_maestra_30_kpi_macro.csv/.xlsx y
variables_kpi_macro.csv. Acá se bajan los datos, se calculan los derivados, el semáforo y la regla de oro.

Lo que el proyecto YA tenía no se vuelve a bajar (la matriz lo nombra por su columna): PIB per cápita PPA,
crecimiento, I+D, internet, deuda del gobierno central, intereses/ingresos, EMBI, reservas, deuda externa de corto
plazo, dependencia y fecundidad, Gini y Palma del Banco Mundial, salario, WGI y V-Dem. Lo jurídico (V-Dem completo,
Doing Business judicial) lo baja estado_derecho/ y el comercio transfronterizo del Doing Business logistica_excom/.

Tablas nuevas (clave iso3 + anio), en datos/:
  pais_macro_actividad_anual.csv             KPI 1-5: crecimiento per cápita PPA, PTF (PWT), FBCF, ahorro, stock de
                                             capital, brecha de producto (FMI y filtro HP), manufactura, alta
                                             tecnología, diversificación de exportaciones (Theil)
  pais_macro_monetario_financiero_anual.csv  KPI 6-10: inflación general y subyacente (OCDE), tasa de política, tasa
                                             real ex ante, crédito privado y su brecha (HP una cola), mora y capital
                                             bancario (FMI FSI)
  pais_macro_fiscal_anual.csv                KPI 11-15: deuda bruta y neta, resultados total, primario, estructural y
                                             cíclicamente ajustado, intereses, r − g, superávit estabilizador,
                                             necesidades de financiamiento (aprox.), rigidez del gasto
  pais_macro_externo_anual.csv               KPI 16-20: cuenta corriente, IED y cartera netas, balance básico, HHI de
                                             socios, términos de intercambio, Guidotti-Greenspan, TCRE y su
                                             desalineación, posición de inversión internacional
  pais_macro_laboral_social_anual.csv        KPI 21-25: informalidad, subempleo, desempleo, participación salarial,
                                             Gini de mercado y disponible (OCDE), salario real, vivienda, HCI, PISA
  pais_macro_institucional_riesgo_anual.csv  KPI 26-30: percentiles WGI, independencia del banco central (FMI MPFT),
                                             Doing Business (empresa, permisos, impuestos), malestar social (FMI RSUI),
                                             dependencia energética y de alimentos, ND-GAIN, índice de exposición
  pais_macro_proyecciones_fmi_anual.csv      proyecciones del FMI WEO (años posteriores al último dato real); no va
                                             al panel
  semaforo_kpi_macro.csv                     último dato (desde 2015) de cada regla del semáforo y su estado
  test_rapido_regla_de_oro.csv               las tres preguntas de la regla de oro por país

Fuentes (todas abiertas, sin clave): FMI (api.imf.org, SDMX), Banco Mundial (api.worldbank.org), OCDE
(sdmx.oecd.org), OIT ILOSTAT (rplumber.ilo.org) y Our World in Data (Penn World Table).

Cómo ejecutarlo (desde la carpeta etl/, después de maestros/, del paso 2 y de fuentes_nuevas/, datos_demograficos/ y
demografia_poblacional/, porque lee salario, WGI, Gini, fecundidad y dependencia):
    python macroeconomia/extraer_macroeconomia.py           # todo
    python macroeconomia/extraer_macroeconomia.py matriz    # solo reescribe la matriz

Cada descarga se guarda comprimida en crudos/ (no se sube a GitHub). Con ETL_REFRESCAR=1 (lo pone
actualizar_mensual.py) se vuelve a bajar todo; sin eso se reusa lo bajado. Si una fuente falla y hay copia, se usa la
copia y se avisa. Después correr paso3_dimensiones_nuevas.py (suma estas columnas al panel) y el modelo unificado.
"""

import gzip
import io
import json
import os
import re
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
PANEL = ETL / "datos_procesados" / "paises_anual.csv"
sys.path.insert(0, str(AQUI))

import matriz_macro as mm  # noqa: E402

REFRESCAR = os.environ.get("ETL_REFRESCAR") == "1"
ANIO_INICIO = 2000
ANIO_FIN = date.today().year
ANIO_SEMAFORO = 2015  # el semáforo solo usa datos de este año en adelante
NAVEGADOR = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                           "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"}

URL_FMI = "https://api.imf.org/external/sdmx/2.1/data/{flujo},latest/{clave}"
CSV_SDMX = {"Accept": "application/vnd.sdmx.data+csv;version=1.0.0"}
URL_BM = "https://api.worldbank.org/v2/country/all/indicator/{codigo}"
URL_OCDE = "https://sdmx.oecd.org/public/rest/data/{codigo}"
URL_OIT = "https://rplumber.ilo.org/data/indicator/"
URL_OWID = "https://ourworldindata.org/grapher/{slug}.csv?v=1&csvType=full&useColumnShortNames=true"

TABLAS = list(mm.TABLA_DIMENSION.values())


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def maestro():
    return pd.read_csv(MAESTRO, keep_default_na=False, usecols=["iso3", "nombre_es", "nivel_ingreso_bm"])


def bajar(url, archivo, params=None, headers=None, intentos=4, pausa=2):
    """Baja url a crudos/archivo.gz (o reusa la copia si no hay que refrescar) y devuelve los bytes."""
    destino = CRUDOS / f"{archivo}.gz"
    if destino.exists() and not REFRESCAR:
        return gzip.decompress(destino.read_bytes())
    for intento in range(intentos):
        try:
            r = requests.get(url, params=params, headers={**NAVEGADOR, **(headers or {})}, timeout=(20, 300))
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


def _archivo(texto):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", texto).strip("_")[:120]


# ---------------------------------------------------------------------------
# Lectores: cada uno devuelve un DataFrame iso3, anio, valor (IMTS devuelve además socio)
# ---------------------------------------------------------------------------
def fmi_crudo(codigo, desde):
    flujo, clave = codigo.split("/", 1)
    datos = bajar(URL_FMI.format(flujo=flujo, clave=clave), f"fmi_{_archivo(codigo)}.csv",
                  params={"detail": "dataonly", "startPeriod": str(desde)}, headers=CSV_SDMX)
    d = pd.read_csv(io.BytesIO(datos), low_memory=False)
    return d.dropna(subset=["OBS_VALUE"])


def leer_fmi(v):
    desde = v["desde"] or ANIO_INICIO - 1
    d = fmi_crudo(v["codigo"], desde)
    periodo = d.TIME_PERIOD.astype(str)
    if v["codigo"].endswith(".M"):  # mensual (RSUI): promedio del año para el índice, suma para eventos
        d = d.assign(anio=periodo.str[:4].astype(int))
        agg = "sum" if "EVENT" in v["codigo"] else "mean"
        meses = d.groupby(["COUNTRY", "anio"]).OBS_VALUE.count()
        d = d.groupby(["COUNTRY", "anio"]).OBS_VALUE.agg(agg)[meses == 12].reset_index()  # solo años completos
    else:
        d = d.assign(anio=pd.to_numeric(periodo.str[:4], errors="coerce"))
    return pd.DataFrame({"iso3": d.COUNTRY, "anio": d.anio, "valor": d.OBS_VALUE})


def ultimo_real_weo(codigos):
    """Último año con dato real (no proyección) por país e indicador del WEO."""
    clave = "+".join(codigos)
    datos = bajar(URL_FMI.format(flujo="IMF.RES,WEO", clave=f".{clave}.A"), "fmi_weo_ultimo_dato_real.csv",
                  params={"detail": "nodata"}, headers=CSV_SDMX)
    d = pd.read_csv(io.BytesIO(datos), usecols=["COUNTRY", "INDICATOR", "LATEST_ACTUAL_ANNUAL_DATA"])
    d["ultimo"] = pd.to_numeric(d.LATEST_ACTUAL_ANNUAL_DATA.astype(str).str.extract(r"(\d{4})")[0], errors="coerce")
    return d.dropna(subset=["ultimo"]).groupby(["COUNTRY", "INDICATOR"]).ultimo.max()


def leer_bm(v, fuente_db=False):
    desde = v["desde"] or ANIO_INICIO
    params = {"format": "json", "per_page": 30000, "date": f"{desde}:{ANIO_FIN}"}
    if fuente_db:
        params["source"] = 1
    datos = json.loads(bajar(URL_BM.format(codigo=v["codigo"]), f"bm_{v['codigo']}.json", params=params))
    assert len(datos) > 1 and datos[1], (v["codigo"], datos[0])
    assert datos[0]["pages"] == 1, v["codigo"]
    filas = [(d["countryiso3code"] or d["country"]["id"], int(d["date"][:4]), d["value"]) for d in datos[1]
             if d["value"] is not None]
    return pd.DataFrame(filas, columns=["iso3", "anio", "valor"])


def leer_bm_ids(v):
    """International Debt Statistics (fuente 6): la API común ya no sirve estas series; va por la API avanzada."""
    url = (f"https://api.worldbank.org/v2/sources/6/country/all/series/{v['codigo']}/counterpart-area/WLD/time/all")
    datos = json.loads(bajar(url, f"bm_ids_{v['codigo']}.json", params={"format": "json", "per_page": 20000}))
    assert datos.get("pages") == 1, (v["codigo"], datos.get("pages"))
    filas = []
    for d in datos["source"]["data"]:
        c = {x["concept"]: x["id"] for x in d["variable"]}
        if d["value"] is not None:
            if int(c["Time"][2:]) <= ANIO_FIN - 2:  # los años siguientes son servicio de deuda programado
                filas.append((c["Country"], int(c["Time"][2:]), d["value"]))
    return pd.DataFrame(filas, columns=["iso3", "anio", "valor"])


def leer_ocde(v):
    datos = bajar(URL_OCDE.format(codigo=v["codigo"]), f"ocde_{_archivo(v['codigo'])}.csv",
                  params={"startPeriod": str(ANIO_INICIO - 2), "format": "csvfile"})
    d = pd.read_csv(io.BytesIO(datos), low_memory=False)
    for k, x in v["filtro"].items():
        d = d[d[k] == x]
    if v["columna"] == "aux_ipc_subyacente_mensual":  # se queda mensual: lo procesa calcular()
        return pd.DataFrame({"iso3": d.REF_AREA, "periodo": d.TIME_PERIOD.astype(str), "valor": d.OBS_VALUE})
    return pd.DataFrame({"iso3": d.REF_AREA, "anio": d.TIME_PERIOD.astype(int), "valor": d.OBS_VALUE})


def leer_oit(v):
    d = pd.read_csv(io.BytesIO(bajar(URL_OIT, f"oit_{v['codigo']}.csv",
                                     params={"id": v["codigo"], "type": "code", "format": ".csv"})))
    for k, x in v["filtro"].items():
        d = d[d[k] == x]
    d = d.assign(iso3=d.ref_area.replace({"KOS": "XKX"})).drop_duplicates(["iso3", "time"])
    d = d[d.time.astype(int) < ANIO_FIN]  # el año en curso de las estimaciones modeladas de la OIT es proyección
    return pd.DataFrame({"iso3": d.iso3, "anio": d.time.astype(int), "valor": d.obs_value})


def leer_owid(v):
    slug, col = v["codigo"].split(":")
    d = pd.read_csv(io.BytesIO(bajar(URL_OWID.format(slug=slug), f"owid_{slug}.csv")))
    return pd.DataFrame({"iso3": d.code, "anio": d.year, "valor": d[col]}).dropna()


def leer(v):
    if v["fuente"] == "FMI":
        return leer_fmi(v)
    if v["fuente"] == "BM":
        return leer_bm(v)
    if v["fuente"] == "BM_DB":
        return leer_bm(v, fuente_db=True)
    if v["fuente"] == "BM_IDS":
        return leer_bm_ids(v)
    if v["fuente"] == "OCDE":
        return leer_ocde(v)
    if v["fuente"] == "OIT":
        return leer_oit(v)
    if v["fuente"] == "OWID":
        return leer_owid(v)
    raise ValueError(v["fuente"])


# ---------------------------------------------------------------------------
# Filtros estadísticos
# ---------------------------------------------------------------------------
def hp_tendencia(y, lam):
    """Filtro Hodrick-Prescott (dos colas) de un vector sin vacíos."""
    n = len(y)
    if n < 3:
        return np.full(n, np.nan)
    d = np.zeros((n - 2, n))
    for i in range(n - 2):
        d[i, i:i + 3] = [1, -2, 1]
    return np.linalg.solve(np.eye(n) + lam * d.T @ d, y)


def tramos(s):
    """Divide una serie anual (índice = año) en tramos de años consecutivos sin vacíos."""
    s = s.dropna()
    if s.empty:
        return []
    corte = (s.index.to_series().diff() != 1).cumsum()
    return [g for _, g in s.groupby(corte.values)]


def brecha_hp_dos_colas(s, lam=100, minimo=15):
    out = pd.Series(np.nan, index=s.index)
    for g in tramos(np.log(s.where(s > 0))):
        if len(g) >= minimo:
            out[g.index] = 100 * (g.values - hp_tendencia(g.values, lam))
    return out


def brecha_hp_una_cola(s, lam=1562.5, minimo=10):
    """Como el BIS: para cada año t, filtro HP con los datos hasta t y desvío del último punto de la tendencia."""
    out = pd.Series(np.nan, index=s.index)
    for g in tramos(s):
        v = g.values
        for i in range(minimo, len(v)):
            out[g.index[i]] = v[i] - hp_tendencia(v[:i + 1], lam)[-1]
    return out


def percentil_anual(w, col):
    return w.groupby("anio")[col].rank(pct=True) * 100


# ---------------------------------------------------------------------------
# Concentración de socios comerciales (FMI IMTS)
# ---------------------------------------------------------------------------
def concentracion_socios(codigo, validos):
    d = fmi_crudo(codigo, ANIO_INICIO - 1)
    d = d[d.COUNTRY.isin(validos) & d.COUNTERPART_COUNTRY.isin(validos) & (d.COUNTRY != d.COUNTERPART_COUNTRY)]
    d = d.assign(anio=d.TIME_PERIOD.astype(int))
    d = d[d.OBS_VALUE > 0]
    total = d.groupby(["COUNTRY", "anio"]).OBS_VALUE.transform("sum")
    d = d.assign(s=d.OBS_VALUE / total)
    g = d.groupby(["COUNTRY", "anio"])
    r = pd.DataFrame({"hhi": g.s.apply(lambda x: (x ** 2).sum()), "max": g.s.max() * 100,
                      "n": g.s.count()}).reset_index()
    r = r[r.n >= 10]  # menos de 10 socios informados = cobertura incompleta
    return r.rename(columns={"COUNTRY": "iso3"})


# ---------------------------------------------------------------------------
# Descarga y cálculo
# ---------------------------------------------------------------------------
def bajar_todo():
    m = maestro()
    validos = set(m.iso3)
    largo, mensual = [], None
    for v in mm.VARIABLES_DESCARGA:
        if v["codigo"].startswith("IMF.STA,IMTS"):
            continue  # se procesa aparte (por socio)
        try:
            d = leer(v)
        except Exception as error:  # una fuente caída no frena las demás
            print(f"   AVISO_FUENTE {v['fuente']} {v['codigo']}: {error}")
            continue
        d = d[d.iso3.isin(validos)].dropna(subset=["valor"])
        if v["columna"] == "aux_ipc_subyacente_mensual":
            mensual = d
            print(f"   {v['fuente']:<5}{v['codigo'][:60]:<62}{d.iso3.nunique():>4} países (mensual)")
            continue
        d = d.dropna(subset=["anio"]).astype({"anio": int}).drop_duplicates(["iso3", "anio"])
        if v["escala"]:
            d["valor"] = d.valor * v["escala"]
        d["variable"] = v["columna"]
        largo.append(d)
        print(f"   {v['fuente']:<5}{v['codigo'][:60]:<62}{d.iso3.nunique():>4} países "
              f"{d.anio.min() if len(d) else '-'}-{d.anio.max() if len(d) else '-'}  {v['columna']}")
    largo = pd.concat(largo, ignore_index=True)

    # Proyecciones del WEO: se separan los años posteriores al último dato real de cada país y serie
    weo = {v["columna"]: v["codigo"].split("/.")[1].split(".")[0] for v in mm.VARIABLES_DESCARGA
           if v["codigo"].startswith("IMF.RES,WEO")}
    ultimo = ultimo_real_weo(sorted(set(weo.values())))
    # el Fiscal Monitor no declara su último dato real: se corta con el del resultado fiscal del WEO
    weo |= {v["columna"]: "GGXCNL_NGDP" for v in mm.VARIABLES_DESCARGA if v["codigo"].startswith("IMF.FAD,FM")}
    codigo_de = largo.variable.map(weo)
    clave = pd.MultiIndex.from_arrays([largo.iso3, codigo_de])
    tope = pd.Series(ultimo.reindex(clave).values, index=largo.index)
    tope = tope.fillna(ANIO_FIN - 2)  # sin dato declarado: se toman como reales hasta dos años atrás
    es_proy = codigo_de.notna() & (largo.anio > tope)
    proyecciones = largo[es_proy].copy()
    largo = largo[~es_proy]

    w = largo.pivot_table(index=["iso3", "anio"], columns="variable", values="valor", aggfunc="first")
    w.columns.name = None
    socios = {}
    for v in mm.VARIABLES_DESCARGA:
        if v["codigo"].startswith("IMF.STA,IMTS"):
            try:
                socios[v["columna"]] = concentracion_socios(v["codigo"], validos)
                print(f"   FMI  {v['codigo']:<62}{socios[v['columna']].iso3.nunique():>4} países (por socio)")
            except Exception as error:
                print(f"   AVISO_FUENTE FMI {v['codigo']}: {error}")
    return w, mensual, socios, proyecciones


def columnas_proyecto(cols):
    """Columnas que el proyecto ya tiene: del panel y, con prioridad, de las tablas que el paso 3 le suma (así sirve
    también en la rutina mensual, que corre este paso antes del paso 3)."""
    sys.path.insert(0, str(ETL))
    import paso3_dimensiones_nuevas as p3
    cols = set(cols)
    d = pd.read_csv(PANEL, usecols=lambda c: c in cols | {"iso3", "anio"}).set_index(["iso3", "anio"])
    for t in p3.TABLAS:
        ruta = ETL / t
        if not ruta.exists():
            continue
        hay = [c for c in pd.read_csv(ruta, nrows=0).columns if c in cols]
        if hay:
            x = pd.read_csv(ruta, usecols=["iso3", "anio"] + hay).drop_duplicates(["iso3", "anio"])
            d = x.set_index(["iso3", "anio"]).combine_first(d)
    return d


def calcular(w, mensual, socios):
    w = w.copy()
    proyecto = columnas_proyecto({"salario_promedio_mensual_lcu", "indice_estado_derecho", "calidad_regulatoria",
                                  "estabilidad_politica_ausencia_violencia"})
    w = w.join(proyecto, how="outer")
    w = w.sort_index()
    col = lambda c: w[c] if c in w else pd.Series(np.nan, index=w.index)  # noqa: E731
    por_pais = lambda s: s.groupby(level="iso3")  # noqa: E731
    previo = lambda c, k=1: por_pais(col(c)).shift(k)  # noqa: E731 (exige años consecutivos: se reindexa abajo)

    # índice completo país × año para que shift(1) sea "el año anterior"
    paises = w.index.get_level_values("iso3").unique()
    anios = range(int(w.index.get_level_values("anio").min()), ANIO_FIN + 1)
    w = w.reindex(pd.MultiIndex.from_product([paises, anios], names=["iso3", "anio"]))

    # KPI 1
    w["crecimiento_pib_pc_ppa_pct"] = (col("aux_pib_pc_ppa_constante") / previo("aux_pib_pc_ppa_constante") - 1) * 100
    w["crecimiento_pib_pc_ppa_prom5_pct"] = por_pais(w.crecimiento_pib_pc_ppa_pct).transform(
        lambda s: s.rolling(5, min_periods=5).mean())
    caida = w.crecimiento_pib_pc_ppa_pct < 0
    w["es_contraccion_pc_dos_anios"] = (caida & por_pais(caida.astype(float)).shift(1).eq(1)).astype(float).where(
        w.crecimiento_pib_pc_ppa_pct.notna() & previo("crecimiento_pib_pc_ppa_pct").notna())
    # KPI 2
    w["crecimiento_ptf_pct"] = (col("ptf_nivel_pwt_2021_1") / previo("ptf_nivel_pwt_2021_1") - 1) * 100
    w["crecimiento_ptf_prom5_pct"] = por_pais(w.crecimiento_ptf_pct).transform(
        lambda s: s.rolling(5, min_periods=5).mean())
    # KPI 4
    w["brecha_producto_hp_pct"] = por_pais(col("aux_pib_real_constante")).transform(
        lambda s: brecha_hp_dos_colas(s.droplevel("iso3")).values)
    # KPI 6: subyacente anual y último trimestre anualizado (OCDE, mensual)
    if mensual is not None and len(mensual):
        mm_ = mensual.assign(anio=mensual.periodo.str[:4].astype(int), mes=mensual.periodo.str[5:7].astype(int))
        cuenta = mm_.groupby(["iso3", "anio"]).valor.count()
        anual = mm_.groupby(["iso3", "anio"]).valor.mean()[cuenta == 12]
        sub = (anual / anual.groupby(level="iso3").shift(1) - 1) * 100
        t4 = mm_[mm_.mes >= 10].groupby(["iso3", "anio"]).valor.agg(["mean", "count"])
        t3 = mm_[mm_.mes.between(7, 9)].groupby(["iso3", "anio"]).valor.agg(["mean", "count"])
        trim = (((t4["mean"] / t3["mean"]) ** 4 - 1) * 100)[(t4["count"] == 3) & (t3["count"] == 3)]
        w["inflacion_subyacente_pct"] = sub.reindex(w.index)
        w["inflacion_subyacente_trim_anualizada_pct"] = trim.reindex(w.index)
    # KPI 7: Fisher con la inflación del año siguiente (FMI; la proyección del último año viene de proyecciones)
    pi_sig = por_pais(col("inflacion_ipc_fmi_pct")).shift(-1)
    w["_pi_esperada"] = pi_sig
    w["tasa_interes_real_ex_ante_pct"] = ((1 + col("tasa_politica_monetaria_pct") / 100)
                                          / (1 + w._pi_esperada / 100) - 1) * 100
    # KPI 9
    w["brecha_credito_pib_pp"] = por_pais(col("credito_privado_pct_pib")).transform(
        lambda s: brecha_hp_una_cola(s.droplevel("iso3")).values)
    # KPI 10
    w["npl_neto_previsiones_pct_tier1"] = ((col("aux_fsi_npl") - col("aux_fsi_previsiones_especificas"))
                                           / col("aux_fsi_tier1") * 100)
    w["npl_bruto_fsi_pct_capital_regulatorio"] = col("aux_fsi_npl") / col("aux_fsi_capital_regulatorio") * 100
    w["capital_regulatorio_pct_apr"] = col("aux_fsi_capital_regulatorio") / col("aux_fsi_activos_ponderados") * 100
    # KPI 12-13
    w["intereses_gg_pct_pib"] = col("balance_primario_gg_pct_pib") - col("balance_fiscal_gg_pct_pib")
    w["balance_primario_estructural_pct_pib_potencial"] = col(
        "balance_primario_ciclico_ajustado_pct_pib_potencial").fillna(
        col("balance_estructural_gg_pct_pib_potencial") + w.intereses_gg_pct_pib)
    ngdp = col("aux_pib_nominal_moneda_local")
    w["crecimiento_pib_nominal_pct"] = (ngdp / previo("aux_pib_nominal_moneda_local") - 1) * 100
    deuda_prev = previo("deuda_bruta_gg_pct_pib") / 100 * previo("aux_pib_nominal_moneda_local")
    r = (w.intereses_gg_pct_pib / 100 * ngdp / deuda_prev).where(deuda_prev > 0)
    g = w.crecimiento_pib_nominal_pct / 100
    w["tasa_interes_efectiva_deuda_pct"] = r * 100
    w["diferencial_r_menos_g_pp"] = ((1 + r) / (1 + g) - 1) * 100
    w["superavit_primario_estabilizador_pct_pib"] = (r - g) / (1 + g) * previo("deuda_bruta_gg_pct_pib")
    w["brecha_superavit_estabilizador_pp"] = (col("balance_primario_gg_pct_pib")
                                              - w.superavit_primario_estabilizador_pct_pib)
    # KPI 14-15
    w["amortizacion_deuda_externa_publica_pct_pib"] = (col("aux_amortizacion_deuda_ext_publica_usd")
                                                       / col("aux_pib_usd") * 100)
    w["necesidades_financiamiento_aprox_pct_pib"] = (-col("balance_fiscal_gg_pct_pib")).clip(lower=0) + \
        w.amortizacion_deuda_externa_publica_pct_pib
    w["gasto_rigido_aprox_pct_gasto"] = (col("remuneraciones_pct_gasto") + col("subsidios_transferencias_pct_gasto")
                                         + col("intereses_pct_gasto"))
    w["intereses_gg_pct_ingresos_gg"] = (w.intereses_gg_pct_pib / col("ingresos_gg_pct_pib") * 100).where(
        col("ingresos_gg_pct_pib") > 0)
    # KPI 16 (el BM publica activos − pasivos: se invierte el signo para tener "recibida")
    w["ied_neta_pct_pib"] = -col("aux_ied_neta_usd") / col("aux_pib_usd") * 100
    w["cartera_neta_pct_pib"] = -col("aux_cartera_neta_usd") / col("aux_pib_usd") * 100
    w["balance_basico_pct_pib"] = col("cuenta_corriente_pct_pib") + w.ied_neta_pct_pib
    # KPI 17 y 30: socios
    for aux, (hhi, mx) in {"aux_exportaciones_por_socio": ("hhi_exportaciones_socios",
                                                           "principal_destino_exportaciones_pct"),
                           "aux_importaciones_por_socio": ("hhi_importaciones_socios",
                                                           "principal_proveedor_importaciones_pct")}.items():
        if aux in socios:
            s = socios[aux].set_index(["iso3", "anio"])
            w[hhi] = s.hhi.reindex(w.index)
            w[mx] = s["max"].reindex(w.index)
    w["variacion_terminos_intercambio_pct"] = (col("terminos_intercambio_indice_2015")
                                               / previo("terminos_intercambio_indice_2015") - 1) * 100
    # KPI 18
    w["ratio_guidotti_greenspan"] = (100 / col("deuda_corto_plazo_pct_reservas")).where(
        col("deuda_corto_plazo_pct_reservas") > 0)
    # KPI 19
    prom10 = por_pais(col("tcre_indice_2010")).transform(lambda s: s.shift(1).rolling(10, min_periods=8).mean())
    w["desalineacion_tcre_10a_pct"] = (col("tcre_indice_2010") / prom10 - 1) * 100
    # KPI 20
    pib = col("aux_pib_usd")
    w["piin_pct_pib"] = (col("aux_iip_activos_usd") - col("aux_iip_pasivos_usd")) / pib * 100
    w["activos_externos_pct_pib"] = col("aux_iip_activos_usd") / pib * 100
    w["pasivos_externos_pct_pib"] = col("aux_iip_pasivos_usd") / pib * 100
    w["pasivos_ied_pct_pasivos_externos"] = (col("aux_iip_pasivos_ied_usd") / col("aux_iip_pasivos_usd") * 100).where(
        col("aux_iip_pasivos_usd") > 0)
    # KPI 23-24
    w["reduccion_gini_redistribucion_pct"] = ((col("gini_mercado_ocde") - col("gini_disponible_ocde"))
                                              / col("gini_mercado_ocde") * 100)
    real = col("salario_promedio_mensual_lcu") / col("aux_ipc_indice")
    w["_salario_real"] = real
    w["variacion_salario_real_pct"] = (real / por_pais(w._salario_real).shift(1) - 1) * 100
    w["variacion_salario_real_2a_pct"] = (real / por_pais(w._salario_real).shift(2) - 1) * 100
    # KPI 26, 28, 29: percentiles WGI del año
    w = w.reset_index()
    for fuente, dest in {"indice_estado_derecho": "estado_derecho_percentil",
                         "calidad_regulatoria": "calidad_regulatoria_percentil",
                         "estabilidad_politica_ausencia_violencia": "estabilidad_politica_percentil"}.items():
        w[dest] = percentil_anual(w, fuente) if fuente in w else np.nan
    w = w.set_index(["iso3", "anio"]).sort_index()
    w["cambio_estado_derecho_percentil_5a"] = (w.estado_derecho_percentil
                                               - por_pais(w.estado_derecho_percentil).shift(5))
    # KPI 30: índice de exposición (0-100), solo con los tres componentes
    dep = col("importaciones_netas_energia_pct_uso").clip(0, 100)
    w["indice_exposicion_geoeconomica"] = (0.4 * dep + 0.3 * col("principal_proveedor_importaciones_pct")
                                           + 0.3 * col("nd_gain_vulnerabilidad") * 100)
    return w


def proyeccion_inflacion_siguiente(w, proyecciones):
    """Completa la inflación esperada del último año observado con la proyección del FMI para el año siguiente."""
    p = proyecciones[proyecciones.variable == "inflacion_ipc_fmi_pct"].set_index(["iso3", "anio"]).valor
    esperada = p.rename(lambda a: a - 1, level="anio")  # proyección de t+1 asignada a t
    falta = w._pi_esperada.isna() & w.tasa_politica_monetaria_pct.notna() if "tasa_politica_monetaria_pct" in w \
        else pd.Series(False, index=w.index)
    w.loc[falta, "_pi_esperada"] = esperada.reindex(w.index[falta]).values
    w["tasa_interes_real_ex_ante_pct"] = ((1 + w.get("tasa_politica_monetaria_pct") / 100)
                                          / (1 + w._pi_esperada / 100) - 1) * 100
    return w


def escribir_tablas(w, proyecciones):
    DATOS.mkdir(parents=True, exist_ok=True)
    w = w.reset_index()
    w = w[w.anio.between(ANIO_INICIO, ANIO_FIN)]
    cols_tabla = {t: [] for t in TABLAS}
    for v in mm.VARIABLES_DESCARGA + mm.CALCULADAS:
        if not v.get("auxiliar"):
            cols_tabla[v["tabla"]].append(v["columna"])
    for t, cols in cols_tabla.items():
        cols = [c for c in cols if c in w]
        d = w[["iso3", "anio"] + cols].dropna(subset=cols, how="all").sort_values(["iso3", "anio"])
        for c in cols:
            if c.startswith("es_"):
                d[c] = d[c].round().astype("Int64")
            elif pd.api.types.is_float_dtype(d[c]):
                d[c] = d[c].round(6)
        assert not d.duplicated(["iso3", "anio"]).any(), t
        archivo = f"pais_macro_{t}_anual.csv"
        d.to_csv(DATOS / archivo, index=False)
        print(f"   -> {archivo}: {len(d):,} filas, {d.iso3.nunique()} países, {d.anio.min()}-{d.anio.max()}, "
              f"{len(cols)} columnas")
    # proyecciones del WEO (ancho)
    p = proyecciones.pivot_table(index=["iso3", "anio"], columns="variable", values="valor", aggfunc="first")
    p.columns.name = None
    p = p.rename(columns=lambda c: f"{c}_proyeccion").reset_index().sort_values(["iso3", "anio"]).round(6)
    p.to_csv(DATOS / "pais_macro_proyecciones_fmi_anual.csv", index=False)
    print(f"   -> pais_macro_proyecciones_fmi_anual.csv: {len(p):,} filas, {p.iso3.nunique()} países, "
          f"{p.anio.min()}-{p.anio.max()}")


def semaforo(w):
    m = maestro().set_index("iso3")
    d = w.reset_index()
    d = d[d.anio.between(ANIO_SEMAFORO, ANIO_FIN)]
    panel = columnas_proyecto({"fecundidad_hijos_por_mujer", "dependencia_total_pct", "gini"}).reset_index()
    d = d.drop(columns=[c for c in panel.columns if c in d and c not in ("iso3", "anio")]).merge(
        panel, on=["iso3", "anio"], how="left")
    nombres = {k["kpi"]: k["nombre"] for k in mm.KPIS}
    filas = []
    for kpi, columna, regla in mm.UMBRALES:
        if columna not in d:
            continue
        ult = d.dropna(subset=[columna]).sort_values("anio").groupby("iso3").tail(1)
        for _, r in ult.iterrows():
            des = m.nivel_ingreso_bm.get(r.iso3) == "High income"
            estado = regla(float(r[columna]), des) or "intermedio"
            filas.append(dict(iso3=r.iso3, pais=m.nombre_es.get(r.iso3), kpi=kpi, indicador=nombres[kpi],
                              variable=columna, anio=int(r.anio), valor=round(float(r[columna]), 4),
                              grupo="desarrollado" if des else "emergente/en desarrollo", estado=estado))
    s = pd.DataFrame(filas).sort_values(["iso3", "kpi", "variable"])
    s.to_csv(DATOS / "semaforo_kpi_macro.csv", index=False)
    print(f"   -> semaforo_kpi_macro.csv: {len(s):,} filas, {s.iso3.nunique()} países; "
          + ", ".join(f"{k} {v}" for k, v in s.estado.value_counts().items()))
    # Regla de oro: por pregunta, el peor estado de sus dos variables
    orden = {"alerta": 0, "intermedio": 1, "saludable": 2}
    filas = []
    for iso3, g in s.groupby("iso3"):
        fila = {"iso3": iso3, "pais": m.nombre_es.get(iso3)}
        for clave, _, cols in mm.REGLA_DE_ORO:
            x = g[g.variable.isin(cols)]
            for c in cols:
                y = x[x.variable == c]
                fila[c] = y.valor.iloc[0] if len(y) else None
                fila[f"{c}_anio"] = int(y.anio.iloc[0]) if len(y) else None
            # el peor estado de las variables que tienen dato; "parcial" si falta alguna
            fila[clave] = min(x.estado, key=orden.get) if len(x) else "sin datos"
            fila[f"{clave}_completa"] = int(len(x) == len(cols))
        filas.append(fila)
    r = pd.DataFrame(filas)
    r.to_csv(DATOS / "test_rapido_regla_de_oro.csv", index=False)
    completas = r[[f"{c}_completa" for c, _, _ in mm.REGLA_DE_ORO]].all(axis=1).sum()
    print(f"   -> test_rapido_regla_de_oro.csv: {len(r)} países; con los seis datos: {completas}")


def cobertura():
    partes = []
    for t in TABLAS:
        d = pd.read_csv(DATOS / f"pais_macro_{t}_anual.csv")
        partes.append(d.melt(["iso3", "anio"], var_name="variable", value_name="valor").dropna())
    largo = pd.concat(partes)
    g = largo.groupby("variable")
    return pd.DataFrame({
        "paises_con_dato": g.iso3.nunique(), "primer_anio": g.anio.min(), "ultimo_anio": g.anio.max(),
        "paises_dato_reciente": largo[largo.anio >= ANIO_FIN - 6].groupby("variable").iso3.nunique(),
    }).fillna({"paises_dato_reciente": 0}).astype("Int64")


def main():
    CRUDOS.mkdir(parents=True, exist_ok=True)
    pasos = sys.argv[1:] or ["datos", "matriz"]
    if "datos" in pasos:
        print("== Descarga (FMI, Banco Mundial, OCDE, OIT, Penn World Table)")
        w, mensual, socios, proyecciones = bajar_todo()
        print("== Cálculos")
        w = calcular(w, mensual, socios)
        w = proyeccion_inflacion_siguiente(w, proyecciones)
        escribir_tablas(w, proyecciones)
        semaforo(w)
    if "matriz" in pasos:
        print("== Matriz maestra de los 30 KPI")
        panel_cols = set(pd.read_csv(PANEL, nrows=0).columns) if PANEL.exists() else set()
        mm.escribir_matriz(AQUI, cobertura(), panel_cols)


if __name__ == "__main__":
    main()
