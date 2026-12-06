# Přístupnost

Součást [dokumentace Sentinelu v češtině](README.md).

Přístupnost se kontroluje pomocí [axe-core](https://github.com/dequelabs/axe-core),
který běží ve stránce a nepotřebuje AI.

## Úrovně

WCAG má tři úrovně a každá zahrnuje ty pod sebou: **A** (minimum), **AA** (co
vyžaduje většina zákonů a smluv) a **AAA** (nejpřísnější). Má také verze, z
nichž každá zachovává pravidla předchozích. Lze zvolit kteroukoli
kombinaci:

| | A | AA | AAA |
|---|---|---|---|
| WCAG 2.0 | `wcag2a` | `wcag2aa` | `wcag2aaa` |
| WCAG 2.1 | `wcag21a` | `wcag21aa` (výchozí) | `wcag21aaa` |
| WCAG 2.2 | `wcag22a` | `wcag22aa` | `wcag22aaa` |

`best-practice` spouští rady axe-core, které nejsou součástí WCAG.

Kontrola najde jen to, co nástroj najít dokáže. axe-core 4.12, verze dodávaná
dnes, má asi 60 pravidel pro úroveň A, 7 pro AA a 3 pro AAA, takže úspěšná
kontrola AAA pokrývá malou část toho, co AAA požaduje. Pro 2.2 A nemá vlastní
pravidla, takže její kontrola je stejná jako pro 2.1 A.

## Krok Přístupnost

Krok Přístupnost kontroluje stránku v daném místě karty. Formulace určuje
standard a závažnost, která krok shodí (`minor`, `moderate`, `serious`,
`critical`): `page meets WCAG 2.2 AAA`, `no serious accessibility
problems`. Chybějící verze znamená 2.1 a chybějící úroveň AA. Ve webové
aplikaci mají **Podrobnosti** kroku seznam pro standard a další pro to, co
shodí. Volby dávají jemnější kontrolu:

```yaml
- type: accessibility
  text: the checkout form is accessible
  options:
    standard: wcag22aa
    fail_on: serious
    scope: "#checkout"
    disabled_rules: [color-contrast]
```

## Kontrola během běhu karty

Karta také může nechat každý běh kontrolovat stránky, které navštíví, bez
kroku pro to. Zapněte **Kontrolovat přístupnost během běhu karty** v jejím
nastavení, nebo to zapište do souboru karty:

```yaml
accessibility:
  standard: wcag21aa      # any standard from the table above
  fail_on: serious        # default: minor, so any problem fails the card
  report_only: false      # true: list the problems, never fail
  scan: pages             # pages: each new page or screen. steps: also after
                          # every step that acts, which finds dialogs and is slower
```

- Stránka se počítá jako nová, když se změnila její adresa, titulek nebo
  nadpisy. To se sleduje po každém kroku, protože další stránka často přijde
  chvíli po kliknutí, kdy už na ni kontrola čeká.
- Problém kartu shodí, ale její kroky přesto doběhnou do konce.
- Každý problém (pravidlo porušené prvkem) se hlásí jednou za běh, i když se
  jeho stránka znovu otevře pro každý řádek dat.
- Ve zprávách se kontroly zobrazují vedle kroku, po kterém přišly, označené
  znaménkem plus, a v přehledu se počítají jako jakýkoli krok Přístupnost.
- Kontroly běží, když se kroky přehrávají, ne když Claude vypracovává kroky
  volné karty.

Ke kontrole s jakoukoli kartou bez její změny:

```bash
uv run sentinel run my-card --accessibility wcag22aa
uv run pytest cards --sentinel-accessibility wcag21aaa
```

Každé porušení se hlásí se závažností, dotčenými prvky a odkazem na
opravu.

## Jedna stránka bez karty

**Přístupnost** pod **Kontroly** v nabídce prohledá jednu webovou stránku bez
karty. Napište její adresu, vyberte **Relace prohlížeče** (čistou, nebo
uložený profil, abyste se dostali na stránku za přihlášením) a
**Standard a úroveň** a stiskněte **Zkontrolovat stránku**. Stránka se otevře
v prohlížeči, ve kterém běží karta, skrytá, pokud není zapnuté
**Zobrazit jeho okno**, a její problémy se vypíšou jako ve zprávě o běhu.
**Ponechat jako kartu** uloží kontrolu jako kartu s jedním krokem Přejít a
zapnutou kontrolou, abyste ji mohli spustit znovu nebo v CI.

## Samotná webová aplikace

Stránky Sentinelu musí splňovat to, co on kontroluje na jiných webech. Test
kontroluje každou stránku stejnou kontrolou jako karta, pro WCAG 2.2 na
úrovních A a AA a pro to, co kontrola nazývá osvědčenými postupy, se světlou i
tmavou stranou motivu, a očekává, že nic nenajde.

- **Klávesnice.** Každá stránka se dá ovládat bez myši. První stisk Tab
  zobrazí **Přejít k obsahu**, které přeskočí horní lištu a nabídku. To, co má
  fokus, je obklopeno kroužkem. Karta a běh se otevírají ze svého názvu, který
  je odkazem; řádek síťového záznamu se otevírá ze své cesty.
- **Inspector.** Obrázek stránky nebo obrazovky vyžaduje ukazatel. **Všechny
  prvky** pod ním vypisují stejné prvky a každý řádek se dá dosáhnout klávesou
  Tab a vybrat klávesou Enter.
- **Čtečky obrazovky.** Stránka uvádí svůj jazyk, má hlavní nadpis a každé
  tlačítko, které zobrazuje jen ikonu, má název.
- **Barva.** Text si v každém motivu drží kontrast 4,5 : 1 nebo vyšší a
  výsledek je vyznačen ikonou a slovem stejně jako barvou.
  **Nastavení › Vzhled** nabízí barvy pro barvoslepé: viz
  [Nastavení](settings.md#appearance).
- **Pohyb.** Prohlížeč, který žádá méně pohybu, dostává stránky, které se
  neprolínají a nehýbou.

Kontrola nedokáže posoudit všechno: zda název dává smysl, nebo zda pořadí
klávesy Tab sleduje smysl stránky, musí říct člověk.
