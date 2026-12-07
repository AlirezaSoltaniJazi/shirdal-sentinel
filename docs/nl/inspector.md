# Inspector

Onderdeel van de [documentatie van Sentinel in het Nederlands](README.md).

Welke locator vindt een element? De Inspector toont een pagina in een browser,
of het scherm van een apparaat, als afbeelding. Druk op een element en je
krijgt de locators ervan. Open hem met **Inspector** op de pagina Kaarten, of
met de knop Inspector in de rij van een draaiend apparaat op de pagina
Apparaten, en kies bovenaan een browser of een apparaat.

- **Een element kiezen.** Druk op een element in de afbeelding. De pagina
  markeert het en toont wat het is: de soort, het id, de tekst, het label, de
  hint en de staat. Daaronder staan de locators die het vinden en niets
  anders, in de volgorde waarin een kaart ze probeert: de eerste is de
  hoofdlocator, de rest de terugvalopties.
- **Een druk op een deel van een bedieningselement kiest het element zelf.**
  Een knop bestaat vaak uit kleinere stukjes, zoals een span die de woorden
  tekent. Het id, de naam en het test id (`data-testid`) zitten op de knop,
  dus een druk ergens in een knop, link of veld kiest die, en een druk op een
  label kiest het bijbehorende veld. **Alleen dat deel kiezen** geeft dan het
  stukje zelf. Een stukje met een eigen test id wordt gekozen zoals het is.
- **Waar het in zit** kiest het element waarin het gekozen element staat,
  zoals de rij van een tekst. **Elk element** toont ze allemaal, voor een
  element dat moeilijk te bereiken is.
- **Aan een kaart toevoegen** maakt er een stap van: een klik of een tik,
  getypte tekst, een controle dat het zichtbaar is, of een controle van wat
  het toont. De stap komt aan het einde van een kaart van dat platform, of in
  een nieuwe kaart: voor de app op het scherm, of een die eerst de pagina
  opent.
- De kopieerknop naast een locator kopieert hem in de vorm `locator: {...}`,
  om te plakken in de opties van een stap onder **Details**.
- **Opslaan als element** bewaart het gekozen element onder een naam in de
  bibliotheek van [opgeslagen elementen](saved-elements.md), voor dit platform
  of als gemeenschappelijk, zodat stappen het bij die naam gebruiken.
- **Op de pagina klikken** (op een apparaat: **Op het scherm tikken**) maakt
  van een druk op de afbeelding een klik of een tik. De pijlen scrollen of
  vegen, en de knoppen ernaast gaan terug, drukken op Enter, laden de pagina
  opnieuw of drukken op Home. Tekst die eronder wordt getypt, gaat naar het
  veld met de cursor. Na elk van deze handelingen wordt de afbeelding opnieuw
  gelezen. **Opnieuw kijken** leest hem opnieuw na een verandering die vanzelf
  gebeurde.

**Timen**, boven de locators van een gekozen element, probeert ze nu elk en
schrijft ernaast hoe lang het zoeken duurde: het middelste van vijf pogingen,
en hoeveel elementen hij vindt als dat er niet één is.

- **In een browser** wordt de pagina voor elke locator bevraagd, dus elk heeft
  een eigen tijd, en een trage valt op.
- **Op een apparaat** leest Sentinel het scherm één keer en zoekt in wat het
  heeft gelezen. Het lezen kost bijna alle tijd en is hetzelfde welke locator
  het ook is: de pagina zegt hoe lang het duurde, en de tijd naast elke
  locator is alleen het zoeken. Op een apparaat is dus geen locator de trage,
  en de juiste keuze is degene die het element blijft vinden als de app
  verandert: een id vóór een tekst, een tekst vóór een pad.

Een stap die hier wordt toegevoegd, draagt zijn locators als opties, dus hij
gebruikt nooit Claude:

```yaml
- type: action
  text: tap the button Search
  options:
    verb: click
    locator: {strategy: test_id, value: search_button}
    fallbacks:
    - {strategy: role, value: button, name: Search}
    - {strategy: text, value: Search}
```

Elke locator wordt op de pagina of het scherm geprobeerd voordat hij wordt
getoond, net als die van een gecompileerde stap: een id of naam die meerdere
elementen delen, wordt weggelaten. Een element zonder eigen id, tekst of label
wordt alleen gevonden via zijn plek in de boom, wat breekt als de opmaak
verandert.

**Een browser.** Typ een adres en druk op **Openen**. De browser is die waarin
een kaart draait, volgens de instellingen, en **Browsersessie** opent hem met
een opgeslagen profiel, al ingelogd. Hij heeft geen venster: de afbeelding op
de pagina is de browser. **Zijn venster tonen** opent hem met een eigen
venster, om de pagina ook daar te gebruiken; druk daarna op **Opnieuw
kijken**. Wat wordt getoond, is wat zichtbaar is in het venster: scroll om de
rest te bereiken. Wat in een ingesloten pagina (een iframe) staat, wordt niet
getoond: het frame is één element.

**Een apparaat.** De pagina heeft Appium nodig, net als kaarten, en houdt het
apparaat vast zolang ze open is. Kijken verandert niets op het apparaat. Een
kaart die op dat apparaat draait, neemt het over; **Opnieuw kijken** maakt
weer verbinding met het apparaat.

**Schermafbeeldingen en opnamen.** **Schermafbeelding maken** en
**Opname starten**, bovenaan, leggen de pagina of het scherm vast dat de
Inspector toont; **Opname stoppen** beëindigt de opname. Beide worden bewaard
in de bibliotheek [Schermopnamen](captures.md) en genoemd zoals de pagina
Schermopnamen ze noemt. Een echte iPhone wordt alleen hier vastgelegd: Appium
neemt hem op, hooguit een halfuur, met een programma dat `ffmpeg` heet. Een
Appium die Sentinel start, krijgt de FFmpeg te leen die met Sentinel meekomt;
een die u zelf start, heeft FFmpeg in zijn PATH nodig (`brew install ffmpeg`).
Een Android-apparaat en een iOS-simulator worden opgenomen zoals de pagina
Schermopnamen ze opneemt.

Hier geprobeerd in Chrome met de demosite, en op een Android 16-emulator en
een iOS 26.5-simulator met de demo-app Record Shop: op elk is een kaart die
alleen met de Inspector is gebouwd zonder AI geslaagd. Niet geprobeerd: een
echte telefoon; een echte iPhone.
