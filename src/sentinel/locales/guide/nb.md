## Start her {#start-here}

Et **kort** er et testtilfelle: en liste med trinn som en nettleser kjører i
rekkefølge. Et kort består når hvert trinn gjorde det det skulle.

Det finnes tre måter å lage et kort på. Alle tre ender på samme sted, en liste
med trinn du kan lese, redigere og kjøre.

| Måte | Det du gjør | Bra for |
|---|---|---|
| Skriv trinnene | Du legger til trinnene ett for ett og sier med enkle ord hva hvert av dem gjør | Full kontroll |
| Beskriv det | Du skriver hele testen som en kort tekst; Claude finner ut trinnene | Et raskt første utkast |
| Ta det opp | Du gjør flyten selv i en nettleser eller på en enhet; hvert klikk eller trykk blir et trinn | Lange flyter, uten KI |

Lag et kort med **Nytt kort** eller **Ta opp en flyt** på Kort-siden.

Claude brukes bare når et trinn er nytt eller redigert. Den ser på siden én
gang, finner elementet trinnet mener og lagrer det i kortet. Etter det spilles
kortet av uten Claude, så kjøringer går raskt og koster ingenting.

### Plattformer

Kort-siden har en del per plattform: **Web**, **API**, **Android** og **iOS**.
Web-kort tester sider i en nettleser. API-kort kaller serveren bak appen: se
**API-kort** nedenfor. Android-kort tester en app på en telefon eller en
emulator, og iOS-kort på en iPhone-simulator: se **Android-kort** og
**iOS-kort** nedenfor. **Nytt kort** spør hvilken plattform det nye kortet er
for.

## Trinn {#steps}

Hvert trinn har en type. Typen avgjør hva trinnet kan gjøre, og om det trenger
Claude.

| Type | Hva den gjør | Eksempel | Bruker Claude |
|---|---|---|---|
| Naviger | Åpner en adresse | `open example.com/login` | Aldri |
| Handling | Klikker, skriver, velger, krysser av, trykker en tast, venter | `click Sign in` | Én gang |
| Sjekk | Sjekker noe på siden | `the title contains Welcome` | Én gang |
| Tilgjengelighet | Skanner siden for tilgjengelighetsproblemer | `page meets WCAG 2.2 AA` | Aldri |
| Hent ut | Lagrer en tabell, liste eller et skjema i en fil | `save every order to orders.csv` | Én gang |
| Forespørsel | Kaller API-et til en server | `GET /api/orders` | Aldri |

Et trinn er én instruksjon. "Logg inn som admin" er tre trinn: skriv navnet,
skriv passordet, klikk på knappen.

Et trinn som sier **Må kompileres** er nytt eller redigert: trykk **Compile &
run**, så kompilerer Claude det. Et trinn som sier **Kompilert** spilles av som
det er.

Under **Detaljer** kan du selv gi et trinn lokatoren, som alternativer. Et slikt
trinn bruker aldri Claude. Opptatte kort skrives på denne måten.

### Lagrede elementer

En lokator som mange trinn deler, lagres én gang, med et navn. **Lokatorer ›
Lagrede elementer** er biblioteket: et element har en lokator for **Web**,
**Android** og **iOS**, eller en **Felles** for hver plattform som ikke har sin
egen. Legg til et der, eller med **Lagre som et element** på et element valgt i
Inspector. Et trinn bruker det i alternativene sine som `element: its_name`, og
bruker aldri Claude. De samme trinnene kjører da på alle plattformer, og når
elementet endres i biblioteket, følger alle trinn som nevner det etter.

**Lokatorer › Hastighet** viser hvor lang tid hvert trinn brukte på å finne
elementet sitt i tidligere kjøringer: den vanlige tiden, den tregeste og
lokatoren som fant det, med det tregeste trinnet først. Tiden tar med ventingen
på en side som fortsatt laster.

### Inspector

For å finne en lokator uten å skrive den, trykk **Inspector** på Kort-siden.
Velg **En nettleser**, skriv en adresse og trykk **Åpne**: siden vises som et
bilde. Trykk på et element i det for å se hva det er, og lokatorene som finner
det og ingenting annet. Et trykk på en del av en knapp, en lenke eller et felt
velger den kontrollen, som er den som har test-id-en. **Legg til et kort** gjør
det til et trinn (et klikk, skrevet tekst eller en sjekk) i et kort du velger,
eller i et nytt som først åpner siden.
**Klikk på siden**, piltastene og skriving navigerer på nettstedet fra bildet;
**Nettleserøkt** åpner siden med en lagret profil, innlogget. **Ta tiden**
prøver hver lokator for det valgte elementet og viser hvor lang tid søket tok.
Den samme siden ser på skjermen til en Android-enhet eller en iOS-simulator.
**Ta et skjermbilde** og **Start opptak** tar vare på siden eller skjermen i
biblioteket Skjermklipp; en ekte iPhone fanges bare slik.

### Handlinger på selve nettleseren

Noen handlinger gjelder ikke et element: last siden på nytt, en hard omlasting
(uten nettleserens hurtigbuffer), slett informasjonskapslene, bytt
internettforbindelse, rull til toppen eller bunnen av siden. Legg til et
Handling-trinn, åpne **Detaljer** og velg en under **Ferdig handling**. Disse
bruker aldri Claude.

### API-kort

Et API-kort kaller serveren bak appen og sjekker det den svarer. Ingen
nettleser åpnes, og Claude brukes aldri. Velg **API** på Kort-siden og trykk
**Nytt kort**; gi det adressen til API-et, så et trinn kan oppgi en sti.

- **Et Forespørsel-trinn** sender én forespørsel. Skriv metoden og adressen som
  trinnets tekst, for eksempel `POST /api/login`. Under **Detaljer** finner du
  headerne, kroppen, statusen svaret må ha (tom: enhver status under 400
  består) og det som beholdes fra svaret.
- **Spørringsparametere** legges i *Spørringsverdier*, én per linje, for
  eksempel `genre = Jazz`. De legges til adressen etter spørsmålstegnet.
- **Et Sjekk-trinn** sjekker svaret på forespørselen før det: statusen, en
  header, kroppen eller et av feltene i den, formen, tiden det tok eller
  størrelsen. Et felt angis med plasseringen sin, som `user.name`,
  `items[0].id`, `items.length` (hvor mange elementer) eller `title.length`
  (hvor mange tegn).
- **Skjemaet for et svar.** Velg *Skjema (JSON Schema)* og lim inn et JSON
  Schema: det sier hvilke felt som må finnes, og av hvilken type. En kjøring
  nevner hvert sted der svaret avviker fra det.
