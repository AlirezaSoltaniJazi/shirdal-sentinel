# Tarjetas iOS

Parte de la [documentación de Sentinel en español](README.md).

Una tarjeta iOS prueba una app en un simulador de iPhone. Se escribe como una
tarjeta Android, y como una tarjeta web: los mismos tipos de paso y
comprobaciones, pasos con palabras sencillas que Claude compila una vez, y
reproducciones sin IA.

```yaml
name: Search for a record
platform: ios
app:
  id: com.example.shop          # the app's bundle id
steps:
- type: action
  text: search for blue
- type: assert
  text: the status says 3 records
- type: action
  text: open Blue Train
- type: action
  text: go back
```

## Lo que necesita

- **Un Mac con Xcode**, y **un simulador en marcha**: arranca uno desde Xcode
  (Open Developer Tool › Simulator), o con `xcrun simctl boot "iPhone 17"`.
- **[Appium](https://appium.io)** con su controlador iOS:
  `npm install -g appium`, después `appium driver install xcuitest`.

`uv run sentinel health ios` dice cuáles están en su sitio: consulta
[Comprobación de salud de las plataformas](setup-mac.md#platform-health-check).
Instalarlos paso a paso:
[Preparar un Mac para Android e iOS](setup-mac.md).

Una ejecución usa el simulador que está en marcha, o arranca el que indica
(consulta [Dispositivos](devices.md)), sin su ventana. La primera ejecución
en un simulador tarda unos minutos: Appium construye la app auxiliar que lo
controla. Las ejecuciones siguientes arrancan en segundos.

```toml
[tool.sentinel.mobile]
ios_device = ""    # the id of a simulator, from 'xcrun simctl list devices'; empty: the one running
```

## En qué se diferencia de Android

| | En iOS |
|---|---|
| `app.id` | El bundle id de la app |
| `app.file` | Una carpeta `.app` compilada para el simulador, o un `.zip` o `.ipa` de ella |
| `app.clear` | Con `app.file`, la app se elimina y se instala de nuevo, en un simulador y en un iPhone. Sin él, se borra lo que la app guardó: solo en un simulador. Lo que la app puso en el llavero se conserva en ambos casos |
| `app.device` | El id de un simulador |
| Teclas (`verb: press`) | `enter`, `home` y `back`. Un iPhone no tiene tecla Atrás: `back` toca el botón de volver de la pantalla, y falla en una pantalla que no lo tiene |
| `verb: select` | También gira una rueda de selección hasta la fila que muestra el valor, escrito como lo muestra la rueda. El paso apunta a la rueda, por ejemplo `(//XCUIElementTypePickerWheel)[2]` para la segunda rueda de una fecha, o al campo que la abre. `verb: fill` sobre una rueda también la gira |
| `verb: type`, `verb: fill` | El texto va al campo que recibe el teclado cuando se toca el elemento. Cuando iOS no indica ningún campo, como en un código escrito en casillas, va al elemento que encontró el paso |
| `verb: scroll_to`, `value: bottom` | Desliza la página con impulsos hasta que deja de moverse, durante dos minutos como máximo |
| Comprobación `url` | Compara `bundle id/title of the screen` |

Los localizadores leen lo que iOS dice de una vista:

| Estrategia | Coincide con |
|---|---|
| `test_id` | El identificador de accesibilidad de la vista |
| `label` | Su etiqueta de accesibilidad, la que dice VoiceOver |
| `role` | Lo que es (`button`, `link`, `textbox`, `text`, `heading`, `switch`, `img`, `slider`, `combobox`, `list`, `dialog`), con `name` como su texto |
| `text` | Su etiqueta; en un campo, lo que contiene |
| `placeholder` | El texto de ejemplo de un campo vacío |
| `xpath` | Una ruta por las vistas, como `//XCUIElementTypeButton[@name='buy']` |

Deslizar, las pulsaciones largas, desplazarse hasta un elemento más abajo y
usar la API en la misma tarjeta funcionan como en Android.

## La app de demostración y su tarjeta de ejemplo

La app de demostración Record Shop existe también para iOS. **Example: Record
shop app (iOS)** la instala en el simulador en marcha
(`file: sentinel:record-shop-ios.zip`) y ejecuta los mismos pasos que el
ejemplo Android. Su código fuente y su script de compilación están en
`demo_app/ios/`.

## Lo que las tarjetas iOS aún no hacen

- Se puede elegir un iPhone real y una ejecución firma para tu equipo de Apple
  (consulta [Dispositivos reales](devices.md#real-devices)), pero no había
  ningún iPhone real a mano para probarlo: las tarjetas iOS se construyeron y
  probaron en simuladores.
- Una ejecución solo arranca un simulador cuando la ejecución lo indica:
  consulta [Dispositivos](devices.md).
- Como en Android: no hay análisis de accesibilidad, comprobaciones de
  localización, pasos Extraer ni tarjetas libres.
