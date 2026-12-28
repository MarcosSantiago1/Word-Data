# El mundo por estado, provincia y región

Esta carpeta hace para todos los países lo que `latam_subnacional/` hace para América Latina: tablas con **una fila por subdivisión y año**. La clave de unión es la misma, `subdivision_iso`, el código ISO 3166-2 de primer nivel (ej. `DE-BY` Baviera, `IN-MH` Maharashtra, `NG-LA` Lagos, `JP-13` Tokio), que es el de `maestros/subdivisiones_maestro.csv` (3.590 subdivisiones de 200 países). Cada tabla trae también `iso3`, así que se puede unir con el panel de países (`iso3 + anio`).

```bash
cd etl
python subnacional_mundo/extraer_subnacional_mundo.py
```

La primera vez tarda más de una hora (la OCDE y las consultas de gobernantes a Wikidata son lentas). Los archivos originales quedan en `crudos/` y no se vuelven a bajar; con `ETL_REFRESCAR=1` (lo pone la actualización mensual) se renuevan, y de Zenodo se busca la **última versión** de cada base (`crudos/zenodo_versiones.json` dice cuál se usó).

## Por qué otra carpeta y no ampliar la de Latinoamérica

Para América Latina se usaron, además de las bases compiladas, las oficinas de estadística de cada país (IBGE, DANE, INDEC...). Hacer eso para 200 países no es posible. Acá van solo las **fuentes que cubren muchos países con un mismo método**, que son las que sirven para comparar Baviera con Maharashtra o con Lagos. Los países latinoamericanos también están en estas tablas (para poder compararlos con el resto), pero su detalle fino sigue en `latam_subnacional/` y `argentina_provincias/`.

## Las tablas

| Archivo | Una fila por | Subdivisiones | Países | Años | Fuente |
|---|---|---|---|---|---|
| `idh_subdivision_anual.csv` | subdivisión + año | 1.560 | 142 | 1990-2022 | Global Data Lab (IDH subnacional) |
| `idh_region_gdl_anual.csv` | región GDL + año | 1.801 regiones | 166 | 1990-2022 | ídem, en sus regiones originales |
| `economia_subdivision_anual.csv` | subdivisión + año | 1.614 | 88 | 1953-2024 | DOSE y Kummu et al. |
| `ocde_subdivision_anual.csv` | subdivisión + año | 943 | 48 | 1990-2025 | OCDE, estadísticas regionales |
| `temperatura_subdivision_anual.csv` | subdivisión + año | 1.971 | 114 | 1950-2024 | Banco Mundial (CCKP), OCDE, DOSE |
| `poblacion_wikidata_subdivision_anual.csv` | subdivisión + año | 3.172 | 191 | 1900-2026 | Wikidata |
| `datos_fijos_subdivision.csv` | subdivisión | 3.519 | 197 | - | Wikidata (superficie y capital) |
| `gobernantes_subdivision.csv` | mandato | ver abajo | | 1900-2026 | Wikidata |
| `gobierno_subdivision_anual.csv` | subdivisión + año | ver abajo | | 1980-2026 | Wikidata |
| `cruce_unidades_fuente.csv` | unidad de cada fuente | | | | cómo se cruzó cada una con ISO |
| `cobertura_por_pais.csv` | país | | 200 | | cuántas subdivisiones tiene cada tabla |

En total, **2.396 subdivisiones de 161 países** tienen al menos una serie económica o social (IDH, PIB, OCDE o temperatura), y casi todas tienen población, superficie y capital. Lo que falta son, sobre todo, países cuyo primer nivel ISO son unidades muy chicas (los 212 municipios de Eslovenia, los 68 consejos de Malta, los 80 municipios de Macedonia del Norte) y países chicos o islas.

### 1. IDH subnacional (Global Data Lab)

El Global Data Lab (Universidad de Radboud, Países Bajos) calcula el índice de desarrollo humano de cada región con encuestas de hogares (DHS, MICS, censos, Eurostat) y lo ajusta para que el promedio coincida con el IDH nacional del PNUD. Es la única base que cubre casi todo el mundo por región con un mismo método.

| Columna | Qué es |
|---|---|
| `idh` | índice de desarrollo humano (0 a 1) |
| `indice_salud`, `indice_educacion`, `indice_ingreso` | sus tres componentes (0 a 1) |
| `esperanza_vida_anios` (`_mujeres`, `_hombres`) | esperanza de vida al nacer |
| `anios_esperados_escolaridad` | años de escuela que se espera que curse un chico de 6 años |
| `anios_promedio_escolaridad` | años de escuela promedio de los mayores de 25 |
| `inb_pc_usd_ppa_2017` | ingreso nacional bruto por habitante (US$ PPA de 2017; GDL lo da en logaritmo y acá se des-logaritma) |
| `indice_desarrollo_genero`, `idh_mujeres`, `idh_hombres` | IDH de mujeres / IDH de hombres |
| `poblacion_miles` | población (miles); solo cuando la región es la subdivisión o la suma de sus partes |
| `unidad_fuente` | `propia`, `promedio de N regiones GDL ponderado por población` o `valor de la región GDL que la agrupa: ...` |