- **Et datasett.** Et API-kort har datarader som alle andre kort. Bruk
  `{{column}}` i en adresse, en spørringsverdi, en kropp eller en forventet
  verdi, så kjører kortet én gang per rad.
- **Behold en verdi.** Under *Behold fra svaret* skriver du et navn og
  plasseringen til verdien, som `token = body.token`. Hvert senere trinn bruker
  den som `{{token}}`. En plassering er `status`, `time`, `url`,
  `header.<name>`, `cookie.<name>`, `body` eller `body.<field>`.

Kjøringssiden viser hver forespørsel med svaret sitt. Kortets hemmeligheter, en
beholdt verdi med et hemmelig navn (som `token`) og headere som `Authorization`
vises som prikker.

**API og nettleser i ett kort.** Legg til et Forespørsel-trinn i et webkort: det
kjører mot API-et. For å bruke det som ble beholdt på sidene, legg til et
Handling-trinn og velg en av disse under **Ferdig handling**; sett så ditt eget
navn og verdi i alternativene:

| Handling | Alternativer |
|---|---|
| Gi nettstedet en informasjonskapsel | `verb: set_cookie`, `value: session={{token}}` |
| Legg en oppføring i nettstedets lagring | `verb: set_storage` (eller `set_session_storage`), `value: token={{token}}` |
| Send en header med hver forespørsel fra nettleseren | `verb: set_header`, `value: Authorization=Bearer {{token}}` |

Et Sjekk-trinn i et webkort har en bryter, **Sjekk svaret på forespørselen før,
ikke siden**. I et API-kort oppgir et trinn i nettleseren det under **Kjører
på**. Innstillingene for et API-kort har ingenting om en nettleser før et av
trinnene kjører i en.

Seks eksempelkort viser alt dette. Navnene deres begynner med **Example: Record
shop API**: innlogging og en bestilling, skjemaet for svaret, tiden og
størrelsen på svaret, spørringsparametere, et datasett, og API-et sammen med
weben.

### Lasttester

Et API-kort kan kjøres av mange virtuelle brukere samtidig, for å se hvor raskt
serveren svarer under last og hvor den brister. Trykk **Sett opp** under
**Lasttest**, nederst på kortets side, og deretter **Kjør lasttest**.

- **Formen** sier hvordan brukerne kommer og går: holdt på det du forventer
  (*Last*), én bruker for å se at det virker (*Smoke*), mer enn det vanlige
  (*Stress*), en plutselig topp (*Spike*), i timevis (*Soak*), flere til noe
  brister (*Breakpoint*), eller dine egne faser (*Egendefinert*). Diagrammet
  viser kjøringen før den starter.
- **Terskler** avgjør om kjøringen består: tiden som 95 % av forespørslene må
  holde seg under, andelen som kan feile, eller antallet forespørsler per
  sekund som må nås. Velg en forespørsel under **Terskler for** for å gi den
  sine egne.
- **Mens den kjører**, viser siden brukerne, raten, tidene og feilene.
  **Stopp** avslutter kjøringen og beholder rapporten. Bare én lastkjøring går
  om gangen.
- **Rapporten** har tidene gjennom kjøringen, hver forespørsel for seg, og hva
  som gikk galt. De siste er listet opp under innstillingene.
- **Ytelse**, i menyen, viser alle lastkjøringer. Velg et kort der for å se
  hvordan tidene, feilene og raten har utviklet seg fra kjøring til kjøring. På
  en rapport markerer **Bruk som referanse** kjøringen som senere kjøringer
  måles mot, og **Sammenlign med** setter en annen kjøring ved siden av den.

En lastkjøring leser variablene til miljøet som er valgt i topplinjen. Den spør
først når miljøet heter `Production`, `prod` eller `live`: en lasttest gjør en
tjeneste tregere for dem som bruker den. Den samme kjøringen fra en terminal
eller i CI er `uv run sentinel load my-card`.

### Android-kort

Et Android-kort tester en app på en telefon, et nettbrett eller en emulator. Du
skriver det som et webkort: Handling- og Sjekk-trinn med enkle ord, som Claude
kompilerer én gang fra skjermen, eller med din egen lokator under **Detaljer**.

**Før den første kjøringen** (hvert installasjonstrinn står i **Gjør en Mac
klar for Android og iOS**):

1. Installer Appium og Android-driveren: `npm install -g appium`, deretter
   `appium driver install uiautomator2`.
2. Start en emulator (Android Studio › Device Manager), eller koble til en
   telefon med USB-feilsøking slått på. `adb devices` skal vise den.

En kjøring starter Appium selv når det ikke kjører. **Innstillinger ›
Telefoner, nettbrett og emulatorer** har adressen og enheten som brukes.

**Kortets app.** Velg **Android** på Kort-siden, trykk **Nytt kort** og oppgi
appens pakkenavn, som `com.example.shop`. Under **Kortinnstillinger** kan du
også oppgi en `.apk`-fil som installeres først, og la appens data slettes før
hver kjøring. Kjøringen åpner appen før det første trinnet.

**Det som er likt.** Klikke (et trykk), skrive, tømme, krysse av, velge, vente,
og sjekkene: synlig, aktivert, avkrysset, tekst, antall, verdi. Myke sjekker,
datarader, hemmeligheter og trinn som kanskje ikke har noe å gjøre, virker som
på en side.

**Det en app legger til.** Under **Ferdig handling**: trykk Tilbake-tasten,
sveip opp eller ned. Et Naviger-trinn som sier `open the app` åpner appen på
nytt fra start. Et element lenger ned i en lang liste nås ved å rulle av seg
selv.

**Slik finnes et element.** Med id-en (`test_id`), beskrivelsen for
skjermlesere (`label`), hva det er og hva det sier (`role`), teksten,
hintet i et tomt felt (`placeholder`) eller en XPath. CSS finner ingenting i en
app.

**Med API-et.** Legg til et Forespørsel-trinn i et Android-kort: det kjører mot
API-et, og det det beholder kan brukes i app-trinnene som `{{name}}`.

Tilgjengelighetsskanninger, lokaliseringssjekker, Hent ut-trinn og frie kort er
bare for webkort. **Example: Record shop app (Android)** installerer
demo-appen som følger med Sentinel og kjører mot den.

### iOS-kort

Et iOS-kort tester en app på en iPhone-simulator. Det skrives og kjøres som et
Android-kort.

**Før den første kjøringen:** en Mac med Xcode; Appium med iOS-driveren
(`appium driver install xcuitest`); og en simulator som kjører (Xcode ›
Open Developer Tool › Simulator). Den første kjøringen på en simulator tar noen
minutter, mens Appium bygger hjelperen som styrer den.

**Kortets app** angis med bundle-id-en. Under **Kortinnstillinger** kan du
oppgi en `.app`-mappe (eller en `.zip` av den) som installeres først.

