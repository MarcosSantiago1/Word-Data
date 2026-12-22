"""
INDUSTRIA, MANUFACTURA E INTELIGENCIA PRODUCTIVA: datos de los 30 KPI del proyecto
"Country Industrial, Manufacturing & Productive Intelligence" (diciembre 2026), por país y año.

La matriz maestra (qué mide cada KPI, de iure vs de facto, fórmulas, referencias, fuentes, vacíos) está en
matriz_industria.py y la escribe este mismo script en MATRIZ_MAESTRA_30_KPI.md, matriz_maestra_30_kpi.csv,
variables_kpi.csv y matriz_maestra_30_kpi.xlsx. Acá solo se bajan, agregan y calculan los datos.

Lo que el proyecto YA tenía no se vuelve a bajar (la matriz lo nombra en EXISTENTES): manufactura % del PIB,
exportaciones de alta tecnología y Theil de exportaciones (macroeconomia), patentes (estado_derecho), certificación
de calidad y cortes eléctricos de Enterprise Surveys (logistica_excom), SAIDI/SAIFI y zonas industriales GHSL
(desarrollo_urbano), renovables y GEI totales (fuentes_nuevas), lesiones laborales de toda la economía
(salud_epidemiologica). Graduados STEM y formación técnica son del paso educativo.

Tablas nuevas (todas con clave iso3 + anio), en datos/:
  pais_ind_estructura_anual.csv         KPI 1, 2, 3, 29: VAM, ramas (ONUDI vía BM), intensidad tecnológica,
                                        composición de exportaciones, ranking de complejidad (OEC), aranceles
  pais_ind_cadenas_valor_anual.csv      KPI 2, 4, 5, 6: TiVA de la OCDE (contenido nacional, servicios, participación
                                        en cadenas hacia atrás y adelante) y Enterprise Surveys (insumos importados)
  pais_ind_insumos_tecnologia_anual.csv KPI 7, 8, 9, 15, 30: UN Comtrade (bienes de capital, semiconductores, tierras
                                        raras, químicos básicos, metales especiales, bienes CBAM), restricciones a
                                        la exportación de materias primas críticas (OCDE), propiedad intelectual
  pais_ind_capacidad_planta_anual.csv   KPI 10, 11, 12: capacidad instalada, robots, IA en producción, generadores
  pais_ind_energia_ambiente_anual.csv   KPI 13, 14, 15, 22, 23: energía de la industria, agua, CO2 de combustión y
                                        procesos, precio del carbono, residuos, circularidad, aguas residuales
  pais_ind_innovacion_anual.csv         KPI 16, 17, 18, 29: I+D empresarial (MSTI), cooperación con universidades y
                                        apoyo público (encuestas de innovación), incentivos fiscales a la I+D
  pais_ind_tejido_capital_humano_anual.csv KPI 25, 26, 27: demografía empresarial, pymes, informalidad, ocupaciones
                                        técnicas en planta, capacitación, productividad por hora, siniestralidad

Fuentes (abiertas, sin clave): Banco Mundial (api.worldbank.org), OCDE (sdmx.oecd.org), OIT (rplumber.ilo.org),
Eurostat (ec.europa.eu), UN Comtrade (comtradeapi.un.org, API pública) y Our World in Data (ourworldindata.org).

Cómo ejecutarlo (desde la carpeta etl/, después de maestros/):
    python industria_manufactura/extraer_industria.py           # todo
    python industria_manufactura/extraer_industria.py matriz    # solo reescribe la matriz

Cada descarga se guarda comprimida en crudos/ (no se sube a GitHub). Con ETL_REFRESCAR=1 (lo pone
actualizar_mensual.py) se vuelve a bajar todo, salvo los años de Comtrade con más de 3 años de antigüedad; sin eso
se reusa lo bajado. Si una fuente falla y hay copia, se usa la copia y se avisa (AVISO_FUENTE). Después correr
paso3_dimensiones_nuevas.py y el modelo unificado.
"""

import gzip
import io
import json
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
PANEL = ETL / "datos_procesados" / "paises_anual.csv"

sys.dont_write_bytecode = True
sys.path.insert(0, str(AQUI))
import matriz_industria as mk  # noqa: E402

