# Localizzazione

Fa parte della [documentazione di Sentinel in italiano](README.md).

Una scheda può girare una volta per lingua, con ogni pagina verificata in
ciascuna. Funziona come le analisi di accessibilità: nessun passo apposito,
nessuna IA. Attivate **Localizzazione** nelle impostazioni della scheda, o
scrivetelo nel file della scheda:

```yaml
localization:
  languages:            # the first one is what the others are compared with
    - code: en-GB       # how browsers know the language; sets dates and numbers
      key: en           # what the app itself calls it (default: the code)
    - code: de-DE
      key: de
    - code: fr-FR
      key: fr
  switch: storage       # browser (default), storage, cookie or query
  name: i18nextLng      # the storage key, cookie or query parameter
  quoted: false         # storage only. true: the value is kept in quotes ("de")
  check: [untranslated, content, format]   # default: all three
  report_only: false    # true: list the problems, never fail
  ignore: [Acme]        # texts that need no translation
```

Ogni lingua gira in un browser nuovo la cui lingua è il codice, quindi nulla
della lingua precedente resta. In più, `switch` dice dove l'app tiene la sua
lingua:

- `storage`: un valore nel localStorage del browser, messo lì prima che giri
  qualsiasi script della pagina. Alcune app lo tengono come testo JSON, tra
  virgolette (`"de_DE"`), e ignorano un valore senza: impostate `quoted: true`
  per quelle.
- `cookie`: un cookie per il sito di ogni passo Naviga, impostato prima che la
  pagina venga richiesta. Un sito che sceglie la lingua sul server, come
  Django con `django_language`, ne ha bisogno dalla primissima richiesta.
- `query`: un parametro aggiunto all'indirizzo di ogni passo Naviga.

Un passo può anche usare `{{language}}` (il codice) e `{{language_key}}` (il
nome che le dà l'app), per esempio per scegliere la lingua da un menu.

Nell'app web le lingue si aggiungono da un elenco (`sentinel/languages.py`), o
digitando qualsiasi altro codice che un browser conosca. **Formato del
valore** scrive il valore dell'app per tutte in un solo modo (`de_DE`, `de` o
`de-DE`), e un singolo valore si può correggere nella sua casella. La prima
lingua dell'elenco è il riferimento.

Una verifica il cui testo atteso è una formulazione, come `the page says Sign in to your
account`, è scritta nella prima lingua. Nelle altre lingue, una verifica del
testo di un elemento, di ogni testo di un elenco o del titolo della pagina
chiede solo che ci sia del testo, e il suo risultato dice cosa ha letto.
Valori, numeri, attributi, indirizzi, codici e testi che vengono da una riga
di dati sono confrontati come sempre. Per confrontare anche la formulazione in
una lingua, date quel testo al passo:

```yaml
- type: assert
  text: the page says Sign in to your account
  options:
    check: text
    expected: Sign in to your account
    expected_in:          # by language code; "de" stands for every German
      de: Melden Sie sich bei Ihrem Konto an
      es: Inicia sesión en tu cuenta
    locator: {strategy: css, value: h1}
```

Marcate queste verifiche di formulazione `soft: true`, così un testo sbagliato
in una lingua non fa saltare le verifiche successive.

Un passo che trova il suo elemento dalla formulazione (un ruolo con un nome,
un'etichetta, un testo) non può trovarlo in un'altra lingua: questi passi
hanno bisogno di un localizzatore che non dipende dalla lingua, come un test
id.

Dopo ogni passo riuscito si leggono i testi della pagina: il testo visibile, e
i testi segnaposto, i tooltip, le descrizioni delle immagini e le etichette
per lettori di schermo scritti negli attributi. Si segnalano tre livelli di
problemi:

| Livello | Regola | Cosa trova |
|---|---|---|
| `untranslated` | `same-as-source` | un testo che si legge come nella prima lingua |
| | `translation-key` | una chiave mostrata al posto di un testo: `order.state.label`, `LOGIN_TITLE` |
| `content` | `placeholder` | un segnaposto rimasto vuoto: `{{name}}`, `{0}`, `%s` |
| | `broken-characters` | una codifica sbagliata del testo: `GrÃ¶ÃŸe`, `�` |
| | `html-as-text` | `&amp;` o `<b>` mostrato come testo |
| | `cut-off` | un pulsante, un link, un'etichetta, un titolo o un'intestazione di colonna che non ci sta |
| | `page-language` | l'attributo `lang` della pagina nomina un'altra lingua |
| `format` | `date-format` | una data in cifre con il separatore o l'ordine sbagliato |
| | `time-format` | AM o PM dove si usa l'orologio di 24 ore |
| | `number-format` | il separatore decimale o delle migliaia sbagliato |

Come una lingua scrive date e numeri si chiede al browser (`Intl`, che porta i
dati Unicode CLDR), non lo si tiene qui in una tabella.

- Ogni problema è segnalato una volta per lingua. Nei report le verifiche
  compaiono sotto un titolo per lingua, accanto al passo dopo il quale sono
  venute.
- Il testo nelle celle di una tabella conta come dati e non è confrontato con
  la prima lingua. Gli elementi marcati `translate="no"` sono lasciati fuori
  del tutto.
- Le icone disegnate da un font di icone (Material Symbols, Font Awesome) sono
  scritte come il loro nome, come `expand_more`: vengono lasciate fuori.
  Un'etichetta tenuta solo per i lettori di schermo viene letta, ma mai
  segnalata come tagliata.
- Un testo fatto solo di termini `ignore`, numeri, indirizzi o parole di meno
  di tre lettere non è mai «non tradotto».
- Un numero che si può leggere in due modi (`1.234`) e la forma internazionale
  della data (`2026-03-07`) non sono mai segnalati.
- La verifica trova il testo mancante e rotto. Non può giudicare se una
  traduzione è buona.
- Con la registrazione video attiva, il video conservato è quello dell'ultima
  lingua.

`cards/localization-demo.card.yaml` gira su una pagina dimostrativa la cui
versione tedesca ha un difetto di ogni tipo.

## Una pagina, senza scheda

**Localizzazione**, sotto **Controlli** nel menu, controlla una pagina web
senza scheda. Scegli la sua **Lingua principale**, quella in cui è stata
scritta la pagina, e una o più **Lingue di destinazione**.
**Dove l'app tiene la sua lingua** e **Formato del valore** funzionano come
nelle impostazioni di una scheda. **Controlla la pagina** apre la pagina nella
lingua principale e poi in ogni lingua di destinazione, ognuna in un browser
nuovo, ed elenca i problemi lingua per lingua. **Tieni come scheda** salva il
controllo come scheda con queste lingue, per eseguirlo di nuovo o nella CI.
