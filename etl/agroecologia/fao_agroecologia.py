"""Cálculos sobre las descargas masivas de FAOSTAT (bulks-faostat.fao.org) para los 30 KPI agroecológicos.

Cada variable con fuente "FAO" en matriz_agroecologia.py nombra un cálculo de CALCULOS y sus argumentos. Los
archivos se bajan una vez a crudos/fao/*.zip (ETL_REFRESCAR=1 los vuelve a bajar) y se leen una sola vez por corrida.
Países: el código M49 de FAOSTAT se pasa a ISO3 con pycountry; los agregados regionales y las entidades históricas
(URSS, Checoslovaquia, "China" con Taiwán, etc.) quedan afuera porque no tienen código ISO.
"""
import io
import os
import time
import zipfile
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import pycountry
import requests

AQUI = Path(__file__).resolve().parent
CRUDOS_FAO = AQUI / "crudos" / "fao"
REFRESCAR = os.environ.get("ETL_REFRESCAR") == "1"
URL_FAO = "https://bulks-faostat.fao.org/production/{archivo}"

ARCHIVOS = {
    "QCL": "Production_Crops_Livestock_E_All_Data_(Normalized).zip",
    "FBS": "FoodBalanceSheets_E_All_Data_(Normalized).zip",
    "RL": "Inputs_LandUse_E_All_Data_(Normalized).zip",
    "ESB": "Environment_Cropland_nutrient_budget_E_All_Data_(Normalized).zip",
    "GN": "Emissions_Agriculture_Energy_E_All_Data_(Normalized).zip",
    "RP": "Inputs_Pesticides_Use_E_All_Data_(Normalized).zip",
    "EI": "Environment_Emissions_intensities_E_All_Data_(Normalized).zip",
}
COLUMNAS = ["Area Code (M49)", "Item Code", "Item", "Element", "Year", "Unit", "Value"]


def bajar_fao(dataset, intentos=4):
    destino = CRUDOS_FAO / ARCHIVOS[dataset]
    if destino.exists() and not REFRESCAR:
        return destino
    for intento in range(intentos):
        try:
            r = requests.get(URL_FAO.format(archivo=ARCHIVOS[dataset]), timeout=(20, 600),
                             headers={"User-Agent": "word-data-etl/1.0"})
            r.raise_for_status()
            zipfile.ZipFile(io.BytesIO(r.content)).testzip()
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(r.content)
            return destino
        except (requests.RequestException, zipfile.BadZipFile) as error:
            if intento == intentos - 1:
                if destino.exists():
                    print(f"   AVISO_FUENTE FAOSTAT {dataset}: falló la descarga ({error}); se usa la copia anterior")
                    return destino
                raise
            time.sleep(2 ** (intento + 1))


def _iso3(m49):
    try:
        return pycountry.countries.get(numeric=f"{int(m49):03d}").alpha_3
    except (AttributeError, ValueError, TypeError):
        return None


@lru_cache(maxsize=None)
def tabla(dataset):
    """El CSV normalizado del dataset, con iso3 (sin agregados) y año."""
    zf = zipfile.ZipFile(bajar_fao(dataset))
    nombre = [n for n in zf.namelist() if n.endswith("(Normalized).csv")][0]
    try:
        d = pd.read_csv(zf.open(nombre), encoding="utf-8", usecols=COLUMNAS, low_memory=False)
    except UnicodeDecodeError:  # archivos viejos de FAOSTAT venían en latin1
        d = pd.read_csv(zf.open(nombre), encoding="latin1", usecols=COLUMNAS, low_memory=False)
    codigos = d["Area Code (M49)"].astype(str).str.strip("'")
    mapa = {c: _iso3(c) for c in codigos.unique()}
    d["iso3"] = codigos.map(mapa)
    d = d.dropna(subset=["iso3", "Value"]).rename(columns={"Year": "anio", "Value": "valor"})
    d["anio"] = d.anio.astype(int)
    return d