REFRESCAR = os.environ.get("ETL_REFRESCAR") == "1"
ANIO_INICIO = 2000
ANIO_FIN = date.today().year
AGENTE = {"User-Agent": "word-data-etl/1.0 (+https://github.com/MarcosSantiago1/Word-Data)"}
URL_BM = "https://api.worldbank.org/v2"
URL_OWID = "https://ourworldindata.org/grapher/{slug}.csv?v=1&csvType=full&useColumnShortNames=true"
URL_EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{dataset}"
URL_OCDE = "https://sdmx.oecd.org/{base}/rest/data/{flujo}/{clave}"
URL_OIT = "https://rplumber.ilo.org/data/indicator/"
URL_COMTRADE = "https://comtradeapi.un.org/public/v1/preview/C/A/HS"
URL_COMTRADE_REPORTEROS = "https://comtradeapi.un.org/files/v1/app/reference/Reporters.json"
EUROSTAT_ISO2 = {"EL": "GR", "UK": "GB", "XK": "XK"}
OIT_ISO3 = {"KOS": "XKX"}


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def maestro():
    return pd.read_csv(MAESTRO, keep_default_na=False)


def bajar(url, archivo, params=None, intentos=4, pausa=2, timeout=(20, 300), fija=False):
    """Baja url a crudos/archivo.gz (o reusa la copia si no hay que refrescar o es fija) y devuelve los bytes."""
    destino = CRUDOS / f"{archivo}.gz"
    if destino.exists() and (not REFRESCAR or fija):
        return gzip.decompress(destino.read_bytes())
    for intento in range(intentos):
        try:
            r = requests.get(url, params=params, headers=AGENTE, timeout=timeout)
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
_nombres_bm = None


def nombres_paises_bm():
    global _nombres_bm
    if _nombres_bm is None:
        j = json.loads(bajar(f"{URL_BM}/country", "bm_paises.json", params={"format": "json", "per_page": 500}))
        _nombres_bm = {c["name"] for c in j[1]}
    return _nombres_bm


def serie_bm(codigo, fuente=None):
    params = {"format": "json", "per_page": 20000, "date": f"{ANIO_INICIO}:{ANIO_FIN}"}
    if fuente:
        params["source"] = fuente
    datos = json.loads(bajar(f"{URL_BM}/country/all/indicator/{codigo}", f"bm_{codigo}.json", params=params)
                       .decode("utf-8-sig"))
    assert len(datos) > 1 and datos[1], (codigo, datos[0])
    assert datos[0]["pages"] == 1, codigo
    filas = [(d["countryiso3code"], int(d["date"]), d["value"], d["country"]["value"]) for d in datos[1]
             if d["value"] is not None and d["countryiso3code"]]
    d = pd.DataFrame(filas, columns=["iso3", "anio", "valor", "nombre"])
    varias = d.duplicated(["iso3", "anio"], keep=False)  # filas de ciudades con el iso3 del país (Doing Business)
    d = d[~varias | d.nombre.isin(nombres_paises_bm())]
    assert not d.duplicated(["iso3", "anio"]).any(), codigo
    return d.drop(columns="nombre")


def leer_bm(v):
    d = serie_bm(v["codigo"], v.get("fuente_bm"))
    if v.get("per_capita"):
        pob = serie_bm("SP.POP.TOTL").rename(columns={"valor": "pob"})
        d = d.merge(pob, on=["iso3", "anio"])
        d["valor"] = d.valor / d.pob
        d = d.drop(columns="pob")
    return d


def leer_owid(v):
    d = pd.read_csv(io.BytesIO(bajar(URL_OWID.format(slug=v["codigo"]), f"owid_{v['codigo']}.csv")))
    d = d[d.code.astype(str).str.len() == 3]
    col = v["columna_owid"] or [c for c in d.columns if c not in ("entity", "code", "year")][0]
    if v.get("texto_a_1"):  # columnas de texto ("No ETS", "National ETS"...) -> 1/0
        valor = d[col].astype(str).apply(lambda t: 0.0 if t.lower().startswith("no") else
                                         (1.0 if any(p in t for p in v["texto_a_1"]) else np.nan))
    else:
        valor = pd.to_numeric(d[col], errors="coerce")
    d = pd.DataFrame({"iso3": d.code.replace({"OWID_KOS": "XKX"}), "anio": d.year.astype(int), "valor": valor})
    if v.get("rango"):  # descarta valores imposibles (p. ej. 104,9 % de aguas tratadas)
        d = d[d.valor.between(*v["rango"])]
    return d


