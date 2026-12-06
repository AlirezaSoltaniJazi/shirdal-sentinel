# Localización

Forma parte de la [documentación de Sentinel en español](README.md).

Una tarjeta puede ejecutarse una vez por idioma, con cada página comprobada en
cada uno. Funciona como los análisis de accesibilidad: sin un paso para ello,
sin IA. Active **Localización** en la configuración de la tarjeta, o
escríbalo en el archivo de la tarjeta:

```yaml
localization:
  languages:            # the first one is what the others are compared with
    - code: en-GB       # how browsers know the language; sets dates and numbers
      key: en           # what the app itself calls it (default: the code)
    - code: de-DE
      key: de
    - code: fr-FR
      key: fr
  switch: storage       # browser (default), storage, cookie or query
  name: i18nextLng      # the storage key, cookie or query parameter
  quoted: false         # storage only. true: the value is kept in quotes ("de")
  check: [untranslated, content, format]   # default: all three
  report_only: false    # true: list the problems, never fail
  ignore: [Acme]        # texts that need no translation
```

Cada idioma se ejecuta en un navegador nuevo cuyo idioma propio es el código,
así que no queda nada del idioma anterior. Además, `switch` dice dónde guarda
la app su idioma:

- `storage`: un valor en el localStorage del navegador, puesto ahí antes de
  que se ejecute ningún script de la página. Algunas apps lo guardan como
  texto JSON, entre comillas (`"de_DE"`), e ignoran un valor sin ellas: ponga
  `quoted: true` para esas.
- `cookie`: una cookie para el sitio de cada paso Navegar, puesta antes de
  pedir la página. Un sitio que elige su idioma en el servidor, como Django con
  `django_language`, la necesita desde la primerísima petición.
- `query`: un parámetro añadido a la dirección de cada paso Navegar.

Un paso también puede usar `{{language}}` (el código) y `{{language_key}}` (el
nombre que le da la app), por ejemplo para elegir el idioma en un menú.

En la app web, los idiomas se añaden desde una lista (`sentinel/languages.py`),
o escribiendo cualquier otro código que conozca un navegador. **Formato del
valor** escribe el valor de la app para todos de una sola forma (`de_DE`, `de`
o `de-DE`), y un valor suelto se puede corregir en su casilla. El primer
idioma de la lista es la referencia.

Una comprobación cuyo texto esperado es una redacción, como `the page says Sign in to your
account`, se escribe en el primer idioma. En los demás idiomas, una
comprobación del texto de un elemento, de cada texto de una lista o del
título de la página solo pide que haya texto, y su resultado dice lo que leyó.
Valores, números, atributos, direcciones, códigos y textos que vienen de una
fila de datos se comparan como siempre. Para comparar también la redacción en
un idioma, dé ese texto al paso:

```yaml
- type: assert
  text: the page says Sign in to your account
  options:
    check: text
    expected: Sign in to your account
    expected_in:          # by language code; "de" stands for every German
      de: Melden Sie sich bei Ihrem Konto an
      es: Inicia sesión en tu cuenta
    locator: {strategy: css, value: h1}
```

Marque esas comprobaciones de redacción `soft: true`, para que un texto
equivocado en un idioma no se salte las comprobaciones siguientes.

Un paso que encuentra su elemento por su redacción (un rol con un nombre, una
etiqueta, un texto) no puede encontrarlo en otro idioma: esos pasos necesitan
un localizador que no dependa del idioma, como un test id.

Después de cada paso superado se leen los textos de la página: el texto
visible, y los textos de ejemplo, las descripciones emergentes, las
descripciones de imágenes y las etiquetas para lectores de pantalla escritas
en atributos. Se informan tres niveles de problemas:

| Nivel | Regla | Qué encuentra |
|---|---|---|
| `untranslated` | `same-as-source` | un texto que se lee igual que en el primer idioma |
| | `translation-key` | una clave mostrada en lugar de un texto: `order.state.label`, `LOGIN_TITLE` |
| `content` | `placeholder` | un marcador que no se rellenó: `{{name}}`, `{0}`, `%s` |
| | `broken-characters` | una codificación errónea del texto: `GrÃ¶ÃŸe`, `�` |
| | `html-as-text` | `&amp;` o `<b>` mostrado como texto |
| | `cut-off` | un botón, un enlace, una etiqueta, un título o un encabezado de columna que no cabe |
| | `page-language` | el atributo `lang` de la página nombra otro idioma |
| `format` | `date-format` | una fecha en cifras con el separador o el orden equivocados |
| | `time-format` | AM o PM donde se usa el reloj de 24 horas |
| | `number-format` | el separador decimal o de miles equivocado |

Cómo escribe un idioma las fechas y los números se pregunta al navegador
(`Intl`, que trae los datos Unicode CLDR), no se guarda aquí en una tabla.

- Cada problema se informa una vez por idioma. En los informes, las
  comprobaciones aparecen bajo un título por idioma, junto al paso tras el que
  llegaron.
- El texto de las celdas de una tabla cuenta como datos y no se compara con el
  primer idioma. Los elementos marcados `translate="no"` se dejan fuera por
  completo.
- Los iconos dibujados por una fuente de iconos (Material Symbols, Font
  Awesome) se escriben como su nombre, como `expand_more`: se dejan fuera. Una
  etiqueta guardada solo para lectores de pantalla se lee, pero nunca se
  informa como cortada.
- Un texto hecho solo de términos `ignore`, números, direcciones o palabras de
  menos de tres letras nunca está «sin traducir».
- Un número que se puede leer de dos maneras (`1.234`) y la forma
  internacional de fecha (`2026-03-07`) nunca se informan.
- La comprobación encuentra texto que falta o está roto. No puede juzgar si una
  traducción es buena.
- Con la grabación de vídeo activada, el vídeo que se guarda es el del último
  idioma.

`cards/localization-demo.card.yaml` se ejecuta sobre una página de
demostración cuya versión alemana tiene un fallo de cada tipo.

## Una página, sin tarjeta

**Localización**, en **Comprobaciones** en el menú, comprueba una página web
sin tarjeta. Elige su **Idioma principal**, en el que se escribió la página, y
uno o más **Idiomas de destino**. **Dónde guarda la app su idioma** y
**Formato del valor** funcionan como en los ajustes de una tarjeta.
**Comprobar la página** abre la página en el idioma principal y luego en cada
idioma de destino, cada uno en un navegador nuevo, y lista los problemas
idioma por idioma. **Guardar como tarjeta** guarda la comprobación como
tarjeta con estos idiomas, para ejecutarla otra vez o en la CI.
