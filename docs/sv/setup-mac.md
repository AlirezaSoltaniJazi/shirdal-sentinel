# Göra en Mac redo för Android och iOS

Del av [Sentinels dokumentation på svenska](README.md).

## Göra en Mac redo för Android och iOS

Webb- och API-kort behöver bara Sentinel och en webbläsare. Android- och
iOS-kort styr en enhet via [Appium](https://appium.io), som behöver verktygen
nedan. Installera dem en gång. Kommandona använder
[Homebrew](https://brew.sh): installera det först om `brew` inte finns.

Efter varje steg säger **Hälsokontroll för plattformarna** på sidan System,
eller `uv run sentinel health`, vad som är på plats och vad som fortfarande
saknas.

### För båda: Node.js och Appium

```bash
brew install node          # brings npm, which installs Appium
npm install -g appium
```

En körning startar Appium själv, och stoppar det efteråt, så det finns
ingenting som måste hållas igång.

### Android

1. **Android Studio**, som har med Android SDK, `adb` och emulatorn:

   ```bash
   brew install --cask android-studio
   ```

   Öppna det en gång och låt installationsguiden bli klar: den lägger SDK:n i
   `~/Library/Android/sdk`.
2. **SDK:ns verktyg.** I Android Studio: Settings, Languages & Frameworks,
   Android SDK, SDK Tools. Kryssa i **Android SDK Build-Tools**,
   **Android SDK Platform-Tools** och **Android Emulator**, och verkställ.
3. **Säga var SDK:n finns.** Appium letar efter den under `ANDROID_HOME`.
   Lägg till de här raderna i `~/.zshrc`:

   ```bash
   export ANDROID_HOME="$HOME/Library/Android/sdk"
   export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
   ```

   Den andra raden är för dig: med den fungerar `adb devices` i en terminal.
4. **Java.** Appium behöver en Java under `JAVA_HOME`. Android Studio har med
   en; hälsokontrollen hittar den och ger raden `export JAVA_HOME=...` att
   kopiera till `~/.zshrc`. Utan den från Android Studio:

   ```bash
   brew install openjdk@17
   export JAVA_HOME="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
   ```
5. **Appiums Android-drivrutin:**

   ```bash
   appium driver install uiautomator2
   ```
6. **En enhet.** En emulator: Android Studio, Device Manager, plustecknet. En
   systemavbild utan Play Store (”Google APIs”) låter Sentinel läsa data och
   nätverk för vilken app som helst. Eller en telefon: slå på USB-felsökning i
   utvecklaralternativen och anslut den.

### iOS

iOS-appar testas bara på en Mac: Xcode körs ingen annanstans.

1. **Xcode**, från App Store. Öppna det en gång och låt det sedan bli klart
   från en terminal:

   ```bash
   sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
   sudo xcodebuild -license accept
   sudo xcodebuild -runFirstLaunch
   ```
2. **En iOS-simulatorruntime:** Xcode, Settings, Components, eller

   ```bash
   xcodebuild -downloadPlatform iOS
   ```
3. **Appiums iOS-drivrutin:**

   ```bash
   appium driver install xcuitest
   ```
4. **En enhet.** Runtimen har med simulatorer: starta en på sidan Enheter.
   Första körningen på en simulator tar några minuter, medan Appium bygger
   hjälpappen som styr den. En riktig iPhone behöver också ditt
   Apple-utvecklarteam: se [Riktiga enheter](devices.md#real-devices).

### För loggarna

| För | Installera |
|---|---|
| Nätverksloggen för en enhet | `brew install mitmproxy`, eller `uv add "shirdal-sentinel[network]"` bredvid Sentinel |
| Loggen för en riktig iPhone | `brew install libimobiledevice` |

Loggen för en Android-enhet och en simulator, en video av enhetens skärm, och
nätverksloggen och konsolen för en webbläsare behöver inget mer.

### Kontrollera

Starta Sentinel från en ny terminal, så att den ser raderna som lades till i
`~/.zshrc`, och titta på hälsokontrollen:

```bash
uv run sentinel health            # everything
uv run sentinel health android    # one platform; ends with 1 while something is missing
```

Varje plattform bör säga **Klar**. Starta sedan en enhet på sidan Enheter och
kör **Example: Record shop app (Android)** eller **(iOS)**: det installerar
demoappen som följer med Sentinel och körs på den.

<a id="platform-health-check"></a>

## Hälsokontroll för plattformarna

Är allt en plattform behöver installerat? Sidan **System** svarar på det per
plattform, och det gör `sentinel health` också. Varje punkt säger om den är på
plats, vilken version den är och hur den rättas, med kommandot att kopiera när
ett kommando gör det. Kontrollen bara tittar: den installerar ingenting och
ändrar ingenting.

| Plattform | Vad som letas efter |
|---|---|
| Web | Webbläsaren som körningarna använder, enligt inställningarna, och de andra ett kort kan be om: Chrome, Edge, och Playwrights Chromium, Firefox och WebKit. Videoinspelaren, som behövs när körningar spelar in video |
| Android | Android SDK och om `ANDROID_HOME` pekar på den, `adb`, SDK:ns build tools, emulatorprogrammet, en enhet att köra på (en emulator eller en telefon), Java, Node.js, Appium och dess drivrutin `uiautomator2` |
| iOS | Xcode (fullständigt, med första starten gjord), en iOS-simulatorruntime, en enhet att köra på (en simulator eller en iPhone), Node.js, Appium och dess drivrutin `xcuitest` |
| Extra | mitmproxy för nätverksloggen, och `idevicesyslog` för loggen för en riktig iPhone |

En plattform är **Klar**, har **saker att rätta till**, eller är **Inte
konfigurerad**: dess grund (Android SDK, Xcode) finns inte alls, vilket inte
är ett fel för den som bara testar en plattform. En punkt märkt som valfri
håller inte tillbaka en plattform.

Kontrollen tittar från där Sentinel körs, så den ser det en körning ser. Ett
verktyg som bara en terminal känner till (dess mapp läggs till i `PATH` av
terminalens startfil) saknas när Sentinel startades någon annanstans. Två
andra saker den hittar och som lätt missas: en SDK som Sentinel hittar på sin
vanliga plats medan `ANDROID_HOME` inte är satt, vilket Appium behöver; och en
`JAVA_HOME` som pekar på en mapp utan Java.

När Appium körs på en annan dator (`appium_url`) kontrolleras bara om den
svarar: dess drivrutiner kan inte läsas härifrån.

```bash
uv run sentinel health                 # every platform
uv run sentinel health android ios     # only these
uv run sentinel health web --json      # as JSON, for another program
```

Kommandot avslutas med 1 när något behöver rättas. En plattform som aldrig
konfigurerats räknas bara när den nämns: på en dator utan Android SDK
avslutas `sentinel health android` med 1 och `sentinel health` inte.

Kontrollen fungerar på macOS, Linux och Windows, och det den säger för att
installera något passar systemet den körs på. På Linux letar den också efter
KVM, som Android-emulatorn behöver. Provat för hand bara på en Mac: för Linux
och Windows står tester i stället för de systemen.
