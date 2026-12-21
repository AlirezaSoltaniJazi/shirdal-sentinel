# Catture dello schermo

Fa parte della [documentazione di Sentinel in italiano](README.md).

La pagina **Catture**, sotto **Risultati** nel menu, fa screenshot e
registrazioni dello schermo e li conserva in una libreria. Scegli cosa
catturare, poi premi **Fai uno screenshot** o **Avvia la registrazione**, e
**Ferma la registrazione** per terminare una registrazione. Ogni cattura viene
salvata nella cartella e nel formato scelti nelle impostazioni, con un nome
che dice cosa mostra.

<a id="what-it-captures"></a>

## Cosa cattura

| Scelta | Cosa cattura | Come |
|---|---|---|
| **Schermo** | Lo schermo intero, una finestra o una scheda | Il browser in cui è aperta l'app web chiede quale |
| **Pagina web** | Una pagina web, in una finestra del browser tutta sua | Il browser in cui gira una scheda, in una sessione pulita o in un profilo salvato |
| **Android** | Un emulatore o un telefono acceso | Gli strumenti del dispositivo stesso, tramite `adb` |
| **Simulatore iOS** | Un simulatore acceso | `simctl` di Xcode |

**Schermo.** I browser lasciano che una pagina catturi lo schermo solo se è
aperta a un indirizzo sicuro, quindi apri Sentinel su `http://127.0.0.1` o
`http://localhost`. Chrome, Edge, Firefox e Safari lo sanno fare tutti.
**Registra anche l'audio** aggiunge l'audio della scheda o del computer,
quando il browser lo offre. Una registrazione finisce con
**Ferma la registrazione**, o quando interrompi la condivisione nella barra
del browser.

**Pagina web.** Scrivi l'indirizzo e premi **Apri la pagina**. La pagina si
apre in una finestra visibile, dove la usi come al solito: accedi, scorri,
apri un menu. Lo screenshot e la registrazione sono di quella finestra.
**Chiudi il browser** la chiude.

**Android e simulatore iOS.** Avvia prima il dispositivo nella pagina
Dispositivi; l'elenco mostra i dispositivi accesi e **Guarda di nuovo** lo
rilegge. Android registra in parti di tre minuti, unite in un solo video. Un
vero iPhone si cattura dall'[Inspector](inspector.md), che lo raggiunge
tramite Appium.

<a id="a-shortcut-for-a-screenshot"></a>

## Una scorciatoia per lo screenshot

Una scorciatoia da tastiera fa uno screenshot dello schermo da qualsiasi pagina
di Sentinel. Impostala nella pagina Impostazioni, sotto **Catture dello
schermo**: fai clic nella casella sotto **Scorciatoia per lo screenshot**, poi
premi i tasti; la casella mostra i tasti mentre li tieni premuti. Una
scorciatoia è `Ctrl`, `Alt` o `Command` insieme a un altro tasto, oppure un
tasto funzione. Vale per il browser in cui ti trovi, e **Rimuovi la
scorciatoia** la toglie.

Premi i tasti, e il browser chiede quale schermo, finestra o scheda catturare.
L'immagine presa viene poi mostrata sopra la pagina: trascina sull'area da
tenere, oppure premi `Enter` per tenere l'immagine intera. Con `Esc` non viene
fatto nessuno screenshot. L'immagine viene salvata nella libreria come tutte le
altre. I tasti vengono sentiti finché una pagina di Sentinel è in primo piano:
un browser non passa a una pagina i tasti premuti altrove.

<a id="file-names"></a>

## Nomi dei file

Una cattura si chiama `image` o `video`, seguito dall'ora in cui è stata
fatta, al secondo, e poi da cosa mostra:

- un dispositivo: il modello e il sistema, come `Pixel-9-Android-16`;
- una pagina web: il browser e la sua versione, dopo il telefono o il tablet
  che il browser imita, quando le impostazioni ne scelgono uno;
- lo schermo: il sistema del computer e la sua versione, come `macOS-27.2`.

```text
image-2026-12-06_15-30-45-Pixel-9-Android-16.png
video-2026-12-06_15-31-02-iPhone-17-iOS-26.5.mp4
image-2026-12-06_15-32-10-Chromium-143.0.7499.40.png
video-2026-12-06_15-33-00-macOS-27.2.mp4
```

Un nome già usato riceve `-2`, `-3` e così via.

<a id="formats-and-folder"></a>

## Formati e cartella

