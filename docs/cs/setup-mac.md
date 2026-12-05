# Příprava Macu pro Android a iOS

Součást [dokumentace Sentinelu v češtině](README.md).

## Příprava Macu pro Android a iOS

Webové a API karty potřebují jen Sentinel a prohlížeč. Karty pro Android a iOS
ovládají zařízení přes [Appium](https://appium.io), které potřebuje nástroje
níže. Nainstalujte je jednou. Příkazy používají [Homebrew](https://brew.sh):
nejprve ho nainstalujte, pokud `brew` chybí.

Po každém kroku **Kontrola stavu platforem** na stránce Systém, nebo
`uv run sentinel health`, řekne, co je na místě a co ještě chybí.

### Pro oba: Node.js a Appium

```bash
brew install node          # brings npm, which installs Appium
npm install -g appium
```

Běh spustí Appium sám a potom ho zastaví, takže není nic, co by muselo
běžet.

### Android

1. **Android Studio**, které přináší Android SDK, `adb` a emulátor:

   ```bash
   brew install --cask android-studio
   ```

   Jednou ho otevřete a nechte doběhnout průvodce nastavením: umístí SDK do
   `~/Library/Android/sdk`.
2. **Nástroje SDK.** V Android Studiu: Settings, Languages & Frameworks,
   Android SDK, SDK Tools. Zaškrtněte **Android SDK Build-Tools**,
   **Android SDK Platform-Tools** a **Android Emulator** a použijte.
3. **Říct, kde je SDK.** Appium ho hledá v `ANDROID_HOME`. Přidejte tyto řádky
   do `~/.zshrc`:

   ```bash
   export ANDROID_HOME="$HOME/Library/Android/sdk"
   export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
   ```

   Druhý řádek je pro vás: s ním funguje `adb devices` v terminálu.
4. **Java.** Appium potřebuje Javu v `JAVA_HOME`. Android Studio jednu
   přináší; kontrola stavu ji najde a dá řádek `export JAVA_HOME=...` ke
   zkopírování do `~/.zshrc`. Bez té z Android Studia:

   ```bash
   brew install openjdk@17
   export JAVA_HOME="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
   ```
5. **Ovladač Appia pro Android:**

   ```bash
   appium driver install uiautomator2
   ```
6. **Zařízení.** Emulátor: Android Studio, Device Manager, znaménko plus.
   Systémový obraz bez Obchodu Play („Google APIs“) dovolí Sentinelu číst data
   a síť jakékoli aplikace. Nebo telefon: zapněte ladění USB v jeho
   vývojářských možnostech a připojte ho.

### iOS

Aplikace pro iOS se testují jen na Macu: Xcode nikde jinde neběží.

1. **Xcode** z App Storu. Jednou ho otevřete a pak ho nechte dokončit z
   terminálu:

   ```bash
   sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
   sudo xcodebuild -license accept
   sudo xcodebuild -runFirstLaunch
   ```
2. **Běhové prostředí simulátoru iOS:** Xcode, Settings, Components, nebo

   ```bash
   xcodebuild -downloadPlatform iOS
   ```
3. **Ovladač Appia pro iOS:**

   ```bash
   appium driver install xcuitest
   ```
4. **Zařízení.** Běhové prostředí přináší simulátory: spusťte jeden na stránce
   Zařízení. První běh na simulátoru trvá několik minut, zatímco Appium sestaví
   pomocnou aplikaci, která ho ovládá. Skutečný iPhone potřebuje také váš
   vývojářský tým Apple: viz [Skutečná zařízení](../devices.md#real-devices).

### Pro záznamy

| Pro | Nainstalovat |
|---|---|
| Síťový záznam zařízení | `brew install mitmproxy`, nebo `uv add "shirdal-sentinel[network]"` vedle Sentinelu |
| Záznam skutečného iPhonu | `brew install libimobiledevice` |

Záznam zařízení s Androidem a simulátoru, video obrazovky zařízení a síťový
záznam a konzole prohlížeče nepotřebují nic dalšího.

### Kontrola

Spusťte Sentinel z nového terminálu, aby viděl řádky přidané do `~/.zshrc`, a
podívejte se na kontrolu stavu:

```bash
uv run sentinel health            # everything
uv run sentinel health android    # one platform; ends with 1 while something is missing
```

Každá platforma by měla říkat **Připraveno**. Pak spusťte zařízení na stránce
Zařízení a spusťte **Example: Record shop app (Android)** nebo **(iOS)**:
nainstaluje ukázkovou aplikaci, která se Sentinelem přichází, a běží na
ní.

<a id="platform-health-check"></a>

## Kontrola stavu platforem

Je nainstalováno vše, co platforma potřebuje? Stránka **Systém** na to
odpovídá pro každou platformu, a stejně tak `sentinel health`. Každá položka
říká, zda je na místě, jaká je to verze a jak ji opravit, s příkazem ke
zkopírování, když to příkaz udělá. Kontrola se jen dívá: nic neinstaluje a nic
nemění.

| Platforma | Co se hledá |
|---|---|
| Web | Prohlížeč, který běhy používají, podle nastavení, a ostatní, které si karta může vyžádat: Chrome, Edge a Chromium, Firefox a WebKit od Playwrightu. Nahrávač videa, potřebný, když běhy nahrávají video |
| Android | Android SDK a zda na něj ukazuje `ANDROID_HOME`, `adb`, build tools SDK, program emulátoru, zařízení, na kterém běžet (emulátor nebo telefon), Java, Node.js, Appium a jeho ovladač `uiautomator2` |
| iOS | Xcode (celý, s provedeným prvním spuštěním), běhové prostředí simulátoru iOS, zařízení, na kterém běžet (simulátor nebo iPhone), Node.js, Appium a jeho ovladač `xcuitest` |
| Doplňky | mitmproxy pro síťový záznam a `idevicesyslog` pro záznam skutečného iPhonu |

Platforma je **Připraveno**, má **věci k opravě**, nebo je **Nenastaveno**:
její základ (Android SDK, Xcode) vůbec není, což není chyba pro toho, kdo
testuje jen jednu platformu. Položka označená jako volitelná platformu
nezdržuje.

Kontrola se dívá z místa, kde Sentinel běží, takže vidí to, co vidí běh.
Nástroj, který zná jen terminál (jeho složku přidává do `PATH` spouštěcí
soubor toho terminálu), chybí, když byl Sentinel spuštěn odjinud. Dvě další
věci, které najde a které se snadno přehlédnou: SDK, které Sentinel najde na
obvyklém místě, zatímco `ANDROID_HOME` není nastaveno, což Appium potřebuje; a
`JAVA_HOME`, které ukazuje na složku bez Javy.

Když Appium běží na jiném počítači (`appium_url`), kontroluje se jen, zda
odpovídá: jeho ovladače se odsud přečíst nedají.

```bash
uv run sentinel health                 # every platform
uv run sentinel health android ios     # only these
uv run sentinel health web --json      # as JSON, for another program
```

Příkaz skončí s 1, když je potřeba něco opravit. Platforma, která nikdy nebyla
nastavena, se počítá, jen když je jmenována: na počítači bez Android SDK
skončí `sentinel health android` s 1 a `sentinel health` ne.

Kontrola zná především macOS. Na Linuxu a Windows hledá tytéž věci a to, co
říká k jejich instalaci, je psáno pro Mac. Vyzkoušeno zde na Macu, který má
všechno, a na stejném Macu spuštěném s prázdným prostředím; nevyzkoušeno na
Linuxu ani Windows.
