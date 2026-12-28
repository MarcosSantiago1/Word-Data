"""
CÓDIGOS PROPIOS DEL PROYECTO en lugar de un código ISO 3166-1 alfa-3.

Islas Malvinas: por continuidad geográfica e histórica con la Argentina, el proyecto las identifica
con MALV en lugar de FLK, el código ISO. Las fuentes externas (Banco Mundial, OMS, FAO, OWID, CIA...)
siguen publicando con FLK, así que la equivalencia se conserva:
    - aquí (CODIGOS_PROPIOS) y
    - en el master, tabla pais_equivalencia (sistema "iso3_oficial", valor FLK).
El id numérico (pais_id 238 = ISO numérico) y el iso2 (FK) no cambian.

Cómo se aplica (un solo lugar, sin tocar cada extractor):
    1. Las extracciones trabajan con el código oficial, para cruzar con las fuentes.
    2. construir_master.py, antes de armar el master, pasa FLK -> MALV en todas las tablas
       procesadas de etl/ (columnas de código de país: iso3, pais_iso3, socio_iso3...). Los crudos
       descargados (carpetas crudos/ y datos_crudos/) quedan como los publica la fuente.
       Todo lo que se arma después (master, bases regionales, base absoluta, comparadores) ya sale con MALV.
    3. actualizar_mensual.py, al empezar, vuelve la copia de trabajo a FLK (inverso), para que los
       extractores crucen bien con las fuentes y con lo que no se vuelve a bajar (Factbook).

Uso suelto:
    python codigos_propios.py            # pasa a los códigos propios (MALV) todas las tablas de etl/
    python codigos_propios.py --oficial  # vuelve a los códigos ISO (FLK), p. ej. antes de correr un
                                         # extractor suelto que cruza con los maestros
Para sumar otro código propio basta con agregarlo a CODIGOS_PROPIOS.
"""

import gzip
import re
import sys
from pathlib import Path

import pandas as pd

ETL = Path(__file__).resolve().parent

# código ISO 3166-1 alfa-3 -> código propio del proyecto
CODIGOS_PROPIOS = {"FLK": "MALV"}
CODIGOS_OFICIALES = {propio: iso for iso, propio in CODIGOS_PROPIOS.items()}

# Carpetas que no se tocan: lo bajado tal cual de la fuente, versiones viejas y código
NO_TOCAR = {"crudos", "datos_crudos", "historial", "actualizaciones", "__pycache__", "codigo_python"}
# Columnas con un código de país: iso3, pais_iso3, socio_iso3, iso3_a, soberano_iso3, paises_iso3...
COLUMNA_CODIGO = re.compile(r"(^|_)iso3($|_)")
COLUMNAS_EXCLUIDAS = {"motivo_sin_iso3", "iso3_oficial"}


def _mapa(inverso):
    return CODIGOS_OFICIALES if inverso else CODIGOS_PROPIOS


def a_propio(x, inverso=False):
    """Un código, una lista o una serie de pandas: FLK -> MALV (o al revés con inverso=True)."""
    m = _mapa(inverso)
    if isinstance(x, pd.Series):
        return x.replace(m)
    if isinstance(x, (list, tuple, set)):
        return type(x)(m.get(v, v) for v in x)
    return m.get(x, x)


def a_oficial(x):
    """El código ISO que usan las fuentes externas (MALV -> FLK)."""
    return a_propio(x, inverso=True)


def es_columna_codigo(nombre):
    return bool(COLUMNA_CODIGO.search(str(nombre))) and nombre not in COLUMNAS_EXCLUIDAS


def recodificar_tabla(df, inverso=False):
    """Devuelve (df, cambió). Recodifica las columnas de código de país, también las listas
    separadas por espacio, coma o punto y coma ("ARG FLK CHL")."""
    m = _mapa(inverso)
    patron = re.compile(r"\b(?:" + "|".join(map(re.escape, m)) + r")\b")
    cambio = False
    for c in df.columns:
        if not es_columna_codigo(c):
            continue
        serie = df[c]
        texto = serie.where(serie.map(lambda v: isinstance(v, str)))
        hay = texto.str.contains(patron, na=False)
        if hay.any():
            df.loc[hay, c] = texto[hay].str.replace(patron, lambda r: m[r.group(0)], regex=True)
            cambio = True
    return df, cambio


def archivos_tabla(raiz):
    for p in sorted(Path(raiz).rglob("*")):
        if p.is_file() and p.name.endswith((".csv", ".csv.gz")) \
                and not NO_TOCAR.intersection(p.relative_to(raiz).parts):
            yield p


def contiene(p, textos):
    """Mirada rápida al archivo entero (por bloques) antes de leerlo con pandas."""
    abrir = gzip.open if p.suffix == ".gz" else open
    cola = b""
    with abrir(p, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 22), b""):
            trozo = cola + bloque
            if any(t.encode() in trozo for t in textos):
                return True
            cola = trozo[-8:]
    return False


def recodificar_arbol(raiz=ETL, inverso=False, avisar=True):
    """Recodifica todas las tablas CSV de la carpeta etl/ (o de una copia de trabajo).
    Solo reescribe los archivos donde aparece un código a cambiar. Devuelve la lista de archivos."""
    raiz = Path(raiz)
    buscados = list(_mapa(inverso))
    tocados = []
    for p in archivos_tabla(raiz):
        if not contiene(p, buscados):
            continue
        df = pd.read_csv(p, dtype=str, keep_default_na=False, na_values=[], low_memory=False)
        df, cambio = recodificar_tabla(df, inverso)
        if cambio:
            # gz con mtime=0: el mismo contenido da el mismo archivo (no aparece como cambio en git)
            if p.suffix == ".gz":
                with open(p, "wb") as crudo, gzip.GzipFile(fileobj=crudo, mode="wb", mtime=0) as gz:
                    gz.write(df.to_csv(index=False).encode("utf-8"))
            else:
                df.to_csv(p, index=False)
            tocados.append(p.relative_to(raiz))
    if avisar:
        destino = "códigos ISO oficiales" if inverso else "códigos propios"
        print(f"Códigos de país: {len(tocados)} tablas pasadas a {destino} "
              f"({', '.join(f'{a}->{b}' for a, b in _mapa(inverso).items())})")
    return tocados


if __name__ == "__main__":
    for rel in recodificar_arbol(inverso="--oficial" in sys.argv):
        print("  ", rel)
