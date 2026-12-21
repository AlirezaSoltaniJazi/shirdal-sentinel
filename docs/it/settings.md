# Impostazioni, costi e limiti

Parte della [documentazione di Sentinel in italiano](README.md).

## Impostazioni

Tutte le impostazioni stanno sotto `[tool.sentinel]` in `pyproject.toml`, così
l'app web, pytest e la CI le condividono. La pagina Impostazioni modifica
quelle comuni (il browser e il suo programma, il dispositivo e la dimensione
della finestra, l'attesa implicita, la connessione a internet, lo user agent,
gli screenshot, il video, il modello di Claude, l'impegno, il tetto di spesa,
la dimensione dello schema, gli ambienti disponibili) e le riscrive in quel
file, lasciando stare il resto. Una scheda può decidere da sé browser,
dispositivo, connessione, attesa e user agent.

<a id="appearance"></a>

## Aspetto

La scheda **Aspetto** della pagina Impostazioni sceglie come appare l'app web e quale
lingua parla. La scelta viene tenuta per il browser in cui sei, non in
`pyproject.toml`, e vale subito.

**Lingua** offre inglese, persiano, arabo, portoghese, olandese, tedesco,
italiano, francese, spagnolo, norvegese, svedese, finlandese e ceco, ognuna
elencata con le proprie parole. Persiano e arabo sono impaginati da destra.

- Ogni pagina è tradotta, e anche la guida. La documentazione viene tradotta
  pagina per pagina: ogni lingua ha le sue pagine sotto `docs/<code>/`, e una
  pagina non ancora tradotta viene collegata in inglese. Quello che
  un'esecuzione annota resta in inglese: cosa ha fatto un passo e perché è
  fallito vengono conservati nella cronologia e letti nella CI.
- Le traduzioni sono state scritte con Claude e non ancora lette da persone che
  parlano ciascuna lingua. Una formulazione migliore è benvenuta come issue.

| Tema | I suoi colori |
|---|---|
| **Shirdal** | Oro su nero, i colori del logo. Il tema principale |
| **Indigo** | L'aspetto che Sentinel aveva prima del suo logo |
| **Ocean** | Un blu-verde calmo |
| **Plum** | Un viola intenso |
| **Slate** | Grigio, senza un colore proprio |

Ogni tema ha un lato chiaro e uno scuro; l'interruttore nella barra in alto
passa dall'uno all'altro. Il testo di ogni tema mantiene un contrasto di 4,5 a
1 o più rispetto a ciò su cui poggia, il livello AA di WCAG, sia chiaro sia
scuro. Per questo l'oro del logo riempie i pulsanti, con testo scuro sopra, e
per il testo su una pagina chiara si usa un oro più scuro.

**Colori per persone daltoniche** cambia i colori dei risultati. Per
abitudine superato è verde e fallito è rosso, e circa un uomo su dodici non
distingue quel verde da quel rosso. Con l'interruttore attivo:

| Risultato | Per abitudine | Per persone daltoniche |
|---|---|---|
| Superato, pronto | Verde | Blu |
| Fallito, mancante | Rosso | Arancione |
| Non è potuto partire, da guardare | Ambra | Viola su una pagina chiara, giallo su una scura |

Questi restano distinguibili per i tre tipi di daltonismo (senza coni per il
rosso, per il verde o per il blu), cosa che un test verifica calcolando come
li vede ciascun tipo. Raggiunge ogni pagina: le etichette di un risultato, il
bordo di un passo, il controllo di salute, i dispositivi, un localizzatore
cambiato. Un risultato non è mai indicato dal solo colore: ognuno ha anche
un'icona e una parola. I grafici della dashboard usano già colori che restano
distinguibili, e non cambiano.

## Costi

Misurato sulla scheda demo con il modello predefinito della CLI di Claude in
quel momento (Opus 5.5): circa 2.300–3.000 token in ingresso e 170–300 in uscita
per passo compilato, all'incirca 0,015–0,02 $. Le riproduzioni non costano
nulla. Per spendere meno, imposta un modello più piccolo:

```toml
[tool.sentinel.claude]
model = "haiku"
```

## Limiti

- I siti con protezione dai bot possono bloccare i browser automatizzati.
  DuckDuckGo rifiuta un browser headless (errore 418) ma funziona in uno
  visibile, quindi tieni con la finestra la scheda DuckDuckGo inclusa. Google
  mostra un CAPTCHA in entrambi i casi.
- Lo schema della pagina inviato a Claude cresce con la pagina. Una pagina
  pesante come una pagina di risultati di ricerca può raggiungere il tetto
  `snapshot_max_chars` (circa 12.000 token in ingresso per passo compilato).
  Per tenerlo piccolo, i contenitori senza significato vengono tralasciati e
  una tabella lunga mostra le prime 5 righe cella per cella, le 40 successive
  come una riga ciascuna e il resto come un conteggio. Un passo che deve agire
  su una riga più in basso ha bisogno che la tabella sia prima filtrata o
  cercata.
- Lo schema della pagina copre il documento principale, lo shadow DOM aperto e
  gli iframe visibili (fino a 8 frame, 3 livelli di profondità). Un
  localizzatore dentro un frame porta una lista `frame:` di selettori di
  iframe. Le scansioni di accessibilità coprono ancora solo il documento
  principale.
- Safari viene testato tramite WebKit, il suo motore. L'app Safari stessa, e
  Internet Explorer, non possono essere pilotati.
- La versione di un browser non si sceglie da una lista: vedi "Versione del
  browser".
