## Börja här {#start-here}

Ett **kort** är ett testfall: en lista med steg som en webbläsare kör i ordning.
Ett kort godkänns när varje steg gjorde det det skulle.

Det finns tre sätt att skapa ett kort. Alla tre slutar på samma ställe, en lista
med steg som du kan läsa, redigera och köra.

| Sätt | Det du gör | Bra för |
|---|---|---|
| Skriv stegen | Du lägger till stegen ett i taget och säger med enkla ord vad vart och ett gör | Full kontroll |
| Beskriv det | Du skriver hela testet som en kort text; Claude räknar ut stegen | Ett snabbt första utkast |
| Spela in det | Du gör flödet själv i en webbläsare eller på en enhet; varje klick eller tryck blir ett steg | Långa flöden, utan AI |

Skapa ett kort med **Nytt kort** eller **Spela in ett flöde** på sidan Kort.

Claude används bara när ett steg är nytt eller redigerat. Den tittar på sidan en
gång, hittar elementet som steget menar och sparar det i kortet. Efter det
spelas kortet upp utan Claude, så körningar går snabbt och kostar ingenting.

### Plattformar

Sidan Kort har en del per plattform: **Web**, **API**, **Android** och **iOS**.
Webbkort testar sidor i en webbläsare. API-kort anropar servern bakom appen: se
**API-kort** nedan. Android-kort testar en app på en telefon eller en emulator,
och iOS-kort på en iPhone-simulator: se **Android-kort** och **iOS-kort**
nedan. **Nytt kort** frågar vilken plattform det nya kortet är för.

## Steg {#steps}

Varje steg har en typ. Typen avgör vad steget kan göra och om det behöver
Claude.

| Typ | Vad den gör | Exempel | Använder Claude |
|---|---|---|---|
| Navigera | Öppnar en adress | `open example.com/login` | Aldrig |
| Åtgärd | Klickar, skriver, väljer, kryssar i, trycker på en tangent, väntar | `click Sign in` | En gång |
| Kontroll | Kontrollerar något på sidan | `the title contains Welcome` | En gång |
| Tillgänglighet | Skannar sidan efter tillgänglighetsproblem | `page meets WCAG 2.2 AA` | Aldrig |
| Extrahera | Sparar en tabell, lista eller ett formulär i en fil | `save every order to orders.csv` | En gång |
| Begäran | Anropar en servers API | `GET /api/orders` | Aldrig |

Ett steg är en instruktion. "Logga in som admin" är tre steg: skriv namnet,
skriv lösenordet, klicka på knappen.

Ett steg som säger **Behöver kompileras** är nytt eller redigerat: tryck
**Compile & run**, så kompilerar Claude det. Ett steg som säger **Kompilerat**
spelas upp som det är.

Under **Detaljer** kan du själv ge ett steg dess lokator, som alternativ. Ett
sådant steg använder aldrig Claude. Inspelade kort skrivs på det här sättet.

### Sparade element

En lokator som många steg delar sparas en gång, med ett namn. **Lokatorer ›
Sparade element** är biblioteket: ett element har en lokator för **Web**,
**Android** och **iOS**, eller en **Gemensam** för varje plattform som inte har
en egen. Lägg till ett där, eller med **Spara som ett element** på ett element
som valts i Inspector. Ett steg använder det i sina alternativ som
`element: its_name`, och använder aldrig Claude. Samma steg körs då på alla
plattformar, och när elementet ändras i biblioteket följer alla steg som nämner
det med.

**Lokatorer › Hastighet** visar hur lång tid varje steg tog att hitta sitt
element i tidigare körningar: den vanliga tiden, den långsammaste och lokatorn
som hittade det, med det långsammaste steget först. Tiden inkluderar väntan på
en sida som fortfarande laddas.

### Inspector

För att hitta en lokator utan att skriva den, tryck **Inspector** på sidan Kort.
Välj **En webbläsare**, skriv en adress och tryck **Öppna**: sidan visas som en
bild. Tryck på ett element i den för att se vad det är, och de lokatorer som
hittar det och inget annat. Ett tryck på en del av en knapp, en länk eller ett
fält väljer den kontrollen, som är den som har test-id:t. **Lägg till i ett
kort** gör det till ett steg (ett klick, skriven text eller en kontroll) i ett
kort du väljer, eller i ett nytt som först öppnar sidan.
**Klicka på sidan**, piltangenterna och skrivande navigerar på webbplatsen från
bilden; **Webbläsarsession** öppnar sidan med en sparad profil, inloggad. **Ta
tid på dem** provar varje lokator för det valda elementet och visar hur lång tid
sökningen tog.
Samma sida tittar på skärmen på en Android-enhet eller en iOS-simulator.
**Ta en skärmbild** och **Starta inspelningen** sparar sidan eller skärmen i
biblioteket Skärmklipp; en riktig iPhone fångas bara så.

### Åtgärder på själva webbläsaren

Vissa åtgärder gäller inte ett element: ladda om sidan, en hård omladdning (utan
webbläsarens cache), rensa kakorna, byta internetanslutning, rulla till toppen
eller botten av sidan. Lägg till ett Åtgärd-steg, öppna dess **Detaljer** och
välj en under **Färdig åtgärd**. De använder aldrig Claude.

### API-kort

Ett API-kort anropar servern bakom appen och kontrollerar vad den svarar. Ingen
webbläsare öppnas och Claude används aldrig. Välj **API** på sidan Kort och
tryck **Nytt kort**; ge det adressen till API:t, så att ett steg kan ange en
sökväg.

- **Ett Begäran-steg** skickar en begäran. Skriv metoden och adressen som
  stegets text, till exempel `POST /api/login`. Under **Detaljer** finns
  headrarna, kroppen, statusen som svaret måste ha (tomt: alla statusar under
  400 godkänns) och det som behålls från svaret.
- **Frågeparametrar** läggs i *Frågevärden*, ett per rad, till exempel
  `genre = Jazz`. De läggs till adressen efter frågetecknet.
- **Ett Kontroll-steg** kontrollerar svaret på begäran före det: statusen, en
  header, kroppen eller ett av dess fält, formen, tiden det tog eller storleken.
  Ett fält anges med sin position, som `user.name`, `items[0].id`,
  `items.length` (hur många element) eller `title.length` (hur många tecken).
- **Schemat för ett svar.** Välj *Schema (JSON Schema)* och klistra in ett JSON
  Schema: det säger vilka fält som måste finnas och av vilken typ. En körning
  nämner varje ställe där svaret avviker från det.
