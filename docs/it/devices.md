# Dispositivi

Fa parte della [documentazione di Sentinel in italiano](README.md).

La pagina **Dispositivi** elenca su cosa possono girare le schede Android e iOS:
ogni emulatore Android e simulatore iOS di questo computer, e i telefoni Android
collegati. Ciascuno mostra la versione del sistema e se è acceso, prima quelli
accesi.

Android e iOS hanno ciascuno il proprio tab, e la pagina apre quello aperto
per ultimo.

- **Avvia** accende un dispositivo, con la sua finestra; la freccia accanto lo
  avvia senza. **Ferma** lo spegne. La pagina segue un dispositivo mentre si
  avvia.
- **Usa per le esecuzioni** fa usare il dispositivo alle esecuzioni di quella
  piattaforma. Viene salvato come `device` (Android) o `ios_device` (iOS) sotto
  `[tool.sentinel.mobile]`: un emulatore per nome, un simulatore per id. Una
  scheda può nominare il proprio dispositivo nelle **Impostazioni della
  scheda**, allo stesso modo.
- **Un'esecuzione avvia il dispositivo che nomina** quando è spento, attende che
  possa ricevere un'app e lo lascia acceso. Senza un dispositivo nominato,
  un'esecuzione usa quello acceso.

Lo stesso dalla riga di comando:

```bash
uv run sentinel devices                           # list them
uv run sentinel devices start Pixel_9             # by name, or by the id in the list
uv run sentinel devices start "iPhone 17" --no-window
uv run sentinel devices stop Pixel_9
```

## Più dispositivi insieme

Un'esecuzione può usare più dispositivi, o più browser, nello stesso momento. La pagina **Distribuzione dei test**, sotto **Esegui** nel menu, prende i dispositivi e i browser, le schede (nessuna scelta: tutte) e un modo di eseguirle:

| Modo | Che cosa fa |
|---|---|
| **Sequenziale** | Ogni scheda su ogni dispositivo, un dispositivo dopo l'altro |
| **Parallelo** | Ogni scheda su ogni dispositivo, tutti i dispositivi insieme |
| **Distribuito** | Le schede divise tra i dispositivi, così ogni scheda gira una volta |

**Distribuito** dà la scheda più lunga al dispositivo che si libera per primo, poi la successiva, finché non resta nessuna scheda. Quanto dura una scheda lo dice **Pesa le schede per**: le sue **Ultime durate** (la mediana delle sue ultime cinque esecuzioni; una scheda mai eseguita è pesata dai suoi passi), i suoi **Passi**, oppure **Una ciascuna**. Cinque schede da 10, 10, 10, 9 e 9 minuti richiedono 28 minuti su due dispositivi invece di 48 su uno. **Mostra il piano** dice quale dispositivo eseguirebbe quale scheda e quanto dovrebbe durare l'esecuzione, senza eseguire nulla.

Una scheda gira solo sui dispositivi o sui browser della sua piattaforma. Le schede di una piattaforma di cui non hai scelto nulla restano fuori, e il piano le nomina. Le schede API non hanno bisogno di un dispositivo: scegli **API**, o dai `--on api`, per eseguirle una volta. Ogni dispositivo tiene le sue porte di Appium, ed esegue lui stesso le schede anche quando una scheda nomina un altro dispositivo.

La pagina di una scheda esegue quella scheda allo stesso modo. La freccia accanto a **Esegui** offre **Su più dispositivi o browser…**: scegli i dispositivi o i browser della piattaforma della scheda, poi **Sequenziale** o **Parallelo**. Esegue la scheda come è salvata, quindi compilala prima.

Lo stesso dalla riga di comando, con `--on` una volta per ogni dispositivo o browser:

```bash
uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread
uv run sentinel run --on chromium --on firefox --on webkit
uv run sentinel run --on chromium --on api
uv run sentinel run --on "iPhone 17" --on "iPhone 16" --mode sequential
uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread --balance steps --plan
```

`--mode parallel` è il predefinito.

<a id="real-devices"></a>

## Dispositivi reali

Anche i telefoni reali sono nella pagina Dispositivi, prima degli emulatori e dei
simulatori, con il modo in cui ciascuno è raggiunto (via cavo o tramite la rete)
e, quando non è pronto, cosa gli manca ancora.

**Un telefono Android via cavo.** Attiva sul telefono le Opzioni sviluppatore e
il Debug USB e collegalo. Il telefono chiede se consentire questo computer:
finché non dici di sì, la pagina lo mostra come *Serve un sì sul dispositivo*.

**Un telefono Android tramite la rete.** Apri **Collega un telefono Android
tramite la rete** nella pagina. Entrambi devono essere sulla stessa rete.

