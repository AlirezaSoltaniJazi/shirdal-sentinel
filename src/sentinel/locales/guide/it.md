## Inizia qui {#start-here}

Una **scheda** è un caso di test: un elenco di passi che un browser esegue in
ordine. Una scheda supera quando ogni passo ha fatto ciò che doveva.

Ci sono tre modi per creare una scheda. Tutti e tre portano alla stessa cosa, un
elenco di passi che puoi leggere, modificare ed eseguire.

| Modo | Cosa fai | Adatto a |
|---|---|---|
| Scrivere i passi | Aggiungi i passi uno a uno e dici a parole semplici cosa fa ciascuno | Pieno controllo |
| Descriverla | Scrivi l'intero test come un breve testo; Claude ricava i passi | Una prima versione veloce |
| Registrarla | Esegui tu il flusso in un browser o su un dispositivo; ogni clic o tocco diventa un passo | Flussi lunghi, senza IA |

Crea una scheda con **Nuova scheda** o **Registra un flusso** nella pagina Schede.

Claude viene usato solo quando un passo è nuovo o è stato modificato. Guarda la
pagina una volta, trova l'elemento a cui il passo si riferisce e lo salva nella
scheda. Dopo di che la scheda si riproduce senza Claude, quindi le esecuzioni
sono veloci e non costano nulla.

### Piattaforme

La pagina Schede ha una sezione per piattaforma: **Web**, **API**, **Android** e
**iOS**. Le schede Web testano pagine in un browser. Le schede API chiamano il
server dietro l'app: vedi **Schede API** più sotto. Le schede Android testano
un'app su un telefono o un emulatore, e le schede iOS su un simulatore di
iPhone: vedi **Schede Android** e **Schede iOS** più sotto. **Nuova scheda**
chiede di quale piattaforma è la nuova scheda.

## Passi {#steps}

Ogni passo ha un tipo. Il tipo decide cosa può fare il passo e se ha bisogno di
Claude.

| Tipo | Cosa fa | Esempio | Usa Claude |
|---|---|---|---|
| Naviga | Apre un indirizzo | `open example.com/login` | Mai |
| Azione | Clicca, scrive, sceglie, spunta, preme un tasto, attende | `click Sign in` | Una volta |
| Verifica | Controlla qualcosa sulla pagina | `the title contains Welcome` | Una volta |
| Accessibilità | Analizza la pagina in cerca di problemi di accessibilità | `page meets WCAG 2.2 AA` | Mai |
| Estrai | Salva una tabella, un elenco o un modulo in un file | `save every order to orders.csv` | Una volta |
| Richiesta | Chiama l'API di un server | `GET /api/orders` | Mai |

Un passo è un'istruzione. "Accedi come admin" sono tre passi: scrivi il nome,
scrivi la password, clicca il pulsante.

Un passo che dice **Da compilare** è nuovo o è stato modificato: premi
**Compile & run** e Claude lo compila. Un passo che dice **Compilato** si
riproduce così com'è.

In **Dettagli** puoi dare tu stesso a un passo il suo localizzatore, come
opzioni. Un passo così non usa mai Claude. Le schede registrate sono scritte in
questo modo.

### Elementi salvati

Un localizzatore condiviso da molti passi viene conservato una volta sola, con un
nome. **Localizzatori › Elementi salvati** è la libreria: un elemento ha un
localizzatore per **Web**, **Android** e **iOS**, o uno **Comune** per ogni
piattaforma che non ne ha uno proprio. Aggiungine uno lì, o con **Salva come
elemento** su un elemento scelto nell'Inspector. Un passo lo usa nelle sue
opzioni come `element: its_name`, e non usa mai Claude. Gli stessi passi girano
allora su ogni piattaforma, e quando l'elemento cambia nella libreria ogni passo
che lo nomina lo segue.

**Localizzatori › Velocità** mostra quanto tempo ogni passo ha impiegato a
trovare il suo elemento nelle esecuzioni passate: il tempo abituale, il più
lento e il localizzatore che l'ha trovato, il passo più lento per primo. Il
tempo comprende l'attesa di una pagina che si sta ancora caricando.

### Inspector

Per trovare un localizzatore senza scriverlo, premi **Inspector** nella pagina
Schede. Scegli **Un browser**, scrivi un indirizzo e premi **Apri**: la pagina
compare come un'immagine. Premi un elemento per vedere cos'è e i localizzatori
che trovano lui e nient'altro. Premere una parte di un pulsante, di un link o di
un campo sceglie quel controllo, che è quello con il test id. **Aggiungi a una
scheda** ne fa un passo (un clic, un testo scritto o una verifica) in una scheda
a tua scelta o in una nuova che apre prima la pagina.
**Clicca sulla pagina**, le frecce e la digitazione si muovono nel sito
dall'immagine; **Sessione del browser** apre la pagina con un profilo salvato,
con l'accesso già fatto. **Cronometrali** prova ogni localizzatore
dell'elemento scelto e mostra quanto ha richiesto la ricerca.
La stessa pagina guarda lo schermo di un dispositivo Android o di un simulatore
iOS.
**Fai uno screenshot** e **Avvia la registrazione** conservano la pagina o lo
schermo nella libreria Catture; un vero iPhone si cattura solo così.

### Azioni sul browser stesso

Alcune azioni non riguardano un elemento: ricaricare la pagina, un ricaricamento
forzato (senza la cache del browser), cancellare i cookie, cambiare la
connessione a internet, scorrere all'inizio o alla fine della pagina. Aggiungi
un passo Azione, apri i suoi **Dettagli** e scegline una in **Azione pronta**.
Queste non usano mai Claude.

### Schede API

Una scheda API chiama il server dietro l'app e controlla cosa risponde. Non si
apre alcun browser e Claude non viene mai usato. Scegli **API** nella pagina
Schede e premi **Nuova scheda**; dalle l'indirizzo dell'API, così un passo può
indicare un percorso.

- **Un passo Richiesta** invia una richiesta. Scrivi il metodo e l'indirizzo
  come testo del passo, ad esempio `POST /api/login`. In **Dettagli** ci sono
  le intestazioni, il corpo, lo stato che la risposta deve avere (vuoto: passa
  qualsiasi stato sotto 400) e cosa conservare della risposta.
- **I parametri della query** vanno in *Valori della query*, uno per riga, ad
  esempio `genre = Jazz`. Vengono aggiunti all'indirizzo dopo il punto
  interrogativo.
- **Un passo Verifica** controlla la risposta della richiesta che lo precede: il
  suo stato, un'intestazione, il corpo o un suo campo, la sua forma, il tempo
  impiegato o la sua dimensione. Un campo si indica con la sua posizione, come
  `user.name`, `items[0].id`, `items.length` (quanti elementi) o
  `title.length` (quanti caratteri).
- **Lo schema di una risposta.** Scegli *Schema (JSON Schema)* e incolla uno
  JSON Schema: dice quali campi devono esserci e di che tipo. Un'esecuzione
  indica ogni punto in cui la risposta se ne discosta.
