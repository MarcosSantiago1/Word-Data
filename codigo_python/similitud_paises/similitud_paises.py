"""Similitud entre países según tres perfiles: productivo, administrativo y económico.

Pregunta: ¿qué países se parecen más entre sí en lo que producen, en cómo funciona su Estado y en su
macroeconomía? ¿Y en las tres cosas a la vez?

Qué hace, en orden:
  1. Lee de la base absoluta (base_absoluta/base_absoluta.sqlite) las variables de cada perfil y baja del
     Banco Mundial (WDI) las pocas que el proyecto no tenía todavía: valor agregado del agro, la industria
     y los servicios, rentas de recursos naturales, empleo en industria y servicios, asalariados, turismo,
     exportaciones de servicios TIC, comercio exterior e ingresos tributarios. Las descargas quedan en
     crudos/ y con ETL_REFRESCAR=1 se vuelven a bajar (si falla, se usa la copia anterior).
  2. Para cada país y variable toma el último dato desde ANIO_DESDE (2015; Gini desde 2010, porque las
     encuestas son espaciadas) y anota el año.
  3. Cada perfil tiene 4 bloques temáticos. Un país entra en un perfil si tiene al menos el 70 % de sus
     variables y datos en todos los bloques.
  4. Transforma (logaritmo a las variables muy asimétricas, como el PIB per cápita o los días de trámite),
     recorta en los percentiles 2,5 y 97,5 y pasa a z. No se orienta el sentido: no es un ranking, interesa
     el parecido.
  5. Pondera: cada variable se divide por la raíz de la cantidad de variables de su bloque, así los 4
     bloques pesan lo mismo (si no, los cuatro indicadores de gobernanza del Banco Mundial, casi iguales
     entre sí, mandarían en el perfil administrativo).
  6. Distancia euclídea entre cada par de países con las variables que tienen los dos (nan_euclidean de
     scikit-learn). Se divide por la mediana de las distancias del perfil, para poder promediar perfiles.
     El perfil "conjunto" es el promedio de las tres distancias (solo países que entran en los tres).
  7. Similitud 0-100 = porcentaje de pares de países que están más lejos que ese par. 98 quiere decir que
     el par está entre el 2 % de pares más parecidos del mundo en ese perfil.
  8. Para cada país, los 15 más parecidos en cada perfil, con las 3 variables en que más se parecen y las
     3 en que más difieren.
  9. Agrupa con k-means (igual que clusters_ciudades): datos faltantes completados con los 5 vecinos más
     cercanos, k de 2 a 10, 50 arranques, 100 remuestreos bootstrap para la estabilidad; se elige el k con
     mejor silueta entre los que tienen al menos 3 grupos y estabilidad media >= 0,75 (KMEANS_K lo fuerza).
 10. Compara los perfiles entre sí: correlación entre las matrices de distancia, cuántos de los 10 vecinos
     se repiten entre perfiles, y pares muy parecidos en uno y muy distintos en otro.
 11. Escribe datos/*.csv y datos/similitud.json (para la página), y arma similitud_paises.html.

uso (desde etl/): python similitud_paises/similitud_paises.py
"""

import gzip
import json
import os
import shutil
import sqlite3
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.impute import KNNImputer
from sklearn.metrics import adjusted_rand_score, pairwise, silhouette_samples, silhouette_score

AQUI = Path(__file__).resolve().parent
ETL = AQUI.parent
CRUDOS = AQUI / "crudos"
DATOS = AQUI / "datos"
BASE = ETL / "base_absoluta" / "base_absoluta.sqlite"
MAESTRO = ETL / "maestros" / "paises_maestro.csv"
PLANTILLA = AQUI / "plantilla_similitud.html"
PAGINA = AQUI / "similitud_paises.html"

sys.path.insert(0, str(ETL))
try:  # código propio de Malvinas (MALV en lugar de FLK); si no está, se dejan los códigos como vienen
    from codigos_propios import a_propio
except ImportError:  # pragma: no cover
    def a_propio(x, inverso=False):
        return x

REFRESCAR = os.environ.get("ETL_REFRESCAR") == "1"
ANIO_DESDE = 2015
ANIO_DESDE_VARIABLE = {"gini": 2010}
COBERTURA_MIN = 0.70
VECINOS = 15
K_MIN, K_MAX = 2, 10
ARRANQUES = 50
REMUESTREOS = 100
ESTABILIDAD_MIN = 0.75
SEMILLA = 2026
URL_BM = "https://api.worldbank.org/v2/country/all/indicator/{codigo}"