1. Sul telefono: Impostazioni › Opzioni sviluppatore › Debug wireless, attivato.
2. Un telefono mai collegato a questo computer va prima associato: tocca
   *Associa dispositivo con codice di accoppiamento* sul telefono, e dai alla
   pagina l'indirizzo e le sei cifre che mostra.
3. Collegati all'indirizzo che il telefono mostra in cima a Debug wireless.

I telefoni che si offrono sulla rete sono elencati con un pulsante **Collega**.
Un telefono collegato via cavo può anche proseguire via Wi-Fi senza associazione:
premi **Usa tramite Wi-Fi** nella sua riga, poi scollegalo. **Disconnetti**
lascia andare un telefono in rete.

```bash
uv run sentinel devices pair 192.168.1.23:37199 --code 123456
uv run sentinel devices connect 192.168.1.23:41851
uv run sentinel devices disconnect 192.168.1.23:41851
```

**Un iPhone o iPad reale** viene elencato appena è collegato e si fida di questo
computer; **Associa** risponde a un telefono che l'ha chiesto. Per eseguirvi una
scheda servono la Modalità sviluppatore attiva (Impostazioni › Privacy e
sicurezza sul telefono) e il tuo team di sviluppatori Apple, per firmare l'app di
supporto che lo pilota:

```toml
[tool.sentinel.mobile]
ios_team = "ABCDE12345"    # the ten-character id of your team at Apple
```

Senza un dispositivo nominato, un'esecuzione iOS usa il simulatore acceso, e se
nessuno è acceso un iPhone pronto.

Un dispositivo reale non viene avviato né fermato dalla pagina. Un'esecuzione che
ne nomina uno non pronto termina dicendo cosa gli manca ancora.

## Log dei dispositivi

Un dispositivo annota ciò che lui e le sue app fanno: logcat su Android, il log
di sistema su iOS. Premi il pulsante del log nella riga di un dispositivo acceso
nella pagina Dispositivi per leggerlo dal vivo.

- **App** mostra solo ciò che ha scritto un'app: il suo pacchetto su Android, il
  suo nome su iOS. L'elenco offre le app installate sul dispositivo.
- **Questa gravità o più** nasconde ciò che sta sotto un livello: verbose,
  debug, info, warning, error, fatal.
- **Parole** tiene le righe che contengono ogni parola che digiti.
- **Pausa** tiene ferma la pagina mentre il log continua a essere letto;
  **Cancella** svuota la pagina; **Salva** ti dà le righe mostrate come file.

Lo stesso in un terminale, fino a Ctrl-C:

```bash
uv run sentinel logs                                  # the one device that is running
uv run sentinel logs "Pixel 9" --app com.example.shop --level warning
uv run sentinel logs --grep "sign in" --save signin.log --seconds 30
```

**Un'esecuzione conserva il log della sua app.** Mentre gira una scheda Android o
iOS, ciò che il dispositivo ha scritto sull'app della scheda viene conservato con
l'esecuzione, e la pagina dell'esecuzione lo collega come **Log del dispositivo
dell'app**. Contiene le righe dell'app stessa e gli errori che nominano l'app,
come un crash. Dentro un'app iOS, i componenti di Apple scrivono migliaia di
righe al minuto: di queste si tengono solo avvisi ed errori. I valori dei segreti
della scheda sono scritti come puntini. Lo spegni in **Impostazioni ›
Evidenze**, oppure:

```toml
[tool.sentinel.capture]
device_log = false
```

Il log di un simulatore si legge con Xcode e quello di un dispositivo Android con
`adb`. Il log di un iPhone reale si legge con `idevicesyslog`
(`brew install libimobiledevice`), che non è stato provato perché non c'era un
iPhone reale a disposizione.

<a id="network-log"></a>

## Log di rete

Cosa chiede un dispositivo a internet, e cosa torna indietro: ogni richiesta con
il suo indirizzo, intestazioni e corpo, e la risposta. Premi **Log di rete**
nella pagina Dispositivi.

