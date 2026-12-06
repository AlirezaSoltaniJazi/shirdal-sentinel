# Tilgjengelighet

Del av [Sentinel-dokumentasjonen på norsk](README.md).

Tilgjengelighet sjekkes med [axe-core](https://github.com/dequelabs/axe-core),
som kjører i siden og ikke trenger KI.

## Nivåer

WCAG har tre nivåer, og hvert omfatter nivåene under: **A** (minimum), **AA**
(det de fleste lover og kontrakter krever) og **AAA** (det strengeste). Det
har også versjoner, der hver beholder reglene fra de forrige. Hver
kombinasjon kan velges:

| | A | AA | AAA |
|---|---|---|---|
| WCAG 2.0 | `wcag2a` | `wcag2aa` | `wcag2aaa` |
| WCAG 2.1 | `wcag21a` | `wcag21aa` (standard) | `wcag21aaa` |
| WCAG 2.2 | `wcag22a` | `wcag22aa` | `wcag22aaa` |

`best-practice` kjører rådene fra axe-core som ikke er en del av WCAG.

En skanning finner bare det et verktøy kan finne. axe-core 4.12, versjonen som
følger med i dag, har rundt 60 regler for nivå A, 7 for AA og 3 for AAA, så en
bestått AAA-skanning dekker en liten del av det AAA krever. Den har ingen egne
regler for 2.2 A, så skanningen der er den samme som for 2.1 A.

## Et Tilgjengelighet-trinn

Et Tilgjengelighet-trinn skanner siden på det stedet i kortet. Formuleringen
setter standarden og alvorlighetsgraden som får trinnet til å feile (`minor`,
`moderate`, `serious`, `critical`): `page meets WCAG 2.2 AAA`, `no serious accessibility
problems`. Uten versjon gjelder 2.1, og uten nivå AA. I nettappen har
trinnets **Detaljer** en liste for standarden og en for hva som feiler.
Valgene gir finere kontroll:

```yaml
- type: accessibility
  text: the checkout form is accessible
  options:
    standard: wcag22aa
    fail_on: serious
    scope: "#checkout"
    disabled_rules: [color-contrast]
```

## Sjekke mens kortet kjører

Et kort kan også la hver kjøring skanne sidene den besøker, uten et trinn for
det. Slå på **Sjekk tilgjengelighet mens kortet kjører** i innstillingene,
eller skriv det i kortets fil:

```yaml
accessibility:
  standard: wcag21aa      # any standard from the table above
  fail_on: serious        # default: minor, so any problem fails the card
  report_only: false      # true: list the problems, never fail
  scan: pages             # pages: each new page or screen. steps: also after
                          # every step that acts, which finds dialogs and is slower
```

- En side regnes som ny når adressen, tittelen eller overskriftene er
  endret. Det sjekkes etter hvert trinn, fordi neste side ofte kommer et
  øyeblikk etter klikket, når en sjekk allerede venter på den.
- Et problem får kortet til å feile, men trinnene kjører likevel til
  slutten.
- Hvert problem (en regel et element bryter) rapporteres én gang per kjøring,
  også når siden åpnes på nytt for hver datarad.
- I rapportene vises skanningene ved siden av trinnet de kom etter, merket med
  et plusstegn, og de teller i oversikten som ethvert
  Tilgjengelighet-trinn.
- Skanningene kjører når trinnene spilles av, ikke mens Claude utarbeider
  trinnene til et fritt kort.

For å skanne med hvilket som helst kort uten å endre det:

```bash
uv run sentinel run my-card --accessibility wcag22aa
uv run pytest cards --sentinel-accessibility wcag21aaa
```

Hvert brudd rapporteres med alvorlighetsgrad, elementene det gjelder og en
lenke til rettelsen.

## Én side, uten kort

**Tilgjengelighet**, under **Sjekker** i menyen, skanner én nettside uten
kort. Skriv adressen, velg **Nettleserøkt** (en ren økt, eller en lagret
profil for å nå en side bak en innlogging) og **Standard og nivå**, og trykk
**Sjekk siden**. Siden åpnes i nettleseren et kort kjører i, ute av syne med
mindre **Vis vinduet** er på, og problemene listes som i rapporten fra en
kjøring. **Behold som kort** lagrer sjekken som et kort med ett Naviger-steg
og skanningen slått på, for å kjøre den igjen eller i CI.

## Selve nettappen

Sentinels sider holdes til det den sjekker på andre nettsteder. En test
skanner hver side med samme skanning som et kort, for WCAG 2.2 på nivå A og AA
og for det skanningen kaller god praksis, med både den lyse og den mørke siden
av temaet, og forventer at den ikke finner noe.

- **Tastatur.** Hver side kan brukes uten mus. Første trykk på Tab viser
  **Hopp til innholdet**, som hopper over den øverste linjen og menyen. Det
  som har fokus, får en ring rundt seg. Et kort og en kjøring åpnes fra
  navnet, som er en lenke; en rad i nettverksloggen åpnes fra stien.
- **Inspector.** Bildet av en side eller skjerm krever en peker. **Alle
  elementer** under det viser de samme elementene, og hver rad nås med Tab og
  velges med Enter.
- **Skjermlesere.** En side oppgir språket sitt, har en hovedtittel, og hver
  knapp som bare viser et ikon, har et navn.
- **Farge.** Tekst holder en kontrast på 4,5 til 1 eller mer i hvert tema, og
  et resultat vises med et ikon og et ord i tillegg til en farge.
  **Innstillinger › Utseende** tilbyr farger for fargeblinde: se
  [Innstillinger](settings.md#appearance).
- **Bevegelse.** En nettleser som ber om mindre bevegelse, får sider som ikke
  tones inn og ikke beveger seg.

En skanning kan ikke vurdere alt: om et navn gir mening, eller om rekkefølgen
for Tab-tasten følger meningen i en side, krever et menneske.
