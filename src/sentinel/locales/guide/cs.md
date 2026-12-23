## Začněte zde {#start-here}

**Karta** je testovací případ: seznam kroků, které prohlížeč provede v pořadí.
Karta projde, když každý krok udělal, co měl.

Kartu lze vytvořit třemi způsoby. Všechny tři skončí stejně, seznamem kroků,
který můžete číst, upravovat a spouštět.

| Způsob | Co uděláte | Vhodné pro |
|---|---|---|
| Napsat kroky | Přidáváte kroky jeden po druhém a jednoduchými slovy řeknete, co každý dělá | Plnou kontrolu |
| Popsat ji | Napíšete celý test jako krátký text; Claude z něj odvodí kroky | Rychlý první návrh |
| Nahrát ji | Postup provedete sami v prohlížeči nebo na zařízení; z každého kliknutí nebo klepnutí se stane krok | Dlouhé postupy, bez AI |

Kartu vytvoříte tlačítkem **Nová karta** nebo **Nahrát postup** na stránce
Karty.

Claude se použije jen tehdy, když je krok nový nebo upravený. Jednou se podívá
na stránku, najde prvek, který krok myslí, a uloží ho do karty. Potom se karta
přehrává bez Claude, takže běhy jsou rychlé a nic nestojí.

### Platformy

Stránka Karty má oddíl pro každou platformu: **Web**, **API**, **Android** a
**iOS**. Webové karty testují stránky v prohlížeči. Karty API volají server za
aplikací: viz **Karty API** níže. Karty Android testují aplikaci na telefonu
nebo emulátoru a karty iOS na simulátoru iPhonu: viz **Karty Android** a
**Karty iOS** níže. **Nová karta** se zeptá, pro jakou platformu nová karta je.

## Kroky {#steps}

Každý krok má typ. Typ určuje, co krok umí a zda potřebuje Claude.

| Typ | Co dělá | Příklad | Používá Claude |
|---|---|---|---|
| Přejít | Otevře adresu | `open example.com/login` | Nikdy |
| Akce | Klikne, napíše, vybere, zaškrtne, stiskne klávesu, počká | `click Sign in` | Jednou |
| Kontrola | Zkontroluje něco na stránce | `the title contains Welcome` | Jednou |
| Přístupnost | Prohledá stránku kvůli problémům s přístupností | `page meets WCAG 2.2 AA` | Nikdy |
| Vytáhnout | Uloží tabulku, seznam nebo formulář do souboru | `save every order to orders.csv` | Jednou |
| Požadavek | Zavolá API serveru | `GET /api/orders` | Nikdy |

Krok je jeden pokyn. „Přihlas se jako admin" jsou tři kroky: napsat jméno,
napsat heslo, kliknout na tlačítko.

Krok s nápisem **Potřebuje kompilaci** je nový nebo upravený: stiskněte
**Compile & run** a Claude ho zkompiluje. Krok s nápisem **Zkompilováno** se
přehraje tak, jak je.

V **Podrobnostech** můžete kroku sami dát jeho lokátor, jako volby. Takový krok
nikdy nepoužívá Claude. Nahrané karty se píší tímto způsobem.

### Uložené prvky

Lokátor, který sdílí mnoho kroků, se uloží jednou, pod názvem. **Lokátory ›
Uložené prvky** je knihovna: prvek má lokátor pro **Web**, **Android** a
**iOS**, nebo **Společné** pro každou platformu, která nemá vlastní. Přidejte
ho tam, nebo pomocí **Uložit jako prvek** u prvku vybraného v Inspectoru. Krok
ho použije ve svých volbách jako `element: its_name` a nikdy nepoužívá Claude.
Tytéž kroky pak běží na každé platformě, a když se prvek v knihovně změní, všechny
kroky, které ho jmenují, se změní s ním.

**Lokátory › Rychlost** ukazuje, jak dlouho každému kroku trvalo najít jeho
prvek v minulých bězích: obvyklý čas, nejpomalejší a lokátor, který ho našel,
s nejpomalejším krokem nahoře. Čas zahrnuje čekání na stránku, která se ještě
načítá.

### Inspector

Chcete-li najít lokátor, aniž ho píšete, stiskněte **Inspector** na stránce
Karty. Zvolte **Prohlížeč**, napište adresu a stiskněte **Otevřít**: stránka se
zobrazí jako obrázek. Klepněte v něm na prvek a uvidíte, co to je, a lokátory,
které najdou jej a nic jiného. Klepnutí na část tlačítka, odkazu nebo pole
vybere tento ovládací prvek, který nese testovací id. **Přidat do karty** z něj
udělá krok (kliknutí, napsaný text nebo kontrolu) v kartě, kterou zvolíte, nebo
v nové, která nejdřív otevře stránku.
**Klikněte na stránku**, šipky a psaní procházejí web z obrázku; **Relace
prohlížeče** otevře stránku s uloženým profilem, přihlášenou. **Změřit je**
vyzkouší každý lokátor vybraného prvku a ukáže, jak dlouho hledání trvalo.
Tatáž stránka se dívá na obrazovku zařízení s Androidem nebo simulátoru iOS.
**Pořídit snímek obrazovky** a **Začít nahrávat** uloží stránku nebo obrazovku
do knihovny Záznamy obrazovky; skutečný iPhone se zachytává jen takto.

### Akce se samotným prohlížečem

Některé akce se netýkají prvku: znovu načíst stránku, tvrdé znovunačtení (bez
mezipaměti prohlížeče), smazat cookies, změnit připojení k internetu, posunout
na začátek nebo konec stránky. Přidejte krok Akce, otevřete jeho
**Podrobnosti** a vyberte jednu v **Hotová akce**. Ty nikdy nepoužívají Claude.

### Karty API

Karta API volá server za aplikací a kontroluje, co odpoví. Žádný prohlížeč se
neotevírá a Claude se nikdy nepoužije. Zvolte **API** na stránce Karty a
stiskněte **Nová karta**; dejte jí adresu API, aby krok mohl uvést cestu.

- **Krok Požadavek** odešle jeden požadavek. Napište metodu a adresu jako text
  kroku, například `POST /api/login`. V **Podrobnostech** jsou hlavičky, tělo,
  stav, který musí odpověď mít (prázdné: projde jakýkoli stav pod 400), a to, co
  se z odpovědi ponechá.
- **Parametry dotazu** patří do *Hodnoty dotazu*, jedna na řádek, například
  `genre = Jazz`. Přidají se k adrese za otazník.
- **Krok Kontrola** kontroluje odpověď požadavku před ním: její stav, hlavičku,
  tělo nebo jedno z jeho polí, tvar, dobu trvání nebo velikost. Pole se zadává
  svou polohou, například `user.name`, `items[0].id`, `items.length` (kolik
  položek) nebo `title.length` (kolik znaků).
- **Schéma odpovědi.** Zvolte *Schéma (JSON Schema)* a vložte JSON Schema:
  říká, která pole musí být přítomna a jakého typu. Běh vyjmenuje každé místo,
  kde se od něj odpověď odchyluje.
