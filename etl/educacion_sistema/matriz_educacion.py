"""
MATRIZ DE LOS 30 KPI DE CALIDAD, EQUIDAD Y CAPACIDAD DEL SISTEMA EDUCATIVO (fuente única de verdad).

Pedido de diciembre de 2026 (rol: experto en educación comparada y evaluación de sistemas escolares): 30 KPI en
6 ejes, presentados en una tabla con las columnas exactas
    # | KPI | Qué mide realmente (indicador operativo) | Fórmula / Unidad | Fuente oficial de referencia |
    Señal de alerta roja
Reglas del pedido: sin análisis macroeconómico (nada de PIB, inflación ni presupuestos agregados); diferenciar
siempre asistencia formal de aprendizaje real; priorizar fuentes verificables (UNESCO/UIS, OCDE, IEA, UNICEF,
Banco Mundial, ministerios).

De acá salen:
  - KPIS: la fila de cada KPI con las 6 columnas pedidas, más el plano (asistencia / aprendizaje / insumo /
    institucional), la base de la señal de alerta (referencia publicada o criterio experto) y el vacío de datos.
  - VARIABLES_DESCARGA: lo que baja extraer_educacion_sistema.py del UIS (api.uis.unesco.org), del Banco
    Mundial (WDI y EdStats) y de la OCDE (Education at a Glance, sdmx.oecd.org).
  - EXISTENTES / OTROS_HILOS: variables que el proyecto ya tenía (no se duplican).
  - DERIVADAS: las que calcula la vista v_pais_educacion_sistema del master.
  - escribir_matriz(): MATRIZ_30_KPI_EDUCACION.md (la tabla pedida + variables), matriz_maestra_30_kpi.csv,
    variables_kpi.csv y matriz_maestra_30_kpi.xlsx (con la cobertura real de cada variable).

Convenciones de cada variable:
  plano    aprendizaje  = lo que los estudiantes saben y pueden hacer (pruebas estandarizadas, competencias);
           asistencia   = estar inscripto, asistir, avanzar o terminar (no prueba que se aprendió);
           insumo       = condiciones para enseñar (docentes, tiempo, infraestructura, tecnología);
           institucional = reglas, sistemas de información y evaluación, continuidad de políticas.
  sentido  +1 = más es mejor; -1 = más es peor; 0 = depende del rango (índices de paridad: 1 = paridad).
  base     de la señal de alerta: "referencia" = umbral o promedio publicado por un organismo (se cita);
           "criterio" = criterio técnico de esta matriz, sin umbral internacional oficial (se dice así).
"""

from pathlib import Path

import pandas as pd

