"""
CHEQUEO DE FUENTES: prueba si cada fuente que se renueva todos los meses sigue respondiendo.

No necesita a Claude: es Python puro. Lo llama actualizar_mensual.py y también se puede correr solo:
    python chequear_fuentes.py

Para cada fuente hace un pedido corto (solo lee el comienzo de la respuesta) y la clasifica:
  - ok                      respondió bien
  - bloqueada_por_la_red    el proxy del entorno no deja salir (hay que habilitar el dominio);
                            no es culpa de la fuente
  - no_existe_mas           la dirección da 404 o 410, o una página web en vez de datos: el archivo
                            o la API se movió o se dio de baja
  - bloqueada_por_el_sitio  el sitio rechaza el acceso desde fuera de Argentina o desde la nube
                            (geobloqueo, Cloudflare); la serie sigue existiendo
  - no_responde             error 5xx, rechazo (403) o sin respuesta: puede ser temporal

Una fuente se marca como POSIBLEMENTE DISCONTINUADA si da "no_existe_mas", o si da "no_responde"
dos meses seguidos. El historial queda en actualizaciones/estado_fuentes.csv.

Las fuentes fijas (censos, COW/DESTA/ATOP, electorAr, CEP, MiPyME 2024, Factbook, BM Subnational
Population) no se chequean:
ya están bajadas y no cambian.
"""

import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests

ETL = Path(__file__).resolve().parent
for carpeta in ("", "argentina_provincias", "latam_subnacional", "maestros", "modelo_unificado"):
    sys.path.insert(0, str(ETL / carpeta))

import construir_master as mu  # noqa: E402
import crear_maestros as ma  # noqa: E402
import extraer_argentina_provincias as ar  # noqa: E402
import extraer_latam_subnacional as la  # noqa: E402
import paso2_distribucion_precios_bienestar as p2  # noqa: E402
from paso1_extraer_banco_mundial import URL_BASE  # noqa: E402
from metro_ciudades import extraer_metro as me  # noqa: E402
from datos_demograficos import extraer_datos_demograficos as dd  # noqa: E402
from demografia_poblacional import extraer_demografia_poblacional as dp  # noqa: E402
from salud_epidemiologica import extraer_salud_epidemiologica as se  # noqa: E402
from estado_derecho import extraer_estado_derecho as ed  # noqa: E402
from macroeconomia import extraer_macroeconomia as mac  # noqa: E402
from desarrollo_urbano import extraer_desarrollo_urbano as du  # noqa: E402
from agroecologia import extraer_agroecologia as agro  # noqa: E402
from industria_manufactura import extraer_industria as ind  # noqa: E402
from educacion_sistema import extraer_educacion_sistema as edu  # noqa: E402
from suicidio_estandarizado import extraer_suicidio_estandarizado as su  # noqa: E402

HISTORIAL = ETL / "actualizaciones" / "estado_fuentes.csv"
# Páginas de bloqueo del propio sitio (geobloqueo o antibots): la serie sigue existiendo.
MARCAS_BLOQUEO_DEL_SITIO = (b"cloudflare", b"desde tu ubicaci", b"attention required")
CA_SALUD = ETL / "argentina_provincias" / "crudos" / "certificados_salud.pem"