# Series del Banco Mundial (WDI) que el proyecto no tenía: variable -> código
BM_NUEVAS = {
    "va_agro_pct_pib": "NV.AGR.TOTL.ZS",
    "va_industria_pct_pib": "NV.IND.TOTL.ZS",
    "va_servicios_pct_pib": "NV.SRV.TOTL.ZS",
    "rentas_recursos_naturales_pct_pib": "NY.GDP.TOTL.RT.ZS",
    "empleo_industria_pct": "SL.IND.EMPL.ZS",
    "empleo_servicios_pct": "SL.SRV.EMPL.ZS",
    "asalariados_pct_empleo": "SL.EMP.WORK.ZS",
    "turismo_pct_exportaciones": "ST.INT.RCPT.XP.ZS",
    "exportaciones_servicios_tic_pct": "BX.GSR.CCIS.ZS",
    "comercio_pct_pib": "NE.TRD.GNFS.ZS",
    "ingresos_tributarios_pct_pib": "GC.TAX.TOTL.GD.ZS",
}

# perfil -> bloque -> [(variable, etiqueta, transformación)]
#   transformación: None, "log" (logaritmo; variable positiva y muy asimétrica), "log1p" (log(1+x); con ceros),
#   "slog" (signo * log(1+|x|); puede ser negativa, como la inflación o la IED)
PERFILES = {
    "productivo": {
        "Sectores del PIB": [
            ("va_agro_pct_pib", "Agro, silvicultura y pesca (% del PIB)", None),
            ("va_industria_pct_pib", "Industria, minería, energía y construcción (% del PIB)", None),
            ("manufactura_pct_pib", "Manufactura (% del PIB)", None),
            ("va_servicios_pct_pib", "Servicios (% del PIB)", None),
            ("rentas_recursos_naturales_pct_pib", "Rentas de recursos naturales (% del PIB)", "log1p"),
        ],
        "Empleo": [
            ("empleo_agricola_pct", "Empleo en el agro (% del empleo)", None),
            ("empleo_industria_pct", "Empleo en la industria (% del empleo)", None),
            ("empleo_servicios_pct", "Empleo en servicios (% del empleo)", None),
            ("asalariados_pct_empleo", "Asalariados (% del empleo)", None),
        ],
        "Qué exporta": [
            ("exportaciones_combustibles_pct_mercancias", "Combustibles (% de exportaciones de bienes)", None),
            ("exportaciones_minerales_metales_pct_mercancias", "Minerales y metales (% de exportaciones de bienes)", None),
            ("exportaciones_alimentos_pct_mercancias", "Alimentos (% de exportaciones de bienes)", None),
            ("exportaciones_materias_primas_agricolas_pct", "Materias primas agrícolas (% de exportaciones de bienes)", None),
            ("exportaciones_manufacturas_pct_mercancias", "Manufacturas (% de exportaciones de bienes)", None),
            ("turismo_pct_exportaciones", "Turismo internacional (% de exportaciones)", "log1p"),
        ],
        "Sofisticación": [
            ("exportaciones_alta_tecnologia_pct_manuf", "Alta tecnología (% de exportaciones manufactureras)", "log1p"),
            ("va_tec_media_alta_pct_vam", "Tecnología media y alta (% del valor agregado manufacturero)", None),
            ("vam_per_capita_usd2015", "Valor agregado manufacturero por habitante (US$ 2015)", "log"),
            ("exportaciones_servicios_tic_pct", "Servicios TIC (% de exportaciones de servicios)", "log1p"),
            ("gasto_en_i_d_pct_pib", "Gasto en I+D (% del PIB)", "log1p"),
        ],
    },
    "administrativo": {
        "Calidad de gobierno": [
            ("efectividad_gobierno", "Efectividad del gobierno (Banco Mundial, WGI)", None),
            ("calidad_regulatoria", "Calidad regulatoria (WGI)", None),
            ("indice_control_corrupcion", "Control de la corrupción (WGI)", None),
            ("indice_estado_derecho", "Estado de derecho (WGI)", None),
        ],
        "Burocracia": [
            ("administracion_publica_imparcial_vdem", "Administración pública imparcial (V-Dem)", None),
            ("meritocracia_administracion_vdem", "Ingreso por mérito a la administración (V-Dem)", None),
            ("indice_corrupcion_sector_publico_vdem_0_1", "Corrupción en el sector público (V-Dem, 0-1)", None),
        ],
        "Tamaño y recaudación": [
            ("ingresos_gg_pct_pib", "Ingresos del gobierno general (% del PIB)", None),
            ("gasto_gg_pct_pib", "Gasto del gobierno general (% del PIB)", None),
            ("ingresos_tributarios_pct_pib", "Ingresos tributarios del gobierno central (% del PIB)", None),
            ("remuneraciones_pct_gasto", "Remuneraciones de empleados públicos (% del gasto)", None),
        ],
        "Trámites y capacidad": [
            ("apertura_empresa_dias", "Días para abrir una empresa (Doing Business 2019)", "log"),
            ("pago_impuestos_horas_anio", "Horas al año para pagar impuestos (Doing Business 2019)", "log"),
            ("contratos_tiempo_total_dias", "Días para hacer cumplir un contrato (Doing Business 2019)", "log"),
            ("untf_puntaje_general_pct", "Facilitación digital y sostenible del comercio (ONU, %)", None),
            ("spi_puntaje_general", "Desempeño estadístico (Banco Mundial, 0-100)", None),
            ("nacimientos_registrados_pct", "Nacimientos registrados (%)", None),
        ],
    },
    "economico": {
        "Nivel de vida y mercado de trabajo": [
            ("pib_pc_ppp", "PIB per cápita (US$ PPA)", "log"),
            ("gini", "Desigualdad del ingreso (Gini)", None),
            ("desempleo_pct", "Desempleo (%)", "log"),
            ("informalidad_pct", "Informalidad (% del empleo)", None),
        ],
        "Dinámica": [
            ("crecimiento_pib_pc_ppa_prom5_pct", "Crecimiento del PIB per cápita (promedio 5 años, %)", None),
            ("inflacion_ipc_fmi_pct", "Inflación (promedio del año, %)", "slog"),
            ("fbcf_pct_pib", "Inversión (formación bruta de capital fijo, % del PIB)", None),
            ("ahorro_nacional_bruto_pct_pib", "Ahorro nacional bruto (% del PIB)", None),
        ],
        "Cuentas públicas": [
            ("deuda_bruta_gg_pct_pib", "Deuda pública bruta (% del PIB)", "log"),
            ("balance_fiscal_gg_pct_pib", "Resultado fiscal (% del PIB)", None),
            ("intereses_gg_pct_ingresos_gg", "Intereses de la deuda (% de los ingresos públicos)", "log1p"),
        ],
        "Sector externo y finanzas": [
            ("comercio_pct_pib", "Comercio exterior (exportaciones + importaciones, % del PIB)", "log"),
            ("cuenta_corriente_pct_pib", "Cuenta corriente (% del PIB)", None),
            ("ied_entrada_neta_pct_pib", "Inversión extranjera directa entrante (% del PIB)", "slog"),
            ("remesas_recibidas_pct_pib", "Remesas recibidas (% del PIB)", "log1p"),
            ("credito_privado_pct_pib", "Crédito al sector privado (% del PIB)", "log"),
            ("reservas_internacionales_meses_importacion", "Reservas (meses de importaciones)", "log1p"),
        ],
    },
}
NOMBRE_PERFIL = {"productivo": "Productivo", "administrativo": "Administrativo", "economico": "Económico",
                 "conjunto": "Los tres a la vez"}


