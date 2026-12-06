# Cartões Android

Faz parte da [documentação do Sentinel em português](README.md).

Um cartão Android testa um app num telefone, num tablet ou num emulador. Ele é
escrito como um cartão web: os mesmos tipos de passo, as mesmas verificações,
passos em palavras simples que o Claude compila uma vez, e que são
reproduzidos sem IA.

```yaml
name: Search for a record
platform: android
app:
  id: com.example.shop          # the app's package name
steps:
- type: action
  text: search for blue
- type: assert
  text: the status says 3 records
- type: action
  text: open Blue Train
- type: assert
  text: the add to basket button is enabled
```

No app web, escolha **Android** na página Cartões e pressione
**Novo cartão**.

## Do que ele precisa

- **Um dispositivo**: um emulador do Device Manager do Android Studio, ou um
  telefone com a depuração USB ligada. `adb devices` precisa listá-lo.
- **[Appium](https://appium.io)** com o seu driver Android:
  `npm install -g appium`, depois `appium driver install uiautomator2`. O
  Appium precisa de Java e do SDK do Android (`ANDROID_HOME`).

O Sentinel conversa com o Appium por conta própria e não adiciona nenhum
pacote Python para isso. Quando o Appium não está rodando, uma execução o
inicia e o para de novo depois.
[Preparar um Mac para Android e iOS](setup-mac.md)
mostra como instalar tudo isso, passo a passo.
`uv run sentinel health android` diz quais desses estão no lugar: veja
[Verificação de saúde das plataformas](setup-mac.md#platform-health-check).

**Configurações › Telefones, tablets e emuladores**, ou `pyproject.toml`:

```toml
[tool.sentinel.mobile]
appium_url = "http://127.0.0.1:4723"
start_appium = true     # start Appium for a run when nothing answers there
device = ""             # a serial number from 'adb devices'; empty: the one connected
```

## O app de um cartão

| `app` | O que é |
|---|---|
| `id` | O nome do pacote do app, como `com.example.shop`. A execução abre este app antes do primeiro passo |
| `file` | Um arquivo `.apk` para instalar primeiro, como caminho a partir da pasta do projeto. Vazio: o app já está no dispositivo |
| `clear: true` | Os dados do app são apagados antes da execução, para que ele comece como depois de instalado |
| `device` | O dispositivo onde rodar, pelo número de série. Vazio: como dizem as configurações |

## Passos num app

| Passo | Num app |
|---|---|
| Navegar | `open the app` inicia o app do cartão do zero. Com um link (`open shop://records/8`) o app abre esse link; com um nome de pacote (`open com.android.settings`) esse app vem para a frente |
| Ação | `click` toca, `fill` digita num campo (e com `submit` pressiona Enter), `clear`, `check` e `uncheck` para um interruptor ou uma caixa, `select`, `double_click`, `wait`, `wait_until`, e as de baixo |
| Verificação | `visible`, `hidden`, `enabled`, `disabled`, `checked`, `unchecked`, `focused`, `text`, `each_text`, `count`, `value` e `attribute`. `url` compara `package/activity`, a tela em que o app está |

Ações que só um app tem, também oferecidas como ações prontas:

| Opções | O que faz |
|---|---|
| `verb: press`, `value: back` | Pressiona uma tecla do dispositivo: `back`, `home`, `enter`, `search`, `tab`, `delete`, `menu`, `recents` e as setas |
| `verb: swipe`, `value: up` | Arrasta um dedo para `up`, `down`, `left` ou `right`. Para cima mostra o que está mais embaixo. Com um localizador, dentro dessa lista |
| `verb: long_press` | Segura um dedo sobre um elemento |

**Rolagem.** Um app só mantém a parte de uma lista longa que está aparecendo.
Um passo cujo elemento não está na tela rola para baixo, depois para cima de
novo, procurando-o, antes de falhar. Um passo marcado `optional` e uma
verificação de pulo não fazem isso.

## Localizadores num app

As mesmas estratégias de uma página, lidas do que o Android diz sobre uma
view:

| Estratégia | Encontra | Exemplo |
|---|---|---|
| `test_id` | O id da view, com ou sem o seu pacote | `{strategy: test_id, value: search_button}` |
| `label` | A sua descrição de conteúdo, que um leitor de tela fala | `{strategy: label, value: Open basket}` |
| `role` | O que ela é (`button`, `textbox`, `text`, `heading`, `switch`, `checkbox`, `radio`, `img`, `combobox`, `slider`, `list`), com `name` como o seu texto | `{strategy: role, value: button, name: Search}` |
| `text` | O seu texto | `{strategy: text, value: Blue Train}` |
| `placeholder` | A dica de um campo vazio | `{strategy: placeholder, value: Search records}` |
| `xpath` | Um caminho pelas views, ou condições sobre os seus atributos | `{strategy: xpath, value: "//*[contains(@text, 'Box')]"}` |

CSS, alt e title pertencem às páginas web e não encontram nada num app. Quando
o Claude compila um passo, o id de uma view é tentado primeiro: ele se mantém
quando a redação muda. Os outros localizadores ficam como alternativas, como
numa página.

## Um cartão em várias plataformas

Uma requisição roda na API em qualquer cartão, então um cartão Android pode
preparar os seus dados pela API e verificar o app, com os valores que o passo
de API guardou. Um passo de um cartão web pode nomear `platform: android`, e a
execução então abre o navegador e o app.

```yaml
name: An order placed through the API shows in the app
platform: android
app: {id: com.example.shop}
start_url: https://shop.example      # where a request's path is added
steps:
- type: request
  text: POST /api/orders
  options:
    body: {record_id: 8}
    save: {record: body.record}
- type: action
  text: open my orders
- type: assert
  text: the order of {{record}} is listed
```

## O app de demonstração e o seu cartão de exemplo

O Sentinel vem com um pequeno app Android, a Record Shop, assim como o site de
demonstração para os cartões web. **Example: Record shop app (Android)** o
instala no dispositivo conectado e roda nele: o cartão o nomeia como
`file: sentinel:record-shop.apk`. O código-fonte e o script de build ficam em
`demo_app/android/`.

## Onde não há dispositivo

Um cartão Android ou iOS que não encontra o Appium ou um dispositivo não
passa: termina com um erro que diz o que falta. A plataforma de um cartão é um
marcador do pytest, então uma máquina sem dispositivo, como a maioria das
máquinas de CI, deixa esses cartões de fora:

```bash
uv run pytest cards -m "not android and not ios"
```

## O que os cartões Android ainda não fazem

- Varreduras de acessibilidade, verificações de localização e passos de
  extração só funcionam num navegador, e o `sentinel check` avisa isso.
- Um cartão livre só funciona num navegador.
- O que está dentro de uma web view de um app só é visto até onde o Android o
  descreve.
- Um emulador só é iniciado por uma execução quando a execução o nomeia: veja
  [Dispositivos](../devices.md).
