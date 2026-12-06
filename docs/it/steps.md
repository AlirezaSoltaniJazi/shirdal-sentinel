# Passi, localizzatori e controlli

Fa parte della [documentazione di Sentinel in italiano](README.md).

## Strategie dei localizzatori

Claude si limita a indicare un elemento nello schema. Sentinel costruisce poi i
localizzatori da sé, provando le strategie in quest'ordine e tenendo solo quelle
che la pagina reale conferma corrispondere esattamente a quell'elemento:

`role` + name → `label` → `placeholder` → `alt` → `title` → `text` → `test_id` → `css` → `xpath`

Il primo sopravvissuto è il localizzatore principale; fino ad altri nove vengono
salvati come alternative, dieci in tutto. CSS e XPath possono contribuirne
ciascuno diversi: un id, un attributo `name`, un `href`, nomi di classe scritti a
mano, il testo dell'elemento e la sua posizione sono tutti appigli diversi sullo
stesso elemento. Puoi:

- cambiare l'ordine per il progetto: `locator_order` sotto `[tool.sentinel]`;
- fissare una strategia per un passo: **Dettagli → Strategia del localizzatore**
  nell'app web, oppure `options: {strategy: css}` nel file della scheda;
- scrivere tu il localizzatore e fare del tutto a meno di Claude:

```yaml
- type: assert
  text: the logo is shown
  options:
    check: visible
    locator: {strategy: css, value: "#logo"}
```

Un localizzatore condiviso da molti passi viene tenuto una sola volta, sotto un
nome: vedi [Elementi salvati](saved-elements.md). Un passo dice allora
`element: its_name`.

Accanto a `locator`, `fallbacks` prende un elenco di localizzatori da provare
quando il primo non trova nulla. L'[Inspector](inspector.md) trova per te i
localizzatori di un elemento: premi l'elemento su un'immagine della pagina o
dello schermo.

## Quanto velocemente un passo trova il suo elemento

Un'esecuzione annota, per ogni passo che cerca un elemento, quanto tempo è
passato prima che l'elemento ci fosse e quale localizzatore l'ha trovato.
**Localizzatori › Velocità** lo mostra per le ultime 300 esecuzioni: ogni passo
con il suo tempo abituale (quello mediano delle sue esecuzioni), il più lento e
da quante esecuzioni vengono i tempi, il passo più lento per primo. **Web**,
**Android** e **iOS** mostrano i passi di una piattaforma, e la ricerca guarda
nella scheda, nel passo, nel localizzatore e nell'elemento salvato che un passo
nomina.

- Il tempo conta da quando il passo ha iniziato a cercare. Su una pagina che sta
  ancora caricando include l'attesa della pagina, quindi dice quanto il passo è
  costato all'esecuzione, e un passo lento è spesso una pagina lenta e non un
  localizzatore lento.
- Un passo che ha trovato il suo elemento solo tramite un'alternativa ha
  impiegato almeno i due secondi concessi al primo localizzatore: un passo così
  compare anche nella scheda Riparazioni.
- Contano solo le esecuzioni in cui il passo è riuscito. Un passo che non cerca
  alcun elemento, come un tasto o una richiesta, non ha tempo.

Per confrontare tra loro i localizzatori di un elemento, sceglilo
nell'[Inspector](inspector.md) e premi **Cronometrali**.

## Asserzioni

`visible` `hidden` `enabled` `disabled` `checked` `unchecked` `focused` `text`
`each_text` `count` `attribute` `css` `background_image` `value` `url` `title`

I valori si confrontano con `contains` (predefinito), `equals`, `regex`,
`starts_with`, `ends_with`, `at_least` o `at_most`; `negate` inverte qualsiasi
controllo. Ogni asserzione riprova finché non regge o finché il tempo non scade,
e un fallimento riporta cosa ci si aspettava e cosa c'era davvero sulla pagina.

### Controlli rigidi e morbidi