def _serie(dataset, item, elemento, por="Item"):
    d = tabla(dataset)
    d = d[(d[por] == item) & (d.Element == elemento)]
    assert len(d), (dataset, item, elemento)
    return d.groupby(["iso3", "anio"]).valor.sum()


def _items(dataset, items, elemento):
    """Suma de varios Item Code (ninguno puede faltar del dataset)."""
    d = tabla(dataset)
    d = d[d["Item Code"].isin(items) & (d.Element == elemento)]
    assert set(items) <= set(d["Item Code"]), (dataset, set(items) - set(d["Item Code"]), elemento)
    return d.groupby(["iso3", "anio"]).valor.sum()


def _df(s):
    s = s.replace([np.inf, -np.inf], np.nan).dropna()
    return s.rename("valor").reset_index()


# ---------------------------------------------------------------------------
# Producción (QCL): diversidad de la superficie cosechada
# ---------------------------------------------------------------------------
@lru_cache(maxsize=None)
def _diversidad():
    d = tabla("QCL")
    d = d[(d.Element == "Area harvested") & (d["Item Code"] < 1000) & (d.valor > 0)]  # sin agregados (17xx, 17530)
    tot = d.groupby(["iso3", "anio"]).valor.transform("sum")
    d = d.assign(p=d.valor / tot)
    g = d.groupby(["iso3", "anio"])
    shannon = g.p.apply(lambda p: float(-(p * np.log(p)).sum()))
    return pd.DataFrame({"shannon": shannon, "efectivo": np.exp(shannon), "principal": g.p.max() * 100,
                         "n": g.p.size()})


def diversidad_cultivos(medida):
    return _df(_diversidad()[medida])


# ---------------------------------------------------------------------------
# Hojas de balance (FBS, 2010 en adelante)
# ---------------------------------------------------------------------------
def autoabastecimiento(item):
    """FAO: tasa de autosuficiencia = producción / (producción + importación - exportación) × 100."""
    p = _items("FBS", [item], "Production")
    m = _items("FBS", [item], "Import quantity")
    x = _items("FBS", [item], "Export quantity")
    base = pd.concat([p, m, x], axis=1, keys=["p", "m", "x"]).dropna(subset=["p"]).fillna(0)
    oferta = base.p + base.m - base.x
    return _df((100 * base.p / oferta.where(oferta > 0)))


def perdidas(items):
    """Pérdidas registradas en la hoja de balance / oferta interna × 100 (mismos ítems)."""
    perd = _items("FBS", items, "Losses")
    oferta = _items("FBS", items, "Domestic supply quantity")
    return _df(100 * perd / oferta.where(oferta > 0).reindex(perd.index))


@lru_cache(maxsize=None)
def _kcal_produccion_tj():
    """Energía alimentaria de la producción interna: producción de cada ítem × su contenido energético implícito en
    la hoja de balance (kcal de la oferta alimentaria / toneladas de alimento). Ítems sin uso alimentario quedan
    afuera (subestima). 1 millón de kcal = 4,184 GJ."""
    d = tabla("FBS")
    d = d[d["Item Code"] < 2900]
    piv = d[d.Element.isin(["Production", "Food", "Food supply (kcal)"])].pivot_table(
        index=["iso3", "anio", "Item Code"], columns="Element", values="valor", aggfunc="sum")
    piv = piv.dropna(subset=["Production", "Food", "Food supply (kcal)"])
    piv = piv[piv.Food > 0]
    mkcal = piv.Production * piv["Food supply (kcal)"] / piv.Food  # millones de kcal
    return mkcal.groupby(["iso3", "anio"]).sum() * 4.184e-3  # TJ


def energia_alimentaria_produccion():
    return _df(_kcal_produccion_tj())