# ---------------------------------------------------------------------------
# Datos
# ---------------------------------------------------------------------------
def bajar_bm(codigo):
    destino = CRUDOS / f"bm_{codigo}.json.gz"
    if destino.exists() and not REFRESCAR:
        return json.loads(gzip.decompress(destino.read_bytes()))
    params = {"format": "json", "per_page": 30000, "date": f"{min(ANIO_DESDE_VARIABLE.values())}:{time.localtime().tm_year}"}
    for intento in range(4):
        try:
            r = requests.get(URL_BM.format(codigo=codigo), params=params, timeout=(20, 300))
            r.raise_for_status()
            datos = r.json()
            assert len(datos) > 1 and datos[1] and datos[0]["pages"] == 1, (codigo, datos[0])
            CRUDOS.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(gzip.compress(r.content, 6))
            return datos
        except (requests.RequestException, AssertionError, ValueError) as error:
            if intento == 3:
                if destino.exists():
                    print(f"   AVISO_FUENTE bm_{codigo}: falló la descarga ({error}); se usa la copia anterior")
                    return json.loads(gzip.decompress(destino.read_bytes()))
                raise
            time.sleep(2 ** (intento + 1))


def leer_bm_nuevas(validos):
    filas = []
    for var, codigo in BM_NUEVAS.items():
        for d in bajar_bm(codigo)[1]:
            iso = d["countryiso3code"]
            if d["value"] is not None and iso:
                filas.append((a_propio(iso), var, int(d["date"][:4]), float(d["value"]),
                              f"Banco Mundial WDI ({codigo})"))
    x = pd.DataFrame(filas, columns=["iso3", "variable", "anio", "valor", "fuente"])
    return x[x.iso3.isin(validos)]


