# Enheter

Del av [Sentinel-dokumentasjonen på norsk](README.md).

Siden **Enheter** viser hva Android- og iOS-kort kan kjøre på: hver
Android-emulator og iOS-simulator på denne datamaskinen, og Android-telefonene som
er koblet til. Hver viser systemversjonen og om den kjører, de som kjører først.

Android og iOS har hver sin fane, og siden åpner den som var åpen sist.

- **Start** slår på en enhet, med vinduet; pilen ved siden av starter den uten.
  **Stopp** slår den av. Siden følger en enhet mens den starter.
- **Bruk for kjøringer** lar kjøringene på den plattformen bruke enheten. Det
  lagres som `device` (Android) eller `ios_device` (iOS) under
  `[tool.sentinel.mobile]`: en emulator med navnet, en simulator med id-en. Et
  kort kan nevne sin egen enhet under **Kortinnstillinger** på samme måte.
- **En kjøring starter enheten den nevner** når den er av, venter til den kan ta
  imot en app, og lar den kjøre videre. Uten nevnt enhet bruker en kjøring den som
  kjører.

Det samme fra kommandolinjen:

```bash
uv run sentinel devices                           # list them
uv run sentinel devices start Pixel_9             # by name, or by the id in the list
uv run sentinel devices start "iPhone 17" --no-window
uv run sentinel devices stop Pixel_9
```

## Flere enheter samtidig

Én kjøring kan bruke flere enheter, eller flere nettlesere, samtidig. Siden **Testfordeling**, under **Kjør** i menyen, tar enhetene og nettleserne, kortene (ingen valgt: alle) og en måte å kjøre dem på:

| Måte | Hva den gjør |
|---|---|
| **Etter hverandre** | Hvert kort på hver enhet, én enhet etter den andre |
| **Parallelt** | Hvert kort på hver enhet, alle enhetene samtidig |
| **Fordelt** | Kortene fordelt mellom enhetene, så hvert kort kjører én gang |

**Fordelt** gir det lengste kortet til den enheten som først er ledig, så det nest lengste, til ingen kort er igjen. Hvor lenge et kort tar, kommer fra **Vekt kortene etter**: kortets **Siste kjøretider** (medianen av de fem siste kjøringene; et kort som aldri har kjørt, vektes etter trinnene), kortets **Trinn**, eller **Like mye**. Fem kort på 10, 10, 10, 9 og 9 minutter tar 28 minutter på to enheter i stedet for 48 på én. **Vis planen** sier hvilken enhet som ville kjøre hvilket kort og hvor lenge kjøringen bør ta, og kjører ingenting.

Et kort kjører bare på enhetene eller nettleserne til sin plattform. Kortene for en plattform der ingenting er valgt, blir utelatt, og planen nevner dem. API-kort trenger ingen enhet: velg **API**, eller gi `--on api`, for å kjøre dem én gang. Hver enhet beholder sine egne Appium-porter, og kjører kortene selv også når et kort nevner en annen enhet.

Siden til et kort kjører det ene kortet på samme måte. Pilen ved siden av **Kjør** tilbyr **På flere enheter eller nettlesere…**: velg enhetene eller nettleserne for kortets plattform, så **Etter hverandre** eller **Parallelt**. Den kjører kortet slik det er lagret, så kompiler det først.

Det samme fra kommandolinjen, med `--on` én gang for hver enhet eller nettleser:

```bash
uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread
uv run sentinel run --on chromium --on firefox --on webkit
uv run sentinel run --on chromium --on api
uv run sentinel run --on "iPhone 17" --on "iPhone 16" --mode sequential
uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread --balance steps --plan
```

`--mode parallel` er standard.

<a id="real-devices"></a>

## Ekte enheter

Ekte telefoner står også på siden Enheter, før emulatorene og simulatorene, med
hvordan hver nås (med kabel eller over nettverket) og, når den ikke er klar, hva
den fortsatt trenger.

**En Android-telefon med kabel.** Slå på Utvikleralternativer og USB-feilsøking på
telefonen og koble den til. Telefonen spør om den skal tillate denne datamaskinen:
til du sier ja, viser siden den som *Trenger et ja på enheten*.

**En Android-telefon over nettverket.** Åpne **Koble til en Android-telefon over
nettverket** på siden. Begge må være på samme nettverk.

