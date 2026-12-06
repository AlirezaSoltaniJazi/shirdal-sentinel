# Trinn, lokatorer og sjekker

Del av [Sentinel-dokumentasjonen på norsk](README.md).

## Lokatorstrategier

Claude peker bare på et element i oversikten. Sentinel bygger så lokatorene selv,
prøver strategier i denne rekkefølgen og beholder bare de som den ekte siden
bekrefter treffer akkurat det elementet:

`role` + name → `label` → `placeholder` → `alt` → `title` → `text` → `test_id` → `css` → `xpath`

Den første som overlever, er primærlokatoren; opptil ni andre lagres som
reserver, ti i alt. CSS og XPath kan bidra med flere hver: en id, et
`name`-attributt, en `href`, klassenavn skrevet for hånd, elementets egen tekst og
posisjonen er alle ulike håndtak på det samme elementet. Du kan:

- endre rekkefølgen for prosjektet: `locator_order` under `[tool.sentinel]`;
- låse én strategi for et trinn: **Detaljer → Lokatorstrategi** i webappen, eller
  `options: {strategy: css}` i kortfilen;
- skrive lokatoren selv og hoppe helt over Claude:

```yaml
- type: assert
  text: the logo is shown
  options:
    check: visible
    locator: {strategy: css, value: "#logo"}
```

En lokator som mange trinn deler, lagres én gang, under et navn: se
[Lagrede elementer](saved-elements.md). Et trinn sier da `element: its_name`.

Ved siden av `locator` tar `fallbacks` en liste med lokatorer som prøves når den
første ikke finner noe. [Inspector](inspector.md) finner lokatorene til et
element for deg: trykk på elementet i et bilde av siden eller skjermen.

## Hvor raskt et trinn finner elementet sitt

En kjøring skriver ned, for hvert trinn som leter etter et element, hvor lang tid
det tok før elementet var der, og hvilken lokator som fant det. **Lokatorer ›
Hastighet** viser dette for de siste 300 kjøringene: hvert trinn med sin vanlige
tid (den midterste av kjøringene), sin tregeste og hvor mange kjøringer tidene
kommer fra, det tregeste trinnet først. **Web**, **Android** og **iOS** viser
trinnene til én plattform, og søket ser i kortet, trinnet, lokatoren og det
lagrede elementet et trinn nevner.

- Tiden teller fra trinnet begynte å lete. På en side som fortsatt laster, er
  ventingen på siden med, så tiden sier hva trinnet kostet kjøringen, og et tregt
  trinn er ofte en treg side og ikke en treg lokator.
- Et trinn som bare fant elementet sitt via en reserve, brukte minst de to
  sekundene den første lokatoren får: et slikt trinn vises også i fanen
  Reparasjoner.
- Bare kjøringer der trinnet besto, telles. Et trinn som ikke leter etter noe
  element, som en tast eller en forespørsel, har ingen tid.

For å sammenligne lokatorene til ett element med hverandre, velg det i
[Inspector](inspector.md) og trykk **Ta tiden**.

## Påstander

`visible` `hidden` `enabled` `disabled` `checked` `unchecked` `focused` `text`
`each_text` `count` `attribute` `css` `background_image` `value` `url` `title`

Verdier sammenlignes med `contains` (standard), `equals`, `regex`, `starts_with`,
`ends_with`, `at_least` eller `at_most`; `negate` snur enhver sjekk. Hver påstand
prøver igjen til den holder eller tiden går ut, og en feil melder hva som var
forventet og hva som faktisk sto på siden.

### Harde og myke sjekker

En sjekk (et påstands- eller tilgjengelighetstrinn) er **hard** som standard: når
den feiler, hoppes trinnene etter over. Merket `soft: true` blir feilen notert og
kjøringen fortsetter, så én kjøring rapporterer hver myk sjekk som feiler, og ikke
bare den første. Kortet feiler uansett.

```yaml
- type: assert
  text: the heading says Orders
  soft: true
  options:
    check: text
    expected: Orders
    locator: {strategy: css, value: h1}
```

I webappen ligger bryteren under trinnets **Detaljer**. Hold en sjekk hard når
resten avhenger av den (riktig side åpnet seg, innloggingen virket), og gjør den
myk når den kan være feil for seg selv (en etikett, en overskrift, en pris).
`soft` er ikke del av det Claude kompilerte, så å endre den kompilerer aldri et
trinn på nytt. Bare sjekker kan være myke, og en sjekk som ikke kunne kjøre i det
hele tatt (for eksempel fordi den aldri ble kompilert), stopper kjøringen selv om
den er myk.

## Extract: lagre en tabell i en fil

Et extract-trinn leser hver rad i en tabell, et ARIA-rutenett eller en liste og
skriver kolonnene du nevner til en fil. Claude velger tabellen og kolonnene bare
én gang; selve lesingen er enkel kode, så avspillinger koster ingenting.

