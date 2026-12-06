# Karty

Součást [dokumentace Sentinelu v češtině](README.md).

## Typy karet

Když vytváříte kartu, vybíráte, jak ji napíšete.

**Kroky.** Karta popsaná výše: píšete jeden krok na řádek a vybíráte jeho typ.
Dává nejvíc kontroly a spotřebuje nejméně tokenů.

**Volný popis.** Test napíšete vlastními slovy:

```yaml
name: 'Example: Record shop, free description'
kind: free
start_url: http://127.0.0.1:8765
description: |
  Search for Box. The top 5 record titles should contain "box".
  Then show only records that are in stock and check that 5 records are listed.
```

Po stisknutí **Compile & run** projde Claude popis na skutečné stránce, jeden
pokyn po druhém. Každý pokyn se ověří, provede a uloží jako běžný zkompilovaný
krok, takže pozdější běhy ho přehrají bez AI. Dobré vědět:

- Kompilace stojí víc než u karty s kroky: jedno volání Clauda na každý vytvořený
  krok a každé nese celý popis. Ukázková karta výše potřebovala sedm kroků a
  jednorázově asi 0,20 $.
- Kontrola, která selže, se zaznamená a zbytek popisu běží dál, takže uložené
  kroky pokrývají celý popis.
- Pokud akce selže nebo Claude nemůže pokračovat, karta zůstane nezkompilovaná a
  příští kompilace začne znovu od popisu.
- Úprava popisu (nebo počáteční URL) kroky zastará; při příští kompilaci se
  vypracují znovu.
- Kroky jsou jen pro čtení. **Převést na kartu s kroky** v nabídce karty vám je
  předá k ruční úpravě.
- Buďte přesní v hodnotách a prvcích. „Zkontroluj, že výsledky vypadají správně“
  nedává Claudovi nic k ověření.

## Trvalé a osobní karty, skupiny a oblíbené

**Nová karta je osobní.** Ukládá se do `cards/local/`, složky, kterou git nikdy
nevidí, takže existuje jen na vašem počítači. Každý si tak může držet vlastní
karty, aniž by je commitoval.

**Trvalá karta je pro všechny.** Zapněte **Trvalá karta** při vytváření karty,
nebo později v **Nastavení karty**. Sentinel přesune soubor do `cards/`, složky,
kterou commitujete. Vypněte přepínač a soubor se vrátí do `cards/local/`. Karta si
ponechá své id, takže její adresa i historie běhů zůstanou stejné. Ukázkové karty
dodávané se Sentinelem jsou trvalé.

| | Složka | V commitu |
|---|---|---|
| Osobní karta (výchozí) | `cards/local/` | Ne |
| Trvalá karta | `cards/` | Ano |