- **En datamängd.** Ett API-kort har datarader som vilket kort som helst. Använd
  `{{column}}` i en adress, ett frågevärde, en kropp eller ett förväntat värde,
  så körs kortet en gång per rad.
- **Behåll ett värde.** Under *Behåll från svaret* skriver du ett namn och
  positionen för dess värde, som `token = body.token`. Varje senare steg
  använder det som `{{token}}`. En position är `status`, `time`, `url`,
  `header.<name>`, `cookie.<name>`, `body` eller `body.<field>`.

Körningssidan visar varje begäran med sitt svar. Kortets hemligheter, ett
behållet värde med ett hemligt namn (som `token`) och headrar som
`Authorization` visas som punkter.

**API och webbläsare i ett kort.** Lägg till ett Begäran-steg i ett webbkort:
det körs mot API:t. För att använda det som behölls på sidorna, lägg till ett
Åtgärd-steg och välj en av dessa under **Färdig åtgärd**; ange sedan ditt eget
namn och värde i dess alternativ:

| Åtgärd | Alternativ |
|---|---|
| Ge webbplatsen en kaka | `verb: set_cookie`, `value: session={{token}}` |
| Lägg en post i webbplatsens lagring | `verb: set_storage` (eller `set_session_storage`), `value: token={{token}}` |
| Skicka en header med varje begäran från webbläsaren | `verb: set_header`, `value: Authorization=Bearer {{token}}` |

Ett Kontroll-steg i ett webbkort har en brytare, **Kontrollera svaret på
begäran före, inte sidan**. I ett API-kort anger ett steg i webbläsaren det
under **Körs på**. Inställningarna för ett API-kort har inget om en webbläsare
förrän ett av dess steg körs i en.

Sex exempelkort visar allt detta. Deras namn börjar med **Example: Record shop
API**: inloggning och en beställning, svarets schema, svarets tid och storlek,
frågeparametrar, en datamängd, och API:t tillsammans med webben.

### Belastningstester

Ett API-kort kan köras av många virtuella användare samtidigt, för att se hur
snabbt servern svarar under belastning och var den brister. Tryck **Ställ in**
under **Belastningstest**, längst ner på kortets sida, och sedan
**Kör belastningstest**.

- **Formen** säger hur användarna kommer och går: kvar på det du förväntar dig
  (*Belastning*), en användare för att se att det fungerar (*Smoke*), mer än
  det vanliga (*Stress*), en plötslig topp (*Spike*), i timmar (*Soak*), fler
  tills något brister (*Breakpoint*), eller dina egna faser (*Anpassad*).
  Diagrammet visar körningen innan den startar.
- **Tröskelvärden** avgör om körningen godkänns: tiden som 95 % av begärandena
  måste hålla sig under, andelen som får misslyckas, eller antalet begäranden
  per sekund som måste nås. Välj en begäran under **Tröskelvärden för** för att
  ge den egna.
- **Medan den körs** visar sidan användarna, takten, tiderna och felen.
  **Stoppa** avslutar körningen och behåller rapporten. Bara en
  belastningskörning pågår åt gången.
- **Rapporten** har tiderna under körningen, varje begäran för sig, och vad som
  gick fel. De senaste listas under inställningarna.
- **Prestanda**, i menyn, listar varje belastningskörning. Välj ett kort där för
  att se hur dess tider, fel och takt har utvecklats från körning till körning.
  På en rapport markerar **Gör till baslinje** körningen som senare körningar
  mäts mot, och **Jämför med** ställer en annan körning bredvid.

En belastningskörning läser variablerna för miljön som är vald i
toppfältet. Den frågar först när miljön heter `Production`, `prod` eller `live`:
ett belastningstest gör en tjänst långsammare för dem som använder den. Samma
körning från en terminal eller i CI är `uv run sentinel load my-card`.

### Android-kort

Ett Android-kort testar en app på en telefon, en surfplatta eller en emulator.
Du skriver det som ett webbkort: Åtgärd- och Kontroll-steg med enkla ord, som
Claude kompilerar en gång från skärmen, eller med en egen lokator under
**Detaljer**.

**Före den första körningen** (varje installationssteg finns i **Förbereda en
Mac för Android och iOS**):

1. Installera Appium och dess Android-drivrutin: `npm install -g appium`, sedan
   `appium driver install uiautomator2`.
2. Starta en emulator (Android Studio › Device Manager), eller anslut en telefon
   med USB-felsökning påslagen. `adb devices` ska visa den.

En körning startar Appium själv när det inte är igång. **Inställningar ›
Telefoner, surfplattor och emulatorer** har dess adress och enheten som används.

**Kortets app.** Välj **Android** på sidan Kort, tryck **Nytt kort** och ange
appens paketnamn, som `com.example.shop`. Under **Kortinställningar** kan du
också ange en `.apk`-fil som installeras först, och låta appens data rensas före
varje körning. Körningen öppnar appen före det första steget.

**Det som är likadant.** Klicka (ett tryck), skriva, tömma, kryssa i, välja,
vänta, och kontrollerna: synlig, aktiverad, ikryssad, text, antal, värde. Mjuka
kontroller, datarader, hemligheter och steg som kanske inte har något att göra
fungerar som på en sida.

**Det en app lägger till.** Under **Färdig åtgärd**: tryck på Bakåt-tangenten,
svep uppåt eller nedåt. Ett Navigera-steg som säger `open the app` öppnar appen
på nytt från början. Ett element längre ner i en lång lista nås genom att rulla
av sig självt.

**Så hittas ett element.** Med sitt id (`test_id`), sin beskrivning för
skärmläsare (`label`), vad det är och vad det säger (`role`), sin text, tipset i
ett tomt fält (`placeholder`) eller en XPath. CSS hittar ingenting i en app.

**Med API:t.** Lägg till ett Begäran-steg i ett Android-kort: det körs mot
API:t, och det som det behåller kan användas i appstegen som `{{name}}`.

Tillgänglighetsskanningar, lokaliseringskontroller, Extrahera-steg och fria kort
är bara för webbkort. **Example: Record shop app (Android)** installerar
demoappen som följer med Sentinel och körs mot den.

### iOS-kort

Ett iOS-kort testar en app på en iPhone-simulator. Det skrivs och körs som ett
Android-kort.

**Före den första körningen:** en Mac med Xcode; Appium med dess iOS-drivrutin
(`appium driver install xcuitest`); och en simulator som körs (Xcode ›
Open Developer Tool › Simulator). Den första körningen på en simulator tar några
minuter, medan Appium bygger hjälparen som styr den.