_iso2 = None


def leer_eurostat(v):
    global _iso2
    if _iso2 is None:
        m = maestro()
        _iso2 = dict(zip(m.iso2, m.iso3))
        _iso2["XK"] = "XKX"
    nombre = f"eurostat_{v['codigo']}_{'_'.join(f'{k}-{w}' for k, w in v['filtro'].items())}.json"
    j = json.loads(bajar(URL_EUROSTAT.format(dataset=v["codigo"]), nombre, timeout=(20, 600),
                         params={**v["filtro"], "format": "JSON", "lang": "EN", "sinceTimePeriod": ANIO_INICIO}))
    assert "error" not in j, (v["codigo"], j.get("error"))
    ids, tam = j["id"], j["size"]
    cats = {d: {pos: cod for cod, pos in j["dimension"][d]["category"]["index"].items()} for d in ids}
    multiples = [d for d, n in zip(ids, tam) if d not in ("geo", "time") and n > 1]
    assert not multiples, (v["codigo"], "filtro incompleto", multiples)
    filas = []
    for k, valor in j["value"].items():
        k, coords = int(k), {}
        for d, n in zip(reversed(ids), reversed(tam)):
            coords[d] = k % n
            k //= n
        geo = cats["geo"][coords["geo"]]
        iso3 = _iso2.get(EUROSTAT_ISO2.get(geo, geo))
        if iso3:
            filas.append((iso3, int(cats["time"][coords["time"]][:4]), float(valor)))
    d = pd.DataFrame(filas, columns=["iso3", "anio", "valor"])
    if v.get("trimestral"):  # promedio anual, solo años con los 4 trimestres
        g = d.groupby(["iso3", "anio"]).valor
        d = g.mean()[g.count() == 4].reset_index()
    return d


_cache_ocde = {}


def ocde_tabla(v):
    llave = (v["codigo"], v["clave"])
    if llave not in _cache_ocde:
        nombre = v["codigo"].split("@")[1].split(",")[0]
        sufijo = "" if v["clave"] == "all" else "_" + v["clave"].replace(".", "-").replace("+", "_")[:60]
        crudo = bajar(URL_OCDE.format(base=v["base"], flujo=v["codigo"], clave=v["clave"]),
                      f"ocde_{nombre}{sufijo}.csv", params={"startPeriod": ANIO_INICIO, "format": "csvfile"},
                      timeout=(30, 900))
        d = pd.read_csv(io.BytesIO(crudo), low_memory=False)
        d["TIME_PERIOD"] = d.TIME_PERIOD.astype(str)
        _cache_ocde[llave] = d[d.TIME_PERIOD.str.fullmatch(r"\d{4}")]  # solo datos anuales
    return _cache_ocde[llave]


def leer_ocde(v):
    d = ocde_tabla(v)
    for k, w in v["filtro"].items():
        d = d[d[k].astype(str) == w]
    if v.get("conteo"):  # restricciones a la exportación: productos SA 6 con alguna restricción vigente
        # los países relevados sin restricciones figuran con POLICY_TYPE = NO_RESTRICTION: valen 0
        con = d[d.POLICY_TYPE != "NO_RESTRICTION"].groupby(["REF_AREA", "TIME_PERIOD"]).COMMODITY.nunique()
        todos = d.groupby(["REF_AREA", "TIME_PERIOD"]).size().index
        g = con.reindex(todos, fill_value=0).reset_index()
        return pd.DataFrame({"iso3": g.REF_AREA, "anio": g.TIME_PERIOD.astype(int), "valor": g.COMMODITY.astype(float)})
    if "UNIT_MULT" in d and len(d):
        assert d.UNIT_MULT.nunique() == 1, (v["columna"], d.UNIT_MULT.unique())
    d = d.dropna(subset=["OBS_VALUE"])
    if "REPORT_YEAR" in d:  # encuestas de innovación: un año puede venir en dos ediciones, queda la más nueva
        d = d.sort_values("REPORT_YEAR").drop_duplicates(["REF_AREA", "TIME_PERIOD"], keep="last")
    otras = [c for c in d.columns if c not in ("DATAFLOW", "REF_AREA", "TIME_PERIOD", "OBS_VALUE") and
             not c.startswith(("OBS_", "UNIT_MULT", "DECIMALS", "BASE_PER", "AUX_", "CONF_", "VAR"))]
    dup = d.duplicated(["REF_AREA", "TIME_PERIOD"], keep=False)
    assert not dup.any(), (v["columna"], "filtro incompleto",
                           {c: d.loc[dup, c].unique()[:5].tolist() for c in otras if d.loc[dup, c].nunique() > 1})
    return pd.DataFrame({"iso3": d.REF_AREA, "anio": d.TIME_PERIOD.astype(int), "valor": d.OBS_VALUE.astype(float)})


