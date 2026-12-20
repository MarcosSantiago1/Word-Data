"""
DESARROLLO URBANO, VIVIENDA E INTELIGENCIA ESPACIAL: datos de los 30 KPI del proyecto
"Country Urban Development, Real Estate & Spatial Intelligence" (diciembre 2026), por país y año.

La matriz maestra (qué mide cada KPI, de iure vs de facto, fórmulas, referencias, fuentes, vacíos) está en
matriz_desarrollo_urbano.py y la escribe este mismo script en MATRIZ_MAESTRA_30_KPI.md, matriz_maestra_30_kpi.csv,
variables_kpi.csv y matriz_maestra_30_kpi.xlsx. Acá solo se bajan y agregan los datos.

Lo que el proyecto YA tenía no se vuelve a bajar (la matriz lo nombra por su columna): urbanización, primacía,
densidad y tugurios (demografia_poblacional), agua y saneamiento básicos y PM2.5 urbano (salud_epidemiologica),
homicidios, banda ancha, WGI, EM-DAT (panel y fuentes_nuevas), registro de la propiedad y catastro (estado_derecho),
metro por país (metro_ciudades). El GHSL Urban Centre Database ya está bajado por riesgo_ciudades_mundo/bajar_ghsl.py:
acá solo se agrega por país.

Tablas nuevas (todas con clave iso3 + anio), en datos/:
  pais_urb_normativa_permisos_anual.csv       KPI 1, 2, 17, 18, 19: Doing Business (permisos de obra, control de
                                              calidad de la edificación), Enterprise Surveys (días reales de
                                              permiso, sobornos, suelo), inversión privada en infraestructura (PPI)
  pais_urb_servicios_infraestructura_anual.csv KPI 10, 11, 26: agua y saneamiento seguros urbanos (JMP), electricidad
                                              urbana, pérdidas, SAIDI/SAIFI, cortes y faltantes de agua de empresas
  pais_urb_ods11_habitat_anual.csv            KPI 3, 7, 12, 13, 16, 21, 22: ODS 11 de la ONU vía Our World in Data
                                              (vivienda inadecuada, transporte público, residuos, patrimonio,
                                              política urbana nacional, estrategias locales de riesgo)
  pais_urb_habitabilidad_europa_anual.csv     KPI 7, 12, 24, 26: Eurostat (hacinamiento, privación severa,
                                              sobrecarga de costo, ruido, contaminación y delito en ciudades;
                                              residuos municipales)
  pais_urb_forma_urbana_ghsl_anual.csv        KPI 4, 5, 6, 9, 13, 19, 20, 21, 22, 23, 27, 29, 30: agregados por
                                              país de los 11.422 centros urbanos GHSL (densidad, consumo de suelo y
                                              ODS 11.3.1, altura, mixtura, verde, calor, zonas climáticas locales,
                                              exposición a inundación y sismo, acceso a hospitales, red vial,
                                              infraestructura crítica, CO₂ residencial); años = épocas GHSL

Fuentes (abiertas, sin clave): Banco Mundial (api.worldbank.org), Our World in Data (ourworldindata.org),
Eurostat (ec.europa.eu) y GHSL (jeodpp.jrc.ec.europa.eu, vía riesgo_ciudades_mundo).

Cómo ejecutarlo (desde la carpeta etl/, después de maestros/ y de riesgo_ciudades_mundo/bajar_ghsl.py):
    python desarrollo_urbano/extraer_desarrollo_urbano.py           # todo
    python desarrollo_urbano/extraer_desarrollo_urbano.py matriz    # solo reescribe la matriz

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
import unicodedata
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
GHSL = ETL / "riesgo_ciudades_mundo" / "crudos" / "ghsl" / "csv"

sys.dont_write_bytecode = True
sys.path.insert(0, str(AQUI))
import matriz_desarrollo_urbano as mk  # noqa: E402

REFRESCAR = os.environ.get("ETL_REFRESCAR") == "1"
ANIO_INICIO = 2000
ANIO_FIN = date.today().year
NAVEGADOR = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                           "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
URL_BM = "https://api.worldbank.org/v2"
URL_OWID = "https://ourworldindata.org/grapher/{slug}.csv?v=1&csvType=full&useColumnShortNames=true"
URL_EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{dataset}"

# Nombres de país del GHSL que no coinciden con el maestro
GHSL_ISO3 = {"Democratic Republic of the Congo": "COD", "Slovakia": "SVK", "Turkey": "TUR", "Egypt": "EGY",
             "Palestine": "PSE", "Kyrgyzstan": "KGZ", "North Korea": "PRK", "South Korea": "KOR"}
# Códigos de Eurostat que no son ISO 3166-1 alfa-2
EUROSTAT_ISO2 = {"EL": "GR", "UK": "GB"}


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def maestro():
    return pd.read_csv(MAESTRO, keep_default_na=False)


def bajar(url, archivo, params=None, intentos=4, pausa=2):
    """Baja url a crudos/archivo.gz (o reusa la copia si no hay que refrescar) y devuelve los bytes."""
    destino = CRUDOS / f"{archivo}.gz"
    if destino.exists() and not REFRESCAR:
        return gzip.decompress(destino.read_bytes())
    for intento in range(intentos):
        try:
            r = requests.get(url, params=params, headers=NAVEGADOR, timeout=(20, 300))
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
    params = {"format": "json", "per_page": 20000, "date": f"{ANIO_INICIO}:{ANIO_FIN}"}
    if v.get("fuente_bm"):  # indicadores archivados que solo responden indicando la base (Doing Business = 1)
        params["source"] = v["fuente_bm"]
    datos = json.loads(bajar(f"{URL_BM}/country/all/indicator/{v['codigo']}", f"bm_{v['codigo']}.json",
                             params=params))
    assert len(datos) > 1 and datos[1], (v["codigo"], datos[0])
    assert datos[0]["pages"] == 1, v["codigo"]
    filas = [(d["countryiso3code"], int(d["date"]), d["value"], d["country"]["value"]) for d in datos[1]
             if d["value"] is not None and d["countryiso3code"]]
    d = pd.DataFrame(filas, columns=["iso3", "anio", "valor", "nombre"])
    # Doing Business publica también las ciudades relevadas en 11 países (Beijing, Shanghai, São Paulo, ...) con el
    # iso3 del país: cuando hay varias filas por país-año queda la nacional (promedio ponderado por población).
    varias = d.duplicated(["iso3", "anio"], keep=False)
    d = d[~varias | d.nombre.isin(nombres_paises_bm())]
    assert not d.duplicated(["iso3", "anio"]).any(), v["codigo"]
    return d.drop(columns="nombre")


_nombres_bm = None


def nombres_paises_bm():
    global _nombres_bm
    if _nombres_bm is None:
        j = json.loads(bajar(f"{URL_BM}/country", "bm_paises.json", params={"format": "json", "per_page": 500}))
        _nombres_bm = {c["name"] for c in j[1]}
    return _nombres_bm


def leer_owid(v):
    d = pd.read_csv(io.BytesIO(bajar(URL_OWID.format(slug=v["codigo"]), f"owid_{v['codigo']}.csv")))
    d = d[d.code.astype(str).str.len() == 3]
    d = pd.DataFrame({"iso3": d.code.replace({"OWID_KOS": "XKX"}), "anio": d.year.astype(int),
                      "valor": pd.to_numeric(d[v["columna_owid"]], errors="coerce")})
    if v.get("rango"):  # descarta valores imposibles (p. ej. 152 % en el Monitor de Sendai)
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
    j = json.loads(bajar(URL_EUROSTAT.format(dataset=v["codigo"]), nombre,
                         params={**v["filtro"], "format": "JSON", "lang": "EN", "sinceTimePeriod": ANIO_INICIO}))
    assert "error" not in j, (v["codigo"], j.get("error"))
    ids, tam = j["id"], j["size"]
    cats = {d: {pos: cod for cod, pos in j["dimension"][d]["category"]["index"].items()} for d in ids}
    # Dimensiones que quedaron con más de una categoría: se toma el total
    elegir = {}
    for d, n in zip(ids, tam):
        if d in ("geo", "time") or n == 1:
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
    return pd.DataFrame(filas, columns=["iso3", "anio", "valor"])


LECTORES = {"BM": leer_bm, "OWID": leer_owid, "EUROSTAT": leer_eurostat}


# ---------------------------------------------------------------------------
# GHSL Urban Centre Database: agregación por país
# ---------------------------------------------------------------------------
def _tema(tema):
    f = GHSL / f"GHS_UCDB_THEME_{tema}_GLOBE_R2024A.csv"
    try:
        d = pd.read_csv(f, encoding="utf-8-sig", low_memory=False)
    except UnicodeDecodeError:
        d = pd.read_csv(f, encoding="latin1", low_memory=False)
    d.columns = d.columns.str.replace("ï»¿", "").str.replace(" ", "")
    d = d.set_index("ID_UC_G0")
    texto = {"GC_UCN_MAI_2025", "GC_UCN_LIS_2025", "GC_CNT_GAD_2025", "GC_CNT_UNN_2025", "GC_DEV_WIG_2025",
             "GC_DEV_USR_2025", "GC_PLS_SCR_2025"}
    for c in d.columns:
        if c not in texto and not pd.api.types.is_numeric_dtype(d[c]):
            d[c] = pd.to_numeric(d[c], errors="coerce")  # "-" = sin dato
    return d


def _norm(s):
    return unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower().strip()


def centros_urbanos():
    """Tabla base: un centro urbano por fila con su iso3, superficie y población por época."""
    g = _tema("GENERAL_CHARACTERISTICS")
    m = maestro()
    nombres = {}
    for c in ["nombre_en", "nombre_oficial_en", "nombre_es", "nombre_es_banco_mundial"]:
        for iso3, n in zip(m.iso3, m[c]):
            if n:
                nombres.setdefault(_norm(n), iso3)
    def iso(r):
        return (GHSL_ISO3.get(r.GC_CNT_GAD_2025) or nombres.get(_norm(r.GC_CNT_GAD_2025))
                or nombres.get(_norm(r.GC_CNT_UNN_2025)))
    g["iso3"] = g.apply(iso, axis=1)
    sin = g[g.iso3.isna()].GC_CNT_GAD_2025.value_counts()
    assert sin.empty, f"centros GHSL sin país: {sin.to_dict()}"
    return g[["iso3", "GC_UCA_KM2_2025", "GC_POP_TOT_2025"]]


def _cols(d, prefijo):
    """{año: columna} para columnas prefijo_AAAA."""
    return {int(c[-4:]): c for c in d.columns if c.startswith(prefijo + "_") and c[-4:].isdigit()
            and len(c) == len(prefijo) + 5}


def agregar_ghsl():
    base = centros_urbanos()
    gh = _tema("GHSL").join(base[["iso3"]])
    pob = _cols(gh, "GH_POP_TOT")
    bus = _cols(gh, "GH_BUS_TOT")
    nre = _cols(gh, "GH_BUS_NRE")
    epocas = [a for a in sorted(pob) if a <= ANIO_FIN]
    filas = []

    def suma(df, col):
        return df.groupby("iso3")[col].sum(min_count=1)

    def ponderado(df, col, peso):
        x = df[[col, peso, "iso3"]].dropna()
        x = x[x[peso] > 0]
        return (x[col] * x[peso]).groupby(x.iso3).sum() / x[peso].groupby(x.iso3).sum()

    def agregar(nombre, serie, anio):
        s = serie.replace([np.inf, -np.inf], np.nan).dropna()
        filas.extend((i, anio, nombre, float(v)) for i, v in s.items())

    area = suma(base, "GC_UCA_KM2_2025")
    grandes = set(base.index[base.GC_POP_TOT_2025 >= 1_000_000])
    principales = set(base.groupby("iso3").GC_POP_TOT_2025.idxmax())
    agregar("n_centros_urbanos", base.groupby("iso3").size(), 2025)
    for a in epocas:
        p, b, n = suma(gh, pob[a]), suma(gh, bus[a]), suma(gh, nre[a])
        agregar("poblacion_centros_urbanos", p, a)
        agregar("densidad_centros_urbanos_hab_km2", p / area, a)
        agregar("densidad_neta_construida_hab_ha", p / (b / 1e4), a)
        agregar("superficie_construida_m2_hab", b / p, a)
        agregar("construido_no_residencial_pct", 100 * n / b, a)
        agregar("superficie_no_residencial_m2_hab", n / p, a)
        agregar("poblacion_centros_intermedios_pct", 100 * gh[~gh.index.isin(grandes)].groupby("iso3")[pob[a]].sum() / p, a)
        if a - 10 in pob:
            p0, b0 = suma(gh, pob[a - 10]), suma(gh, bus[a - 10])
            lcr = 100 * np.log(b / b0) / 10
            pgr = 100 * np.log(p / p0) / 10
            agregar("consumo_suelo_tasa_anual_pct", lcr, a)
            agregar("crecimiento_poblacion_centros_tasa_anual_pct", pgr, a)
            # con población casi estancada (< 0,1 % anual) el cociente no tiene sentido
            agregar("ratio_consumo_suelo_crecimiento_poblacion", (lcr / pgr).where(pgr >= 0.1), a)
    # Altura y verticalización (2020)
    agregar("altura_media_edificacion_m", ponderado(gh, "GH_BUH_AVG_2020", "GH_POP_TOT_2020"), 2020)
    res = gh[["GH_BUT_S11_2020", "GH_BUT_S12_2020", "GH_BUT_S13_2020"]].sum(axis=1, min_count=1)
    agregar("residencial_8_pisos_o_mas_pct", 100 * suma(gh, "GH_BUT_S13_2020") / res.groupby(gh.iso3).sum(), 2020)
    agregar("residencial_1_2_pisos_pct", 100 * suma(gh, "GH_BUT_S11_2020") / res.groupby(gh.iso3).sum(), 2020)
    agregar("construido_antes_1975_pct", ponderado(gh, "GH_AGE_S75_2025", "GH_BUS_TOT_2025"), 2025)
    agregar("construido_2015_2025_pct", ponderado(gh, "GH_AGE_S25_2025", "GH_BUS_TOT_2025"), 2025)

    # Verde (1985-2025)
    gr = _tema("GREENNESS").join(gh[["iso3"] + list(pob.values()) + list(bus.values())])
    sd = _tema("SDG").join(gh[["iso3"] + list(pob.values())])
    for a, c in _cols(gr, "GR_AVG_GRN").items():
        agregar("verdor_medio_ndvi", ponderado(gr, c, pob[a]), a)
    for a, c in _cols(sd, "SD_POP_HGR").items():
        agregar("poblacion_zonas_verdor_alto_pct", ponderado(sd, c, pob[a]), a)
    agregar("altura_dosel_arboreo_m", ponderado(gr, "GR_CTH_AVG_2020", "GH_POP_TOT_2020"), 2020)

    # Calor y zonas climáticas locales
    cl = _tema("CLIMATE").join(gh[["iso3"] + list(pob.values())]).copy()
    for a, c in _cols(cl, "CL_UTC_T32").items():
        agregar("dias_estres_termico_utci32", ponderado(cl, c, pob[max(1975, a)]), a)
    lcz = [f"CL_LCZ_A{i:02d}_2025" for i in range(1, 18)]
    con_lcz = cl[lcz].notna().any(axis=1)
    cl.loc[con_lcz, lcz] = cl.loc[con_lcz, lcz].fillna(0)  # "-" = clase ausente en ese centro
    for nombre, clases in {"lcz_compacto_pct": [1, 2, 3], "lcz_abierto_bajo_pct": [6],
                           "lcz_industria_pesada_pct": [10],
                           "lcz_arbolado_pct": [11, 12], "lcz_pavimentado_pct": [15]}.items():
        cl["_x"] = cl[[f"CL_LCZ_A{i:02d}_2025" for i in clases]].sum(axis=1, min_count=1)
        agregar(nombre, ponderado(cl[con_lcz], "_x", "GC_UCA_KM2_2025"), 2025)

    # Exposición a inundación y sismo (épocas)
    ex = _tema("EXPOSURE").join(gh[["iso3"] + list(pob.values()) + list(bus.values())])
    for a in epocas:
        p, b = suma(ex, pob[a]), suma(ex, bus[a])
        agregar("poblacion_inundacion_fluvial_100a_pct", 100 * suma(ex, f"EX_100_POP_{a}") / p, a)
        agregar("poblacion_inundacion_fluvial_10a_pct", 100 * suma(ex, f"EX_010_POP_{a}") / p, a)
        agregar("construido_inundacion_fluvial_100a_pct", 100 * suma(ex, f"EX_100_BUS_{a}") / b, a)
        agregar("poblacion_inundacion_costera_100a_pct", 100 * suma(ex, f"EX_CF1_POP_{a}") / p, a)
        baja = ex[[f"EX_L05_POP_{a}", f"EX_L10_POP_{a}"]].sum(axis=1, min_count=1)
        agregar("poblacion_cota_menor_10m_pct", 100 * baja.groupby(ex.iso3).sum() / p, a)
        sismo = ex[[f"EX_E{i:02d}_POP_{a}" for i in range(6, 11)]].sum(axis=1, min_count=1)
        agregar("poblacion_sismo_mmi6_pct", 100 * sismo.groupby(ex.iso3).sum() / p, a)

    # Salud: acceso a hospitales y farmacias (2025), hospitales mapeados (2024)
    hl = _tema("HEALTH").join(gh[["iso3", "GH_POP_TOT_2025"]])
    p25 = suma(hl, "GH_POP_TOT_2025")
    agregar("poblacion_acceso_hospital_1km_pct", 100 * suma(hl, "HL_POP_HOS_2025") / p25, 2025)
    agregar("poblacion_acceso_farmacia_1km_pct", 100 * suma(hl, "HL_POP_PHA_2025") / p25, 2025)
    agregar("hospitales_x100k_hab_centros", 1e5 * suma(hl, "HL_FCL_HOS_2024") / p25, 2025)
    hp, hr = hl[hl.index.isin(principales)], hl[~hl.index.isin(principales)]
    agregar("acceso_hospital_ciudad_principal_pct",
            100 * suma(hp, "HL_POP_HOS_2025") / suma(hp, "GH_POP_TOT_2025"), 2025)
    agregar("acceso_hospital_resto_centros_pct",
            100 * suma(hr, "HL_POP_HOS_2025") / suma(hr, "GH_POP_TOT_2025"), 2025)

    # Infraestructura: red vial (2024, se informa en 2025 con la delimitación) e índice CISI (2020)
    inf = _tema("INFRASTRUCTURES").join(gh[["iso3", "GH_POP_TOT_2020"]])
    agregar("densidad_vial_km_km2", suma(inf, "IN_ROA_LEN_2024") / 1000 / area, 2025)
    for nombre, c in {"cisi_infraestructura_critica": "ALL", "cisi_energia": "ENE", "cisi_transporte": "TRA",
                      "cisi_agua": "WAT", "cisi_residuos": "WAS", "cisi_telecomunicaciones": "TEL",
                      "cisi_salud": "HEA", "cisi_educacion": "EDU"}.items():
        agregar(nombre, ponderado(inf, f"IN_CIS_{c}_2020", "GH_POP_TOT_2020"), 2020)

    # CO2 residencial por habitante (épocas hasta 2020)
    em = _tema("EMISSIONS").join(gh[["iso3"] + list(pob.values())])
    for a, c in _cols(em, "EM_CO2_RES").items():
        if a in pob:
            agregar("co2_residencial_t_hab_centros", suma(em, c) / suma(em, pob[a]), a)

    largo = pd.DataFrame(filas, columns=["iso3", "anio", "variable", "valor"])
    largo["tabla"] = "forma"
    esperadas = {v["columna"] for v in mk.VARIABLES_GHSL}
    assert set(largo.variable) == esperadas, esperadas ^ set(largo.variable)
    return largo


# ---------------------------------------------------------------------------
# Armado de las tablas
# ---------------------------------------------------------------------------
def bajar_todo():
    validos = set(maestro().iso3)
    largo = []
    for v in mk.VARIABLES_DESCARGA:
        d = LECTORES[v["fuente"]](v)
        d = d[d.iso3.isin(validos) & d.anio.between(ANIO_INICIO, ANIO_FIN)].dropna()
        d = d.drop_duplicates(["iso3", "anio"])
        d["tabla"], d["variable"] = v["tabla"], v["columna"]
        largo.append(d)
        print(f"   {v['fuente']:<9}{v['codigo'][:44]:<46}{v['columna']:<50}{d.iso3.nunique():>4} países "
              f"{d.anio.min() if len(d) else '-'}-{d.anio.max() if len(d) else '-'}")
    print("   GHSL: agregando 11.422 centros urbanos por país")
    g = agregar_ghsl()
    g = g[g.iso3.isin(validos)]
    print(f"   GHSL     {g.variable.nunique()} variables, {g.iso3.nunique()} países, {g.anio.min()}-{g.anio.max()}")
    largo = pd.concat(largo + [g], ignore_index=True)

    DATOS.mkdir(parents=True, exist_ok=True)
    todas = mk.VARIABLES_DESCARGA + mk.VARIABLES_GHSL
    for tabla, archivo in mk.ARCHIVO_TABLA.items():
        cols = [v["columna"] for v in todas if v["tabla"] == tabla]
        t = largo[largo.tabla == tabla]
        ancho = t.pivot_table(index=["iso3", "anio"], columns="variable", values="valor", aggfunc="first")
        ancho = ancho.reset_index()
        ancho.columns.name = None
        ancho = ancho[["iso3", "anio"] + [c for c in cols if c in ancho]].sort_values(["iso3", "anio"])
        for c in ancho.columns:
            if c.startswith(("es_", "n_")) or c == "poblacion_centros_urbanos":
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
        print("== Descarga (Banco Mundial, ODS vía OWID, Eurostat) y agregación del GHSL")
        largo = bajar_todo()
    if "matriz" in pasos:
        print("== Matriz maestra de los 30 KPI")
        panel_cols = set(pd.read_csv(PANEL, nrows=0).columns) if PANEL.exists() else set()
        mk.escribir_matriz(AQUI, cobertura(largo), panel_cols)


if __name__ == "__main__":
    main()