def fuentes():
    """(nombre, script, urls candidatas, opciones). Las URLs salen de los mismos scripts."""
    salud = {"verify": str(CA_SALUD)} if CA_SALUD.exists() else {}
    eph = [ar.URL_EPH.rsplit("/", 1)[0] + "/" + v.format(t=t, o=ar.ORDINAL[t], anio=a)
           for a in (datetime.now().year, datetime.now().year - 1) for t in (1, 2, 3, 4)
           for v in ar.URL_EPH_VARIANTES]
    cckp = ar.URL_CCKP.format(codigos=f"ARG.{next(iter(ar.CODIGO_CCKP.values()))}")
    return [
        ("Banco Mundial API (indicadores)", "paso1", [f"{URL_BASE}/country/ARG/indicator/SP.POP.TOTL?format=json"], {}),
        ("Banco Mundial Food Prices for Nutrition", "paso2", [f"{URL_BASE}/sources/88?format=json"], {}),
        ("ILOSTAT salario promedio", "paso2", [p2.URL_ILOSTAT], {"headers": p2.CABECERAS}),
        ("World Happiness Report", "paso2", [p2.URL_FELICIDAD], {}),
        ("OMS GHO suicidio estandarizado (MH_12)", "suicidio", [f"{su.URL_BASE}/MH_12?$top=1"], {}),
        ("OMS GHO tablas de vida (LIFE_0000000031)", "demografia_poblacional",
         [f"{dp.URL_OMS}/LIFE_0000000031?$top=1"], {}),
        ("Banco Mundial SPI (censos y registro civil)", "demografia_poblacional",
         [f"{dp.URL_BM}/country/ARG/indicator/SPI.D4.1.1.POPU?format=json&source=83"], {}),
        ("OWID / ONU WPP edad mediana", "demografia_poblacional", [dp.URL_OWID.format(slug="median-age")], {}),
        ("OIT tasa de actividad por edad (modelada)", "demografia_poblacional",
         [f"{dp.URL_OIT}?id=EAP_2WAP_SEX_AGE_RT_A&ref_area=ARG&type=code&format=.csv"], {"headers": dp.NAVEGADOR}),
        ("ONU WPP 2024 archivos completos (variantes de proyección)", "demografia_poblacional",
         [dp.URL_WPP.format(archivo="OtherVariants")], {"headers": dp.NAVEGADOR}),
        ("Eurostat edad de emancipación (yth_demo_030)", "demografia_poblacional",
         [dp.URL_EUROSTAT.format(codigo="yth_demo_030") + "?format=SDMX-CSV&startPeriod=2023"], {}),
        ("OMS GHO RSI / SPAR (SDGIHR2021)", "salud_epidemiologica", [f"{se.URL_OMS}/SDGIHR2021?$top=1"], {}),
        ("V-Dem v16 (vdemdata en GitHub)", "estado_derecho", [ed.URL_VDEM], {}),
        ("Banco Mundial Doing Business: cumplimiento de contratos (ENF.CONT.DURS.DY)", "estado_derecho",
         [f"{ed.URL_BM}/country/ARG/indicator/ENF.CONT.DURS.DY?format=json&source=1"], {}),
        ("OWID / World Prison Brief presos sin condena", "estado_derecho",
         [ed.URL_OWID.format(slug="share-of-prisoners-that-are-pre-trial-detainees")], {}),
        ("FMI World Economic Outlook (api.imf.org)", "macroeconomia",
         [mac.URL_FMI.format(flujo="IMF.RES,WEO", clave="ARG.NGAP_NPGDP+GGXWDG_NGDP.A") + "?detail=dataonly"],
         {"headers": mac.CSV_SDMX}),
        ("FMI Financial Soundness Indicators (FSIBSIS)", "macroeconomia",
         [mac.URL_FMI.format(flujo="IMF.STA,FSIBSIS", clave="ARG.S12CFSI.NPF4_XDC.A") + "?detail=dataonly"],
         {"headers": mac.CSV_SDMX}),
        ("OCDE IPC subyacente (DF_PRICES_ALL)", "macroeconomia",
         [mac.URL_OCDE.format(codigo="OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,1.0/USA.M.N.CPI.IX._TXCP01_NRG.N._Z")
          + "?startPeriod=2025-01&format=csvfile"], {}),
        ("Banco Mundial IDS amortizaciones (fuente 6)", "macroeconomia",
         ["https://api.worldbank.org/v2/sources/6/country/ARG/series/DT.AMT.DPPG.CD/counterpart-area/WLD/time/YR2023"
          "?format=json"], {}),
        ("OWID / Penn World Table PTF", "macroeconomia", [mac.URL_OWID.format(slug="total-factor-productivity")], {}),
        ("Banco Mundial Doing Business: permisos de construcción (IC.CNST.PRMT.TM.DY)", "desarrollo_urbano",
         [f"{du.URL_BM}/country/ARG/indicator/IC.CNST.PRMT.TM.DY?format=json&source=1"], {}),
        ("OWID / ONU ODS 11.2.1 acceso al transporte público", "desarrollo_urbano",
         [du.URL_OWID.format(slug="share-of-city-residents-with-convenient-access-to-public-transport")], {}),
        ("Eurostat hacinamiento en ciudades (ilc_lvho05d)", "desarrollo_urbano",
         [du.URL_EUROSTAT.format(dataset="ilc_lvho05d") + "?geo=ES&deg_urb=DEG1&sinceTimePeriod=2023"], {}),
        ("OWID / FAOSTAT plaguicidas por hectárea de cultivo", "agroecologia",
         [agro.URL_OWID.format(slug="pesticide-use-per-hectare-of-cropland")], {}),
        ("OCDE indicadores agroambientales (balance de N por ha)", "agroecologia",
         [agro.URL_OCDE.format(flujo="OECD.TAD.ARP,DSD_AGRI_ENV@DF_AEI,", clave="FRA.A.B0_H.....")
          + "?startPeriod=2020&format=csvfile"], {}),
        ("OCDE apoyo a la agricultura (GSSE conocimiento)", "agroecologia",
         [agro.URL_OCDE.format(flujo="OECD.TAD.ARP,DSD_AGR_POLIND@DF_MONEVA,", clave="BRA.A.GSSEH...")
          + "?startPeriod=2022&format=csvfile"], {}),
        ("Eurostat edad de los jefes de explotación (ef_m_farmang)", "agroecologia",
         [agro.URL_EUROSTAT.format(dataset="ef_m_farmang") + "?geo=ES&age=Y_GE65&sex=T&unit=HLD&so_eur=TOTAL"
          "&uaarea=TOTAL&statinfo=TOTAL"], {}),
        ("Banco Mundial valor agregado manufacturero (NV.IND.MANF.KD)", "industria_manufactura",
         [f"{ind.URL_BM}/country/ARG/indicator/NV.IND.MANF.KD?format=json"], {}),
        ("OCDE TiVA contenido nacional de las exportaciones manufactureras", "industria_manufactura",
         [ind.URL_OCDE.format(base="sti-public", flujo="OECD.STI.PIE,DSD_TIVA_MAINSH@DF_MAINSH,1.2",
                              clave="EXGR_DVA.ARG.C.W.PT_EXGR.A") + "?startPeriod=2018&format=csvfile"], {}),
        ("OCDE MSTI gasto empresarial en I+D (BERD)", "industria_manufactura",
         [ind.URL_OCDE.format(base="public", flujo="OECD.STI.STP,DSD_MSTI@DF_MSTI,", clave="ESP.A.B.PT_B1GQ..")
          + "?startPeriod=2020&format=csvfile"], {}),
        ("UN Comtrade importaciones de semiconductores (SA 8541-8542)", "industria_manufactura",
         [ind.URL_COMTRADE + "?period=2022&reporterCode=32&cmdCode=8541,8542&flowCode=M&partnerCode=0"], {}),
        ("Eurostat utilización de la capacidad industrial (ei_bsin_q_r2)", "industria_manufactura",
         [ind.URL_EUROSTAT.format(dataset="ei_bsin_q_r2") + "?geo=ES&indic=BS-ICU-PC&s_adj=NSA&sinceTimePeriod=2024-Q1"],
         {}),
        ("OIT empleo en la manufactura por ocupación", "industria_manufactura",
         [ind.URL_OIT + "?id=EMP_TEMP_ECO_OCU_NB_A&ref_area=ARG&timefrom=2020&format=.csv"], {}),
        ("OWID / IFR robots industriales instalados", "industria_manufactura",
         [ind.URL_OWID.format(slug="annual-industrial-robots-installed")], {}),
        ("UIS finalización de la secundaria alta (CR.3, ODS 4.1.2)", "educacion_sistema",
         [edu.URL_UIS + "?indicator=CR.3&geoUnit=ARG&start=2020"], {}),
        ("OCDE Education at a Glance: tamaño de clase", "educacion_sistema",
         [edu.URL_OCDE.format(flujo="OECD.EDU.IMEP,DSD_EAG_UOE_NON_FIN_PERS@DF_UOE_NF_PERS_CLS,1.1")
          + "?startPeriod=2022&format=csvfile"], {}),
        ("Banco Mundial EdStats: pobreza de aprendizaje (SE.LPV.PRIM)", "educacion_sistema",
         [f"{edu.URL_BM}/country/ARG/indicator/SE.LPV.PRIM?format=json&source=12"], {}),
        ("OWID / ONU ODS 16.3.2 detenidos sin condena", "estado_derecho",
         [ed.URL_OWID.format(slug="unsentenced-detainees-as-proportion-of-prison-population")], {}),
        ("World Justice Project Rule of Law Index", "estado_derecho",
         [ed.URL_WJP.format(anio=a) for a in (datetime.now().year + 1, datetime.now().year, datetime.now().year - 1)],
         {"headers": ed.NAVEGADOR}),
        ("ONU OHCHR ratificaciones de tratados", "estado_derecho", [ed.URL_OHCHR + "GetRatifications"], {}),
        ("CIADI casos (Banco Mundial)", "estado_derecho", [ed.URL_CIADI], {}),
        ("OMS GHO HALE (WHOSIS_000002)", "salud_epidemiologica", [f"{se.URL_OMS}/WHOSIS_000002?$top=1"], {}),
        ("Banco Mundial mortalidad materna (SH.STA.MMRT)", "salud_epidemiologica",
         [f"{se.URL_BM}/country/ARG/indicator/SH.STA.MMRT?format=json"], {}),
        ("OIT lesiones ocupacionales mortales (ODS 8.8.1)", "salud_epidemiologica",
         [f"{se.URL_OIT}?id=SDG_F881_SEX_MIG_RT_A&ref_area=ARG&type=code&format=.csv"], {"headers": se.NAVEGADOR}),
        ("Wikipedia lista de metros del mundo", "metro", [me.URL_TABLA], {"headers": me.UA}),
        ("Banco Mundial PIP (ingreso medio de encuestas)", "demograficos",
         [f"{dd.URL_PIP}?country=ARG&year=2021&povline=3&ppp_version=2021&format=json"], {}),
        ("OIT afiliación sindical", "demograficos",
         [f"{dd.URL_OIT}?id=ILR_TUMT_NOC_RT_A&ref_area=ARG&type=code&format=.csv"], {"headers": dd.NAVEGADOR}),
        ("OMS farmacéuticos (HWF_0014)", "demograficos", [f"{dd.URL_OMS}/HWF_0014?$top=1"], {}),
        ("UN Comtrade (autos y celulares)", "demograficos", [dd.URL_COMTRADE_REPORTEROS], {"headers": dd.NAVEGADOR}),
        ("OWID / UCDP conflictos armados", "demograficos",
         [dd.URL_OWID.format(slug="number-of-armed-conflicts")], {}),
        ("Wikipedia multimillonarios por país (Forbes)", "demograficos", [dd.URL_WIKI_REVISION],
         {"headers": dd.UA_WIKI}),
        ("Wikidata SPARQL", "maestros", [ma.WIKIDATA + "?query=ASK%7B%7D&format=json"], {"headers": ma.CABECERA}),
        ("Banco Mundial países (es/en)", "maestros/modelo", [mu.URL_BM_PAISES], {}),
        ("Regiones M49 (lukes)", "modelo", [mu.URL_M49], {}),
        ("CEPAL VAB por provincia", "argentina", [ar.URL_CEPAL], {}),
        ("Energía petróleo por provincia", "argentina", [ar.URL_PETROLEO], {}),
        ("Energía gas por provincia", "argentina", [ar.URL_GAS], {}),
        ("MAGyP estimaciones agrícolas", "argentina", [ar.URL_MAGYP], {"method": "post", "data": {"Dataset": "Dataset"}}),
        ("MAGyP stock bovino", "argentina", [ar.URL_BOVINOS], {}),
        ("Argendata PBG per cápita", "argentina", [ar.URL_PBG_PC], {}),
        ("EOH pernoctes (turismo)", "argentina", [ar.URL_PERNOCTES], {}),
        ("EOH viajeros (turismo)", "argentina", [ar.URL_VIAJEROS], {}),
        ("CCKP temperatura", "argentina", [cckp], {}),
        ("INDEC proyecciones de población", "argentina", [ar.URL_PROYECCIONES], {}),
        ("HCDN diputados", "argentina", [ar.URL_DIPUTADOS], {}),
        ("Senado senadores", "argentina", [ar.URL_SENADORES], {}),
        ("Salud médicos (API)", "argentina",
         [ar.URL_SALUD_API.format(id="serie-de-profesionales-de-medicina")], salud),
        ("Salud vacuna triple viral", "argentina", [ar.URL_SRP], salud),
        ("OEDE empresas por rama", "argentina", [ar.URL_OEDE_RAMAS], {}),
        ("OEDE empresas por tamaño", "argentina", [ar.URL_OEDE_CUADROS], {}),
        ("OEDE remuneraciones", "argentina", [ar.URL_OEDE_SALARIOS], {}),
        ("OEDE empleo", "argentina", [ar.URL_OEDE_EMPLEO], {}),
        ("DNAP recaudación provincial", "argentina", [ar.URL_TOP], {}),
        ("DNAP alícuotas IIBB", "argentina", [ar.URL_ALICUOTAS_IIBB.format(anio=2025)], {}),
        ("INDEC canasta básica (CBA/CBT)", "argentina", [ar.URL_CBA_CBT], {}),
        ("Canastas regionales (holatam)", "argentina", [ar.URL_CANASTAS_REGIONALES], {}),
        ("INDEC EPH microdatos", "argentina", eph, {}),
        ("OCDE estadísticas regionales (SDMX)", "latam",
         [la.URL_OCDE.format(flujo="DSD_REG_DEMO@DF_POP_BROAD", clave="A.TL2.._Z.POP._T._T.PS", desde=2023)], {}),
        ("IBGE SIDRA (Brasil)", "latam",
         [la.URL_SIDRA.format(tabla=6579, variables="9324", periodos="last", clasif="")], {}),
        ("ANP petróleo por estado (Brasil)", "latam", [la.URL_ANP + "producao-petroleo-m3.csv"], {}),
        ("ANP gas por estado (Brasil)", "latam", [la.URL_ANP + "producao-gas-natural-1000m3.csv"], {}),
        *[(f"datos.gov.co {nombre} (Colombia)", "latam", [la.URL_DATOS_GOV_CO.format(id=i) + "?$limit=1"],
           {"headers": la.NAVEGADOR})
          for nombre, i in (("EVA agrícola 2006-2018", "2pnw-mmge"), ("EVA agrícola 2019+", "uejq-wxrr"),
                            ("ICA inventario bovino", "cea5-4ctf"), ("ANH crudo", "fdvb-hsrf"),
                            ("ANH gas", "5dux-bfvx"))],
    ]