_cache_oit = {}


def oit_tabla(indicador):
    if indicador not in _cache_oit:
        _cache_oit[indicador] = pd.read_csv(io.BytesIO(bajar(
            URL_OIT, f"oit_{indicador}.csv", params={"id": indicador, "type": "code", "format": ".csv"},
            timeout=(30, 900))), low_memory=False)
    return _cache_oit[indicador]


def _oit_filtrar(d, filtro):
    d = d.copy()
    for dim in ("sex", "classif2"):
        if dim in filtro:
            d = d[d[dim].isin(filtro[dim])]
    prioridad = filtro["classif1"]
    d = d[d.classif1.isin(prioridad)].assign(_p=lambda x: x.classif1.map(prioridad.index),
                                             iso3=lambda x: x.ref_area.replace(OIT_ISO3))
    if "classif2" in filtro:
        d["_p"] = d._p * 10 + d.classif2.map(filtro["classif2"].index)
    # Por país-año: la clasificación preferida y la primera fuente que publica
    return d.dropna(subset=["obs_value"]).sort_values(["iso3", "time", "_p", "source"]).drop_duplicates(["iso3", "time"])


def leer_oit(v):
    d = _oit_filtrar(oit_tabla(v["codigo"]), v["filtro"])
    return pd.DataFrame({"iso3": d.iso3, "anio": d.time.astype(int), "valor": d.obs_value.astype(float)})


LECTORES = {"BM": leer_bm, "OWID": leer_owid, "EUROSTAT": leer_eurostat, "OCDE": leer_ocde, "OIT": leer_oit}


# ---------------------------------------------------------------------------
# Cálculos con datos propios
# ---------------------------------------------------------------------------
def ocupaciones_manufactura():
    """% del empleo manufacturero por gran grupo de ocupación (CIUO-08), misma fuente y año que el total."""
    d = oit_tabla("EMP_TEMP_ECO_OCU_NB_A")
    d = d[(d.classif1 == "ECO_AGGREGATE_MAN") & d.classif2.str.startswith("OCU_ISCO08")].dropna(subset=["obs_value"])
    d = d.assign(iso3=d.ref_area.replace(OIT_ISO3))
    ancho = d.pivot_table(index=["iso3", "time", "source"], columns="classif2", values="obs_value", aggfunc="first")
    ancho = ancho[ancho.get("OCU_ISCO08_TOTAL", pd.Series(dtype=float)) > 0].reset_index()
    ancho = ancho.sort_values(["iso3", "time", "source"]).drop_duplicates(["iso3", "time"])
    filas = []
    for col, (codigo, _, _) in mk.OCUPACIONES_MANUFACTURA.items():
        if codigo in ancho:
            filas.append(pd.DataFrame({"iso3": ancho.iso3, "anio": ancho.time.astype(int), "variable": col,
                                       "valor": 100 * ancho[codigo] / ancho.OCU_ISCO08_TOTAL}))
    return pd.concat(filas).dropna()


