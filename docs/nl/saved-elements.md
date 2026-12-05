# Opgeslagen elementen

Onderdeel van de [documentatie van Sentinel in het Nederlands](README.md).

Een locator woont in de stap die hem gebruikt. Dezelfde knop in tien kaarten is
tien kopieën van zijn locator. Een opgeslagen element bewaart de locator één
keer, onder een naam, en stappen gebruiken hem via die naam. Als de app
verandert, wordt het element op één plek aangepast en volgt elke stap die het
noemt.

Een app die er is voor web, Android en iOS heeft hetzelfde element drie keer,
op elk platform anders gevonden. Een opgeslagen element houdt een locator voor
elk platform, of een gemeenschappelijke voor allemaal.

## De bibliotheek

**Locators › Opgeslagen elementen** toont de bibliotheek. **Alle**,
**Gemeenschappelijk**, **Web**, **Android** en **iOS** tonen de elementen die
daar een locator hebben, en het zoeken kijkt in namen, in wat een element is en
in de locators.

- **Een element toevoegen** vraagt om een naam, wat het element is en zijn
  locators voor elke plek: één per regel, geschreven als
  `{strategy: test_id, value: search}`. De eerste wordt eerst geprobeerd, de
  andere als die niets vindt.
- **Gemeenschappelijk** bedient elk platform dat geen eigen locator heeft. De
  eigen locator van een platform gaat voor de gemeenschappelijke.
- De knoppen van een rij kopiëren `element: its_name` voor de opties van een
  stap, wijzigen het element en verwijderen het. Een rij zegt hoeveel stappen
  het gebruiken; de naam van een gebruikt element kan niet veranderd worden.

In de [Inspector](../inspector.md) slaat **Opslaan als element** een gekozen
element op met de locators die de Inspector vond: voor het platform waarop het
gekozen is, of als gemeenschappelijk. Gemeenschappelijk houdt alleen wat
overal hetzelfde betekent (een id, een label, een rol, een tekst, een
placeholder), want een pad door het scherm van het ene platform vindt niets op
een ander. Opslaan onder een bestaande naam voegt die plek aan het element toe.

## In een kaart

Een stap noemt het element in zijn opties:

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

Zo'n stap gebruikt Claude nooit. Dezelfde stappen draaien in een webkaart, een
Android-kaart en een iOS-kaart: elk vindt het element via de locator van zijn
platform.

- De locators worden **elke keer dat de stap draait** uit de bibliotheek
  gelezen, dus een wijziging in de bibliotheek vraagt niet om een kaart opnieuw
  te bewerken of te compileren.
- Een stap die een niet-opgeslagen element noemt, of een element zonder
  locator voor zijn platform en zonder gemeenschappelijke, mislukt met een regel
  die dat zegt. `sentinel check` zegt hetzelfde vóór een run.
- Een stap die een element noemt, wordt niet vanzelf hersteld als zijn locators
  niet meer kloppen: wijzig het element in de bibliotheek.

## Het bestand

De bibliotheek is een bestand tussen de kaarten, `cards/elements.yaml`, dus
het wordt gecommit en gedeeld zoals de kaarten. Het kan met de hand bewerkt
worden:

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

Een plek neemt één locator of een lijst. Een persoonlijke kaart onder
`cards/local` leest hetzelfde bestand.

Hier geprobeerd met de demosite en de demo-app Record Shop: elementen op de
pagina toegevoegd, een webkaart die ze noemt zonder AI gedraaid, en één reeks
stappen gedraaid op de stand-ins van een Android-apparaat en een iPhone vanuit
één bibliotheek.
