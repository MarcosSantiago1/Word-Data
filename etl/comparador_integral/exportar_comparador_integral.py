"""
Comparador integral: una sola página con todas las vistas del proyecto.

Pestañas de la página:
    General                      los 62 indicadores clave del comparador de países (datos_comparador.json)
    Siete vistas de 30 KPI       salud epidemiológica, demografía, estado de derecho, macroeconomía,
                                 logística y comercio exterior, desarrollo urbano, sistema educativo
                                 (sus matrices maestras; la que no esté en etl/ se saltea)
    Resiliencia de ciudades      scorecard UNDRR de las 375 ciudades de +2 millones (10 Esenciales,
                                 salud pública, amenaza, prioridad, evidencia, enfoques y metro)
    Progreso en el tiempo        países, provincias argentinas y subdivisiones de Latinoamérica
                                 (valores, índice base 100, ranking, cambio y quién avanzó más)
    Pares y alianzas             grupos de países elegidos a mano o alianzas (miembros plenos de cada año,
                                 etl/alianzas) comparados entre sí y con el mundo: lo sumable se suma, las
                                 tasas e índices van como cociente de sumas o promedio ponderado (PARES_VARS)

No descarga nada (las capacidades del Banco Mundial las baja antes bajar_capacidades_bm.py). Lee:
    comparador_paises/datos_comparador.json     (lo escribe exportar_comparador.py, que corre antes)
    base_absoluta/base_absoluta.sqlite           series de las variables de cada KPI
    <vista>/matriz_maestra_30_kpi*.csv           KPI, dimensión, qué mide, lectura favorable
    <vista>/variables_kpi*.csv                   variables de cada KPI, unidad, sentido, descripción
    riesgo_ciudades_mundo/datos, enfoques_urbanos/datos, clusters_ciudades/datos, metro_ciudades/datos,
    ../consultas/scorecard_undrr (alta confianza y resumen de las 16 hechas a mano)
    graficos_progreso/datos_progreso.json        (lo escribe preparar_datos_progreso.py, que corre antes)
    alianzas/alianzas_pais_anual.csv, alianzas/membresias_organizaciones.csv   (pestaña Pares)
    comparador_integral/capacidades_bm.csv       gasto militar, comercio, IED... (bajar_capacidades_bm.py, antes)

Escribe en esta carpeta:
    datos/general.json, datos/vista_<id>.json, datos/ciudades.json, datos/progreso.json, datos/pares.json
    comparador_integral.html    plantilla con todos los JSON adentro: se abre con doble clic, sin servidor.

Para publicar como Artifact: index.html = plantilla_integral.html (sin datos; los pide con fetch) + datos/*.json.

Uso:
    python etl/comparador_integral/exportar_comparador_integral.py
"""
import json
import os
import re
import shutil
import sqlite3
import unicodedata
from datetime import date
from pathlib import Path

import pandas as pd

CARPETA = Path(__file__).resolve().parent
ETL = CARPETA.parent   # en la rutina mensual es la copia temporal de etl/


def buscar_raiz():
    """La rutina mensual corre en una copia de etl/ fuera del proyecto: consultas/ se busca en los lugares conocidos."""
    for c in (os.environ.get("PROYECTO_RAIZ"), ETL.parent, Path("/mnt/project-files"), Path.cwd().parent):
        if c and (Path(c) / "consultas" / "scorecard_undrr").exists():
            return Path(c)
    return ETL.parent


RAIZ = buscar_raiz()
BASE = ETL / "base_absoluta" / "base_absoluta.sqlite"
SALIDA = CARPETA / "datos"
ANIO_DESDE = 2000
MARCA = "/*DATOS_INTEGRAL*/null"

# id, nombre visible, carpeta, matriz, variables (None: se toman de la matriz), columnas de la matriz
VISTAS = [
    ("salud", "Salud epidemiológica", "salud_epidemiologica", "matriz_maestra_30_kpi.csv", "variables_kpi.csv",
     dict(n="kpi", nombre="nombre", que="A_definicion", bien="C_favorable", mal="C_desfavorable")),
    ("demografia", "Demografía y población", "demografia_poblacional", "matriz_maestra_30_kpi.csv", None,
     dict(n="kpi_id", nombre="kpi", que="definicion", bien="lectura_favorable", mal="referencia", vars="variables_base",
          vac="limitaciones")),
    ("derecho", "Estado de derecho", "estado_derecho", "matriz_maestra_30_kpi.csv", "variables_kpi.csv",
     dict(n="kpi", nombre="nombre", que="A_conceptualizacion", bien="C_favorable", mal="C_desfavorable")),
    ("macro", "Macroeconomía", "macroeconomia", "matriz_maestra_30_kpi_macro.csv", "variables_kpi_macro.csv",
     dict(n="kpi", nombre="nombre", que="que_mide", bien="umbral_alerta", mal="interdependencia_clave")),
    ("logistica", "Logística y comercio exterior", "logistica_excom", "matriz_maestra_30_kpi.csv", "variables_kpi.csv",
     dict(n="kpi", nombre="nombre", que="A_definicion", bien="C_favorable", mal="C_desfavorable")),
    ("urbano", "Desarrollo urbano y territorial", "desarrollo_urbano", "matriz_maestra_30_kpi.csv", "variables_kpi.csv",
     dict(n="kpi", nombre="nombre", que="A_definicion", bien="C_favorable", mal="C_desfavorable")),
    ("educacion", "Sistema educativo", "educacion_sistema", "matriz_maestra_30_kpi.csv", "variables_kpi.csv",
     dict(n="kpi", nombre="nombre", que="que_mide", bien="alerta_roja", mal="base_alerta", dim="eje")),
]
# Etiqueta de las columnas "bien" y "mal" de cada matriz
ETIQ = {"macro": ("Umbral de alerta", "Interdependencia clave"), "demografia": ("Lectura favorable", "Referencia"),
        "educacion": ("Alerta roja", "De dónde sale la alerta")}

# La matriz demográfica no trae el sentido de cada variable: (patrón, mejor)
SENTIDO_DEMO = [
    (r"^esperanza_vida|^hale|soporte_potencial|registr|^spi_|censo|cobertura|anticoncepcion.*moderna|demanda_satisfecha", "alto"),
    (r"mortalidad|muertes|sobremortalidad|tugurios|ninis|desempleo|gini_duracion|desplazad|refugiados_originarios|"
     r"adolescente|antes_18|antes_15|brecha_fecundidad|necesidad_insatisfecha|volatilidad", "bajo"),
]

ESENCIALES = [
    ("E01", "Organizarse para la resiliencia"), ("E02", "Identificar y usar escenarios de riesgo"),
    ("E03", "Capacidad financiera"), ("E04", "Desarrollo urbano resiliente"),
    ("E05", "Proteger los ecosistemas"), ("E06", "Capacidad institucional"),
    ("E07", "Capacidad social"), ("E08", "Infraestructura resiliente"),
    ("E09", "Respuesta eficaz"), ("E10", "Recuperación y reconstrucción"),
]