- **Un insieme di dati.** Una scheda API ha righe di dati come ogni altra
  scheda. Usa `{{column}}` in un indirizzo, un valore della query, un corpo o
  un valore atteso, e la scheda gira una volta per riga.
- **Conservare un valore.** In *Conserva dalla risposta* scrivi un nome e la
  posizione del suo valore, come `token = body.token`. Ogni passo successivo lo
  usa come `{{token}}`. Una posizione è `status`, `time`, `url`,
  `header.<name>`, `cookie.<name>`, `body` o `body.<field>`.

La pagina dell'esecuzione mostra ogni richiesta con la sua risposta. I segreti
della scheda, un valore conservato con un nome da segreto (come `token`) e
intestazioni come `Authorization` sono mostrati come puntini.

**L'API e il browser in una sola scheda.** Aggiungi un passo Richiesta a una
scheda web: gira sull'API. Per usare nelle pagine ciò che ha conservato,
aggiungi un passo Azione e scegline una di queste in **Azione pronta**, poi
metti il tuo nome e valore nelle sue opzioni:

| Azione | Opzioni |
|---|---|
| Dai al sito un cookie | `verb: set_cookie`, `value: session={{token}}` |
| Metti una voce nello storage del sito | `verb: set_storage` (o `set_session_storage`), `value: token={{token}}` |
| Invia un'intestazione con ogni richiesta del browser | `verb: set_header`, `value: Authorization=Bearer {{token}}` |

Un passo Verifica in una scheda web ha un interruttore, **Verifica la risposta
della richiesta precedente, non la pagina**. In una scheda API, un passo nel
browser lo indica in **Gira su**. Le impostazioni di una scheda API non hanno
nulla sul browser, finché uno dei suoi passi non gira in uno.

Sei schede di esempio mostrano tutto questo. I loro nomi iniziano con
**Example: Record shop API**: l'accesso e un ordine, lo schema della risposta,
il tempo e la dimensione della risposta, i parametri della query, un insieme di
dati, e l'API insieme al web.

### Test di carico

Una scheda API può essere eseguita da molti utenti virtuali insieme, per vedere
quanto velocemente risponde il suo server sotto carico e dove cede. Premi
**Configura** sotto **Test di carico**, in fondo alla pagina della scheda, poi
**Esegui carico**.

- **La forma** dice come arrivano e se ne vanno gli utenti: mantenuti al livello
  che ti aspetti (*Carico*), un solo utente per vedere che funzioni (*Smoke*),
  oltre il solito (*Stress*), un'ondata improvvisa (*Spike*), per ore (*Soak*),
  sempre di più finché qualcosa cede (*Punto di rottura*), o fasi tue
  (*Personalizzato*). Il grafico mostra l'esecuzione prima che inizi.
- **Le soglie** decidono se l'esecuzione è superata: il tempo sotto il quale
  deve restare il 95% delle richieste, la quota che può fallire o le richieste
  al secondo da raggiungere. Scegli una richiesta in **Soglie di** per darle le
  sue.
- **Durante l'esecuzione**, la pagina mostra gli utenti, la frequenza, i tempi e
  gli errori. **Ferma** termina l'esecuzione e ne conserva il rapporto. Si fa
  una sola esecuzione di carico alla volta.
- **Il rapporto** contiene i tempi nel corso dell'esecuzione, ogni richiesta per
  conto suo e che cosa è andato storto. Gli ultimi sono elencati sotto le
  impostazioni.
- **Prestazioni**, nel menu, elenca tutte le esecuzioni di carico. Scegli lì una
  scheda per vedere come sono cambiati i suoi tempi, gli errori e la frequenza da
  un'esecuzione all'altra. Su un rapporto, **Usa come riferimento** segna
  l'esecuzione con cui si misurano le successive, e **Confronta con** le mette
  accanto un'altra esecuzione.

Un'esecuzione di carico legge le variabili dell'ambiente scelto nella barra in
alto. Chiede prima conferma quando questo si chiama `Production`, `prod` o
`live`: un test di carico rallenta un servizio per chi lo sta usando. La stessa
esecuzione da un terminale o in CI è `uv run sentinel load my-card`.

### Schede Android

Una scheda Android testa un'app su un telefono, un tablet o un emulatore. La
scrivi come una scheda web: passi Azione e Verifica a parole semplici, che
Claude compila una volta dallo schermo, o con un tuo localizzatore in
**Dettagli**.

**Prima della prima esecuzione** (ogni passo dell'installazione è in
**Configurare un Mac per Android e iOS**):

1. Installa Appium e il suo driver Android: `npm install -g appium`, poi
   `appium driver install uiautomator2`.
2. Avvia un emulatore (Android Studio › Device Manager), o collega un telefono
   con il debug USB attivo. `adb devices` deve elencarlo.

Un'esecuzione avvia Appium da sola quando non è in funzione. **Impostazioni ›
Telefoni, tablet ed emulatori** contiene il suo indirizzo e il dispositivo da
usare.

**L'app della scheda.** Scegli **Android** nella pagina Schede, premi **Nuova
scheda** e indica il nome del pacchetto dell'app, ad esempio
`com.example.shop`. In **Impostazioni della scheda** puoi anche indicare un file
`.apk` da installare prima, e far cancellare i dati dell'app prima di ogni
esecuzione. L'esecuzione apre l'app prima del primo passo.

**Cosa resta uguale.** Clic (un tocco), scrivere, svuotare, spuntare, scegliere,
attendere, e le verifiche: visibile, abilitato, spuntato, testo, conteggio,
valore. Le verifiche morbide, le righe di dati, i segreti e i passi che possono
non avere nulla da fare funzionano come su una pagina.

**Cosa aggiunge un'app.** In **Azione pronta**: premere il tasto Indietro,
scorrere in alto o in basso. Un passo Naviga che dice `open the app` riavvia
l'app da zero. Un elemento più in basso in un lungo elenco viene raggiunto
scorrendo da solo.

**Come si trova un elemento.** Dal suo id (`test_id`), dalla sua descrizione per
i lettori di schermo (`label`), da cosa è e cosa dice (`role`), dal suo testo,
dal suggerimento di un campo vuoto (`placeholder`) o da un XPath. In un'app il
CSS non trova nulla.

**Con l'API.** Aggiungi un passo Richiesta a una scheda Android: gira sull'API,
e ciò che conserva si può usare nei passi dell'app come `{{name}}`.

Le analisi di accessibilità, le verifiche di localizzazione, i passi Estrai e le
schede libere sono solo per le schede web. **Example: Record shop app
(Android)** installa l'app demo fornita con Sentinel e la esegue.

### Schede iOS

Una scheda iOS testa un'app su un simulatore di iPhone. Si scrive e si esegue
come una scheda Android.

**Prima della prima esecuzione:** un Mac con Xcode; Appium con il suo driver iOS
(`appium driver install xcuitest`); e un simulatore in esecuzione (Xcode ›
Open Developer Tool › Simulator). La prima esecuzione su un simulatore richiede
qualche minuto, mentre Appium costruisce l'aiutante che lo pilota.

