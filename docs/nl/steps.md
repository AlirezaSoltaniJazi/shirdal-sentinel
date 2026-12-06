# Stappen, locators en controles

Onderdeel van de [documentatie van Sentinel in het Nederlands](README.md).

## Locatorstrategieën

Claude wijst in de opzet alleen een element aan. Sentinel bouwt daarna zelf de
locators, probeert strategieën in deze volgorde en houdt alleen de locators
waarvan de echte pagina bevestigt dat ze precies dat element raken:

`role` + name → `label` → `placeholder` → `alt` → `title` → `text` → `test_id` → `css` → `xpath`

De eerste die overblijft is de primaire locator; tot negen andere worden bewaard
als terugvalopties, tien in totaal. CSS en XPath kunnen er elk meerdere leveren:
een id, een `name`-attribuut, een `href`, met de hand geschreven klassenamen, de
eigen tekst van het element en zijn positie zijn allemaal verschillende handvatten
voor hetzelfde element. Je kunt:

- de volgorde voor het project wijzigen: `locator_order` onder `[tool.sentinel]`;
- één strategie voor een stap vastzetten: **Details → Locatorstrategie** in de
  webapp, of `options: {strategy: css}` in het kaartbestand;
- de locator zelf schrijven en Claude helemaal overslaan:

```yaml
- type: assert
  text: the logo is shown
  options:
    check: visible
    locator: {strategy: css, value: "#logo"}
```

Een locator die veel stappen delen, wordt één keer bewaard, onder een naam: zie
[Opgeslagen elementen](saved-elements.md). Een stap zegt dan `element: its_name`.

Naast `locator` neemt `fallbacks` een lijst locators die worden geprobeerd als de
eerste niets vindt. De [Inspector](inspector.md) vindt de locators van een element
voor je: druk op het element in een afbeelding van de pagina of het scherm.

## Hoe snel een stap zijn element vindt

Een run noteert voor elke stap die een element zoekt hoe lang het duurde voordat
het element er was en welke locator het vond. **Locators › Snelheid** toont dat
voor de laatste 300 runs: elke stap met zijn gebruikelijke tijd (de middelste van
zijn runs), zijn langzaamste en uit hoeveel runs de tijden komen, de langzaamste
stap eerst. **Web**, **Android** en **iOS** tonen de stappen van één platform, en
de zoekfunctie kijkt in de kaart, de stap, de locator en het opgeslagen element
dat een stap noemt.

- De tijd telt vanaf het moment dat de stap begon te zoeken. Op een pagina die nog
  laadt, zit het wachten op de pagina erin, dus zegt de tijd wat de stap de run
  kostte, en een langzame stap is vaak een langzame pagina en geen langzame
  locator.
- Een stap die zijn element alleen via een terugvaloptie vond, deed er minstens
  de twee seconden over die de eerste locator krijgt: zo'n stap verschijnt ook op
  het tabblad Herstellingen.
- Alleen runs waarin de stap slaagde tellen mee. Een stap die geen element zoekt,
  zoals een toets of een verzoek, heeft geen tijd.

Om de locators van één element met elkaar te vergelijken, kies je het in de
[Inspector](inspector.md) en druk je op **Timen**.

## Asserties

`visible` `hidden` `enabled` `disabled` `checked` `unchecked` `focused` `text`
`each_text` `count` `attribute` `css` `background_image` `value` `url` `title`

Waarden worden vergeleken met `contains` (standaard), `equals`, `regex`,
`starts_with`, `ends_with`, `at_least` of `at_most`; `negate` draait elke controle
om. Elke assertie probeert opnieuw tot ze klopt of de tijd om is, en een mislukking
meldt wat er werd verwacht en wat er echt op de pagina stond.

### Harde en zachte controles

Een controle (een assert- of toegankelijkheidsstap) is standaard **hard**: als
die faalt, worden de stappen erna overgeslagen. Gemarkeerd met `soft: true` wordt
de mislukking vastgelegd en gaat de run door, zodat één run elke zachte controle
meldt die faalt en niet alleen de eerste. De kaart faalt hoe dan ook.