- **Datová sada.** Karta API má datové řádky jako každá jiná karta. Použijte
  `{{column}}` v adrese, hodnotě dotazu, těle nebo očekávané hodnotě a karta se
  spustí jednou pro každý řádek.
- **Ponechat hodnotu.** Do *Ponechat z odpovědi* napište název a polohu jeho
  hodnoty, například `token = body.token`. Každý další krok ji použije jako
  `{{token}}`. Poloha je `status`, `time`, `url`, `header.<name>`,
  `cookie.<name>`, `body` nebo `body.<field>`.

Stránka běhu ukazuje každý požadavek s jeho odpovědí. Tajemství karty,
ponechaná hodnota s tajným názvem (jako `token`) a hlavičky jako
`Authorization` se zobrazují jako tečky.

**API a prohlížeč v jedné kartě.** Přidejte krok Požadavek do webové karty: běží
proti API. Chcete-li ponechané použít na stránkách, přidejte krok Akce a
vyberte jednu z těchto v **Hotová akce**; pak do jejích voleb zadejte vlastní
název a hodnotu:

| Akce | Volby |
|---|---|
| Dát webu cookie | `verb: set_cookie`, `value: session={{token}}` |
| Vložit záznam do úložiště webu | `verb: set_storage` (nebo `set_session_storage`), `value: token={{token}}` |
| Posílat hlavičku s každým požadavkem prohlížeče | `verb: set_header`, `value: Authorization=Bearer {{token}}` |

Krok Kontrola ve webové kartě má přepínač **Kontrolovat odpověď předchozího
požadavku, ne stránku**. V kartě API to krok v prohlížeči uvádí v **Běží na**.
Nastavení karty API neobsahuje nic o prohlížeči, dokud jeden z jejích kroků
v prohlížeči neběží.

Šest ukázkových karet to vše předvádí. Jejich názvy začínají **Example: Record
shop API**: přihlášení a objednávka, schéma odpovědi, čas a velikost odpovědi,
parametry dotazu, datová sada a API spolu s webem.

### Zátěžové testy

Kartu API může spouštět mnoho virtuálních uživatelů najednou, abyste viděli,
jak rychle její server odpovídá pod zátěží a kde selže. Dole na stránce karty
stiskněte v části **Zátěžový test** tlačítko **Nastavit** a potom
**Spustit zátěž**.

- **Průběh** říká, jak uživatelé přicházejí a odcházejí: stálý počet, jaký
  očekáváte (*Load*), jeden uživatel pro ověření, že karta funguje (*Smoke*),
  nad obvyklou mez (*Stress*), náhlý nápor (*Spike*), celé hodiny (*Soak*),
  stále více, dokud něco neselže (*Breakpoint*), nebo vaše vlastní fáze
  (*Vlastní*). Graf ukáže běh ještě před spuštěním.
- **Prahy** rozhodují, zda běh projde: doba, pod kterou musí zůstat 95 %
  požadavků, podíl, který smí selhat, nebo počet požadavků za sekundu, kterého
  je třeba dosáhnout. Chcete-li dát požadavku jeho vlastní prahy, vyberte ho
  v poli **Prahy pro**.
- **Za běhu** stránka ukazuje uživatele, rychlost, doby a selhání.
  **Zastavit** běh ukončí a ponechá jeho zprávu. Zátěžový běh probíhá vždy jen
  jeden.
- **Zpráva** obsahuje doby v průběhu běhu, každý požadavek zvlášť a to, co se
  pokazilo. Poslední zprávy jsou vypsány pod nastavením.
- **Výkon** v nabídce vypisuje všechny zátěžové běhy. Vyberte tam kartu a
  uvidíte, jak se její doby, selhání a rychlost měnily běh od běhu. Na stránce
  zprávy označí **Nastavit jako referenční** běh, se kterým se budou
  porovnávat ty pozdější, a **Porovnat s** postaví vedle něj jiný běh.

Zátěžový běh čte proměnné prostředí zvoleného v horní liště. Pokud se
jmenuje `Production`, `prod` nebo `live`, nejdřív se zeptá: zátěžový test
zpomaluje službu lidem, kteří ji používají. Stejný běh z terminálu nebo v CI
je `uv run sentinel load my-card`.

### Karty Android

Karta Android testuje aplikaci na telefonu, tabletu nebo emulátoru. Píšete ji
jako webovou kartu: kroky Akce a Kontrola jednoduchými slovy, které Claude
jednou zkompiluje podle obrazovky, nebo s vlastním lokátorem v **Podrobnostech**.

**Před prvním během** (každý krok instalace je v **Příprava Macu pro Android a
iOS**):

1. Nainstalujte Appium a jeho ovladač pro Android: `npm install -g appium`,
   potom `appium driver install uiautomator2`.
2. Spusťte emulátor (Android Studio › Device Manager), nebo připojte telefon se
   zapnutým laděním přes USB. `adb devices` ho musí ukázat.

Běh spustí Appium sám, když neběží. **Nastavení › Telefony, tablety a
emulátory** obsahuje jeho adresu a používané zařízení.

**Aplikace karty.** Zvolte **Android** na stránce Karty, stiskněte **Nová
karta** a uveďte název balíčku aplikace, například `com.example.shop`.
V **Nastavení karty** můžete také uvést soubor `.apk`, který se nainstaluje
nejdřív, a nechat data aplikace smazat před každým během. Běh otevře aplikaci
před prvním krokem.

**Co je stejné.** Kliknutí (klepnutí), psaní, vymazání, zaškrtnutí, výběr,
čekání a kontroly: viditelné, povolené, zaškrtnuté, text, počet, hodnota.
Měkké kontroly, datové řádky, tajemství a kroky, které nemusí mít co dělat,
fungují jako na stránce.

**Co přidává aplikace.** V **Hotová akce**: stisknout klávesu Zpět, přejet
nahoru nebo dolů. Krok Přejít s textem `open the app` otevře aplikaci znovu od
začátku. K prvku níže v dlouhém seznamu se dostane posouváním sám.

**Jak se prvek najde.** Podle id (`test_id`), popisu pro čtečky obrazovky
(`label`), toho, čím je a co říká (`role`), textu, nápovědy prázdného pole
(`placeholder`) nebo XPath. CSS v aplikaci nic nenajde.

**S API.** Přidejte krok Požadavek do karty Android: běží proti API a to, co
ponechá, lze v krocích aplikace použít jako `{{name}}`.

Kontroly přístupnosti, kontroly lokalizace, kroky Vytáhnout a volné karty jsou
jen pro webové karty. **Example: Record shop app (Android)** nainstaluje
ukázkovou aplikaci dodávanou se Sentinelem a běží proti ní.

### Karty iOS

Karta iOS testuje aplikaci na simulátoru iPhonu. Píše se a spouští jako karta
Android.

**Před prvním během:** Mac s Xcode; Appium s ovladačem pro iOS
(`appium driver install xcuitest`); a běžící simulátor (Xcode ›
Open Developer Tool › Simulator). První běh na simulátoru trvá několik minut,
zatímco Appium sestavuje pomocníka, který ho ovládá.

**Aplikace karty** se uvádí svým bundle id. V **Nastavení karty** můžete uvést
složku `.app` (nebo její `.zip`), která se nainstaluje nejdřív.

