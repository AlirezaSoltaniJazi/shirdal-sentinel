# Tarjetas Android

Forma parte de la [documentación de Sentinel en español](README.md).

Una tarjeta Android prueba una app en un teléfono, una tableta o un emulador.
Se escribe como una tarjeta web: los mismos tipos de paso, las mismas
comprobaciones, pasos en palabras sencillas que Claude compila una vez, y que
se reproducen sin IA.

```yaml
name: Search for a record
platform: android
app:
  id: com.example.shop          # the app's package name
steps:
- type: action
  text: search for blue
- type: assert
  text: the status says 3 records
- type: action
  text: open Blue Train
- type: assert
  text: the add to basket button is enabled
```

En la app web, elija **Android** en la página Tarjetas y pulse
**Nueva tarjeta**.

## Qué necesita

- **Un dispositivo**: un emulador del Device Manager de Android Studio, o un
  teléfono con la depuración USB activada. `adb devices` debe listarlo.
- **[Appium](https://appium.io)** con su driver de Android:
  `npm install -g appium`, y luego `appium driver install uiautomator2`.
  Appium necesita Java y el SDK de Android (`ANDROID_HOME`).

Sentinel habla con Appium por sí mismo y no añade ningún paquete de Python
para ello. Cuando Appium no está en marcha, una ejecución lo arranca y lo
detiene después.
[Preparar un Mac para Android e iOS](setup-mac.md)
recorre toda la instalación, paso a paso.
`uv run sentinel health android` dice cuáles de estos están en su sitio: vea
[Comprobación de salud de las plataformas](setup-mac.md#platform-health-check).

**Configuración › Teléfonos, tabletas y emuladores**, o `pyproject.toml`:

```toml
[tool.sentinel.mobile]
appium_url = "http://127.0.0.1:4723"
start_appium = true     # start Appium for a run when nothing answers there
device = ""             # a serial number from 'adb devices'; empty: the one connected
```

## La app de una tarjeta

| `app` | Qué es |
|---|---|
| `id` | El nombre de paquete de la app, como `com.example.shop`. La ejecución abre esta app antes del primer paso |
| `file` | Un archivo `.apk` que se instala primero, como ruta desde la carpeta del proyecto. Vacío: la app ya está en el dispositivo |
| `clear: true` | Los datos de la app se borran antes de la ejecución, para que arranque como tras instalarla |
| `device` | El dispositivo en el que ejecutar, por su número de serie. Vacío: como diga la configuración |

## Pasos en una app

| Paso | En una app |
|---|---|
| Navegar | `open the app` arranca de nuevo la app de la tarjeta. Con un enlace (`open shop://records/8`) la app abre ese enlace; con un nombre de paquete (`open com.android.settings`) esa app pasa al frente |
| Acción | `click` toca, `fill` escribe en un campo (y con `submit` pulsa Intro), `clear`, `check` y `uncheck` para un interruptor o una casilla, `select`, `double_click`, `wait`, `wait_until`, y las de abajo |
| Comprobación | `visible`, `hidden`, `enabled`, `disabled`, `checked`, `unchecked`, `focused`, `text`, `each_text`, `count`, `value` y `attribute`. `url` compara `package/activity`, la pantalla en la que está la app |

Acciones que solo tiene una app, ofrecidas también como acciones ya hechas:

| Opciones | Qué hace |
|---|---|
| `verb: press`, `value: back` | Pulsa una tecla del dispositivo: `back`, `home`, `enter`, `search`, `tab`, `delete`, `menu`, `recents` y las flechas |
| `verb: swipe`, `value: up` | Arrastra un dedo hacia `up`, `down`, `left` o `right`. Hacia arriba muestra lo que está más abajo. Con un localizador, dentro de esa lista |
| `verb: long_press` | Mantiene un dedo sobre un elemento |

**Desplazamiento.** Una app solo tiene la parte de una lista larga que se
muestra. Un paso cuyo elemento no está en la pantalla se desplaza hacia abajo
y luego hacia arriba, buscándolo, antes de fallar. Un paso marcado `optional`
y una comprobación de salto no lo hacen.

## Localizadores en una app

Las mismas estrategias que en una página, leídas de lo que Android dice de una
vista:

| Estrategia | Encuentra | Ejemplo |
|---|---|---|
| `test_id` | El id de la vista, con o sin su paquete | `{strategy: test_id, value: search_button}` |
| `label` | Su descripción de contenido, que dice un lector de pantalla | `{strategy: label, value: Open basket}` |
| `role` | Lo que es (`button`, `textbox`, `text`, `heading`, `switch`, `checkbox`, `radio`, `img`, `combobox`, `slider`, `list`), con `name` como su texto | `{strategy: role, value: button, name: Search}` |
| `text` | Su texto | `{strategy: text, value: Blue Train}` |
| `placeholder` | La pista de un campo vacío | `{strategy: placeholder, value: Search records}` |
| `xpath` | Una ruta por las vistas, o condiciones sobre sus atributos | `{strategy: xpath, value: "//*[contains(@text, 'Box')]"}` |

CSS, alt y title pertenecen a las páginas web y no encuentran nada en una app.
Cuando Claude compila un paso, se prueba primero el id de una vista: se
mantiene cuando cambia la redacción. Los demás localizadores se guardan como
alternativas, igual que en una página.

## Una tarjeta en varias plataformas

Una petición va por la API en cualquier tarjeta, así que una tarjeta Android
puede preparar sus datos mediante la API y comprobar la app, con los valores
que guardó el paso de API. Un paso de una tarjeta web puede nombrar
`platform: android`, y la ejecución abre entonces el navegador y la app.

```yaml
name: An order placed through the API shows in the app
platform: android
app: {id: com.example.shop}
start_url: https://shop.example      # where a request's path is added
steps:
- type: request
  text: POST /api/orders
  options:
    body: {record_id: 8}
    save: {record: body.record}
- type: action
  text: open my orders
- type: assert
  text: the order of {{record}} is listed
```

## La app de demostración y su tarjeta de ejemplo

Sentinel trae una pequeña app Android, la Record Shop, como el sitio de
demostración para las tarjetas web. **Example: Record shop app (Android)** la
instala en el dispositivo conectado y se ejecuta sobre ella: la tarjeta la
nombra como `file: sentinel:record-shop.apk`. Su código fuente y su script de
compilación están en `demo_app/android/`.

## Donde no hay dispositivo

Una tarjeta Android o iOS que no encuentra Appium o un dispositivo no pasa:
termina con un error que dice qué falta. La plataforma de una tarjeta es un
marcador de pytest, así que una máquina sin dispositivo, como la mayoría de
las máquinas de CI, deja fuera esas tarjetas:

```bash
uv run pytest cards -m "not android and not ios"
```

## Lo que las tarjetas Android aún no hacen

- Los análisis de accesibilidad, las comprobaciones de localización y los
  pasos de extracción solo funcionan en un navegador, y `sentinel check` lo
  indica.
- Una tarjeta libre solo funciona en un navegador.
- Lo que hay dentro de una vista web de una app solo se ve hasta donde Android
  lo describe.
- Una ejecución solo arranca un emulador cuando la ejecución lo nombra: vea
  [Dispositivos](../devices.md).
