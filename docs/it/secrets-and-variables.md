# Segreti, variabili e dati di test

Fa parte della [documentazione di Sentinel in italiano](README.md).

<a id="secrets-and-variables"></a>

## Segreti e variabili

Ciò che cambia da un ambiente all'altro non va in un file di scheda:
l'indirizzo dell'app, un account, una password. Una scheda li nomina, dice da
quale chiave si legge ciascuno, e nient'altro:

```yaml
name: Shop sign in
variables:
  address: SHOP_URL         # {{address}} in a step; shown in reports
secrets:
  password: SHOP_PASSWORD   # {{password}} in a step; shown as dots
steps:
  - type: navigate
    text: open {{address}}
    options: {url: "{{address}}"}
  - type: action
    text: type {{password}} into Password
```

Nell'app web questo è **Impostazioni della scheda › Segreti e variabili**: un
nome, la chiave, un interruttore **Segreto**, e dove si trova il valore su
questo computer (mai il valore stesso). Un nuovo nome è una variabile a meno
che l'interruttore non sia attivo; si attiva da sé per un nome come
`password` o `API_KEY`. Lo stesso vale per una nuova variabile sotto Dati di
test.

### Una scheda, più ambienti

La stessa scheda gira su qualsiasi ambiente. Ogni ambiente dà alle stesse
chiavi i propri valori, e un'esecuzione legge l'ambiente in uso. La barra in
alto dell'app web mostra quell'ambiente e lo cambia; dalla riga di comando è
`--env`:

```bash
uv run sentinel run --env UAT            # or: uv run pytest cards/ --sentinel-env UAT
SENTINEL_ENV=UAT uv run pytest cards/
```

Un valore si può dare in tre posti. In `.env` e nella shell, una chiave con il
prefisso di un ambiente appartiene solo a quell'ambiente. Il prefisso è il
nome dell'ambiente in maiuscolo, con `_` per tutto ciò che non è una lettera o
una cifra, e due `_` dopo: `UAT__` per UAT, `PRE_PROD__` per Pre-prod.

```bash
# .env
SHOP_PASSWORD=...                              # the same in every environment
STAGING__SHOP_URL=https://staging.example.org  # in Staging only
UAT__SHOP_URL=https://uat.example.org          # in UAT only
```

Il primo di questi che ha un valore vince:

| Ordine | Dove | Utile per |
|---|---|---|
| 1 | La shell: `UAT__SHOP_URL`, poi `SHOP_URL` | La CI, e un'esecuzione con un altro valore |
| 2 | `.env` con il prefisso: `UAT__SHOP_URL` | Valori per ambiente, tenuti in un file. Git ignora il file. |
| 3 | **Dati di test › Variabili**, l'ambiente in uso: il vostro valore, poi quello permanente | Valori tenuti nell'app web |
| 4 | `.env` senza prefisso: `SHOP_URL` | Ciò che è uguale in ogni ambiente |

Quindi la shell batte i file e l'app web, e un valore per un ambiente batte un
valore per tutti. Ogni esecuzione registra il suo ambiente: la pagina
dell'esecuzione e il report del terminale dicono dove ha girato.

- Il valore viene messo in un passo solo nel momento in cui il passo viene
  eseguito. Non viene mai salvato nella scheda, e Claude non lo riceve mai:
  un passo viene compilato con `{{password}}` dentro, e ogni valore viene tolto
  da ciò che si chiede a Claude.
- I testi dei passi, i messaggi, il terminale, il file degli eventi e lo
  storico delle esecuzioni mostrano `••••••` al suo posto.
- Una scheda il cui segreto non ha valore non parte: l'esecuzione fallisce
  subito e nomina la variabile.
- Una variabile è mostrata così com'è. Un segreto è nascosto, e così una
  variabile che Dati di test marca come segreto, comunque la chiami la
  scheda.
- `uv run sentinel check` segnala una scheda le cui righe di dati hanno ancora
  una colonna con il nome di un segreto o di una variabile, e avvisa per uno
  che nessun passo usa.
- Screenshot e video mostrano ciò che mostra la pagina. Un campo password
  mostra puntini; un segreto digitato in un campo normale si può leggere lì.

### Variabili per ambiente

**Dati di test › Variabili** tiene valori nell'app web, un insieme per
ambiente. Scegliete un ambiente dall'elenco o digitate un nome vostro.

