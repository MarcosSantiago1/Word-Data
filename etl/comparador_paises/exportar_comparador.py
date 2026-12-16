"""
Comparador de países: exporta los datos para la página HTML interactiva.

Lee solo la base absoluta (etl/base_absoluta/base_absoluta.sqlite, nivel='pais')
y escribe en esta carpeta:

    datos_comparador.json    indicadores clave con su serie anual (1990 en adelante),
                             mediana mundial por año, perfil de cada país y el último
                             dato de todas las demás variables con año.
    comparador_paises.html   plantilla_comparador.html con el JSON pegado adentro:
                             se abre con doble clic, sin servidor ni internet
                             (salvo la tipografía).

Uso (desde la raíz del proyecto o desde etl/):
    python etl/comparador_paises/exportar_comparador.py

Para sumar un indicador clave: una línea más en INDICADORES.
No descarga nada; conviene correrlo después de base_absoluta (lo hace actualizar_mensual).
"""
import json
import re
import sqlite3
from datetime import date
from pathlib import Path

import pandas as pd

CARPETA = Path(__file__).resolve().parent
ETL = CARPETA.parent   # en la rutina mensual es la copia temporal de etl/
BASE = ETL / "base_absoluta" / "base_absoluta.sqlite"
ANIO_DESDE = 1990
MARCA = "/*DATOS_COMPARADOR*/null"

TEMAS = [
    ("poblacion", "Población"),
    ("economia", "Economía e ingresos"),
    ("salud", "Salud"),
    ("bienestar", "Bienestar y salud mental"),
    ("educacion", "Educación y tecnología"),
    ("gobernanza", "Instituciones y seguridad"),
    ("ambiente", "Ambiente y energía"),
]