def comtrade():
    """Importaciones y exportaciones al mundo por grupo de productos SA (una consulta por año, grupo y flujo)."""
    reporteros = json.loads(bajar(URL_COMTRADE_REPORTEROS, "comtrade/reporteros.json"))["results"]
    iso = {r["reporterCode"]: r["reporterCodeIsoAlpha3"] for r in reporteros if not r["isGroup"]}
    filas = []
    consultas = [("TOTAL", "TOTAL", "M,X")]
    for grupo, (codigos, _) in mk.GRUPOS_COMTRADE.items():
        lista = codigos.split(",")
        # tope de la API pública: 500 filas por consulta (≈170 países informantes por código)
        for i in range(0, len(lista), 2):
            consultas.append((grupo, ",".join(lista[i:i + 2]), "X" if grupo == "bienes_cbam" else "M,X"))
    for anio in mk.ANIOS_COMTRADE:
        fija = anio < ANIO_FIN - 3  # los años viejos ya no cambian: no se vuelven a bajar cada mes
        for grupo, codigos, flujos in consultas:
            for flujo in flujos.split(","):
                archivo = f"comtrade/{anio}_{flujo}_{codigos.replace(',', '-')}.json"
                ya = (CRUDOS / f"{archivo}.gz").exists() and (not REFRESCAR or fija)
                cuerpo = json.loads(bajar(URL_COMTRADE, archivo, pausa=4, fija=fija, params={
                    "period": anio, "cmdCode": codigos, "flowCode": flujo, "partnerCode": 0, "partner2Code": 0,
                    "customsCode": "C00", "motCode": 0}))
                assert not cuerpo.get("error"), (archivo, cuerpo.get("error"))
                datos = cuerpo["data"]
                assert len(datos) < 500, archivo
                for f in datos:
                    filas.append((iso.get(f["reporterCode"]), anio, grupo, flujo, f["cmdCode"], f["primaryValue"]))
                if not ya:
                    time.sleep(1.5)
    d = pd.DataFrame(filas, columns=["iso3", "anio", "grupo", "flujo", "cmd", "usd"]).dropna(subset=["iso3"])
    d = d.drop_duplicates(["iso3", "anio", "flujo", "cmd"])
    g = d.groupby(["iso3", "anio", "grupo", "flujo"]).usd.sum().unstack(["grupo", "flujo"])
    sal = {}
    tot_m, tot_x = g.get(("TOTAL", "M")), g.get(("TOTAL", "X"))
    for grupo in mk.GRUPOS_COMTRADE:
        x = g.get((grupo, "X"))
        if grupo == "bienes_cbam":
            sal["exportaciones_bienes_cbam_usd"] = x
            sal["exportaciones_bienes_cbam_pct"] = 100 * x.fillna(0) / tot_x.where(tot_x > 0)
            continue
        m = g.get((grupo, "M"))
        sal[f"importaciones_{grupo}_usd"] = m
        sal[f"exportaciones_{grupo}_usd"] = x
        mm, xx = m.fillna(0), x.fillna(0)
        sal[f"dependencia_neta_{grupo}"] = ((mm - xx) / (mm + xx)).where((mm + xx) > 0)
    mc, xc = g.get(("bienes_capital", "M")), g.get(("bienes_capital", "X"))
    sal["bienes_capital_pct_importaciones"] = 100 * mc / tot_m.where(tot_m > 0)
    sal["cobertura_bienes_capital_x_m"] = xc.fillna(0) / mc.where(mc > 0)
    ancho = pd.DataFrame(sal)
    # un país sin la consulta TOTAL de ese año no tiene denominador
    largo = ancho.reset_index().melt(["iso3", "anio"], var_name="variable", value_name="valor").dropna()
    return largo