**Det som endres.** En iPhone har ingen Tilbake-tast: *Trykk Tilbake-tasten*
trykker på tilbakeknappen på skjermen. Et element finnes med
tilgjengelighetsidentifikatoren (`test_id`), tilgjengelighetsetiketten
(`label`), hva det er og hva det sier (`role`), teksten, eksempelteksten i et
felt eller en XPath.

**Example: Record shop app (iOS)** installerer demo-appen på simulatoren som
kjører, og kjører de samme trinnene som Android-eksempelet.

### Enheter

**Enheter**-siden viser hver Android-emulator og iOS-simulator på denne
datamaskinen, og tilkoblede Android-telefoner, de som kjører først.

Android og iOS har hver sin fane, og siden åpner den som var åpen sist.

- **Start** slår på en enhet. Pilen ved siden av starter den uten vindu.
  **Stopp** slår den av.
  Til den er av, vises den som **Stopper**.
- **Bruk for kjøringer** lar kjøringene for den plattformen bruke enheten. En
  kjøring starter enheten den nevner når den er av, og lar den stå på.
- Når ingen enhet er valgt, bruker en kjøring den som kjører.

**Testfordeling**, i menyen, kjører kort på enhetene og nettleserne du velger,
samtidig. **Etter hverandre** kjører hvert kort på hver enhet, den ene etter
den andre; **Parallelt** kjører hvert kort på hver enhet, alle samtidig;
**Fordelt** deler kortene mellom enhetene, så hvert kort kjøres én gang og
kjøringen blir ferdig før. **Vis planen** sier hvilken enhet som ville kjørt
hvilket kort. Bare kortene for de valgte plattformene kjører; velg **API** for
API-kortene. Siden til et kort gjør det samme for det kortet: pilen ved siden
av **Kjør** tilbyr **På flere enheter eller nettlesere…**.

Fra kommandolinjen: `sentinel devices`, `sentinel devices start <name>` og
`sentinel devices stop <name>`.

**Loggen til en enhet.** Loggknappen på raden til en enhet som kjører, viser
direkte det enheten og appene skriver: filtrer på app, på hvor alvorlig linjen
er og på ord, sett den på pause, og lagre det som vises i en fil. En kjøring på
en enhet beholder loggen til appen, og kjøringssiden lenker til den.

**Nettverksloggen.** **Nettverkslogg** på Enheter-siden viser hva en enhet ber
om fra internett og hva som kommer tilbake, lest av en proxy på denne
datamaskinen. Den trenger mitmproxy: `uv add "shirdal-sentinel[network]"` eller
`brew install mitmproxy`. **Les nettverket** peker en Android-enhet mot proxyen,
og **Stol på sertifikatet** lar sikre forespørsler leses: med én gang på en
iOS-simulator og en emulator uten Play Store, for hånd på alle andre
Android-enheter, der siden sier hva du skal trykke på. Chrome leser bare et
sertifikat installert for hånd: menyen ved knappen installerer det slik på
enhver Android-enhet. Forespørsler fra en app som ikke stoler på sertifikatet,
vises som "ikke lest". Filtrer på server,
metode, svar og ord; trykk på en rad for å se hele utvekslingen; **Lagre** gir
deg en HAR-fil. Å stoppe proxyen slipper alle enhetene. En iOS-simulator bruker
proxy-innstillingen til selve Macen, som Sentinel ikke endrer, og en iPhone
settes opp for hånd: **Slik leser du den** lister trinnene. I en terminal:
`sentinel network <device>`. En kjøring på en Android-enhet beholder
nettverksloggen sin når **Innstillinger › Bevis** sier det.

**Appdata.** Dataknappen på raden til en enhet som kjører, viser det en app
lagrer på den. Velg appen: databasene kommer først, så innstillingene, så de
andre filene. En database viser tabellene sine; trykk på en, eller skriv en
spørring i SQL og trykk **Kjør** (Ctrl+Enter). **Fortsett å se** kopierer filen
på nytt hvert femte sekund og kjører den samme spørringen, så du ser hva appen
skriver mens du bruker den. Bare en kopi leses, og en spørring som ville endret
databasen, avvises. Alle apper kan leses på en Android-emulator uten Play Store
og på en iOS-simulator; på alle andre Android-enheter, apper bygget for
feilsøking. I en terminal: `sentinel appdata --app <id>`.

**Inspector.** Inspector-knappen på raden til en enhet som kjører, viser
skjermen som et bilde. Trykk på et element: siden viser hva enheten sier om
det, og lokatorene som finner det og ingenting annet, i den rekkefølgen et kort
prøver dem. **Legg til et kort** gjør det til et trinn (et trykk, skrevet tekst
eller en sjekk) som aldri bruker Claude; kopieringsknappen kopierer en lokator
til alternativene for et trinn. **Trykk på skjermen**, piltastene, og Tilbake,
Hjem og Enter navigerer i appen fra siden. Et kort som kjører på enheten, tar
over: trykk **Se igjen** etterpå. Den samme siden ser på en side i en
nettleser: se **Inspector** under **Trinn**.

**Ekte enheter** vises først, med hvordan hver av dem nås og hva den fortsatt
mangler.

- **En Android-telefon med kabel:** slå på USB-feilsøking, koble den til og si
  ja på telefonen når den spør om denne datamaskinen.
- **En Android-telefon over nettverket:** åpne **Koble til en Android-telefon
  over nettverket**. Slå på trådløs feilsøking på telefonen, par den med
  adressen og de seks sifrene telefonen viser, og koble deretter til adressen
  øverst på den skjermen. En telefon med kabel kan også gå over til Wi-Fi med
  **Bruk over Wi-Fi**.
- **En ekte iPhone** vises så snart den er koblet til og stoler på denne
  datamaskinen. For å kjøre et kort på den, slå på utviklermodus på telefonen
  og oppgi Apple-utviklerteamet ditt under **Innstillinger › Telefoner,
  nettbrett og emulatorer**.

### Venting

| Type | Hva det er | Hvor |
|---|---|---|
| Implisitt venting | Hvor lenge hvert trinn venter på elementet sitt, og hver sjekk på å bli oppfylt | Innstillinger, eller en egen tid for kortet i Kortinnstillinger |
| Eksplisitt venting | En tid bare for ett trinn, lengre eller kortere | Detaljene til trinnet |
| Vent til | En handling som venter til et element er synlig, skjult, aktivert eller deaktivert | Skriv den som et trinn: `wait until the spinner is gone` |
| Fast venting | En pause på så mange sekunder | En ferdig handling. Bruk den sist: enten er den for kort, eller den kaster bort tid |