**Kortets app** anges med sitt bundle-id. Under **Kortinställningar** kan du
ange en `.app`-mapp (eller en `.zip` av den) som installeras först.

**Det som ändras.** En iPhone har ingen Bakåt-tangent: *Tryck på
Bakåt-tangenten* trycker på bakåtknappen på skärmen. Ett element hittas med sin
tillgänglighetsidentifierare (`test_id`), sin tillgänglighetsetikett (`label`),
vad det är och vad det säger (`role`), sin text, exempeltexten i ett fält eller
en XPath.

**Example: Record shop app (iOS)** installerar demoappen på simulatorn som körs
och kör samma steg som Android-exemplet.

### Enheter

Sidan **Enheter** visar varje Android-emulator och iOS-simulator på den här
datorn, och anslutna Android-telefoner, de som körs först.

Android och iOS har var sin flik, och sidan öppnar den som var öppen senast.

- **Starta** slår på en enhet. Pilen bredvid startar den utan fönster.
  **Stoppa** stänger av den.
  Tills den är avstängd visas den som **Stoppar**.
- **Använd för körningar** låter körningarna för den plattformen använda
  enheten. En körning startar enheten som den nämner när den är avstängd, och
  låter den vara på.
- När ingen enhet är vald använder en körning den som körs.

**Testfördelning**, i menyn, kör kort på de enheter och webbläsare du väljer,
samtidigt. **I tur och ordning** kör varje kort på varje enhet, den ena efter
den andra; **Parallellt** kör varje kort på varje enhet, alla samtidigt;
**Fördelat** delar upp korten mellan enheterna, så att varje kort körs en gång
och körningen blir klar tidigare. **Visa planen** säger vilken enhet som
skulle köra vilket kort. Bara korten för de valda plattformarna körs; välj
**API** för API-korten. Sidan för ett kort gör detsamma för det kortet: pilen
bredvid **Kör** erbjuder **På flera enheter eller webbläsare…**.

Från kommandoraden: `sentinel devices`, `sentinel devices start <name>` och
`sentinel devices stop <name>`.

**En enhets logg.** Loggknappen på raden för en enhet som körs visar direkt vad
enheten och dess appar skriver: filtrera på app, på hur allvarlig raden är och
på ord, pausa den och spara det som visas i en fil. En körning på en enhet
behåller loggen för sin app, och körningssidan länkar till den.

**Nätverksloggen.** **Nätverkslogg** på sidan Enheter visar vad en enhet begär
från internet och vad som kommer tillbaka, läst av en proxy på den här datorn.
Den behöver mitmproxy: `uv add "shirdal-sentinel[network]"` eller
`brew install mitmproxy`. **Läs dess nätverk** pekar en Android-enhet mot
proxyn, och **Lita på certifikatet** låter säkra begäranden läsas: direkt på en
iOS-simulator och en emulator utan Play Store, för hand på alla andra
Android-enheter, där sidan säger vad du ska trycka på. Chrome läser bara ett
certifikat som installerats för hand: menyn vid knappen installerar det så på
vilken Android-enhet som helst. Begäranden från en app som inte litar på
certifikatet visas som "inte lästa". Filtrera på server,
metod, svar och ord; tryck på en rad för att se hela utbytet; **Spara** ger dig
en HAR-fil. Att stoppa proxyn släpper alla enheter. En iOS-simulator använder
själva Macens proxyinställning, som Sentinel inte ändrar, och en iPhone ställs
in för hand: **Så läser du den** listar stegen. I en terminal:
`sentinel network <device>`. En körning på en Android-enhet behåller sin
nätverkslogg när **Inställningar › Bevis** säger det.

**Appdata.** Dataknappen på raden för en enhet som körs visar vad en app sparar
på den. Välj appen: först kommer dess databaser, sedan dess inställningar, sedan
dess andra filer. En databas visar sina tabeller; tryck på en, eller skriv en
fråga i SQL och tryck **Kör** (Ctrl+Enter). **Fortsätt titta** kopierar filen
igen var femte sekund och kör samma fråga, så att du ser vad appen skriver medan
du använder den. Bara en kopia läses, och en fråga som skulle ändra databasen
avvisas. Alla appar kan läsas på en Android-emulator utan Play Store och på en
iOS-simulator; på alla andra Android-enheter, appar byggda för felsökning. I en
terminal: `sentinel appdata --app <id>`.

**Inspector.** Inspector-knappen på raden för en enhet som körs visar dess
skärm som en bild. Tryck på ett element: sidan visar vad enheten säger om det,
och de lokatorer som hittar det och inget annat, i den ordning ett kort provar
dem. **Lägg till i ett kort** gör det till ett steg (ett tryck, skriven text
eller en kontroll) som aldrig använder Claude; kopieringsknappen kopierar en
lokator till ett stegs alternativ. **Tryck på skärmen**, piltangenterna, och
Bakåt, Hem och Enter navigerar i appen från sidan. Ett kort som körs på enheten
tar över: tryck **Titta igen** efteråt. Samma sida tittar på en sida i en
webbläsare: se **Inspector** under **Steg**.

**Riktiga enheter** visas först, med hur var och en nås och vad den fortfarande
saknar.

- **En Android-telefon med kabel:** slå på USB-felsökning, anslut den och säg ja
  på telefonen när den frågar om den här datorn.
- **En Android-telefon över nätverket:** öppna **Anslut en Android-telefon över
  nätverket**. Slå på trådlös felsökning på telefonen, parkoppla den med
  adressen och de sex siffror som telefonen visar, och anslut sedan till
  adressen högst upp på den skärmen. En telefon med kabel kan också gå över till
  Wi-Fi med **Använd via Wi-Fi**.
- **En riktig iPhone** visas så snart den är ansluten och litar på den här
  datorn. För att köra ett kort på den, slå på utvecklarläge på telefonen och
  ange ditt Apple-utvecklarteam under **Inställningar › Telefoner, surfplattor
  och emulatorer**.

### Väntan

| Typ | Vad det är | Var |
|---|---|---|
| Implicit väntan | Hur länge varje steg väntar på sitt element, och varje kontroll på att uppfyllas | Inställningar, eller en egen tid för kortet i Kortinställningar |
| Explicit väntan | En tid bara för ett steg, längre eller kortare | Stegets Detaljer |
| Vänta tills | En åtgärd som väntar tills ett element är synligt, dolt, aktiverat eller inaktiverat | Skriv den som ett steg: `wait until the spinner is gone` |
| Fast väntan | En paus på så många sekunder | En färdig åtgärd. Använd den sist: antingen är den för kort eller så slösar den tid |