def calcular(largo):
    """Columnas CALCULADAS que salen de variables ya bajadas (mismo país y año)."""
    ancho = largo.pivot_table(index=["iso3", "anio"], columns="variable", values="valor", aggfunc="first")
    c = lambda n: ancho[n] if n in ancho else pd.Series(np.nan, index=ancho.index)  # noqa: E731
    sal = {}
    prim = ["exportaciones_alimentos_pct_mercancias", "exportaciones_materias_primas_agricolas_pct",
            "exportaciones_combustibles_pct_mercancias", "exportaciones_minerales_metales_pct_mercancias"]
    sal["exportaciones_primarias_pct_mercancias"] = sum(c(p) for p in prim)
    ramas = ["va_alimentos_bebidas_tabaco_pct_vam", "va_textil_confeccion_pct_vam", "va_quimica_pct_vam",
             "va_maquinaria_transporte_pct_vam", "va_otras_manufacturas_pct_vam"]
    tot = sum(c(r) for r in ramas)
    sal["concentracion_ramas_vam_hhi"] = (sum((100 * c(r) / tot) ** 2 for r in ramas)).where(tot.between(95, 105))
    sal["cobertura_propiedad_intelectual_cobros_pagos"] = (c("cobros_propiedad_intelectual_usd")
                                                           / c("pagos_propiedad_intelectual_usd").where(
                                                               c("pagos_propiedad_intelectual_usd") > 0))
    sal["productividad_manuf_brecha_pymes_grandes_pct"] = (100 * c("productividad_manuf_pymes_10_49_miles_eur")
                                                           / c("productividad_manuf_grandes_miles_eur"))
    sal["va_manuf_pymes_pct"] = 100 - c("va_manuf_grandes_empresas_pct")
    sal["brecha_cooperacion_universidad_grandes_pymes_pp"] = (c("grandes_innovadoras_cooperan_universidades_pct")
                                                              - c("pymes_innovadoras_cooperan_universidades_pct"))
    sal["brecha_apoyo_publico_grandes_pymes_pp"] = (c("grandes_apoyo_publico_innovacion_pct")
                                                    - c("pymes_apoyo_publico_innovacion_pct"))
    vam, emp = c("valor_agregado_manufactura_usd2015"), c("empleo_manufactura_miles") * 1000
    sal["productividad_manuf_por_ocupado_usd2015"] = vam / emp.where(emp > 0)
    sal["productividad_manuf_por_hora_usd2015"] = vam / (emp * c("horas_semanales_manufactura") * 52).where(emp > 0)
    efin = c("energia_final_industria_tj").where(c("energia_final_industria_tj") > 0)
    sal["electrificacion_industria_pct"] = 100 * c("energia_final_industria_electricidad_tj") / efin
    sal["renovables_directas_industria_pct"] = 100 * c("energia_final_industria_renovables_tj") / efin
    sal["carbon_industria_pct"] = 100 * c("energia_final_industria_carbon_tj") / efin
    co2 = c("co2_combustion_industrial_mt") + c("co2_procesos_industriales_mt")
    sal["co2_industrial_total_mt"] = co2
    sal["co2_industrial_por_vam_kg_usd"] = co2 * 1e9 / vam.where(vam > 0)
    sal["residuos_manufactura_kg_por_1000usd_vam"] = c("residuos_manufactura_t") * 1000 / (vam / 1000).where(vam > 0)
    out = pd.DataFrame(sal).replace([np.inf, -np.inf], np.nan)
    return out.reset_index().melt(["iso3", "anio"], var_name="variable", value_name="valor").dropna()


# ---------------------------------------------------------------------------
# Armado de las tablas
# ---------------------------------------------------------------------------
def tabla_de(variable):
    for v in mk.VARIABLES_DESCARGA:
        if v["columna"] == variable:
            return v["tabla"]
    return mk.CALCULADAS[variable][1]


