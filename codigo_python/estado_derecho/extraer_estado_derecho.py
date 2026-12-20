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


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def paises():
    return set(pd.read_csv(MAESTRO, usecols=["iso3"], keep_default_na=False).iso3)


def bajar(url, archivo, params=None, intentos=4, pausa=2):
    """Baja url a crudos/archivo.gz (o reusa la copia si no hay que refrescar) y devuelve los bytes."""
    destino = CRUDOS / f"{archivo}.gz"
    if destino.exists() and not REFRESCAR:
        return gzip.decompress(destino.read_bytes())
    for intento in range(intentos):
        try:
            r = requests.get(url, params=params, headers=NAVEGADOR, timeout=(20, 300))
            r.raise_for_status()
            if archivo.endswith(".json"):
                cuerpo = json.loads(r.content)
                # el BM contesta 200 con un mensaje de error cuando archiva un indicador: no se guarda
                assert not (isinstance(cuerpo, list) and len(cuerpo) == 1 and "message" in cuerpo[0]), (archivo, cuerpo)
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
    filas = [((d["countryiso3code"] or d["country"]["id"]), int(d["date"]), d["value"]) for d in datos[1]
             if d["value"] is not None]
    return pd.DataFrame(filas, columns=["iso3", "anio", "valor"])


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


LECTORES = {"VDEM": leer_vdem, "CCP": leer_ccp, "BM": leer_bm, "OWID": leer_owid}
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
