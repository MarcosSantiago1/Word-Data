"""
AGROECOLOGÍA, AGRICULTURA REGENERATIVA Y SOBERANÍA ALIMENTARIA: datos de los 30 KPI del proyecto
"Country Agroecological, Regenerative & Food Sovereignty Intelligence" (diciembre 2026), por país y año.

La matriz maestra (qué mide cada KPI, de iure vs de facto, fórmulas, referencias, fuentes, vacíos) está en
matriz_agroecologia.py y la escribe este mismo script en MATRIZ_MAESTRA_30_KPI.md, matriz_maestra_30_kpi.csv,
variables_kpi.csv y matriz_maestra_30_kpi.xlsx. Acá solo se bajan y arman los datos.

Lo que el proyecto YA tenía no se vuelve a bajar (la matriz lo nombra por su columna): subalimentación,
inseguridad alimentaria, retraso del crecimiento, dieta saludable, población rural, derechos sobre la tierra,
registro de la propiedad, V-Dem, UCDP, EM-DAT, ND-GAIN, emisiones totales.

Tablas nuevas (todas con clave iso3 + anio), en datos/:
  pais_agro_suelo_tierra_anual.csv         KPI 1-3: tierra degradada, erosión, CO₂ de suelos agrícolas, cobertura
                                           invernal (Eurostat), uso de la tierra, ODS 2.4.1
  pais_agro_agrobiodiversidad_anual.csv    KPI 4-6: superficie de grandes commodities, transgénicos, aves
                                           agrícolas, recursos genéticos (ODS 2.5), tratados, ganado, explotaciones
                                           mixtas (Eurostat)
  pais_agro_insumos_nutrientes_anual.csv   KPI 7-9, 12: fertilizantes y plaguicidas por ha, balances de N y P,
                                           fijación biológica, plaguicidas y nitrato en aguas, antimicrobianos
  pais_agro_agua_anual.csv                 KPI 10-11: agua agrícola, riego, estrés hídrico, humedales, GIRH
  pais_agro_alimentacion_anual.csv         KPI 13-15: calorías, cereales (producción, comercio, forraje), frutas y
                                           hortalizas, proteína, desperdicio, anomalías de precios
  pais_agro_rural_conocimiento_anual.csv   KPI 16-18, 22-23, 29: tenencia y tamaño de explotaciones, género y
                                           tierra, empleo agrícola, pequeños productores, relevo generacional,
                                           apoyo público a la agricultura (OCDE: conocimiento, extensión,
                                           composición del apoyo), políticas agroambientales
  pais_agro_clima_territorio_anual.csv     KPI 20-21, 25-28: orgánico, deforestación por commodity, energía,
                                           CH₄ y N₂O agrícolas, CO₂ por uso del suelo, bosques, áreas protegidas,
                                           volatilidad del rendimiento

Fuentes (abiertas, sin clave): FAOSTAT descarga masiva (bulks-faostat.fao.org; cálculos en fao_agroecologia.py:
diversidad de cultivos, autoabastecimiento por grupo, pérdidas, balances de nutrientes, plaguicidas por tipo,
energía en el agro, intensidad de emisiones), Our World in Data (ourworldindata.org: FAOSTAT, ODS de la ONU y
estudios publicados), OCDE (sdmx.oecd.org), Eurostat (ec.europa.eu) y Banco Mundial (api.worldbank.org).
Conflictos, tierra e investigación (fuentes_extra_agro.py): EJAtlas (ejatlas.org), Land Matrix (landmatrix.org),
Global Witness (globalwitness.org, gráficos en datawrapper.dwcdn.net) y ASTI (dataportal.asti.cgiar.org).

Cómo ejecutarlo (desde la carpeta etl/, después de maestros/):
    python agroecologia/extraer_agroecologia.py           # todo
    python agroecologia/extraer_agroecologia.py matriz    # solo reescribe la matriz

Cada descarga se guarda comprimida en crudos/ (no se sube a GitHub). Con ETL_REFRESCAR=1 (lo pone
actualizar_mensual.py) se vuelve a bajar todo; sin eso se reusa lo bajado. Si una fuente falla y hay copia, se usa
la copia y se avisa (AVISO_FUENTE). Después correr paso3_dimensiones_nuevas.py y el modelo unificado.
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
import matriz_agroecologia as mk  # noqa: E402
import fao_agroecologia as fao  # noqa: E402
import fuentes_extra_agro as extra  # noqa: E402

REFRESCAR = os.environ.get("ETL_REFRESCAR") == "1"
ANIO_INICIO = 2000
ANIO_FIN = date.today().year
NAVEGADOR = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                           "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
URL_BM = "https://api.worldbank.org/v2"
URL_OWID = "https://ourworldindata.org/grapher/{slug}.csv?v=1&csvType=full&useColumnShortNames=true"
URL_OCDE = "https://sdmx.oecd.org/public/rest/data/{flujo}/{clave}"
URL_EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{dataset}"
# Clave SDMX de cada flujo de la OCDE: posiciones vacías = todos los códigos de esa dimensión
CLAVE_OCDE = {"OECD.TAD.ARP,DSD_AGRI_ENV@DF_AEI,": ".A.{medidas}.....",
              "OECD.TAD.ARP,DSD_AGR_POLIND@DF_MONEVA,": ".A.{medidas}..."}
# Códigos de Eurostat que no son ISO 3166-1 alfa-2
EUROSTAT_ISO2 = {"EL": "GR", "UK": "GB"}


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def maestro():
    return pd.read_csv(MAESTRO, keep_default_na=False)


def bajar(url, archivo, params=None, intentos=4, pausa=2, timeout=300):
    """Baja url a crudos/archivo.gz (o reusa la copia si no hay que refrescar) y devuelve los bytes."""
    destino = CRUDOS / f"{archivo}.gz"
    if destino.exists() and not REFRESCAR:
        return gzip.decompress(destino.read_bytes())
    for intento in range(intentos):
        try:
            r = requests.get(url, params=params, headers=NAVEGADOR, timeout=(20, timeout))
            r.raise_for_status()
            if archivo.startswith("bm_"):
                json.loads(r.content.decode("utf-8-sig"))  # el Banco Mundial a veces corta la respuesta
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


# ---------------------------------------------------------------------------
# Lectores por fuente: cada uno devuelve un DataFrame iso3, anio, valor
# ---------------------------------------------------------------------------
def leer_owid(v):
    d = pd.read_csv(io.BytesIO(bajar(URL_OWID.format(slug=v["codigo"]), f"owid_{v['codigo']}.csv")))
    assert v["columna_owid"] in d.columns, (v["codigo"], v["columna_owid"], list(d.columns))
    d = d[d.code.astype(str).str.len() == 3]
    return pd.DataFrame({"iso3": d.code.replace({"OWID_KOS": "XKX"}), "anio": d.year.astype(int),
                         "valor": pd.to_numeric(d[v["columna_owid"]], errors="coerce")})


def leer_bm(v):
    params = {"format": "json", "per_page": 20000, "date": f"{ANIO_INICIO}:{ANIO_FIN}"}
    datos = json.loads(bajar(f"{URL_BM}/country/all/indicator/{v['codigo']}", f"bm_{v['codigo']}.json",
                             params=params, intentos=6).decode("utf-8-sig"))
    assert len(datos) > 1 and datos[1], (v["codigo"], datos[0])
    assert datos[0]["pages"] == 1, v["codigo"]
    filas = [(d["countryiso3code"], int(d["date"]), d["value"]) for d in datos[1]
             if d["value"] is not None and d["countryiso3code"]]
    return pd.DataFrame(filas, columns=["iso3", "anio", "valor"])


_ocde = {}


def tabla_ocde(flujo):
    """Baja de una vez todas las medidas que la matriz pide de un flujo de la OCDE."""
    if flujo not in _ocde:
        medidas = sorted({v["codigo"] for v in mk.VARIABLES_DESCARGA if v.get("flujo") == flujo})
        clave = CLAVE_OCDE[flujo].format(medidas="+".join(medidas))
        nombre = "ocde_" + flujo.split("@")[1].strip(",") + ".csv"
        crudo = bajar(URL_OCDE.format(flujo=flujo, clave=clave), nombre,
                      params={"startPeriod": ANIO_INICIO, "dimensionAtObservation": "AllDimensions",
                              "format": "csvfile"})
        d = pd.read_csv(io.BytesIO(crudo), low_memory=False)
        d["OBS_VALUE"] = pd.to_numeric(d.OBS_VALUE, errors="coerce") * 10.0 ** d.UNIT_MULT.fillna(0)
        _ocde[flujo] = d.dropna(subset=["OBS_VALUE"])
    return _ocde[flujo]


def leer_ocde(v):
    d = tabla_ocde(v["flujo"])
    d = d[d.MEASURE == v["codigo"]]
    for dim, codigos in v["filtros"].items():
        d = d[d[dim].isin(codigos)]
    dims = [c for c in d.columns if c.isupper() and c not in (
        "DATAFLOW", "REF_AREA", "FREQ", "MEASURE", "TIME_PERIOD", "OBS_VALUE", "DECIMALS", "OBS_STATUS",
        "UNIT_MULT", "BASE_PER") and c not in v["filtros"]]
    # Las dimensiones no filtradas deben tener un solo código (si no, la variable estaría mal definida)
    varias = {c: d[c].dropna().unique().tolist() for c in dims if d[c].nunique() > 1}
    assert not varias, (v["columna"], varias)
    d = d.groupby(["REF_AREA", "TIME_PERIOD"], as_index=False).OBS_VALUE.sum(min_count=1)
    return pd.DataFrame({"iso3": d.REF_AREA, "anio": d.TIME_PERIOD.astype(int), "valor": d.OBS_VALUE})


_iso2 = None


def leer_eurostat(v):
    global _iso2
    if _iso2 is None:
        m = maestro()
        _iso2 = dict(zip(m.iso2, m.iso3))
        _iso2["XK"] = "XKX"
    filtro = v["filtro"]
    nombre = "eurostat_{}_{}.json".format(v["codigo"], "_".join(
        f"{k}-{'+'.join(w) if isinstance(w, list) else w}" for k, w in filtro.items()))
    params = [(k, x) for k, w in filtro.items() for x in (w if isinstance(w, list) else [w])]
    params += [("format", "JSON"), ("lang", "EN"), ("sinceTimePeriod", ANIO_INICIO)]
    j = json.loads(bajar(URL_EUROSTAT.format(dataset=v["codigo"]), nombre, params=params))
    assert "error" not in j, (v["codigo"], j.get("error"))
    ids, tam = j["id"], j["size"]
    cats = {d: {pos: cod for cod, pos in j["dimension"][d]["category"]["index"].items()} for d in ids}
    sumar = {d for d, w in filtro.items() if isinstance(w, list)}
    elegir = {}
    for d, n in zip(ids, tam):
        if d in ("geo", "time") or n == 1 or d in sumar:
            continue
        total = [p for p, c in cats[d].items() if c in ("TOTAL", "T", "_T")]
        assert total, (v["codigo"], d, list(cats[d].values())[:10])
        elegir[d] = total[0]
    filas = []
    for k, valor in j["value"].items():
        k, coords = int(k), {}
        for d, n in zip(reversed(ids), reversed(tam)):
            coords[d] = k % n
            k //= n
        if any(coords[d] != p for d, p in elegir.items()):
            continue
        geo = cats["geo"][coords["geo"]]
        iso3 = _iso2.get(EUROSTAT_ISO2.get(geo, geo))
        if iso3:
            filas.append((iso3, int(cats["time"][coords["time"]][:4]), float(valor)))
    d = pd.DataFrame(filas, columns=["iso3", "anio", "valor"])
    if sumar:  # solo se suman país-años con todas las categorías pedidas
        n = int(np.prod([len(filtro[s]) for s in sumar]))
        g = d.groupby(["iso3", "anio"]).valor
        d = g.sum().reset_index()[g.count().values == n]
    return d


LECTORES = {"OWID": leer_owid, "BM": leer_bm, "OCDE": leer_ocde, "EUROSTAT": leer_eurostat, "FAO": fao.leer_fao}
LECTORES |= {fuente: (lambda v, _f=f: _f(v, ANIO_INICIO, ANIO_FIN)) for fuente, f in extra.LECTORES_EXTRA.items()}


def leer(v):
    d = LECTORES[v["fuente"]](v)
    if v.get("completar_con"):  # completa solo los país-año que faltan con la fuente alternativa
        extra = leer(v["completar_con"])
        clave = set(zip(d.iso3, d.anio))
        extra = extra[[(i, a) not in clave for i, a in zip(extra.iso3, extra.anio)]]
        d = pd.concat([d, extra], ignore_index=True)
    return d


# ---------------------------------------------------------------------------
# Calculadas en la extracción
# ---------------------------------------------------------------------------
def volatilidad_rendimiento(largo):
    """Desvío estándar de Δln(rendimiento de cereales) en una ventana de 10 años (≥ 8 variaciones) × 100."""
    r = largo[largo.variable == "rendimiento_cereales_t_ha"].pivot_table(index="anio", columns="iso3",
                                                                         values="valor")
    # serie completa desde 1961 para que los primeros años del panel tengan ventana
    owid = pd.read_csv(io.BytesIO(bajar(URL_OWID.format(slug="cereal-yield"), "owid_cereal-yield.csv")))
    owid = owid[owid.code.astype(str).str.len() == 3]
    r = owid.pivot_table(index="year", columns="code",
                         values="cereals__00001717__yield__005412__tonnes_per_hectare")
    r = r.reindex(range(r.index.min(), r.index.max() + 1))
    dlog = np.log(r.where(r > 0)).diff()
    vol = dlog.rolling(10, min_periods=8).std() * 100
    vol = vol.stack().rename("valor").reset_index()
    vol.columns = ["anio", "iso3", "valor"]
    return vol


# ---------------------------------------------------------------------------
# Armado de las tablas
# ---------------------------------------------------------------------------
def bajar_todo():
    validos = set(maestro().iso3)
    largo = []
    for v in mk.VARIABLES_DESCARGA:
        d = leer(v)
        d = d[d.iso3.isin(validos) & d.anio.between(ANIO_INICIO, ANIO_FIN)].dropna()
        assert not d.duplicated(["iso3", "anio"]).any(), v["columna"]
        d["tabla"], d["variable"] = v["tabla"], v["columna"]
        largo.append(d)
        print(f"   {v['fuente']:<9}{v['codigo'][:44]:<46}{v['columna'][:52]:<54}{d.iso3.nunique():>4} países "
              f"{d.anio.min() if len(d) else '-'}-{d.anio.max() if len(d) else '-'}")
        assert len(d), f"{v['columna']}: sin datos"
    largo = pd.concat(largo, ignore_index=True)
    for v in mk.CALCULADAS_EXTRACCION:
        d = volatilidad_rendimiento(largo)
        d = d[d.iso3.isin(validos) & d.anio.between(ANIO_INICIO, ANIO_FIN)].dropna()
        d["tabla"], d["variable"] = v["tabla"], v["columna"]
        print(f"   calculada {v['columna']:<60}{d.iso3.nunique():>4} países {d.anio.min()}-{d.anio.max()}")
        largo = pd.concat([largo, d], ignore_index=True)

    DATOS.mkdir(parents=True, exist_ok=True)
    todas = mk.VARIABLES_DESCARGA + mk.CALCULADAS_EXTRACCION
    for tabla, archivo in mk.ARCHIVO_TABLA.items():
        cols = [v["columna"] for v in todas if v["tabla"] == tabla]
        t = largo[largo.tabla == tabla]
        ancho = t.pivot_table(index=["iso3", "anio"], columns="variable", values="valor", aggfunc="first")
        ancho = ancho.reset_index()
        ancho.columns.name = None
        ancho = ancho[["iso3", "anio"] + [c for c in cols if c in ancho]].sort_values(["iso3", "anio"])
        for c in ancho.columns:
            if c.startswith("es_"):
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
        print("== Descarga (FAOSTAT, FAO y ODS vía OWID, OCDE, Eurostat, Banco Mundial)")
        largo = bajar_todo()
    if "matriz" in pasos:
        print("== Matriz maestra de los 30 KPI")
        panel_cols = set(pd.read_csv(PANEL, nrows=0).columns) if PANEL.exists() else set()
        mk.escribir_matriz(AQUI, cobertura(largo), panel_cols)


if __name__ == "__main__":
    main()