def bajar_todo():
    validos = set(maestro().iso3)
    largo = []
    for v in mk.VARIABLES_DESCARGA:
        try:
            d = LECTORES[v["fuente"]](v)
        except (requests.RequestException, AssertionError, KeyError, ValueError) as error:
            print(f"   AVISO_FUENTE {v['fuente']} {v['codigo']} ({v['columna']}): {str(error)[:200]}")
            continue
        d = d[d.iso3.isin(validos) & d.anio.between(ANIO_INICIO, ANIO_FIN)].dropna()
        d = d.drop_duplicates(["iso3", "anio"])
        d["variable"] = v["columna"]
        largo.append(d)
        print(f"   {v['fuente']:<9}{v['codigo'][:44]:<46}{v['columna'][:50]:<52}{d.iso3.nunique():>4} países "
              f"{d.anio.min() if len(d) else '-'}-{d.anio.max() if len(d) else '-'}")
    print("   OIT: ocupaciones dentro de la manufactura")
    largo.append(ocupaciones_manufactura())
    print("   Comtrade: bienes de capital, insumos estratégicos y bienes CBAM "
          f"({len(mk.ANIOS_COMTRADE)} años; la primera vez tarda unos 10 minutos)")
    try:
        largo.append(comtrade())
    except (requests.RequestException, AssertionError, KeyError) as error:
        print(f"   AVISO_FUENTE Comtrade: {error}; se conservan las columnas anteriores")
        anterior = DATOS / mk.ARCHIVO_TABLA["insumos"]
        if anterior.exists():
            viejo = pd.read_csv(anterior)
            cols = [c for c in viejo.columns if c in mk.CALCULADAS and mk.CALCULADAS[c][1] == "insumos"]
            largo.append(viejo.melt(["iso3", "anio"], cols, var_name="variable", value_name="valor").dropna())
    largo = pd.concat(largo, ignore_index=True)
    largo = pd.concat([largo, calcular(largo)], ignore_index=True)
    largo = largo[largo.iso3.isin(validos) & largo.anio.between(ANIO_INICIO, ANIO_FIN)]
    largo["tabla"] = largo.variable.map(tabla_de)

    DATOS.mkdir(parents=True, exist_ok=True)
    orden = [v["columna"] for v in mk.VARIABLES_DESCARGA] + list(mk.CALCULADAS)
    for tabla, archivo in mk.ARCHIVO_TABLA.items():
        t = largo[largo.tabla == tabla]
        ancho = t.pivot_table(index=["iso3", "anio"], columns="variable", values="valor", aggfunc="first")
        ancho = ancho.reset_index()
        ancho.columns.name = None
        ancho = ancho[["iso3", "anio"] + [c for c in orden if c in ancho]].sort_values(["iso3", "anio"])
        for c in ancho.columns:
            if c.startswith(("es_", "n_")) or c.endswith("_n") or c == "familias_patentes_triadicas" \
                    or c.startswith("disenos_industriales"):
                ancho[c] = ancho[c].round().astype("Int64")
            elif c not in ("iso3", "anio"):
                ancho[c] = ancho[c].round(4)
        assert not ancho.duplicated(["iso3", "anio"]).any(), tabla
        ancho.to_csv(DATOS / archivo, index=False)
        print(f"   -> {archivo}: {len(ancho):,} filas, {ancho.iso3.nunique()} países, "
              f"{ancho.anio.min()}-{ancho.anio.max()}, {len(ancho.columns) - 2} columnas")
    return largo


def cobertura(largo=None):
    """Por variable: países con dato, primer y último año, y países con dato en los últimos 10 años."""
    if largo is None:
        partes = []
        for archivo in mk.ARCHIVO_TABLA.values():
            d = pd.read_csv(DATOS / archivo, keep_default_na=False, na_values=[""])
            partes.append(d.melt(["iso3", "anio"], var_name="variable", value_name="valor").dropna())
        largo = pd.concat(partes)
    reciente = ANIO_FIN - 10
    g = largo.groupby("variable")
    cob = pd.DataFrame({
        "paises_con_dato": g.iso3.nunique(),
        "primer_anio": g.anio.min(),
        "ultimo_anio": g.anio.max(),
        "paises_dato_reciente": largo[largo.anio >= reciente].groupby("variable").iso3.nunique(),
    }).fillna({"paises_dato_reciente": 0}).astype("Int64")
    # Cuartiles mundiales: último dato de cada país en los últimos 10 años (referencias calculadas, no publicadas)
    ultimo = (largo[largo.anio >= reciente].sort_values("anio").drop_duplicates(["variable", "iso3"], keep="last")
              .groupby("variable").valor)
    for nombre, q in {"p25": 0.25, "mediana": 0.5, "p75": 0.75}.items():
        cob[nombre] = ultimo.quantile(q).round(3)
    return cob


def main():
    CRUDOS.mkdir(parents=True, exist_ok=True)
    pasos = sys.argv[1:] or ["datos", "matriz"]
    largo = None
    if "datos" in pasos:
        print("== Descarga (Banco Mundial, OCDE, OIT, Eurostat, Comtrade, OWID)")
        largo = bajar_todo()
    if "matriz" in pasos:
        print("== Matriz maestra de los 30 KPI")
        panel_cols = set(pd.read_csv(PANEL, nrows=0).columns) if PANEL.exists() else set()
        mk.escribir_matriz(AQUI, cobertura(largo), panel_cols)


if __name__ == "__main__":
    main()
