# Comparador integral de países

Una sola página para comparar hasta seis países desde todas las vistas del proyecto.

Página: https://claude.ai/artifact/5qPgkk1tHSjiDrEboJGLqJ

## Qué tiene

| Vista | Qué muestra | De dónde sale |
|---|---|---|
| General | Perfil y los ~60 indicadores clave del comparador de países, con su mapa y "todas las demás variables" | `comparador_paises/datos_comparador.json` |
| Salud epidemiológica, Demografía y población, Estado de derecho, Macroeconomía, Logística y comercio exterior, Desarrollo urbano y territorial, Sistema educativo | Los 30 KPI de cada matriz maestra, agrupados por dimensión (en educación, por eje). "Una métrica por KPI" (30 filas) o "Todas las variables" (cada KPI abierto). Botón i: qué mide el KPI, lectura favorable y desfavorable, y por qué falta el dato si no hay | `<vista>/matriz_maestra_30_kpi*.csv`, `<vista>/variables_kpi*.csv` y la base absoluta |
| Resiliencia de ciudades | Ciudades de +2 millones de los países elegidos (scorecard UNDRR: total de 590, salud de 115, amenaza, prioridad, a mano o modelo, evidencia citada); comparación de hasta 6 ciudades por Esencial; perfil (enfoques urbanos, tipología, grupo k-means, metro); dispersión amenaza vs. puntaje de las 375 | `riesgo_ciudades_mundo/datos`, `enfoques_urbanos/datos`, `clusters_ciudades/datos`, `metro_ciudades/datos`, `consultas/scorecard_undrr` |
| Pares y alianzas | Hasta 4 grupos: países elegidos a mano (2, 3 o hasta 15) o una alianza con sus miembros plenos de cada año (48: económicas, foros, militares, políticas, energéticas). Tabla grupo contra grupo y contra el mundo (59 indicadores en 9 temas), evolución desde 2000 (en valores o en % del mundo, con los miembros de cada año o fijos) y qué aporta cada miembro | `datos/pares.json`: base absoluta + `capacidades_bm.csv` + `alianzas/` |
| Progreso en el tiempo | La página "Progreso en el tiempo" integrada: países (los elegidos arriba), provincias argentinas y subdivisiones de Latinoamérica; valores, índice base 100 o ranking; tabla de cambio y "quién avanzó más" | `graficos_progreso/datos_progreso.json` |

Las vistas por país tienen tres pestañas: Tabla y gráfico, A lo largo del tiempo (un gráfico chico por indicador) y Mapa (Equal Earth). La selección y la vista quedan en el enlace: `#ARG-CHL~salud`.

2026-12-26: en "A lo largo del tiempo" y en el gráfico de "Evolución", el título de cada indicador (subrayado punteado) o el botón "i" de al lado muestran, al pasar el mouse o con el teclado, qué mide, su unidad, el KPI al que entra, la fuente y el nombre técnico de la variable. Ver también `SIGLAS_Y_VARIABLES_REPETIDAS.md`: lista las siglas que aparecen en los nombres de variables y explica las 29 que se repiten en más de una vista.

2026-12-26: a pedido de la usuaria, cada tabla (`.scroll`) quedó con alto máximo (`min(640px,70vh)`) y scroll propio, con el encabezado de columnas (país, ciudad, etc.) fijo arriba (`position:sticky`) mientras se baja dentro de la tabla. Antes el encabezado se iba con el resto de la página.

## Cómo se regenera

```bash
cd etl
python comparador_paises/exportar_comparador.py              # primero el comparador de países
python graficos_progreso/preparar_datos_progreso.py           # datos de progreso
python comparador_integral/bajar_capacidades_bm.py           # gasto militar, comercio, IED (Banco Mundial)
python comparador_integral/exportar_comparador_integral.py    # unos 50 segundos
```

La rutina mensual lo hace sola (paso `comparador_integral`, el último). Escribe:

- `datos/general.json`, `datos/indice.json`, `datos/vista_<id>.json` (una por vista de 30 KPI, de 1,7 a 4,7 MB), `datos/ciudades.json`, `datos/progreso.json`, `datos/pares.json`.
- `comparador_integral.html`: la plantilla con todo adentro (~22 MB), para abrir con doble clic sin internet.

Para actualizar la página publicada: subir `plantilla_integral.html` como `index.html` y todos los archivos de `datos/` con la misma ruta (`datos/...`) al mismo Artifact. La página baja `general.json` al abrir y cada vista solo cuando se la elige.

## Cómo se arma cada vista de 30 KPI

