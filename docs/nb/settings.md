# Innstillinger, kostnad og begrensninger

Del av [dokumentasjonen for Sentinel på norsk](README.md).

## Innstillinger

Alle innstillinger ligger under `[tool.sentinel]` i `pyproject.toml`, slik at
webappen, pytest og CI deler dem. Innstillinger-siden redigerer de vanlige
(nettleseren og programmet dens, enheten og vindusstørrelsen, den implisitte
ventetiden, internettforbindelsen, user agent, skjermbilder, video,
Claude-modell, innsats, utgiftstak, størrelsen på oversikten, miljøene som
tilbys) og skriver dem tilbake til den filen, uten å røre resten. Et kort kan
selv bestemme nettleser, enhet, tilkobling, ventetid og user agent.

<a id="appearance"></a>

## Utseende

I fanen **Utseende** på Innstillinger-siden velger du hvordan webappen ser ut og hvilket
språk den snakker. Dette lagres for nettleseren du er i, ikke i
`pyproject.toml`, og gjelder med én gang.

**Språk** tilbyr engelsk, persisk, arabisk, portugisisk, nederlandsk, tysk,
italiensk, fransk, spansk, norsk, svensk, finsk og tsjekkisk, hvert med sine
egne ord. Persisk og arabisk legges ut fra høyre.

- Hver side er oversatt, og veiledningen også. Dokumentasjonen oversettes side
  for side: hvert språk har sidene sine under `docs/<code>/`, og en side som
  ikke er oversatt ennå, lenkes på engelsk. Det en kjøring skriver ned, forblir
  på engelsk: hva et trinn gjorde og hvorfor det feilet, beholdes i historikken
  og leses i CI.
- Oversettelsene ble skrevet med Claude og er ennå ikke lest av folk som
  snakker hvert språk. En bedre formulering er velkommen som en issue.

| Tema | Fargene |
|---|---|
| **Shirdal** | Gull på svart, logoens farger. Hovedtemaet |
| **Indigo** | Utseendet Sentinel hadde før logoen |
| **Ocean** | En rolig blågrønn |
| **Plum** | En dyp lilla |
| **Slate** | Grå, uten egen farge |

Hvert tema har en lys og en mørk side; bryteren i topplinjen bytter mellom dem.
Teksten i hvert tema holder en kontrast på 4,5 til 1 eller mer mot det den står
på, nivå AA i WCAG, lyst og mørkt. Derfor fyller gullet fra logoen knappene,
med mørk tekst på, og et mørkere gull brukes til tekst på en lys side.

**Farger for fargeblinde** endrer fargene på resultater. Av vane er bestått
grønt og feilet rødt, og omtrent én av tolv menn kan ikke skille det grønne fra
det røde. Med bryteren på:

| Resultat | Av vane | For fargeblinde |
|---|---|---|
| Bestått, klar | Grønn | Blå |
| Feilet, mangler | Rød | Oransje |
| Kunne ikke kjøre, trenger en titt | Rav | Lilla på en lys side, gul på en mørk |

Disse holder seg atskilt for de tre typene fargeblindhet (ingen tapper for
rødt, for grønt eller for blått), noe en test sjekker ved å regne ut hvordan
hver type ser dem. Det når hver side: merkene for et resultat, kanten av et
trinn, helsesjekken, enhetene, en endret lokator. Et resultat vises aldri med
farge alene: hvert har også et ikon og et ord. Diagrammene på dashbordet
bruker allerede farger som holder seg atskilt, og endres ikke.

## Kostnad

Målt på demokortet med standardmodellen til Claude CLI på det tidspunktet
(Opus 5.5): omtrent 2 300–3 000 inndata- og 170–300 utdatatokens per kompilert
trinn, rundt 0,015–0,02 $. Avspillinger koster ingenting. For å bruke mindre,
sett en mindre modell:

```toml
[tool.sentinel.claude]
model = "haiku"
```

## Begrensninger

- Nettsteder med robotbeskyttelse kan blokkere automatiserte nettlesere.
  DuckDuckGo avviser en headless nettleser (feil 418), men virker i en synlig,
  så la det medfølgende DuckDuckGo-kortet kjøre med vindu. Google viser en
  CAPTCHA uansett.
- Sideoversikten som sendes til Claude, vokser med siden. En tung side, som en
  side med søkeresultater, kan nå taket `snapshot_max_chars` (omtrent 12 000
  inndatatokens per kompilert trinn). For å holde den liten utelates
  omslag uten mening, og en lang tabell viser de første 5 radene celle for
  celle, de neste 40 som én linje hver og resten som et antall. Et trinn som må
  virke på en rad lenger ned, trenger at tabellen filtreres eller søkes i først.
- Sideoversikten dekker hoveddokumentet, åpen shadow DOM og synlige iframes
  (opptil 8 rammer, 3 nivåer dypt). En lokator inne i en ramme har en
  `frame:`-liste med iframe-selektorer. Tilgjengelighetsskanninger dekker
  fortsatt bare hoveddokumentet.
- Safari testes gjennom WebKit, motoren. Selve Safari-appen, og Internet
  Explorer, kan ikke styres.
- Versjonen av en nettleser kan ikke velges fra en liste: se
  «Nettleserversjon».
