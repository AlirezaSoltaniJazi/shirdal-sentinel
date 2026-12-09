# Een Mac klaarmaken voor Android en iOS

Onderdeel van de [documentatie van Sentinel in het Nederlands](README.md).

## Een Mac klaarmaken voor Android en iOS

Web- en API-kaarten hebben alleen Sentinel en een browser nodig. Android- en
iOS-kaarten besturen een apparaat via [Appium](https://appium.io), dat de
tools hieronder nodig heeft. Installeer ze één keer. De opdrachten gebruiken
[Homebrew](https://brew.sh): installeer dat eerst als `brew` er niet is.

Na elke stap zegt de **Gezondheidscheck van de platforms** op de pagina
Systeem, of `uv run sentinel health`, wat er klaarstaat en wat er nog
ontbreekt.

### Voor beide: Node.js en Appium

```bash
brew install node          # brings npm, which installs Appium
npm install -g appium
```

Een run start Appium zelf, en stopt het daarna, dus er hoeft niets te blijven
draaien.

### Android

1. **Android Studio**, dat de Android SDK, `adb` en de emulator meebrengt:

   ```bash
   brew install --cask android-studio
   ```

   Open het één keer en laat de installatie-assistent afronden: die zet de SDK
   in `~/Library/Android/sdk`.
2. **De tools van de SDK.** In Android Studio: Settings, Languages &
   Frameworks, Android SDK, SDK Tools. Vink **Android SDK Build-Tools**,
   **Android SDK Platform-Tools** en **Android Emulator** aan, en pas toe.
3. **Zeggen waar de SDK staat.** Appium zoekt hem onder `ANDROID_HOME`. Voeg
   deze regels toe aan `~/.zshrc`:

   ```bash
   export ANDROID_HOME="$HOME/Library/Android/sdk"
   export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
   ```

   De tweede regel is voor jou: daarmee werkt `adb devices` in een terminal.
4. **Java.** Appium heeft een Java nodig onder `JAVA_HOME`. Android Studio
   brengt er een mee; de gezondheidscheck vindt die en geeft de regel
   `export JAVA_HOME=...` om in `~/.zshrc` te kopiëren. Zonder die van Android
   Studio:

   ```bash
   brew install openjdk@17
   export JAVA_HOME="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
   ```
5. **De Android-driver van Appium:**

   ```bash
   appium driver install uiautomator2
   ```
6. **Een apparaat.** Een emulator: Android Studio, Device Manager, het
   plusteken. Een systeemimage zonder Play Store („Google APIs") laat Sentinel
   de gegevens en het netwerk van elke app lezen. Of een telefoon: zet
   USB-foutopsporing aan in de ontwikkelaarsopties en sluit hem aan.

### iOS

iOS-apps worden alleen op een Mac getest: Xcode draait nergens anders.

1. **Xcode**, uit de App Store. Open het één keer en laat het daarna afronden
   vanuit een terminal:

   ```bash
   sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
   sudo xcodebuild -license accept
   sudo xcodebuild -runFirstLaunch
   ```
2. **Een iOS-simulatorruntime:** Xcode, Settings, Components, of

   ```bash
   xcodebuild -downloadPlatform iOS
   ```
3. **De iOS-driver van Appium:**

   ```bash
   appium driver install xcuitest
   ```
4. **Een apparaat.** De runtime brengt simulators mee: start er een op de
   pagina Apparaten. De eerste run op een simulator duurt een paar minuten,
   terwijl Appium de hulpapp bouwt die hem bestuurt. Een echte iPhone heeft
   ook je Apple-ontwikkelaarsteam nodig: zie
   [Echte apparaten](devices.md#real-devices).

### Voor de logs

| Voor | Installeren |
|---|---|
| Het netwerklog van een apparaat | `brew install mitmproxy`, of `uv add "shirdal-sentinel[network]"` naast Sentinel |
| Het log van een echte iPhone | `brew install libimobiledevice` |

Het log van een Android-apparaat en van een simulator, een video van het
scherm van het apparaat, en het netwerklog en de console van een browser
hebben niets meer nodig.

### Controleren

Start Sentinel vanuit een nieuwe terminal, zodat het de regels ziet die aan
`~/.zshrc` zijn toegevoegd, en bekijk de gezondheidscheck:

```bash
uv run sentinel health            # everything
uv run sentinel health android    # one platform; ends with 1 while something is missing
```

Elk platform zou **Klaar** moeten zeggen. Start daarna een apparaat op de
pagina Apparaten en draai **Example: Record shop app (Android)** of
**(iOS)**: die installeert de demo-app die met Sentinel wordt meegeleverd en
draait erop.

<a id="platform-health-check"></a>

## Gezondheidscheck van de platforms

Is alles geïnstalleerd wat een platform nodig heeft? De pagina **Systeem**
beantwoordt dat per platform, en `sentinel health` ook. Elk onderdeel zegt of
het klaarstaat, welke versie het is en hoe het te herstellen, met de opdracht
om te kopiëren als een opdracht het doet. De check kijkt alleen: hij
installeert niets en verandert niets.

| Platform | Wat er wordt gezocht |
|---|---|
| Web | De browser die runs gebruiken, volgens de instellingen, en de andere die een kaart kan vragen: Chrome, Edge, en Chromium, Firefox en WebKit van Playwright. De videorecorder, nodig als runs video opnemen |
| Android | De Android SDK en of `ANDROID_HOME` ernaar wijst, `adb`, de build tools van de SDK, het emulatorprogramma, een apparaat om op te draaien (een emulator of een telefoon), Java, Node.js, Appium en zijn driver `uiautomator2` |
| iOS | Xcode (volledig, met de eerste start gedaan), een iOS-simulatorruntime, een apparaat om op te draaien (een simulator of een iPhone), Node.js, Appium en zijn driver `xcuitest` |
| Extra's | mitmproxy voor het netwerklog, en `idevicesyslog` voor het log van een echte iPhone |

Een platform is **Klaar**, heeft **dingen om te herstellen**, of is **Niet
ingesteld**: de basis ervan (de Android SDK, Xcode) is er helemaal niet, wat
geen fout is voor wie maar één platform test. Een onderdeel dat als optioneel
is gemarkeerd, houdt een platform niet tegen.

De check kijkt vanaf de plek waar Sentinel draait, dus hij ziet wat een run
ziet. Een tool die alleen een terminal kent (de map ervan wordt door het
opstartbestand van die terminal aan het `PATH` toegevoegd), ontbreekt als
Sentinel ergens anders is gestart. Twee andere dingen die hij vindt en die
makkelijk over het hoofd worden gezien: een SDK die Sentinel op de gewone plek
vindt terwijl `ANDROID_HOME` niet is ingesteld, wat Appium nodig heeft; en een
`JAVA_HOME` dat naar een map zonder Java wijst.

Als Appium op een andere computer draait (`appium_url`), wordt alleen
gecontroleerd of het antwoordt: de drivers ervan kunnen van hieruit niet
worden gelezen.

```bash
uv run sentinel health                 # every platform
uv run sentinel health android ios     # only these
uv run sentinel health web --json      # as JSON, for another program
```

De opdracht eindigt met 1 als er iets hersteld moet worden. Een platform dat
nooit is ingesteld, telt alleen mee als het wordt genoemd: op een computer
zonder Android SDK eindigt `sentinel health android` met 1 en
`sentinel health` niet.

De check werkt op macOS, Linux en Windows, en wat hij zegt om iets te
installeren, past bij het systeem waarop hij draait. Op Linux zoekt hij ook
naar KVM, dat de Android-emulator nodig heeft. Met de hand alleen op een Mac
geprobeerd: voor Linux en Windows nemen tests de plaats van die systemen in.