# (variable, apertura, nombre, unidad, tema, mejor, decimales, formato)
#   mejor: "alto" = más es mejor, "bajo" = menos es mejor, None = sin juicio (no hay puesto "mejor")
#   formato: "num" número, "grande" abrevia miles de millones, "usd" con US$ adelante
INDICADORES = [
    ("poblacion", None, "Población", "personas", "poblacion", None, 0, "grande"),
    ("crecimiento_poblacion_pct", None, "Crecimiento de la población", "% anual", "poblacion", None, 2, "num"),
    ("fecundidad_hijos_por_mujer", None, "Fecundidad", "hijos por mujer", "poblacion", None, 2, "num"),
    ("esperanza_vida", None, "Esperanza de vida", "años", "poblacion", "alto", 1, "num"),
    ("esperanza_vida_mujeres_anios", None, "Esperanza de vida, mujeres", "años", "poblacion", "alto", 1, "num"),
    ("esperanza_vida_hombres_anios", None, "Esperanza de vida, hombres", "años", "poblacion", "alto", 1, "num"),
    ("stock_migrantes_pct_poblacion", None, "Migrantes residentes", "% de la población", "poblacion", None, 1, "num"),
    ("tasa_migracion_neta_x1000", None, "Saldo migratorio", "por 1.000 hab.", "poblacion", None, 1, "num"),

    ("pib_usd", None, "PIB", "US$ corrientes", "economia", None, 0, "usd"),
    ("pib_pc_ppp", None, "PIB per cápita PPA", "US$ internacionales", "economia", "alto", 0, "usd"),
    ("crecimiento_pib_pct", None, "Crecimiento del PIB", "% anual", "economia", "alto", 1, "num"),
    ("ingreso_nacional_pc_atlas_usd", None, "Ingreso nacional per cápita (Atlas)", "US$", "economia", "alto", 0, "usd"),
    ("salario_promedio_mensual_ppa", None, "Salario promedio mensual", "US$ PPA", "economia", "alto", 0, "usd"),
    ("gini", None, "Desigualdad (Gini)", "índice 0-100", "economia", "bajo", 1, "num"),
    ("pct_no_puede_pagar_dieta_saludable", None, "No puede pagar una dieta saludable", "% de la población", "economia", "bajo", 1, "num"),
    ("deuda_externa_pct_pib", None, "Deuda externa", "% del PIB", "economia", "bajo", 1, "num"),
    ("reservas_internacionales_meses_importacion", None, "Reservas internacionales", "meses de importación", "economia", "alto", 1, "num"),
    ("remesas_recibidas_pct_pib", None, "Remesas recibidas", "% del PIB", "economia", None, 1, "num"),

    ("gasto_salud_pct_pib", None, "Gasto del gobierno en salud", "% del PIB", "salud", None, 1, "num"),
    ("medicos_x1000", None, "Médicos", "por 1.000 hab.", "salud", "alto", 2, "num"),
    ("camas_hospital_x1000", None, "Camas de hospital", "por 1.000 hab.", "salud", "alto", 1, "num"),
    ("mortalidad_infantil", None, "Mortalidad infantil", "por 1.000 nacidos vivos", "salud", "bajo", 1, "num"),
    ("mortalidad_menores_5_por_1000_nacidos", None, "Mortalidad de menores de 5 años", "por 1.000 nacidos vivos", "salud", "bajo", 1, "num"),
    ("obesidad_adultos_pct", None, "Obesidad en adultos", "%", "salud", "bajo", 1, "num"),
    ("diabetes_prevalencia_pct", None, "Diabetes", "% de adultos", "salud", "bajo", 1, "num"),
    ("mortalidad_ent_30_70_pct", None, "Muerte prematura por enfermedades crónicas (30-70 años)", "%", "salud", "bajo", 1, "num"),

    ("felicidad", None, "Felicidad (World Happiness Report)", "0 a 10", "bienestar", "alto", 2, "num"),
    ("felicidad_ranking", None, "Puesto en el ranking de felicidad", "puesto (1 = más feliz)", "bienestar", "bajo", 0, "num"),
    ("suicidio_estandarizado_x100k", "total", "Suicidio, tasa estandarizada por edad", "por 100.000 hab.", "bienestar", "bajo", 1, "num"),
    ("suicidio_estandarizado_x100k", "hombres", "Suicidio, hombres", "por 100.000 hab.", "bienestar", "bajo", 1, "num"),
    ("suicidio_estandarizado_x100k", "mujeres", "Suicidio, mujeres", "por 100.000 hab.", "bienestar", "bajo", 1, "num"),
    ("confianza_interpersonal_wvs_pct", None, "Confía en la mayoría de la gente", "%", "bienestar", "alto", 1, "num"),

    ("gasto_educacion_pct_pib", None, "Gasto público en educación", "% del PIB", "educacion", None, 1, "num"),
    ("escolaridad_promedio_25mas_anios", None, "Años de escolaridad (25 años y más)", "años", "educacion", "alto", 1, "num"),
    ("escolaridad_esperada_anios", None, "Escolaridad esperada", "años", "educacion", "alto", 1, "num"),
    ("alfabetizacion_adultos_pct", None, "Alfabetización de adultos", "%", "educacion", "alto", 1, "num"),
    ("usuarios_internet_pct", None, "Usuarios de internet", "% de la población", "educacion", "alto", 1, "num"),
    ("gasto_en_i_d_pct_pib", None, "Gasto en investigación y desarrollo", "% del PIB", "educacion", "alto", 2, "num"),

    ("indice_democracia_electoral_0_1", None, "Democracia electoral (V-Dem)", "0 a 1", "gobernanza", "alto", 2, "num"),
    ("indice_democracia_liberal_0_1", None, "Democracia liberal (V-Dem)", "0 a 1", "gobernanza", "alto", 2, "num"),
    ("indice_control_corrupcion_0_100", None, "Control de la corrupción (Banco Mundial)", "percentil 0 a 100", "gobernanza", "alto", 0, "num"),
    ("indice_estado_derecho_0_100", None, "Estado de derecho (Banco Mundial)", "percentil 0 a 100", "gobernanza", "alto", 0, "num"),
    ("estabilidad_politica_ausencia_violencia", None, "Estabilidad política (Banco Mundial)", "-2,5 a 2,5", "gobernanza", "alto", 2, "num"),
    ("efectividad_gobierno", None, "Efectividad del gobierno (Banco Mundial)", "-2,5 a 2,5", "gobernanza", "alto", 2, "num"),
    ("muertes_conflictos_armados_x100k", None, "Muertes en conflictos armados", "por 100.000 hab.", "gobernanza", "bajo", 2, "num"),

    ("emisiones_co2_per_capita_tco2e", None, "Emisiones de CO2 por habitante", "t de CO2 eq.", "ambiente", "bajo", 1, "num"),
    ("electricidad_renovable_pct", None, "Electricidad de fuentes renovables", "% de la generación", "ambiente", "alto", 1, "num"),
    ("energia_renovable_pct_consumo_final", None, "Energía renovable", "% del consumo final", "ambiente", "alto", 1, "num"),
]