1. På telefonen: Innstillinger › Utvikleralternativer › Trådløs feilsøking, slått på.
2. En telefon som aldri har vært koblet til denne datamaskinen, pares først: trykk
   *Par enheten med tilkoblingskode* på telefonen, og gi siden adressen og de seks
   sifrene den viser.
3. Koble til adressen telefonen viser øverst i Trådløs feilsøking.

Telefoner som tilbyr seg på nettverket, står med en knapp **Koble til**. En
telefon som er koblet til med kabel, kan også fortsette over Wi-Fi uten paring:
trykk **Bruk over Wi-Fi** i raden og koble så fra kabelen. **Koble fra** slipper
en telefon på nettverket.

```bash
uv run sentinel devices pair 192.168.1.23:37199 --code 123456
uv run sentinel devices connect 192.168.1.23:41851
uv run sentinel devices disconnect 192.168.1.23:41851
```

**En ekte iPhone eller iPad** står i listen så snart den er koblet til og stoler
på denne datamaskinen; **Par** svarer en telefon som har spurt. For å kjøre et
kort på den trengs Utviklermodus slått på (Innstillinger › Personvern og sikkerhet
på telefonen), og Apple-utviklerteamet ditt, for å signere hjelpeappen som styrer
den:

```toml
[tool.sentinel.mobile]
ios_team = "ABCDE12345"    # the ten-character id of your team at Apple
```

Uten nevnt enhet bruker en iOS-kjøring simulatoren som kjører, og hvis ingen
kjører, en iPhone som er klar.

En ekte enhet startes eller stoppes ikke fra siden. En kjøring som nevner en som
ikke er klar, avsluttes med det den fortsatt trenger.

## Enhetslogger

En enhet skriver ned hva den og appene dens gjør: logcat på Android, systemloggen
på iOS. Trykk loggknappen i raden til en enhet som kjører, på siden Enheter, for å
lese den direkte.

- **App** viser bare det én app skrev: pakken på Android, navnet på iOS. Listen
  tilbyr appene som er installert på enheten.
- **Så alvorlig, eller mer** skjuler det som er under et nivå: verbose, debug,
  info, warning, error, fatal.
- **Ord** beholder linjene som har hvert ord du skriver.
- **Pause** holder siden i ro mens loggen fortsatt leses; **Tøm** tømmer siden;
  **Lagre** gir deg linjene som vises, som en fil.

Det samme i en terminal, til Ctrl-C:

```bash
uv run sentinel logs                                  # the one device that is running
uv run sentinel logs "Pixel 9" --app com.example.shop --level warning
uv run sentinel logs --grep "sign in" --save signin.log --seconds 30
```

**En kjøring tar vare på loggen til appen sin.** Mens et Android- eller iOS-kort
kjører, tas det enheten skrev om kortets app vare på sammen med kjøringen, og
siden for kjøringen lenker til det som **Enhetslogg for appen**. Den inneholder
appens egne linjer og feilene som nevner appen, som et krasj. Inne i en iOS-app
skriver Apples egne deler tusenvis av linjer i minuttet: av disse beholdes bare
advarsler og feil. Verdiene til kortets hemmeligheter skrives som prikker. Slå det
av under **Innstillinger › Bevis**, eller:

```toml
[tool.sentinel.capture]
device_log = false
```

Loggen til en simulator leses med Xcode og loggen til en Android-enhet med `adb`.
Loggen til en ekte iPhone leses med `idevicesyslog`
(`brew install libimobiledevice`), som ikke er prøvd fordi det ikke var noen ekte
iPhone for hånden.

<a id="network-log"></a>

## Nettverkslogg

Hva en enhet ber internett om, og hva som kommer tilbake: hver forespørsel med
adresse, hoder og innhold, og svaret på den. Trykk **Nettverkslogg** på siden
Enheter.

