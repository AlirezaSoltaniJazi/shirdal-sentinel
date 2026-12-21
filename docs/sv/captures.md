# Skärmklipp

Del av [Sentinels dokumentation på svenska](README.md).

Sidan **Skärmklipp**, under **Resultat** i menyn, tar skärmbilder och
skärminspelningar och sparar dem i ett bibliotek. Välj vad som ska fångas och
tryck på **Ta en skärmbild** eller **Starta inspelningen**, och på
**Stoppa inspelningen** för att avsluta en inspelning. Varje klipp sparas i
den mapp och det format som valts i inställningarna, under ett namn som säger
vad det visar.

<a id="what-it-captures"></a>

## Vad som fångas

| Val | Vad som fångas | Hur |
|---|---|---|
| **Skärm** | Hela skärmen, ett fönster eller en flik | Webbläsaren som webbappen är öppen i frågar vilken |
| **Webbsida** | En webbsida, i ett eget webbläsarfönster | Webbläsaren som ett kort körs i, i en ren session eller en sparad profil |
| **Android** | En emulator eller telefon som körs | Enhetens egna verktyg, via `adb` |
| **iOS-simulator** | En simulator som körs | Xcodes `simctl` |

**Skärm.** Webbläsare låter en sida fånga skärmen bara när den är öppen på en
säker adress, så öppna Sentinel på `http://127.0.0.1` eller
`http://localhost`. Chrome, Edge, Firefox och Safari klarar det alla.
**Spela in ljudet också** tar med ljudet från fliken eller datorn, när
webbläsaren erbjuder det. En inspelning slutar med **Stoppa inspelningen**,
eller när du slutar dela i webbläsarens eget fält.

**Webbsida.** Skriv adressen och tryck på **Öppna sidan**. Sidan öppnas i ett
synligt fönster där du använder den som vanligt: logga in, skrolla, öppna en
meny. Skärmbilden och inspelningen visar det fönstret. **Stäng webbläsaren**
stänger det.

**Android och iOS-simulator.** Starta först enheten på sidan Enheter; listan
visar de enheter som körs, och **Titta igen** läser den på nytt. Android
spelar in i delar om tre minuter, som fogas ihop till en video. En riktig
iPhone fångas från [Inspector](inspector.md), som når den genom Appium.

<a id="a-shortcut-for-a-screenshot"></a>

## Ett kortkommando för en skärmbild

Ett kortkommando tar en skärmbild av skärmen från vilken sida som helst i
Sentinel. Ange det på sidan Inställningar, under **Skärmklipp**: klicka i rutan
under **Kortkommando för skärmbild** och tryck sedan på tangenterna; rutan
visar tangenterna medan du håller dem nere. Ett kortkommando är `Ctrl`, `Alt`
eller `Command` tillsammans med en annan tangent, eller en funktionstangent.
Det sparas för webbläsaren du är i, och **Ta bort kortkommandot** tar bort det.

Tryck på tangenterna, så frågar webbläsaren vilken skärm, vilket fönster eller
vilken flik som ska fångas. Bilden som togs visas sedan över sidan: dra över
området du vill behålla, eller tryck på `Enter` för att behålla hela bilden.
Med `Esc` tas ingen skärmbild. Bilden sparas i biblioteket som alla andra.
Tangenterna hörs så länge en sida i Sentinel ligger främst: en webbläsare ger
inte en sida tangenter som trycks ned någon annanstans.

<a id="file-names"></a>

## Filnamn

Ett klipp heter `image` eller `video`, följt av tiden då det togs, på
sekunden, och sedan av vad det visar:

- en enhet: dess modell och system, som `Pixel-9-Android-16`;
- en webbsida: webbläsaren och dess version, efter den telefon eller
  surfplatta som webbläsaren efterliknar, när inställningarna väljer en;
- skärmen: datorns system och dess version, som `macOS-27.2`.

```text
image-2026-12-06_15-30-45-Pixel-9-Android-16.png
video-2026-12-06_15-31-02-iPhone-17-iOS-26.5.mp4
image-2026-12-06_15-32-10-Chromium-143.0.7499.40.png
video-2026-12-06_15-33-00-macOS-27.2.mp4
```

Ett namn som redan finns får `-2`, `-3` och så vidare.

<a id="formats-and-folder"></a>

