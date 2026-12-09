# Gjøre klar en Mac for Android og iOS

Del av [Sentinel-dokumentasjonen på norsk](README.md).

## Gjøre klar en Mac for Android og iOS

Nett- og API-kort trenger bare Sentinel og en nettleser. Android- og iOS-kort
styrer en enhet via [Appium](https://appium.io), som trenger verktøyene
nedenfor. Installer dem én gang. Kommandoene bruker
[Homebrew](https://brew.sh): installer det først hvis `brew` ikke finnes.

Etter hvert trinn sier **Helsesjekk for plattformene** på siden System,
eller `uv run sentinel health`, hva som er på plass og hva som fortsatt
mangler.

### For begge: Node.js og Appium

```bash
brew install node          # brings npm, which installs Appium
npm install -g appium
```

En kjøring starter Appium selv, og stopper det etterpå, så det er ingenting
som må holdes i gang.

### Android

1. **Android Studio**, som har med Android SDK, `adb` og emulatoren:

   ```bash
   brew install --cask android-studio
   ```

   Åpne det én gang og la oppsettsveiviseren gjøre seg ferdig: den legger SDK
   i `~/Library/Android/sdk`.
2. **SDK-verktøyene.** I Android Studio: Settings, Languages & Frameworks,
   Android SDK, SDK Tools. Kryss av for **Android SDK Build-Tools**,
   **Android SDK Platform-Tools** og **Android Emulator**, og bruk.
3. **Si hvor SDK ligger.** Appium ser etter den under `ANDROID_HOME`. Legg til
   disse linjene i `~/.zshrc`:

   ```bash
   export ANDROID_HOME="$HOME/Library/Android/sdk"
   export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
   ```

   Den andre linjen er for deg: med den virker `adb devices` i en terminal.
4. **Java.** Appium trenger en Java under `JAVA_HOME`. Android Studio har med
   en; helsesjekken finner den og gir linjen `export JAVA_HOME=...` som
   kopieres inn i `~/.zshrc`. Uten den fra Android Studio:

   ```bash
   brew install openjdk@17
   export JAVA_HOME="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
   ```
5. **Appiums Android-driver:**

   ```bash
   appium driver install uiautomator2
   ```
6. **En enhet.** En emulator: Android Studio, Device Manager, plusstegnet. Et
   systembilde uten Play Store («Google APIs») lar Sentinel lese dataene og
   nettverket til enhver app. Eller en telefon: slå på USB-feilsøking i
   utvikleralternativene og koble den til.

### iOS

iOS-apper testes bare på en Mac: Xcode kjører ingen andre steder.

1. **Xcode**, fra App Store. Åpne det én gang, og la det så gjøre seg ferdig
   fra en terminal:

   ```bash
   sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
   sudo xcodebuild -license accept
   sudo xcodebuild -runFirstLaunch
   ```
2. **En iOS-simulatorruntime:** Xcode, Settings, Components, eller

   ```bash
   xcodebuild -downloadPlatform iOS
   ```
3. **Appiums iOS-driver:**

   ```bash
   appium driver install xcuitest
   ```
4. **En enhet.** Runtimen har med simulatorer: start en på siden Enheter.
   Første kjøring på en simulator tar noen minutter, mens Appium bygger
   hjelpeappen som styrer den. En ekte iPhone trenger også Apple-utviklerteamet
   ditt: se [Ekte enheter](devices.md#real-devices).

### For loggene

| For | Installer |
|---|---|
| Nettverksloggen til en enhet | `brew install mitmproxy`, eller `uv add "shirdal-sentinel[network]"` ved siden av Sentinel |
| Loggen til en ekte iPhone | `brew install libimobiledevice` |

Loggen til en Android-enhet og en simulator, en video av skjermen på enheten,
og nettverksloggen og konsollen til en nettleser trenger ingenting mer.

### Sjekke

Start Sentinel fra en ny terminal, så den ser linjene som ble lagt til i
`~/.zshrc`, og se på helsesjekken:

```bash
uv run sentinel health            # everything
uv run sentinel health android    # one platform; ends with 1 while something is missing
```

Hver plattform skal si **Klar**. Start så en enhet på siden Enheter og kjør
**Example: Record shop app (Android)** eller **(iOS)**: det installerer
demoappen som følger med Sentinel og kjører på den.

<a id="platform-health-check"></a>

## Helsesjekk for plattformene

Er alt en plattform trenger, installert? Siden **System** svarer på det per
plattform, og det gjør `sentinel health` også. Hvert punkt sier om det er på
plass, hvilken versjon det er og hvordan det rettes, med kommandoen å kopiere
når en kommando gjør det. Sjekken bare ser: den installerer ingenting og
endrer ingenting.

| Plattform | Hva det ses etter |
|---|---|
| Web | Nettleseren kjøringene bruker, etter innstillingene, og de andre et kort kan be om: Chrome, Edge, og Playwrights Chromium, Firefox og WebKit. Videoopptakeren, som trengs når kjøringer tar opp video |
| Android | Android SDK og om `ANDROID_HOME` peker på den, `adb`, SDK-ets build tools, emulatorprogrammet, en enhet å kjøre på (en emulator eller en telefon), Java, Node.js, Appium og driveren `uiautomator2` |
| iOS | Xcode (fullt, med første oppstart gjort), en iOS-simulatorruntime, en enhet å kjøre på (en simulator eller en iPhone), Node.js, Appium og driveren `xcuitest` |
| Ekstra | mitmproxy for nettverksloggen, og `idevicesyslog` for loggen til en ekte iPhone |

En plattform er **Klar**, har **ting å rette opp**, eller er **Ikke satt
opp**: grunnlaget (Android SDK, Xcode) finnes ikke i det hele tatt, noe som
ikke er en feil for den som bare tester én plattform. Et punkt merket som
valgfritt holder ikke en plattform tilbake.

Sjekken ser fra der Sentinel kjører, så den ser det en kjøring ser. Et verktøy
bare en terminal kjenner (mappen legges til `PATH` av terminalens
oppstartsfil), mangler når Sentinel ble startet et annet sted. To andre ting
den finner og som lett blir oversett: en SDK som Sentinel finner på vanlig
sted mens `ANDROID_HOME` ikke er satt, som Appium trenger; og en `JAVA_HOME`
som peker på en mappe uten Java.

Når Appium kjører på en annen datamaskin (`appium_url`), sjekkes bare om den
svarer: driverne kan ikke leses herfra.

```bash
uv run sentinel health                 # every platform
uv run sentinel health android ios     # only these
uv run sentinel health web --json      # as JSON, for another program
```

Kommandoen avslutter med 1 når noe må rettes. En plattform som aldri er satt
opp, teller bare når den nevnes: på en datamaskin uten Android SDK avslutter
`sentinel health android` med 1, og `sentinel health` gjør det ikke.

Sjekken kjører på macOS, Linux og Windows, og det den sier for å installere
noe, passer til systemet den kjører på. På Linux ser den også etter KVM, som
Android-emulatoren trenger. Prøvd for hånd bare på en Mac: for Linux og
Windows står tester i stedet for disse systemene.
