# Schede

Fa parte della [documentazione di Sentinel in italiano](README.md).

## Tipi di scheda

Quando crei una scheda scegli come scriverla.

**Passi.** La scheda descritta sopra: scrivi un passo per riga e ne scegli il
tipo. Dà il massimo controllo e usa meno token.

**Descrizione libera.** Scrivi il test con parole tue:

```yaml
name: 'Example: Record shop, free description'
kind: free
start_url: http://127.0.0.1:8765
description: |
  Search for Box. The top 5 record titles should contain "box".
  Then show only records that are in stock and check that 5 records are listed.
```

Con **Compile & run**, Claude segue la descrizione sulla pagina reale, un'istruzione
alla volta. Ogni istruzione viene verificata, eseguita e salvata come un normale
passo compilato, così le esecuzioni successive la ripetono senza IA. Da sapere:

- Compilare costa più che per una scheda a passi: una chiamata a Claude per ogni
  passo generato, ciascuna con tutta la descrizione. La scheda dimostrativa qui
  sopra ha richiesto sette passi e circa 0,20 $ una volta sola.
- Un controllo che fallisce viene registrato e il resto della descrizione va
  avanti comunque, così i passi salvati coprono tutta la descrizione.
- Se un'azione fallisce, o Claude non può proseguire, la scheda resta non
  compilata e la compilazione successiva riparte dalla descrizione.