En proxy på denne datamaskinen står mellom enheten og internett og leser det som
går forbi. Proxyen er [mitmproxy](https://mitmproxy.org), som Sentinel kjører som
et eget program. Installer det én gang, på en av disse måtene:

```bash
uv add "shirdal-sentinel[network]"      # beside Sentinel
brew install mitmproxy                  # or for the whole computer
```

To ting endres på en enhet, og siden fjerner begge igjen:

1. **Proxyinnstillingen**, slik at forespørslene går gjennom proxyen.
2. **Ett sertifikat den stoler på**, slik at sikre forespørsler (HTTPS) også kan
   leses. Uten det vises forespørslene likevel, som «uleste», med serveren de gikk
   til. Sertifikatet er Sentinels eget, laget én gang per person under
   `~/.sentinel/proxy`; den private nøkkelen forlater aldri denne datamaskinen.

| Enhet | Proxyinnstilling | Sertifikat |
| --- | --- | --- |
| Android-emulator uten Play Store | **Les nettverket** | **Stol på sertifikatet**: for alle apper, til den starter på nytt |
| Android-emulator med Play Store | **Les nettverket** | Installert for hånd på skjermen; siden åpner riktig sted |
| Android-telefon, med kabel eller over Wi-Fi | **Les nettverket** | Installert for hånd på skjermen |
| iOS-simulator | For hånd: den bruker proxyinnstillingen til Mac-en | **Stol på sertifikatet** |
| iPhone | For hånd, i Wi-Fi-innstillingene | For hånd, fra `http://mitm.it` |

Der et trinn gjøres for hånd, viser siden hva du skal trykke på. Fire ting å vite:

- **Et sertifikat installert for hånd på Android** leses bare av apper som er
  bygget for å stole på slike sertifikater. Feilsøkingsbygg er det som regel, og
  Chrome er det. En emulator uten Play Store har ikke den grensen, fordi
  sertifikatet havner blant systemets egne.
- **Chrome leser bare et sertifikat installert for hånd**, på alle enheter: den
  har med sin egen liste over sertifiseringsinstanser og ser ikke på systemets.
  For å lese Chrome på en emulator uten Play Store, velg også **Installer for
  hånd** i menyen ved siden av sertifikatknappen. Begge kan være der samtidig.
- **En app som fester sertifikatet sitt**, avviser proxyens, uansett hva enheten
  stoler på. Forespørslene forblir «uleste».
- **En iOS-simulator har ikke eget nettverk.** Den bruker Mac-ens, så å lese den
  betyr å stille inn proxyen på Mac-en, og da går også alt Mac-en spør om, gjennom
  proxyen. Sentinel endrer ikke innstillingene på Mac-en.

Stopper du proxyen, eller Sentinel, slippes hver enhet som pekte på den. En enhet
som fortsatt nevner en proxy som er borte, har ikke internett: siden viser den med
**Fjern proxyen**.

På siden:

- **Server**, **Metode**, **Svar** og **Ord** snevrer inn listen. Ord letes etter i
  adressen og i det som ble sendt og svart.
- Trykk på en rad for hele utvekslingen: hoder og innhold, JSON satt opp pent.
- **Pause**, **Tøm** og **Lagre**, som gir deg en HAR-fil: nettlesere og
  API-verktøy åpner den.
- **Andre enheter på dette nettverket** lar alle enheter på nettverket bruke
  proxyen, noe en iPhone trenger. Slått av kan bare denne datamaskinen og enhetene
  den kjører, gjøre det.

Det samme i en terminal, til Ctrl-C. Enheten slippes til slutt:

```bash
uv run sentinel network "Pixel 9"                       # read this device
uv run sentinel network "Pixel 9" --trust               # and make it trust the certificate first
uv run sentinel network "Pixel 9" --host api.example.com --failed --save failed.har
uv run sentinel network                                 # the proxy alone, for a device set by hand
uv run sentinel network "Pixel 9" --untrust             # take the trust away again
uv run sentinel network "Pixel 9" --trust --by-hand     # on the device's own screen: what Chrome needs
```

**En kjøring kan ta vare på nettverksloggen til enheten sin.** Slå det på under
**Innstillinger › Bevis**, velg det for én kjøring med **Behold** ved siden av
Kjør-knappene (se [Logger fra en kjøring](evidence.md#logs-of-a-run)), eller:

```toml
[tool.sentinel.capture]
network_log = true
```

Mens et Android-kort kjører, rettes enheten mot en egen proxy for kjøringen og
bort fra den etterpå, og siden for kjøringen lenker til **Nettverksloggen** som en
HAR-fil. Verdiene til kortets hemmeligheter skrives som prikker. En enhet som
allerede bruker en proxy, får være som den er, og når loggen ikke kan tas vare på,
fortsetter kjøringen og sluttlinjene sier hvorfor. Sikre forespørsler leses når
enheten stoler på sertifikatet, noe siden Nettverkslogg setter opp. Innhold tas
vare på opptil 64 000 tegn; bilder og annet innhold som ikke er tekst, noteres,
men tas ikke vare på.

Proxyen lytter på port 8899. En annen port:

```toml
[tool.sentinel.proxy]
port = 8900
```

Prøvd her på emulatorer med Android 12 og Android 15 uten Play Store (proxy,
sertifikat blant systemets, HTTPS fra en app lest, begge fjernet igjen; på Android
15 også sertifikatet installert for hånd, og Chrome lest med det), og på en
simulator med iOS 26.5 (sertifikat lagt til og fjernet, sjekket med en sikker
forespørsel gjennom proxyen). Ikke prøvd: en ekte telefon; en ekte iPhone.

## Appdata

Det en app tar vare på på enheten sin: databasene, innstillingene og de andre
filene. Trykk dataknappen i raden til en enhet som kjører, på siden Enheter, velg
appen, og filene listes opp: databaser først, så innstillinger, så resten.

- **En database** (SQLite, som også Room og Core Data bruker) viser tabellene,
  hver med antall rader. Trykk på en tabell for å se hva som er i den, eller skriv
  en egen spørring i SQL og trykk **Kjør** (Ctrl+Enter). **Lagre rader** gir deg
  svaret som CSV.
- **Innstillinger** vises som navn og verdier: SharedPreferences på Android,
  appens standardverdier på iOS.
- **Alle andre filer** vises som tekst når de er tekst. **Last ned** gir deg en
  kopi av en hvilken som helst fil.
- **Se igjen** kopierer den åpne filen på nytt og kjører den samme spørringen;
  **Fortsett å se** gjør det hvert femte sekund, så du ser hva appen skriver mens
  du bruker den.

Bare en kopi leses. En fil kopieres til denne datamaskinen, med det en database
har skrevet, men ennå ikke lagt inn i selve filen, og kopien kastes når siden
lukkes. Ingenting på enheten endres herfra: en spørring som ville endre databasen,
avvises. De første 500 radene i et svar hentes, og en spørring som tar lenger enn
åtte sekunder, avbrytes.

Hvilke apper som kan leses, avhenger av enheten:

| Enhet | Hvilke apper |
| --- | --- |
| Android-emulator uten Play Store | Alle apper: enheten gir root |
| Alle andre Android-enheter | Apper bygget for feilsøking (feilsøkingsbygg), lest som appen |
| iOS-simulator | Alle apper: mappen deres ligger på denne datamaskinen |
| iPhone | Ingen ennå |

Det samme i en terminal:

```bash
uv run sentinel appdata "Pixel 9"                                   # the apps on it
uv run sentinel appdata "Pixel 9" --app com.example.shop            # the app's files
uv run sentinel appdata --app com.example.shop --file shop.db       # a database's tables
uv run sentinel appdata --app com.example.shop --file shop.db \
    --query "SELECT title, added_at FROM basket ORDER BY added_at"  # add --csv for CSV
uv run sentinel appdata --app com.example.shop --file shop.db --save shop.db
```

Demoappene til Record Shop tar vare på noe å se på: platene og handlekurven i en
database (`shop.db` på Android, `shop.sqlite` på iOS), og det siste søket i
innstillingene. Android-appen er et feilsøkingsbygg.

Prøvd her på emulatorer med Android 12 og Android 15 (demoappen lest som appen
selv, dataene til Chrome lest som root) og på en simulator med iOS 26.5. Ikke
prøvd: en ekte telefon. Det som ikke leses: en kryptert database, som en som
holdes med SQLCipher, og lagringen til en web view på Android, som ikke er
SQLite.

## Inspector

Inspector-knappen i raden til en enhet som kjører, viser skjermen som et bilde:
trykk på et element for å få lokatorene, legge det til et kort som et trinn,
eller ta opp en flyt. Den har en egen side: [Inspector](inspector.md).

## Hva siden trenger

Siden leser verktøyene systemene selv har med seg: `adb` og `emulator` fra
Android SDK (funnet via `ANDROID_HOME`, eller på det vanlige stedet), og
`xcrun simctl` fra Xcode. Uten ett av dem sier den halvdelen av siden hva som må
installeres, og [helsesjekken for plattformene](setup-mac.md#platform-health-check)
på siden System går gjennom alt en plattform trenger. Emulatorer lages i Android
Studio (Device Manager), og simulatorer installeres i Xcode (Settings ›
Components).

En emulator som nettopp har startet, kan vise Androids egen boks «System UI isn't
responding» over appen. En kjøring trykker **Wait** på den. En boks som sier at
appen som testes, ikke svarer, får være: det er et funn.
