## Begin hier {#start-here}

Een **kaart** is één testgeval: een lijst stappen die een browser op volgorde
uitvoert. Een kaart slaagt als elke stap deed wat hij moest doen.

Er zijn drie manieren om een kaart te maken. Alle drie leveren hetzelfde op, een
lijst stappen die je kunt lezen, bewerken en draaien.

| Manier | Wat je doet | Goed voor |
|---|---|---|
| Stappen schrijven | Je voegt stappen één voor één toe en zegt in gewone woorden wat elke stap doet | Volledige controle |
| Beschrijven | Je schrijft de hele test als een korte tekst; Claude bedenkt de stappen | Een snelle eerste versie |
| Opnemen | Je doorloopt de flow zelf in een browser of op een apparaat; elke klik of tik wordt een stap | Lange flows, zonder AI |

Maak een kaart met **Nieuwe kaart** of **Een flow opnemen** op de pagina Kaarten.

Claude wordt alleen gebruikt als een stap nieuw is of bewerkt is. Het kijkt één
keer naar de pagina, vindt het element dat de stap bedoelt en slaat dat op in de
kaart. Daarna speelt de kaart af zonder Claude, dus runs zijn snel en kosten
niets.

### Platforms

De pagina Kaarten heeft een deel per platform: **Web**, **API**, **Android** en
**iOS**. Webkaarten testen pagina's in een browser. API-kaarten roepen de server
achter de app aan: zie **API-kaarten** hieronder. Android-kaarten testen een app
op een telefoon of een emulator, en iOS-kaarten op een iPhone-simulator: zie
**Android-kaarten** en **iOS-kaarten** hieronder. **Nieuwe kaart** vraagt voor
welk platform de nieuwe kaart is.

## Stappen {#steps}

Elke stap heeft een type. Het type bepaalt wat de stap kan doen en of hij Claude
nodig heeft.

| Type | Wat het doet | Voorbeeld | Gebruikt Claude |
|---|---|---|---|
| Navigeren | Opent een adres | `open example.com/login` | Nooit |
| Actie | Klikt, typt, kiest, vinkt aan, drukt op een toets, wacht | `click Sign in` | Eén keer |
| Controle | Controleert iets op de pagina | `the title contains Welcome` | Eén keer |
| Toegankelijkheid | Scant de pagina op toegankelijkheidsproblemen | `page meets WCAG 2.2 AA` | Nooit |
| Uitlezen | Slaat een tabel, lijst of formulier op in een bestand | `save every order to orders.csv` | Eén keer |
| Verzoek | Roept de API van een server aan | `GET /api/orders` | Nooit |

Eén stap is één instructie. "Inloggen als admin" zijn drie stappen: de naam
typen, het wachtwoord typen, op de knop klikken.

Een stap waarbij **Moet gecompileerd worden** staat, is nieuw of bewerkt: druk op
**Compile & run** en Claude compileert hem. Een stap waarbij **Gecompileerd**
staat, speelt af zoals hij is.

Onder **Details** kun je een stap zelf zijn locator geven, als opties. Zo'n stap
gebruikt nooit Claude. Opgenomen kaarten worden zo geschreven.

### Opgeslagen elementen

Een locator die veel stappen delen, wordt één keer bewaard, onder een naam.
**Locators › Opgeslagen elementen** is de bibliotheek: een element heeft een
locator voor **Web**, **Android** en **iOS**, of een gemeenschappelijke (**Gemeenschappelijk**) voor
elk platform dat er zelf geen heeft. Voeg er daar een toe, of met **Opslaan als
element** bij een element dat je in de Inspector hebt gekozen. Een stap gebruikt
het in zijn opties als `element: its_name`, en gebruikt nooit Claude. Dezelfde
stappen draaien dan op elk platform, en als het element in de bibliotheek
verandert, volgt elke stap die het noemt.

**Locators › Snelheid** laat zien hoe lang elke stap er in eerdere runs over
deed om zijn element te vinden: de gebruikelijke tijd, de traagste, en de
locator die het vond, de traagste stap eerst. De tijd omvat het wachten op een
pagina die nog laadt.

### Inspector

Om een locator te vinden zonder hem te schrijven, druk je op **Inspector** op de
pagina Kaarten. Kies **Een browser**, typ een adres en druk op **Openen**: de
pagina verschijnt als afbeelding. Druk erop op een element om te zien wat het
is, en welke locators het en niets anders vinden. Een druk op een deel van een
knop, link of veld kiest dat besturingselement, het element met de test-id.
**Aan een kaart toevoegen** maakt er een stap van (een klik, getypte tekst of een
controle) in een kaart naar keuze of in een nieuwe die eerst de pagina opent.
**Op de pagina klikken**, de pijlen en typen bewegen vanaf de afbeelding door de
site; **Browsersessie** opent de pagina met een opgeslagen profiel, ingelogd.
**Timen** probeert elke locator van het gekozen element en laat zien hoe lang
het vinden duurde.
Dezelfde pagina kijkt naar het scherm van een Android-apparaat of een
iOS-simulator.
**Schermafbeelding maken** en **Opname starten** bewaren de pagina of het
scherm in de bibliotheek Schermopnamen; een echte iPhone wordt alleen zo
vastgelegd.

### Acties op de browser zelf

Sommige acties gaan niet over een element: de pagina vernieuwen, een harde
vernieuwing (zonder de cache van de browser), cookies wissen, de
internetverbinding wijzigen, naar het begin of het eind van de pagina scrollen.
Voeg een actiestap toe, open zijn **Details** en kies er een onder **Kant-en-klare
actie**. Deze gebruiken nooit Claude.

### API-kaarten

Een API-kaart roept de server achter de app aan en controleert wat die
antwoordt. Er gaat geen browser open en Claude wordt nooit gebruikt. Kies **API**
op de pagina Kaarten en druk op **Nieuwe kaart**; geef hem het adres van de API,
zodat een stap een pad kan noemen.

- **Een verzoekstap** stuurt één verzoek. Schrijf de methode en het adres als de
  tekst van de stap, zoals `POST /api/login`. Onder **Details** staan de
  headers, de body, de status die het antwoord moet hebben (leeg: elke status
  onder 400 slaagt), en wat er van het antwoord bewaard wordt.
- **Queryparameters** komen onder *Querywaarden*, één per regel, zoals
  `genre = Jazz`. Ze worden na het vraagteken aan het adres toegevoegd.
- **Een controlestap** controleert het antwoord op het verzoek ervoor: de
  status, een header, de body of één veld daarvan, de vorm, de tijd die het kostte
  of de grootte. Een veld wordt genoemd naar zijn plek, zoals `user.name`,
  `items[0].id`, `items.length` (hoeveel items) of `title.length` (hoeveel
  tekens).
- **Het schema van een antwoord.** Kies *Schema (JSON Schema)* en plak een JSON
  Schema: het zegt welke velden er moeten zijn en van welke soort. Een run noemt
  elke plek waar het antwoord ervan afwijkt.
- **Een dataset.** Een API-kaart heeft gegevensrijen zoals elke andere kaart.
  Gebruik `{{column}}` in een adres, een querywaarde, een body of een verwachte
  waarde, en de kaart draait één keer per rij.