- Variables de cada KPI: la columna `kpi` de `variables_kpi*.csv` (una variable puede estar en varios KPI y se muestra en todos). En demografía, que no tiene ese archivo, salen de `variables_base` de la matriz, con comodines (`mortalidad_*_hombres_x1000`).
- Vista nueva de 30 KPI: una línea en `VISTAS` del script (carpeta, matriz, archivo de variables y qué columna de la matriz es cada cosa; `dim` si la dimensión no se llama `dimension`) y su texto en `INTROS` de la plantilla. Si la carpeta de una vista no está en `etl/`, el script la saltea.
- Solo entran variables con dato en al menos 5 países en la base absoluta, desde 2000 hasta el año actual (las proyecciones quedan afuera).
- Sentido ("mejor"): `sentido` del archivo de variables (1 = más es mejor, −1 = menos es mejor, 0 = sin juicio). En demografía, por patrones en `SENTIDO_DEMO` del script.
- Métrica principal de cada KPI (modo "una métrica por KPI"): la que tiene juicio de mejor/peor, no es de sí o no, y tiene más países con dato en los últimos 5 años.
- Variables de sí o no (`1/0`): se muestran "Sí/No", sin puesto ni mediana; la columna de la mediana dice qué porcentaje de países responde que sí.
- Nombre visible: la descripción del archivo de variables si es texto (no fórmula) y corta; si no, el nombre de la variable con acentos (`ACENTOS`).

## Pares y alianzas

Pedido de la usuaria (2026-12-28): "sumar las capacidades de 2 o 3 países y compararlas entre más, o hacerlo entre alianzas económicas y políticas".

- Cada indicador dice cómo se junta en un grupo (`PARES_VARS` del exportador):
  - **suma**: población, superficie, PIB, PIB PPA, exportaciones, reservas, gasto militar, fuerzas armadas, patentes, cereales, contenedores, metro...
  - **cociente de sumas**: PIB per cápita (PIB del grupo ÷ población del grupo), densidad, apertura comercial, gasto militar en % del PIB, emisiones por habitante.
  - **promedio ponderado**: tasas, índices y % del PIB nunca se suman. Los % del PIB se ponderan por PIB (equivale a sumar el numerador), el desempleo por fuerza laboral, el resto por población. El Gini del grupo así calculado no es el Gini de todas sus personas juntas (se aclara en la página).
- Si un país no tiene dato del año elegido se usa el suyo más reciente de hasta 3 años antes. Los datos de un solo corte (superficie, aeropuertos, red ferroviaria, metro, flota) toman el último que haya. Un país fuera de la lista de metros cuenta 0 km.
- Faltantes: no se imputa. La celda lleva ≈ y el cartel dice qué miembros faltan y qué parte de la población del grupo tiene dato. En el gráfico no se dibujan los años con menos de 90 % de la población del grupo con dato.
- Alianzas: `alianzas/alianzas_pais_anual.csv` (columnas `miembro_*`, miembro pleno ese año) y nombre/tipo de `membresias_organizaciones.csv`; nombres cortos de `pib_grupos/sumar_pib_grupos.py`. G20 = sus 19 países; OPEP+ = solo los de fuera de la OPEP (así está en alianzas). Las sumas de PIB coinciden con `pib_grupos`.
- `bajar_capacidades_bm.py` baja del Banco Mundial lo que la base no tiene: gasto militar (SIPRI), personal de las fuerzas armadas, exportaciones e importaciones de bienes y servicios, IED recibida, fuerza laboral, exportaciones de alta tecnología y artículos científicos → `capacidades_bm.csv`. Si la API no responde, queda el CSV anterior.
- Enlace: `#ARG-CHL~pares~p.ARG.BRA.CHL,a.mercosur,y2024` (p = países, a = alianza, y = año).
- Indicador nuevo: una línea en `PARES_VARS` (y su variable en la base absoluta o en `INDICADORES` de `bajar_capacidades_bm.py`).

## Ciudades

- Puntaje por Esencial en % de su máximo (5 puntos × preguntas de ese Esencial en la herramienta detallada: 45, 30, 50, 50, 30, 65, 50, 165, 85, 20 = 590). Para las 16 hechas a mano se usa el % por Esencial del `Resumen_comparativo_scorecards_UNDRR.xlsx`; para las otras 359, el del modelo.
- Enfoques urbanos: percentil 0-100 entre las 375 ciudades, más alto = más crítico.
- La correlación entre amenaza y puntaje es casi nula: la página no dice "más amenaza, menos capacidad".
- 2026-12-26: "Desagregar un enfoque" (a pedido de la usuaria) deja elegir uno de los cinco enfoques (producción del riesgo/ecología política, vulnerabilidad socio-espacial, presión metabólica, déficit de gobernanza, precariedad habitacional) y ver sus indicadores uno por uno, en su propia unidad, para las ciudades comparadas, con la mediana de las 375 y quién es "menos crítico" según el sentido de cada indicador (`etl/enfoques_urbanos/datos/diccionario_indicadores.csv`, columna `sentido`: −1 = más alto es mejor). "Vivienda precaria" reusa 5 de los indicadores de vulnerabilidad socio-espacial (es su subíndice, ver `GUIA_ENFOQUES_URBANOS.md`). Datos en `cat_enf` de `ciudades.json` y en `sub` de cada ciudad.

## Privacidad

Solo datos públicos y agregados por país, provincia o ciudad. La página no envía nada: la selección queda en el navegador de quien la abre y en el enlace.
