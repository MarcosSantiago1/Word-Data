# Países parecidos: perfiles productivo, administrativo y económico

Este paso responde qué países se parecen más entre sí en tres cosas distintas, y en las tres a la vez:

| Perfil | Qué mira | Países | Variables |
| --- | --- | --- | --- |
| Productivo | Qué produce y exporta, en qué trabaja la gente, cuán sofisticada es su industria | 173 | 20 |
| Administrativo | Calidad y tamaño del Estado, burocracia, trámites, capacidad estadística | 170 | 17 |
| Económico | Nivel de vida, desigualdad, inflación, inversión, cuentas públicas, sector externo | 182 | 17 |
| Los tres a la vez | Promedio de las tres distancias | 161 | 54 |

Para cada par de países da una **similitud de 0 a 100**: el porcentaje de pares de países del mundo que están más lejos que ese par. Argentina y Brasil tienen 99 en lo productivo: solo el 1 % de los pares de países se parece más que ellos.

Se ve en la página `similitud_paises.html` (se abre sin servidor) o en el Artifact "Países parecidos".

## Cómo se corre

```
cd etl
python similitud_paises/similitud_paises.py
```

Necesita la base absoluta (`base_absoluta/base_absoluta.sqlite`; si solo está el `.gz`, lo descomprime) y `scikit-learn`. Baja 11 series del Banco Mundial que el proyecto no tenía (quedan en `crudos/`; con `ETL_REFRESCAR=1` se vuelven a bajar y, si falla, usa la copia anterior). Tarda menos de un minuto. En `actualizar_mensual.py` va como paso `similitud_paises`, después de la base absoluta.

`KMEANS_K=5 python similitud_paises/similitud_paises.py` fuerza la cantidad de grupos en todos los perfiles.

## Variables

Cada perfil tiene cuatro bloques. La lista completa con fuente, países con dato y año mediano está en `datos/variables_perfiles.csv`.

- **Productivo.** Sectores del PIB (agro, industria, manufactura, servicios, rentas de recursos naturales); empleo (agro, industria, servicios, asalariados); qué exporta (combustibles, minerales y metales, alimentos, materias primas agrícolas, manufacturas, turismo); sofisticación (alta tecnología, tecnología media y alta en la manufactura, valor agregado manufacturero por habitante, servicios TIC, I+D).
- **Administrativo.** Calidad de gobierno (los cuatro indicadores de gobernanza del Banco Mundial: efectividad, calidad regulatoria, control de la corrupción, estado de derecho); burocracia (V-Dem: administración imparcial, ingreso por mérito, corrupción en el sector público); tamaño y recaudación (ingresos y gasto del gobierno general, ingresos tributarios, remuneraciones); trámites y capacidad (días para abrir una empresa, horas para pagar impuestos y días para hacer cumplir un contrato de Doing Business 2019, facilitación del comercio de la ONU, desempeño estadístico, nacimientos registrados).
- **Económico.** Nivel de vida y trabajo (PIB per cápita PPA, Gini, desempleo, informalidad); dinámica (crecimiento promedio de 5 años, inflación del FMI, inversión, ahorro); cuentas públicas (deuda, resultado fiscal, intereses sobre ingresos); sector externo y finanzas (comercio sobre PIB, cuenta corriente, IED, remesas, crédito privado, reservas en meses de importación).

Series nuevas del Banco Mundial (WDI): NV.AGR.TOTL.ZS, NV.IND.TOTL.ZS, NV.SRV.TOTL.ZS, NY.GDP.TOTL.RT.ZS, SL.IND.EMPL.ZS, SL.SRV.EMPL.ZS, SL.EMP.WORK.ZS, ST.INT.RCPT.XP.ZS, BX.GSR.CCIS.ZS, NE.TRD.GNFS.ZS, GC.TAX.TOTL.GD.ZS. El resto sale de la base absoluta.

## Método

1. **Último dato.** Para cada país y variable, el último año disponible desde 2015 (Gini desde 2010, porque las encuestas son espaciadas). El año queda anotado en cada valor.
2. **Quién entra.** Un país entra en un perfil si tiene al menos el 70 % de sus variables y algún dato en cada bloque. Por eso quedan afuera casi todos los microestados y territorios. La cobertura de cada país está en `datos/cobertura_paises.csv`.
3. **Escala.** Logaritmo a las variables muy asimétricas (PIB per cápita, días y horas de trámite, deuda, crédito, comercio; log(1+x) a las que tienen ceros; con signo a la inflación y la IED). Después se recorta cada variable en los percentiles 2,5 y 97,5 y se pasa a desvíos (z). No se orienta el sentido: no es un ranking.
4. **Peso.** Cada variable se divide por la raíz de la cantidad de variables de su bloque, así los cuatro bloques pesan lo mismo. Sin esto, los cuatro indicadores de gobernanza del Banco Mundial, casi iguales entre sí, mandarían en el perfil administrativo.
5. **Distancia.** Euclídea con las variables que tienen los dos países (`nan_euclidean_distances`; no se inventan datos para medir el parecido). Se divide por la mediana de las distancias del perfil. "Los tres a la vez" es el promedio de las tres distancias, solo para países que entran en los tres.
6. **Similitud 0-100.** Porcentaje de pares del perfil que están más lejos. Entre los países ricos de Europa hay muchos pares en 99,5 o más: ahí conviene mirar el orden y no el número.
7. **En qué se parecen.** Para cada vecino, las tres variables con menor diferencia en z y las tres con mayor diferencia (si pasa de medio desvío).
8. **Grupos.** k-means como en `clusters_ciudades`: faltantes completados con los 5 países más cercanos (KNN), k de 2 a 10, 50 arranques, 100 remuestreos bootstrap para medir la estabilidad. Se elige el k con mejor silueta entre los que tienen al menos 3 grupos y estabilidad media de 0,75 o más. Si ninguno llega, se prueba sobre los componentes principales que superan al azar (análisis paralelo de Horn, si son al menos dos); si tampoco, queda el de mejor silueta marcado como poco estable. Los grupos se numeran de menor a mayor PIB per cápita mediano y se nombran solos por las dos variables en que más se apartan del promedio.