- **Een waarde bewaren.** Schrijf onder *Bewaren uit het antwoord* een naam en
  de plek van de waarde, zoals `token = body.token`. Elke latere stap gebruikt
  die als `{{token}}`. Een plek is `status`, `time`, `url`, `header.<name>`,
  `cookie.<name>`, `body` of `body.<field>`.

De pagina van de run toont elk verzoek met zijn antwoord. De geheimen van de
kaart, een bewaarde waarde met de naam van een geheim (zoals `token`) en headers
zoals `Authorization` worden als puntjes getoond.

**De API en de browser in één kaart.** Voeg een verzoekstap toe aan een
webkaart: die draait op de API. Om wat hij bewaarde in de pagina's te gebruiken,
voeg je een actiestap toe en kies je een van deze onder **Kant-en-klare actie**;
zet dan je eigen naam en waarde in zijn opties:

| Actie | Opties |
|---|---|
| De site een cookie geven | `verb: set_cookie`, `value: session={{token}}` |
| Een item in de opslag van de site zetten | `verb: set_storage` (of `set_session_storage`), `value: token={{token}}` |
| Bij elk verzoek van de browser een header meesturen | `verb: set_header`, `value: Authorization=Bearer {{token}}` |

Een controlestap in een webkaart heeft een schakelaar, **Het antwoord op het
verzoek ervoor controleren, niet de pagina**. In een API-kaart zegt een stap in
de browser dat onder **Draait op**. De instellingen van een API-kaart bevatten
niets over een browser, tot een van zijn stappen in een browser draait.

Zes voorbeeldkaarten laten dit allemaal zien. Hun namen beginnen met **Example:
Record shop API**: het inloggen en een bestelling, het schema van het antwoord,
de tijd en grootte van het antwoord, queryparameters, een dataset, en de API
samen met het web.

### Loadtests

Een API-kaart kan door veel virtuele gebruikers tegelijk worden gedraaid, om te
zien hoe snel de server onder belasting antwoordt en waar het misgaat. Druk op
**Instellen** onder **Loadtest**, onderaan de pagina van de kaart, en daarna op
**Loadtest draaien**.

- **De vorm** zegt hoe de gebruikers komen en gaan: vastgehouden op wat je
  verwacht (*Load*), één gebruiker om te zien dat het werkt (*Smoke*), meer dan
  gebruikelijk (*Stress*), een plotselinge piek (*Spike*), urenlang (*Soak*),
  steeds meer tot er iets misgaat (*Breakpoint*), of je eigen fasen
  (*Aangepast*). De grafiek toont de run voordat die begint.
- **Drempelwaarden** bepalen of de run slaagt: de tijd waar 95% van de
  verzoeken onder moet blijven, het aandeel dat mag mislukken, of het aantal
  verzoeken per seconde dat gehaald moet worden. Kies een verzoek onder
  **Drempelwaarden voor** om het eigen waarden te geven.
- **Tijdens het draaien** toont de pagina de gebruikers, de snelheid, de tijden
  en de fouten. **Stoppen** beëindigt de run en bewaart het rapport. Er draait
  één loadrun tegelijk.
- **Het rapport** bevat de tijden tijdens de run, elk verzoek apart, en wat er
  misging. De laatste staan onder de instellingen.
- **Prestaties**, in het menu, toont elke loadrun. Kies daar een kaart om te
  zien hoe de tijden, fouten en snelheid van run tot run verliepen. Op een
  rapport markeert **Als baseline instellen** de run waarmee latere worden
  vergeleken, en **Vergelijken met** zet er een andere run naast.

Een loadrun leest de variabelen van de omgeving die in de bovenbalk is gekozen.
Hij vraagt het eerst als die `Production`, `prod` of `live` heet: een loadtest
vertraagt een dienst voor de mensen die er gebruik van maken. Dezelfde run
vanuit een terminal of in CI is `uv run sentinel load my-card`.

### Android-kaarten

Een Android-kaart test een app op een telefoon, een tablet of een emulator. Je
schrijft hem zoals een webkaart: actie- en controlestappen in gewone woorden,
die Claude één keer vanaf het scherm compileert, of met een eigen locator onder
**Details**.

**Voor de eerste run** (elke installatiestap staat onder **Een Mac voorbereiden
op Android en iOS**):

1. Installeer Appium en zijn Android-driver: `npm install -g appium`, daarna
   `appium driver install uiautomator2`.
2. Start een emulator (Android Studio › Device Manager), of sluit een telefoon
   aan met USB-foutopsporing aan. `adb devices` moet hem tonen.

Een run start Appium zelf als het niet draait. **Instellingen › Telefoons,
tablets en emulators** bevat het adres ervan en het apparaat dat gebruikt wordt.

**De app van de kaart.** Kies **Android** op de pagina Kaarten, druk op **Nieuwe
kaart** en geef de pakketnaam van de app op, zoals `com.example.shop`. Onder
**Kaartinstellingen** kun je ook een `.apk`-bestand noemen dat eerst
geïnstalleerd wordt, en de gegevens van de app voor elke run laten wissen. De run
opent de app voor de eerste stap.

**Wat hetzelfde is.** Klikken (een tik), typen, leegmaken, aanvinken, kiezen,
wachten, en de controles: zichtbaar, ingeschakeld, aangevinkt, tekst, aantal,
waarde. Zachte controles, gegevensrijen, geheimen en stappen die misschien niets
te doen hebben, werken zoals op een pagina.

**Wat een app toevoegt.** Onder **Kant-en-klare actie**: op de Terug-toets
drukken, omhoog of omlaag vegen. Een navigatiestap die `open the app` zegt,
start de app opnieuw. Naar een element verderop in een lange lijst wordt vanzelf
gescrold.

**Hoe een element gevonden wordt.** Via zijn id (`test_id`), zijn beschrijving
voor schermlezers (`label`), wat het is en zegt (`role`), zijn tekst, de hint
van een leeg veld (`placeholder`) of een XPath. CSS vindt niets in een app.

**Met de API.** Voeg een verzoekstap toe aan een Android-kaart: die draait op de
API, en wat hij bewaart kan in de stappen van de app gebruikt worden als
`{{name}}`.

Toegankelijkheidsscans, lokalisatiecontroles, uitleesstappen en vrije kaarten
zijn alleen voor webkaarten. **Example: Record shop app (Android)** installeert
de demo-app die bij Sentinel hoort en draait ertegen.

### iOS-kaarten

Een iOS-kaart test een app op een iPhone-simulator. Hij wordt geschreven en
gedraaid zoals een Android-kaart.

**Voor de eerste run:** een Mac met Xcode; Appium met zijn iOS-driver
(`appium driver install xcuitest`); en een simulator die draait (Xcode ›
Open Developer Tool › Simulator). De eerste run op een simulator duurt een paar
minuten, terwijl Appium de hulpapp bouwt die hem bestuurt.

**De app van de kaart** wordt genoemd naar zijn bundle-id. Onder
**Kaartinstellingen** kun je een `.app`-map (of een `.zip` daarvan) noemen die
eerst geïnstalleerd wordt.

