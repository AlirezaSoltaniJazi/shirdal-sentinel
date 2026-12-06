# Karty pro Android

Součást [dokumentace Sentinelu v češtině](README.md).

Karta pro Android testuje aplikaci na telefonu, tabletu nebo emulátoru. Píše
se jako webová karta: stejné druhy kroků, stejné kontroly, kroky v prostých
slovech, které Claude jednou zkompiluje a které se přehrávají bez AI.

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

Ve webové aplikaci zvolte na stránce Karty **Android** a stiskněte
**Nová karta**.

## Co potřebuje

- **Zařízení**: emulátor z Device Manageru v Android Studiu, nebo telefon se
  zapnutým laděním USB. `adb devices` ho musí vypsat.
- **[Appium](https://appium.io)** s jeho ovladačem pro Android:
  `npm install -g appium`, pak `appium driver install uiautomator2`. Appium
  potřebuje Javu a Android SDK (`ANDROID_HOME`).

Sentinel s Appiem mluví sám a nepřidává kvůli tomu žádný balíček Pythonu.
Když Appium neběží, běh ho spustí a potom ho zase zastaví.
[Příprava Macu pro Android a iOS](setup-mac.md)
prochází instalaci všeho krok za krokem.
`uv run sentinel health android` řekne, které z nich jsou na místě: viz
[Kontrola stavu platforem](setup-mac.md#platform-health-check).

**Nastavení › Telefony, tablety a emulátory**, nebo `pyproject.toml`:

```toml
[tool.sentinel.mobile]
appium_url = "http://127.0.0.1:4723"
start_appium = true     # start Appium for a run when nothing answers there
device = ""             # a serial number from 'adb devices'; empty: the one connected
```

## Aplikace karty

| `app` | Co to je |
|---|---|
| `id` | Název balíčku aplikace, například `com.example.shop`. Běh otevře tuto aplikaci před prvním krokem |
| `file` | Soubor `.apk`, který se nejprve nainstaluje, jako cesta ze složky projektu. Prázdné: aplikace už na zařízení je |
| `clear: true` | Data aplikace se před během smažou, takže začne jako po instalaci |
| `device` | Zařízení, na kterém běžet, podle sériového čísla. Prázdné: jak říká nastavení |

## Kroky v aplikaci

| Krok | V aplikaci |
|---|---|
| Navigovat | `open the app` spustí aplikaci karty znovu. S odkazem (`open shop://records/8`) aplikace otevře ten odkaz; s názvem balíčku (`open com.android.settings`) přijde ta aplikace do popředí |
| Akce | `click` klepne, `fill` píše do pole (a se `submit` stiskne Enter), `clear`, `check` a `uncheck` pro přepínač nebo zaškrtávací políčko, `select`, `double_click`, `wait`, `wait_until`, a ty níže |
| Kontrola | `visible`, `hidden`, `enabled`, `disabled`, `checked`, `unchecked`, `focused`, `text`, `each_text`, `count`, `value` a `attribute`. `url` porovnává `package/activity`, obrazovku, na které aplikace je |

Akce, které má jen aplikace, nabízené i jako hotové akce:

| Volby | Co dělá |
|---|---|
| `verb: press`, `value: back` | Stiskne klávesu zařízení: `back`, `home`, `enter`, `search`, `tab`, `delete`, `menu`, `recents` a šipky |
| `verb: swipe`, `value: up` | Táhne prstem `up`, `down`, `left` nebo `right`. Nahoru ukáže, co je níž. S lokátorem uvnitř toho seznamu |
| `verb: long_press` | Drží prst na prvku |

**Posouvání.** Aplikace drží z dlouhého seznamu jen tu část, která je vidět.
Krok, jehož prvek není na obrazovce, posune dolů a pak zase nahoru a hledá
ho, než selže. Krok označený `optional` a kontrola přeskočení to nedělají.

## Lokátory v aplikaci

Stejné strategie jako na stránce, čtené z toho, co Android o pohledu
říká:

| Strategie | Najde | Příklad |
|---|---|---|
| `test_id` | Id pohledu, s balíčkem nebo bez něj | `{strategy: test_id, value: search_button}` |
| `label` | Jeho popis obsahu, který čte čtečka obrazovky | `{strategy: label, value: Open basket}` |
| `role` | Co to je (`button`, `textbox`, `text`, `heading`, `switch`, `checkbox`, `radio`, `img`, `combobox`, `slider`, `list`), s `name` jako jeho textem | `{strategy: role, value: button, name: Search}` |
| `text` | Jeho text | `{strategy: text, value: Blue Train}` |
| `placeholder` | Nápověda prázdného pole | `{strategy: placeholder, value: Search records}` |
| `xpath` | Cesta přes pohledy, nebo podmínky na jejich atributy | `{strategy: xpath, value: "//*[contains(@text, 'Box')]"}` |

CSS, alt a title patří k webovým stránkám a v aplikaci nic nenajdou. Když
Claude kompiluje krok, zkouší se nejprve id pohledu: zůstává, když se změní
formulace. Ostatní lokátory se drží jako záložní, stejně jako na stránce.

## Jedna karta napříč platformami

Požadavek běží přes API v jakékoli kartě, takže karta pro Android může
připravit svá data přes API a zkontrolovat aplikaci s hodnotami, které si
krok API uchoval. Krok webové karty může uvést `platform: android` a běh pak
otevře prohlížeč i aplikaci.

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

## Ukázková aplikace a její ukázková karta

Sentinel přichází s malou aplikací pro Android, Record Shop, stejně jako s
ukázkovým webem pro webové karty. **Example: Record shop app (Android)** ji
nainstaluje na připojené zařízení a běží proti ní: karta ji uvádí jako
`file: sentinel:record-shop.apk`. Její zdrojový kód a sestavovací skript jsou
v `demo_app/android/`.

## Kde žádné zařízení není

Karta pro Android nebo iOS, která nenajde Appium nebo zařízení, neprojde:
skončí chybou, která řekne, co chybí. Platforma karty je značka pytestu, takže
stroj bez zařízení, jako většina strojů CI, tyto karty vynechá:

```bash
uv run pytest cards -m "not android and not ios"
```

## Co karty pro Android zatím nedělají

- Kontroly přístupnosti, kontroly lokalizace a kroky extrakce fungují jen v
  prohlížeči, a `sentinel check` to říká.
- Volná karta funguje jen v prohlížeči.
- Co je ve webovém pohledu aplikace, je vidět jen do té míry, do jaké to
  Android popisuje.
- Emulátor spustí běh jen tehdy, když ho běh uvádí: viz
  [Zařízení](../devices.md).
