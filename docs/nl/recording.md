# Een flow opnemen

Onderdeel van de [documentatie van Sentinel in het Nederlands](README.md).

In plaats van stappen te schrijven kun je de flow zelf doen en Sentinel ze
laten schrijven. Druk op de pagina Kaarten op **Een flow opnemen**, of vanaf de
opdrachtregel:

```bash
uv run sentinel record "Order a record" --url http://127.0.0.1:8765
uv run sentinel record "Check an order" --url example.com --profile work
```

Er opent een browservenster met de recorder van Playwright aan. Elke klik,
getypte tekst, gekozen optie en aangevinkt vakje wordt een stap. De kleine
werkbalk bovenaan de pagina voegt controles toe: dat een element zichtbaar is,
welke tekst het toont of welke waarde het heeft. Sluit het browservenster en
de nieuwe kaart opent.

- **Er wordt geen AI gebruikt.** Elke stap draagt de locator die de recorder
  vond, als met de hand geschreven opties, dus de kaart speelt meteen af met
  **Draaien**.
- De browser is degene waarin een kaart zou draaien: de browser en het
  apparaat uit de instellingen, en het gekozen opgeslagen profiel, al
  ingelogd.
- Een Enter in een veld dat je net hebt ingevuld, wordt deel van die stap
  (`submit: true`), en de klik die alleen de cursor in een veld zette, vervalt.
- Een wachtwoord dat in een veld met de naam "password" wordt getypt, wordt
  niet opgeslagen. De stap krijgt `{{password}}`, en de kaart een geheim met die
  naam, gelezen uit een variabele genoemd naar de kaart: zie
  [Geheimen en variabelen](../secrets-and-variables.md#secrets-and-variables).
  Andere getypte tekst wordt opgeslagen zoals je hem typte.
- Alleen het eerste tabblad wordt opgenomen. Acties in een ander tabblad of
  venster, het uploaden van bestanden en snapshotcontroles worden weggelaten,
  en de beschrijving van de kaart zegt dat.
- Een element dat binnen een ander gevonden wordt, zoals "de knop in de rij
  Beta", behoudt de selector die de recorder gebruikte, geschreven als
  `css`-locator met `>>` tussen de delen.

Opnemen gebruikt de eigen recorder van Playwright, gestart via een interne
aanroep die het Python-pakket van Playwright niet documenteert. Als een update
van Playwright die verandert, zegt `sentinel record` dat en mislukt
`tests/test_record_browser.py`.

## Een flow in een app opnemen

Een flow in een Android- of iOS-app wordt opgenomen in de
[Inspector](../inspector.md). Open de app op het apparaat, open de Inspector
voor dat apparaat (**Een flow opnemen** op de pagina Kaarten brengt je daar
vanuit een Android- of iOS-sectie) en druk op **Een flow opnemen**. De app
wordt opnieuw vanaf het begin geopend, zoals een run hem opent. Vanaf dan wordt
vastgelegd wat je vanaf de pagina met het apparaat doet:

| Je doet | De stap |
|---|---|
| Op een element in de afbeelding tikken | `tap the button Search`, met de locators van het element |
| Een tekst typen | `type "blue" into the textbox Search records`; de tik die de cursor in het veld zette, vervalt |
| Enter drukken na het typen | De typstap krijgt `submit: true` |
| Vegen, of op Terug of Home drukken | `swipe up`, `press back` |
| Een element kiezen en op **Toevoegen aan de opname** drukken | Een controle: dat het zichtbaar is, of wat erop staat |

De stappen verschijnen naast de afbeelding zodra ze komen, elk met een knop die
hem weer weghaalt. **Stoppen en opslaan** vraagt om een naam en slaat ze op als
een nieuwe kaart van dat platform, voor de app die op het scherm stond.
**Weggooien** beëindigt de opname en bewaart niets.

- **Er wordt geen AI gebruikt.** Elke stap draagt zijn locators, de eerste en
  de terugvalopties, dus de kaart speelt meteen af met **Draaien**.
- Een tekst die in een wachtwoordveld wordt getypt, wordt niet opgeslagen. De
  stap krijgt `{{password}}` en de kaart een geheim met die naam, zoals in een
  browser.
- Alleen wat vanaf de pagina gedaan wordt, wordt vastgelegd. Wat je in het
  eigen venster van de emulator doet, of op de telefoon zelf, wordt niet
  gezien: druk daarna op **Opnieuw kijken**, en de opname gaat vanaf daar
  verder.
- Een tik waar het apparaat geen element beschrijft, wordt niet bewaard, en de
  beschrijving van de kaart zegt dat. Lang drukken en dubbeltikken worden niet
  opgenomen: voeg zo'n stap met de hand toe.

- Een iPhone zegt niet welk veld de cursor heeft: op iOS wordt een getypte
  tekst vastgelegd als eerst op het veld getikt is.

Hier geprobeerd met de demo-app Record Shop: op een Android 16-emulator een flow
van vijf stappen die vanaf de pagina is opgenomen, en op een iOS 26.5-simulator
dezelfde flow, door een script via de Inspector gedaan. Beide zijn opgeslagen en
zonder AI gedraaid.