**Wat anders is.** Een iPhone heeft geen Terug-toets: *Op de Terug-toets
drukken* tikt op de terugknop van het scherm. Een element wordt gevonden via zijn
accessibility identifier (`test_id`), zijn accessibility label (`label`), wat
het is en zegt (`role`), zijn tekst, de placeholder van een veld of een XPath.

**Example: Record shop app (iOS)** installeert de demo-app op de draaiende
simulator en voert dezelfde stappen uit als het Android-voorbeeld.

### Apparaten

De pagina **Apparaten** toont elke Android-emulator en iOS-simulator van deze
computer, en de aangesloten Android-telefoons, de draaiende eerst.

Android en iOS hebben elk een eigen tabblad, en de pagina opent het tabblad
dat het laatst open was.

- **Starten** zet een apparaat aan. Het pijltje ernaast start het zonder zijn
  venster. **Stoppen** zet het uit.
  Tot het uit is, staat het op **Bezig met stoppen**.
- **Gebruiken voor runs** laat de runs van dat platform het apparaat gebruiken.
  Een run start het apparaat dat hij noemt als het uit staat, en laat het
  draaien.
- Is er geen apparaat gekozen, dan gebruikt een run het apparaat dat draait.

**Testverdeling**, in het menu, voert kaarten tegelijk uit op de apparaten en
browsers die je kiest. **Na elkaar** voert elke kaart uit op elk apparaat, het
ene na het andere; **Parallel** voert elke kaart uit op elk apparaat, allemaal
tegelijk; **Verdeeld** verdeelt de kaarten over de apparaten, zodat elke kaart
één keer draait en de run eerder klaar is. **Plan tonen** zegt welk apparaat
welke kaart zou uitvoeren. Alleen de kaarten van de gekozen platforms draaien;
kies **API** voor de API-kaarten. De pagina van een kaart doet hetzelfde voor
die kaart: de pijl naast **Draaien** biedt
**Op meerdere apparaten of browsers…**.

Vanaf de opdrachtregel: `sentinel devices`, `sentinel devices start <name>` en
`sentinel devices stop <name>`.

**Het log van een apparaat.** De logknop in de rij van een draaiend apparaat
laat live zien wat het apparaat en zijn apps schrijven: filter op app, op hoe
ernstig een regel is en op woorden, pauzeer het, en sla wat getoond wordt op in
een bestand. Een run op een apparaat bewaart het log van zijn app, en de pagina
van de run linkt ernaar.

**Het netwerklog.** **Netwerklog** op de pagina Apparaten laat zien wat een
apparaat aan het internet vraagt en wat er terugkomt, gelezen door een proxy op
deze computer. Het heeft mitmproxy nodig: `uv add "shirdal-sentinel[network]"`
of `brew install mitmproxy`. **Zijn netwerk lezen** richt een Android-apparaat
op de proxy, en **Het certificaat vertrouwen** maakt beveiligde verzoeken
leesbaar: meteen op een iOS-simulator en op een emulator zonder Play Store, met
de hand op elk ander Android-apparaat, waar de pagina toont waarop je moet
tikken. Chrome leest alleen een met de hand geïnstalleerd certificaat: het menu
naast de knop installeert het zo op elk Android-apparaat. Verzoeken van een app
die het certificaat niet vertrouwt, verschijnen als "niet gelezen". Filter op
server,
methode, antwoord en woorden; druk op een rij voor de hele uitwisseling;
**Opslaan** geeft je een HAR-bestand. De proxy stoppen laat elk apparaat vrij.
Een iOS-simulator gebruikt de proxy-instelling van de Mac zelf, die Sentinel
niet wijzigt, en een iPhone stel je met de hand in: **Hoe het te lezen** toont de
stappen. In een terminal: `sentinel network <device>`. Een run op een
Android-apparaat bewaart zijn netwerklog als **Instellingen › Bewijs** dat zegt.

**App-gegevens.** De gegevensknop in de rij van een draaiend apparaat laat zien
wat een app erop bewaart. Kies de app: eerst komen zijn databases, dan zijn
voorkeuren, dan zijn andere bestanden. Een database toont zijn tabellen; druk op
een tabel, of schrijf een query in SQL en druk op **Draaien** (Ctrl+Enter).
**Blijven kijken** kopieert het bestand elke vijf seconden opnieuw en draait
dezelfde query, zodat je ziet wat de app schrijft terwijl je hem gebruikt. Alleen
een kopie wordt gelezen, en een query die de database zou wijzigen wordt
geweigerd. Elke app is leesbaar op een Android-emulator zonder Play Store en op
een iOS-simulator; op elk ander Android-apparaat apps die voor foutopsporing zijn
gebouwd. In een terminal: `sentinel appdata --app <id>`.

**Inspector.** De Inspector-knop in de rij van een draaiend apparaat toont zijn
scherm als afbeelding. Druk op een element: de pagina toont wat het apparaat
erover zegt, en de locators die het en niets anders vinden, in de volgorde
waarin een kaart ze probeert. **Aan een kaart toevoegen** maakt er een stap van
(een tik, getypte tekst of een controle) die nooit Claude gebruikt; de
kopieerknop kopieert één locator voor de opties van een stap. **Op het scherm
tikken**, de pijlen, en Terug, Home en Enter bewegen vanaf de pagina door de app.
Een kaart die op het apparaat draait neemt het over: druk daarna op **Opnieuw
kijken**. Dezelfde pagina kijkt naar een pagina in een browser: zie
**Inspector** onder **Stappen**.

**Echte apparaten** staan bovenaan, met hoe elk bereikt wordt en wat het nog
nodig heeft.

- **Een Android-telefoon via een kabel:** zet USB-foutopsporing aan, sluit hem
  aan, en zeg ja op de telefoon als die naar deze computer vraagt.
- **Een Android-telefoon via het netwerk:** open **Een Android-telefoon via het
  netwerk verbinden**. Zet draadloze foutopsporing aan op de telefoon, koppel met
  het adres en de zes cijfers die de telefoon toont, en maak dan verbinding met
  het adres bovenaan dat scherm. Een telefoon aan een kabel kan ook via wifi
  verder met **Via wifi gebruiken**.
- **Een echte iPhone** verschijnt zodra hij aangesloten is en deze computer
  vertrouwt. Om er een kaart op te draaien, zet je de ontwikkelaarsmodus aan op de
  telefoon, en geef je je Apple-ontwikkelaarsteam op onder **Instellingen ›
  Telefoons, tablets en emulators**.

### Wachten

| Soort | Wat het is | Waar |
|---|---|---|
| Impliciet wachten | Hoe lang elke stap op zijn element wacht, en elke controle wacht tot ze klopt | Instellingen, of een eigen tijd van de kaart in Kaartinstellingen |
| Expliciet wachten | Een tijd voor één stap alleen, langer of korter | De Details van de stap |
| Wachten tot | Een actie die wacht tot een element zichtbaar, verborgen, ingeschakeld of uitgeschakeld is | Schrijf het als stap: `wait until the spinner is gone` |
| Vast wachten | Een pauze van zoveel seconden | Een kant-en-klare actie. Gebruik het als laatste: het is te kort of verspilt tijd |

