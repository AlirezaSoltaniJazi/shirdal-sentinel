# Instellingen, kosten en grenzen

Onderdeel van de [documentatie van Sentinel in het Nederlands](README.md).

## Instellingen

Alle instellingen staan onder `[tool.sentinel]` in `pyproject.toml`, zodat de
webapp, pytest en de CI ze delen. De pagina Instellingen bewerkt de gangbare
(de browser en zijn programma, het apparaat en de venstergrootte, de impliciete
wachttijd, de internetverbinding, de user agent, screenshots, video, het
Claude-model, de inspanning, het bestedingsplafond, de grootte van het overzicht,
de aangeboden omgevingen) en schrijft ze terug naar dat bestand, zonder de rest
aan te raken. Een kaart kan browser, apparaat, verbinding, wachttijd en user
agent zelf bepalen.

<a id="appearance"></a>

## Weergave

Het tabblad **Weergave** van de pagina Instellingen kiest hoe de webapp eruitziet en
welke taal hij spreekt. Dat wordt bewaard voor de browser waarin je zit, niet
in `pyproject.toml`, en geldt meteen.

**Taal** biedt Engels, Perzisch, Arabisch, Portugees, Nederlands, Duits,
Italiaans, Frans, Spaans, Noors, Zweeds, Fins en Tsjechisch aan, elk in de
eigen woorden. Perzisch en Arabisch worden van rechts opgebouwd.

- Elke pagina is vertaald, en de gids ook. De documentatie wordt pagina voor
  pagina vertaald: elke taal heeft zijn pagina's onder `docs/<code>/`, en een
  pagina die nog niet vertaald is, wordt in het Engels gelinkt. Wat een run
  vastlegt, blijft in het Engels: wat een stap deed en waarom hij mislukte,
  wordt in de geschiedenis bewaard en in de CI gelezen.
- De vertalingen zijn met Claude geschreven en nog niet gelezen door mensen die
  de taal spreken. Een betere formulering is welkom als issue.

| Thema | De kleuren |
|---|---|
| **Shirdal** | Goud op zwart, de kleuren van het logo. Het hoofdthema |
| **Indigo** | Het uiterlijk dat Sentinel had vóór het logo |
| **Ocean** | Een rustig blauwgroen |
| **Plum** | Een diep paars |
| **Slate** | Grijs, zonder eigen kleur |

Elk thema heeft een lichte en een donkere kant; de schakelaar in de bovenste
balk wisselt ertussen. De tekst van elk thema houdt een contrast van 4,5 op 1
of meer met de ondergrond, het niveau AA van WCAG, licht en donker. Daarom
vult het goud van het logo de knoppen, met donkere tekst erop, en wordt voor
tekst op een lichte pagina een donkerder goud gebruikt.

**Kleuren voor kleurenblinde mensen** verandert de kleuren van resultaten.
Gewoonlijk is geslaagd groen en mislukt rood, en ongeveer één op de twaalf
mannen kan dat groen niet van dat rood onderscheiden. Met de schakelaar aan:

| Resultaat | Gewoonlijk | Voor kleurenblinde mensen |
|---|---|---|
| Geslaagd, klaar | Groen | Blauw |
| Mislukt, ontbreekt | Rood | Oranje |
| Kon niet draaien, moet bekeken worden | Amber | Paars op een lichte pagina, geel op een donkere |

Deze blijven te onderscheiden bij de drie soorten kleurenblindheid (geen kegels
voor rood, voor groen of voor blauw), wat een test controleert door uit te
rekenen hoe elke soort ze ziet. Het bereikt elke pagina: de labels van een
resultaat, de rand van een stap, de gezondheidscheck, de apparaten, een
gewijzigde locator. Een resultaat wordt nooit alleen met kleur aangegeven: elk
heeft ook een pictogram en een woord. De grafieken van het dashboard gebruiken
al kleuren die te onderscheiden blijven, en veranderen niet.

## Kosten

Gemeten op de demokaart met het standaardmodel van de Claude CLI op dat moment
(Opus 5.5): ongeveer 2.300–3.000 invoer- en 170–300 uitvoertokens per
gecompileerde stap, ruwweg $ 0,015–0,02. Afspelen kost niets. Om minder uit te
geven, stel je een kleiner model in:

```toml
[tool.sentinel.claude]
model = "haiku"
```

## Grenzen

- Sites met botbescherming kunnen geautomatiseerde browsers blokkeren.
  DuckDuckGo weigert een headless browser (fout 418) maar werkt in een
  zichtbare, dus laat de meegeleverde DuckDuckGo-kaart met venster draaien.
  Google toont hoe dan ook een CAPTCHA.
- Het overzicht van de pagina dat naar Claude gaat, groeit met de pagina. Een
  zware pagina zoals een pagina met zoekresultaten kan de grens
  `snapshot_max_chars` bereiken (ongeveer 12.000 invoertokens per
  gecompileerde stap). Om het klein te houden, worden omhulsels zonder
  betekenis weggelaten en toont een lange tabel de eerste 5 rijen cel voor
  cel, de volgende 40 als één regel elk en de rest als een aantal. Een stap die
  op een rij verderop moet werken, heeft de tabel eerst gefilterd of doorzocht
  nodig.
- Het overzicht van de pagina omvat het hoofddocument, open shadow DOM en
  zichtbare iframes (tot 8 frames, 3 niveaus diep). Een locator binnen een
  frame draagt een lijst `frame:` met iframe-selectors.
  Toegankelijkheidsscans omvatten nog steeds alleen het hoofddocument.
- Safari wordt getest via WebKit, de engine. De Safari-app zelf, en Internet
  Explorer, kunnen niet worden aangestuurd.
- De versie van een browser kan niet uit een lijst gekozen worden: zie
  "Browserversie".
