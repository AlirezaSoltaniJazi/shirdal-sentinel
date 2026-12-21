# Nastavení, náklady a omezení

Součást [dokumentace Sentinelu v češtině](README.md).

## Nastavení

Všechna nastavení jsou pod `[tool.sentinel]` v `pyproject.toml`, takže je
sdílí webová aplikace, pytest i CI. Stránka Nastavení upravuje ta běžná
(prohlížeč a jeho program, zařízení a velikost okna, implicitní čekání,
připojení k internetu, user agent, snímky obrazovky, video, model Claude, úsilí,
strop výdajů, velikost osnovy, nabízená prostředí) a zapisuje je zpět do toho
souboru, zbytek nechává být. Karta si může prohlížeč, zařízení, připojení,
čekání a user agent určit sama.

<a id="appearance"></a>

## Vzhled

Karta **Vzhled** na stránce Nastavení volí, jak webová aplikace vypadá a jakým jazykem
mluví. Ukládá se to pro prohlížeč, ve kterém jste, ne do `pyproject.toml`, a
platí to hned.

**Jazyk** nabízí angličtinu, perštinu, arabštinu, portugalštinu,
nizozemštinu, němčinu, italštinu, francouzštinu, španělštinu, norštinu,
švédštinu, finštinu a češtinu, každý svými vlastními slovy. Perština a
arabština se sázejí zprava.

- Každá stránka je přeložená, a příručka také. Dokumentace se překládá stránku
  po stránce: každý jazyk má své stránky v `docs/<code>/` a na stránku, která
  ještě není přeložená, se odkazuje v angličtině. Co běh zaznamená, zůstává
  v angličtině: co krok udělal a proč selhal, se uchovává v historii a čte se
  v CI.
- Překlady byly napsány s pomocí Claude a ještě je nečetli lidé, kteří daným
  jazykem mluví. Lepší formulace je vítána jako issue.

| Motiv | Jeho barvy |
|---|---|
| **Shirdal** | Zlatá na černé, barvy loga. Hlavní motiv |
| **Indigo** | Vzhled, který měl Sentinel před svým logem |
| **Ocean** | Klidná modrozelená |
| **Plum** | Sytá fialová |
| **Slate** | Šedá, bez vlastní barvy |

Každý motiv má světlou a tmavou stranu; přepínač v horní liště mezi nimi
přepíná. Text každého motivu drží kontrast 4,5 ku 1 nebo vyšší vůči podkladu,
úroveň AA podle WCAG, světle i tmavě. Proto zlatá z loga vyplňuje tlačítka,
s tmavým textem na nich, a pro text na světlé stránce se používá tmavší zlatá.

**Barvy pro barvoslepé** mění barvy výsledků. Ze zvyku je úspěch zelený a
selhání červené, a zhruba každý dvanáctý muž tuto zelenou od této červené
nerozliší. Se zapnutým přepínačem:

| Výsledek | Ze zvyku | Pro barvoslepé |
|---|---|---|
| Prošlo, připraveno | Zelená | Modrá |
| Selhalo, chybí | Červená | Oranžová |
| Nemohlo běžet, potřebuje pohled | Jantarová | Fialová na světlé stránce, žlutá na tmavé |

Ty zůstávají rozlišitelné pro tři druhy barvosleposti (bez čípků pro červenou,
pro zelenou nebo pro modrou), což ověřuje test výpočtem, jak je každý druh
vidí. Týká se to každé stránky: štítků výsledku, okraje kroku, kontroly stavu,
zařízení, změněného lokátoru. Výsledek se nikdy nesděluje jen barvou: každý má
také ikonu a slovo. Grafy přehledu už používají barvy, které zůstávají
rozlišitelné, a nemění se.

## Náklady

Změřeno na ukázkové kartě s tehdejším výchozím modelem Claude CLI (Opus 5.5):
zhruba 2 300–3 000 vstupních a 170–300 výstupních tokenů na zkompilovaný krok,
přibližně 0,015–0,02 $. Přehrávání nic nestojí. Chcete-li utratit méně,
nastavte menší model:

```toml
[tool.sentinel.claude]
model = "haiku"
```

## Omezení

- Weby s ochranou proti botům mohou automatizované prohlížeče blokovat.
  DuckDuckGo odmítne headless prohlížeč (chyba 418), ale ve viditelném funguje,
  proto nechte přiloženou kartu DuckDuckGo běžet s oknem. Google ukáže CAPTCHA
  tak jako tak.
- Osnova stránky posílaná Claude roste se stránkou. Těžká stránka, třeba
  stránka s výsledky vyhledávání, může dosáhnout stropu `snapshot_max_chars`
  (asi 12 000 vstupních tokenů na zkompilovaný krok). Aby zůstala malá,
  vynechávají se obaly bez významu a dlouhá tabulka ukáže prvních 5 řádků
  buňku po buňce, dalších 40 jako jeden řádek každý a zbytek jako počet. Krok,
  který musí pracovat s řádkem níže, potřebuje tabulku nejdřív vyfiltrovat nebo
  prohledat.
- Osnova stránky pokrývá hlavní dokument, otevřený shadow DOM a viditelné
  iframy (až 8 rámů, 3 úrovně hluboko). Lokátor uvnitř rámu nese seznam
  `frame:` se selektory iframů. Kontroly přístupnosti stále pokrývají jen hlavní
  dokument.
- Safari se testuje přes WebKit, jeho jádro. Samotnou aplikaci Safari ani
  Internet Explorer ovládat nelze.
- Verzi prohlížeče nelze vybrat ze seznamu: viz „Verze prohlížeče".
