# Registrare un flusso

Parte della [documentazione di Sentinel in italiano](README.md).

Invece di scrivere i passi puoi fare il flusso tu stesso e lasciare che
Sentinel li scriva. Nella pagina Schede premi **Registra un flusso**, o dalla
riga di comando:

```bash
uv run sentinel record "Order a record" --url http://127.0.0.1:8765
uv run sentinel record "Check an order" --url example.com --profile work
```

Si apre una finestra del browser con il registratore di Playwright attivo. Ogni
clic, testo digitato, opzione scelta e casella spuntata diventa un passo. La
piccola barra degli strumenti in cima alla pagina aggiunge controlli: che un
elemento sia visibile, quale testo mostra o quale valore ha. Chiudi la finestra
del browser e si apre la nuova scheda.

- **Non si usa l'IA.** Ogni passo porta il localizzatore che il registratore ha
  trovato, come opzioni scritte a mano, quindi la scheda si riproduce subito con
  **Esegui**.
- Il browser è quello in cui girerebbe una scheda: il browser e il dispositivo
  delle impostazioni, e il profilo salvato che hai scelto, già con l'accesso
  fatto.
- Invio premuto in un campo appena compilato diventa parte di quel passo
  (`submit: true`), e il clic che ha solo messo il cursore in un campo viene
  scartato.
- Una password digitata in un campo chiamato "password" non viene salvata. Il
  passo riceve `{{password}}`, e la scheda un segreto con quel nome, letto da
  una variabile chiamata come la scheda: vedi
  [Segreti e variabili](../secrets-and-variables.md#secrets-and-variables). Gli
  altri testi digitati vengono salvati come li hai scritti.
- Viene registrata solo la prima scheda del browser. Le azioni in un'altra
  scheda o finestra, i caricamenti di file e i controlli di snapshot vengono
  tralasciati, e la descrizione della scheda lo dice.
- Un elemento trovato dentro un altro, come "il pulsante nella riga Beta",
  mantiene il selettore usato dal registratore, scritto come localizzatore
  `css` con `>>` tra le sue parti.

La registrazione usa il registratore di Playwright, avviato con una chiamata
interna che il pacchetto Python di Playwright non documenta. Se un
aggiornamento di Playwright la cambia, `sentinel record` lo dice e
`tests/test_record_browser.py` fallisce.

## Registrare un flusso in un'app

Un flusso in un'app Android o iOS si registra nell'[Inspector](../inspector.md).
Apri l'app sul dispositivo, apri l'Inspector per quel dispositivo (**Registra
un flusso** nella pagina Schede ti porta lì da una sezione Android o iOS), e
premi **Registra un flusso**. L'app viene riaperta da capo, come la apre
un'esecuzione. Da lì in poi quello che fai al dispositivo dalla pagina viene
annotato:

| Fai | Il passo |
|---|---|
| Tocchi un elemento sull'immagine | `tap the button Search`, con i localizzatori dell'elemento |
| Digiti un testo | `type "blue" into the textbox Search records`; il tocco che ha messo il cursore nel campo viene scartato |
| Premi Invio dopo aver digitato | Il passo di digitazione riceve `submit: true` |
| Scorri col dito, o premi Indietro o Home | `swipe up`, `press back` |
| Scegli un elemento e premi **Aggiungi alla registrazione** | Un controllo: che sia visibile, o cosa riporta |

I passi compaiono accanto all'immagine man mano che arrivano, ognuno con un
pulsante che lo toglie di nuovo. **Ferma e salva** chiede un nome e li salva
come una nuova scheda di quella piattaforma, per l'app che era sullo schermo.
**Scarta** termina la registrazione e non tiene nulla.

- **Non si usa l'IA.** Ogni passo porta i suoi localizzatori, il primo e le sue
  alternative, quindi la scheda si riproduce subito con **Esegui**.
- Un testo digitato in un campo password non viene salvato. Il passo riceve
  `{{password}}` e la scheda un segreto con quel nome, come in un browser.
- Viene annotato solo ciò che si fa dalla pagina. Quello che fai nella finestra
  dell'emulatore stesso, o sul telefono stesso, non si vede: premi **Guarda di
  nuovo** dopo, e la registrazione continua da lì.
- Un tocco dove il dispositivo non descrive alcun elemento non viene tenuto, e
  la descrizione della scheda lo dice. Una pressione lunga e un doppio tocco non
  vengono registrati: aggiungi a mano un passo del genere.

- Un iPhone non dice quale campo ha il cursore: su iOS un testo digitato viene
  annotato quando il suo campo è stato toccato prima.

Provato qui con l'app demo Record Shop: su un emulatore Android 16 un flusso di
cinque passi registrato dalla pagina, e su un simulatore iOS 26.5 lo stesso
flusso fatto tramite l'Inspector da uno script. Entrambi sono stati salvati ed
eseguiti senza IA.