# Fuente precisa para las variables del panel base, que en la base absoluta comparten una fuente genérica
FUENTE = {
    "poblacion": "Banco Mundial (ONU WPP)", "esperanza_vida": "Banco Mundial (ONU WPP)",
    "pib_pc_ppp": "Banco Mundial (PPA 2021)", "gini": "Banco Mundial (Poverty and Inequality Platform)",
    "pct_no_puede_pagar_dieta_saludable": "Banco Mundial (Food Prices for Nutrition)",
    "salario_promedio_mensual_ppa": "OIT (ILOSTAT)", "gasto_salud_pct_pib": "Banco Mundial (OMS, Global Health Expenditure)",
    "medicos_x1000": "Banco Mundial (OMS)", "camas_hospital_x1000": "Banco Mundial (OMS)",
    "mortalidad_infantil": "Banco Mundial (UN IGME)", "felicidad": "World Happiness Report (Gallup)",
    "felicidad_ranking": "World Happiness Report (Gallup)", "gasto_educacion_pct_pib": "Banco Mundial (UNESCO-UIS)",
    "suicidio_estandarizado_x100k": "OMS, Global Health Observatory (MH_12)",
}

# Nombre en español de los temas de la base absoluta (sección "todas las demás variables")
TEMAS_BASE = {
    "capital_social": "Capital social", "conflictos": "Conflictos armados", "consolas_comercio": "Comercio de consolas",
    "consumo_bienes": "Consumo de bienes", "demografia": "Demografía", "demografia_bienestar": "Demografía y bienestar",
    "deporte_olimpico": "Deporte olímpico", "digital_ocio": "Vida digital y ocio", "diversidad_cultural": "Diversidad cultural",
    "educacion": "Educación", "emisiones": "Emisiones y energía", "empleo_sectorial": "Empleo por sector",
    "farmacia": "Farmacia", "financiero_deuda": "Finanzas y deuda", "gasto_cultura": "Gasto en cultura",
    "indicadores_sociales": "Indicadores sociales", "ingreso_crecimiento": "Ingreso y crecimiento",
    "institucional_gobernanza": "Instituciones y gobernanza", "metro": "Metro y subte", "migracion": "Migración",
    "multimillonarios": "Multimillonarios", "panel_base": "Panel base", "poblacion_indigena": "Población indígena",
    "relaciones": "Relaciones internacionales", "salud_cronica": "Salud crónica", "sindicatos": "Sindicatos",
    "suicidio": "Suicidio", "tecnologia": "Tecnología",
}

# Datos fijos (sin año) que se muestran como perfil. (variable, etiqueta)
PERFIL = [
    ("capital", "Capital"),
    ("subregion", "Región"),
    ("nivel_ingreso", "Nivel de ingreso (Banco Mundial)"),
    ("tipo_gobierno", "Forma de gobierno (CIA Factbook, en inglés)"),
    ("superficie_total_km2", "Superficie (km²)"),
    ("anio_independencia", "Año de independencia"),
    ("n_paises_limitrofes", "Países limítrofes"),
    ("es_voto_obligatorio", "Voto obligatorio"),
]


def redondear(x, dec):
    if x is None or pd.isna(x):
        return None
    d = max(dec + 1, 2) if abs(x) < 100 else dec
    r = round(float(x), d)
    return int(r) if r == int(r) and abs(r) > 1e3 else r


