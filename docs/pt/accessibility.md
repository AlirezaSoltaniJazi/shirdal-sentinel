# Acessibilidade

Faz parte da [documentação do Sentinel em português](README.md).

A acessibilidade é verificada com [axe-core](https://github.com/dequelabs/axe-core),
que roda na página e não precisa de IA.

## Níveis

O WCAG tem três níveis, e cada um inclui os de baixo: **A** (o mínimo),
**AA** (o que a maioria das leis e dos contratos pede) e **AAA** (o mais
rigoroso). Também tem versões, cada uma mantendo as regras das anteriores.
Qualquer combinação pode ser escolhida:

| | A | AA | AAA |
|---|---|---|---|
| WCAG 2.0 | `wcag2a` | `wcag2aa` | `wcag2aaa` |
| WCAG 2.1 | `wcag21a` | `wcag21aa` (padrão) | `wcag21aaa` |
| WCAG 2.2 | `wcag22a` | `wcag22aa` | `wcag22aaa` |

`best-practice` roda os conselhos do axe-core que não fazem parte do WCAG.

Uma varredura só encontra o que uma ferramenta consegue encontrar. O axe-core
4.12, a versão incluída hoje, tem cerca de 60 regras para o nível A, 7 para AA
e 3 para AAA, então uma varredura AAA aprovada cobre uma pequena parte do que
o AAA pede. Ele não tem regras próprias para 2.2 A, cuja varredura é portanto
a mesma que 2.1 A.

## Um passo de Acessibilidade

Um passo de Acessibilidade varre a página naquele ponto do cartão. A redação
define o padrão e a gravidade que faz o passo falhar (`minor`, `moderate`,
`serious`, `critical`): `page meets WCAG 2.2 AAA`, `no serious accessibility
problems`. Sem versão, vale 2.1, e sem nível, AA. No app web, os
**Detalhes** do passo têm uma lista para o padrão e outra para o que faz
falhar. As opções dão um controle mais fino:

```yaml
- type: accessibility
  text: the checkout form is accessible
  options:
    standard: wcag22aa
    fail_on: serious
    scope: "#checkout"
    disabled_rules: [color-contrast]
```

## Verificar enquanto o cartão roda

Um cartão também pode fazer cada execução varrer as páginas que visita, sem um
passo para isso. Ligue **Verificar a acessibilidade enquanto o cartão roda**
nas suas configurações, ou escreva no arquivo do cartão:

```yaml
accessibility:
  standard: wcag21aa      # any standard from the table above
  fail_on: serious        # default: minor, so any problem fails the card
  report_only: false      # true: list the problems, never fail
  scan: pages             # pages: each new page or screen. steps: also after
                          # every step that acts, which finds dialogs and is slower
```

- Uma página conta como nova quando o seu endereço, o seu título ou os seus
  cabeçalhos mudaram. Isso é olhado depois de cada passo, porque a página
  seguinte costuma chegar um instante depois do clique, quando uma verificação
  já está esperando por ela.
- Um problema faz o cartão falhar, mas os seus passos vão até o fim mesmo
  assim.
- Cada problema (uma regra violada por um elemento) é relatado uma vez por
  execução, mesmo quando a sua página é reaberta para cada linha de dados.
- Nos relatórios, as varreduras aparecem ao lado do passo depois do qual
  vieram, marcadas com um sinal de mais, e contam no painel como qualquer passo
  de Acessibilidade.
- As varreduras rodam quando os passos são reproduzidos, não enquanto o Claude
  elabora os passos de um cartão livre.

Para varrer com qualquer cartão sem mudá-lo:

```bash
uv run sentinel run my-card --accessibility wcag22aa
uv run pytest cards --sentinel-accessibility wcag21aaa
```

Cada violação é relatada com a sua gravidade, os elementos envolvidos e um link
para a correção.

## Uma página, sem cartão

**Acessibilidade**, em **Verificações** no menu, examina uma página da web sem
cartão. Digite o endereço dela, escolha a **Sessão do navegador** (uma limpa,
ou um perfil salvo para alcançar uma página atrás de um login) e a
**Norma e nível**, e pressione **Verificar a página**. A página abre no
navegador em que um cartão é executado, fora de vista a menos que
**Mostrar a janela** esteja ligado, e os problemas dela aparecem como no
relatório de uma execução. **Manter como cartão** salva a verificação como um
cartão com um passo Navegar e o exame ligado, para executá-la de novo ou na
CI.

## O próprio app web

As páginas do Sentinel seguem o que ele verifica nos outros sites. Um teste
varre cada página com a mesma varredura de um cartão, para WCAG 2.2 nos níveis
A e AA e para o que a varredura chama de boas práticas, com o lado claro e o
lado escuro do tema, e espera que ela não encontre nada.

- **Teclado.** Cada página é usada sem mouse. O primeiro toque em Tab mostra
  **Ir para o conteúdo**, que pula a barra de cima e o menu. O que tem o foco é
  cercado por um anel. Um cartão e uma execução se abrem pelo nome, que é um
  link; uma linha do log de rede se abre pelo seu caminho.
- **O Inspector.** A imagem de uma página ou de uma tela pede um ponteiro.
  **Todos os elementos** embaixo lista os mesmos elementos, e cada linha é
  alcançada com Tab e escolhida com Enter.
- **Leitores de tela.** Uma página diz o seu idioma, tem um título principal,
  e cada botão que só mostra um ícone tem um nome.
- **Cor.** O texto mantém um contraste de 4,5 para 1 ou mais em cada tema, e
  um resultado é indicado por um ícone e uma palavra além de uma cor.
  **Configurações › Aparência** oferece cores para pessoas daltônicas: veja
  [Configurações](settings.md#appearance).
- **Movimento.** Um navegador que pede menos movimento recebe páginas que não
  aparecem com esmaecimento nem se mexem.

Uma varredura não consegue julgar tudo: se um nome faz sentido, ou se a ordem
da tecla Tab segue o sentido de uma página, precisa de uma pessoa.
