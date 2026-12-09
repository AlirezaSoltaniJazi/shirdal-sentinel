# Preparar un Mac para Android e iOS

Forma parte de la [documentación de Sentinel en español](README.md).

## Preparar un Mac para Android e iOS

Las tarjetas web y API solo necesitan Sentinel y un navegador. Las tarjetas
Android e iOS manejan un dispositivo mediante [Appium](https://appium.io), que
necesita las herramientas de abajo. Instálelas una vez. Los comandos usan
[Homebrew](https://brew.sh): instálelo primero si `brew` no está.

Después de cada paso, la **Comprobación de salud de las plataformas** en la
página Sistema, o `uv run sentinel health`, dice qué está en su sitio y qué
falta todavía.

### Para ambos: Node.js y Appium

```bash
brew install node          # brings npm, which installs Appium
npm install -g appium
```

Una ejecución arranca Appium por sí misma, y lo detiene después, así que no
hay nada que mantener encendido.

### Android

1. **Android Studio**, que trae el SDK de Android, `adb` y el emulador:

   ```bash
   brew install --cask android-studio
   ```

   Ábralo una vez y deje que termine su asistente de configuración: pone el
   SDK en `~/Library/Android/sdk`.
2. **Las herramientas del SDK.** En Android Studio: Settings, Languages &
   Frameworks, Android SDK, SDK Tools. Marque **Android SDK Build-Tools**,
   **Android SDK Platform-Tools** y **Android Emulator**, y aplique.
3. **Decir dónde está el SDK.** Appium lo busca bajo `ANDROID_HOME`. Añada
   estas líneas a `~/.zshrc`:

   ```bash
   export ANDROID_HOME="$HOME/Library/Android/sdk"
   export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
   ```

   La segunda línea es para usted: con ella, `adb devices` funciona en un
   terminal.
4. **Java.** Appium necesita un Java bajo `JAVA_HOME`. Android Studio trae
   uno; la comprobación de salud lo encuentra y da la línea
   `export JAVA_HOME=...` para copiar en `~/.zshrc`. Sin el de Android
   Studio:

   ```bash
   brew install openjdk@17
   export JAVA_HOME="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
   ```
5. **El driver de Android de Appium:**

   ```bash
   appium driver install uiautomator2
   ```
6. **Un dispositivo.** Un emulador: Android Studio, Device Manager, el signo
   más. Una imagen de sistema sin Play Store («Google APIs») permite a
   Sentinel leer los datos y la red de cualquier app. O un teléfono: active la
   depuración USB en sus opciones de desarrollador y conéctelo.

### iOS

Las apps iOS solo se prueban en un Mac: Xcode no funciona en ningún otro
sitio.

1. **Xcode**, desde el App Store. Ábralo una vez y luego deje que termine
   desde un terminal:

   ```bash
   sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
   sudo xcodebuild -license accept
   sudo xcodebuild -runFirstLaunch
   ```
2. **Un runtime del simulador iOS:** Xcode, Settings, Components, o

   ```bash
   xcodebuild -downloadPlatform iOS
   ```
3. **El driver de iOS de Appium:**

   ```bash
   appium driver install xcuitest
   ```
4. **Un dispositivo.** El runtime trae simuladores: arranque uno en la página
   Dispositivos. La primera ejecución en un simulador tarda unos minutos,
   mientras Appium construye la app auxiliar que lo maneja. Un iPhone real
   necesita también su equipo de desarrolladores de Apple: vea
   [Dispositivos reales](devices.md#real-devices).

### Para los registros

| Para | Instalar |
|---|---|
| El registro de red de un dispositivo | `brew install mitmproxy`, o `uv add "shirdal-sentinel[network]"` junto a Sentinel |
| El registro de un iPhone real | `brew install libimobiledevice` |

El registro de un dispositivo Android y de un simulador, un vídeo de la
pantalla del dispositivo, y el registro de red y la consola de un navegador
no necesitan nada más.

### Comprobar

Arranque Sentinel desde un terminal nuevo, para que vea las líneas añadidas a
`~/.zshrc`, y mire la comprobación de salud:

```bash
uv run sentinel health            # everything
uv run sentinel health android    # one platform; ends with 1 while something is missing
```

Cada plataforma debería decir **Listo**. Después arranque un dispositivo en la
página Dispositivos y ejecute **Example: Record shop app (Android)** o
**(iOS)**: instala la app de demostración que viene con Sentinel y se ejecuta
en ella.

<a id="platform-health-check"></a>

## Comprobación de salud de las plataformas

¿Está instalado todo lo que necesita una plataforma? La página **Sistema** lo
responde por plataforma, y también `sentinel health`. Cada elemento dice si
está en su sitio, qué versión es y cómo arreglarlo, con el comando para copiar
cuando un comando lo hace. La comprobación solo mira: no instala nada y no
cambia nada.

| Plataforma | Qué se busca |
|---|---|
| Web | El navegador que usan las ejecuciones, según la configuración, y los otros que una tarjeta puede pedir: Chrome, Edge, y Chromium, Firefox y WebKit de Playwright. El grabador de vídeo, necesario cuando las ejecuciones graban vídeo |
| Android | El SDK de Android y si `ANDROID_HOME` apunta a él, `adb`, las build tools del SDK, el programa del emulador, un dispositivo en el que ejecutar (un emulador o un teléfono), Java, Node.js, Appium y su driver `uiautomator2` |
| iOS | Xcode (completo, con su primer arranque hecho), un runtime del simulador iOS, un dispositivo en el que ejecutar (un simulador o un iPhone), Node.js, Appium y su driver `xcuitest` |
| Extras | mitmproxy para el registro de red, e `idevicesyslog` para el registro de un iPhone real |

Una plataforma está **Listo**, tiene **cosas que arreglar**, o está **Sin
configurar**: su base (el SDK de Android, Xcode) no está en absoluto, lo que
no es un fallo para quien solo prueba una plataforma. Un elemento marcado como
opcional no frena a una plataforma.

La comprobación mira desde donde se ejecuta Sentinel, así que ve lo que ve una
ejecución. Una herramienta que solo conoce un terminal (su carpeta la añade al
`PATH` el archivo de arranque de ese terminal) falta cuando Sentinel se
arrancó desde otro sitio. Otras dos cosas que encuentra y que se pasan por
alto fácilmente: un SDK que Sentinel encuentra en su lugar habitual mientras
`ANDROID_HOME` no está definido, que es lo que necesita Appium; y un
`JAVA_HOME` que apunta a una carpeta sin Java.

Cuando Appium se ejecuta en otro ordenador (`appium_url`), solo se comprueba
si responde: sus drivers no se pueden leer desde aquí.

```bash
uv run sentinel health                 # every platform
uv run sentinel health android ios     # only these
uv run sentinel health web --json      # as JSON, for another program
```

El comando termina con 1 cuando hay algo que arreglar. Una plataforma nunca
configurada solo cuenta si se nombra: en un ordenador sin SDK de Android,
`sentinel health android` termina con 1 y `sentinel health` no.

La comprobación funciona en macOS, Linux y Windows, y lo que dice para
instalar algo se ajusta al sistema en el que se ejecuta. En Linux busca además
KVM, que el emulador de Android necesita. Probado a mano solo en un Mac: para
Linux y Windows, unas pruebas hacen las veces de esos sistemas.
