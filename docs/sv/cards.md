# Kort

Del av [Sentinels dokumentation på svenska](README.md).

## Korttyper

När du skapar ett kort väljer du hur det ska skrivas.

**Steg.** Kortet som beskrivs ovan: du skriver ett steg per rad och väljer vilken
typ det är. Det ger mest kontroll och använder minst tokens.

**Fri beskrivning.** Du skriver testet med dina egna ord:

```yaml
name: 'Example: Record shop, free description'
kind: free
start_url: http://127.0.0.1:8765
description: |
  Search for Box. The top 5 record titles should contain "box".
  Then show only records that are in stock and check that 5 records are listed.
```

Vid **Compile & run** går Claude igenom beskrivningen på den riktiga sidan, en
instruktion i taget. Varje instruktion kontrolleras, utförs och sparas som ett
vanligt kompilerat steg, så att senare körningar spelar upp det utan AI. Bra att
veta:

- Det kostar mer att kompilera än ett stegkort: ett anrop till Claude per steg som
  skapas, och varje anrop har med hela beskrivningen. Demokortet ovan behövde sju
  steg och ungefär 0,20 $ en gång.
- En kontroll som misslyckas antecknas och resten av beskrivningen körs ändå, så
  att de sparade stegen täcker hela beskrivningen.
- Om en åtgärd misslyckas, eller Claude inte kommer vidare, förblir kortet
  okompilerat och nästa kompilering börjar om från beskrivningen.
- Ändrar du beskrivningen (eller start-URL:en) blir stegen inaktuella; de tas
  fram på nytt vid nästa kompilering.
- Stegen är skrivskyddade. **Konvertera till ett stegkort** i kortets meny lämnar
  över dem till dig för redigering för hand.
- Var exakt med värden och element. ”Kontrollera att resultaten ser rätt ut” ger
  Claude ingenting att kontrollera.

## Permanenta och personliga kort, grupper och favoriter

**Ett nytt kort är personligt.** Det sparas i `cards/local/`, en mapp som git
aldrig ser, så det finns bara på din dator. Var och en kan ha egna kort utan att
committa dem.

**Ett permanent kort är för alla.** Slå på **Permanent kort** när du skapar ett
kort, eller senare i **Kortinställningar**. Sentinel flyttar filen till `cards/`,
mappen som du committar. Slår du av reglaget går filen tillbaka till
`cards/local/`. Kortet behåller sitt id, så adressen och körningshistoriken förblir
desamma. Exempelkorten som följer med Sentinel är permanenta.

| | Mapp | Committad |
|---|---|---|
| Personligt kort (standard) | `cards/local/` | Nej |
| Permanent kort | `cards/` | Ja |

