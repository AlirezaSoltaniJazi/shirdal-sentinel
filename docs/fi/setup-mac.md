# Macin valmistelu Androidia ja iOS:ää varten

Osa [Sentinelin suomenkielistä dokumentaatiota](README.md).

## Macin valmistelu Androidia ja iOS:ää varten

Verkko- ja API-kortit tarvitsevat vain Sentinelin ja selaimen. Android- ja
iOS-kortit ohjaavat laitetta [Appiumin](https://appium.io) kautta, joka
tarvitsee alla olevat työkalut. Asenna ne kerran. Komennot käyttävät
[Homebrew'ta](https://brew.sh): asenna se ensin, jos `brew` puuttuu.

Jokaisen vaiheen jälkeen **Alustojen kuntotarkistus** Järjestelmä-sivulla, tai
`uv run sentinel health`, kertoo, mikä on kunnossa ja mikä vielä puuttuu.

### Molemmille: Node.js ja Appium

```bash
brew install node          # brings npm, which installs Appium
npm install -g appium
```

Ajo käynnistää Appiumin itse ja pysäyttää sen jälkeenpäin, joten mitään ei
tarvitse pitää käynnissä.

### Android

1. **Android Studio**, joka tuo Android SDK:n, `adb`:n ja emulaattorin:

   ```bash
   brew install --cask android-studio
   ```

   Avaa se kerran ja anna sen asennusohjatun valmistua: se asettaa SDK:n
   kansioon `~/Library/Android/sdk`.
2. **SDK:n työkalut.** Android Studiossa: Settings, Languages & Frameworks,
   Android SDK, SDK Tools. Valitse **Android SDK Build-Tools**,
   **Android SDK Platform-Tools** ja **Android Emulator**, ja ota käyttöön.
3. **Kerro, missä SDK on.** Appium etsii sitä kohdasta `ANDROID_HOME`. Lisää
   nämä rivit tiedostoon `~/.zshrc`:

   ```bash
   export ANDROID_HOME="$HOME/Library/Android/sdk"
   export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
   ```

   Toinen rivi on sinua varten: sen ansiosta `adb devices` toimii
   päätteessä.
4. **Java.** Appium tarvitsee Javan kohdassa `JAVA_HOME`. Android Studio tuo
   sellaisen; kuntotarkistus löytää sen ja antaa rivin `export JAVA_HOME=...`
   kopioitavaksi tiedostoon `~/.zshrc`. Ilman Android Studion Javaa:

   ```bash
   brew install openjdk@17
   export JAVA_HOME="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
   ```
5. **Appiumin Android-ajuri:**

   ```bash
   appium driver install uiautomator2
   ```
6. **Laite.** Emulaattori: Android Studio, Device Manager, plusmerkki.
   Järjestelmäkuva ilman Play Kauppaa (”Google APIs”) antaa Sentinelin lukea
   minkä tahansa sovelluksen tiedot ja verkon. Tai puhelin: kytke USB-virheenkorjaus
   päälle sen kehittäjäasetuksista ja liitä se.

### iOS

iOS-sovelluksia testataan vain Macilla: Xcode ei toimi missään muualla.

1. **Xcode**, App Storesta. Avaa se kerran ja anna sen sitten valmistua
   päätteessä:

   ```bash
   sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
   sudo xcodebuild -license accept
   sudo xcodebuild -runFirstLaunch
   ```
2. **iOS-simulaattorin ajonaikainen ympäristö:** Xcode, Settings, Components,
   tai

   ```bash
   xcodebuild -downloadPlatform iOS
   ```
3. **Appiumin iOS-ajuri:**

   ```bash
   appium driver install xcuitest
   ```
4. **Laite.** Ajonaikainen ympäristö tuo simulaattoreita: käynnistä yksi
   Laitteet-sivulla. Ensimmäinen ajo simulaattorilla kestää muutaman minuutin,
   kun Appium rakentaa apusovelluksen, joka ohjaa sitä. Oikea iPhone
   tarvitsee lisäksi Apple-kehittäjätiimisi: katso
   [Oikeat laitteet](devices.md#real-devices).

### Lokeja varten

| Mille | Asenna |
|---|---|
| Laitteen verkkoloki | `brew install mitmproxy`, tai `uv add "shirdal-sentinel[network]"` Sentinelin rinnalle |
| Oikean iPhonen loki | `brew install libimobiledevice` |

Android-laitteen ja simulaattorin loki, video laitteen näytöstä sekä selaimen
verkkoloki ja konsoli eivät tarvitse mitään muuta.

### Tarkistus

Käynnistä Sentinel uudesta päätteestä, jotta se näkee tiedostoon `~/.zshrc`
lisätyt rivit, ja katso kuntotarkistusta:

```bash
uv run sentinel health            # everything
uv run sentinel health android    # one platform; ends with 1 while something is missing
```

Jokaisen alustan pitäisi sanoa **Valmis**. Käynnistä sitten laite
Laitteet-sivulla ja aja **Example: Record shop app (Android)** tai **(iOS)**:
se asentaa Sentinelin mukana tulevan esittelysovelluksen ja ajetaan sillä.

<a id="platform-health-check"></a>

## Alustojen kuntotarkistus

Onko kaikki, mitä alusta tarvitsee, asennettu? **Järjestelmä**-sivu vastaa
siihen alustoittain, ja niin tekee myös `sentinel health`. Jokainen kohta
kertoo, onko se kunnossa, mikä versio se on ja miten se korjataan, sekä
kopioitavan komennon, kun komento hoitaa sen. Tarkistus vain katsoo: se ei
asenna eikä muuta mitään.

| Alusta | Mitä etsitään |
|---|---|
| Web | Selain, jota ajot käyttävät, asetusten mukaan, ja muut, joita kortti voi pyytää: Chrome, Edge sekä Playwrightin Chromium, Firefox ja WebKit. Videotallennin, jota tarvitaan, kun ajot tallentavat videota |
| Android | Android SDK ja se, osoittaako `ANDROID_HOME` siihen, `adb`, SDK:n build tools, emulaattoriohjelma, laite jolla ajaa (emulaattori tai puhelin), Java, Node.js, Appium ja sen ajuri `uiautomator2` |
| iOS | Xcode (täysi, ensimmäinen käynnistys tehtynä), iOS-simulaattorin ajonaikainen ympäristö, laite jolla ajaa (simulaattori tai iPhone), Node.js, Appium ja sen ajuri `xcuitest` |
| Lisät | mitmproxy verkkolokia varten, ja `idevicesyslog` oikean iPhonen lokia varten |

Alusta on **Valmis**, sillä on **korjattavaa**, tai se on **Ei määritetty**:
sen perusta (Android SDK, Xcode) puuttuu kokonaan, mikä ei ole vika sille,
joka testaa vain yhtä alustaa. Valinnaiseksi merkitty kohta ei pidättele
alustaa.

Tarkistus katsoo sieltä, missä Sentinel toimii, joten se näkee sen, minkä ajo
näkee. Työkalu, jonka vain pääte tuntee (sen kansio lisätään `PATH`-muuttujaan
päätteen käynnistystiedostossa), puuttuu, kun Sentinel käynnistettiin muualta.
Kaksi muuta asiaa, jotka se löytää ja jotka jäävät helposti huomaamatta: SDK,
jonka Sentinel löytää tavalliselta paikaltaan, vaikka `ANDROID_HOME` ei ole
asetettu, mitä Appium tarvitsee; ja `JAVA_HOME`, joka osoittaa kansioon ilman
Javaa.

Kun Appium toimii toisella tietokoneella (`appium_url`), tarkistetaan vain,
vastaako se: sen ajureita ei voi lukea täältä.

```bash
uv run sentinel health                 # every platform
uv run sentinel health android ios     # only these
uv run sentinel health web --json      # as JSON, for another program
```

Komento päättyy koodiin 1, kun jotain on korjattava. Alusta, jota ei ole
koskaan määritetty, lasketaan vain, kun se nimetään: tietokoneella ilman
Android SDK:ta `sentinel health android` päättyy koodiin 1 ja
`sentinel health` ei.

Tarkistus toimii macOS:ssä, Linuxissa ja Windowsissa, ja sen asennusohjeet
sopivat järjestelmään, jossa se ajetaan. Linuxissa se etsii myös KVM:ää, jota
Android-emulaattori tarvitsee. Käsin kokeiltu vain Macilla: Linuxin ja
Windowsin osalta testit toimivat näiden järjestelmien sijaisina.