def probar(urls, opciones):
    """Devuelve (estado, detalle). Con varias URLs alcanza con que una responda."""
    opciones = dict(opciones)
    metodo = opciones.pop("method", "get")
    peor = ("no_responde", "sin URL")
    for url in urls:
        try:
            with requests.request(metodo, url, stream=True, timeout=60, **opciones) as r:
                inicio = next(r.iter_content(8192), b"").lstrip().lower()
                es_pagina = "text/html" in r.headers.get("content-type", "") or inicio.startswith((b"<!doctype", b"<html"))
                if r.status_code < 400 and not es_pagina:
                    return "ok", str(r.status_code)
                if r.status_code < 400:  # muchos sitios responden 200 con una página de "no encontrado"
                    peor = ("no_existe_mas", f"{r.status_code} pero devuelve una página web en vez de datos")
                    continue
                if r.status_code == 403 and any(m in inicio for m in MARCAS_BLOQUEO_DEL_SITIO):
                    peor = ("bloqueada_por_el_sitio", "403: el sitio no deja entrar desde fuera de Argentina "
                                                      "o desde servidores en la nube")
                    continue
                estado = "no_existe_mas" if r.status_code in (404, 410) else "no_responde"
                peor = (estado, str(r.status_code))
        except requests.exceptions.ProxyError as error:
            peor = ("bloqueada_por_la_red", type(error).__name__)
        except requests.RequestException as error:
            peor = ("no_responde", type(error).__name__)
    return peor


