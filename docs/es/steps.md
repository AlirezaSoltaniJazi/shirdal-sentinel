# Pasos, localizadores y comprobaciones

Forma parte de la [documentación de Sentinel en español](README.md).

## Estrategias de localización

Claude solo señala un elemento en el esquema. Después Sentinel construye los
localizadores por sí mismo, probando estrategias en este orden y quedándose solo
con las que la página real confirma que apuntan exactamente a ese elemento:

`role` + name → `label` → `placeholder` → `alt` → `title` → `text` → `test_id` → `css` → `xpath`

El primero que sobrevive es el localizador principal; hasta otros nueve se
guardan como alternativas, diez en total. CSS y XPath pueden aportar varios cada
uno: un id, un atributo `name`, un `href`, nombres de clase escritos a mano, el
propio texto del elemento y su posición son asideros distintos del mismo
elemento. Puedes:

- cambiar el orden para el proyecto: `locator_order` bajo `[tool.sentinel]`;
- fijar una estrategia para un paso: **Detalles → Estrategia del localizador**
  en la aplicación web, o `options: {strategy: css}` en el archivo de la
  tarjeta;
- escribir el localizador tú mismo y prescindir de Claude por completo:

```yaml
- type: assert
  text: the logo is shown
  options:
    check: visible
    locator: {strategy: css, value: "#logo"}
```

Un localizador que comparten muchos pasos se guarda una vez, con un nombre:
consulta [Elementos guardados](saved-elements.md). Un paso dice entonces
`element: its_name`.

Junto a `locator`, `fallbacks` recibe una lista de localizadores que se prueban
cuando el primero no encuentra nada. El [Inspector](inspector.md) encuentra por
ti los localizadores de un elemento: pulsa el elemento en una imagen de la página
o de la pantalla.

## Qué tan rápido encuentra un paso su elemento

Una ejecución anota, para cada paso que busca un elemento, cuánto tardó el
elemento en estar ahí y qué localizador lo encontró. **Localizadores ›
Velocidad** lo muestra para las últimas 300 ejecuciones: cada paso con su tiempo
habitual (el mediano de sus ejecuciones), el más lento y de cuántas ejecuciones
salen los tiempos, el paso más lento primero. **Web**, **Android** e **iOS**
muestran los pasos de una plataforma, y la búsqueda mira en la tarjeta, el paso,
el localizador y el elemento guardado que nombra un paso.

- El tiempo cuenta desde que el paso empezó a buscar. En una página que aún se
  está cargando incluye la espera de la página, así que dice lo que el paso le
  costó a la ejecución, y un paso lento suele ser una página lenta y no un
  localizador lento.
- Un paso que encontró su elemento solo mediante una alternativa tardó al menos
  los dos segundos que se dan al primer localizador: ese paso aparece también en
  la pestaña Reparaciones.
- Solo cuentan las ejecuciones en las que el paso pasó. Un paso que no busca
  ningún elemento, como una tecla o una petición, no tiene tiempo.

Para comparar entre sí los localizadores de un elemento, elígelo en el
[Inspector](inspector.md) y pulsa **Cronometrarlos**.

## Aserciones

`visible` `hidden` `enabled` `disabled` `checked` `unchecked` `focused` `text`
`each_text` `count` `attribute` `css` `background_image` `value` `url` `title`

Los valores se comparan con `contains` (predeterminado), `equals`, `regex`,
`starts_with`, `ends_with`, `at_least` o `at_most`; `negate` invierte cualquier
comprobación. Cada aserción reintenta hasta que se cumple o se agota el tiempo, y
un fallo informa de lo que se esperaba y de lo que había realmente en la página.

### Comprobaciones duras y suaves

Una comprobación (un paso de aserción o de accesibilidad) es **dura** por
defecto: cuando falla, los pasos siguientes se saltan. Marcada con `soft: true`,
su fallo se anota y la ejecución sigue, así que una ejecución informa de cada
comprobación suave que falla y no solo de la primera. La tarjeta falla en ambos
casos.

