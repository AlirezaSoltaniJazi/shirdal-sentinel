# Záznamy obrazovky

Součást [dokumentace Sentinelu v češtině](README.md).

Stránka **Záznamy obrazovky**, v nabídce pod **Výsledky**, pořizuje snímky a
nahrávky obrazovky a uchovává je v knihovně. Vyberte, co se má zachytit, a
stiskněte **Pořídit snímek obrazovky** nebo **Začít nahrávat**; nahrávání
ukončí **Přestat nahrávat**. Každý záznam se uloží do složky a ve formátu
zvolených v nastavení, pod názvem, který říká, co ukazuje.

<a id="what-it-captures"></a>

## Co zachytí

| Volba | Co zachytí | Jak |
|---|---|---|
| **Obrazovka** | Celou obrazovku, okno nebo kartu | Prohlížeč, ve kterém je otevřená webová aplikace, se zeptá, co z toho |
| **Webová stránka** | Webovou stránku ve vlastním okně prohlížeče | Prohlížeč, ve kterém běží karta, v čisté relaci nebo v uloženém profilu |
| **Android** | Spuštěný emulátor nebo telefon | Vlastní nástroje zařízení, přes `adb` |
| **Simulátor iOS** | Spuštěný simulátor | `simctl` z Xcode |

**Obrazovka.** Prohlížeče dovolí stránce zachytit obrazovku jen tehdy, když je
otevřená na bezpečné adrese, takže Sentinel otevřete na `http://127.0.0.1`
nebo `http://localhost`. Chrome, Edge, Firefox i Safari to umějí.
**Nahrávat i zvuk** přidá zvuk karty nebo počítače, když ho prohlížeč nabídne.
Nahrávání skončí tlačítkem **Přestat nahrávat**, nebo když ukončíte sdílení ve
vlastní liště prohlížeče.

**Webová stránka.** Napište adresu a stiskněte **Otevřít stránku**. Stránka se
otevře ve viditelném okně, kde ji používáte jako obvykle: přihlásíte se,
posouváte, otevřete nabídku. Snímek obrazovky i nahrávka zachycují toto okno.
**Zavřít prohlížeč** ho zavře.

**Android a simulátor iOS.** Nejdřív zařízení spusťte na stránce Zařízení;
seznam ukazuje spuštěná zařízení a **Podívat se znovu** ho načte znovu.
Android nahrává po tříminutových částech, které se spojí do jednoho videa.
Skutečný iPhone se zachytává v [Inspectoru](inspector.md), který se k němu
dostane přes Appium.

<a id="a-shortcut-for-a-screenshot"></a>

## Zkratka pro snímek obrazovky

Klávesová zkratka pořídí snímek obrazovky z kterékoli stránky Sentinelu.
Nastavte ji na stránce Nastavení v části **Záznamy obrazovky**: klikněte do
pole pod **Zkratka pro snímek obrazovky** a potom stiskněte klávesy; pole
ukazuje klávesy, dokud je držíte. Zkratka je `Ctrl`, `Alt` nebo `Command` spolu
s další klávesou, nebo funkční klávesa. Platí pro prohlížeč, ve kterém právě
jste, a **Odebrat zkratku** ji zruší.

Stiskněte klávesy a prohlížeč se zeptá, kterou obrazovku, okno nebo kartu
zachytit. Pořízený obrázek se pak ukáže přes stránku: táhněte přes oblast,
kterou chcete ponechat, nebo stiskněte `Enter` a ponechá se celý obrázek.
Klávesa `Esc` žádný snímek nepořídí. Obrázek se uloží do knihovny jako každý
jiný. Klávesy jsou slyšet, dokud je některá stránka Sentinelu v popředí:
prohlížeč stránce nepředá klávesy stisknuté jinde.

<a id="file-names"></a>

## Názvy souborů

Záznam se jmenuje `image` nebo `video`, po něm následuje čas pořízení s
přesností na sekundu a pak to, co ukazuje:

- zařízení: jeho model a systém, například `Pixel-9-Android-16`;
- webová stránka: prohlížeč a jeho verze, za telefonem nebo tabletem, který
  prohlížeč napodobuje, když ho nastavení zvolí;
- obrazovka: systém počítače a jeho verze, například `macOS-27.2`.

```text
image-2026-12-06_15-30-45-Pixel-9-Android-16.png
video-2026-12-06_15-31-02-iPhone-17-iOS-26.5.mp4
image-2026-12-06_15-32-10-Chromium-143.0.7499.40.png
video-2026-12-06_15-33-00-macOS-27.2.mp4
```

Název, který už existuje, dostane `-2`, `-3` a tak dále.

<a id="formats-and-folder"></a>

## Formáty a složka