- **Rader:** rader som bare dukker opp ved rulling, leses ved å rulle tabellen,
  og en «neste side»-knapp følges til den er deaktivert eller ikke legger til
  flere rader.
- **Kolonner:** et navn passer til en overskrift som er lik det, begynner med det
  eller inneholder det, så `Product ID` finner `Product ID (Product)`.
- **Format:** filendelsen bestemmer: `.txt` (kommaseparerte linjer, standard),
  `.csv`, `.tsv`, `.json` eller `.xlsx`. En Excel-fil får en fet overskriftsrad
  som blir stående synlig, et filter på hver kolonne, tall som tall og
  nettadresser som lenker.
- **Hvor:** `.sentinel/runs/<run>/<file>` (lenket fra kjøringen), og den nyeste
  kopien i `.sentinel/exports/<card>/<file>`.

```yaml
- type: extract
  text: save the stock list
  options:
    locator: {strategy: css, value: '#stock'}
    columns: [Code, Title, Price]
    file: stock.csv
```

Et trinn feiler når en nevnt kolonne mangler, eller når tabellen ikke har rader
(sett `allow_empty: true` for å godta det).

En extract kan også lagre **feltene i et skjema**: én linje per felt, med
etiketten og den nåværende verdien («lagre alle feltene i posten som
`{{product}}.record.json`»). Den leser tekstfelt, nedtrekkslister,
avmerkingsbokser og brytere, og på modelldrevne Power Apps-skjemaer (Dynamics
365) også oppslag og skrivebeskyttede verdier. I en kortfil er dette
`what: fields`.

### Søkeresultater og andre gjentatte blokker

Søkeresultater er som regel ikke en tabell: hvert resultat er en egen blokk. Med
`what: records` sier du hvilken blokk som er én post, og hvor verdien til hver
kolonne står inni den. Dette skrives for hånd; Claude er ikke involvert.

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

En liste som laster flere resultater mens du ruller, rulles til slutten, og en
`next_page`-knapp følges som for en tabell. Åpner det seg et oppsprettvindu over
resultatene som dekker den knappen, trykkes Escape og klikket prøves én gang til.

En records-extract tar fire valg til:

| Valg | Hva det gjør |
|---|---|
| `key: Id` | Kolonnen som skiller resultatene fra hverandre. Et resultat som dukker opp igjen, for eksempel som en fremhevet kopi, lagres én gang. Uten nøkkel lagres resultater som er helt like, én gang. |
| `drop_if: {Description: 'room to rent'}` | Utelater resultater der kolonnen passer til mønsteret (et regulært uttrykk, uavhengig av store og små bokstaver). |
| `at_most: {Rent: 1600}` | Utelater resultater der kolonnen har et større tall. En verdi som ikke er et tall, slipper gjennom. |
| `append: true` | Legger til i filen denne kjøringen allerede har lagret, for et kort som søker mer enn én gang, for eksempel én gang per datarad. En ny kjøring starter en ny fil. Krever `.xlsx`, `.csv`, `.tsv` eller `.json`. |

### Skrive tast for tast

`verb: type` trykker tastene i en verdi én etter én, og begynner i feltet du
nevner. Bruk det for en verdi som er delt over flere bokser på ett tegn, som en
bekreftelseskode på seks sifre: siden går til neste boks etter hver tast, noe en
vanlig `fill` ikke utløser.

```yaml
- type: action
  text: type the code {{code}} into the code boxes
  options:
    verb: type
    locator: {strategy: css, value: '#otp-box-0'}
    value: '{{code}}'
```

<a id="actions-on-the-browser-itself"></a>

### Handlinger på selve nettleseren

Noen handlinger handler ikke om et element. De trenger ingen lokator og ingen KI,
og korteditoren tilbyr dem som **Ferdig handling** under Detaljer for et trinn:

| Valg | Hva det gjør |
|---|---|
| `verb: reload` | Laster siden på nytt (en myk omlasting, som F5) |
| `verb: hard_reload` | Laster den på nytt uten nettleserens hurtigbuffer (en hard omlasting) |
| `verb: clear_cookies` | Glemmer alle informasjonskapsler; med `value: name` bare den ene |
| `verb: network`, `value: offline` | Endrer tilkoblingen: `strong`, `medium`, `weak` eller `offline` |
| `verb: scroll_to`, `value: bottom` | Ruller til toppen (`top`) eller bunnen (`bottom`) av siden; med en lokator til det elementet |
| `verb: wait`, `value: 5` | Venter så mange sekunder |
| `verb: set_cookie`, `set_storage`, `set_session_storage`, `set_header` | Gir nettleseren en verdi et API-trinn har tatt vare på: se [API-kort](api-cards.md#one-card-on-the-api-and-in-the-browser) |

### Vente

- **Implisitt venting.** Hvert trinn venter på elementet sitt, og hver sjekk
  venter på å holde, opptil tidsgrensen for trinnet:
  `[tool.sentinel.browser] timeout_ms` (10 sekunder), eller et korts egen
  `session: {wait: 30}` i sekunder.
- **Eksplisitt venting.** Ett trinn kan ha sin egen tid: `timeout: 60` på trinnet,
  i sekunder. Bruk det for det ene trege trinnet, eller for å få en sjekk til å gi
  opp tidligere. Det kompilerer ikke trinnet på nytt.
- **Vent til.** En handling som venter til et element er `visible`, `hidden`,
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

  For å vente på en tekst, et antall rader eller en adresse, bruk et
  påstandstrinn: det venter allerede til det holder.
- **Fast venting.** `verb: wait` tar pause i et antall sekunder. Foretrekk de
  andre: en fast venting er enten for kort eller kaster bort tid.

### Trinn som kanskje ikke har noe å gjøre

En handling skrevet for hånd kan merkes `optional: true`. Når elementet ikke er på
siden etter fem sekunder, utelates trinnet og kjøringen fortsetter. Bruk det for
ting som bare noen ganger dukker opp, som et spørsmål om informasjonskapsler:

```yaml
- type: action
  text: choose Reject all if the cookie question shows
  options:
    verb: click
    locator: {strategy: css, value: '#reject-all'}
    optional: true
```

### Hoppe over arbeid som allerede er gjort

En sjekk skrevet for hånd kan merkes `skip_rest: true`. Den spør da om arbeidet for
denne raden allerede er gjort. Når sjekken holder innen fem sekunder, hoppes
trinnene etter over for den raden, og raden teller som hoppet over, ikke som
feilet; kortet består likevel. Når den ikke holder, fortsetter kjøringen. Bruk det
i kort som legger til data, slik at en ny kjøring lar være det den første la til:

```yaml
- type: assert
  text: skip the row when the list already has product {{product}}
  options:
    check: visible
    locator: {strategy: css, value: '[role="row"]:has-text("{{product}}")'}
    skip_rest: true
```

La sjekken lete etter selve tingen, ikke etter et tegn på at den mangler. En side
som er treg eller ødelagt, går da videre til neste trinn og feiler der, i stedet
for å bli tatt for arbeid som er gjort. Kortsiden og kjøringssiden sier hvor mange
rader som ble hoppet over, og «Kjør radene som feilet sist» utelater dem.

## Selvreparasjon

Når en primærlokator slutter å passe, prøves reservene, og trinnet rapporteres som
*reparert* i stedet for å bestå i stillhet. Ingen KI er involvert: elementet er på
siden, så Sentinel utarbeider et nytt sett lokatorer for det og lagrer det som en
**foreslått** endring. Kortet røres ikke.

Foreslåtte endringer står på siden **Lokatorer** (og i
`uv run sentinel locators`) som en diff: lokatorer som er lagt til, beholdt og
fjernet, pluss hva som endret seg på selve elementet, som teksten eller id-en.
**Godkjenn** skriver de nye lokatorene inn i kortet; **Avvis** beholder de gamle,
og den samme endringen foreslås ikke igjen.

```bash
uv run sentinel locators                # what is waiting
uv run sentinel locators approve 3      # or: approve all
uv run sentinel locators reject 3
```

Hver versjon av hvert element tas vare på i `.sentinel/locators.db`, et lite
dokumentlager: siden (opprinnelse og sti), elementet (tagg, tekst, id, test-id,
klasser og så videre) og de rangerte lokatorene. Kortfilen er fortsatt
sannhetskilden for avspillinger, så CI og kolleger trenger ikke annet enn kortene.

Hvis alle lokatorer er døde, feiler trinnet; med `--sentinel-heal` finner Claude
elementet igjen, trinnet prøves på nytt og merkes **Gjennomgå** til noen godkjenner
den nye lokatoren.

## Sammenligne to systemer

For å sjekke at ett system har de samme dataene som et annet, og bringe det i
samsvar der det ikke har det:

1. **Les begge.** Lag to frie kort med de samme dataradene, ett per system, som
   åpner en post og lagrer feltene som `{{product}}.<form>.json`. En rad der
   posten ikke finnes, feiler.
2. **Sammenlign.** `uv run sentinel compare <trusted-card> <other-card>`
   sammenligner filene med samme navn og skriver ut hvilke felt som er
   forskjellige, og hvilke poster det andre systemet mangler. Det skriver
   `differences.csv`, og under `by-field` en liten tabell per felt med kolonnene
   `product`, `value` (det det pålitelige systemet har) og `current`.
   `--ignore "Created On" Owner` utelater felt.
3. **Bruk.** For hvert felt som skal rettes, lag et kort som setter det, med
   `{{product}}` og `{{value}}` i beskrivelsen, og importer tabellen for det
   feltet som dataradene. Ingenting endres før du kjører et slikt kort, så
   forskjellene kan gjennomgås først.

Sammenligningen er ren fillesing: ingen nettleser, ingen KI.