```yaml
- type: assert
  text: the heading says Orders
  soft: true
  options:
    check: text
    expected: Orders
    locator: {strategy: css, value: h1}
```

En la aplicación web el interruptor está en los **Detalles** del paso. Mantén una
comprobación dura cuando el resto depende de ella (se abrió la página correcta,
el inicio de sesión funcionó) y hazla suave cuando puede fallar por sí sola (una
etiqueta, un título, un precio). `soft` no forma parte de lo que compiló Claude,
así que cambiarlo nunca recompila un paso. Solo las comprobaciones pueden ser
suaves, y una comprobación que no pudo ejecutarse en absoluto (porque nunca se
compiló, por ejemplo) detiene la ejecución aunque sea suave.

## Extracción: guardar una tabla en un archivo

Un paso de extracción lee cada fila de una tabla, una cuadrícula ARIA o una lista
y escribe en un archivo las columnas que nombres. Claude solo elige la tabla y
las columnas una vez; la lectura en sí es código simple, así que las
repeticiones no cuestan nada.

- **Filas:** las filas que solo aparecen al desplazarse se leen desplazando la
  tabla, y se sigue un botón de «página siguiente» hasta que se desactiva o ya
  no añade filas.
- **Columnas:** un nombre corresponde a un encabezado que es igual, empieza por
  él o lo contiene, así que `Product ID` encuentra `Product ID (Product)`.
- **Formato:** decide la extensión del archivo: `.txt` (líneas separadas por
  comas, la predeterminada), `.csv`, `.tsv`, `.json` o `.xlsx`. Un archivo de
  Excel lleva una fila de encabezado en negrita que se queda a la vista, un
  filtro en cada columna, los números como números y las direcciones web como
  enlaces.
- **Dónde:** `.sentinel/runs/<run>/<file>` (enlazado desde la ejecución), y la
  copia más reciente en `.sentinel/exports/<card>/<file>`.

```yaml
- type: extract
  text: save the stock list
  options:
    locator: {strategy: css, value: '#stock'}
    columns: [Code, Title, Price]
    file: stock.csv
```

Un paso falla cuando falta una columna nombrada, o cuando la tabla no tiene filas
(pon `allow_empty: true` para aceptarlo).

Una extracción también puede guardar **los campos de un formulario**: una línea
por campo, con su etiqueta y su valor actual («guarda todos los campos del
registro como `{{product}}.record.json`»). Lee cuadros de texto, desplegables,
casillas e interruptores, y en los formularios de Power Apps basados en modelos
(Dynamics 365) también búsquedas y valores de solo lectura. En un archivo de
tarjeta esto es `what: fields`.

### Resultados de búsqueda y otros bloques repetidos

Los resultados de búsqueda no suelen ser una tabla: cada resultado es un bloque
propio. Con `what: records` dices qué bloque es un registro y dónde está dentro
de él el valor de cada columna. Esto se escribe a mano; Claude no interviene.

```yaml
- type: extract
  text: save the flats
  options:
    what: records
    locator: {strategy: css, value: '#results'}   # the element around all results
    row: article.result                            # one result
    cells:
      Site: =Demo lets                 # always this text
      Title: a.title                   # text of the first match in the result
      Link: a.title@href               # an attribute; a link comes out in full
      Id: '@data-id'                   # an attribute of the result itself
      Rent: .price || .cost | number   # first place that holds something; the number only
    file: flats.xlsx
```

Una lista que carga más resultados al desplazarse se desplaza hasta el final, y
se sigue un botón `next_page` como en una tabla. Si se abre una ventana emergente
sobre los resultados y tapa ese botón, se pulsa Escape y se intenta el clic una
vez más.

Una extracción de registros admite cuatro opciones más:

