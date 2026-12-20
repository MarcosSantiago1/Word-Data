"""
SALUD EPIDEMIOLÓGICA Y POBLACIONAL: datos de los 30 KPI del proyecto
"Country Epidemiological & Population Health Intelligence" (diciembre 2026), por país y año.

La matriz maestra (qué mide cada KPI, fórmulas, umbrales, sesgos, fuentes) está en matriz_kpi.py y
la escribe este mismo script en MATRIZ_MAESTRA_30_KPI.md, matriz_maestra_30_kpi.csv,
variables_kpi.csv y matriz_maestra_30_kpi.xlsx. Acá solo se bajan los datos.

Lo que el proyecto YA tenía no se vuelve a bajar (la matriz lo nombra por su columna): esperanza de vida,
mortalidad infantil, neonatal y de menores de 5, camas y médicos (Banco Mundial), suicidio cruda y
estandarizada, gasto en salud, diabetes, hipertensión, obesidad adulta, mortalidad ENT 30-70,
farmacéuticos, Gini, dieta saludable, migración, desastres climáticos, gobernanza (WGI).
Lo demográfico (fecundidad, estructura etaria, dependencia, tablas de vida, registro civil, SPI pilares
2 a 4) lo baja el paso demografia_poblacional/ (otro hilo): no se duplica.

Tablas nuevas (todas con clave iso3 + anio), en datos/:
  pais_epi_carga_mortalidad_anual.csv    KPI 1-4: HALE, mortalidad adulta, materna, mortinatos, ENT,
                                         tabaco, inactividad, TB, VIH, malaria, hepatitis B, ETD
  pais_epi_salud_mental_anual.csv        KPI 7-8: alcohol, psiquiatras, camas de salud mental, violencia
                                         de pareja, lesiones laborales fatales de migrantes
  pais_epi_sistema_salud_anual.csv       KPI 9-12: cobertura UHC y subíndices, gasto de bolsillo y
                                         catastrófico, camas OMS, tomógrafos, enfermería, cirujanos, cesáreas
  pais_epi_rsi_spar_anual.csv            KPI 13-16 (y partes de 10, 12, 19, 26, 29, 30): las 15 capacidades
                                         del Reglamento Sanitario Internacional (autoevaluación SPAR) y
                                         sus subindicadores clave; series anteriores (2010-2020)
  pais_epi_inmunizacion_ram_anual.csv    KPI 17-19: resistencia antimicrobiana (GLASS), 8 vacunas (WUENIC),
                                         disponibilidad de medicamentos esenciales
  pais_epi_determinantes_anual.csv       KPI 20-23: retraso de crecimiento por quintil y zona, nutrición,
                                         inseguridad alimentaria, agua, saneamiento e higiene, lesiones
                                         laborales, intoxicaciones
  pais_epi_ambiente_one_health_anual.csv KPI 24-26: PM2.5, mortalidad por contaminación del aire,
                                         combustibles limpios, desastres, calor, rabia, endemias zoonóticas
  pais_epi_informacion_gobernanza_anual.csv KPI 27-30: causas de muerte mal definidas, disponibilidad de
                                         datos UHC, encuesta de salud digital de la OMS (2015), SPI,
                                         ley de cobertura universal, ayuda externa en salud

Fuentes (todas abiertas, sin clave): OMS Global Health Observatory (ghoapi.azureedge.net),
Banco Mundial (api.worldbank.org) y OIT ILOSTAT (rplumber.ilo.org).

Cómo ejecutarlo (desde la carpeta etl/, después de maestros/):
    python salud_epidemiologica/extraer_salud_epidemiologica.py           # todo
    python salud_epidemiologica/extraer_salud_epidemiologica.py matriz    # solo reescribe la matriz

Cada descarga se guarda comprimida en crudos/ (no se sube a GitHub). Con ETL_REFRESCAR=1 (lo pone actualizar_mensual.py) se vuelve a
bajar todo; sin eso se reusa lo bajado. Si una fuente falla y hay copia, se usa la copia y se avisa.
Después correr paso3_dimensiones_nuevas.py (suma estas columnas al panel) y el modelo unificado.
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

import pandas as pd
import requests

AQUI = Path(__file__).resolve().parent
ETL = AQUI.parent
CRUDOS = AQUI / "crudos"
DATOS = AQUI / "datos"
MAESTRO = ETL / "maestros" / "paises_maestro.csv"
PANEL = ETL / "datos_procesados" / "paises_anual.csv"
sys.path.insert(0, str(AQUI))

import matriz_kpi as mk  # noqa: E402

REFRESCAR = os.environ.get("ETL_REFRESCAR") == "1"
ANIO_INICIO = 2000
ANIO_FIN = date.today().year
NAVEGADOR = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                           "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"}

URL_OMS = "https://ghoapi.azureedge.net/api"
URL_BM = "https://api.worldbank.org/v2"
URL_OIT = "https://rplumber.ilo.org/data/indicator/"

ARCHIVO_TABLA = {
    "carga": "pais_epi_carga_mortalidad_anual.csv",
    "salud_mental": "pais_epi_salud_mental_anual.csv",
    "sistema": "pais_epi_sistema_salud_anual.csv",
    "rsi": "pais_epi_rsi_spar_anual.csv",
    "inmunizacion_ram": "pais_epi_inmunizacion_ram_anual.csv",
    "determinantes": "pais_epi_determinantes_anual.csv",
    "ambiente": "pais_epi_ambiente_one_health_anual.csv",
    "informacion": "pais_epi_informacion_gobernanza_anual.csv",
}

# Respuestas de las encuestas de la OMS que pasan a 1/0 (el resto, como "Don't know", queda vacío)
SI_NO = {"yes": 1, "no": 0}


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def paises():
    return set(pd.read_csv(MAESTRO, usecols=["iso3"], keep_default_na=False).iso3)


def bajar(url, archivo, params=None, intentos=4, pausa=2):
    """Baja url a crudos/archivo.gz (o reusa la copia si no hay que refrescar) y devuelve los bytes.

    Se guarda comprimido: las respuestas de la OMS son JSON muy verbosos (de 450 MB pasan a ~25 MB).
    """
    destino = CRUDOS / f"{archivo}.gz"
    if destino.exists() and not REFRESCAR:
        return gzip.decompress(destino.read_bytes())
    for intento in range(intentos):
        try:
            r = requests.get(url, params=params, headers=NAVEGADOR, timeout=300)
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


def numero(texto):
    """'0.0 [0.0-0.0]' -> 0.0; '12 246 738' -> 12246738; '<0.1' y 'No data' -> None."""
    if texto is None:
        return None
    t = str(texto).split("[")[0].strip().replace("\u00a0", "").replace(" ", "")
    return float(t) if re.fullmatch(r"-?\d+(\.\d+)?", t) else None


# ---------------------------------------------------------------------------
# Lectores por fuente: cada uno devuelve un DataFrame iso3, anio, valor
# ---------------------------------------------------------------------------
_cache_oms = {}


def oms_filas(codigo):
    if codigo not in _cache_oms:
        filas = json.loads(bajar(f"{URL_OMS}/{codigo}", f"oms_{codigo}.json"))["value"]
        _cache_oms[codigo] = [f for f in filas if f.get("SpatialDimType") == "COUNTRY"]
    return _cache_oms[codigo]


def leer_oms(codigo, filtro, categorica=False):
    filas = []
    for f in oms_filas(codigo):
        if any(f.get(k) != v for k, v in filtro.items()):
            continue
        if categorica:
            texto = str(f.get("Value") or "").strip().lower()
            mapa = mk.MAPA_CATEGORIAS.get(codigo)
            if mapa:
                valor = mapa.get(texto)
            else:  # "No - no separate policy but included in the eHealth strategy" cuenta como no
                valor = SI_NO.get(texto, 0 if texto.startswith("no - ") else None)
        else:
            valor = f.get("NumericValue")
            if valor is None:
                valor = numero(f.get("Value"))
        if valor is not None and f.get("TimeDim") is not None:
            filas.append((f["SpatialDim"], int(f["TimeDim"]), float(valor)))
    return pd.DataFrame(filas, columns=["iso3", "anio", "valor"])


def leer_bm(codigo, _filtro, _categorica=False):
    datos = json.loads(bajar(f"{URL_BM}/country/all/indicator/{codigo}", f"bm_{codigo}.json",
                             params={"format": "json", "per_page": 20000, "date": f"{ANIO_INICIO}:{ANIO_FIN}"}))
    assert len(datos) > 1 and datos[1], (codigo, datos[0])
    assert datos[0]["pages"] == 1, codigo
    filas = [(d["countryiso3code"], int(d["date"]), d["value"]) for d in datos[1]
             if d["value"] is not None and d["countryiso3code"]]
    return pd.DataFrame(filas, columns=["iso3", "anio", "valor"])


def leer_oit(codigo, filtro, _categorica=False):
    d = pd.read_csv(io.BytesIO(bajar(URL_OIT, f"oit_{codigo}.csv",
                                     params={"id": codigo, "type": "code", "format": ".csv"})))
    for k, v in filtro.items():
        d = d[d[k] == v]
    d = d.assign(iso3=d.ref_area.replace({"KOS": "XKX"}))
    # Si un país-año tiene dos fuentes, ILOSTAT las lista a las dos: queda la primera que publica
    d = d.drop_duplicates(["iso3", "time"])
    return pd.DataFrame({"iso3": d.iso3, "anio": d.time.astype(int), "valor": d.obs_value})


LECTORES = {"OMS": leer_oms, "BM": leer_bm, "OIT": leer_oit}


# ---------------------------------------------------------------------------
# Armado de las tablas
# ---------------------------------------------------------------------------
def bajar_todo():
    validos = paises()
    largo = []
    for v in mk.VARIABLES_DESCARGA:
        d = LECTORES[v["fuente"]](v["codigo"], v.get("filtro", {}), v.get("categorica", False))
        d = d[d.iso3.isin(validos) & d.anio.between(ANIO_INICIO, ANIO_FIN)].dropna()
        d = d.drop_duplicates(["iso3", "anio"])
        if v.get("escala"):
            d["valor"] = d.valor * v["escala"]
        d["tabla"], d["variable"] = v["tabla"], v["columna"]
        largo.append(d)
        print(f"   {v['fuente']:<4}{v['codigo']:<36}{v['columna']:<52}{d.iso3.nunique():>4} países "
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
        for c in ancho.columns:
            if c.startswith(("es_", "n_", "muertes_", "casos_", "personas_", "tecnicos_", "trabajadores_")):
                ancho[c] = ancho[c].round().astype("Int64")
        assert not ancho.duplicated(["iso3", "anio"]).any(), tabla
        ancho.to_csv(DATOS / archivo, index=False)
        print(f"   -> {archivo}: {len(ancho):,} filas, {ancho.iso3.nunique()} países, "
              f"{ancho.anio.min()}-{ancho.anio.max()}, {len(ancho.columns) - 2} columnas")
    return largo


def cobertura(largo=None):
    """Por variable: países con dato, primer y último año, y países con dato en los últimos 5 años."""
    if largo is None:
        partes = []
        for tabla, archivo in ARCHIVO_TABLA.items():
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
        print("== Descarga (OMS, Banco Mundial, OIT)")
        largo = bajar_todo()
    if "matriz" in pasos:
        print("== Matriz maestra de los 30 KPI")
        panel_cols = set(pd.read_csv(PANEL, nrows=0).columns) if PANEL.exists() else set()
        mk.escribir_matriz(AQUI, cobertura(largo), panel_cols)


if __name__ == "__main__":
    main()
