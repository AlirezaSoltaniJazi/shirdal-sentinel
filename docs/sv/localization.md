# Lokalisering

Del av [Sentinels dokumentation på svenska](README.md).

Ett kort kan köras en gång per språk, med varje sida kontrollerad på vart och
ett. Det fungerar som tillgänglighetsskanningarna: inget steg för det, ingen
AI. Slå på **Lokalisering** i kortets inställningar, eller skriv det i
kortets fil:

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

Varje språk körs i en ny webbläsare vars eget språk är koden, så ingenting från
föregående språk finns kvar. Dessutom säger `switch` var appen håller sitt
språk:

- `storage`: ett värde i webbläsarens localStorage, placerat där innan något
  skript på sidan körs. Vissa appar håller det som JSON-text, inom
  citattecken (`"de_DE"`), och bortser från ett värde utan dem: sätt
  `quoted: true` för dem.
- `cookie`: en kaka för webbplatsen i varje Navigera-steg, satt innan sidan
  begärs. En webbplats som väljer språk på servern, som Django med
  `django_language`, behöver den från allra första begäran.
- `query`: en parameter som läggs till adressen i varje Navigera-steg.

Ett steg kan också använda `{{language}}` (koden) och `{{language_key}}`
(namnet appen ger det), till exempel för att välja språket i en meny.

I webbappen läggs språk till från en lista (`sentinel/languages.py`), eller
genom att skriva någon annan kod som en webbläsare känner till.
**Värdeformat** skriver appens värde för alla på ett sätt (`de_DE`, `de` eller
`de-DE`), och ett enskilt värde kan rättas i sin ruta. Det första språket i
listan är referensen.

En kontroll vars förväntade text är en formulering, som `the page says Sign in to your
account`, skrivs på det första språket. På de andra språken kräver en kontroll
av ett elements text, av varje text i en lista eller av sidans titel bara att
det finns text, och resultatet säger vad den läste. Värden, tal, attribut,
adresser, koder och texter som kommer från en datarad jämförs som alltid. För
att också jämföra formuleringen på ett språk, ge steget den texten:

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

Märk sådana formuleringskontroller `soft: true`, så att en felaktig text på
ett språk inte hoppar över nästa kontroller.

Ett steg som hittar sitt element genom formuleringen (en roll med ett namn, en
etikett, en text) kan inte hitta det på ett annat språk: sådana steg behöver
en lokator som inte beror på språket, som ett test id.

Efter varje godkänt steg läses sidans texter: den synliga texten, och
platshållartexter, verktygstips, bildbeskrivningar och etiketter för
skärmläsare skrivna i attribut. Tre nivåer av problem rapporteras:

| Nivå | Regel | Vad den hittar |
|---|---|---|
| `untranslated` | `same-as-source` | en text som lyder som på det första språket |
| | `translation-key` | en nyckel som visas i stället för en text: `order.state.label`, `LOGIN_TITLE` |
| `content` | `placeholder` | en platshållare som inte fylldes i: `{{name}}`, `{0}`, `%s` |
| | `broken-characters` | fel kodning av texten: `GrÃ¶ÃŸe`, `�` |
| | `html-as-text` | `&amp;` eller `<b>` visat som text |
| | `cut-off` | en knapp, länk, etikett, titel eller kolumnrubrik som inte får plats |
| | `page-language` | sidans `lang`-attribut anger ett annat språk |
| `format` | `date-format` | ett datum i siffror med fel avgränsare eller ordning |
| | `time-format` | AM eller PM där 24-timmarsklocka används |
| | `number-format` | fel decimal- eller tusentalsavgränsare |

Hur ett språk skriver datum och tal frågas webbläsaren om (`Intl`, som har
Unicode CLDR-data), och hålls inte här i en tabell.

- Varje problem rapporteras en gång per språk. I rapporterna visas
  kontrollerna under en rubrik per språk, bredvid steget de kom efter.
- Text i en tabells celler räknas som data och jämförs inte med det första
  språket. Element märkta `translate="no"` utelämnas helt.
- Ikoner som ritas av ett ikontypsnitt (Material Symbols, Font Awesome)
  skrivs som sitt namn, som `expand_more`: de utelämnas. En etikett som bara
  finns för skärmläsare läses, men rapporteras aldrig som avhuggen.
- En text som bara består av `ignore`-termer, tal, adresser eller ord på färre
  än tre bokstäver är aldrig ”oöversatt”.
- Ett tal som kan läsas på två sätt (`1.234`) och den internationella
  datumformen (`2026-03-07`) rapporteras aldrig.
- Kontrollen hittar saknad och trasig text. Den kan inte bedöma om en
  översättning är bra.
- Med videoinspelning påslagen är videon som sparas den från det sista
  språket.

`cards/localization-demo.card.yaml` körs på en demosida vars tyska version har
ett fel av varje sort.

## En sida, utan kort

**Lokalisering**, under **Kontroller** i menyn, kontrollerar en webbsida utan
kort. Välj **Huvudspråk**, språket sidan skrevs på, och ett eller flera
**Målspråk**. **Var appen förvarar sitt språk** och **Värdeformat** fungerar
som i ett korts inställningar. **Kontrollera sidan** öppnar sidan på
huvudspråket och sedan på varje målspråk, vart och ett i en ny webbläsare, och
listar problemen språk för språk. **Behåll som kort** sparar kontrollen som
ett kort med dessa språk, för att köra den igen eller i CI.