En kontroll väntar redan tills den uppfylls, så "vänta tills sidan säger Sparat"
är helt enkelt ett Kontroll-steg.

### Hårda och mjuka kontroller

Ett Kontroll- eller Tillgänglighet-steg är en kontroll. När en kontroll
misslyckas kan körningen göra två saker:

| Typ | När den misslyckas | Använd den för |
|---|---|---|
| Hård kontroll (standard) | Nästa steg hoppas över | Något som resten beror på: rätt sida öppnades, inloggningen fungerade |
| Mjuk kontroll | Felet noteras och körningen fortsätter | Saker som kan vara fel var för sig: en etikett, en rubrik, ett pris |

Kortet misslyckas i båda fallen. Skillnaden är hur mycket en körning berättar
för dig: med mjuka kontroller ser du alla felaktiga texter på en gång, inte bara
den första.

Gör en kontroll mjuk under dess **Detaljer**. Bara en kontroll kan vara mjuk:
när en Åtgärd misslyckas är sidan inte där nästa steg väntar sig den. En
kontroll som inte kunde köras alls, till exempel för att den aldrig kompilerades,
stoppar körningen även om den är mjuk.

## Spela in ett flöde {#record-a-flow}

Inspelning gör om det du gör i en webbläsare till ett kort.

1. Tryck **Spela in ett flöde** på sidan Kort.
2. Ge kortet ett namn och startadressen. Välj en sparad profil om webbplatsen
   kräver att du är inloggad.
3. Ett webbläsarfönster öppnas, med inspelningsfönstret bredvid. Gör flödet.
4. För att kontrollera något, använd det lilla verktygsfältet högst upp på
   sidan: det kan kontrollera att ett element är synligt, vilken text det visar
   eller vilket värde det har. Välj verktyget och klicka sedan på elementet.
5. Stäng webbläsarfönstret. Det nya kortet öppnas här med ett steg per åtgärd.

Det du bör veta:

- **Ingen AI används.** Varje inspelat steg har sin egen lokator, så kortet körs
  direkt med **Kör**.
- **Skriven text sparas som du skrev den.** Ett lösenord som skrivs i ett fält
  som heter "password" sparas inte: steget får `{{password}}`, och kortet en
  hemlighet med det namnet. Ställ in dess variabel innan du kör kortet: se
  **Hemligheter** nedan.
- **En flik.** Det du gör i en andra flik eller ett andra fönster utelämnas, och
  kortets beskrivning säger det.
- **Läs igenom stegen en gång.** En inspelad lokator är det som inspelaren såg.
  Om ett steg nämner något som ändras, som en rad med dagens datum, redigera det
  steget eller låt Claude kompilera det i stället.

Från kommandoraden: `uv run sentinel record "My flow" --url example.com`.

**I en app.** Ett flöde i en Android- eller iOS-app spelas in i Inspector. Öppna
appen på enheten, öppna Inspector för den och tryck **Spela in ett flöde**:
appen öppnas på nytt från början, och varje tryck på bilden, skriven text, svep
och tangent blir ett steg, som visas bredvid bilden. Välj ett element och tryck
**Lägg till i inspelningen** för en kontroll. **Stoppa och spara** gör dem till
ett nytt kort. Bara det du gör från sidan noteras, inte det du gör på själva
enheten.

## Datarader {#data-rows}

Skriv ett namn inom dubbla klammerparenteser i ett steg, som
`search for {{product}}`, så visas en tabell på kortet. Kortet körs då en gång
per rad, med radens värde i stället för namnet.

- En rad som misslyckas stoppar inte raderna efter den.
- **Kör raderna som misslyckades förra gången** kör bara de raderna igen.
- Ett steg vars värde är tomt i en rad hoppas över i den raden.
- En kontroll markerad med `skip_rest: true` hoppar över resten av en rad när
  den uppfylls. Använd den för "det här är redan gjort", så att raden hoppas över
  i stället för att misslyckas.

## Hemligheter {#secrets}

Det som ändras från en miljö till en annan skrivs inte i ett kort: appens
adress, ett konto, ett lösenord. Kortet nämner det bara, och värdet läses när
kortet körs.

1. Öppna **Kortinställningar** och leta upp **Hemligheter och variabler**.
2. Ge den ett namn, som `password`, och ange vilken variabel som håller den,
   som `SHOP_PASSWORD`. Lämna variabeln tom så tar den namnet från kortet.
3. Slå på **Hemlig** för ett lösenord eller en nyckel: körningar visar då
   punkter i stället. Den är avslagen från början, och slås på av sig själv för
   ett namn som `password`.
4. Använd namnet i ett steg: `type {{password}} into Password`.

### Ett kort, många miljöer

Samma kort körs mot vilken miljö som helst. Toppfältet visar miljön som används;
välj en annan där så läser nästa körning dess värden. På kommandoraden är det
`uv run sentinel run --env UAT`.

Ett värde letas efter på dessa ställen, och det första som har det vinner:

| Ordning | Var | Bra för |
|---|---|---|
| 1 | Skalet: `UAT__SHOP_URL`, sedan `SHOP_URL` | CI, och en körning med ett annat värde |
| 2 | Filen `.env` med miljöns prefix: `UAT__SHOP_URL=...` | Värden per miljö, sparade i en fil |
| 3 | **Testdata**, fliken **Variabler**, miljön som används: ditt eget värde, sedan det permanenta | Värden sparade i den här webbappen |
| 4 | Filen `.env` utan prefix: `SHOP_URL=...` | Det som är likadant i alla miljöer |

Prefixet är miljöns namn med versaler, med `_` för allt som inte är en bokstav
eller en siffra, och två `_` efter: `UAT__`, `PRE_PROD__`. Listan **Hemligheter
och variabler** säger för varje namn var dess värde hittades. Varje körning
noterar sin miljö, och körningssidan visar den.

Vad som händer med värdet:

- Det sätts in i steget bara i det ögonblick steget körs. Det sparas inte i
  kortet och skickas inte till Claude.
- Resultaten, terminalen och körningshistoriken visar `••••••` i stället.
- Ett kort vars hemlighet saknar värde startar inte. Körningen säger vilken
  variabel som saknas. Listan **Hemligheter** visar **Satt** eller **Inte satt**
  för var och en, och var värdet hittades.