**L'app della scheda** si indica con il suo bundle id. In **Impostazioni della
scheda** puoi indicare una cartella `.app` (o un suo `.zip`) da installare
prima.

**Cosa cambia.** Un iPhone non ha il tasto Indietro: *Premi il tasto Indietro*
tocca il pulsante indietro dello schermo. Un elemento si trova dal suo
identificatore di accessibilità (`test_id`), dalla sua etichetta di
accessibilità (`label`), da cosa è e cosa dice (`role`), dal suo testo, dal
segnaposto di un campo o da un XPath.

**Example: Record shop app (iOS)** installa l'app demo sul simulatore in
esecuzione ed esegue gli stessi passi dell'esempio Android.

### Dispositivi

La pagina **Dispositivi** elenca ogni emulatore Android e simulatore iOS di
questo computer, e i telefoni Android collegati, prima quelli in esecuzione.

Android e iOS hanno ciascuno il proprio tab, e la pagina apre quello aperto
per ultimo.

- **Avvia** accende un dispositivo. La freccia accanto lo avvia senza la sua
  finestra. **Ferma** lo spegne.
  Finché non è spento, appare come **Arresto in corso**.
- **Usa per le esecuzioni** fa usare il dispositivo alle esecuzioni di quella
  piattaforma. Un'esecuzione avvia il dispositivo che indica quando è spento, e
  lo lascia acceso.
- Se non è scelto alcun dispositivo, un'esecuzione usa quello in esecuzione.

**Distribuzione dei test**, nel menu, esegue le schede sui dispositivi e i
browser che scegli, nello stesso momento. **Sequenziale** esegue ogni scheda
su ciascuno, uno dopo l'altro; **Parallelo** esegue ogni scheda su ciascuno,
tutti insieme; **Distribuito** divide le schede tra loro, così ogni scheda
gira una volta e l'esecuzione finisce prima. **Mostra il piano** dice quale
dispositivo eseguirebbe quale scheda. Girano solo le schede delle piattaforme
scelte; scegli **API** per le schede API. La pagina di una scheda fa lo stesso
per quella scheda: la freccia accanto a **Esegui** offre
**Su più dispositivi o browser…**.

Dalla riga di comando: `sentinel devices`, `sentinel devices start <name>` e
`sentinel devices stop <name>`.

**Il log di un dispositivo.** Il pulsante del log nella riga di un dispositivo
in esecuzione mostra cosa scrivono il dispositivo e le sue app, in diretta:
filtralo per app, per gravità della riga e per parole, mettilo in pausa e salva
in un file ciò che è mostrato. Un'esecuzione su un dispositivo conserva il log
della sua app, e la pagina dell'esecuzione rimanda a esso.

**Il log di rete.** **Log di rete** nella pagina Dispositivi mostra cosa un
dispositivo chiede a internet e cosa torna indietro, letto da un proxy su questo
computer. Serve mitmproxy: `uv add "shirdal-sentinel[network]"` o
`brew install mitmproxy`. **Leggi la sua rete** fa puntare un dispositivo
Android al proxy, e **Fidati del certificato** permette di leggere le richieste
sicure: subito su un simulatore iOS e su un emulatore senza Play Store, a mano
su ogni altro dispositivo Android, dove la pagina elenca cosa toccare. Chrome
legge solo un certificato installato a mano: il menu accanto al pulsante lo
installa in quel modo su qualsiasi dispositivo Android. Le richieste di un'app
che non si fida del certificato compaiono come "non lette". Filtra per server,
metodo, risposta e parole; premi una riga per l'intero scambio; **Salva** ti
dà un file HAR. Fermare il proxy libera ogni dispositivo. Un simulatore iOS
usa l'impostazione proxy del Mac, che Sentinel non cambia, e un iPhone si
configura a mano: **Come leggerlo** elenca i passaggi. In un terminale:
`sentinel network <device>`. Un'esecuzione su un dispositivo Android conserva il
suo log di rete quando **Impostazioni › Evidenze** lo prevede.

**Dati dell'app.** Il pulsante dei dati nella riga di un dispositivo in
esecuzione mostra cosa un'app conserva su di esso. Scegli l'app: prima vengono
i suoi database, poi le sue preferenze, poi gli altri file. Un database mostra
le sue tabelle; premine una, o scrivi una query in SQL e premi **Esegui**
(Ctrl+Invio). **Continua a guardare** copia di nuovo il file ogni cinque secondi
ed esegue la stessa query, così vedi cosa scrive l'app mentre la usi. Viene
letta solo una copia, e una query che cambierebbe il database viene rifiutata.
Ogni app si può leggere su un emulatore Android senza Play Store e su un
simulatore iOS; su qualsiasi altro dispositivo Android, le app compilate per il
debug. In un terminale: `sentinel appdata --app <id>`.

**Inspector.** Il pulsante Inspector nella riga di un dispositivo in esecuzione
mostra il suo schermo come un'immagine. Premi un elemento: la pagina mostra cosa
ne dice il dispositivo, e i localizzatori che trovano lui e nient'altro,
nell'ordine in cui una scheda li prova. **Aggiungi a una scheda** ne fa un passo
(un tocco, un testo scritto o una verifica) che non usa mai Claude; il pulsante
di copia copia un localizzatore per le opzioni di un passo. **Tocca lo
schermo**, le frecce, e Indietro, Home e Invio si muovono nell'app dalla pagina.
Una scheda che gira sul dispositivo ne prende il controllo: premi **Guarda di
nuovo** dopo. La stessa pagina guarda una pagina in un browser: vedi
**Inspector** in **Passi**.

**I dispositivi reali** sono elencati per primi, con il modo in cui ciascuno è
raggiunto e cosa gli manca ancora.

- **Un telefono Android via cavo:** attiva il debug USB, collegalo e rispondi
  sì sul telefono quando chiede di questo computer.
- **Un telefono Android tramite la rete:** apri **Collega un telefono Android
  tramite la rete**. Attiva il debug wireless sul telefono, abbinalo con
  l'indirizzo e le sei cifre che il telefono mostra, poi collegati all'indirizzo
  in cima a quella schermata. Un telefono via cavo può passare anche al Wi-Fi
  con **Usa tramite Wi-Fi**.
- **Un iPhone reale** compare appena è collegato e si fida di questo computer.
  Per eseguirvi una scheda, attiva la modalità sviluppatore sul telefono, e
  indica il tuo team sviluppatori Apple in **Impostazioni › Telefoni, tablet ed
  emulatori**.

### Attese

| Tipo | Cos'è | Dove |
|---|---|---|
| Attesa implicita | Quanto ogni passo attende il suo elemento, e ogni verifica attende di essere vera | Impostazioni, o un tempo proprio della scheda in Impostazioni della scheda |
| Attesa esplicita | Un tempo per un solo passo, più lungo o più breve | I Dettagli del passo |
| Attendi finché | Un'azione che attende che un elemento sia visibile, nascosto, abilitato o disabilitato | Scrivila come passo: `wait until the spinner is gone` |
| Attesa fissa | Una pausa di tot secondi | Un'azione pronta. Usala per ultima: o è troppo breve o fa perdere tempo |

