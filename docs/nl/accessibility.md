# Toegankelijkheid

Onderdeel van de [documentatie van Sentinel in het Nederlands](README.md).

Toegankelijkheid wordt gecontroleerd met [axe-core](https://github.com/dequelabs/axe-core),
dat in de pagina draait en geen AI nodig heeft.

## Niveaus

WCAG heeft drie niveaus, en elk omvat de niveaus eronder: **A** (het minimum),
**AA** (wat de meeste wetten en contracten vragen) en **AAA** (het
strengst). Het heeft ook versies, die elk de regels van de vorige behouden.
Elke combinatie kan worden gekozen:

| | A | AA | AAA |
|---|---|---|---|
| WCAG 2.0 | `wcag2a` | `wcag2aa` | `wcag2aaa` |
| WCAG 2.1 | `wcag21a` | `wcag21aa` (standaard) | `wcag21aaa` |
| WCAG 2.2 | `wcag22a` | `wcag22aa` | `wcag22aaa` |

`best-practice` draait de adviezen van axe-core die geen deel van WCAG zijn.

Een scan vindt alleen wat een tool kan vinden. axe-core 4.12, de versie die nu
wordt meegeleverd, heeft ongeveer 60 regels voor niveau A, 7 voor AA en 3 voor
AAA, dus een geslaagde AAA-scan dekt een klein deel van wat AAA vraagt. Het
heeft geen eigen regels voor 2.2 A, waarvan de scan dus dezelfde is als
2.1 A.

## Een Toegankelijkheidsstap

Een Toegankelijkheidsstap scant de pagina op dat punt in de kaart. De
formulering bepaalt de norm en de ernst die de stap laat mislukken (`minor`,
`moderate`, `serious`, `critical`): `page meets WCAG 2.2 AAA`, `no serious accessibility
problems`. Zonder versie is het 2.1, zonder niveau AA. In de webapp hebben de
**Details** van de stap een lijst voor de norm en een voor wat laat mislukken.
De opties geven fijnere controle:

```yaml
- type: accessibility
  text: the checkout form is accessible
  options:
    standard: wcag22aa
    fail_on: serious
    scope: "#checkout"
    disabled_rules: [color-contrast]
```

## Controleren terwijl de kaart draait

Een kaart kan ook elke run de pagina's laten scannen die hij bezoekt, zonder
een stap ervoor. Zet **Toegankelijkheid controleren terwijl de kaart draait**
aan in de instellingen ervan, of schrijf het in het bestand van de kaart:

```yaml
accessibility:
  standard: wcag21aa      # any standard from the table above
  fail_on: serious        # default: minor, so any problem fails the card
  report_only: false      # true: list the problems, never fail
  scan: pages             # pages: each new page or screen. steps: also after
                          # every step that acts, which finds dialogs and is slower
```

- Een pagina telt als nieuw als het adres, de titel of de koppen zijn
  veranderd. Dat wordt na elke stap bekeken, omdat de volgende pagina vaak een
  moment na de klik komt, terwijl er al een controle op wacht.
- Een probleem laat de kaart mislukken, maar de stappen ervan lopen toch tot
  het einde door.
- Elk probleem (een regel die een element overtreedt) wordt één keer per run
  gemeld, ook als de pagina ervan voor elke datarij opnieuw wordt geopend.
- In de rapporten verschijnen de scans naast de stap waarna ze kwamen,
  gemarkeerd met een plusteken, en ze tellen in het dashboard mee zoals elke
  Toegankelijkheidsstap.
- De scans draaien als de stappen worden afgespeeld, niet terwijl Claude de
  stappen van een vrije kaart uitwerkt.

Om met elke kaart te scannen zonder hem te wijzigen:

```bash
uv run sentinel run my-card --accessibility wcag22aa
uv run pytest cards --sentinel-accessibility wcag21aaa
```

Elke overtreding wordt gemeld met de ernst, de betrokken elementen en een link
naar de oplossing.

## Eén pagina, zonder kaart

**Toegankelijkheid**, onder **Controles** in het menu, scant één webpagina
zonder kaart. Typ het adres, kies de **Browsersessie** (een schone, of een
bewaard profiel om een pagina achter een aanmelding te bereiken) en de
**Norm en niveau**, en druk op **Pagina controleren**. De pagina opent in de
browser waarin een kaart draait, uit het zicht tenzij **Zijn venster tonen**
aan staat, en de problemen staan er zoals in het rapport van een run.
**Bewaren als kaart** bewaart de controle als kaart met één Navigeren-stap en
de scan aan, om hem opnieuw of in CI te draaien.

## De webapp zelf

De pagina's van Sentinel worden gehouden aan wat het op andere sites
controleert. Een test scant elke pagina met dezelfde scan als een kaart, voor
WCAG 2.2 op niveau A en AA en voor wat de scan goede praktijken noemt, met de
lichte en de donkere kant van het thema, en verwacht dat die niets vindt.

- **Toetsenbord.** Elke pagina werkt zonder muis. De eerste druk op Tab toont
  **Ga naar de inhoud**, dat de bovenste balk en het menu overslaat. Wat de
  focus heeft, krijgt een ring. Een kaart en een run openen vanaf hun naam,
  die een link is; een rij in het netwerklog opent vanaf het pad.
- **De Inspector.** Het beeld van een pagina of scherm vraagt om een
  aanwijzer. **Elk element** eronder toont dezelfde elementen, en elke rij is
  te bereiken met Tab en te kiezen met Enter.
- **Schermlezers.** Een pagina zegt in welke taal ze is, heeft een
  hoofdtitel, en elke knop die alleen een pictogram toont, heeft een naam.
- **Kleur.** Tekst houdt een contrast van 4,5 op 1 of meer in elk thema, en
  een resultaat wordt aangegeven met een pictogram en een woord, niet alleen
  met een kleur. **Instellingen › Weergave** biedt kleuren voor kleurenblinde
  mensen: zie [Instellingen](settings.md#appearance).
- **Beweging.** Een browser die om minder beweging vraagt, krijgt pagina's die
  niet invagen en niet bewegen.

Een scan kan niet alles beoordelen: of een naam zinnig is, of of de volgorde
van de Tab-toets de betekenis van een pagina volgt, vraagt om een mens.
