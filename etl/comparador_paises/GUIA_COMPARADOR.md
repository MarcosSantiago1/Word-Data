# Comparador de países

Página interactiva para elegir hasta seis países y verlos lado a lado.

Publicada en: https://claude.ai/artifact/1usfdLFPoyHAw1kHvPRMLx

## Qué muestra

| Sección | Contenido |
|---|---|
| Cabecera | Población, PIB per cápita PPA, esperanza de vida y felicidad de cada país elegido |
| Lado a lado | Perfil (capital, región, nivel de ingreso, forma de gobierno, superficie, independencia, limítrofes, voto obligatorio) y 48 indicadores clave en 7 temas: último dato, año, puesto entre todos los países con dato ese año, mediana mundial y una franja con la posición de cada país |
| Evolución | Gráfico de líneas desde 2000 del indicador elegido (tocando una fila de la tabla o desde el selector), con la mediana mundial punteada |
| A lo largo del tiempo (pestaña) | Un gráfico chico por indicador del tema elegido (por ejemplo, todo lo de deuda), desde 2000, 2010, 2015 o 2020. Al pasar el cursor por uno, todos marcan el mismo año y muestran los valores |
| Mapa (pestaña) | Mapa del mundo en proyección Equal Earth (precalculada en Python desde `mundo_110m.geojson`, Natural Earth 1:110 millones), coloreado en quintiles del indicador elegido. Se toca un país para sumarlo o quitarlo; los países chicos son puntos en la capital. Zoom con + y − o la rueda, y arrastre |
| Todas las demás variables | Último dato de las 168 variables restantes de la base absoluta, con buscador |

Los temas de la tabla: Población, Economía e ingresos, Deuda y préstamos internacionales (deuda externa, del gobierno, préstamos nuevos acordados por año y por tipo de acreedor, deuda con el FMI, pagos, intereses, reservas, riesgo país), Salud, Bienestar y salud mental (felicidad, suicidio estandarizado total, hombres y mujeres, confianza), Educación y tecnología, Instituciones y seguridad (V-Dem, Banco Mundial, conflictos), Ambiente y energía.

## Cómo se regenera

```bash
python etl/comparador_paises/exportar_comparador.py
```

No descarga nada: lee `etl/base_absoluta/base_absoluta.sqlite` (filtro `nivel='pais'`). Tarda unos 15 segundos y escribe:

- `datos_comparador.json` (≈1,9 MB): países, perfil, series anuales de los indicadores clave, mediana mundial por año y último dato del resto.
- `comparador_paises.html`: `plantilla_comparador.html` con el JSON pegado adentro. Se abre con doble clic, sin servidor.

La rutina mensual lo corre solo, como último paso (`comparador_paises`, después de `base_absoluta`). Después de cada actualización hay que volver a publicar la página: subir `plantilla_comparador.html` como `index.html` y `datos_comparador.json` al mismo Artifact.

## Cómo se calcula

- **Último dato**: el año más reciente con valor para ese país. Puede no coincidir entre países: el año va entre paréntesis.
- **Fecha del dato**: al pasar el cursor por un valor aparece un cartel con el año del dato, hace cuánto es, si otros países ya tienen un año más nuevo, el puesto y la fuente. Arriba de todo se ve la fecha de la base y el último año con datos.
- **Puesto**: lugar del país comparando el último dato de cada país, siempre que sea de los 5 años más recientes del indicador (así un país con dato de 2024 no queda rankeado solo contra los pocos que ya publicaron 2024). 1.º es el mejor según la columna `mejor` del script (`"alto"`: más es mejor, como esperanza de vida; `"bajo"`: menos es mejor, como mortalidad o suicidio). Donde no hay juicio (`None`: población, gasto, migración), 1.º es el valor más alto.
- **"mejor"**: etiqueta al mejor de los países elegidos, solo en indicadores con `mejor` definido.
- **Franja de posición**: percentil del país en esa misma comparación (0 a 100 %), girado para que la derecha sea siempre la mejor posición. En gris, los indicadores sin juicio.
- **Mediana mundial**: mediana de todos los países con dato en cada año, solo en años con al menos 20 países y con al menos 60 % de la cobertura habitual del indicador (evita saltos cuando un año tiene pocas encuestas, como el Gini del último año).

## Cómo sumar un indicador

Agregar una línea en `INDICADORES` del script:

```python
("variable_en_base_absoluta", None, "Nombre visible", "unidad", "tema", "alto", 1, "num"),
```

El segundo campo es la apertura (por ejemplo `"mujeres"` en suicidio). Los temas válidos están en `TEMAS`. Si la fuente de la base absoluta es genérica, sumar la precisa en `FUENTE`. Las variables que no están en `INDICADORES` aparecen solas en "Todas las demás variables".

## Deuda y préstamos internacionales

Los préstamos acordados en el año (compromisos de deuda pública y con garantía pública, por acreedor multilateral, bilateral o privado), los desembolsos, los pagos y la deuda con el FMI salen de International Debt Statistics del Banco Mundial (fuente 6 de su API, contra el mundo). Los baja `fuentes_nuevas/extraer_dimensiones_nuevas.py deuda` (diccionario `IDS`), pasan por el master (la vista `v_pais_financiero_deuda` calcula los % del PIB) y llegan a la base absoluta. Solo cubren a los ~120 países de ingreso bajo y mediano que informan al Banco Mundial: los de ingreso alto, y países como Libia, aparecen "sin dato".

## Banderas

`banderas.json` tiene la bandera de cada país (PNG de 48×36 en base64) hecha a partir de [flag-icons](https://github.com/lipis/flag-icons) (licencia MIT). Se generó una sola vez con `generar_banderas.js` (Node + Playwright, sobre los SVG del paquete `flag-icons` de npm); el script de Python solo la lee. Si falta el archivo, la página funciona sin banderas.

## Colores de los países

Cada país se dibuja con un color de su bandera. El script guarda en `datos_comparador.json` los colores principales de cada bandera (campo `c`, de mayor a menor superficie). La página los aclara para que se lean sobre el fondo azul, descarta blanco, negro y grises, y usa el primero que se distinga de los países ya elegidos (distancia OKLab ≥ 14). Si dos países tienen colores parecidos (Chile y Japón, rojos), prueba el mismo color más claro u oscuro; si nada sirve, usa la paleta validada para daltonismo. El color queda fijo mientras el país siga elegido.

## Privacidad

Solo datos públicos y agregados por país, de organismos internacionales y bases académicas. La página no envía nada: la selección de países se guarda en el navegador de quien la abre y en el enlace (`#ARG-LBY`), para poder compartir una comparación.
