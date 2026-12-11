# Pruebas: capturas de pantalla, vídeo y registros

Forma parte de la [documentación de Sentinel en español](README.md).

Se ajustan en la página Configuración (o bajo `[tool.sentinel.capture]`):

- **Capturas de pantalla:** solo cuando falla un paso (por defecto), o
  después de cada paso.
- **Vídeo:** graba cada ejecución: el navegador de una tarjeta web como
  `video.webm`, la pantalla del dispositivo de una tarjeta Android o iOS como
  `device.mp4`.

Una tarjeta puede decidir el vídeo por sí misma: **Grabación de vídeo** en su
configuración vale **Como en Configuración**, **Grabar siempre** o **No grabar
nunca** (`session: {video: true}` o `false` en el archivo). Úselo para grabar
una tarjeta sin grabarlas todas, o para dejar una tarjeta fuera de las
grabaciones.

Ambos se muestran en la página de la ejecución y se guardan bajo
`.sentinel/runs/<run id>/`.

**El vídeo de un dispositivo** se hace con lo que traen los sistemas: el
grabador de pantalla del dispositivo Android, al que se llega mediante `adb`,
y el de Xcode para un simulador. No se instala nada para ello.

- El grabador de Android cierra un archivo a los tres minutos, así que una
  ejecución más larga llega en partes, `device.mp4`, `device-2.mp4` y así
  sucesivamente, cada una mostrada en la página de la ejecución. Una parte se
  queda en el dispositivo mientras la ejecución sigue, y después se borra de
  él.
- Una tarjeta que usa un navegador y un dispositivo recibe los dos vídeos.
- El grabador de Xcode solo escribe una imagen cuando la pantalla cambia. Por
  eso la última imagen del vídeo de un simulador se mantiene hasta que
  termina la ejecución: una ejecución en una pantalla que nunca cambia
  conserva un vídeo tan largo como ella, con esa única imagen.
- La pantalla de un iPhone real todavía no se graba. Cuando no se puede hacer
  un vídeo, la ejecución continúa, y sus últimas líneas dicen por qué.
- Un vídeo muestra lo que mostraba la pantalla: un secreto escrito en un campo
  que no lo oculta se puede leer en él.

Probado aquí en un emulador Android 16 y un simulador iOS 26.5 con las
tarjetas de ejemplo: los dos vídeos se guardaron y se reproducen en la página
de la ejecución. No probado: un teléfono real, y una ejecución de más de tres
minutos, que solo se prueba con un grabador sustituto.

<a id="logs-of-a-run"></a>

## Registros de una ejecución

Una ejecución puede guardar lo que se pidió a internet y lo que se anotó
mientras su tarjeta corría. Cada uno es un archivo bajo
`.sentinel/runs/<run id>/`, enlazado desde la página de la ejecución, con los
valores de los secretos de la tarjeta escritos como puntos.

| Qué | Para | Archivo | Ajuste |
|---|---|---|---|
| Registro de red del navegador | Tarjetas web | `browser.har` | `network_log` |
| Consola del navegador | Tarjetas web | `console.log` | `console_log` |
| Registro de red del dispositivo | Tarjetas Android | `network.har` | `network_log` |
| Registro de la app | Tarjetas Android e iOS | `device.log` | `device_log` |

```toml
[tool.sentinel.capture]
network_log = true     # off unless set
console_log = true     # off unless set
device_log = false     # on unless set
```

- **El registro de red de un navegador** contiene cada petición de la sesión
  con lo que se envió y se respondió: un archivo HAR, que los navegadores y
  las herramientas de API abren. El navegador lo escribe él mismo, así que no
  se instala nada y no hay ningún proxy en medio. Un contenido que no es texto,
  como una imagen, se anota pero no se guarda, y un contenido se guarda hasta
  64.000 caracteres.
- **La consola** contiene lo que las páginas escribieron en ella, con la
  gravedad de cada línea y el lugar del script del que viene, y los errores de
  scripts que nadie capturó. Una ejecución cuyas páginas no escribieron nada
  no guarda ningún archivo.
- Una tarjeta comprobada en varios idiomas abre un navegador para cada uno:
  guarda un archivo de cada tipo por idioma, como `browser-de-DE.har`.
- El registro de red de un dispositivo Android y el registro de una app se
  describen en [Dispositivos](devices.md).
- Una ejecución iOS no guarda registro de red. Un simulador usa la red del
  propio Mac, así que leerla supondría ajustar el proxy del Mac, y Sentinel
  deja en paz los ajustes del Mac. La página
  [Registro de red](devices.md#network-log) explica cómo leer un simulador a
  mano.

**Elegir para una ejecución.** **Guardar** junto a los botones de ejecución de
una tarjeta dice qué guarda la próxima ejecución: vídeo, registro de red,
consola, registro de la app. Empieza en **Como dicen la Configuración y la
tarjeta**; desactívelo para elegir. La elección es suya, se mantiene para las
ejecuciones siguientes y va por delante de lo que dicen la Configuración y la
tarjeta. Desde la línea de comandos:

```bash
uv run sentinel run my-card --keep video,network,console
uv run sentinel run --keep none          # keep nothing, whatever the settings say
```

Probado aquí en Chrome y Chromium con el sitio de demostración: se guardaron
las peticiones con su contenido y una línea de la consola, un secreto se
escribió como puntos, y la elección junto a **Ejecutar** llegó a la
ejecución.