Nastavuje se na stránce Nastavení v části **Záznamy obrazovky** (nebo v
`[tool.sentinel.screen_captures]`):

| Nastavení | Volby | Na začátku |
|---|---|---|
| **Složka** | Uvnitř projektu, nebo úplná cesta | `.sentinel/captures` |
| **Obrázky** | PNG, JPEG nebo WebP | PNG |
| **Kvalita JPEG a WebP** | Od 1 do 100 | 90 |
| **Videa** | MP4 (H.264), WebM (VP9) nebo GIF | MP4 |

```toml
[tool.sentinel.screen_captures]
folder = ".sentinel/captures"
image_format = "png"     # png, jpeg or webp
image_quality = 90       # JPEG and WebP, from 1 to 100
video_format = "mp4"     # mp4, webm or gif
```

PNG zachová text ostrý. MP4 se přehraje všude. GIF nemá zvuk a vejde se do
hlášení chyby. Sentinel převádí pomocí FFmpeg, který s ním přichází v balíčku
`imageio-ffmpeg`: nic se kvůli tomu neinstaluje. Video ze zařízení už je MP4,
takže zůstane, jak je, když je zvolené MP4.

<a id="the-library"></a>

## Knihovna

Pod panelem **Knihovna** ukazuje každý záznam ve složce, nejnovější první.
**Obrázky** a **Videa** ukážou jen jeden druh a vyhledávací pole najde záznam
podle názvu. Stisknutím záznamu ho uvidíte zvětšený nebo přehrajete video; tam
ho lze stáhnout nebo smazat. Před smazáním se Sentinel zeptá. Zobrazí se i
soubor, který do složky vložíte sami.

<a id="drawing-on-a-picture"></a>

## Kreslení do obrázku

Stiskněte u obrázku v knihovně **Upravit** a můžete do něj kreslit. Nástroje
jsou nahoře:

| Nástroj | Co kreslí |
|---|---|
| **Šipka**, **Rámeček**, **Kruh** | Natáhne se myší na obrázku |
| **Pero** | Čáru tam, kudy jde myš |
| **Zvýrazňovač** | Průhledný barevný pruh přes to, na čem záleží |
| **Poznámka** | Text napsaný tam, kam kliknete, na pruhu, který ho udrží čitelný |
| **Skrýt soukromý údaj** | Černý obdélník přes heslo, jméno nebo adresu |
| **Očíslovaný krok**, **Fajfka**, **Křížek**, **Vykřičník**, **Otazník** | Ikonu tam, kam kliknete; kroky se číslují samy |

**Vybrat a přesunout** uchopí tvar, abyste ho přesunuli, změnili jeho velikost
nebo ho otočili, a barva nebo tloušťka čáry zvolená potom ho změní. Klávesa
Delete odstraní vybrané tvary, `Ctrl+Z` vrátí změnu zpět a `Ctrl+Shift+Z` ji
provede znovu (na Macu `Cmd`).

**Uložit** uchová obrázek jako nový záznam vedle původního, s `-edited`
přidaným k názvu, ve formátu, který určuje nastavení. Uchovají se i tvary, v
`.edits` ve složce: když upravený obrázek znovu otevřete, jsou tam a pořád se
dají přesouvat, a uložení ho nahradí. Původní obrázek se nikdy nemění. Editor
je postavený na [Fabric.js](https://fabricjs.com/), který přichází se
Sentinelem.

<a id="cutting-a-video"></a>

## Stříhání videa

Stiskněte u videa v knihovně **Stříhat** a můžete zkrátit jeho začátek a konec
nebo z něj vystřihnout části. Zastavte video tam, kde část začíná nebo končí;
tlačítko vedle každého času převezme tento okamžik, nebo čas napište v
sekundách.

| Oddíl | Co dělá |
|---|---|
| **Ponechat** | **Začátek (sekundy)** a **Konec (sekundy)** zkrátí začátek a konec |
| **Vystřihnout část** | **Od (sekundy)** a **Do (sekundy)** vyberou část a **Vystřihnout** ji odebere; tlačítko vedle ji vrátí |
| **Ponechat zvuk** | Vypnuté uloží video bez zvuku |

Pruh pod videem ukazuje ponechané části a při přehrávání se vystřižené části
přeskočí, takže video hraje tak, jak bude uloženo.

**Uložit** uchová sestříhané video jako nový záznam vedle původního, s
`-edited` přidaným k názvu, ve formátu, který určuje nastavení; FFmpeg ho
stříhá s přesností na desetinu sekundy. Uchovají se i střihy, v `.edits`: když
sestříhané video znovu otevřete, ukáže původní video se stejnými střihy a
uložení ho sestříhá znovu.