# ---------------------------------------------------------------------------
# Uso de la tierra (RL)
# ---------------------------------------------------------------------------
def tierra_cuota(numerador, denominador):
    """Superficie de uno o varios ítems de RL sobre la de otro × 100 (ambas en 1000 ha)."""
    num = sum(_serie("RL", i, "Area") for i in numerador) if isinstance(numerador, list) else \
        _serie("RL", numerador, "Area")
    den = _serie("RL", denominador, "Area")
    return _df(100 * num / den.where(den > 0).reindex(num.index))


def tierra_elemento(item, elemento):
    return _df(_serie("RL", item, elemento))


# ---------------------------------------------------------------------------
# Balance de nutrientes de las tierras de cultivo (ESB)
# ---------------------------------------------------------------------------
def nutrientes(item, elemento):
    return _df(_serie("ESB", item, elemento))


def n_organico_pct_entradas():
    """(Estiércol aplicado + fijación biológica) / entradas totales de N de las tierras de cultivo × 100."""
    e = "Cropland nitrogen"
    org = _serie("ESB", "Manure applied", e).add(_serie("ESB", "Biological fixation", e), fill_value=0)
    tot = _serie("ESB", "Input", e)
    return _df(100 * org.reindex(tot.index) / tot.where(tot > 0))


# ---------------------------------------------------------------------------
# Plaguicidas por tipo (RP)
# ---------------------------------------------------------------------------
def _cultivo_ha():
    return _serie("RL", "Cropland", "Area") * 1000


def plaguicidas_kg_ha(items):
    """Toneladas de uno o varios ítems de RP por hectárea de tierra de cultivo, en kg/ha."""
    t = sum(_serie("RP", i, "Agricultural Use") for i in items)
    ha = _cultivo_ha()
    return _df(1000 * t / ha.where(ha > 0).reindex(t.index))


def biopesticidas_pct():
    d = tabla("RP")
    bio = d[d.Item.str.endswith("Biopesticides") & (d.Element == "Agricultural Use")].groupby(["iso3", "anio"]).valor.sum()
    tot = _serie("RP", "Pesticides (total)", "Agricultural Use")
    return _df(100 * bio / tot.where(tot > 0).reindex(bio.index))


# ---------------------------------------------------------------------------
# Energía en la agricultura (GN) y emisiones por producto (EI)
# ---------------------------------------------------------------------------
def energia(item="Total Energy"):
    return _df(_serie("GN", item, "Energy use in agriculture"))


def energia_gj_ha():
    tj = _serie("GN", "Total Energy", "Energy use in agriculture")
    ha = _cultivo_ha()
    return _df(1000 * tj / ha.where(ha > 0).reindex(tj.index))


def energia_cuota(item):
    parte = _serie("GN", item, "Energy use in agriculture")
    tot = _serie("GN", "Total Energy", "Energy use in agriculture")
    return _df(100 * parte.reindex(tot.index) / tot.where(tot > 0))


def eroi_directo():
    """Energía alimentaria producida (TJ) / energía directa usada en la agricultura (TJ). No incluye la energía
    indirecta (fertilizantes, plaguicidas, maquinaria): no es un EROI completo."""
    tj = _serie("GN", "Total Energy", "Energy use in agriculture")
    kcal = _kcal_produccion_tj()
    return _df(kcal.reindex(tj.index) / tj.where(tj > 0))


def intensidad_emisiones(item):
    return _df(_serie("EI", item, "Emissions intensity"))


CALCULOS = {f.__name__: f for f in (
    diversidad_cultivos, autoabastecimiento, perdidas, energia_alimentaria_produccion, tierra_cuota,
    tierra_elemento, nutrientes, n_organico_pct_entradas, plaguicidas_kg_ha, biopesticidas_pct, energia,
    energia_gj_ha, energia_cuota, eroi_directo, intensidad_emisiones)}


def leer_fao(v):
    return CALCULOS[v["calculo"]](*v.get("args", []))