**Co se mění.** iPhone nemá klávesu Zpět: *Stisknout klávesu Zpět* klepne na
tlačítko zpět na obrazovce. Prvek se najde podle identifikátoru přístupnosti
(`test_id`), popisku přístupnosti (`label`), toho, čím je a co říká (`role`),
textu, ukázkového textu pole nebo XPath.

**Example: Record shop app (iOS)** nainstaluje ukázkovou aplikaci na běžící
simulátor a provede tytéž kroky jako ukázka pro Android.

### Zařízení

Stránka **Zařízení** ukazuje každý emulátor Androidu a simulátor iOS na tomto
počítači a připojené telefony s Androidem, běžící nahoře.

Android a iOS mají každý svou záložku a stránka otevře tu, která byla
naposledy otevřená.

- **Spustit** zapne zařízení. Šipka vedle něj ho spustí bez okna. **Zastavit**
  ho vypne.
  Dokud se nevypne, ukazuje se jako **Vypíná se**.
- **Používat pro běhy** nechá běhy dané platformy používat toto zařízení. Běh
  spustí zařízení, které jmenuje, když je vypnuté, a nechá ho zapnuté.
- Když není vybráno žádné zařízení, běh použije to, které běží.

**Rozdělení testů**, v nabídce, spustí karty na zařízeních a prohlížečích,
které vyberete, najednou. **Postupně** spustí každou kartu na každém z nich,
jedno po druhém; **Souběžně** spustí každou kartu na každém z nich, na všech
naráz; **Rozdělit** rozdělí karty mezi ně, takže každá karta běží jednou a běh
skončí dřív. **Ukázat plán** řekne, které zařízení by spustilo kterou kartu.
Běží jen karty vybraných platforem; pro karty API vyberte **API**. Stránka
karty dělá totéž pro tuto kartu: šipka vedle **Spustit** nabízí
**Na více zařízeních nebo prohlížečích…**.

Z příkazové řádky: `sentinel devices`, `sentinel devices start <name>` a
`sentinel devices stop <name>`.

**Log zařízení.** Tlačítko logu na řádku běžícího zařízení ukazuje živě, co
zařízení a jeho aplikace zapisují: filtrujte podle aplikace, závažnosti řádku a
slov, pozastavte ho a uložte zobrazené do souboru. Běh na zařízení si ponechá
log své aplikace a stránka běhu na něj odkazuje.

**Síťový protokol.** **Síťový protokol** na stránce Zařízení ukazuje, co si
zařízení žádá z internetu a co se vrací, čteno proxy na tomto počítači.
Potřebuje mitmproxy: `uv add "shirdal-sentinel[network]"` nebo
`brew install mitmproxy`. **Číst jeho síť** nasměruje zařízení s Androidem na
proxy a **Důvěřovat certifikátu** umožní číst zabezpečené požadavky: hned na
simulátoru iOS a na emulátoru bez Obchodu Play, ručně na jakémkoli jiném
zařízení s Androidem, kde stránka řekne, na co klepnout. Chrome čte jen ručně
nainstalovaný certifikát: nabídka u tlačítka ho takto nainstaluje na jakékoli
zařízení s Androidem. Požadavky aplikace, která certifikátu nedůvěřuje, se
zobrazí jako „nepřečtené". Filtrujte podle serveru,
metody, odpovědi a slov; klepněte na řádek a uvidíte celou výměnu; **Uložit**
vám dá soubor HAR. Zastavení proxy uvolní všechna zařízení. Simulátor iOS
používá nastavení proxy samotného Macu, které Sentinel nemění, a iPhone se
nastavuje ručně: **Jak ji číst** uvádí kroky. V terminálu:
`sentinel network <device>`. Běh na zařízení s Androidem si ponechá svůj síťový
protokol, když to říká **Nastavení › Důkazy**.

**Data aplikace.** Tlačítko dat na řádku běžícího zařízení ukazuje, co si na
něm aplikace ukládá. Vyberte aplikaci: nejdřív jsou její databáze, pak její
předvolby, pak její další soubory. Databáze ukazuje své tabulky; klepněte na
jednu, nebo napište dotaz v SQL a stiskněte **Spustit** (Ctrl+Enter).
**Sledovat dál** zkopíruje soubor znovu každých pět sekund a spustí stejný
dotaz, takže vidíte, co aplikace zapisuje, zatímco ji používáte. Čte se jen
kopie a dotaz, který by databázi změnil, se odmítne. Jakoukoli aplikaci lze číst
na emulátoru Androidu bez Obchodu Play a na simulátoru iOS; na jakémkoli jiném
zařízení s Androidem aplikace sestavené pro ladění. V terminálu:
`sentinel appdata --app <id>`.

**Inspector.** Tlačítko Inspector na řádku běžícího zařízení ukazuje jeho
obrazovku jako obrázek. Klepněte na prvek: stránka ukáže, co o něm zařízení
říká, a lokátory, které najdou jej a nic jiného, v pořadí, v jakém je karta
zkouší. **Přidat do karty** z něj udělá krok (klepnutí, napsaný text nebo
kontrolu), který nikdy nepoužívá Claude; tlačítko kopírování zkopíruje lokátor
do voleb kroku. **Klepněte na obrazovku**, šipky a Zpět, Domů a Enter procházejí
aplikaci ze stránky. Karta běžící na zařízení převezme ovládání: potom stiskněte
**Podívat se znovu**. Tatáž stránka se dívá na stránku v prohlížeči: viz
**Inspector** v **Kroky**.

**Skutečná zařízení** se zobrazují nahoře, s tím, jak se ke každému dostat a co
mu ještě chybí.

- **Telefon s Androidem přes kabel:** zapněte ladění přes USB, připojte ho a na
  telefonu odpovězte ano, když se zeptá na tento počítač.
- **Telefon s Androidem přes síť:** otevřete **Připojit telefon s Androidem
  přes síť**. Zapněte na telefonu bezdrátové ladění, spárujte ho s adresou a
  šesti číslicemi, které telefon ukáže, a potom se připojte k adrese v horní
  části té obrazovky. Telefon připojený kabelem může také přejít na Wi-Fi
  pomocí **Používat přes Wi-Fi**.
- **Skutečný iPhone** se zobrazí, jakmile je připojený a důvěřuje tomuto
  počítači. Chcete-li na něm spustit kartu, zapněte na telefonu režim vývojáře
  a uveďte svůj vývojářský tým Apple v **Nastavení › Telefony, tablety a
  emulátory**.

### Čekání

| Typ | Co to je | Kde |
|---|---|---|
| Implicitní čekání | Jak dlouho každý krok čeká na svůj prvek a každá kontrola na splnění | Nastavení, nebo vlastní čas karty v Nastavení karty |
| Explicitní čekání | Čas jen pro jeden krok, delší nebo kratší | Podrobnosti kroku |
| Čekat, dokud | Akce, která čeká, až bude prvek viditelný, skrytý, povolený nebo zakázaný | Napište ji jako krok: `wait until the spinner is gone` |
| Pevné čekání | Pauza na daný počet sekund | Hotová akce. Použijte ji až nakonec: buď je příliš krátká, nebo plýtvá časem |

