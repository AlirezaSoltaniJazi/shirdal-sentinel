# Kaarten

Onderdeel van de [documentatie van Sentinel in het Nederlands](README.md).

## Soorten kaarten

Als je een kaart maakt, kies je hoe je hem schrijft.

**Stappen.** De kaart die hierboven beschreven staat: je schrijft één stap per
regel en kiest het soort stap. Die geeft de meeste controle en gebruikt de
minste tokens.

**Vrije beschrijving.** Je schrijft de test in je eigen woorden:

```yaml
name: 'Example: Record shop, free description'
kind: free
start_url: http://127.0.0.1:8765
description: |
  Search for Box. The top 5 record titles should contain "box".
  Then show only records that are in stock and check that 5 records are listed.
```

Bij **Compile & run** werkt Claude de beschrijving af op de echte pagina, één
instructie tegelijk. Elke instructie wordt gecontroleerd, uitgevoerd en opgeslagen
als een gewone gecompileerde stap, zodat latere runs hem zonder AI afspelen. Goed
om te weten:

- Compileren kost meer dan bij een stappenkaart: één aanroep van Claude per
  gemaakte stap, elk met de hele beschrijving erbij. De demokaart hierboven had
  zeven stappen nodig en kostte eenmalig ongeveer $0,20.
- Een controle die faalt wordt vastgelegd en de rest van de beschrijving loopt
  toch door, zodat de opgeslagen stappen de hele beschrijving dekken.
- Als een actie faalt, of Claude niet verder kan, blijft de kaart ongecompileerd
  en begint de volgende compilatie weer bij de beschrijving.
- Wie de beschrijving (of de start-URL) bewerkt, maakt de stappen verouderd; ze
  worden bij de volgende compilatie opnieuw uitgewerkt.
- De stappen zijn alleen-lezen. **Omzetten naar een stappenkaart** in het menu
  van de kaart geeft ze aan jou om met de hand te bewerken.
- Wees precies over waarden en elementen. "Controleer of de resultaten er goed
  uitzien" geeft Claude niets om te controleren.

## Permanente en persoonlijke kaarten, groepen en favorieten

**Een nieuwe kaart is persoonlijk.** Hij wordt opgeslagen in `cards/local/`, een
map die git nooit ziet, en bestaat dus alleen op jouw computer. Iedereen kan zo
eigen kaarten hebben zonder ze te committen.

**Een permanente kaart is voor iedereen.** Zet **Permanente kaart** aan als je
een kaart maakt, of later in de **Kaartinstellingen**. Sentinel verplaatst het
bestand naar `cards/`, de map die je commit. Zet de schakelaar uit en het bestand
gaat terug naar `cards/local/`. De kaart houdt zijn id, zodat zijn adres en de
geschiedenis van zijn runs hetzelfde blijven. De voorbeeldkaarten die met
Sentinel meekomen zijn permanent.

| | Map | Gecommit |
|---|---|---|
| Persoonlijke kaart (standaard) | `cards/local/` | Nee |
| Permanente kaart | `cards/` | Ja |