En sjekk venter allerede til den er oppfylt, så "vent til siden sier Lagret" er
rett og slett et Sjekk-trinn.

### Harde og myke sjekker

Et Sjekk- eller Tilgjengelighet-trinn er en sjekk. Når en sjekk feiler, kan
kjøringen gjøre to ting:

| Type | Når den feiler | Bruk den for |
|---|---|---|
| Hard sjekk (standard) | De neste trinnene hoppes over | Noe resten avhenger av: riktig side åpnet seg, innloggingen virket |
| Myk sjekk | Feilen noteres, og kjøringen fortsetter | Ting som kan være feil hver for seg: en etikett, en tittel, en pris |

Kortet feiler i begge tilfeller. Forskjellen er hvor mye én kjøring forteller
deg: med myke sjekker ser du alle feil tekster samtidig, ikke bare den første.

Gjør en sjekk myk under **Detaljer**. Bare en sjekk kan være myk: når en
Handling feiler, er ikke siden der neste trinn venter den. En sjekk som ikke
kunne kjøre i det hele tatt, for eksempel fordi den aldri ble kompilert, stopper
kjøringen selv om den er myk.

## Ta opp en flyt {#record-a-flow}

Opptak gjør det du gjør i en nettleser, om til et kort.

1. Trykk **Ta opp en flyt** på Kort-siden.
2. Gi kortet et navn og startadressen. Velg en lagret profil hvis nettstedet
   krever at du er logget inn.
3. Et nettleservindu åpnes, med opptaksvinduet ved siden av. Gjør flyten.
4. For å sjekke noe, bruk den lille verktøylinjen øverst på siden: den kan
   sjekke at et element er synlig, hvilken tekst det viser eller hvilken verdi
   det har. Velg verktøyet, og klikk så på elementet.
5. Lukk nettleservinduet. Det nye kortet åpnes her med ett trinn per handling.

Det du bør vite:

- **Ingen KI brukes.** Hvert opptatt trinn har sin egen lokator, så kortet
  kjører med én gang med **Kjør**.
- **Skrevet tekst lagres slik du skrev den.** Et passord skrevet i et felt kalt
  "password" lagres ikke: trinnet får `{{password}}`, og kortet en hemmelighet
  med det navnet. Sett variabelen før du kjører kortet: se **Hemmeligheter**
  nedenfor.
- **Én fane.** Det du gjør i en annen fane eller et annet vindu, utelates, og
  kortets beskrivelse sier fra om det.
- **Les trinnene én gang.** En opptatt lokator er det opptakeren så. Hvis et
  trinn nevner noe som endrer seg, som en rad med dagens dato, rediger det
  trinnet eller la Claude kompilere det i stedet.

Fra kommandolinjen: `uv run sentinel record "My flow" --url example.com`.

**I en app.** En flyt i en Android- eller iOS-app tas opp i Inspector. Åpne
appen på enheten, åpne Inspector for den og trykk **Ta opp en flyt**: appen
åpnes på nytt fra start, og hvert trykk på bildet, skrevet tekst, sveip og
tastetrykk blir et trinn, vist ved siden av bildet. Velg et element og trykk
**Legg til i opptaket** for en sjekk. **Stopp og lagre** gjør dem til et nytt
kort. Bare det du gjør fra siden noteres, ikke det du gjør på selve enheten.

## Datarader {#data-rows}

Skriv et navn i doble krøllparenteser i et trinn, som `search for {{product}}`,
så vises en tabell på kortet. Kortet kjører da én gang per rad, med radens
verdi i stedet for navnet.

- En rad som feiler, stopper ikke radene etter den.
- **Kjør radene som feilet sist** kjører bare de radene på nytt.
- Et trinn med tom verdi i en rad hoppes over i den raden.
- En sjekk merket `skip_rest: true` hopper over resten av en rad når den er
  oppfylt. Bruk den for "dette er allerede gjort", så raden hoppes over i
  stedet for å feile.

## Hemmeligheter {#secrets}

Det som endrer seg fra ett miljø til et annet, skrives ikke i et kort: appens
adresse, en konto, et passord. Kortet bare nevner det, og verdien leses når
kortet kjører.

1. Åpne **Kortinnstillinger** og finn **Hemmeligheter og variabler**.
2. Gi den et navn, som `password`, og oppgi hvilken variabel som holder den,
   som `SHOP_PASSWORD`. La variabelen stå tom, så tar den navnet fra kortet.
3. Slå på **Hemmelig** for et passord eller en nøkkel: kjøringer viser da
   prikker i stedet. Den er av til å begynne med, og slår seg på av seg selv
   for et navn som `password`.
4. Bruk navnet i et trinn: `type {{password}} into Password`.

### Ett kort, mange miljøer

Det samme kortet kjører mot et hvilket som helst miljø. Topplinjen viser miljøet
som er i bruk; velg et annet der, så leser neste kjøring verdiene derfra. På
kommandolinjen er det `uv run sentinel run --env UAT`.

En verdi letes etter på disse stedene, og det første som har den, vinner:

| Rekkefølge | Hvor | Bra for |
|---|---|---|
| 1 | Skallet: `UAT__SHOP_URL`, deretter `SHOP_URL` | CI, og én kjøring med en annen verdi |
| 2 | `.env`-filen med miljøets prefiks: `UAT__SHOP_URL=...` | Verdier per miljø, lagret i en fil |
| 3 | **Testdata**, fanen **Variabler**, miljøet i bruk: din egen verdi, deretter den permanente | Verdier lagret i denne webappen |
| 4 | `.env`-filen uten prefiks: `SHOP_URL=...` | Det som er likt i alle miljøer |

Prefikset er miljøets navn med store bokstaver, med `_` for alt som ikke er en
bokstav eller et siffer, og to `_` etter: `UAT__`, `PRE_PROD__`. Listen
**Hemmeligheter og variabler** sier for hvert navn hvor verdien ble funnet. Hver
kjøring noterer miljøet sitt, og kjøringssiden viser det.

Det som skjer med verdien:

- Den settes inn i trinnet bare i det øyeblikket trinnet kjører. Den lagres ikke
  i kortet og sendes ikke til Claude.
- Resultatene, terminalen og kjøringshistorikken viser `••••••` i stedet.
- Et kort der en hemmelighet mangler verdi, starter ikke. Kjøringen sier hvilken
  variabel som mangler. Listen **Hemmeligheter** viser **Satt** eller **Ikke
  satt** for hver, og hvor verdien ble funnet.
- Skjermbilder og videoer viser det siden viser. Et passordfelt viser prikker,
  men en hemmelighet skrevet i et vanlig felt kan leses i dem.

