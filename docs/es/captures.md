# Capturas de pantalla

Forma parte de la [documentación de Sentinel en español](README.md).

La página **Capturas**, bajo **Resultados** en el menú, hace capturas de
pantalla y grabaciones de la pantalla y las guarda en una biblioteca. Elige
qué capturar y pulsa **Hacer una captura de pantalla** o **Empezar a grabar**,
y **Dejar de grabar** para terminar una grabación. Cada captura se guarda en
la carpeta y el formato elegidos en la configuración, con un nombre que dice
lo que muestra.

<a id="what-it-captures"></a>

## Qué captura

| Opción | Qué captura | Cómo |
|---|---|---|
| **Pantalla** | La pantalla entera, una ventana o una pestaña | El navegador en el que está abierta la aplicación web pregunta cuál |
| **Página web** | Una página web, en una ventana de navegador propia | El navegador en el que se ejecuta una tarjeta, en una sesión limpia o en un perfil guardado |
| **Android** | Un emulador o un teléfono en marcha | Las herramientas del propio dispositivo, a través de `adb` |
| **Simulador de iOS** | Un simulador en marcha | `simctl` de Xcode |

**Pantalla.** Los navegadores dejan que una página capture la pantalla solo si
está abierta en una dirección segura, así que abre Sentinel en
`http://127.0.0.1` o `http://localhost`. Chrome, Edge, Firefox y Safari pueden
hacerlo. **Grabar también el sonido** añade el sonido de la pestaña o del
ordenador, cuando el navegador lo ofrece. Una grabación termina con
**Dejar de grabar**, o cuando dejas de compartir en la barra del propio
navegador.

**Página web.** Escribe la dirección y pulsa **Abrir la página**. La página se
abre en una ventana visible, donde la usas como siempre: iniciar sesión,
desplazarte, abrir un menú. La captura de pantalla y la grabación son de esa
ventana. **Cerrar el navegador** la cierra.

**Android y simulador de iOS.** Inicia primero el dispositivo en la página
Dispositivos; la lista muestra los dispositivos en marcha, y
**Mirar de nuevo** la vuelve a leer. Android graba en partes de tres minutos,
que se unen en un solo vídeo. Un iPhone real se captura desde el
[Inspector](inspector.md), que llega a él a través de Appium.

<a id="a-shortcut-for-a-screenshot"></a>

## Un atajo para la captura de pantalla

Un atajo de teclado hace una captura de la pantalla desde cualquier página de
Sentinel. Defínelo en la página Configuración, en **Capturas de pantalla**: haz
clic en el cuadro que hay bajo **Atajo de la captura de pantalla** y pulsa las
teclas; el cuadro muestra las teclas mientras las mantienes pulsadas. Un atajo
es `Ctrl`, `Alt` o `Command` junto con otra tecla, o una tecla de función. Se
guarda para el navegador en el que estás, y **Quitar el atajo** lo quita.

Pulsa las teclas, y el navegador pregunta qué pantalla, ventana o pestaña
capturar. La imagen tomada se muestra entonces sobre la página: arrastra sobre
la zona que quieres conservar, o pulsa `Enter` para conservar la imagen entera.
Con `Esc` no se hace ninguna captura. La imagen se guarda en la biblioteca como
cualquier otra. Las teclas se oyen mientras una página de Sentinel está
delante: un navegador no entrega a una página las teclas que se pulsan en otro
sitio.

<a id="file-names"></a>

## Nombres de archivo

Una captura se llama `image` o `video`, seguido de la hora en que se hizo, al
segundo, y después de lo que muestra:

- un dispositivo: su modelo y su sistema, como `Pixel-9-Android-16`;
- una página web: el navegador y su versión, tras el teléfono o la tableta que
  imita el navegador, cuando la configuración elige uno;
- la pantalla: el sistema del ordenador y su versión, como `macOS-27.2`.

```text
image-2026-12-06_15-30-45-Pixel-9-Android-16.png
video-2026-12-06_15-31-02-iPhone-17-iOS-26.5.mp4
image-2026-12-06_15-32-10-Chromium-143.0.7499.40.png
video-2026-12-06_15-33-00-macOS-27.2.mp4
```

Un nombre que ya existe recibe `-2`, `-3` y así sucesivamente.

<a id="formats-and-folder"></a>

## Formatos y carpeta

