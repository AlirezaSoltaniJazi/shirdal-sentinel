# Selain, ikkuna ja istunnot

Osa [Sentinelin suomenkielistä dokumentaatiota](README.md).

**Selain.** Valitaan Asetukset-sivulla (tai kohdassa
`[tool.sentinel.browser] name`), ja kortti voi tehdä valinnan itse
(`session: {browser: edge}`):

| Nimi | Selain | Mistä se tulee |
|---|---|---|
| `chrome` (oletus) | Google Chrome | Asennettu tietokoneellesi |
| `edge` | Microsoft Edge | Asennettu tietokoneellesi |
| `firefox` | Firefox | Playwrightin oma käännös |
| `webkit` | Safarin moottori, WebKit | Playwrightin oma käännös; ei itse Safari-sovellus |
| `chromium` | Chromium | Playwrightin oma käännös |
| `chrome-beta`, `chrome-canary`, `edge-beta`, `edge-dev` | Vakaata versiota seuraavat versiot | Asennettu tietokoneellesi |

Käännetyt vaiheet eivät ole sidottuja selaimeen, joten sama kortti toimii
kaikissa. `uv run playwright install webkit firefox chromium` lataa
Playwrightin käännökset.

**Selaimen versio.** Selaimen versio on asennettu versio. Chrome ja Edge
toimivat sellaisina kuin ne ovat tietokoneella, ja niiden Beta-, Dev- ja
Canary-kanavat ovat omia selaimiaan yllä olevassa luettelossa. Chromium,
Firefox ja WebKit tulevat Playwrightin mukana, yksi kiinteä versio Playwrightin
julkaisua kohden (Järjestelmä-sivu näyttää minkä). Käyttääksesi muuta versiota
osoita `[tool.sentinel.browser] executable_path` kyseisen selaimen ohjelmaan;
sen on oltava samaa perhettä kuin `name`.

**Laite (responsiivinen tila).** `device` ja `landscape`: kolme
työpöytäkokoa ja yksi mukautettu, 41 puhelinta ja 6 tablettia, iPhone SE:stä
iPhone 17 Pro Maxiin ja Pixel 5:stä Pixel 10 Pro XL:ään sekä Galaxy S-, A-, Z-
ja Tab-sarjat. Puhelimet ja tabletit saavat näytön koon, user agentin,
pikselitiheyden ja kosketussyötteen Playwrightin laiteluettelosta, kuten
Chromen responsiivinen tila. Firefox soveltaa koon, user agentin ja
kosketuksen, mutta ei voi vaihtaa sivua mobiiliasetteluun. Sivu tarvitsee
`<meta name="viewport">`-tagin asettuakseen puhelimen levyiseksi, kuten oikeassa
puhelimessa. Kortilla voi olla oma laitteensa
(`session: {device: iphone-16}`).

**User agent.** `user_agent` korvaa sen, mitä selain kertoo sivustolle
olevansa, projektille tai yhdelle kortille
(`session: {user_agent: "MyBot/1.0"}`).

**Internetyhteys.** `network`: `strong` (ei hidastettu, oletus), `medium`
(1,6 Mbit/s, 150 ms viive), `weak` (500 kbit/s, 400 ms viive) tai `offline`.
Offline toimii kaikissa selaimissa; yhteyden hidastamista voi pyytää vain
Chromelta, Edgeltä ja Chromiumilta, ja ajo toisessa selaimessa kertoo sen eikä
käynnisty. Vaihe voi muuttaa yhteyttä kesken kortin (katso
[Toiminnot itse selaimelle](../steps.md#actions-on-the-browser-itself)).

**Ikkuna.** Jokainen kortti valitsee kortin asetuksissa **Näkyvä ikkuna
(headed)**, oletuksen, tai **Piilotettu (headless)**
(`session: {headless: true}` tiedostossa). `--sentinel-headless` ja
`--sentinel-headed` ohittavat jokaisen kortin yhden istunnon ajan. Koneella,
jossa ei ole näyttöä, kuten CI:ssä, kortit ajetaan aina headless-tilassa.

**Istunto.** Kortti ajetaan oletuksena **puhtaassa istunnossa**:
kertakäyttöisessä profiilissa ilman evästeitä. Testataksesi kirjautumisen
takana luo **tallennettu profiili** Profiilit-sivulla (tai
`uv run sentinel profile open work --url https://example.com/login`), kirjaudu
sisään käsin, sulje ikkuna ja valitse profiili kortin asetuksissa. Profiilin
**aloitussivu** tallennetaan sen mukana ja avautuu aina, kun avaat profiilin
selaimen. Nimen ja aloitussivun voi vaihtaa myöhemmin Profiilit-sivulla:
jokainen profiili tallennetaan kiinteällä tunnisteella, joten nimen vaihto
säilyttää sen kirjautumiset ja sitä käyttävät kortit. Kirjautumiset
säilytetään erikseen kullekin selaimelle. Sentinel säilyttää myös profiilin
istuntoevästeet, jotka selain tavallisesti unohtaa sulkeutuessaan, joten
kirjautumiset, jotka elävät vain niissä, kestävät, kunnes sivusto itse päättää
istunnon.