def asegurar_base():
    if not BASE.exists():
        gz = BASE.with_name(BASE.name + ".gz")
        with gzip.open(gz, "rb") as f, open(BASE, "wb") as g:
            shutil.copyfileobj(f, g)


def leer_base(variables):
    asegurar_base()
    con = sqlite3.connect(BASE)
    cols = [r[1] for r in con.execute("PRAGMA table_info(base_absoluta)")]
    anios = [c for c in cols if c.isdigit() and int(c) >= min(ANIO_DESDE_VARIABLE.values())]
    q = (f"SELECT pais_iso3 AS iso3, variable, fuente, {', '.join(f'[{a}]' for a in anios)} FROM base_absoluta "
         f"WHERE nivel='pais' AND (apertura IS NULL OR apertura='') AND variable IN ({','.join('?' * len(variables))})")
    w = pd.read_sql(q, con, params=list(variables))
    con.close()
    largo = w.melt(id_vars=["iso3", "variable", "fuente"], var_name="anio", value_name="valor").dropna(subset=["valor"])
    largo["anio"] = largo.anio.astype(int)
    largo["valor"] = pd.to_numeric(largo.valor, errors="coerce")
    largo["iso3"] = a_propio(largo.iso3)
    return largo.dropna(subset=["valor"])


def ultimo_dato(largo):
    desde = largo.variable.map(ANIO_DESDE_VARIABLE).fillna(ANIO_DESDE)
    x = largo[largo.anio >= desde].sort_values("anio")
    return x.groupby(["iso3", "variable"]).tail(1).set_index(["iso3", "variable"])


def catalogo():
    filas = []
    for perfil, bloques in PERFILES.items():
        for bloque, vs in bloques.items():
            for var, etiqueta, transf in vs:
                filas.append({"perfil": perfil, "bloque": bloque, "variable": var, "etiqueta": etiqueta,
                              "transformacion": transf or "", "n_bloque": len(vs)})
    cat = pd.DataFrame(filas)
    cat["peso"] = 1 / np.sqrt(cat.n_bloque)
    return cat


def transformar(s, t):
    if t == "log":
        return np.log(s.where(s > 0))
    if t == "log1p":
        return np.log1p(s.clip(lower=0))
    if t == "slog":
        return np.sign(s) * np.log1p(s.abs())
    return s


# ---------------------------------------------------------------------------
# Perfiles, distancias y vecinos
# ---------------------------------------------------------------------------
def matriz_perfil(perfil, cat, valores):
    c = cat[cat.perfil == perfil]
    X = valores.reindex(columns=c.variable)
    presentes = X.notna()
    cobertura = presentes.mean(axis=1)
    bloques_ok = pd.concat([presentes[c[c.bloque == b].variable].any(axis=1) for b in c.bloque.unique()], axis=1).all(axis=1)
    entra = (cobertura >= COBERTURA_MIN) & bloques_ok
    X = X[entra]
    Z = pd.DataFrame(index=X.index)
    for r in c.itertuples():
        s = transformar(X[r.variable], r.transformacion or None)
        lo, hi = s.quantile([0.025, 0.975])
        s = s.clip(lo, hi)
        Z[r.variable] = (s - s.mean()) / s.std(ddof=0)
    W = Z * c.set_index("variable").peso
    cob = pd.DataFrame({"iso3": cobertura.index, f"cobertura_{perfil}": cobertura.round(3).values,
                        f"entra_{perfil}": entra.astype(int).values})
    return Z, W, cob


def distancias(W):
    D = pairwise.nan_euclidean_distances(W.values)
    np.fill_diagonal(D, 0)
    tri = D[np.triu_indices_from(D, 1)]
    return pd.DataFrame(D / np.median(tri), index=W.index, columns=W.index)


def similitud(D):
    """Porcentaje de pares (del perfil) que están más lejos que cada par."""
    tri = np.sort(D.values[np.triu_indices_from(D.values, 1)])
    pct = 100 * (1 - np.searchsorted(tri, D.values, side="right") / len(tri))
    pct = pct.round(1)
    np.fill_diagonal(pct, 100)
    return pd.DataFrame(pct, index=D.index, columns=D.columns)


def explicar(Z, cat, a, b, n=3):
    """Las n variables en que a y b más se parecen y las n en que más difieren (z; valores reales en la tabla)."""
    d = (Z.loc[a] - Z.loc[b]).abs().dropna()
    if d.empty:
        return "", ""
    et = cat.set_index("variable").etiqueta
    parecen = "; ".join(et[v] for v in d.nsmallest(n).index)
    difieren = "; ".join(et[v] for v in d.nlargest(n).index if d[v] > 0.5)
    return parecen, difieren


