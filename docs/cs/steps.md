# Kroky, lokátory a kontroly

Součást [dokumentace Sentinelu v češtině](README.md).

## Strategie lokátorů

Claude jen ukáže na prvek v osnově. Sentinel pak lokátory sestaví sám, zkouší
strategie v tomto pořadí a ponechá jen ty, u kterých skutečná stránka potvrdí, že
zasahují přesně tento prvek:

`role` + name → `label` → `placeholder` → `alt` → `title` → `text` → `test_id` → `css` → `xpath`

První, který obstojí, je hlavní lokátor; až devět dalších se uloží jako záložní,
celkem deset. CSS a XPath mohou každý přispět několika: id, atribut `name`,
`href`, ručně psané názvy tříd, vlastní text prvku a jeho pozice jsou různé
úchyty pro tentýž prvek. Můžete:

- změnit pořadí pro projekt: `locator_order` pod `[tool.sentinel]`;
- připnout jednu strategii pro krok: **Podrobnosti → Strategie lokátoru** ve
  webové aplikaci, nebo `options: {strategy: css}` v souboru karty;
- napsat lokátor sami a Clauda úplně vynechat:

```yaml
- type: assert
  text: the logo is shown
  options:
    check: visible
    locator: {strategy: css, value: "#logo"}
```

Lokátor, který sdílí mnoho kroků, se uchovává jednou, pod názvem: viz
[Uložené prvky](saved-elements.md). Krok pak říká `element: its_name`.

Vedle `locator` přijímá `fallbacks` seznam lokátorů, které se zkoušejí, když první
nic nenajde. [Inspector](inspector.md) najde lokátory prvku za vás: stiskněte prvek
na obrázku stránky nebo obrazovky.

## Jak rychle krok najde svůj prvek

Běh si pro každý krok, který hledá prvek, zapíše, jak dlouho trvalo, než byl prvek
na místě, a který lokátor ho našel. **Lokátory › Rychlost** to ukazuje pro
posledních 300 běhů: každý krok s jeho obvyklým časem (prostředním z jeho běhů),
nejpomalejším časem a počtem běhů, ze kterých časy pocházejí, nejpomalejší krok
první. **Web**, **Android** a **iOS** ukazují kroky jedné platformy a hledání se
dívá do karty, kroku, lokátoru a uloženého prvku, který krok jmenuje.

- Čas se počítá od chvíle, kdy krok začal hledat. Na stránce, která se ještě
  načítá, zahrnuje čekání na stránku, takže říká, kolik krok stál běh, a pomalý
  krok je často pomalá stránka, ne pomalý lokátor.
- Krok, který našel svůj prvek jen přes záložní lokátor, trval nejméně dvě
  sekundy, které dostává první lokátor: takový krok se objeví i na záložce
  Opravy.
- Počítají se jen běhy, ve kterých krok prošel. Krok, který nehledá žádný prvek,
  například klávesa nebo požadavek, čas nemá.

Chcete-li porovnat lokátory jednoho prvku mezi sebou, vyberte ho v
[Inspectoru](inspector.md) a stiskněte **Změřit je**.

## Aserce

`visible` `hidden` `enabled` `disabled` `checked` `unchecked` `focused` `text`
`each_text` `count` `attribute` `css` `background_image` `value` `url` `title`

Hodnoty se porovnávají pomocí `contains` (výchozí), `equals`, `regex`,
`starts_with`, `ends_with`, `at_least` nebo `at_most`; `negate` obrátí jakoukoli
kontrolu. Každá aserce to zkouší znovu, dokud neplatí nebo nevyprší čas, a selhání
hlásí, co se očekávalo a co na stránce skutečně bylo.

### Tvrdé a měkké kontroly

Kontrola (krok aserce nebo přístupnosti) je ve výchozím stavu **tvrdá**: když
selže, kroky po ní se přeskočí. Označená `soft: true` se její selhání zaznamená a
běh pokračuje, takže jeden běh nahlásí každou měkkou kontrolu, která selže, a ne
jen první. Karta selže tak jako tak.