Hvis et kort tidligere hadde et passord i dataradene sine, legg til
hemmeligheten og trykk **Fjern datakolonnen**. `sentinel check` advarer om et
kort som fortsatt har begge.

### Variabler per miljø

**Testdata › Variabler** holder verdiene kortene dine trenger, ett sett per
miljø.

- **Miljøer.** Velg et fra listen eller skriv et eget navn. Hvert navn i listen
  er et eget miljø: Staging er ikke Pre-prod, og UAT er ikke Validation. Listen
  er en innstilling: **Innstillinger › Miljøer** holder den, ett navn per linje,
  og den starter med en standardliste på 21. Bytt den ut med prosjektets egne
  miljøer.
- **Standardmiljøet** er det kjøringer leser. **Bruk som standard** endrer det.
  En kjøring kan lese et annet: `uv run sentinel run --env UAT`, eller sett
  `SENTINEL_ENV=UAT`.
- **Variabler.** Hver har et navn, en verdi og en **Hemmelig**-bryter. En
  hemmelighet lagres kryptert, vises aldri igjen og skjules i kjøringer. Slå den
  av for en verdi som kan sees, som en adresse: kjøringer viser den da.
- **Personlig eller permanent.** En variabel lagres bare på denne datamaskinen,
  til du slår på **Permanent**. En permanent variabel lagres i
  `cards/variables.yaml`, som du committer, så alle som har prosjektet, har den.
  Bruk den for det hele teamet trenger og kan se, som adressen til hvert miljø.
  En hemmelighet kan aldri være permanent. Din egen verdi med samme navn brukes
  på datamaskinen din i stedet for den permanente.
- **Import og eksport.** **Importer CSV** tar en fil med kolonnene
  `environment`, `name`, `value`, `secret` og `permanent`; **Eksempelfil** laster
  ned en å begynne med. **Eksporter CSV** skriver alle miljøer til en slik fil.
  Hemmelige verdier utelates med mindre du velger **Med hemmelige verdier**; den
  filen inneholder dem i klartekst, så gi den videre på en trygg måte og slett
  den.
- **Hvor de personlige variablene lagres.** I `.sentinel/variables.json`, bare
  på denne datamaskinen.
  Nøkkelen som åpner hemmelighetene, ligger i `~/.sentinel/keys/`, utenfor
  prosjektet, så en kopi av prosjektmappen tar den ikke med. Uten nøkkelen kan en
  hemmelighet ikke leses og må lagres på nytt. `SENTINEL_KEY` kan holde nøkkelen
  i stedet for filen.

## Tilgjengelighet {#accessibility}

Sentinel sjekker tilgjengelighet med axe-core, en regelmotor som kjører inne på
siden. Den trenger ingen KI.

### De tre nivåene

Reglene kommer fra WCAG, standarden for tilgjengelige nettsider. WCAG har tre
nivåer. Hvert nivå inkluderer nivåene under.

| Nivå | Hva det betyr | Eksempler på det som kreves |
|---|---|---|
| A | Minimum. Uten det kan noen ikke bruke siden i det hele tatt | Bilder har et tekstalternativ; alt virker med tastaturet; skjemafelt har en etikett |
| AA | Det de fleste lover og kontrakter krever. Det vanlige målet | Teksten har nok kontrast (4,5 til 1); fokus er synlig; siden virker med 200 % zoom |
| AAA | Det strengeste nivået. Kreves sjelden for et helt nettsted | Mer kontrast (7 til 1); formålet med en lenke er klart ut fra teksten alene |

WCAG har også versjoner: 2.0, 2.1 og 2.2. En nyere versjon beholder de eldre
reglene og legger til noen. Så "WCAG 2.1 AA" betyr alle A- og AA-reglene fra 2.0
og 2.1.

Hvis du ikke vet hva du skal velge, bruk **WCAG 2.1 AA** eller **WCAG 2.2 AA**.

### To måter å sjekke på

**1. Et Tilgjengelighet-trinn.** Legg det til der siden skal skannes, for
eksempel rett etter at betalingsskjemaet åpnes. Velg standard og nivå under
trinnets **Detaljer**, eller si det i trinnets tekst: `page meets WCAG 2.2 AAA`.
Du kan også begrense skanningen til en del av siden med et `scope`-alternativ.

**2. Mens kortet kjører.** Åpne **Kortinnstillinger** og slå på **Sjekk
tilgjengelighet mens kortet kjører**. Hver kjøring skanner da også sidene kortet
besøker, uten ekstra trinn. Du velger:

- **Standard og nivå**: A, AA eller AAA fra WCAG 2.0, 2.1 eller 2.2.
- **Kortet feiler på**: ethvert problem, eller bare problemer av en viss
  alvorlighet, eller aldri (problemer rapporteres da bare).
- **Skann**: hver ny side eller skjerm, eller etter hvert trinn som handler. En
  side regnes som ny når adressen, tittelen eller overskriftene har endret seg,
  så skjermer i en app som beholder én adresse, blir også funnet. Det andre
  valget finner også problemer i dialoger og menyer, og tar lengre tid.

Et problem funnet slik får kortet til å feile, men trinnene fortsetter til
slutten. Hvert problem rapporteres én gang per kjøring, selv om siden besøkes
igjen for hver datarad. I rapporten er disse skanningene merket med et
plusstegn.

For å skanne med et hvilket som helst kort uten å endre det, fra
kommandolinjen: `uv run sentinel run my-card --accessibility wcag22aa`.

### Skanne én side

For å sjekke én side uten å skrive et kort, åpne **Tilgjengelighet** under
**Sjekker** i menyen. Skriv adressen til siden, velg en **Nettleserøkt** og en
**Standard og nivå**, og trykk **Sjekk siden**. En lagret profil når en side
bak en innlogging. Problemene listes som i rapporten fra en kjøring, og
**Behold som kort** lagrer sjekken som et kort, for å kjøre den igjen eller i
CI.

### Alvorlighet

Hvert problem har en alvorlighet: mindre, moderat, alvorlig eller kritisk.
Nivået sier hvilke regler som sjekkes; alvorligheten sier hvor ille det er å
bryte en regel. "Feiler på: alvorlig eller verre" rapporterer fortsatt de mindre
problemene, men feiler ikke på dem.

### Det en skanning ikke kan fortelle deg

- **En bestått skanning er ikke et sertifikat.** Et verktøy kan finne en
  manglende etikett eller lav kontrast. Det kan ikke vurdere om teksten til et
  bilde er en god beskrivelse, om rekkefølgen gir mening eller om en video har
  teksting. Det trenger en person.
- **De fleste reglene er på nivå A.** Skanneren som følger med Sentinel, har
  rundt 60 regler for nivå A, 7 for AA og 3 for AAA. Så en AAA-skanning sjekker
  bare en liten del av det AAA krever.