def vecinos(perfil, D, S, Z, cat, nombres):
    filas = []
    for a in D.index:
        orden = D.loc[a].drop(a).sort_values().head(VECINOS)
        for puesto, (b, dist) in enumerate(orden.items(), 1):
            if Z is not None:
                parecen, difieren = explicar(Z, cat, a, b)
            else:
                parecen = difieren = ""
            filas.append({"perfil": perfil, "iso3": a, "pais": nombres.get(a, a), "puesto": puesto, "vecino_iso3": b,
                          "vecino": nombres.get(b, b), "distancia": round(float(dist), 3),
                          "similitud_0_100": float(S.loc[a, b]), "se_parecen_en": parecen, "difieren_en": difieren})
    return pd.DataFrame(filas)


# ---------------------------------------------------------------------------
# Grupos (k-means)
# ---------------------------------------------------------------------------
def elegir_k(W):
    rng = np.random.default_rng(SEMILLA)
    filas, modelos = [], {}
    for k in range(K_MIN, K_MAX + 1):
        km = KMeans(n_clusters=k, n_init=ARRANQUES, random_state=SEMILLA).fit(W)
        modelos[k] = km
        ari = []
        for _ in range(REMUESTREOS):
            m = rng.choice(len(W), len(W), replace=True)
            kb = KMeans(n_clusters=k, n_init=10, random_state=int(rng.integers(1e9))).fit(W.iloc[m])
            ari.append(adjusted_rand_score(km.labels_, kb.predict(W)))
        tam = np.bincount(km.labels_)
        filas.append({"k": k, "inercia": round(km.inertia_, 1), "silueta": round(silhouette_score(W, km.labels_), 3),
                      "estabilidad_ari_media": round(float(np.mean(ari)), 3),
                      "estabilidad_ari_p10": round(float(np.quantile(ari, 0.1)), 3),
                      "grupo_mas_chico": int(tam.min()), "grupo_mas_grande": int(tam.max())})
    sel = pd.DataFrame(filas)
    if os.environ.get("KMEANS_K"):
        k = int(os.environ["KMEANS_K"])
    else:
        ok = sel[(sel.k >= 3) & (sel.estabilidad_ari_media >= ESTABILIDAD_MIN)]
        k = int((ok if len(ok) else sel[sel.k >= 3]).sort_values("silueta", ascending=False).k.iloc[0])
    sel["elegido"] = sel.k == k
    sel["estable"] = (sel.k >= 3) & (sel.estabilidad_ari_media >= ESTABILIDAD_MIN)
    return sel, modelos[k], k


def analisis_paralelo(X, repeticiones=200):
    """Componentes principales que explican más varianza que datos al azar (análisis paralelo de Horn)."""
    rng = np.random.default_rng(SEMILLA)
    ev = PCA().fit(X).explained_variance_
    azar = np.mean([PCA().fit(np.column_stack([rng.permutation(X[c].values) for c in X])).explained_variance_
                    for _ in range(repeticiones)], axis=0)
    return int((ev > azar).sum())


def nombrar(perf_z, cat):
    """Nombre automático: las dos variables en que el grupo más se aparta del promedio (alto/bajo)."""
    et = cat.drop_duplicates("variable").set_index("variable").etiqueta
    nombres = {}
    for g, fila in perf_z.iterrows():
        top = fila.abs().sort_values(ascending=False).index[:2]
        partes = [("más " if fila[v] > 0 else "menos ") + et[v].split(" (")[0].lower() for v in top]
        nombres[g] = "; ".join(partes)
    return nombres


