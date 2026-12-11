# Cartões iOS

Parte da [documentação do Sentinel em português](README.md).

Um cartão iOS testa um aplicativo num simulador de iPhone. Ele é escrito como
um cartão Android, e como um cartão web: os mesmos tipos de passo e
verificações, passos em palavras simples que o Claude compila uma vez, e
reproduções sem IA.

```yaml
name: Search for a record
platform: ios
app:
  id: com.example.shop          # the app's bundle id
steps:
- type: action
  text: search for blue
- type: assert
  text: the status says 3 records
- type: action
  text: open Blue Train
- type: action
  text: go back
```

## O que ele precisa

- **Um Mac com Xcode**, e **um simulador em execução**: inicie um pelo Xcode
  (Open Developer Tool › Simulator), ou com `xcrun simctl boot "iPhone 17"`.
- **[Appium](https://appium.io)** com seu driver iOS:
  `npm install -g appium`, depois `appium driver install xcuitest`.

`uv run sentinel health ios` diz quais deles estão no lugar: veja
[Verificação de saúde das plataformas](setup-mac.md#platform-health-check).
Instalá-los passo a passo:
[Preparar um Mac para Android e iOS](setup-mac.md).

Uma execução usa o simulador que está rodando, ou inicia o que ela cita (veja
[Dispositivos](devices.md)), sem a janela dele. A primeira execução num
simulador leva alguns minutos: o Appium constrói o aplicativo auxiliar que o
controla. As execuções seguintes começam em segundos.

```toml
[tool.sentinel.mobile]
ios_device = ""    # the id of a simulator, from 'xcrun simctl list devices'; empty: the one running
```

## O que muda em relação ao Android

| | No iOS |
|---|---|
| `app.id` | O bundle id do aplicativo |
| `app.file` | Uma pasta `.app` construída para o simulador, ou um `.zip` ou `.ipa` dela |
| `app.clear` | Com `app.file`, o aplicativo é removido e instalado de novo, num simulador e num iPhone. Sem ele, o que o aplicativo guardou é apagado: só num simulador. O que o aplicativo pôs nas chaves do sistema (keychain) fica nos dois casos |
| `app.device` | O id de um simulador |
| Teclas (`verb: press`) | `enter`, `home` e `back`. Um iPhone não tem tecla Voltar: `back` toca o botão de voltar da tela, e falha numa tela que não tem um |
| `verb: select` | Também gira uma roda de seleção até a linha que mostra o valor, escrito como a roda o mostra. O passo aponta para a roda, por exemplo `(//XCUIElementTypePickerWheel)[2]` para a segunda roda de uma data, ou para o campo que a abre. `verb: fill` numa roda também a gira |
| `verb: type`, `verb: fill` | O texto vai para o campo que recebe o teclado quando o elemento é tocado. Quando o iOS não indica nenhum campo, como num código digitado em caixas, vai para o elemento que o passo encontrou |
| `verb: scroll_to`, `value: bottom` | Desliza a página com impulsos até ela parar de se mover, por dois minutos no máximo |
| Verificação `url` | Compara `bundle id/title of the screen` |

Os localizadores leem o que o iOS diz de uma view:

| Estratégia | Corresponde a |
|---|---|
| `test_id` | O identificador de acessibilidade da view |
| `label` | O rótulo de acessibilidade dela, que o VoiceOver lê |
| `role` | O que ela é (`button`, `link`, `textbox`, `text`, `heading`, `switch`, `img`, `slider`, `combobox`, `list`, `dialog`), com `name` como o texto dela |
| `text` | O rótulo dela; num campo, o que há dentro |
| `placeholder` | O texto de exemplo de um campo vazio |
| `xpath` | Um caminho pelas views, como `//XCUIElementTypeButton[@name='buy']` |

Deslizar, toques longos, rolar até um elemento mais abaixo e usar a API no
mesmo cartão funcionam como no Android.

## O aplicativo de demonstração e seu cartão de exemplo

O aplicativo de demonstração Record Shop existe também para iOS. **Example:
Record shop app (iOS)** o instala no simulador em execução
(`file: sentinel:record-shop-ios.zip`) e roda os mesmos passos do exemplo
Android. O código-fonte e o script de build dele estão em `demo_app/ios/`.

## O que os cartões iOS ainda não fazem

- Um iPhone de verdade pode ser escolhido e uma execução assina para a sua
  equipe da Apple (veja [Dispositivos reais](devices.md#real-devices)), mas
  não havia um iPhone de verdade à mão para testar: os cartões iOS foram
  construídos e testados em simuladores.
- Um simulador só é iniciado por uma execução quando a execução o cita: veja
  [Dispositivos](devices.md).
- Como no Android: sem verificações de acessibilidade, verificações de
  localização, passos de extração nem cartões livres.
