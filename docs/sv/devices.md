# Enheter

Del av [Sentinels dokumentation på svenska](README.md).

Sidan **Enheter** visar vad Android- och iOS-kort kan köras på: varje
Android-emulator och iOS-simulator på den här datorn, och de Android-telefoner som
är anslutna. Var och en visar sin systemversion och om den är igång, de som är
igång först.

Android och iOS har var sin flik, och sidan öppnar den som var öppen senast.

- **Starta** slår på en enhet, med dess fönster; pilen bredvid startar den utan.
  **Stoppa** stänger av den. Sidan följer en enhet medan den startar.
- **Använd för körningar** låter körningarna på den plattformen använda enheten.
  Det sparas som `device` (Android) eller `ios_device` (iOS) under
  `[tool.sentinel.mobile]`: en emulator med sitt namn, en simulator med sitt id.
  Ett kort kan nämna en egen enhet under **Kortinställningar** på samma sätt.
- **En körning startar enheten den nämner** när den är avstängd, väntar tills den
  kan ta emot en app och låter den vara igång. Utan nämnd enhet använder en
  körning den som är igång.

Samma sak från kommandoraden:

```bash
uv run sentinel devices                           # list them
uv run sentinel devices start Pixel_9             # by name, or by the id in the list
uv run sentinel devices start "iPhone 17" --no-window
uv run sentinel devices stop Pixel_9
```

## Flera enheter samtidigt

En körning kan använda flera enheter, eller flera webbläsare, samtidigt. Sidan **Testfördelning**, under **Kör** i menyn, tar enheterna och webbläsarna, korten (inga valda: alla) och ett sätt att köra dem:

| Sätt | Vad det gör |
|---|---|
| **I tur och ordning** | Varje kort på varje enhet, en enhet i taget |
| **Parallellt** | Varje kort på varje enhet, alla enheter samtidigt |
| **Fördelat** | Korten fördelade mellan enheterna, så att varje kort körs en gång |

**Fördelat** ger det längsta kortet till den enhet som blir ledig först, sedan det näst längsta, tills inga kort är kvar. Hur länge ett kort tar kommer från **Vikta korten efter**: kortets **Senaste körtider** (medianen av dess fem senaste körningar; ett kort som aldrig körts vägs efter sina steg), dess **Steg**, eller **Lika mycket**. Fem kort på 10, 10, 10, 9 och 9 minuter tar 28 minuter på två enheter i stället för 48 på en. **Visa planen** visar vilken enhet som skulle köra vilket kort och hur lång tid körningen borde ta, och kör ingenting.

Ett kort körs bara på enheterna eller webbläsarna för sin plattform. Korten för en plattform där inget är valt lämnas utanför, och planen nämner dem. API-kort behöver ingen enhet: välj **API**, eller ange `--on api`, för att köra dem en gång. Varje enhet behåller sina egna Appium-portar och kör korten själv även när ett kort anger en annan enhet.

Sidan för ett kort kör just det kortet på samma sätt. Pilen bredvid **Kör** erbjuder **På flera enheter eller webbläsare…**: välj enheterna eller webbläsarna för kortets plattform, sedan **I tur och ordning** eller **Parallellt**. Den kör kortet som det är sparat, så kompilera det först.

Samma sak från kommandoraden, med `--on` en gång för varje enhet eller webbläsare:

```bash
uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread
uv run sentinel run --on chromium --on firefox --on webkit
uv run sentinel run --on chromium --on api
uv run sentinel run --on "iPhone 17" --on "iPhone 16" --mode sequential
uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread --balance steps --plan
```

`--mode parallel` är standard.

<a id="real-devices"></a>

## Riktiga enheter

Riktiga telefoner finns också på sidan Enheter, före emulatorerna och
simulatorerna, med hur var och en nås (med kabel eller över nätverket) och, när den
inte är redo, vad den fortfarande behöver.

**En Android-telefon med kabel.** Slå på Utvecklaralternativ och USB-felsökning på
telefonen och anslut den. Telefonen frågar om den ska tillåta den här datorn: tills
du säger ja visar sidan den som *Behöver ett ja på enheten*.

**En Android-telefon över nätverket.** Öppna **Anslut en Android-telefon över
nätverket** på sidan. Båda måste vara på samma nätverk.