def agrupar(perfil, W, Z, cat, nombres, extra):
    imp = KNNImputer(n_neighbors=5)
    Wi = pd.DataFrame(imp.fit_transform(W), index=W.index, columns=W.columns)
    sel, km, k = elegir_k(Wi)
    espacio = "variables"
    if not sel.estable.any() and not os.environ.get("KMEANS_K"):
        nc = analisis_paralelo(Wi)
        if nc >= 2:  # con un solo componente, agrupar es cortar una recta en tramos
            P = pd.DataFrame(PCA(n_components=nc, random_state=SEMILLA).fit_transform(Wi), index=Wi.index)
            sel_p, km_p, k_p = elegir_k(P)
            if sel_p.estable.any():
                sel, km, k, espacio = sel_p, km_p, k_p, f"{nc} componentes principales"
                Wi_grupos = P
    Wg = Wi_grupos if espacio != "variables" else Wi
    sel["espacio"] = espacio
    # numerar grupos por PIB per cápita mediano (de menor a mayor) para que se lean igual en todos los perfiles
    lab = pd.Series(km.labels_, index=Wi.index)
    orden = extra.reindex(Wi.index).pib_pc_ppp.groupby(lab).median().sort_values().index
    mapa = {g: i + 1 for i, g in enumerate(orden)}
    lab = lab.map(mapa)
    sil = pd.Series(silhouette_samples(Wg, km.labels_), index=Wi.index)
    centros = pd.DataFrame(km.cluster_centers_, columns=Wg.columns).rename(index=mapa).sort_index()
    dist_centro = pd.Series([np.linalg.norm(Wg.loc[i].values - centros.loc[lab[i]].values) for i in Wi.index], index=Wi.index)
    Zi = Wi / cat.drop_duplicates("variable").set_index("variable").peso.reindex(Wi.columns)
    perf_z = Zi.groupby(lab).mean()
    nom = nombrar(perf_z, cat)
    pcs = PCA(n_components=2, random_state=SEMILLA).fit(Wi)
    xy = pcs.transform(Wi)
    asign = pd.DataFrame({"perfil": perfil, "iso3": Wi.index, "pais": [nombres.get(i, i) for i in Wi.index],
                          "grupo": lab.values, "silueta": sil.round(3).values,
                          "distancia_centro": dist_centro.round(3).values,
                          "pc1": xy[:, 0].round(3), "pc2": xy[:, 1].round(3)})
    perfil_g = []
    for g in sorted(lab.unique()):
        miembros = lab[lab == g].index
        tipicos = dist_centro[miembros].sort_values().index[:6]
        perfil_g.append({"perfil": perfil, "grupo": g, "nombre_automatico": nom.get(g, ""), "paises": len(miembros),
                         "pib_pc_ppa_mediano": round(float(extra.reindex(miembros).pib_pc_ppp.median()), 0),
                         "silueta_media": round(float(sil[miembros].mean()), 3),
                         "agrupado_sobre": espacio, "k_estable": int(sel[sel.elegido].estable.iloc[0]),
                         "paises_mas_tipicos": ", ".join(nombres.get(i, i) for i in tipicos),
                         "regiones_principales": "; ".join(f"{r} {n}" for r, n in
                                                           extra.reindex(miembros).region.value_counts().head(3).items())})
    perfil_g = pd.DataFrame(perfil_g)
    perf_ind = perf_z.T.round(3)
    perf_ind.columns = [f"grupo_{g}" for g in perf_ind.columns]
    perf_ind.insert(0, "perfil", perfil)
    sel.insert(0, "perfil", perfil)
    return asign, perfil_g, perf_ind.reset_index().rename(columns={"index": "variable"}), sel, Wi


# ---------------------------------------------------------------------------
# Comparar perfiles entre sí
# ---------------------------------------------------------------------------
def comparar(Ds, Ss, nombres, n=10):
    comunes = sorted(set.intersection(*[set(D.index) for D in Ds.values()]))
    perf = list(Ds)
    corr, solap = [], []
    for i, a in enumerate(perf):
        for b in perf[i + 1:]:
            da, db = Ds[a].loc[comunes, comunes].values, Ds[b].loc[comunes, comunes].values
            iu = np.triu_indices(len(comunes), 1)
            r = pd.Series(da[iu]).corr(pd.Series(db[iu]), method="spearman")
            corr.append({"perfil_a": a, "perfil_b": b, "paises": len(comunes), "correlacion_spearman_distancias": round(r, 3)})
    for p in comunes:
        top = {k: set(Ds[k].loc[p, comunes].drop(p).nsmallest(n).index) for k in perf}
        fila = {"iso3": p, "pais": nombres.get(p, p)}
        for i, a in enumerate(perf):
            for b in perf[i + 1:]:
                fila[f"vecinos_comunes_{a}_{b}"] = len(top[a] & top[b])
        fila["vecinos_en_los_tres"] = ", ".join(nombres.get(x, x) for x in sorted(set.intersection(*top.values())))
        solap.append(fila)
    # pares muy parecidos en un perfil (similitud >= 95) y muy distintos en otro (<= 30)
    pares = []
    iu = np.triu_indices(len(comunes), 1)
    for a in perf:
        for b in perf:
            if a == b:
                continue
            sa, sb = Ss[a].loc[comunes, comunes].values, Ss[b].loc[comunes, comunes].values
            m = (sa[iu] >= 95) & (sb[iu] <= 30)
            for i, j in zip(iu[0][m], iu[1][m]):
                pares.append({"parecidos_en": a, "distintos_en": b, "iso3_a": comunes[i], "pais_a": nombres.get(comunes[i]),
                              "iso3_b": comunes[j], "pais_b": nombres.get(comunes[j]),
                              "similitud_parecidos": sa[i, j], "similitud_distintos": sb[i, j]})
    pares = pd.DataFrame(pares)
    if len(pares):
        pares = pares.sort_values(["parecidos_en", "distintos_en", "similitud_distintos"])
    return pd.DataFrame(corr), pd.DataFrame(solap), pares