Una verifica attende già di essere vera, quindi "attendi finché la pagina dice
Salvato" è semplicemente un passo Verifica.

### Verifiche rigide e morbide

Un passo Verifica o Accessibilità è una verifica. Quando una verifica fallisce,
l'esecuzione può fare due cose:

| Tipo | Quando fallisce | Usala per |
|---|---|---|
| Verifica rigida (predefinita) | I passi successivi vengono saltati | Qualcosa da cui dipende il resto: si è aperta la pagina giusta, l'accesso è riuscito |
| Verifica morbida | Il fallimento viene registrato e l'esecuzione prosegue | Cose che possono essere sbagliate per conto loro: un'etichetta, un titolo, un prezzo |

La scheda fallisce in ogni caso. La differenza è quanto ti dice un'esecuzione:
con le verifiche morbide vedi ogni testo sbagliato in una volta, non solo il
primo.

Rendi morbida una verifica nei suoi **Dettagli**. Solo una verifica può essere
morbida: quando un'Azione fallisce, la pagina non è dove il passo successivo se
l'aspetta. Una verifica che non ha potuto girare affatto, ad esempio perché non
è mai stata compilata, ferma l'esecuzione anche quando è morbida.

## Registra un flusso {#record-a-flow}

La registrazione trasforma ciò che fai in un browser in una scheda.

1. Nella pagina Schede premi **Registra un flusso**.
2. Dai alla scheda un nome e l'indirizzo da cui partire. Scegli un profilo
   salvato se il sito richiede di aver fatto l'accesso.
3. Si apre una finestra del browser, con accanto la finestra del registratore.
   Esegui il flusso.
4. Per verificare qualcosa, usa la piccola barra degli strumenti in cima alla
   pagina: può verificare che un elemento sia visibile, quale testo mostra o
   quale valore ha. Scegli lo strumento, poi clicca l'elemento.
5. Chiudi la finestra del browser. La nuova scheda si apre qui con un passo per
   azione.

Cosa devi sapere:

- **Non si usa alcuna IA.** Ogni passo registrato porta con sé il proprio
  localizzatore, quindi la scheda gira subito con **Esegui**.
- **Il testo scritto viene salvato come l'hai scritto.** Una password scritta in
  un campo chiamato "password" non viene salvata: il passo riceve
  `{{password}}`, e la scheda un segreto con quel nome. Imposta la sua variabile
  prima di eseguire la scheda: vedi **Segreti** più sotto.
- **Una sola scheda del browser.** Ciò che fai in una seconda scheda o finestra
  viene escluso, e la descrizione della scheda lo dice.
- **Rileggi i passi una volta.** Un localizzatore registrato è ciò che il
  registratore ha visto. Se un passo indica qualcosa che cambia, come una riga
  con la data di oggi, modifica quel passo o lascia che Claude lo compili.

Dalla riga di comando: `uv run sentinel record "My flow" --url example.com`.

**In un'app.** Un flusso in un'app Android o iOS si registra nell'Inspector.
Apri l'app sul dispositivo, apri il suo Inspector e premi **Registra un
flusso**: l'app viene riaperta da zero, e ogni tocco sull'immagine, testo
scritto, scorrimento e tasto diventa un passo, mostrato accanto all'immagine.
Scegli un elemento e premi **Aggiungi alla registrazione** per una verifica.
**Ferma e salva** ne fa una nuova scheda. Viene annotato solo ciò che fai dalla
pagina, non ciò che fai sul dispositivo stesso.

## Righe di dati {#data-rows}

Scrivi un nome tra doppie parentesi graffe in un passo, come
`search for {{product}}`, e sulla scheda compare una tabella. La scheda gira
allora una volta per riga, con il valore di quella riga al posto del nome.

- Una riga che fallisce non ferma le righe successive.
- **Esegui le righe fallite l'ultima volta** ripete solo quelle righe.
- Un passo il cui valore è vuoto in una riga viene escluso per quella riga.
- Una verifica marcata `skip_rest: true` salta il resto di una riga quando è
  vera. Usala per "questo è già fatto", così una riga viene saltata e non fallita.

## Segreti {#secrets}

Ciò che cambia da un ambiente all'altro non si scrive in una scheda: l'indirizzo
dell'app, un account, una password. La scheda lo nomina soltanto, e il valore
viene letto quando la scheda gira.

1. Apri **Impostazioni della scheda** e trova **Segreti e variabili**.
2. Dagli un nome, come `password`, e indica quale variabile lo contiene, come
   `SHOP_PASSWORD`. Lascia vuota la variabile e prende il nome dalla scheda.
3. Attiva **Segreto** per una password o una chiave: le esecuzioni mostrano
   allora dei puntini al suo posto. All'inizio è disattivato, e si attiva da
   solo per un nome come `password`.
4. Usa il nome in un passo: `type {{password}} into Password`.

### Una scheda, più ambienti

La stessa scheda gira su qualsiasi ambiente. La barra in alto mostra l'ambiente
in uso; scegline un altro lì e l'esecuzione successiva legge i suoi valori.
Dalla riga di comando è `uv run sentinel run --env UAT`.

Un valore viene cercato in questi posti, e vince il primo che lo ha:

| Ordine | Dove | Adatto a |
|---|---|---|
| 1 | La shell: `UAT__SHOP_URL`, poi `SHOP_URL` | La CI, e un'esecuzione con un altro valore |
| 2 | Il file `.env` con il prefisso dell'ambiente: `UAT__SHOP_URL=...` | Valori per ambiente, conservati in un file |
| 3 | **Dati di test**, scheda **Variabili**, l'ambiente in uso: il tuo valore, poi quello permanente | Valori conservati in questa web app |
| 4 | Il file `.env` senza prefisso: `SHOP_URL=...` | Ciò che è uguale in ogni ambiente |

Il prefisso è il nome dell'ambiente in maiuscolo, con `_` per tutto ciò che non
è una lettera o una cifra, e due `_` dopo: `UAT__`, `PRE_PROD__`. L'elenco in
**Segreti e variabili** dice per ogni nome dove è stato trovato il suo valore.
Ogni esecuzione registra il suo ambiente, e la pagina dell'esecuzione lo mostra.

Cosa succede al valore:

- Viene inserito nel passo solo nel momento in cui il passo viene eseguito. Non
  viene salvato nella scheda né inviato a Claude.
- I risultati, il terminale e la cronologia delle esecuzioni mostrano `••••••`
  al suo posto.
- Una scheda il cui segreto non ha valore non parte. L'esecuzione dice quale
  variabile manca. L'elenco **Segreti** mostra **Impostata** o **Non
  impostata** per ciascuno, e dove è stato trovato il valore.
- Screenshot e video mostrano ciò che mostra la pagina. Un campo password
  mostra puntini, ma un segreto scritto in un campo normale vi si può leggere.

