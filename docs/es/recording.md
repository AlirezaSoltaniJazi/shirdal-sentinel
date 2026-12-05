# Grabar un flujo

Parte de la [documentación de Sentinel en español](README.md).

En lugar de escribir pasos, puedes hacer el flujo tú mismo y dejar que Sentinel
los escriba. En la página Tarjetas pulsa **Grabar un flujo**, o desde la línea
de comandos:

```bash
uv run sentinel record "Order a record" --url http://127.0.0.1:8765
uv run sentinel record "Check an order" --url example.com --profile work
```

Se abre una ventana del navegador con el grabador de Playwright activado. Cada
clic, texto escrito, opción elegida y casilla marcada se convierte en un paso.
La pequeña barra de herramientas de la parte superior de la página añade
comprobaciones: que un elemento está visible, qué texto muestra o qué valor
tiene. Cierra la ventana del navegador y se abre la nueva tarjeta.

- **No se usa IA.** Cada paso lleva el localizador que encontró el grabador,
  como opciones escritas a mano, así que la tarjeta se reproduce al momento con
  **Ejecutar**.
- El navegador es aquel en el que se ejecutaría una tarjeta: el navegador y el
  dispositivo de la configuración, y el perfil guardado que elegiste, con la
  sesión ya iniciada.
- Un Intro pulsado en un campo que acabas de rellenar pasa a formar parte de
  ese paso (`submit: true`), y el clic que solo puso el cursor en un campo se
  descarta.
- Una contraseña escrita en un campo llamado "password" no se guarda. El paso
  recibe `{{password}}`, y la tarjeta un secreto con ese nombre, leído de una
  variable con el nombre de la tarjeta: consulta
  [Secretos y variables](../secrets-and-variables.md#secrets-and-variables). El
  resto del texto escrito se guarda tal como lo escribiste.
- Solo se graba la primera pestaña. Las acciones en otra pestaña o ventana, las
  subidas de archivos y las comprobaciones de instantánea se dejan fuera, y la
  descripción de la tarjeta lo indica.
- Un elemento encontrado dentro de otro, como "el botón de la fila Beta",
  conserva el selector que usó el grabador, escrito como un localizador `css`
  con `>>` entre sus partes.

La grabación usa el propio grabador de Playwright, arrancado mediante una
llamada interna que el paquete de Python de Playwright no documenta. Si una
actualización de Playwright la cambia, `sentinel record` lo dice y
`tests/test_record_browser.py` falla.

## Grabar un flujo en una app

Un flujo en una app Android o iOS se graba en el [Inspector](../inspector.md).
Abre la app en el dispositivo, abre el Inspector para ese dispositivo (**Grabar
un flujo** en la página Tarjetas te lleva allí desde una sección Android o
iOS), y pulsa **Grabar un flujo**. La app se abre de nuevo desde cero, como la
abre una ejecución. A partir de ahí se anota lo que haces en el dispositivo
desde la página:

| Haces | El paso |
|---|---|
| Tocar un elemento en la imagen | `tap the button Search`, con los localizadores del elemento |
| Escribir un texto | `type "blue" into the textbox Search records`; el toque que puso el cursor en el campo se descarta |
| Pulsar Intro después de escribir | El paso de escritura recibe `submit: true` |
| Deslizar, o pulsar Atrás o Inicio | `swipe up`, `press back` |
| Elegir un elemento y pulsar **Añadir a la grabación** | Una comprobación: que está visible, o lo que dice |

Los pasos aparecen junto a la imagen a medida que llegan, cada uno con un botón
que lo vuelve a quitar. **Detener y guardar** pide un nombre y los guarda como
una nueva tarjeta de esa plataforma, para la app que estaba en la pantalla.
**Descartar** termina la grabación y no guarda nada.

- **No se usa IA.** Cada paso lleva sus localizadores, el primero y sus
  alternativas, así que la tarjeta se reproduce al momento con **Ejecutar**.
- Un texto escrito en un campo de contraseña no se guarda. El paso recibe
  `{{password}}` y la tarjeta un secreto con ese nombre, como en un navegador.
- Solo se anota lo que se hace desde la página. Lo que haces en la propia
  ventana del emulador, o en el propio teléfono, no se ve: pulsa **Mirar de
  nuevo** después, y la grabación sigue desde ahí.
- Un toque donde el dispositivo no describe ningún elemento no se guarda, y la
  descripción de la tarjeta lo indica. Una pulsación larga y un doble toque no
  se graban: añade un paso así a mano.

- Un iPhone no dice qué campo tiene el cursor: en iOS, un texto escrito se
  anota cuando antes se tocó su campo.

Probado aquí con la app de demostración Record Shop: en un emulador Android 16,
un flujo de cinco pasos grabado desde la página, y en un simulador iOS 26.5, el
mismo flujo hecho a través del Inspector por un script. Los dos se guardaron y
se ejecutaron sin IA.
