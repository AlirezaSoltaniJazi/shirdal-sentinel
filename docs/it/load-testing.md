# Test di carico

Fa parte della [documentazione di Sentinel in italiano](README.md).

Un test di carico esegue una [scheda API](api-cards.md) con molti utenti
virtuali insieme e misura come regge il server: quanto velocemente risponde,
quanto spesso fallisce e quante richieste al secondo gestisce. Le soglie della
scheda dicono che cosa è sufficiente, quindi un'esecuzione è superata o
fallisce come qualsiasi altro test, sul vostro computer o in CI.

```bash
uv run sentinel load record-shop-api-load
```

```
PASSED  Example: Record shop API, load test  (load, up to 5 users, 25 s, ran to the end)
Requests: 412  failed: 0 (0%)  rate: 16.48/s
Times: avg 6 ms  p50 5 ms  p95 10 ms  p99 16 ms  max 31 ms

Request                      count  errors   rps   p50    p90    p95    p99    max
---------------------------  -----  ------  ----  ----  -----  -----  -----  -----
POST /api/login                137      0%  5.48  7 ms  14 ms  16 ms  18 ms  31 ms
GET /api/records?genre=Jazz    138      0%  5.52  5 ms   7 ms   8 ms  12 ms  20 ms
GET /api/me                    137      0%  5.48  5 ms   6 ms   8 ms   8 ms  14 ms

Thresholds:
  ok   p95: 10 ms (limit 500 ms)
  ok   errors: 0% (limit 1%)
  ok   p95 of POST /api/login: 16 ms (limit 800 ms)
```

## Come un utente virtuale esegue una scheda

Ogni utente virtuale è un client a sé. Esegue i passi della scheda dal primo
all'ultimo, fa una pausa e ricomincia, finché l'esecuzione non termina:

- Ha una sessione propria, quindi i cookie impostati da un server restano a
  quell'utente.
- Tiene aperta la connessione al server tra una richiesta e l'altra, come fanno
  un browser o un'app, quindi solo la sua prima richiesta impiega il tempo di
  connettersi. Quando il server chiude la connessione, la richiesta successiva
  ne apre una nuova. Una richiesta persa perché il server ha chiuso la
  connessione proprio mentre arrivava viene inviata un'altra volta quando si
  può fare senza rischi (`GET`, `HEAD`, `PUT`, `DELETE`, `OPTIONS`), e il
  rapporto dice quante sono state; ogni altra conta come fallita. Una normale
  esecuzione della scheda apre una connessione per ogni richiesta.
- Un valore conservato con `save` viene usato dai passi successivi, come in
  un'esecuzione singola. Ogni giro inizia senza nulla di conservato.
- Una verifica su una risposta che fallisce segna come fallita la richiesta che
  la precede. Una verifica rigida termina il giro dell'utente; una morbida lo
  lascia continuare.
- Le righe di dati sono divise tra gli utenti, una riga per giro.

Solo richieste, verifiche su una risposta e azioni `wait` possono far parte di
un'esecuzione di carico: nessun browser si apre e nessuna IA viene usata.
Un'esecuzione di carico invia molte più richieste di un'esecuzione singola,
quindi una scheda che modifica dei dati, come una che fa ordini, li modifica
molte volte.

## Le impostazioni di carico di una scheda

La parte `load:` di una scheda dice come viene eseguita sotto carico. Anche
senza, qualsiasi scheda API può essere eseguita sotto carico con le
impostazioni consuete, e il comando può cambiarle una per una.

```yaml
name: Records under load
platform: api
start_url: https://shop.example
load:
  shape: load
  users: 50
  duration: 5m
  ramp_up: 30s
  think: 1s-3s
  thresholds: {p95: 800ms, p99: 1500ms, errors: 1%, rps: 20}
  requests:
    POST /api/login: {p95: 1s}
steps:
- type: request
  text: GET /api/records
```

