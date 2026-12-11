# Prove: screenshot, video e log

Fa parte della [documentazione di Sentinel in italiano](README.md).

Si impostano nella pagina Impostazioni (o sotto `[tool.sentinel.capture]`):

- **Screenshot:** solo quando un passo fallisce (predefinito), oppure dopo
  ogni passo.
- **Video:** registra ogni esecuzione: il browser di una scheda web come
  `video.webm`, lo schermo del dispositivo di una scheda Android o iOS come
  `device.mp4`.

Una scheda può decidere da sé il video: **Registrazione video** nelle sue
impostazioni vale **Come nelle Impostazioni**, **Registra sempre** o **Non
registrare mai** (`session: {video: true}` o `false` nel file). Usatelo per
registrare una scheda senza registrarle tutte, o per tenere una scheda fuori
dalle registrazioni.

Entrambi sono mostrati nella pagina dell'esecuzione e salvati sotto
`.sentinel/runs/<run id>/`.

**Il video di un dispositivo** è fatto con ciò che i sistemi offrono: il
registratore dello schermo del dispositivo Android, raggiunto tramite `adb`, e
quello di Xcode per un simulatore. Non si installa nulla per questo.

- Il registratore di Android chiude un file dopo tre minuti, quindi
  un'esecuzione più lunga arriva in parti, `device.mp4`, `device-2.mp4` e
  così via, ciascuna mostrata nella pagina dell'esecuzione. Una parte resta
  sul dispositivo mentre l'esecuzione continua, e poi viene rimossa.
- Una scheda che usa un browser e un dispositivo riceve entrambi i video.
- Il registratore di Xcode scrive un'immagine solo quando lo schermo cambia.
  Perciò l'ultima immagine del video di un simulatore viene mantenuta fino
  alla fine dell'esecuzione: un'esecuzione su uno schermo che non cambia mai
  conserva un video lungo quanto lei, fatto di quell'unica immagine.
- Lo schermo di un iPhone reale non viene ancora registrato. Quando un video
  non si può fare, l'esecuzione continua, e le sue ultime righe dicono
  perché.
- Un video mostra ciò che mostrava lo schermo: un segreto digitato in un campo
  che non lo nasconde si può leggere lì.

Provato qui su un emulatore Android 16 e un simulatore iOS 26.5 con le schede
di esempio: entrambi i video sono stati conservati e si riproducono nella
pagina dell'esecuzione. Non provato: un telefono reale, e un'esecuzione di più
di tre minuti, che è testata solo con un registratore sostitutivo.

<a id="logs-of-a-run"></a>

## Log di un'esecuzione

Un'esecuzione può conservare ciò che è stato chiesto a internet e ciò che è
stato annotato mentre la sua scheda girava. Ognuno è un file sotto
`.sentinel/runs/<run id>/`, collegato dalla pagina dell'esecuzione, con i
valori dei segreti della scheda scritti come puntini.

| Cosa | Per | File | Impostazione |
|---|---|---|---|
| Log di rete del browser | Schede web | `browser.har` | `network_log` |
| Console del browser | Schede web | `console.log` | `console_log` |
| Log di rete del dispositivo | Schede Android | `network.har` | `network_log` |
| Log dell'app | Schede Android e iOS | `device.log` | `device_log` |

```toml
[tool.sentinel.capture]
network_log = true     # off unless set
console_log = true     # off unless set
device_log = false     # on unless set
```

- **Il log di rete di un browser** contiene ogni richiesta della sessione con
  ciò che è stato inviato e risposto: un file HAR, che browser e strumenti per
  API aprono. Il browser lo scrive da sé, quindi non si installa nulla e non
  c'è nessun proxy in mezzo. Un contenuto che non è testo, come un'immagine, è
  segnalato ma non conservato, e un contenuto è conservato fino a 64.000
  caratteri.
- **La console** contiene ciò che le pagine vi hanno scritto, con la gravità
  di ogni riga e il punto dello script da cui viene, e gli errori degli script
  che nessuno ha intercettato. Un'esecuzione le cui pagine non hanno scritto
  nulla non conserva alcun file.
- Una scheda verificata in più lingue apre un browser per ciascuna: conserva
  un file di ogni tipo per lingua, come `browser-de-DE.har`.
- Il log di rete di un dispositivo Android e il log di un'app sono descritti
  in [Dispositivi](devices.md).
- Un'esecuzione iOS non conserva un log di rete. Un simulatore usa la rete del
  Mac stesso, quindi leggerla vorrebbe dire impostare il proxy del Mac, e
  Sentinel lascia stare le impostazioni del Mac. La pagina
  [Log di rete](devices.md#network-log) spiega come leggere un simulatore a
  mano.

**Scegliere per un'esecuzione.** **Conserva** accanto ai pulsanti di
esecuzione di una scheda dice cosa conserva la prossima esecuzione: video, log
di rete, console, log dell'app. Parte da **Come dicono le Impostazioni e la
scheda**; disattivatelo per scegliere. La scelta è vostra, resta per le
esecuzioni successive e vale più di ciò che dicono le Impostazioni e la
scheda. Dalla riga di comando:

```bash
uv run sentinel run my-card --keep video,network,console
uv run sentinel run --keep none          # keep nothing, whatever the settings say
```

Provato qui in Chrome e Chromium con il sito dimostrativo: le richieste con il
loro contenuto e una riga della console sono state conservate, un segreto è
stato scritto come puntini, e la scelta accanto a **Esegui** è arrivata
all'esecuzione.
