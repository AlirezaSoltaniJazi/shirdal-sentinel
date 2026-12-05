# Navegador, ventana y sesiones

Parte de la [documentación de Sentinel en español](README.md).

**Navegador.** Se elige en la página Configuración (o con
`[tool.sentinel.browser] name`), y una tarjeta puede hacer la elección por sí
misma (`session: {browser: edge}`):

| Nombre | Navegador | Procede de |
|---|---|---|
| `chrome` (predeterminado) | Google Chrome | Instalado en tu ordenador |
| `edge` | Microsoft Edge | Instalado en tu ordenador |
| `firefox` | Firefox | La compilación propia de Playwright |
| `webkit` | El motor de Safari, WebKit | La compilación propia de Playwright; no la propia app Safari |
| `chromium` | Chromium | La compilación propia de Playwright |
| `chrome-beta`, `chrome-canary`, `edge-beta`, `edge-dev` | Las versiones que vienen después de la estable | Instalado en tu ordenador |

Los pasos compilados no están ligados a ningún navegador, así que la misma
tarjeta se ejecuta en todos. `uv run playwright install webkit firefox chromium`
descarga las compilaciones de Playwright.

**Versión del navegador.** La versión de un navegador es la que está
instalada. Chrome y Edge se ejecutan tal como están en el ordenador, y sus
canales Beta, Dev y Canary son navegadores propios en la lista de arriba.
Chromium, Firefox y WebKit vienen con Playwright, una versión fija por cada
versión de Playwright (la página Sistema muestra cuál). Para usar otra versión,
apunta `[tool.sentinel.browser] executable_path` al programa de ese navegador;
debe ser de la misma familia que `name`.

**Dispositivo (modo responsive).** `device` y `landscape`: tres tamaños de
escritorio y uno a medida, 41 teléfonos y 6 tabletas, del iPhone SE al iPhone
17 Pro Max y del Pixel 5 al Pixel 10 Pro XL, más las gamas Galaxy S, A, Z y
Tab. Los teléfonos y las tabletas toman el tamaño de pantalla, el user agent,
la densidad de píxeles y la entrada táctil de la lista de dispositivos de
Playwright, como el modo responsive de Chrome. Firefox aplica el tamaño, el
user agent y el táctil, pero no puede pasar una página a su diseño móvil. Una
página necesita una etiqueta `<meta name="viewport">` para maquetarse al ancho
de un teléfono, como en un teléfono real. Una tarjeta puede tener su propio
dispositivo (`session: {device: iphone-16}`).

**User agent.** `user_agent` sustituye lo que el navegador le dice a un sitio
que es, para el proyecto o para una tarjeta
(`session: {user_agent: "MyBot/1.0"}`).

**Conexión a internet.** `network`: `strong` (sin ralentizar, la
predeterminada), `medium` (1,6 Mbit/s, 150 ms de retardo), `weak` (500 kbit/s,
400 ms de retardo) u `offline`. Sin conexión funciona en todos los navegadores;
ralentizar la conexión solo se le puede pedir a Chrome, Edge y Chromium, y una
ejecución en otro navegador lo dice y no arranca. Un paso puede cambiar la
conexión en mitad de una tarjeta (consulta
[Acciones sobre el propio navegador](../steps.md#actions-on-the-browser-itself)).

**Ventana.** Cada tarjeta elige **Ventana visible (headed)**, la
predeterminada, u **Oculto (headless)** en sus ajustes
(`session: {headless: true}` en el archivo). `--sentinel-headless` y
`--sentinel-headed` se imponen a todas las tarjetas durante una sesión. En una
máquina sin pantalla, como la CI, las tarjetas se ejecutan siempre en headless.

**Sesión.** Una tarjeta se ejecuta por defecto en una **sesión limpia**: un
perfil desechable sin cookies. Para probar detrás de un inicio de sesión, crea
un **perfil guardado** en la página Perfiles (o
`uv run sentinel profile open work --url https://example.com/login`), inicia
sesión a mano, cierra la ventana y elige el perfil en los ajustes de la
tarjeta. La **página de inicio** de un perfil se guarda con él y se abre cada
vez que abres el navegador del perfil. El nombre y la página de inicio se
pueden cambiar después en la página Perfiles: cada perfil se guarda con un id
fijo, así que al renombrarlo conserva sus inicios de sesión y las tarjetas que
lo usan. Los inicios de sesión se guardan por separado para cada navegador.
Sentinel guarda también las cookies de sesión del perfil, que un navegador
normalmente olvida al cerrarse, de modo que los inicios de sesión que solo viven
en ellas duran hasta que el propio sitio termina la sesión.
