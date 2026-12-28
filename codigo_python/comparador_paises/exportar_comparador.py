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
import math
import re
import sqlite3
import sys
from datetime import date
from pathlib import Path

import pandas as pd

CARPETA = Path(__file__).resolve().parent
ETL = CARPETA.parent   # en la rutina mensual es la copia temporal de etl/
sys.path.insert(0, str(ETL))
from codigos_propios import a_propio  # el mapa y las banderas vienen con el ISO (FLK); la base, con MALV
BASE = ETL / "base_absoluta" / "base_absoluta.sqlite"
ANIO_DESDE = 1990
MARCA = "/*DATOS_COMPARADOR*/null"

TEMAS = [
    ("poblacion", "Población"),
    ("economia", "Economía e ingresos"),
    ("deuda", "Deuda y préstamos internacionales"),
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
    ("remesas_recibidas_pct_pib", None, "Remesas recibidas", "% del PIB", "economia", None, 1, "num"),

    ("deuda_externa_pct_pib", None, "Deuda externa total", "% del PIB", "deuda", "bajo", 1, "num"),
    ("deuda_externa_usd", None, "Deuda externa total", "US$ corrientes", "deuda", None, 0, "usd"),
    ("deuda_gobierno_central_pct_pib", None, "Deuda del gobierno central", "% del PIB", "deuda", "bajo", 1, "num"),
    ("prestamos_comprometidos_usd", None, "Préstamos nuevos acordados en el año (deuda pública)", "US$ corrientes", "deuda", None, 0, "usd"),
    ("prestamos_comprometidos_pct_pib", None, "Préstamos nuevos acordados en el año", "% del PIB", "deuda", None, 2, "num"),
    ("prestamos_comprometidos_multilaterales_usd", None, "…de organismos multilaterales (BM, BID, CAF...)", "US$ corrientes", "deuda", None, 0, "usd"),
    ("prestamos_comprometidos_bilaterales_usd", None, "…de otros gobiernos", "US$ corrientes", "deuda", None, 0, "usd"),
    ("prestamos_comprometidos_privados_usd", None, "…de acreedores privados (bonos, bancos)", "US$ corrientes", "deuda", None, 0, "usd"),
    ("credito_fmi_usd", None, "Deuda con el FMI (saldo)", "US$ corrientes", "deuda", None, 0, "usd"),
    ("credito_fmi_pct_pib", None, "Deuda con el FMI (saldo)", "% del PIB", "deuda", "bajo", 2, "num"),
    ("servicio_deuda_pct_exportaciones", None, "Pagos de la deuda externa", "% de las exportaciones", "deuda", "bajo", 1, "num"),
    ("intereses_pct_ingresos_fiscales", None, "Intereses de la deuda", "% de los ingresos del gobierno", "deuda", "bajo", 1, "num"),
    ("reservas_internacionales_meses_importacion", None, "Reservas internacionales", "meses de importación", "deuda", "alto", 1, "num"),
    ("spread_embi_pb", None, "Riesgo país (EMBI, promedio anual)", "puntos básicos", "deuda", "bajo", 0, "num"),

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
    "deuda_externa_usd": "Banco Mundial y FMI (QEDS, 4.º trimestre)", "deuda_externa_pct_pib": "Banco Mundial (QEDS o IDS) / PIB",
    "prestamos_comprometidos_usd": "Banco Mundial, International Debt Statistics",
    "prestamos_comprometidos_pct_pib": "Banco Mundial, International Debt Statistics",
    "prestamos_comprometidos_multilaterales_usd": "Banco Mundial, International Debt Statistics",
    "prestamos_comprometidos_bilaterales_usd": "Banco Mundial, International Debt Statistics",
    "prestamos_comprometidos_privados_usd": "Banco Mundial, International Debt Statistics",
    "credito_fmi_usd": "Banco Mundial, International Debt Statistics (uso del crédito del FMI y DEG)",
    "credito_fmi_pct_pib": "Banco Mundial, International Debt Statistics (uso del crédito del FMI y DEG)",
    "servicio_deuda_pct_exportaciones": "Banco Mundial, International Debt Statistics",
    "spread_embi_pb": "J.P. Morgan EMBIG vía Banco Central de Reserva del Perú",
    "deuda_gobierno_central_pct_pib": "Banco Mundial (FMI, estadísticas de finanzas públicas)",
    "intereses_pct_ingresos_fiscales": "Banco Mundial (FMI, estadísticas de finanzas públicas)",
    "reservas_internacionales_meses_importacion": "Banco Mundial (FMI, balanza de pagos)",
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


# ---------------------------------------------------------------------------
# Mapa en proyección Equal Earth (Šavrič, Patterson y Jenny, 2018), ya proyectado a trazos SVG
# Límites: Natural Earth 1:110 millones (dominio público), en mundo_110m.geojson.
# ---------------------------------------------------------------------------
A1, A2, A3, A4 = 1.340264, -0.081106, 0.000893, 0.003796
M_EE = math.sqrt(3) / 2
ANCHO_MAPA = 1000
ESCALA = ANCHO_MAPA / 2 / (math.pi / (M_EE * A1))   # ±180° ocupa todo el ancho


def equal_earth(lon, lat):
    lam, phi = math.radians(lon), math.radians(lat)
    t = math.asin(M_EE * math.sin(phi))
    t2 = t * t
    t6 = t2 * t2 * t2
    x = lam * math.cos(t) / (M_EE * (A1 + 3 * A2 * t2 + t6 * (7 * A3 + 9 * A4 * t2)))
    y = t * (A1 + A2 * t2 + t6 * (A3 + A4 * t2))
    return ANCHO_MAPA / 2 + x * ESCALA, -y * ESCALA


def anillo(coords):
    """Proyecta un anillo; si cruza el antimeridiano, desenrolla las longitudes y las recorta a ±180."""
    pts, prev = [], None
    for lon, lat in coords:
        if prev is not None:
            while lon - prev > 180:
                lon -= 360
            while lon - prev < -180:
                lon += 360
        prev = lon
        pts.append(equal_earth(max(-180, min(180, lon)), lat))
    return pts


def area_centro(pts):
    a = cx = cy = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        c = x0 * y1 - x1 * y0
        a += c
        cx += (x0 + x1) * c
        cy += (y0 + y1) * c
    if abs(a) < 1e-9:
        return 0, pts[0]
    return abs(a) / 2, (cx / (3 * a), cy / (3 * a))


def armar_mapa(isos, fijo):
    geo = json.loads((CARPETA / "mundo_110m.geojson").read_text(encoding="utf-8"))
    formas, minx, miny, maxx, maxy = {}, 1e9, 1e9, -1e9, -1e9
    for f in geo["features"]:
        iso = a_propio(f["properties"]["iso3"])
        polis = f["geometry"]["coordinates"]
        if f["geometry"]["type"] == "Polygon":
            polis = [polis]
        d, mayor = [], (0, None)
        for poli in polis:
            for k, ring in enumerate(poli):
                pts = anillo(ring)
                d.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + "Z")
                if k == 0:
                    a, c = area_centro(pts)
                    mayor = max(mayor, (a, c), key=lambda t: t[0])
                for x, y in pts:
                    minx, miny, maxx, maxy = min(minx, x), min(miny, y), max(maxx, x), max(maxy, y)
        formas[iso] = {"d": "".join(d), "c": [round(mayor[1][0], 1), round(mayor[1][1], 1)],
                       "n": f["properties"].get("nombre", iso)}
    # países chicos que el mapa no dibuja a esta escala: un punto en la capital
    puntos = {}
    for iso in isos:
        if iso in formas:
            continue
        lat, lon = fijo.get((iso, "latitud_capital")), fijo.get((iso, "longitud_capital"))
        try:
            x, y = equal_earth(float(lon), float(lat))
            puntos[iso] = [round(x, 1), round(y, 1)]
        except (TypeError, ValueError):
            pass
    # borde de la Tierra (meridianos ±180)
    borde = [equal_earth(-180, la) for la in range(-90, 91, 2)] + [equal_earth(180, la) for la in range(90, -91, -2)]
    return {
        "caja": [round(minx - 8, 1), round(miny - 8, 1), round(maxx - minx + 16, 1), round(maxy - miny + 16, 1)],
        "borde": "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in borde) + "Z",
        "formas": formas, "puntos": puntos,
    }


def colores_bandera(b64):
    """Colores principales de una bandera (PNG chico), de mayor a menor superficie, sin bordes mezclados."""
    import base64
    import io as _io
    from collections import Counter
    from PIL import Image
    img = Image.open(_io.BytesIO(base64.b64decode(b64))).convert("RGB")
    cuenta = Counter({rgb: n for n, rgb in img.getcolors(maxcolors=48 * 36)})
    total = sum(cuenta.values())
    elegidos = []
    for rgb, n in cuenta.most_common():
        if n / total < 0.04:
            break
        if all(sum((a - b) ** 2 for a, b in zip(rgb, e)) > 40 ** 2 for e, _ in elegidos):
            elegidos.append((rgb, n))
    return ["#%02x%02x%02x" % rgb for rgb, _ in elegidos[:4]]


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
    banderas = {a_propio(k): v for k, v in banderas.items()}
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
            pais["c"] = colores_bandera(banderas[iso])   # colores de la bandera, para las líneas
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
        "mapa": armar_mapa(isos, fijo),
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