Kontrola už čeká, dokud není splněna, takže „počkej, až stránka řekne Uloženo" je
prostě krok Kontrola.

### Tvrdé a měkké kontroly

Krok Kontrola nebo Přístupnost je kontrola. Když kontrola selže, běh může udělat
dvě věci:

| Typ | Když selže | Použijte ji pro |
|---|---|---|
| Tvrdá kontrola (výchozí) | Další kroky se přeskočí | Něco, na čem závisí zbytek: otevřela se správná stránka, přihlášení fungovalo |
| Měkká kontrola | Selhání se zaznamená a běh pokračuje | Věci, které mohou být chybné samy o sobě: popisek, nadpis, cena |

Karta selže v obou případech. Rozdíl je v tom, kolik vám jeden běh řekne: s
měkkými kontrolami vidíte všechny chybné texty najednou, ne jen ten první.

Kontrolu uděláte měkkou v jejích **Podrobnostech**. Měkká může být jen
kontrola: když selže Akce, stránka není tam, kde ji další krok očekává.
Kontrola, která se vůbec nemohla spustit, například protože nikdy nebyla
zkompilována, běh zastaví, i když je měkká.

## Nahrát postup {#record-a-flow}

Nahrávání promění to, co děláte v prohlížeči, v kartu.

1. Na stránce Karty stiskněte **Nahrát postup**.
2. Dejte kartě název a počáteční adresu. Pokud web vyžaduje přihlášení, zvolte
   uložený profil.
3. Otevře se okno prohlížeče a vedle něj okno nahrávání. Proveďte postup.
4. Chcete-li něco zkontrolovat, použijte malý panel nástrojů nahoře na stránce:
   umí zkontrolovat, že je prvek viditelný, jaký text ukazuje nebo jakou má
   hodnotu. Zvolte nástroj a potom klikněte na prvek.
5. Zavřete okno prohlížeče. Nová karta se otevře zde, s jedním krokem na každou
   akci.

Co je dobré vědět:

- **Nepoužívá se žádná AI.** Každý nahraný krok nese vlastní lokátor, takže
  karta běží hned po stisknutí **Spustit**.
- **Napsaný text se uloží tak, jak jste ho napsali.** Heslo napsané do pole
  s názvem „password" se neuloží: krok dostane `{{password}}` a karta tajemství
  s tímto názvem. Před spuštěním karty nastavte jeho proměnnou: viz
  **Tajemství** níže.
- **Jedna karta prohlížeče.** Co uděláte v druhé kartě nebo okně, se vynechá, a
  popis karty to uvede.
- **Jednou si kroky přečtěte.** Nahraný lokátor je to, co nahrávač viděl. Pokud
  krok jmenuje něco, co se mění, třeba řádek s dnešním datem, upravte ten krok
  nebo ho místo toho nechte zkompilovat Claude.

Z příkazové řádky: `uv run sentinel record "My flow" --url example.com`.

**V aplikaci.** Postup v aplikaci pro Android nebo iOS se nahrává v Inspectoru.
Otevřete aplikaci na zařízení, otevřete pro něj Inspector a stiskněte **Nahrát
postup**: aplikace se otevře znovu od začátku a každé klepnutí na obrázek,
napsaný text, přejetí a klávesa se stane krokem, zobrazeným vedle obrázku.
Vyberte prvek a stiskněte **Přidat do nahrávky** pro kontrolu. **Zastavit a
uložit** z nich udělá novou kartu. Zaznamená se jen to, co děláte ze stránky,
ne to, co děláte na samotném zařízení.

## Datové řádky {#data-rows}

Napište do kroku název ve dvojitých složených závorkách, například
`search for {{product}}`, a na kartě se objeví tabulka. Karta pak běží jednou
pro každý řádek, s hodnotou řádku místo názvu.

- Řádek, který selže, nezastaví řádky po něm.
- **Spustit řádky, které minule selhaly** spustí znovu jen tyto řádky.
- Krok, jehož hodnota je v řádku prázdná, se v tom řádku přeskočí.
- Kontrola označená `skip_rest: true` přeskočí zbytek řádku, když je splněna.
  Použijte ji pro „tohle už je hotové", aby se řádek přeskočil, místo aby
  selhal.

## Tajemství {#secrets}

Co se mění z jednoho prostředí do druhého, se do karty nepíše: adresa aplikace,
účet, heslo. Karta to jen pojmenuje a hodnota se přečte, když karta běží.

1. Otevřete **Nastavení karty** a najděte **Tajemství a proměnné**.
2. Dejte mu název, například `password`, a uveďte, která proměnná ho drží,
   například `SHOP_PASSWORD`. Nechte proměnnou prázdnou a převezme název
   z karty.
3. Zapněte **Tajné** pro heslo nebo klíč: běhy pak místo něj ukazují tečky. Na
   začátku je vypnuté a zapne se samo pro název jako `password`.
4. Použijte název v kroku: `type {{password}} into Password`.

### Jedna karta, mnoho prostředí

Tatáž karta běží proti jakémukoli prostředí. Horní lišta ukazuje používané
prostředí; zvolte tam jiné a další běh přečte jeho hodnoty. Na příkazové řádce
je to `uv run sentinel run --env UAT`.

Hodnota se hledá na těchto místech a vyhrává první, které ji má:

| Pořadí | Kde | Vhodné pro |
|---|---|---|
| 1 | Shell: `UAT__SHOP_URL`, potom `SHOP_URL` | CI a jeden běh s jinou hodnotou |
| 2 | Soubor `.env` s předponou prostředí: `UAT__SHOP_URL=...` | Hodnoty pro jednotlivá prostředí, uložené v souboru |
| 3 | **Testovací data**, karta **Proměnné**, používané prostředí: vaše vlastní hodnota, potom trvalá | Hodnoty uložené v této webové aplikaci |
| 4 | Soubor `.env` bez předpony: `SHOP_URL=...` | Co je stejné ve všech prostředích |

Předpona je název prostředí velkými písmeny, s `_` místo všeho, co není písmeno
ani číslice, a se dvěma `_` za ním: `UAT__`, `PRE_PROD__`. Seznam **Tajemství a
proměnné** u každého názvu říká, kde byla jeho hodnota nalezena. Každý běh si
zaznamená své prostředí a stránka běhu ho ukazuje.

Co se s hodnotou děje:

- Do kroku se vloží až ve chvíli, kdy krok běží. Neukládá se do karty a
  neposílá se Claude.
- Výsledky, terminál a historie běhů místo ní ukazují `••••••`.
- Karta, jejíž tajemství nemá hodnotu, se nespustí. Běh řekne, která proměnná
  chybí. Seznam **Tajemství** ukazuje u každého **Nastaveno** nebo
  **Nenastaveno** a kde byla hodnota nalezena.
- Snímky obrazovky a videa ukazují, co ukazuje stránka. Pole pro heslo ukazuje
  tečky, ale tajemství napsané do běžného pole se v nich dá přečíst.

Pokud karta dříve měla heslo ve svých datových řádcích, přidejte tajemství a
stiskněte **Odebrat datový sloupec**. `sentinel check` upozorní na kartu, která
má stále obojí.

