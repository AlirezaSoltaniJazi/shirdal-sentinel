# Skjermklipp

Del av [Sentinel-dokumentasjonen på norsk](README.md).

Siden **Skjermklipp**, under **Resultater** i menyen, tar skjermbilder og
skjermopptak og tar vare på dem i et bibliotek. Velg hva som skal fanges, og
trykk på **Ta et skjermbilde** eller **Start opptak**, og på **Stopp opptak**
for å avslutte et opptak. Hvert klipp lagres i mappen og formatet som er valgt
i innstillingene, under et navn som sier hva det viser.

<a id="what-it-captures"></a>

## Hva som fanges

| Valg | Hva som fanges | Hvordan |
|---|---|---|
| **Skjerm** | Hele skjermen, et vindu eller en fane | Nettleseren nettappen er åpen i, spør hvilken |
| **Nettside** | En nettside, i et eget nettleservindu | Nettleseren et kort kjører i, i en ren økt eller en lagret profil |
| **Android** | En emulator eller telefon som kjører | Enhetens egne verktøy, gjennom `adb` |
| **iOS-simulator** | En simulator som kjører | Xcodes `simctl` |

**Skjerm.** Nettlesere lar en side fange skjermen bare når den er åpen på en
sikker adresse, så åpne Sentinel på `http://127.0.0.1` eller
`http://localhost`. Chrome, Edge, Firefox og Safari klarer det alle.
**Ta opp lyden også** tar med lyden fra fanen eller datamaskinen, når
nettleseren tilbyr det. Et opptak slutter med **Stopp opptak**, eller når du
slutter å dele i nettleserens egen linje.

**Nettside.** Skriv adressen og trykk på **Åpne siden**. Siden åpnes i et
synlig vindu, der du bruker den som vanlig: logge inn, rulle, åpne en meny.
Skjermbildet og opptaket viser det vinduet. **Lukk nettleseren** lukker det.

**Android og iOS-simulator.** Start enheten først på siden Enheter; listen
viser enhetene som kjører, og **Se igjen** leser den på nytt. Android tar opp
i deler på tre minutter, som settes sammen til én video. En ekte iPhone fanges
fra [Inspector](inspector.md), som når den gjennom Appium.

<a id="a-shortcut-for-a-screenshot"></a>

## En snarvei for et skjermbilde

En hurtigtast tar et skjermbilde av skjermen fra en hvilken som helst side i
Sentinel. Angi den på siden Innstillinger, under **Skjermklipp**: klikk i
feltet under **Snarvei for skjermbilde**, og trykk deretter tastene; feltet
viser tastene mens du holder dem. En snarvei er `Ctrl`, `Alt` eller `Command`
sammen med en annen tast, eller en funksjonstast. Den gjelder nettleseren du er
i, og **Fjern snarveien** tar den bort.

Trykk tastene, og nettleseren spør hvilken skjerm, hvilket vindu eller hvilken
fane som skal fanges. Bildet som ble tatt, vises deretter over siden: dra over
området du vil beholde, eller trykk `Enter` for å beholde hele bildet. Med
`Esc` tas det ikke noe skjermbilde. Bildet lagres i biblioteket som alle andre.
Tastene høres så lenge en side i Sentinel ligger fremst: en nettleser gir ikke
en side taster som trykkes andre steder.

<a id="file-names"></a>

## Filnavn

Et klipp heter `image` eller `video`, fulgt av tiden det ble tatt, på
sekundet, og så av hva det viser:

- en enhet: modellen og systemet, som `Pixel-9-Android-16`;
- en nettside: nettleseren og versjonen dens, etter telefonen eller
  nettbrettet nettleseren etterligner, når innstillingene velger et;
- skjermen: datamaskinens system og versjonen, som `macOS-27.2`.

```text
image-2026-12-06_15-30-45-Pixel-9-Android-16.png
video-2026-12-06_15-31-02-iPhone-17-iOS-26.5.mp4
image-2026-12-06_15-32-10-Chromium-143.0.7499.40.png
video-2026-12-06_15-33-00-macOS-27.2.mp4
```

Et navn som allerede finnes, får `-2`, `-3` og så videre.

<a id="formats-and-folder"></a>

## Formater og mappe

Stilles inn på siden Innstillinger, under **Skjermklipp** (eller under
`[tool.sentinel.screen_captures]`):