Si impostano nella pagina Impostazioni, sotto **Catture dello schermo**
(oppure sotto `[tool.sentinel.screen_captures]`):

| Impostazione | Scelte | All'inizio |
|---|---|---|
| **Cartella** | Dentro il progetto, oppure un percorso completo | `.sentinel/captures` |
| **Immagini** | PNG, JPEG o WebP | PNG |
| **Qualità di JPEG e WebP** | Da 1 a 100 | 90 |
| **Video** | MP4 (H.264), WebM (VP9) o GIF | MP4 |

```toml
[tool.sentinel.screen_captures]
folder = ".sentinel/captures"
image_format = "png"     # png, jpeg or webp
image_quality = 90       # JPEG and WebP, from 1 to 100
video_format = "mp4"     # mp4, webm or gif
```

PNG mantiene nitido il testo. MP4 si apre ovunque. GIF non ha audio e sta in
una segnalazione di bug. Sentinel converte con FFmpeg, che arriva con lui nel
pacchetto `imageio-ffmpeg`: non c'è niente da installare. Il video di un
dispositivo è già MP4, quindi resta com'è quando si sceglie MP4.

<a id="the-library"></a>

## La libreria

Sotto il riquadro, **Libreria** mostra ogni cattura della cartella, la più
recente per prima. **Immagini** e **Video** ne mostrano un solo tipo, e la
casella di ricerca trova una cattura dal nome. Premi una cattura per vederla
in grande o per riprodurre un video; lì si può scaricare o eliminare. Prima di
eliminare viene chiesta conferma. Anche un file che metti tu nella cartella
compare.

<a id="drawing-on-a-picture"></a>

## Disegnare su un'immagine

Premi **Modifica** su un'immagine della libreria per disegnarci sopra. Gli
strumenti sono in alto:

| Strumento | Cosa disegna |
|---|---|
| **Freccia**, **Riquadro**, **Cerchio** | Si trascina sull'immagine |
| **Penna** | Una linea dove passa il mouse |
| **Evidenziatore** | Una fascia di colore trasparente su ciò che conta |
| **Nota** | Testo scritto dove fai clic, su una fascia che lo tiene leggibile |
| **Nascondi un dato privato** | Un riquadro nero su una password, un nome o un indirizzo |
| **Passo numerato**, **Spunta**, **Croce**, **Punto esclamativo**, **Punto interrogativo** | Un'icona dove fai clic; i passi si numerano da soli |

**Scegli e sposta** prende una forma per spostarla, ridimensionarla o
ruotarla, e un colore o uno spessore scelto poi la cambia. Il tasto Canc
rimuove le forme scelte, `Ctrl+Z` annulla e `Ctrl+Shift+Z` ripete (`Cmd` su un
Mac).

**Salva** conserva l'immagine come nuova cattura accanto all'originale, con
`-edited` aggiunto al nome, nel formato indicato dalle impostazioni. Anche le
forme sono conservate, in `.edits` nella cartella: riaprendo l'immagine
modificata ricompaiono, ancora spostabili, e salvare la sostituisce.
L'originale non viene mai cambiato. L'editor è basato su
[Fabric.js](https://fabricjs.com/), che arriva con Sentinel.

<a id="cutting-a-video"></a>

## Tagliare un video

Premi **Taglia** su un video della libreria per accorciarne le estremità o
toglierne delle parti. Metti in pausa il video dove una parte inizia o
finisce; il pulsante accanto a ogni tempo prende quel momento, oppure scrivi
il tempo in secondi.

| Zona | Cosa fa |
|---|---|
| **Tieni** | **Inizio (secondi)** e **Fine (secondi)** accorciano l'inizio e la fine |
| **Taglia una parte** | **Da (secondi)** e **A (secondi)** scelgono una parte, e **Taglia** la toglie; il pulsante accanto la rimette |
| **Tieni l'audio** | Spento, il video viene salvato senza audio |

La barra sotto il video mostra le parti tenute, e durante la riproduzione le
parti tagliate vengono saltate, così il video si vede come sarà salvato.

**Salva** conserva il video tagliato come nuova cattura accanto all'originale,
con `-edited` aggiunto al nome, nel formato indicato dalle impostazioni;
FFmpeg lo taglia al decimo di secondo. Anche i tagli sono conservati, in
`.edits`: riaprendo il video tagliato compare l'originale con gli stessi
tagli, e salvare lo taglia di nuovo.