def main():
    con = sqlite3.connect(BASE)
    todo = pd.read_sql("select * from base_absoluta where nivel='pais'", con)
    con.close()
    anios = [c for c in todo.columns if c.isdigit()]
    todo[anios] = todo[anios].apply(pd.to_numeric, errors="coerce")
    todo["apertura"] = todo["apertura"].fillna("")
    hoy = date.today().year
    anios = [a for a in anios if ANIO_DESDE <= int(a) <= hoy]

    con_anio = todo[todo[anios].notna().any(axis=1)]

    # Países: los que tienen al menos 5 indicadores clave con dato
    claves = {(v, ap or "") for v, ap, *_ in INDICADORES}
    k = con_anio[[(v, a) in claves for v, a in zip(con_anio.variable, con_anio.apertura)]]
    cuenta = k.groupby("pais_iso3").variable.count()
    isos = sorted(cuenta[cuenta >= 5].index)

    fijos = todo[todo.sin_anio.notna() & todo.pais_iso3.isin(isos)]
    fijos = fijos[fijos.apertura.isin(["", "total"])]
    fijo = fijos.drop_duplicates(["pais_iso3", "variable"]).set_index(["pais_iso3", "variable"])["sin_anio"]
    nombres = todo.dropna(subset=["pais"]).drop_duplicates("pais_iso3").set_index("pais_iso3")["pais"]

    # banderas.json: PNG chicos de flag-icons (MIT), hechos una sola vez con generar_banderas.js
    ruta_b = CARPETA / "banderas.json"
    banderas = json.loads(ruta_b.read_text(encoding="utf-8")) if ruta_b.exists() else {}
    paises = []
    for iso in isos:
        perfil = {}
        for var, _ in PERFIL:
            v = fijo.get((iso, var))
            if v is not None and not pd.isna(v):
                perfil[var] = v
        pais = {"iso": iso, "nombre": nombres.get(iso, iso), "perfil": perfil}
        if re.fullmatch(r"[A-Za-z0-9+/=]+", banderas.get(iso, "")):
            pais["b"] = banderas[iso]   # PNG 48x36 en base64
        paises.append(pais)
    paises.sort(key=lambda p: p["nombre"])

    ultimo_anio = 0
    indicadores = []
    for var, ap, nombre, unidad, tema, mejor, dec, fmt in INDICADORES:
        f = con_anio[(con_anio.variable == var) & (con_anio.apertura == (ap or "")) & con_anio.pais_iso3.isin(isos)]
        if f.empty:
            print(f"AVISO: {var} {ap or ''} no está en la base absoluta; se omite")
            continue
        f = f.drop_duplicates("pais_iso3").set_index("pais_iso3")[anios]
        con_dato = [a for a in anios if f[a].notna().any()]
        a0, a1 = int(con_dato[0]), int(con_dato[-1])
        cols = [str(a) for a in range(a0, a1 + 1)]
        ultimo_anio = max(ultimo_anio, a1)
        serie = {}
        for iso, fila in f[cols].iterrows():
            vals = [redondear(x, dec) for x in fila.tolist()]
            while vals and vals[-1] is None:
                vals.pop()
            if any(v is not None for v in vals):
                serie[iso] = vals
        # mediana solo en años con cobertura parecida a la habitual (evita saltos por pocos países)
        n = f[cols].notna().sum()
        minimo = max(20, 0.6 * n[n > 0].median())
        mediana = [redondear(f[c].median(), dec) if n[c] >= minimo else None for c in cols]
        fuente = pd.Series([FUENTE[var]]) if var in FUENTE else todo[(todo.variable == var)].fuente.dropna()
        indicadores.append({
            "id": var + (f"__{ap}" if ap else ""), "nombre": nombre, "unidad": unidad, "tema": tema,
            "mejor": mejor, "dec": dec, "fmt": fmt, "fuente": fuente.iloc[0] if len(fuente) else "",
            "a0": a0, "serie": serie, "mediana": mediana,
        })

    # Todas las demás variables con año: último dato de cada país
    usadas = {(v, ap or "") for v, ap, *_ in INDICADORES}
    otras = con_anio[con_anio.pais_iso3.isin(isos)]
    # sin aperturas (etnias, idiomas, socios, edades): son cientos y no tienen serie comparable
    otras = otras[(otras.apertura == "") & ~otras.variable.isin({v for v, _ in usadas})]
    todas = []  # una entrada por variable (si figura en dos temas, queda el primero)
    for var, g in otras.groupby("variable", sort=True):
        tema = g.tema.iloc[0]
        g = g.drop_duplicates("pais_iso3").set_index("pais_iso3")[anios]
        ult = {}
        for iso, fila in g.iterrows():
            s = fila.dropna()
            if len(s):
                ult[iso] = [int(s.index[-1]), redondear(s.iloc[-1], 2)]
        if not ult:
            continue
        meta = otras[(otras.variable == var)].iloc[0]
        todas.append({"tema": TEMAS_BASE.get(tema, tema.replace("_", " ").capitalize()), "var": var, "unidad": meta.unidad or "",
                      "fuente": meta.fuente or "", "d": ult})

    todas.sort(key=lambda t: (t["tema"], t["var"]))

    salida = {
        "generado": date.today().isoformat(),
        "ultimo_anio": ultimo_anio,
        "temas": [{"id": i, "nombre": n} for i, n in TEMAS],
        "perfil": [{"var": v, "nombre": n} for v, n in PERFIL],
        "paises": paises,
        "indicadores": indicadores,
        "todas": todas,
    }
    texto = json.dumps(salida, ensure_ascii=False, separators=(",", ":"), default=str)
    (CARPETA / "datos_comparador.json").write_text(texto, encoding="utf-8")

    plantilla = (CARPETA / "plantilla_comparador.html").read_text(encoding="utf-8")
    assert MARCA in plantilla, "La plantilla no tiene la marca de datos"
    html = plantilla.replace(MARCA, texto.replace("</", "<\\/"))
    (CARPETA / "comparador_paises.html").write_text(html, encoding="utf-8")

    print(f"{len(paises)} países, {len(indicadores)} indicadores clave, {len(todas)} variables más")
    print(f"datos_comparador.json: {len(texto) / 1e6:.2f} MB; último año con dato: {ultimo_anio}")


if __name__ == "__main__":
    main()