- Skärmbilder och videor visar det sidan visar. Ett lösenordsfält visar punkter,
  men en hemlighet som skrivs i ett vanligt fält kan läsas i dem.

Om ett kort tidigare hade ett lösenord i sina datarader, lägg till hemligheten
och tryck **Ta bort datakolumnen**. `sentinel check` varnar för ett kort som
fortfarande har båda.

### Variabler per miljö

**Testdata › Variabler** håller de värden dina kort behöver, en uppsättning per
miljö.

- **Miljöer.** Välj en från listan eller skriv ett eget namn. Varje namn i listan
  är en egen miljö: Staging är inte Pre-prod, och UAT är inte Validation. Listan
  är en inställning: **Inställningar › Miljöer** håller den, ett namn per rad,
  och den börjar med en standardlista på 21. Byt ut den mot projektets egna
  miljöer.
- **Standardmiljön** är den som körningar läser. **Använd som standard** ändrar
  den. En körning kan läsa en annan: `uv run sentinel run --env UAT`, eller sätt
  `SENTINEL_ENV=UAT`.
- **Variabler.** Var och en har ett namn, ett värde och en **Hemlig**-brytare.
  En hemlighet sparas krypterad, visas aldrig igen och döljs i körningar. Slå av
  den för ett värde som får synas, som en adress: körningar visar det då.
- **Personlig eller permanent.** En variabel sparas bara på den här datorn,
  tills du slår på **Permanent**. En permanent variabel sparas i
  `cards/variables.yaml`, som du committar, så alla som har projektet har den.
  Använd den för det som hela teamet behöver och får se, som adressen till varje
  miljö. En hemlighet kan aldrig vara permanent. Ditt eget värde med samma namn
  används på din dator i stället för det permanenta.
- **Import och export.** **Importera CSV** tar en fil med kolumnerna
  `environment`, `name`, `value`, `secret` och `permanent`; **Exempelfil**
  laddar ner en att börja med. **Exportera CSV** skriver alla miljöer till en
  sådan fil. Hemliga värden utelämnas om du inte väljer **Med hemliga värden**;
  den filen innehåller dem i klartext, så lämna över den på ett säkert sätt och
  radera den.
- **Var de personliga variablerna sparas.** I `.sentinel/variables.json`, bara
  på den här datorn.
  Nyckeln som öppnar hemligheterna ligger i `~/.sentinel/keys/`, utanför
  projektet, så en kopia av projektmappen tar inte med den. Utan nyckeln kan en
  hemlighet inte läsas och måste sparas igen. `SENTINEL_KEY` kan hålla nyckeln
  i stället för filen.

## Tillgänglighet {#accessibility}

Sentinel kontrollerar tillgänglighet med axe-core, en regelmotor som körs inne
på sidan. Den behöver ingen AI.

### De tre nivåerna

Reglerna kommer från WCAG, standarden för tillgängliga webbsidor. WCAG har tre
nivåer. Varje nivå inkluderar nivåerna under.

| Nivå | Vad det betyder | Exempel på vad som krävs |
|---|---|---|
| A | Miniminivån. Utan den kan vissa inte använda sidan alls | Bilder har ett textalternativ; allt fungerar med tangentbordet; formulärfält har en etikett |
| AA | Det som de flesta lagar och avtal kräver. Det vanliga målet | Texten har tillräcklig kontrast (4,5 till 1); fokus syns; sidan fungerar med 200 % zoom |
| AAA | Den striktaste nivån. Krävs sällan för en hel webbplats | Mer kontrast (7 till 1); syftet med en länk framgår av dess egen text |

WCAG har också versioner: 2.0, 2.1 och 2.2. En nyare version behåller de äldre
reglerna och lägger till några. Så "WCAG 2.1 AA" betyder alla A- och AA-regler
från 2.0 och 2.1.

Om du inte vet vad du ska välja, använd **WCAG 2.1 AA** eller **WCAG 2.2 AA**.

### Två sätt att kontrollera

**1. Ett Tillgänglighet-steg.** Lägg till det där sidan ska skannas, till
exempel direkt efter att betalningsformuläret öppnas. Välj standard och nivå
under stegets **Detaljer**, eller säg det i stegets text:
`page meets WCAG 2.2 AAA`. Du kan också begränsa skanningen till en del av
sidan med ett `scope`-alternativ.

**2. Medan kortet körs.** Öppna **Kortinställningar** och slå på **Kontrollera
tillgänglighet medan kortet körs**. Varje körning skannar då också sidorna som
kortet besöker, utan extra steg. Du väljer:

- **Standard och nivå**: A, AA eller AAA från WCAG 2.0, 2.1 eller 2.2.
- **Kortet misslyckas vid**: alla problem, eller bara problem av en viss
  allvarlighet, eller aldrig (problem rapporteras då bara).
- **Skanna**: varje ny sida eller skärm, eller efter varje steg som agerar. En
  sida räknas som ny när dess adress, rubrik eller överskrifter har ändrats, så
  skärmar i en app som behåller en adress hittas också. Det andra valet hittar
  också problem i dialoger och menyer, och tar längre tid.

Ett problem som hittas så får kortet att misslyckas, men dess steg fortsätter
till slutet. Varje problem rapporteras en gång per körning, även om sidan
besöks igen för varje datarad. I rapporten är dessa skanningar markerade med ett
plustecken.

För att skanna med vilket kort som helst utan att ändra det, från
kommandoraden: `uv run sentinel run my-card --accessibility wcag22aa`.

### Skanna en sida

För att kontrollera en sida utan att skriva ett kort öppnar du
**Tillgänglighet** under **Kontroller** i menyn. Skriv sidans adress, välj en
**Webbläsarsession** och en **Standard och nivå**, och tryck på
**Kontrollera sidan**. En sparad profil når en sida bakom en inloggning.
Problemen listas som i rapporten från en körning, och **Behåll som kort**
sparar kontrollen som ett kort, för att köra den igen eller i CI.

### Allvarlighet

Varje problem har en allvarlighet: mindre, måttlig, allvarlig eller kritisk.
Nivån säger vilka regler som kontrolleras; allvarligheten säger hur illa det är
att bryta mot en regel. "Misslyckas vid: allvarlig eller värre" rapporterar
fortfarande de mindre problemen, men misslyckas inte på dem.

### Vad en skanning inte kan säga dig

- **En godkänd skanning är inget certifikat.** Ett verktyg kan hitta en
  saknad etikett eller låg kontrast. Det kan inte bedöma om texten till en bild
  är en bra beskrivning, om ordningen är begriplig eller om en video har
  undertexter. Det kräver en människa.