### Proměnné podle prostředí

**Testovací data › Proměnné** drží hodnoty, které vaše karty potřebují, jednu
sadu pro každé prostředí.

- **Prostředí.** Vyberte jedno ze seznamu nebo napište vlastní název. Každý
  název v seznamu je samostatné prostředí: Staging není Pre-prod a UAT není
  Validation. Seznam je nastavení: **Nastavení › Prostředí** ho drží, jeden
  název na řádek, a začíná výchozím seznamem 21 názvů. Nahraďte ho prostředími
  svého projektu.
- **Výchozí prostředí** je to, které běhy čtou. **Použít jako výchozí** ho
  změní. Běh může číst jiné: `uv run sentinel run --env UAT`, nebo nastavte
  `SENTINEL_ENV=UAT`.
- **Proměnné.** Každá má název, hodnotu a přepínač **Tajné**. Tajemství se
  ukládá šifrované, už se nikdy nezobrazí a v bězích je skryté. Vypněte ho pro
  hodnotu, kterou je možné vidět, například adresu: běhy ji pak ukazují.
- **Osobní nebo trvalá.** Proměnná se uloží jen na tomto počítači, dokud
  nezapnete **Trvalá**. Trvalá proměnná se uloží do `cards/variables.yaml`,
  který commitnete, takže ji má každý, kdo má projekt. Použijte ji pro to, co
  potřebuje a smí vidět celý tým, například adresu každého prostředí. Tajemství
  nemůže být nikdy trvalé. Vaše vlastní hodnota se stejným názvem se na vašem
  počítači použije místo trvalé.
- **Import a export.** **Importovat CSV** přijme soubor se sloupci
  `environment`, `name`, `value`, `secret` a `permanent`; **Ukázkový soubor**
  stáhne jeden pro začátek. **Exportovat CSV** zapíše všechna prostředí do
  takového souboru. Tajné hodnoty se vynechají, pokud nezvolíte **S tajnými
  hodnotami**; takový soubor je obsahuje v čitelné podobě, proto ho předejte
  bezpečně a smažte ho.
- **Kde se ukládají osobní proměnné.** V `.sentinel/variables.json`, jen na
  tomto počítači.
  Klíč, který otevírá tajemství, je v `~/.sentinel/keys/`, mimo projekt, takže
  kopie složky projektu ho nepřenese. Bez klíče tajemství nelze přečíst a je
  třeba ho uložit znovu. `SENTINEL_KEY` může klíč držet místo souboru.

## Přístupnost {#accessibility}

Sentinel kontroluje přístupnost pomocí axe-core, pravidlového jádra, které běží
uvnitř stránky. Nepotřebuje žádnou AI.

### Tři úrovně

Pravidla pocházejí z WCAG, standardu pro přístupné webové stránky. WCAG má tři
úrovně. Každá úroveň zahrnuje úrovně pod ní.

| Úroveň | Co znamená | Příklady toho, co vyžaduje |
|---|---|---|
| A | Minimum. Bez něj někteří lidé stránku vůbec nemohou používat | Obrázky mají textovou alternativu; vše funguje z klávesnice; pole formulářů mají popisek |
| AA | Co vyžaduje většina zákonů a smluv. Obvyklý cíl | Text má dostatečný kontrast (4,5 ku 1); fokus je vidět; stránka funguje při přiblížení 200 % |
| AAA | Nejpřísnější úroveň. Pro celý web se vyžaduje zřídka | Vyšší kontrast (7 ku 1); účel odkazu je jasný z jeho vlastního textu |

WCAG má také verze: 2.0, 2.1 a 2.2. Novější verze zachovává starší pravidla a
několik přidává. Takže „WCAG 2.1 AA" znamená všechna pravidla A a AA z 2.0 a
2.1.

Pokud nevíte, co zvolit, použijte **WCAG 2.1 AA** nebo **WCAG 2.2 AA**.

### Dva způsoby kontroly

**1. Krok Přístupnost.** Přidejte ho tam, kde se má stránka prohledat,
například hned poté, co se otevře platební formulář. Standard a úroveň zvolte
v **Podrobnostech** kroku, nebo to řekněte v textu kroku:
`page meets WCAG 2.2 AAA`. Kontrolu můžete také omezit na část stránky volbou
`scope`.

**2. Během běhu karty.** Otevřete **Nastavení karty** a zapněte **Kontrolovat
přístupnost během běhu karty**. Každý běh pak také prohledá stránky, které
karta navštíví, bez dalších kroků. Vybíráte:

- **Standard a úroveň**: A, AA nebo AAA z WCAG 2.0, 2.1 nebo 2.2.
- **Karta selže při**: jakémkoli problému, nebo jen problémech určité
  závažnosti, nebo nikdy (problémy se pak jen hlásí).
- **Prohledat**: každou novou stránku nebo obrazovku, nebo po každém kroku,
  který něco dělá. Stránka se počítá jako nová, když se změnila její adresa,
  titulek nebo nadpisy, takže se najdou i obrazovky aplikace, která má jedinou
  adresu. Druhá volba najde problémy i v dialozích a nabídkách a trvá déle.

Problém nalezený takto způsobí selhání karty, ale její kroky pokračují až do
konce. Každý problém se hlásí jednou za běh, i když se stránka navštíví znovu
pro každý datový řádek. Ve zprávě jsou tyto kontroly označeny znaménkem plus.

Chcete-li prohledat s jakoukoli kartou, aniž ji měníte, z příkazové řádky:
`uv run sentinel run my-card --accessibility wcag22aa`.

### Kontrola jedné stránky

Chcete-li zkontrolovat jednu stránku bez psaní karty, otevřete v nabídce
**Přístupnost** pod **Kontroly**. Napište adresu stránky, vyberte
**Relace prohlížeče** a **Standard a úroveň** a stiskněte
**Zkontrolovat stránku**. Uložený profil se dostane na stránku za přihlášením.
Problémy se vypíšou jako ve zprávě o běhu a **Ponechat jako kartu** uloží
kontrolu jako kartu, abyste ji mohli spustit znovu nebo v CI.

### Závažnost

Každý problém má závažnost: drobná, střední, vážná nebo kritická. Úroveň říká,
která pravidla se kontrolují; závažnost říká, jak zlé je pravidlo porušit.
„Selže při: vážná nebo horší" stále hlásí drobné problémy, ale kvůli nim
neselže.

### Co vám kontrola neřekne

- **Úspěšná kontrola není certifikát.** Nástroj najde chybějící popisek nebo
  nízký kontrast. Nedokáže posoudit, zda je text obrázku dobrý popis, zda dává
  pořadí věcí smysl nebo zda má video titulky. K tomu je potřeba člověk.
- **Většina pravidel je na úrovni A.** Skener dodávaný se Sentinelem má asi 60
  pravidel pro úroveň A, 7 pro AA a 3 pro AAA. Kontrola AAA tedy ověří jen
  malou část toho, co AAA vyžaduje.
- **Prohledá se jen to, co je na obrazovce.** Zavřený dialog nebo nabídka,
  která není otevřená, se nekontroluje. Nejdřív ji otevřete krokem.

