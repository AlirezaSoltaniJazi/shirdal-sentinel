# Navegador, janela e sessões

Parte da [documentação do Sentinel em português](README.md).

**Navegador.** Escolhido na página Configurações (ou com
`[tool.sentinel.browser] name`), e um cartão pode fazer a escolha por conta
própria (`session: {browser: edge}`):

| Nome | Navegador | Vem de |
|---|---|---|
| `chrome` (padrão) | Google Chrome | Instalado no seu computador |
| `edge` | Microsoft Edge | Instalado no seu computador |
| `firefox` | Firefox | A versão própria do Playwright |
| `webkit` | O motor do Safari, WebKit | A versão própria do Playwright; não o próprio aplicativo Safari |
| `chromium` | Chromium | A versão própria do Playwright |
| `chrome-beta`, `chrome-canary`, `edge-beta`, `edge-dev` | As versões que vêm depois da estável | Instalado no seu computador |

Os passos compilados não estão presos a um navegador, então o mesmo cartão roda
em todos. `uv run playwright install webkit firefox chromium` baixa as versões
do Playwright.

**Versão do navegador.** A versão de um navegador é a que está instalada.
Chrome e Edge rodam como estão no computador, e seus canais Beta, Dev e Canary
são navegadores próprios na lista acima. Chromium, Firefox e WebKit vêm com o
Playwright, uma versão fixa por versão do Playwright (a página Sistema mostra
qual). Para usar outra versão, aponte `[tool.sentinel.browser] executable_path`
para o programa desse navegador; ele precisa ser da mesma família de `name`.

**Dispositivo (modo responsivo).** `device` e `landscape`: três tamanhos de
desktop e um personalizado, 41 celulares e 6 tablets, do iPhone SE ao iPhone
17 Pro Max e do Pixel 5 ao Pixel 10 Pro XL, além das linhas Galaxy S, A, Z e
Tab. Celulares e tablets usam o tamanho de tela, o user agent, a densidade de
pixels e a entrada por toque da lista de dispositivos do Playwright, como o
modo responsivo do Chrome. O Firefox aplica o tamanho, o user agent e o toque,
mas não consegue passar uma página para o layout móvel. Uma página precisa de
uma tag `<meta name="viewport">` para se organizar na largura de um celular,
como num celular de verdade. Um cartão pode ter um dispositivo próprio
(`session: {device: iphone-16}`).

**User agent.** `user_agent` substitui o que o navegador diz a um site que é,
para o projeto ou para um cartão (`session: {user_agent: "MyBot/1.0"}`).

**Conexão com a internet.** `network`: `strong` (sem lentidão, o padrão),
`medium` (1,6 Mbit/s, 150 ms de atraso), `weak` (500 kbit/s, 400 ms de atraso)
ou `offline`. Offline funciona em todos os navegadores; deixar a conexão lenta
só pode ser pedido ao Chrome, ao Edge e ao Chromium, e uma execução em outro
navegador avisa e não começa. Um passo pode mudar a conexão no meio de um
cartão (veja [Ações no próprio navegador](../steps.md#actions-on-the-browser-itself)).

**Janela.** Cada cartão escolhe **Janela visível (headed)**, o padrão, ou
**Oculto (headless)** nas configurações do cartão (`session: {headless: true}`
no arquivo). `--sentinel-headless` e `--sentinel-headed` valem por cima de
todos os cartões durante uma sessão. Numa máquina sem tela, como a CI, os
cartões rodam sempre em headless.

**Sessão.** Um cartão roda por padrão numa **sessão limpa**: um perfil
descartável, sem cookies. Para testar atrás de um login, crie um **perfil
salvo** na página Perfis (ou
`uv run sentinel profile open work --url https://example.com/login`), entre à
mão, feche a janela e escolha o perfil nas configurações do cartão. A **página
inicial** de um perfil é salva com ele e abre toda vez que você abre o
navegador do perfil. O nome e a página inicial podem ser mudados depois na
página Perfis: cada perfil é guardado sob um id fixo, então renomeá-lo mantém
os logins e os cartões que o usam. Os logins ficam separados para cada
navegador. O Sentinel guarda também os cookies de sessão do perfil, que um
navegador normalmente esquece ao fechar, de modo que os logins que vivem só
neles duram até o próprio site encerrar a sessão.