Un controllo (un passo di asserzione o di accessibilità) è **rigido** per
impostazione predefinita: quando fallisce, i passi successivi vengono saltati.
Segnato `soft: true`, il suo fallimento viene registrato e l'esecuzione va
avanti, così un'esecuzione riporta ogni controllo morbido che fallisce e non solo
il primo. La scheda fallisce in entrambi i casi.

```yaml
- type: assert
  text: the heading says Orders
  soft: true
  options:
    check: text
    expected: Orders
    locator: {strategy: css, value: h1}
```

Nell'app web l'interruttore si trova nei **Dettagli** del passo. Tieni rigido un
controllo quando il resto dipende da esso (si è aperta la pagina giusta,
l'accesso ha funzionato) e rendilo morbido quando può essere sbagliato da solo
(un'etichetta, un titolo, un prezzo). `soft` non fa parte di ciò che Claude ha
compilato, quindi cambiarlo non ricompila mai un passo. Solo i controlli possono
essere morbidi, e un controllo che non è potuto partire affatto (mai compilato,
per esempio) ferma l'esecuzione anche se è morbido.

## Estrazione: salvare una tabella in un file

Un passo di estrazione legge ogni riga di una tabella, di una griglia ARIA o di un
elenco e scrive in un file le colonne che nomini. Claude sceglie la tabella e le
colonne una sola volta; la lettura in sé è codice semplice, quindi le
ripetizioni non costano nulla.

- **Righe:** le righe che compaiono solo scorrendo vengono lette scorrendo la
  tabella, e un pulsante «pagina successiva» viene seguito finché non è
  disattivato o non aggiunge più righe.
- **Colonne:** un nome corrisponde a un'intestazione che gli è uguale, che
  inizia con esso o che lo contiene, così `Product ID` trova
  `Product ID (Product)`.
- **Formato:** decide l'estensione del file: `.txt` (righe separate da virgole,
  il predefinito), `.csv`, `.tsv`, `.json` o `.xlsx`. Un file Excel ha una riga
  di intestazione in grassetto che resta visibile, un filtro su ogni colonna, i
  numeri come numeri e gli indirizzi web come link.
- **Dove:** `.sentinel/runs/<run>/<file>` (collegato dall'esecuzione), e la copia
  più recente in `.sentinel/exports/<card>/<file>`.

```yaml
- type: extract
  text: save the stock list
  options:
    locator: {strategy: css, value: '#stock'}
    columns: [Code, Title, Price]
    file: stock.csv
```

Un passo fallisce quando manca una colonna nominata, o quando la tabella non ha
righe (imposta `allow_empty: true` per accettarlo).

Un'estrazione può salvare anche **i campi di un modulo**: una riga per campo, con
la sua etichetta e il valore attuale («salva tutti i campi del record come
`{{product}}.record.json`»). Legge caselle di testo, menu a tendina, caselle di
controllo e interruttori, e sui moduli Power Apps basati su modello (Dynamics
365) anche le ricerche e i valori di sola lettura. In un file di scheda è
`what: fields`.

### Risultati di ricerca e altri blocchi ripetuti

I risultati di ricerca di solito non sono una tabella: ogni risultato è un
blocco a sé. Con `what: records` dici quale blocco è un record e dove si trova al
suo interno il valore di ogni colonna. Questo si scrive a mano; Claude non è
coinvolto.

```yaml
- type: extract
  text: save the flats
  options:
    what: records
    locator: {strategy: css, value: '#results'}   # the element around all results
    row: article.result                            # one result
    cells:
      Site: =Demo lets                 # always this text
      Title: a.title                   # text of the first match in the result
      Link: a.title@href               # an attribute; a link comes out in full
      Id: '@data-id'                   # an attribute of the result itself
      Rent: .price || .cost | number   # first place that holds something; the number only
    file: flats.xlsx
```

Un elenco che carica altri risultati mentre scorri viene fatto scorrere fino in
fondo, e un pulsante `next_page` viene seguito come per una tabella. Se si apre un
popup sopra i risultati e copre quel pulsante, viene premuto Esc e il clic
riprovato una volta.

Un'estrazione di record accetta altre quattro opzioni:

| Opzione | Cosa fa |
|---|---|
| `key: Id` | La colonna che distingue i risultati. Un risultato che ricompare, per esempio come copia in evidenza, viene salvato una volta. Senza chiave, i risultati identici vengono salvati una volta. |
| `drop_if: {Description: 'room to rent'}` | Tralascia i risultati la cui colonna corrisponde al modello (un'espressione regolare, senza badare alle maiuscole). |
| `at_most: {Rent: 1600}` | Tralascia i risultati la cui colonna contiene un numero più grande. Un valore che non è un numero passa. |
| `append: true` | Aggiunge al file che questa esecuzione ha già salvato, per una scheda che cerca più volte, per esempio una volta per riga di dati. Una nuova esecuzione inizia un nuovo file. Richiede `.xlsx`, `.csv`, `.tsv` o `.json`. |

### Digitare tasto per tasto

`verb: type` preme i tasti di un valore uno alla volta, iniziando nel campo che
nomini. Usalo per un valore diviso su più caselle da un carattere, come un codice
di verifica a sei cifre: la pagina passa alla casella successiva dopo ogni
tasto, cosa che un normale `fill` non provoca.

```yaml
- type: action
  text: type the code {{code}} into the code boxes
  options:
    verb: type
    locator: {strategy: css, value: '#otp-box-0'}
    value: '{{code}}'
```

<a id="actions-on-the-browser-itself"></a>

### Azioni sul browser stesso

Alcune azioni non riguardano un elemento. Non hanno bisogno né di localizzatore
né di IA, e l'editor delle schede le offre come **Azione pronta** nei Dettagli di
un passo:

| Opzioni | Cosa fa |
|---|---|
| `verb: reload` | Ricarica la pagina (un ricaricamento semplice, come F5) |
| `verb: hard_reload` | La ricarica senza la cache del browser (un ricaricamento forzato) |
| `verb: clear_cookies` | Dimentica ogni cookie; con `value: name`, solo quello |
| `verb: network`, `value: offline` | Cambia la connessione: `strong`, `medium`, `weak` o `offline` |
| `verb: scroll_to`, `value: bottom` | Scorre all'inizio (`top`) o alla fine (`bottom`) della pagina; con un localizzatore, fino a quell'elemento |
| `verb: wait`, `value: 5` | Attende quel numero di secondi |
| `verb: set_cookie`, `set_storage`, `set_session_storage`, `set_header` | Dà al browser un valore conservato da un passo API: vedi [Schede API](api-cards.md#one-card-on-the-api-and-in-the-browser) |

### Attendere

- **Attesa implicita.** Ogni passo attende il suo elemento, e ogni controllo
  attende di reggere, fino al tempo massimo del passo:
  `[tool.sentinel.browser] timeout_ms` (10 secondi), o il `session: {wait: 30}`
  di una scheda, in secondi.
- **Attesa esplicita.** Un passo può avere un tempo suo: `timeout: 60` sul
  passo, in secondi. Usalo per l'unico passo lento, o per far arrendere prima un
  controllo. Non ricompila il passo.
- **Attendi finché.** Un'azione che attende che un elemento sia `visible`,
  `hidden`, `enabled` o `disabled`:

  ```yaml
  - type: action
    text: wait until the spinner is gone
    timeout: 45
    options:
      verb: wait_until
      value: hidden
      locator: {strategy: css, value: .spinner}
  ```

  Per attendere un testo, un numero di righe o un indirizzo, usa un passo di
  asserzione: attende già finché regge.
- **Attesa fissa.** `verb: wait` fa una pausa di un certo numero di secondi.
  Preferisci le altre: un'attesa fissa è o troppo breve o una perdita di tempo.

### Passi che potrebbero non avere nulla da fare

Un'azione scritta a mano può essere segnata `optional: true`. Quando il suo
elemento non è sulla pagina dopo cinque secondi, il passo viene tralasciato e
l'esecuzione prosegue. Usala per cose che compaiono solo a volte, come una
domanda sui cookie:

```yaml
- type: action
  text: choose Reject all if the cookie question shows
  options:
    verb: click
    locator: {strategy: css, value: '#reject-all'}
    optional: true
```

### Saltare il lavoro già fatto

Un controllo scritto a mano può essere segnato `skip_rest: true`. Chiede allora
se il lavoro di questa riga è già fatto. Quando il controllo regge entro cinque
secondi, i passi successivi vengono saltati per quella riga, e la riga conta come
saltata, non come fallita; la scheda riesce comunque. Quando non regge,
l'esecuzione prosegue. Usalo nelle schede che aggiungono dati, così una seconda
esecuzione lascia stare ciò che la prima ha aggiunto:

```yaml
- type: assert
  text: skip the row when the list already has product {{product}}
  options:
    check: visible
    locator: {strategy: css, value: '[role="row"]:has-text("{{product}}")'}
    skip_rest: true
```

Fai cercare al controllo la cosa stessa, non un segno che manca. Una pagina lenta
o rotta passa allora al passo successivo e lì fallisce, invece di essere
scambiata per lavoro già fatto. La pagina della scheda e quella dell'esecuzione
dicono quante righe sono state saltate, ed «Esegui le righe fallite l'ultima
volta» le tralascia.

## Autoriparazione

Quando un localizzatore principale smette di corrispondere, vengono provate le
alternative e il passo viene segnalato come *riparato* invece di riuscire in
silenzio. Nessuna IA è coinvolta: l'elemento è sulla pagina, quindi Sentinel
ricava per lui un nuovo insieme di localizzatori e lo salva come modifica
**proposta**. La scheda non viene toccata.

Le modifiche proposte sono elencate nella pagina **Localizzatori** (e da
`uv run sentinel locators`) come diff: localizzatori aggiunti, mantenuti e
rimossi, più ciò che è cambiato sull'elemento stesso, come il suo testo o il suo
id. **Approva** scrive i nuovi localizzatori nella scheda; **Rifiuta** tiene i
vecchi e la stessa modifica non viene proposta di nuovo.

```bash
uv run sentinel locators                # what is waiting
uv run sentinel locators approve 3      # or: approve all
uv run sentinel locators reject 3
```

Ogni versione di ogni elemento viene conservata in `.sentinel/locators.db`, un
piccolo archivio di documenti: la pagina (origine e percorso), l'elemento (tag,
testo, id, id di test, classi e così via) e i suoi localizzatori in ordine. Il
file della scheda resta la fonte di verità per le ripetizioni, quindi la CI e i
colleghi hanno bisogno solo delle schede.

Se ogni localizzatore è morto, il passo fallisce; con `--sentinel-heal` Claude
ritrova l'elemento, il passo viene riprovato e segnato **Da rivedere** finché
qualcuno non approva il nuovo localizzatore.

## Confrontare due sistemi

Per controllare che un sistema abbia gli stessi dati di un altro, e allinearlo
dove non è così:

1. **Leggere entrambi.** Crea due schede libere con le stesse righe di dati, una
   per sistema, che aprono un record e salvano i suoi campi come
   `{{product}}.<form>.json`. Una riga il cui record non esiste fallisce.
2. **Confrontare.** `uv run sentinel compare <trusted-card> <other-card>`
   confronta i file con lo stesso nome e stampa quali campi differiscono e quali
   record mancano all'altro sistema. Scrive `differences.csv`, e sotto
   `by-field` una piccola tabella per campo con le colonne `product`, `value`
   (ciò che ha il sistema di riferimento) e `current`.
   `--ignore "Created On" Owner` tralascia dei campi.
3. **Applicare.** Per ogni campo da correggere, crea una scheda che lo imposta,
   con `{{product}}` e `{{value}}` nella descrizione, e importa la tabella di
   quel campo come sue righe di dati. Non cambia nulla finché non esegui una tale
   scheda, quindi le differenze si possono rivedere prima.

Il confronto è semplice lettura di file: niente browser, niente IA.
