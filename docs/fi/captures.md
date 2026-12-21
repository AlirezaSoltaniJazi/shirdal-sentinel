# Kaappaukset

Osa [Sentinelin suomenkielistä dokumentaatiota](README.md).

Valikon kohdan **Tulokset** alla oleva sivu **Kaappaukset** ottaa
kuvakaappauksia ja näytön tallenteita ja säilyttää ne kirjastossa. Valitse,
mitä kaapataan, ja paina **Ota kuvakaappaus** tai **Aloita tallennus**, ja
tallennuksen lopuksi **Lopeta tallennus**. Jokainen kaappaus tallennetaan
asetuksissa valittuun kansioon ja muotoon nimellä, joka kertoo, mitä se
näyttää.

<a id="what-it-captures"></a>

## Mitä kaapataan

| Valinta | Mitä kaapataan | Miten |
|---|---|---|
| **Näyttö** | Koko näyttö, ikkuna tai välilehti | Selain, jossa verkkosovellus on auki, kysyy mikä |
| **Verkkosivu** | Verkkosivu omassa selainikkunassaan | Selain, jossa kortti ajetaan, puhtaassa istunnossa tai tallennetulla profiililla |
| **Android** | Käynnissä oleva emulaattori tai puhelin | Laitteen omat työkalut, `adb`:n kautta |
| **iOS-simulaattori** | Käynnissä oleva simulaattori | Xcoden `simctl` |

**Näyttö.** Selaimet antavat sivun kaapata näytön vain, kun se on auki
turvallisessa osoitteessa, joten avaa Sentinel osoitteessa `http://127.0.0.1`
tai `http://localhost`. Chrome, Edge, Firefox ja Safari osaavat kaikki.
**Tallenna myös ääni** ottaa mukaan välilehden tai tietokoneen äänen, kun
selain tarjoaa sitä. Tallennus päättyy painikkeesta **Lopeta tallennus** tai
kun lopetat jakamisen selaimen omasta palkista.

**Verkkosivu.** Kirjoita osoite ja paina **Avaa sivu**. Sivu avautuu näkyvään
ikkunaan, jossa käytät sitä tavalliseen tapaan: kirjaudut, vierität, avaat
valikon. Kuvakaappaus ja tallenne ovat siitä ikkunasta. **Sulje selain**
sulkee sen.

**Android ja iOS-simulaattori.** Käynnistä laite ensin Laitteet-sivulla; lista
näyttää käynnissä olevat laitteet, ja **Katso uudelleen** lukee sen uudestaan.
Android tallentaa kolmen minuutin osissa, jotka yhdistetään yhdeksi videoksi.
Oikea iPhone kaapataan [Inspectorista](inspector.md), joka tavoittaa sen
Appiumin kautta.

<a id="a-shortcut-for-a-screenshot"></a>

## Pikanäppäin kuvakaappaukselle

Pikanäppäin ottaa näytöstä kuvakaappauksen miltä tahansa Sentinelin sivulta.
Aseta se Asetukset-sivulla kohdassa **Kaappaukset**: napsauta kohdan
**Kuvakaappauksen pikanäppäin** alla olevaa kenttää ja paina sitten näppäimiä;
kenttä näyttää näppäimet, kun pidät niitä pohjassa. Pikanäppäin on `Ctrl`,
`Alt` tai `Command` yhdessä toisen näppäimen kanssa, tai toimintonäppäin. Se
koskee selainta, jossa olet, ja **Poista pikanäppäin** poistaa sen.

Paina näppäimiä, niin selain kysyy, mikä näyttö, ikkuna tai välilehti
kaapataan. Otettu kuva näytetään sitten sivun päällä: vedä sen alueen yli,
jonka haluat säilyttää, tai paina `Enter`, niin koko kuva säilytetään. `Esc` ei
ota kuvakaappausta. Kuva tallennetaan kirjastoon kuten muutkin. Näppäimet
kuullaan niin kauan kuin jokin Sentinelin sivu on etualalla: selain ei anna
sivulle näppäimiä, joita painetaan muualla.

<a id="file-names"></a>

## Tiedostojen nimet

Kaappauksen nimi on `image` tai `video`, sen jälkeen ottamisaika sekunnin
tarkkuudella ja sitten se, mitä kaappaus näyttää:

- laite: sen malli ja järjestelmä, kuten `Pixel-9-Android-16`;
- verkkosivu: selain ja sen versio, sen puhelimen tai tabletin jälkeen, jota
  selain jäljittelee, kun asetukset valitsevat sellaisen;
- näyttö: tietokoneen järjestelmä ja sen versio, kuten `macOS-27.2`.

```text
image-2026-12-06_15-30-45-Pixel-9-Android-16.png
video-2026-12-06_15-31-02-iPhone-17-iOS-26.5.mp4
image-2026-12-06_15-32-10-Chromium-143.0.7499.40.png
video-2026-12-06_15-33-00-macOS-27.2.mp4
```

Nimi, joka on jo käytössä, saa perään `-2`, `-3` ja niin edelleen.

<a id="formats-and-folder"></a>

## Muodot ja kansio

