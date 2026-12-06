# Steg, lokatorer och kontroller

Del av [Sentinels dokumentation på svenska](README.md).

## Lokatorstrategier

Claude pekar bara ut ett element i översikten. Sentinel bygger sedan lokatorerna
själv, provar strategier i den här ordningen och behåller bara dem som den riktiga
sidan bekräftar träffar exakt det elementet:

`role` + name → `label` → `placeholder` → `alt` → `title` → `text` → `test_id` → `css` → `xpath`

Den första som överlever är den primära lokatorn; upp till nio andra sparas som
reserver, tio sammanlagt. CSS och XPath kan bidra med flera var: ett id, ett
`name`-attribut, en `href`, klassnamn skrivna för hand, elementets egen text och
dess position är alla olika handtag på samma element. Du kan:

- ändra ordningen för projektet: `locator_order` under `[tool.sentinel]`;
- låsa en strategi för ett steg: **Detaljer → Lokatorstrategi** i webbappen, eller
  `options: {strategy: css}` i kortfilen;
- skriva lokatorn själv och hoppa över Claude helt:

```yaml
- type: assert
  text: the logo is shown
  options:
    check: visible
    locator: {strategy: css, value: "#logo"}
```

En lokator som många steg delar sparas en gång, under ett namn: se
[Sparade element](saved-elements.md). Ett steg säger då `element: its_name`.

Bredvid `locator` tar `fallbacks` en lista med lokatorer som provas när den första
inte hittar något. [Inspector](inspector.md) hittar ett elements lokatorer åt dig:
tryck på elementet i en bild av sidan eller skärmen.

## Hur snabbt ett steg hittar sitt element

En körning skriver ner, för varje steg som letar efter ett element, hur lång tid
det tog innan elementet fanns där och vilken lokator som hittade det. **Lokatorer
› Hastighet** visar det för de senaste 300 körningarna: varje steg med sin vanliga
tid (den mittersta av dess körningar), sin långsammaste och hur många körningar
tiderna kommer från, det långsammaste steget först. **Web**, **Android** och
**iOS** visar stegen för en plattform, och sökningen tittar i kortet, steget,
lokatorn och det sparade element som ett steg nämner.

- Tiden räknas från när steget började leta. På en sida som fortfarande laddas
  ingår väntan på sidan, så tiden säger vad steget kostade körningen, och ett
  långsamt steg är ofta en långsam sida och inte en långsam lokator.
- Ett steg som bara hittade sitt element via en reserv tog minst de två sekunder
  som den första lokatorn får: ett sådant steg syns också på fliken Reparationer.
- Bara körningar där steget godkändes räknas. Ett steg som inte letar efter något
  element, som en tangent eller en begäran, har ingen tid.

För att jämföra lokatorerna för ett element med varandra, välj det i
[Inspector](inspector.md) och tryck **Ta tid på dem**.

## Påståenden

`visible` `hidden` `enabled` `disabled` `checked` `unchecked` `focused` `text`
`each_text` `count` `attribute` `css` `background_image` `value` `url` `title`

Värden jämförs med `contains` (standard), `equals`, `regex`, `starts_with`,
`ends_with`, `at_least` eller `at_most`; `negate` vänder vilken kontroll som helst.
Varje påstående försöker igen tills det håller eller tiden går ut, och ett
misslyckande rapporterar vad som förväntades och vad som faktiskt fanns på sidan.

### Hårda och mjuka kontroller

En kontroll (ett påstående- eller tillgänglighetssteg) är **hård** som standard:
när den misslyckas hoppas stegen efter över. Markerad `soft: true` antecknas
misslyckandet och körningen fortsätter, så en körning rapporterar varje mjuk
kontroll som misslyckas och inte bara den första. Kortet misslyckas i båda fallen.

```yaml
- type: assert
  text: the heading says Orders
  soft: true
  options:
    check: text
    expected: Orders
    locator: {strategy: css, value: h1}
```

I webbappen finns reglaget under stegets **Detaljer**. Håll en kontroll hård när
resten beror på den (rätt sida öppnades, inloggningen fungerade) och gör den mjuk
när den kan vara fel för sig själv (en etikett, en rubrik, ett pris). `soft` ingår
inte i det Claude kompilerade, så en ändring kompilerar aldrig om ett steg. Bara
kontroller kan vara mjuka, och en kontroll som inte kunde köras alls (för att den
till exempel aldrig kompilerades) stoppar körningen även om den är mjuk.

## Extract: spara en tabell i en fil

Ett extract-steg läser varje rad i en tabell, ett ARIA-rutnät eller en lista och
skriver kolumnerna du nämner till en fil. Claude väljer tabellen och kolumnerna
bara en gång; själva läsningen är enkel kod, så uppspelningar kostar ingenting.

- **Rader:** rader som bara visas när man rullar läses genom att rulla tabellen,
  och en ”nästa sida”-knapp följs tills den är inaktiverad eller inte lägger till
  några rader.