## Lokalizace {#localization}

Karta může běžet jednou pro každý jazyk, s každou stránkou zkontrolovanou
v každém z nich. Stejně jako kontroly přístupnosti nepotřebuje žádné vlastní
kroky ani AI.

### Jak to nastavit

Otevřete **Nastavení karty** a zapněte **Kontrolovat lokalizaci**. Potom
uveďte:

- **Jazyky.** Přidejte každý ze seznamu. Jazyk má dvě části:

  | Část | Příklad | K čemu slouží |
  |---|---|---|
  | Kód | `de-DE` | Takto jazyk znají prohlížeče. Stane se vlastním jazykem prohlížeče v daném běhu a říká, jak mají vypadat data a čísla |
  | Hodnota v aplikaci | `de_DE` | Co testovaná aplikace sama zapisuje pro tento jazyk. To se nastaví do jazykového nastavení aplikace |

  **Formát hodnoty** zapíše hodnotu každého jazyka jedním způsobem: `de_DE`,
  `de` nebo `de-DE`. Jedinou odlišnou hodnotu, jako `no_NO`, lze opravit v jejím
  poli. Jazyk, který v seznamu není, lze přidat napsáním jeho kódu.

  **První jazyk je referenční**: ostatní se s ním porovnávají, proto dejte na
  první místo jazyk, ve kterém byla aplikace napsána. Šipka posune jazyk nahoru.

  Krok může použít kód jako `{{language}}` a hodnotu jako `{{language_key}}`,
  například pro výběr jazyka v nabídce.

- **Kde aplikace uchovává svůj jazyk**, a pod jakým názvem:

  | Kde | Ukázkový název | Poznámka |
  |---|---|---|
  | Úložiště prohlížeče | `i18nextLng` | Zaškrtněte „uloženo v uvozovkách", pokud se hodnota v nástrojích pro vývojáře prohlížeče zobrazuje s uvozovkami |
  | Cookie | `django_language` | Posílá se s úplně prvním požadavkem, takže ji vidí i web, který si jazyk volí na serveru |
  | Parametr v adrese | `lang` | Přidá se k adrese každého kroku Přejít |
  | Nic dalšího | | Aplikace se řídí jazykem prohlížeče |

  Chcete-li zjistit, co aplikace používá, změňte její jazyk ručně a podívejte se
  do nástrojů pro vývojáře prohlížeče, v Application: Local storage a Cookies.

- **Texty, které nepotřebují překlad**, jeden na řádek: názvy značek a
  produktů.

Každý jazyk běží v novém prohlížeči, takže z předchozího jazyka nic nezůstane,
třeba přihlášení.

### Kontrola jedné stránky v jazycích

Chcete-li zkontrolovat jednu stránku bez psaní karty, otevřete v nabídce
**Lokalizace** pod **Kontroly**. Napište adresu stránky, vyberte
**Hlavní jazyk**, ve kterém byla stránka napsána, a jeden nebo více jazyků v
poli **Cílové jazyky** a jako výše uveďte,
**Kde aplikace uchovává svůj jazyk**. **Zkontrolovat stránku** otevře stránku
v každém jazyce, pokaždé v novém prohlížeči, a vypíše problémy jazyk po
jazyku. **Ponechat jako kartu** uloží kontrolu jako kartu.

### Tři úrovně

| Úroveň | Co se hlásí |
|---|---|
| Nepřeloženo | Text, který zní stejně jako v prvním jazyce. Překladový klíč zobrazený místo textu, například `order.state.label` |
| Obsah | Zástupný symbol, který nebyl vyplněn, například `{{name}}`. Poškozené znaky. HTML zobrazené jako text. Uříznuté tlačítko, popisek nebo nadpis. Stránka, která uvádí jiný jazyk než svůj vlastní |
| Formát | Datum, čas nebo číslo, které není zapsáno způsobem daného jazyka: `03/07/2026` nebo `1,234.50` na německé stránce, `2:05 PM` tam, kde se používá 24hodinový čas |

Vybíráte, které úrovně se kontrolují a zda problém způsobí selhání karty, nebo
se jen nahlásí. Každý problém se hlásí jednou pro každý jazyk. Ve zprávě jsou
tyto kontroly označeny znaménkem plus, pod nadpisem pro každý jazyk.

Jak jazyk zapisuje data a čísla, pochází z vlastních jazykových dat prohlížeče,
ne ze seznamu v Sentinelu.

### Kroky, které porovnávají text

Kontrola jako „stránka říká Sign in to your account" má očekávaný text napsaný
v prvním jazyce. V ostatních jazycích by selhala, protože stránka pak říká něco
jiného. V jiném jazyce proto:

- **Kontrola textu jen vyžaduje, aby nějaký text byl.** Platí to pro kontroly
  textu prvku, každého textu v seznamu a titulku stránky. Krok projde a řekne
  vám, co přečetl: `In de-DE this reads "Melden Sie
  sich bei Ihrem Konto an"`. Zda byl tento text přeložen, hlásí kontrola
  lokalizace.
- **Všechno ostatní se porovnává jako obvykle:** hodnoty polí, počty, atributy,
  adresy, zda je něco viditelné nebo povolené, kódy a čísla a jakýkoli
  očekávaný text, který pochází z datového řádku.
- **Chcete-li porovnávat i text**, dejte kroku text pro daný jazyk do
  `expected_in` v jeho volbách. `de` platí pro veškerou němčinu, `de-CH` jen pro
  švýcarskou němčinu:

  ```yaml
  check: text
  expected: Sign in to your account
  expected_in:
    de: Melden Sie sich bei Ihrem Konto an
    es: Inicia sesión en tu cuenta
  ```

Udělejte tyto kontroly textu **měkkými**, aby chybný text v jednom jazyce
nepřeskočil kontroly po něm.

Krok, který svůj prvek **hledá** podle textu, například „tlačítko s názvem
Login", ho v jiném jazyce nenajde. Dejte takovým krokům lokátor, který na jazyce
nezávisí, například testovací id.

### Co vám kontrola neřekne

- **Zda je překlad dobrý.** Najde nepřeložený a poškozený text. Nedokáže
  rozlišit chybný nebo neobratný překlad od správného: k tomu je potřeba
  člověk, který jazyk čte.
- **Slova, která mohou zůstat stejná.** „Email" nebo „Status" mohou být ve dvou
  jazycích stejné a pak se hlásí jako nepřeložené. Přidejte taková slova mezi
  texty, které nepotřebují překlad.
- **Data.** Text v buňkách tabulky se počítá jako data, jako třeba jméno, a
  nehlásí se jako nepřeložený. Data a čísla v nich se přesto kontrolují.
- **Čísla, která lze číst dvěma způsoby.** `1.234` je v němčině tisíc a
  v angličtině desetinné číslo, proto se nechává být.
- **Jen to, co je na obrazovce.** Zavřený dialog nebo nabídka se nekontroluje.

Vyzkoušejte to na kartě **Example: Localization demo**: její německá stránka má
jednu chybu od každého typu.

## Spuštění karty {#running-a-card}