Een controle wacht al tot ze klopt, dus "wachten tot de pagina Opgeslagen zegt"
is gewoon een controlestap.

### Harde en zachte controles

Een controle- of toegankelijkheidsstap is een controle. Als een controle
mislukt, kan de run twee dingen doen:

| Soort | Als ze mislukt | Gebruik het voor |
|---|---|---|
| Harde controle (de standaard) | De stappen erna worden overgeslagen | Iets waar de rest van afhangt: de juiste pagina is geopend, het inloggen is gelukt |
| Zachte controle | De mislukking wordt vastgelegd en de run gaat door | Dingen die op zichzelf fout kunnen zijn: een label, een kop, een prijs |

De kaart faalt hoe dan ook. Het verschil is hoeveel één run je vertelt: met
zachte controles zie je elke foute tekst in één keer, niet alleen de eerste.

Zet een controle op zacht onder haar **Details**. Alleen een controle kan zacht
zijn: als een actie mislukt, staat de pagina niet waar de volgende stap haar
verwacht. Een controle die helemaal niet kon draaien, bijvoorbeeld omdat ze nooit
gecompileerd werd, stopt de run ook als ze zacht is.

## Een flow opnemen {#record-a-flow}

Opnemen maakt van wat je in een browser doet een kaart.

1. Druk op de pagina Kaarten op **Een flow opnemen**.
2. Geef de kaart een naam en het adres om te beginnen. Kies een opgeslagen
   profiel als de site wil dat je ingelogd bent.
3. Er gaat een browservenster open, met het venster van de recorder ernaast.
   Doorloop de flow.
4. Om iets te controleren, gebruik je de kleine werkbalk bovenaan de pagina: die
   kan controleren of een element zichtbaar is, welke tekst het toont of welke
   waarde het heeft. Kies het gereedschap en klik dan op het element.
5. Sluit het browservenster. De nieuwe kaart opent hier met één stap per actie.

Wat je moet weten:

- **Er wordt geen AI gebruikt.** Elke opgenomen stap heeft zijn eigen locator,
  dus de kaart draait meteen met **Draaien**.
- **Getypte tekst wordt opgeslagen zoals je hem typte.** Een wachtwoord dat in
  een veld met de naam "password" getypt wordt, wordt niet opgeslagen: de stap
  krijgt `{{password}}`, en de kaart een geheim met die naam. Stel de variabele
  ervan in voordat je de kaart draait: zie **Geheimen** hieronder.
- **Eén tabblad.** Wat je in een tweede tabblad of venster doet, wordt
  weggelaten, en de beschrijving van de kaart zegt dat.
- **Lees de stappen één keer na.** Een opgenomen locator is wat de recorder zag.
  Noemt een stap iets dat verandert, zoals een rij met de datum van vandaag,
  bewerk die stap dan of laat Claude hem in plaats daarvan compileren.

Vanaf de opdrachtregel: `uv run sentinel record "My flow" --url example.com`.

**In een app.** Een flow in een Android- of iOS-app wordt opgenomen in de
Inspector. Open de app op het apparaat, open de Inspector ervoor en druk op
**Een flow opnemen**: de app wordt opnieuw geopend, en elke tik op de
afbeelding, getypte tekst, veeg en toets wordt een stap, getoond naast de
afbeelding. Kies een element en druk op **Toevoegen aan de opname** voor een
controle. **Stoppen en opslaan** maakt er een nieuwe kaart van. Alleen wat je
vanaf de pagina doet wordt vastgelegd, niet wat je op het apparaat zelf doet.

## Gegevensrijen {#data-rows}

Schrijf in een stap een naam tussen dubbele accolades, zoals
`search for {{product}}`, en er verschijnt een tabel op de kaart. De kaart draait
dan één keer per rij, met de waarde van die rij in plaats van de naam.

- Een rij die mislukt, stopt de rijen erna niet.
- **De rijen draaien die de vorige keer mislukten** herhaalt alleen die rijen.
- Een stap waarvan de waarde in een rij leeg is, wordt voor die rij weggelaten.
- Een controle met `skip_rest: true` slaat de rest van een rij over als ze
  klopt. Gebruik het voor "dit is al gedaan", zodat een rij overgeslagen wordt en
  niet mislukt.

## Geheimen {#secrets}

Wat van omgeving tot omgeving verschilt, wordt niet in een kaart geschreven: het
adres van de app, een account, een wachtwoord. De kaart noemt het alleen, en de
waarde wordt gelezen als de kaart draait.

1. Open **Kaartinstellingen** en zoek **Geheimen en variabelen**.
2. Geef het een naam, zoals `password`, en zeg welke variabele het bevat, zoals
   `SHOP_PASSWORD`. Laat de variabele leeg en hij wordt naar de kaart genoemd.
3. Zet **Geheim** aan voor een wachtwoord of een sleutel: runs tonen dan
   puntjes op die plek. Het staat in het begin uit, en gaat vanzelf aan bij een
   naam zoals `password`.
4. Gebruik de naam in een stap: `type {{password}} into Password`.

### Eén kaart, meerdere omgevingen

Dezelfde kaart draait tegen elke omgeving. De bovenbalk toont de omgeving die in
gebruik is; kies daar een andere en de volgende run leest de waarden daarvan. Op
de opdrachtregel is het `uv run sentinel run --env UAT`.

Een waarde wordt op deze plekken gezocht, en de eerste die hem heeft wint:

| Volgorde | Waar | Goed voor |
|---|---|---|
| 1 | De shell: `UAT__SHOP_URL`, daarna `SHOP_URL` | CI, en één run met een andere waarde |
| 2 | Het bestand `.env` met het voorvoegsel van de omgeving: `UAT__SHOP_URL=...` | Waarden per omgeving, bewaard in een bestand |
| 3 | **Testgegevens**, tabblad **Variabelen**, de omgeving in gebruik: je eigen waarde, daarna de permanente | Waarden bewaard in deze web-app |
| 4 | Het bestand `.env` zonder voorvoegsel: `SHOP_URL=...` | Wat in elke omgeving hetzelfde is |

Het voorvoegsel is de naam van de omgeving in hoofdletters, met `_` voor alles
wat geen letter of cijfer is, en twee `_` erachter: `UAT__`, `PRE_PROD__`. De
lijst onder **Geheimen en variabelen** zegt voor elke naam waar de waarde
gevonden werd. Elke run legt zijn omgeving vast, en de pagina van de run toont
die.

Wat er met de waarde gebeurt:

- Ze wordt pas in de stap gezet op het moment dat de stap uitgevoerd wordt. Ze
  wordt niet in de kaart opgeslagen en niet naar Claude gestuurd.
- Resultaten, de terminal en de runhistorie tonen `••••••` op die plek.
- Een kaart waarvan een geheim geen waarde heeft, start niet. De run zegt welke
  variabele ontbreekt. De lijst **Geheimen** toont voor elk **Ingesteld** of
  **Niet ingesteld**, en waar de waarde gevonden werd.
- Schermafbeeldingen en video's tonen wat de pagina toont. Een wachtwoordveld
  toont puntjes, maar een geheim dat in een gewoon veld getypt is, is erin te
  lezen.