Las regiones del GDL son las de las encuestas, y no siempre coinciden con las ISO. Hay tres casos, y `unidad_fuente` dice cuál es:

- **La región es la subdivisión** (74 %): el dato va tal cual.
- **Varias regiones dentro de una subdivisión** (las 9 regiones de Inglaterra dentro de `GB-ENG`, las provincias de Java dentro de `ID-JW`, las regiones francesas anteriores a 2016): se promedian ponderando por población, y la población se suma.
- **Una región que agrupa varias subdivisiones** ("Central (Kabul, Wardak, Kapisa...)", las 12 regiones estadísticas de Turquía, las 10 regiones de Japón): cada subdivisión recibe el valor del grupo. Sirve para ubicarla, pero dos provincias del mismo grupo van a tener el mismo IDH aunque en la realidad sean distintas.

### 2. PIB regional (DOSE y Kummu et al.)

Dos bases académicas, las dos en Zenodo:

- **DOSE** (Wenz, Carr, Kögel y otros, Instituto de Potsdam, 2023; versión 2.18 de diciembre de 2026): el PIB de cada región tal como lo publica la oficina de estadística de cada país, en moneda local y pasado a dólares, con la parte de agro, industria y servicios. 1.660 regiones de 83 países, desde 1953 en algunos casos.
- **Kummu, Kosonen y Masoumzadeh Sayyar** (Universidad Aalto, *Scientific Data* 2025): PIB por habitante en **dólares PPA de 2021**, la misma unidad que el panel de países. Junta los datos informados de 89 países y los lleva hasta 2024.

| Columna | Qué es |
|---|---|
| `pib_regional_millones_moneda_local` | PIB regional, millones de moneda local corriente (DOSE) |
| `poblacion_dose` | población que usa DOSE para el per cápita |
| `pib_pc_moneda_local`, `pib_pc_usd_corriente`, `pib_pc_usd_2015` | PIB por habitante en moneda local, en US$ corrientes y en US$ de 2015 (DOSE) |
| `pct_pib_agro`, `pct_pib_industria`, `pct_pib_servicios` | parte de cada sector en el PIB regional (DOSE; industria incluye minería y energía) |
| `pib_pc_usd_ppa_2021` | PIB por habitante, US$ PPA de 2021 (Kummu) |
| `unidad_fuente_dose` | `propia` o `suma de N unidades DOSE` (provincias de Indonesia sumadas en sus 7 grupos de islas, por ejemplo) |

Las dos bases no dan lo mismo: DOSE convierte con el tipo de cambio de mercado y Kummu con la paridad de poder adquisitivo. Para comparar el nivel de vida entre países conviene la PPA; para el peso de la región en la economía, DOSE en moneda local.

### 3. OCDE

Las mismas series que `latam_subnacional/indicadores_ocde_subdivision_anual.csv` (población, superficie, PIB, esperanza de vida, mortalidad infantil, fecundidad, desempleo, participación laboral, homicidios, vehículos, participación electoral, médicos, camas, educación terciaria, temperatura y la parte de cada sector en el valor agregado), con las mismas columnas, pero para los 48 países donde la OCDE tiene regiones que coinciden con el primer nivel ISO. Además de los miembros están China, India, Indonesia (como partes), Rusia, Sudáfrica, Bulgaria, Croacia, Rumania, Serbia, Albania y Túnez.

La OCDE tiene dos niveles, TL2 (grandes regiones) y TL3 (más chicas). Según el país, el primer nivel ISO coincide con uno u otro: los Länder alemanes son TL2, las prefecturas japonesas y las provincias turcas son TL3. El script elige, país por país, el nivel cuyas regiones cruzan con más subdivisiones ISO (`cruce_unidades_fuente.csv`, columna `metodo`, dice cuál). Para no bajar millones de filas se piden solo las medidas que van a la tabla.

### 4. Temperatura y lluvia

`temperatura_media_c` es el promedio anual de toda la superficie de la subdivisión, del reanálisis ERA5 del clima. Hay tres fuentes, en este orden, y la columna `fuente` dice cuál se usó:

1. **Banco Mundial, Climate Change Knowledge Portal** (74 países, 1950-2024), el mismo método que para Argentina y Latinoamérica. El portal identifica cada subdivisión con un código GAUL (de la FAO) que no publica: el de la subdivisión sale de la base "Subnational Population" del Banco Mundial y el del país se averiguó probando (`crudos/cckp_codigo_gaul_pais.json`; la función `buscar_codigos_gaul()` lo rehace). Para los países latinoamericanos da lo mismo que `latam_subnacional/` (salvo las subdivisiones que allá se aproximan con la unidad vecina, como Ñuble).
2. **OCDE** (ERA5 con otro método: da entre 0,1 y 0,7 °C menos que el CCKP).
3. **DOSE** (ERA5, en las regiones de DOSE).

