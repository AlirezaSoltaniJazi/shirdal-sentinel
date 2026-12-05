# Schede Android

Fa parte della [documentazione di Sentinel in italiano](README.md).

Una scheda Android testa un'app su un telefono, un tablet o un emulatore. Si
scrive come una scheda web: gli stessi tipi di passo, le stesse verifiche,
passi in parole semplici che Claude compila una volta, e che vengono
rieseguiti senza IA.

```yaml
name: Search for a record
platform: android
app:
  id: com.example.shop          # the app's package name
steps:
- type: action
  text: search for blue
- type: assert
  text: the status says 3 records
- type: action
  text: open Blue Train
- type: assert
  text: the add to basket button is enabled
```

Nell'app web, scegliete **Android** nella pagina Schede e premete
**Nuova scheda**.

## Di cosa ha bisogno

- **Un dispositivo**: un emulatore dal Device Manager di Android Studio, o un
  telefono con il debug USB attivo. `adb devices` deve elencarlo.
- **[Appium](https://appium.io)** con il suo driver Android:
  `npm install -g appium`, poi `appium driver install uiautomator2`. Appium ha
  bisogno di Java e dell'SDK Android (`ANDROID_HOME`).

Sentinel parla da sé con Appium e non aggiunge alcun pacchetto Python per
questo. Quando Appium non è acceso, un'esecuzione lo avvia e poi lo ferma.
[Preparare un Mac per Android e iOS](setup-mac.md)
spiega come installare tutto, passo dopo passo.
`uv run sentinel health android` dice quali di questi sono a posto: vedi
[Controllo di salute delle piattaforme](setup-mac.md#platform-health-check).

**Impostazioni › Telefoni, tablet ed emulatori**, o `pyproject.toml`:

```toml
[tool.sentinel.mobile]
appium_url = "http://127.0.0.1:4723"
start_appium = true     # start Appium for a run when nothing answers there
device = ""             # a serial number from 'adb devices'; empty: the one connected
```

## L'app di una scheda

| `app` | Che cos'è |
|---|---|
| `id` | Il nome del pacchetto dell'app, come `com.example.shop`. L'esecuzione apre questa app prima del primo passo |
| `file` | Un file `.apk` da installare prima, come percorso dalla cartella del progetto. Vuoto: l'app è già sul dispositivo |
| `clear: true` | I dati dell'app vengono cancellati prima dell'esecuzione, così parte come dopo l'installazione |
| `device` | Il dispositivo su cui girare, per numero di serie. Vuoto: come dicono le impostazioni |

## Passi in un'app

| Passo | In un'app |
|---|---|
| Naviga | `open the app` riavvia da capo l'app della scheda. Con un link (`open shop://records/8`) l'app apre quel link; con un nome di pacchetto (`open com.android.settings`) quell'app passa in primo piano |
| Azione | `click` tocca, `fill` digita in un campo (e con `submit` preme Invio), `clear`, `check` e `uncheck` per un interruttore o una casella, `select`, `double_click`, `wait`, `wait_until`, e quelle qui sotto |
| Verifica | `visible`, `hidden`, `enabled`, `disabled`, `checked`, `unchecked`, `focused`, `text`, `each_text`, `count`, `value` e `attribute`. `url` confronta `package/activity`, la schermata in cui si trova l'app |

Azioni che solo un'app ha, offerte anche come azioni pronte:

| Opzioni | Cosa fa |
|---|---|
| `verb: press`, `value: back` | Preme un tasto del dispositivo: `back`, `home`, `enter`, `search`, `tab`, `delete`, `menu`, `recents` e le frecce |
| `verb: swipe`, `value: up` | Trascina un dito verso `up`, `down`, `left` o `right`. Verso l'alto mostra ciò che sta più in basso. Con un localizzatore, dentro quell'elenco |
| `verb: long_press` | Tiene un dito su un elemento |

**Scorrimento.** Un'app tiene solo la parte di un lungo elenco che è visibile.
Un passo il cui elemento non è sullo schermo scorre verso il basso, poi di
nuovo verso l'alto, cercandolo, prima di fallire. Un passo marcato `optional`
e una verifica di salto non lo fanno.

## Localizzatori in un'app

Le stesse strategie che su una pagina, lette da ciò che Android dice di una
vista:

| Strategia | Trova | Esempio |
|---|---|---|
| `test_id` | L'id della vista, con o senza il suo pacchetto | `{strategy: test_id, value: search_button}` |
| `label` | La sua descrizione del contenuto, che un lettore di schermo pronuncia | `{strategy: label, value: Open basket}` |
| `role` | Che cos'è (`button`, `textbox`, `text`, `heading`, `switch`, `checkbox`, `radio`, `img`, `combobox`, `slider`, `list`), con `name` come suo testo | `{strategy: role, value: button, name: Search}` |
| `text` | Il suo testo | `{strategy: text, value: Blue Train}` |
| `placeholder` | Il suggerimento di un campo vuoto | `{strategy: placeholder, value: Search records}` |
| `xpath` | Un percorso attraverso le viste, o condizioni sui loro attributi | `{strategy: xpath, value: "//*[contains(@text, 'Box')]"}` |

CSS, alt e title appartengono alle pagine web e in un'app non trovano nulla.
Quando Claude compila un passo, si prova prima l'id di una vista: resta quando
la formulazione cambia. Gli altri localizzatori sono tenuti come alternative,
come su una pagina.

## Una scheda su più piattaforme

Una richiesta passa per l'API in qualsiasi scheda, quindi una scheda Android
può preparare i suoi dati tramite l'API e verificare l'app, con i valori che il
passo API ha conservato. Un passo di una scheda web può nominare
`platform: android`, e l'esecuzione apre allora il browser e l'app.

```yaml
name: An order placed through the API shows in the app
platform: android
app: {id: com.example.shop}
start_url: https://shop.example      # where a request's path is added
steps:
- type: request
  text: POST /api/orders
  options:
    body: {record_id: 8}
    save: {record: body.record}
- type: action
  text: open my orders
- type: assert
  text: the order of {{record}} is listed
```

## L'app dimostrativa e la sua scheda di esempio

Sentinel include una piccola app Android, il Record Shop, come il sito
dimostrativo per le schede web. **Example: Record shop app (Android)** la
installa sul dispositivo collegato e gira su di essa: la scheda la indica come
`file: sentinel:record-shop.apk`. Il suo codice sorgente e lo script di build
sono in `demo_app/android/`.

## Dove non c'è un dispositivo

Una scheda Android o iOS che non trova Appium o un dispositivo non passa:
termina con un errore che dice cosa manca. La piattaforma di una scheda è un
marcatore di pytest, quindi una macchina senza dispositivo, come la maggior
parte delle macchine di CI, lascia fuori quelle schede:

```bash
uv run pytest cards -m "not android and not ios"
```

## Cosa le schede Android non fanno ancora

- Le analisi di accessibilità, le verifiche di localizzazione e i passi di
  estrazione funzionano solo in un browser, e `sentinel check` lo segnala.
- Una scheda libera funziona solo in un browser.
- Ciò che sta in una web view di un'app si vede solo per quanto Android lo
  descrive.
- Un emulatore viene avviato da un'esecuzione solo quando l'esecuzione lo
  nomina: vedi [Dispositivi](../devices.md).
