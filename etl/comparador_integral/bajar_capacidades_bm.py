"""
Capacidades sumables que la base absoluta todavía no tiene, para la pestaña "Pares" del comparador integral.

Baja del Banco Mundial (API v2, WDI) unos pocos indicadores en valores absolutos, que se pueden sumar
entre países: gasto militar, personal de las fuerzas armadas, exportaciones e importaciones de bienes y
servicios, inversión extranjera directa, fuerza laboral, exportaciones de alta tecnología y artículos
científicos. Escribe capacidades_bm.csv (iso3, anio, variable, valor) en esta carpeta; la fuente de cada variable
está en INDICADORES (el exportador la toma de acá).

Si el Banco Mundial no responde, deja el CSV anterior tal cual (el exportador lo usa igual) y avisa.

Uso:
    python etl/comparador_integral/bajar_capacidades_bm.py
"""
import json
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

import pandas as pd

CARPETA = Path(__file__).resolve().parent
SALIDA = CARPETA / "capacidades_bm.csv"
ANIO_DESDE = 2000

# variable del proyecto -> (código WDI, fuente para mostrar)
INDICADORES = {
    "gasto_militar_usd": ("MS.MIL.XPND.CD", "SIPRI vía Banco Mundial (WDI)"),
    "fuerzas_armadas_personal": ("MS.MIL.TOTL.P1", "IISS The Military Balance vía Banco Mundial (WDI)"),
    "exportaciones_bys_usd": ("NE.EXP.GNFS.CD", "Banco Mundial (WDI, cuentas nacionales)"),
    "importaciones_bys_usd": ("NE.IMP.GNFS.CD", "Banco Mundial (WDI, cuentas nacionales)"),
    "ied_entrada_usd": ("BX.KLT.DINV.CD.WD", "FMI (balanza de pagos) vía Banco Mundial (WDI)"),
    "fuerza_laboral_personas": ("SL.TLF.TOTL.IN", "OIT (estimaciones modeladas) vía Banco Mundial (WDI)"),
    "exportaciones_alta_tecnologia_usd": ("TX.VAL.TECH.CD", "UN Comtrade vía Banco Mundial (WDI)"),
    "articulos_cientificos": ("IP.JRN.ARTC.SC", "National Science Foundation vía Banco Mundial (WDI)"),
}


def bajar(codigo):
    url = (f"https://api.worldbank.org/v2/country/all/indicator/{codigo}"
           f"?format=json&per_page=20000&date={ANIO_DESDE}:{date.today().year}")
    for intento in range(4):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                j = json.load(r)
            if len(j) < 2 or not j[1]:
                raise ValueError(f"respuesta vacía: {str(j)[:200]}")
            return [{"iso3": x["countryiso3code"], "anio": int(x["date"]), "valor": x["value"]}
                    for x in j[1] if x["countryiso3code"] and x["value"] is not None]
        except Exception as e:   # red o API caída: reintentar con espera creciente
            if intento == 3:
                raise
            print(f"  {codigo}: {e}; reintento en {5 * 2 ** intento} s")
            time.sleep(5 * 2 ** intento)


def main():
    filas, fallas = [], []
    for var, (codigo, fuente) in INDICADORES.items():
        try:
            d = bajar(codigo)
        except Exception as e:
            fallas.append(f"{var} ({codigo}): {e}")
            continue
        for x in d:
            x["variable"] = var
        filas += d
        print(f"  {var}: {len(d)} datos, {len({x['iso3'] for x in d})} países y agregados")
    if fallas:
        print("No se pudo bajar:", *fallas, sep="\n  ")
        if not filas or not SALIDA.exists():
            sys.exit("Sin datos nuevos ni CSV anterior.")
        if SALIDA.exists():   # se completa lo que falló con el CSV anterior
            viejo = pd.read_csv(SALIDA)
            faltan = [v for v in INDICADORES if v not in {f["variable"] for f in filas}]
            filas += viejo[viejo.variable.isin(faltan)].to_dict("records")
    df = pd.DataFrame(filas).sort_values(["variable", "iso3", "anio"])
    df.to_csv(SALIDA, index=False)
    print(f"{SALIDA.name}: {len(df)} filas, {df.variable.nunique()} variables")


if __name__ == "__main__":
    main()
