# Zařízení

Součást [dokumentace Sentinelu v češtině](README.md).

Stránka **Zařízení** uvádí, na čem mohou karty pro Android a iOS běžet: každý
emulátor Androidu a simulátor iOS tohoto počítače a připojené telefony s
Androidem. U každého je vidět verze systému a zda běží, běžící první.

Android a iOS mají každý svou záložku a stránka otevře tu, která byla
naposledy otevřená.

- **Spustit** zapne zařízení s jeho oknem; šipka vedle ho spustí bez okna.
  **Zastavit** ho vypne. Stránka zařízení sleduje, dokud startuje.
- **Používat pro běhy** nechá běhy dané platformy používat toto zařízení. Ukládá
  se jako `device` (Android) nebo `ios_device` (iOS) pod
  `[tool.sentinel.mobile]`: emulátor podle názvu, simulátor podle id. Karta může
  stejným způsobem jmenovat vlastní zařízení v **Nastavení karty**.
- **Běh spustí zařízení, které jmenuje**, když je vypnuté, počká, až může přijmout
  aplikaci, a nechá ho běžet. Bez jmenovaného zařízení běh použije to, které
  běží.

Totéž z příkazové řádky:

```bash
uv run sentinel devices                           # list them
uv run sentinel devices start Pixel_9             # by name, or by the id in the list
uv run sentinel devices start "iPhone 17" --no-window
uv run sentinel devices stop Pixel_9
```

## Více zařízení najednou

Jeden běh může používat více zařízení nebo více prohlížečů současně. Stránka **Rozdělení testů**, v nabídce pod **Spustit**, vezme zařízení a prohlížeče, karty (žádná nevybraná: všechny) a způsob, jak je spustit:

| Způsob | Co dělá |
|---|---|
| **Postupně** | Každá karta na každém zařízení, jedno zařízení po druhém |
| **Souběžně** | Každá karta na každém zařízení, všechna zařízení najednou |
| **Rozdělit** | Karty rozdělené mezi zařízení, takže každá karta běží jednou |

**Rozdělit** dá nejdelší kartu zařízení, které se uvolní první, pak další nejdelší, dokud nezbude žádná karta. Jak dlouho karta trvá, určuje **Vážit karty podle**: její **Poslední doby běhu** (medián jejích posledních pěti běhů; karta, která nikdy neběžela, se váží podle kroků), její **Kroky**, nebo **Každá stejně**. Pět karet o 10, 10, 10, 9 a 9 minutách trvá na dvou zařízeních 28 minut místo 48 na jednom. **Ukázat plán** řekne, které zařízení by spustilo kterou kartu a jak dlouho by běh měl trvat, a nic nespustí.

Karta běží jen na zařízeních nebo prohlížečích své platformy. Karty platformy, ze které nic nevyberete, se vynechají a plán je jmenuje. Karty API žádné zařízení nepotřebují: vyberte **API**, nebo zadejte `--on api`, a poběží jednou. Každé zařízení má vlastní porty Appia a spouští karty samo, i když karta jmenuje jiné zařízení.

Vlastní stránka karty spustí tuto jednu kartu stejně. Šipka vedle **Spustit** nabízí **Na více zařízeních nebo prohlížečích…**: vyberte zařízení nebo prohlížeče platformy karty, pak **Postupně** nebo **Souběžně**. Spustí kartu tak, jak je uložená, proto ji nejprve zkompilujte.

Totéž z příkazové řádky, s `--on` jednou pro každé zařízení nebo prohlížeč:

```bash
uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread
uv run sentinel run --on chromium --on firefox --on webkit
uv run sentinel run --on chromium --on api
uv run sentinel run --on "iPhone 17" --on "iPhone 16" --mode sequential
uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread --balance steps --plan
```

`--mode parallel` je výchozí.

<a id="real-devices"></a>

## Skutečná zařízení

Skutečné telefony jsou na stránce Zařízení také, před emulátory a simulátory, s
tím, jak je každý dostupný (kabelem nebo přes síť), a pokud není připraven, co mu
ještě chybí.

**Telefon s Androidem kabelem.** Zapněte na telefonu Možnosti pro vývojáře a
Ladění USB a připojte ho. Telefon se zeptá, zda má tento počítač povolit: dokud
neřeknete ano, stránka ho ukazuje jako *Potřebuje potvrzení na zařízení*.

**Telefon s Androidem přes síť.** Na stránce otevřete **Připojit telefon s
Androidem přes síť**. Oba musí být ve stejné síti.

1. Na telefonu: Nastavení › Možnosti pro vývojáře › Bezdrátové ladění, zapnuto.
2. Telefon, který k tomuto počítači nikdy nebyl připojen, se nejdřív spáruje:
   klepněte na telefonu na *Spárovat zařízení pomocí párovacího kódu* a zadejte
   stránce adresu a šest číslic, které ukáže.
