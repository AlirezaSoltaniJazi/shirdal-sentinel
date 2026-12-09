# Preparar um Mac para Android e iOS

Faz parte da [documentação do Sentinel em português](README.md).

## Preparar um Mac para Android e iOS

Cartões web e de API só precisam do Sentinel e de um navegador. Cartões
Android e iOS controlam um dispositivo via [Appium](https://appium.io), que
precisa das ferramentas abaixo. Instale-as uma vez. Os comandos usam o
[Homebrew](https://brew.sh): instale-o primeiro se `brew` não estiver lá.

Depois de cada passo, a **Verificação de saúde das plataformas** na página
Sistema, ou `uv run sentinel health`, diz o que está no lugar e o que ainda
falta.

### Para os dois: Node.js e Appium

```bash
brew install node          # brings npm, which installs Appium
npm install -g appium
```

Uma execução inicia o Appium sozinha, e o para depois, então não há nada para
deixar rodando.

### Android

1. **Android Studio**, que traz o SDK do Android, o `adb` e o emulador:

   ```bash
   brew install --cask android-studio
   ```

   Abra-o uma vez e deixe o assistente de configuração terminar: ele coloca o
   SDK em `~/Library/Android/sdk`.
2. **As ferramentas do SDK.** No Android Studio: Settings, Languages &
   Frameworks, Android SDK, SDK Tools. Marque **Android SDK Build-Tools**,
   **Android SDK Platform-Tools** e **Android Emulator**, e aplique.
3. **Dizer onde está o SDK.** O Appium o procura em `ANDROID_HOME`. Adicione
   estas linhas ao `~/.zshrc`:

   ```bash
   export ANDROID_HOME="$HOME/Library/Android/sdk"
   export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
   ```

   A segunda linha é para você: com ela, `adb devices` funciona num terminal.
4. **Java.** O Appium precisa de um Java em `JAVA_HOME`. O Android Studio traz
   um; a verificação de saúde o encontra e dá a linha `export JAVA_HOME=...`
   para copiar no `~/.zshrc`. Sem o do Android Studio:

   ```bash
   brew install openjdk@17
   export JAVA_HOME="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
   ```
5. **O driver Android do Appium:**

   ```bash
   appium driver install uiautomator2
   ```
6. **Um dispositivo.** Um emulador: Android Studio, Device Manager, o sinal de
   mais. Uma imagem de sistema sem Play Store («Google APIs») deixa o Sentinel
   ler os dados e a rede de qualquer app. Ou um telefone: ligue a depuração USB
   nas suas opções de desenvolvedor e conecte-o.

### iOS

Apps iOS só são testados num Mac: o Xcode não roda em nenhum outro lugar.

1. **Xcode**, da App Store. Abra-o uma vez e depois deixe-o terminar num
   terminal:

   ```bash
   sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
   sudo xcodebuild -license accept
   sudo xcodebuild -runFirstLaunch
   ```
2. **Um runtime do simulador iOS:** Xcode, Settings, Components, ou

   ```bash
   xcodebuild -downloadPlatform iOS
   ```
3. **O driver iOS do Appium:**

   ```bash
   appium driver install xcuitest
   ```
4. **Um dispositivo.** O runtime traz simuladores: inicie um na página
   Dispositivos. A primeira execução num simulador leva alguns minutos,
   enquanto o Appium monta o app auxiliar que o controla. Um iPhone real
   também precisa da sua equipe de desenvolvedores da Apple: veja
   [Dispositivos reais](devices.md#real-devices).

### Para os logs

| Para | Instalar |
|---|---|
| O log de rede de um dispositivo | `brew install mitmproxy`, ou `uv add "shirdal-sentinel[network]"` ao lado do Sentinel |
| O log de um iPhone real | `brew install libimobiledevice` |

O log de um dispositivo Android e de um simulador, um vídeo da tela do
dispositivo, e o log de rede e o console de um navegador não precisam de mais
nada.

### Verificar

Inicie o Sentinel num terminal novo, para que ele veja as linhas adicionadas
ao `~/.zshrc`, e olhe a verificação de saúde:

```bash
uv run sentinel health            # everything
uv run sentinel health android    # one platform; ends with 1 while something is missing
```

Cada plataforma deveria dizer **Pronto**. Depois inicie um dispositivo na
página Dispositivos e execute **Example: Record shop app (Android)** ou
**(iOS)**: ele instala o app de demonstração que vem com o Sentinel e roda
nele.

<a id="platform-health-check"></a>

## Verificação de saúde das plataformas

Está instalado tudo de que uma plataforma precisa? A página **Sistema**
responde por plataforma, e o `sentinel health` também. Cada item diz se está
no lugar, que versão é e como corrigi-lo, com o comando para copiar quando um
comando resolve. A verificação só olha: não instala nada e não muda nada.

| Plataforma | O que é procurado |
|---|---|
| Web | O navegador que as execuções usam, segundo as configurações, e os outros que um cartão pode pedir: Chrome, Edge, e Chromium, Firefox e WebKit do Playwright. O gravador de vídeo, necessário quando as execuções gravam vídeo |
| Android | O SDK do Android e se `ANDROID_HOME` aponta para ele, `adb`, as build tools do SDK, o programa do emulador, um dispositivo para rodar (um emulador ou um telefone), Java, Node.js, Appium e o seu driver `uiautomator2` |
| iOS | Xcode (completo, com a primeira abertura feita), um runtime do simulador iOS, um dispositivo para rodar (um simulador ou um iPhone), Node.js, Appium e o seu driver `xcuitest` |
| Extras | mitmproxy para o log de rede, e `idevicesyslog` para o log de um iPhone real |

Uma plataforma está **Pronto**, tem **coisas para corrigir**, ou está **Não
configurado**: a sua base (o SDK do Android, o Xcode) não está lá, o que não
é um defeito para quem testa só uma plataforma. Um item marcado como opcional
não segura uma plataforma.

A verificação olha de onde o Sentinel roda, então vê o que uma execução vê.
Uma ferramenta que só um terminal conhece (a sua pasta é adicionada ao `PATH`
pelo arquivo de inicialização desse terminal) falta quando o Sentinel foi
iniciado de outro lugar. Outras duas coisas que ela encontra e que passam
despercebidas com facilidade: um SDK que o Sentinel encontra no lugar de
sempre enquanto `ANDROID_HOME` não está definido, que é do que o Appium
precisa; e um `JAVA_HOME` que aponta para uma pasta sem Java.

Quando o Appium roda em outro computador (`appium_url`), só se verifica se ele
responde: os seus drivers não podem ser lidos daqui.

```bash
uv run sentinel health                 # every platform
uv run sentinel health android ios     # only these
uv run sentinel health web --json      # as JSON, for another program
```

O comando termina com 1 quando algo precisa ser corrigido. Uma plataforma
nunca configurada só conta quando é nomeada: num computador sem SDK do
Android, `sentinel health android` termina com 1 e `sentinel health` não.

A verificação funciona no macOS, no Linux e no Windows, e o que ela diz para
instalar algo serve para o sistema em que é executada. No Linux ela procura
também o KVM, de que o emulador do Android precisa. Testado à mão apenas num
Mac: para o Linux e o Windows, testes fazem as vezes desses sistemas.