def chequear(guardar=True):
    """Prueba todas las fuentes y devuelve (tabla de hoy, líneas de texto para el resumen)."""
    ahora = datetime.now().strftime("%Y-%m-%d %H:%M")
    filas = []
    for nombre, script, urls, opciones in fuentes():
        estado, detalle = probar(urls, opciones)
        filas.append({"fecha": ahora, "fuente": nombre, "script": script, "estado": estado,
                      "detalle": detalle, "url": urls[0]})
    hoy = pd.DataFrame(filas)

    # ¿Venía fallando la vez anterior?
    anterior = pd.read_csv(HISTORIAL) if HISTORIAL.exists() else pd.DataFrame(columns=hoy.columns)
    previo = anterior[anterior.fecha.str[:7] < ahora[:7]]  # última corrida de un mes anterior
    previo = previo[previo.fecha == previo.fecha.max()].set_index("fuente").estado if len(previo) else {}
    hoy["posible_discontinuada"] = [
        int(e == "no_existe_mas" or (e == "no_responde" and previo.get(f) in ("no_responde", "no_existe_mas")))
        for f, e in zip(hoy.fuente, hoy.estado)]
    if guardar:
        hoy.to_csv(HISTORIAL, mode="a", header=not HISTORIAL.exists(), index=False)

    total = len(hoy)
    disc = hoy[hoy.posible_discontinuada == 1]
    lineas = ["## Estado de las fuentes",
              f"- Respondieron {int((hoy.estado == 'ok').sum())} de {total} fuentes que se renuevan.",
              f"- **Posiblemente discontinuadas: {len(disc)} de {total} ({100 * len(disc) / total:.0f} %).**"]
    for etiqueta, estado in (("Posiblemente discontinuadas", None),
                             ("Bloqueadas por la red del entorno (habilitar el dominio)", "bloqueada_por_la_red"),
                             ("Bloqueadas por el propio sitio (no dejan entrar desde fuera de Argentina o desde la nube)",
                              "bloqueada_por_el_sitio"),
                             ("Sin respuesta este mes (puede ser temporal)", "no_responde")):
        sub = disc if estado is None else hoy[(hoy.estado == estado) & (hoy.posible_discontinuada == 0)]
        if len(sub):
            lineas.append(f"- {etiqueta}:")
            lineas += [f"  - {r.fuente} ({r.script}): {r.estado} {r.detalle}, {r.url}" for r in sub.itertuples()]
    return hoy, lineas


if __name__ == "__main__":
    _, texto = chequear(guardar="--sin-guardar" not in sys.argv)
    print("\n".join(texto))
