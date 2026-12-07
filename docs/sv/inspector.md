# Inspector

Del av [Sentinels dokumentation på svenska](README.md).

Vilken lokator hittar ett element? Inspector visar en sida i en webbläsare,
eller skärmen på en enhet, som en bild. Tryck på ett element och du får dess
lokatorer. Öppna den med **Inspector** på sidan Kort, eller med
Inspector-knappen på raden för en körande enhet på sidan Enheter, och välj en
webbläsare eller en enhet högst upp.

- **Välja ett element.** Tryck på ett element i bilden. Sidan markerar det och
  visar vad det är: dess sort, id, text, etikett, tips och tillstånd. Under
  finns lokatorerna som hittar det och inget annat, i den ordning ett kort
  provar dem: den första är huvudlokatorn, resten dess reserver.
- **Ett tryck på en del av en kontroll väljer kontrollen.** En knapp är ofta
  gjord av mindre bitar, som en span som ritar dess ord. Id:t, namnet och test
  id:t (`data-testid`) sitter på knappen, så ett tryck var som helst i en
  knapp, en länk eller ett fält väljer den, och ett tryck på en etikett väljer
  dess fält. **Välj bara den delen** ger sedan själva biten. En bit med eget
  test id väljs som den är.
- **Vad som håller det** väljer elementet som det valda ligger i, som raden
  för en text. **Alla element** listar dem alla, för ett element som är svårt
  att nå.
- **Lägg till i ett kort** gör det till ett steg: ett klick eller tryck,
  skriven text, en kontroll att det är synligt, eller en kontroll av vad det
  visar. Steget hamnar sist i ett kort för den plattformen, eller i ett nytt
  kort: för appen på skärmen, eller ett som först öppnar sidan.
- Kopieringsknappen bredvid en lokator kopierar den som `locator: {...}`, att
  klistra in i ett stegs val under **Detaljer**.
- **Spara som ett element** sparar det valda elementet under ett namn i
  biblioteket med [sparade element](saved-elements.md), för den här
  plattformen eller som gemensamt, så att steg använder det med det namnet.
- **Klicka på sidan** (på en enhet: **Tryck på skärmen**) gör ett tryck på
  bilden till ett klick eller ett tryck. Pilarna rullar eller sveper, och
  knapparna bredvid går tillbaka, trycker Enter, laddar om sidan eller trycker
  Hem. Text som skrivs under går till fältet som har markören. Efter var och
  en av dessa handlingar läses bilden igen. **Titta igen** läser den igen
  efter en ändring som skedde av sig själv.

**Ta tid på dem**, ovanför lokatorerna för ett valt element, provar var och en
nu och skriver bredvid hur lång tid sökningen tog: mittvärdet av fem försök,
och hur många element den hittar när det inte är ett.

- **I en webbläsare** tillfrågas sidan för varje lokator, så var och en har
  sin egen tid, och en långsam syns.
- **På en enhet** läser Sentinel skärmen en gång och söker i det den läste.
  Läsningen tar nästan all tid och är densamma oavsett lokator: sidan säger hur
  lång tid den tog, och tiden bredvid varje lokator är bara sökningen. På en
  enhet är alltså ingen lokator den långsamma, och den man ska välja är den
  som fortsätter att hitta elementet när appen ändras: ett id före en text, en
  text före en sökväg.

Ett steg som läggs till här bär sina lokatorer som val, så det använder aldrig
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

Varje lokator provas på sidan eller skärmen innan den listas, som lokatorerna
i ett kompilerat steg: ett id eller ett namn som flera element delar utelämnas.
Ett element utan eget id, egen text eller etikett hittas bara genom sin plats
i trädet, vilket går sönder när layouten ändras.

**En webbläsare.** Skriv en adress och tryck **Öppna**. Webbläsaren är den som
ett kort körs i, enligt inställningarna, och **Webbläsarsession** öppnar den
med en sparad profil, redan inloggad. Den har inget fönster: bilden på sidan
är webbläsaren. **Visa dess fönster** öppnar den med ett eget fönster, för att
använda sidan där också; tryck sedan **Titta igen**. Det som listas är det som
syns i fönstret: rulla för att nå resten. Det som ligger i en inbäddad sida
(en iframe) listas inte: ramen är ett enda element.

**En enhet.** Sidan behöver Appium, som korten, och håller enheten så länge
den är öppen. Att titta ändrar ingenting på enheten. Ett kort som körs på den
enheten tar över den; **Titta igen** ansluter till enheten igen.

**Skärmbilder och inspelningar.** **Ta en skärmbild** och
**Starta inspelningen**, högst upp, fångar sidan eller skärmen som Inspector
visar; **Stoppa inspelningen** avslutar inspelningen. Båda sparas i
biblioteket [Skärmklipp](captures.md) och namnges som sidan Skärmklipp namnger
sina. En riktig iPhone fångas bara här: Appium spelar in den, högst en
halvtimme, med ett program som heter `ffmpeg`. En Appium som Sentinel startar
får låna den FFmpeg som följer med Sentinel; en som du startar själv behöver
FFmpeg i sin PATH (`brew install ffmpeg`). En Android-enhet och en
iOS-simulator spelas in som sidan Skärmklipp spelar in dem.

Provat här i Chrome med demowebbplatsen, och på en Android 16-emulator och en
iOS 26.5-simulator med demoappen Record Shop: på var och en klarade ett kort
som byggts bara med Inspector sig utan AI. Inte provat: en riktig telefon; en
riktig iPhone.
