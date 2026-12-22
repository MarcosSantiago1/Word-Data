"""
SISTEMA EDUCATIVO: datos de los 30 KPI de calidad, equidad y capacidad del sistema escolar (diciembre 2026), por
país y año.

La matriz (qué mide cada KPI, fórmula, fuente oficial, señal de alerta roja, vacíos) está en matriz_educacion.py y
la escribe este mismo script en MATRIZ_30_KPI_EDUCACION.md, matriz_maestra_30_kpi.csv, variables_kpi.csv y
matriz_maestra_30_kpi.xlsx. Acá solo se bajan los datos.

Lo que el proyecto YA tenía no se vuelve a bajar (la matriz lo nombra por su columna): PISA medio (macroeconomia),
alfabetización, años esperados y LAYS (indicadores_sociales_digitales), usuarios de internet (fuentes_nuevas).
El gasto en educación queda fuera a propósito (el pedido excluye presupuestos agregados).

Tablas nuevas (todas con clave iso3 + anio), en datos/:
  pais_edu_aprendizajes_anual.csv            KPI 1-4: nivel mínimo ODS 4.1.1 (UIS), TIMSS/PIRLS/LLECE/PISA
                                             (EdStats), pobreza de aprendizaje, competencias digitales ODS 4.4.1,
                                             puntaje armonizado del HCI
  pais_edu_trayectorias_anual.csv            KPI 6-10: inicial, finalización ODS 4.1.2, supervivencia, sobreedad,
                                             no escolarización, repitencia, matrícula y graduación superior
  pais_edu_equidad_anual.csv                 KPI 11-15: quintiles, rural/urbano, discapacidad, género y STEM,
                                             matrícula privada
  pais_edu_docencia_anual.csv                KPI 16, 18, 19: docentes calificados ODS 4.c.1, horas obligatorias y
                                             tamaño de aula (OCDE), alumnos por docente
  pais_edu_infraestructura_anual.csv         KPI 21, 23, 24: servicios básicos, internet y computadoras en las
                                             escuelas (ODS 4.a.1)
  pais_edu_pertinencia_gobernanza_anual.csv  KPI 26, 27, 29: ETP y dual, acoso escolar y ataques, evaluaciones
                                             nacionales aplicadas

Fuentes (abiertas, sin clave): UIS (api.uis.unesco.org), Banco Mundial (api.worldbank.org), OCDE (sdmx.oecd.org).

Cómo ejecutarlo (desde la carpeta etl/, después de maestros/):
    python educacion_sistema/extraer_educacion_sistema.py           # todo
    python educacion_sistema/extraer_educacion_sistema.py matriz    # solo reescribe la matriz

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
from concurrent.futures import ThreadPoolExecutor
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

sys.dont_write_bytecode = True
sys.path.insert(0, str(AQUI))
import matriz_educacion as mk  # noqa: E402

REFRESCAR = os.environ.get("ETL_REFRESCAR") == "1"
ANIO_INICIO = 2000
ANIO_FIN = date.today().year
NAVEGADOR = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                           "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
URL_UIS = "https://api.uis.unesco.org/api/public/data/indicators"
URL_BM = "https://api.worldbank.org/v2"
URL_OCDE = "https://sdmx.oecd.org/public/rest/data/{flujo}/all"
# Estados de observación de la OCDE que son valores faltantes
OCDE_FALTANTE = {"M", "O", "L"}


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def maestro():
    return pd.read_csv(MAESTRO, keep_default_na=False)


def bajar(url, archivo, params=None, intentos=4, pausa=2, headers=None):
    """Baja url a crudos/archivo.gz (o reusa la copia si no hay que refrescar) y devuelve los bytes."""
    destino = CRUDOS / f"{archivo}.gz"
    if destino.exists() and not REFRESCAR:
        return gzip.decompress(destino.read_bytes())
    for intento in range(intentos):
        try:
            r = requests.get(url, params=params, headers={**NAVEGADOR, **(headers or {})}, timeout=(20, 400))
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
# Lectores por fuente: cada uno devuelve un DataFrame iso3, anio, valor por variable
# ---------------------------------------------------------------------------
def leer_uis(variables, lote):
    """UIS: un pedido por tabla con todos sus indicadores (el API acepta varios `indicator`)."""
    codigos = sorted({v["codigo"] for v in variables})
    params = [("indicator", c) for c in codigos] + [("start", ANIO_INICIO), ("end", ANIO_FIN),
                                                     ("geoUnitType", "NATIONAL")]
    j = json.loads(bajar(URL_UIS, f"uis_{lote}.json", params=params))
    assert not j.get("hints"), (lote, j.get("hints"))  # el API avisa acá si el pedido quedó truncado
    d = pd.DataFrame(j["records"])
    faltan = set(codigos) - set(d.indicatorId)
    if faltan:
        print(f"   AVISO: el UIS no devolvió datos para {sorted(faltan)}")
    d = d.rename(columns={"geoUnit": "iso3", "year": "anio", "value": "valor"})
    salida = {}
    for v in variables:
        salida[v["columna"]] = d.loc[d.indicatorId == v["codigo"], ["iso3", "anio", "valor"]]
    return salida


def leer_bm(v):
    params = {"format": "json", "per_page": 30000, "date": f"{ANIO_INICIO}:{ANIO_FIN}"}
    if v.get("fuente_bm"):
        params["source"] = v["fuente_bm"]
    datos = json.loads(bajar(f"{URL_BM}/country/all/indicator/{v['codigo']}",
                             f"bm_{v['codigo']}_{v.get('fuente_bm') or 2}.json", params=params))
    assert len(datos) > 1 and datos[1], (v["codigo"], datos[0])
    assert datos[0]["pages"] == 1, v["codigo"]
    filas = [(d["countryiso3code"], int(d["date"]), d["value"]) for d in datos[1]
             if d["value"] is not None and d["countryiso3code"]]
    return pd.DataFrame(filas, columns=["iso3", "anio", "valor"])


_ocde = {}


def tabla_ocde(flujo):
    if flujo not in _ocde:
        nombre = "ocde_" + flujo.split("@")[1].split(",")[0]
        crudo = bajar(URL_OCDE.format(flujo=flujo), f"{nombre}.csv",
                      params={"dimensionAtObservation": "AllDimensions", "format": "csvfile"})
        _ocde[flujo] = pd.read_csv(io.BytesIO(crudo), low_memory=False)
    return _ocde[flujo]


def leer_ocde(v):
    d = tabla_ocde(v["codigo"])
    for k, w in v["filtro"].items():
        d = d[d[k] == w]
    if "OBS_STATUS" in d:
        d = d[~d.OBS_STATUS.isin(OCDE_FALTANTE)]
    anio = "TIME_PERIOD" if "TIME_PERIOD" in d else "REF_PERIOD"  # horas de clase: año de referencia
    d = pd.DataFrame({"iso3": d.REF_AREA, "anio": pd.to_numeric(d[anio], errors="coerce"),
                      "valor": pd.to_numeric(d.OBS_VALUE, errors="coerce")}).dropna()
    d["anio"] = d.anio.astype(int)
    assert not d.duplicated(["iso3", "anio"]).any(), (v["columna"], "filtro OCDE ambiguo")
    return d


# ---------------------------------------------------------------------------
# Descarga y armado de tablas
# ---------------------------------------------------------------------------
def bajar_todo():
    validos = set(maestro().iso3)
    series = {}
    for tabla in mk.ARCHIVO_TABLA:
        uis = [v for v in mk.VARIABLES_DESCARGA if v["fuente"] == "UIS" and v["tabla"] == tabla]
        if uis:
            series.update(leer_uis(uis, tabla))
    bm = [v for v in mk.VARIABLES_DESCARGA if v["fuente"] == "BM"]
    with ThreadPoolExecutor(4) as pool:  # EdStats (fuente 12) tarda 1-2 minutos por indicador
        for v, d in zip(bm, pool.map(leer_bm, bm)):
            series[v["columna"]] = d
    for v in mk.VARIABLES_DESCARGA:
        if v["fuente"] == "OCDE":
            series[v["columna"]] = leer_ocde(v)

    largo = []
    for v in mk.VARIABLES_DESCARGA:
        d = series[v["columna"]].copy()
        d["valor"] = pd.to_numeric(d.valor, errors="coerce")
        d = d[d.iso3.isin(validos) & d.anio.between(ANIO_INICIO, ANIO_FIN)].dropna()
        d = d.drop_duplicates(["iso3", "anio"])
        d["tabla"], d["variable"] = v["tabla"], v["columna"]
        largo.append(d)
        print(f"   {v['fuente']:<5}{v['codigo'][-34:]:<36}{v['columna'][:58]:<60}{d.iso3.nunique():>4} países "
              f"{d.anio.min() if len(d) else '-'}-{d.anio.max() if len(d) else '-'}")
    largo = pd.concat(largo, ignore_index=True)

    DATOS.mkdir(parents=True, exist_ok=True)
    for tabla, archivo in mk.ARCHIVO_TABLA.items():
        cols = [v["columna"] for v in mk.VARIABLES_DESCARGA if v["tabla"] == tabla]
        t = largo[largo.tabla == tabla]
        ancho = t.pivot_table(index=["iso3", "anio"], columns="variable", values="valor", aggfunc="first")
        ancho = ancho.reset_index()
        ancho.columns.name = None
        ancho = ancho[["iso3", "anio"] + [c for c in cols if c in ancho]].sort_values(["iso3", "anio"])
        for c in ancho.columns[2:]:
            if c.startswith("evaluacion_nacional_") or c == "ataques_contra_educacion":
                ancho[c] = ancho[c].round().astype("Int64")
            else:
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
        print("== Descarga (UIS, Banco Mundial, OCDE)")
        largo = bajar_todo()
    if "matriz" in pasos:
        print("== Matriz de los 30 KPI educativos")
        panel_cols = set(pd.read_csv(PANEL, nrows=0).columns) if PANEL.exists() else set()
        mk.escribir_matriz(AQUI, cobertura(largo), panel_cols)


if __name__ == "__main__":
    main()