- **De flesta regler är på nivå A.** Skannern som följer med Sentinel har
  ungefär 60 regler för nivå A, 7 för AA och 3 för AAA. Så en AAA-skanning
  kontrollerar bara en liten del av vad AAA kräver.
- **Bara det som syns på skärmen skannas.** En stängd dialog eller en meny som
  inte är öppen kontrolleras inte. Öppna den först med ett steg.

## Lokalisering {#localization}

Ett kort kan köras en gång per språk, med varje sida kontrollerad på vart och
ett. Precis som tillgänglighetsskanningar behöver det inga egna steg och ingen
AI.

### Så ställer du in det

Öppna **Kortinställningar** och slå på **Kontrollera lokalisering**. Ange
sedan:

- **Språk.** Lägg till vart och ett från listan. Ett språk har två delar:

  | Del | Exempel | Vad den är till för |
  |---|---|---|
  | Kod | `de-DE` | Så känner webbläsare till språket. Det blir webbläsarens eget språk i den körningen och säger hur datum och tal ska se ut |
  | Värde i appen | `de_DE` | Det som appen som testas själv skriver för det språket. Det är detta som sätts i appens språkinställning |

  **Värdeformat** skriver varje språks värde på ett sätt: `de_DE`, `de` eller
  `de-DE`. Ett enstaka värde som avviker, som `no_NO`, kan rättas i sin ruta. Ett
  språk som inte finns i listan kan läggas till genom att skriva dess kod.

  Det **första språket är referensen**: de andra jämförs med det, så sätt
  språket som appen skrevs på först. Pilen flyttar ett språk uppåt.

  Ett steg kan använda koden som `{{language}}` och värdet som
  `{{language_key}}`, till exempel för att välja språket i en meny.

- **Var appen förvarar sitt språk**, och under vilket namn:

  | Var | Exempelnamn | Anmärkning |
  |---|---|---|
  | Webbläsarlagring | `i18nextLng` | Kryssa i "sparat inom citattecken" om värdet visas med citattecken i webbläsarens utvecklarverktyg |
  | En kaka | `django_language` | Skickas med den allra första begäran, så en webbplats som väljer sitt språk på servern ser den |
  | En parameter i adressen | `lang` | Läggs till adressen i varje Navigera-steg |
  | Inget annat | | Appen följer webbläsarens språk |

  För att ta reda på vad en app använder, byt dess språk för hand och titta i
  webbläsarens utvecklarverktyg, under Application: Local storage och Cookies.

- **Texter som inte behöver översättas**, en per rad: varumärken och
  produktnamn.

Varje språk körs i en ny webbläsare, så inget från det föregående språket finns
kvar, som en inloggning.

### Kontrollera en sida

För att kontrollera en sida utan att skriva ett kort öppnar du
**Lokalisering** under **Kontroller** i menyn. Skriv sidans adress, välj
**Huvudspråk**, språket sidan skrevs på, och ett eller flera **Målspråk**, och
ange **Var appen förvarar sitt språk** som ovan. **Kontrollera sidan** öppnar
sidan på varje språk, varje gång i en ny webbläsare, och listar problemen
språk för språk. **Behåll som kort** sparar kontrollen som ett kort.

### De tre nivåerna

| Nivå | Vad som rapporteras |
|---|---|
| Oöversatt | En text som lyder likadant som på det första språket. En översättningsnyckel som visas i stället för en text, som `order.state.label` |
| Innehåll | En platshållare som inte fylldes i, som `{{name}}`. Trasiga tecken. HTML som visas som text. En knapp, en etikett eller en rubrik som är avklippt. En sida som anger ett annat språk än sitt eget |
| Format | Ett datum, en tid eller ett tal som inte skrivs på språkets sätt: `03/07/2026` eller `1,234.50` på en tysk sida, `2:05 PM` där 24-timmarsklockan används |

Du väljer vilka nivåer som kontrolleras, och om ett problem får kortet att
misslyckas eller bara rapporteras. Varje problem rapporteras en gång per språk. I
rapporten är dessa kontroller markerade med ett plustecken, under en rubrik för
varje språk.

Hur ett språk skriver datum och tal kommer från webbläsarens egna språkdata,
inte från en lista i Sentinel.

### Steg som jämför text

En kontroll som "sidan säger Sign in to your account" har sin förväntade text
skriven på det första språket. På de andra språken skulle den misslyckas, eftersom
sidan då säger något annat. Så på ett annat språk:

- **En textkontroll kräver bara att det finns en text.** Det gäller kontroller
  av texten i ett element, av varje text i en lista och av sidans rubrik.
  Steget godkänns och säger vad det läste: `In de-DE this reads "Melden Sie
  sich bei Ihrem Konto an"`. Om den texten översattes är det
  lokaliseringskontrollen som rapporterar.
- **Allt annat jämförs som vanligt:** fältvärden, antal, attribut, adresser, om
  något är synligt eller aktiverat, koder och tal, och all förväntad text som
  kommer från en datarad.
- **För att också jämföra texten**, ge steget texten för ett språk i
  `expected_in` i dess alternativ. `de` gäller all tyska, `de-CH` bara tyska i
  Schweiz:

  ```yaml
  check: text
  expected: Sign in to your account
  expected_in:
    de: Melden Sie sich bei Ihrem Konto an
    es: Inicia sesión en tu cuenta
  ```

Gör dessa textkontroller **mjuka**, så att en felaktig text på ett språk inte
hoppar över kontrollerna efter den.

Ett steg som **hittar** sitt element via texten, som "knappen som heter Login",
kan inte hitta det på ett annat språk. Ge sådana steg en lokator som inte beror
på språket, som ett test-id.

### Vad en kontroll inte kan säga dig

- **Om en översättning är bra.** Den hittar oöversatt text och trasig text. Den
  kan inte skilja en felaktig eller klumpig översättning från en korrekt: det
  kräver en människa som läser språket.
- **Ord som får vara likadana.** "Email" eller "Status" kan vara likadana på två
  språk och rapporteras då som oöversatta. Lägg till sådana ord bland texterna
  som inte behöver översättas.
- **Data.** Texten i tabellceller räknas som data, som ett namn, och rapporteras
  inte som oöversatt. Datum och tal i dem kontrolleras ändå.
- **Tal som kan läsas på två sätt.** `1.234` är tusen på tyska och ett
  decimaltal på engelska, så det lämnas som det är.
- **Bara det som syns på skärmen.** En stängd dialog eller meny kontrolleras
  inte.