```yaml
- type: assert
  text: the heading says Orders
  soft: true
  options:
    check: text
    expected: Orders
    locator: {strategy: css, value: h1}
```

Ve webové aplikaci je přepínač v **Podrobnostech** kroku. Kontrolu nechte tvrdou,
když na ní závisí zbytek (otevřela se správná stránka, přihlášení fungovalo), a
udělejte ji měkkou, když může být chybná sama o sobě (popisek, nadpis, cena).
`soft` není součástí toho, co Claude zkompiloval, takže jeho změna krok nikdy
znovu nekompiluje. Měkké mohou být jen kontroly a kontrola, která vůbec nemohla
běžet (protože například nebyla nikdy zkompilována), zastaví běh, i když je
měkká.

## Extract: uložení tabulky do souboru

Krok extract přečte každý řádek tabulky, mřížky ARIA nebo seznamu a zapíše sloupce,
které jmenujete, do souboru. Claude vybere tabulku a sloupce jen jednou; samotné
čtení je obyčejný kód, takže přehrání nic nestojí.

- **Řádky:** řádky, které se objeví až při posouvání, se čtou posouváním tabulky
  a tlačítko „další stránka“ se následuje, dokud není neaktivní nebo nepřidává
  žádné řádky.
- **Sloupce:** název odpovídá záhlaví, které se mu rovná, začíná jím nebo ho
  obsahuje, takže `Product ID` najde `Product ID (Product)`.
- **Formát:** rozhoduje přípona souboru: `.txt` (řádky oddělené čárkami,
  výchozí), `.csv`, `.tsv`, `.json` nebo `.xlsx`. Soubor Excelu dostane tučný
  řádek záhlaví, který zůstává na očích, filtr na každém sloupci, čísla jako čísla
  a webové adresy jako odkazy.
- **Kam:** `.sentinel/runs/<run>/<file>` (s odkazem z běhu) a nejnovější kopie do
  `.sentinel/exports/<card>/<file>`.

```yaml
- type: extract
  text: save the stock list
  options:
    locator: {strategy: css, value: '#stock'}
    columns: [Code, Title, Price]
    file: stock.csv
```

Krok selže, když jmenovaný sloupec chybí nebo když tabulka nemá žádné řádky
(nastavte `allow_empty: true`, chcete-li to přijmout).

Extract může uložit i **pole formuláře**: jeden řádek na pole, s jeho popiskem a
aktuální hodnotou („ulož všechna pole záznamu jako `{{product}}.record.json`“).
Čte textová pole, rozbalovací seznamy, zaškrtávací políčka a přepínače a ve
formulářích Power Apps řízených modelem (Dynamics 365) také vyhledávací pole a
hodnoty jen pro čtení. V souboru karty je to `what: fields`.

### Výsledky hledání a další opakované bloky

Výsledky hledání obvykle nejsou tabulka: každý výsledek je samostatný blok. Pomocí
`what: records` řeknete, který blok je jeden záznam a kde v něm leží hodnota
každého sloupce. Píše se to ručně; Claude se neúčastní.

```yaml
- type: extract
  text: save the flats
  options:
    what: records
    locator: {strategy: css, value: '#results'}   # the element around all results
    row: article.result                            # one result
    cells:
      Site: =Demo lets                 # always this text
      Title: a.title                   # text of the first match in the result
      Link: a.title@href               # an attribute; a link comes out in full
      Id: '@data-id'                   # an attribute of the result itself
      Rent: .price || .cost | number   # first place that holds something; the number only
    file: flats.xlsx
```

Seznam, který při posouvání načítá další výsledky, se posune až na konec a
tlačítko `next_page` se následuje jako u tabulky. Pokud se nad výsledky otevře
vyskakovací okno a zakryje toto tlačítko, stiskne se Escape a kliknutí se zkusí
ještě jednou.

Extract záznamů přijímá další čtyři volby:

