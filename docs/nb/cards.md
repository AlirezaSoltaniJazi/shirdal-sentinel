# Kort

Del av [Sentinel-dokumentasjonen på norsk](README.md).

## Korttyper

Når du lager et kort, velger du hvordan det skal skrives.

**Trinn.** Kortet som er beskrevet over: du skriver ett trinn per linje og velger
hvilken type det er. Det gir mest kontroll og bruker færrest tokens.

**Fri beskrivelse.** Du skriver testen med dine egne ord:

```yaml
name: 'Example: Record shop, free description'
kind: free
start_url: http://127.0.0.1:8765
description: |
  Search for Box. The top 5 record titles should contain "box".
  Then show only records that are in stock and check that 5 records are listed.
```

Ved **Compile & run** går Claude gjennom beskrivelsen på den ekte siden, én
instruksjon om gangen. Hver instruksjon blir kontrollert, utført og lagret som et
vanlig kompilert trinn, slik at senere kjøringer spiller det av uten KI. Verdt å
vite:

- Det koster mer å kompilere enn et trinnkort: ett kall til Claude per trinn som
  lages, og hvert kall har med hele beskrivelsen. Demokortet over trengte sju
  trinn og omtrent 0,20 $ én gang.
- En sjekk som feiler blir notert, og resten av beskrivelsen kjører likevel,
  slik at de lagrede trinnene dekker hele beskrivelsen.
- Hvis en handling feiler, eller Claude ikke kommer videre, forblir kortet
  ukompilert, og neste kompilering starter igjen fra beskrivelsen.
- Endrer du beskrivelsen (eller start-URL-en), blir trinnene utdaterte; de
  utarbeides på nytt ved neste kompilering.
- Trinnene er skrivebeskyttet. **Gjør om til et trinnkort** i menyen til kortet
  gir dem til deg for redigering for hånd.
- Vær nøyaktig om verdier og elementer. «Sjekk at resultatene ser riktige ut» gir
  Claude ingenting å kontrollere.

## Permanente og personlige kort, grupper og favoritter

**Et nytt kort er personlig.** Det lagres i `cards/local/`, en mappe git aldri
ser, så det finnes bare på din datamaskin. Hver person kan ha egne kort uten å
committe dem.

**Et permanent kort er for alle.** Slå på **Permanent kort** når du lager et
kort, eller senere i **Kortinnstillinger**. Sentinel flytter filen til `cards/`,
mappen du committer. Slår du av bryteren, går filen tilbake til `cards/local/`.
Kortet beholder id-en sin, så adressen og kjøringshistorikken blir den samme.
Eksempelkortene som følger med Sentinel, er permanente.

| | Mappe | Committet |
|---|---|---|
| Personlig kort (standard) | `cards/local/` | Nei |
| Permanent kort | `cards/` | Ja |