# ---------------------------------------------------------------------------
def main():
    DATOS.mkdir(parents=True, exist_ok=True)
    cat = catalogo()
    maestro = pd.read_csv(MAESTRO, keep_default_na=False)
    maestro["iso3"] = a_propio(maestro.iso3)
    maestro = maestro[maestro.region_bm_es != ""]  # países y territorios (sin agregados)
    validos = set(maestro.iso3)
    nombres = dict(zip(maestro.iso3, maestro.nombre_es))
    info = maestro.set_index("iso3")[["nombre_es", "region_bm_es", "nivel_ingreso_bm_es"]].rename(
        columns={"nombre_es": "pais", "region_bm_es": "region", "nivel_ingreso_bm_es": "ingreso"})

    print("1. Leyendo base absoluta y Banco Mundial")
    de_base = [v for v in cat.variable if v not in BM_NUEVAS]
    largo = pd.concat([leer_base(de_base), leer_bm_nuevas(validos)], ignore_index=True)
    largo = largo[largo.iso3.isin(validos)]
    ult = ultimo_dato(largo)
    faltan = set(cat.variable) - set(ult.index.get_level_values(1))
    assert not faltan, f"variables sin datos: {faltan}"
    valores = ult.valor.unstack()
    anios = ult.anio.unstack()
    fuentes = largo.drop_duplicates("variable").set_index("variable").fuente

    print("2. Perfiles")
    Zs, Ws, coberturas = {}, {}, []
    for perfil in PERFILES:
        Zs[perfil], Ws[perfil], cob = matriz_perfil(perfil, cat, valores)
        coberturas.append(cob.set_index("iso3"))
        print(f"   {perfil}: {len(Zs[perfil])} países, {Zs[perfil].shape[1]} variables")
    cobertura = pd.concat(coberturas, axis=1).reindex(sorted(validos)).fillna(0)
    cobertura.insert(0, "pais", [nombres.get(i, i) for i in cobertura.index])

    print("3. Distancias y vecinos")
    Ds = {p: distancias(Ws[p]) for p in PERFILES}
    comunes = sorted(set.intersection(*[set(D.index) for D in Ds.values()]))
    Ds["conjunto"] = sum(Ds[p].loc[comunes, comunes] for p in PERFILES) / len(PERFILES)
    Ss = {p: similitud(D) for p, D in Ds.items()}
    Zc = pd.concat([Zs[p].loc[comunes] for p in PERFILES], axis=1)
    vec = pd.concat([vecinos(p, Ds[p], Ss[p], Zs[p] if p != "conjunto" else Zc, cat, nombres) for p in Ds],
                    ignore_index=True)
    print(f"   conjunto: {len(comunes)} países")

    print("4. Grupos (k-means)")
    extra = info.join(valores[["pib_pc_ppp"]])
    Ws["conjunto"] = pd.concat([Ws[p].loc[comunes] for p in PERFILES], axis=1)
    asign, perf_g, perf_i, sels, Wis = [], [], [], [], {}
    for p in Ds:
        a, g, i, s, Wis[p] = agrupar(p, Ws[p], Zs.get(p, Zc), cat, nombres, extra)
        asign.append(a); perf_g.append(g); perf_i.append(i); sels.append(s)
        e = s[s.elegido].iloc[0]
        print(f"   {p}: k={e.k} sobre {e.espacio}, silueta {e.silueta}, estabilidad {e.estabilidad_ari_media}"
              + ("" if e.estable else " (POCO ESTABLE: ningún k >= 3 llega a 0,75)"))
    asign, perf_g, perf_i, sels = (pd.concat(x, ignore_index=True) for x in (asign, perf_g, perf_i, sels))

    print("5. Comparar perfiles")
    corr, solap, pares = comparar({p: Ds[p] for p in PERFILES}, {p: Ss[p] for p in PERFILES}, nombres)
    # vecinos del conjunto en solap (para leer de una)
    print(corr.to_string(index=False))

    print("6. Escribiendo")
    cat_out = cat.drop(columns="n_bloque").copy()
    cat_out["fuente"] = cat_out.variable.map(fuentes)
    cat_out["paises_con_dato"] = cat_out.variable.map(valores.notna().sum())
    cat_out["anio_mediano"] = cat_out.variable.map(anios.median()).round(0)
    cat_out["peso"] = cat_out.peso.round(3)
    cat_out.to_csv(DATOS / "variables_perfiles.csv", index=False)
    cobertura.reset_index().rename(columns={"index": "iso3"}).to_csv(DATOS / "cobertura_paises.csv", index=False)

    ancho = info.reindex(valores.index).join(valores[cat.variable.unique()].round(4))
    ancho.index.name = "iso3"
    ancho.reset_index().to_csv(DATOS / "perfiles_pais.csv", index=False)
    largo_out = (ult.reset_index().merge(cat[["perfil", "bloque", "variable", "etiqueta"]], on="variable")
                 .assign(pais=lambda x: x.iso3.map(nombres)))
    zl = pd.concat([Zs[p].stack().rename("z").reset_index().rename(columns={"level_0": "iso3", "level_1": "variable"})
                    for p in PERFILES])
    zl.columns = ["iso3", "variable", "z"]
    largo_out = largo_out.merge(zl, on=["iso3", "variable"], how="left")
    largo_out["z"] = largo_out.z.round(3)
    largo_out[["iso3", "pais", "perfil", "bloque", "variable", "etiqueta", "valor", "anio", "z", "fuente"]].sort_values(
        ["iso3", "perfil", "bloque"]).to_csv(DATOS / "perfiles_pais_largo.csv", index=False)

    vec.to_csv(DATOS / "vecinos.csv", index=False)
    for p, S in Ss.items():
        S.to_csv(DATOS / f"matriz_similitud_{p}.csv")
    asign.to_csv(DATOS / "grupos_paises.csv", index=False)
    perf_g.to_csv(DATOS / "perfil_grupos.csv", index=False)
    perf_i.to_csv(DATOS / "perfil_grupos_variables.csv", index=False)
    sels.to_csv(DATOS / "seleccion_k.csv", index=False)
    corr.to_csv(DATOS / "correlacion_perfiles.csv", index=False)
    solap.to_csv(DATOS / "vecinos_comunes_entre_perfiles.csv", index=False)
    pares.to_csv(DATOS / "pares_contrastantes.csv", index=False)

    exportar_json(cat, info, valores, anios, Zs, Ss, asign, perf_g, corr, nombres)
    print(f"Listo: {DATOS}")