| Volba | Co dělá |
|---|---|
| `key: Id` | Sloupec, který výsledky rozlišuje. Výsledek, který se objeví znovu, například jako zvýrazněná kopie, se uloží jednou. Bez klíče se výsledky, které zní úplně stejně, uloží jednou. |
| `drop_if: {Description: 'room to rent'}` | Vynechá výsledky, jejichž sloupec odpovídá vzoru (regulární výraz, bez ohledu na velikost písmen). |
| `at_most: {Rent: 1600}` | Vynechá výsledky, jejichž sloupec obsahuje větší číslo. Hodnota, která není číslo, projde. |
| `append: true` | Přidává do souboru, který tento běh už uložil, pro kartu, která hledá víc než jednou, například jednou na datový řádek. Nový běh začne nový soubor. Vyžaduje `.xlsx`, `.csv`, `.tsv` nebo `.json`. |

### Psaní klávesu po klávese

`verb: type` stiskne klávesy hodnoty jednu po druhé, počínaje polem, které
jmenujete. Použijte ho pro hodnotu rozdělenou do několika políček po jednom znaku,
třeba šestimístný ověřovací kód: stránka po každé klávese přejde do dalšího
políčka, což běžné `fill` nevyvolá.

```yaml
- type: action
  text: type the code {{code}} into the code boxes
  options:
    verb: type
    locator: {strategy: css, value: '#otp-box-0'}
    value: '{{code}}'
```

<a id="actions-on-the-browser-itself"></a>

### Akce na samotném prohlížeči

Některé akce se netýkají prvku. Nepotřebují lokátor ani AI a editor karet je
nabízí jako **Hotovou akci** v Podrobnostech kroku:

| Volby | Co dělá |
|---|---|
| `verb: reload` | Znovu načte stránku (měkké obnovení, jako F5) |
| `verb: hard_reload` | Znovu ji načte bez mezipaměti prohlížeče (tvrdé obnovení) |
| `verb: clear_cookies` | Zapomene všechny cookies; s `value: name` jen tuto jednu |
| `verb: network`, `value: offline` | Změní připojení: `strong`, `medium`, `weak` nebo `offline` |
| `verb: scroll_to`, `value: bottom` | Posune na začátek (`top`) nebo konec (`bottom`) stránky; s lokátorem k danému prvku |
| `verb: wait`, `value: 5` | Čeká daný počet sekund |
| `verb: set_cookie`, `set_storage`, `set_session_storage`, `set_header` | Předá prohlížeči hodnotu, kterou si uchoval krok API: viz [Karty API](api-cards.md#one-card-on-the-api-and-in-the-browser) |

### Čekání

- **Implicitní čekání.** Každý krok čeká na svůj prvek a každá kontrola čeká, až
  bude platit, nejvýš do časového limitu kroku:
  `[tool.sentinel.browser] timeout_ms` (10 sekund), nebo vlastní
  `session: {wait: 30}` karty v sekundách.
- **Explicitní čekání.** Jeden krok může mít vlastní čas: `timeout: 60` na kroku,
  v sekundách. Použijte ho pro ten jeden pomalý krok, nebo aby se kontrola vzdala
  dřív. Krok tím znovu nekompiluje.
- **Čekat, dokud.** Akce, která čeká, až bude prvek `visible`, `hidden`,
  `enabled` nebo `disabled`:

  ```yaml
  - type: action
    text: wait until the spinner is gone
    timeout: 45
    options:
      verb: wait_until
      value: hidden
      locator: {strategy: css, value: .spinner}
  ```

  Chcete-li čekat na text, počet řádků nebo adresu, použijte krok aserce: ten už
  čeká, dokud neplatí.
- **Pevné čekání.** `verb: wait` udělá pauzu na daný počet sekund. Dejte přednost
  ostatním: pevné čekání je buď příliš krátké, nebo plýtvá časem.

### Kroky, které možná nemají co dělat

Ručně napsanou akci lze označit `optional: true`. Když její prvek po pěti
sekundách na stránce není, krok se vynechá a běh pokračuje. Použijte ji pro věci,
které se objevují jen někdy, třeba dotaz na cookies:

```yaml
- type: action
  text: choose Reject all if the cookie question shows
  options:
    verb: click
    locator: {strategy: css, value: '#reject-all'}
    optional: true
```

### Přeskočení práce, která už je hotová

Ručně napsanou kontrolu lze označit `skip_rest: true`. Ptá se pak, zda je práce
tohoto řádku už hotová. Když kontrola platí do pěti sekund, kroky po ní se pro
daný řádek přeskočí a řádek se počítá jako přeskočený, ne jako selhaný; karta
přesto projde. Když neplatí, běh pokračuje. Použijte ji v kartách, které přidávají
data, aby druhý běh nechal na pokoji, co přidal první:

```yaml
- type: assert
  text: skip the row when the list already has product {{product}}
  options:
    check: visible
    locator: {strategy: css, value: '[role="row"]:has-text("{{product}}")'}
    skip_rest: true
```

Ať kontrola hledá samotnou věc, ne známku, že chybí. Stránka, která je pomalá nebo
rozbitá, pak přejde k dalšímu kroku a selže tam, místo aby byla považována za
hotovou práci. Stránka karty i stránka běhu říkají, kolik řádků bylo přeskočeno, a
„Spustit řádky, které minule selhaly“ je vynechá.

## Samoopravování

Když hlavní lokátor přestane odpovídat, zkoušejí se záložní a krok se ohlásí jako
*opravený*, místo aby potichu prošel. Žádná AI se neúčastní: prvek je na stránce,
takže Sentinel pro něj vypracuje novou sadu lokátorů a uloží ji jako **navrženou**
změnu. Karty se to nedotkne.

Navržené změny jsou uvedeny na stránce **Lokátory** (a v
`uv run sentinel locators`) jako diff: přidané, ponechané a odebrané lokátory a k
tomu, co se změnilo na samotném prvku, třeba jeho text nebo id. **Schválit**
zapíše nové lokátory do karty; **Zamítnout** ponechá staré a stejná změna se už
znovu nenavrhne.

```bash
uv run sentinel locators                # what is waiting
uv run sentinel locators approve 3      # or: approve all
uv run sentinel locators reject 3
```

Každá verze každého prvku se uchovává v `.sentinel/locators.db`, malém úložišti
dokumentů: stránka (původ a cesta), prvek (tag, text, id, testovací id, třídy a
tak dále) a jeho seřazené lokátory. Soubor karty zůstává zdrojem pravdy pro
přehrávání, takže CI a kolegové nepotřebují nic než karty.

Pokud jsou mrtvé všechny lokátory, krok selže; s `--sentinel-heal` Claude prvek
najde znovu, krok se zopakuje a označí se **Zkontrolovat**, dokud někdo nový
lokátor neschválí.

## Porovnání dvou systémů

Chcete-li ověřit, že jeden systém má stejná data jako jiný, a srovnat ho tam, kde
je nemá:

1. **Přečíst oba.** Vytvořte dvě volné karty se stejnými datovými řádky, jednu
   pro každý systém, které otevřou záznam a uloží jeho pole jako
   `{{product}}.<form>.json`. Řádek, jehož záznam neexistuje, selže.
2. **Porovnat.** `uv run sentinel compare <trusted-card> <other-card>` porovná
   soubory se stejným názvem a vypíše, která pole se liší a které záznamy druhému
   systému chybějí. Zapíše `differences.csv` a pod `by-field` malou tabulku pro
   každé pole se sloupci `product`, `value` (co má důvěryhodný systém) a
   `current`. `--ignore "Created On" Owner` pole vynechá.
3. **Použít.** Pro každé pole, které se má opravit, vytvořte kartu, která ho
   nastaví, s `{{product}}` a `{{value}}` v popisu, a importujte tabulku tohoto
   pole jako její datové řádky. Nic se nezmění, dokud takovou kartu nespustíte,
   takže rozdíly lze nejdřív zkontrolovat.

Porovnání je prosté čtení souborů: žádný prohlížeč, žádná AI.
