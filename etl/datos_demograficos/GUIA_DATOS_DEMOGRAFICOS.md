# Datos demográficos y de bienestar (documento "demographics", diciembre 2026)

Este paso suma al proyecto las ideas del documento *demographics.docx*. Todas las tablas son
**por país y año** y se unen con el resto por **`iso3` + `anio`**.

## Qué pedía el documento y dónde quedó cada cosa

| Idea del documento | Dónde está | Variable(s) | Fuente |
|---|---|---|---|
| growth rate | **nuevo** `pais_demografia_anual.csv` y `pais_ingreso_crecimiento_anual.csv` | `crecimiento_poblacion_pct`, `crecimiento_pib_pct`, `crecimiento_pib_pc_pct`, `natalidad_x1000`, `mortalidad_general_x1000`, `fecundidad_hijos_por_mujer` | Banco Mundial |
| life expectancy | ya estaba (`esperanza_vida`, paso 1); **nuevo** por sexo | `esperanza_vida_hombres_anios`, `esperanza_vida_mujeres_anios` | Banco Mundial (ONU WPP) |
| child born to survive 5 years | **nuevo** | `mortalidad_menores_5_por_1000_nacidos`; en la vista: `supervivencia_hasta_los_5_pct` | Banco Mundial (UN IGME) |
| lifes longer | **nuevo** | `supervivencia_hasta_65_hombres_pct` / `_mujeres_pct`; en la vista: `esperanza_vida_ganada_desde_2000_anios` | Banco Mundial |
| children dying at lower age | ya estaba `mortalidad_infantil` (< 1 año); **nuevo** | `mortalidad_neonatal_por_1000_nacidos` (< 28 días) | Banco Mundial (UN IGME) |
| how many billionaires | **nuevo** `pais_multimillonarios_anual.csv` | `multimillonarios_forbes`; vista: `multimillonarios_por_10_millones_hab` | Forbes vía Wikipedia |
| ratio CEO / workforce (20 a 1 → 300 a 1) | **no se pudo**: ver abajo | | Economic Policy Institute |
| unions | **nuevo** `pais_sindicatos_anual.csv` | `afiliacion_sindical_pct`, `cobertura_negociacion_colectiva_pct`, `incumplimiento_libertad_sindical_0_10` | OIT (ILOSTAT) |
| gdp | ya estaba (`pib_usd`, `pib_pc_ppp`) | | Banco Mundial |
| average income | **nuevo** `pais_ingreso_crecimiento_anual.csv` | `ingreso_nacional_pc_atlas_usd`, `ingreso_nacional_pc_ppa`, `consumo_hogares_pc_usd_constantes_2015`, `ingreso_medio_encuesta_ppa_dia`, `ingreso_mediano_encuesta_ppa_dia` | Banco Mundial y PIP |
| consumer market for cars, phones | **nuevo** `pais_consumo_bienes_anual.csv` | `suscripciones_celular_x100_hab`, `importaciones_autos_usd/_unidades`, `importaciones_celulares_usd/_unidades`; vista: `autos_importados_x1000`, `celulares_importados_x100_hab` | UIT (Banco Mundial), UN Comtrade |
| kilómetros de subte | ya estaba: `metro_ciudades/` (ciudad, país y provincia) | `metro_km`, `metro_km_por_millon_hab` | Wikipedia |
| distancia promedio a una farmacia | **aproximación** `pais_farmacia_anual.csv` | `farmaceuticos_cada_10000_hab`, `farmaceuticos_total` | OMS |
| G7 percentage on global share | ya estaba: `pib_grupos/` | `pct_mundo_usd`, `pct_mundo_ppa` | Banco Mundial |
| quantity of wars | **nuevo** `pais_conflictos_anual.csv` | `n_conflictos_interestatales`, `_intraestatales`, `_extrasistemicos`, `_no_estatales`, `n_violencia_unilateral`, `muertes_conflictos_armados`; vista: `n_conflictos_estatales`, `muertes_conflictos_armados_x100k`, `es_anio_con_mas_de_1000_muertes_en_conflictos` | UCDP vía OWID |

## Cómo leer cada dato (lo que no es obvio)

- **Ingreso medio de las encuestas** (PIP): es el ingreso *o* consumo por persona y **por día**, en
  US$ PPA de 2021. `encuesta_mide` dice cuál de los dos es; `encuesta_cobertura` dice si es nacional
  o solo urbana (Argentina: la EPH es **urbana**). Solo hay dato los años con encuesta.
- **Ingreso nacional per cápita** (Atlas) es el PIB más lo que cobra el país del exterior, en US$;
  sirve para comparar niveles, no para ver el bolsillo de la gente (para eso, la encuesta).
