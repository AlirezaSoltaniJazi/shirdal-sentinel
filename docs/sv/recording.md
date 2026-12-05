# Spela in ett flöde

En del av [dokumentationen för Sentinel på svenska](README.md).

I stället för att skriva steg kan du göra flödet själv och låta Sentinel skriva
dem. Tryck **Spela in ett flöde** på sidan Kort, eller från kommandoraden:

```bash
uv run sentinel record "Order a record" --url http://127.0.0.1:8765
uv run sentinel record "Check an order" --url example.com --profile work
```

Ett webbläsarfönster öppnas med Playwrights inspelare påslagen. Varje klick,
skriven text, valt alternativ och ikryssad ruta blir ett steg. Det lilla
verktygsfältet högst upp på sidan lägger till kontroller: att ett element är
synligt, vilken text det visar eller vilket värde det har. Stäng
webbläsarfönstret så öppnas det nya kortet.

- **Ingen AI används.** Varje steg har den lokator som inspelaren hittade, som
  handskrivna alternativ, så kortet spelas upp direkt med **Kör**.
- Webbläsaren är den som ett kort skulle köras i: webbläsaren och enheten från
  inställningarna, och den sparade profil du valde, redan inloggad.
- Enter som trycks i ett fält du just fyllt i blir en del av det steget
  (`submit: true`), och klicket som bara satte markören i ett fält tas bort.
- Ett lösenord som skrivs i ett fält som heter ”password” sparas inte. Steget
  får `{{password}}`, och kortet en hemlighet med det namnet, läst från en
  variabel uppkallad efter kortet: se
  [Hemligheter och variabler](../secrets-and-variables.md#secrets-and-variables).
  Annan skriven text sparas som du skrev den.
- Bara den första fliken spelas in. Åtgärder i en annan flik eller ett annat
  fönster, filuppladdningar och snapshot-kontroller utelämnas, och kortets
  beskrivning säger det.
- Ett element som hittas inuti ett annat, som ”knappen i raden Beta”, behåller
  den selektor som inspelaren använde, skriven som en `css`-lokator med `>>`
  mellan sina delar.

Inspelningen använder Playwrights egen inspelare, startad genom ett internt
anrop som Playwrights Python-paket inte dokumenterar. Om en
Playwright-uppdatering ändrar det säger `sentinel record` det, och
`tests/test_record_browser.py` misslyckas.

## Spela in ett flöde i en app

Ett flöde i en Android- eller iOS-app spelas in i [Inspector](../inspector.md).
Öppna appen på enheten, öppna Inspector för den enheten (**Spela in ett flöde**
på sidan Kort tar dig dit från en Android- eller iOS-del) och tryck **Spela in
ett flöde**. Appen öppnas på nytt från början, som en körning öppnar den.
Därefter skrivs det ner vad du gör med enheten från sidan:

| Du gör | Steget |
|---|---|
| Trycker på ett element i bilden | `tap the button Search`, med elementets lokatorer |
| Skriver en text | `type "blue" into the textbox Search records`; trycket som satte markören i fältet tas bort |
| Trycker Enter efter att ha skrivit | Skrivsteget får `submit: true` |
| Sveper, eller trycker Bakåt eller Hem | `swipe up`, `press back` |
| Väljer ett element och trycker **Lägg till i inspelningen** | En kontroll: att det syns, eller vad det säger |

Stegen visas bredvid bilden när de kommer, vart och ett med en knapp som tar
bort det igen. **Stoppa och spara** frågar efter ett namn och sparar dem som ett
nytt kort för den plattformen, för appen som var på skärmen. **Släng** avslutar
inspelningen och behåller ingenting.

- **Ingen AI används.** Varje steg har sina lokatorer, den första och dess
  reserver, så kortet spelas upp direkt med **Kör**.
- En text som skrivs i ett lösenordsfält sparas inte. Steget får
  `{{password}}` och kortet en hemlighet med det namnet, som i en webbläsare.
- Bara det som görs från sidan skrivs ner. Det du gör i emulatorns eget fönster,
  eller på själva telefonen, syns inte: tryck **Titta igen** efteråt, så
  fortsätter inspelningen därifrån.
- Ett tryck där enheten inte beskriver något element behålls inte, och kortets
  beskrivning säger det. Långa tryck och dubbeltryck spelas inte in: lägg till
  ett sådant steg för hand.

- En iPhone säger inte vilket fält som har markören: på iOS skrivs en skriven
  text ner när dess fält trycktes på först.

Provat här med demoappen Record Shop: på en Android 16-emulator ett flöde på fem
steg inspelat från sidan, och på en iOS 26.5-simulator samma flöde gjort genom
Inspector av ett skript. Båda sparades och kördes utan AI.
