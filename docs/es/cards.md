# Tarjetas

Forma parte de la [documentación de Sentinel en español](README.md).

## Tipos de tarjeta

Al crear una tarjeta eliges cómo escribirla.

**Pasos.** La tarjeta descrita arriba: escribes un paso por línea y eliges su
tipo. Es la que da más control y gasta menos tokens.

**Descripción libre.** Escribes la prueba con tus propias palabras:

```yaml
name: 'Example: Record shop, free description'
kind: free
start_url: http://127.0.0.1:8765
description: |
  Search for Box. The top 5 record titles should contain "box".
  Then show only records that are in stock and check that 5 records are listed.
```

Con **Compile & run**, Claude recorre la descripción en la página real, una
instrucción cada vez. Cada instrucción se verifica, se ejecuta y se guarda como
un paso compilado normal, así que las ejecuciones siguientes la repiten sin IA.
Conviene saber:

- Compilar cuesta más que con una tarjeta de pasos: una llamada a Claude por cada
  paso generado, y cada una lleva la descripción entera. La tarjeta de
  demostración de arriba necesitó siete pasos y unos 0,20 $ una sola vez.
- Una comprobación que falla se anota y el resto de la descripción sigue
  ejecutándose, así que los pasos guardados cubren toda la descripción.
- Si una acción falla, o Claude no puede seguir, la tarjeta queda sin compilar y
  la siguiente compilación empieza otra vez desde la descripción.
- Editar la descripción (o la URL de inicio) deja los pasos desfasados; se
  rehacen en la siguiente compilación.
- Los pasos son de solo lectura. **Convertir en tarjeta de pasos** en el menú de
  la tarjeta te los entrega para editarlos a mano.
- Sé exacto con los valores y los elementos. «Comprueba que los resultados se
  ven bien» no le da a Claude nada que verificar.

## Tarjetas permanentes y personales, grupos y favoritos

**Una tarjeta nueva es personal.** Se guarda en `cards/local/`, una carpeta que
git nunca ve, así que solo existe en tu ordenador. Cada persona puede tener sus
propias tarjetas sin hacer commit de ellas.

**Una tarjeta permanente es para todos.** Activa **Tarjeta permanente** al crear
una tarjeta, o más tarde en sus **Ajustes de la tarjeta**. Sentinel mueve el
archivo a `cards/`, la carpeta de la que haces commit. Desactiva el interruptor
y el archivo vuelve a `cards/local/`. La tarjeta conserva su id, así que su
dirección y su historial de ejecuciones siguen igual. Las tarjetas de ejemplo
que vienen con Sentinel son permanentes.

| | Carpeta | En el commit |
|---|---|---|
| Tarjeta personal (predeterminada) | `cards/local/` | No |
| Tarjeta permanente | `cards/` | Sí |