Un proxy su questo computer si mette tra il dispositivo e internet e legge ciò
che passa. Il proxy è [mitmproxy](https://mitmproxy.org), che Sentinel avvia
come programma a sé. Installalo una volta, in uno dei due modi:

```bash
uv add "shirdal-sentinel[network]"      # beside Sentinel
brew install mitmproxy                  # or for the whole computer
```

Su un dispositivo si cambiano due cose, e la pagina le toglie entrambe di nuovo:

1. **La sua impostazione del proxy**, così le sue richieste passano dal proxy.
2. **Un certificato di cui si fida**, così si possono leggere anche le richieste
   sicure (HTTPS). Senza, le richieste compaiono comunque, come «non lette», con
   il server a cui sono andate. Il certificato è quello di Sentinel, creato una
   volta per persona sotto `~/.sentinel/proxy`; la sua chiave privata non lascia
   mai questo computer.

| Dispositivo | Impostazione del proxy | Certificato |
| --- | --- | --- |
| Emulatore Android senza Play Store | **Leggi la sua rete** | **Fidati del certificato**: per ogni app, fino al riavvio |
| Emulatore Android con Play Store | **Leggi la sua rete** | Installato a mano sul suo schermo; la pagina apre il punto giusto |
| Telefono Android, via cavo o Wi-Fi | **Leggi la sua rete** | Installato a mano sul suo schermo |
| Simulatore iOS | A mano: usa l'impostazione del proxy del Mac | **Fidati del certificato** |
| iPhone | A mano, nelle sue impostazioni Wi-Fi | A mano, da `http://mitm.it` |

Dove un passo si fa a mano, la pagina elenca cosa toccare. Quattro cose da
sapere:

- **Un certificato installato a mano su Android** viene letto solo dalle app
  costruite per fidarsi di tali certificati. Le build di debug di solito lo
  sono, e Chrome lo è. Un emulatore senza Play Store non ha questo limite,
  perché il certificato finisce tra quelli del sistema.
- **Chrome legge solo un certificato installato a mano**, su ogni dispositivo:
  porta con sé il proprio elenco di autorità e non guarda quello del sistema.
  Per leggere Chrome su un emulatore senza Play Store, scegli anche
  **Installalo a mano** nel menu accanto al pulsante del certificato. Possono
  esserci entrambi insieme.
- **Un'app che fissa il proprio certificato** rifiuta quello del proxy,
  qualunque cosa il dispositivo accetti. Le sue richieste restano «non lette».
- **Un simulatore iOS non ha una rete propria.** Usa quella del Mac, quindi
  leggerlo significa impostare il proxy del Mac, e allora anche tutto ciò che il
  Mac chiede passa dal proxy. Sentinel non cambia le impostazioni del Mac.

Fermare il proxy, o Sentinel, lascia andare ogni dispositivo che puntava a esso.
Un dispositivo che nomina ancora un proxy sparito non ha internet: la pagina lo
mostra con **Togli il proxy**.

Nella pagina:

- **Server**, **Metodo**, **Risposta** e **Parole** restringono l'elenco. Le
  parole vengono cercate nell'indirizzo e in ciò che è stato inviato e
  risposto.
- Premi una riga per l'intero scambio: intestazioni e corpi, JSON impaginato.
- **Pausa**, **Cancella** e **Salva**, che ti dà un file HAR: browser e strumenti
  API lo aprono.
- **Altri dispositivi su questa rete** permette a qualsiasi dispositivo della
  rete di usare il proxy, cosa di cui un iPhone ha bisogno. Spento, possono
  farlo solo questo computer e i dispositivi che esegue.

Lo stesso in un terminale, fino a Ctrl-C. Alla fine il dispositivo viene
lasciato andare:

```bash
uv run sentinel network "Pixel 9"                       # read this device
uv run sentinel network "Pixel 9" --trust               # and make it trust the certificate first
uv run sentinel network "Pixel 9" --host api.example.com --failed --save failed.har
uv run sentinel network                                 # the proxy alone, for a device set by hand
uv run sentinel network "Pixel 9" --untrust             # take the trust away again
uv run sentinel network "Pixel 9" --trust --by-hand     # on the device's own screen: what Chrome needs
```

**Un'esecuzione può conservare il log di rete del suo dispositivo.** Attivalo in
**Impostazioni › Evidenze**, sceglilo per un'esecuzione con **Conserva** accanto
ai pulsanti Esegui (vedi [Log di un'esecuzione](evidence.md#logs-of-a-run)),
oppure:

```toml
[tool.sentinel.capture]
network_log = true
```

Mentre gira una scheda Android, il dispositivo viene puntato a un proxy proprio
dell'esecuzione e sganciato dopo, e la pagina dell'esecuzione collega il **Log di
rete** come file HAR. I valori dei segreti della scheda sono scritti come
puntini. Un dispositivo che usa già un proxy resta com'è, e quando il log non può
essere conservato l'esecuzione prosegue e le sue righe finali dicono perché. Le
richieste sicure vengono lette quando il dispositivo si fida del certificato,
cosa che la pagina Log di rete prepara. I corpi vengono conservati fino a 64.000
caratteri; immagini e altri contenuti che non sono testo vengono annotati, non
conservati.

Il proxy ascolta sulla porta 8899. Un'altra porta:

```toml
[tool.sentinel.proxy]
port = 8900
```

Provato qui su emulatori Android 12 e Android 15 senza Play Store (proxy,
certificato tra quelli del sistema, HTTPS di un'app letto, entrambi tolti; su
Android 15 anche il certificato installato a mano, e Chrome letto con esso), e su
un simulatore iOS 26.5 (certificato aggiunto e rimosso, verificato con una
richiesta sicura tramite il proxy). Non provato: un telefono reale; un iPhone
reale.

## Dati delle app

Ciò che un'app conserva sul suo dispositivo: i suoi database, le sue preferenze e
gli altri suoi file. Premi il pulsante dei dati nella riga di un dispositivo
acceso nella pagina Dispositivi, scegli l'app, e i suoi file vengono elencati:
prima i database, poi le preferenze, poi il resto.

- **Un database** (SQLite, che usano anche Room e Core Data) mostra le sue
  tabelle, ognuna con il numero di righe. Premi una tabella per vederne il
  contenuto, oppure scrivi una tua query in SQL e premi **Esegui** (Ctrl+Invio).
  **Salva righe** ti dà la risposta in CSV.
- **Le preferenze** si mostrano come nomi e valori: SharedPreferences su
  Android, i default dell'app su iOS.
- **Qualsiasi altro file** si mostra come testo quando è testo. **Scarica** ti
  dà una copia di qualsiasi file.
- **Guarda di nuovo** copia di nuovo il file aperto ed esegue la stessa query;
  **Continua a guardare** lo fa ogni cinque secondi, così vedi cosa scrive l'app
  mentre la usi.

Viene letta solo una copia. Un file viene copiato su questo computer, con ciò che
un database ha scritto e non ha ancora messo nel file stesso, e la copia viene
buttata quando la pagina si chiude. Da qui non si cambia nulla sul dispositivo:
una query che modificherebbe il database viene rifiutata. Vengono prese le prime
500 righe di una risposta, e una query che dura più di otto secondi viene
interrotta.

Quali app si possono leggere dipende dal dispositivo:

| Dispositivo | Quali app |
| --- | --- |
| Emulatore Android senza Play Store | Ogni app: il dispositivo dà root |
| Qualsiasi altro dispositivo Android | App costruite per il debug (build di debug), lette come l'app |
| Simulatore iOS | Ogni app: la sua cartella è su questo computer |
| iPhone | Nessuna per ora |

Lo stesso in un terminale:

```bash
uv run sentinel appdata "Pixel 9"                                   # the apps on it
uv run sentinel appdata "Pixel 9" --app com.example.shop            # the app's files
uv run sentinel appdata --app com.example.shop --file shop.db       # a database's tables
uv run sentinel appdata --app com.example.shop --file shop.db \
    --query "SELECT title, added_at FROM basket ORDER BY added_at"  # add --csv for CSV
uv run sentinel appdata --app com.example.shop --file shop.db --save shop.db
```

Le app dimostrative Record Shop conservano qualcosa da guardare: i loro dischi e
il carrello in un database (`shop.db` su Android, `shop.sqlite` su iOS), e
l'ultima ricerca nelle preferenze. Quella Android è una build di debug.

Provato qui su emulatori Android 12 e Android 15 (l'app dimostrativa letta come
l'app stessa, i dati di Chrome letti come root) e su un simulatore iOS 26.5. Non
provato: un telefono reale. Cosa non viene letto: un database cifrato, come uno
tenuto con SQLCipher, e lo spazio di una web view su Android, che non è SQLite.

## Inspector

Il pulsante Inspector nella riga di un dispositivo acceso mostra il suo schermo
come immagine: premi un elemento per avere i suoi localizzatori, aggiungerlo a
una scheda come passo, o registrare un flusso. Ha una pagina sua:
[Inspector](inspector.md).

## Cosa serve alla pagina

La pagina legge gli strumenti che i sistemi portano con sé: `adb` ed `emulator`
dell'Android SDK (trovati tramite `ANDROID_HOME`, o nel loro posto abituale), e
`xcrun simctl` di Xcode. Senza uno di essi, quella metà della pagina dice cosa
installare, e il
[controllo di salute delle piattaforme](setup-mac.md#platform-health-check) nella
pagina Sistema passa in rassegna tutto ciò che serve a una piattaforma. Gli
emulatori si creano in Android Studio (Device Manager), e i simulatori si
installano in Xcode (Settings › Components).

Un emulatore appena avviato può mostrare sopra l'app la finestra di Android
«System UI isn't responding». Un'esecuzione vi preme **Wait**. Una finestra che
dice che l'app testata non risponde viene lasciata stare: è un risultato del
test.