L'elenco è un'impostazione. Comincia con 21 ambienti comuni: Development,
Integration, QA, Regression, Staging, UAT, Acceptance, Validation, Pre-prod,
Release Candidate, Training, Demo, Sandbox, Performance, Chaos, Security,
Beta, Canary, Blue / Green, Mirror / Shadow e Production. Ogni nome è un
ambiente a sé; nessuno ne sostituisce un altro. Cambiate l'elenco con gli
ambienti del vostro progetto sotto **Impostazioni › Ambienti**, o in
`pyproject.toml`, che allora tutto il team condivide:

```toml
[tool.sentinel.variables]
environments = ["Development", "UAT", "Validation", "Production"]
```

L'elenco dice solo cosa viene offerto. Gli ambienti già aggiunti, e le loro
variabili, non vengono cambiati da esso.

**Variabili personali e permanenti.** Una variabile è personale finché non la
rendete permanente, come una scheda.

| | Salvata in | Nel repository | Chi ce l'ha |
|---|---|---|---|
| Variabile personale (predefinita) | `.sentinel/variables.json` | No | Voi |
| Variabile permanente | `cards/variables.yaml` | Sì | Chiunque abbia il progetto |

Attivate **Permanente** per ciò di cui tutto il team ha bisogno e che può
vedere, come l'indirizzo di ogni ambiente. Un segreto non può mai essere
permanente: starebbe in un file che finisce nel repository. Il vostro valore
con lo stesso nome prende il posto di uno permanente sul vostro computer,
senza cambiarlo per nessun altro.

**Importazione ed esportazione.** La scheda Variabili importa un file CSV e ne
esporta uno, così un insieme di variabili si può passare a un collega o tenere
come punto di partenza. Le colonne sono `environment`, `name`, `value`,
`secret` e `permanent`; le ultime due si possono omettere:

```csv
environment,name,value,secret,permanent
Staging,SHOP_URL,https://staging.example.org,no,yes
Staging,SHOP_PASSWORD,change-me,yes,no
```

Un'importazione aggiunge gli ambienti nuovi, sostituisce una variabile con lo
stesso nome, e dice quali righe ha lasciato fuori e perché. Una riga che sotto
`secret` non dice né yes né no è un segreto solo se lo dice il suo nome, come
`SHOP_PASSWORD`. Un'esportazione lascia vuoti i valori dei segreti a meno che
non li chiediate; un file che li contiene ha ogni password in chiaro.
**File di esempio** scarica un piccolo file in questo formato.

Un ambiente è quello predefinito: le esecuzioni leggono quello. Un altro si
può nominare per un'esecuzione:

```bash
uv run sentinel run --env UAT            # or: uv run pytest cards/ --sentinel-env UAT
SENTINEL_ENV=UAT uv run pytest cards/
```

Ogni variabile ha un nome, un valore e un interruttore **Segreto**. Un segreto
viene salvato cifrato (Fernet: AES con un HMAC), non viene più mostrato ed è
nascosto nelle esecuzioni. Una variabile che non è un segreto, come un
indirizzo, è mostrata così com'è.

Le variabili personali sono salvate in `.sentinel/variables.json`, che Git
ignora, quindi restano sul vostro computer. La chiave che apre i segreti è
tenuta in `~/.sentinel/keys/`, fuori dal progetto: una copia della cartella
del progetto non la porta con sé, e senza di essa un segreto va salvato di
nuovo. `SENTINEL_KEY` può contenere la chiave al posto del file. In CI,
impostate variabili d'ambiente con gli stessi nomi: vincono su ciò che è
salvato nell'app web.

## Dati di test

La pagina **Dati di test** ha due schede. **Variabili** tiene valori per
ambiente: vedi «Segreti e variabili». **Persona inventata** inventa una
persona per compilare moduli: nome e cognome, numero di telefono (con e senza
il prefisso del paese), indirizzo, città, codice postale, regione, indirizzo
e-mail, data di nascita, un UUID e un numero casuale della lunghezza scelta,
ognuno con un pulsante Copia. Nomi e indirizzi vengono dalla libreria Faker e
hanno l'aspetto di quelli del paese scelto; sono offerti 35 paesi, quelli per
cui Faker ha indirizzi e numeri di telefono propri. Gli indirizzi e-mail usano
`example.com`, un dominio riservato agli esempi, a meno che non ne diate uno
vostro. I numeri di telefono seguono lo schema del paese ma non sono
verificati su un vero piano di numerazione.