Et permanent kort er del av neste commit. Sjekk først at det ikke inneholder
passord eller private data: `uv run sentinel check` advarer om trinn som kan
skrive inn en hemmelighet. Hold passord utenfor filen med kortets
**Hemmeligheter**: se
[Hemmeligheter og variabler](secrets-and-variables.md#secrets-and-variables).

**Grupper.** Gi et kort en **Gruppe** i innstillingene. Tavlen viser da en fane
for den gruppen etter **Alle**. En fane finnes så lenge et kort er i gruppen.
Gruppen lagres i kortfilen, så et permanent kort tar med seg gruppen sin.

**Trepunktsmenyen.** Hvert kort på tavlen har en. Fra den kan du legge kortet i
en gruppe, ta det ut av gruppen, legge til eller fjerne tagger og slette kortet,
uten å åpne det.

**Favoritter.** Klikk på stjernen på et kort. Favorittene dine får sin egen fane.
De lagres i `.sentinel/favorites.json`, så de er bare dine.

**Søk, sortering og filtrering.** Over kortene i en fane finnes et søkefelt, en
sortering og rader med brikker. Kortene kan sorteres etter navn, dato opprettet,
siste kjøring, resultat, kjøretid eller antall trinn. Knappen ved siden av sier
hvilken vei de går, for eksempel «Nyeste først», og et klikk snur rekkefølgen.
Brikker filtrerer etter resultatet av siste kjøring, etter tagg og etter hva et
kort er: permanent eller personlig, en fri beskrivelse, trenger kompilering, har
datarader eller sjekker tilgjengelighet. Resultat- og taggbrikker utvider valget
(feilet eller stoppet); de andre brikkene snevrer det inn. Hver brikke viser hvor
mange kort i fanen som står bak den. Valget ditt huskes i nettleseren. «Dato
opprettet» følger når kortfilen ble laget.

Begge mappene kan endres i `pyproject.toml`:

```toml
[tool.sentinel]
cards_dir = "cards"              # permanent cards
local_cards_dir = "cards/local"  # personal cards
```

`uv run pytest cards` og `uv run sentinel run` kjører kortene i begge mappene. I
CI finnes bare de permanente kortene.

<a id="data-rows-one-card-many-values"></a>

## Datarader: ett kort, mange verdier

Gi et kort en liten tabell, så kjører det én gang for hver rad. Skriv
kolonnenavnene som plassholdere `{{column}}` der verdiene hører hjemme, i
beskrivelsen til et fritt kort eller i trinnene til et trinnkort. Så snart et kort
bruker en plassholder, dukker det opp en tabell **Datarader** på siden med én
kolonne per plassholder. Skriv inn radene, eller bruk **Importer CSV**: filen
trenger kolonnenavnene på første linje (komma, semikolon eller tabulator mellom
verdiene), og en kolonne passer til en plassholder når navnene stemmer overens
bortsett fra store og små bokstaver, mellomrom og tegnsetting, så `Music Genre`
fyller `{{music_genre}}`. Kolonner kortet ikke bruker, utelates, og helt tomme
rader fjernes når kortet lagres.

```yaml
description: |-
  Open https://shop.example/window
  Click "New window item", type {{code}} into the Product field,
  select the record with the same code and click Save.
  Check that the message says: Saved {{code}}
data:
- {code: R-1002}
- {code: R-1005}
```

- **Kostnad:** Claude kompilerer kortet bare med første rad. Verdiene i raden
  byttes så tilbake til plassholderne, så alle andre rader spilles av uten KI.
- **Radene er uavhengige:** en rad som feiler, stopper ikke radene etter. Siden
  for kjøringen og pytest-rapporten grupperer trinnene etter rad.
- **Ingen gjetting:** et element som bare kjennes igjen på verdien i en rad, som
  den matchende oppføringen i en oppslagsliste, finnes bare via den verdien.
  Passer verdien til ingenting, eller til flere oppføringer, feiler trinnet i
  stedet for å handle på en annen oppføring.
- **Grenser:** verdier kortere enn 3 tegn byttes ikke tilbake, og kort med
  datarader foreslår ikke reparasjoner av lokatorer.

### Fylle ut skjemaer fra datarader

Et kort som fyller ut et skjema, har vanligvis én kolonne per felt, og ikke hver
rad har noe for hvert felt.

- **En tom celle lar feltet være.** Hvert trinn som bruker den kolonnen, utelates
  for den raden og rapporteres som «Utelatt». Et trinn kan nevne en kolonne bare i
  teksten sin («åpne raden for {{country}}») for å knytte seg til den cellen.
- **`<empty>` tømmer feltet.** Bruk det i en celle når verdien skal fjernes, ikke
  hoppes over. Det virker for tekstfelt.
- **Nedtrekkslister** settes med ett enkelt `select`-trinn, enten siden bruker en
  ekte select eller en knapp som åpner en liste med valg. Valget må ha nøyaktig
  den oppgitte etiketten; tilbys det ikke, feiler trinnet.
- **Avmerkingsbokser og brytere** settes med `check` og en verdi: `Yes` krysser
  av, `No` fjerner krysset, uansett hva tilstanden var før.
- **Mange kolonner:** skriv et trinnkort med ett trinn per felt. Hvert trinn
  kompileres bare med sin egen kolonne, så «Box» som enhet skriver aldri om
  feltnavnet «Pieces per Box».

```yaml
- type: action
  text: choose {{unit}} in the Units of Measure dropdown
  options:
    verb: select
    value: '{{unit}}'
    locator: {strategy: role, value: combobox, name: Units of Measure}
- type: action
  text: set the Open for Orders switch to {{orders}}
  options:
    verb: check
    value: '{{orders}}'
    locator: {strategy: role, value: switch, name: Open for Orders}
```

Trinn som er skrevet med en lokator som disse, trenger ingen KI i det hele tatt.

## Kjøre kort

```bash
uv run pytest cards                         # replay everything, no AI
uv run pytest cards -m "smoke and not external"   # card tags are pytest markers
uv run pytest cards -m "not android and not ios"   # leave out the cards that need a device
uv run pytest cards --sentinel-compile      # let Claude compile new or edited steps
uv run pytest cards --sentinel-heal         # let Claude repair broken locators
uv run pytest cards --sentinel-headless     # hide the browser for every card
uv run pytest cards --sentinel-headed       # show it for every card
uv run pytest cards --sentinel-browser firefox    # another browser for this session
uv run pytest cards --sentinel-device iphone-15   # another device for this session
uv run pytest cards/prices.card.yaml --sentinel-from-row 61   # start at data row 61
uv run pytest cards/prices.card.yaml --sentinel-rows 13,130   # only these data rows
uv run pytest cards --sentinel-accessibility wcag22aa   # also scan every page
uv run sentinel run record-shop-demo        # same thing, by card id
```

Et nytt eller redigert trinn feiler med «needs compiling» med mindre
`--sentinel-compile` er gitt, så en CI-kjøring kan aldri bruke tokens ved et
uhell. Oppsummeringen i terminalen viser tokens og kostnad for hver økt.

### Sette en kjøring på pause og stoppe den

Mens et kort kjører i webappen, har statuslinjen **Pause** og **Stopp**. Begge
virker før neste trinn, så trinnet som pågår blir alltid ferdig først.

- **Pause** holder kjøringen med nettleseren åpen; **Fortsett** går videre med
  neste trinn.
- **Stopp** avslutter kjøringen. Kjøringen får likevel rapporten sin, merket
  *Stoppet*, og nettleseren lukkes på vanlig måte, så en lagret profil beholder
  innloggingen.
- Etter at et kort med datarader er stoppet, starter **Fortsett fra rad N** en ny
  kjøring på raden som ble avbrutt. Menyen ⋮ har **Kjør fra en valgt rad…** for å
  starte hvor som helst.
- Når rader har feilet, spiller **Kjør de N feilede radene igjen** bare av de
  radene. Menyen ⋮ har samme handling, hentet fra kortets siste kjøring.

Hva en kjøring lagrer, og når:

| Hva | Når |
|---|---|
| Filer skrevet av extract-trinn | med en gang, trinn for trinn, i `.sentinel/exports/<card-id>/` og mappen til kjøringen |
| Trinn som Claude kompilerte | når raden de ble kompilert på, er ferdig |
| Skjermbilder | med en gang |
| Rapporten for kjøringen (siden Kjøringer) | når kjøringen slutter eller stoppes |

Å stoppe mister altså aldri filer som allerede er lagret. Bare en kjøring som
avbrytes utenfra (prosessen avsluttes, datamaskinen går i dvale) mister rapporten
sin; filene blir værende.

## Søk og filtre

**Søk** i topplinjen leter i kort (navn, gruppe, tagger, beskrivelse,
trinntekster), avsnittene i veiledningen, sidene i appen og de lagrede profilene.
Enter åpner det første som blir funnet.

Siden Kjøringer filtrerer etter kort, resultat, periode, og etter kjøringer som
ble reparert, brukte Claude, har video eller kjørte på flere språk. Siden
Lokatorer filtrerer etter kort, trinn, side eller lokator, og etter status.
Dashbordet kan snevres inn til en gruppe, til tagger eller til kort etter navn.
Siden Profiler filtrerer etter navn, startside og om et kort bruker profilen.

## Dashbord

Siden Dashbord oppsummerer de siste 7, 30 eller 90 dagene: antall kjøringer,
andel beståtte sammenlignet med forrige periode, gjennomsnittlig kjøretid,
utgifter til Claude, kjøringer per dag etter resultat, en helsetabell per kort
(andel beståtte, utgifter til Claude, nylige resultater, en markering *Ustabil*
når resultatene stadig vipper), trinnene som oftest stopper kjøringer, og
tilgjengelighetsreglene som oftest brytes.

Korttabellen starter med kortet som kjørte sist, øverst. Klikk på en
kolonnetittel for å sortere etter den, og klikk igjen for å snu rekkefølgen;
valget huskes.

Tokenbruk og kostnad registreres for hver kjøring: i listen over kjøringer, på
siden for kjøringen (per kompilert trinn), i statuslinjen til kortet etter en
kjøring og i terminaloppsummeringen til pytest. En avspilling viser ingen kostnad
fordi den ikke kaller noen KI.
