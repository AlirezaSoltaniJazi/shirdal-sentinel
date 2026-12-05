# Browser, venster en sessies

Onderdeel van de [documentatie van Sentinel in het Nederlands](README.md).

**Browser.** Gekozen op de pagina Instellingen (of met
`[tool.sentinel.browser] name`), en een kaart kan de keuze zelf maken
(`session: {browser: edge}`):

| Naam | Browser | Komt van |
|---|---|---|
| `chrome` (standaard) | Google Chrome | Geïnstalleerd op je computer |
| `edge` | Microsoft Edge | Geïnstalleerd op je computer |
| `firefox` | Firefox | De eigen build van Playwright |
| `webkit` | De engine van Safari, WebKit | De eigen build van Playwright; niet de Safari-app zelf |
| `chromium` | Chromium | De eigen build van Playwright |
| `chrome-beta`, `chrome-canary`, `edge-beta`, `edge-dev` | De versies die na de stabiele komen | Geïnstalleerd op je computer |

Gecompileerde stappen zijn niet aan een browser gebonden, dus dezelfde kaart
draait in allemaal. `uv run playwright install webkit firefox chromium` downloadt
de builds van Playwright.

**Browserversie.** De versie van een browser is de geïnstalleerde. Chrome en
Edge draaien zoals ze op de computer staan, en hun kanalen Beta, Dev en Canary
zijn eigen browsers in de lijst hierboven. Chromium, Firefox en WebKit komen
met Playwright, één vaste versie per Playwright-release (de pagina Systeem
toont welke). Om een andere versie te gebruiken, laat je
`[tool.sentinel.browser] executable_path` naar het programma van die browser
wijzen; het moet van dezelfde familie zijn als `name`.

**Apparaat (responsieve modus).** `device` en `landscape`: drie
desktopformaten en een eigen formaat, 41 telefoons en 6 tablets, van de iPhone
SE tot de iPhone 17 Pro Max en van de Pixel 5 tot de Pixel 10 Pro XL en de
reeksen Galaxy S, A, Z en Tab. Telefoons en tablets nemen schermgrootte, user
agent, pixeldichtheid en aanraakinvoer over uit de apparatenlijst van
Playwright, zoals de responsieve modus van Chrome. Firefox past grootte, user
agent en aanraking toe, maar kan een pagina niet naar de mobiele opmaak laten
overschakelen. Een pagina heeft een `<meta name="viewport">`-tag nodig om zich op
telefoonbreedte op te bouwen, zoals op een echte telefoon. Een kaart kan een
eigen apparaat hebben (`session: {device: iphone-16}`).

**User agent.** `user_agent` vervangt wat de browser een site over zichzelf
vertelt, voor het project of voor één kaart
(`session: {user_agent: "MyBot/1.0"}`).

**Internetverbinding.** `network`: `strong` (niet vertraagd, de standaard),
`medium` (1,6 Mbit/s, 150 ms vertraging), `weak` (500 kbit/s, 400 ms
vertraging) of `offline`. Offline werkt in elke browser; de verbinding
vertragen kan alleen aan Chrome, Edge en Chromium gevraagd worden, en een run
in een andere browser zegt dat en start niet. Een stap kan de verbinding midden
in een kaart veranderen (zie
[Acties op de browser zelf](../steps.md#actions-on-the-browser-itself)).

**Venster.** Elke kaart kiest in de kaartinstellingen **Zichtbaar venster
(headed)**, de standaard, of **Verborgen (headless)**
(`session: {headless: true}` in het bestand). `--sentinel-headless` en
`--sentinel-headed` gaan voor één sessie boven elke kaart. Op een machine
zonder scherm, zoals de CI, draaien kaarten altijd headless.

**Sessie.** Een kaart draait standaard in een **schone sessie**: een
wegwerpprofiel zonder cookies. Om achter een login te testen, maak je op de
pagina Profielen een **opgeslagen profiel** aan (of
`uv run sentinel profile open work --url https://example.com/login`), log je
met de hand in, sluit je het venster en kies je het profiel in de
kaartinstellingen. De **startpagina** van een profiel wordt ermee opgeslagen en
opent elke keer dat je de browser van het profiel opent. Naam en startpagina
kunnen later op de pagina Profielen veranderd worden: elk profiel wordt onder
een vaste id bewaard, dus hernoemen behoudt de logins en de kaarten die het
gebruiken. Logins worden voor elke browser apart bewaard. Sentinel bewaart ook
de sessiecookies van het profiel, die een browser bij het afsluiten normaal
vergeet, zodat logins die alleen daarin leven blijven bestaan tot de site zelf
de sessie beëindigt.