- **Bare det som er på skjermen, skannes.** En lukket dialog eller en meny som
  ikke er åpen, sjekkes ikke. Åpne den først med et trinn.

## Lokalisering {#localization}

Et kort kan kjøre én gang per språk, med hver side sjekket på hvert av dem. Som
tilgjengelighetsskanninger trenger det ingen egne trinn og ingen KI.

### Slik setter du det opp

Åpne **Kortinnstillinger** og slå på **Sjekk lokalisering**. Oppgi deretter:

- **Språk.** Legg til hvert av dem fra listen. Et språk har to deler:

  | Del | Eksempel | Hva den er til |
  |---|---|---|
  | Kode | `de-DE` | Slik kjenner nettlesere språket. Det blir nettleserens eget språk i den kjøringen og sier hvordan datoer og tall skal se ut |
  | Verdi i appen | `de_DE` | Det appen som testes, selv skriver for det språket. Det er dette som settes i appens språkinnstilling |

  **Verdiformat** skriver verdien for hvert språk på én måte: `de_DE`, `de`
  eller `de-DE`. En enkelt verdi som avviker, som `no_NO`, kan rettes i
  feltet sitt. Et språk som ikke er i listen, kan legges til ved å skrive
  koden.

  Det **første språket er referansen**: de andre sammenlignes med det, så sett
  språket appen ble skrevet på, først. Pilen flytter et språk opp.

  Et trinn kan bruke koden som `{{language}}` og verdien som
  `{{language_key}}`, for eksempel for å velge språket i en meny.

- **Hvor appen oppbevarer språket sitt**, og under hvilket navn:

  | Hvor | Eksempelnavn | Merknad |
  |---|---|---|
  | Nettleserlagring | `i18nextLng` | Kryss av for "lagret i anførselstegn" hvis verdien vises med anførselstegn i nettleserens utviklerverktøy |
  | En informasjonskapsel | `django_language` | Sendes med den aller første forespørselen, så et nettsted som velger språket sitt på serveren, ser den |
  | En parameter i adressen | `lang` | Legges til adressen i hvert Naviger-trinn |
  | Ingenting annet | | Appen følger nettleserens språk |

  For å finne ut hva en app bruker, bytt språket for hånd og se i nettleserens
  utviklerverktøy, under Application: Local storage og Cookies.

- **Tekster som ikke trenger oversettelse**, én per linje: merkenavn og
  produktnavn.

Hvert språk kjører i en ny nettleser, så ingenting fra det forrige språket blir
igjen, som en innlogging.

### Sjekke én side

For å sjekke én side uten å skrive et kort, åpne **Lokalisering** under
**Sjekker** i menyen. Skriv adressen til siden, velg **Hovedspråk**, språket
siden ble skrevet på, og ett eller flere **Målspråk**, og si
**Hvor appen oppbevarer språket sitt** som over. **Sjekk siden** åpner siden
på hvert språk, hver gang i en ny nettleser, og lister problemene språk for
språk. **Behold som kort** lagrer sjekken som et kort.

### De tre nivåene

| Nivå | Hva som rapporteres |
|---|---|
| Uoversatt | En tekst som leses likt som på det første språket. En oversettelsesnøkkel vist i stedet for en tekst, som `order.state.label` |
| Innhold | En plassholder som ikke ble fylt ut, som `{{name}}`. Ødelagte tegn. HTML vist som tekst. En knapp, en etikett eller en tittel som er kuttet. En side som oppgir et annet språk enn sitt eget |
| Format | En dato, et klokkeslett eller et tall som ikke er skrevet slik språket gjør: `03/07/2026` eller `1,234.50` på en tysk side, `2:05 PM` der 24-timersklokken brukes |

Du velger hvilke nivåer som sjekkes, og om et problem får kortet til å feile
eller bare rapporteres. Hvert problem rapporteres én gang per språk. I rapporten
er disse sjekkene merket med et plusstegn, under en overskrift for hvert språk.

Hvordan et språk skriver datoer og tall, kommer fra nettleserens egne
språkdata, ikke fra en liste i Sentinel.

### Trinn som sammenligner tekst

En sjekk som "siden sier Sign in to your account" har den forventede teksten
skrevet på det første språket. På de andre språkene ville den feilet, fordi
siden da sier noe annet. Så på et annet språk:

- **En tekstsjekk krever bare at det finnes en tekst.** Dette gjelder sjekker av
  teksten i et element, av hver tekst i en liste og av sidens tittel. Trinnet
  består og forteller deg hva det leste: `In de-DE this reads "Melden Sie
  sich bei Ihrem Konto an"`. Om den teksten ble oversatt, er det
  lokaliseringssjekken som rapporterer.
- **Alt annet sammenlignes som vanlig:** feltverdier, antall, attributter,
  adresser, om noe er synlig eller aktivert, koder og tall, og enhver forventet
  tekst som kommer fra en datarad.
- **For også å sammenligne teksten**, gi trinnet teksten for et språk i
  `expected_in` i alternativene. `de` gjelder all tysk, `de-CH` bare tysk i
  Sveits:

  ```yaml
  check: text
  expected: Sign in to your account
  expected_in:
    de: Melden Sie sich bei Ihrem Konto an
    es: Inicia sesión en tu cuenta
  ```

Gjør disse tekstsjekkene **myke**, så en feil tekst på ett språk ikke hopper over
sjekkene etter den.

Et trinn som **finner** elementet sitt via teksten, som "knappen som heter
Login", kan ikke finne det på et annet språk. Gi slike trinn en lokator som ikke
avhenger av språket, som en test-id.

### Det en sjekk ikke kan fortelle deg

- **Om en oversettelse er god.** Den finner uoversatt tekst og ødelagt tekst.
  Den kan ikke skille en feil eller klønete oversettelse fra en riktig: det
  trenger en person som leser språket.
- **Ord som kan være like.** "Email" eller "Status" kan være like på to språk og
  rapporteres da som uoversatt. Legg slike ord til tekstene som ikke trenger
  oversettelse.
- **Data.** Teksten i tabellceller regnes som data, som et navn, og rapporteres
  ikke som uoversatt. Datoene og tallene i dem sjekkes likevel.
- **Tall som kan leses på to måter.** `1.234` er tusen på tysk og en brøk på
  engelsk, så det lates være.
- **Bare det som er på skjermen.** En lukket dialog eller meny sjekkes ikke.

Prøv det på kortet **Example: Localization demo**: den tyske siden har én feil
av hver type.

## Kjøre et kort {#running-a-card}

- **Kjør** spiller av de kompilerte trinnene. Den bruker aldri Claude.
- **Compile & run** lar Claude kompilere nye eller redigerte trinn, og kjører så
  kortet.
