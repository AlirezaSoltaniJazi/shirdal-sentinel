# Inspector

Fa parte della [documentazione di Sentinel in italiano](README.md).

Quale localizzatore trova un elemento? L'Inspector mostra una pagina in un
browser, o lo schermo di un dispositivo, come immagine. Premete su un elemento
e ottenete i suoi localizzatori. Apritelo con **Inspector** nella pagina
Schede, o con il pulsante Inspector sulla riga di un dispositivo acceso nella
pagina Dispositivi, e scegliete un browser o un dispositivo in alto.

- **Scegliere un elemento.** Premete su un elemento nell'immagine. La pagina
  lo marca e mostra cos'è: il suo tipo, il suo id, il suo testo, la sua
  etichetta, il suo suggerimento e il suo stato. Sotto ci sono i
  localizzatori che trovano lui e nient'altro, nell'ordine in cui una scheda
  li prova: il primo è il localizzatore principale, gli altri le sue
  alternative.
- **Una pressione su una parte di un controllo sceglie il controllo.** Un
  pulsante è spesso fatto di pezzi più piccoli, come uno span che ne disegna
  le parole. L'id, il nome e il test id (`data-testid`) stanno sul pulsante,
  quindi una pressione ovunque dentro un pulsante, un link o un campo sceglie
  quello, e una pressione su un'etichetta sceglie il suo campo. **Scegli solo
  quella parte** dà poi il pezzo stesso. Un pezzo con un proprio test id viene
  scelto così com'è.
- **Cosa lo contiene** sceglie l'elemento in cui si trova quello scelto, come
  la riga di un testo. **Ogni elemento** li elenca tutti, per un elemento
  difficile da raggiungere.
- **Aggiungi a una scheda** ne fa un passo: un clic o un tocco, un testo
  digitato, una verifica che sia visibile, o una verifica di ciò che mostra.
  Il passo va alla fine di una scheda di quella piattaforma, o in una nuova
  scheda: per l'app sullo schermo, o una che prima apre la pagina.
- Il pulsante di copia accanto a un localizzatore lo copia nella forma
  `locator: {...}`, da incollare nelle opzioni di un passo sotto **Dettagli**.
- **Salva come elemento** conserva l'elemento scelto con un nome nella
  libreria degli [elementi salvati](saved-elements.md), per questa piattaforma
  o come comune, così i passi lo usano con quel nome.
- **Clicca sulla pagina** (su un dispositivo: **Tocca lo schermo**) fa di una
  pressione sull'immagine un clic o un tocco. Le frecce scorrono o fanno
  swipe, e i pulsanti accanto tornano indietro, premono Invio, ricaricano la
  pagina o premono Home. Un testo digitato sotto va nel campo che ha il
  cursore. Dopo ognuna di queste azioni l'immagine viene riletta. **Guarda di
  nuovo** la rilegge dopo un cambiamento avvenuto da solo.

**Cronometrali**, sopra i localizzatori di un elemento scelto, prova ciascuno
ora e scrive accanto quanto ha impiegato la ricerca: il valore centrale di
cinque prove, e quanti elementi trova quando non è uno solo.

- **In un browser** la pagina viene interrogata per ogni localizzatore, quindi
  ognuno ha il proprio tempo, e uno lento si vede.
- **Su un dispositivo** Sentinel legge lo schermo una volta e cerca in ciò che
  ha letto. La lettura prende quasi tutto il tempo ed è la stessa per
  qualunque localizzatore: la pagina dice quanto ha impiegato, e il tempo
  accanto a ogni localizzatore è solo la ricerca. Su un dispositivo, quindi,
  nessun localizzatore è quello lento, e quello da scegliere è quello che
  continua a trovare l'elemento quando l'app cambia: un id prima di un testo,
  un testo prima di un percorso.

Un passo aggiunto qui porta i suoi localizzatori come opzioni, quindi non usa
mai Claude:

```yaml
- type: action
  text: tap the button Search
  options:
    verb: click
    locator: {strategy: test_id, value: search_button}
    fallbacks:
    - {strategy: role, value: button, name: Search}
    - {strategy: text, value: Search}
```

Ogni localizzatore è provato sulla pagina o sullo schermo prima di essere
elencato, come quelli di un passo compilato: un id o un nome che più elementi
condividono viene lasciato fuori. Un elemento senza un id, un testo o
un'etichetta propri si trova solo per la sua posizione nell'albero, che si
rompe quando il layout cambia.

**Un browser.** Digitate un indirizzo e premete **Apri**. Il browser è quello
in cui gira una scheda, secondo le impostazioni, e **Sessione del browser** lo
apre con un profilo salvato, già con l'accesso fatto. Non ha finestra:
l'immagine sulla pagina è il browser. **Mostra la sua finestra** lo apre con
una finestra propria, per usare la pagina anche lì; poi premete **Guarda di
nuovo**. Ciò che viene elencato è ciò che è visibile nella finestra: scorrete
per raggiungere il resto. Ciò che sta in una pagina incorporata (un iframe)
non viene elencato: il riquadro è un solo elemento.

**Un dispositivo.** La pagina ha bisogno di Appium, come le schede, e tiene il
dispositivo finché è aperta. Guardare non cambia nulla sul dispositivo. Una
scheda che gira su quel dispositivo ne prende il controllo; **Guarda di
nuovo** si ricollega al dispositivo.

**Screenshot e registrazioni.** **Fai uno screenshot** e
**Avvia la registrazione**, in alto, catturano la pagina o lo schermo che
l'Inspector mostra; **Ferma la registrazione** termina la registrazione.
Entrambi vengono conservati nella libreria [Catture](captures.md) e chiamati
come la pagina Catture chiama le sue catture. Un vero iPhone si cattura solo
qui: Appium lo registra, per mezz'ora al massimo, con un programma chiamato
`ffmpeg`. A un Appium avviato da Sentinel viene prestato l'FFmpeg che arriva
con Sentinel; uno avviato da te ha bisogno di FFmpeg nel suo PATH
(`brew install ffmpeg`). Un dispositivo Android e un simulatore iOS vengono
registrati come li registra la pagina Catture.

Provato qui in Chrome con il sito dimostrativo, e su un emulatore Android 16 e
un simulatore iOS 26.5 con l'app dimostrativa Record Shop: su ciascuno, una
scheda costruita solo con l'Inspector è passata senza IA. Non provato: un
telefono reale; un iPhone reale.