- **Autos y celulares importados**: es lo que el país **compra del exterior**, no las ventas totales.
  En países que fabrican autos (Alemania, Japón, Brasil, Argentina) subestima el mercado. Los autos son
  la partida HS 8703 (autos de pasajeros); los celulares, la 851712 (hasta 2021) y 851713 + 851714
  (desde 2022). Antes de 2007 los celulares estaban mezclados con radios: la serie empieza en 2007.
  Las unidades solo están cuando el país las informa en "número de artículos". El último año tiene
  menos países porque Comtrade se completa con meses de atraso.
- **Sindicatos**: la OIT publica afiliación y cobertura hasta 2020 (no hay años más nuevos).
  El índice ODS 8.8.2 (2015 en adelante) va de 0 (pleno respeto a la libertad sindical) a 10 (peor).
- **Conflictos armados** (UCDP): un conflicto cuenta en el país **donde ocurre** (no en los que mandan
  tropas). Umbral: 25 muertes en el año. Tipos: interestatal (entre Estados), intraestatal (Estado
  contra un grupo armado), extrasistémico (colonial), no estatal (entre grupos, sin el Estado) y
  violencia unilateral (contra civiles). Para "guerra" en sentido estricto (1.000 muertes o más) usar
  `es_anio_con_mas_de_1000_muertes_en_conflictos`. Desde 1989.
- **Multimillonarios**: lista de Forbes por **ciudadanía**. Wikipedia solo muestra los dos últimos
  años (hoy 2025 y 2026); cada corrida mensual guarda los años nuevos sin borrar los anteriores, así
  que la serie crece sola.
- **Farmacéuticos**: no existe una fuente abierta de distancia a la farmacia por país. La densidad de
  farmacéuticos por 10.000 habitantes es la aproximación más cercana a "acceso a farmacias".

## Lo que no se pudo sumar

- **Relación sueldo CEO / trabajador**: la serie del documento (20 a 1 en 1965, ~300 a 1 hoy) es del
  Economic Policy Institute, solo para Estados Unidos. `www.epi.org` y `files.epi.org` están
  bloqueados en la red del entorno. Para sumarla: habilitar esos dominios (Network access) y agregar
  un paso que lea la tabla de su informe anual "CEO pay".

## Dónde aparece en el resto del proyecto

- `datos_procesados/paises_anual.csv`: el **paso 3** suma todas las columnas (correr después del paso 1-2).
- Master SQLite (`modelo_unificado/`): tablas `hecho_pais_demografia`, `hecho_pais_ingreso_crecimiento`,
  `hecho_pais_sindicatos`, `hecho_pais_consumo_bienes`, `hecho_pais_farmacia`, `hecho_pais_conflictos`,
  `hecho_pais_multimillonarios`, sus columnas en `v_pais_anual` y la vista de cálculos
  `v_pais_demografia_bienestar`.
- Bases regionales y base absoluta (temas `demografia`, `ingreso_crecimiento`, `sindicatos`,
  `consumo_bienes`, `farmacia`, `conflictos`, `multimillonarios`, `demografia_bienestar`).
- `actualizar_mensual.py`: paso `datos_demograficos`, antes del paso 3. `chequear_fuentes.py` prueba
  las seis fuentes.

## Cómo correrlo

```bash
cd etl
python datos_demograficos/extraer_datos_demograficos.py   # baja y arma las 7 tablas
python paso3_dimensiones_nuevas.py                         # las suma al panel
python modelo_unificado/construir_master.py                # master
python bases_regionales/construir_bases_regionales.py
python base_absoluta/construir_base_absoluta.py
```

Dominios que usa: `api.worldbank.org`, `rplumber.ilo.org`, `ghoapi.azureedge.net`,
`comtradeapi.un.org`, `ourworldindata.org`, `en.wikipedia.org` (todos habilitados en el entorno).

## Ejemplo SQL

```sql
-- Multimillonarios cada 10 millones de hab. (Forbes 2025), con la supervivencia hasta los 5 años
-- (último dato, 2024) y la afiliación sindical (último dato de la OIT, 2020)
SELECT v.iso3, v.multimillonarios_por_10_millones_hab, d.supervivencia_hasta_los_5_pct, s.afiliacion_sindical_pct
FROM v_pais_demografia_bienestar v
LEFT JOIN v_pais_demografia_bienestar d ON d.pais_id = v.pais_id AND d.anio = 2024
LEFT JOIN hecho_pais_sindicatos s ON s.pais_id = v.pais_id AND s.anio = 2020
WHERE v.anio = 2025 AND v.multimillonarios_por_10_millones_hab IS NOT NULL
ORDER BY v.multimillonarios_por_10_millones_hab DESC;
```