3. Připojte se k adrese, kterou telefon ukazuje nahoře v Bezdrátovém ladění.

Telefony, které se v síti nabízejí, jsou uvedeny s tlačítkem **Připojit**.
Telefon připojený kabelem může také pokračovat přes Wi-Fi bez párování: stiskněte
**Používat přes Wi-Fi** v jeho řádku a pak kabel odpojte. **Odpojit** pustí
telefon v síti.

```bash
uv run sentinel devices pair 192.168.1.23:37199 --code 123456
uv run sentinel devices connect 192.168.1.23:41851
uv run sentinel devices disconnect 192.168.1.23:41851
```

**Skutečný iPhone nebo iPad** se objeví v seznamu, jakmile je připojen a důvěřuje
tomuto počítači; **Spárovat** odpoví telefonu, který se zeptal. Aby na něm mohla
běžet karta, potřebuje zapnutý Režim pro vývojáře (Nastavení › Soukromí a
zabezpečení na telefonu) a váš vývojářský tým u Applu, který podepíše pomocnou
aplikaci, jež ho ovládá:

```toml
[tool.sentinel.mobile]
ios_team = "ABCDE12345"    # the ten-character id of your team at Apple
```

Bez jmenovaného zařízení použije běh pro iOS běžící simulátor, a pokud žádný
neběží, iPhone, který je připraven.

Skutečné zařízení se ze stránky nespouští ani nezastavuje. Běh, který jmenuje
zařízení, jež není připraveno, skončí s tím, co mu ještě chybí.

## Záznamy zařízení

Zařízení zapisuje, co dělá ono a jeho aplikace: logcat na Androidu, systémový
záznam na iOS. Stiskněte tlačítko záznamu v řádku běžícího zařízení na stránce
Zařízení a čtěte ho živě.

- **Aplikace** ukazuje jen to, co napsala jedna aplikace: její balíček na
  Androidu, její název na iOS. Seznam nabízí aplikace nainstalované v zařízení.
- **Takto závažné nebo víc** skryje, co je pod určitou úrovní: verbose, debug,
  info, warning, error, fatal.
- **Slova** ponechá řádky, které obsahují každé napsané slovo.
- **Pozastavit** podrží stránku na místě, zatímco se záznam dál čte;
  **Vymazat** stránku vyprázdní; **Uložit** vám dá zobrazené řádky jako soubor.

Totéž v terminálu, až do Ctrl-C:

```bash
uv run sentinel logs                                  # the one device that is running
uv run sentinel logs "Pixel 9" --app com.example.shop --level warning
uv run sentinel logs --grep "sign in" --save signin.log --seconds 30
```

**Běh si ponechá záznam své aplikace.** Zatímco běží karta pro Android nebo iOS,
uchová se s během to, co zařízení napsalo o aplikaci karty, a stránka běhu na to
odkazuje jako na **Záznam zařízení pro aplikaci**. Obsahuje vlastní řádky aplikace
a chyby, které aplikaci jmenují, třeba pád. Uvnitř aplikace pro iOS píšou vlastní
části Applu tisíce řádků za minutu: z nich se ponechávají jen varování a chyby.
Hodnoty tajemství karty se zapisují jako tečky. Vypnete to v **Nastavení ›
Důkazy**, nebo:

```toml
[tool.sentinel.capture]
device_log = false
```

Záznam simulátoru se čte pomocí Xcode a záznam zařízení s Androidem pomocí `adb`.
Záznam skutečného iPhonu se čte pomocí `idevicesyslog`
(`brew install libimobiledevice`), což se nepodařilo vyzkoušet, protože nebyl po
ruce žádný skutečný iPhone.

<a id="network-log"></a>

## Síťový protokol

Co zařízení žádá od internetu a co se vrací: každý požadavek s adresou, hlavičkami
a tělem a odpověď na něj. Na stránce Zařízení stiskněte **Síťový protokol**.