Prova det på kortet **Example: Localization demo**: dess tyska sida har ett fel
av varje typ.

## Köra ett kort {#running-a-card}

- **Kör** spelar upp de kompilerade stegen. Den använder aldrig Claude.
- **Compile & run** låter Claude kompilera nya eller redigerade steg och kör
  sedan kortet.
- **Pausa** väntar före nästa steg och håller webbläsaren öppen. **Stoppa**
  avslutar körningen efter det aktuella steget och behåller dess rapport.
- Menyn vid knapparna kan låta Claude laga trasiga lokatorer, börja på en vald
  rad eller köra raderna som misslyckades igen.

När en sida har ändrats och ett stegs element hittas med en reservlokator
godkänns körningen ändå, och de rättade lokatorerna väntar på ditt godkännande
på sidan Lokatorer.

## Resultat {#results}

- **Körningar** visar alla körningar. Öppna en för att se varje steg, dess
  meddelande, en skärmbild av ett fel och, om det är påslaget, en video av
  webbläsaren eller enhetens skärm.
- **Loggar.** En körning kan behålla webbläsarens nätverkslogg (en HAR-fil), det
  som sidorna skrev i konsolen, en Android-enhets nätverkslogg och appens logg.
  Slå på dem under **Inställningar › Bevis**, eller välj för en körning med
  **Spara** vid ett korts körknappar. De länkas från körningssidan, med kortets
  hemligheter skrivna som punkter.
- **Dashboard** visar andelen godkända, långsamma eller instabila kort, stegen
  som misslyckas oftast och tillgänglighetsreglerna som bryts oftast.
- Filer som sparats av Extrahera-steg länkas från steget som sparade dem.

## Skärmklipp {#screen-captures}

**Skärmklipp**, under **Resultat** i menyn, tar skärmbilder och
skärminspelningar och sparar dem i ett bibliotek.

- **Skärm** fångar hela skärmen, ett fönster eller en flik: webbläsaren frågar
  vilken. Det fungerar när Sentinel är öppet på `http://127.0.0.1` eller
  `http://localhost`. **Spela in ljudet också** tar med ljudet från fliken
  eller datorn.
- **Webbsida** öppnar en adress i ett eget webbläsarfönster, i den webbläsare
  som ett kort körs i. Använd sidan där och ta sedan en skärmbild eller spela
  in den.
- **Android** och **iOS-simulator** fångar en enhet som körs: starta den först
  på sidan Enheter. En riktig iPhone fångas från Inspector.
- Ett klipp heter `image` eller `video`, tiden på sekunden och sedan enheten
  och dess system, webbläsaren och dess version, eller datorns system för
  skärmen: `image-2026-12-06_15-30-45-Pixel-9-Android-16.png`.
- **Bibliotek** visar varje klipp, det senaste först, att öppna, ladda ned
  eller ta bort.
- **Redigera**, vid en bild i biblioteket, ritar pilar, ramar, cirklar,
  pennstreck, överstrykningar, anteckningar, numrerade steg och ikoner på den,
  och svarta rutor över privata uppgifter. **Spara** sparar en ny bild med
  `-edited` i namnet; originalet förblir som det var, och formerna kan flyttas
  igen senare.
- **Klipp**, vid en video i biblioteket, kortar början och slutet och tar bort
  delar ur den, med eller utan ljud. **Spara** sparar en ny video med
  `-edited` i namnet; originalet förblir som det var.
- Ett kortkommando tar en skärmbild från vilken sida som helst i Sentinel: ange
  det under **Inställningar › Skärmklipp**, tryck på det och dra sedan över
  området du vill behålla, eller tryck på `Enter` för att behålla hela bilden.
- **Inställningar › Skärmklipp** väljer mappen, `.sentinel/captures` från
  början, och formaten: PNG, JPEG eller WebP för bilder, och MP4, WebM eller
  GIF för videor.

## Webbläsare, enheter och sessioner {#browsers-devices-and-sessions}

**Webbläsare.** Chrome, Edge, Firefox, Chromium och Safaris motor (WebKit).
Projektets webbläsare väljs på sidan Inställningar; ett kort kan ha sin egen i
Kortinställningar. Chrome och Edge är de som är installerade på din dator, i den
installerade versionen. Deras Beta-, Dev- och Canary-versioner kan också väljas
när de är installerade. Sidan System visar varje version, under **Web** i dess
Hälsokontroll för plattformarna.

**Enhet.** Tre skrivbordsstorlekar, 41 telefoner och 6 surfplattor. En telefon
eller surfplatta får också sin user agent, pixeltäthet och pekinmatning. Återigen
per projekt i Inställningar eller per kort.

**Anslutning.** Stark, medel, svag eller offline, för projektet, för ett kort,
eller ändrad av ett steg mitt i ett kort. Att sakta ner anslutningen fungerar
bara i Chrome, Edge och Chromium; offline fungerar i alla.

**User agent.** Det som webbläsaren säger till en webbplats att den är kan
ersättas, för projektet eller för ett kort.

**Session.** Ett kort körs i en **ren session** (inget kommer ihåg) eller i en
**sparad profil**. En profil behåller kakor och inloggningar mellan körningar:
skapa den på sidan Profiler, logga in för hand en gång, stäng fönstret och välj
sedan profilen i kortets inställningar.

Varje kort avgör också om dess fönster syns och om en video sparas. Ett kort som
kontrolleras på flera språk sparar en video per språk. Ett Android- eller
iOS-kort sparar en video av enhetens skärm: från en körning på över tre minuter
på Android, i delar.

## Förbereda en Mac för Android och iOS {#setting-up-a-mac-for-android-and-ios}

Webb- och API-kort behöver inget mer än Sentinel och en webbläsare. Android- och
iOS-kort styr en enhet via Appium, som behöver verktygen nedan. Installera dem en
gång. Kommandona använder Homebrew (brew.sh): installera det först om `brew`
saknas.

Efter varje steg säger **Hälsokontroll för plattformarna** på sidan System,
eller `uv run sentinel health`, vad som är på plats och vad som fortfarande
saknas.

### För båda: Node.js och Appium

```bash
brew install node          # brings npm, which installs Appium
npm install -g appium
```

En körning startar Appium själv, och stoppar det igen, så det finns inget som
måste hållas igång.

### Android

1. **Android Studio**, som har med sig Android SDK, `adb` och emulatorn:

   ```bash
   brew install --cask android-studio
   ```

   Öppna det en gång och låt installationsguiden bli klar: den lägger SDK:n i
   `~/Library/Android/sdk`.