Asetetaan Asetukset-sivulla kohdassa **Kaappaukset** (tai kohdassa
`[tool.sentinel.screen_captures]`):

| Asetus | Valinnat | Aluksi |
|---|---|---|
| **Kansio** | Projektin sisällä, tai koko polku | `.sentinel/captures` |
| **Kuvat** | PNG, JPEG tai WebP | PNG |
| **JPEG- ja WebP-laatu** | 1–100 | 90 |
| **Videot** | MP4 (H.264), WebM (VP9) tai GIF | MP4 |

```toml
[tool.sentinel.screen_captures]
folder = ".sentinel/captures"
image_format = "png"     # png, jpeg or webp
image_quality = 90       # JPEG and WebP, from 1 to 100
video_format = "mp4"     # mp4, webm or gif
```

PNG pitää tekstin terävänä. MP4 toimii kaikkialla. GIF:ssä ei ole ääntä, ja se
mahtuu virheraporttiin. Sentinel muuntaa FFmpegillä, joka tulee sen mukana
paketissa `imageio-ffmpeg`: sitä varten ei asenneta mitään. Laitteen video on
jo MP4, joten se säilytetään sellaisenaan, kun MP4 on valittu.

<a id="the-library"></a>

## Kirjasto

Paneelin alla **Kirjasto** näyttää jokaisen kansion kaappauksen, uusimman
ensin. **Kuvat** ja **Videot** näyttävät vain yhden lajin, ja hakukenttä
löytää kaappauksen nimellä. Paina kaappausta nähdäksesi sen isona tai
toistaaksesi videon; siellä sen voi ladata tai poistaa. Ennen poistamista
kysytään. Myös tiedosto, jonka laitat kansioon itse, näkyy.

<a id="drawing-on-a-picture"></a>

## Piirtäminen kuvaan

Paina kirjaston kuvan kohdalla **Muokkaa**, niin voit piirtää siihen. Työkalut
ovat ylhäällä:

| Työkalu | Mitä se piirtää |
|---|---|
| **Nuoli**, **Laatikko**, **Ympyrä** | Vedetään kuvaan hiirellä |
| **Kynä** | Viivan sinne, minne hiiri kulkee |
| **Korostuskynä** | Läpikuultavan värinauhan tärkeän kohdan päälle |
| **Muistiinpano** | Tekstiä sinne, mihin napsautat, nauhalle, joka pitää sen luettavana |
| **Piilota yksityinen tieto** | Mustan laatikon salasanan, nimen tai osoitteen päälle |
| **Numeroitu vaihe**, **Valintamerkki**, **Risti**, **Huutomerkki**, **Kysymysmerkki** | Kuvakkeen sinne, mihin napsautat; vaiheet numeroituvat itsestään |

**Valitse ja siirrä** tarttuu muotoon, jotta voit siirtää sitä, muuttaa sen
kokoa tai kääntää sitä, ja sen jälkeen valittu väri tai viivan paksuus muuttaa
sitä. Delete-näppäin poistaa valitut muodot, `Ctrl+Z` kumoaa ja `Ctrl+Shift+Z`
tekee uudelleen (Macissa `Cmd`).

**Tallenna** säilyttää kuvan uutena kaappauksena alkuperäisen viereen, nimeen
lisättynä `-edited`, asetusten nimeämässä muodossa. Myös muodot säilytetään,
kansion kohdassa `.edits`: kun muokattu kuva avataan uudelleen, ne näkyvät yhä
siirrettävinä, ja tallennus korvaa kuvan. Alkuperäistä ei koskaan muuteta.
Muokkain perustuu [Fabric.js](https://fabricjs.com/)-kirjastoon, joka tulee
Sentinelin mukana.

<a id="cutting-a-video"></a>

## Videon leikkaaminen

Paina kirjaston videon kohdalla **Leikkaa**, niin voit lyhentää sen alkua ja
loppua tai poistaa siitä osia. Pysäytä video kohtaan, jossa osa alkaa tai
päättyy; kunkin ajan vieressä oleva painike ottaa sen hetken, tai kirjoita
aika sekunteina.

| Kohta | Mitä se tekee |
|---|---|
| **Säilytä** | **Alku (sekuntia)** ja **Loppu (sekuntia)** lyhentävät alkua ja loppua |
| **Poista osa** | **Mistä (sekuntia)** ja **Mihin (sekuntia)** valitsevat osan, ja **Poista** poistaa sen; viereinen painike palauttaa sen |
| **Säilytä ääni** | Pois päältä video tallennetaan ilman ääntä |

Videon alla oleva palkki näyttää säilytettävät osat, ja toiston aikana
poistetut osat ohitetaan, joten video toistuu sellaisena kuin se tallennetaan.

**Tallenna** säilyttää leikatun videon uutena kaappauksena alkuperäisen
viereen, nimeen lisättynä `-edited`, asetusten nimeämässä muodossa; FFmpeg
leikkaa sen sekunnin kymmenyksen tarkkuudella. Myös leikkaukset säilytetään,
kohdassa `.edits`: kun leikattu video avataan uudelleen, siinä näkyy
alkuperäinen samoin leikkauksin, ja tallennus leikkaa sen uudelleen.
