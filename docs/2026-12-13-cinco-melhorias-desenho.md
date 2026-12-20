# Quarteto Elétrico: cinco melhorias (desenho)

13/12/2026

## Para quê

O jogo já toca bem, mas dá pouco retorno a quem joga: nenhum resultado fica guardado, o acerto não diz se a pessoa está adiantada ou atrasada, a lista mostra o nome do arquivo da música e quem chega pela primeira vez precisa ler cinco parágrafos para entender as estrelas e os poderes. As cinco melhorias abaixo foram escolhidas pela pessoa dona do jogo, a partir de uma lista maior, por darem mais resultado pelo esforço.

## Metas

- Dar motivo para repetir uma música (recorde e estrelas guardados).
- Ajudar a pessoa a se corrigir sozinha (adiantado/atrasado).
- Fazer cada pessoa sair do show com um destaque próprio.
- Deixar a lista de músicas legível e honesta sobre a qualidade das notas.
- Ensinar o jogo jogando, em cerca de 1 minuto.

## Fora do escopo

Perfis com nome, turnê, conquistas, treino de trecho, busca e ordenação da lista, capa de álbum, navegação do camarim pelo controle. Ficaram na lista de ideias, para depois.

## O que não pode acontecer

- Mudar o som ou gastar mais memória durante o show. O jogo roda no Firefox, num Mac de 8 GB, e já esteve no limite.
- Deixar o desenho do quadro mais pesado de forma perceptível (hoje custa cerca de 0,5 ms).
- Mudar pontuação, janelas de acerto ou regras dos poderes.
- Trocar o `jogar.command`, o navegador ou transformar o jogo em aplicativo.
- Poluir a pista: o marcador novo tem de ser discreto e respeitar "reduzir movimento".

## Limites do terreno

- O jogo é um arquivo só, `index.html` (cerca de 1.500 linhas, sem bibliotecas), servido por `python3 -m http.server` em `localhost:8765`. Não há servidor que grave arquivos.
- Hoje o navegador guarda só `qe-offset` e `qe-voffset` (atrasos de som e tela) no `localStorage`.
- `musicas/lista.json` é a lista que o camarim lê. Cada item tem `pasta`, `titulo` (o nome do arquivo), `duracao`, `bpm` e `semTeclado`. Quem escreve nela é só o `preparar.py`, que troca o item inteiro da música ao prepará-la de novo.
- A origem das notas está em `musicas/<pasta>/notas.json` (cerca de 90 KB, só carregado ao começar o show): o campo `tablatura` tem uma chave por instrumento que veio da tablatura (`baixo`, `guitarra`, `bateria`), e o campo `chart` existe quando as notas vêm de chart feito à mão.
- Não é um repositório git. Antes de mexer no `index.html`, guardar uma cópia.
- Os textos do jogo e do LEIAME são em português do Brasil, em linguagem simples.

## Caminhos considerados

1. **Tudo dentro do jogo, recordes no navegador (escolhido).** Os recordes e o "já vi o tutorial" ficam no `localStorage`; nome, artista e origem das notas entram no `lista.json`. Não acrescenta nenhuma peça nova. Limite aceito: os recordes ficam no Firefox deste Mac e somem se os dados do navegador forem limpos.
2. **Recordes num arquivo da pasta do jogo.** Sobreviveriam à limpeza do navegador, mas exigiriam trocar o servidor do `jogar.command` por um que grava. É mais peça para quebrar em troca de pouco. Descartado.
3. **Ler a origem das notas direto de cada `notas.json` ao abrir o camarim.** Dispensaria mexer no `lista.json`, mas seriam 23 arquivos de 90 KB baixados só para mostrar um selo. Descartado.

A pessoa dona do jogo aprovou o caminho 1.

## As cinco partes

São independentes. Ordem de construção: 4, 1, 3, 2, 5, da mais simples à mais trabalhosa, testando cada uma antes da seguinte.

### 4. Nome limpo e selo de qualidade

O cartão da música passa a mostrar o artista em cima, o título embaixo e, na linha de detalhes, a origem das notas.

```
┌───────────────────────────────────┐
│ Bon Jovi                          │
│ Livin' On A Prayer                │
│ 123 bpm · 4:11 · Tablatura        │
│ [guitarra][baixo][teclado][bat.]  │
└───────────────────────────────────┘
```

