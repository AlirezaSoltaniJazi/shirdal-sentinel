# Schermopnamen

Onderdeel van de [documentatie van Sentinel in het Nederlands](README.md).

De pagina **Schermopnamen**, onder **Resultaten** in het menu, maakt
schermafbeeldingen en schermopnamen en bewaart ze in een bibliotheek. Kies wat
u wilt vastleggen en druk op **Schermafbeelding maken** of **Opname starten**,
en op **Opname stoppen** om een opname te beëindigen. Elke opname wordt
opgeslagen in de map en het formaat die in de instellingen gekozen zijn, onder
een naam die zegt wat ze laat zien.

<a id="what-it-captures"></a>

## Wat er wordt vastgelegd

| Keuze | Wat er wordt vastgelegd | Hoe |
|---|---|---|
| **Scherm** | Het hele scherm, een venster of een tabblad | De browser waarin de webapp open staat, vraagt welke |
| **Webpagina** | Een webpagina, in een eigen browservenster | De browser waarin een kaart draait, in een schone sessie of een opgeslagen profiel |
| **Android** | Een emulator of telefoon die draait | De eigen hulpmiddelen van het apparaat, via `adb` |
| **iOS-simulator** | Een simulator die draait | `simctl` van Xcode |

**Scherm.** Browsers laten een pagina het scherm alleen vastleggen als die op
een veilig adres open staat, dus open Sentinel op `http://127.0.0.1` of
`http://localhost`. Chrome, Edge, Firefox en Safari kunnen het allemaal.
**Ook het geluid opnemen** neemt het geluid van het tabblad of van de computer
mee, als de browser dat aanbiedt. Een opname stopt met **Opname stoppen**, of
wanneer u het delen stopt in de eigen balk van de browser.

**Webpagina.** Typ het adres en druk op **Pagina openen**. De pagina opent in
een zichtbaar venster, waar u haar gebruikt zoals altijd: aanmelden, scrollen,
een menu openen. De schermafbeelding en de opname zijn van dat venster.
**Browser sluiten** sluit het.

**Android en iOS-simulator.** Start het apparaat eerst op de pagina Apparaten;
de lijst toont de apparaten die draaien, en **Opnieuw kijken** leest haar
opnieuw. Android neemt op in delen van drie minuten, die tot één video worden
samengevoegd. Een echte iPhone wordt vastgelegd vanuit de
[Inspector](inspector.md), die hem via Appium bereikt.

<a id="a-shortcut-for-a-screenshot"></a>

## Een sneltoets voor een schermafbeelding

Met een sneltoets maakt u vanaf elke pagina van Sentinel een schermafbeelding
van het scherm. Stel hem in op de pagina Instellingen, onder **Schermopnamen**:
klik in het vak onder **Sneltoets voor een schermafbeelding** en druk dan op de
toetsen; het vak toont de toetsen terwijl u ze ingedrukt houdt. Een sneltoets
is `Ctrl`, `Alt` of `Command` samen met een andere toets, of een functietoets.
Hij wordt bewaard voor de browser waarin u werkt, en **Sneltoets verwijderen**
haalt hem weg.

Druk op de toetsen, en de browser vraagt welk scherm, venster of tabblad u wilt
vastleggen. De gemaakte afbeelding verschijnt daarna over de pagina: sleep over
het gebied dat u wilt bewaren, of druk op `Enter` om de hele afbeelding te
bewaren. Met `Esc` wordt er geen schermafbeelding gemaakt. De afbeelding wordt
net als elke andere in de bibliotheek opgeslagen. De toetsen worden gehoord
zolang een pagina van Sentinel vooraan staat: een browser geeft een pagina geen
toetsen die elders worden ingedrukt.

<a id="file-names"></a>

## Bestandsnamen

Een opname heet `image` of `video`, gevolgd door het tijdstip waarop ze
gemaakt is, tot op de seconde, en dan door wat ze laat zien:

- een apparaat: het model en het systeem, zoals `Pixel-9-Android-16`;
- een webpagina: de browser en zijn versie, na de telefoon of tablet die de
  browser nadoet, als de instellingen er een kiezen;
- het scherm: het systeem van de computer en zijn versie, zoals `macOS-27.2`.

```text
image-2026-12-06_15-30-45-Pixel-9-Android-16.png
video-2026-12-06_15-31-02-iPhone-17-iOS-26.5.mp4
image-2026-12-06_15-32-10-Chromium-143.0.7499.40.png
video-2026-12-06_15-33-00-macOS-27.2.mp4
```

Een naam die al bestaat, krijgt `-2`, `-3` enzovoort.

<a id="formats-and-folder"></a>

## Formaten en map

In te stellen op de pagina Instellingen, onder **Schermopnamen** (of onder
`[tool.sentinel.screen_captures]`):

