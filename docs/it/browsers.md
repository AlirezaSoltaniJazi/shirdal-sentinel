# Browser, finestra e sessioni

Parte della [documentazione di Sentinel in italiano](README.md).

**Browser.** Si sceglie nella pagina Impostazioni (o con
`[tool.sentinel.browser] name`), e una scheda può fare la scelta per sé
(`session: {browser: edge}`):

| Nome | Browser | Viene da |
|---|---|---|
| `chrome` (predefinito) | Google Chrome | Installato sul tuo computer |
| `edge` | Microsoft Edge | Installato sul tuo computer |
| `firefox` | Firefox | La build di Playwright |
| `webkit` | Il motore di Safari, WebKit | La build di Playwright; non l'app Safari stessa |
| `chromium` | Chromium | La build di Playwright |
| `chrome-beta`, `chrome-canary`, `edge-beta`, `edge-dev` | Le versioni che vengono dopo quella stabile | Installato sul tuo computer |

I passi compilati non sono legati a un browser, quindi la stessa scheda gira in
tutti. `uv run playwright install webkit firefox chromium` scarica le build di
Playwright.

**Versione del browser.** La versione di un browser è quella installata. Chrome
ed Edge girano come sono sul computer, e i loro canali Beta, Dev e Canary sono
browser a sé nella lista qui sopra. Chromium, Firefox e WebKit arrivano con
Playwright, una versione fissa per ogni release di Playwright (la pagina
Sistema mostra quale). Per usare un'altra versione, punta
`[tool.sentinel.browser] executable_path` al programma di quel browser; deve
essere della stessa famiglia di `name`.

**Dispositivo (modalità responsive).** `device` e `landscape`: tre dimensioni
desktop e una personalizzata, 41 telefoni e 6 tablet, dall'iPhone SE
all'iPhone 17 Pro Max e dal Pixel 5 al Pixel 10 Pro XL e le serie Galaxy S, A,
Z e Tab. Telefoni e tablet prendono dimensione dello schermo, user agent,
densità di pixel e input touch dalla lista di dispositivi di Playwright, come
la modalità responsive di Chrome. Firefox applica dimensione, user agent e
touch ma non può far passare una pagina al suo layout mobile. Una pagina ha
bisogno di un tag `<meta name="viewport">` per impaginarsi alla larghezza di un
telefono, come su un telefono vero. Una scheda può avere un dispositivo suo
(`session: {device: iphone-16}`).

**User agent.** `user_agent` sostituisce quello che il browser dice di sé a un
sito, per il progetto o per una scheda (`session: {user_agent: "MyBot/1.0"}`).

**Connessione a internet.** `network`: `strong` (non rallentata, il
predefinito), `medium` (1,6 Mbit/s, 150 ms di ritardo), `weak` (500 kbit/s, 400
ms di ritardo) o `offline`. Offline funziona in ogni browser; rallentare la
connessione si può chiedere solo a Chrome, Edge e Chromium, e un'esecuzione in
un altro browser lo dice e non parte. Un passo può cambiare la connessione a
metà di una scheda (vedi
[Azioni sul browser stesso](../steps.md#actions-on-the-browser-itself)).

**Finestra.** Ogni scheda sceglie **Finestra visibile (headed)**, il
predefinito, o **Nascosto (headless)** nelle sue impostazioni
(`session: {headless: true}` nel file). `--sentinel-headless` e
`--sentinel-headed` prevalgono su ogni scheda per una sessione. Su una macchina
senza schermo, come la CI, le schede girano sempre headless.

**Sessione.** Una scheda gira per impostazione predefinita in una **sessione
pulita**: un profilo usa e getta senza cookie. Per testare dietro un accesso,
crea un **profilo salvato** nella pagina Profili (o
`uv run sentinel profile open work --url https://example.com/login`), accedi a
mano, chiudi la finestra e scegli il profilo nelle impostazioni della scheda.
La **pagina iniziale** di un profilo viene salvata con lui e si apre ogni volta
che apri il browser del profilo. Nome e pagina iniziale si possono cambiare in
seguito nella pagina Profili: ogni profilo è conservato sotto un id fisso,
quindi rinominarlo mantiene i suoi accessi e le schede che lo usano. Gli
accessi sono tenuti separati per ogni browser. Sentinel conserva anche i cookie
di sessione del profilo, che un browser normalmente dimentica quando si chiude,
così gli accessi che vivono solo in quelli durano finché il sito stesso non
chiude la sessione.
