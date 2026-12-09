# Preparare un Mac per Android e iOS

Fa parte della [documentazione di Sentinel in italiano](README.md).

## Preparare un Mac per Android e iOS

Le schede web e API hanno bisogno solo di Sentinel e di un browser. Le schede
Android e iOS guidano un dispositivo tramite [Appium](https://appium.io), che
ha bisogno degli strumenti qui sotto. Installateli una volta. I comandi usano
[Homebrew](https://brew.sh): installatelo prima se `brew` non c'è.

Dopo ogni passo, il **Controllo di salute delle piattaforme** nella pagina
Sistema, o `uv run sentinel health`, dice cosa è a posto e cosa manca ancora.

### Per entrambi: Node.js e Appium

```bash
brew install node          # brings npm, which installs Appium
npm install -g appium
```

Un'esecuzione avvia Appium da sé, e poi lo ferma, quindi non c'è nulla da
tenere acceso.

### Android

1. **Android Studio**, che porta l'SDK Android, `adb` e l'emulatore:

   ```bash
   brew install --cask android-studio
   ```

   Apritelo una volta e lasciate che la sua procedura guidata finisca: mette
   l'SDK in `~/Library/Android/sdk`.
2. **Gli strumenti dell'SDK.** In Android Studio: Settings, Languages &
   Frameworks, Android SDK, SDK Tools. Spuntate **Android SDK Build-Tools**,
   **Android SDK Platform-Tools** e **Android Emulator**, e applicate.
3. **Dire dov'è l'SDK.** Appium lo cerca sotto `ANDROID_HOME`. Aggiungete
   queste righe a `~/.zshrc`:

   ```bash
   export ANDROID_HOME="$HOME/Library/Android/sdk"
   export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
   ```

   La seconda riga è per voi: con essa `adb devices` funziona in un
   terminale.
4. **Java.** Appium ha bisogno di un Java sotto `JAVA_HOME`. Android Studio ne
   porta uno; il controllo di salute lo trova e dà la riga
   `export JAVA_HOME=...` da copiare in `~/.zshrc`. Senza quello di Android
   Studio:

   ```bash
   brew install openjdk@17
   export JAVA_HOME="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
   ```
5. **Il driver Android di Appium:**

   ```bash
   appium driver install uiautomator2
   ```
6. **Un dispositivo.** Un emulatore: Android Studio, Device Manager, il segno
   più. Un'immagine di sistema senza Play Store («Google APIs») permette a
   Sentinel di leggere i dati e la rete di qualsiasi app. Oppure un telefono:
   attivate il debug USB nelle sue opzioni sviluppatore e collegatelo.

### iOS

Le app iOS si testano solo su un Mac: Xcode non gira da nessun'altra parte.

1. **Xcode**, dall'App Store. Apritelo una volta, poi lasciatelo finire da un
   terminale:

   ```bash
   sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
   sudo xcodebuild -license accept
   sudo xcodebuild -runFirstLaunch
   ```
2. **Un runtime del simulatore iOS:** Xcode, Settings, Components, oppure

   ```bash
   xcodebuild -downloadPlatform iOS
   ```
3. **Il driver iOS di Appium:**

   ```bash
   appium driver install xcuitest
   ```
4. **Un dispositivo.** Il runtime porta dei simulatori: avviatene uno nella
   pagina Dispositivi. La prima esecuzione su un simulatore richiede qualche
   minuto, mentre Appium costruisce l'app di supporto che lo guida. Un iPhone
   reale ha bisogno anche del vostro team di sviluppatori Apple: vedi
   [Dispositivi reali](devices.md#real-devices).

### Per i log

| Per | Installare |
|---|---|
| Il log di rete di un dispositivo | `brew install mitmproxy`, o `uv add "shirdal-sentinel[network]"` accanto a Sentinel |
| Il log di un iPhone reale | `brew install libimobiledevice` |

Il log di un dispositivo Android e di un simulatore, un video dello schermo
del dispositivo, e il log di rete e la console di un browser non hanno bisogno
di altro.

### Verificare

Avviate Sentinel da un nuovo terminale, così vede le righe aggiunte a
`~/.zshrc`, e guardate il controllo di salute:

```bash
uv run sentinel health            # everything
uv run sentinel health android    # one platform; ends with 1 while something is missing
```

Ogni piattaforma dovrebbe dire **Pronto**. Poi avviate un dispositivo nella
pagina Dispositivi ed eseguite **Example: Record shop app (Android)** o
**(iOS)**: installa l'app dimostrativa che arriva con Sentinel e gira su di
essa.

<a id="platform-health-check"></a>

## Controllo di salute delle piattaforme

Tutto ciò di cui una piattaforma ha bisogno è installato? La pagina
**Sistema** risponde per piattaforma, e così `sentinel health`. Ogni voce dice
se è a posto, che versione è e come sistemarla, con il comando da copiare
quando un comando lo fa. Il controllo guarda soltanto: non installa nulla e
non cambia nulla.

| Piattaforma | Cosa si cerca |
|---|---|
| Web | Il browser che usano le esecuzioni, secondo le impostazioni, e gli altri che una scheda può chiedere: Chrome, Edge, e Chromium, Firefox e WebKit di Playwright. Il registratore video, necessario quando le esecuzioni registrano video |
| Android | L'SDK Android e se `ANDROID_HOME` lo indica, `adb`, i build tools dell'SDK, il programma dell'emulatore, un dispositivo su cui girare (un emulatore o un telefono), Java, Node.js, Appium e il suo driver `uiautomator2` |
| iOS | Xcode (completo, con il primo avvio fatto), un runtime del simulatore iOS, un dispositivo su cui girare (un simulatore o un iPhone), Node.js, Appium e il suo driver `xcuitest` |
| Extra | mitmproxy per il log di rete, e `idevicesyslog` per il log di un iPhone reale |

Una piattaforma è **Pronto**, ha **cose da sistemare**, o è **Non
configurato**: la sua base (l'SDK Android, Xcode) non c'è affatto, il che non
è un difetto per chi testa una sola piattaforma. Una voce marcata facoltativa
non trattiene una piattaforma.

Il controllo guarda da dove gira Sentinel, quindi vede ciò che vede
un'esecuzione. Uno strumento che solo un terminale conosce (la sua cartella è
aggiunta al `PATH` dal file di avvio di quel terminale) manca quando Sentinel
è stato avviato altrove. Altre due cose che trova e che sfuggono facilmente:
un SDK che Sentinel trova al suo posto abituale mentre `ANDROID_HOME` non è
impostato, che è ciò di cui Appium ha bisogno; e un `JAVA_HOME` che indica una
cartella senza Java.

Quando Appium gira su un altro computer (`appium_url`), si verifica solo se
risponde: i suoi driver non si possono leggere da qui.

```bash
uv run sentinel health                 # every platform
uv run sentinel health android ios     # only these
uv run sentinel health web --json      # as JSON, for another program
```

Il comando termina con 1 quando qualcosa va sistemato. Una piattaforma mai
configurata conta solo se nominata: su un computer senza SDK Android,
`sentinel health android` termina con 1 e `sentinel health` no.

Il controllo funziona su macOS, Linux e Windows, e ciò che dice per
installare una cosa è adatto al sistema su cui gira. Su Linux cerca anche KVM,
di cui l'emulatore Android ha bisogno. Provato a mano solo su un Mac: per
Linux e Windows, dei test fanno le veci di quei sistemi.
