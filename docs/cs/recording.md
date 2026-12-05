# Nahrávání postupu

Součást [dokumentace Sentinelu v češtině](README.md).

Místo psaní kroků můžete postup provést sami a nechat Sentinel, aby je napsal.
Na stránce Karty stiskněte **Nahrát postup**, nebo z příkazové řádky:

```bash
uv run sentinel record "Order a record" --url http://127.0.0.1:8765
uv run sentinel record "Check an order" --url example.com --profile work
```

Otevře se okno prohlížeče se zapnutým nahrávačem Playwrightu. Každé kliknutí,
napsaný text, zvolená možnost a zaškrtnuté políčko se stane krokem. Malý panel
nástrojů nahoře na stránce přidává kontroly: že je prvek viditelný, jaký text
ukazuje nebo jakou má hodnotu. Zavřete okno prohlížeče a otevře se nová karta.

- **Nepoužívá se žádná AI.** Každý krok nese lokátor, který nahrávač našel,
  jako ručně psané volby, takže karta se hned přehraje tlačítkem **Spustit**.
- Prohlížeč je ten, ve kterém by karta běžela: prohlížeč a zařízení
  z nastavení a uložený profil, který jste zvolili, už přihlášený.
- Enter stisknutý v poli, které jste právě vyplnili, se stane součástí tohoto
  kroku (`submit: true`) a kliknutí, které jen umístilo kurzor do pole, se
  vynechá.
- Heslo napsané do pole s názvem „password" se neuloží. Krok dostane
  `{{password}}` a karta tajemství s tímto názvem, čtené z proměnné pojmenované
  podle karty: viz
  [Tajemství a proměnné](../secrets-and-variables.md#secrets-and-variables).
  Ostatní napsaný text se uloží tak, jak jste ho napsali.
- Nahrává se jen první karta prohlížeče. Akce v jiné kartě nebo okně, nahrávání
  souborů a kontroly snímků se vynechají a popis karty to uvede.
- Prvek nalezený uvnitř jiného, například „tlačítko v řádku Beta", si ponechá
  selektor, který nahrávač použil, zapsaný jako lokátor `css` s `>>` mezi
  svými částmi.

Nahrávání používá vlastní nahrávač Playwrightu, spuštěný interním voláním,
které Python balíček Playwrightu nedokumentuje. Pokud ho aktualizace
Playwrightu změní, `sentinel record` to řekne a `tests/test_record_browser.py`
selže.

## Nahrávání postupu v aplikaci

Postup v aplikaci pro Android nebo iOS se nahrává v [Inspectoru](../inspector.md).
Otevřete aplikaci na zařízení, otevřete pro toto zařízení Inspector (**Nahrát
postup** na stránce Karty vás tam dovede z oddílu Android nebo iOS) a stiskněte
**Nahrát postup**. Aplikace se otevře znovu od začátku, tak jak ji otevírá běh.
Od té chvíle se zapisuje, co se zařízením děláte ze stránky:

| Uděláte | Krok |
|---|---|
| Klepnete na prvek na obrázku | `tap the button Search`, s lokátory prvku |
| Napíšete text | `type "blue" into the textbox Search records`; klepnutí, které umístilo kurzor do pole, se vynechá |
| Po psaní stisknete Enter | Krok psaní dostane `submit: true` |
| Přejedete, nebo stisknete Zpět či Domů | `swipe up`, `press back` |
| Vyberete prvek a stisknete **Přidat do nahrávky** | Kontrola: že je viditelný, nebo co na něm stojí |

Kroky se zobrazují vedle obrázku, jak přicházejí, každý s tlačítkem, které ho
zase odebere. **Zastavit a uložit** se zeptá na název a uloží je jako novou
kartu této platformy, pro aplikaci, která byla na obrazovce. **Zahodit**
nahrávání ukončí a nic neponechá.

- **Nepoužívá se žádná AI.** Každý krok nese své lokátory, první i záložní,
  takže karta se hned přehraje tlačítkem **Spustit**.
- Text napsaný do pole pro heslo se neuloží. Krok dostane `{{password}}` a
  karta tajemství s tímto názvem, jako v prohlížeči.
- Zapisuje se jen to, co se dělá ze stránky. Co děláte ve vlastním okně
  emulátoru nebo na samotném telefonu, není vidět: potom stiskněte **Podívat se
  znovu** a nahrávání pokračuje odtud.
- Klepnutí tam, kde zařízení nepopisuje žádný prvek, se neponechá a popis karty
  to uvede. Dlouhý stisk a dvojité klepnutí se nenahrávají: přidejte takový krok
  ručně.

- iPhone neříká, které pole má kurzor: na iOS se napsaný text zapíše, když se
  na jeho pole předtím klepnulo.

Vyzkoušeno zde s ukázkovou aplikací Record Shop: na emulátoru Android 16 postup
o pěti krocích nahraný ze stránky a na simulátoru iOS 26.5 tentýž postup
provedený skriptem přes Inspector. Oba byly uloženy a spuštěny bez AI.