Bewaarde een kaart eerder een wachtwoord in zijn gegevensrijen, voeg dan het
geheim toe en druk op **De gegevenskolom verwijderen**. `sentinel check` meldt
een kaart die nog allebei heeft.

### Variabelen per omgeving

**Testgegevens › Variabelen** bewaart de waarden die je kaarten nodig hebben, één
set per omgeving.

- **Omgevingen.** Kies er een uit de lijst of typ een eigen naam. Elke naam op
  de lijst is een eigen omgeving: Staging is niet Pre-prod, en UAT is niet
  Validation. De lijst is een instelling: **Instellingen › Omgevingen** bevat
  haar, één naam per regel, en begint met een standaardlijst van 21. Pas haar aan
  de omgevingen van je project aan.
- **De standaardomgeving** is degene die runs lezen. **Als standaard gebruiken**
  wijzigt haar. Eén run kan een andere lezen: `uv run sentinel run --env UAT`,
  of stel `SENTINEL_ENV=UAT` in.
- **Variabelen.** Elke variabele heeft een naam, een waarde en een schakelaar
  **Geheim**. Een geheim wordt versleuteld opgeslagen, wordt nooit meer getoond
  en is verborgen in runs. Zet het uit voor een waarde die gezien mag worden,
  zoals een adres: runs tonen hem dan.
- **Persoonlijk of permanent.** Een variabele wordt alleen op deze computer
  opgeslagen, tot je **Permanent** aanzet. Een permanente variabele wordt
  opgeslagen in `cards/variables.yaml`, dat je commit, zodat iedereen met het
  project hem heeft. Gebruik het voor wat het hele team nodig heeft en mag zien,
  zoals het adres van elke omgeving. Een geheim kan nooit permanent zijn. Je eigen
  waarde met dezelfde naam wordt op jouw computer gebruikt in plaats van een
  permanente.
- **Importeren en exporteren.** **CSV importeren** neemt een bestand met de
  kolommen `environment`, `name`, `value`, `secret` en `permanent`;
  **Voorbeeldbestand** downloadt er een om mee te beginnen. **CSV exporteren**
  schrijft elke omgeving naar zo'n bestand. De waarden van geheimen worden
  weggelaten, tenzij je **Met geheime waarden** kiest; dat bestand bevat ze als
  platte tekst, dus geef het veilig door en verwijder het.
- **Waar persoonlijke variabelen opgeslagen worden.** In
  `.sentinel/variables.json`, alleen op deze computer.
  De sleutel die de geheimen opent staat in `~/.sentinel/keys/`, buiten het
  project, zodat een kopie van de projectmap hem niet meeneemt. Zonder de sleutel
  kan een geheim niet gelezen worden en moet het opnieuw opgeslagen worden.
  `SENTINEL_KEY` kan de sleutel bevatten in plaats van het bestand.

## Toegankelijkheid {#accessibility}

Sentinel controleert toegankelijkheid met axe-core, een regelengine die binnen
de pagina draait. Het heeft geen AI nodig.

### De drie niveaus

De regels komen uit WCAG, de norm voor toegankelijke webpagina's. WCAG heeft
drie niveaus. Elk niveau omvat de niveaus eronder.

| Niveau | Wat het betekent | Voorbeelden van wat het vraagt |
|---|---|---|
| A | Het minimum. Zonder dit kunnen sommige mensen de pagina helemaal niet gebruiken | Afbeeldingen hebben een tekstalternatief; alles werkt met een toetsenbord; formuliervelden hebben een label |
| AA | Wat de meeste wetten en contracten vragen. Het gebruikelijke doel | Tekst heeft genoeg contrast (4,5 op 1); de focus is zichtbaar; de pagina werkt bij 200% zoom |
| AAA | Het strengste niveau. Zelden vereist voor een hele site | Hoger contrast (7 op 1); het doel van een link is duidelijk uit zijn eigen tekst |

WCAG heeft ook versies: 2.0, 2.1 en 2.2. Een nieuwere versie houdt de oudere
regels en voegt er een paar toe. Dus "WCAG 2.1 AA" betekent elke A- en AA-regel
van 2.0 en 2.1.

Weet je niet welke je moet kiezen, gebruik dan **WCAG 2.1 AA** of **WCAG 2.2
AA**.

### Twee manieren om te controleren

**1. Een toegankelijkheidsstap.** Voeg hem toe waar de pagina gescand moet
worden, bijvoorbeeld direct nadat het afrekenformulier geopend is. Kies de norm
en het niveau in de **Details** van de stap, of zeg het in de tekst van de stap:
`page meets WCAG 2.2 AAA`. Je kunt de scan ook beperken tot één deel van de
pagina met een optie `scope`.

**2. Terwijl de kaart draait.** Open **Kaartinstellingen** en zet
**Toegankelijkheid controleren terwijl de kaart draait** aan. Elke run scant dan
ook de pagina's die de kaart bezoekt, zonder extra stappen. Je kiest:

- **Norm en niveau**: A, AA of AAA van WCAG 2.0, 2.1 of 2.2.
- **De kaart faalt bij**: elk probleem, of alleen problemen van een bepaalde
  ernst, of nooit (de problemen worden dan alleen gemeld).
- **Scannen**: elke nieuwe pagina of elk nieuw scherm, of na elke stap die iets
  doet. Een pagina telt als nieuw als het adres, de titel of de koppen veranderd
  zijn, zodat ook de schermen van een app die één adres houdt gevonden worden. De
  tweede keuze vindt ook problemen in dialogen en menu's, en duurt langer.

Een probleem dat zo gevonden wordt, laat de kaart falen, maar de stappen ervan
draaien toch tot het eind. Elk probleem wordt één keer per run gemeld, ook als de
pagina voor elke gegevensrij opnieuw bezocht wordt. In het rapport zijn deze
scans gemarkeerd met een plusteken.

Om met een willekeurige kaart te scannen zonder hem te wijzigen, vanaf de
opdrachtregel: `uv run sentinel run my-card --accessibility wcag22aa`.

### Eén pagina scannen

Om één pagina te controleren zonder een kaart te schrijven, open je
**Toegankelijkheid** onder **Controles** in het menu. Typ het adres van de
pagina, kies een **Browsersessie** en een **Norm en niveau**, en druk op
**Pagina controleren**. Een bewaard profiel bereikt een pagina achter een
aanmelding. De problemen staan er zoals in het rapport van een run, en
**Bewaren als kaart** bewaart de controle als kaart, om hem opnieuw of in CI
te draaien.

### Ernst

Elk probleem heeft een ernst: klein, matig, ernstig of kritiek. Het niveau zegt
welke regels gecontroleerd worden; de ernst zegt hoe erg een geschonden regel is.
"Faalt bij: ernstig of erger" meldt kleine problemen nog steeds, maar faalt er
niet op.

### Wat een scan je niet kan vertellen

- **Een geslaagde scan is geen certificaat.** Een tool kan een ontbrekend label
  of te weinig contrast vinden. Hij kan niet beoordelen of de tekst van een
  afbeelding een goede beschrijving is, of de volgorde van de dingen logisch is,
  of dat een video ondertitels heeft. Daar is een mens voor nodig.