| Impostazione | Che cos'è | Predefinito |
|---|---|---|
| `shape` | Come cambia il numero di utenti durante l'esecuzione: vedi la tabella sotto | `load` |
| `users` | Quanti utenti virtuali | `10` |
| `duration` | Per quanto tempo gli utenti sono mantenuti: `30s`, `5m`, `1h` o `1h30m` | la durata consueta della forma |
| `ramp_up` | Quanto impiegano gli utenti a partire, uno dopo l'altro a ritmo costante | `10s` |
| `ramp_down` | Quanto impiegano a fermarsi alla fine | `0s` |
| `think` | Una pausa tra i giri di un utente: `1s`, o `1s-3s` per una casuale | `0s` |
| `rows` | `turn` distribuisce le righe di dati in ordine, `random` ne sceglie una a ogni giro | `turn` |
| `thresholds` | I limiti che l'intera esecuzione deve rispettare per essere superata | nessuno |
| `requests` | Soglie per una sola richiesta, indicata dalla sua riga così come la scrive la scheda | nessuna |
| `max_errors` | L'esecuzione si ferma dopo questo numero di richieste fallite | mai |
| `stages` | Per la forma `custom`: le parti dell'esecuzione, una dopo l'altra | nessuna |

## Forme di un'esecuzione

| Forma | Cosa fanno gli utenti | A cosa risponde | Durata consueta |
|---|---|---|---|
| `smoke` | Un utente per poco tempo | La scheda funziona, prima di un'esecuzione più grande? Basta un errore per farla fallire | 30 s |
| `load` | Salgono fino al numero di utenti, restano lì e poi scendono | Il server se la cava con il traffico che si aspetta? | 5 min |
| `stress` | Salgono fino al numero di utenti, poi a 1,5, 2 e 3 volte tanto, poi tornano a quel numero | Dove cede, e dopo si riprende? | 10 min |
| `spike` | Un decimo degli utenti, poi tutti insieme, poi di nuovo un decimo | Sopravvive a un'ondata improvvisa? | 5 min |
| `soak` | Gli utenti sono mantenuti a lungo | Con il passare delle ore rallenta o perde memoria? | 1 h |
| `breakpoint` | Sempre più utenti, fino a `users`, finché una soglia non è più rispettata | Quanto può reggere? | 10 min, o finché non cede |
| `custom` | Le fasi elencate dalla scheda | Qualsiasi altra cosa | quella delle fasi |

Un'esecuzione di stress riporta ogni parte separatamente, così si possono
confrontare i tempi nel momento di massimo sforzo e quelli dopo il ritorno al
numero consueto di utenti. Un'esecuzione di punto di rottura guarda gli ultimi
cinque secondi, una volta al secondo, e si ferma alla prima soglia che non
rispettano. Riporta quanti utenti erano attivi in quel momento e quante
richieste al secondo gestiva il server. È superata se tutto ha retto fino a
`users`, quindi le serve una soglia sui tempi o sugli errori: `rps` non conta
durante la salita, perché si parte da un solo utente.

In un'esecuzione personalizzata, ogni fase porta gli utenti in modo costante al
proprio numero nel proprio tempo. Una fase senza durata ci arriva di colpo:

```yaml
load:
  shape: custom
  stages:
  - {duration: 0, users: 10}
  - {duration: 2m, users: 10}
  - {duration: 1m, users: 40}
  - {duration: 2m, users: 40}
```

## Soglie

| Soglia | Cosa misura | Rispettata quando |
|---|---|---|
| `avg`, `p50`, `p90`, `p95`, `p99`, `max` | Il tempo di una risposta: `800ms`, `1.5s`, o un semplice numero di millisecondi | è al massimo questo |
| `errors` | La quota di richieste fallite, come `1%` | è al massimo questa |
| `rps` | Le richieste al secondo su tutta l'esecuzione | sono almeno queste |

`p95: 800ms` significa che 95 risposte su 100 sono arrivate entro 800 ms. Una
richiesta fallisce quando non arriva nessuna risposta, quando il suo stato non
è quello che il passo si aspetta, quando non è stato possibile conservare un
valore o quando una verifica sulla sua risposta è fallita.

Senza alcuna soglia un'esecuzione non può fallire per la velocità o per gli
errori, e il rapporto lo dice. Anche `sentinel check` lo fa notare, e segnala
una soglia sotto `requests` che non nomina nessuna richiesta della scheda.

## Il comando

Accetta una scheda o più di una, per id o per file, oppure una cartella: tutte
le schede al suo interno che hanno impostazioni di carico. Se sono più di una,
vengono eseguite una dopo l'altra, e la peggiore decide come termina il
comando. Una scheda della cartella che non si può leggere ferma il comando
prima della prima esecuzione, e così fanno due schede con lo stesso id, perché
il rapporto dell'una sostituirebbe quello dell'altra. `Ctrl+C` tralascia le
schede dopo quella in corso.

