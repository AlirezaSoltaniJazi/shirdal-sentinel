# Inställningar, kostnad och begränsningar

En del av [dokumentationen för Sentinel på svenska](README.md).

## Inställningar

Alla inställningar finns under `[tool.sentinel]` i `pyproject.toml`, så att
webbappen, pytest och CI delar dem. Sidan Inställningar redigerar de vanliga
(webbläsaren och dess program, enheten och fönsterstorleken, den implicita
väntetiden, internetanslutningen, user agent, skärmbilder, video,
Claude-modell, ansträngning, kostnadstak, översiktens storlek, de miljöer som
erbjuds) och skriver tillbaka dem till den filen, utan att röra resten. Ett
kort kan själv bestämma webbläsare, enhet, anslutning, väntetid och user agent.

<a id="appearance"></a>

## Utseende

På fliken **Utseende** på sidan Inställningar väljer du hur webbappen ser ut och vilket språk
den talar. Det sparas för webbläsaren du är i, inte i `pyproject.toml`, och
gäller direkt.

**Språk** erbjuder engelska, persiska, arabiska, portugisiska, nederländska,
tyska, italienska, franska, spanska, norska, svenska, finska och tjeckiska,
vart och ett med sina egna ord. Persiska och arabiska läggs ut från höger.

- Varje sida är översatt, och guiden också. Dokumentationen översätts sida för
  sida: varje språk har sina sidor under `docs/<code>/`, och en sida som inte
  är översatt ännu länkas på engelska. Det som en körning skriver ner förblir
  på engelska: vad ett steg gjorde och varför det misslyckades sparas i
  historiken och läses i CI.
- Översättningarna skrevs med Claude och har ännu inte lästs av personer som
  talar varje språk. En bättre formulering är välkommen som en issue.

| Tema | Dess färger |
|---|---|
| **Shirdal** | Guld på svart, logotypens färger. Huvudtemat |
| **Indigo** | Utseendet Sentinel hade före sin logotyp |
| **Ocean** | En lugn blågrön |
| **Plum** | En djup lila |
| **Slate** | Grått, utan egen färg |

Varje tema har en ljus och en mörk sida; brytaren i toppfältet växlar mellan
dem. Texten i varje tema håller en kontrast på 4,5 till 1 eller mer mot det den
står på, nivå AA i WCAG, ljust och mörkt. Därför fyller logotypens guld
knapparna, med mörk text på, och ett mörkare guld används för text på en ljus
sida.

**Färger för färgblinda** ändrar färgerna på resultat. Av vana är godkänt
grönt och misslyckat rött, och ungefär en man av tolv kan inte skilja det
gröna från det röda. Med brytaren på:

| Resultat | Av vana | För färgblinda |
|---|---|---|
| Godkänt, klart | Grön | Blå |
| Misslyckat, saknas | Röd | Orange |
| Kunde inte köras, behöver en titt | Bärnsten | Lila på en ljus sida, gul på en mörk |

Dessa hålls isär för de tre typerna av färgblindhet (inga tappar för rött, för
grönt eller för blått), vilket ett test kontrollerar genom att räkna ut hur
varje typ ser dem. Det når varje sida: ett resultats etiketter, kanten på ett
steg, hälsokontrollen, enheterna, en ändrad lokator. Ett resultat visas aldrig
med enbart färg: vart och ett har också en ikon och ett ord. Diagrammen i
dashboarden använder redan färger som hålls isär, och ändras inte.

## Kostnad

Mätt på demokortet med Claude CLI:s standardmodell vid tillfället (Opus 5.5):
ungefär 2 300–3 000 indata- och 170–300 utdatatokens per kompilerat steg, runt
0,015–0,02 $. Uppspelningar kostar ingenting. För att spendera mindre, ange en
mindre modell:

```toml
[tool.sentinel.claude]
model = "haiku"
```

## Begränsningar

- Webbplatser med robotskydd kan blockera automatiserade webbläsare.
  DuckDuckGo avvisar en headless webbläsare (fel 418) men fungerar i en synlig,
  så låt det medföljande DuckDuckGo-kortet köras med fönster. Google visar en
  CAPTCHA i båda fallen.
- Sidöversikten som skickas till Claude växer med sidan. En tung sida, som en
  sida med sökresultat, kan nå taket `snapshot_max_chars` (ungefär 12 000
  indatatokens per kompilerat steg). För att hålla den liten utelämnas omslag
  utan betydelse, och en lång tabell visar sina första 5 rader cell för cell,
  de nästa 40 som en rad var och resten som ett antal. Ett steg som måste agera
  på en rad längre ner behöver att tabellen filtreras eller söks först.
- Sidöversikten täcker huvuddokumentet, öppen shadow DOM och synliga iframes
  (upp till 8 ramar, 3 nivåer djupt). En lokator inuti en ram har en
  `frame:`-lista med iframe-selektorer. Tillgänglighetsskanningar täcker
  fortfarande bara huvuddokumentet.
- Safari testas genom WebKit, dess motor. Själva Safari-appen, och Internet
  Explorer, kan inte styras.
- En webbläsares version kan inte väljas ur en lista: se
  ”Webbläsarversion”.