- **De meeste regels zijn niveau A.** De scanner die bij Sentinel zit heeft
  ongeveer 60 regels voor niveau A, 7 voor AA en 3 voor AAA. Een AAA-scan
  controleert dus maar een klein deel van wat AAA vraagt.
- **Alleen wat op het scherm staat wordt gescand.** Een gesloten dialoog of een
  menu dat niet open is, wordt niet gecontroleerd. Open het eerst met een stap.

## Lokalisatie {#localization}

Een kaart kan één keer per taal draaien, waarbij elke pagina in elke taal
gecontroleerd wordt. Net als de toegankelijkheidsscans heeft het geen eigen
stappen en geen AI nodig.

### Instellen

Open **Kaartinstellingen** en zet **Lokalisatie controleren** aan. Geef dan op:

- **Talen.** Voeg ze elk toe uit de lijst. Een taal heeft twee delen:

  | Deel | Voorbeeld | Waarvoor |
  |---|---|---|
  | Code | `de-DE` | Hoe browsers de taal kennen. Het wordt voor die run de eigen taal van de browser en zegt hoe datums en getallen eruit moeten zien |
  | Waarde in de app | `de_DE` | Wat de geteste app zelf voor die taal schrijft. Het is wat in de taalinstelling van de app komt |

  **Opmaak van de waarde** schrijft de waarde van elke taal op één manier:
  `de_DE`, `de` of `de-DE`. Eén afwijkende waarde, zoals `no_NO`, kan in zijn
  eigen vak gecorrigeerd worden. Een taal die niet in de lijst staat, kan
  toegevoegd worden door de code te typen.

  De **eerste taal is de referentie**: de andere worden ermee vergeleken, dus zet
  de taal waarin de app geschreven is bovenaan. Het pijltje verplaatst een taal
  omhoog.

  Een stap kan de code gebruiken als `{{language}}` en de waarde als
  `{{language_key}}`, bijvoorbeeld om de taal in een menu te kiezen.

- **Waar de app zijn taal bewaart**, en onder welke naam:

  | Waar | Voorbeeldnaam | Opmerking |
  |---|---|---|
  | Browseropslag | `i18nextLng` | Vink "opgeslagen tussen aanhalingstekens" aan als de waarde met aanhalingstekens verschijnt in de ontwikkelaarstools van de browser |
  | Een cookie | `django_language` | Meegestuurd met het allereerste verzoek, zodat een site die zijn taal op de server kiest het ziet |
  | Een parameter in het adres | `lang` | Toegevoegd aan het adres van elke navigatiestap |
  | Verder niets | | De app volgt de taal van de browser |

  Om uit te zoeken welke een app gebruikt, wijzig je de taal met de hand en kijk
  je in de ontwikkelaarstools van de browser onder Application: Local storage en
  Cookies.

- **Teksten die geen vertaling nodig hebben**, één per regel: merk- en
  productnamen.

Elke taal draait in een verse browser, zodat er niets van de vorige taal
overblijft, zoals een inlog.

### Eén pagina controleren

Om één pagina te controleren zonder een kaart te schrijven, open je
**Lokalisatie** onder **Controles** in het menu. Typ het adres van de pagina,
kies de **Hoofdtaal**, de taal waarin de pagina geschreven is, en een of meer
**Doeltalen**, en geef zoals hierboven aan **Waar de app zijn taal bewaart**.
**Pagina controleren** opent de pagina in elke taal, telkens in een nieuwe
browser, en zet de problemen taal voor taal op een rij. **Bewaren als kaart**
bewaart de controle als kaart.

### De drie niveaus

| Niveau | Wat er gemeld wordt |
|---|---|
| Niet vertaald | Een tekst die hetzelfde leest als in de eerste taal. Een vertaalsleutel die getoond wordt in plaats van een tekst, zoals `order.state.label` |
| Inhoud | Een placeholder die niet ingevuld is, zoals `{{name}}`. Kapotte tekens. HTML die als tekst getoond wordt. Een knop, label of kop die afgekapt is. Een pagina die een andere taal opgeeft dan die waarin ze staat |
| Opmaak | Een datum, tijd of getal dat niet op de manier van de taal geschreven is: `03/07/2026` of `1,234.50` op een Duitse pagina, `2:05 PM` waar de 24-uursklok gebruikt wordt |

Je kiest welke niveaus gecontroleerd worden, en of een probleem de kaart laat
falen of alleen gemeld wordt. Elk probleem wordt één keer per taal gemeld. In
het rapport zijn deze controles gemarkeerd met een plusteken, onder een kop per
taal.

Hoe een taal datums en getallen schrijft, komt uit de eigen taalgegevens van de
browser, niet uit een lijst in Sentinel.

### Stappen die bewoording vergelijken

Een controle zoals "de pagina zegt Sign in to your account" heeft haar verwachte
tekst in de eerste taal. In de andere talen zou ze falen, omdat de pagina dan iets
anders zegt. Dus in een andere taal:

- **Een bewoordingscontrole vraagt alleen dat er tekst is.** Dat geldt voor
  controles van de tekst van een element, van elke tekst in een lijst, en van de
  paginatitel. De stap slaagt en vertelt je wat hij las: `In de-DE this reads "Melden Sie
  sich bei Ihrem Konto an"`. Of die tekst vertaald is, meldt de
  lokalisatiecontrole.
- **Al het andere wordt vergeleken zoals altijd:** waarden van velden, aantallen,
  attributen, adressen, of iets zichtbaar of ingeschakeld is, codes en getallen,
  en elke verwachte tekst die uit een gegevensrij komt.
- **Om de bewoording ook te vergelijken**, geef je de stap de tekst voor een taal
  onder `expected_in` in zijn opties. `de` staat voor elk Duits, `de-CH` alleen
  voor Zwitserduits:

  ```yaml
  check: text
  expected: Sign in to your account
  expected_in:
    de: Melden Sie sich bei Ihrem Konto an
    es: Inicia sesión en tu cuenta
  ```

Maak zulke bewoordingscontroles **zacht**, zodat één foute tekst in een taal de
controles erna niet overslaat.

Een stap die zijn element via de bewoording **vindt**, zoals "de knop met de naam
Login", kan het in een andere taal niet vinden. Geef zulke stappen een locator die
niet van de taal afhangt, zoals een test-id.

### Wat een controle je niet kan vertellen

- **Of een vertaling goed is.** Ze vindt tekst die niet vertaald is en tekst die
  kapot is. Ze kan een foute of houterige vertaling niet onderscheiden van een
  juiste: daar is iemand voor nodig die de taal leest.
- **Woorden die terecht gelijk blijven.** "Email" of "Status" kan in twee talen
  hetzelfde zijn en wordt dan gemeld als niet vertaald. Voeg zulke woorden toe aan
  de teksten die geen vertaling nodig hebben.
- **Gegevens.** Tekst in tabelcellen telt als gegevens, zoals een naam, en wordt
  niet gemeld als niet vertaald. Datums en getallen erin worden wel
  gecontroleerd.