1. På telefonen: Inställningar › Utvecklaralternativ › Trådlös felsökning, påslaget.
2. En telefon som aldrig har anslutits till den här datorn parkopplas först: tryck
   på *Parkoppla enhet med parkopplingskod* på telefonen, och ge sidan adressen och
   de sex siffror den visar.
3. Anslut till adressen som telefonen visar högst upp i Trådlös felsökning.

Telefoner som erbjuder sig på nätverket listas med en knapp **Anslut**. En telefon
som är ansluten med kabel kan också fortsätta via Wi-Fi utan parkoppling: tryck
**Använd via Wi-Fi** på dess rad och koppla sedan ur kabeln. **Koppla från** släpper
en telefon på nätverket.

```bash
uv run sentinel devices pair 192.168.1.23:37199 --code 123456
uv run sentinel devices connect 192.168.1.23:41851
uv run sentinel devices disconnect 192.168.1.23:41851
```

**En riktig iPhone eller iPad** listas så snart den är ansluten och litar på den
här datorn; **Parkoppla** svarar en telefon som har frågat. För att köra ett kort på
den behövs Utvecklarläge påslaget (Inställningar › Integritet och säkerhet på
telefonen), och ditt utvecklarteam hos Apple, för att signera hjälpappen som styr
den:

```toml
[tool.sentinel.mobile]
ios_team = "ABCDE12345"    # the ten-character id of your team at Apple
```

Utan nämnd enhet använder en iOS-körning simulatorn som är igång, och om ingen är
igång en iPhone som är redo.

En riktig enhet startas eller stoppas inte från sidan. En körning som nämner en som
inte är redo avslutas med vad den fortfarande behöver.

## Enhetsloggar

En enhet skriver ner vad den och dess appar gör: logcat på Android, systemloggen på
iOS. Tryck på loggknappen på raden för en enhet som är igång på sidan Enheter för
att läsa den live.

- **App** visar bara vad en app skrev: dess paket på Android, dess namn på iOS.
  Listan erbjuder apparna som är installerade på enheten.
- **Så allvarligt, eller mer** döljer det som ligger under en nivå: verbose,
  debug, info, warning, error, fatal.
- **Ord** behåller raderna som har varje ord du skriver.
- **Pausa** håller sidan stilla medan loggen fortsätter att läsas; **Rensa** tömmer
  sidan; **Spara** ger dig raderna som visas som en fil.

Samma sak i en terminal, tills Ctrl-C:

```bash
uv run sentinel logs                                  # the one device that is running
uv run sentinel logs "Pixel 9" --app com.example.shop --level warning
uv run sentinel logs --grep "sign in" --save signin.log --seconds 30
```

**En körning behåller loggen för sin app.** Medan ett Android- eller iOS-kort körs
behålls det som enheten skrev om kortets app tillsammans med körningen, och
körningens sida länkar till det som **Enhetslogg för appen**. Den innehåller appens
egna rader och de fel som nämner appen, som en krasch. Inne i en iOS-app skriver
Apples egna delar tusentals rader i minuten: av dem behålls bara varningar och fel.
Värdena för kortets hemligheter skrivs som punkter. Stäng av det under
**Inställningar › Bevis**, eller:

```toml
[tool.sentinel.capture]
device_log = false
```

Loggen för en simulator läses med Xcode och loggen för en Android-enhet med `adb`.
Loggen för en riktig iPhone läses med `idevicesyslog`
(`brew install libimobiledevice`), vilket inte har provats eftersom ingen riktig
iPhone fanns till hands.

<a id="network-log"></a>

## Nätverkslogg

Vad en enhet ber internet om, och vad som kommer tillbaka: varje begäran med dess
adress, huvuden och innehåll, och svaret på den. Tryck **Nätverkslogg** på sidan
Enheter.