Proxy na tomto počítači stojí mezi zařízením a internetem a čte, co prochází.
Proxy je [mitmproxy](https://mitmproxy.org), který Sentinel spouští jako
samostatný program. Nainstalujte ho jednou, jedním z těchto způsobů:

```bash
uv add "shirdal-sentinel[network]"      # beside Sentinel
brew install mitmproxy                  # or for the whole computer
```

Na zařízení se mění dvě věci a stránka obě zase odebere:

1. **Jeho nastavení proxy**, aby jeho požadavky šly přes proxy.
2. **Jeden certifikát, kterému důvěřuje**, aby se daly číst i zabezpečené
   požadavky (HTTPS). Bez něj se požadavky přesto zobrazí, jako „nepřečtené“, se
   serverem, na který šly. Certifikát je vlastní certifikát Sentinelu, vytvořený
   jednou pro každou osobu pod `~/.sentinel/proxy`; jeho soukromý klíč tento
   počítač nikdy neopustí.

| Zařízení | Nastavení proxy | Certifikát |
| --- | --- | --- |
| Emulátor Androidu bez Obchodu Play | **Číst jeho síť** | **Důvěřovat certifikátu**: pro všechny aplikace, do restartu |
| Emulátor Androidu s Obchodem Play | **Číst jeho síť** | Nainstalován ručně na jeho obrazovce; stránka otevře správné místo |
| Telefon s Androidem, kabelem nebo přes Wi-Fi | **Číst jeho síť** | Nainstalován ručně na jeho obrazovce |
| Simulátor iOS | Ručně: používá nastavení proxy Macu | **Důvěřovat certifikátu** |
| iPhone | Ručně, v jeho nastavení Wi-Fi | Ručně, z `http://mitm.it` |

Kde se krok dělá ručně, stránka uvádí, na co klepnout. Čtyři věci, které je dobré
vědět:

- **Certifikát nainstalovaný ručně na Androidu** čtou jen aplikace sestavené tak,
  aby takovým certifikátům důvěřovaly. Ladicí sestavení většinou jsou a Chrome
  také. Emulátor bez Obchodu Play toto omezení nemá, protože certifikát se dostane
  mezi certifikáty samotného systému.
- **Chrome čte jen ručně nainstalovaný certifikát**, na každém zařízení: přináší
  si vlastní seznam autorit a na systémový se nedívá. Chcete-li číst Chrome na
  emulátoru bez Obchodu Play, zvolte v nabídce vedle tlačítka certifikátu také
  **Nainstalovat ručně**. Obojí může být současně.
- **Aplikace, která si certifikát připíná**, odmítne certifikát proxy, ať
  zařízení důvěřuje čemukoli. Její požadavky zůstanou „nepřečtené“.
- **Simulátor iOS nemá vlastní síť.** Používá síť Macu, takže jeho čtení znamená
  nastavit proxy Macu, a pak přes proxy jde i všechno, co žádá Mac. Sentinel
  nastavení Macu nemění.

Zastavení proxy, nebo Sentinelu, pustí každé zařízení, které na ni ukazovalo.
Zařízení, které stále jmenuje proxy, jež už neexistuje, nemá internet: stránka ho
ukazuje s **Odebrat proxy**.

Na stránce:

- **Server**, **Metoda**, **Odpověď** a **Slova** zužují seznam. Slova se hledají
  v adrese a v tom, co bylo odesláno a zodpovězeno.
- Stiskněte řádek pro celou výměnu: hlavičky a těla, JSON přehledně rozložený.
- **Pozastavit**, **Vymazat** a **Uložit**, které vám dá soubor HAR: otevřou ho
  prohlížeče i nástroje pro API.
- **Další zařízení v této síti** dovolí jakémukoli zařízení v síti používat proxy,
  což iPhone potřebuje. Vypnuté to mohou jen tento počítač a zařízení, která
  spouští.

Totéž v terminálu, až do Ctrl-C. Na konci se zařízení pustí:

```bash
uv run sentinel network "Pixel 9"                       # read this device
uv run sentinel network "Pixel 9" --trust               # and make it trust the certificate first
uv run sentinel network "Pixel 9" --host api.example.com --failed --save failed.har
uv run sentinel network                                 # the proxy alone, for a device set by hand
uv run sentinel network "Pixel 9" --untrust             # take the trust away again
uv run sentinel network "Pixel 9" --trust --by-hand     # on the device's own screen: what Chrome needs
```

**Běh si může ponechat síťový protokol svého zařízení.** Zapněte to v **Nastavení
› Důkazy**, zvolte to pro jeden běh pomocí **Ponechat** vedle tlačítek Spustit
(viz [Záznamy běhu](evidence.md#logs-of-a-run)), nebo:

```toml
[tool.sentinel.capture]
network_log = true
```

Zatímco běží karta pro Android, zařízení se nasměruje na vlastní proxy běhu a
potom zase od ní, a stránka běhu odkazuje na **Síťový protokol** jako soubor HAR.
Hodnoty tajemství karty se zapisují jako tečky. Zařízení, které už proxy používá,
se nechá, jak je, a když protokol nelze ponechat, běh pokračuje a jeho závěrečné
řádky řeknou proč. Zabezpečené požadavky se čtou, když zařízení důvěřuje
certifikátu, což připraví stránka Síťový protokol. Těla se uchovávají do 64 000
znaků; obrázky a jiný obsah, který není text, se poznamenají, ale neuchovají.

Proxy naslouchá na portu 8899. Jiný port:

```toml
[tool.sentinel.proxy]
port = 8900
```

Vyzkoušeno zde na emulátorech Android 12 a Android 15 bez Obchodu Play (proxy,
certifikát mezi systémovými, přečtené HTTPS aplikace, obojí zase odebráno; na
Androidu 15 také ručně nainstalovaný certifikát a s ním přečtený Chrome) a na
simulátoru iOS 26.5 (certifikát přidán a odebrán, ověřeno zabezpečeným požadavkem
přes proxy). Nevyzkoušeno: skutečný telefon; skutečný iPhone.

## Data aplikací

Co si aplikace uchovává ve svém zařízení: své databáze, předvolby a další soubory.
Stiskněte tlačítko dat v řádku běžícího zařízení na stránce Zařízení, vyberte
aplikaci a její soubory se vypíšou: nejdřív databáze, pak předvolby, pak zbytek.

- **Databáze** (SQLite, které používají i Room a Core Data) ukazuje své tabulky,
  každou s počtem řádků. Stiskněte tabulku a uvidíte, co obsahuje, nebo napište
  vlastní dotaz v SQL a stiskněte **Spustit** (Ctrl+Enter). **Uložit řádky** vám
  dá odpověď jako CSV.
- **Předvolby** se zobrazují jako názvy a hodnoty: SharedPreferences na Androidu,
  výchozí hodnoty aplikace na iOS.
- **Jakýkoli jiný soubor** se zobrazí jako text, když je to text. **Stáhnout**
  vám dá kopii jakéhokoli souboru.
- **Podívat se znovu** znovu zkopíruje otevřený soubor a spustí stejný dotaz;
  **Sledovat dál** to dělá každých pět sekund, takže vidíte, co aplikace zapisuje,
  zatímco ji používáte.

Čte se jen kopie. Soubor se zkopíruje do tohoto počítače spolu s tím, co databáze
zapsala a ještě nepřenesla do samotného souboru, a kopie se zahodí, když se
stránka zavře. Odsud se na zařízení nic nemění: dotaz, který by databázi změnil,
je odmítnut. Načte se prvních 500 řádků odpovědi a dotaz, který trvá déle než osm
sekund, se ukončí.

Které aplikace lze číst, závisí na zařízení:

| Zařízení | Které aplikace |
| --- | --- |
| Emulátor Androidu bez Obchodu Play | Všechny aplikace: zařízení dává root |
| Jakékoli jiné zařízení s Androidem | Aplikace sestavené pro ladění (ladicí sestavení), čtené jako aplikace |
| Simulátor iOS | Všechny aplikace: jejich složka je na tomto počítači |
| iPhone | Zatím žádné |

Totéž v terminálu:

```bash
uv run sentinel appdata "Pixel 9"                                   # the apps on it
uv run sentinel appdata "Pixel 9" --app com.example.shop            # the app's files
uv run sentinel appdata --app com.example.shop --file shop.db       # a database's tables
uv run sentinel appdata --app com.example.shop --file shop.db \
    --query "SELECT title, added_at FROM basket ORDER BY added_at"  # add --csv for CSV
uv run sentinel appdata --app com.example.shop --file shop.db --save shop.db
```

Ukázkové aplikace Record Shop si uchovávají něco k prohlížení: své desky a košík v
databázi (`shop.db` na Androidu, `shop.sqlite` na iOS) a poslední hledání ve svých
předvolbách. Aplikace pro Android je ladicí sestavení.

Vyzkoušeno zde na emulátorech Android 12 a Android 15 (ukázková aplikace čtená
jako aplikace sama, data Chromu čtená jako root) a na simulátoru iOS 26.5.
Nevyzkoušeno: skutečný telefon. Co se nečte: šifrovaná databáze, například
uchovávaná pomocí SQLCipher, a úložiště web view na Androidu, které není SQLite.

## Inspector

Tlačítko Inspector v řádku běžícího zařízení ukáže jeho obrazovku jako obrázek:
stiskněte prvek a získáte jeho lokátory, přidáte ho do karty jako krok nebo
nahrajete průchod. Má vlastní stránku: [Inspector](inspector.md).

## Co stránka potřebuje

Stránka čte nástroje, které si systémy přinášejí samy: `adb` a `emulator` z
Android SDK (nalezené přes `ANDROID_HOME`, nebo na obvyklém místě) a
`xcrun simctl` z Xcode. Bez některého z nich tato polovina stránky řekne, co
nainstalovat, a [kontrola stavu platforem](setup-mac.md#platform-health-check) na
stránce Systém projde vše, co platforma potřebuje. Emulátory se vytvářejí v
Android Studiu (Device Manager) a simulátory se instalují v Xcode (Settings ›
Components).

Emulátor, který se právě spustil, může přes aplikaci ukázat vlastní okno Androidu
„System UI isn't responding“. Běh na něm stiskne **Wait**. Okno, které říká, že
testovaná aplikace neodpovídá, se nechá být: to je zjištění.