Se una scheda conservava prima una password nelle sue righe di dati, aggiungi il
segreto e premi **Rimuovi la colonna di dati**. `sentinel check` segnala una
scheda che li ha ancora entrambi.

### Variabili per ambiente

**Dati di test › Variabili** conserva i valori di cui le tue schede hanno
bisogno, un insieme per ambiente.

- **Ambienti.** Scegline uno dall'elenco o scrivi un nome tuo. Ogni nome
  dell'elenco è un ambiente a sé: Staging non è Pre-prod, e UAT non è
  Validation. L'elenco è un'impostazione: **Impostazioni › Ambienti** lo
  contiene, un nome per riga, e parte da un elenco predefinito di 21. Cambialo
  con gli ambienti del tuo progetto.
- **L'ambiente predefinito** è quello che le esecuzioni leggono. **Usa come
  predefinito** lo cambia. Un'esecuzione può leggerne un altro:
  `uv run sentinel run --env UAT`, o imposta `SENTINEL_ENV=UAT`.
- **Variabili.** Ognuna ha un nome, un valore e un interruttore **Segreto**. Un
  segreto viene salvato cifrato, non viene mai più mostrato ed è nascosto nelle
  esecuzioni. Disattivalo per un valore che si può vedere, come un indirizzo:
  le esecuzioni allora lo mostrano.
- **Personale o permanente.** Una variabile è salvata solo su questo computer,
  finché non attivi **Permanente**. Una variabile permanente è salvata in
  `cards/variables.yaml`, che fai entrare nel commit, così chiunque abbia il
  progetto ce l'ha. Usala per ciò di cui tutto il team ha bisogno e che può
  vedere, come l'indirizzo di ogni ambiente. Un segreto non può mai essere
  permanente. Sul tuo computer il tuo valore con lo stesso nome viene usato al
  posto di quello permanente.
- **Importazione ed esportazione.** **Importa CSV** prende un file con le
  colonne `environment`, `name`, `value`, `secret` e `permanent`; **File di
  esempio** ne scarica uno da cui partire. **Esporta CSV** scrive ogni ambiente
  in un file così. I valori dei segreti sono esclusi a meno che tu non scelga
  **Con i valori segreti**; quel file li contiene in chiaro, quindi consegnalo
  in modo sicuro ed eliminalo.
- **Dove sono salvate le variabili personali.** In `.sentinel/variables.json`,
  solo su questo computer.
  La chiave che apre i segreti è in `~/.sentinel/keys/`, fuori dal progetto,
  così una copia della cartella del progetto non la porta con sé. Senza la
  chiave un segreto non si può leggere e va salvato di nuovo. `SENTINEL_KEY` può
  contenere la chiave al posto del file.

## Accessibilità {#accessibility}

Sentinel verifica l'accessibilità con axe-core, un motore di regole che gira
dentro la pagina. Non serve alcuna IA.

### I tre livelli

Le regole vengono da WCAG, lo standard per le pagine web accessibili. WCAG ha
tre livelli. Ogni livello include quelli sotto di esso.

| Livello | Cosa significa | Esempi di ciò che chiede |
|---|---|---|
| A | Il minimo. Senza di esso alcune persone non possono usare affatto la pagina | Le immagini hanno un'alternativa testuale; tutto funziona con la tastiera; i campi dei moduli hanno un'etichetta |
| AA | Ciò che chiede la maggior parte delle leggi e dei contratti. L'obiettivo abituale | Il testo ha abbastanza contrasto (4,5 a 1); il focus è visibile; la pagina funziona con lo zoom al 200% |
| AAA | Il livello più severo. Raramente richiesto per un intero sito | Contrasto più alto (7 a 1); lo scopo di un link è chiaro dal suo stesso testo |

WCAG ha anche delle versioni: 2.0, 2.1 e 2.2. Una versione più recente mantiene
le regole precedenti e ne aggiunge alcune. Quindi "WCAG 2.1 AA" significa ogni
regola A e AA di 2.0 e 2.1.

Se non sai quale scegliere, usa **WCAG 2.1 AA** o **WCAG 2.2 AA**.

### Due modi per verificare

**1. Un passo Accessibilità.** Aggiungilo dove la pagina va analizzata, ad
esempio subito dopo l'apertura del modulo di pagamento. Scegli lo standard e il
livello nei **Dettagli** del passo, o dillo nel testo del passo:
`page meets WCAG 2.2 AAA`. Puoi anche limitare l'analisi a una parte della
pagina con un'opzione `scope`.

**2. Mentre la scheda gira.** Apri **Impostazioni della scheda** e attiva
**Verifica l'accessibilità mentre la scheda gira**. Ogni esecuzione analizza
allora anche le pagine che la scheda visita, senza passi in più. Scegli tu:

- **Standard e livello**: A, AA o AAA di WCAG 2.0, 2.1 o 2.2.
- **La scheda fallisce su**: qualsiasi problema, o solo problemi di una certa
  gravità, o mai (i problemi vengono allora solo segnalati).
- **Analizza**: ogni nuova pagina o schermata, o dopo ogni passo che agisce. Una
  pagina conta come nuova quando cambiano il suo indirizzo, il suo titolo o le
  sue intestazioni, così si trovano anche le schermate di un'app che mantiene
  un solo indirizzo. La seconda scelta trova problemi anche in finestre di
  dialogo e menu, e richiede più tempo.

Un problema trovato così fa fallire la scheda, ma i suoi passi girano comunque
fino alla fine. Ogni problema viene segnalato una volta per esecuzione, anche
quando la pagina viene visitata di nuovo per ogni riga di dati. Nel rapporto
queste analisi sono contrassegnate da un segno più.

Per analizzare con qualsiasi scheda senza modificarla, dalla riga di comando:
`uv run sentinel run my-card --accessibility wcag22aa`.

### Analizzare una pagina

Per controllare una pagina senza scrivere una scheda, apri **Accessibilità**
sotto **Controlli** nel menu. Scrivi l'indirizzo della pagina, scegli una
**Sessione del browser** e uno **Standard e livello** e premi
**Controlla la pagina**. Un profilo salvato raggiunge una pagina dietro un
accesso. I problemi sono elencati come nel report di un'esecuzione, e
**Tieni come scheda** salva il controllo come scheda, per eseguirlo di nuovo o
nella CI.

### Gravità

Ogni problema ha una gravità: minore, moderata, seria o critica. Il livello dice
quali regole vengono verificate; la gravità dice quanto è grave una regola
violata. "Fallisce su: seria o peggio" segnala comunque i problemi minori ma non
fallisce per essi.

### Cosa un'analisi non può dirti

- **Un'analisi superata non è un certificato.** Uno strumento può trovare
  un'etichetta mancante o un contrasto basso. Non può giudicare se il testo di
  un'immagine è una buona descrizione, se l'ordine delle cose ha senso o se un
  video ha i sottotitoli. Per questo serve una persona.