```yaml
- type: assert
  text: the heading says Orders
  soft: true
  options:
    check: text
    expected: Orders
    locator: {strategy: css, value: h1}
```

In de webapp zit de schakelaar onder de **Details** van de stap. Houd een controle
hard als de rest ervan afhangt (de juiste pagina ging open, het aanmelden lukte)
en maak haar zacht als ze op zichzelf fout kan zijn (een label, een kop, een
prijs). `soft` hoort niet bij wat Claude compileerde, dus wijzigen hercompileert
een stap nooit. Alleen controles kunnen zacht zijn, en een controle die helemaal
niet kon draaien (omdat ze bijvoorbeeld nooit is gecompileerd) stopt de run, ook
als ze zacht is.

## Extract: een tabel in een bestand opslaan

Een extract-stap leest elke rij van een tabel, een ARIA-grid of een lijst en
schrijft de kolommen die je noemt naar een bestand. Claude kiest de tabel en de
kolommen maar één keer; het lezen zelf is gewone code, dus herhalingen kosten
niets.

- **Rijen:** rijen die pas bij het scrollen verschijnen, worden gelezen door de
  tabel te scrollen, en een knop "volgende pagina" wordt gevolgd tot hij
  uitgeschakeld is of geen rijen meer toevoegt.
- **Kolommen:** een naam past bij een kop die eraan gelijk is, ermee begint of
  hem bevat, zodat `Product ID` de kolom `Product ID (Product)` vindt.