- **Getallen die je op twee manieren kunt lezen.** `1.234` is duizend in het
  Duits en een breuk in het Engels, dus het wordt met rust gelaten.
- **Alleen wat op het scherm staat.** Een gesloten dialoog of menu wordt niet
  gecontroleerd.

Probeer het op de kaart **Example: Localization demo**: de Duitse pagina ervan
heeft van elke soort één fout.

## Een kaart draaien {#running-a-card}

- **Draaien** speelt de gecompileerde stappen af. Het gebruikt nooit Claude.
- **Compile & run** laat Claude de nieuwe of bewerkte stappen compileren en
  draait daarna de kaart.
- **Pauzeren** wacht voor de volgende stap en houdt de browser open. **Stoppen**
  beëindigt de run na de huidige stap en bewaart het rapport ervan.
- Het menu naast de knoppen kan Claude kapotte locators laten repareren, bij een
  gekozen rij beginnen, of de mislukte rijen herhalen.

Als een pagina veranderd is en het element van een stap via een reservelocator
gevonden wordt, slaagt de run toch en wachten de gecorrigeerde locators op je
goedkeuring op de pagina Locators.

## Resultaten {#results}

- **Runs** toont elke run. Open er een om elke stap te zien, zijn melding, een
  schermafbeelding van een mislukking en, als het aanstaat, een video van de
  browser of van het scherm van het apparaat.
- **Logs.** Een run kan het netwerklog van zijn browser (een HAR-bestand)
  bewaren, wat zijn pagina's naar de console schreven, het netwerklog van een
  Android-apparaat en het log van de app. Zet ze aan onder **Instellingen ›
  Bewijs**, of kies voor één run met **Bewaren** naast de draaiknoppen van een
  kaart. Ze zijn gelinkt vanaf de pagina van de run, met de geheimen van de kaart
  als puntjes.
- **Dashboard** toont slagingspercentages, trage of wisselvallige kaarten, de
  stappen die het vaakst mislukken en de toegankelijkheidsregels die het vaakst
  geschonden worden.
- Bestanden die uitleesstappen opsloegen, zijn gelinkt vanaf de stap die ze
  opsloeg.

## Schermopnamen {#screen-captures}

**Schermopnamen**, onder **Resultaten** in het menu, maakt schermafbeeldingen
en schermopnamen en bewaart ze in een bibliotheek.

- **Scherm** legt het hele scherm, een venster of een tabblad vast: de browser
  vraagt welke. Dat werkt als Sentinel open staat op `http://127.0.0.1` of
  `http://localhost`. **Ook het geluid opnemen** neemt het geluid van het
  tabblad of van de computer mee.
- **Webpagina** opent een adres in een eigen browservenster, in de browser
  waarin een kaart draait. Gebruik de pagina daar en maak dan een
  schermafbeelding of neem haar op.
- **Android** en **iOS-simulator** leggen een apparaat vast dat draait: start
  het eerst op de pagina Apparaten. Een echte iPhone wordt vastgelegd vanuit
  de Inspector.
- Een opname heet `image` of `video`, het tijdstip tot op de seconde en dan
  het apparaat en zijn systeem, de browser en zijn versie, of voor het scherm
  het systeem van de computer:
  `image-2026-12-06_15-30-45-Pixel-9-Android-16.png`.
- **Bibliotheek** toont elke opname, de nieuwste eerst, om te openen, te
  downloaden of te verwijderen.
- **Bewerken**, bij een afbeelding in de bibliotheek, tekent er pijlen,
  kaders, cirkels, penlijnen, markeringen, notities, genummerde stappen en
  pictogrammen op, en zwarte vlakken over privégegevens. **Opslaan** bewaart
  een nieuwe afbeelding met `-edited` in de naam; het origineel blijft zoals
  het was, en de vormen zijn later weer te verplaatsen.
- **Knippen**, bij een video in de bibliotheek, kort het begin en het einde in
  en haalt er delen uit, met of zonder geluid. **Opslaan** bewaart een nieuwe
  video met `-edited` in de naam; het origineel blijft zoals het was.
- Met een sneltoets maakt u vanaf elke pagina van Sentinel een
  schermafbeelding: stel hem in onder **Instellingen › Schermopnamen**, druk
  erop en sleep dan over het gebied dat u wilt bewaren, of druk op `Enter` om
  de hele afbeelding te bewaren.
- **Instellingen › Schermopnamen** kiest de map, in het begin
  `.sentinel/captures`, en de formaten: PNG, JPEG of WebP voor afbeeldingen,
  en MP4, WebM of GIF voor video's.

## Browsers, apparaten en sessies {#browsers-devices-and-sessions}

**Browser.** Chrome, Edge, Firefox, Chromium en de engine van Safari (WebKit).
De browser van het project kies je op de pagina Instellingen; een kaart kan zijn
eigen browser hebben in Kaartinstellingen. Chrome en Edge zijn degene die op je
computer geïnstalleerd zijn, in de geïnstalleerde versie. Hun versies Beta, Dev
en Canary kunnen ook gekozen worden als ze geïnstalleerd zijn. De pagina Systeem
toont elke versie, onder **Web** in de Gezondheidscheck van de platforms.

**Apparaat.** Drie desktopformaten, 41 telefoons en 6 tablets. Een telefoon of
tablet krijgt ook zijn user agent, pixeldichtheid en aanraakinvoer. Ook hier per
project in Instellingen of per kaart.

**Verbinding.** Sterk, gemiddeld, zwak of offline, voor het project, voor een
kaart, of gewijzigd door een stap midden in een kaart. De verbinding vertragen
werkt alleen in Chrome, Edge en Chromium; offline werkt overal.

**User agent.** Wat de browser een site over zichzelf vertelt, kan vervangen
worden, voor het project of voor een kaart.

**Sessie.** Een kaart draait in een **schone sessie** (niets onthouden) of in een
**opgeslagen profiel**. Een profiel bewaart cookies en inlogs tussen runs: maak
het aan op de pagina Profielen, log één keer met de hand in, sluit het venster,
en kies dan het profiel in de instellingen van de kaart.

Elke kaart bepaalt ook of zijn venster zichtbaar is en of er een video bewaard
wordt. Een kaart die in meerdere talen gecontroleerd wordt, bewaart één video per
taal. Een Android- of iOS-kaart bewaart een video van het scherm van het
apparaat: van een run langer dan drie minuten op Android, in delen.

## Een Mac voorbereiden op Android en iOS {#setting-up-a-mac-for-android-and-ios}

Web- en API-kaarten hebben niets nodig behalve Sentinel en een browser. Android-
en iOS-kaarten besturen een apparaat via Appium, dat de tools hieronder nodig
heeft. Installeer ze één keer. De opdrachten gebruiken Homebrew (brew.sh):
installeer dat eerst als `brew` er niet is.

Na elke stap zegt de **Gezondheidscheck van de platforms** op de pagina Systeem,
of `uv run sentinel health`, wat er al is en wat nog ontbreekt.

### Voor beide: Node.js en Appium

```bash
brew install node          # brings npm, which installs Appium
npm install -g appium
```

Een run start Appium zelf, en stopt het weer, dus er hoeft niets te blijven
draaien.