- **La maggior parte delle regole è di livello A.** Lo scanner incluso in
  Sentinel ha circa 60 regole per il livello A, 7 per AA e 3 per AAA. Quindi
  un'analisi AAA verifica solo una piccola parte di ciò che AAA chiede.
- **Viene analizzato solo ciò che è sullo schermo.** Una finestra di dialogo
  chiusa o un menu non aperto non vengono verificati. Aprili prima con un passo.

## Localizzazione {#localization}

Una scheda può girare una volta per lingua, con ogni pagina verificata in
ciascuna. Come le analisi di accessibilità, non servono passi propri né IA.

### Configurazione

Apri **Impostazioni della scheda** e attiva **Verifica la localizzazione**. Poi
indica:

- **Lingue.** Aggiungile una a una dall'elenco. Una lingua ha due parti:

  | Parte | Esempio | A cosa serve |
  |---|---|---|
  | Codice | `de-DE` | Come i browser conoscono la lingua. Diventa la lingua del browser per quell'esecuzione e dice come devono apparire date e numeri |
  | Valore nell'app | `de_DE` | Ciò che l'app sotto test scrive per quella lingua. È ciò che va nell'impostazione della lingua dell'app |

  **Formato del valore** scrive il valore di ogni lingua in un unico modo:
  `de_DE`, `de` o `de-DE`. Un singolo valore diverso, come `no_NO`, si può
  correggere nella sua casella. Una lingua che non è nell'elenco si può
  aggiungere scrivendone il codice.

  **La prima lingua è il riferimento**: le altre vengono confrontate con essa,
  quindi metti per prima la lingua in cui l'app è stata scritta. La freccia
  sposta una lingua in alto.

  Un passo può usare il codice come `{{language}}` e il valore come
  `{{language_key}}`, ad esempio per scegliere la lingua in un menu.

- **Dove l'app tiene la sua lingua**, e con quale nome:

  | Dove | Nome di esempio | Nota |
  |---|---|---|
  | Storage del browser | `i18nextLng` | Spunta "salvato tra virgolette" se il valore compare con le virgolette negli strumenti per sviluppatori del browser |
  | Un cookie | `django_language` | Inviato con la primissima richiesta, così un sito che sceglie la lingua sul server lo vede |
  | Un parametro nell'indirizzo | `lang` | Aggiunto all'indirizzo di ogni passo Naviga |
  | Nient'altro | | L'app segue la lingua del browser |

  Per scoprire quale usa un'app, cambiane la lingua a mano e guarda negli
  strumenti per sviluppatori del browser, in Application: Local storage e
  Cookies.

- **Testi che non hanno bisogno di traduzione**, uno per riga: nomi di marchi e
  di prodotti.

Ogni lingua gira in un browser nuovo, così non resta nulla della lingua
precedente, come un accesso.

### Controllare una pagina

Per controllare una pagina senza scrivere una scheda, apri **Localizzazione**
sotto **Controlli** nel menu. Scrivi l'indirizzo della pagina, scegli la
**Lingua principale**, quella in cui è stata scritta la pagina, e una o più
**Lingue di destinazione**, e indica **Dove l'app tiene la sua lingua** come
sopra. **Controlla la pagina** apre la pagina in ogni lingua, ogni volta in un
browser nuovo, ed elenca i problemi lingua per lingua. **Tieni come scheda**
salva il controllo come scheda.

### I tre livelli

| Livello | Cosa viene segnalato |
|---|---|
| Non tradotto | Un testo che si legge uguale alla prima lingua. Una chiave di traduzione mostrata al posto di un testo, come `order.state.label` |
| Contenuto | Un segnaposto non compilato, come `{{name}}`. Caratteri rotti. HTML mostrato come testo. Un pulsante, un'etichetta o un titolo tagliati. Una pagina che dichiara una lingua diversa da quella in cui è |
| Formato | Una data, un'ora o un numero non scritti alla maniera della lingua: `03/07/2026` o `1,234.50` su una pagina tedesca, `2:05 PM` dove si usa l'orologio a 24 ore |

Scegli tu quali livelli vengono verificati, e se un problema fa fallire la
scheda o viene solo segnalato. Ogni problema viene segnalato una volta per
lingua. Nel rapporto queste verifiche sono contrassegnate da un segno più, sotto
un titolo per ogni lingua.

Come una lingua scrive date e numeri viene dai dati linguistici del browser, non
da un elenco in Sentinel.

### Passi che confrontano il testo

Una verifica come "la pagina dice Sign in to your account" ha il testo atteso
scritto nella prima lingua. Nelle altre lingue fallirebbe, perché la pagina
allora dice altro. Quindi in un'altra lingua:

- **Una verifica del testo chiede solo che ci sia del testo.** Vale per le
  verifiche del testo di un elemento, di ogni testo in un elenco e del titolo
  della pagina. Il passo supera e ti dice cosa ha letto: `In de-DE this reads "Melden Sie
  sich bei Ihrem Konto an"`. Se quel testo sia stato tradotto lo segnala la
  verifica di localizzazione.
- **Tutto il resto viene confrontato come sempre:** valori dei campi,
  conteggi, attributi, indirizzi, se qualcosa è visibile o abilitato, codici e
  numeri, e qualsiasi testo atteso che viene da una riga di dati.
- **Per confrontare anche il testo**, dai al passo il testo per una lingua in
  `expected_in` nelle sue opzioni. `de` vale per ogni tedesco, `de-CH` solo per
  il tedesco svizzero:

  ```yaml
  check: text
  expected: Sign in to your account
  expected_in:
    de: Melden Sie sich bei Ihrem Konto an
    es: Inicia sesión en tu cuenta
  ```

Rendi **morbide** queste verifiche del testo, così un testo sbagliato in una
lingua non salta le verifiche successive.

Un passo che **trova** il suo elemento in base al testo, come "il pulsante
chiamato Login", non può trovarlo in un'altra lingua. Dai a questi passi un
localizzatore che non dipende dalla lingua, come un test id.

### Cosa una verifica non può dirti

- **Se una traduzione è buona.** Trova il testo non tradotto e quello rotto. Non
  sa distinguere una traduzione sbagliata o goffa da una giusta: per questo
  serve una persona che legga la lingua.
- **Parole che è giusto lasciare.** "Email" o "Status" possono essere uguali in
  due lingue e vengono allora segnalate come non tradotte. Aggiungi queste
  parole ai testi che non hanno bisogno di traduzione.
- **Dati.** Il testo nelle celle di una tabella conta come dato, come un nome, e
  non viene segnalato come non tradotto. Date e numeri al suo interno vengono
  comunque verificati.
- **Numeri che si possono leggere in due modi.** `1.234` è mille in tedesco e
  una frazione in inglese, quindi non viene toccato.
- **Solo ciò che è sullo schermo.** Una finestra di dialogo o un menu chiusi non
  vengono verificati.

Provalo sulla scheda **Example: Localization demo**: la sua pagina tedesca ha un
difetto di ogni tipo.

## Eseguire una scheda {#running-a-card}