## Format och mapp

Ställs in på sidan Inställningar, under **Skärmklipp** (eller under
`[tool.sentinel.screen_captures]`):

| Inställning | Val | Från början |
|---|---|---|
| **Mapp** | Inuti projektet, eller en fullständig sökväg | `.sentinel/captures` |
| **Bilder** | PNG, JPEG eller WebP | PNG |
| **Kvalitet för JPEG och WebP** | Från 1 till 100 | 90 |
| **Videor** | MP4 (H.264), WebM (VP9) eller GIF | MP4 |

```toml
[tool.sentinel.screen_captures]
folder = ".sentinel/captures"
image_format = "png"     # png, jpeg or webp
image_quality = 90       # JPEG and WebP, from 1 to 100
video_format = "mp4"     # mp4, webm or gif
```

PNG håller texten skarp. MP4 spelas upp överallt. GIF har inget ljud och
passar i en felrapport. Sentinel konverterar med FFmpeg, som följer med i
paketet `imageio-ffmpeg`: ingenting installeras för det. Videon från en enhet
är redan MP4 och behålls därför som den är när MP4 är valt.

<a id="the-library"></a>

## Biblioteket

Under panelen visar **Bibliotek** varje klipp i mappen, det senaste först.
**Bilder** och **Videor** visar bara en sort, och sökrutan hittar ett klipp på
dess namn. Tryck på ett klipp för att se det stort eller spela upp en video;
där kan det laddas ned eller tas bort. Innan något tas bort kommer en fråga.
En fil som du själv lägger i mappen syns också.

<a id="drawing-on-a-picture"></a>

## Rita på en bild

Tryck på **Redigera** vid en bild i biblioteket för att rita på den. Verktygen
finns överst:

| Verktyg | Vad det ritar |
|---|---|
| **Pil**, **Ram**, **Cirkel** | Dras ut på bilden |
| **Penna** | En linje där musen går |
| **Överstrykningspenna** | Ett genomskinligt färgband över det som är viktigt |
| **Anteckning** | Text som skrivs där du klickar, på ett band som håller den läsbar |
| **Dölj en privat uppgift** | En svart ruta över ett lösenord, ett namn eller en adress |
| **Numrerat steg**, **Bock**, **Kryss**, **Utropstecken**, **Frågetecken** | En ikon där du klickar; stegen räknas upp av sig själva |

**Välj och flytta** tar en form för att flytta den, ändra dess storlek eller
vrida den, och en färg eller linjebredd som du sedan väljer ändrar den.
Delete-tangenten tar bort de valda formerna, `Ctrl+Z` ångrar och
`Ctrl+Shift+Z` gör om (`Cmd` på en Mac).

**Spara** sparar bilden som ett nytt klipp bredvid originalet, med `-edited`
tillagt i namnet, i det format som inställningarna anger. Formerna sparas
också, i `.edits` i mappen: när den redigerade bilden öppnas igen syns de,
fortfarande flyttbara, och att spara ersätter den. Originalet ändras aldrig.
Redigeraren bygger på [Fabric.js](https://fabricjs.com/), som följer med
Sentinel.

<a id="cutting-a-video"></a>

## Klippa en video

Tryck på **Klipp** vid en video i biblioteket för att korta dess början och
slut eller ta bort delar ur den. Pausa videon där en del börjar eller slutar;
knappen bredvid varje tid tar det ögonblicket, eller skriv tiden i sekunder.

| Del | Vad den gör |
|---|---|
| **Behåll** | **Början (sekunder)** och **Slut (sekunder)** kortar början och slutet |
| **Klipp bort en del** | **Från (sekunder)** och **Till (sekunder)** väljer en del, och **Klipp bort** tar bort den; knappen bredvid lägger tillbaka den |
| **Behåll ljudet** | Avstängd sparas videon utan ljud |

Fältet under videon visar de delar som behålls, och medan den spelas hoppas de
bortklippta delarna över, så den spelas som den kommer att sparas.

**Spara** sparar den klippta videon som ett nytt klipp bredvid originalet, med
`-edited` tillagt i namnet, i det format som inställningarna anger; FFmpeg
klipper den på tiondelssekunden. Klippen sparas också, i `.edits`: när den
klippta videon öppnas igen visas originalet med samma klipp, och att spara
klipper den på nytt.