- **Spustit** přehraje zkompilované kroky. Nikdy nepoužívá Claude.
- **Compile & run** nechá Claude zkompilovat nové nebo upravené kroky a potom
  kartu spustí.
- **Pozastavit** počká před dalším krokem a nechá prohlížeč otevřený.
  **Zastavit** ukončí běh po aktuálním kroku a ponechá jeho zprávu.
- Nabídka vedle tlačítek může nechat Claude opravit rozbité lokátory, začít na
  zvoleném řádku nebo znovu spustit řádky, které selhaly.

Když se stránka změnila a prvek kroku se najde záložním lokátorem, běh přesto
projde a opravené lokátory čekají na vaše schválení na stránce Lokátory.

## Výsledky {#results}

- **Běhy** ukazuje všechny běhy. Otevřete jeden a uvidíte každý krok, jeho
  zprávu, snímek obrazovky selhání a, je-li zapnuté, video prohlížeče nebo
  obrazovky zařízení.
- **Logy.** Běh si může ponechat síťový protokol prohlížeče (soubor HAR), co
  jeho stránky zapsaly do konzole, síťový protokol zařízení s Androidem a log
  aplikace. Zapněte je v **Nastavení › Důkazy**, nebo zvolte pro jeden běh
  pomocí **Uložit** vedle tlačítek pro spuštění karty. Odkazuje na ně stránka
  běhu, s tajemstvími karty zapsanými jako tečky.
- **Přehled** ukazuje úspěšnost, pomalé nebo nestabilní karty, nejčastěji
  selhávající kroky a nejčastěji porušovaná pravidla přístupnosti.
- Soubory uložené kroky Vytáhnout jsou odkázány z kroku, který je uložil.

## Záznamy obrazovky {#screen-captures}

**Záznamy obrazovky**, v nabídce pod **Výsledky**, pořizují snímky a nahrávky
obrazovky a uchovávají je v knihovně.

- **Obrazovka** zachytí celou obrazovku, okno nebo kartu: prohlížeč se zeptá,
  co z toho. Funguje to, když je Sentinel otevřený na `http://127.0.0.1` nebo
  `http://localhost`. **Nahrávat i zvuk** přidá zvuk karty nebo počítače.
- **Webová stránka** otevře adresu ve vlastním okně prohlížeče, v prohlížeči,
  ve kterém běží karta. Stránku používejte tam a pak pořiďte snímek obrazovky
  nebo ji nahrajte.
- **Android** a **Simulátor iOS** zachytí spuštěné zařízení: nejdřív ho
  spusťte na stránce Zařízení. Skutečný iPhone se zachytává v Inspectoru.
- Záznam se jmenuje `image` nebo `video`, čas s přesností na sekundu a pak
  zařízení a jeho systém, prohlížeč a jeho verze nebo u obrazovky systém
  počítače: `image-2026-12-06_15-30-45-Pixel-9-Android-16.png`.
- **Knihovna** ukazuje každý záznam, nejnovější první, k otevření, stažení
  nebo smazání.
- **Upravit**, u obrázku v knihovně, do něj nakreslí šipky, rámečky, kruhy,
  čáry perem, zvýraznění, poznámky, očíslované kroky a ikony a černé obdélníky
  přes soukromé údaje. **Uložit** uchová nový obrázek s `-edited` v názvu;
  původní zůstane, jak byl, a tvary lze později znovu přesunout.
- **Stříhat**, u videa v knihovně, zkrátí jeho začátek a konec a vystřihne z
  něj části, se zvukem nebo bez něj. **Uložit** uchová nové video s `-edited`
  v názvu; původní zůstane, jak bylo.
- Klávesová zkratka pořídí snímek obrazovky z kterékoli stránky Sentinelu:
  nastavte ji v části **Nastavení › Záznamy obrazovky**, stiskněte ji a potom
  táhněte přes oblast, kterou chcete ponechat, nebo stiskněte `Enter` a ponechá
  se celý obrázek.
- **Nastavení › Záznamy obrazovky** volí složku, na začátku
  `.sentinel/captures`, a formáty: PNG, JPEG nebo WebP pro obrázky a MP4, WebM
  nebo GIF pro videa.

## Prohlížeče, zařízení a relace {#browsers-devices-and-sessions}

**Prohlížeč.** Chrome, Edge, Firefox, Chromium a jádro Safari (WebKit).
Prohlížeč projektu se volí na stránce Nastavení; karta může mít vlastní
v Nastavení karty. Chrome a Edge jsou ty nainstalované ve vašem počítači,
v nainstalované verzi. Jejich verze Beta, Dev a Canary lze také zvolit, když
jsou nainstalované. Stránka Systém ukazuje každou verzi, v **Web** v rámci
Kontroly stavu platforem.

**Zařízení.** Tři velikosti stolního počítače, 41 telefonů a 6 tabletů. Telefon
nebo tablet dostane také svůj user agent, hustotu pixelů a dotykové ovládání.
Opět pro projekt v Nastavení nebo pro kartu.

**Připojení.** Silné, střední, slabé nebo offline, pro projekt, pro kartu, nebo
změněné krokem uprostřed karty. Zpomalení připojení funguje jen v Chrome, Edge a
Chromiu; offline funguje ve všech.

**User agent.** To, za co se prohlížeč webu vydává, lze nahradit, pro projekt
nebo pro kartu.

**Relace.** Karta běží v **čisté relaci** (nic se nepamatuje) nebo v **uloženém
profilu**. Profil uchovává cookies a přihlášení mezi běhy: vytvořte ho na
stránce Profily, jednou se ručně přihlaste, zavřete okno a potom profil zvolte
v nastavení karty.

Každá karta také rozhoduje, zda je její okno viditelné a zda se ukládá video.
Karta kontrolovaná ve více jazycích uloží jedno video na jazyk. Karta Android
nebo iOS uloží video obrazovky zařízení: z běhu delšího než tři minuty na
Androidu po částech.

## Příprava Macu pro Android a iOS {#setting-up-a-mac-for-android-and-ios}

Webové karty a karty API nepotřebují nic než Sentinel a prohlížeč. Karty Android
a iOS ovládají zařízení přes Appium, které potřebuje níže uvedené nástroje.
Nainstalujte je jednou. Příkazy používají Homebrew (brew.sh): nainstalujte ho
nejdřív, pokud `brew` chybí.

Po každém kroku vám **Kontrola stavu platforem** na stránce Systém, nebo
`uv run sentinel health`, řekne, co je na místě a co ještě chybí.

### Pro obě: Node.js a Appium

```bash
brew install node          # brings npm, which installs Appium
npm install -g appium
```

Běh spustí Appium sám a zase ho zastaví, takže není nic, co by muselo běžet.

### Android

1. **Android Studio**, které přináší Android SDK, `adb` a emulátor:

   ```bash
   brew install --cask android-studio
   ```

   Jednou ho otevřete a nechte doběhnout průvodce nastavením: umístí SDK do
   `~/Library/Android/sdk`.
2. **Nástroje SDK.** V Android Studiu: Settings, Languages & Frameworks,
   Android SDK, SDK Tools. Zaškrtněte **Android SDK Build-Tools**, **Android
   SDK Platform-Tools** a **Android Emulator** a použijte.