### Android

1. **Android Studio**, dat de Android SDK, `adb` en de emulator meebrengt:

   ```bash
   brew install --cask android-studio
   ```

   Open het één keer en laat de installatiewizard afronden: die zet de SDK in
   `~/Library/Android/sdk`.
2. **De tools van de SDK.** In Android Studio: Settings, Languages & Frameworks,
   Android SDK, SDK Tools. Vink **Android SDK Build-Tools**, **Android SDK
   Platform-Tools** en **Android Emulator** aan, en pas toe.
3. **Zeg waar de SDK is.** Appium zoekt hem onder `ANDROID_HOME`. Voeg deze
   regels toe aan `~/.zshrc`:

   ```bash
   export ANDROID_HOME="$HOME/Library/Android/sdk"
   export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
   ```

   De tweede regel is voor jou: daarmee werkt `adb devices` in een terminal.
4. **Java.** Appium heeft een Java nodig onder `JAVA_HOME`. Android Studio brengt
   er een mee; de gezondheidscheck vindt hem en geeft de regel
   `export JAVA_HOME=...` om naar `~/.zshrc` te kopiëren. Zonder die van Android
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
   plusteken. Een systeemimage zonder Play Store ("Google APIs") laat Sentinel de
   gegevens en het netwerk van elke app lezen. Of een telefoon: zet
   USB-foutopsporing aan in de ontwikkelaarsopties en sluit hem aan.

### iOS

iOS-apps worden alleen op een Mac getest: Xcode draait nergens anders.

1. **Xcode**, uit de App Store. Open het één keer en laat het dan in een
   terminal afronden:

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
4. **Een apparaat.** De runtime brengt simulators mee: start er een op de pagina
   Apparaten. De eerste run op een simulator duurt een paar minuten, terwijl
   Appium de hulpapp bouwt die hem bestuurt. Een echte iPhone heeft ook je
   Apple-ontwikkelaarsteam nodig: zie **Apparaten** hierboven.

### Voor de logs

| Voor | Installeren |
|---|---|
| Het netwerklog van een apparaat | `brew install mitmproxy`, of `uv add "shirdal-sentinel[network]"` naast Sentinel |
| Het log van een echte iPhone | `brew install libimobiledevice` |

Het log van een Android-apparaat en van een simulator, een video van het scherm
van het apparaat, en het netwerklog en de console van een browser hebben verder
niets nodig.

### Controleren

Start Sentinel vanuit een nieuwe terminal, zodat het de regels ziet die aan
`~/.zshrc` zijn toegevoegd, en kijk naar de gezondheidscheck:

```bash
uv run sentinel health            # everything
uv run sentinel health android    # one platform; ends with 1 while something is missing
```

Elk platform hoort **Klaar** te zeggen. Start dan een apparaat op de pagina
Apparaten en draai **Example: Record shop app (Android)** of **(iOS)**: die
installeert de demo-app die bij Sentinel hoort en draait ertegen.

## Hulpmiddelen {#tools}

- **Menu**, aan de zijkant van elke pagina, zet de pagina's in groepen:
  **Bouwen** voor de kaarten en wat ze gebruiken, **Draaien** voor de
  apparaten en de **Testverdeling**, **Controles** voor de toegankelijkheid en
  lokalisatie van één pagina, en **Resultaten** voor de runs, het dashboard en
  de schermopnamen. **Handleiding**, **Instellingen** en **Systeem** staan
  onderaan. In een smal venster klapt het weg, en de menuknop in de bovenste
  balk opent het.
- **Testgegevens** heeft twee tabbladen. **Variabelen** bewaart waarden per
  omgeving, met versleutelde geheimen: zie **Geheimen**. **Verzonnen persoon**
  verzint een persoon om formulieren in te vullen: naam, telefoon, adres,
  postcode, e-mail, geboortedatum en meer, zoals het gekozen land ze schrijft,
  elk met een knop Kopiëren.
- **Zoeken**, in de bovenbalk, zoekt in kaarten, deze handleiding, de pagina's
  van de app en de profielen.
- **Instellingen › Weergave** kiest de taal van de web-app en van deze
  handleiding, uit dertien. Het kiest ook een thema: **Shirdal**, goud op zwart
  zoals het logo, of Indigo, Ocean, Plum of Slate. Elk heeft een lichte en een
  donkere kant, om te wisselen met de schakelaar in de bovenbalk. De keuze wordt
  bewaard voor je browser. **Kleuren voor kleurenblinde mensen**, op dezelfde
  plek, toont geslaagd in blauw en mislukt in oranje waar die gewoonlijk groen en
  rood zijn.
- **Toetsenbord.** Elke pagina werkt zonder muis: Tab gaat verder, en de eerste
  druk toont **Ga naar de inhoud**. Een kaart en een run openen vanaf hun naam. In
  de Inspector toont **Elk element** wat er op de afbeelding staat, om te kiezen
  met Tab en Enter.
- **Systeem** toont de versie van Sentinel en van alles waarop het draait, en kan
  controleren of er nieuwere versies zijn. De **Gezondheidscheck van de
  platforms** zegt, voor web, Android en iOS, of alles geïnstalleerd is wat het
  platform nodig heeft: elk onderdeel met zijn versie en, als het ontbreekt, hoe
  je het oplost, met de opdracht om te kopiëren. Een platform dat je nooit hebt
  ingesteld, verschijnt als **Niet ingesteld**, wat geen fout is. De check kijkt
  alleen: hij installeert niets. Hij kijkt vanaf de plek waar Sentinel gestart is,
  dus hij ziet wat een run ziet.
- De pagina's Kaarten, Runs, Locators, Dashboard en Profielen hebben elk een
  zoekvak en filters boven hun lijst.

## Opdrachtregel {#command-line}

| Opdracht | Wat het doet |
|---|---|
| `uv run sentinel init` | Richt een map in: voorbeeldkaarten, en wat git moet negeren |
| `uv run sentinel ui` | Start deze web-app |
| `uv run sentinel run` | Draait elke kaart, of de kaarten die je noemt |
| `uv run sentinel run my-card --accessibility wcag21aa` | Draait met toegankelijkheidsscans |
| `uv run sentinel run --env UAT` | Draait met de variabelen van de omgeving UAT |
| `uv run sentinel run my-card --keep video,network,console` | Draait en bewaart een video, het netwerklog en de console |
| `uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread` | Voert de kaarten tegelijk uit op twee apparaten, elke kaart één keer |
| `uv run sentinel load my-card` | Draait een API-kaart als loadtest, met veel virtuele gebruikers tegelijk |
| `uv run sentinel ci` | Schrijft GitHub Actions-workflows die de kaarten in CI uitvoeren |
| `uv run sentinel record "Name" --url example.com` | Neemt een flow op als nieuwe kaart |
| `uv run sentinel check` | Controleert kaartbestanden zonder ze te draaien |
| `uv run sentinel health` | Zegt wat elk platform op deze computer nodig heeft, en wat ontbreekt |
| `uv run sentinel --version` | Zegt welke versie van Sentinel dit is |
| `uv run pytest cards/` | Dezelfde runs via pytest, voor CI |
