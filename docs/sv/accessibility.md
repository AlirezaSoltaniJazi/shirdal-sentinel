# Tillgänglighet

Del av [Sentinels dokumentation på svenska](README.md).

Tillgänglighet kontrolleras med [axe-core](https://github.com/dequelabs/axe-core),
som körs i sidan och inte behöver någon AI.

## Nivåer

WCAG har tre nivåer, och varje nivå omfattar dem under: **A** (minimum),
**AA** (det de flesta lagar och avtal kräver) och **AAA** (den strängaste).
Den har också versioner, där var och en behåller reglerna från de tidigare.
Varje kombination kan väljas:

| | A | AA | AAA |
|---|---|---|---|
| WCAG 2.0 | `wcag2a` | `wcag2aa` | `wcag2aaa` |
| WCAG 2.1 | `wcag21a` | `wcag21aa` (standard) | `wcag21aaa` |
| WCAG 2.2 | `wcag22a` | `wcag22aa` | `wcag22aaa` |

`best-practice` kör råden från axe-core som inte ingår i WCAG.

En skanning hittar bara det ett verktyg kan hitta. axe-core 4.12, versionen
som följer med i dag, har ungefär 60 regler för nivå A, 7 för AA och 3 för
AAA, så en godkänd AAA-skanning täcker en liten del av det AAA kräver. Den
har inga egna regler för 2.2 A, vars skanning därför är densamma som för
2.1 A.

## Ett Tillgänglighetssteg

Ett Tillgänglighetssteg skannar sidan vid den punkten i kortet.
Formuleringen anger standarden och den allvarlighetsgrad som får steget att
misslyckas (`minor`, `moderate`, `serious`, `critical`): `page meets WCAG 2.2 AAA`, `no serious accessibility
problems`. Utan version gäller 2.1, och utan nivå AA. I webbappen har stegets
**Detaljer** en lista för standarden och en för vad som misslyckas. Valen ger
finare kontroll:

```yaml
- type: accessibility
  text: the checkout form is accessible
  options:
    standard: wcag22aa
    fail_on: serious
    scope: "#checkout"
    disabled_rules: [color-contrast]
```

## Kontrollera medan kortet körs

Ett kort kan också låta varje körning skanna sidorna den besöker, utan ett
steg för det. Slå på **Kontrollera tillgänglighet medan kortet körs** i dess
inställningar, eller skriv det i kortets fil:

```yaml
accessibility:
  standard: wcag21aa      # any standard from the table above
  fail_on: serious        # default: minor, so any problem fails the card
  report_only: false      # true: list the problems, never fail
  scan: pages             # pages: each new page or screen. steps: also after
                          # every step that acts, which finds dialogs and is slower
```

- En sida räknas som ny när dess adress, titel eller rubriker har ändrats.
  Det kontrolleras efter varje steg, eftersom nästa sida ofta kommer ett
  ögonblick efter klicket, när en kontroll redan väntar på den.
- Ett problem får kortet att misslyckas, men dess steg körs ändå till
  slutet.
- Varje problem (en regel som ett element bryter mot) rapporteras en gång per
  körning, även när dess sida öppnas igen för varje datarad.
- I rapporterna visas skanningarna bredvid steget de kom efter, märkta med ett
  plustecken, och de räknas i översikten som vilket Tillgänglighetssteg som
  helst.
- Skanningarna körs när stegen spelas upp, inte medan Claude arbetar fram
  stegen för ett fritt kort.

För att skanna med vilket kort som helst utan att ändra det:

```bash
uv run sentinel run my-card --accessibility wcag22aa
uv run pytest cards --sentinel-accessibility wcag21aaa
```

Varje överträdelse rapporteras med sin allvarlighetsgrad, de berörda
elementen och en länk till åtgärden.

## En sida, utan kort

**Tillgänglighet**, under **Kontroller** i menyn, skannar en webbsida utan
kort. Skriv dess adress, välj **Webbläsarsession** (en ren, eller en sparad
profil för att nå en sida bakom en inloggning) och **Standard och nivå**, och
tryck på **Kontrollera sidan**. Sidan öppnas i webbläsaren som ett kort körs
i, utom synhåll om inte **Visa dess fönster** är på, och dess problem listas
som i rapporten från en körning. **Behåll som kort** sparar kontrollen som ett
kort med ett Navigera-steg och skanningen påslagen, för att köra den igen
eller i CI.

## Själva webbappen

Sentinels sidor hålls till det den kontrollerar på andra webbplatser. Ett test
skannar varje sida med samma skanning som ett kort, för WCAG 2.2 på nivå A och
AA och för det skanningen kallar god praxis, med både den ljusa och den mörka
sidan av temat, och förväntar sig att den inte hittar något.

- **Tangentbord.** Varje sida kan användas utan mus. Första trycket på Tab
  visar **Hoppa till innehållet**, som hoppar över det översta fältet och
  menyn. Det som har fokus får en ring runt sig. Ett kort och en körning
  öppnas från sitt namn, som är en länk; en rad i nätverksloggen öppnas från
  sin sökväg.
- **Inspector.** Bilden av en sida eller skärm kräver en pekare. **Alla
  element** under den listar samma element, och varje rad nås med Tab och
  väljs med Enter.
- **Skärmläsare.** En sida anger sitt språk, har en huvudrubrik, och varje
  knapp som bara visar en ikon har ett namn.
- **Färg.** Text håller en kontrast på 4,5 till 1 eller mer i varje tema, och
  ett resultat visas med en ikon och ett ord lika väl som med en färg.
  **Inställningar › Utseende** erbjuder färger för färgblinda: se
  [Inställningar](settings.md#appearance).
- **Rörelse.** En webbläsare som ber om mindre rörelse får sidor som inte
  tonas in och inte rör sig.

En skanning kan inte bedöma allt: om ett namn är begripligt, eller om
ordningen för Tab-tangenten följer sidans mening, kräver en människa.