- **Nomes.** Artista e título vêm de uma tabela conferida à mão (abaixo), não direto da tablatura: os títulos das tablaturas têm sujeira ("DREAMS - BASS TABS-", "(ver.2)", "Madamme"). Música sem artista e título cadastrados continua mostrando o `titulo` de hoje.
- **Selo.** Um de três textos: "Tablatura" (guitarra, baixo e bateria vieram dela), "Chart feito à mão" ou "Automático". Quando só parte veio da tablatura, o texto é "Tablatura em parte", e os ícones dos instrumentos que já existem no cartão ganham uma marca nos que vieram dela. O teclado nunca vem de tablatura e não conta para o selo.
- **As três músicas de demonstração** (Avenida de Neon etc.) e "Usar minha música" ficam como estão, sem selo.
- **Preparar de novo não apaga.** Ao refazer o item do `lista.json`, o `preparar.py` mantém artista e título já cadastrados e recalcula a origem. As ferramentas que aplicam tablatura (`aplicar_tab.py`, `aplicar_tab_banda.py`) também deixam a origem em dia no `lista.json`.

Tabela de nomes (pasta → artista, título):

| Pasta | Artista | Título | Origem hoje |
|---|---|---|---|
| jack-the-stripper-fairies-wear-boots-2012-remaster | Black Sabbath | Jack the Stripper / Fairies Wear Boots | tablatura |
| do-it-again | Steely Dan | Do It Again | em parte (baixo, bateria) |
| the-ides-of-march-2015-remaster | Iron Maiden | The Ides of March | automático |
| one-thing-leads-to-another-extended-version | The Fixx | One Thing Leads to Another (versão estendida) | tablatura |
| led-zeppelin-how-many-more-times-official-audio | Led Zeppelin | How Many More Times | tablatura |
| promises-promises-tony-mansfield-12-mix | Naked Eyes | Promises, Promises (12" Mix) | chart feito à mão |
| jorge-mateus-coisas-de-quem-ama-os-anjos-cantam-audio-oficial | Jorge & Mateus | Coisas de Quem Ama (Os Anjos Cantam) | automático |
| foghat-slow-ride-official-audio | Foghat | Slow Ride | tablatura |
| phantom-of-the-opera-2015-remaster | Iron Maiden | Phantom of the Opera | tablatura |
| reelin-in-the-years | Steely Dan | Reelin' in the Years | tablatura |
| saxon-madame-guillotine-official-video | Saxon | Madame Guillotine | tablatura |
| aerosmith-same-old-song-and-dance-audio | Aerosmith | Same Old Song and Dance | automático |
| bon-jovi-livin-on-a-prayer | Bon Jovi | Livin' on a Prayer | tablatura |
| don-t-take-me-alive | Steely Dan | Don't Take Me Alive | tablatura |
| dreams-2004-remaster | Fleetwood Mac | Dreams | tablatura |
| eagles-one-of-these-nights-official-audio | Eagles | One of These Nights | tablatura |
| easy-lover | Philip Bailey e Phil Collins | Easy Lover | tablatura |
| kiss-i-was-made-for-lovin-you | Kiss | I Was Made for Lovin' You | em parte (baixo, bateria) |
| lana-del-rey-video-games | Lana Del Rey | Video Games | automático |
| led-zeppelin-good-times-bad-times-official-audio | Led Zeppelin | Good Times Bad Times | tablatura |
| lord-of-this-world-2009-remaster | Black Sabbath | Lord of This World | tablatura |
| mighty-fire | Climax Blues Band | Mighty Fire | tablatura |
| red-hot-chili-peppers-californication-official-music-video-hd-upgrade | Red Hot Chili Peppers | Californication | tablatura |

A coluna "Origem hoje" é só conferência: o valor de verdade sai do `notas.json` de cada música.

### 1. Recordes e estrelas

- **O que se guarda.** Para cada música, instrumento e dificuldade: o melhor acerto (porcentagem e estrelas, pela mesma régua da tela final de hoje: 95%, 85%, 70%, 50%), a melhor pontuação e a maior sequência. Melhor acerto e melhor pontuação são guardados separados, porque podem vir de shows diferentes.
- **Modo.** No modo Banda guarda-se a pontuação do jogo. No Duelo guardam-se os pontos de duelo, num recorde à parte. O acerto e as estrelas valem para os dois.
- **De quem é.** O recorde é "da casa": não tem nome de pessoa, porque o jogo não tem perfis.
- **Quando não conta.** Só conta show que chegou ao fim. Lugar no automático não conta. As músicas de demonstração contam; "Usar minha música" não (o arquivo muda).
- **A chave da música** é a pasta, que não muda quando o nome é corrigido.
- **Tela final.** O cartão de cada pessoa ganha "Recorde novo!" quando ela bate o acerto ou a pontuação, e mostra o recorde anterior ao lado ("antes: 87%"). No primeiro show de uma combinação, o texto é "Primeiro registro".
- **Cartão da música no camarim.** Uma linha com o melhor resultado da música: mais estrelas; no empate, a dificuldade mais alta; depois, o maior acerto.

```
Melhor: ★★★★☆ baixo, Difícil
```

- **Cartão do instrumento no camarim.** Com uma música escolhida, o cartão de cada lugar ocupado mostra o recorde daquele instrumento na dificuldade escolhida ("Seu alvo: 87%, ★★★★☆"), ou nada se não houver.
- **Apagar.** Em "Controles e ajustes", um botão "Apagar recordes", com confirmação.
- **Se o navegador não deixar guardar,** o jogo segue normal, sem recordes e sem erro na tela.

### 3. Destaques no fim

Hoje só existe "Destaque da noite" (ou "Destaque do time"), para quem fez mais pontos. Passa a ser assim:

- Cada pessoa recebe no máximo **uma** faixa.
- **Destaque da noite** (Banda) ou **Destaque do time** (Duelo, um por time, só em time com mais de uma pessoa): mais pontos, como hoje. É a única faixa que pode aparecer duas vezes, uma em cada time.
- As outras faixas valem para o palco todo (no Duelo, os dois times juntos; num 1x1, as duas pessoas disputam):
  - **Mais preciso**: maior porcentagem de acerto.
  - **Maior sequência**: maior sequência do show.
  - **Só Perfeitos**: maior parte dos acertos em Perfeito (só para quem acertou pelo menos metade das notas).
  - **Mão firme**: menos toques fora (só para quem acertou pelo menos metade das notas).
  - **Mestre dos poderes**: mais poderes usados (pelo menos 1).
  - **Muralha** (só no Duelo): quem mais abafou ataques (pelo menos 1). Hoje o jogo conta os poderes usados, mas não separa os abafamentos; passa a contar.
- **Quem ganha cada faixa** é quem foi de fato o melhor do palco naquele critério, sozinho na frente. Empate no primeiro lugar: ninguém leva. Se o melhor já tem o Destaque, a faixa não sai: ela nunca desce para o segundo colocado, para o nome da faixa ser sempre verdade.
- **Quem ganha mais de uma** fica com a de maior folga sobre o segundo colocado, medida em proporção ((primeiro − segundo) ÷ primeiro; na Mão firme, (segundo − primeiro) ÷ segundo). As outras que essa pessoa ganhou não saem.
- Quem não ganhar nenhuma fica sem faixa; não se inventa prêmio de consolação.
- Sozinho no palco: nenhuma faixa (como hoje).

### 2. Marcador de adiantado/atrasado

- **No texto do acerto.** "Perfeito!" fica como está. "Boa" e "Ok" ganham o lado: "Boa · cedo", "Ok · tarde". O lado usa o mesmo tempo com que o acerto já é julgado (com os atrasos de calibração aplicados).
- **Régua.** Embaixo da pista de cada pessoa, perto do nome do instrumento, uma régua curta com o centro marcado. Cada toque certo deixa um tracinho à esquerda (cedo) ou à direita (tarde), que some em cerca de 2 segundos; ficam visíveis os últimos toques. A largura da régua corresponde à janela do "Ok".
- **Tela final.** Uma linha nova no cartão: "Tempo: 22 ms atrasado, em média" (ou "adiantado", ou "no centro" quando a média fica dentro de 10 ms). Se a média passar de 30 ms para o mesmo lado, aparece a dica "Vale refazer a calibração", com o botão que já existe.
- **O que entra na conta.** Todo acerto feito com um toque, inclusive durante "Afinação perfeita" (o texto continua "Perfeito!", mas o lado é medido e vai para a régua e para a média). Ficam de fora: toques fora, o tempo segurando nota longa e a nota ligada que toca sozinha com a tecla já apertada (não tem toque para medir).
- **Reduzir movimento.** A régua aparece, sem animação de sumir.
- **Desligar.** Em "Controles e ajustes", uma opção "Mostrar adiantado/atrasado", ligada por padrão e lembrada pelo navegador.

### 5. Tutorial jogável

- **Entrada.** Um botão "Aprender a tocar" no camarim, perto de "Começar o show". Na primeira vez que o jogo abre neste navegador, um aviso oferece o tutorial ("Primeira vez? Aprenda em 1 minuto"), com "Agora não". O aviso não volta depois de respondido.
- **Quem joga.** Uma pessoa, no teclado (A S J K, Espaço) ou no controle que ela usou para entrar. As teclas mostradas na tela são as do aparelho em uso. Dificuldade Fácil, 4 pistas.
- **Música.** Uma base simples gerada pelo próprio jogo (como as músicas de demonstração), lenta, que repete até o passo ser cumprido. Nenhum arquivo de áudio novo.
- **Passos**, cada um com uma frase curta no alto da pista:
  1. **Nota.** "Aperte a tecla quando a nota chegar na linha." Passa com 6 acertos de 8.
  2. **Nota longa.** "Acerte e continue segurando até a cauda acabar." Passa segurando 2 de 3 até o fim.
  3. **Estrelas.** "Acerte a frase inteira de estrelas para ganhar um poder." Passa completando uma frase; a barra enche de uma vez e sai um poder.
  4. **Poder.** "Aperte Espaço para soltar o poder." Passa ao soltar. Mostra a pista elétrica por alguns segundos.
- **Se a pessoa não cumprir,** o passo repete com a mesma frase, sem bronca. Depois de 2 repetições aparece "Pular este passo" (eram 3 no desenho; no teste, cada repetição leva uns 20 segundos e 3 ficou demais).
- **Sair.** A pausa (Esc ou Start) oferece "Continuar", "Pular passo" e "Voltar ao camarim".
- **Fim.** "Pronto! Agora escolha uma música." e volta ao camarim. Nada do tutorial entra em recorde.
- **O que o tutorial não ensina:** Duelo, ataques, abafar e segurar o botão para trocar o poder. Na última tela, uma linha aponta para "Controles e ajustes".

## Decidido pela pessoa dona do jogo

- As cinco melhorias e o caminho 1 (tudo no jogo, recordes no navegador).
- O que cada parte mostra, como descrito acima, a partir da proposta que ela aprovou.

## Escolhas de quem escreveu (ela pode trocar)

- Recorde "da casa", por música, instrumento e dificuldade; Duelo à parte.
- Os critérios e os nomes das faixas de destaque, a regra de uma faixa por pessoa e a de que a faixa nunca desce para o segundo colocado (decidido depois da revisão, sem consulta, a pedido dela).
- Os limites de 10 ms ("no centro") e 30 ms (sugerir calibração).
- Os passos do tutorial e os números para passar em cada um.
- A tabela de nomes, incluindo os artistas das músicas sem tablatura.
- A ordem de construção.

## Fica com quem constrói

- O formato dos dados guardados no navegador e os nomes dos campos novos no `lista.json`.
- Como a tabela de nomes entra no `lista.json` (ferramenta nova em `ferramentas/` ou outro jeito), desde que preparar de novo não apague.
- O desenho exato da régua, das faixas e do aviso de recorde, seguindo o visual que o jogo já tem (preto de palco, cromo, fogo nos acertos, azul nos poderes).
- Os textos finais, em português simples, e a atualização do LEIAME.md e do PODERES.md onde couber.

## Como conferir

- Cada parte é conferida no navegador antes da seguinte: camarim, um show até o fim numa música de demonstração (são curtas), tela final, e de novo o camarim.
- O desempenho real só se confere no Firefox, com a janela visível na tela. Avisar a pessoa antes de abrir essa janela.
- Onde houver regra com conta (qual recorde vale, quem leva cada faixa, média de adiantado/atrasado), a regra é escrita como função separada e testada antes de entrar na tela.
