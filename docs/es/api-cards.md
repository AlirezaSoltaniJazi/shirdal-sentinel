# Tarjetas de API

Forma parte de la [documentación de Sentinel en español](README.md).

Una tarjeta de API llama al servidor que hay detrás de la app y comprueba lo
que responde. No se abre ningún navegador ni se usa IA: cada paso está escrito
entero, y una tarjeta de diez peticiones se ejecuta en mucho menos de un
segundo.

```yaml
name: Orders
platform: api
start_url: https://shop.example        # a path in a step is added to this
secrets: {password: SHOP_PASSWORD}
variables: {email: SHOP_EMAIL}
steps:
- type: request
  text: POST /api/login
  options:
    body: {email: '{{email}}', password: '{{password}}'}
    save: {token: body.token}
- type: assert
  text: the answer names the account
  options: {check: body, name: user.name, expected: Ada Lovelace}
- type: request
  text: POST /api/orders
  options:
    headers: {Authorization: 'Bearer {{token}}'}
    body: {record_id: 2, quantity: 1}
    status: 201
    save: {order: body.id}
- type: request
  text: GET /api/orders/{{order}}
  options:
    headers: {Authorization: 'Bearer {{token}}'}
- type: assert
  text: it is the order that was placed
  options: {check: body, name: record, expected: The Black Box}
```

En la app web, elija **API** en la página Tarjetas y pulse **Nueva tarjeta**.
Los **Detalles** de un paso tienen un formulario para todo esto, y debajo las
mismas opciones en YAML. Los ajustes de una tarjeta de API no tienen nada
sobre un navegador: ni ventana, ni sesión, ni dispositivo, ni análisis de
páginas. Aparecen cuando un paso de la tarjeta se ejecuta en uno.

## Un paso de petición

El texto del paso puede decir el método y la dirección: `GET /api/records`.
Las opciones dicen el resto, y van por delante del texto.

| Opción | Qué es |
|---|---|
| `method`, `url` | `GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `HEAD` u `OPTIONS`, y una dirección entera o una ruta que empieza por `/` |
| `headers` | Cabeceras de la petición, nombre y valor |
| `query` | Parámetros de consulta: valores añadidos a la dirección tras `?`, como `{genre: Jazz, q: kind of}`. Un valor ocupa el lugar de uno del mismo nombre escrito en la dirección, y un espacio o un acento se escribe como lo necesita una dirección |
| `body` | Un diccionario o una lista se envía como JSON. Un texto se envía tal como está escrito |
| `form` | Se envía como un formulario rellenado, en lugar de un cuerpo |
| `status` | El estado que debe tener la respuesta: `200`, un grupo como `2xx`, varios (`200, 201`) o `any`. Sin él, pasa cualquier estado por debajo de 400 |
| `save` | Valores guardados de la respuesta: un nombre, y el lugar donde está su valor |
| `redirects: false` | Una redirección es la respuesta, y no se sigue |

Una sesión dura una tarjeta y guarda las cookies entre sus peticiones, como lo
haría un cliente de la API. Cuánto espera una petición su respuesta es la
espera explícita del paso, o el tiempo de la tarjeta y del proyecto.

Un valor de un cuerpo JSON que debe ser un número, y viene de un marcador, se
escribe como texto: `body: '{"quantity": {{amount}}}'`. En un diccionario,
`quantity: '{{amount}}'` envía el texto `"5"`.

## Comprobaciones de una respuesta

Un paso de comprobación con una de estas comprobaciones mira la respuesta de
la petición anterior:

| `check` | Qué compara | Compara por defecto |
|---|---|---|
| `status` | El código de estado. `expected` puede ser `200`, `2xx` o `200, 201` | exactamente |
| `header` | La cabecera llamada `name` | contiene |
| `body` | El cuerpo entero, o con `name` un campo de un cuerpo JSON | contiene; un campo exactamente |
| `schema` | El esquema de un cuerpo JSON, o con `name` el de uno de sus campos: debe ajustarse al JSON Schema de `schema` | se ajusta o no |
| `time` | Cuánto tardó la respuesta, en milisegundos | como mucho |
| `size` | Cuántos bytes tiene el cuerpo | como mucho |

`name` es el lugar de un campo: `user.name`, `items[0].id`, `items[-1].id`
para el último elemento, `items.length` para el número de elementos de una
lista y `title.length` para el número de caracteres de un texto. `match`,
`negate`, `skip_rest` y una comprobación suave funcionan como en una
comprobación sobre una página. Sin `expected`, una cabecera o un campo solo
tienen que estar. Los valores se comparan exactamente, mayúsculas incluidas,
salvo que el paso diga `ignore_case: true`.

Una comprobación de esquema toma un [JSON Schema](https://json-schema.org).
Dice qué campos deben estar y de qué tipo, y una ejecución nombra cada lugar
donde la respuesta difiere:

```yaml
- type: assert
  text: every record has the shape of a record
  options:
    check: schema
    name: records            # leave out for the whole body
    schema:
      type: array
      items:
        type: object
        required: [id, title, in_stock]
        properties:
          id: {type: integer, minimum: 1}
          title: {type: string, minLength: 1}
          in_stock: {type: boolean}