| Opzione | Cosa fa |
|---|---|
| `--shape` | Usa questa forma al posto di quella della scheda |
| `--users`, `--duration`, `--ramp-up`, `--think` | Cambia una delle impostazioni di carico della scheda per questa esecuzione |
| `--env ENVIRONMENT` | L'ambiente, sotto Dati di test, di cui la scheda legge i valori |
| `--allow-production` | Esegue anche se l'ambiente si chiama `Production`, `prod` o `live` |
| `--max-users N` | Il massimo di utenti consentiti insieme, al posto dell'impostazione |
| `--export FORMATS` | Scrive anche il rapporto come `html`, `json`, `csv` o `junit`: uno, o più separati da virgole |
| `--export-to FOLDER` | Dove scrive `--export`. Senza: `load-report` |
| `--json FILE` | Scrive anche il rapporto in questo file |
| `--compare RUN` | Fallisce quando l'esecuzione è peggiore di una precedente: `baseline`, l'id di un'esecuzione conservata, il file JSON di un rapporto, o una cartella che ne contiene |
| `--tolerance SHARE` | Di quanto `--compare` lascia peggiorare il p95 e la frequenza. Senza: `20%` |
| `--set-baseline` | Confronta con questa le esecuzioni successive della scheda, se è superata |
| `--quiet` | Omette la riga stampata ogni secondo durante l'esecuzione |

Durante l'esecuzione, una riga al secondo dice a che punto è, quanti utenti
sono attivi, quante richieste al secondo ricevono risposta e il p95 degli
ultimi cinque secondi. `Ctrl+C` ferma l'esecuzione, e il rapporto mostra ciò
che è stato fatto fino a quel momento.

Il comando termina con `0` quando l'esecuzione è superata, con `1` quando è
fallita e con `2` quando non è potuta partire, per esempio per una scheda che
gira in un browser o per un segreto non impostato.

## Il rapporto

Ogni esecuzione è conservata in un file sotto `.sentinel/load/`, e il comando
stampa dove. Contiene:

- l'esito, la forma, il massimo di utenti, quanto è durata e perché è
  terminata;
- le richieste, quelle fallite, la frequenza e i tempi di tutta l'esecuzione;
- lo stesso per ogni richiesta della scheda;
- ogni soglia con il suo limite, che cosa è stato misurato e se è stata
  rispettata;
- gli errori, per tipo e richiesta, con quante volte, quando la prima e un
  messaggio per ciascuno, con i segreti nascosti come in ogni rapporto;
- ogni secondo dell'esecuzione: utenti, richieste, richieste fallite, p50, p95
  e p99;
- ogni parte dell'esecuzione, per una forma che ne ha più di una;
- per un'esecuzione di punto di rottura, dove il server ha ceduto;
- quanto era occupato il computer che inviava il carico.

Gli utenti girano tutti in un solo processo Python, che lavora su un core alla
volta. Se quel core è stato occupato per la maggior parte dell'esecuzione, il
rapporto lo dice: i tempi possono allora mostrare i limiti del computer che ha
inviato il carico anziché quelli del server. Eseguite meno utenti da lì, o
aggiungete una pausa tra i giri. Se ha esaurito le connessioni, tanto che
alcune richieste non sono mai partite, quegli errori sono indicati a parte e il
rapporto lo dice: eseguite meno utenti, o lasciategli aprire più file insieme
(`ulimit -n`).

## Le esecuzioni nel tempo

La pagina **Prestazioni** dell'app web elenca tutte le esecuzioni di carico
conservate: quelle dell'app web, quelle del comando e i rapporti aggiunti con
**Importa un rapporto**, come il file JSON di un job di CI. Filtratele per
scheda, forma, ambiente e risultato. Per una singola scheda disegna come sono
cambiati il p95, le richieste fallite e la frequenza da un'esecuzione
all'altra, ciascuno con la sua soglia.

**Esecuzioni da conservare**, nelle impostazioni, vale anche per le esecuzioni
di carico: dopo un'esecuzione, i rapporti più vecchi oltre quel numero vengono
eliminati. Un riferimento resta.

## È più lento di prima?

Una soglia dice che cosa è sufficiente. Per accorgersi che il server è
diventato più lento pur restando sufficiente, confrontate un'esecuzione con una
precedente:

```bash
uv run sentinel load record-shop-api-load --set-baseline
uv run sentinel load record-shop-api-load --compare baseline
```

Il primo comando fa della sua esecuzione il riferimento della scheda, se è
superata. Nell'app web, **Usa come riferimento** su un rapporto fa lo stesso.
Il secondo fallisce quando la sua esecuzione è peggiore del riferimento:

| Valore | Peggiore quando |
|---|---|
| Il p95, di tutta l'esecuzione e di ogni richiesta | è più lungo di oltre il 20%, e di almeno 10 ms |
| Le richieste al secondo | sono oltre il 20% in meno |
| Le richieste fallite | la loro quota sale di oltre 1 punto percentuale |
| Il massimo di utenti, per due esecuzioni `breakpoint` | sono oltre il 20% in meno. In quel caso non decide nient'altro |

Anche un'esecuzione `breakpoint` che ha superato una soglia può essere il
riferimento. Confrontata con un'altra dello stesso tipo, fallisce solo quando
il server ha sostenuto meno utenti di prima.

`--tolerance 10%` cambia quel 20%. Gli altri tempi sono mostrati accanto a
questi e non decidono. Si possono confrontare anche due esecuzioni con forma,
ambiente o numero di utenti diversi, e il rapporto dice che non sono
equivalenti.

Nell'app web, **Confronta con** su un rapporto mette fianco a fianco due
esecuzioni qualsiasi di una scheda, con i grafici sovrapposti.

Un job di CI parte senza le esecuzioni di quello precedente. Tenete nel
repository il rapporto di una buona esecuzione e confrontate con quello. Se
riceve una cartella, ogni scheda è confrontata con il file che porta il suo
nome:

```bash
uv run sentinel load cards --quiet --export json --export-to load-baseline
uv run sentinel load cards --quiet --compare load-baseline
```

Createlo sullo stesso tipo di computer che poi farà il confronto: un portatile
e un runner di CI non inviano lo stesso carico.

## Limiti che rendono sicura un'esecuzione

- Un'esecuzione rifiuta un ambiente chiamato `Production`, `prod` o `live`, a
  meno che `--allow-production` non dica che è voluto: un test di carico
  rallenta un servizio per i suoi utenti reali.
- Un'esecuzione avvia al massimo 500 utenti insieme. Cambiate il numero per il
  progetto in `pyproject.toml`, o per una sola esecuzione con `--max-users`:

```toml
[tool.sentinel.load]
max_users = 1000
```

## Il rapporto come file

`--export` scrive il rapporto perché altri lo leggano o ci lavorino. Nell'app
web, **Salva come** nella pagina di un rapporto dà gli stessi file.

```bash
uv run sentinel load record-shop-api-load --export html,csv --export-to reports
```

| Formato | File | Cosa contiene |
|---|---|---|
| `html` | `<card>.html` | Una pagina con le soglie, i grafici e le tabelle. Non ha bisogno della rete, e si stampa in PDF da un browser |
| `json` | `<card>.json` | Tutto il rapporto. `format` aumenta quando una sua parte cambia significato |
| `csv` | `<card>-requests.csv`, `<card>-timeline.csv` | I valori di ogni richiesta, e l'esecuzione secondo per secondo |
| `junit` | `<card>.junit.xml` | Un test per l'esecuzione e uno per ogni soglia, per un server di CI che mostra i risultati dei test |

I segreti vi sono nascosti come nel rapporto stesso.

## In CI

Il comando termina con `1` quando una soglia non è rispettata, quindi il job
fallisce con esso. Se riceve una cartella, esegue una dopo l'altra tutte le
schede al suo interno che hanno impostazioni di carico:

```bash
uv run sentinel load cards --env Staging --quiet --export html,json,junit
```

Per GitHub Actions, `sentinel ci` scrive un workflow che fa questo:

```bash
uv run sentinel ci load
```

`sentinel-load.yml` viene avviato a mano e una volta alla settimana, non a ogni
push: un'esecuzione di carico dura minuti e rallenta il server che interroga.
Mostra i valori nella pagina del job e conserva i rapporti come artefatto.
L'azione che usa accetta `load: true`, `cards`, `environment`, e altre opzioni
del comando in `args`, come `--users 50 --duration 2m`. Per far rispettare le
soglie alle pull request, aggiungete `pull_request:` all'`on:` del workflow,
con una `--duration` breve, o `--shape smoke`.

## Scheda di esempio

**Example: Record shop API, load test** accede, cerca tra i dischi e legge
l'account come cinque clienti insieme per venti secondi, sul sito dimostrativo.
Avviate il sito dimostrativo con `uv run sentinel demo`, o con l'app web, che
lo serve. In un'esecuzione normale, la scheda percorre i suoi passi una volta.

## Cosa i test di carico non fanno ancora

- Tutti gli utenti girano su un solo computer.