`precipitacion_mm` (lluvia del año) solo la trae DOSE.

### 5. Wikidata

- `poblacion_wikidata_subdivision_anual.csv`: todas las cifras de población con fecha que tiene Wikidata (censos y estimaciones; si hay dos para el mismo año, la mediana). Es la única población que cubre casi todas las subdivisiones, pero los años son salteados y la calidad depende de cada país.
- `datos_fijos_subdivision.csv`: superficie en km² y capital.
- `gobernantes_subdivision.csv` y `gobierno_subdivision_anual.csv`: igual que en Latinoamérica (mismas tres formas de encontrar el cargo, mismos filtros), para todo el mundo. Está **incompleto**: Wikidata tiene bien a los gobernadores de Estados Unidos, India, Brasil o Rusia, y poco de muchos países. El partido no se usa porque Wikidata da todos los partidos de la vida de la persona.

## El cruce con los códigos ISO

Es la parte más delicada. Cada fuente usa sus propias unidades y sus propios nombres (en inglés, sin tildes, con errores: "Zamfora", "Matebeleland"). Para cada unidad se prueba, en orden:

1. **A mano** (`A_MANO` en el script): los casos que no salen solos (Kurdistán iraquí, Ciudad de México, Bogotá...).
2. **Código GADM** de la subdivisión según Wikidata (propiedad P8714). DOSE identifica sus regiones con ese código.
3. **Nombre**: el nombre ISO, el corto, y los de Wikidata en español e inglés, sin tildes ni palabras genéricas ("Región de", "Province", "Oblast", "Sheng").
4. **Segundo nivel ISO**: si el nombre es de una unidad más chica de la norma ISO (provincias de Indonesia, distritos de Bangladés, departamentos franceses), se ubica la subdivisión de primer nivel que la contiene (paquete `pycountry`). Esa unidad es una **parte**.
5. **Nombre parecido** (al menos 86 % de coincidencia, dentro del mismo país).

`cruce_unidades_fuente.csv` guarda, para cada unidad de cada fuente, el código ISO, el método y la relación: `la unidad es la subdivisión`, `la unidad es parte de XX-YY`, `la región agrupa ...`, `ambigua` o `sin equivalente ISO`. Si un dato de una subdivisión llama la atención, ahí se ve de dónde salió.

Reglas para las partes: el PIB y la población se **suman** (DOSE), y solo los años en que están todas las partes; el IDH se **promedia ponderando por población** (GDL). Las tasas de la OCDE, el PIB por habitante de Kummu y la temperatura no se pueden sumar sin otro dato (población o superficie de cada parte) y quedan fuera.

### Países donde el primer nivel ISO es raro

- **Reino Unido**: el primer nivel son las 4 naciones (Inglaterra, Escocia, Gales, Irlanda del Norte); casi todas las fuentes dan las 9 regiones de Inglaterra, que se juntan en `GB-ENG` cuando se puede.
- **Indonesia**: el primer nivel son 7 grupos de islas (Java, Sumatra...), no las 38 provincias.
- **Francia**: las 13 regiones actuales (más ultramar). Las fuentes viejas usan las 22 regiones de antes de 2016, que se asignan a la región nueva que las contiene.
- **Kenia** (47 condados), **Tailandia** (77 provincias), **Vietnam** (63 provincias): las encuestas del GDL usan unas pocas regiones grandes, que no tienen equivalente.
- **Irak**: Erbil, Duhok y Sulaimaniya forman una sola subdivisión ISO, la región del Kurdistán (`IQ-KR`).

## Cómo sumar una unidad que no cruzó

Buscarla en `cruce_unidades_fuente.csv` (relación `sin equivalente ISO`) y agregar una línea a `A_MANO` (si es la subdivisión) o a `PARTE_DE_A_MANO` (si es una parte) en `extraer_subnacional_mundo.py`, con el par `(iso3, nombre tal como viene en la fuente)`. El script falla si el código no existe en el maestro.

## Qué queda afuera y por qué

- **Encuestas DHS por región** (mortalidad infantil, desnutrición, vacunas, educación de las madres, unos 90 países): la API `api.dhsprogram.com` no está habilitada en el entorno de la nube.
- **Límites (polígonos) de las subdivisiones** (geoBoundaries, HDX): sin habilitar; harían falta para cruzar por ubicación en vez de por nombre.
- **Pobreza por región**: no hay una base mundial actual con un mismo método (la del Banco Mundial es de 2015).