- **Pause** venter før neste trinn og holder nettleseren åpen. **Stopp** avslutter
  kjøringen etter det gjeldende trinnet og beholder rapporten.
- Menyen ved knappene kan la Claude reparere ødelagte lokatorer, starte på en
  valgt rad eller kjøre radene som feilet, på nytt.

Når en side har endret seg og elementet til et trinn finnes med en
reservelokator, består kjøringen likevel, og de rettede lokatorene venter på
godkjenningen din på Lokatorer-siden.

## Resultater {#results}

- **Kjøringer** viser alle kjøringer. Åpne en for å se hvert trinn, meldingen,
  et skjermbilde av en feil og, hvis det er slått på, en video av nettleseren
  eller enhetens skjerm.
- **Logger.** En kjøring kan beholde nettverksloggen til nettleseren (en
  HAR-fil), det sidene skrev i konsollen, nettverksloggen til en Android-enhet og
  appens logg. Slå dem på under **Innstillinger › Bevis**, eller velg for én
  kjøring med **Lagre** ved kjøreknappene til et kort. De er lenket fra
  kjøringssiden, med kortets hemmeligheter skrevet som prikker.
- **Dashbord** viser andelen beståtte, trege eller ustabile kort, trinnene som
  feiler oftest og tilgjengelighetsreglene som brytes oftest.
- Filer lagret av Hent ut-trinn er lenket fra trinnet som lagret dem.

## Skjermklipp {#screen-captures}

**Skjermklipp**, under **Resultater** i menyen, tar skjermbilder og
skjermopptak og tar vare på dem i et bibliotek.

- **Skjerm** fanger hele skjermen, et vindu eller en fane: nettleseren spør
  hvilken. Det virker når Sentinel er åpent på `http://127.0.0.1` eller
  `http://localhost`. **Ta opp lyden også** tar med lyden fra fanen eller
  datamaskinen.
- **Nettside** åpner en adresse i et eget nettleservindu, i nettleseren et
  kort kjører i. Bruk siden der, og ta så et skjermbilde eller ta den opp.
- **Android** og **iOS-simulator** fanger en enhet som kjører: start den først
  på siden Enheter. En ekte iPhone fanges fra Inspector.
- Et klipp heter `image` eller `video`, tiden på sekundet og så enheten og
  systemet, nettleseren og versjonen, eller datamaskinens system for skjermen:
  `image-2026-12-06_15-30-45-Pixel-9-Android-16.png`.
- **Bibliotek** viser hvert klipp, det nyeste først, til å åpne, laste ned
  eller slette.
- **Rediger**, ved et bilde i biblioteket, tegner piler, rammer, sirkler,
  pennestreker, merking, notater, nummererte trinn og ikoner på det, og svarte
  bokser over private opplysninger. **Lagre** tar vare på et nytt bilde med
  `-edited` i navnet; originalen blir som den var, og formene kan flyttes
  igjen senere.
- **Klipp**, ved en video i biblioteket, korter ned begynnelsen og slutten og
  tar ut deler av den, med eller uten lyd. **Lagre** tar vare på en ny video
  med `-edited` i navnet; originalen blir som den var.
- En hurtigtast tar et skjermbilde fra en hvilken som helst side i Sentinel:
  angi den under **Innstillinger › Skjermklipp**, trykk den, og dra deretter
  over området du vil beholde, eller trykk `Enter` for å beholde hele bildet.
- **Innstillinger › Skjermklipp** velger mappen, `.sentinel/captures` i
  starten, og formatene: PNG, JPEG eller WebP for bilder, og MP4, WebM eller
  GIF for videoer.

## Nettlesere, enheter og økter {#browsers-devices-and-sessions}

**Nettleser.** Chrome, Edge, Firefox, Chromium og motoren til Safari (WebKit).
Prosjektets nettleser velges på Innstillinger-siden; et kort kan ha sin egen i
Kortinnstillinger. Chrome og Edge er de som er installert på datamaskinen din, i
den installerte versjonen. Beta-, Dev- og Canary-versjonene deres kan også
velges når de er installert. System-siden viser hver versjon, under **Web** i
Helsesjekk for plattformene.

**Enhet.** Tre skrivebordsstørrelser, 41 telefoner og 6 nettbrett. En telefon
eller et nettbrett får også sin user agent, pikseltetthet og berøringsinndata.
Igjen, per prosjekt i Innstillinger eller per kort.

**Tilkobling.** Sterk, middels, svak eller frakoblet, for prosjektet, for et
kort, eller endret av et trinn midt i et kort. Å sette ned farten på
tilkoblingen virker bare i Chrome, Edge og Chromium; frakoblet virker i alle.

**User agent.** Det nettleseren sier til et nettsted at den er, kan erstattes,
for prosjektet eller for et kort.

**Økt.** Et kort kjører i en **ren økt** (ingenting huskes) eller i en **lagret
profil**. En profil beholder informasjonskapsler og innlogginger mellom
kjøringer: lag den på Profiler-siden, logg inn for hånd én gang, lukk vinduet,
og velg så profilen i kortinnstillingene.

Hvert kort avgjør også om vinduet er synlig og om en video lagres. Et kort
sjekket på flere språk lagrer én video per språk. Et Android- eller iOS-kort
lagrer en video av enhetens skjerm: fra en kjøring på over tre minutter på
Android, i deler.

## Gjør en Mac klar for Android og iOS {#setting-up-a-mac-for-android-and-ios}

Web- og API-kort trenger ikke noe mer enn Sentinel og en nettleser. Android- og
iOS-kort styrer en enhet gjennom Appium, som trenger verktøyene nedenfor.
Installer dem én gang. Kommandoene bruker Homebrew (brew.sh): installer det
først hvis `brew` mangler.

Etter hvert trinn sier **Helsesjekk for plattformene** på System-siden, eller
`uv run sentinel health`, hva som er på plass og hva som fortsatt mangler.

### For begge: Node.js og Appium

```bash
brew install node          # brings npm, which installs Appium
npm install -g appium
```

En kjøring starter Appium selv, og stopper det igjen, så det er ingenting som
må holdes i gang.

### Android

1. **Android Studio**, som har med seg Android SDK, `adb` og emulatoren:

   ```bash
   brew install --cask android-studio
   ```

   Åpne det én gang og la oppsettsveiviseren bli ferdig: den legger SDK-en i
   `~/Library/Android/sdk`.
2. **SDK-verktøyene.** I Android Studio: Settings, Languages & Frameworks,
   Android SDK, SDK Tools. Kryss av for **Android SDK Build-Tools**, **Android
   SDK Platform-Tools** og **Android Emulator**, og bruk endringene.
