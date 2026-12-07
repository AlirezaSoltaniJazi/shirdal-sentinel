# Inspector

Součást [dokumentace Sentinelu v češtině](README.md).

Který lokátor najde prvek? Inspector ukazuje stránku v prohlížeči nebo
obrazovku zařízení jako obrázek. Stiskněte prvek a dostanete jeho lokátory.
Otevřete ho tlačítkem **Inspector** na stránce Karty, nebo tlačítkem Inspector
na řádku běžícího zařízení na stránce Zařízení, a nahoře vyberte prohlížeč
nebo zařízení.

- **Výběr prvku.** Stiskněte prvek na obrázku. Stránka ho označí a ukáže, co
  to je: jeho druh, id, text, popisek, nápovědu a stav. Pod tím jsou lokátory,
  které najdou jen jej a nic jiného, v pořadí, v jakém je karta zkouší: první
  je hlavní lokátor, ostatní jeho záložní.
- **Stisk části ovládacího prvku vybere celý ovládací prvek.** Tlačítko je
  často složeno z menších kousků, jako je span, který kreslí jeho slova. Id,
  název a test id (`data-testid`) jsou na tlačítku, takže stisk kdekoli uvnitř
  tlačítka, odkazu nebo pole vybere je, a stisk popisku vybere jeho pole.
  **Vybrat jen tu část** pak dá samotný kousek. Kousek s vlastním test id se
  vybere tak, jak je.
- **Co ho obsahuje** vybere prvek, ve kterém vybraný leží, například řádek
  textu. **Všechny prvky** je vypíše všechny, pro prvek, ke kterému se těžko
  dostává.
- **Přidat do karty** z něj udělá krok: kliknutí nebo klepnutí, napsaný text,
  kontrolu, že je viditelný, nebo kontrolu toho, co ukazuje. Krok jde na konec
  karty pro tu platformu, nebo do nové karty: pro aplikaci na obrazovce, nebo
  do takové, která nejprve otevře stránku.
- Tlačítko kopírování vedle lokátoru ho zkopíruje ve tvaru `locator: {...}`,
  k vložení do voleb kroku v **Podrobnosti**.
- **Uložit jako prvek** uloží vybraný prvek pod názvem do knihovny
  [uložených prvků](saved-elements.md), pro tuto platformu nebo jako společný,
  aby ho kroky používaly pod tím názvem.
- **Klikněte na stránku** (na zařízení: **Klepněte na obrazovku**) udělá ze
  stisku obrázku kliknutí nebo klepnutí. Šipky posouvají nebo přejíždějí a
  tlačítka vedle jdou zpět, stisknou Enter, znovu načtou stránku nebo stisknou
  Domů. Text napsaný pod tím jde do pole, které má kurzor. Po každé z těchto
  akcí se obrázek přečte znovu. **Podívat se znovu** ho přečte znovu po změně,
  která nastala sama.

**Změřit je** nad lokátory vybraného prvku vyzkouší teď každý z nich a napíše
vedle, jak dlouho hledání trvalo: prostřední z pěti pokusů, a kolik prvků
najde, když to není jeden.

- **V prohlížeči** se stránka dotazuje pro každý lokátor zvlášť, takže každý
  má vlastní čas a pomalý je vidět.
- **Na zařízení** Sentinel přečte obrazovku jednou a hledá v tom, co přečetl.
  Čtení zabere téměř všechen čas a je stejné pro jakýkoli lokátor: stránka
  řekne, jak dlouho trvalo, a čas vedle každého lokátoru je jen hledání. Na
  zařízení tedy žádný lokátor není ten pomalý a vybrat se má ten, který prvek
  najde i po změně aplikace: id před textem, text před cestou.

Krok přidaný zde nese své lokátory jako volby, takže nikdy nepoužívá
Claude:

```yaml
- type: action
  text: tap the button Search
  options:
    verb: click
    locator: {strategy: test_id, value: search_button}
    fallbacks:
    - {strategy: role, value: button, name: Search}
    - {strategy: text, value: Search}
```

Každý lokátor se před vypsáním vyzkouší na stránce nebo obrazovce, stejně
jako lokátory zkompilovaného kroku: id nebo název, který sdílí více prvků, se
vynechá. Prvek bez vlastního id, textu nebo popisku se najde jen podle svého
místa ve stromu, což se rozbije, když se změní rozvržení.

**Prohlížeč.** Napište adresu a stiskněte **Otevřít**. Prohlížeč je ten, ve
kterém běží karta, podle nastavení, a **Relace prohlížeče** ho otevře s
uloženým profilem, už přihlášeným. Nemá okno: obrázek na stránce je
prohlížeč. **Zobrazit jeho okno** ho otevře s vlastním oknem, abyste stránku
mohli používat i tam; pak stiskněte **Podívat se znovu**. Vypisuje se to, co je
v okně vidět: posuňte se, abyste se dostali ke zbytku. Co je ve vložené
stránce (iframe), se nevypisuje: rámec je jediný prvek.

**Zařízení.** Stránka potřebuje Appium, stejně jako karty, a drží zařízení,
dokud je otevřená. Dívání na zařízení nic nemění. Karta, která na tom
zařízení běží, ho převezme; **Podívat se znovu** se k zařízení znovu
připojí.

**Snímky a nahrávky.** **Pořídit snímek obrazovky** a **Začít nahrávat**
nahoře zachytí stránku nebo obrazovku, kterou Inspector ukazuje;
**Přestat nahrávat** nahrávání ukončí. Obojí se uloží do knihovny
[Záznamy obrazovky](captures.md) a pojmenuje tak, jak je pojmenovává stránka
Záznamy obrazovky. Skutečný iPhone se zachytává jen tady: nahrává ho Appium,
nejvýš půl hodiny, programem jménem `ffmpeg`. Appium, které spustí Sentinel,
dostane zapůjčený FFmpeg dodávaný se Sentinelem; Appium spuštěné vámi
potřebuje FFmpeg na své cestě PATH (`brew install ffmpeg`). Zařízení Android a
simulátor iOS se nahrávají tak, jak je nahrává stránka Záznamy obrazovky.

Vyzkoušeno zde v Chromu s ukázkovým webem a na emulátoru Android 16 a
simulátoru iOS 26.5 s ukázkovou aplikací Record Shop: na každém karta
postavená jen s Inspectorem prošla bez AI. Nevyzkoušeno: skutečný telefon;
skutečný iPhone.
