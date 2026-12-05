# Lagrede elementer

Del av [dokumentasjonen for Sentinel på norsk](README.md).

En lokator bor inne i trinnet som bruker den. Den samme knappen i ti kort er ti
kopier av lokatoren. Et lagret element holder lokatoren én gang, under et navn,
og trinn bruker den med det navnet. Når appen endres, endres elementet ett sted,
og alle trinn som nevner det, følger etter.

En app som finnes for web, Android og iOS, har det samme elementet tre ganger,
funnet på en annen måte på hver. Et lagret element holder en lokator for hver
plattform, eller en felles for alle.

## Biblioteket

**Lokatorer › Lagrede elementer** viser biblioteket. **Alle**, **Felles**,
**Web**, **Android** og **iOS** viser elementene som har en lokator der, og
søket ser i navn, i hva et element er og i lokatorene.

- **Legg til et element** spør etter et navn, hva elementet er og lokatorene
  for hvert sted: én per linje, skrevet som `{strategy: test_id, value: search}`.
  Den første prøves først, de andre når den ikke finner noe.
- **Felles** betjener hver plattform som ikke har sin egen lokator. En
  plattforms egen lokator går foran den felles.
- Knappene på en rad kopierer `element: its_name` til alternativene for et
  trinn, endrer elementet og fjerner det. En rad sier hvor mange trinn som
  bruker det; navnet på et element som er i bruk, kan ikke endres.

I [Inspector](../inspector.md) lagrer **Lagre som et element** et valgt element
med lokatorene Inspector fant: for plattformen det ble valgt på, eller som
felles. Felles beholder bare det som betyr det samme overalt (en id, en
etikett, en rolle, en tekst, en plassholder), siden en sti gjennom én plattforms
skjerm ikke finner noe på en annen. Å lagre under et navn som finnes, legger det
stedet til elementet.

## I et kort

Et trinn nevner elementet i alternativene sine:

```yaml
- type: action
  text: search for blue
  options: {verb: fill, value: blue, element: search_field}
- type: action
  text: press search
  options: {element: search_button}
- type: assert
  text: the status says 3 records
  options: {check: text, expected: 3 records, element: status}
```

Et slikt trinn bruker aldri Claude. De samme trinnene kjører i et webkort, et
Android-kort og et iOS-kort: hvert finner elementet med lokatoren for sin
plattform.

- Lokatorene leses fra biblioteket **hver gang trinnet kjører**, så en endring i
  biblioteket krever ikke at noe kort redigeres eller kompileres på nytt.
- Et trinn som nevner et element som ikke er lagret, eller et uten lokator for
  sin plattform og uten en felles, feiler med en linje som sier det.
  `sentinel check` sier det samme før en kjøring.
- Et trinn som nevner et element, repareres ikke av seg selv når lokatorene
  slutter å passe: endre elementet i biblioteket.

## Filen

Biblioteket er én fil blant kortene, `cards/elements.yaml`, så den committes og
deles som kortene. Den kan redigeres for hånd:

```yaml
search_button:
  about: The button that starts a search
  common:
  - {strategy: test_id, value: search_button}

search_field:
  web:
  - {strategy: role, value: searchbox, name: Search records}
  - {strategy: css, value: '#q'}
  android:
  - {strategy: test_id, value: search}
  ios:
  - {strategy: test_id, value: search}
```

Et sted tar én lokator eller en liste. Et personlig kort under `cards/local`
leser den samme filen.

Prøvd her med demonettstedet og demo-appen Record Shop: elementer lagt til på
siden, et webkort som nevner dem, kjørt uten KI, og ett sett med trinn kjørt på
stand-ins for en Android-enhet og en iPhone fra ett bibliotek.
