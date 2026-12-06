# Lokalisatie

Onderdeel van de [documentatie van Sentinel in het Nederlands](README.md).

Een kaart kan één keer per taal draaien, waarbij elke pagina in elke taal
wordt gecontroleerd. Het werkt zoals de toegankelijkheidsscans: geen stap
ervoor, geen AI. Zet **Lokalisatie** aan in de instellingen van de kaart, of
schrijf het in het bestand van de kaart:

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

Elke taal draait in een nieuwe browser waarvan de eigen taal de code is, dus
er blijft niets van de vorige taal over. Daarnaast zegt `switch` waar de app
haar taal bewaart:

- `storage`: een waarde in de localStorage van de browser, daar gezet voordat
  een script van de pagina draait. Sommige apps bewaren die als JSON-tekst,
  tussen aanhalingstekens (`"de_DE"`), en negeren een waarde zonder: zet
  `quoted: true` voor die apps.
- `cookie`: een cookie voor de site van elke Navigeren-stap, gezet voordat de
  pagina wordt opgevraagd. Een site die haar taal op de server kiest, zoals
  Django met `django_language`, heeft die vanaf het allereerste verzoek nodig.
- `query`: een parameter die aan het adres van elke Navigeren-stap wordt
  toegevoegd.

Een stap kan ook `{{language}}` (de code) en `{{language_key}}` (de naam die
de app eraan geeft) gebruiken, bijvoorbeeld om de taal in een menu te kiezen.

In de webapp worden talen toegevoegd uit een lijst (`sentinel/languages.py`),
of door een andere code te typen die een browser kent. **Opmaak van de
waarde** schrijft de waarde van de app voor allemaal op één manier (`de_DE`,
`de` of `de-DE`), en één waarde kan in haar vak worden gecorrigeerd. De eerste
taal in de lijst is de referentie.

Een controle waarvan de verwachte tekst een formulering is, zoals `the page says Sign in to your
account`, wordt in de eerste taal geschreven. In de andere talen vraagt een
controle van de tekst van een element, van elke tekst in een lijst of van de
titel van de pagina alleen dat er tekst is, en het resultaat zegt wat er werd
gelezen. Waarden, getallen, attributen, adressen, codes en teksten die uit een
datarij komen, worden zoals altijd vergeleken. Om ook de formulering in een
taal te vergelijken, geef je de stap die tekst:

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

Markeer die formuleringscontroles `soft: true`, zodat een verkeerde tekst in
één taal de volgende controles niet overslaat.

Een stap die zijn element via de formulering vindt (een rol met een naam, een
label, een tekst) kan het in een andere taal niet vinden: zulke stappen hebben
een locator nodig die niet van de taal afhangt, zoals een test id.

Na elke geslaagde stap worden de teksten van de pagina gelezen: de zichtbare
tekst, en de voorbeeldteksten, tooltips, beschrijvingen van afbeeldingen en
labels voor schermlezers die in attributen staan. Er worden drie niveaus van
problemen gemeld:

| Niveau | Regel | Wat het vindt |
|---|---|---|
| `untranslated` | `same-as-source` | een tekst die hetzelfde leest als in de eerste taal |
| | `translation-key` | een sleutel die in plaats van een tekst wordt getoond: `order.state.label`, `LOGIN_TITLE` |
| `content` | `placeholder` | een plaatshouder die niet is ingevuld: `{{name}}`, `{0}`, `%s` |
| | `broken-characters` | een verkeerde codering van de tekst: `GrÃ¶ÃŸe`, `�` |
| | `html-as-text` | `&amp;` of `<b>` als tekst getoond |
| | `cut-off` | een knop, link, label, titel of kolomkop die niet past |
| | `page-language` | het attribuut `lang` van de pagina noemt een andere taal |
| `format` | `date-format` | een datum in cijfers met het verkeerde scheidingsteken of de verkeerde volgorde |
| | `time-format` | AM of PM waar de 24-uursklok wordt gebruikt |
| | `number-format` | het verkeerde decimaal- of duizendtalscheidingsteken |

Hoe een taal datums en getallen schrijft, wordt aan de browser gevraagd
(`Intl`, die de Unicode CLDR-gegevens meebrengt), en niet hier in een tabel
bijgehouden.

- Elk probleem wordt één keer per taal gemeld. In de rapporten verschijnen de
  controles onder een kop per taal, naast de stap waarna ze kwamen.
- Tekst in de cellen van een tabel telt als gegevens en wordt niet met de
  eerste taal vergeleken. Elementen gemarkeerd met `translate="no"` worden
  helemaal overgeslagen.
- Pictogrammen die een pictogramlettertype tekent (Material Symbols, Font
  Awesome), worden als hun naam geschreven, zoals `expand_more`: die worden
  overgeslagen. Een label dat alleen voor schermlezers is, wordt gelezen, maar
  nooit als afgekapt gemeld.
- Een tekst die alleen bestaat uit `ignore`-termen, getallen, adressen of
  woorden van minder dan drie letters, is nooit „onvertaald".
- Een getal dat op twee manieren gelezen kan worden (`1.234`) en de
  internationale datumvorm (`2026-03-07`) worden nooit gemeld.
- De controle vindt ontbrekende en kapotte tekst. Ze kan niet beoordelen of
  een vertaling goed is.
- Met video-opname aan is de bewaarde video die van de laatste taal.

`cards/localization-demo.card.yaml` draait op een demopagina waarvan de Duitse
versie van elke soort één fout heeft.

## Eén pagina, zonder kaart

**Lokalisatie**, onder **Controles** in het menu, controleert één webpagina
zonder kaart. Kies de **Hoofdtaal**, de taal waarin de pagina geschreven is,
en een of meer **Doeltalen**. **Waar de app zijn taal bewaart** en
**Opmaak van de waarde** werken zoals in de instellingen van een kaart.
**Pagina controleren** opent de pagina in de hoofdtaal en daarna in elke
doeltaal, elk in een nieuwe browser, en zet de problemen taal voor taal op een
rij. **Bewaren als kaart** bewaart de controle als kaart met deze talen, om
hem opnieuw of in CI te draaien.
