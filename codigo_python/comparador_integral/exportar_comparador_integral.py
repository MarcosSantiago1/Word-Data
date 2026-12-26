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

No descarga nada. Lee:
    comparador_paises/datos_comparador.json     (lo escribe exportar_comparador.py, que corre antes)
    base_absoluta/base_absoluta.sqlite           series de las variables de cada KPI
    <vista>/matriz_maestra_30_kpi*.csv           KPI, dimensión, qué mide, lectura favorable
    <vista>/variables_kpi*.csv                   variables de cada KPI, unidad, sentido, descripción
    riesgo_ciudades_mundo/datos, enfoques_urbanos/datos, clusters_ciudades/datos, metro_ciudades/datos,
    ../consultas/scorecard_undrr (alta confianza y resumen de las 16 hechas a mano)
    graficos_progreso/datos_progreso.json        (lo escribe preparar_datos_progreso.py, que corre antes)

Escribe en esta carpeta:
    datos/general.json, datos/vista_<id>.json, datos/ciudades.json, datos/progreso.json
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
