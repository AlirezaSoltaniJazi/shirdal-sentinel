# Lokalisering

Del av [Sentinel-dokumentasjonen på norsk](README.md).

Et kort kan kjøre én gang per språk, med hver side sjekket på hvert av dem.
Det fungerer som tilgjengelighetsskanningene: ikke noe trinn for det, ingen
KI. Slå på **Lokalisering** i kortets innstillinger, eller skriv det i kortets
fil:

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

Hvert språk kjører i en ny nettleser med koden som eget språk, så ingenting
fra forrige språk blir igjen. I tillegg sier `switch` hvor appen holder
språket sitt:

- `storage`: en verdi i nettleserens localStorage, lagt der før noe skript på
  siden kjører. Noen apper holder den som JSON-tekst, i anførselstegn
  (`"de_DE"`), og overser en verdi uten: sett `quoted: true` for dem.
- `cookie`: en informasjonskapsel for nettstedet til hvert Naviger-trinn, satt
  før siden hentes. Et nettsted som velger språk på serveren, som Django med
  `django_language`, trenger den fra aller første forespørsel.
- `query`: en parameter lagt til adressen til hvert Naviger-trinn.

Et trinn kan også bruke `{{language}}` (koden) og `{{language_key}}` (navnet
appen gir det), for eksempel for å velge språket i en meny.

I nettappen legges språk til fra en liste (`sentinel/languages.py`), eller ved
å skrive en annen kode en nettleser kjenner. **Verdiformat** skriver appens
verdi for alle på én måte (`de_DE`, `de` eller `de-DE`), og en enkelt verdi
kan rettes i boksen sin. Det første språket i listen er referansen.

En sjekk der forventet tekst er en formulering, som `the page says Sign in to your
account`, skrives på det første språket. På de andre språkene krever en sjekk
av teksten til et element, av hver tekst i en liste eller av sidens tittel
bare at det er tekst der, og resultatet sier hva den leste. Verdier, tall,
attributter, adresser, koder og tekster som kommer fra en datarad,
sammenlignes som alltid. For også å sammenligne formuleringen på et språk,
gi trinnet den teksten:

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

Merk slike formuleringssjekker `soft: true`, så en feil tekst på ett språk
ikke hopper over de neste sjekkene.

Et trinn som finner elementet sitt via formuleringen (en rolle med et navn, en
etikett, en tekst), kan ikke finne det på et annet språk: slike trinn trenger
en lokator som ikke avhenger av språket, som en test id.

Etter hvert bestått trinn leses tekstene på siden: den synlige teksten, og
plassholdertekster, verktøytips, bildebeskrivelser og etiketter for
skjermlesere skrevet i attributter. Tre nivåer av problemer rapporteres:

| Nivå | Regel | Hva den finner |
|---|---|---|
| `untranslated` | `same-as-source` | en tekst som lyder som på det første språket |
| | `translation-key` | en nøkkel vist i stedet for en tekst: `order.state.label`, `LOGIN_TITLE` |
| `content` | `placeholder` | en plassholder som ikke ble fylt ut: `{{name}}`, `{0}`, `%s` |
| | `broken-characters` | feil koding av teksten: `GrÃ¶ÃŸe`, `�` |
| | `html-as-text` | `&amp;` eller `<b>` vist som tekst |
| | `cut-off` | en knapp, lenke, etikett, tittel eller kolonneoverskrift som ikke får plass |
| | `page-language` | sidens `lang`-attributt nevner et annet språk |
| `format` | `date-format` | en dato i tall med feil skilletegn eller rekkefølge |
| | `time-format` | AM eller PM der 24-timersklokke brukes |
| | `number-format` | feil desimal- eller tusenskilletegn |

Hvordan et språk skriver datoer og tall, spørres nettleseren om (`Intl`, som
har Unicode CLDR-dataene), og holdes ikke her i en tabell.

- Hvert problem rapporteres én gang per språk. I rapportene vises sjekkene
  under en overskrift per språk, ved siden av trinnet de kom etter.
- Tekst i cellene i en tabell regnes som data og sammenlignes ikke med det
  første språket. Elementer merket `translate="no"` utelates helt.
- Ikoner tegnet av en ikonskrift (Material Symbols, Font Awesome) skrives som
  navnet sitt, som `expand_more`: de utelates. En etikett som bare er for
  skjermlesere, leses, men rapporteres aldri som avkuttet.
- En tekst laget bare av `ignore`-uttrykk, tall, adresser eller ord på færre
  enn tre bokstaver, er aldri «uoversatt».
- Et tall som kan leses på to måter (`1.234`), og den internasjonale
  datoformen (`2026-03-07`) rapporteres aldri.
- Sjekken finner manglende og ødelagt tekst. Den kan ikke vurdere om en
  oversettelse er god.
- Med videoopptak slått på er videoen som lagres, den fra det siste språket.

`cards/localization-demo.card.yaml` kjører på en demoside der den tyske
versjonen har én feil av hver sort.

## Én side, uten kort

**Lokalisering**, under **Sjekker** i menyen, sjekker én nettside uten kort.
Velg **Hovedspråk**, språket siden ble skrevet på, og ett eller flere
**Målspråk**. **Hvor appen oppbevarer språket sitt** og **Verdiformat** virker
som i innstillingene til et kort. **Sjekk siden** åpner siden på hovedspråket
og så på hvert målspråk, hvert i en ny nettleser, og lister problemene språk
for språk. **Behold som kort** lagrer sjekken som et kort med disse språkene,
for å kjøre den igjen eller i CI.