Una tarjeta permanente forma parte de tu próximo commit. Comprueba antes que no
contenga ninguna contraseña ni datos privados: `uv run sentinel check` avisa de
los pasos que podrían teclear un secreto. Deja las contraseñas fuera del archivo
con los **Secretos** de la tarjeta: consulta
[Secretos y variables](secrets-and-variables.md#secrets-and-variables).

**Grupos.** Dale a una tarjeta un **Grupo** en sus ajustes. El tablero muestra
entonces una pestaña para ese grupo después de **Todos**. Una pestaña existe
mientras haya una tarjeta en el grupo. El grupo se guarda en el archivo de la
tarjeta, así que una tarjeta permanente trae su grupo consigo.

**El menú de tres puntos.** Cada tarjeta del tablero tiene uno. Desde él puedes
añadir la tarjeta a un grupo, quitarla de su grupo, añadir o quitar etiquetas y
borrar la tarjeta, sin abrirla.

**Favoritos.** Haz clic en la estrella de una tarjeta. Tus favoritos tienen su
propia pestaña. Se guardan en `.sentinel/favorites.json`, así que son solo
tuyos.

**Buscar, ordenar y filtrar.** Encima de las tarjetas de una pestaña hay un
cuadro de búsqueda, un orden y filas de chips. Las tarjetas se pueden ordenar por
nombre, fecha de creación, última ejecución, resultado, duración o número de
pasos. El botón de al lado dice en qué sentido van, por ejemplo «Más recientes
primero», y un clic invierte el orden. Los chips filtran por el resultado de la
última ejecución, por etiqueta y por lo que es una tarjeta: permanente o
personal, una descripción libre, pendiente de compilar, con filas de datos o
comprobando la accesibilidad. Los chips de resultado y de etiqueta amplían la
selección (fallida o detenida); los demás chips la reducen. Cada chip muestra
cuántas tarjetas de la pestaña hay detrás. Tu elección se guarda en el
navegador. «Fecha de creación» va según cuándo se creó el archivo de la tarjeta.

Ambas carpetas se pueden cambiar en `pyproject.toml`:

```toml
[tool.sentinel]
cards_dir = "cards"              # permanent cards
local_cards_dir = "cards/local"  # personal cards
```

`uv run pytest cards` y `uv run sentinel run` ejecutan las tarjetas de ambas
carpetas. En CI solo existen las tarjetas permanentes.

<a id="data-rows-one-card-many-values"></a>

## Filas de datos: una tarjeta, muchos valores

Dale a una tarjeta una pequeña tabla y se ejecutará una vez por cada fila.
Escribe los nombres de columna como marcadores `{{column}}` donde van los
valores, en la descripción de una tarjeta libre o en los pasos de una tarjeta de
pasos. En cuanto una tarjeta usa un marcador, aparece en su página una tabla
**Filas de datos** con una columna por marcador. Escribe las filas, o usa
**Importar CSV**: el archivo necesita los nombres de columna en su primera línea
(comas, puntos y coma o tabuladores entre los valores), y una columna
corresponde a un marcador cuando los nombres coinciden salvo mayúsculas,
espacios y puntuación, así que `Music Genre` rellena `{{music_genre}}`. Las
columnas que la tarjeta no usa se dejan fuera, y las filas totalmente vacías se
eliminan al guardar la tarjeta.

```yaml
description: |-
  Open https://shop.example/window
  Click "New window item", type {{code}} into the Product field,
  select the record with the same code and click Save.
  Check that the message says: Saved {{code}}
data:
- {code: R-1002}
- {code: R-1005}
```

- **Coste:** Claude compila la tarjeta solo con la primera fila. Después los
  valores de la fila se vuelven a cambiar por los marcadores, así que todas las
  demás filas se repiten sin IA.
- **Las filas son independientes:** una fila que falla no detiene las filas
  siguientes. La página de la ejecución y el informe de pytest agrupan los pasos
  por fila.
- **Sin adivinar:** un elemento que solo se identifica por el valor de una fila,
  como la entrada correspondiente de una lista de búsqueda, se encuentra solo por
  ese valor. Si el valor no coincide con nada, o con varias entradas, el paso
  falla en vez de actuar sobre otra entrada.
- **Límites:** los valores de menos de 3 caracteres no se vuelven a cambiar, y
  las tarjetas con filas de datos no proponen reparaciones de localizadores.

### Rellenar formularios a partir de filas de datos

Una tarjeta que rellena un formulario suele tener una columna por campo, y no
todas las filas tienen algo para cada campo.

- **Una celda vacía deja el campo como está.** Cada paso que usa esa columna se
  omite en esa fila y se informa como «Omitido». Un paso puede nombrar una
  columna solo en su texto («abre la fila de {{country}}») para atarse a esa
  celda.
- **`<empty>` vacía el campo.** Úsalo en una celda cuando el valor deba
  borrarse, no saltarse. Funciona en campos de texto.
- **Los desplegables** se fijan con un solo paso `select`, tanto si la página
  usa un select de verdad como un botón que abre una lista de opciones. La opción
  debe tener exactamente la etiqueta indicada; si no se ofrece, el paso falla.
- **Las casillas y los interruptores** se fijan con `check` y un valor: `Yes`
  marca, `No` desmarca, sea cual sea el estado anterior.
- **Muchas columnas:** escribe una tarjeta de pasos con un paso por campo. Cada
  paso se compila solo con su propia columna, así que «Box» como unidad nunca
  reescribe el nombre del campo «Pieces per Box».

```yaml
- type: action
  text: choose {{unit}} in the Units of Measure dropdown
  options:
    verb: select
    value: '{{unit}}'
    locator: {strategy: role, value: combobox, name: Units of Measure}
- type: action
  text: set the Open for Orders switch to {{orders}}
  options:
    verb: check
    value: '{{orders}}'
    locator: {strategy: role, value: switch, name: Open for Orders}
```

Los pasos escritos con un localizador como estos no necesitan IA en absoluto.

## Ejecutar tarjetas

```bash
uv run pytest cards                         # replay everything, no AI
uv run pytest cards -m "smoke and not external"   # card tags are pytest markers
uv run pytest cards -m "not android and not ios"   # leave out the cards that need a device
uv run pytest cards --sentinel-compile      # let Claude compile new or edited steps
uv run pytest cards --sentinel-heal         # let Claude repair broken locators
uv run pytest cards --sentinel-headless     # hide the browser for every card
uv run pytest cards --sentinel-headed       # show it for every card
uv run pytest cards --sentinel-browser firefox    # another browser for this session
uv run pytest cards --sentinel-device iphone-15   # another device for this session
uv run pytest cards/prices.card.yaml --sentinel-from-row 61   # start at data row 61
uv run pytest cards/prices.card.yaml --sentinel-rows 13,130   # only these data rows
uv run pytest cards --sentinel-accessibility wcag22aa   # also scan every page
uv run sentinel run record-shop-demo        # same thing, by card id
```

Un paso nuevo o editado falla con «needs compiling» a menos que se indique
`--sentinel-compile`, así que una ejecución en CI nunca puede gastar tokens por
accidente. El resumen del terminal muestra los tokens y el coste de cada sesión.

### Pausar y detener una ejecución

Mientras una tarjeta se ejecuta en la aplicación web, su línea de estado tiene
**Pausa** y **Detener**. Ambos actúan antes del siguiente paso, así que el paso en
curso siempre termina primero.

- **Pausa** retiene la ejecución con el navegador abierto; **Continuar** sigue
  con el siguiente paso.
- **Detener** termina la ejecución. La ejecución recibe igualmente su informe,
  marcado como *Detenido*, y el navegador se cierra de la forma normal, así que
  un perfil guardado conserva su sesión iniciada.
- Tras detener una tarjeta con filas de datos, **Continuar desde la fila N**
  inicia una nueva ejecución en la fila que se interrumpió. El menú ⋮ tiene
  **Ejecutar desde una fila elegida…** para empezar en cualquier punto.
- Cuando han fallado filas, **Ejecutar de nuevo las N filas fallidas** repite
  solo esas filas. El menú ⋮ tiene la misma acción, tomada de la última
  ejecución de la tarjeta.

Qué guarda una ejecución, y cuándo:

| Qué | Cuándo |
|---|---|
| Archivos escritos por los pasos de extracción | al momento, paso a paso, en `.sentinel/exports/<card-id>/` y en la carpeta de la ejecución |
| Pasos que compiló Claude | cuando termina la fila en la que se compilaron |
| Capturas de pantalla | al momento |
| El informe de la ejecución (página Ejecuciones) | cuando la ejecución termina o se detiene |

Así que detener nunca pierde archivos ya guardados. Solo una ejecución que se
mata desde fuera (el proceso termina, el ordenador se suspende) pierde su
informe; sus archivos se quedan.

## Búsqueda y filtros

**Buscar** en la barra superior busca entre las tarjetas (nombre, grupo,
etiquetas, descripción, textos de los pasos), las secciones de la guía, las
páginas de la aplicación y los perfiles guardados. Enter abre lo primero que
encuentra.

La página Ejecuciones filtra por tarjeta, resultado, periodo, y por ejecuciones
que se repararon, usaron Claude, tienen vídeo o se ejecutaron en varios idiomas.
La página Localizadores filtra por tarjeta, paso, página o localizador, y por
estado. El Panel se puede reducir a un grupo, a etiquetas o a tarjetas por
nombre. La página Perfiles filtra por nombre, página de inicio, y según si una
tarjeta usa el perfil.

## Panel

La página Panel resume los últimos 7, 30 o 90 días: número de ejecuciones, tasa
de éxito frente al periodo anterior, duración media, gasto en Claude, ejecuciones
por día según el resultado, una tabla de salud por tarjeta (tasa de éxito, gasto
en Claude, resultados recientes, una marca *Inestable* cuando los resultados no
dejan de cambiar), los pasos que detienen ejecuciones con más frecuencia y las
reglas de accesibilidad que más se incumplen.

La tabla de tarjetas empieza con la tarjeta que se ejecutó la última arriba. Haz
clic en el título de una columna para ordenar por ella, y otra vez para invertir
el orden; la elección se recuerda.

El uso de tokens y el coste se registran en cada ejecución: en la lista de
ejecuciones, en la página de la ejecución (por cada paso compilado), en la barra
de estado de la tarjeta tras una ejecución y en el resumen de terminal de pytest.
Una repetición no muestra coste porque no llama a ninguna IA.
