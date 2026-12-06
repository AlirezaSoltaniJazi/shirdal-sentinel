# Apparaten

Onderdeel van de [documentatie van Sentinel in het Nederlands](README.md).

De pagina **Apparaten** toont waarop Android- en iOS-kaarten kunnen draaien: elke
Android-emulator en iOS-simulator van deze computer, en de Android-telefoons die
zijn aangesloten. Elk toont zijn systeemversie en of hij draait, de draaiende
eerst.

Android en iOS hebben elk een eigen tabblad, en de pagina opent het tabblad
dat het laatst open was.

- **Starten** zet een apparaat aan, met zijn venster; het pijltje ernaast start
  hem zonder venster. **Stoppen** zet hem uit. De pagina volgt een apparaat
  terwijl het opstart.
- **Gebruiken voor runs** laat de runs van dat platform het apparaat gebruiken.
  Dat wordt opgeslagen als `device` (Android) of `ios_device` (iOS) onder
  `[tool.sentinel.mobile]`: een emulator met zijn naam, een simulator met zijn
  id. Een kaart kan onder **Kaartinstellingen** op dezelfde manier een eigen
  apparaat noemen.
- **Een run start het apparaat dat hij noemt** als het uit staat, wacht tot het
  een app kan ontvangen en laat het draaien. Zonder genoemd apparaat gebruikt een
  run het apparaat dat draait.

Hetzelfde op de opdrachtregel:

```bash
uv run sentinel devices                           # list them
uv run sentinel devices start Pixel_9             # by name, or by the id in the list
uv run sentinel devices start "iPhone 17" --no-window
uv run sentinel devices stop Pixel_9
```

## Meerdere apparaten tegelijk

Eén run kan meerdere apparaten, of meerdere browsers, tegelijk gebruiken. De pagina **Testverdeling**, onder **Draaien** in het menu, neemt de apparaten en browsers, de kaarten (geen gekozen: allemaal) en een manier om ze uit te voeren:

| Manier | Wat het doet |
|---|---|
| **Na elkaar** | Elke kaart op elk apparaat, het ene apparaat na het andere |
| **Parallel** | Elke kaart op elk apparaat, alle apparaten tegelijk |
| **Verdeeld** | De kaarten verdeeld over de apparaten, zodat elke kaart één keer draait |

**Verdeeld** geeft de langste kaart aan het apparaat dat het eerst vrij is, dan de volgende, tot er geen kaart over is. Hoe lang een kaart duurt, komt uit **Kaarten wegen op**: haar **Laatste looptijden** (de mediaan van haar laatste vijf runs; een kaart die nooit draaide, weegt naar haar stappen), haar **Stappen**, of **Elk even zwaar**. Vijf kaarten van 10, 10, 10, 9 en 9 minuten duren 28 minuten op twee apparaten in plaats van 48 op één. **Plan tonen** zegt welk apparaat welke kaart zou uitvoeren en hoe lang de run zou duren, en voert niets uit.

Een kaart draait alleen op de apparaten of browsers van haar platform. De kaarten van een platform waarvan niets gekozen is, blijven buiten de run, en het plan noemt ze. API-kaarten hebben geen apparaat nodig: kies **API**, of geef `--on api`, om ze één keer uit te voeren. Elk apparaat houdt zijn eigen Appium-poorten en voert de kaarten zelf uit, ook als een kaart een ander apparaat noemt.

De eigen pagina van een kaart voert die ene kaart op dezelfde manier uit. De pijl naast **Draaien** biedt **Op meerdere apparaten of browsers…**: kies de apparaten of browsers van het platform van de kaart, en dan **Na elkaar** of **Parallel**. Hij voert de kaart uit zoals die is opgeslagen, dus compileer hem eerst.

Hetzelfde vanaf de opdrachtregel, met `--on` één keer voor elk apparaat of elke browser:

```bash
uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread
uv run sentinel run --on chromium --on firefox --on webkit
uv run sentinel run --on chromium --on api
uv run sentinel run --on "iPhone 17" --on "iPhone 16" --mode sequential
uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread --balance steps --plan
```

`--mode parallel` is de standaard.

<a id="real-devices"></a>

## Echte apparaten

Echte telefoons staan ook op de pagina Apparaten, vóór de emulators en simulators,
met hoe elk wordt bereikt (via een kabel of via het netwerk) en, als hij niet
klaar is, wat hij nog nodig heeft.

**Een Android-telefoon via een kabel.** Zet op de telefoon Opties voor
ontwikkelaars en USB-foutopsporing aan en sluit hem aan. De telefoon vraagt of hij
deze computer moet toestaan: tot je ja zegt, toont de pagina hem als *Wacht op een
ja op het apparaat*.

**Een Android-telefoon via het netwerk.** Open **Een Android-telefoon via het
netwerk verbinden** op de pagina. Beide moeten op hetzelfde netwerk zitten.

1. Op de telefoon: Instellingen › Opties voor ontwikkelaars › Draadloze foutopsporing, aangezet.
2. Een telefoon die nooit met deze computer verbonden was, wordt eerst gekoppeld:
   tik op de telefoon op *Apparaat koppelen met koppelingscode*, en geef de pagina
   het adres en de zes cijfers die hij toont.
3. Maak verbinding met het adres dat de telefoon bovenaan bij Draadloze
   foutopsporing toont.

Telefoons die zich op het netwerk aanbieden, staan in de lijst met een knop
**Verbinden**. Een aangesloten telefoon kan ook zonder koppelen via wifi verder:
druk op **Via wifi gebruiken** in zijn rij en haal dan de kabel los.
**Verbinding verbreken** laat een telefoon op het netwerk gaan.

```bash
uv run sentinel devices pair 192.168.1.23:37199 --code 123456
uv run sentinel devices connect 192.168.1.23:41851
uv run sentinel devices disconnect 192.168.1.23:41851
```

**Een echte iPhone of iPad** staat in de lijst zodra hij is aangesloten en deze
computer vertrouwt; **Koppelen** beantwoordt een telefoon die erom vroeg. Om er een
kaart op te draaien, moet de Ontwikkelaarsmodus aanstaan (Instellingen › Privacy
en beveiliging op de telefoon), en is je Apple-ontwikkelaarsteam nodig om de
hulpapp te ondertekenen die hem bestuurt:

```toml
[tool.sentinel.mobile]
ios_team = "ABCDE12345"    # the ten-character id of your team at Apple
```

Zonder genoemd apparaat gebruikt een iOS-run de simulator die draait, en als er
geen draait een iPhone die klaar is.

Een echt apparaat wordt niet vanaf de pagina gestart of gestopt. Een run die er
een noemt dat niet klaar is, eindigt met wat het nog nodig heeft.

## Apparaatlogs

Een apparaat schrijft op wat het en zijn apps doen: logcat op Android, de
systeemlog op iOS. Druk op de logknop in de rij van een draaiend apparaat op de
pagina Apparaten om hem live te lezen.

- **App** toont alleen wat één app schreef: zijn pakket op Android, zijn naam op
  iOS. De lijst biedt de apps aan die op het apparaat zijn geïnstalleerd.
- **Zo ernstig, of erger** verbergt wat onder een niveau ligt: verbose, debug,
  info, warning, error, fatal.
- **Woorden** houdt de regels die elk woord bevatten dat je typt.
- **Pauzeren** houdt de pagina stil terwijl de log verder wordt gelezen;
  **Wissen** maakt de pagina leeg; **Opslaan** geeft je de getoonde regels als
  bestand.

Hetzelfde in een terminal, tot Ctrl-C:

```bash
uv run sentinel logs                                  # the one device that is running
uv run sentinel logs "Pixel 9" --app com.example.shop --level warning
uv run sentinel logs --grep "sign in" --save signin.log --seconds 30
```