En proxy på den här datorn står mellan enheten och internet och läser det som
passerar. Proxyn är [mitmproxy](https://mitmproxy.org), som Sentinel kör som ett
eget program. Installera det en gång, på något av sätten:

```bash
uv add "shirdal-sentinel[network]"      # beside Sentinel
brew install mitmproxy                  # or for the whole computer
```

Två saker ändras på en enhet, och sidan tar bort båda igen:

1. **Dess proxyinställning**, så att dess begäranden går genom proxyn.
2. **Ett certifikat som den litar på**, så att säkra begäranden (HTTPS) också kan
   läsas. Utan det visas begärandena ändå, som ”olästa”, med servern de gick till.
   Certifikatet är Sentinels eget, skapat en gång per person under
   `~/.sentinel/proxy`; dess privata nyckel lämnar aldrig den här datorn.

| Enhet | Proxyinställning | Certifikat |
| --- | --- | --- |
| Android-emulator utan Play Store | **Läs dess nätverk** | **Lita på certifikatet**: för alla appar, tills den startar om |
| Android-emulator med Play Store | **Läs dess nätverk** | Installerat för hand på dess skärm; sidan öppnar rätt ställe |
| Android-telefon, med kabel eller via Wi-Fi | **Läs dess nätverk** | Installerat för hand på dess skärm |
| iOS-simulator | För hand: den använder Mac-datorns proxyinställning | **Lita på certifikatet** |
| iPhone | För hand, i dess Wi-Fi-inställningar | För hand, från `http://mitm.it` |

Där ett steg görs för hand listar sidan vad du ska trycka på. Fyra saker att veta:

- **Ett certifikat som installerats för hand på Android** läses bara av appar som
  är byggda för att lita på sådana certifikat. Felsökningsbyggen är det oftast,
  och Chrome är det. En emulator utan Play Store har inte den gränsen, eftersom
  certifikatet hamnar bland systemets egna.
- **Chrome läser bara ett certifikat som installerats för hand**, på alla enheter:
  den har med sig en egen lista över certifikatutfärdare och tittar inte på
  systemets. För att läsa Chrome på en emulator utan Play Store, välj även
  **Installera för hand** i menyn bredvid certifikatets knapp. Båda kan finnas
  samtidigt.
- **En app som fäster sitt certifikat** avvisar proxyns, vad enheten än litar på.
  Dess begäranden förblir ”olästa”.
- **En iOS-simulator har inget eget nätverk.** Den använder Mac-datorns, så att
  läsa den innebär att ställa in Mac-datorns proxy, och då går också allt som
  Mac-datorn begär genom proxyn. Sentinel ändrar inte Mac-datorns inställningar.

Stoppas proxyn, eller Sentinel, släpps varje enhet som pekade på den. En enhet som
fortfarande nämner en proxy som är borta har inget internet: sidan visar den med
**Ta bort proxyn**.

På sidan:

- **Server**, **Metod**, **Svar** och **Ord** smalnar av listan. Ord letas efter i
  adressen och i det som skickades och besvarades.
- Tryck på en rad för hela utbytet: huvuden och innehåll, JSON snyggt uppställt.
- **Pausa**, **Rensa** och **Spara**, som ger dig en HAR-fil: webbläsare och
  API-verktyg öppnar den.
- **Andra enheter i det här nätverket** låter vilken enhet som helst på nätverket
  använda proxyn, vilket en iPhone behöver. Avstängt kan bara den här datorn och
  enheterna den kör göra det.

Samma sak i en terminal, tills Ctrl-C. Enheten släpps i slutet:

```bash
uv run sentinel network "Pixel 9"                       # read this device
uv run sentinel network "Pixel 9" --trust               # and make it trust the certificate first
uv run sentinel network "Pixel 9" --host api.example.com --failed --save failed.har
uv run sentinel network                                 # the proxy alone, for a device set by hand
uv run sentinel network "Pixel 9" --untrust             # take the trust away again
uv run sentinel network "Pixel 9" --trust --by-hand     # on the device's own screen: what Chrome needs
```

**En körning kan behålla nätverksloggen för sin enhet.** Slå på det under
**Inställningar › Bevis**, välj det för en körning med **Behåll** bredvid
Kör-knapparna (se [Loggar från en körning](evidence.md#logs-of-a-run)), eller:

```toml
[tool.sentinel.capture]
network_log = true
```

Medan ett Android-kort körs riktas enheten mot en egen proxy för körningen och bort
från den efteråt, och körningens sida länkar till **Nätverksloggen** som en
HAR-fil. Värdena för kortets hemligheter skrivs som punkter. En enhet som redan
använder en proxy lämnas som den är, och när loggen inte kan behållas fortsätter
körningen och dess avslutande rader säger varför. Säkra begäranden läses när
enheten litar på certifikatet, vilket sidan Nätverkslogg ordnar. Innehåll behålls
upp till 64 000 tecken; bilder och annat innehåll som inte är text noteras, men
behålls inte.

Proxyn lyssnar på port 8899. En annan port:

```toml
[tool.sentinel.proxy]
port = 8900
```

Provat här på emulatorer med Android 12 och Android 15 utan Play Store (proxy,
certifikat bland systemets, HTTPS från en app läst, båda borttagna igen; på
Android 15 även certifikatet installerat för hand, och Chrome läst med det), och
på en simulator med iOS 26.5 (certifikat tillagt och borttaget, kontrollerat med
en säker begäran genom proxyn). Inte provat: en riktig telefon; en riktig iPhone.

## Appdata

Det som en app behåller på sin enhet: dess databaser, dess inställningar och dess
andra filer. Tryck på dataknappen på raden för en enhet som är igång på sidan
Enheter, välj appen, och dess filer listas: databaser först, sedan inställningar,
sedan resten.

- **En databas** (SQLite, som även Room och Core Data använder) visar sina
  tabeller, var och en med sitt antal rader. Tryck på en tabell för att se vad den
  innehåller, eller skriv en egen fråga i SQL och tryck **Kör** (Ctrl+Enter).
  **Spara rader** ger dig svaret som CSV.
- **Inställningar** visas som namn och värden: SharedPreferences på Android,
  appens standardvärden på iOS.
- **Alla andra filer** visas som text när de är text. **Ladda ned** ger dig en
  kopia av vilken fil som helst.
- **Titta igen** kopierar den öppna filen igen och kör samma fråga; **Fortsätt
  titta** gör det var femte sekund, så att du ser vad appen skriver medan du
  använder den.

Bara en kopia läses. En fil kopieras till den här datorn, med det som en databas
har skrivit men ännu inte fört in i själva filen, och kopian kastas när sidan
stängs. Ingenting på enheten ändras härifrån: en fråga som skulle ändra databasen
avvisas. De första 500 raderna i ett svar hämtas, och en fråga som tar längre än
åtta sekunder avbryts.

Vilka appar som kan läsas beror på enheten:

| Enhet | Vilka appar |
| --- | --- |
| Android-emulator utan Play Store | Alla appar: enheten ger root |
| Alla andra Android-enheter | Appar byggda för felsökning (felsökningsbyggen), lästa som appen |
| iOS-simulator | Alla appar: deras mapp finns på den här datorn |
| iPhone | Inga ännu |

Samma sak i en terminal:

```bash
uv run sentinel appdata "Pixel 9"                                   # the apps on it
uv run sentinel appdata "Pixel 9" --app com.example.shop            # the app's files
uv run sentinel appdata --app com.example.shop --file shop.db       # a database's tables
uv run sentinel appdata --app com.example.shop --file shop.db \
    --query "SELECT title, added_at FROM basket ORDER BY added_at"  # add --csv for CSV
uv run sentinel appdata --app com.example.shop --file shop.db --save shop.db
```

Record Shops demoappar behåller något att titta på: sina skivor och varukorgen i en
databas (`shop.db` på Android, `shop.sqlite` på iOS), och den senaste sökningen i
sina inställningar. Android-appen är ett felsökningsbygge.

Provat här på emulatorer med Android 12 och Android 15 (demoappen läst som appen
själv, Chromes data läst som root) och på en simulator med iOS 26.5. Inte provat:
en riktig telefon. Det som inte läses: en krypterad databas, som en som hålls med
SQLCipher, och lagringen för en web view på Android, som inte är SQLite.

## Inspector

Inspector-knappen på raden för en enhet som är igång visar dess skärm som en bild:
tryck på ett element för att få dess lokatorer, lägga till det i ett kort som ett
steg, eller spela in ett flöde. Den har en egen sida: [Inspector](inspector.md).

## Vad sidan behöver

Sidan läser verktygen som systemen själva har med sig: `adb` och `emulator` från
Android SDK (hittade via `ANDROID_HOME`, eller på sin vanliga plats), och
`xcrun simctl` från Xcode. Utan ett av dem säger den halvan av sidan vad som ska
installeras, och
[hälsokontrollen för plattformarna](setup-mac.md#platform-health-check) på sidan
System går igenom allt som en plattform behöver. Emulatorer skapas i Android
Studio (Device Manager), och simulatorer installeras i Xcode (Settings ›
Components).

En emulator som just har startat kan visa Androids egen ruta ”System UI isn't
responding” över appen. En körning trycker på **Wait** i den. En ruta som säger att
appen som testas inte svarar lämnas i fred: det är ett fynd.
