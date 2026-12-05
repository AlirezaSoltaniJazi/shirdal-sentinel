# Uložené prvky

Součást [dokumentace Sentinelu v češtině](README.md).

Lokátor žije v kroku, který ho používá. Totéž tlačítko v deseti kartách je
deset kopií jeho lokátoru. Uložený prvek drží lokátor jednou, pod názvem, a
kroky ho používají tímto názvem. Když se aplikace změní, prvek se změní na
jednom místě a každý krok, který ho jmenuje, se změní s ním.

Aplikace, která existuje pro web, Android a iOS, má tentýž prvek třikrát, na
každé platformě nalezený jinak. Uložený prvek drží lokátor pro každou
platformu, nebo jeden společný pro všechny.

## Knihovna

**Lokátory › Uložené prvky** zobrazuje knihovnu. **Vše**, **Společné**,
**Web**, **Android** a **iOS** ukazují prvky, které tam mají lokátor, a
vyhledávání se dívá do názvů, do toho, čím prvek je, a do lokátorů.

- **Přidat prvek** se zeptá na název, na to, čím prvek je, a na jeho lokátory
  pro každé místo: jeden na řádek, zapsaný jako
  `{strategy: test_id, value: search}`. První se zkouší jako první, ostatní,
  když nic nenajde.
- **Společné** slouží každé platformě, která nemá vlastní lokátor. Vlastní
  lokátor platformy má přednost před společným.
- Tlačítka řádku kopírují `element: its_name` do voleb kroku, mění prvek a
  odebírají ho. Řádek uvádí, kolik kroků ho používá; název používaného prvku
  nelze změnit.

V [Inspectoru](../inspector.md) uloží **Uložit jako prvek** vybraný prvek
s lokátory, které Inspector našel: pro platformu, na které byl vybrán, nebo
jako společný. Společné drží jen to, co všude znamená totéž (id, popisek,
roli, text, zástupný text), protože cesta obrazovkou jedné platformy na jiné nic
nenajde. Uložení pod existujícím názvem přidá prvku toto místo.

## V kartě

Krok jmenuje prvek ve svých volbách:

```yaml
- type: action
  text: search for blue
  options: {verb: fill, value: blue, element: search_field}
- type: action
  text: press search
  options: {element: search_button}
- type: assert
  text: the status says 3 records
  options: {check: text, expected: 3 records, element: status}
```

Takový krok nikdy nepoužívá Claude. Tytéž kroky běží ve webové kartě, kartě
Android i kartě iOS: každá najde prvek lokátorem své platformy.

- Lokátory se z knihovny čtou **při každém běhu kroku**, takže změna
  v knihovně nevyžaduje žádnou kartu znovu upravovat ani kompilovat.
- Krok, který jmenuje neuložený prvek, nebo prvek bez lokátoru pro svou
  platformu a bez společného, selže s řádkem, který to říká. `sentinel check`
  řekne totéž před během.
- Krok, který jmenuje prvek, se sám neopraví, když jeho lokátory přestanou
  sedět: změňte prvek v knihovně.

## Soubor

Knihovna je jeden soubor mezi kartami, `cards/elements.yaml`, takže se
commituje a sdílí jako karty. Lze ji upravovat ručně:

```yaml
search_button:
  about: The button that starts a search
  common:
  - {strategy: test_id, value: search_button}

search_field:
  web:
  - {strategy: role, value: searchbox, name: Search records}
  - {strategy: css, value: '#q'}
  android:
  - {strategy: test_id, value: search}
  ios:
  - {strategy: test_id, value: search}
```

Místo přijme jeden lokátor nebo seznam. Osobní karta v `cards/local` čte
tentýž soubor.

Vyzkoušeno zde s ukázkovým webem a ukázkovou aplikací Record Shop: prvky
přidané na stránce, webová karta, která je jmenuje, spuštěná bez AI, a jedna
sada kroků spuštěná na náhradách zařízení s Androidem a iPhonu z jedné
knihovny.
