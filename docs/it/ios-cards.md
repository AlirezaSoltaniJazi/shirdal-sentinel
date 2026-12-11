# Schede iOS

Parte della [documentazione di Sentinel in italiano](README.md).

Una scheda iOS testa un'app su un simulatore di iPhone. Si scrive come una
scheda Android, e come una scheda web: gli stessi tipi di passo e controlli,
passi in parole semplici che Claude compila una volta, e riproduzioni senza IA.

```yaml
name: Search for a record
platform: ios
app:
  id: com.example.shop          # the app's bundle id
steps:
- type: action
  text: search for blue
- type: assert
  text: the status says 3 records
- type: action
  text: open Blue Train
- type: action
  text: go back
```

## Cosa le serve

- **Un Mac con Xcode**, e **un simulatore in funzione**: avviane uno da Xcode
  (Open Developer Tool › Simulator), o con `xcrun simctl boot "iPhone 17"`.
- **[Appium](https://appium.io)** con il suo driver iOS:
  `npm install -g appium`, poi `appium driver install xcuitest`.

`uv run sentinel health ios` dice quali di questi sono a posto: vedi
[Controllo di salute delle piattaforme](setup-mac.md#platform-health-check).
Installarli passo per passo:
[Preparare un Mac per Android e iOS](setup-mac.md).

Un'esecuzione usa il simulatore in funzione, o avvia quello che nomina (vedi
[Dispositivi](devices.md)), senza la sua finestra. La prima esecuzione su un
simulatore richiede qualche minuto: Appium costruisce l'app di supporto che lo
pilota. Le esecuzioni successive partono in pochi secondi.

```toml
[tool.sentinel.mobile]
ios_device = ""    # the id of a simulator, from 'xcrun simctl list devices'; empty: the one running
```

## Cosa cambia rispetto ad Android

| | Su iOS |
|---|---|
| `app.id` | Il bundle id dell'app |
| `app.file` | Una cartella `.app` costruita per il simulatore, o un `.zip` o `.ipa` di essa |
| `app.clear` | Con `app.file`, l'app viene rimossa e installata di nuovo, su un simulatore e su un iPhone. Senza, viene cancellato ciò che l'app ha conservato: solo su un simulatore. Ciò che l'app ha messo nel portachiavi resta in entrambi i casi |
| `app.device` | L'id di un simulatore |
| Tasti (`verb: press`) | `enter`, `home` e `back`. Un iPhone non ha il tasto Indietro: `back` tocca il pulsante indietro dello schermo, e fallisce su uno schermo che non ce l'ha |
| `verb: select` | Gira anche una rotella di selezione fino alla riga che mostra il valore, scritto come lo mostra la rotella. Il passo punta alla rotella, per esempio `(//XCUIElementTypePickerWheel)[2]` per la seconda rotella di una data, o al campo che la apre. Anche `verb: fill` su una rotella la gira |
| `verb: type`, `verb: fill` | Il testo va nel campo che prende la tastiera quando l'elemento viene toccato. Quando iOS non indica alcun campo, come per un codice digitato in caselle, va all'elemento trovato dal passo |
| `verb: scroll_to`, `value: bottom` | Scorre la pagina a colpi finché non si muove più, per due minuti al massimo |
| Controllo `url` | Confronta `bundle id/title of the screen` |

I localizzatori leggono quello che iOS dice di una vista:

| Strategia | Corrisponde a |
|---|---|
| `test_id` | L'identificatore di accessibilità della vista |
| `label` | La sua etichetta di accessibilità, che VoiceOver pronuncia |
| `role` | Cos'è (`button`, `link`, `textbox`, `text`, `heading`, `switch`, `img`, `slider`, `combobox`, `list`, `dialog`), con `name` il suo testo |
| `text` | La sua etichetta; per un campo, ciò che contiene |
| `placeholder` | Il segnaposto di un campo vuoto |
| `xpath` | Un percorso attraverso le viste, come `//XCUIElementTypeButton[@name='buy']` |

Scorrere col dito, le pressioni lunghe, lo scorrimento fino a un elemento più
in basso e l'uso dell'API nella stessa scheda funzionano come su Android.

## L'app demo e la sua scheda di esempio

L'app demo Record Shop c'è anche per iOS. **Example: Record shop app (iOS)** la
installa sul simulatore in funzione (`file: sentinel:record-shop-ios.zip`) ed
esegue gli stessi passi dell'esempio Android. Il suo codice sorgente e lo
script di build sono in `demo_app/ios/`.

## Cosa le schede iOS non fanno ancora

- Si può scegliere un iPhone vero e un'esecuzione firma per il tuo team Apple
  (vedi [Dispositivi reali](devices.md#real-devices)), ma non c'era un iPhone
  vero a portata di mano per provarlo: le schede iOS sono state costruite e
  testate su simulatori.
- Un simulatore viene avviato da un'esecuzione solo quando l'esecuzione lo
  nomina: vedi [Dispositivi](devices.md).
- Come su Android: niente scansioni di accessibilità, controlli di
  localizzazione, passi di estrazione, schede libere.