Ett permanent kort ingår i din nästa commit. Kontrollera först att det inte
innehåller lösenord eller privata uppgifter: `uv run sentinel check` varnar för
steg som kan skriva in en hemlighet. Håll lösenord utanför filen med kortets
**Hemligheter**: se
[Hemligheter och variabler](secrets-and-variables.md#secrets-and-variables).

**Grupper.** Ge ett kort en **Grupp** i dess inställningar. Tavlan visar då en
flik för den gruppen efter **Alla**. En flik finns så länge ett kort finns i
gruppen. Gruppen sparas i kortfilen, så ett permanent kort tar med sig sin grupp.

**Trepunktsmenyn.** Varje kort på tavlan har en. Från den kan du lägga kortet i en
grupp, ta bort det ur gruppen, lägga till eller ta bort taggar och radera kortet,
utan att öppna det.

**Favoriter.** Klicka på stjärnan på ett kort. Dina favoriter får en egen flik. De
sparas i `.sentinel/favorites.json`, så de är bara dina.

**Söka, sortera och filtrera.** Ovanför korten på en flik finns en sökruta, en
sortering och rader med chips. Korten kan sorteras efter namn, skapandedatum,
senaste körning, resultat, körtid eller antal steg. Knappen bredvid säger åt
vilket håll de går, till exempel ”Nyaste först”, och ett klick vänder ordningen.
Chips filtrerar efter resultatet av senaste körningen, efter tagg och efter vad
ett kort är: permanent eller personligt, en fri beskrivning, behöver kompileras,
har datarader eller kontrollerar tillgänglighet. Resultat- och taggchips vidgar
urvalet (misslyckad eller stoppad); de andra chipsen smalnar av det. Varje chip
visar hur många kort på fliken som finns bakom det. Ditt val sparas i
webbläsaren. ”Skapandedatum” följer när kortfilen skapades.

Båda mapparna kan ändras i `pyproject.toml`:

```toml
[tool.sentinel]
cards_dir = "cards"              # permanent cards
local_cards_dir = "cards/local"  # personal cards
```

`uv run pytest cards` och `uv run sentinel run` kör korten i båda mapparna. I CI
finns bara de permanenta korten.

<a id="data-rows-one-card-many-values"></a>

## Datarader: ett kort, många värden

Ge ett kort en liten tabell så körs det en gång för varje rad. Skriv
kolumnnamnen som platshållare `{{column}}` där värdena hör hemma, i beskrivningen
av ett fritt kort eller i stegen i ett stegkort. Så snart ett kort använder en
platshållare dyker en tabell **Datarader** upp på dess sida, med en kolumn per
platshållare. Skriv in raderna, eller använd **Importera CSV**: filen behöver
kolumnnamnen på första raden (komman, semikolon eller tabbar mellan värdena), och
en kolumn hör till en platshållare när namnen stämmer överens bortsett från
versaler, mellanslag och skiljetecken, så `Music Genre` fyller `{{music_genre}}`.
Kolumner som kortet inte använder utelämnas, och helt tomma rader tas bort när
kortet sparas.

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

- **Kostnad:** Claude kompilerar kortet bara med första raden. Radens värden byts
  sedan tillbaka mot platshållarna, så alla andra rader spelas upp utan AI.
- **Raderna är oberoende:** en rad som misslyckas stoppar inte raderna efter.
  Körningens sida och pytest-rapporten grupperar stegen per rad.
- **Ingen gissning:** ett element som bara känns igen på en rads värde, som den
  matchande posten i en uppslagslista, hittas bara via det värdet. Om värdet inte
  matchar något, eller matchar flera poster, misslyckas steget i stället för att
  agera på en annan post.
- **Gränser:** värden kortare än 3 tecken byts inte tillbaka, och kort med
  datarader föreslår inga reparationer av lokatorer.

### Fylla i formulär från datarader

Ett kort som fyller i ett formulär har oftast en kolumn per fält, och inte varje
rad har något för varje fält.

- **En tom cell lämnar fältet i fred.** Varje steg som använder den kolumnen
  utelämnas för den raden och rapporteras som ”Utelämnat”. Ett steg kan nämna en
  kolumn bara i sin text (”öppna raden för {{country}}”) för att knyta sig till den
  cellen.
- **`<empty>` tömmer fältet.** Använd det i en cell när värdet ska tas bort, inte
  hoppas över. Det fungerar för textfält.
- **Rullgardinslistor** ställs in med ett enda `select`-steg, oavsett om sidan
  använder en riktig select eller en knapp som öppnar en lista med alternativ.
  Alternativet måste ha exakt den angivna etiketten; erbjuds det inte misslyckas
  steget.
- **Kryssrutor och reglage** ställs in med `check` och ett värde: `Yes` kryssar i,
  `No` kryssar ur, oavsett vad läget var innan.
- **Många kolumner:** skriv ett stegkort med ett steg per fält. Varje steg
  kompileras bara med sin egen kolumn, så ”Box” som enhet skriver aldrig om
  fältnamnet ”Pieces per Box”.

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

Steg som är skrivna med en lokator som dessa behöver ingen AI alls.

## Köra kort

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

Ett nytt eller ändrat steg misslyckas med ”needs compiling” om inte
`--sentinel-compile` anges, så en CI-körning kan aldrig råka spendera tokens.
Sammanfattningen i terminalen visar tokens och kostnad för varje session.

### Pausa och stoppa en körning

Medan ett kort körs i webbappen har dess statusrad **Pausa** och **Stoppa**. Båda
verkar före nästa steg, så det pågående steget blir alltid klart först.

- **Pausa** håller kvar körningen med webbläsaren öppen; **Fortsätt** går vidare
  med nästa steg.
- **Stoppa** avslutar körningen. Körningen får ändå sin rapport, markerad
  *Stoppad*, och webbläsaren stängs på vanligt sätt, så en sparad profil behåller
  sin inloggning.
- Efter att ett kort med datarader har stoppats startar **Fortsätt från rad N** en
  ny körning på raden som avbröts. Menyn ⋮ har **Kör från en vald rad…** för att
  börja var som helst.
- När rader har misslyckats spelar **Kör de N misslyckade raderna igen** upp bara
  de raderna. Menyn ⋮ har samma åtgärd, hämtad från kortets senaste körning.

Vad en körning sparar, och när:

| Vad | När |
|---|---|
| Filer som skrivits av extract-steg | direkt, steg för steg, i `.sentinel/exports/<card-id>/` och körningens mapp |
| Steg som Claude kompilerade | när raden de kompilerades på är klar |
| Skärmbilder | direkt |
| Körningens rapport (sidan Körningar) | när körningen slutar eller stoppas |

Att stoppa förlorar alltså aldrig filer som redan sparats. Bara en körning som
avbryts utifrån (processen avslutas, datorn går i viloläge) förlorar sin rapport;
dess filer finns kvar.

## Sökning och filter

**Sök** i övre fältet letar i kort (namn, grupp, taggar, beskrivning, stegtexter),
avsnitten i guiden, appens sidor och de sparade profilerna. Enter öppnar det första
som hittas.

Sidan Körningar filtrerar efter kort, resultat, period, och efter körningar som
reparerades, använde Claude, har video eller kördes på flera språk. Sidan
Lokatorer filtrerar efter kort, steg, sida eller lokator, och efter status.
Dashboarden kan begränsas till en grupp, till taggar eller till kort efter namn.
Sidan Profiler filtrerar efter namn, startsida och om ett kort använder profilen.

## Dashboard

Sidan Dashboard sammanfattar de senaste 7, 30 eller 90 dagarna: antal körningar,
andel godkända jämfört med föregående period, genomsnittlig körtid, kostnad för
Claude, körningar per dag efter resultat, en hälsotabell per kort (andel godkända,
kostnad för Claude, senaste resultat, en markering *Instabil* när resultaten hela
tiden växlar), stegen som oftast stoppar körningar och tillgänglighetsreglerna som
oftast bryts.

Korttabellen börjar med kortet som kördes senast överst. Klicka på en kolumnrubrik
för att sortera efter den, och klicka igen för att vända ordningen; valet sparas.

Tokenanvändning och kostnad registreras för varje körning: i listan över
körningar, på körningens sida (per kompilerat steg), i kortets statusfält efter en
körning och i pytests terminalsammanfattning. En uppspelning visar ingen kostnad
eftersom den inte anropar någon AI.
