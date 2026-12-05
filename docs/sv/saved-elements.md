# Sparade element

En del av [dokumentationen för Sentinel på svenska](README.md).

En lokator bor i steget som använder den. Samma knapp i tio kort är tio kopior
av dess lokator. Ett sparat element håller lokatorn en gång, under ett namn,
och stegen använder den med det namnet. När appen ändras ändras elementet på
ett ställe, och varje steg som nämner det följer med.

En app som finns för webb, Android och iOS har samma element tre gånger, hittat
på olika sätt på var och en. Ett sparat element håller en lokator för varje
plattform, eller en gemensam för alla.

## Biblioteket

**Lokatorer › Sparade element** listar biblioteket. **Alla**, **Gemensam**,
**Web**, **Android** och **iOS** visar elementen som har en lokator där, och
sökningen tittar i namn, i vad ett element är och i lokatorerna.

- **Lägg till ett element** frågar efter ett namn, vad elementet är och dess
  lokatorer för varje ställe: en per rad, skriven som
  `{strategy: test_id, value: search}`. Den första provas först, de andra när
  den inte hittar något.
- **Gemensam** betjänar varje plattform som inte har en egen lokator. En
  plattforms egen lokator går före den gemensamma.
- Knapparna på en rad kopierar `element: its_name` till ett stegs alternativ,
  ändrar elementet och tar bort det. En rad säger hur många steg som använder
  det; namnet på ett element som används kan inte ändras.

I [Inspector](../inspector.md) sparar **Spara som ett element** ett valt
element med de lokatorer som Inspector hittade: för plattformen där det valdes,
eller som gemensamt. Gemensam behåller bara det som betyder samma sak överallt
(ett id, en etikett, en roll, en text, en platshållare), eftersom en sökväg
genom en plattforms skärm inte hittar något på en annan. Att spara under ett
namn som finns lägger till det stället i elementet.

## I ett kort

Ett steg nämner elementet i sina alternativ:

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

Ett sådant steg använder aldrig Claude. Samma steg körs i ett webbkort, ett
Android-kort och ett iOS-kort: vart och ett hittar elementet med lokatorn för
sin plattform.

- Lokatorerna läses från biblioteket **varje gång steget körs**, så en ändring
  i biblioteket kräver inte att något kort redigeras eller kompileras igen.
- Ett steg som nämner ett element som inte är sparat, eller ett utan lokator för
  sin plattform och utan en gemensam, misslyckas med en rad som säger det.
  `sentinel check` säger samma sak före en körning.
- Ett steg som nämner ett element lagas inte av sig självt när dess lokatorer
  slutar matcha: ändra elementet i biblioteket.

## Filen

Biblioteket är en fil bland korten, `cards/elements.yaml`, så den committas och
delas som korten. Den kan redigeras för hand:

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

Ett ställe tar en lokator eller en lista. Ett personligt kort under
`cards/local` läser samma fil.

Provat här med demowebbplatsen och demoappen Record Shop: element tillagda på
sidan, ett webbkort som nämner dem kört utan AI, och en uppsättning steg körd
på ersättare för en Android-enhet och en iPhone från ett bibliotek.