ENFOQUES = [
    ("epu", "Ecología política urbana"), ("vse", "Vulnerabilidad socioeconómica"),
    ("mu", "Metabolismo urbano"), ("pg", "Gobernanza (débil)"), ("viv", "Vivienda precaria"),
]
# código del enfoque -> (índice, pregunta que responde; de GUIA_ENFOQUES_URBANOS.md) y nombre del enfoque en diccionario_indicadores.csv
ENF_INFO = {
    "epu": ("Producción del riesgo", "Cómo el poder y la transformación del ambiente producen riesgo", "Ecología política urbana"),
    "vse": ("Vulnerabilidad socio-espacial", "Cómo las desigualdades condicionan la exposición y la recuperación", "Vulnerabilidad socio-espacial"),
    "mu": ("Presión metabólica", "Cómo los flujos de agua, energía, materiales y residuos condicionan la resiliencia", "Metabolismo urbano"),
    "pg": ("Déficit de gobernanza", "Cómo las instituciones y las normas condicionan el espacio y la gestión del riesgo", "Planificación y gobernanza"),
    "viv": ("Precariedad habitacional", "Cuánta vivienda informal o precaria hay (subíndice de vulnerabilidad socio-espacial, criterio de tugurio ONU-Hábitat)", None),
}
# "viv" no tiene su propio grupo en diccionario_indicadores.csv: toma estos 5 de vse (ver GUIA_ENFOQUES_URBANOS.md)
ENF_VIV_IND = ["tugurios", "sin_saneamiento", "hacinamiento", "vivienda_baja", "baja_costera_baja"]