## Resultados de hoy (28-12-2026)

**Los perfiles se parecen poco entre sí.** La correlación entre las distancias de dos perfiles es de 0,43 a 0,46 (Spearman). En promedio, de los 10 países más parecidos a uno en un perfil, solo 2 lo son también en otro. Producir lo mismo no implica tener un Estado parecido.

**Grupos**

| Perfil | k | Silueta | Estabilidad | Grupos |
| --- | --- | --- | --- | --- |
| Productivo | 4 (sobre 3 componentes) | 0,36 | 0,84 | 1 agrarias (52: África, Asia del sur); 2 extractivas y petroleras (30: Golfo, Rusia, Kazajistán, Chile, Perú, Bolivia, Noruega); 3 de servicios y materias primas agrícolas (45: Argentina, Brasil, Uruguay, Colombia, Australia, Nueva Zelanda, islas turísticas); 4 manufactureras (46: Europa, Estados Unidos, China, México, Sudeste asiático) |
| Administrativo | 3 | 0,24 | 0,93 | 1 Estado débil (53); 2 intermedio (79, incluye Argentina, Brasil, México, China); 3 Estado de derecho consolidado (38, incluye Chile y Uruguay) |
| Económico | 4 | 0,12 | 0,54 | Poco estable: ningún k de 3 o más llega a 0,75. Usar los vecinos, no los grupos |
| Los tres | 3 | 0,16 | 0,92 | 1 agrarias de ingreso bajo (45); 2 industriales de ingreso medio (76); 3 ingreso alto con Estado de derecho (40) |

**Argentina**

| Perfil | Más parecidos (similitud) |
| --- | --- |
| Productivo | Brasil 99, Serbia 99, Colombia 98, Ucrania 98, Guatemala 97 |
| Administrativo | Colombia 100, Túnez 99, Albania 98, Bulgaria 97, Sri Lanka 97 |
| Económico | Uruguay 97, Colombia 90, Camerún 88, Ghana 87, Angola 87 |
| Los tres | Colombia 99, Brasil 98, Serbia 96, Túnez 96, Uruguay 96 |

En lo económico Argentina es un caso raro: su vecino más cercano después de Uruguay está apenas en 90. La pesan la inflación (42 % en 2025, 220 % en 2024), el crédito privado muy bajo y los intereses de la deuda; por eso aparecen países africanos con esos mismos rasgos.

**Parecidos en una cosa, distintos en otra** (`datos/pares_contrastantes.csv`: similitud de 95 o más en un perfil y de 30 o menos en otro). Ejemplos: Noruega y Rusia (productivo 98, administrativo 12), Dinamarca y Turquía (productivo 96, administrativo 10), Bielorrusia y Países Bajos (económico 98, administrativo 14), Israel y Perú (económico 99, productivo 20).

## Qué escribe (`datos/`)

| Archivo | Contenido |
| --- | --- |
| `variables_perfiles.csv` | Perfil, bloque, variable, etiqueta, transformación, peso, fuente, países con dato, año mediano |
| `perfiles_pais.csv` | Una fila por país con el último valor de las 54 variables (para Excel) |
| `perfiles_pais_largo.csv` | País, perfil, bloque, variable, valor, año, z y fuente |
| `cobertura_paises.csv` | Porcentaje de variables con dato y si entra en cada perfil |
| `vecinos.csv` | Los 15 más parecidos a cada país en cada perfil, con distancia, similitud, en qué se parecen y en qué difieren |
| `matriz_similitud_<perfil>.csv` | Similitud 0-100 de todos contra todos |
| `grupos_paises.csv` | Grupo de cada país en cada perfil, su silueta, distancia al centro y coordenadas para el mapa |
| `perfil_grupos.csv` | Por grupo: nombre automático, países, PIB per cápita mediano, los más típicos, regiones, estabilidad |
| `perfil_grupos_variables.csv` | Promedio z de cada variable en cada grupo |
| `seleccion_k.csv` | Inercia, silueta y estabilidad de cada k |
| `correlacion_perfiles.csv` | Correlación entre las distancias de los perfiles |
| `vecinos_comunes_entre_perfiles.csv` | Cuántos de los 10 vecinos se repiten entre perfiles, y cuáles están en los tres |
| `pares_contrastantes.csv` | Pares muy parecidos en un perfil y muy distintos en otro |
| `similitud.json` | Todo lo que usa la página |

## Límites

- Doing Business se dejó de publicar en 2019: los tres indicadores de trámites son de ese año.
- No hay datos de complejidad por producto con buena cobertura (el ranking de la OEC llega a 2016 y 124 países): la sofisticación se mide con proxies.
- El perfil administrativo es casi unidimensional (el primer componente explica el 59 %): en la práctica ordena de Estado débil a fuerte, con matices de tamaño y trámites.
- El perfil económico mezcla cosas que cambian rápido (inflación, resultado fiscal). Un año malo puede mover a un país de vecinos.
- La similitud es relativa al mundo: 95 entre dos países ricos y 95 entre dos pobres no son la misma distancia absoluta.
