# Lokalizace

Součást [dokumentace Sentinelu v češtině](README.md).

Karta může běžet jednou pro každý jazyk, přičemž se každá stránka zkontroluje
v každém z nich. Funguje to jako kontroly přístupnosti: žádný krok pro to,
žádná AI. Zapněte **Lokalizace** v nastavení karty, nebo to zapište do souboru
karty:

```yaml
localization:
  languages:            # the first one is what the others are compared with
    - code: en-GB       # how browsers know the language; sets dates and numbers
      key: en           # what the app itself calls it (default: the code)
    - code: de-DE
      key: de
    - code: fr-FR
      key: fr
  switch: storage       # browser (default), storage, cookie or query
  name: i18nextLng      # the storage key, cookie or query parameter
  quoted: false         # storage only. true: the value is kept in quotes ("de")
  check: [untranslated, content, format]   # default: all three
  report_only: false    # true: list the problems, never fail
  ignore: [Acme]        # texts that need no translation
```

Každý jazyk běží v novém prohlížeči, jehož vlastní jazyk je kód, takže z
předchozího jazyka nic nezůstane. Navíc `switch` říká, kde aplikace drží svůj
jazyk:

- `storage`: hodnota v localStorage prohlížeče, uložená tam dřív, než se
  spustí jakýkoli skript stránky. Některé aplikace ji drží jako text JSON, v
  uvozovkách (`"de_DE"`), a hodnotu bez nich ignorují: pro ně nastavte
  `quoted: true`.
- `cookie`: cookie pro web každého kroku Navigovat, nastavená dřív, než se o
  stránku požádá. Web, který volí jazyk na serveru, jako Django s
  `django_language`, ji potřebuje od úplně prvního požadavku.
- `query`: parametr přidaný k adrese každého kroku Navigovat.

Krok může také použít `{{language}}` (kód) a `{{language_key}}` (název, který
mu dává aplikace), například k volbě jazyka v nabídce.

Ve webové aplikaci se jazyky přidávají ze seznamu (`sentinel/languages.py`),
nebo napsáním jakéhokoli jiného kódu, který prohlížeč zná. **Formát hodnoty**
zapíše hodnotu aplikace pro všechny jedním způsobem (`de_DE`, `de` nebo
`de-DE`) a jednotlivou hodnotu lze opravit v jejím políčku. První jazyk
seznamu je výchozí pro porovnání.

Kontrola, jejíž očekávaný text je formulace, jako `the page says Sign in to your
account`, se píše v prvním jazyce. V ostatních jazycích kontrola textu prvku,
každého textu seznamu nebo titulku stránky jen požaduje, aby tam byl nějaký
text, a její výsledek řekne, co přečetla. Hodnoty, čísla, atributy, adresy,
kódy a texty z řádku dat se porovnávají jako vždy. Chcete-li porovnat i
formulaci v některém jazyce, dejte kroku ten text:

```yaml
- type: assert
  text: the page says Sign in to your account
  options:
    check: text
    expected: Sign in to your account
    expected_in:          # by language code; "de" stands for every German
      de: Melden Sie sich bei Ihrem Konto an
      es: Inicia sesión en tu cuenta
    locator: {strategy: css, value: h1}
```

Označte takové kontroly formulace `soft: true`, aby špatný text v jednom
jazyce nepřeskočil další kontroly.

Krok, který najde svůj prvek podle formulace (role s názvem, popisek, text),
ho v jiném jazyce nenajde: takové kroky potřebují lokátor, který na jazyce
nezávisí, jako test id.

Po každém úspěšném kroku se přečtou texty stránky: viditelný text a zástupné
texty, tipy, popisy obrázků a popisky pro čtečky obrazovky zapsané v
atributech. Hlásí se tři úrovně problémů:

| Úroveň | Pravidlo | Co najde |
|---|---|---|
| `untranslated` | `same-as-source` | text, který zní stejně jako v prvním jazyce |
| | `translation-key` | klíč zobrazený místo textu: `order.state.label`, `LOGIN_TITLE` |
| `content` | `placeholder` | zástupný symbol, který nebyl vyplněn: `{{name}}`, `{0}`, `%s` |
| | `broken-characters` | chybné kódování textu: `GrÃ¶ÃŸe`, `�` |
| | `html-as-text` | `&amp;` nebo `<b>` zobrazené jako text |
| | `cut-off` | tlačítko, odkaz, popisek, nadpis nebo záhlaví sloupce, které se nevejde |
| | `page-language` | atribut `lang` stránky uvádí jiný jazyk |
| `format` | `date-format` | datum v číslicích se špatným oddělovačem nebo pořadím |
| | `time-format` | AM nebo PM tam, kde se používá 24hodinový čas |
| | `number-format` | špatný oddělovač desetinných míst nebo tisíců |

Jak jazyk píše data a čísla, se zjišťuje od prohlížeče (`Intl`, který nese
data Unicode CLDR), a nedrží se to zde v tabulce.

- Každý problém se hlásí jednou za jazyk. Ve zprávách se kontroly zobrazují
  pod nadpisem pro každý jazyk, vedle kroku, po kterém přišly.
- Text v buňkách tabulky se počítá jako data a neporovnává se s prvním
  jazykem. Prvky označené `translate="no"` se zcela vynechávají.
- Ikony kreslené písmem ikon (Material Symbols, Font Awesome) jsou zapsané
  svým názvem, například `expand_more`: vynechávají se. Popisek určený jen pro
  čtečky obrazovky se čte, ale nikdy se nehlásí jako oříznutý.
- Text složený jen z výrazů `ignore`, čísel, adres nebo slov kratších než tři
  písmena není nikdy „nepřeložený“.
- Číslo, které lze číst dvěma způsoby (`1.234`), a mezinárodní tvar data
  (`2026-03-07`) se nikdy nehlásí.
- Kontrola najde chybějící a rozbitý text. Nedokáže posoudit, zda je překlad
  dobrý.
- Se zapnutým nahráváním videa se uloží video posledního jazyka.

`cards/localization-demo.card.yaml` běží na ukázkové stránce, jejíž německá
verze má od každého druhu jednu chybu.

## Jedna stránka bez karty

**Lokalizace** pod **Kontroly** v nabídce zkontroluje jednu webovou stránku
bez karty. Vyberte její **Hlavní jazyk**, ve kterém byla stránka napsána, a
jeden nebo více jazyků v poli **Cílové jazyky**.
**Kde aplikace uchovává svůj jazyk** a **Formát hodnoty** fungují jako v
nastavení karty. **Zkontrolovat stránku** otevře stránku v hlavním jazyce a
pak v každém cílovém jazyce, pokaždé v novém prohlížeči, a vypíše problémy
jazyk po jazyku. **Ponechat jako kartu** uloží kontrolu jako kartu s těmito
jazyky, abyste ji mohli spustit znovu nebo v CI.