- **Esegui** riproduce i passi compilati. Non usa mai Claude.
- **Compile & run** lascia che Claude compili i passi nuovi o modificati, poi
  esegue la scheda.
- **Pausa** attende prima del passo successivo e tiene aperto il browser.
  **Ferma** termina l'esecuzione dopo il passo corrente e ne conserva il
  rapporto.
- Il menu accanto ai pulsanti può lasciare che Claude ripari i localizzatori
  rotti, partire da una riga scelta o ripetere le righe fallite.

Quando una pagina è cambiata e l'elemento di un passo viene trovato da un
localizzatore di riserva, l'esecuzione supera comunque e i localizzatori
corretti attendono la tua approvazione nella pagina Localizzatori.

## Risultati {#results}

- **Esecuzioni** elenca ogni esecuzione. Aprine una per vedere ogni passo, il
  suo messaggio, uno screenshot di un fallimento e, se attivato, un video del
  browser o dello schermo del dispositivo.
- **Log.** Un'esecuzione può conservare il log di rete del suo browser (un file
  HAR), ciò che le sue pagine hanno scritto nella console, il log di rete di un
  dispositivo Android e il log dell'app. Attivali in **Impostazioni ›
  Evidenze**, o sceglili per un'esecuzione con **Conserva** accanto ai pulsanti
  di esecuzione di una scheda. Sono collegati dalla pagina dell'esecuzione, con
  i segreti della scheda scritti come puntini.
- **Dashboard** mostra i tassi di successo, le schede lente o instabili, i
  passi che falliscono di più e le regole di accessibilità violate di più.
- I file salvati dai passi Estrai sono collegati dal passo che li ha salvati.

## Catture dello schermo {#screen-captures}

**Catture**, sotto **Risultati** nel menu, fa screenshot e registrazioni dello
schermo e li conserva in una libreria.

- **Schermo** cattura lo schermo intero, una finestra o una scheda: il browser
  chiede quale. Funziona quando Sentinel è aperto su `http://127.0.0.1` o
  `http://localhost`. **Registra anche l'audio** aggiunge l'audio della scheda
  o del computer.
- **Pagina web** apre un indirizzo in una finestra del browser tutta sua, il
  browser in cui gira una scheda. Usa la pagina lì, poi fai uno screenshot o
  registrala.
- **Android** e **Simulatore iOS** catturano un dispositivo acceso: avvialo
  prima nella pagina Dispositivi. Un vero iPhone si cattura dall'Inspector.
- Una cattura si chiama `image` o `video`, l'ora al secondo e poi il
  dispositivo e il suo sistema, il browser e la sua versione, o il sistema del
  computer per lo schermo: `image-2026-12-06_15-30-45-Pixel-9-Android-16.png`.
- **Libreria** mostra ogni cattura, la più recente per prima, da aprire,
  scaricare o eliminare.
- **Modifica**, su un'immagine della libreria, ci disegna sopra frecce,
  riquadri, cerchi, tratti di penna, evidenziatore, note, passi numerati e
  icone, e riquadri neri sui dati privati. **Salva** conserva una nuova
  immagine con `-edited` nel nome; l'originale resta com'era, e le forme si
  possono spostare di nuovo più tardi.
- **Taglia**, su un video della libreria, ne accorcia l'inizio e la fine e ne
  toglie delle parti, con o senza audio. **Salva** conserva un nuovo video con
  `-edited` nel nome; l'originale resta com'era.
- Una scorciatoia da tastiera fa uno screenshot da qualsiasi pagina di
  Sentinel: impostala sotto **Impostazioni › Catture dello schermo**, premila,
  poi trascina sull'area da tenere, oppure premi `Enter` per tenere l'immagine
  intera.
- **Impostazioni › Catture dello schermo** sceglie la cartella,
  `.sentinel/captures` all'inizio, e i formati: PNG, JPEG o WebP per le
  immagini, e MP4, WebM o GIF per i video.

## Browser, dispositivi e sessioni {#browsers-devices-and-sessions}

**Browser.** Chrome, Edge, Firefox, Chromium e il motore di Safari (WebKit). Il
browser del progetto si sceglie nella pagina Impostazioni; una scheda può avere
il suo in Impostazioni della scheda. Chrome ed Edge sono quelli installati sul
tuo computer, nella versione installata. Si possono scegliere anche le loro
versioni Beta, Dev e Canary quando sono installate. La pagina Sistema mostra
ogni versione, sotto **Web** nel suo Controllo di salute delle piattaforme.

**Dispositivo.** Tre dimensioni desktop, 41 telefoni e 6 tablet. Un telefono o
un tablet riceve anche il suo user agent, la densità di pixel e l'input touch.
Anche qui, per progetto in Impostazioni o per scheda.

**Connessione.** Forte, media, debole o offline, per il progetto, per una scheda
o cambiata da un passo a metà di una scheda. Rallentare la connessione funziona
solo in Chrome, Edge e Chromium; offline funziona ovunque.

**User agent.** Ciò che il browser dice a un sito di essere si può sostituire,
per il progetto o per una scheda.

**Sessione.** Una scheda gira in una **sessione pulita** (nulla di ricordato) o
in un **profilo salvato**. Un profilo conserva cookie e accessi tra le
esecuzioni: crealo nella pagina Profili, accedi a mano una volta, chiudi la
finestra, poi scegli il profilo nelle impostazioni della scheda.

Ogni scheda decide anche se la sua finestra è visibile e se si conserva un
video. Una scheda verificata in più lingue conserva un video per lingua. Una
scheda Android o iOS conserva un video dello schermo del dispositivo: di
un'esecuzione più lunga di tre minuti su Android, in parti.

## Configurare un Mac per Android e iOS {#setting-up-a-mac-for-android-and-ios}

Le schede Web e API non hanno bisogno di nulla oltre a Sentinel e un browser.
Le schede Android e iOS pilotano un dispositivo tramite Appium, che ha bisogno
degli strumenti qui sotto. Installali una volta. I comandi usano Homebrew
(brew.sh): installalo prima se `brew` non c'è.

Dopo ogni passaggio, il **Controllo di salute delle piattaforme** nella pagina
Sistema, o `uv run sentinel health`, dice cosa è a posto e cosa manca ancora.

### Per entrambi: Node.js e Appium

```bash
brew install node          # brings npm, which installs Appium
npm install -g appium
```

Un'esecuzione avvia Appium da sola, e lo ferma di nuovo, quindi non c'è nulla
da tenere in funzione.

### Android

1. **Android Studio**, che porta l'SDK Android, `adb` e l'emulatore:

   ```bash
   brew install --cask android-studio
   ```

   Aprilo una volta e lascia che la sua procedura guidata finisca: mette l'SDK
   in `~/Library/Android/sdk`.
2. **Gli strumenti dell'SDK.** In Android Studio: Settings, Languages &
   Frameworks, Android SDK, SDK Tools. Spunta **Android SDK Build-Tools**,
   **Android SDK Platform-Tools** e **Android Emulator**, e applica.