- Modificare la descrizione (o l'URL di partenza) rende i passi superati; alla
  compilazione successiva vengono rifatti.
- I passi sono di sola lettura. **Converti in scheda a passi** nel menu della
  scheda te li consegna per modificarli a mano.
- Sii preciso su valori ed elementi. «Controlla che i risultati sembrino
  giusti» non dà a Claude niente da verificare.

## Schede permanenti e personali, gruppi e preferiti

**Una nuova scheda è personale.** Viene salvata in `cards/local/`, una cartella
che git non vede mai, quindi esiste solo sul tuo computer. Ognuno può tenere le
proprie schede senza farne il commit.

**Una scheda permanente è per tutti.** Attiva **Scheda permanente** quando crei
una scheda, o più tardi nelle sue **Impostazioni della scheda**. Sentinel sposta
il file in `cards/`, la cartella di cui fai il commit. Disattiva l'interruttore e
il file torna in `cards/local/`. La scheda mantiene il suo id, così il suo
indirizzo e la cronologia delle esecuzioni restano gli stessi. Le schede di
esempio fornite con Sentinel sono permanenti.

| | Cartella | Nel commit |
|---|---|---|
| Scheda personale (predefinita) | `cards/local/` | No |
| Scheda permanente | `cards/` | Sì |

Una scheda permanente fa parte del tuo prossimo commit. Controlla prima che non
contenga password né dati privati: `uv run sentinel check` avvisa dei passi che
potrebbero digitare un segreto. Tieni le password fuori dal file con i
**Segreti** della scheda: vedi
[Segreti e variabili](secrets-and-variables.md#secrets-and-variables).

**Gruppi.** Dai a una scheda un **Gruppo** nelle sue impostazioni. La bacheca
mostra allora una scheda per quel gruppo dopo **Tutti**. La scheda del gruppo
esiste finché una scheda è nel gruppo. Il gruppo è salvato nel file della scheda,
così una scheda permanente porta con sé il suo gruppo.

**Il menu a tre puntini.** Ogni scheda della bacheca ne ha uno. Da lì puoi
aggiungere la scheda a un gruppo, toglierla dal suo gruppo, aggiungere o togliere
tag ed eliminare la scheda, senza aprirla.

**Preferiti.** Clicca sulla stella di una scheda. I tuoi preferiti hanno una
scheda tutta loro. Sono salvati in `.sentinel/favorites.json`, quindi sono solo
tuoi.

**Cercare, ordinare e filtrare.** Sopra le schede di una sezione ci sono una
casella di ricerca, un ordinamento e file di chip. Le schede si possono ordinare
per nome, data di creazione, ultima esecuzione, risultato, durata o numero di
passi. Il pulsante accanto dice in che verso vanno, per esempio «Prima le più
recenti», e un clic inverte l'ordine. I chip filtrano per risultato dell'ultima
esecuzione, per tag e per cosa è una scheda: permanente o personale, una
descrizione libera, da compilare, con righe di dati o con controllo
dell'accessibilità. I chip di risultato e di tag allargano la scelta (fallita o
interrotta); gli altri chip la restringono. Ogni chip mostra quante schede della
sezione ci sono dietro. La scelta resta salvata nel browser. «Data di creazione»
segue il momento in cui è stato creato il file della scheda.

Entrambe le cartelle si possono cambiare in `pyproject.toml`:

```toml
[tool.sentinel]
cards_dir = "cards"              # permanent cards
local_cards_dir = "cards/local"  # personal cards
```

`uv run pytest cards` e `uv run sentinel run` eseguono le schede di entrambe le
cartelle. In CI esistono solo le schede permanenti.

<a id="data-rows-one-card-many-values"></a>

## Righe di dati: una scheda, molti valori

Dai a una scheda una piccola tabella ed essa viene eseguita una volta per ogni
riga. Scrivi i nomi delle colonne come segnaposto `{{column}}` dove vanno i
valori, nella descrizione di una scheda libera o nei passi di una scheda a passi.
Appena una scheda usa un segnaposto, sulla sua pagina compare una tabella
**Righe di dati** con una colonna per segnaposto. Digita le righe, oppure usa
**Importa CSV**: il file deve avere i nomi delle colonne nella prima riga
(virgole, punti e virgola o tabulazioni tra i valori), e una colonna corrisponde
a un segnaposto quando i nomi coincidono a meno di maiuscole, spazi e
punteggiatura, così `Music Genre` riempie `{{music_genre}}`. Le colonne che la
scheda non usa vengono tralasciate, e le righe del tutto vuote vengono eliminate
quando la scheda viene salvata.

```yaml
description: |-
  Open https://shop.example/window
  Click "New window item", type {{code}} into the Product field,
  select the record with the same code and click Save.
  Check that the message says: Saved {{code}}
data:
- {code: R-1002}
- {code: R-1005}
```

- **Costo:** Claude compila la scheda solo con la prima riga. I valori della
  riga vengono poi sostituiti di nuovo dai segnaposto, così ogni altra riga
  viene ripetuta senza IA.
- **Le righe sono indipendenti:** una riga che fallisce non ferma le righe
  successive. La pagina dell'esecuzione e il report di pytest raggruppano i
  passi per riga.
- **Niente tentativi a caso:** un elemento identificato solo dal valore di una
  riga, come la voce corrispondente di un elenco di ricerca, viene trovato solo
  tramite quel valore. Se il valore non corrisponde a nulla, o a più voci, il
  passo fallisce invece di agire su un'altra voce.
- **Limiti:** i valori più corti di 3 caratteri non vengono sostituiti a
  ritroso, e le schede con righe di dati non propongono riparazioni dei
  localizzatori.

### Compilare moduli dalle righe di dati

Una scheda che compila un modulo ha di solito una colonna per campo, e non ogni
riga ha qualcosa per ogni campo.

- **Una cella vuota lascia stare il campo.** Ogni passo che usa quella colonna
  viene tralasciato per quella riga e segnalato come «Tralasciato». Un passo può
  nominare una colonna solo nel testo («apri la riga {{country}}») per legarsi
  a quella cella.
- **`<empty>` svuota il campo.** Usalo in una cella quando il valore va tolto,
  non saltato. Funziona per i campi di testo.
- **I menu a tendina** si impostano con un solo passo `select`, che la pagina
  usi una vera select o un pulsante che apre un elenco di opzioni. L'opzione
  deve avere esattamente l'etichetta data; se non è offerta, il passo fallisce.
- **Caselle di controllo e interruttori** si impostano con `check` e un valore:
  `Yes` spunta, `No` toglie la spunta, qualunque fosse lo stato prima.
- **Molte colonne:** scrivi una scheda a passi con un passo per campo. Ogni
  passo viene compilato solo con la propria colonna, così «Box» come unità non
  riscrive mai il nome del campo «Pieces per Box».

```yaml
- type: action
  text: choose {{unit}} in the Units of Measure dropdown
  options:
    verb: select
    value: '{{unit}}'
    locator: {strategy: role, value: combobox, name: Units of Measure}
- type: action
  text: set the Open for Orders switch to {{orders}}
  options:
    verb: check
    value: '{{orders}}'
    locator: {strategy: role, value: switch, name: Open for Orders}
```

I passi scritti con un localizzatore come questi non hanno bisogno di alcuna IA.

## Eseguire le schede

```bash
uv run pytest cards                         # replay everything, no AI
uv run pytest cards -m "smoke and not external"   # card tags are pytest markers
uv run pytest cards -m "not android and not ios"   # leave out the cards that need a device
uv run pytest cards --sentinel-compile      # let Claude compile new or edited steps
uv run pytest cards --sentinel-heal         # let Claude repair broken locators
uv run pytest cards --sentinel-headless     # hide the browser for every card
uv run pytest cards --sentinel-headed       # show it for every card
uv run pytest cards --sentinel-browser firefox    # another browser for this session
uv run pytest cards --sentinel-device iphone-15   # another device for this session
uv run pytest cards/prices.card.yaml --sentinel-from-row 61   # start at data row 61
uv run pytest cards/prices.card.yaml --sentinel-rows 13,130   # only these data rows
uv run pytest cards --sentinel-accessibility wcag22aa   # also scan every page
uv run sentinel run record-shop-demo        # same thing, by card id
```

Un passo nuovo o modificato fallisce con «needs compiling» a meno che non venga
dato `--sentinel-compile`, così un'esecuzione in CI non può mai spendere token per
sbaglio. Il riepilogo del terminale mostra i token e il costo di ogni sessione.

### Mettere in pausa e fermare un'esecuzione

Mentre una scheda viene eseguita nell'app web, la sua riga di stato ha **Pausa**
e **Ferma**. Entrambi hanno effetto prima del passo successivo, quindi il passo
in corso finisce sempre per primo.

- **Pausa** trattiene l'esecuzione con il browser aperto; **Continua** prosegue
  con il passo successivo.
- **Ferma** termina l'esecuzione. L'esecuzione riceve comunque il suo report,
  segnato *Interrotto*, e il browser si chiude normalmente, così un profilo
  salvato mantiene l'accesso.
- Dopo aver fermato una scheda con righe di dati, **Continua dalla riga N** avvia
  una nuova esecuzione dalla riga interrotta. Il menu ⋮ ha **Esegui da una riga
  scelta…** per partire da qualsiasi punto.
- Quando alcune righe sono fallite, **Esegui di nuovo le N righe fallite**
  ripete solo quelle righe. Il menu ⋮ ha la stessa azione, presa dall'ultima
  esecuzione della scheda.

Cosa salva un'esecuzione, e quando:

| Cosa | Quando |
|---|---|
| File scritti dai passi di estrazione | subito, passo per passo, in `.sentinel/exports/<card-id>/` e nella cartella dell'esecuzione |
| Passi compilati da Claude | quando la riga su cui sono stati compilati è finita |
| Screenshot | subito |
| Il report dell'esecuzione (pagina Esecuzioni) | quando l'esecuzione finisce o viene fermata |

Fermare non perde quindi mai i file già salvati. Solo un'esecuzione uccisa
dall'esterno (il processo termina, il computer va in stop) perde il suo report;
i suoi file restano.

## Ricerca e filtri

**Cerca** nella barra in alto guarda tra le schede (nome, gruppo, tag,
descrizione, testi dei passi), le sezioni della guida, le pagine dell'app e i
profili salvati. Invio apre il primo risultato.

La pagina Esecuzioni filtra per scheda, risultato, periodo, e per esecuzioni che
sono state riparate, hanno usato Claude, hanno un video o sono state eseguite in
più lingue. La pagina Localizzatori filtra per scheda, passo, pagina o
localizzatore, e per stato. La Dashboard si può restringere a un gruppo, a dei
tag o a schede per nome. La pagina Profili filtra per nome, pagina iniziale, e
per il fatto che una scheda usi il profilo.

## Dashboard

La pagina Dashboard riassume gli ultimi 7, 30 o 90 giorni: numero di esecuzioni,
percentuale di successo rispetto al periodo precedente, durata media, spesa per
Claude, esecuzioni al giorno per risultato, una tabella di salute per scheda
(percentuale di successo, spesa per Claude, risultati recenti, un segno
*Instabile* quando i risultati continuano a cambiare), i passi che fermano le
esecuzioni più spesso e le regole di accessibilità violate più spesso.

La tabella delle schede inizia con la scheda eseguita per ultima in cima. Clicca
sul titolo di una colonna per ordinare in base a essa, e cliccalo di nuovo per
invertire l'ordine; la scelta viene ricordata.

Uso di token e costo vengono registrati per ogni esecuzione: nell'elenco delle
esecuzioni, sulla pagina dell'esecuzione (per ogni passo compilato), nella barra
di stato della scheda dopo un'esecuzione e nel riepilogo del terminale di pytest.
Una ripetizione non mostra alcun costo perché non chiama alcuna IA.