**Een run bewaart de log van zijn app.** Terwijl een Android- of iOS-kaart draait,
wordt wat het apparaat over de app van de kaart schreef bij de run bewaard, en de
pagina van de run linkt ernaar als **Apparaatlog van de app**. Die bevat de eigen
regels van de app en de fouten die de app noemen, zoals een crash. Binnen een
iOS-app schrijven de eigen onderdelen van Apple duizenden regels per minuut:
daarvan worden alleen waarschuwingen en fouten bewaard. De waarden van de geheimen
van de kaart worden als puntjes geschreven. Zet het uit onder **Instellingen ›
Bewijs**, of:

```toml
[tool.sentinel.capture]
device_log = false
```

De log van een simulator wordt met Xcode gelezen en die van een Android-apparaat
met `adb`. De log van een echte iPhone wordt gelezen met `idevicesyslog`
(`brew install libimobiledevice`), wat niet is geprobeerd omdat er geen echte
iPhone bij de hand was.

<a id="network-log"></a>

## Netwerklog

Wat een apparaat aan internet vraagt, en wat er terugkomt: elk verzoek met zijn
adres, headers en body, en het antwoord erop. Druk op **Netwerklog** op de pagina
Apparaten.

Een proxy op deze computer staat tussen het apparaat en internet en leest wat er
voorbijkomt. De proxy is [mitmproxy](https://mitmproxy.org), dat Sentinel als
apart programma draait. Installeer het één keer, op een van beide manieren:

```bash
uv add "shirdal-sentinel[network]"      # beside Sentinel
brew install mitmproxy                  # or for the whole computer
```

Op een apparaat worden twee dingen veranderd, en de pagina haalt ze allebei weer
weg:

1. **Zijn proxy-instelling**, zodat zijn verzoeken via de proxy gaan.
2. **Eén certificaat dat het vertrouwt**, zodat beveiligde verzoeken (HTTPS) ook
   gelezen kunnen worden. Zonder dat certificaat verschijnen de verzoeken toch,
   als "ongelezen", met de server waar ze heen gingen. Het certificaat is dat van
   Sentinel zelf, één keer per persoon gemaakt onder `~/.sentinel/proxy`; de
   privésleutel verlaat deze computer nooit.

| Apparaat | Proxy-instelling | Certificaat |
| --- | --- | --- |
| Android-emulator zonder Play Store | **Zijn netwerk lezen** | **Het certificaat vertrouwen**: voor elke app, tot hij herstart |
| Android-emulator met Play Store | **Zijn netwerk lezen** | Met de hand op zijn scherm geïnstalleerd; de pagina opent de juiste plek |
| Android-telefoon, via kabel of wifi | **Zijn netwerk lezen** | Met de hand op zijn scherm geïnstalleerd |
| iOS-simulator | Met de hand: hij gebruikt de proxy-instelling van de Mac | **Het certificaat vertrouwen** |
| iPhone | Met de hand, in zijn wifi-instellingen | Met de hand, via `http://mitm.it` |

Waar een stap met de hand gebeurt, zet de pagina op een rij waar je op moet
tikken. Vier dingen om te weten:

- **Een met de hand geïnstalleerd certificaat op Android** wordt alleen gelezen
  door apps die gebouwd zijn om zulke certificaten te vertrouwen. Debugbuilds zijn
  dat meestal, en Chrome is het. Een emulator zonder Play Store heeft die grens
  niet, omdat het certificaat bij die van het systeem zelf komt.
- **Chrome leest alleen een met de hand geïnstalleerd certificaat**, op elk
  apparaat: het brengt een eigen lijst van autoriteiten mee en kijkt niet naar
  die van het systeem. Om Chrome op een emulator zonder Play Store te lezen, kies
  je ook **Met de hand installeren** in het menu naast de knop van het
  certificaat. Beide kunnen tegelijk aanwezig zijn.
- **Een app die zijn certificaat vastpint**, weigert dat van de proxy, wat het
  apparaat ook vertrouwt. Zijn verzoeken blijven "ongelezen".
- **Een iOS-simulator heeft geen eigen netwerk.** Hij gebruikt dat van de Mac,
  dus hem lezen betekent de proxy van de Mac instellen, en dan gaat ook alles wat
  de Mac vraagt via de proxy. Sentinel verandert de instellingen van de Mac niet.

Wie de proxy of Sentinel stopt, laat elk apparaat gaan dat ernaar wees. Een
apparaat dat nog een verdwenen proxy noemt, heeft geen internet: de pagina toont
het met **De proxy weghalen**.

Op de pagina:

- **Server**, **Methode**, **Antwoord** en **Woorden** beperken de lijst. Woorden
  worden gezocht in het adres en in wat er werd verstuurd en geantwoord.
- Druk op een rij voor de hele uitwisseling: headers en bodies, JSON netjes
  opgemaakt.
- **Pauzeren**, **Wissen** en **Opslaan**, dat je een HAR-bestand geeft: browsers
  en API-tools openen het.
- **Andere apparaten op dit netwerk** laat elk apparaat op het netwerk de proxy
  gebruiken, wat een iPhone nodig heeft. Uitgeschakeld kunnen alleen deze
  computer en de apparaten die hij draait dat.

Hetzelfde in een terminal, tot Ctrl-C. Aan het eind wordt het apparaat losgelaten:

```bash
uv run sentinel network "Pixel 9"                       # read this device
uv run sentinel network "Pixel 9" --trust               # and make it trust the certificate first
uv run sentinel network "Pixel 9" --host api.example.com --failed --save failed.har
uv run sentinel network                                 # the proxy alone, for a device set by hand
uv run sentinel network "Pixel 9" --untrust             # take the trust away again
uv run sentinel network "Pixel 9" --trust --by-hand     # on the device's own screen: what Chrome needs
```

**Een run kan de netwerklog van zijn apparaat bewaren.** Zet het aan onder
**Instellingen › Bewijs**, kies het voor één run met **Bewaren** naast de
Draaien-knoppen (zie [Logs van een run](evidence.md#logs-of-a-run)), of:

```toml
[tool.sentinel.capture]
network_log = true
```

Terwijl een Android-kaart draait, wordt het apparaat op een eigen proxy van de run
gericht en er daarna weer van afgehaald, en de pagina van de run linkt naar de
**Netwerklog** als HAR-bestand. De waarden van de geheimen van de kaart worden als
puntjes geschreven. Een apparaat dat al een proxy gebruikt, blijft zoals het is,
en als de log niet bewaard kan worden, gaat de run door en zeggen zijn slotregels
waarom. Beveiligde verzoeken worden gelezen als het apparaat het certificaat
vertrouwt, wat de pagina Netwerklog regelt. Bodies worden bewaard tot 64.000
tekens; afbeeldingen en andere inhoud die geen tekst is, worden vermeld, niet
bewaard.

De proxy luistert op poort 8899. Een andere poort:

```toml
[tool.sentinel.proxy]
port = 8900
```

Hier geprobeerd op emulators met Android 12 en Android 15 zonder Play Store
(proxy, certificaat bij die van het systeem, HTTPS van een app gelezen, beide weer
weggehaald; op Android 15 ook het met de hand geïnstalleerde certificaat, en Chrome
ermee gelezen), en op een simulator met iOS 26.5 (certificaat toegevoegd en
verwijderd, gecontroleerd met een beveiligd verzoek via de proxy). Niet
geprobeerd: een echte telefoon; een echte iPhone.

## Appgegevens

Wat een app op zijn apparaat bewaart: zijn databases, zijn voorkeuren en zijn
andere bestanden. Druk op de gegevensknop in de rij van een draaiend apparaat op
de pagina Apparaten, kies de app, en zijn bestanden worden getoond: eerst
databases, dan voorkeuren, dan de rest.

- **Een database** (SQLite, dat ook Room en Core Data gebruiken) toont zijn
  tabellen, elk met zijn aantal rijen. Druk op een tabel om te zien wat erin
  staat, of schrijf een eigen query in SQL en druk op **Draaien** (Ctrl+Enter).
  **Rijen opslaan** geeft je het antwoord als CSV.
- **Voorkeuren** verschijnen als namen en waarden: SharedPreferences op Android,
  de standaardwaarden van de app op iOS.
- **Elk ander bestand** verschijnt als tekst als het tekst is. **Downloaden**
  geeft je een kopie van elk bestand.
- **Opnieuw kijken** kopieert het open bestand opnieuw en draait dezelfde query;
  **Blijven kijken** doet dat elke vijf seconden, zodat je ziet wat de app schrijft
  terwijl je hem gebruikt.

Er wordt alleen een kopie gelezen. Een bestand wordt naar deze computer
gekopieerd, met wat een database heeft geschreven en nog niet in het bestand zelf
heeft gezet, en de kopie wordt weggegooid als de pagina sluit. Op het apparaat
wordt van hieruit niets veranderd: een query die de database zou veranderen, wordt
geweigerd. De eerste 500 rijen van een antwoord worden opgehaald, en een query die
langer dan acht seconden duurt, wordt afgebroken.

Welke apps gelezen kunnen worden, hangt af van het apparaat:

| Apparaat | Welke apps |
| --- | --- |
| Android-emulator zonder Play Store | Elke app: het apparaat geeft root |
| Elk ander Android-apparaat | Apps gebouwd voor debuggen (debugbuilds), gelezen als de app |
| iOS-simulator | Elke app: zijn map staat op deze computer |
| iPhone | Nog geen |

Hetzelfde in een terminal:

```bash
uv run sentinel appdata "Pixel 9"                                   # the apps on it
uv run sentinel appdata "Pixel 9" --app com.example.shop            # the app's files
uv run sentinel appdata --app com.example.shop --file shop.db       # a database's tables
uv run sentinel appdata --app com.example.shop --file shop.db \
    --query "SELECT title, added_at FROM basket ORDER BY added_at"  # add --csv for CSV
uv run sentinel appdata --app com.example.shop --file shop.db --save shop.db
```

De demo-apps van Record Shop bewaren iets om naar te kijken: hun platen en het
winkelmandje in een database (`shop.db` op Android, `shop.sqlite` op iOS), en de
laatste zoekopdracht in hun voorkeuren. De Android-app is een debugbuild.

Hier geprobeerd op emulators met Android 12 en Android 15 (de demo-app gelezen als
de app zelf, de gegevens van Chrome als root) en op een simulator met iOS 26.5.
Niet geprobeerd: een echte telefoon. Wat niet wordt gelezen: een versleutelde
database, zoals een die met SQLCipher wordt bewaard, en de opslag van een web view
op Android, die geen SQLite is.

## Inspector

De Inspector-knop in de rij van een draaiend apparaat toont zijn scherm als
afbeelding: druk op een element om zijn locators te krijgen, het als stap aan een
kaart toe te voegen, of een flow op te nemen. Hij heeft een eigen pagina:
[Inspector](inspector.md).

## Wat de pagina nodig heeft

De pagina leest de tools die de systemen zelf meebrengen: `adb` en `emulator` van
de Android SDK (gevonden via `ANDROID_HOME`, of op hun gebruikelijke plek), en
`xcrun simctl` van Xcode. Zonder een daarvan zegt die helft van de pagina wat er
geïnstalleerd moet worden, en de
[gezondheidscheck van de platforms](setup-mac.md#platform-health-check) op de
pagina Systeem loopt alles na wat een platform nodig heeft. Emulators worden
gemaakt in Android Studio (Device Manager), en simulators geïnstalleerd in Xcode
(Settings › Components).

Een emulator die net is gestart, kan Androids eigen venster "System UI isn't
responding" over de app tonen. Een run drukt daarop op **Wait**. Een venster dat
zegt dat de geteste app niet reageert, wordt met rust gelaten: dat is een
bevinding.