- **Formaat:** de bestandsextensie beslist: `.txt` (regels gescheiden door
  komma's, de standaard), `.csv`, `.tsv`, `.json` of `.xlsx`. Een Excel-bestand
  krijgt een vette kopregel die in beeld blijft, een filter op elke kolom, getallen
  als getallen en webadressen als links.
- **Waar:** `.sentinel/runs/<run>/<file>` (gelinkt vanuit de run), en de nieuwste
  kopie in `.sentinel/exports/<card>/<file>`.

```yaml
- type: extract
  text: save the stock list
  options:
    locator: {strategy: css, value: '#stock'}
    columns: [Code, Title, Price]
    file: stock.csv
```

Een stap faalt als een genoemde kolom ontbreekt, of als de tabel geen rijen heeft
(zet `allow_empty: true` om dat te accepteren).

Een extract kan ook **de velden van een formulier** opslaan: één regel per veld,
met zijn label en zijn huidige waarde ("sla alle velden van het record op als
`{{product}}.record.json`"). Hij leest tekstvakken, keuzelijsten, selectievakjes
en schakelaars, en op modelgestuurde Power Apps-formulieren (Dynamics 365) ook
opzoekvelden en alleen-lezen waarden. In een kaartbestand is dat `what: fields`.

### Zoekresultaten en andere herhaalde blokken

Zoekresultaten zijn meestal geen tabel: elk resultaat is een blok op zich. Met
`what: records` zeg je welk blok één record is en waar daarin de waarde van elke
kolom staat. Dit wordt met de hand geschreven; Claude komt er niet aan te pas.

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

Een lijst die bij het scrollen meer resultaten laadt, wordt tot het einde
gescrold, en een `next_page`-knop wordt gevolgd zoals bij een tabel. Opent er een
pop-up over de resultaten die die knop bedekt, dan wordt Escape ingedrukt en de
klik nog één keer geprobeerd.

Een records-extract neemt nog vier opties:

| Optie | Wat ze doet |
|---|---|
| `key: Id` | De kolom die resultaten van elkaar onderscheidt. Een resultaat dat opnieuw opduikt, bijvoorbeeld als uitgelichte kopie, wordt één keer opgeslagen. Zonder sleutel worden resultaten die precies hetzelfde luiden één keer opgeslagen. |
| `drop_if: {Description: 'room to rent'}` | Laat resultaten weg waarvan de kolom bij het patroon past (een reguliere expressie, ongeacht hoofdletters). |
| `at_most: {Rent: 1600}` | Laat resultaten weg waarvan de kolom een groter getal bevat. Een waarde die geen getal is, komt erdoor. |
| `append: true` | Voegt toe aan het bestand dat deze run al heeft opgeslagen, voor een kaart die meer dan eens zoekt, zoals één keer per gegevensrij. Een nieuwe run begint een nieuw bestand. Heeft `.xlsx`, `.csv`, `.tsv` of `.json` nodig. |

### Toets voor toets typen

`verb: type` drukt de toetsen van een waarde één voor één in, te beginnen in het
veld dat je noemt. Gebruik het voor een waarde die over meerdere vakjes van één
teken is verdeeld, zoals een verificatiecode van zes cijfers: de pagina gaat na
elke toets naar het volgende vakje, wat een gewone `fill` niet in gang zet.

```yaml
- type: action
  text: type the code {{code}} into the code boxes
  options:
    verb: type
    locator: {strategy: css, value: '#otp-box-0'}
    value: '{{code}}'
```

<a id="actions-on-the-browser-itself"></a>

### Acties op de browser zelf

Sommige acties gaan niet over een element. Ze hebben geen locator en geen AI
nodig, en de kaarteditor biedt ze aan als **Kant-en-klare actie** onder de Details
van een stap:

| Opties | Wat ze doet |
|---|---|
| `verb: reload` | Laadt de pagina opnieuw (een zachte herlading, zoals F5) |
| `verb: hard_reload` | Laadt haar opnieuw zonder de cache van de browser (een harde herlading) |
| `verb: clear_cookies` | Vergeet alle cookies; met `value: name` alleen die ene |
| `verb: network`, `value: offline` | Wijzigt de verbinding: `strong`, `medium`, `weak` of `offline` |
| `verb: scroll_to`, `value: bottom` | Scrolt naar de bovenkant (`top`) of onderkant (`bottom`) van de pagina; met een locator naar dat element |
| `verb: wait`, `value: 5` | Wacht zoveel seconden |
| `verb: set_cookie`, `set_storage`, `set_session_storage`, `set_header` | Geeft de browser een waarde die een API-stap bewaarde: zie [API-kaarten](api-cards.md#one-card-on-the-api-and-in-the-browser) |

### Wachten

- **Impliciet wachten.** Elke stap wacht op zijn element, en elke controle wacht
  tot ze klopt, hooguit tot de tijdslimiet van de stap:
  `[tool.sentinel.browser] timeout_ms` (10 seconden), of de eigen
  `session: {wait: 30}` van een kaart, in seconden.
- **Expliciet wachten.** Eén stap kan een eigen tijd hebben: `timeout: 60` op de
  stap, in seconden. Gebruik het voor die ene langzame stap, of om een controle
  eerder op te laten geven. Het hercompileert geen stap.
- **Wachten tot.** Een actie die wacht tot een element `visible`, `hidden`,
  `enabled` of `disabled` is:

  ```yaml
  - type: action
    text: wait until the spinner is gone
    timeout: 45
    options:
      verb: wait_until
      value: hidden
      locator: {strategy: css, value: .spinner}
  ```

  Om op een tekst, een aantal rijen of een adres te wachten, gebruik je een
  assert-stap: die wacht al tot hij klopt.
- **Vast wachten.** `verb: wait` pauzeert een aantal seconden. Kies liever de
  andere: een vaste wachttijd is óf te kort óf verspilt tijd.

### Stappen die misschien niets te doen hebben

Een met de hand geschreven actie kan met `optional: true` worden gemarkeerd. Als
haar element na vijf seconden niet op de pagina staat, wordt de stap weggelaten en
gaat de run door. Gebruik het voor dingen die maar soms verschijnen, zoals een
cookievraag:

```yaml
- type: action
  text: choose Reject all if the cookie question shows
  options:
    verb: click
    locator: {strategy: css, value: '#reject-all'}
    optional: true
```

### Werk overslaan dat al gedaan is

Een met de hand geschreven controle kan met `skip_rest: true` worden gemarkeerd.
Ze vraagt dan of het werk van deze rij al gedaan is. Als de controle binnen vijf
seconden klopt, worden de stappen erna voor die rij overgeslagen en telt de rij als
overgeslagen, niet als mislukt; de kaart slaagt toch. Als ze niet klopt, gaat de
run door. Gebruik het in kaarten die gegevens toevoegen, zodat een tweede run met
rust laat wat de eerste heeft toegevoegd:

```yaml
- type: assert
  text: skip the row when the list already has product {{product}}
  options:
    check: visible
    locator: {strategy: css, value: '[role="row"]:has-text("{{product}}")'}
    skip_rest: true
```

Laat de controle naar het ding zelf zoeken, niet naar een teken dat het ontbreekt.
Een pagina die traag of kapot is, gaat dan door naar de volgende stap en faalt
daar, in plaats van voor gedaan werk te worden aangezien. De kaartpagina en de
runpagina zeggen hoeveel rijen zijn overgeslagen, en "De rijen draaien die de
vorige keer mislukten" laat ze weg.

## Zelfherstel

Als een primaire locator niet meer past, worden de terugvalopties geprobeerd en
wordt de stap gemeld als *hersteld* in plaats van stilletjes te slagen. Er komt
geen AI aan te pas: het element staat op de pagina, dus werkt Sentinel er een
verse set locators voor uit en slaat die op als **voorgestelde** wijziging. De
kaart wordt niet aangeraakt.

Voorgestelde wijzigingen staan op de pagina **Locators** (en bij
`uv run sentinel locators`) als diff: toegevoegde, behouden en verwijderde
locators, plus wat er aan het element zelf veranderde, zoals zijn tekst of id.
**Goedkeuren** schrijft de nieuwe locators in de kaart; **Afwijzen** houdt de oude
en dezelfde wijziging wordt niet nog eens voorgesteld.

```bash
uv run sentinel locators                # what is waiting
uv run sentinel locators approve 3      # or: approve all
uv run sentinel locators reject 3
```

Elke versie van elk element wordt bewaard in `.sentinel/locators.db`, een kleine
documentopslag: de pagina (origin en pad), het element (tag, tekst, id, test-id,
klassen enzovoort) en zijn gerangschikte locators. Het kaartbestand blijft de bron
van waarheid voor herhalingen, dus CI en teamgenoten hebben niets nodig dan de
kaarten.

Als elke locator dood is, faalt de stap; met `--sentinel-heal` vindt Claude het
element opnieuw, wordt de stap opnieuw geprobeerd en gemarkeerd als **Nakijken**
tot iemand de nieuwe locator goedkeurt.

## Twee systemen vergelijken

Om te controleren dat het ene systeem dezelfde gegevens heeft als het andere, en
het gelijk te trekken waar dat niet zo is:

1. **Beide lezen.** Maak twee vrije kaarten met dezelfde gegevensrijen, één per
   systeem, die een record openen en zijn velden opslaan als
   `{{product}}.<form>.json`. Een rij waarvan het record niet bestaat, faalt.
2. **Vergelijken.** `uv run sentinel compare <trusted-card> <other-card>`
   vergelijkt de bestanden met dezelfde naam en toont welke velden verschillen en
   welke records het andere systeem mist. Het schrijft `differences.csv`, en onder
   `by-field` een kleine tabel per veld met de kolommen `product`, `value` (wat het
   vertrouwde systeem heeft) en `current`. `--ignore "Created On" Owner` laat
   velden weg.
3. **Toepassen.** Maak voor elk veld dat gecorrigeerd moet worden een kaart die
   het instelt, met `{{product}}` en `{{value}}` in zijn beschrijving, en
   importeer de tabel van dat veld als zijn gegevensrijen. Er verandert niets tot
   je zo'n kaart draait, dus de verschillen kunnen eerst worden nagekeken.

De vergelijking is gewoon bestanden lezen: geen browser, geen AI.