Trvalá karta je součástí vašeho příštího commitu. Nejdřív zkontrolujte, že
neobsahuje heslo ani soukromá data: `uv run sentinel check` upozorní na kroky,
které by mohly napsat tajemství. Hesla držte mimo soubor pomocí **Tajemství**
karty: viz [Tajemství a proměnné](secrets-and-variables.md#secrets-and-variables).

**Skupiny.** Dejte kartě v jejím nastavení **Skupinu**. Nástěnka pak zobrazí kartu
pro tuto skupinu za **Vše**. Záložka existuje, dokud je ve skupině nějaká karta.
Skupina se ukládá do souboru karty, takže trvalá karta si svou skupinu nese s
sebou.

**Nabídka se třemi tečkami.** Má ji každá karta na nástěnce. Z ní můžete kartu
přidat do skupiny, vyjmout ji ze skupiny, přidat nebo odebrat štítky a kartu
smazat, aniž byste ji otevírali.

**Oblíbené.** Klikněte na hvězdičku karty. Vaše oblíbené dostanou vlastní
záložku. Ukládají se do `.sentinel/favorites.json`, takže patří jen vám.

**Hledání, řazení a filtrování.** Nad kartami záložky je vyhledávací pole, řazení
a řady čipů. Karty lze řadit podle názvu, data vytvoření, posledního běhu,
výsledku, doby běhu nebo počtu kroků. Tlačítko vedle říká, kterým směrem jdou,
například „Nejnovější první“, a kliknutí pořadí obrátí. Čipy filtrují podle
výsledku posledního běhu, podle štítku a podle toho, čím karta je: trvalá nebo
osobní, volný popis, potřebuje kompilaci, má datové řádky nebo kontroluje
přístupnost. Čipy výsledků a štítků výběr rozšiřují (selhala nebo zastavena);
ostatní čipy ho zužují. Každý čip ukazuje, kolik karet záložky se za ním skrývá.
Vaše volba se uchovává v prohlížeči. „Datum vytvoření“ se řídí tím, kdy byl soubor
karty vytvořen.

Obě složky lze změnit v `pyproject.toml`:

```toml
[tool.sentinel]
cards_dir = "cards"              # permanent cards
local_cards_dir = "cards/local"  # personal cards
```

`uv run pytest cards` a `uv run sentinel run` spouštějí karty obou složek. V CI
existují jen trvalé karty.

<a id="data-rows-one-card-many-values"></a>

## Datové řádky: jedna karta, mnoho hodnot

Dejte kartě malou tabulku a poběží jednou pro každý řádek. Napište názvy sloupců
jako zástupné symboly `{{column}}` tam, kam patří hodnoty, do popisu volné karty
nebo do kroků karty s kroky. Jakmile karta použije zástupný symbol, objeví se na
její stránce tabulka **Datové řádky** s jedním sloupcem na zástupný symbol.
Řádky napište, nebo použijte **Importovat CSV**: soubor potřebuje názvy sloupců na
prvním řádku (mezi hodnotami čárky, středníky nebo tabulátory) a sloupec patří k
zástupnému symbolu, když se názvy shodují až na velikost písmen, mezery a
interpunkci, takže `Music Genre` vyplní `{{music_genre}}`. Sloupce, které karta
nepoužívá, se vynechají a úplně prázdné řádky se při uložení karty odstraní.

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

- **Cena:** Claude kompiluje kartu jen s prvním řádkem. Hodnoty řádku se pak
  vymění zpět za zástupné symboly, takže všechny ostatní řádky se přehrají bez
  AI.
- **Řádky jsou nezávislé:** řádek, který selže, nezastaví řádky po něm. Stránka
  běhu i zpráva pytestu seskupují kroky podle řádků.
- **Žádné hádání:** prvek, který se pozná jen podle hodnoty řádku, třeba
  odpovídající položka vyhledávacího seznamu, se najde jen podle této hodnoty.
  Když hodnota neodpovídá ničemu nebo více položkám, krok selže, místo aby
  zasáhl jinou položku.
- **Omezení:** hodnoty kratší než 3 znaky se zpět nevyměňují a karty s datovými
  řádky nenavrhují opravy lokátorů.

### Vyplňování formulářů z datových řádků

Karta, která vyplňuje formulář, má obvykle jeden sloupec na pole a ne každý řádek
má něco pro každé pole.

- **Prázdná buňka nechá pole být.** Každý krok, který tento sloupec používá, se
  pro daný řádek vynechá a ohlásí jako „Vynecháno“. Krok může sloupec zmínit jen
  ve svém textu („otevři řádek {{country}}“), aby se k této buňce vázal.
- **`<empty>` pole vymaže.** Použijte ho v buňce, když se má hodnota odstranit, ne
  přeskočit. Funguje pro textová pole.
- **Rozbalovací seznamy** se nastavují jediným krokem `select`, ať stránka
  používá skutečný select, nebo tlačítko, které otevře seznam možností. Možnost
  musí mít přesně zadaný popisek; pokud není nabídnuta, krok selže.
- **Zaškrtávací políčka a přepínače** se nastavují pomocí `check` a hodnoty:
  `Yes` zaškrtne, `No` zruší zaškrtnutí, ať byl předchozí stav jakýkoli.
- **Mnoho sloupců:** napište kartu s kroky s jedním krokem na pole. Každý krok se
  kompiluje jen se svým sloupcem, takže „Box“ jako jednotka nikdy nepřepíše název
  pole „Pieces per Box“.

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

Kroky napsané s lokátorem, jako jsou tyto, nepotřebují vůbec žádnou AI.

## Spouštění karet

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

Nový nebo upravený krok selže s hlášením „needs compiling“, pokud není zadáno
`--sentinel-compile`, takže běh v CI nikdy omylem neutratí tokeny. Souhrn v
terminálu ukazuje tokeny a cenu každé relace.

### Pozastavení a zastavení běhu

Když karta běží ve webové aplikaci, má její stavový řádek **Pozastavit** a
**Zastavit**. Obojí platí před dalším krokem, takže probíhající krok vždy nejdřív
doběhne.

- **Pozastavit** běh podrží s otevřeným prohlížečem; **Pokračovat** pokračuje
  dalším krokem.
- **Zastavit** běh ukončí. Běh přesto dostane svou zprávu, označenou *Zastaveno*,
  a prohlížeč se zavře běžným způsobem, takže uložený profil si ponechá
  přihlášení.
- Po zastavení karty s datovými řádky spustí **Pokračovat od řádku N** nový běh
  na řádku, který byl přerušen. Nabídka ⋮ má **Spustit od vybraného řádku…**, aby
  šlo začít kdekoli.
- Když některé řádky selhaly, **Spustit znovu N selhaných řádků** přehraje jen
  tyto řádky. Nabídka ⋮ má stejnou akci, převzatou z posledního běhu karty.

Co běh ukládá, a kdy:

| Co | Kdy |
|---|---|
| Soubory zapsané kroky extract | hned, krok po kroku, do `.sentinel/exports/<card-id>/` a do složky běhu |
| Kroky, které Claude zkompiloval | když je hotový řádek, na kterém byly zkompilovány |
| Snímky obrazovky | hned |
| Zpráva o běhu (stránka Běhy) | když běh skončí nebo je zastaven |

Zastavení tedy nikdy neztratí soubory, které už byly uloženy. Jen běh ukončený
zvenčí (proces skončí, počítač usne) ztratí svou zprávu; jeho soubory zůstanou.

## Hledání a filtry

**Hledat** v horní liště prohledává karty (název, skupinu, štítky, popis, texty
kroků), oddíly průvodce, stránky aplikace a uložené profily. Enter otevře první
nalezenou věc.

Stránka Běhy filtruje podle karty, výsledku, období a podle běhů, které byly
opraveny, použily Clauda, mají video nebo běžely ve více jazycích. Stránka
Lokátory filtruje podle karty, kroku, stránky nebo lokátoru a podle stavu. Přehled
lze zúžit na skupinu, na štítky nebo na karty podle názvu. Stránka Profily filtruje
podle názvu, počáteční stránky a toho, zda profil používá nějaká karta.

## Přehled

Stránka Přehled shrnuje posledních 7, 30 nebo 90 dní: počet běhů, úspěšnost
oproti předchozímu období, průměrnou dobu běhu, útratu za Clauda, běhy za den
podle výsledku, tabulku zdraví pro každou kartu (úspěšnost, útrata za Clauda,
nedávné výsledky, značka *Nestabilní*, když se výsledky neustále mění), kroky,
které běhy zastavují nejčastěji, a nejčastěji porušovaná pravidla přístupnosti.

Tabulka karet začíná nahoře kartou, která běžela naposledy. Klikněte na název
sloupce, abyste podle něj řadili, a znovu, abyste pořadí obrátili; volba se
pamatuje.

Spotřeba tokenů a cena se zaznamenávají pro každý běh: v seznamu běhů, na stránce
běhu (pro každý zkompilovaný krok), ve stavovém řádku karty po běhu a v souhrnu
pytestu v terminálu. Přehrání neukazuje žádnou cenu, protože nevolá žádnou AI.