Se ajustan en la página Configuración, en **Capturas de pantalla** (o en
`[tool.sentinel.screen_captures]`):

| Ajuste | Opciones | Al principio |
|---|---|---|
| **Carpeta** | Dentro del proyecto, o una ruta completa | `.sentinel/captures` |
| **Imágenes** | PNG, JPEG o WebP | PNG |
| **Calidad de JPEG y WebP** | De 1 a 100 | 90 |
| **Vídeos** | MP4 (H.264), WebM (VP9) o GIF | MP4 |

```toml
[tool.sentinel.screen_captures]
folder = ".sentinel/captures"
image_format = "png"     # png, jpeg or webp
image_quality = 90       # JPEG and WebP, from 1 to 100
video_format = "mp4"     # mp4, webm or gif
```

PNG mantiene nítido el texto. MP4 se reproduce en todas partes. GIF no tiene
sonido y cabe en un informe de error. Sentinel convierte con FFmpeg, que viene
con él en el paquete `imageio-ffmpeg`: no hay que instalar nada. El vídeo de
un dispositivo ya es MP4, así que se guarda tal cual cuando se elige MP4.

<a id="the-library"></a>

## La biblioteca

Debajo del panel, **Biblioteca** muestra cada captura de la carpeta, la más
reciente primero. **Imágenes** y **Vídeos** muestran solo un tipo, y el cuadro
de búsqueda encuentra una captura por su nombre. Pulsa una captura para verla
en grande o reproducir un vídeo; allí se puede descargar o eliminar. Antes de
eliminar se pregunta. Un archivo que pongas tú en la carpeta también aparece.

<a id="drawing-on-a-picture"></a>

## Dibujar sobre una imagen

Pulsa **Editar** en una imagen de la biblioteca para dibujar sobre ella. Las
herramientas están arriba:

| Herramienta | Qué dibuja |
|---|---|
| **Flecha**, **Recuadro**, **Círculo** | Se arrastra sobre la imagen |
| **Lápiz** | Una línea por donde pasa el ratón |
| **Marcador** | Una franja de color transparente sobre lo que importa |
| **Nota** | Texto escrito donde haces clic, sobre una franja que lo mantiene legible |
| **Ocultar un dato privado** | Un recuadro negro sobre una contraseña, un nombre o una dirección |
| **Paso numerado**, **Marca de verificación**, **Cruz**, **Signo de exclamación**, **Signo de interrogación** | Un icono donde haces clic; los pasos se numeran solos |

**Elegir y mover** toma una forma para moverla, cambiarle el tamaño o girarla,
y un color o un grosor que elijas entonces la cambia. La tecla Supr quita las
formas elegidas, `Ctrl+Z` deshace y `Ctrl+Shift+Z` rehace (`Cmd` en un Mac).

**Guardar** guarda la imagen como una captura nueva junto a la original, con
`-edited` añadido al nombre, en el formato que indica la configuración. Las
formas también se guardan, en `.edits` dentro de la carpeta: al volver a abrir
la imagen editada aparecen, todavía movibles, y guardar la reemplaza. La
original nunca cambia. El editor se basa en
[Fabric.js](https://fabricjs.com/), que viene con Sentinel.

<a id="cutting-a-video"></a>

## Recortar un vídeo

Pulsa **Recortar** en un vídeo de la biblioteca para acortar sus extremos o
quitarle partes. Pausa el vídeo donde empieza o termina una parte; el botón
junto a cada tiempo toma ese momento, o escribe el tiempo en segundos.

| Zona | Qué hace |
|---|---|
| **Conservar** | **Inicio (segundos)** y **Fin (segundos)** acortan el principio y el final |
| **Quitar una parte** | **Desde (segundos)** y **Hasta (segundos)** eligen una parte, y **Quitar** la quita; el botón de al lado la devuelve |
| **Conservar el sonido** | Desactivado, el vídeo se guarda sin sonido |

La barra bajo el vídeo muestra las partes que se conservan, y mientras se
reproduce se saltan las partes quitadas, así que se ve como se guardará.

**Guardar** guarda el vídeo recortado como una captura nueva junto al
original, con `-edited` añadido al nombre, en el formato que indica la
configuración; FFmpeg lo corta con precisión de una décima de segundo. Los
cortes también se guardan, en `.edits`: al volver a abrir el vídeo recortado
aparece el original con los mismos cortes, y guardar lo vuelve a recortar.