2. **SDK-verktygen.** I Android Studio: Settings, Languages & Frameworks,
   Android SDK, SDK Tools. Kryssa i **Android SDK Build-Tools**, **Android SDK
   Platform-Tools** och **Android Emulator**, och verkställ.
3. **Säg var SDK:n finns.** Appium letar efter den i `ANDROID_HOME`. Lägg till
   dessa rader i `~/.zshrc`:

   ```bash
   export ANDROID_HOME="$HOME/Library/Android/sdk"
   export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
   ```

   Den andra raden är för dig: med den fungerar `adb devices` i en terminal.
4. **Java.** Appium behöver en Java i `JAVA_HOME`. Android Studio har med sig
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
   systemavbildning utan Play Store ("Google APIs") låter Sentinel läsa data och
   nätverk för vilken app som helst. Eller en telefon: slå på USB-felsökning
   under Utvecklaralternativ och anslut den.

### iOS

iOS-appar testas bara på en Mac: Xcode körs ingen annanstans.

1. **Xcode**, från App Store. Öppna det en gång och låt det sedan bli klart från
   en terminal:

   ```bash
   sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
   sudo xcodebuild -license accept
   sudo xcodebuild -runFirstLaunch
   ```
2. **En iOS-simulatorkörtid:** Xcode, Settings, Components, eller

   ```bash
   xcodebuild -downloadPlatform iOS
   ```
3. **Appiums iOS-drivrutin:**

   ```bash
   appium driver install xcuitest
   ```
4. **En enhet.** Körtiden har med sig simulatorer: starta en på sidan Enheter.
   Den första körningen på en simulator tar några minuter, medan Appium bygger
   hjälpappen som styr den. En riktig iPhone behöver också ditt
   Apple-utvecklarteam: se **Enheter** ovan.

### För loggarna

| För | Installera |
|---|---|
| En enhets nätverkslogg | `brew install mitmproxy`, eller `uv add "shirdal-sentinel[network]"` bredvid Sentinel |
| En riktig iPhones logg | `brew install libimobiledevice` |

Loggen för en Android-enhet och en simulator, en video av enhetens skärm, och
en webbläsares nätverkslogg och konsol behöver inget mer.

### Kontrollera det

Starta Sentinel från en ny terminal, så att den ser raderna som lades till i
`~/.zshrc`, och titta på hälsokontrollen:

```bash
uv run sentinel health            # everything
uv run sentinel health android    # one platform; ends with 1 while something is missing
```

Varje plattform ska säga **Klar**. Starta sedan en enhet på sidan Enheter och kör
**Example: Record shop app (Android)** eller **(iOS)**: den installerar demoappen
som följer med Sentinel och körs mot den.

## Verktyg {#tools}

- **Meny**, vid kanten av varje sida, samlar sidorna i grupper: **Bygg** för
  korten och det de använder, **Kör** för enheterna och **Testfördelning**,
  **Kontroller** för en sidas tillgänglighet och lokalisering och **Resultat**
  för körningarna, dashboarden och skärmklippen. **Guide**, **Inställningar**
  och **System** står längst ned. I ett smalt fönster fälls den undan, och
  menyknappen i det översta fältet öppnar den.
- **Testdata** har två flikar. **Variabler** håller värden per miljö, med
  hemligheterna krypterade: se **Hemligheter**. **Påhittad person** hittar på en
  person för att fylla i formulär: namn, telefon, adress, postnummer, e-post,
  födelsedatum och mer, som det valda landet skriver dem, var och en med en
  Kopiera-knapp.
- **Sök**, i toppfältet, söker i korten, den här guiden, appens sidor och
  profilerna.
- **Inställningar › Utseende** väljer språket för webbappen och för den här
  guiden, bland tretton. Det väljer också ett tema: **Shirdal**, guld på svart
  som logotypen, eller Indigo, Ocean, Plum eller Slate. Vart och ett har en ljus
  och en mörk sida, som växlas med brytaren i toppfältet. Valet sparas för din
  webbläsare. **Färger för färgblinda**, på samma ställe, visar godkänt i blått
  och misslyckat i orange där de vanligtvis är grönt och rött.
- **Tangentbord.** Varje sida fungerar utan mus: Tab går vidare, och dess första
  tryck visar **Hoppa till innehållet**. Ett kort och en körning öppnas från sitt
  namn. I Inspector visar **Alla element** det som finns i bilden, så att det kan
  väljas med Tab och Enter.
- **System** visar versionen av Sentinel och av allt den körs på, och kan leta
  efter nyare versioner. Dess **Hälsokontroll för plattformarna** säger, för
  webb, Android och iOS, om allt som plattformen behöver är installerat: varje
  del med sin version och, när den saknas, hur det åtgärdas, med kommandot att
  kopiera. En plattform som du aldrig har ställt in visas som **Inte
  konfigurerad**, vilket inte är ett fel. Kontrollen bara tittar: den installerar
  ingenting. Den tittar från där Sentinel startades, så den ser det som en
  körning ser.
- Sidorna Kort, Körningar, Lokatorer, Dashboard och Profiler har var och en en
  sökruta och filter ovanför sin lista.

## Kommandorad {#command-line}

| Kommando | Vad det gör |
|---|---|
| `uv run sentinel init` | Förbereder en mapp: exempelkort, och det som git ska ignorera |
| `uv run sentinel ui` | Startar den här webbappen |
| `uv run sentinel run` | Kör alla kort, eller de som du anger |
| `uv run sentinel run my-card --accessibility wcag21aa` | Kör med tillgänglighetsskanningar |
| `uv run sentinel run --env UAT` | Kör med variablerna för UAT-miljön |
| `uv run sentinel run my-card --keep video,network,console` | Kör och behåller en video, nätverksloggen och konsolen |
| `uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread` | Kör korten på två enheter samtidigt, varje kort en gång |
| `uv run sentinel load my-card` | Kör ett API-kort som belastningstest, med många virtuella användare samtidigt |
| `uv run sentinel ci` | Skriver GitHub Actions-arbetsflöden som kör korten i CI |
| `uv run sentinel record "Name" --url example.com` | Spelar in ett flöde som ett nytt kort |
| `uv run sentinel check` | Kontrollerar kortfilerna utan att köra dem |
| `uv run sentinel health` | Säger vad varje plattform behöver på den här datorn, och vad som saknas |
| `uv run sentinel --version` | Säger vilken version av Sentinel detta är |
| `uv run pytest cards/` | Samma körningar med pytest, för CI |