3. **Řekněte, kde je SDK.** Appium ho hledá v `ANDROID_HOME`. Přidejte tyto
   řádky do `~/.zshrc`:

   ```bash
   export ANDROID_HOME="$HOME/Library/Android/sdk"
   export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
   ```

   Druhý řádek je pro vás: díky němu funguje `adb devices` v terminálu.
4. **Java.** Appium potřebuje Javu v `JAVA_HOME`. Android Studio jednu přináší;
   kontrola stavu ji najde a dá vám řádek `export JAVA_HOME=...` ke zkopírování
   do `~/.zshrc`. Bez té z Android Studia:

   ```bash
   brew install openjdk@17
   export JAVA_HOME="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
   ```
5. **Ovladač Appium pro Android:**

   ```bash
   appium driver install uiautomator2
   ```
6. **Zařízení.** Emulátor: Android Studio, Device Manager, znaménko plus.
   Systémový obraz bez Obchodu Play („Google APIs") umožní Sentinelu číst data a
   síť jakékoli aplikace. Nebo telefon: zapněte ladění přes USB v jeho
   Možnostech pro vývojáře a připojte ho.

### iOS

Aplikace pro iOS se testují jen na Macu: Xcode nikde jinde neběží.

1. **Xcode**, z App Store. Jednou ho otevřete a potom ho nechte dokončit
   z terminálu:

   ```bash
   sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
   sudo xcodebuild -license accept
   sudo xcodebuild -runFirstLaunch
   ```
2. **Běhové prostředí simulátoru iOS:** Xcode, Settings, Components, nebo

   ```bash
   xcodebuild -downloadPlatform iOS
   ```
3. **Ovladač Appium pro iOS:**

   ```bash
   appium driver install xcuitest
   ```
4. **Zařízení.** Běhové prostředí přináší simulátory: spusťte jeden na stránce
   Zařízení. První běh na simulátoru trvá několik minut, zatímco Appium
   sestavuje pomocnou aplikaci, která ho ovládá. Skutečný iPhone potřebuje také
   váš vývojářský tým Apple: viz **Zařízení** výše.

### Pro logy

| Pro | Nainstalujte |
|---|---|
| Síťový protokol zařízení | `brew install mitmproxy`, nebo `uv add "shirdal-sentinel[network]"` vedle Sentinelu |
| Log skutečného iPhonu | `brew install libimobiledevice` |

Log zařízení s Androidem a simulátoru, video obrazovky zařízení a síťový
protokol a konzole prohlížeče nepotřebují nic dalšího.

### Ověřte to

Spusťte Sentinel z nového terminálu, aby viděl řádky přidané do `~/.zshrc`, a
podívejte se na kontrolu stavu:

```bash
uv run sentinel health            # everything
uv run sentinel health android    # one platform; ends with 1 while something is missing
```

Každá platforma by měla říkat **Připraveno**. Potom spusťte zařízení na stránce
Zařízení a spusťte **Example: Record shop app (Android)** nebo **(iOS)**:
nainstaluje ukázkovou aplikaci dodávanou se Sentinelem a běží proti ní.

## Nástroje {#tools}

- **Nabídka** u okraje každé stránky řadí stránky do skupin: **Vytvořit** pro
  karty a to, co používají, **Spustit** pro zařízení a **Rozdělení testů**,
  **Kontroly** pro přístupnost a lokalizaci jedné stránky a **Výsledky** pro
  běhy, přehled a záznamy obrazovky. **Příručka**, **Nastavení** a **Systém**
  jsou v její spodní části. V úzkém okně se schová a tlačítko nabídky v horní
  liště ji otevře.
- **Testovací data** mají dvě karty. **Proměnné** drží hodnoty pro jednotlivá
  prostředí, s tajemstvími šifrovanými: viz **Tajemství**. **Smyšlená osoba**
  vymyslí osobu pro vyplňování formulářů: jméno, telefon, adresu, PSČ, e-mail,
  datum narození a další, tak jak je zapisuje zvolená země, každé s tlačítkem
  Kopírovat.
- **Hledat** v horní liště prohledává karty, tuto příručku, stránky aplikace a
  profily.
- **Nastavení › Vzhled** volí jazyk webové aplikace a této příručky, ze
  třinácti. Volí také motiv: **Shirdal**, zlatá na černé jako logo, nebo Indigo,
  Ocean, Plum či Slate. Každý má světlou a tmavou stranu, které se přepínají
  přepínačem v horní liště. Volba se ukládá pro váš prohlížeč. **Barvy pro
  barvoslepé** na stejném místě ukazují úspěch modře a selhání oranžově tam, kde
  jsou obvykle zelená a červená.
- **Klávesnice.** Každá stránka funguje bez myši: Tab jde dál a jeho první
  stisk ukáže **Přejít k obsahu**. Karta a běh se otevírají ze svého názvu.
  V Inspectoru **Všechny prvky** ukazují, co je na obrázku, aby se to dalo
  vybrat klávesami Tab a Enter.
- **Systém** ukazuje verzi Sentinelu a všeho, na čem běží, a umí zjistit novější
  verze. Jeho **Kontrola stavu platforem** říká pro web, Android a iOS, zda je
  nainstalováno vše, co platforma potřebuje: každou položku s její verzí a,
  když chybí, jak to opravit, s příkazem ke zkopírování. Platforma, kterou jste
  nikdy nenastavili, se zobrazí jako **Nenastaveno**, což není selhání. Kontrola
  se jen dívá: nic neinstaluje. Dívá se z místa, odkud byl Sentinel spuštěn,
  takže vidí to, co vidí běh.
- Stránky Karty, Běhy, Lokátory, Přehled a Profily mají každá nad svým seznamem
  vyhledávací pole a filtry.

## Příkazová řádka {#command-line}

| Příkaz | Co dělá |
|---|---|
| `uv run sentinel init` | Připraví složku: ukázkové karty a to, co má git ignorovat |
| `uv run sentinel ui` | Spustí tuto webovou aplikaci |
| `uv run sentinel run` | Spustí všechny karty, nebo ty, které uvedete |
| `uv run sentinel run my-card --accessibility wcag21aa` | Spustí s kontrolami přístupnosti |
| `uv run sentinel run --env UAT` | Spustí s proměnnými prostředí UAT |
| `uv run sentinel run my-card --keep video,network,console` | Spustí a ponechá video, síťový protokol a konzoli |
| `uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread` | Spustí karty na dvou zařízeních naráz, každou kartu jednou |
| `uv run sentinel load my-card` | Spustí kartu API jako zátěžový test s mnoha virtuálními uživateli najednou |
| `uv run sentinel ci` | Zapíše workflow GitHub Actions, které spouštějí karty v CI |
| `uv run sentinel record "Name" --url example.com` | Nahraje postup jako novou kartu |
| `uv run sentinel check` | Zkontroluje soubory karet bez jejich spuštění |
| `uv run sentinel health` | Řekne, co každá platforma potřebuje na tomto počítači a co chybí |
| `uv run sentinel --version` | Řekne, která verze Sentinelu to je |
| `uv run pytest cards/` | Tytéž běhy s pytestem, pro CI |