| Innstilling | Valg | I starten |
|---|---|---|
| **Mappe** | Inne i prosjektet, eller en fullstendig bane | `.sentinel/captures` |
| **Bilder** | PNG, JPEG eller WebP | PNG |
| **Kvalitet for JPEG og WebP** | Fra 1 til 100 | 90 |
| **Videoer** | MP4 (H.264), WebM (VP9) eller GIF | MP4 |

```toml
[tool.sentinel.screen_captures]
folder = ".sentinel/captures"
image_format = "png"     # png, jpeg or webp
image_quality = 90       # JPEG and WebP, from 1 to 100
video_format = "mp4"     # mp4, webm or gif
```

PNG holder teksten skarp. MP4 spilles av overalt. GIF har ikke lyd og passer i
en feilrapport. Sentinel konverterer med FFmpeg, som følger med i pakken
`imageio-ffmpeg`: ingenting installeres for det. Videoen fra en enhet er
allerede MP4 og beholdes derfor som den er når MP4 er valgt.

<a id="the-library"></a>

## Biblioteket

Under panelet viser **Bibliotek** hvert klipp i mappen, det nyeste først.
**Bilder** og **Videoer** viser bare én sort, og søkefeltet finner et klipp på
navnet. Trykk på et klipp for å se det stort eller spille av en video; der kan
det lastes ned eller slettes. Før noe slettes, kommer et spørsmål. En fil du
selv legger i mappen, vises også.

<a id="drawing-on-a-picture"></a>

## Tegne på et bilde

Trykk på **Rediger** ved et bilde i biblioteket for å tegne på det. Verktøyene
står øverst:

| Verktøy | Hva det tegner |
|---|---|
| **Pil**, **Ramme**, **Sirkel** | Dras ut på bildet |
| **Penn** | En linje der musen går |
| **Merkepenn** | Et gjennomsiktig fargebånd over det som teller |
| **Notat** | Tekst skrevet der du klikker, på et bånd som holder den lesbar |
| **Skjul en privat opplysning** | En svart boks over et passord, et navn eller en adresse |
| **Nummerert trinn**, **Hake**, **Kryss**, **Utropstegn**, **Spørsmålstegn** | Et ikon der du klikker; trinnene teller opp av seg selv |

**Velg og flytt** tar en form for å flytte den, endre størrelsen eller snu
den, og en farge eller linjebredde du velger etterpå, endrer den.
Delete-tasten fjerner de valgte formene, `Ctrl+Z` angrer og `Ctrl+Shift+Z`
gjør om (`Cmd` på en Mac).

**Lagre** tar vare på bildet som et nytt klipp ved siden av originalen, med
`-edited` lagt til i navnet, i formatet innstillingene sier. Formene tas også
vare på, i `.edits` i mappen: når det redigerte bildet åpnes igjen, vises de,
fortsatt flyttbare, og lagring erstatter det. Originalen endres aldri.
Redigeringsverktøyet bygger på [Fabric.js](https://fabricjs.com/), som følger
med Sentinel.

<a id="cutting-a-video"></a>

## Klippe en video

Trykk på **Klipp** ved en video i biblioteket for å korte ned begynnelsen og
slutten eller ta ut deler av den. Sett videoen på pause der en del begynner
eller slutter; knappen ved hver tid tar det øyeblikket, eller skriv tiden i
sekunder.

| Del | Hva den gjør |
|---|---|
| **Behold** | **Start (sekunder)** og **Slutt (sekunder)** korter ned begynnelsen og slutten |
| **Klipp bort en del** | **Fra (sekunder)** og **Til (sekunder)** velger en del, og **Klipp bort** tar den ut; knappen ved siden av legger den tilbake |
| **Behold lyden** | Slått av lagres videoen uten lyd |

Linjen under videoen viser delene som beholdes, og mens den spilles, hoppes de
bortklipte delene over, så den spilles slik den blir lagret.

**Lagre** tar vare på den klipte videoen som et nytt klipp ved siden av
originalen, med `-edited` lagt til i navnet, i formatet innstillingene sier;
FFmpeg klipper den på tidels sekund. Klippene tas også vare på, i `.edits`:
når den klipte videoen åpnes igjen, vises originalen med de samme klippene, og
lagring klipper den på nytt.