Een permanente kaart hoort bij je volgende commit. Controleer eerst dat hij geen
wachtwoord of privégegevens bevat: `uv run sentinel check` waarschuwt voor
stappen die een geheim zouden kunnen typen. Houd wachtwoorden buiten het bestand
met de **Geheimen** van de kaart: zie
[Geheimen en variabelen](secrets-and-variables.md#secrets-and-variables).

**Groepen.** Geef een kaart een **Groep** in zijn instellingen. Het bord toont dan
na **Alle** een tabblad voor die groep. Een tabblad bestaat zolang er een kaart in
de groep zit. De groep wordt in het kaartbestand opgeslagen, zodat een permanente
kaart zijn groep meeneemt.

**Het menu met drie puntjes.** Elke kaart op het bord heeft er een. Daarmee kun
je de kaart aan een groep toevoegen, uit zijn groep halen, tags toevoegen of
weghalen en de kaart verwijderen, zonder hem te openen.

**Favorieten.** Klik op de ster van een kaart. Je favorieten krijgen een eigen
tabblad. Ze worden opgeslagen in `.sentinel/favorites.json` en zijn dus alleen
van jou.

**Zoeken, sorteren en filteren.** Boven de kaarten van een tabblad staan een
zoekvak, een sortering en rijen chips. De kaarten kunnen worden gesorteerd op
naam, aanmaakdatum, laatste run, resultaat, looptijd of aantal stappen. De knop
ernaast zegt in welke richting ze lopen, zoals "Nieuwste eerst", en een klik
draait de volgorde om. Chips filteren op het resultaat van de laatste run, op tag
en op wat een kaart is: permanent of persoonlijk, een vrije beschrijving, nog te
compileren, met gegevensrijen of met een toegankelijkheidscontrole. Resultaat- en
tagchips verbreden de keuze (mislukt of gestopt); de andere chips vernauwen haar.
Elke chip toont hoeveel kaarten van het tabblad erachter zitten. Je keuze wordt in
de browser bewaard. "Aanmaakdatum" volgt het moment waarop het kaartbestand is
gemaakt.

Beide mappen kun je wijzigen in `pyproject.toml`:

```toml
[tool.sentinel]
cards_dir = "cards"              # permanent cards
local_cards_dir = "cards/local"  # personal cards
```

`uv run pytest cards` en `uv run sentinel run` draaien de kaarten van beide
mappen. In CI bestaan alleen de permanente kaarten.

<a id="data-rows-one-card-many-values"></a>

## Gegevensrijen: één kaart, veel waarden

Geef een kaart een kleine tabel en hij draait één keer voor elke rij. Schrijf de
kolomnamen als plaatshouders `{{column}}` op de plek waar de waarden horen, in de
beschrijving van een vrije kaart of in de stappen van een stappenkaart. Zodra een
kaart een plaatshouder gebruikt, verschijnt op zijn pagina een tabel
**Gegevensrijen** met één kolom per plaatshouder. Typ de rijen in, of gebruik
**CSV importeren**: het bestand heeft de kolomnamen op de eerste regel nodig
(komma's, puntkomma's of tabs tussen de waarden), en een kolom hoort bij een
plaatshouder als de namen overeenkomen, los van hoofdletters, spaties en
leestekens, zodat `Music Genre` de plaatshouder `{{music_genre}}` vult. Kolommen
die de kaart niet gebruikt worden weggelaten, en helemaal lege rijen vallen weg
als de kaart wordt opgeslagen.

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

- **Kosten:** Claude compileert de kaart alleen met de eerste rij. De waarden van
  de rij worden daarna weer vervangen door de plaatshouders, zodat elke andere
  rij zonder AI wordt afgespeeld.
- **Rijen staan los van elkaar:** een rij die faalt houdt de rijen erna niet
  tegen. De pagina van de run en het pytest-rapport groeperen de stappen per rij.
- **Geen gokwerk:** een element dat alleen aan de waarde van een rij te herkennen
  is, zoals het passende item van een opzoeklijst, wordt alleen via die waarde
  gevonden. Past de waarde bij niets, of bij meerdere items, dan faalt de stap in
  plaats van op een ander item te werken.
- **Grenzen:** waarden korter dan 3 tekens worden niet teruggezet, en kaarten met
  gegevensrijen stellen geen locatorreparaties voor.

### Formulieren invullen vanuit gegevensrijen

Een kaart die een formulier invult, heeft meestal één kolom per veld, en niet elke
rij heeft voor elk veld iets.

- **Een lege cel laat het veld met rust.** Elke stap die die kolom gebruikt, wordt
  voor die rij weggelaten en gemeld als "Weggelaten". Een stap kan een kolom alleen
  in zijn tekst noemen ("open de rij van {{country}}") om zich aan die cel te
  binden.
- **`<empty>` maakt het veld leeg.** Gebruik het in een cel als de waarde
  verwijderd moet worden, niet overgeslagen. Het werkt voor tekstvelden.
- **Keuzelijsten** worden ingesteld met één `select`-stap, of de pagina nu een
  echte select gebruikt of een knop die een lijst met opties opent. De optie moet
  precies het opgegeven label hebben; wordt die niet aangeboden, dan faalt de
  stap.
- **Selectievakjes en schakelaars** worden ingesteld met `check` en een waarde:
  `Yes` vinkt aan, `No` vinkt uit, wat de toestand ook was.
- **Veel kolommen:** schrijf een stappenkaart met één stap per veld. Elke stap
  wordt alleen met zijn eigen kolom gecompileerd, zodat "Box" als eenheid nooit de
  veldnaam "Pieces per Box" herschrijft.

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

Stappen die met een locator zoals deze zijn geschreven, hebben helemaal geen AI
nodig.

## Kaarten draaien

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

Een nieuwe of bewerkte stap faalt met "needs compiling" tenzij
`--sentinel-compile` is opgegeven, zodat een CI-run nooit per ongeluk tokens kan
uitgeven. De samenvatting in de terminal toont de tokens en kosten van elke
sessie.

### Een run pauzeren en stoppen

Terwijl een kaart in de webapp draait, heeft zijn statusregel **Pauzeren** en
**Stoppen**. Beide werken vóór de volgende stap, dus de lopende stap wordt altijd
eerst afgemaakt.

- **Pauzeren** houdt de run vast met de browser open; **Doorgaan** gaat verder
  met de volgende stap.
- **Stoppen** beëindigt de run. De run krijgt toch zijn rapport, gemarkeerd als
  *Gestopt*, en de browser sluit op de gewone manier, zodat een opgeslagen profiel
  zijn aanmelding houdt.
- Na het stoppen van een kaart met gegevensrijen start **Doorgaan vanaf rij N**
  een nieuwe run bij de rij die werd onderbroken. Het ⋮-menu heeft **Vanaf een
  gekozen rij draaien…** om waar dan ook te beginnen.
- Als er rijen zijn mislukt, speelt **De N mislukte rijen opnieuw draaien** alleen
  die rijen opnieuw af. Het ⋮-menu heeft dezelfde actie, genomen uit de laatste
  run van de kaart.

Wat een run opslaat, en wanneer:

| Wat | Wanneer |
|---|---|
| Bestanden geschreven door extract-stappen | meteen, stap voor stap, in `.sentinel/exports/<card-id>/` en de map van de run |
| Stappen die Claude compileerde | als de rij waarop ze zijn gecompileerd klaar is |
| Schermafbeeldingen | meteen |
| Het rapport van de run (pagina Runs) | als de run eindigt of wordt gestopt |

Stoppen verliest dus nooit bestanden die al waren opgeslagen. Alleen een run die
van buitenaf wordt afgebroken (het proces eindigt, de computer gaat slapen)
verliest zijn rapport; zijn bestanden blijven.

## Zoeken en filters

**Zoeken** in de bovenbalk kijkt in kaarten (naam, groep, tags, beschrijving,
teksten van stappen), de onderdelen van de gids, de pagina's van de app en de
opgeslagen profielen. Enter opent het eerste wat gevonden is.

De pagina Runs filtert op kaart, resultaat, periode, en op runs die zijn
gerepareerd, Claude gebruikten, een video hebben of in meerdere talen draaiden. De
pagina Locators filtert op kaart, stap, pagina of locator, en op status. Het
Dashboard kan worden beperkt tot een groep, tot tags of tot kaarten op naam. De
pagina Profielen filtert op naam, startpagina en of een kaart het profiel
gebruikt.

## Dashboard

De pagina Dashboard vat de laatste 7, 30 of 90 dagen samen: aantal runs,
slagingspercentage vergeleken met de vorige periode, gemiddelde looptijd, uitgaven
aan Claude, runs per dag naar resultaat, een gezondheidstabel per kaart
(slagingspercentage, uitgaven aan Claude, recente resultaten, een markering
*Wisselvallig* als de resultaten blijven omslaan), de stappen die runs het vaakst
stoppen en de toegankelijkheidsregels die het vaakst worden overtreden.

De kaartentabel begint met de kaart die het laatst draaide bovenaan. Klik op de
titel van een kolom om erop te sorteren, en nog eens om de volgorde om te draaien;
de keuze wordt onthouden.

Tokengebruik en kosten worden voor elke run vastgelegd: in de lijst met runs, op
de pagina van de run (per gecompileerde stap), in de statusbalk van de kaart na
een run en in de terminalsamenvatting van pytest. Een herhaling toont geen kosten,
omdat die geen AI aanroept.