3. **Si hvor SDK-en er.** Appium ser etter den i `ANDROID_HOME`. Legg disse
   linjene til i `~/.zshrc`:

   ```bash
   export ANDROID_HOME="$HOME/Library/Android/sdk"
   export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
   ```

   Den andre linjen er for deg: med den virker `adb devices` i en terminal.
4. **Java.** Appium trenger en Java i `JAVA_HOME`. Android Studio har med seg
   en; helsesjekken finner den og gir linjen `export JAVA_HOME=...` som du kan
   kopiere til `~/.zshrc`. Uten den fra Android Studio:

   ```bash
   brew install openjdk@17
   export JAVA_HOME="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
   ```
5. **Appiums Android-driver:**

   ```bash
   appium driver install uiautomator2
   ```
6. **En enhet.** En emulator: Android Studio, Device Manager, plusstegnet. Et
   systembilde uten Play Store ("Google APIs") lar Sentinel lese dataene og
   nettverket til enhver app. Eller en telefon: slå på USB-feilsøking under
   Utvikleralternativer og koble den til.

### iOS

iOS-apper testes bare på en Mac: Xcode kjører ingen andre steder.

1. **Xcode**, fra App Store. Åpne det én gang, og la det så bli ferdig fra en
   terminal:

   ```bash
   sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
   sudo xcodebuild -license accept
   sudo xcodebuild -runFirstLaunch
   ```
2. **En iOS-simulatorkjøretid:** Xcode, Settings, Components, eller

   ```bash
   xcodebuild -downloadPlatform iOS
   ```
3. **Appiums iOS-driver:**

   ```bash
   appium driver install xcuitest
   ```
4. **En enhet.** Kjøretiden har med seg simulatorer: start en på Enheter-siden.
   Den første kjøringen på en simulator tar noen minutter, mens Appium bygger
   hjelpeappen som styrer den. En ekte iPhone trenger også Apple-utviklerteamet
   ditt: se **Enheter** ovenfor.

### For loggene

| For | Installer |
|---|---|
| Nettverksloggen til en enhet | `brew install mitmproxy`, eller `uv add "shirdal-sentinel[network]"` ved siden av Sentinel |
| Loggen til en ekte iPhone | `brew install libimobiledevice` |

Loggen til en Android-enhet og en simulator, en video av enhetens skjerm, og
nettverksloggen og konsollen til en nettleser trenger ikke noe mer.

### Sjekk det

Start Sentinel fra en ny terminal, så den ser linjene som ble lagt til i
`~/.zshrc`, og se på helsesjekken:

```bash
uv run sentinel health            # everything
uv run sentinel health android    # one platform; ends with 1 while something is missing
```

Hver plattform skal si **Klar**. Start så en enhet på Enheter-siden og kjør
**Example: Record shop app (Android)** eller **(iOS)**: den installerer
demo-appen som følger med Sentinel og kjører mot den.

## Verktøy {#tools}

- **Meny**, ved kanten av hver side, samler sidene i grupper: **Bygg** for
  kortene og det de bruker, **Kjør** for enhetene og **Testfordeling**,
  **Sjekker** for tilgjengelighet og lokalisering av én side, og
  **Resultater** for kjøringene, dashbordet og skjermklippene. **Veiledning**,
  **Innstillinger** og **System** står nederst. I et smalt vindu legger den
  seg bort, og menyknappen i den øverste linjen åpner den.
- **Testdata** har to faner. **Variabler** holder verdier per miljø, med
  hemmelighetene kryptert: se **Hemmeligheter**. **Oppdiktet person** finner på
  en person for å fylle ut skjemaer: navn, telefon, adresse, postnummer, e-post,
  fødselsdato og mer, slik det valgte landet skriver dem, hver med en
  Kopier-knapp.
- **Søk**, i topplinjen, søker i kortene, denne veiledningen, appens sider og
  profilene.
- **Innstillinger › Utseende** velger språket for webappen og for denne
  veiledningen, blant tretten. Det velger også et tema: **Shirdal**, gull på
  svart som logoen, eller Indigo, Ocean, Plum eller Slate. Hvert har en lys og en
  mørk side, som byttes med bryteren i topplinjen. Valget lagres for nettleseren
  din. **Farger for fargeblinde**, på samme sted, viser bestått i blått og feilet
  i oransje der de vanligvis er grønt og rødt.
- **Tastatur.** Hver side virker uten mus: Tab går videre, og det første
  trykket viser **Hopp til innholdet**. Et kort og en kjøring åpnes fra navnet
  sitt. I Inspector viser **Alle elementer** det som er i bildet, så det kan
  velges med Tab og Enter.
- **System** viser versjonen av Sentinel og av alt den kjører på, og kan se etter
  nyere versjoner. **Helsesjekk for plattformene** der sier, for web, Android og
  iOS, om alt plattformen trenger, er installert: hvert element med versjonen
  sin og, når det mangler, hvordan det fikses, med kommandoen å kopiere. En
  plattform du aldri har satt opp, vises som **Ikke satt opp**, som ikke er en
  feil. Sjekken bare ser: den installerer ingenting. Den ser fra der Sentinel ble
  startet, så den ser det en kjøring ser.
- Sidene Kort, Kjøringer, Lokatorer, Dashbord og Profiler har hver et søkefelt og
  filtre over listen sin.

## Kommandolinje {#command-line}

| Kommando | Hva den gjør |
|---|---|
| `uv run sentinel init` | Gjør en mappe klar: eksempelkort, og det git skal ignorere |
| `uv run sentinel ui` | Starter denne webappen |
| `uv run sentinel run` | Kjører alle kort, eller dem du oppgir |
| `uv run sentinel run my-card --accessibility wcag21aa` | Kjører med tilgjengelighetsskanninger |
| `uv run sentinel run --env UAT` | Kjører med variablene til UAT-miljøet |
| `uv run sentinel run my-card --keep video,network,console` | Kjører og beholder en video, nettverksloggen og konsollen |
| `uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread` | Kjører kortene på to enheter samtidig, hvert kort én gang |
| `uv run sentinel load my-card` | Kjører et API-kort som lasttest, med mange virtuelle brukere samtidig |
| `uv run sentinel ci` | Skriver GitHub Actions-arbeidsflyter som kjører kortene i CI |
| `uv run sentinel record "Name" --url example.com` | Tar opp en flyt som et nytt kort |
| `uv run sentinel check` | Sjekker kortfilene uten å kjøre dem |
| `uv run sentinel health` | Sier hva hver plattform trenger på denne datamaskinen, og hva som mangler |
| `uv run sentinel --version` | Sier hvilken versjon av Sentinel dette er |
| `uv run pytest cards/` | De samme kjøringene med pytest, for CI |
