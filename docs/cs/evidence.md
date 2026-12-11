# Důkazy: snímky obrazovky, video a záznamy

Součást [dokumentace Sentinelu v češtině](README.md).

Nastavují se na stránce Nastavení (nebo v `[tool.sentinel.capture]`):

- **Snímky obrazovky:** jen když krok selže (výchozí), nebo po každém
  kroku.
- **Video:** nahrávat každý běh: prohlížeč webové karty jako `video.webm`,
  obrazovku zařízení karty pro Android nebo iOS jako `device.mp4`.

Karta může o videu rozhodnout sama: **Nahrávání videa** v jejím nastavení je
**Jako v Nastavení**, **Vždy nahrávat** nebo **Nikdy nenahrávat**
(`session: {video: true}` nebo `false` v souboru). Použijte to k nahrání jedné
karty bez nahrávání všech, nebo k vynechání karty z nahrávek.

Obojí se zobrazuje na stránce běhu a ukládá se do `.sentinel/runs/<run id>/`.

**Video zařízení** se pořizuje tím, co systémy přinášejí: nahrávačem obrazovky
zařízení s Androidem, dostupným přes `adb`, a nahrávačem Xcode pro simulátor.
Nic se kvůli tomu neinstaluje.

- Nahrávač Androidu ukončí soubor po třech minutách, takže delší běh přijde po
  částech, `device.mp4`, `device-2.mp4` a tak dále, každá zobrazená na stránce
  běhu. Část zůstává na zařízení, zatímco běh pokračuje, a poté se z něj
  odstraní.
- Karta, která používá prohlížeč i zařízení, dostane obě videa.
- Nahrávač Xcode zapíše obrázek jen tehdy, když se obrazovka změní. Poslední
  obrázek videa ze simulátoru se proto podrží až do konce běhu: běh na
  obrazovce, která se nikdy nezmění, si ponechá video dlouhé jako běh, z toho
  jediného obrázku.
- Obrazovka skutečného iPhonu se zatím nenahrává. Když video nejde pořídit,
  běh pokračuje a jeho poslední řádky řeknou proč.
- Video ukazuje, co ukazovala obrazovka: tajemství napsané do pole, které ho
  neskrývá, se v něm dá přečíst.

Vyzkoušeno zde na emulátoru Android 16 a simulátoru iOS 26.5 s ukázkovými
kartami: obě videa se uložila a přehrávají se na stránce běhu. Nevyzkoušeno:
skutečný telefon a běh delší než tři minuty, který je testován jen s náhradním
nahrávačem.

<a id="logs-of-a-run"></a>

## Záznamy běhu

Běh může uchovat, co se žádalo od internetu a co se zaznamenalo, zatímco jeho
karta běžela. Každý je soubor v `.sentinel/runs/<run id>/`, odkazovaný ze
stránky běhu, s hodnotami tajemství karty zapsanými jako tečky.

| Co | Pro | Soubor | Nastavení |
|---|---|---|---|
| Síťový záznam prohlížeče | Webové karty | `browser.har` | `network_log` |
| Konzole prohlížeče | Webové karty | `console.log` | `console_log` |
| Síťový záznam zařízení | Karty pro Android | `network.har` | `network_log` |
| Záznam aplikace | Karty pro Android a iOS | `device.log` | `device_log` |

```toml
[tool.sentinel.capture]
network_log = true     # off unless set
console_log = true     # off unless set
device_log = false     # on unless set
```

- **Síťový záznam prohlížeče** obsahuje každý požadavek relace s tím, co bylo
  odesláno a odpovězeno: soubor HAR, který otevírají prohlížeče a nástroje pro
  API. Prohlížeč ho zapisuje sám, takže se nic neinstaluje a mezi tím není
  žádná proxy. Obsah, který není text, jako obrázek, se zaznamená, ale
  neuloží, a obsah se ukládá až do 64 000 znaků.
- **Konzole** obsahuje, co do ní stránky zapsaly, se závažností každého řádku
  a místem ve skriptu, odkud přišel, a chyby skriptů, které nikdo nezachytil.
  Běh, jehož stránky nic nezapsaly, neuloží žádný soubor.
- Karta kontrolovaná ve více jazycích otevře prohlížeč pro každý: uloží jeden
  soubor každého druhu na jazyk, například `browser-de-DE.har`.
- Síťový záznam zařízení s Androidem a záznam aplikace jsou popsány v
  [Zařízení](devices.md).
- Běh pro iOS síťový záznam neukládá. Simulátor používá síť samotného Macu,
  takže číst ji by znamenalo nastavit proxy Macu, a Sentinel nastavení Macu
  nechává být. Stránka [Síťový záznam](devices.md#network-log) popisuje, jak
  simulátor číst ručně.

**Volba pro jeden běh.** **Uchovat** vedle tlačítek pro spuštění karty říká,
co další běh uchová: video, síťový záznam, konzoli, záznam aplikace. Začíná na
**Jak říká Nastavení a karta**; vypněte to, abyste mohli vybrat. Volba je
vaše, platí i pro další běhy a má přednost před tím, co říká Nastavení a
karta. Z příkazové řádky:

```bash
uv run sentinel run my-card --keep video,network,console
uv run sentinel run --keep none          # keep nothing, whatever the settings say
```

Vyzkoušeno zde v Chromu a Chromiu s ukázkovým webem: požadavky s obsahem a
řádek z konzole se uložily, tajemství bylo zapsáno jako tečky a volba vedle
**Spustit** se dostala k běhu.