- **Kolumner:** ett namn matchar en rubrik som är lika med det, börjar med det
  eller innehåller det, så `Product ID` hittar `Product ID (Product)`.
- **Format:** filändelsen avgör: `.txt` (kommaseparerade rader, standard),
  `.csv`, `.tsv`, `.json` eller `.xlsx`. En Excel-fil får en fet rubrikrad som
  stannar synlig, ett filter på varje kolumn, tal som tal och webbadresser som
  länkar.
- **Var:** `.sentinel/runs/<run>/<file>` (länkad från körningen), och den senaste
  kopian i `.sentinel/exports/<card>/<file>`.

```yaml
- type: extract
  text: save the stock list
  options:
    locator: {strategy: css, value: '#stock'}
    columns: [Code, Title, Price]
    file: stock.csv
```

Ett steg misslyckas när en nämnd kolumn saknas, eller när tabellen inte har några
rader (sätt `allow_empty: true` för att godta det).

En extract kan också spara **fälten i ett formulär**: en rad per fält, med dess
etikett och nuvarande värde (”spara alla fält i posten som
`{{product}}.record.json`”). Den läser textrutor, rullgardinslistor, kryssrutor
och reglage, och i modellstyrda Power Apps-formulär (Dynamics 365) även
uppslagsfält och skrivskyddade värden. I en kortfil är det `what: fields`.

### Sökresultat och andra upprepade block

Sökresultat är oftast inte en tabell: varje resultat är ett eget block. Med
`what: records` säger du vilket block som är en post och var varje kolumns värde
finns i det. Det skrivs för hand; Claude är inte inblandad.

```yaml
- type: extract
  text: save the flats
  options:
    what: records
    locator: {strategy: css, value: '#results'}   # the element around all results
    row: article.result                            # one result
    cells:
      Site: =Demo lets                 # always this text
      Title: a.title                   # text of the first match in the result
      Link: a.title@href               # an attribute; a link comes out in full
      Id: '@data-id'                   # an attribute of the result itself
      Rent: .price || .cost | number   # first place that holds something; the number only
    file: flats.xlsx
```

En lista som laddar fler resultat när man rullar rullas till slutet, och en
`next_page`-knapp följs som för en tabell. Om ett popup-fönster öppnas över
resultaten och täcker den knappen trycks Escape och klicket provas en gång till.

En records-extract tar fyra alternativ till:

| Alternativ | Vad det gör |
|---|---|
| `key: Id` | Kolumnen som skiljer resultaten åt. Ett resultat som dyker upp igen, till exempel som en framhävd kopia, sparas en gång. Utan nyckel sparas resultat som är exakt likadana en gång. |
| `drop_if: {Description: 'room to rent'}` | Utelämnar resultat vars kolumn matchar mönstret (ett reguljärt uttryck, oavsett versaler). |
| `at_most: {Rent: 1600}` | Utelämnar resultat vars kolumn innehåller ett större tal. Ett värde som inte är ett tal släpps igenom. |
| `append: true` | Lägger till i filen som den här körningen redan har sparat, för ett kort som söker mer än en gång, till exempel en gång per datarad. En ny körning börjar en ny fil. Kräver `.xlsx`, `.csv`, `.tsv` eller `.json`. |

### Skriva tangent för tangent

`verb: type` trycker tangenterna i ett värde en i taget, med början i fältet du
nämner. Använd det för ett värde som är uppdelat på flera rutor med ett tecken
var, som en verifieringskod med sex siffror: sidan går till nästa ruta efter
varje tangent, vilket en vanlig `fill` inte utlöser.

```yaml
- type: action
  text: type the code {{code}} into the code boxes
  options:
    verb: type
    locator: {strategy: css, value: '#otp-box-0'}
    value: '{{code}}'
```

<a id="actions-on-the-browser-itself"></a>

### Åtgärder på själva webbläsaren

Vissa åtgärder handlar inte om ett element. De behöver ingen lokator och ingen AI,
och kortredigeraren erbjuder dem som **Färdig åtgärd** under ett stegs Detaljer:

| Alternativ | Vad det gör |
|---|---|
| `verb: reload` | Laddar om sidan (en mjuk omladdning, som F5) |
| `verb: hard_reload` | Laddar om den utan webbläsarens cache (en hård omladdning) |
| `verb: clear_cookies` | Glömmer alla cookies; med `value: name` bara den |
| `verb: network`, `value: offline` | Ändrar anslutningen: `strong`, `medium`, `weak` eller `offline` |
| `verb: scroll_to`, `value: bottom` | Rullar till toppen (`top`) eller botten (`bottom`) av sidan; med en lokator till det elementet |
| `verb: wait`, `value: 5` | Väntar så många sekunder |
| `verb: set_cookie`, `set_storage`, `set_session_storage`, `set_header` | Ger webbläsaren ett värde som ett API-steg har sparat: se [API-kort](api-cards.md#one-card-on-the-api-and-in-the-browser) |

### Vänta

- **Implicit väntan.** Varje steg väntar på sitt element, och varje kontroll
  väntar på att hålla, upp till stegets tidsgräns:
  `[tool.sentinel.browser] timeout_ms` (10 sekunder), eller ett korts egen
  `session: {wait: 30}` i sekunder.
- **Explicit väntan.** Ett steg kan ha en egen tid: `timeout: 60` på steget, i
  sekunder. Använd det för det enda långsamma steget, eller för att få en kontroll
  att ge upp tidigare. Det kompilerar inte om steget.
- **Vänta tills.** En åtgärd som väntar tills ett element är `visible`, `hidden`,
  `enabled` eller `disabled`:

  ```yaml
  - type: action
    text: wait until the spinner is gone
    timeout: 45
    options:
      verb: wait_until
      value: hidden
      locator: {strategy: css, value: .spinner}
  ```

  För att vänta på en text, ett antal rader eller en adress, använd ett
  påståendesteg: det väntar redan tills det håller.
- **Fast väntan.** `verb: wait` pausar ett antal sekunder. Föredra de andra: en
  fast väntan är antingen för kort eller slösar tid.

### Steg som kanske inte har något att göra

En åtgärd skriven för hand kan markeras `optional: true`. När dess element inte
finns på sidan efter fem sekunder utelämnas steget och körningen fortsätter.
Använd det för saker som bara ibland visas, som en fråga om cookies:

```yaml
- type: action
  text: choose Reject all if the cookie question shows
  options:
    verb: click
    locator: {strategy: css, value: '#reject-all'}
    optional: true
```

### Hoppa över arbete som redan är gjort

En kontroll skriven för hand kan markeras `skip_rest: true`. Den frågar då om
arbetet för den här raden redan är gjort. När kontrollen håller inom fem sekunder
hoppas stegen efter över för den raden, och raden räknas som överhoppad, inte som
misslyckad; kortet godkänns ändå. När den inte håller fortsätter körningen.
Använd det i kort som lägger till data, så att en andra körning lämnar i fred det
som den första lade till:

```yaml
- type: assert
  text: skip the row when the list already has product {{product}}
  options:
    check: visible
    locator: {strategy: css, value: '[role="row"]:has-text("{{product}}")'}
    skip_rest: true
```

Låt kontrollen leta efter själva saken, inte efter ett tecken på att den saknas.
En sida som är långsam eller trasig går då vidare till nästa steg och misslyckas
där, i stället för att tas för arbete som är gjort. Kortsidan och körningssidan
säger hur många rader som hoppades över, och ”Kör raderna som misslyckades förra
gången” utelämnar dem.

## Självläkning

När en primär lokator slutar matcha provas reserverna, och steget rapporteras som
*läkt* i stället för att godkännas i tysthet. Ingen AI är inblandad: elementet
finns på sidan, så Sentinel tar fram en ny uppsättning lokatorer för det och
sparar den som en **föreslagen** ändring. Kortet rörs inte.

Föreslagna ändringar listas på sidan **Lokatorer** (och av
`uv run sentinel locators`) som en diff: lokatorer som lagts till, behållits och
tagits bort, plus vad som ändrats på själva elementet, som dess text eller id.
**Godkänn** skriver in de nya lokatorerna i kortet; **Avvisa** behåller de gamla,
och samma ändring föreslås inte igen.

```bash
uv run sentinel locators                # what is waiting
uv run sentinel locators approve 3      # or: approve all
uv run sentinel locators reject 3
```

Varje version av varje element sparas i `.sentinel/locators.db`, ett litet
dokumentlager: sidan (ursprung och sökväg), elementet (tagg, text, id, test-id,
klasser och så vidare) och dess rangordnade lokatorer. Kortfilen förblir
sanningskällan för uppspelningar, så CI och kolleger behöver inget annat än
korten.

Om alla lokatorer är döda misslyckas steget; med `--sentinel-heal` hittar Claude
elementet igen, steget provas på nytt och markeras **Granska** tills någon godkänner
den nya lokatorn.

## Jämföra två system

För att kontrollera att ett system har samma data som ett annat, och rätta till det
där det inte har det:

1. **Läs båda.** Skapa två fria kort med samma datarader, ett per system, som
   öppnar en post och sparar dess fält som `{{product}}.<form>.json`. En rad vars
   post inte finns misslyckas.
2. **Jämför.** `uv run sentinel compare <trusted-card> <other-card>` jämför
   filerna med samma namn och skriver ut vilka fält som skiljer sig och vilka
   poster det andra systemet saknar. Det skriver `differences.csv`, och under
   `by-field` en liten tabell per fält med kolumnerna `product`, `value` (det som
   det betrodda systemet har) och `current`. `--ignore "Created On" Owner`
   utelämnar fält.
3. **Tillämpa.** För varje fält som ska rättas, skapa ett kort som ställer in det,
   med `{{product}}` och `{{value}}` i beskrivningen, och importera fältets tabell
   som dess datarader. Ingenting ändras förrän du kör ett sådant kort, så
   skillnaderna kan granskas först.

Jämförelsen är ren filläsning: ingen webbläsare, ingen AI.