3. **Indica dov'è l'SDK.** Appium lo cerca in `ANDROID_HOME`. Aggiungi queste
   righe a `~/.zshrc`:

   ```bash
   export ANDROID_HOME="$HOME/Library/Android/sdk"
   export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
   ```

   La seconda riga è per te: con essa `adb devices` funziona in un terminale.
4. **Java.** Appium ha bisogno di un Java in `JAVA_HOME`. Android Studio ne
   porta uno; il controllo di salute lo trova e dà la riga
   `export JAVA_HOME=...` da copiare in `~/.zshrc`. Senza quello di Android
   Studio:

   ```bash
   brew install openjdk@17
   export JAVA_HOME="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
   ```
5. **Il driver Android di Appium:**

   ```bash
   appium driver install uiautomator2
   ```
6. **Un dispositivo.** Un emulatore: Android Studio, Device Manager, il segno
   più. Un'immagine di sistema senza Play Store ("Google APIs") permette a
   Sentinel di leggere i dati e la rete di ogni app. Oppure un telefono: attiva
   il debug USB nelle sue Opzioni sviluppatore e collegalo.

### iOS

Le app iOS si testano solo su un Mac: Xcode non gira altrove.

1. **Xcode**, dall'App Store. Aprilo una volta, poi lascialo finire da un
   terminale:

   ```bash
   sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
   sudo xcodebuild -license accept
   sudo xcodebuild -runFirstLaunch
   ```
2. **Un runtime di simulatore iOS:** Xcode, Settings, Components, oppure

   ```bash
   xcodebuild -downloadPlatform iOS
   ```
3. **Il driver iOS di Appium:**

   ```bash
   appium driver install xcuitest
   ```
4. **Un dispositivo.** Il runtime porta i simulatori: avviane uno nella pagina
   Dispositivi. La prima esecuzione su un simulatore richiede qualche minuto,
   mentre Appium costruisce l'app di supporto che lo pilota. Un iPhone reale
   ha bisogno anche del tuo team sviluppatori Apple: vedi **Dispositivi** più
   sopra.

### Per i log

| Per | Installa |
|---|---|
| Il log di rete di un dispositivo | `brew install mitmproxy`, o `uv add "shirdal-sentinel[network]"` accanto a Sentinel |
| Il log di un iPhone reale | `brew install libimobiledevice` |

Il log di un dispositivo Android e di un simulatore, un video dello schermo del
dispositivo, e il log di rete e la console di un browser non hanno bisogno di
altro.

### Verifica

Avvia Sentinel da un nuovo terminale, così vede le righe aggiunte a
`~/.zshrc`, e guarda il controllo di salute:

```bash
uv run sentinel health            # everything
uv run sentinel health android    # one platform; ends with 1 while something is missing
```

Ogni piattaforma dovrebbe dire **Pronto**. Poi avvia un dispositivo nella pagina
Dispositivi ed esegui **Example: Record shop app (Android)** o **(iOS)**:
installa l'app demo fornita con Sentinel e la esegue.

## Strumenti {#tools}

- **Menu**, a lato di ogni pagina, raccoglie le pagine in gruppi: **Crea** per
  le schede e ciò che usano, **Esegui** per i dispositivi e la
  **Distribuzione dei test**, **Controlli** per l'accessibilità e la
  localizzazione di una pagina e **Risultati** per le esecuzioni, la dashboard
  e le catture. **Guida**, **Impostazioni** e **Sistema** stanno in fondo. In
  una finestra stretta si ripiega, e il pulsante del menu nella barra in alto
  lo apre.
- **Dati di test** ha due schede. **Variabili** conserva i valori per ambiente,
  con i segreti cifrati: vedi **Segreti**. **Persona inventata** inventa una
  persona per compilare moduli: nome, telefono, indirizzo, codice postale,
  e-mail, data di nascita e altro, come li scrive il paese scelto, ciascuno con
  un pulsante Copia.
- **Cerca**, nella barra in alto, cerca tra le schede, questa guida, le pagine
  dell'app e i profili.
- **Impostazioni › Aspetto** sceglie la lingua della web app e di questa guida,
  tra tredici. Sceglie anche un tema: **Shirdal**, oro su nero come il logo, o
  Indigo, Ocean, Plum o Slate. Ognuno ha un lato chiaro e uno scuro, che si
  alternano con l'interruttore nella barra in alto. La scelta viene conservata
  per il tuo browser. **Colori per persone daltoniche**, nello stesso posto,
  mostra il superato in blu e il fallito in arancione dove per abitudine sono
  verde e rosso.
- **Tastiera.** Ogni pagina funziona senza mouse: Tab va avanti, e la sua prima
  pressione mostra **Vai al contenuto**. Una scheda e un'esecuzione si aprono
  dal loro nome. Nell'Inspector, **Ogni elemento** elenca ciò che c'è
  sull'immagine, da scegliere con Tab e Invio.
- **Sistema** mostra la versione di Sentinel e di tutto ciò su cui gira, e può
  verificare se esistono versioni più recenti. Il suo **Controllo di salute
  delle piattaforme** dice, per web, Android e iOS, se è installato tutto ciò di
  cui la piattaforma ha bisogno: ogni voce con la sua versione e, quando manca,
  come rimediare, con il comando da copiare. Una piattaforma che non hai mai
  configurato compare come **Non configurato**, il che non è un difetto. Il
  controllo guarda soltanto: non installa nulla. Guarda dal punto in cui
  Sentinel è stato avviato, così vede ciò che vede un'esecuzione.
- Le pagine Schede, Esecuzioni, Localizzatori, Dashboard e Profili hanno
  ciascuna una casella di ricerca e dei filtri sopra il loro elenco.

## Riga di comando {#command-line}

| Comando | Cosa fa |
|---|---|
| `uv run sentinel init` | Prepara una cartella: schede di esempio, e ciò che git deve ignorare |
| `uv run sentinel ui` | Avvia questa web app |
| `uv run sentinel run` | Esegue ogni scheda, o quelle che indichi |
| `uv run sentinel run my-card --accessibility wcag21aa` | Esegue con le analisi di accessibilità |
| `uv run sentinel run --env UAT` | Esegue con le variabili dell'ambiente UAT |
| `uv run sentinel run my-card --keep video,network,console` | Esegue e conserva un video, il log di rete e la console |
| `uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread` | Esegue le schede su due dispositivi insieme, ogni scheda una volta |
| `uv run sentinel load my-card` | Esegue una scheda API come test di carico, con molti utenti virtuali insieme |
| `uv run sentinel ci` | Scrive i workflow di GitHub Actions che eseguono le schede nella CI |
| `uv run sentinel record "Name" --url example.com` | Registra un flusso come nuova scheda |
| `uv run sentinel check` | Controlla i file delle schede senza eseguirli |
| `uv run sentinel health` | Dice di cosa ha bisogno ogni piattaforma su questo computer, e cosa manca |
| `uv run sentinel --version` | Dice quale versione di Sentinel è questa |
| `uv run pytest cards/` | Le stesse esecuzioni tramite pytest, per la CI |