```

```
Expected body records fits the schema, but got: [2].in_stock: 'yes' is not
of type 'boolean'; [4]: 'title' is a required property
```

## Guardar un valor para los pasos siguientes

`save` guarda valores de una respuesta bajo un nombre, y cada paso posterior
de la tarjeta usa uno como `{{name}}`, en una petición, una comprobación o un
paso en el navegador.

| Lugar | Qué contiene |
|---|---|
| `body.token`, `body.items[0].id` | Un campo de un cuerpo JSON |
| `body` | El cuerpo entero |
| `header.Location` | Una cabecera |
| `cookie.session` | Una cookie que puso el servidor |
| `status`, `time`, `size`, `url` | El código de estado, los milisegundos, los bytes del cuerpo, la dirección que respondió |

Una petición cuyo valor no está falla, y dice cuál. Cada fila de datos empieza
sin nada guardado. `sentinel check` informa de un valor que se usa antes del
paso que lo guarda.

## Lo que muestra un informe de una petición

La página de la ejecución muestra cada petición con su respuesta: cabeceras y
cuerpo de ambos lados. Una petición fallida también se imprime en el
terminal. Los secretos se muestran como `••••••`:

- los propios secretos de la tarjeta, como en todas partes;
- un valor guardado cuyo nombre dice que es un secreto, como `token` o
  `api_key`;
- las cabeceras `Authorization`, `Cookie`, `Set-Cookie`, `X-Api-Key` y
  similares;
- en un cuerpo JSON, un campo con nombre de contraseña, y un campo con nombre
  de token, clave o secreto cuyo valor tiene 16 caracteres o más.

<a id="one-card-on-the-api-and-in-the-browser"></a>

## Una tarjeta en la API y en el navegador

Una petición, y una comprobación de su respuesta, van por la API en cualquier
tarjeta. Así una tarjeta web puede iniciar sesión mediante la API, pasar el
token al navegador y seguir en las páginas, y más tarde cambiar algo mediante
la API y comprobar que la página lo muestra:

```yaml
name: Token, then the page
start_url: https://shop.example
steps:
- type: request
  text: POST /api/login
  options:
    body: {email: '{{email}}', password: '{{password}}'}
    save: {token: body.token}
- type: action
  text: hand the token to the browser
  options: {verb: set_storage, value: 'shop_token={{token}}'}
- type: navigate
  text: open /account
- type: assert
  text: the page knows who is signed in
```

Estas acciones pasan un valor al navegador. No necesitan ningún elemento ni
IA, y están en la lista de acciones ya hechas:

| Opciones | Qué hace |
|---|---|
| `verb: set_cookie`, `value: session={{token}}` | Da una cookie al sitio |
| `verb: set_storage`, `value: token={{token}}` | Pone una entrada en el almacenamiento local del sitio |
| `verb: set_session_storage`, `value: token={{token}}` | Lo mismo para su almacenamiento de sesión |
| `verb: set_header`, `value: Authorization=Bearer {{token}}` | Envía una cabecera con cada petición que hace el navegador desde entonces, a todos los sitios |

Una cookie y una entrada de almacenamiento pertenecen a un sitio: aquel cuya
página está abierta, o antes de la primera página, el de la URL de inicio de
la tarjeta. Una entrada de almacenamiento puesta antes de la primera página se
escribe una vez, cuando se abre por primera vez una página de ese sitio, así
que lo que la app haga con ella después, como quitarla al cerrar sesión, se
mantiene.

En una tarjeta de API, un paso en el navegador nombra la plataforma web
(`platform: web`), y la ejecución abre entonces un navegador para él. Al
revés no hace falta nada.

## Tarjetas de ejemplo

Seis tarjetas de ejemplo se ejecutan contra el sitio de demostración, que
responde bajo `/api/`: `POST /api/login`, `GET /api/me`, `GET /api/records` y
`/api/orders`.

| Tarjeta | Qué muestra |
|---|---|
| **Example: Record shop API** | Iniciar sesión, guardar el token, hacer un pedido y volver a leerlo |
| **Example: Record shop API, response schema** | Comprobar un cuerpo, y uno de sus campos, contra un JSON Schema |
| **Example: Record shop API, response time, size and length** | El tiempo que tardó una respuesta, su tamaño, sus cabeceras, los elementos de una lista, la longitud de un texto |
| **Example: Record shop API, query params** | Parámetros de consulta en las opciones, en la dirección, y en ambos |
| **Example: Record shop API, a data set** | Una tarjeta ejecutada una vez por fila de sus datos: un género, cuántos discos, cuál va primero |
| **Example: Record shop, API and web** | La API y el navegador en una sola tarjeta |

## Un conjunto de datos

Una tarjeta de API tiene filas de datos como cualquier otra tarjeta: se
ejecuta una vez por cada fila, con `{{column}}` en lugar del valor de la fila
en una dirección, un valor de consulta, un cuerpo o un valor esperado. Una
fila con una celda vacía se salta el paso que la usa. Las filas se pueden
escribir, pegar o importar de un archivo CSV. Vea
[Filas de datos](../cards.md#data-rows-one-card-many-values).

```yaml
data:
- {genre: Jazz, records: '3', first: The Black Box}
- {genre: Polka, records: '0', first: ''}
steps:
- type: request
  text: GET /api/records for {{genre}}
  options: {url: /api/records, query: {genre: '{{genre}}'}}
- type: assert
  text: there are {{records}} of them
  options: {check: body, name: count, expected: '{{records}}'}
- type: assert
  text: the first is {{first}}
  options: {check: body, name: 'records[0].title', expected: '{{first}}'}
```

## Lo que las tarjetas de API aún no hacen

- No se pueden subir archivos en una petición.
- Una tarjeta libre y el grabador solo funcionan en un navegador: una tarjeta
  de API se escribe como pasos.
- Una petición no se repite hasta que su respuesta sea la deseada. Una acción
  `wait` entre dos peticiones es la forma de dar tiempo a un servidor.
