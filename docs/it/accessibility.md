# Accessibilità

Fa parte della [documentazione di Sentinel in italiano](README.md).

L'accessibilità si verifica con [axe-core](https://github.com/dequelabs/axe-core),
che gira nella pagina e non ha bisogno di IA.

## Livelli

WCAG ha tre livelli, e ognuno include quelli sotto di sé: **A** (il minimo),
**AA** (ciò che chiedono la maggior parte delle leggi e dei contratti) e
**AAA** (il più severo). Ha anche versioni, ognuna delle quali mantiene le
regole delle precedenti. Ogni combinazione si può scegliere:

| | A | AA | AAA |
|---|---|---|---|
| WCAG 2.0 | `wcag2a` | `wcag2aa` | `wcag2aaa` |
| WCAG 2.1 | `wcag21a` | `wcag21aa` (predefinito) | `wcag21aaa` |
| WCAG 2.2 | `wcag22a` | `wcag22aa` | `wcag22aaa` |

`best-practice` esegue i consigli di axe-core che non fanno parte di WCAG.

Un'analisi trova solo ciò che uno strumento può trovare. axe-core 4.12, la
versione inclusa oggi, ha circa 60 regole per il livello A, 7 per AA e 3 per
AAA, quindi un'analisi AAA superata copre una piccola parte di ciò che AAA
chiede. Non ha regole proprie per 2.2 A, la cui analisi è quindi la stessa di
2.1 A.

## Un passo Accessibilità

Un passo Accessibilità analizza la pagina in quel punto della scheda. La
formulazione fissa lo standard e la gravità che fa fallire il passo (`minor`,
`moderate`, `serious`, `critical`): `page meets WCAG 2.2 AAA`, `no serious accessibility
problems`. Una versione mancante significa 2.1 e un livello mancante AA.
Nell'app web, i **Dettagli** del passo hanno un elenco per lo standard e uno
per ciò che fa fallire. Le opzioni danno un controllo più fine:

```yaml
- type: accessibility
  text: the checkout form is accessible
  options:
    standard: wcag22aa
    fail_on: serious
    scope: "#checkout"
    disabled_rules: [color-contrast]
```

## Verificare mentre la scheda gira

Una scheda può anche far analizzare a ogni esecuzione le pagine che visita,
senza un passo apposito. Attivate **Verifica l'accessibilità mentre la scheda
gira** nelle sue impostazioni, o scrivetelo nel file della scheda:

```yaml
accessibility:
  standard: wcag21aa      # any standard from the table above
  fail_on: serious        # default: minor, so any problem fails the card
  report_only: false      # true: list the problems, never fail
  scan: pages             # pages: each new page or screen. steps: also after
                          # every step that acts, which finds dialogs and is slower
```

- Una pagina conta come nuova quando il suo indirizzo, il suo titolo o le sue
  intestazioni sono cambiati. Lo si guarda dopo ogni passo, perché la pagina
  successiva arriva spesso un attimo dopo il clic, quando una verifica la sta
  già aspettando.
- Un problema fa fallire la scheda, ma i suoi passi arrivano comunque in
  fondo.
- Ogni problema (una regola violata da un elemento) è segnalato una volta per
  esecuzione, anche quando la sua pagina viene riaperta per ogni riga di
  dati.
- Nei report le analisi compaiono accanto al passo dopo il quale sono venute,
  marcate con un segno più, e contano nella dashboard come qualsiasi passo
  Accessibilità.
- Le analisi girano quando i passi vengono rieseguiti, non mentre Claude
  elabora i passi di una scheda libera.

Per analizzare con qualsiasi scheda senza modificarla:

```bash
uv run sentinel run my-card --accessibility wcag22aa
uv run pytest cards --sentinel-accessibility wcag21aaa
```

Ogni violazione è segnalata con la sua gravità, gli elementi coinvolti e un
link alla correzione.

## Una pagina, senza scheda

**Accessibilità**, sotto **Controlli** nel menu, analizza una pagina web senza
scheda. Scrivi il suo indirizzo, scegli la **Sessione del browser** (una
pulita, o un profilo salvato per raggiungere una pagina dietro un accesso) e
lo **Standard e livello**, e premi **Controlla la pagina**. La pagina si apre
nel browser in cui viene eseguita una scheda, nascosta a meno che
**Mostra la sua finestra** sia attivo, e i suoi problemi sono elencati come
nel report di un'esecuzione. **Tieni come scheda** salva il controllo come
scheda con un passo Naviga e l'analisi attiva, per eseguirlo di nuovo o nella
CI.

## L'app web stessa

Le pagine di Sentinel sono tenute a ciò che esso verifica sugli altri siti. Un
test analizza ogni pagina con la stessa analisi di una scheda, per WCAG 2.2 ai
livelli A e AA e per ciò che l'analisi chiama buone pratiche, con il lato
chiaro e quello scuro del tema, e si aspetta che non trovi nulla.

- **Tastiera.** Ogni pagina si usa senza mouse. La prima pressione di Tab
  mostra **Vai al contenuto**, che salta la barra in alto e il menu. Ciò che
  ha il focus è circondato da un anello. Una scheda e un'esecuzione si aprono
  dal loro nome, che è un link; una riga del log di rete si apre dal suo
  percorso.
- **L'Inspector.** L'immagine di una pagina o di uno schermo chiede un
  puntatore. **Ogni elemento** sotto di essa elenca gli stessi elementi, e
  ogni riga si raggiunge con Tab e si sceglie con Invio.
- **Lettori di schermo.** Una pagina dichiara la sua lingua, ha un titolo
  principale, e ogni pulsante che mostra solo un'icona ha un nome.
- **Colore.** Il testo mantiene un contrasto di 4,5 a 1 o più su ogni tema, e
  un risultato è indicato da un'icona e da una parola oltre che da un colore.
  **Impostazioni › Aspetto** offre colori per le persone daltoniche: vedi
  [Impostazioni](settings.md#appearance).
- **Movimento.** Un browser che chiede meno movimento riceve pagine che non
  appaiono in dissolvenza e non si muovono.

Un'analisi non può giudicare tutto: se un nome ha senso, o se l'ordine del
tasto Tab segue il senso di una pagina, lo deve dire una persona.
