# Einen Mac für Android und iOS einrichten

Teil der [Dokumentation von Sentinel auf Deutsch](README.md).

## Einen Mac für Android und iOS einrichten

Web- und API-Karten brauchen nichts außer Sentinel und einem Browser. Android-
und iOS-Karten steuern ein Gerät über [Appium](https://appium.io), das die
Werkzeuge unten braucht. Installieren Sie sie einmal. Die Befehle verwenden
[Homebrew](https://brew.sh): Installieren Sie es zuerst, wenn `brew` fehlt.

Nach jedem Schritt sagt der **Systemcheck der Plattformen** auf der Seite
System, oder `uv run sentinel health`, was vorhanden ist und was noch fehlt.

### Für beide: Node.js und Appium

```bash
brew install node          # brings npm, which installs Appium
npm install -g appium
```

Ein Lauf startet Appium selbst und beendet es wieder, also muss nichts laufen
bleiben.

### Android

1. **Android Studio**, das das Android SDK, `adb` und den Emulator mitbringt:

   ```bash
   brew install --cask android-studio
   ```

   Öffnen Sie es einmal und lassen Sie seinen Einrichtungsassistenten zu Ende
   laufen: Er legt das SDK in `~/Library/Android/sdk`.
2. **Die Werkzeuge des SDK.** In Android Studio: Settings, Languages &
   Frameworks, Android SDK, SDK Tools. Kreuzen Sie **Android SDK Build-Tools**,
   **Android SDK Platform-Tools** und **Android Emulator** an und übernehmen
   Sie.
3. **Sagen, wo das SDK ist.** Appium sucht es unter `ANDROID_HOME`. Fügen Sie
   diese Zeilen zu `~/.zshrc` hinzu:

   ```bash
   export ANDROID_HOME="$HOME/Library/Android/sdk"
   export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
   ```

   Die zweite Zeile ist für Sie: Mit ihr funktioniert `adb devices` in einem
   Terminal.
4. **Java.** Appium braucht ein Java unter `JAVA_HOME`. Android Studio bringt
   eines mit; der Systemcheck findet es und gibt die Zeile
   `export JAVA_HOME=...` zum Kopieren in `~/.zshrc`. Ohne das von Android
   Studio:

   ```bash
   brew install openjdk@17
   export JAVA_HOME="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
   ```
5. **Der Android-Treiber von Appium:**

   ```bash
   appium driver install uiautomator2
   ```
6. **Ein Gerät.** Ein Emulator: Android Studio, Device Manager, das Pluszeichen.
   Ein Systemabbild ohne Play Store („Google APIs") lässt Sentinel die Daten und
   das Netzwerk jeder App lesen. Oder ein Telefon: Schalten Sie USB-Debugging in
   seinen Entwickleroptionen ein und stecken Sie es an.

### iOS

iOS-Apps werden nur auf einem Mac getestet: Xcode läuft nirgendwo sonst.

1. **Xcode**, aus dem App Store. Öffnen Sie es einmal, dann lassen Sie es in
   einem Terminal fertig werden:

   ```bash
   sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
   sudo xcodebuild -license accept
   sudo xcodebuild -runFirstLaunch
   ```
2. **Eine iOS-Simulator-Laufzeit:** Xcode, Settings, Components, oder

   ```bash
   xcodebuild -downloadPlatform iOS
   ```
3. **Der iOS-Treiber von Appium:**

   ```bash
   appium driver install xcuitest
   ```
4. **Ein Gerät.** Die Laufzeit bringt Simulatoren mit: Starten Sie einen auf der
   Seite Geräte. Der erste Lauf auf einem Simulator dauert ein paar Minuten,
   während Appium die Hilfs-App baut, die ihn steuert. Ein echtes iPhone braucht
   auch Ihr Apple-Entwicklerteam: siehe
   [Echte Geräte](../devices.md#real-devices).

### Für die Logs

| Für | Installieren |
|---|---|
| Das Netzwerklog eines Geräts | `brew install mitmproxy`, oder `uv add "shirdal-sentinel[network]"` neben Sentinel |
| Das Log eines echten iPhones | `brew install libimobiledevice` |

Das Log eines Android-Geräts und eines Simulators, ein Video des
Gerätebildschirms und das Netzwerklog und die Konsole eines Browsers brauchen
nichts weiter.

### Prüfen

Starten Sie Sentinel aus einem neuen Terminal, damit es die zu `~/.zshrc`
hinzugefügten Zeilen sieht, und sehen Sie sich den Systemcheck an:

```bash
uv run sentinel health            # everything
uv run sentinel health android    # one platform; ends with 1 while something is missing
```

Jede Plattform sollte **Bereit** sagen. Starten Sie dann auf der Seite Geräte
ein Gerät und führen Sie **Example: Record shop app (Android)** oder **(iOS)**
aus: Es installiert die Demo-App, die mit Sentinel kommt, und läuft gegen sie.

<a id="platform-health-check"></a>

## Systemcheck der Plattformen

Ist alles installiert, was eine Plattform braucht? Die Seite **System**
beantwortet das je Plattform, und `sentinel health` ebenso. Jeder Punkt sagt, ob
er vorhanden ist, welche Version er hat und wie man ihn richtigstellt, mit dem
Befehl zum Kopieren, wo ein Befehl es tut. Die Prüfung schaut nur: Sie
installiert nichts und ändert nichts.

| Plattform | Wonach gesucht wird |
|---|---|
| Web | Der Browser, den die Läufe verwenden, wie die Einstellungen sagen, und die anderen, die eine Karte verlangen kann: Chrome, Edge und Chromium, Firefox und WebKit von Playwright. Der Videorekorder, der gebraucht wird, wenn Läufe Video aufnehmen |
| Android | Das Android SDK und ob `ANDROID_HOME` es nennt, `adb`, die Build-Werkzeuge des SDK, das Emulator-Programm, ein Gerät zum Laufen (ein Emulator oder ein Telefon), Java, Node.js, Appium und sein Treiber `uiautomator2` |
| iOS | Xcode (vollständig, mit erledigtem ersten Start), eine iOS-Simulator-Laufzeit, ein Gerät zum Laufen (ein Simulator oder ein iPhone), Node.js, Appium und sein Treiber `xcuitest` |
| Extras | mitmproxy für das Netzwerklog, und `idevicesyslog` für das Log eines echten iPhones |

Eine Plattform ist **Bereit**, hat **Dinge zum Richtigstellen** oder ist **Nicht
eingerichtet**: Ihre Basis (das Android SDK, Xcode) ist gar nicht da, was für
jemanden, der nur eine Plattform testet, kein Fehler ist. Ein als optional
markierter Punkt hält eine Plattform nicht zurück.

Die Prüfung schaut von dort, wo Sentinel läuft, also sieht sie, was ein Lauf
sieht. Ein Werkzeug, das nur ein Terminal kennt (sein Ordner wird von der
Startdatei dieses Terminals zum `PATH` hinzugefügt), fehlt, wenn Sentinel
anderswo gestartet wurde. Zwei weitere Dinge, die sie findet und die leicht zu
übersehen sind: ein SDK, das Sentinel an seinem üblichen Ort findet, während
`ANDROID_HOME` nicht gesetzt ist, was Appium braucht; und ein `JAVA_HOME`, das
einen Ordner ohne Java nennt.

Wenn Appium auf einem anderen Computer läuft (`appium_url`), wird nur geprüft,
ob es antwortet: Seine Treiber lassen sich von hier nicht lesen.

```bash
uv run sentinel health                 # every platform
uv run sentinel health android ios     # only these
uv run sentinel health web --json      # as JSON, for another program
```

Der Befehl endet mit 1, wenn etwas richtiggestellt werden muss. Eine Plattform,
die nie eingerichtet wurde, zählt nur, wenn sie genannt wird: Auf einem Computer
ohne Android SDK endet `sentinel health android` mit 1 und `sentinel health`
nicht.

Die Prüfung kennt zuerst macOS. Unter Linux und Windows sucht sie nach
denselben Dingen, und was sie über deren Installation sagt, ist für einen Mac
geschrieben. Hier ausprobiert auf einem Mac, der alles hat, und auf demselben
Mac, gestartet mit einer leeren Umgebung; nicht ausprobiert unter Linux oder
Windows.