def exportar_json(cat, info, valores, anios, Zs, Ss, asign, perf_g, corr, nombres):
    """Datos para la página: perfiles, similitud completa (enteros 0-100) y grupos."""
    paises = sorted(set().union(*[set(S.index) for S in Ss.values()]), key=lambda i: nombres.get(i, i))
    vars_ = [{"v": r.variable, "e": r.etiqueta, "p": r.perfil, "b": r.bloque} for r in cat.itertuples()]
    val = {}
    for i in paises:
        fila = {}
        for v in cat.variable:
            x = valores.at[i, v] if i in valores.index else np.nan
            if pd.notna(x):
                fila[v] = [float(f"{x:.4g}"), int(anios.at[i, v])]
        val[i] = fila
    sim = {}
    for p, S in Ss.items():
        idx = list(S.index)
        sim[p] = {"paises": idx, "m": [[float(f"{x:.1f}") for x in fila] for fila in S.values]}
    grupos = {p: {r.iso3: [int(r.grupo), r.pc1, r.pc2] for r in asign[asign.perfil == p].itertuples()} for p in Ss}
    pg = {p: [{"g": int(r.grupo), "n": r.nombre_automatico, "paises": int(r.paises), "pib": r.pib_pc_ppa_mediano,
               "tipicos": r.paises_mas_tipicos, "estable": int(r.k_estable)} for r in perf_g[perf_g.perfil == p].itertuples()] for p in Ss}
    z = {p: {i: {v: round(float(x), 2) for v, x in Zs[p].loc[i].dropna().items()} for i in Zs[p].index} for p in Zs}
    info_p = {i: {"n": nombres.get(i, i), "r": info.at[i, "region"] if i in info.index else "",
                  "ing": info.at[i, "ingreso"] if i in info.index else ""} for i in paises}
    datos = {"generado": time.strftime("%Y-%m-%d"), "perfiles": NOMBRE_PERFIL, "variables": vars_, "paises": info_p,
             "valores": val, "z": z, "similitud": sim, "grupos": grupos, "perfil_grupos": pg,
             "correlacion": corr.to_dict("records")}
    texto = json.dumps(datos, ensure_ascii=False, separators=(",", ":"))
    (DATOS / "similitud.json").write_text(texto, encoding="utf-8")
    if PLANTILLA.exists():
        html = PLANTILLA.read_text(encoding="utf-8").replace("/*__DATOS__*/null", texto.replace("</", "<\\/"))
        PAGINA.write_text(html, encoding="utf-8")


if __name__ == "__main__":
    main()