def norm(s):
    s = unicodedata.normalize("NFD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


ACENTOS = {"indice": "índice", "razon": "razón", "poblacion": "población", "migracion": "migración", "anios": "años", "sarampion": "sarampión", "poliomielitis": "poliomielitis", "vacunacion": "vacunación", "cobertura": "cobertura",
           "demografica": "demográfica", "renovacion": "renovación", "codigo": "código", "interes": "interés",
           "credito": "crédito", "deficit": "déficit", "publico": "público", "publica": "pública", "economica": "económica",
           "electrica": "eléctrica", "transito": "tránsito", "maritimo": "marítimo", "aereo": "aéreo", "critica": "crítica",
           "climaticos": "climáticos", "dispersion": "dispersión", "fecundidad": "fecundidad", "duracion": "duración",
           "proyeccion": "proyección", "tecnologia": "tecnología", "energia": "energía", "regulacion": "regulación",
           "corrupcion": "corrupción", "exportacion": "exportación", "importacion": "importación", "via": "vía",
           "urbanizacion": "urbanización", "inflacion": "inflación", "pib": "PIB", "co2": "CO2", "tcre": "TCRE",
           "lpi": "LPI", "db": "Doing Business:", "km2": "km²", "teu": "TEU", "ods": "ODS", "fmi": "FMI", "hab": "hab.",
           "vdem": "(V-Dem)", "pct": "%", "x100k": "por 100.000", "x1000": "por 1.000", "x100": "por 100",
           "usd": "US$", "ppa": "PPA", "edad": "edad", "media": "media", "mediana": "mediana", "ugm3": "(µg/m³)"}


def humano(v):
    t = re.sub(r"^es_", "", v).split("_")
    t = " ".join(ACENTOS.get(w, w) for w in t)
    return t[:1].upper() + t[1:]


def es_formula(s):
    return not s or bool(re.search(r"[a-z]_[a-z]|[=×·/]|\bsum\b|\(\w+_", s))


def redondear(x, dec):
    if x is None or pd.isna(x):
        return None
    d = max(dec + 1, 2) if abs(x) < 100 else dec
    r = round(float(x), d)
    return int(r) if r == int(r) and abs(r) > 1e3 else r


def mejor_de(sentido):
    try:
        s = float(sentido)
    except (TypeError, ValueError):
        return None
    return "alto" if s > 0 else "bajo" if s < 0 else None


def formato(var, unidad, valores):
    u = (unidad or "").lower()
    if u in ("1/0", "0/1", "sí/no", "si/no", "dummy") or var.startswith("es_"):
        return "sino", 0
    med = valores.abs().median() if len(valores) else 0
    dec = 0 if med >= 1000 else 1 if med >= 10 else 2
    if ("us$" in u or "usd" in var or "dólares" in u) and med >= 1e6:
        return "usd", 0
    if med >= 1e6:
        return "grande", 0
    return "num", dec


# ---------------------------------------------------------------------------
# Variables combinadas (pedido de la usuaria, 2026-12-26: "complementá las bases tal como recomendás";
# la lista sale de SIGLAS_Y_VARIABLES_REPETIDAS.md, sección "Variables que conviene combinar").
# Mismo concepto medido por dos fuentes: se arma una variable nueva sin tocar las originales.
#   modo "pais": a cada país se le asigna la primera fuente de la lista que tenga algún dato y se usa
#                solo esa (no se mezclan fuentes dentro de la serie de un país, para no inventar saltos).
#   modo "anio": además se rellenan los años que le faltan con la fuente siguiente (solo cuando las
#                dos fuentes publican el mismo número, como la inflación o las camas de la OMS).
# Estado de derecho no se combina: V-Dem, WJP y BTI miden constructos distintos en escalas distintas,
# y V-Dem sola ya cubre casi todos los países.
# ---------------------------------------------------------------------------
COMBINAR = [
    dict(id="combinada_inflacion_ipc_pct", modo="anio", unidad="% anual", mejor="bajo",
         nombre="Inflación anual (Banco Mundial, completada con FMI)",
         fuentes=[("inflacion_ipc_pct", 1, "Banco Mundial"), ("inflacion_ipc_fmi_pct", 1, "FMI WEO")]),
    dict(id="combinada_pib_pc_ppa", modo="pais", unidad="US$ PPA constantes", mejor="alto",
         nombre="PIB per cápita PPA (Banco Mundial; si no tiene, FMI)",
         fuentes=[("pib_pc_ppp", 1, "Banco Mundial"), ("pib_pc_ppa_constante_fmi", 1, "FMI WEO")]),
    dict(id="combinada_camas_hospital_x1000", modo="anio", unidad="por 1.000 hab.", mejor="alto",
         nombre="Camas de hospital (OMS, completada con Banco Mundial)",
         fuentes=[("camas_hospital_oms_x10000", 0.1, "OMS GHO"), ("camas_hospital_x1000", 1, "Banco Mundial")]),
    dict(id="combinada_red_ferroviaria_km", modo="pais", unidad="km", mejor="alto",
         nombre="Red ferroviaria (UIC vía Banco Mundial; si no tiene, CIA World Factbook)",
         fuentes=[("red_ferroviaria_km", 1, "UIC vía Banco Mundial"), ("red_ferroviaria_km_factbook", 1, "CIA World Factbook")]),
    dict(id="combinada_contenedores_teu", modo="pais", unidad="TEU", mejor="alto",
         nombre="Tráfico portuario de contenedores (UNCTAD vía Banco Mundial; si no tiene, ITF/OCDE)",
         fuentes=[("trafico_contenedores_teu", 1, "UNCTAD vía Banco Mundial"), ("itf_contenedores_maritimos_teu", 1, "ITF/OCDE")]),
    dict(id="combinada_residuos_municipales_kg_hab", modo="pais", unidad="kg por habitante", mejor="bajo",
         nombre="Residuos municipales generados por habitante (Eurostat en la UE, OCDE en el resto)",
         fuentes=[("residuos_municipales_generados_kg_hab", 1, "Eurostat"), ("residuos_municipales_kg_hab", 1, "OCDE")]),
]


def agregar_combinadas(b, anios):
    """Suma a la base una fila por país para cada variable combinada; devuelve también qué fuente usó cada país."""
    filas, fuente_pais = [], {}
    for c in COMBINAR:
        partes = []
        for var, factor, nombre in c["fuentes"]:
            g = b[b.variable == var].drop_duplicates("pais_iso3").set_index("pais_iso3")[anios] * factor
            partes.append((g, nombre))
        if not any(len(g) for g, _ in partes):
            continue
        isos = sorted(set().union(*[set(g.index) for g, _ in partes]))
        usado = {}
        for iso in isos:
            serie, origen = None, []
            for g, nombre in partes:
                if iso not in g.index or not g.loc[iso].notna().any():
                    continue
                if serie is None:
                    serie, origen = g.loc[iso].copy(), [nombre]
                    if c["modo"] == "pais":
                        break
                else:
                    hueco = serie.isna() & g.loc[iso].notna()
                    if hueco.any():
                        serie[hueco] = g.loc[iso][hueco]
                        origen.append(nombre)
            if serie is None:
                continue
            usado[iso] = " + ".join(origen)
            fila = {"pais_iso3": iso, "variable": c["id"], **serie.to_dict()}
            filas.append(fila)
        fuente_pais[c["id"]] = usado
    if filas:
        b = pd.concat([b, pd.DataFrame(filas)], ignore_index=True)
    return b, fuente_pais


def leer_base(isos):
    con = sqlite3.connect(BASE)
    b = pd.read_sql("select * from base_absoluta where nivel='pais' and (apertura is null or apertura='')", con)
    con.close()
    anios = [c for c in b.columns if c.isdigit() and ANIO_DESDE <= int(c) <= date.today().year]
    b[anios] = b[anios].apply(pd.to_numeric, errors="coerce")
    b = b[b.pais_iso3.isin(isos) & b[anios].notna().any(axis=1)]
    b, fuente_pais = agregar_combinadas(b, anios)
    return b, anios, fuente_pais


def serie_indicador(g, anios, dec):
    """Series por país (desde el primer año con dato) y mediana mundial por año."""
    g = g.drop_duplicates("pais_iso3").set_index("pais_iso3")[anios]
    con_dato = [a for a in anios if g[a].notna().any()]
    a0, a1 = int(con_dato[0]), int(con_dato[-1])
    cols = [str(a) for a in range(a0, a1 + 1)]
    serie = {}
    for iso, fila in g[cols].iterrows():
        vals = [redondear(x, dec) for x in fila.tolist()]
        while vals and vals[-1] is None:
            vals.pop()
        if any(v is not None for v in vals):
            serie[iso] = vals
    n = g[cols].notna().sum()
    minimo = max(20, 0.6 * n[n > 0].median())
    mediana = [redondear(g[c].median(), dec) if n[c] >= minimo else None for c in cols]
    return a0, serie, mediana


def construir_desc_global():
    """variable -> {desc, unidad}: la mejor descripción/unidad de cualquier vista. Una variable repetida
    en varias matrices (ver SIGLAS_Y_VARIABLES_REPETIDAS.md) a veces trae descripción solo en una de ellas;
    esto evita que la otra vista caiga en el nombre crudo de la variable (humano(var)) por las dudas."""
    out = {}
    for vid, nombre, carpeta, matriz, archivo_vars, cols in VISTAS:
        if not archivo_vars or not (ETL / carpeta / archivo_vars).exists():
            continue
        v = pd.read_csv(ETL / carpeta / archivo_vars)
        cvar = "variable" if "variable" in v.columns else "columna"
        for _, r in v.iterrows():
            var = str(r[cvar]).strip()
            desc = "" if pd.isna(r.get("descripcion")) else str(r["descripcion"]).strip()
            unidad = "" if pd.isna(r.get("unidad")) else str(r["unidad"]).strip()
            d = out.setdefault(var, {"desc": "", "unidad": ""})
            if desc and not d["desc"]:
                d["desc"] = desc
            if unidad and not d["unidad"]:
                d["unidad"] = unidad
    return out


def variables_de_vista(vid, carpeta, archivo_vars, cols, matriz, vars_base):
    """{variable: {kpis: [n...], unidad, mejor, desc, fuente}} en el orden de la matriz."""
    out = {}
    if archivo_vars:
        v = pd.read_csv(ETL / carpeta / archivo_vars)
        cvar = "variable" if "variable" in v.columns else "columna"
        ckpi = "kpi" if "kpi" in v.columns else "kpis"
        for _, r in v.iterrows():
            var = str(r[cvar]).strip()
            if var not in vars_base:
                continue
            kpis = [int(x) for x in re.findall(r"\d+", str(r[ckpi]))]
            if not kpis:
                continue
            desc = "" if pd.isna(r.get("descripcion")) else str(r["descripcion"]).strip()
            fuente = "" if pd.isna(r.get("fuente")) else str(r["fuente"]).strip()
            out[var] = dict(kpis=kpis, unidad="" if pd.isna(r.get("unidad")) else str(r["unidad"]),
                            mejor=mejor_de(r.get("sentido")), desc=desc, fuente=fuente,
                            plano="" if pd.isna(r.get("plano")) else str(r.get("plano")))
    else:   # demografía: variables_base de la matriz, con comodines (mortalidad_*_hombres_x1000)
        for _, r in matriz.iterrows():
            for item in re.split(r"[;,]", str(r[cols["vars"]])):
                item = item.strip()
                if not item:
                    continue
                pat = re.compile("^" + re.escape(item).replace(r"\*", ".*") + "$")
                for var in sorted(x for x in vars_base if pat.match(x)):
                    d = out.setdefault(var, dict(kpis=[], unidad="", mejor=None, desc="", fuente="", plano=""))
                    if int(r[cols["n"]]) not in d["kpis"]:
                        d["kpis"].append(int(r[cols["n"]]))
                    for p, m in SENTIDO_DEMO:
                        if d["mejor"] is None and re.search(p, var):
                            d["mejor"] = m
    return sumar_combinadas(out, vars_base)


def sumar_combinadas(out, vars_base):
    """Si una vista usa alguna variable de un grupo combinable, suma la combinada al mismo KPI, primera."""
    for c in COMBINAR:
        presentes = [v for v, _, _ in c["fuentes"] if v in out]
        if not presentes or c["id"] not in vars_base:
            continue
        kpis = sorted({k for v in presentes for k in out[v]["kpis"]})
        regla = ("para cada país, la primera fuente con dato, sin mezclar fuentes en su serie" if c["modo"] == "pais"
                 else "la primera fuente y, en los años que le faltan, la siguiente")
        desc = (f"Variable combinada: {' → '.join(n for _, _, n in c['fuentes'])} ({regla}). "
                f"Las originales siguen abajo con su fuente.")
        nuevo = {c["id"]: dict(kpis=kpis, unidad=c["unidad"], mejor=c["mejor"], desc=desc,
                               fuente="Combinada: " + " / ".join(n for _, _, n in c["fuentes"]), plano="", nombre=c["nombre"])}
        orden = list(out.items())
        k = min(i for i, (v, _) in enumerate(orden) if v in presentes)
        out = dict(orden[:k] + list(nuevo.items()) + orden[k:])
    return out


def armar_vista(vid, nombre, carpeta, archivo_matriz, archivo_vars, cols, base, anios, dicc, desc_global):
    matriz = pd.read_csv(ETL / carpeta / archivo_matriz)
    vars_base = set(base.variable)
    meta = variables_de_vista(vid, carpeta, archivo_vars, cols, matriz, vars_base)
    cdim = cols.get("dim", "dimension")
    temas, kpis, indicadores = [], [], {}
    for dim in matriz[cdim].drop_duplicates():
        temas.append({"id": f"{vid}{len(temas) + 1}", "nombre": dim})
    tema_de = {t["nombre"]: t["id"] for t in temas}
    sin_dato = 0
    for var, m in meta.items():
        g = base[base.variable == var]
        if g.pais_iso3.nunique() < 5:
            sin_dato += 1
            continue
        valores = g[anios].stack()
        d = dicc.get(var, {})
        dg = desc_global.get(var, {})
        unidad = m["unidad"] or dg.get("unidad") or d.get("unidad") or ""
        fmt, dec = formato(var, unidad, valores)
        a0, serie, mediana = serie_indicador(g, anios, dec)
        fuente = m["fuente"] if m["fuente"] not in ("", "ver su paso", "BM", "cálculo propio") else (d.get("fuente") or m["fuente"])
        if fmt == "sino":
            mediana = [None] * len(mediana)   # la mediana de un sí/no no dice nada: la página muestra el % de "sí"
        desc = m["desc"] or dg.get("desc") or ""
        nom = m.get("nombre") or (desc if desc and not es_formula(desc) and len(desc) <= 110 else humano(var))
        ult = g.drop_duplicates("pais_iso3").set_index("pais_iso3")[anios]
        ultimo = max(int(c) for c in anios if ult[c].notna().any())
        recientes = int(ult[[c for c in anios if int(c) >= ultimo - 4]].notna().any(axis=1).sum())
        indicadores[var] = {
            "id": var, "nombre": nom, "unidad": unidad, "mejor": m["mejor"], "dec": dec, "fmt": fmt,
            "fuente": fuente, "var": var, "nota": desc if desc and desc != nom else "", "plano": m["plano"],
            "a0": a0, "serie": serie, "mediana": mediana, "_rec": recientes,
        }
    for _, r in matriz.iterrows():
        n = int(r[cols["n"]])
        ids = [v for v, m in meta.items() if n in m["kpis"] and v in indicadores]
        # métrica principal: la de más países con dato reciente, prefiriendo las que tienen "mejor"
        principal = max(ids, key=lambda v: (indicadores[v]["mejor"] is not None, indicadores[v]["fmt"] != "sino",
                                            indicadores[v]["_rec"], v.startswith("combinada_")), default=None)
        txt = lambda c: "" if c not in r or pd.isna(r[c]) else str(r[c]).strip()
        kpis.append({"n": n, "tema": tema_de[r[cdim]], "nombre": txt(cols["nombre"]),
                     "que": txt(cols["que"]), "bien": txt(cols["bien"]), "mal": txt(cols["mal"]),
                     "vac": txt(cols.get("vac", "vacios_de_datos")), "vars": ids, "principal": principal})
    for i in indicadores.values():
        i.pop("_rec")
        i["kpis"] = [k["n"] for k in kpis if i["id"] in k["vars"]]
        i["tema"] = next(k["tema"] for k in kpis if i["id"] in k["vars"])
    orden = [v for k in kpis for v in k["vars"]]
    lista = sorted(indicadores.values(), key=lambda i: orden.index(i["id"]))
    print(f"  {nombre}: {len(kpis)} KPI, {len(temas)} dimensiones, {len(lista)} variables con dato"
          + (f" ({sin_dato} sin datos suficientes)" if sin_dato else ""))
    etq = ETIQ.get(vid, ("Lectura favorable", "Lectura desfavorable"))
    return {"id": vid, "nombre": nombre, "temas": temas, "kpis": kpis, "indicadores": lista,
            "etiquetas": {"bien": etq[0], "mal": etq[1]}}


def armar_ciudades():
    d = ETL / "riesgo_ciudades_mundo" / "datos"
    a = pd.read_csv(d / "amenaza_capacidad_mundo.csv")
    geo = pd.read_csv(d / "ciudades_mundo.csv").set_index("id")
    fp = RAIZ / "consultas" / "scorecard_undrr" / "herramientas" / "preguntas_en.json"
    if fp.exists():
        preg = json.loads(fp.read_text(encoding="utf-8"))
        maximo = {e: 5 * sum(1 for q in preg if q["sheet"] == e) for e, _ in ESENCIALES}
    else:   # preguntas por Esencial de la herramienta detallada (118 preguntas, 5 puntos cada una)
        maximo = dict(zip([e for e, _ in ESENCIALES], [45, 30, 50, 50, 30, 65, 50, 165, 85, 20]))
    # Las 16 hechas a mano: porcentaje por Esencial del resumen comparativo (el modelo no las reemplaza)
    mano = {}
    rx = RAIZ / "consultas" / "scorecard_undrr" / "latam" / "Resumen_comparativo_scorecards_UNDRR.xlsx"
    if rx.exists():
        r = pd.read_excel(rx, sheet_name="Resumen")
        cols_e = [c for c in r.columns if re.match(r"^\d+ .*\(%\)$", str(c))]
        hechas = a[a.hecha_a_mano]
        for _, f in r.iterrows():
            clave = norm(f["Ciudad"]).replace("santiago de ", "").split(" ")[0]
            hit = hechas[hechas.ciudad.map(lambda c: clave in norm(c).replace("santiago de ", "").split(" ")[:2])]
            if len(hit) == 1 and len(cols_e) == 10:
                mano[hit.id.iloc[0]] = [int(f[c]) for c in cols_e]
    def num(x, k=None):
        if x is None or pd.isna(x):
            return None
        return round(float(x), k) if k is not None else int(round(float(x)))

    enf = pd.read_csv(ETL / "enfoques_urbanos" / "datos" / "indices_enfoques.csv").set_index("id")
    ind_raw = pd.read_csv(ETL / "enfoques_urbanos" / "datos" / "indicadores_enfoques.csv").set_index("id")
    dicc_ind = pd.read_csv(ETL / "enfoques_urbanos" / "datos" / "diccionario_indicadores.csv")
    nom2cod = {v[2]: k for k, v in ENF_INFO.items() if v[2]}   # "Ecología política urbana" -> "epu", etc.
    enf_ind = {cod: [] for cod in ENF_INFO}
    ind_meta = {}
    for _, r in dicc_ind.iterrows():
        cod = nom2cod.get(r.enfoque)
        if cod and r.indicador in ind_raw.columns:
            enf_ind[cod].append(r.indicador)
            dec = 0 if "0 o" in str(r.unidad) or "cantidad" in str(r.unidad) else (1 if ind_raw[r.indicador].abs().median() >= 10 else 2)
            ind_meta[r.indicador] = {"nombre": r.nombre, "unidad": "" if pd.isna(r.unidad) else str(r.unidad),
                                      "sentido": int(r.sentido), "dec": dec,
                                      "fuente": "" if pd.isna(r.fuente) else str(r.fuente),
                                      "mediana": num(ind_raw[r.indicador].median(), dec)}
    enf_ind["viv"] = [i for i in ENF_VIV_IND if i in ind_raw.columns]   # ya tienen su meta: están también en "vse"
    clu_f = ETL / "clusters_ciudades" / "datos" / "urbano" / "asignacion_ciudades.csv"
    clu = pd.read_csv(clu_f).set_index("id") if clu_f.exists() else pd.DataFrame()
    grupos = {}
    pg = ETL / "clusters_ciudades" / "datos" / "urbano" / "perfil_grupos.csv"
    if pg.exists():
        grupos = {int(r.grupo): r.nombre for r in pd.read_csv(pg).itertuples()}
    met = pd.read_csv(ETL / "metro_ciudades" / "datos" / "metro_ciudades.csv").set_index("ciudad_id")
    ac = RAIZ / "consultas" / "scorecard_undrr" / "alta_confianza" / "datos" / "resumen_ciudades.csv"
    alta = pd.read_csv(ac).set_index("id") if ac.exists() else pd.DataFrame()

    ciudades = []
    for _, f in a.iterrows():
        cid = f["id"]
        pct = mano.get(cid) or [num(100 * f[f"modelo_{e}"] / maximo[e]) for e, _ in ESENCIALES]
        c = {"id": cid, "n": f["ciudad"], "iso": f["iso3"], "pais": f["pais"], "reg": f["region"],
             "pob": num(f["poblacion"]), "tot": num(f["total_590"]), "sal": num(f["salud_115"]),
             "e": pct, "am": num(f["indice_amenaza"], 3), "amp": f["amenaza_principal"],
             "pri": num(f["prioridad"], 3), "mano": bool(f["hecha_a_mano"])}
        if cid in geo.index:
            c["lat"], c["lon"] = num(geo.at[cid, "lat"], 2), num(geo.at[cid, "lon"], 2)
            if not pd.isna(geo.at[cid, "tipo"]):
                c["tipo"] = geo.at[cid, "tipo"]
        if cid in enf.index:
            c["enf"] = [num(enf.at[cid, f"indice_{k}"], 2) for k, _ in ENFOQUES]
            if not pd.isna(enf.at[cid, "tipo_nombre"]):
                c["tip"] = enf.at[cid, "tipo_nombre"]
        if cid in ind_raw.index:
            sub = {}
            for cod, ids in enf_ind.items():
                vals = {i: num(ind_raw.at[cid, i], ind_meta[i]["dec"]) for i in ids if not pd.isna(ind_raw.at[cid, i])}
                if vals:
                    sub[cod] = vals
            if sub:
                c["sub"] = sub
        if cid in clu.index and not pd.isna(clu.at[cid, "grupo"]):
            c["gru"] = grupos.get(int(clu.at[cid, "grupo"]), str(int(clu.at[cid, "grupo"])))
        if cid in met.index:
            c["metro"] = num(met.at[cid, "metro_km"], 1) if met.at[cid, "tiene_metro"] in (True, 1, "True", "1") else 0
        if cid in alta.index:
            r = alta.loc[cid]
            c["ac"] = {"ev": num(r.con_evidencia), "alta": num(r.alta), "cob": num(r.cobertura_pct),
                       "pts": num(r.puntaje_EN_con_evidencia), "max": num(r.maximo_EN_respondidas), "fu": num(r.fuentes)}
        ciudades.append(c)
    ciudades.sort(key=lambda c: -(c["pob"] or 0))
    print(f"  Ciudades: {len(ciudades)} (a mano con detalle por Esencial: {len(mano)}; con evidencia citada: {len(alta)})")
    cat_enf = {cod: {"indice": ENF_INFO[cod][0], "pregunta": ENF_INFO[cod][1],
                      "ind": [{"id": i, **ind_meta[i]} for i in ids]}
               for cod, ids in enf_ind.items() if ids}
    return {"esenciales": [{"id": e, "nombre": n, "max": maximo[e]} for e, n in ESENCIALES],
            "enfoques": [{"id": k, "nombre": n} for k, n in ENFOQUES], "cat_enf": cat_enf, "ciudades": ciudades}


# ---------------------------------------------------------------------------
# Pestaña "Pares": sumar países en grupos (a mano o una alianza) y comparar los grupos
# ---------------------------------------------------------------------------
# Cada variable dice cómo se junta en un grupo:
#   suma   se suman los miembros (población, PIB, exportaciones, gasto militar...)
#   razon  cociente de dos sumas (PIB per cápita del grupo = suma del PIB / suma de la población)
#   pond   promedio ponderado por "peso" (tasas, índices y % del PIB: no se suman)
# foto: dato de un solo corte (superficie, aeropuertos, metro...): se usa el último que haya.
# (id, tema, nombre, unidad, agregación, extra, fmt, dec, mejor, nota)
PARES_TEMAS = [
    ("poblacion", "Población y territorio"), ("economia", "Economía"), ("comercio", "Comercio e inversión"),
    ("produccion", "Producción"), ("conocimiento", "Conocimiento y tecnología"), ("defensa", "Defensa y seguridad"),
    ("infra", "Infraestructura y logística"), ("bienestar", "Bienestar e instituciones"), ("ambiente", "Ambiente"),
]
PARES_VARS = [
    ("poblacion", "poblacion", "Población", "personas", "suma", {}, "grande", 0, None, ""),
    ("superficie_total_km2", "poblacion", "Superficie", "km²", "suma", {"foto": True}, "grande", 0, None, "CIA World Factbook, foto de enero de 2026."),
    ("densidad", "poblacion", "Densidad de población", "hab. por km²", "razon", {"num": ["poblacion"], "den": "superficie_total_km2"}, "num", 1, None, "Población del grupo dividida por su superficie."),
    ("fuerza_laboral_personas", "poblacion", "Fuerza laboral", "personas", "suma", {}, "grande", 0, None, ""),
    ("tierra_agricola_ha", "poblacion", "Tierra agrícola", "hectáreas", "suma", {}, "grande", 0, None, ""),
    ("pib_usd", "economia", "PIB", "US$ corrientes", "suma", {}, "usd", 0, None, ""),
    ("pib_ppa_usd", "economia", "PIB a paridad de poder adquisitivo", "US$ internacionales", "suma", {}, "usd", 0, None, "PIB per cápita PPA × población de cada país, como en la suma del PIB por grupo del proyecto."),
    ("pib_pc_ppa", "economia", "PIB per cápita PPA", "US$ internacionales", "razon", {"num": ["pib_ppa_usd"], "den": "poblacion"}, "usd", 0, "alto", "PIB PPA del grupo dividido por su población: es el ingreso medio de una persona del grupo."),
    ("pib_pc_usd", "economia", "PIB per cápita", "US$ corrientes", "razon", {"num": ["pib_usd"], "den": "poblacion"}, "usd", 0, "alto", ""),
    ("inflacion_ipc_pct", "economia", "Inflación (IPC)", "% anual", "pond", {"peso": "pib_usd"}, "num", 1, None, "Promedio ponderado por el PIB, como hace el FMI con sus agregados regionales."),
    ("desempleo_pct", "economia", "Desempleo", "% de la fuerza de trabajo", "pond", {"peso": "fuerza_laboral_personas"}, "num", 1, "bajo", "Ponderado por la fuerza laboral: es la tasa de desempleo del grupo."),
    ("ingresos_gg_pct_pib", "economia", "Ingresos del gobierno", "% del PIB", "pond", {"peso": "pib_usd"}, "num", 1, None, "Ponderado por el PIB: equivale a sumar los ingresos y dividir por el PIB del grupo."),
    ("deuda_bruta_gg_pct_pib", "economia", "Deuda pública bruta", "% del PIB", "pond", {"peso": "pib_usd"}, "num", 1, "bajo", "Ponderado por el PIB: equivale a la deuda del grupo sobre su PIB."),
    ("reservas_internacionales_usd", "economia", "Reservas internacionales", "US$", "suma", {}, "usd", 0, None, ""),
    ("deuda_externa_usd", "economia", "Deuda externa total", "US$", "suma", {}, "usd", 0, None, "El Banco Mundial (IDS) la publica solo para países de ingreso bajo y mediano."),
    ("exportaciones_bys_usd", "comercio", "Exportaciones de bienes y servicios", "US$ corrientes", "suma", {}, "usd", 0, None, "Incluye el comercio entre los miembros del grupo."),
    ("importaciones_bys_usd", "comercio", "Importaciones de bienes y servicios", "US$ corrientes", "suma", {}, "usd", 0, None, "Incluye el comercio entre los miembros del grupo."),
    ("apertura_comercial_pct", "comercio", "Apertura comercial", "(exportaciones + importaciones) en % del PIB", "razon", {"num": ["exportaciones_bys_usd", "importaciones_bys_usd"], "den": "pib_usd", "factor": 100}, "num", 1, None, "Suma de exportaciones e importaciones del grupo sobre su PIB. Cuenta el comercio entre miembros."),
    ("ied_entrada_usd", "comercio", "Inversión extranjera directa recibida (neta)", "US$ corrientes", "suma", {}, "usd", 0, None, "Puede ser negativa (desinversión)."),
    ("exportaciones_alta_tecnologia_usd", "comercio", "Exportaciones de alta tecnología", "US$ corrientes", "suma", {}, "usd", 0, None, ""),
    ("exportaciones_semiconductores_usd", "comercio", "Exportaciones de semiconductores", "US$ corrientes", "suma", {}, "usd", 0, None, ""),
    ("exportaciones_bienes_capital_usd", "comercio", "Exportaciones de bienes de capital", "US$ corrientes", "suma", {}, "usd", 0, None, ""),
    ("valor_agregado_manufactura_usd2015", "produccion", "Valor agregado de la manufactura", "US$ constantes de 2015", "suma", {}, "usd", 0, None, ""),
    ("manufactura_pct_pib", "produccion", "Manufactura", "% del PIB", "pond", {"peso": "pib_usd"}, "num", 1, None, "Ponderado por el PIB."),
    ("empleo_manufactura_miles", "produccion", "Empleo en la manufactura", "miles de ocupados", "suma", {}, "num", 0, None, ""),
    ("tierras_cultivo_ha", "produccion", "Tierras de cultivo", "hectáreas", "suma", {}, "grande", 0, None, ""),
    ("produccion_cereales_t", "produccion", "Producción de cereales", "toneladas", "suma", {}, "grande", 0, None, ""),
    ("bovinos_cabezas", "produccion", "Ganado bovino", "cabezas", "suma", {}, "grande", 0, None, ""),
    ("patentes_residentes", "conocimiento", "Solicitudes de patentes de residentes", "solicitudes", "suma", {}, "num", 0, None, ""),
    ("articulos_cientificos", "conocimiento", "Artículos científicos y técnicos", "artículos", "suma", {}, "num", 0, None, ""),
    ("cobros_propiedad_intelectual_usd", "conocimiento", "Cobros por propiedad intelectual", "US$ corrientes", "suma", {}, "usd", 0, None, "Regalías y licencias que el resto del mundo le paga al país."),
    ("gasto_en_i_d_pct_pib", "conocimiento", "Gasto en investigación y desarrollo", "% del PIB", "pond", {"peso": "pib_usd"}, "num", 2, "alto", "Ponderado por el PIB: equivale al gasto en I+D del grupo sobre su PIB."),
    ("investigadores_id_por_millon", "conocimiento", "Investigadores", "por millón de habitantes", "pond", {"peso": "poblacion"}, "num", 0, "alto", "Ponderado por la población."),
    ("usuarios_internet_pct", "conocimiento", "Usuarios de internet", "% de la población", "pond", {"peso": "poblacion"}, "num", 1, "alto", "Ponderado por la población: es el % de personas del grupo que usa internet."),
    ("gasto_militar_usd", "defensa", "Gasto militar", "US$ corrientes", "suma", {}, "usd", 0, None, ""),
    ("gasto_militar_pct_pib", "defensa", "Gasto militar", "% del PIB", "razon", {"num": ["gasto_militar_usd"], "den": "pib_usd", "factor": 100}, "num", 2, None, "Gasto militar del grupo sobre su PIB."),
    ("fuerzas_armadas_personal", "defensa", "Personal de las fuerzas armadas", "personas", "suma", {}, "grande", 0, None, ""),
    ("militares_x1000", "defensa", "Personal militar por habitante", "por 1.000 hab.", "razon", {"num": ["fuerzas_armadas_personal"], "den": "poblacion", "factor": 1000}, "num", 1, None, ""),
    ("muertes_conflictos_armados", "defensa", "Muertes en conflictos armados", "muertes", "suma", {}, "num", 0, "bajo", "UCDP: cada conflicto cuenta en el país donde ocurre."),
    ("trafico_contenedores_teu", "infra", "Tráfico portuario de contenedores", "TEU", "suma", {}, "grande", 0, None, ""),
    ("flota_mercante_buques", "infra", "Flota mercante", "buques", "suma", {"foto": True}, "num", 0, None, ""),
    ("carga_aerea_millones_tkm", "infra", "Carga aérea", "millones de t-km", "suma", {}, "num", 0, None, ""),
    ("aeropuertos_n", "infra", "Aeropuertos", "aeropuertos", "suma", {"foto": True}, "num", 0, None, "CIA World Factbook."),
    ("red_ferroviaria_km_factbook", "infra", "Red ferroviaria", "km", "suma", {"foto": True}, "num", 0, None, "CIA World Factbook."),
    ("metro_km", "infra", "Red de metro o subte", "km", "suma", {"foto": True}, "num", 0, None, "Wikipedia (List of metro systems). Un país sin metro cuenta como 0."),
    ("esperanza_vida", "bienestar", "Esperanza de vida", "años", "pond", {"peso": "poblacion"}, "num", 1, "alto", "Ponderada por la población (aproximación: la del grupo exacta sale de sus tablas de vida)."),
    ("mortalidad_infantil", "bienestar", "Mortalidad infantil", "por 1.000 nacidos vivos", "pond", {"peso": "poblacion"}, "num", 1, "bajo", "Ponderada por la población (aproximación: lo exacto sería ponderar por nacimientos)."),
    ("escolaridad_promedio_25mas_anios", "bienestar", "Años de escolaridad (25 años y más)", "años", "pond", {"peso": "poblacion"}, "num", 1, "alto", "Ponderados por la población."),
    ("medicos_x1000", "bienestar", "Médicos", "por 1.000 hab.", "pond", {"peso": "poblacion"}, "num", 1, "alto", "Ponderado por la población: médicos del grupo sobre su población."),
    ("gasto_salud_pct_pib", "bienestar", "Gasto del gobierno en salud", "% del PIB", "pond", {"peso": "pib_usd"}, "num", 1, None, "Ponderado por el PIB."),
    ("gasto_educacion_pct_pib", "bienestar", "Gasto público en educación", "% del PIB", "pond", {"peso": "pib_usd"}, "num", 1, None, "Ponderado por el PIB."),
    ("felicidad", "bienestar", "Felicidad (World Happiness Report)", "0 a 10", "pond", {"peso": "poblacion"}, "num", 2, "alto", "Promedio ponderado por la población."),
    ("gini", "bienestar", "Desigualdad (Gini)", "índice 0-100", "pond", {"peso": "poblacion"}, "num", 1, "bajo", "Promedio de los Gini nacionales ponderado por la población. No es el Gini del grupo juntando a todas sus personas (ese sería más alto si los países tienen ingresos muy distintos)."),
    ("indice_democracia_electoral_0_1", "bienestar", "Democracia electoral (V-Dem)", "0 a 1", "pond", {"peso": "poblacion"}, "num", 2, "alto", "Promedio ponderado por la población: cuánta democracia vive una persona promedio del grupo."),
    ("indice_control_corrupcion_0_100", "bienestar", "Control de la corrupción (Banco Mundial)", "percentil 0 a 100", "pond", {"peso": "poblacion"}, "num", 0, "alto", "Promedio ponderado por la población."),
    ("efectividad_gobierno", "bienestar", "Efectividad del gobierno (Banco Mundial)", "-2,5 a 2,5", "pond", {"peso": "poblacion"}, "num", 2, "alto", "Promedio ponderado por la población."),
    ("emisiones_gei_total_mtco2e", "ambiente", "Emisiones de gases de efecto invernadero", "millones de t de CO2 eq.", "suma", {}, "num", 0, "bajo", ""),
    ("emisiones_gei_pc", "ambiente", "Emisiones por habitante", "t de CO2 eq.", "razon", {"num": ["emisiones_gei_total_mtco2e"], "den": "poblacion", "factor": 1e6}, "num", 1, "bajo", ""),
    ("electricidad_renovable_pct", "ambiente", "Electricidad de fuentes renovables", "% de la generación", "pond", {"peso": "poblacion"}, "num", 1, "alto", "Ponderada por la población (aproximación: lo exacto sería ponderar por la electricidad generada)."),
]
# Variables que hay que leer aunque no se muestren: pib_pc_ppp (para el PIB PPA de cada país).
PARES_AUX = ["pib_pc_ppp"]
# Fuente para mostrar cuando la del diccionario es la de todo un paso y no la de la variable
PARES_FUENTE = {
    "poblacion": "Banco Mundial (ONU World Population Prospects)",
    "pib_usd": "Banco Mundial (WDI, cuentas nacionales)",
    "pib_ppa_usd": "Banco Mundial (PIB per cápita PPA y población); cálculo propio",
    "esperanza_vida": "Banco Mundial (ONU WPP)", "mortalidad_infantil": "Banco Mundial (UN IGME)",
    "medicos_x1000": "OMS vía Banco Mundial", "gasto_salud_pct_pib": "OMS (cuentas de salud) vía Banco Mundial",
    "gasto_educacion_pct_pib": "UNESCO-UIS vía Banco Mundial", "felicidad": "World Happiness Report",
    "gini": "Banco Mundial (Plataforma de Pobreza y Desigualdad)",
    "indice_democracia_electoral_0_1": "V-Dem v16", "indice_control_corrupcion_0_100": "Banco Mundial (WGI)",
    "efectividad_gobierno": "Banco Mundial (WGI)",
    "reservas_internacionales_usd": "Banco Mundial (WDI)", "deuda_externa_usd": "Banco Mundial (International Debt Statistics)",
    "patentes_residentes": "OMPI vía Banco Mundial", "usuarios_internet_pct": "UIT vía Banco Mundial",
    "gasto_en_i_d_pct_pib": "UNESCO-UIS vía Banco Mundial",
}
# Nombres cortos que conviene aclarar en la página
PARES_CORTO = {"g20": "G20 (19 países)", "opep_plus": "OPEP+ (los de fuera de la OPEP)"}
PARES_RESUMEN = ["poblacion", "pib_usd", "pib_ppa_usd", "superficie_total_km2", "exportaciones_bys_usd", "gasto_militar_usd"]


def sig(x, n=4):
    """Redondeo a n cifras significativas (para sumar alcanza y achica el archivo)."""
    if x is None or pd.isna(x):
        return None
    x = float(x)
    if x == 0:
        return 0
    from math import floor, log10
    d = n - 1 - floor(log10(abs(x)))
    r = round(x, d)
    return int(r) if d <= 0 else r


def nombres_cortos_grupos():
    """NOMBRE_CORTO del script de PIB por grupo, para que las dos salidas llamen igual a cada grupo."""
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("sumar_pib_grupos", ETL / "pib_grupos" / "sumar_pib_grupos.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return dict(m.NOMBRE_CORTO)
    except Exception as e:   # si el script cambió o no está, quedan las siglas
        print(f"  pares: sin nombres cortos de pib_grupos ({e})")
        return {}


def armar_grupos(isos):
    """Alianzas con su membresía plena por año (etl/alianzas): {iso: [[desde, hasta], ...]}."""
    a = pd.read_csv(ETL / "alianzas" / "alianzas_pais_anual.csv")
    a = a[a.iso3.isin(isos)]
    m = pd.read_csv(ETL / "alianzas" / "membresias_organizaciones.csv").drop_duplicates("organizacion")
    info = {r.organizacion.lower(): (r.organizacion_nombre, r.tipo) for r in m.itertuples()}
    corto = nombres_cortos_grupos()
    corto.update(PARES_CORTO)   # G20 sin la UE ni la UA; OPEP+ solo cuenta a los de fuera de la OPEP
    grupos = []
    for col in [c for c in a.columns if c.startswith("miembro_")]:
        g = col.removeprefix("miembro_")
        miembros = {}
        for iso, d in a[a[col] == 1].groupby("iso3"):
            anios = sorted(d.anio.astype(int))
            tramos, ini = [], anios[0]
            for x, y in zip(anios, anios[1:] + [None]):
                if y != x + 1:
                    tramos.append([ini, x]); ini = y
            miembros[iso] = tramos
        if len(miembros) < 2:
            continue
        nombre, tipo = info.get(g, (corto.get(g, g.upper()), "otra"))
        grupos.append({"id": g, "corto": corto.get(g, g.upper()), "nombre": nombre, "tipo": tipo, "miembros": miembros})
    orden = {"económica-comercial": 0, "foro informal": 1, "militar-seguridad": 2, "política-diplomática": 3, "energética": 4}
    grupos.sort(key=lambda x: (orden.get(x["tipo"], 9), x["corto"]))
    return grupos


def armar_pares(isos, dicc):
    """Series por país de las variables de PARES_VARS + alianzas por año, para la pestaña Pares."""
    hoy = date.today().year
    base_ids = [v[0] for v in PARES_VARS if v[4] != "razon"] + PARES_AUX
    con = sqlite3.connect(BASE)
    marcas = ",".join("?" * len(base_ids))
    b = pd.read_sql(f"select * from base_absoluta where nivel='pais' and (apertura is null or apertura='') and variable in ({marcas})",
                    con, params=base_ids)
    con.close()
    anios = [str(a) for a in range(ANIO_DESDE, hoy + 1) if str(a) in b.columns]
    b = b[b.pais_iso3.isin(isos)].drop_duplicates(["pais_iso3", "variable"])
    largo = b.melt(id_vars=["pais_iso3", "variable", "sin_anio"], value_vars=anios, var_name="anio", value_name="valor")
    largo["valor"] = pd.to_numeric(largo["valor"], errors="coerce")
    # Datos sin año (superficie del Factbook): van al año actual, como foto
    sa = b[b.sin_anio.notna()][["pais_iso3", "variable", "sin_anio"]].rename(columns={"sin_anio": "valor"})
    sa["valor"] = pd.to_numeric(sa["valor"], errors="coerce"); sa["anio"] = str(hoy)
    largo = pd.concat([largo.dropna(subset=["valor"])[["pais_iso3", "variable", "anio", "valor"]], sa.dropna(subset=["valor"])])
    # Capacidades del Banco Mundial que la base no tiene (bajar_capacidades_bm.py)
    fuentes_bm = {}
    cap = CARPETA / "capacidades_bm.csv"
    if cap.exists():
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("bajar_capacidades_bm", CARPETA / "bajar_capacidades_bm.py")
            m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
            fuentes_bm = {k: f for k, (_, f) in m.INDICADORES.items()}
        except Exception:
            pass
        c = pd.read_csv(cap)
        c = c[c.iso3.isin(isos) & c.variable.isin(base_ids)]
        c = c.rename(columns={"iso3": "pais_iso3"}).assign(anio=lambda d: d.anio.astype(str))
        largo = pd.concat([largo[~largo.variable.isin(c.variable.unique())], c[["pais_iso3", "variable", "anio", "valor"]]])
    else:
        print("  pares: falta capacidades_bm.csv (correr bajar_capacidades_bm.py); gasto militar y comercio quedan vacíos")
    ancho = largo.pivot_table(index=["variable", "pais_iso3"], columns="anio", values="valor", aggfunc="first")
    cols = [str(a) for a in range(ANIO_DESDE, hoy + 1)]
    ancho = ancho.reindex(columns=cols)
    # PIB PPA de cada país = PIB per cápita PPA × población (misma regla que etl/pib_grupos)
    if "pib_pc_ppp" in ancho.index.get_level_values(0):
        ppa = (ancho.loc["pib_pc_ppp"] * ancho.loc["poblacion"].reindex(ancho.loc["pib_pc_ppp"].index)).dropna(how="all")
        ppa.index = pd.MultiIndex.from_product([["pib_ppa_usd"], ppa.index], names=ancho.index.names)
        ancho = pd.concat([ancho.drop(index="pib_ppa_usd", level=0, errors="ignore"), ppa])
    # Metro: el país que no aparece en la lista de metros no tiene metro (0 km), no "sin dato"
    if "metro_km" in ancho.index.get_level_values(0):
        con_metro = set(ancho.loc["metro_km"].index)
        ultimo_metro = ancho.loc["metro_km"].notna().any().pipe(lambda s: s[s].index.max())
        for iso in isos:
            if iso not in con_metro:
                ancho.loc[("metro_km", iso), ultimo_metro] = 0
    series, meta = {}, []
    for vid, tema, nombre, unidad, agg, extra, fm, dec, mejor, nota in PARES_VARS:
        d = {"id": vid, "tema": tema, "nombre": nombre, "unidad": unidad, "agg": agg, "fmt": fm, "dec": dec, "mejor": mejor}
        d.update(extra)
        if nota:
            d["nota"] = nota
        if agg != "razon":
            fuente = fuentes_bm.get(vid) or (dicc.get(vid) or {}).get("fuente") or ""
            fuente = PARES_FUENTE.get(vid, fuente)
            d["fuente"] = fuente
            if vid not in ancho.index.get_level_values(0):
                print(f"  pares: {vid} sin datos, se saltea")
                continue
            g = ancho.loc[vid]
            s = {}
            for iso, fila in g.iterrows():
                vals = [sig(x) if agg == "suma" or vid in ("poblacion",) else redondear(x, dec) for x in fila.tolist()]
                while vals and vals[-1] is None:
                    vals.pop()
                if any(v is not None for v in vals):
                    s[iso] = vals
            series[vid] = s
            d["ymax"] = max(ANIO_DESDE + len(v) - 1 for v in s.values())
        meta.append(d)
    ids = {m["id"] for m in meta}
    meta = [m for m in meta if m["agg"] != "razon" or (all(n in ids for n in m["num"]) and m["den"] in ids)]
    for m in meta:   # año más reciente de una razón = el del numerador menos reciente
        if m["agg"] == "razon":
            m["ymax"] = min([next(x["ymax"] for x in meta if x["id"] == n) for n in m["num"]] + [next(x["ymax"] for x in meta if x["id"] == m["den"])])
            m["fuente"] = "Cociente de sumas, con las fuentes de " + " y ".join(
                next(x["nombre"] for x in meta if x["id"] == n).lower() for n in m["num"] + [m["den"]])
    # Año de referencia: el último en que los países sin PIB pesan menos de 0,5 % del PIB mundial
    # (misma regla que etl/pib_grupos; cada país se mide con su PIB más alto del período)
    pib = ancho.loc["pib_usd"]
    tot = pib.max(axis=1)
    ref = max(int(a) for a in cols if pib[a].notna().any() and (tot[pib[a].notna()].sum() / tot.sum()) >= .995)
    grupos = armar_grupos(isos)
    print(f"  pares: {len(meta)} variables, {len(grupos)} alianzas, año de referencia {ref}")
    return {"a0": ANIO_DESDE, "ref": ref, "temas": [{"id": i, "nombre": n} for i, n in PARES_TEMAS],
            "resumen": PARES_RESUMEN, "vars": meta, "serie": series, "grupos": grupos}


def escribir(nombre, obj):
    texto = json.dumps(obj, ensure_ascii=False, separators=(",", ":"), default=str)
    (SALIDA / nombre).write_text(texto, encoding="utf-8")
    return texto


def main():
    SALIDA.mkdir(exist_ok=True)
    general = json.loads((ETL / "comparador_paises" / "datos_comparador.json").read_text(encoding="utf-8"))
    isos = [p["iso"] for p in general["paises"]]
    base, anios, fuente_pais = leer_base(isos)
    dic = pd.read_csv(ETL / "base_absoluta" / "diccionario_variables.csv")
    dic = dic[dic.nivel == "pais"].drop_duplicates("variable").set_index("variable")
    dicc = {v: {"unidad": "" if pd.isna(r.unidad) else r.unidad, "fuente": "" if pd.isna(r.fuente) else r.fuente}
            for v, r in dic.iterrows()}

    desc_global = construir_desc_global()
    print("Vistas de 30 KPI:")
    textos = {"general": escribir("general.json", general)}
    indice = []
    for vid, nombre, carpeta, matriz, variables, cols in VISTAS:
        if not (ETL / carpeta / matriz).exists():   # vista de un paso que todavía no está en esta copia de etl/
            print(f"  {nombre}: no está {carpeta}/{matriz}, se saltea")
            continue
        v = armar_vista(vid, nombre, carpeta, matriz, variables, cols, base, anios, dicc, desc_global)
        for i in v["indicadores"]:   # qué fuente tomó cada país en las combinadas (para el cartel)
            if i["id"] in fuente_pais:
                i["fuente_pais"] = {iso: f for iso, f in fuente_pais[i["id"]].items() if iso in i["serie"]}
        textos[vid] = escribir(f"vista_{vid}.json", v)
        indice.append({"id": vid, "nombre": nombre, "kpis": len(v["kpis"]), "variables": len(v["indicadores"])})
    textos["ciudades"] = escribir("ciudades.json", armar_ciudades())
    textos["pares"] = escribir("pares.json", armar_pares(isos, dicc))
    prog = ETL / "graficos_progreso" / "datos_progreso.json"
    textos["progreso"] = prog.read_text(encoding="utf-8")
    shutil.copyfile(prog, SALIDA / "progreso.json")
    textos["indice"] = escribir("indice.json", {"generado": date.today().isoformat(), "vistas": indice})

    plantilla = (CARPETA / "plantilla_integral.html").read_text(encoding="utf-8")
    assert MARCA in plantilla, "La plantilla no tiene la marca de datos"
    todo = "{" + ",".join(f'"{k}":{t}' for k, t in textos.items()) + "}"
    html = plantilla.replace(MARCA, todo.replace("</", "<\\/"))
    (CARPETA / "comparador_integral.html").write_text(html, encoding="utf-8")
    for k, t in textos.items():
        print(f"  {k}: {len(t) / 1e6:.2f} MB")
    print(f"comparador_integral.html: {len(html) / 1e6:.1f} MB (todo adentro)")


if __name__ == "__main__":
    main()
