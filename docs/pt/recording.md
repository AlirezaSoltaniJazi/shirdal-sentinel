# Gravar um fluxo

Parte da [documentação do Sentinel em português](README.md).

Em vez de escrever passos, você pode fazer o fluxo você mesmo e deixar o
Sentinel escrevê-los. Na página Cartões, pressione **Gravar um fluxo**, ou pela
linha de comando:

```bash
uv run sentinel record "Order a record" --url http://127.0.0.1:8765
uv run sentinel record "Check an order" --url example.com --profile work
```

Uma janela do navegador se abre com o gravador do Playwright ligado. Cada
clique, texto digitado, opção escolhida e caixa marcada vira um passo. A
pequena barra de ferramentas no topo da página acrescenta verificações: que um
elemento está visível, que texto ele mostra ou que valor ele tem. Feche a
janela do navegador e o novo cartão se abre.

- **Nenhuma IA é usada.** Cada passo traz o localizador que o gravador
  encontrou, como opções escritas à mão, então o cartão é reproduzido na hora
  com **Executar**.
- O navegador é aquele em que um cartão rodaria: o navegador e o dispositivo
  das configurações, e o perfil salvo que você escolheu, já com login.
- Um Enter pressionado num campo que você acabou de preencher passa a fazer
  parte desse passo (`submit: true`), e o clique que só pôs o cursor num campo
  é descartado.
- Uma senha digitada num campo chamado "password" não é salva. O passo recebe
  `{{password}}`, e o cartão um segredo com esse nome, lido de uma variável com
  o nome do cartão: veja
  [Segredos e variáveis](../secrets-and-variables.md#secrets-and-variables). O
  resto do texto digitado é salvo como você digitou.
- Só a primeira aba é gravada. Ações em outra aba ou janela, envios de arquivo
  e verificações de snapshot ficam de fora, e a descrição do cartão diz isso.
- Um elemento encontrado dentro de outro, como "o botão na linha Beta", mantém
  o seletor que o gravador usou, escrito como um localizador `css` com `>>`
  entre suas partes.

A gravação usa o próprio gravador do Playwright, iniciado por uma chamada
interna que o pacote Python do Playwright não documenta. Se uma atualização do
Playwright a mudar, `sentinel record` avisa e `tests/test_record_browser.py`
falha.

## Gravar um fluxo num aplicativo

Um fluxo num aplicativo Android ou iOS é gravado no [Inspector](../inspector.md).
Abra o aplicativo no dispositivo, abra o Inspector para esse dispositivo
(**Gravar um fluxo** na página Cartões leva você até lá a partir de uma seção
Android ou iOS), e pressione **Gravar um fluxo**. O aplicativo é aberto de novo
do zero, como uma execução o abre. Daí em diante, o que você faz no
dispositivo a partir da página é anotado:

| Você faz | O passo |
|---|---|
| Tocar num elemento da imagem | `tap the button Search`, com os localizadores do elemento |
| Digitar um texto | `type "blue" into the textbox Search records`; o toque que pôs o cursor no campo é descartado |
| Pressionar Enter depois de digitar | O passo de digitação recebe `submit: true` |
| Deslizar, ou pressionar Voltar ou Início | `swipe up`, `press back` |
| Escolher um elemento e pressionar **Adicionar à gravação** | Uma verificação: que está visível, ou o que diz |

Os passos aparecem ao lado da imagem conforme chegam, cada um com um botão que
o tira de novo. **Parar e salvar** pede um nome e os salva como um novo cartão
dessa plataforma, para o aplicativo que estava na tela. **Descartar** encerra a
gravação e não guarda nada.

- **Nenhuma IA é usada.** Cada passo traz seus localizadores, o primeiro e as
  alternativas, então o cartão é reproduzido na hora com **Executar**.
- Um texto digitado num campo de senha não é salvo. O passo recebe
  `{{password}}` e o cartão um segredo com esse nome, como num navegador.
- Só o que é feito a partir da página é anotado. O que você faz na própria
  janela do emulador, ou no próprio celular, não é visto: pressione **Olhar de
  novo** depois, e a gravação continua dali.
- Um toque onde o dispositivo não descreve nenhum elemento não é guardado, e a
  descrição do cartão diz isso. Um toque longo e um toque duplo não são
  gravados: acrescente um passo assim à mão.

- Um iPhone não diz qual campo tem o cursor: no iOS, um texto digitado é
  anotado quando o campo dele foi tocado antes.

Testado aqui com o aplicativo de demonstração Record Shop: num emulador
Android 16, um fluxo de cinco passos gravado pela página, e num simulador iOS
26.5, o mesmo fluxo feito pelo Inspector por um script. Os dois foram salvos e
executados sem IA.