| Opción | Qué hace |
|---|---|
| `key: Id` | La columna que distingue los resultados. Un resultado que vuelve a aparecer, por ejemplo como copia destacada, se guarda una vez. Sin clave, los resultados que dicen exactamente lo mismo se guardan una vez. |
| `drop_if: {Description: 'room to rent'}` | Deja fuera los resultados cuya columna coincide con el patrón (una expresión regular, sin distinguir mayúsculas). |
| `at_most: {Rent: 1600}` | Deja fuera los resultados cuya columna contiene un número mayor. Un valor que no es un número pasa. |
| `append: true` | Añade al archivo que esta ejecución ya guardó, para una tarjeta que busca más de una vez, por ejemplo una vez por fila de datos. Una ejecución nueva empieza un archivo nuevo. Necesita `.xlsx`, `.csv`, `.tsv` o `.json`. |

### Teclear tecla a tecla

`verb: type` pulsa las teclas de un valor una a una, empezando en el campo que
nombres. Úsalo para un valor repartido en varias casillas de un carácter, como un
código de verificación de seis dígitos: la página pasa a la casilla siguiente
tras cada tecla, cosa que un `fill` normal no provoca.

```yaml
- type: action
  text: type the code {{code}} into the code boxes
  options:
    verb: type
    locator: {strategy: css, value: '#otp-box-0'}
    value: '{{code}}'
```

<a id="actions-on-the-browser-itself"></a>

### Acciones sobre el propio navegador

Algunas acciones no tienen que ver con un elemento. No necesitan localizador ni
IA, y el editor de tarjetas las ofrece como **Acción predefinida** en los
Detalles de un paso:

| Opciones | Qué hace |
|---|---|
| `verb: reload` | Recarga la página (una recarga normal, como F5) |
| `verb: hard_reload` | La recarga sin la caché del navegador (una recarga forzada) |
| `verb: clear_cookies` | Olvida todas las cookies; con `value: name`, solo esa |
| `verb: network`, `value: offline` | Cambia la conexión: `strong`, `medium`, `weak` u `offline` |
| `verb: scroll_to`, `value: bottom` | Se desplaza al principio (`top`) o al final (`bottom`) de la página; con un localizador, hasta ese elemento |
| `verb: wait`, `value: 5` | Espera ese número de segundos |
| `verb: set_cookie`, `set_storage`, `set_session_storage`, `set_header` | Da al navegador un valor que guardó un paso de API: consulta [Tarjetas API](api-cards.md#one-card-on-the-api-and-in-the-browser) |

### Esperar

- **Espera implícita.** Cada paso espera a su elemento, y cada comprobación
  espera a cumplirse, hasta el tiempo límite del paso:
  `[tool.sentinel.browser] timeout_ms` (10 segundos), o el propio
  `session: {wait: 30}` de una tarjeta, en segundos.
- **Espera explícita.** Un paso puede tener su propio tiempo: `timeout: 60` en el
  paso, en segundos. Úsalo para el único paso lento, o para que una comprobación
  se rinda antes. No recompila el paso.
- **Esperar hasta.** Una acción que espera a que un elemento esté `visible`,
  `hidden`, `enabled` o `disabled`:

  ```yaml
  - type: action
    text: wait until the spinner is gone
    timeout: 45
    options:
      verb: wait_until
      value: hidden
      locator: {strategy: css, value: .spinner}
  ```

  Para esperar un texto, un número de filas o una dirección, usa un paso de
  aserción: ya espera hasta cumplirse.
- **Espera fija.** `verb: wait` hace una pausa de un número de segundos. Prefiere
  las demás: una espera fija o se queda corta o desperdicia tiempo.

### Pasos que quizá no tengan nada que hacer

Una acción escrita a mano puede marcarse con `optional: true`. Cuando su elemento
no está en la página al cabo de cinco segundos, el paso se omite y la ejecución
sigue. Úsalo para cosas que solo aparecen a veces, como una pregunta sobre
cookies:

```yaml
- type: action
  text: choose Reject all if the cookie question shows
  options:
    verb: click
    locator: {strategy: css, value: '#reject-all'}
    optional: true
```

### Saltar trabajo que ya está hecho

Una comprobación escrita a mano puede marcarse con `skip_rest: true`. Entonces
pregunta si el trabajo de esa fila ya está hecho. Cuando la comprobación se
cumple en cinco segundos, los pasos siguientes se saltan en esa fila y la fila
cuenta como saltada, no como fallida; la tarjeta pasa igualmente. Cuando no se
cumple, la ejecución sigue. Úsalo en tarjetas que añaden datos, para que una
segunda ejecución deje en paz lo que añadió la primera:

```yaml
- type: assert
  text: skip the row when the list already has product {{product}}
  options:
    check: visible
    locator: {strategy: css, value: '[role="row"]:has-text("{{product}}")'}
    skip_rest: true
```

Haz que la comprobación busque la cosa en sí, no una señal de que falta. Una
página lenta o rota pasa entonces al siguiente paso y falla allí, en vez de
tomarse por trabajo hecho. La página de la tarjeta y la de la ejecución dicen
cuántas filas se saltaron, y «Ejecutar las filas que fallaron la última vez» las
deja fuera.

## Autorreparación

Cuando un localizador principal deja de coincidir, se prueban las alternativas y
el paso se informa como *reparado* en lugar de pasar en silencio. No interviene
ninguna IA: el elemento está en la página, así que Sentinel calcula para él un
conjunto nuevo de localizadores y lo guarda como cambio **propuesto**. La tarjeta
no se toca.

Los cambios propuestos aparecen en la página **Localizadores** (y con
`uv run sentinel locators`) como un diff: localizadores añadidos, conservados y
quitados, más lo que cambió en el propio elemento, como su texto o su id.
**Aprobar** escribe los nuevos localizadores en la tarjeta; **Rechazar** conserva
los antiguos y el mismo cambio no se vuelve a proponer.

```bash
uv run sentinel locators                # what is waiting
uv run sentinel locators approve 3      # or: approve all
uv run sentinel locators reject 3
```

Cada versión de cada elemento se guarda en `.sentinel/locators.db`, un pequeño
almacén de documentos: la página (origen y ruta), el elemento (etiqueta, texto,
id, id de prueba, clases, etc.) y sus localizadores ordenados. El archivo de la
tarjeta sigue siendo la fuente de verdad para las repeticiones, así que la CI y
los compañeros no necesitan más que las tarjetas.

Si todos los localizadores están muertos, el paso falla; con `--sentinel-heal`
Claude vuelve a encontrar el elemento, el paso se reintenta y se marca como
**Revisar** hasta que alguien apruebe el nuevo localizador.

## Comparar dos sistemas

Para comprobar que un sistema tiene los mismos datos que otro, y alinearlo donde
no los tiene:

1. **Leer los dos.** Crea dos tarjetas libres con las mismas filas de datos, una
   por sistema, que abran un registro y guarden sus campos como
   `{{product}}.<form>.json`. Una fila cuyo registro no existe falla.
2. **Comparar.** `uv run sentinel compare <trusted-card> <other-card>` compara
   los archivos del mismo nombre e imprime qué campos difieren y qué registros le
   faltan al otro sistema. Escribe `differences.csv`, y bajo `by-field` una tabla
   pequeña por campo con las columnas `product`, `value` (lo que tiene el sistema
   de confianza) y `current`. `--ignore "Created On" Owner` deja campos fuera.
3. **Aplicar.** Para cada campo que haya que corregir, crea una tarjeta que lo
   fije, con `{{product}}` y `{{value}}` en su descripción, e importa la tabla de
   ese campo como sus filas de datos. No se cambia nada hasta que ejecutes una
   tarjeta así, así que las diferencias pueden revisarse primero.

La comparación es simple lectura de archivos: sin navegador, sin IA.