| Instelling | Keuzes | In het begin |
|---|---|---|
| **Map** | Binnen het project, of een volledig pad | `.sentinel/captures` |
| **Afbeeldingen** | PNG, JPEG of WebP | PNG |
| **Kwaliteit van JPEG en WebP** | Van 1 tot 100 | 90 |
| **Video's** | MP4 (H.264), WebM (VP9) of GIF | MP4 |

```toml
[tool.sentinel.screen_captures]
folder = ".sentinel/captures"
image_format = "png"     # png, jpeg or webp
image_quality = 90       # JPEG and WebP, from 1 to 100
video_format = "mp4"     # mp4, webm or gif
```

PNG houdt tekst scherp. MP4 speelt overal af. GIF heeft geen geluid en past in
een bugmelding. Sentinel zet om met FFmpeg, dat erbij komt in het pakket
`imageio-ffmpeg`: er wordt niets voor geïnstalleerd. De video van een apparaat
is al MP4 en blijft dus zoals ze is als MP4 gekozen is.

<a id="the-library"></a>

## De bibliotheek

Onder het paneel toont **Bibliotheek** elke opname in de map, de nieuwste
eerst. **Afbeeldingen** en **Video's** tonen maar één soort, en het zoekvak
vindt een opname op haar naam. Druk op een opname om haar groot te zien of een
video af te spelen; daar kan ze worden gedownload of verwijderd. Voor het
verwijderen wordt eerst gevraagd. Een bestand dat u zelf in de map zet,
verschijnt ook.

<a id="drawing-on-a-picture"></a>

## Op een afbeelding tekenen

Druk bij een afbeelding in de bibliotheek op **Bewerken** om erop te tekenen.
De hulpmiddelen staan bovenaan:

| Hulpmiddel | Wat het tekent |
|---|---|
| **Pijl**, **Kader**, **Cirkel** | Uitgetrokken op de afbeelding |
| **Pen** | Een lijn waar de muis gaat |
| **Markeerstift** | Een doorschijnende band kleur over wat ertoe doet |
| **Notitie** | Tekst die u typt waar u klikt, op een band die hem leesbaar houdt |
| **Privégegeven verbergen** | Een zwart vlak over een wachtwoord, een naam of een adres |
| **Genummerde stap**, **Vinkje**, **Kruis**, **Uitroepteken**, **Vraagteken** | Een pictogram waar u klikt; de stappen tellen vanzelf op |

**Kiezen en verplaatsen** pakt een vorm om die te verplaatsen, groter of
kleiner te maken of te draaien, en een kleur of lijndikte die u dan kiest,
verandert hem. De Delete-toets verwijdert de gekozen vormen, `Ctrl+Z` maakt
ongedaan en `Ctrl+Shift+Z` doet het opnieuw (`Cmd` op een Mac).

**Opslaan** bewaart de afbeelding als nieuwe opname naast het origineel, met
`-edited` aan de naam toegevoegd, in het formaat dat de instellingen noemen.
De vormen worden ook bewaard, in `.edits` in de map: als u de bewerkte
afbeelding opnieuw opent, staan ze er nog en zijn ze nog te verplaatsen, en
opslaan vervangt haar. Het origineel verandert nooit. De editor is gebouwd op
[Fabric.js](https://fabricjs.com/), dat met Sentinel meekomt.

<a id="cutting-a-video"></a>

## Een video knippen

Druk bij een video in de bibliotheek op **Knippen** om het begin en het einde
in te korten of delen eruit te halen. Pauzeer de video waar een deel begint of
eindigt; de knop naast elke tijd neemt dat moment over, of typ de tijd in
seconden.

| Onderdeel | Wat het doet |
|---|---|
| **Behouden** | **Begin (seconden)** en **Einde (seconden)** korten het begin en het einde in |
| **Een deel wegknippen** | **Van (seconden)** en **Tot (seconden)** kiezen een deel, en **Wegknippen** haalt het eruit; de knop ernaast zet het terug |
| **Geluid behouden** | Uitgeschakeld wordt de video zonder geluid opgeslagen |

De balk onder de video toont de delen die blijven, en tijdens het afspelen
worden de weggeknipte delen overgeslagen, zodat de video speelt zoals hij
wordt opgeslagen.

**Opslaan** bewaart de geknipte video als nieuwe opname naast het origineel,
met `-edited` aan de naam toegevoegd, in het formaat dat de instellingen
noemen; FFmpeg knipt hem op een tiende seconde nauwkeurig. De knippen worden
ook bewaard, in `.edits`: als u de geknipte video opnieuw opent, toont hij het
origineel met dezelfde knippen, en opslaan knipt hem opnieuw.