EJES = {
    1: "Aprendizajes reales",
    2: "Trayectorias y acceso",
    3: "Equidad e inclusión",
    4: "Docencia y tiempo escolar",
    5: "Infraestructura y tecnología",
    6: "Pertinencia, clima y gobernanza",
}
EJE_KPI = {k: (k - 1) // 5 + 1 for k in range(1, 31)}

# Tablas de salida (archivo en datos/ -> tabla del master hecho_pais_edu_<clave>)
ARCHIVO_TABLA = {
    "aprendizajes": "pais_edu_aprendizajes_anual.csv",
    "trayectorias": "pais_edu_trayectorias_anual.csv",
    "equidad": "pais_edu_equidad_anual.csv",
    "docencia": "pais_edu_docencia_anual.csv",
    "infraestructura": "pais_edu_infraestructura_anual.csv",
    "pertinencia": "pais_edu_pertinencia_gobernanza_anual.csv",
}
TABLA_EJE = {1: "aprendizajes", 2: "trayectorias", 3: "equidad", 4: "docencia", 5: "infraestructura",
             6: "pertinencia"}


def _v(kpi, columna, fuente, codigo, unidad, sentido, plano, descripcion, tabla=None, **extra):
    kpis = kpi if isinstance(kpi, list) else [kpi]
    return {"kpi": kpis, "columna": columna, "fuente": fuente, "codigo": codigo,
            "tabla": tabla or TABLA_EJE[EJE_KPI[kpis[0]]], "unidad": unidad, "sentido": sentido, "plano": plano,
            "descripcion": descripcion, **extra}


def _uis(kpi, columna, codigo, unidad, sentido, plano, descripcion, **extra):
    """UIS (Instituto de Estadística de la UNESCO), API pública de datos: fuente oficial de los ODS 4."""
    return _v(kpi, columna, "UIS", codigo, unidad, sentido, plano, descripcion, **extra)


def _bm(kpi, columna, codigo, unidad, sentido, plano, descripcion, fuente_bm=None, **extra):
    """Banco Mundial: WDI (fuente 2, por defecto) o EdStats (fuente 12, series de evaluaciones internacionales
    armonizadas que el UIS no publica como puntaje medio)."""
    return _v(kpi, columna, "BM", codigo, unidad, sentido, plano, descripcion, fuente_bm=fuente_bm, **extra)


def _ocde(kpi, columna, flujo, filtro, unidad, sentido, plano, descripcion, **extra):
    """OCDE, Education at a Glance (sdmx.oecd.org): solo países OCDE y asociados."""
    return _v(kpi, columna, "OCDE", flujo, unidad, sentido, plano, descripcion, filtro=filtro, **extra)


PCT = "% "
EST = "% de estudiantes"

# ---------------------------------------------------------------------------
# Variables que se bajan
# ---------------------------------------------------------------------------
VARIABLES_DESCARGA = [
    # ===== Eje 1. Aprendizajes reales
    # KPI 1: dominio en lectura, matemática y ciencias (ODS 4.1.1, armonizado por el UIS)
    _uis(1, "nivel_minimo_lectura_3er_grado_pct", "READ.G3", EST, +1, "aprendizaje",
         "Alumnos de 3.er grado que alcanzan al menos el nivel mínimo de competencia en lectura (ODS 4.1.1a)"),
    _uis(1, "nivel_minimo_matematica_3er_grado_pct", "MATH.G3", EST, +1, "aprendizaje",
         "Alumnos de 3.er grado que alcanzan al menos el nivel mínimo en matemática (ODS 4.1.1a)"),
    _uis(1, "nivel_minimo_lectura_fin_primaria_pct", "READ.PRIMARY", EST, +1, "aprendizaje",
         "Alumnos al final de la primaria con al menos el nivel mínimo en lectura (ODS 4.1.1b; PIRLS, ERCE, PASEC...)"),
    _uis(1, "nivel_minimo_matematica_fin_primaria_pct", "MATH.PRIMARY", EST, +1, "aprendizaje",
         "Alumnos al final de la primaria con al menos el nivel mínimo en matemática (ODS 4.1.1b)"),
    _uis(1, "nivel_minimo_lectura_fin_secundaria_baja_pct", "READ.LOWERSEC", EST, +1, "aprendizaje",
         "Alumnos al final de la secundaria básica con al menos el nivel mínimo en lectura (ODS 4.1.1c; PISA nivel 2)"),
    _uis(1, "nivel_minimo_matematica_fin_secundaria_baja_pct", "MATH.LOWERSEC", EST, +1, "aprendizaje",
         "Alumnos al final de la secundaria básica con al menos el nivel mínimo en matemática (ODS 4.1.1c; PISA nivel 2)"),
    _bm(1, "pisa_ciencias_bajo_nivel2_pct", "LO.PISA.SCI.0", EST, -1, "aprendizaje",
        "PISA, estudiantes de 15 años bajo el nivel 1 en ciencias (EdStats; la serie del Banco Mundial llega a 2018)",
        fuente_bm=12),
    _bm(1, "timss_matematica_4to_grado_puntos", "LO.TIMSS.MAT4", "puntos (escala 500)", +1, "aprendizaje",
        "TIMSS (IEA), puntaje medio en matemática de 4.º grado (EdStats, hasta 2019)", fuente_bm=12),
    _bm(1, "timss_matematica_8vo_grado_puntos", "LO.TIMSS.MAT8", "puntos (escala 500)", +1, "aprendizaje",
        "TIMSS (IEA), puntaje medio en matemática de 8.º grado (EdStats, hasta 2019)", fuente_bm=12),
    _bm(1, "timss_ciencias_8vo_grado_puntos", "LO.TIMSS.SCI8", "puntos (escala 500)", +1, "aprendizaje",
        "TIMSS (IEA), puntaje medio en ciencias de 8.º grado (EdStats, hasta 2019)", fuente_bm=12),
    _bm(1, "pirls_lectura_4to_grado_puntos", "LO.PIRLS.REA", "puntos (escala 500)", +1, "aprendizaje",
        "PIRLS (IEA), puntaje medio en lectura de 4.º grado (EdStats, hasta 2016)", fuente_bm=12),
    _bm(1, "llece_matematica_6to_grado_puntos", "LO.LLECE.MAT6", "puntos (escala 700)", +1, "aprendizaje",
        "LLECE (UNESCO-OREALC; TERCE/ERCE), puntaje medio en matemática de 6.º grado (EdStats)", fuente_bm=12),
    _bm(1, "llece_lectura_6to_grado_puntos", "LO.LLECE.REA6", "puntos (escala 700)", +1, "aprendizaje",
        "LLECE (UNESCO-OREALC; TERCE/ERCE), puntaje medio en lectura de 6.º grado (EdStats)", fuente_bm=12),
    # KPI 2: analfabetismo funcional / pobreza de aprendizaje
    _bm(2, "pobreza_aprendizaje_pct", "SE.LPV.PRIM", "% de niños en edad de fin de primaria", -1, "aprendizaje",
        "Pobreza de aprendizaje (Banco Mundial-UIS): niños de 10 años que no leen y comprenden un texto simple, "
        "contando a los que están fuera de la escuela", fuente_bm=12),
    _bm(2, "alumnos_bajo_minimo_lectura_fin_primaria_pct", "SE.LPV.PRIM.BMP", EST, -1, "aprendizaje",
        "Alumnos escolarizados bajo el nivel mínimo de lectura al final de la primaria (componente escolar de la "
        "pobreza de aprendizaje)", fuente_bm=12),
    # KPI 3: competencias digitales y pensamiento crítico (ODS 4.4.1; UIT/UIS)
    _uis(3, "competencia_digital_informacion_basica_pct", "ICTSKILLINFOBAS", "% de jóvenes y adultos", +1,
         "aprendizaje", "Jóvenes y adultos con competencias básicas de información y alfabetización de datos (ODS 4.4.1, "
         "marco DigComp; autodeclarado en encuesta de hogares)"),
    _uis(3, "competencia_digital_resolucion_problemas_basica_pct", "ICTSKILLPROBBAS", "% de jóvenes y adultos", +1,
         "aprendizaje", "Jóvenes y adultos con competencias digitales básicas de resolución de problemas (ODS 4.4.1)"),
    _uis(3, "competencia_digital_creacion_contenido_basica_pct", "ICTSKILLCONTBAS", "% de jóvenes y adultos", +1,
         "aprendizaje", "Jóvenes y adultos con competencias básicas de creación de contenido digital (ODS 4.4.1)"),
    _uis(3, "competencia_digital_seguridad_basica_pct", "ICTSKILLSAFEBAS", "% de jóvenes y adultos", +1,
         "aprendizaje", "Jóvenes y adultos con competencias básicas de seguridad digital (ODS 4.4.1)"),
    _uis(3, "verifico_confiabilidad_informacion_online_pct", "ICTSKILLVRFY", "% de jóvenes y adultos", +1,
         "aprendizaje", "Jóvenes y adultos que verificaron la confiabilidad de información encontrada en internet "
         "(aproximación al pensamiento crítico digital)"),
    _uis(3, "programo_codigo_pct", "ICTSKILLPCPR", "% de jóvenes y adultos", +1, "aprendizaje",
         "Jóvenes y adultos que programaron o escribieron código en los últimos 3 meses (ODS 4.4.1)"),
    _uis(3, "alfabetizacion_digital_minima_piaac_pct", "DL", "% de jóvenes y adultos", +1, "aprendizaje",
         "Jóvenes y adultos con nivel mínimo de alfabetización digital medida con prueba (PIAAC, resolución de "
         "problemas en entornos tecnológicos; 2012-2017)"),
    # KPI 4: LAYS
    _bm(4, "puntaje_armonizado_aprendizaje", "HD.HCI.HLOS", "puntos (300 mínimo, 625 avanzado)", +1, "aprendizaje",
        "Puntaje armonizado de pruebas del Índice de Capital Humano (convierte PISA, TIMSS, PIRLS, LLECE, PASEC, "
        "SACMEQ y EGRA a una escala común)"),
    # ===== Eje 2. Trayectorias y acceso (asistencia formal: no implica aprendizaje)
    # KPI 6: educación inicial
    _uis(6, "tasa_neta_educacion_inicial_0_5_pct", "NER.0.CP", "% de la población en edad", +1, "asistencia",
         "Tasa neta de matrícula en educación de la primera infancia (CINE 0: desarrollo infantil temprano + "
         "preprimaria)"),
    _uis(6, "tasa_neta_desarrollo_infantil_0_2_pct", "NER.01.CP", "% de la población en edad", +1, "asistencia",
         "Tasa neta de matrícula en programas de desarrollo educativo de la primera infancia (CINE 01, 0-2 años)"),
    _uis(6, "tasa_neta_preprimaria_pct", "NER.02.CP", "% de la población en edad", +1, "asistencia",
         "Tasa neta de matrícula en preprimaria (CINE 02, en general 3-5 años)"),
    _uis(6, "participacion_anio_previo_primaria_pct", "NERA.AGM1.CP", "% de niños de esa edad", +1, "asistencia",
         "Tasa neta ajustada un año antes de la edad oficial de ingreso a primaria (ODS 4.2.2)"),
    # KPI 7: retención y egreso
    _uis(7, "finalizacion_primaria_pct", "CR.1", "% de la cohorte 3-5 años mayor", +1, "asistencia",
         "Tasa de finalización de primaria (ODS 4.1.2): personas 3-5 años mayores que la edad del último grado que "
         "lo terminaron (encuestas de hogares)"),
    _uis(7, "finalizacion_secundaria_baja_pct", "CR.2", "% de la cohorte 3-5 años mayor", +1, "asistencia",
         "Tasa de finalización de la secundaria básica (ODS 4.1.2)"),
    _uis(7, "finalizacion_secundaria_alta_pct", "CR.3", "% de la cohorte 3-5 años mayor", +1, "asistencia",
         "Tasa de finalización de la secundaria alta (ODS 4.1.2)"),
    _uis(7, "supervivencia_ultimo_grado_primaria_pct", "SR.1.GLAST.CP", "% de la cohorte", +1, "asistencia",
         "Tasa de supervivencia hasta el último grado de primaria (método de cohorte reconstruida, registros)"),
    _uis(7, "sobreedad_primaria_pct", "OAEPG.1", "% de matriculados", -1, "asistencia",
         "Alumnos de primaria con 2 o más años de sobreedad para su grado (rezago acumulado)"),
    _uis(7, "sobreedad_secundaria_baja_pct", "OAEPG.2.GPV", "% de matriculados", -1, "asistencia",
         "Alumnos de secundaria básica general con 2 o más años de sobreedad"),
    # KPI 8: abandono (el UIS publica la tasa de no escolarización; el abandono interanual es dato ministerial)
    _uis(8, "fuera_escuela_edad_primaria_pct", "ROFST.1.CP", "% de la población en edad", -1, "asistencia",
         "Tasa de niños en edad de primaria fuera de la escuela (registros + población)"),
    _uis(8, "fuera_escuela_edad_secundaria_baja_pct", "ROFST.2.CP", "% de la población en edad", -1, "asistencia",
         "Tasa de adolescentes en edad de secundaria básica fuera de la escuela"),
    _uis(8, "fuera_escuela_edad_secundaria_alta_pct", "ROFST.3.CP", "% de la población en edad", -1, "asistencia",
         "Tasa de jóvenes en edad de secundaria alta fuera de la escuela"),
    # KPI 9: repitencia
    _uis(9, "repitencia_primaria_pct", "REPR.1.CP", "% de matriculados", -1, "asistencia",
         "Tasa de repitencia en primaria (todos los grados)"),
    _uis(9, "repitencia_secundaria_baja_pct", "REPR.2.CP", "% de matriculados", -1, "asistencia",
         "Tasa de repitencia en secundaria básica general (todos los grados)"),
    # KPI 10: educación superior
    _uis(10, "tasa_bruta_matricula_superior_pct", "GER.5T8", "% de la población 5 años posterior a secundaria", +1,
         "asistencia", "Tasa bruta de matrícula en educación superior (CINE 5-8)"),
    _uis(10, "tasa_bruta_graduacion_primer_titulo_superior_pct", "GGR.6T7", "% de la población en edad teórica", +1,
         "asistencia", "Tasa bruta de graduación de primeros títulos de grado (CINE 6 y 7)"),
    # ===== Eje 3. Equidad e inclusión
    # KPI 11: nivel socioeconómico
    _uis(11, "finalizacion_secundaria_alta_quintil_pobre_pct", "CR.3.Q1", "% de la cohorte", +1, "asistencia",
         "Finalización de la secundaria alta en el 20 % más pobre (encuestas de hogares)"),
    _uis(11, "finalizacion_secundaria_alta_quintil_rico_pct", "CR.3.Q5", "% de la cohorte", +1, "asistencia",
         "Finalización de la secundaria alta en el 20 % más rico"),
    _uis(11, "finalizacion_primaria_paridad_riqueza", "CR.1.WPIA", "índice (1 = paridad)", 0, "asistencia",
         "Índice de paridad ajustado por riqueza (quintil más pobre / más rico) de la finalización de primaria"),
    _uis(11, "finalizacion_secundaria_alta_paridad_riqueza", "CR.3.WPIA", "índice (1 = paridad)", 0, "asistencia",
         "Índice de paridad ajustado por riqueza de la finalización de la secundaria alta"),
    _uis(11, "nivel_minimo_matematica_secundaria_nse_bajo_pct", "MATH.LOWERSEC.LOWSES", EST, +1, "aprendizaje",
         "Nivel mínimo en matemática al final de la secundaria básica, estudiantes de nivel socioeconómico muy bajo"),
    _uis(11, "nivel_minimo_matematica_secundaria_nse_alto_pct", "MATH.LOWERSEC.HIGHSES", EST, +1, "aprendizaje",
         "Nivel mínimo en matemática al final de la secundaria básica, estudiantes de nivel socioeconómico muy alto"),
    _uis(11, "nivel_minimo_matematica_secundaria_paridad_riqueza", "MATH.LOWERSEC.WPIA", "índice (1 = paridad)", 0,
         "aprendizaje", "Índice de paridad socioeconómica del nivel mínimo en matemática (secundaria básica)"),
    _uis(11, "nivel_minimo_lectura_secundaria_paridad_riqueza", "READ.LOWERSEC.WPIA", "índice (1 = paridad)", 0,
         "aprendizaje", "Índice de paridad socioeconómica del nivel mínimo en lectura (secundaria básica)"),
    # KPI 12: urbano-rural
    _uis(12, "finalizacion_secundaria_alta_rural_pct", "CR.3.RUR", "% de la cohorte", +1, "asistencia",
         "Finalización de la secundaria alta en zonas rurales"),
    _uis(12, "finalizacion_secundaria_alta_urbana_pct", "CR.3.URB", "% de la cohorte", +1, "asistencia",
         "Finalización de la secundaria alta en zonas urbanas"),
    _uis(12, "finalizacion_primaria_paridad_ubicacion", "CR.1.LPIA", "índice (1 = paridad)", 0, "asistencia",
         "Índice de paridad ajustado por ubicación (rural/urbano) de la finalización de primaria"),
    _uis(12, "finalizacion_secundaria_baja_paridad_ubicacion", "CR.2.LPIA", "índice (1 = paridad)", 0, "asistencia",
         "Índice de paridad rural/urbano de la finalización de la secundaria básica"),
    _uis(12, "nivel_minimo_matematica_primaria_rural_pct", "MATH.PRIMARY.RURAL", EST, +1, "aprendizaje",
         "Nivel mínimo en matemática al final de la primaria, escuelas rurales"),
    _uis(12, "nivel_minimo_matematica_primaria_urbana_pct", "MATH.PRIMARY.URBAN", EST, +1, "aprendizaje",
         "Nivel mínimo en matemática al final de la primaria, escuelas urbanas"),
    _uis(12, "nivel_minimo_matematica_secundaria_paridad_ubicacion", "MATH.LOWERSEC.LPIA", "índice (1 = paridad)", 0,
         "aprendizaje", "Índice de paridad rural/urbano del nivel mínimo en matemática (secundaria básica)"),
    # KPI 13: discapacidad
    _uis(13, "finalizacion_primaria_con_discapacidad_pct", "CR.1.DIS", "% de la cohorte", +1, "asistencia",
         "Finalización de primaria de personas con discapacidad (preguntas del Grupo de Washington en encuestas)"),
    _uis(13, "finalizacion_primaria_sin_discapacidad_pct", "CR.1.ABL", "% de la cohorte", +1, "asistencia",
         "Finalización de primaria de personas sin discapacidad"),
    _uis(13, "finalizacion_secundaria_baja_paridad_discapacidad", "CR.2.DPIA", "índice (1 = paridad)", 0,
         "asistencia", "Índice de paridad por discapacidad de la finalización de la secundaria básica"),
    _uis(13, "fuera_escuela_primaria_paridad_discapacidad", "ROFST.H.1.DPIA", "índice (1 = paridad)", 0,
         "asistencia", "Índice de paridad por discapacidad de la no escolarización en edad de primaria (encuestas)"),
    _uis(13, "escuelas_primarias_adaptadas_discapacidad_pct", "SCHBSP.1.WINFSTUDIS", "% de escuelas", +1, "insumo",
         "Escuelas primarias con infraestructura y materiales adaptados para estudiantes con discapacidad (ODS 4.a.1)"),
    _uis(13, "escuelas_secundaria_baja_adaptadas_discapacidad_pct", "SCHBSP.2.WINFSTUDIS", "% de escuelas", +1,
         "insumo", "Escuelas de secundaria básica con infraestructura y materiales adaptados (ODS 4.a.1)"),
    # KPI 14: género y STEM
    _uis(14, "finalizacion_secundaria_alta_paridad_genero", "CR.3.GPIA", "índice (1 = paridad)", 0, "asistencia",
         "Índice de paridad de género ajustado (mujeres/varones) de la finalización de la secundaria alta"),
    _uis(14, "matricula_superior_paridad_genero", "GER.5T8.GPIA", "índice (1 = paridad)", 0, "asistencia",
         "Índice de paridad de género ajustado de la tasa bruta de matrícula en educación superior"),
    _uis(14, "nivel_minimo_matematica_secundaria_paridad_genero", "MATH.LOWERSEC.GPIA", "índice (1 = paridad)", 0,
         "aprendizaje", "Índice de paridad de género del nivel mínimo en matemática (secundaria básica)"),
    _uis(14, "graduados_terciarios_stem_pct", "FOSGP.5T8.F500600700", "% de los graduados terciarios", +1,
         "asistencia", "Graduados de educación superior en ciencias, tecnología, ingeniería y matemática (CINE-F 05-07)"),
    _uis(14, "mujeres_entre_graduados_stem_pct", "FGP.5T8.F500600700", "% de los graduados STEM", 0, "asistencia",
         "Mujeres entre los graduados terciarios de carreras STEM"),
    _uis(14, "graduados_terciarios_ciencias_matematica_estadistica_pct", "FOSGP.5T8.F500",
         "% de los graduados terciarios", +1, "asistencia",
         "Graduados terciarios en ciencias naturales, matemática y estadística (CINE-F 05)"),
    _uis(14, "graduados_terciarios_tic_pct", "FOSGP.5T8.F600", "% de los graduados terciarios", +1, "asistencia",
         "Graduados terciarios en tecnologías de la información y la comunicación (CINE-F 06)"),
    _uis(14, "graduados_terciarios_ingenieria_manufactura_construccion_pct", "FOSGP.5T8.F700",
         "% de los graduados terciarios", +1, "asistencia",
         "Graduados terciarios en ingeniería, industria y construcción (CINE-F 07)"),
    # KPI 15: segregación público-privada (insumo para el índice; el índice de segregación es dato ministerial)
    _uis(15, "matricula_privada_primaria_pct", "ETOIP.1.PR", "% de la matrícula", 0, "insumo",
         "Matrícula de primaria en instituciones privadas"),
    _uis(15, "matricula_privada_secundaria_baja_pct", "ETOIP.2.PR", "% de la matrícula", 0, "insumo",
         "Matrícula de secundaria básica en instituciones privadas"),
    _uis(15, "matricula_privada_secundaria_alta_pct", "ETOIP.3.PR", "% de la matrícula", 0, "insumo",
         "Matrícula de secundaria alta en instituciones privadas"),
    # ===== Eje 4. Docencia y tiempo escolar
    # KPI 16: docentes con título habilitante
    _uis(16, "docentes_titulo_habilitante_preprimaria_pct", "TRTP.02", "% de docentes", +1, "insumo",
         "Docentes de preprimaria con la calificación profesional mínima exigida en el país (ODS 4.c.1)"),
    _uis(16, "docentes_titulo_habilitante_primaria_pct", "TRTP.1", "% de docentes", +1, "insumo",
         "Docentes de primaria con la calificación profesional mínima exigida en el país (ODS 4.c.1)"),
    _uis(16, "docentes_titulo_habilitante_secundaria_pct", "TRTP.2T3", "% de docentes", +1, "insumo",
         "Docentes de secundaria con la calificación profesional mínima exigida en el país (ODS 4.c.1)"),
    _uis(16, "docentes_calificacion_academica_primaria_pct", "QUTPIS6.1", "% de docentes", +1, "insumo",
         "Docentes de primaria con al menos la calificación académica mínima requerida (nivel CINE)"),
    _uis(16, "docentes_calificacion_academica_secundaria_pct", "QUTPIS6.2T3", "% de docentes", +1, "insumo",
         "Docentes de secundaria con al menos la calificación académica mínima requerida (nivel CINE)"),
    # KPI 18: horas de clase
    _ocde(18, "horas_obligatorias_anuales_primaria", "OECD.EDU.IMEP,DSD_EAG_IT@DF_EAG_IT_ISCED,1.1",
          {"EDUCATION_LEV": "ISCED11_1", "SUBJ_TYPE": "COMPUL", "UNIT_MEASURE": "H_Y"}, "horas por año", +1, "insumo",
          "Horas anuales de instrucción obligatoria previstas en primaria, escuelas públicas (normativa, no efectiva)"),
    _ocde(18, "horas_obligatorias_anuales_secundaria_baja", "OECD.EDU.IMEP,DSD_EAG_IT@DF_EAG_IT_ISCED,1.1",
          {"EDUCATION_LEV": "ISCED11_24", "SUBJ_TYPE": "COMPUL", "UNIT_MEASURE": "H_Y"}, "horas por año", +1,
          "insumo", "Horas anuales de instrucción obligatoria previstas en secundaria básica general (normativa)"),
    # KPI 19: ratio alumno-docente y tamaño de aula
    _uis(19, "alumnos_por_docente_preprimaria", "PTRHC.02", "alumnos por docente", -1, "insumo",
         "Relación alumnos/docente en preprimaria (personas físicas)"),
    _uis(19, "alumnos_por_docente_primaria", "PTRHC.1", "alumnos por docente", -1, "insumo",
         "Relación alumnos/docente en primaria (personas físicas)"),
    _uis(19, "alumnos_por_docente_secundaria_baja", "PTRHC.2", "alumnos por docente", -1, "insumo",
         "Relación alumnos/docente en secundaria básica"),
    _uis(19, "alumnos_por_docente_secundaria_alta", "PTRHC.3", "alumnos por docente", -1, "insumo",
         "Relación alumnos/docente en secundaria alta"),
    _ocde(19, "tamanio_aula_primaria", "OECD.EDU.IMEP,DSD_EAG_UOE_NON_FIN_PERS@DF_UOE_NF_PERS_CLS,1.1",
          {"EDUCATION_LEV": "ISCED11_1", "INST_TYPE_EDU": "INST_EDU"}, "alumnos por clase", -1, "insumo",
          "Tamaño promedio de la clase en primaria, todas las instituciones (OCDE)"),
    _ocde(19, "tamanio_aula_secundaria_baja", "OECD.EDU.IMEP,DSD_EAG_UOE_NON_FIN_PERS@DF_UOE_NF_PERS_CLS,1.1",
          {"EDUCATION_LEV": "ISCED11_2", "INST_TYPE_EDU": "INST_EDU"}, "alumnos por clase", -1, "insumo",
          "Tamaño promedio de la clase en secundaria básica, todas las instituciones (OCDE)"),
    # ===== Eje 5. Infraestructura y tecnología (ODS 4.a.1)
    _uis(21, "escuelas_primarias_con_electricidad_pct", "SCHBSP.1.WELEC", "% de escuelas", +1, "insumo",
         "Escuelas primarias con acceso a electricidad"),
    _uis(21, "escuelas_primarias_con_agua_basica_pct", "SCHBSP.1.WWATA", "% de escuelas", +1, "insumo",
         "Escuelas primarias con servicio básico de agua potable"),
    _uis(21, "escuelas_primarias_con_saneamiento_basico_pct", "SCHBSP.1.WTOILA", "% de escuelas", +1, "insumo",
         "Escuelas primarias con sanitarios básicos separados por sexo"),
    _uis(21, "escuelas_primarias_con_lavado_manos_pct", "SCHBSP.1.WWASH", "% de escuelas", +1, "insumo",
         "Escuelas primarias con instalaciones básicas para lavarse las manos"),
    _uis(21, "escuelas_secundaria_baja_con_electricidad_pct", "SCHBSP.2.WELEC", "% de escuelas", +1, "insumo",
         "Escuelas de secundaria básica con acceso a electricidad"),
    _uis(21, "escuelas_secundaria_baja_con_agua_basica_pct", "SCHBSP.2.WWATA", "% de escuelas", +1, "insumo",
         "Escuelas de secundaria básica con servicio básico de agua potable"),
    _uis(21, "escuelas_secundaria_baja_con_saneamiento_basico_pct", "SCHBSP.2.WTOILA", "% de escuelas", +1,
         "insumo", "Escuelas de secundaria básica con sanitarios básicos separados por sexo"),
    _uis(23, "escuelas_primarias_internet_pedagogico_pct", "SCHBSP.1.WINTERN", "% de escuelas", +1, "insumo",
         "Escuelas primarias con internet para uso pedagógico"),
    _uis(23, "escuelas_secundaria_baja_internet_pedagogico_pct", "SCHBSP.2.WINTERN", "% de escuelas", +1, "insumo",
         "Escuelas de secundaria básica con internet para uso pedagógico"),
    _uis(23, "escuelas_secundaria_alta_internet_pedagogico_pct", "SCHBSP.3.WINTERN", "% de escuelas", +1, "insumo",
         "Escuelas de secundaria alta con internet para uso pedagógico"),
    _uis(24, "escuelas_primarias_computadoras_pedagogicas_pct", "SCHBSP.1.WCOMPUT", "% de escuelas", +1, "insumo",
         "Escuelas primarias con computadoras para uso pedagógico"),
    _uis(24, "escuelas_secundaria_baja_computadoras_pedagogicas_pct", "SCHBSP.2.WCOMPUT", "% de escuelas", +1,
         "insumo", "Escuelas de secundaria básica con computadoras para uso pedagógico"),
    _uis(24, "escuelas_secundaria_alta_computadoras_pedagogicas_pct", "SCHBSP.3.WCOMPUT", "% de escuelas", +1,
         "insumo", "Escuelas de secundaria alta con computadoras para uso pedagógico"),
    # ===== Eje 6. Pertinencia, clima y gobernanza
    # KPI 26: educación técnico-profesional y dual
    _uis(26, "matricula_secundaria_tecnico_profesional_pct", "GTVP.2T3.V", "% de la matrícula secundaria", 0,
         "asistencia", "Alumnos de secundaria inscriptos en programas técnico-profesionales"),
    _uis(26, "matricula_secundaria_alta_tecnico_profesional_pct", "GTVP.3.V", "% de la matrícula", 0, "asistencia",
         "Alumnos de secundaria alta inscriptos en programas técnico-profesionales"),
    _uis(26, "jovenes_15_24_en_etp_pct", "EV1524P.2T5.V", "% de la población 15-24", +1, "asistencia",
         "Jóvenes de 15 a 24 años inscriptos en educación técnico-profesional formal (ODS 4.3.3)"),
    _ocde(26, "etp_secundaria_alta_con_trabajo_pct", "OECD.EDU.IMEP,DSD_EAG_UOE_NON_FIN_STUD@DF_UOE_NF_SHARE_VET,1.1",
          {"EDUCATION_LEV": "ISCED11_35SW", "SEX": "_T"}, "% de los alumnos de ETP de secundaria alta", +1,
          "asistencia", "Alumnos de ETP de secundaria alta en programas que combinan escuela y empresa (dual)"),
    # KPI 27: clima escolar y bullying
    _bm(27, "estudiantes_victimas_bullying_pct", "UIS.PER.11T15.BULLIED", EST, -1, "insumo",
        "Estudiantes que sufrieron acoso escolar en los últimos 12 meses (ODS 4.a.2; GSHS, HBSC, PISA, TIMSS; "
        "EdStats, hasta 2018)", fuente_bm=12),
    _bm(27, "bullying_nse_bajo_pct", "UIS.PER.11T15.BULLIED.LOWSES", EST, -1, "insumo",
        "Estudiantes de nivel socioeconómico bajo que sufrieron acoso escolar (EdStats, hasta 2018)", fuente_bm=12),
    _uis(27, "ataques_contra_educacion", "N.ATTACKS", "número de ataques", -1, "insumo",
         "Ataques contra estudiantes, personal e instituciones educativas (ODS 4.a.3; GCPEA)"),
    # KPI 29: evaluaciones nacionales
    _uis(29, "evaluacion_nacional_grado_2_3_lectura", "ADMI.GRADE2OR3PRIM.READ", "1 = se aplicó", +1,
         "institucional", "Se aplicó una evaluación de aprendizajes representativa a nivel nacional en 2.º o 3.er "
         "grado, lectura"),
    _uis(29, "evaluacion_nacional_fin_primaria_lectura", "ADMI.ENDOFPRIM.READ", "1 = se aplicó", +1,
         "institucional", "Se aplicó una evaluación representativa a nivel nacional al final de la primaria, lectura"),
    _uis(29, "evaluacion_nacional_fin_primaria_matematica", "ADMI.ENDOFPRIM.MAT", "1 = se aplicó", +1,
         "institucional", "Se aplicó una evaluación representativa a nivel nacional al final de la primaria, "
         "matemática"),
    _uis(29, "evaluacion_nacional_fin_secundaria_baja_lectura", "ADMI.ENDOFLOWERSEC.READ", "1 = se aplicó", +1,
         "institucional", "Se aplicó una evaluación representativa a nivel nacional al final de la secundaria "
         "básica, lectura"),
    _uis(29, "evaluacion_nacional_fin_secundaria_baja_matematica", "ADMI.ENDOFLOWERSEC.MAT", "1 = se aplicó", +1,
         "institucional", "Se aplicó una evaluación representativa a nivel nacional al final de la secundaria "
         "básica, matemática"),
]

# Variables que el proyecto ya tenía (columna del panel -> KPI, de dónde viene)
EXISTENTES = {
    "pisa_matematica": ([1], "macroeconomia (Banco Mundial, PISA hasta 2018)"),
    "pisa_lectura": ([1], "macroeconomia (Banco Mundial, PISA hasta 2018)"),
    "pisa_ciencias": ([1], "macroeconomia (Banco Mundial, PISA hasta 2018)"),
    "alfabetizacion_adultos_pct": ([2], "indicadores_sociales_digitales (UIS vía Banco Mundial)"),
    "alfabetizacion_jovenes_15_24_pct": ([2], "indicadores_sociales_digitales (UIS vía Banco Mundial)"),
    "escolaridad_ajustada_aprendizaje_anios": ([4], "indicadores_sociales_digitales (Banco Mundial, HD.HCI.LAYS)"),
    "escolaridad_esperada_anios": ([4], "indicadores_sociales_digitales (Banco Mundial, HD.HCI.EYRS)"),
    "usuarios_internet_pct": ([3, 23], "fuentes_nuevas, tecnología (UIT)"),
}

# Variables de otros pasos (no se bajan acá)
OTROS_HILOS = {
    "nivel educativo alcanzado por la población adulta (primaria a doctorado)": (
        [10], "indicadores_sociales_digitales (hecho_pais_educacion)"),
    "técnicos, profesionales y operarios ocupados en la industria; empresas que capacitan": (
        [26], "industria_manufactura (otro hilo, hecho_pais_ind_*)"),
    "jóvenes que no estudian ni trabajan (NEET)": ([26], "demografia_poblacional / OIT"),
}

# Calculadas por la vista v_pais_educacion_sistema del master: columna -> (KPI, unidad, sentido, fórmula)
DERIVADAS = {
    "anios_escolaridad_perdidos_por_aprendizaje": (
        [4], "años", -1, "escolaridad_esperada_anios - escolaridad_ajustada_aprendizaje_anios (HCI): años de "
                         "escuela que no se traducen en aprendizaje"),
    "brecha_asistencia_vs_aprendizaje_primaria_pp": (
        [1, 7], "puntos porcentuales", -1, "finalizacion_primaria_pct - nivel_minimo_lectura_fin_primaria_pct: "
                                          "terminan la primaria pero no leen al nivel mínimo"),
    "brecha_finalizacion_secundaria_alta_rico_pobre_pp": (
        [11], "puntos porcentuales", -1, "finalizacion_secundaria_alta_quintil_rico_pct - "
                                         "finalizacion_secundaria_alta_quintil_pobre_pct"),
    "brecha_matematica_nse_alto_bajo_pp": (
        [11], "puntos porcentuales", -1, "nivel_minimo_matematica_secundaria_nse_alto_pct - "
                                         "nivel_minimo_matematica_secundaria_nse_bajo_pct"),
    "brecha_finalizacion_secundaria_alta_urbano_rural_pp": (
        [12], "puntos porcentuales", -1, "finalizacion_secundaria_alta_urbana_pct - "
                                         "finalizacion_secundaria_alta_rural_pct"),
    "brecha_finalizacion_primaria_discapacidad_pp": (
        [13], "puntos porcentuales", -1, "finalizacion_primaria_sin_discapacidad_pct - "
                                         "finalizacion_primaria_con_discapacidad_pct"),
    "escuelas_primarias_servicios_basicos_minimo_pct": (
        [21], "% de escuelas", +1, "mínimo entre electricidad, agua básica, saneamiento básico y lavado de manos "
                                   "en primaria (el servicio más rezagado marca el piso)"),
    "evaluaciones_nacionales_aplicadas_0_5": (
        [29], "número (0-5)", +1, "suma de las 5 evaluaciones nacionales aplicadas en el año (2.º-3.er grado "
                                  "lectura; fin de primaria lectura y matemática; fin de secundaria básica lectura "
                                  "y matemática)"),
}

# ---------------------------------------------------------------------------
# Los 30 KPI: las 6 columnas pedidas + plano, base de la alerta y vacío de datos
# ---------------------------------------------------------------------------
# alerta_base: "referencia" (umbral o promedio publicado por un organismo) o "criterio" (criterio técnico propio)
KPIS = [
    # ===== Eje 1. Aprendizajes reales
    dict(n=1, kpi="Dominio en lectura, matemática y ciencias (PISA/TIMSS/LLECE)", plano="aprendizaje",
         que_mide="Porcentaje de estudiantes que alcanzan al menos el nivel mínimo de competencia (ODS 4.1.1) en "
                  "3.er grado, fin de primaria y fin de secundaria básica; puntaje medio en la escala de cada prueba "
                  "como dato complementario. Mide aprendizaje, no asistencia.",
         formula="Estudiantes con nivel ≥ mínimo / estudiantes evaluados × 100 (PISA nivel 2 = 420 pts en "
                 "matemática; TIMSS/PIRLS referencia baja = 400; en ERCE y PASEC, el nivel que el UIS fija como mínimo). Unidad: % y puntos de escala.",
         fuente="UIS (ODS 4.1.1, armonizado); OCDE-PISA; IEA-TIMSS/PIRLS; UNESCO-OREALC-ERCE (LLECE).",
         alerta="Menos del 50 % de los estudiantes llega al nivel mínimo en matemática o lectura al final de la "
                "secundaria básica, o caída de más de 20 puntos PISA entre dos ciclos (≈1 año de escolaridad "
                "según la OCDE).",
         alerta_base="referencia (OCDE: el nivel 2 es la línea base de competencia; ~20 puntos ≈ 1 año de escuela)",
         vacio="El UIS arma la serie ODS 4.1.1 con la prueba disponible cada año (PISA, TIMSS, ERCE, nacionales): comparar años solo dentro de una misma prueba. El puntaje medio por API llega a 2018-2019."),
    dict(n=2, kpi="Tasa de analfabetismo funcional (pobreza de aprendizaje)", plano="aprendizaje",
         que_mide="Porcentaje de niños de 10 años que no pueden leer y comprender un texto simple, sumando a los "
                  "que están fuera de la escuela (se los supone bajo el mínimo). Corrige la ilusión de la "
                  "alfabetización declarada en censos.",
         formula="Pobreza de aprendizaje = [1 − (1 − BMP) × (1 − OOS)] × 100, con BMP = % de alumnos bajo el "
                 "mínimo de lectura al final de primaria y OOS = % fuera de la escuela. Unidad: %.",
         fuente="Banco Mundial-UIS, Learning Poverty (SE.LPV.PRIM); UIS (alfabetización adulta, ODS 4.6.1).",
         alerta="Pobreza de aprendizaje mayor al 50 %, o alfabetización declarada mayor al 95 % con pobreza de "
                "aprendizaje mayor al 30 % (escolarización sin lectura comprensiva).",
         alerta_base="referencia (Banco Mundial 2022: 70 % en países de ingreso bajo y medio; meta de reducirla a "
                     "la mitad a 2030)",
         vacio="Se recalcula cuando hay una nueva prueba de fin de primaria; varios países tienen un solo dato."),
    dict(n=3, kpi="Competencias digitales y pensamiento crítico", plano="aprendizaje",
         que_mide="Porcentaje de jóvenes y adultos con competencias digitales básicas en las 5 áreas del marco "
                  "DigComp (información y datos, comunicación, creación de contenido, seguridad, resolución de "
                  "problemas), y porcentaje que verifica la confiabilidad de la información en línea. Para "
                  "estudiantes, nivel alcanzado en ICILS (IEA) y en PISA Pensamiento creativo / Aprender en el "
                  "mundo digital.",
         formula="Personas con al menos nivel básico en el área / población 15-74 × 100 (ODS 4.4.1). ICILS: % de "
                 "estudiantes de 8.º grado en nivel ≥ 2 de alfabetización digital. Unidad: %.",
         fuente="UIT / UIS (ODS 4.4.1); IEA-ICILS 2023; OCDE-PIAAC y PISA 2022 (pensamiento creativo).",
         alerta="Menos del 50 % de los jóvenes con competencias básicas en información y resolución de problemas, "
                "o más de la mitad de los estudiantes en el nivel 1 o menos de ICILS.",
         alerta_base="criterio (la ONU no fijó umbral para el ODS 4.4.1)",
         vacio="ODS 4.4.1 es autodeclarado y cubre sobre todo países con encuesta TIC de hogares; ICILS y PISA "
               "Pensamiento creativo no tienen API (microdatos)."),
    dict(n=4, kpi="Años efectivos ajustados por aprendizaje (LAYS)", plano="aprendizaje",
         que_mide="Años de escolaridad que un niño puede esperar completar a los 18 años, descontados por cuánto "
                  "aprende en ellos respecto de un referente de alto desempeño (625 puntos armonizados).",
         formula="LAYS = años esperados de escolaridad × (puntaje armonizado / 625). Pérdida = años esperados − "
                 "LAYS. Unidad: años.",
         fuente="Banco Mundial, Índice de Capital Humano (HD.HCI.LAYS, HD.HCI.EYRS, HD.HCI.HLOS).",
         alerta="LAYS menor a 7 años, o más de 4 años de escolaridad perdidos por falta de aprendizaje.",
         alerta_base="criterio (calibrado con el HCI 2020 de 172 países: mediana de 7,9 años de LAYS y de 3,6 años perdidos; 4 años perdidos ≈ cuartil de mayor pérdida)",
         vacio="El HCI se publicó en 2018 y 2020 (y su actualización 2024 parcial): no es serie anual."),
    dict(n=5, kpi="Brecha entre nota escolar y prueba estandarizada", plano="aprendizaje",
         que_mide="Porcentaje de estudiantes con calificación escolar aprobatoria (o promedio alto) que quedan bajo "
                  "el nivel básico en la evaluación nacional estandarizada del mismo año y área. Detecta inflación "
                  "de notas y promoción sin aprendizaje.",
         formula="Estudiantes aprobados en la escuela y bajo el nivel básico en la prueba / estudiantes aprobados × "
                 "100; complementario: correlación nota-puntaje por escuela. Unidad: % y r de Pearson.",
         fuente="Ministerio de Educación: evaluación nacional con datos nominales vinculados a calificaciones "
                "(p. ej. Aprender en Argentina, SAEB/Censo Escolar en Brasil, SIMCE en Chile); OCDE (PISA "
                "cuestionario de notas, cuando se aplica).",
         alerta="Más del 30 % de los aprobados queda bajo el nivel básico, o correlación nota-prueba por escuela "
                "menor a 0,3.",
         alerta_base="criterio",
         vacio="Sin serie internacional comparable: exige microdatos nominales del ministerio (no hay API)."),
    # ===== Eje 2. Trayectorias y acceso
    dict(n=6, kpi="Cobertura neta en educación inicial (0-5 años)", plano="asistencia",
         que_mide="Porcentaje de niños de 0-2 y 3-5 años inscriptos en un programa de primera infancia de su edad, "
                  "y participación un año antes del ingreso a primaria (ODS 4.2.2). Mide acceso, no calidad del "
                  "programa.",
         formula="Matriculados de la edad en CINE 0 / población de la edad × 100 (tasa neta; ajustada si se cuentan "
                 "los ya en primaria). Unidad: %.",
         fuente="UIS (NER.0, NER.01, NER.02, NERA.AGM1); UNICEF-MICS (ECDI, asistencia 36-59 meses).",
         alerta="Participación un año antes de primaria menor al 90 %, o tasa neta de 3-5 años menor al 60 %.",
         alerta_base="criterio (las metas nacionales del ODS 4.2.2 suelen fijarse en ≥ 95 % para 2030)",
         vacio="CINE 01 (0-2 años) tiene poca cobertura: muchos países no informan cuidado no escolarizado."),
    dict(n=7, kpi="Tasa de retención y egreso oportuno en primaria y secundaria", plano="asistencia",
         que_mide="Porcentaje de cada cohorte que termina primaria, secundaria básica y secundaria alta (hasta 3-5 "
                  "años después de la edad teórica), supervivencia al último grado y sobreedad. Egreso no es "
                  "aprendizaje: se cruza con el KPI 1.",
         formula="Finalización = personas de 3-5 años más que la edad del último grado que lo completaron / "
                 "población de esa edad × 100. Egreso oportuno = egresados en la edad teórica / cohorte de ingreso. "
                 "Unidad: %.",
         fuente="UIS (CR.1-3, ODS 4.1.2; SR.1.GLAST; OAEPG); encuestas de hogares (MICS, DHS, EPH); ministerio "
                "(cohorte nominal).",
         alerta="Finalización de secundaria alta menor al 60 %, sobreedad en primaria mayor al 10 %, o más de 20 "
                "puntos entre egreso total y egreso en la edad teórica.",
         alerta_base="criterio",
         vacio="El egreso oportuno exacto requiere seguimiento nominal (EMIS); el UIS publica la tasa con 3-5 años "
               "de tolerancia."),
    dict(n=8, kpi="Tasa de abandono/deserción interanual", plano="asistencia",
         que_mide="Porcentaje de alumnos matriculados en el año t que no se matriculan en el año t+1 sin haber "
                  "egresado; como aproximación internacional, la tasa de no escolarización por grupo de edad.",
         formula="Abandono interanual = (matrícula t − promovidos y repitentes en t+1 − egresados t) / matrícula t × "
                 "100. No escolarización = población en edad fuera de la escuela / población en edad × 100. "
                 "Unidad: %.",
         fuente="Ministerio de Educación (relevamiento anual / EMIS nominal); UIS (ROFST, ODS 4.1.4).",
         alerta="Abandono interanual mayor al 10 % en secundaria, o más del 15 % de los jóvenes en edad de "
                "secundaria alta fuera de la escuela.",
         alerta_base="criterio",
         vacio="El UIS dejó de publicar la tasa de abandono por grado; el abandono interanual es dato ministerial."),
    dict(n=9, kpi="Tasa de repitencia escolar", plano="asistencia",
         que_mide="Porcentaje de alumnos que cursan el mismo grado que el año anterior. Alta repitencia con bajo "
                  "aprendizaje indica un sistema que filtra sin remediar; repitencia nula con bajo aprendizaje "
                  "indica promoción automática sin apoyo.",
         formula="Repitentes del grado g en t+1 / matrícula del grado g en t × 100. Unidad: %.",
         fuente="UIS (REPR.1, REPR.2); OCDE Education at a Glance; ministerio.",
         alerta="Repitencia mayor al 5 % en primaria o al 10 % en secundaria básica, o picos en 1.er grado (filtro "
                "temprano de alfabetización).",
         alerta_base="criterio (PISA asocia la repitencia con peor rendimiento y más abandono)",
         vacio="Muchos países con promoción automática informan 0 %: leer junto con el KPI 1."),
    dict(n=10, kpi="Acceso, deserción y graduación en educación superior", plano="asistencia",
         que_mide="Tasa bruta de matrícula en educación superior, tasa bruta de graduación de primeros títulos y "
                  "porcentaje de una cohorte de ingresantes que se gradúa en la duración teórica (+3 años).",
         formula="Matrícula CINE 5-8 / población del quinquenio posterior a la secundaria × 100; graduados de "
                 "primer título / población en edad teórica × 100; graduados de la cohorte / ingresantes × 100. "
                 "Unidad: %.",
         fuente="UIS (GER.5T8, GGR.6T7); OCDE Education at a Glance (tasas de finalización por cohorte); "
                "ministerio / secretaría de universidades.",
         alerta="Menos del 50 % de los ingresantes se gradúa en la duración teórica + 3 años, o tasa de graduación "
                "menor a un tercio de la tasa de matrícula.",
         alerta_base="referencia (OCDE: en promedio ≈ 70 % de los ingresantes a una licenciatura se gradúa en la "
                     "duración teórica + 3 años)",
         vacio="La finalización por cohorte solo la publica la OCDE para sus miembros (sin API estable)."),
    # ===== Eje 3. Equidad e inclusión
    dict(n=11, kpi="Brecha de aprendizaje por nivel socioeconómico (cuartil 1 vs. 4)", plano="aprendizaje",
         que_mide="Diferencia de puntaje (o de % con nivel mínimo) entre estudiantes del cuartil socioeconómico "
                  "más alto y más bajo, y diferencia de finalización entre el quintil más rico y el más pobre.",
         formula="Brecha = puntaje medio Q4 − puntaje medio Q1 (índice ESCS de PISA); paridad por riqueza = "
                 "valor del quintil pobre / valor del quintil rico (ajustado, 1 = paridad). Unidad: puntos, pp e "
                 "índice.",
         fuente="OCDE-PISA (ESCS); UIS (CR.*.Q1/Q5/WPIA, MATH/READ.LOWERSEC.LOWSES/HIGHSES/WPIA); ERCE.",
         alerta="Brecha mayor a 100 puntos PISA entre cuartiles (≈5 años de escolaridad), o índice de paridad por "
                "riqueza en la finalización de secundaria menor a 0,5.",
         alerta_base="referencia (OCDE, PISA 2022: brecha promedio de 93 puntos en matemática entre el cuartil "
                     "aventajado y el desaventajado)",
         vacio="La brecha en puntos PISA requiere la base de microdatos; por API se usa el % de nivel mínimo por "
               "nivel socioeconómico."),
    dict(n=12, kpi="Brecha urbano-rural en resultados y cobertura", plano="aprendizaje",
         que_mide="Diferencia entre escuelas urbanas y rurales en el % que alcanza el nivel mínimo y en la "
                  "finalización de cada nivel.",
         formula="Brecha = indicador urbano − indicador rural (pp); paridad por ubicación = rural / urbano "
                 "(ajustado). Unidad: pp e índice.",
         fuente="UIS (CR.*.RUR/URB/LPIA, MATH.*.RURAL/URBAN/LPIA); evaluaciones nacionales; MICS/DHS.",
         alerta="Índice de paridad por ubicación menor a 0,8 (fuera de la banda de paridad 0,97-1,03) o más de 20 "
                "puntos de brecha en finalización de secundaria alta.",
         alerta_base="referencia (UNESCO considera paridad un índice entre 0,97 y 1,03) + criterio para 0,8",
         vacio="Las pruebas internacionales clasifican la ruralidad de forma distinta: comparar dentro de una misma "
               "prueba."),
    dict(n=13, kpi="Inclusión efectiva de estudiantes con discapacidad", plano="asistencia",
         que_mide="Diferencia en finalización y no escolarización entre personas con y sin discapacidad, y "
                  "porcentaje de escuelas con infraestructura y materiales adaptados.",
         formula="Brecha = finalización sin discapacidad − con discapacidad (pp); paridad = con / sin (ajustado); "
                 "escuelas adaptadas / escuelas × 100 (ODS 4.a.1). Unidad: pp, índice y %.",
         fuente="UIS (CR.*.DIS/ABL/DPIA, ROFST.H.*.DPIA, SCHBSP.*.WINFSTUDIS); UNICEF (módulo de funcionamiento "
                "infantil de MICS, Grupo de Washington).",
         alerta="Brecha de finalización de primaria mayor a 15 puntos, o menos del 50 % de las escuelas con "
                "adaptaciones.",
         alerta_base="criterio",
         vacio="Pocos países con encuesta que identifique discapacidad; la matrícula en escuelas especiales no "
               "mide inclusión."),
    dict(n=14, kpi="Paridad de género en culminación y carreras STEM", plano="asistencia",
         que_mide="Índice de paridad de género en la finalización de secundaria y en el acceso a educación "
                  "superior; porcentaje de mujeres entre los graduados de carreras STEM; paridad en el nivel "
                  "mínimo de matemática.",
         formula="Paridad = valor mujeres / valor varones (ajustado; 1 = paridad); mujeres graduadas STEM / "
                 "graduados STEM × 100. Unidad: índice y %.",
         fuente="UIS (CR.*.GPIA, GER.5T8.GPIA, FOSGP/FGP.5T8.F500600700, MATH.LOWERSEC.GPIA).",
         alerta="Índice de paridad fuera de 0,97-1,03 en la finalización (en cualquier dirección: también la "
                "desventaja masculina), o menos del 30 % de mujeres entre los graduados STEM.",
         alerta_base="referencia (UNESCO: banda de paridad 0,97-1,03; las mujeres son ≈ 35 % de los graduados "
                     "STEM en el mundo)",
         vacio="Los graduados por campo de estudio tienen huecos en África y Asia meridional."),
    dict(n=15, kpi="Segregación escolar (gestión pública vs. privada)", plano="insumo",
         que_mide="Grado en que estudiantes de distinto nivel socioeconómico asisten a escuelas distintas, y peso "
                  "de la matrícula privada por nivel. La participación privada sola no es segregación: importa la "
                  "composición social de cada sector.",
         formula="Índice de disimilitud de Duncan D = ½ Σ |pᵢ/P − nᵢ/N| (p = estudiantes del cuartil más pobre, n = "
                 "resto, por escuela) o índice de aislamiento; matrícula privada / matrícula total × 100. Unidad: "
                 "índice 0-1 y %.",
         fuente="OCDE-PISA (índices de aislamiento/segregación con microdatos); UIS (ETOIP.*.PR); ministerio "
                "(censo escolar nominal con nivel socioeconómico).",
         alerta="Índice de disimilitud mayor a 0,5, o brecha de nivel socioeconómico entre sector público y "
                "privado mayor a 1 desvío estándar del ESCS.",
         alerta_base="referencia (convención de Massey y Denton: 0,3-0,6 segregación moderada, > 0,6 alta) + "
                     "criterio para el corte de 0,5",
         vacio="El índice de segregación no se publica por API: se calcula con microdatos de PISA o del censo "
               "escolar."),
    # ===== Eje 4. Docencia y tiempo escolar
    dict(n=16, kpi="% de docentes con título habilitante y selectividad de ingreso", plano="insumo",
         que_mide="Porcentaje de docentes con la calificación profesional mínima exigida en el país (ODS 4.c.1) y "
                  "con la calificación académica mínima; selectividad: posición de los ingresantes a formación "
                  "docente en la distribución de puntajes de egreso de secundaria o de admisión.",
         formula="Docentes con título pedagógico habilitante / docentes × 100; selectividad = % de ingresantes a "
                 "profesorado provenientes del tercio superior de rendimiento. Unidad: %.",
         fuente="UIS (TRTP, QUTPIS6; ODS 4.c.1); OCDE-TALIS y PISA (aspiración docente); ministerio (admisión a "
                "formación docente).",
         alerta="Menos del 80 % de docentes con título habilitante, o ingreso a la formación docente sin "
                "requisito de rendimiento previo.",
         alerta_base="criterio (la definición de 'calificado' es nacional y no es comparable en exigencia)",
         vacio="La selectividad no tiene serie internacional; TALIS 2024 cubre 55 sistemas."),
    dict(n=17, kpi="Capacitación continua y evaluación formativa docente", plano="insumo",
         que_mide="Porcentaje de docentes que participó en desarrollo profesional en los últimos 12 meses (y "
                  "cuántas horas), y porcentaje que recibió observación de clase con devolución en el año.",
         formula="Docentes con desarrollo profesional en 12 meses / docentes × 100; docentes observados con "
                 "devolución / docentes × 100. Unidad: % y horas.",
         fuente="OCDE-TALIS 2018/2024; Banco Mundial, Global Education Policy Dashboard (observación y "
                "devolución); ministerio.",
         alerta="Menos del 50 % de los docentes con observación de clase y devolución en el último año, o "
                "capacitación desvinculada de la práctica de aula.",
         alerta_base="criterio",
         vacio="TALIS se publica por pregunta del cuestionario, sin serie anual; el GEPD cubre pocos países: sin "
               "variable descargada."),
    dict(n=18, kpi="Días y horas efectivas de clase por año (descontando paros/ausentismo)", plano="insumo",
         que_mide="Horas de instrucción previstas por la norma menos las perdidas por paros, cierres y ausentismo "
                  "docente; diferenciar calendario oficial de tiempo real de enseñanza.",
         formula="Horas efectivas = horas obligatorias previstas × (1 − % días perdidos por paros y cierres) × (1 − "
                 "% ausentismo docente en aula). Unidad: horas por año y días.",
         fuente="OCDE Education at a Glance (horas obligatorias); Banco Mundial, Service Delivery Indicators y "
                "GEPD (ausencia en aula en visita sin aviso); ministerio (calendario y paros).",
         alerta="Menos de 180 días efectivos o menos de 700 horas efectivas en primaria, o ausentismo docente en "
                "aula mayor al 15 %.",
         alerta_base="referencia (OCDE 2024: promedio de 804 horas obligatorias por año en primaria y 922 en "
                     "secundaria básica) + criterio para los cortes",
         vacio="Solo se descargan las horas previstas (países OCDE); días perdidos y ausentismo son dato nacional."),
    dict(n=19, kpi="Ratio alumno-docente y tamaño promedio de aula", plano="insumo",
         que_mide="Alumnos por docente en cada nivel (personas físicas) y alumnos por clase. El ratio incluye a "
                  "docentes fuera de aula; el tamaño de aula es lo que vive el alumno.",
         formula="Matrícula del nivel / docentes del nivel; alumnos / grupos-clase. Unidad: alumnos por docente "
                 "y por clase.",
         fuente="UIS (PTRHC); OCDE Education at a Glance (tamaño de clase); ministerio.",
         alerta="Más de 40 alumnos por docente en primaria, o aulas de más de 35 alumnos; también un ratio muy "
                "bajo (< 10) con aulas grandes indica docentes fuera del aula.",
         alerta_base="referencia (UNESCO/Educación para Todos y la Alianza Mundial para la Educación usan 40:1 "
                     "como máximo en primaria) + criterio para el tamaño de aula",
         vacio="El tamaño de aula solo lo publica la OCDE para sus miembros."),
    dict(n=20, kpi="Estabilidad y rotación de equipos directivos", plano="insumo",
         que_mide="Porcentaje de escuelas que cambiaron de director en los últimos 2 años y años de antigüedad "
                  "del director en la escuela; forma de acceso al cargo (concurso vs. designación).",
         formula="Escuelas con cambio de director en 2 años / escuelas × 100; mediana de años del director en la "
                 "escuela. Unidad: % y años.",
         fuente="OCDE-TALIS (cuestionario de directores); ministerio (padrón de cargos directivos).",
         alerta="Más del 30 % de las escuelas con cambio de director en 2 años, o más de un tercio de los cargos "
                "directivos cubiertos de forma interina.",
         alerta_base="criterio",
         vacio="Sin serie internacional: TALIS da antigüedad del director solo en los sistemas participantes."),
    # ===== Eje 5. Infraestructura y tecnología
    dict(n=21, kpi="% de escuelas con servicios básicos (agua, saneamiento, energía, climatización)", plano="insumo",
         que_mide="Porcentaje de escuelas con electricidad, agua potable básica, sanitarios básicos separados por "
                  "sexo y lavado de manos (ODS 4.a.1); climatización adecuada según la zona.",
         formula="Escuelas con el servicio / escuelas × 100, por nivel; piso = mínimo de los cuatro servicios. "
                 "Unidad: %.",
         fuente="UIS (SCHBSP, ODS 4.a.1); OMS/UNICEF JMP (WASH en escuelas); ministerio (relevamiento de "
                "infraestructura).",
         alerta="Menos del 90 % de las escuelas primarias con agua o saneamiento básicos, o cualquier nivel sin "
                "electricidad universal.",
         alerta_base="criterio (el ODS 4.a.1 apunta a la cobertura universal)",
         vacio="La climatización no tiene indicador internacional; los países de ingreso alto suelen no informar "
               "(se asume 100 %)."),
    dict(n=22, kpi="Dotación de laboratorios, bibliotecas y talleres técnicos", plano="insumo",
         que_mide="Porcentaje de escuelas secundarias con laboratorio de ciencias funcional, biblioteca y, en ETP, "
                  "talleres equipados; percepción del director de falta de material que limita la enseñanza.",
         formula="Escuelas con el espacio equipado / escuelas del nivel × 100; índice PISA de escasez de material "
                 "educativo (EDUSHORT). Unidad: % e índice.",
         fuente="Ministerio (censo de infraestructura escolar); OCDE-PISA (cuestionario de escuela); IEA-TIMSS "
                "(recursos para ciencias).",
         alerta="Más del 30 % de los estudiantes en escuelas cuyo director dice que la falta de material limita "
                "la enseñanza, o menos de la mitad de las secundarias con laboratorio.",
         alerta_base="criterio",
         vacio="Sin serie internacional por API: microdatos de PISA/TIMSS o censo escolar."),
    dict(n=23, kpi="Conectividad a internet de banda ancha apta para uso pedagógico", plano="insumo",
         que_mide="Porcentaje de escuelas con internet para uso pedagógico (ODS 4.a.1) y, donde hay medición, con "
                  "velocidad suficiente para el uso simultáneo en clase.",
         formula="Escuelas con internet pedagógico / escuelas × 100; escuelas con ≥ 20 Mbps (o ≥ 50 kbps por "
                 "alumno en escuelas de más de 400) / escuelas × 100. Unidad: % y Mbps.",
         fuente="UIS (SCHBSP.*.WINTERN); UNICEF-UIT Giga (mapa de conectividad escolar); ministerio / regulador.",
         alerta="Menos del 50 % de las escuelas primarias con internet pedagógico, o conexiones por debajo de 20 "
                "Mbps por escuela.",
         alerta_base="referencia (UIT y Enviado de Tecnología de la ONU, metas de conectividad escolar "
                     "significativa a 2030: 20 Mbps por escuela o 50 kbps por alumno) + criterio para el 50 %",
         vacio="El UIS registra acceso, no velocidad; Giga mide velocidad pero no tiene serie histórica por país."),
    dict(n=24, kpi="Acceso a dispositivos por alumno e integración real en el aula", plano="insumo",
         que_mide="Porcentaje de escuelas con computadoras para uso pedagógico, dispositivos por alumno y "
                  "frecuencia de uso pedagógico (no solo existencia).",
         formula="Escuelas con computadoras pedagógicas / escuelas × 100; dispositivos funcionando / matrícula; % "
                 "de estudiantes que usan dispositivos en clase al menos una vez por semana. Unidad: %, ratio.",
         fuente="UIS (SCHBSP.*.WCOMPUT); OCDE-PISA (computadoras por alumno, uso en clase); IEA-ICILS.",
         alerta="Menos de 1 dispositivo cada 5 alumnos, o equipamiento con uso semanal en clase inferior al 30 %.",
         alerta_base="criterio",
         vacio="Dispositivos por alumno y uso real solo en PISA/ICILS (microdatos)."),
    dict(n=25, kpi="Existencia de sistema nominal de seguimiento (EMIS)", plano="institucional",
         que_mide="Existencia de un sistema de información con identificador único por alumno, docente y escuela "
                  "que siga trayectorias (inscripción, asistencia, calificaciones, pase, egreso) en tiempo real, y "
                  "su uso para alertas tempranas de abandono.",
         formula="Escala de madurez 1-4 (latente, emergente, establecido, avanzado) de SABER-EMIS; % de la "
                 "matrícula con identificador único. Unidad: nivel y %.",
         fuente="Banco Mundial (SABER-EMIS); UNESCO-IIPE; ministerio.",
         alerta="Sin identificador único por alumno, cobertura nominal menor al 90 % de la matrícula, o datos que "
                "se publican con más de un año de rezago.",
         alerta_base="criterio",
         vacio="SABER-EMIS cubrió pocos países entre 2015 y 2017 y no se actualiza: se releva caso por caso."),
    # ===== Eje 6. Pertinencia, clima y gobernanza
    dict(n=26, kpi="Cobertura y equipamiento de educación técnico-profesional (ETP) / dual", plano="asistencia",
         que_mide="Porcentaje de la matrícula de secundaria en programas técnico-profesionales, jóvenes de 15-24 "
                  "años en ETP (ODS 4.3.3) y porcentaje de alumnos de ETP en programas que combinan escuela y "
                  "empresa.",
         formula="Matrícula ETP / matrícula del nivel × 100; alumnos en programas duales / alumnos de ETP × 100. "
                 "Unidad: %.",
         fuente="UIS (GTVP, EV1524P); OCDE Education at a Glance (programas escuela-trabajo); ministerio / "
                "instituto nacional de educación técnica.",
         alerta="ETP sin componente en empresa (menos del 10 % de sus alumnos en programas duales), o matrícula "
                "técnica concentrada en especialidades sin demanda local.",
         alerta_base="criterio (la proporción adecuada de ETP depende de la estructura productiva)",
         vacio="El equipamiento de talleres no tiene serie internacional; la modalidad dual solo en la OCDE."),
    dict(n=27, kpi="Clima escolar, seguridad y prevalencia de bullying", plano="insumo",
         que_mide="Porcentaje de estudiantes que sufrieron acoso escolar en los últimos 12 meses (ODS 4.a.2), "
                  "índices de clima disciplinario y sentido de pertenencia, y ataques contra la educación (ODS "
                  "4.a.3).",
         formula="Estudiantes que reportan acoso / estudiantes encuestados × 100; número de ataques contra "
                 "estudiantes, personal e instituciones. Unidad: % y número.",
         fuente="UIS (ODS 4.a.2 y 4.a.3); OMS-GSHS, HBSC; OCDE-PISA (clima disciplinario); GCPEA (ataques).",
         alerta="Más del 30 % de los estudiantes víctimas de acoso en el último año, o cualquier ataque armado "
                "contra escuelas.",
         alerta_base="referencia (UNESCO 2019, 'Behind the numbers': casi 1 de cada 3 estudiantes sufrió acoso "
                     "en el último mes)",
         vacio="La serie de acoso del UIS vía Banco Mundial llega a 2018 y mezcla encuestas con preguntas distintas."),
    dict(n=28, kpi="Cobertura de alimentación escolar y equipos de apoyo psicopedagógico", plano="insumo",
         que_mide="Porcentaje de alumnos de primaria que reciben al menos una comida escolar diaria (y en el "
                  "quintil más pobre), y alumnos por psicólogo, psicopedagogo o trabajador social escolar.",
         formula="Beneficiarios de alimentación escolar / matrícula × 100; matrícula / profesionales de apoyo. "
                 "Unidad: % y alumnos por profesional.",
         fuente="PMA (State of School Feeding Worldwide), Global Child Nutrition Foundation (encuesta global de "
                "programas de alimentación escolar); ministerio.",
         alerta="Menos del 50 % de cobertura en el quintil más pobre, o más de 1.000 alumnos por profesional de "
                "apoyo.",
         alerta_base="referencia (la Asociación Nacional de Psicólogos Escolares de EE. UU. recomienda 1 cada 500 "
                     "alumnos) + criterio para los cortes",
         vacio="Sin API: el PMA publica cobertura por país en informes; los equipos de apoyo son dato ministerial."),
    dict(n=29, kpi="Periodicidad, transparencia e independencia de evaluaciones nacionales", plano="institucional",
         que_mide="Si el país aplica evaluaciones de aprendizaje representativas en 2.º-3.er grado, fin de "
                  "primaria y fin de secundaria básica, con qué periodicidad, si publica resultados y microdatos, "
                  "y si las conduce un organismo con autonomía técnica.",
         formula="Evaluaciones nacionales aplicadas en el año (0-5) y en los últimos 4 años; publicación de "
                 "resultados y microdatos (1/0); organismo evaluador autónomo por ley (1/0). Unidad: número e "
                 "índice.",
         fuente="UIS (administración de evaluaciones, ODS 4.1.1); Banco Mundial (SABER-Student Assessment); "
                "ministerio / agencia evaluadora.",
         alerta="Ninguna evaluación nacional de fin de primaria en los últimos 4 años, resultados no publicados o "
                "agencia evaluadora dependiente del ministro.",
         alerta_base="criterio",
         vacio="La autonomía y la publicación de microdatos se relevan caso por caso; el UIS solo informa si se "
               "aplicó."),
    dict(n=30, kpi="Continuidad de políticas educativas más allá de cambios de gobierno", plano="institucional",
         que_mide="Rotación de ministros de educación, duración de leyes y planes educativos, y si las reformas "
                  "estructurales (currículo, carrera docente, evaluación) sobreviven al cambio de partido de "
                  "gobierno.",
         formula="Ministros de educación por década; años de vigencia de la ley/plan educativo; % de programas "
                 "nacionales continuados tras la alternancia. Unidad: número, años y %.",
         fuente="UNESCO-IIPE Planipolis (planes sectoriales); WhoGov (Nyrup y Bramwell, gabinetes); boletines "
                "oficiales del país.",
         alerta="Más de 3 ministros de educación en 5 años, o reemplazo de la estructura curricular o del sistema "
                "de evaluación con cada gobierno.",
         alerta_base="criterio",
         vacio="Sin serie armonizada: se releva con fuentes de gabinetes y normativa del país."),
]

# ---------------------------------------------------------------------------
# Salidas
# ---------------------------------------------------------------------------
FUENTES = {"UIS": "UNESCO UIS", "BM": "Banco Mundial", "OCDE": "OCDE (Education at a Glance)"}


def _lista(x):
    return ", ".join(str(k) for k in x)


def tabla_variables(cobertura, panel_cols):
    filas = []
    for v in VARIABLES_DESCARGA:
        c = cobertura.loc[v["columna"]] if v["columna"] in cobertura.index else None
        filas.append({
            "kpi": _lista(v["kpi"]), "variable": v["columna"], "origen": "descarga nueva",
            "fuente": FUENTES[v["fuente"]], "codigo": v["codigo"],
            "filtro": "; ".join(f"{k}={w}" for k, w in (v.get("filtro") or {}).items()),
            "tabla": f"hecho_pais_edu_{v['tabla']}", "unidad": v["unidad"], "sentido": v["sentido"],
            "plano": v["plano"], "descripcion": v["descripcion"],
            "paises_con_dato": None if c is None else c.paises_con_dato,
            "primer_anio": None if c is None else c.primer_anio,
            "ultimo_anio": None if c is None else c.ultimo_anio,
            "paises_dato_reciente": None if c is None else c.paises_dato_reciente,
        })
    for col, (kpis, origen) in EXISTENTES.items():
        filas.append({"kpi": _lista(kpis), "variable": col, "origen": f"ya en el proyecto: {origen}",
                      "descripcion": "" if col in panel_cols else "AVISO: no está en el panel"})
    for concepto, (kpis, origen) in OTROS_HILOS.items():
        filas.append({"kpi": _lista(kpis), "variable": concepto, "origen": f"otro paso: {origen}"})
    for col, (kpis, unidad, sentido, formula) in DERIVADAS.items():
        filas.append({"kpi": _lista(kpis), "variable": col, "origen": "calculada (vista v_pais_educacion_sistema)",
                      "unidad": unidad, "sentido": sentido, "descripcion": formula})
    t = pd.DataFrame(filas)
    t["_k"] = t.kpi.str.split(",").str[0].astype(int)
    return t.sort_values(["_k", "origen", "variable"], kind="stable").drop(columns="_k")


def tabla_kpis(variables):
    filas = []
    for k in KPIS:
        n = k["n"]
        vars_k = variables[variables.kpi.str.split(", ").apply(lambda ks: str(n) in ks)]
        filas.append({
            "kpi": n, "eje": EJES[EJE_KPI[n]], "nombre": k["kpi"], "plano": k["plano"],
            "que_mide": k["que_mide"], "formula_unidad": k["formula"], "fuente_oficial": k["fuente"],
            "alerta_roja": k["alerta"], "base_alerta": k["alerta_base"],
            "variables": ", ".join(vars_k.variable), "n_variables": len(vars_k),
            "n_nuevas": int((vars_k.origen == "descarga nueva").sum()), "vacios_de_datos": k["vacio"],
        })
    return pd.DataFrame(filas)


def _celda(texto):
    return str(texto).replace("|", "\\|").replace("\n", " ")


def escribir_matriz(carpeta, cobertura, panel_cols):
    carpeta = Path(carpeta)
    variables = tabla_variables(cobertura, panel_cols)
    kpis = tabla_kpis(variables)
    variables.to_csv(carpeta / "variables_kpi.csv", index=False)
    kpis.to_csv(carpeta / "matriz_maestra_30_kpi.csv", index=False)
    with pd.ExcelWriter(carpeta / "matriz_maestra_30_kpi.xlsx", engine="openpyxl") as x:
        kpis.to_excel(x, sheet_name="Matriz_30_KPI", index=False)
        variables.to_excel(x, sheet_name="Variables", index=False)
        pd.DataFrame({
            "rotulo": ["aprendizaje", "asistencia", "insumo", "institucional", "referencia", "criterio"],
            "significado": ["lo que los estudiantes saben y pueden hacer (pruebas, competencias)",
                            "estar inscripto, asistir, avanzar o terminar (no prueba aprendizaje)",
                            "condiciones para enseñar (docentes, tiempo, infraestructura, tecnología)",
                            "reglas, sistemas de información, evaluación y continuidad de políticas",
                            "señal de alerta basada en un umbral o promedio publicado por un organismo",
                            "señal de alerta por criterio técnico de esta matriz (sin umbral oficial)"]}
        ).to_excel(x, sheet_name="Rotulos", index=False)
        for hoja in x.sheets.values():
            for col in hoja.columns:
                hoja.column_dimensions[col[0].column_letter].width = min(
                    60, max(10, max(len(str(c.value or "")) for c in col[:40]) * 0.9))
            hoja.freeze_panes = "B2"

    md = ["# Matriz de 30 KPI de calidad, equidad y capacidad del sistema educativo", "",
          "Archivo generado por `educacion_sistema/extraer_educacion_sistema.py` desde `matriz_educacion.py` "
          "(no editar a mano). Sin PIB, inflación ni presupuestos agregados. Cada KPI está marcado como "
          "**aprendizaje** (lo que se sabe), **asistencia** (estar, avanzar o terminar), **insumo** o "
          "**institucional**; la señal de alerta dice si se apoya en una referencia publicada o en criterio "
          "técnico.", ""]
    for eje, nombre in EJES.items():
        md += [f"## {eje}. {nombre}", "",
               "| # | KPI | Qué mide realmente (indicador operativo) | Fórmula / Unidad | Fuente oficial de referencia | "
               "Señal de alerta roja |", "|---|---|---|---|---|---|"]
        for _, r in kpis[kpis.eje == nombre].iterrows():
            md.append(f"| {r.kpi} | {_celda(r.nombre)} *({r.plano})* | {_celda(r.que_mide)} | "
                      f"{_celda(r.formula_unidad)} | {_celda(r.fuente_oficial)} | {_celda(r.alerta_roja)} "
                      f"*Base: {_celda(r.base_alerta)}.* |")
        md.append("")
    md += ["## Datos en la base", "",
           f"- {(variables.origen == 'descarga nueva').sum()} variables nuevas (UIS, Banco Mundial, OCDE) en 6 tablas "
           f"`hecho_pais_edu_*`, {variables.origen.str.startswith('ya en').sum()} que el proyecto ya tenía, "
           f"{variables.origen.str.startswith('calculada').sum()} calculadas en la vista `v_pais_educacion_sistema`.",
           "- Detalle por variable (código, plano, países con dato, primer y último año): `variables_kpi.csv` y la "
           "hoja *Variables* de `matriz_maestra_30_kpi.xlsx`.",
           "- Cómo se actualiza: `python educacion_sistema/extraer_educacion_sistema.py` (desde `etl/`); después "
           "`paso3_dimensiones_nuevas.py` (panel) y `modelo_unificado/construir_master.py` (base). La rutina "
           "mensual lo hace sola.", "",
           "| KPI | Variables en la base (nuevas) | Vacío de datos |", "|---|---|---|"]
    for _, r in kpis.iterrows():
        md.append(f"| {r.kpi}. {_celda(r.nombre)} | {r.n_variables} ({r.n_nuevas}) | {_celda(r.vacios_de_datos)} |")
    (carpeta / "MATRIZ_30_KPI_EDUCACION.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"   -> matriz: {len(kpis)} KPI, {len(variables)} filas de variables "
          f"(MATRIZ_30_KPI_EDUCACION.md, matriz_maestra_30_kpi.csv/.xlsx, variables_kpi.csv)")
