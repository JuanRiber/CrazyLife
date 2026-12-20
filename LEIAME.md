# Quarteto Elétrico

Jogo de ritmo para até 6 pessoas na mesma banda (guitarra, baixo, teclado, bateria, voz e sintetizador), ou dois times de até 4 num duelo. Voz e sintetizador só aparecem nas músicas que têm esses instrumentos (veja "Voz e sintetizador").

## Jogar

Dê dois cliques em **jogar.command**. O jogo abre no navegador. Para parar, feche a janela do Terminal que abriu junto.

Há quatro dificuldades: Fácil, Médio, Difícil e Expert.

| | Fácil | Médio | Difícil | Expert |
|---|---|---|---|---|
| Pistas | 4 | 4 | 5 | 5 |
| Notas | só as do tempo | + contratempo | quase todas | todas |
| Menor espaço entre notas | 0,36 s | 0,18 s | 0,085 s (bateria 0,13 s) | 0,07 s (bateria 0,10 s) |
| Acordes (nota dupla) | não | não | só no tempo e no contratempo | todos |
| Tempo que a nota leva para descer | 2,1 s | 1,7 s | 1,4 s | 1,15 s |

O galope do metal (semicolcheias a 164 bpm, 0,09 s entre notas) cabe no Difícil e no Expert. O que fica só no Expert: os acordes fora do tempo e do contratempo, as notas ainda mais juntas e, na bateria, as viradas e o chimbal mais rápidos. Na bateria do Médio, o espaço mínimo é 0,13 s, para o contratempo do suingue não sumir. Nas músicas com chart do Rock Band, as notas que o chart só tem no Expert também ficam só no Expert.

No Difícil e no Expert, cada instrumento tem cinco pistas: no teclado, A S J K L (na bateria, o A é o bumbo). No Fácil e no Médio são só quatro pistas, A S J K: as notas da quinta pista (a mais aguda da frase; o prato, na bateria) passam para a quarta. Para mais de uma pessoa no mesmo teclado, cada uma escolhe outras teclas no cartão do instrumento: Q W E R T, Z X C V B ou Y U I O P. Controles de videogame também funcionam (aperte um botão para entrar). Todos usam o mesmo mapa, como no Guitar Hero: L2, L1, R1, R2 e ✕ no PlayStation; LT, LB, RB, RT e A no Xbox e no 8BitDo Ultimate; ZL, L, R, ZR e B no Switch. No camarim, o direcional para cima e para baixo troca de instrumento, e para os lados muda a dificuldade. Teclado e controle valem ao mesmo tempo no mesmo instrumento, então dá para trocar de um para o outro quando quiser.

**Um mapa só, tolerante (19/12/2026, noite).** A usuária relatou que um controle não seguia o mapa dos outros (não deu para saber qual: nenhum estava ligado na hora). Agora, em todo controle, a 5ª pista vale no botão de baixo e também no da direita (`PAD_LANES` = 6, 4, 5, 7 e 0 ou 1), e o poder no de cima e também no da esquerda (`PAD_PWS` = 3 ou 2, em `padPwsOf`). Isso cobre controles que trocam A com B ou X com Y (Nintendo, 8BitDo, genéricos). O 8BitDo sem mapa ganhou os outros dois botões da frente no `RAW_MAPS`. Os mapas personalizados salvos foram apagados de novo (marca `qe-controles-padrao` = 2). Só o Joy-Con deitado, sozinho, tem mapa próprio, porque não tem os quatro botões de cima.

**Mapa padrão para todo controle.** Todo controle entra direto com o mapa do PS4: L2 L1 R1 R2 e ✕ nas pistas. A 5ª pista é sempre o botão de baixo, o lugar do ✕ do DualShock (no Xbox LT LB RB RT A, no Switch ZL L R ZR B; a ponte do Mac põe o B da Nintendo nessa posição). No Switch (Pro e par de Joy-Con), a 5ª pista aceita o B (de baixo, posição do ✕) e também o A (`PAD_LANES_NIN`). Controle desconhecido mostra os nomes do PS4, sem abrir configuração. Os mapas personalizados salvos antes de 19/12/2026 voltaram ao padrão uma vez (marca `qe-controles-padrao` no navegador); personalizar continua possível pelo botão. Controle genérico que o Firefox não reconhece também entra no padrão: o jogo traduz sozinho (`padGenerico`), nas duas ordens comuns de botões (até 14, do tipo DirectInput; 15 ou mais, do tipo 8BitDo/Switch), com o gatilho que chega como eixo valendo LT e RT e o direcional em "hat" valendo as setas. Num controle raro com outra ordem, alguma pista pode cair trocada; aí vale o "Personalizar um controle".

**Analógicos não valem (19/12/2026).** Os analógicos de todo controle são ignorados: não entram num lugar, não navegam no camarim e não tocam. Só as setas (direcional) movem a interface. Num controle sem mapa padrão, o eixo que descansa perto do meio (analógico) não vira botão nenhum em `padAxes`; continuam valendo o direcional que chega como "hat" e o gatilho que chega como eixo. No 8BitDo sem mapa, o eixo 0 só vale como direcional se for mesmo um "hat" (solto fora de -1..1).

**Teclas e botões personalizados.** As teclas e os botões acima são o padrão. Em **Controles e ajustes → Teclas e botões** dá para trocar cada um dos quatro conjuntos de teclas e o mapa de cada modelo de controle: clique em Personalizar e aperte, uma de cada vez, as cinco pistas (da esquerda para a direita) e o poder. O jogo recusa uma tecla que já está em outro conjunto ou repetida na mesma lista, e o Start do controle (que pausa). Fica guardado no navegador (`qe-teclas` e `qe-controles`), e "Voltar ao padrão" desfaz. O mapa de controle vale para o modelo (o nome que o navegador dá a ele), então dois controles iguais usam o mesmo mapa. Isso também resolve controle que o navegador não reconhece, em que os botões padrão não funcionam: os botões passam a ser os que você apertou nele. Esc (teclado) e Start (controle) continuam pausando. **Controle que o navegador não reconhece** (comum no Firefox: controles genéricos USB e Bluetooth e alguns Xbox e Switch, que chegam sem o "mapeamento padrão") abre a configuração sozinho no primeiro botão: nele valem botões, gatilhos e direcional, mesmo quando o navegador os entrega como eixo, e há um sétimo passo para o botão de pausa. **Switch no Firefox:** o Firefox diz que o controle do Switch tem o mapa padrão, mas passa os botões na ordem crua do relatório do controle (o remapeador dele para o Switch não reordena nada). O jogo reordena com uma tabela fixa (`SW_PRO`, `SW_PAR`, `SW_JL1`, `SW_JR1` no `index.html`), e o Switch entra direto com o mesmo mapa do Xbox e do PlayStation: ZL, L, R, ZR e B nas pistas, X no poder, + pausa. Com os dois Joy-Con ligados, o jogo junta os dois num controle só, "Joy-Con (L+R)", para uma pessoa. Um Joy-Con sozinho joga deitado: ◀ SL SR ▶ e ▼ nas pistas, ▲ no poder, + ou − pausa. A ordem crua veio da documentação do relatório do controle e do defeito do Firefox no Windows; ainda não foi conferida com um controle de verdade no Mac. Se algum botão vier trocado, "Personalizar um controle" continua valendo. Em **Controles e ajustes → Ver o que o navegador recebe** aparece cada controle que chegou, com os botões e eixos apertados na hora: serve para saber se um controle chega ao jogo. **Switch no Mac:** o Firefox tem um defeito aberto ([bug 2082306](https://bugzilla.mozilla.org/show_bug.cgi?id=2082306)) em que o Pro Controller por Bluetooth não chega à página; use o cabo USB. Os Joy-Con só conectam por Bluetooth e devem ter o mesmo problema. **PlayStation:** o DualShock 4 chega com o mapa padrão no Firefox desde a versão 70 (também no Mac), e o DualSense (PS5) desde a 152; com eles valem L2, L1, R1, R2 e ✕. Num Firefox mais antigo o DualSense chega sem o mapa e abre a configuração. Lá, L2 e R2 chegam como botão e como eixo ao mesmo tempo: fica o primeiro, e o outro não conta como a próxima pista. Não use o botão PS: no Mac ele abre o Launchpad. No camarim, um botão do direcional que virou pista deixa de trocar instrumento ou dificuldade naquele controle.

**Ponte dos controles da Nintendo** (desde 20/12/2026 ela entrega todo controle; veja "Todo controle pela ponte"). No Mac, o Firefox não recebe Joy-Con nem Pro Controller por Bluetooth (o Mac recebe, mas não repassa). O `jogar.command` liga uma ponte, `ferramentas/ponte_controles.swift` (compilada sozinha na primeira vez, com o Swift do Mac), que lê esses controles pelo macOS e passa o estado ao jogo em `http://127.0.0.1:8770/`. O macOS junta o Joy-Con esquerdo com o direito num controle só, e cada par entra no jogo como "Joy-Con (L+R)", no mesmo mapa do Xbox e do PlayStation (ZL L R ZR B nas pistas, X no poder, + pausa). Quando o navegador já recebe um tipo de controle da Nintendo (no Chrome, por exemplo, ou por cabo), ficam os do navegador e a ponte é ignorada só para esse tipo (Joy-Con ou Pro), para ninguém contar em dobro. Em "Ver o que o navegador recebe", esses controles aparecem com "(pela ponte dos controles da Nintendo)".

**Cada Joy-Con como um controle (19/12/2026).** A ponte manda o tipo de cada controle (campo `t`): o par junto, o Pro Controller e também um Joy-Con sozinho, esquerdo ou direito. O Joy-Con sozinho entra no jogo como um controle à parte e joga deitado (◀ SL SR ▶ e ▼ nas pistas, ▲ no poder, + ou − pausa); o cartão diz "Joy-Con esquerdo" ou "Joy-Con direito". Assim quatro Joy-Con podem ser quatro pessoas. **Falta conferir com um Joy-Con sozinho de verdade:** o jogo foi testado com uma ponte simulada, e o mapa dos botões segue os nomes que o macOS costuma dar (A embaixo, X à direita, B à esquerda, Y em cima, com o Joy-Con deitado). O macOS entrega o Joy-Con sozinho quando só um dos dois está ligado; com os dois ligados ele junta o par (no iPhone, segurar juntos o botão de captura e o Home por alguns segundos separa o par; no Mac isso não foi conferido). Para ver o que o Mac entrega de cada controle, botão por botão, rode `ferramentas/ponte_controles --ver` no Terminal (só mostra, não abre a porta; Ctrl+C para sair). Se algum botão do Joy-Con sozinho cair na pista errada, "Personalizar um controle" resolve: todo botão chega ao jogo, mesmo um que a ponte não conheça. O analógico do Joy-Con sozinho não vale para nada, como nos outros controles.

**A ponte e a porta 8770.** A ponte só escuta neste computador (127.0.0.1). Se a porta estiver ocupada, ela tenta por 8 segundos, avisa e sai. Uma ponte antiga que fique aberta com outro nome segura a porta, e o jogo continua falando com a antiga: em 19/12/2026 havia uma assim (`./ponte`, de um teste), e por isso o `jogar.command` agora fecha qualquer ponte que esteja na porta 8770 antes de ligar a nova. Para conferir quem está na porta: `lsof -nP -iTCP:8770 -sTCP:LISTEN`. **Ponte que cai (20/12/2026).** Três defeitos achados ao abrir o jogo: (1) uma vez a ponte sumiu logo depois de aberta, sem deixar rastro (a saída dela ia para o lixo; a causa não foi achada). Agora o `jogar.command` religa a ponte em 1 s se ela cair, e o que ela diz fica em `qe-ponte.log`, na pasta temporária do Mac. (2) Quando a ponte caía e voltava, o Firefox fechava a conexão de vez e a página ficava sem os controles da ponte até ser recarregada (o Chrome reconecta sozinho); agora o jogo reabre a conexão a cada 2 s (`ligaPonte`). (3) A ponte guardava para sempre a conexão de cada página fechada ou recarregada; agora ela solta (`fimDaPagina`). E o servidor do jogo, que ficava aberto sozinho quando o `jogar.command` era encerrado por um sinal só para ele, agora fecha junto. Testado: a ponte derrubada de propósito voltou em menos de 2,5 s e o Firefox se reconectou; o jogo num Firefox sem janela se reconectou depois de a ponte ficar 3 s e 12 s fora; 5 conexões abertas e fechadas não deixaram nenhuma presa (antes, 5); fechar a janela, Ctrl+C e um sinal só no script não deixaram ponte, laço nem servidor abertos.

**Quantos controles (19/12/2026).** O jogo aceita um controle por lugar: na Banda, um por instrumento da música (até 6); no Duelo de times, até 8 (4 em cada time). Quem aperta um botão e não acha lugar vê o motivo no camarim. O Firefox entrega todos os controles ligados; só o Chrome e os navegadores feitos sobre ele param em 4 (o camarim avisa só neles; antes o aviso aparecia também no Firefox, errado), e os controles que vêm pela ponte não entram nessa conta. O cartão mostra o número do controle pela ordem entre os ligados ("No controle 2"), e não mais o número interno (os da ponte apareciam como 17, 18). Um controle da ponte que cai no meio da música agora volta sozinho para o mesmo lugar, e no camarim libera o lugar (antes não voltava, e o lugar ficava preso num controle desligado): o jogo confere a cada quadro quem apareceu e quem sumiu, porque a ponte não avisa (`padVisto` em `pollPads`).

Testado no Firefox com controles simulados (`ferramentas/teste_firefox/teste_controles.js`; por exemplo `rodar.sh ctl 200 "index.html?pads=8&duelo=1&musica=Brandy"`, e com Joy-Con pela ponte simulada `"index.html?pads=1&ponte=8796&cena=LRLR&musica=Brandy"`; resumo com `analisa_controles.py`): 6 e 8 controles na Banda, 8 no Duelo, 4 Joy-Con sozinhos com 1 e com 4 controles comuns, 2 pares com um Pro, e pares vindos de uma ponte antiga. Em todos, cada controle ficou num lugar só dele, todos acertaram notas ao mesmo tempo, qualquer um pausou e voltou, e o controle que caiu voltou para o mesmo lugar. O teste simula os controles dentro da página, então prova o jogo, não o navegador: 5 ou mais controles de verdade ao mesmo tempo não foram testados (o simulador de controles do próprio Firefox só funciona na automação da Mozilla).

**Primeiro aperto no Chrome e no Edge (20/12/2026).** O navegador só mostra um controle depois que um botão é apertado, e o jogo guardava esse botão como "já estava apertado": o primeiro aperto era perdido e era preciso apertar duas vezes para entrar. Agora, no camarim, o botão que chega apertado já faz entrar (`padBack`); no show e na pausa continua como antes, para um controle que volta não tocar sozinho. Conferido no Chromium do app com um 8BitDo e um Xbox simulados, e no Firefox pelos testes de controles (6 do navegador; 1 do navegador e 4 da ponte). **8BitDo Ultimate 2 por Bluetooth no Chrome:** a usuária relatou que ele não entrou; veja "Todo controle pela ponte", abaixo.

**Todo controle pela ponte (20/12/2026).** A ponte (`ferramentas/ponte_controles.swift`) passou a entregar todo controle que o macOS recebe, e não só os da Nintendo: 8BitDo, Xbox, PlayStation e genéricos chegam com o tipo `gen` e o nome que o macOS dá. Motivo: o 8BitDo Ultimate 2 por Bluetooth não entrou no Chrome, e o macOS pega alguns controles pelo sistema de controles da Apple sem repassar ao navegador. Como o macOS também recebe os controles que o navegador recebe (quase todos), o jogo só usa um controle `gen` da ponte quando o navegador não recebe aquele mesmo (`ponteGen` no `index.html`): o controle da ponte só aparece depois do primeiro botão apertado nele, e se no mesmo instante (de 150 ms antes a 250 ms depois) um controle do navegador também teve um botão apertado, é o mesmo controle, e vale o do navegador. Se em 300 ms nenhum apareceu, o da ponte entra, e já pega um lugar no camarim com esse primeiro aperto. Um controle da ponte que já tinha entrado e cai volta sozinho para o mesmo lugar (até 10 minutos depois). Em "Ver o que o navegador recebe", um controle da ponte que ainda espera o primeiro botão, ou que ficou de fora porque o navegador já o recebe, aparece com essa explicação. O Safari, que lê pelo mesmo sistema da Apple, dá aos controles da Nintendo só o nome ("Pro Controller"): o jogo agora os reconhece também pelo nome, para a ponte não os repetir. Testado com controles simulados, no Firefox e no Chrome (`QE_TESTE_NAVEGADOR=chrome rodar.sh ...`; no roteiro, `cena=G` é um controle que só a ponte recebe e `cena=X` um que o navegador e a ponte recebem): 8BitDo e Xbox, sozinhos e dois de cada, com controles do navegador e Joy-Con, no camarim, tocando, caindo e voltando, sem nenhum controle em dobro. **Não foi testado com um controle de verdade:** falta conferir que o macOS entrega o 8BitDo por Bluetooth à ponte (`ferramentas/ponte_controles --ver` mostra) e que ele entra no Chrome. No Chrome sem janela do teste, quando os quadros caem para poucos por segundo (duas rodadas ao mesmo tempo), apertos curtos se perdem e o teste falha; sozinho, com 37 a 61 quadros por segundo, passa.

Para não travar, prefira controles com fio ou com receptor próprio; com muitos controles no Bluetooth pode haver atraso ou queda (não medido aqui), de preferência sem fone ou caixa Bluetooth junto. Se um controle desconecta no meio da música, o show pausa e avisa de quem é. Ao reconectar, o controle volta para o mesmo lugar: aperte Start para continuar.

### O camarim

- **Lembra da última vez:** o modo (Banda ou Duelo), a música, a dificuldade e as teclas de cada lugar, e em que lugar cada controle estava. Quem estava sentado não é lembrado: cada pessoa entra de novo apertando uma tecla ou um botão, e cai no lugar de antes.
- **Lista de músicas:** dá para buscar por artista ou nome, ordenar (artista, título, duração, suas estrelas ou origem das notas) e marcar favoritas na estrela do cartão. As favoritas vêm primeiro; "Só favoritas" esconde as outras.
- **Prévia:** com o mouse parado meio segundo num cartão, tocam 20 segundos da música. Dá para desligar em "Tocar um trecho ao passar o mouse". As prévias ficam em `musicas/<pasta>/previa.mp3`; o preparo cria a de cada música nova, e `.venv/bin/python ferramentas/previas.py` cria as que faltarem (precisa do ffmpeg).
- **Pelo controle:** depois de entrar, △ e □ (Y e X no Xbox) passam para a música seguinte e a anterior, e Start começa o show. Na tela final, Start toca de novo e Select volta ao camarim. No 8BitDo pelo Firefox, só o botão de cima (música seguinte) está mapeado.
- **Como jogar:** seis cartões curtos embaixo do botão de começar (notas, teclado, controle, poderes, duelo e calibração). O texto completo continua em "Controles e ajustes".

### Durante o show

- **Voltar da pausa:** a tela conta 3, 2, 1 antes de a música seguir.
- **Pausa longa do instrumento:** quando a sua parte fica 6 segundos ou mais sem notas, a pista mostra "Guitarra volta em 8 s".
- **Dica do poder:** enquanto ninguém tiver soltado um poder neste navegador, a pista mostra qual botão apertar quando há um poder na fila.

### Onde você errou

Na tela final, cada cartão tem um gráfico do acerto ao longo da música, em 16 trechos: verde (90% ou mais), amarelo (60% ou mais) ou vermelho. O trecho com menos acerto fica contornado e aparece escrito ("Onde mais errou: de 1:20 a 1:35").

### Treinar um trecho

- Na **pausa**, "Treinar este trecho" repete os 12 segundos antes da pausa e os 4 depois, a 75% da velocidade.
- Na **tela final** (modo Banda), "Treinar onde mais errou" faz o mesmo com o pior trecho.
- O trecho volta ao começo sozinho, e o aviso no alto mostra o acerto da última volta. Na pausa do treino dá para escolher 60%, 75% ou 100% da velocidade, tocar a música inteira ou voltar ao camarim.
- Mais devagar, o som fica mais grave (as faixas tocam em rotação mais lenta). No treino não há poderes e nada entra em recorde.

### Corrigir nota errada no treino

Quando a música tem uma nota que não existe no som, ou falta uma que existe, dá para marcar no treino, pelo teclado:

- **⌫ (Backspace): "esta nota não existe".** Aperte logo depois que a nota passar (até 0,7 segundo). Ela some na volta seguinte do trecho.
- **Enter: "faltou nota aqui".** Toque a tecla da pista na hora em que a nota deveria estar (vai dar "Fora") e aperte Enter em seguida (até 1,5 segundo). A nota aparece na volta seguinte, naquela hora e naquela pista.
- **Desfazer:** na pausa do treino, "Desfazer a última marcação de nota".
- O aviso do treino mostra quantas marcações a música tem.

As marcações valem para aquela música e aquele instrumento daqui em diante, em todos os modos. A nota posta entra na dificuldade em que você estava e nas mais difíceis. Elas ficam no navegador e no arquivo `correcoes.json`, na pasta do jogo (só pelo `jogar.command`); o `notas.json` não muda. Para desfazer tudo de uma música, apague a parte dela nesse arquivo, ou o arquivo inteiro.

Pelo controle ainda não dá para marcar; só pelo teclado. Se uma ferramenta regravar as notas da música (tablatura, baixo por modelo), as marcações continuam valendo pela hora da nota: confira se ainda fazem sentido.

### Modo Festa

Várias músicas seguidas, sem voltar ao camarim, com placar somado no fim.

- Em "Escolha a música", clique em **Montar festa** e depois nas músicas, na ordem em que vão tocar (até 6). Clicar de novo tira a música. **Sortear 3** escolhe três ao acaso.
- O botão de começar vira "Começar a festa". Entre os shows, a próxima música começa sozinha em 15 segundos; "Esperar" para a contagem.
- No fim aparece o placar da festa: pontos de cada música e quem somou mais. No Duelo, ganha o time que venceu mais músicas; empate em músicas é decidido pelos pontos somados.
- Os recordes de cada música continuam sendo guardados normalmente. Voltar ao camarim no meio encerra a festa.
- A lista da festa fica guardada para a próxima vez.

### Turnê

Em "Escolha a música", o botão **Turnê** mostra as músicas preparadas em ordem de dificuldade (notas por segundo), divididas em casas de show de 5: Garagem do vizinho, Bar da esquina, Festa da faculdade, Clube do bairro, Teatro da cidade, Rádio ao vivo, Casa de shows, Festival de verão, Ginásio lotado, Estádio lotado e Turnê mundial. Com mais músicas, as casas seguintes aparecem como "Casa 12", "Casa 13".

**A turnê tem progresso de verdade (20/12/2026).** Na vista Turnê:

- A última música de cada casa é o **bis**. Ele fica trancado até 3 das outras músicas da casa terem 3 estrelas ou mais; o cartão diz quantas faltam.
- A casa seguinte abre quando a anterior está **completa**: as 3 músicas e o bis com 3 estrelas ou mais. Casa fechada aparece apagada, com cadeado, e diz qual casa falta completar.
- No alto, uma barra mostra quantas casas estão completas.
- Valem as estrelas da casa (o melhor resultado da música, em qualquer instrumento e dificuldade). Os recordes que já existiam contam.
- Quando um show libera o bis, a tela final mostra "O público pede bis!" com um botão que carrega o bis e começa sozinho.
- "Sortear 3", do Modo Festa, só sorteia músicas abertas quando a vista é a Turnê; o controle também pula as trancadas.

**Nada fica trancado na vista Todas**: lá qualquer música pode ser tocada a qualquer hora, e o resultado conta para a turnê. Para tocar a turnê sem ordem, marque **Liberar a turnê inteira** em "Controles e ajustes" (`qe-turne-livre`).

Até 20/12/2026 as casas só agrupavam as músicas (as travas tinham sido tiradas); voltaram a pedido, só nessa vista. O progresso vem dos recordes, então apagar os recordes zera a turnê. Testado no jogo aberto com recordes de teste: tudo fechado menos a primeira casa, bis abrindo com 3 músicas, a segunda casa abrindo com o bis, a caixa liberando as 53 músicas e a vista Todas sem nenhuma trancada. Não foi testado com o controle nem ganhando as estrelas num show de verdade.

### Show perfeito, plateia e velocidade das notas

- **Show perfeito:** acertar todas as notas sem nenhum toque fora. Aparece na tela final e fica marcado no cartão da música.
- **Plateia:** ela grita a cada 50 notas seguidas e no fim de um bom show; o título da tela final muda com o resultado da banda.
- **Velocidade das notas:** em "Controles e ajustes", Normal, Rápida ou Muito rápida. As notas descem mais rápido e ficam mais espaçadas; o momento de apertar não muda.

### Rival do jogo

No Duelo, um lugar vago tem o botão **Pôr rival do jogo**: o próprio jogo toca aquele lugar, solta poderes, ataca e às vezes abafa um ataque. Assim dá para duelar sem outra pessoa. Clicar de novo troca o nível: tranquilo (acerta uns 72% das notas), afiado (87%) ou fera (96%); a dificuldade das notas dele é a do cartão. O rival não entra em recorde nem ganha faixa. Os números ficam em `BOTA`, no `index.html`.

### Aprender a tocar

No camarim, o botão **Aprender a tocar** abre um tutorial de cerca de 1 minuto, para uma pessoa, no Fácil. São quatro passos: nota, nota longa, frase de estrelas e soltar o poder (no teclado e na bateria, que não têm nota longa, são três). Cada passo repete até dar certo; depois de 2 repetições aparece "Pular este passo", e a pausa (Esc ou Start) também deixa pular. Na primeira vez que o jogo abre, um aviso no alto do camarim oferece o tutorial. Nada do tutorial entra em recorde.

### Quem joga aqui (perfis com nome)

Desde 20/12/2026 cada pessoa pode jogar com o próprio nome.

- **Cadastrar:** em **Controles e ajustes**, "Quem joga aqui": digite o nome e clique em Adicionar (até 12 pessoas, 16 letras). Dá para renomear e tirar; renomear leva junto os recordes da pessoa, e tirar apaga os recordes dela (os da casa continuam).
- **Escolher no camarim:** o cartão de cada lugar ocupado mostra "Quem toca". Clicar no nome passa para a pessoa seguinte que ainda não está em outro lugar, depois Convidado, e volta. No controle, apertar o analógico (o clique) faz o mesmo. Sem nenhum nome cadastrado, o clique pergunta um nome.
- **Lembrança:** o jogo guarda o último nome de cada controle e de cada conjunto de teclas, e a pessoa já entra com ele da próxima vez.
- **Convidado:** quem joga sem nome só conta para o recorde da casa.
- **Recordes:** cada pessoa tem os próprios, com as mesmas regras. O recorde da casa continua um só e mostra, entre parênteses, quem fez o maior acerto. O cartão do lugar mostra "Seu melhor" e "Da casa"; o cartão da música mostra o nome de quem tem o melhor resultado.
- **Tela final:** o cartão traz o nome ("Bela · Guitarra"), "Recorde seu!" quando a pessoa passa o próprio recorde e "Você passou o Juan!" quando ela toma o recorde da casa de outra pessoa. O placar da festa também mostra os nomes.
- **Onde fica:** no navegador (`qe-pessoas` e `qe-recordes-pessoas`) e no `recordes.json`, em "pessoas".

O que ficou de fora: a turnê continua sendo da casa; não há foto, cor nem senha; os recordes de antes dos perfis ficam como recorde da casa, sem nome.

Testado no jogo aberto com duas pessoas de teste: escolher o nome, lembrar o nome ao entrar de novo, primeiro registro, recorde próprio, tomar o recorde da casa, Convidado passando (o nome sai), renomear, tirar e voltar tudo do arquivo com o navegador zerado. Os shows do teste foram encerrados na hora, com os acertos postos à mão, e a troca de nome pelo analógico **não foi testada com um controle de verdade** (nem com Joy-Con pela ponte). O desenho está em `docs/2026-12-20-perfis-com-nome.md`.

### Recordes e estrelas

O jogo guarda o melhor resultado de cada música, por instrumento e dificuldade: o maior acerto (com as estrelas: 5 a partir de 95%, 4 de 85%, 3 de 70%, 2 de 50%), a maior pontuação e a maior sequência. Os pontos do modo Banda e os pontos de duelo ficam em recordes separados. O recorde é da casa; com os perfis (veja "Quem joga aqui"), ele mostra quem fez, e cada pessoa tem também os próprios.

- O cartão de cada música mostra o melhor resultado ("Melhor: ★★★★☆ baixo, Difícil").
- Com a música escolhida, o cartão do seu instrumento mostra o seu alvo naquela dificuldade.
- A tela final avisa "Recorde novo!" e mostra o valor anterior.
- Só conta show que chegou ao fim. "Usar minha música" não guarda recorde.
- Os recordes ficam no navegador e, desde 20/12/2026, também no arquivo `recordes.json`, na pasta do jogo. Assim eles não somem se os dados do navegador forem apagados, e valem em outro navegador neste computador.
- Como funciona: a cada show que termina, o jogo manda os recordes ao servidor do jogo (`ferramentas/servidor_jogo.py`), que junta com os do arquivo e fica com o melhor de cada número. Ao abrir, o jogo lê o arquivo e junta com os do navegador. Na primeira vez, os recordes que já estavam no navegador vão para o arquivo sozinhos. Só vale abrindo o jogo pelo `jogar.command`.
- O arquivo entra nas gravações do git, como os outros. Para levar os recordes a outro computador, copie o `recordes.json` para a pasta do jogo de lá.
- Para zerar: **Controles e ajustes**, botão **Apagar recordes**, que limpa o navegador e o arquivo. Outro navegador que ainda tenha os recordes antigos devolve os dele ao arquivo quando abrir o jogo.
- Testado: as regras de juntar e o servidor em `baixador/testes/test_pausa_no_show.py`; no jogo aberto, um recorde posto no navegador foi para o arquivo e, com o navegador zerado, voltou do arquivo para o cartão da música. Só as favoritas e os ajustes continuam só no navegador.

### Adiantado ou atrasado

Em cada acerto que não é Perfeito, o texto diz o lado: "Boa · cedo" ou "Ok · tarde". Embaixo da pista, à direita, uma régua pequena mostra os últimos toques: o risco do meio é a nota, tracinho à esquerda é cedo (azul), à direita é tarde (laranja). Na tela final, cada cartão mostra a média ("22 ms atrasado"). Se a média de alguém passa de 30 ms, aparece a dica de refazer a calibração, com o botão. Para esconder o marcador: **Controles e ajustes**, opção **Mostrar adiantado/atrasado**.

### Destaques no fim do show

Com duas pessoas ou mais, cada uma pode sair com uma faixa (no máximo uma por pessoa):

- **Destaque da noite** (Banda) ou **Destaque do time** (Duelo, em time com mais de uma pessoa): mais pontos.
- **Mais preciso**, **Maior sequência**, **Só Perfeitos** (maior parte dos acertos em Perfeito), **Mão firme** (menos toques fora), **Mestre dos poderes** (mais poderes usados), **Rei do solo** (melhor acerto nos solos, com 80% ou mais), **Anjo da guarda** (quem mais salvou colegas, na Banda) e, no Duelo, **Muralha** (mais ataques abafados).

Cada faixa só sai para quem foi de fato o melhor do palco naquele critério, sozinho na frente; ela não desce para o segundo colocado. Quem ganha mais de uma fica com a de maior folga.

### Capa do álbum na lista

O cartão de cada música mostra a capa, à esquerda. A imagem é a capa que o DOWNloader já embute no MP3 ao baixar; ela é cortada em quadrado e guardada pequena em `musicas/<pasta>/capa.jpg` (uns 10 KB cada). Nada é baixado da internet para isso.

- **Música nova:** o preparo tira a capa sozinho.
- **Música que já existia:** `.venv/bin/python ferramentas/capas.py` tira a capa de todas as que ainda não têm (com `--refazer`, de todas).
- **Sem capa:** música cujo MP3 original não está mais em `MP3/` ou `entrada/` fica com o cartão como antes. Para pôr uma capa à mão, salve uma imagem quadrada como `capa.jpg` na pasta da música e rode a ferramenta.

### Salvar o colega (Banda)

Na Banda, com duas pessoas ou mais, soltar um poder também socorre quem está mal:

- **Em perigo:** quem está com o medidor de rock no vermelho (abaixo de 25), com a pista piscando.
- **O socorro:** quando alguém solta qualquer poder de ajuda, cada colega em perigo volta com o medidor na metade, com o som ligado e com 2 erros perdoados.
- **Na pista:** quem foi salvo vê "Juan te salvou!", e quem salvou vê "Você salvou Bela!". Sem nome escolhido no camarim, aparece o instrumento.
- **Pedido de ajuda:** quando alguém entra em perigo e a banda tem um poder na fila, a pista dos colegas mostra "Bela precisa de ajuda" (no máximo a cada 20 segundos por pessoa).
- **Na tela final:** a linha "Colegas salvos" e a faixa **Anjo da guarda**.

Ninguém é punido a mais e os pontos não mudam. No Duelo, no tutorial e tocando sozinho nada disso acontece.

### Solo em destaque

Em 12 músicas o jogo sabe onde está o solo e põe em destaque para quem toca aquele instrumento:

- **Antes:** três segundos antes, a pista avisa "Solo de guitarra em 3", 2, 1.
- **Durante:** o trecho do solo fica dourado na pista e aparece o acerto do solo ("Solo: 87%").
- **No fim:** um carimbo com o resultado ("Solo: 94%" ou "Solo perfeito!"). Com 90% ou mais, a plateia grita.
- **Na tela final:** a linha "Solos" no cartão de quem solou e a faixa **Rei do solo**.
- **Na lista:** a música com solo mostra "Solo" na linha de baixo do cartão.

O solo não dá pontos a mais: a pontuação e os recordes são os mesmos de antes. No treino e no tutorial não há destaque de solo.

O solo só aparece se a pessoa tiver pelo menos 8 notas dele na dificuldade em que toca. O solo de teclado vale também para a guitarra quando ela pega a parte emprestada (sem ninguém no teclado).

De onde vem: da tablatura, que marca o compasso em que o solo começa ("Guitar Solo", "Bass Solo", "Organ Solo"). Por isso só as músicas com o baixo pela tablatura e com essa marca têm solo; nas outras o jogo não adivinha. Para marcar os solos de uma música (não muda nenhuma nota):

```bash
.venv/bin/python ferramentas/solos.py <pasta-da-musica>
```

Com `--medir` ela só mostra os trechos, e com `--todas` passa por todas as músicas. Para tirar o destaque de uma música, apague o campo `"solos"` do `notas.json` dela.

Alguns solos são longos porque a tablatura marca assim: o de baixo em Slow Ride dura 2 minutos, e os de guitarra em Fairies Wear Boots e How Many More Times, 1 minuto e meio.

### Duelo de times

No alto do palco, escolha **Duelo de times**: dois times (Faísca e Trovão), de 1x1 a 4x4, no mesmo computador. Cada time escolhe seus instrumentos, sem repetir dentro do time; os dois times podem ter o mesmo instrumento. Quem entra por tecla ou controle cai no time com menos gente, e o show só começa com os times do mesmo tamanho. Para 4x4 são 8 pessoas: os quatro conjuntos de teclas mais quatro controles.

Vence o time com mais **pontos de duelo**. Cada pessoa ganha até 100.000 pelo quanto acertou da sua parte, em qualquer dificuldade, então qualquer instrumento e qualquer dificuldade podem ganhar. A Sintonia (todo o time com 10 seguidas) dobra só os pontos daquele time. No meio do topo da tela, o cabo de guerra mostra quem está na frente.

Cada dificuldade compensa de um jeito: quem escolhe mais difícil erra mais, então cada erro pesa menos; quem escolhe mais fácil erra menos, então ganha poder mais rápido.

| | Fácil | Médio | Difícil | Expert |
|---|---|---|---|---|
| Máximo de pontos de duelo | 100.000 | 100.000 | 100.000 | 100.000 |
| Quanto pesa cada nota errada (ou acerto imperfeito) | inteira | 85% | 70% | 60% |
| Rapidez para encher a barra de poder | +30% | +15% | normal | normal |

O acerto é contado nota a nota (Perfeito vale a nota inteira, Boa 70%, Ok 40%, erro nada, e as notas longas pelo tempo segurado), sem o multiplicador: assim uma parte com mais notas não pesa mais que outra. Por exemplo: 90% de acerto no Fácil dá 90.000; 85% no Difícil dá 89.500; 80% no Expert dá 88.000. Durante o show, só contam as notas que já passaram. Os pontos que a Sintonia e os poderes somam por cima contam igual para todos. Os valores ficam em `DIFF_ERRO` e `DIFF_ENERGIA`, no `index.html`, para ajustar depois de jogar.

### Poderes

As notas em estrela formam frases de energia: acerte a frase inteira para encher a barra do time. Quando ela enche, sai um poder sorteado do instrumento de quem completou a frase, e ele entra na fila do time (até 3, com ícones no canto do time). Botão de poder: Espaço (A S J K L), 1 (Q W E R T), Shift esquerdo (Z X C V B), 0 (Y U I O P) ou o botão de cima do controle. Um toque solta o primeiro poder da fila: a ajuda vale para o seu time e o ataque vai para o outro (só no Duelo). Segurar 1 segundo passa o primeiro para o fim da fila. Todo ataque pode ser abafado, gastando o primeiro poder da fila. Com uma ajuda ativa, a pista do time fica elétrica (raios nos trilhos, notas e chamas azuis). Os detalhes estão em [PODERES.md](PODERES.md).

### Notas longas

Na guitarra e no baixo, algumas notas têm uma cauda: acerte a nota e continue segurando a tecla até a cauda acabar. Segurar vale 50 pontos por segundo (vezes o multiplicador). Soltar antes da hora só para de pontuar; não quebra a sequência. Teclado e bateria não têm notas longas. Nas dificuldades mais fáceis há mais notas longas, porque há mais espaço entre as notas.

Para marcar as notas longas em músicas que já estavam preparadas, sem mudar nenhuma nota:

```
.venv/bin/python ferramentas/sustentar.py
```

### Voz e sintetizador

Nas músicas preparadas a partir de dezembro de 2026, a voz e o sintetizador têm lugar próprio na banda, ao lado dos quatro de sempre. O sintetizador é a faixa que o Demucs chama de "other": synths, cordas, metais e o que mais não for guitarra, piano, baixo, bateria ou voz. Cada música mostra só os lugares que tem: o cartão da música traz os ícones, e no camarim os cartões de voz e sintetizador aparecem só quando a música tem esses instrumentos. Um instrumento que quase não soa na música (menos de 15% da energia da faixa mais forte) não vira lugar: a faixa dele toca sozinha. Assim, uma música pop ou eletrônica sem guitarra nem piano ainda tem baixo, bateria, voz e sintetizador para quatro pessoas.

A voz tem notas longas, como guitarra e baixo. Poderes da voz: Afinação perfeita e Harmonia (ataques: Microfonia e Notas fantasma). Do sintetizador: Levada e Contagem (ataques: Fuzz e Acorde trocado). No Duelo, cada time continua com até 4 pessoas, escolhidas entre os instrumentos que a música tem.

As músicas preparadas antes disso continuam com quatro lugares, e as notas delas não mudam. Para dar voz e sintetizador a uma delas (separa de novo com o Demucs, alguns minutos por música; as notas de guitarra, baixo, teclado e bateria ficam como estão, inclusive as de tablatura):

```
.venv/bin/python ferramentas/voz_synth.py <pasta-da-musica>
```

Sem nome de pasta, faz todas. Nas músicas sem piano, em que a voz tocava no lugar do teclado, as notas desse lugar passam para a voz (sem as que eram de outros instrumentos, nos trechos sem canto) e o teclado fica desativado; depois disso, `aplicar_tab_banda.py` e `pistas_som.py` não mexem mais na voz dessa música. O arquivo anterior fica em `notas.antes-voz-synth.json`.

### Cantar no microfone

Quem está no lugar da Voz pode cantar em vez de apertar os botões. Vale para as músicas que têm lugar de voz (31 hoje).

- **Ligar:** no camarim, no cartão da Voz, clique em "Cantar no microfone". O navegador pede a permissão do microfone. Uma pessoa por vez.
- **Na pista:** as barras cor-de-rosa são as notas da música: mais à esquerda é mais grave, mais à direita é mais agudo. A bolinha na linha é a sua voz; ela fica verde quando está na nota.
- **Fácil:** basta cantar na hora em que há voz, em qualquer nota.
- **Médio, Difícil e Expert:** a nota precisa estar perto da certa (até 2,5, 1,8 e 1,2 semitons). Vale em qualquer oitava, para voz grave e aguda.
- **Pontos:** cada nota cantada vale o mesmo que uma nota tocada, então recordes e estrelas são os mesmos de quem usa os botões. O botão de poder continua no teclado ou no controle.
- **Letra:** o jogo não mostra; é preciso saber a música.

Cuidados:

- **Caixa de som:** o microfone também ouve a voz original que sai da caixa e pode "cantar sozinho". O jogo pede ao navegador para cancelar o eco, mas o melhor é usar fone de ouvido ou cantar com o microfone perto da boca.
- **Atraso:** se as notas só contam quando você canta adiantado ou atrasado, mude "Atraso do microfone" em "Controles e ajustes" (começa em 120 ms).
- **Só pelo `jogar.command`** (ou outro endereço `localhost`): o navegador não libera o microfone para página aberta direto do arquivo.

A altura da voz de cada música fica em `musicas/<pasta>/canto.json`, tirada da faixa da voz (uns 7 segundos por música; não mexe no `notas.json`). O preparo faz isso sozinho nas músicas novas. Para as que já existiam:

```
.venv/bin/python ferramentas/altura_voz.py --todas
```

Música com voz mas sem `canto.json` (hoje, Just a Good Feeling, em que quase não há canto) vale só pelo ritmo em todas as dificuldades.

### Músicas sem teclado

Nas músicas preparadas antes da voz e do sintetizador terem lugar próprio: quando o preparo não acha uma faixa de piano ou teclado na música, o lugar do teclado fica desativado nela: a pista aparece vazia, com um aviso, e apertar as teclas não conta erro. O som dessa faixa (a voz, em geral) toca sozinho. O cartão do teclado no camarim avisa antes de começar.

### Calibrar som e tela

TV, caixa Bluetooth e alguns monitores atrasam o som ou a imagem. No camarim, abra **Controles e ajustes** e clique em **Calibrar som e tela**. São duas partes: primeiro você aperta junto com os cliques, depois aperta quando a bolinha cruza a linha. Cada parte acaba sozinha quando há 8 toques regulares (os dois primeiros são aquecimento), em uns 7 segundos; a régua embaixo mostra se os toques estão juntos ou espalhados. No fim aparece o resultado, ao lado dos valores de antes: **Usar estes valores** (ou Enter) ou **Medir de novo**. Refaça se trocar de TV, caixa de som ou controle.

Sem calibrar: quando alguém termina uma música tocando mais de 30 ms adiantado ou atrasado, a tela de resultado oferece **Corrigir o atraso**, que acerta o atraso do som com um clique, pelo que o jogo mediu nos próprios acertos.

### Se o jogo engasgar

**Tela de alta densidade (20/12/2026).** O teste anterior era em 1366x683 @1. Em 1280x644 @2 (como o MacBook; `QE_TESTE_DPR=2 MOZ_HEADLESS_WIDTH=2880 MOZ_HEADLESS_HEIGHT=1620 rodar.sh ...`) o quadro custava 30 ms: palco completo 21, sem fachos 14, sem fachos nem fumaça 5, cada pista 4. O ajuste antigo levava quase um minuto para compensar, e cada troca de resolução dá um soquinho de 0,2 a 0,3 s (o `fit()` refaz o palco). Agora (`leveIni`, `leveGuarda`, `ajustaResolucao`): com 3 pistas ou mais o show já começa mais leve; a cada 45 quadros o jogo mede o tempo do próprio desenho; se passa de 11 ms (ou há quadros lentos em duas janelas seguidas), tira fachos e fumaça de uma vez e depois desce a resolução num passo calculado para o desenho caber em 9 ms. O resultado vale por número de pistas e fica 12 horas em `qe-leve`. Medido: quadros lisos de 88% para 98%. O teste roda sem placa de vídeo; no Firefox de verdade o custo pode ser menor, e aí o jogo mantém mais resolução.

**Muitos jogadores (19/12/2026).** Medido no Firefox com 4 controles simulados tocando juntos (`rodar.sh ... "index.html?teste=1&musica=Not%20There&ate=60&tocam=4"`): o desenho do quadro ia de 8 ms (1 pista) a 17 ms (4 pistas), acima dos 16,7 ms de um quadro. A parte mais pesada era o palco do fundo (7 a 8 ms), quase todo dos fachos de luz; cada pista custa uns 2 ms. Agora o jogo deixa o palco leve sozinho quando mais de 8% dos quadros passam de 20 ms: primeiro tira os fachos de luz, depois a fumaça, e só então baixa a resolução, aos poucos. Guarda o nível para cada número de pistas (`QPN`). Resultado com 4 jogadores: quadros lisos (até 20 ms) de 83–87% para 98%. Desenhar a luz numa tela à parte em meia resolução foi tentado e não ajudou: juntar essa tela de volta custava o mesmo. `QETEST.partes(n)` mede palco, cada pista e o quadro inteiro.

**O preparo pausa sozinho durante o show (20/12/2026).** Preparar músicas enquanto se joga era a causa mais forte de engasgo. Agora o jogo cuida disso: quando o show começa, o preparo (a fila do DOWNloader ou o `preparar.command`) fica congelado, e continua do ponto em que parou quando o show acaba (tela final ou volta ao camarim). Conta como show: tocando, em pausa, no treino, no tutorial e a festa inteira, com os intervalos. Quem faz isso é o servidor do jogo, `ferramentas/servidor_jogo.py`, aberto pelo `jogar.command` no lugar do servidor simples de antes: a página avisa a cada 5 s que há show; se os avisos param por 15 s (navegador fechado ou travado), o preparo é solto. Fechar o jogo também solta, e abrir o jogo solta um preparo que tenha ficado congelado numa queda. Só o `preparar.py` desta pasta e os filhos dele são congelados. Enquanto isso, `baixador/fila.py` e a tela do DOWNloader mostram "Em pausa: tem show rodando no jogo". O preparo congelado continua na memória (1,6 a 2,5 GB); o que engasgava era o processador. Se um preparo ficar parado sem motivo: `/usr/bin/python3 ferramentas/servidor_jogo.py --soltar`. Só vale abrindo o jogo pelo `jogar.command`. Testado com um preparo de mentira (congela pai e filho, não toca no preparo de outra pasta, solta no fim, solta sozinho sem avisos e ao fechar: `baixador/testes/test_pausa_no_show.py`) e, no jogo aberto, com o aviso chegando no show, na pausa e no tutorial e parando no camarim. **Não foi medido** com um preparo de verdade rodando durante um show; a medida de engasgo de 19/12 não foi repetida. O desenho está em `docs/2026-12-20-pausar-preparo-no-show.md`.

**Por que o preparo pesa.** Foi a causa mais forte de engasgo que apareceu nas medidas. A fila do baixador (e o `preparar.py`) usa até 4 ou 5 dos 8 núcleos do computador (em média, 2,5) e de 1,6 a 2,5 GB enquanto prepara cada música, uns 6 minutos por música. No teste de 19/12/2026, tocando uma música de 4 minutos com a fila rodando, 40 quadros levaram 50 ms ou mais (o pior, 234 ms), todos em momentos em que a fila usava mais de um núcleo inteiro. Com o computador livre, a mesma música teve 4 quadros de 50 ms e nenhum acima disso depois da primeira nota. Foi uma rodada só com a fila ligada, então a ligação é provável, não provada; o que não pesou foi a memória: com a música aberta inteira (630 MB) e o computador livre, a tela também não engasgou. Para saber se a fila está rodando: `baixador/.venv/bin/python baixador/fila.py`.

**Memória.** O jogo guarda só os MP3 das faixas da música (30 a 60 MB) e abre o som em pedaços de 12 segundos, uns 12 segundos antes de cada um tocar. Cada pedaço é devolvido assim que acaba de tocar. Quem devolve é o jogo (`largar`, no index.html), porque o navegador não faz isso sozinho: no Firefox, sem a devolução, a página ia de 250 a 630 MB ao longo de uma música de 4 minutos, chegando ao mesmo que a música aberta inteira ocupa. Medido no Firefox numa música de 6 faixas e 4 minutos: a página fica entre 190 e 260 MB a música toda, contra 610 a 640 MB com a música aberta inteira, e a música carrega em 1,3 s em vez de 3,6 s. O som é o mesmo: emendados, os pedaços saem iguais ao arquivo aberto inteiro (a maior diferença, nas 6 faixas e em todas as emendas, é de 1 passo de 16 bits). Se um arquivo não puder ser cortado, ele é aberto inteiro, como antes.

**Jeito antigo.** Em **Controles e ajustes**, a caixa **Abrir a música inteira na memória (jeito antigo)** volta a abrir a música toda de uma vez. Com o computador livre, os dois jeitos desenham a tela igualmente bem; o antigo só gasta mais memória. Ligue só se ouvir alguma falha no som.

O desenho da tela é leve (menos de 1 ms por quadro), e os efeitos dos poderes só processam o som enquanto algum poder está ativo.

**Como foi testado (19/12/2026).** No Firefox 162 sem janela e mudo, com um perfil temporário e um jogador automático, tocando *She's Not There* inteira: os 126 pedaços (21 momentos, 6 faixas) entraram no ponto exato, prontos de 11 a 14 s antes de tocar; 430 de 430 notas acertadas; nenhum erro na página; o botão **Corrigir o atraso** apareceu e funcionou. Também passaram: pausar, treinar a 75% e voltar à música inteira; trocar de música no camarim; a caixa do jeito antigo; e a calibração com toques automáticos. Não foi testado com a janela visível nem com uma pessoa tocando. O roteiro do teste fica em `ferramentas/teste_firefox/` (o começo do `rodar.sh` explica como repetir); ele não muda o jogo nem usa o Firefox do dia a dia.

## Colocar suas músicas

1. Coloque o arquivo (MP3, WAV, M4A ou FLAC) na pasta **entrada** ou **MP3**.
2. Dê dois cliques em **preparar.command** e espere. Cada música leva alguns minutos.
3. Abra o jogo: a música aparece na lista com "Faixas separadas".

O cartão da música mostra o artista, o nome e de onde vieram as notas: **Tablatura** (guitarra, baixo e bateria), **Tablatura em parte** (os instrumentos que vieram dela ganham um fio azul embaixo do ícone), **Chart feito à mão** ou **Automático**. Artista e nome ficam em `musicas/nomes.json`, uma linha por música: `"<pasta>": ["Artista", "Nome"]`. Música que não está lá aparece com o nome do arquivo. Depois de editar esse arquivo:

```
.venv/bin/python ferramentas/nomes.py
```

O preparo e as ferramentas de tablatura já deixam isso em dia sozinhos.

O preparo usa cinco ferramentas:

- **Demucs** separa a música em guitarra, baixo, piano, bateria e voz.
- **Madmom** encontra as batidas e o começo de cada compasso.
- **Basic Pitch** transcreve guitarra, baixo e teclado em notas (altura e momento exatos). Na guitarra e no baixo ele dá só a altura de cada nota.
- **STRUM** transcreve a bateria (bumbo, caixa, chimbal, pratos e tons) e acha o momento de cada nota da guitarra. Se ele não estiver instalado, o librosa faz esse papel, com menos precisão.
- No baixo, o momento de cada nota vem do aumento de energia nos graves (librosa). Assim notas iguais seguidas, comuns no baixo de rock, não viram uma nota só.
- **librosa** lê os arquivos de áudio.

Na guitarra, no baixo e na bateria, cada nota é levada ao começo do ataque no som (os detectores marcam o pico, 20 a 40 ms depois). Na bateria, o ataque é procurado na faixa de cada peça: graves no bumbo, médios na caixa, agudos no chimbal, nos pratos e nos tons. As notas não são puxadas para a grade do ritmo: o momento fica o do ataque no áudio. Quem errar some da música até voltar a acertar.

Músicas preparadas antes de 11/12/2026 tinham a bateria no pico, até 30 ms atrasada (dava para sentir no Fácil e no Médio, onde as notas ficam isoladas). Para corrigir as que já estavam prontas, sem preparar de novo (leva segundos; a bateria anterior fica em `notas.antes-alinhar.json`):

```
.venv/bin/python ferramentas/alinhar_bateria.py
```

Sem tablatura, na guitarra e no baixo as pistas são decididas por frase: dentro de uma frase a mesma nota cai sempre na mesma pista, e nota mais aguda fica mais à direita (com tablatura, veja "Pistas e níveis pela tablatura"). Duas notas diferentes tocadas juntas (o acorde de quinta do rock) viram nota dupla no Expert (no Difícil, só nas notas do tempo e do contratempo). Para refazer só a guitarra de uma música (leva segundos):

```
.venv/bin/python ferramentas/refazer_guitarra.py <pasta-da-musica>
.venv/bin/python ferramentas/refazer_baixo.py <pasta-da-musica>
.venv/bin/python ferramentas/refazer_teclado.py <pasta-da-musica>
```

No teclado (ou na voz, quando a música não tem teclado), cada nota vai para o ataque mais próximo no som, notas repetidas em rajada viram uma só e nunca há duas notas a menos de 0,2 s uma da outra.

### Baixo pela tablatura

Quando existe uma tablatura com ritmo da música (Songsterr), o baixo pode vir dela: a tablatura diz quais notas existem e cada uma é levada ao ataque mais próximo no som. Entram as notas que o detector não ouve (galope, baixo distorcido) e saem as que eram bumbo vazado na faixa do baixo. Os dados da tablatura ficam em `partituras/<pasta-da-musica>/songsterr.json` (lidos no navegador) e as repetições em `partituras/repeticoes.json`.

Para ler uma tablatura nova: abra a página dela no navegador do Playwright e guarde o que a própria página carrega (o `meta.current` do estado da página, as faixas `0.json`, `1.json`... e a lista de pontos de sincronia, que chega comprimida em zstd). `ferramentas/ler_songsterr.py <cru.json> <saida.json> [--vp <pontos.json>]` converte isso no formato do `songsterr.json`, já com as repetições e o suingue em `flags`. A conversão foi conferida contra a tablatura guardada de Easy Lover e saiu idêntica. Nota abafada sem casa escrita (o "x") fica com altura `null` e não vira nota no baixo.

```
.venv/bin/python ferramentas/aplicar_tab.py <pasta-da-musica> --medir
.venv/bin/python ferramentas/aplicar_tab.py <pasta-da-musica>
```

Depois do baixo, a guitarra e a bateria da mesma tablatura (só nas músicas em que o baixo veio dela):

```
.venv/bin/python ferramentas/aplicar_tab_banda.py <pasta-da-musica>
```

Na guitarra vale, em cada compasso, a faixa de guitarra da tablatura com mais notas. Na bateria o momento das batidas continua vindo do som; a tablatura corrige a peça e acrescenta a batida que faltava quando há ataque no som. As notas automáticas ficam em `notas.auto-tab.json`.

Com `--medir` só mostra o quanto a tablatura bate com a gravação. Sem ele, grava o baixo novo se o alinhamento for bom; se não for (outra versão da música, tablatura incompleta), fica o automático. O baixo anterior fica em `notas.antes-tab.json`, e `refazer_baixo.py` não mexe mais no baixo que veio de tablatura.

**Trecho aceito pelo ritmo (20/12/2026).** A tablatura só valia num trecho se a altura escrita soasse no som do baixo. No slap e pop e em nota muito curta, a rede não ouve a altura, e o trecho ficava com o baixo automático mesmo com o ritmo todo batendo: o verso de Slow Ride tinha 18 notas em 19 s e nenhum slap. Agora, sem a altura confirmada, o trecho vale se 75% das notas escritas acham ataque no som e 75% dos ataques fortes do som (fora o bumbo vazado) têm nota escrita (`RITMO` em `aplicar_tab.py`). A segunda conta segura a tablatura rala em cima de um baixo cheio (improviso de How Many More Times), que continua no automático. Mudou o baixo de Slow Ride (181 → 237 de 263 compassos pela tablatura, 1283 → 1490 notas, 103 → 201 com efeito), Fairies Wear Boots (160 → 182 de 185), How Many More Times (+7 compassos) e One Thing Leads to Another (+1). O `--medir` mostra quantos compassos entraram pelo ritmo.

**Ritmo regular no baixo (20/12/2026).** O ataque achado no som fica até 50 ms do momento escrito, para um lado ou para o outro, e colcheias iguais apareciam desiguais na pista: em Slow Ride, 25% dos intervalos entre notas vizinhas saíam mais de 30 ms fora do escrito (o Perfeito tem 45 ms). Agora cada nota encaixada só pode ficar a até 20 ms do ritmo escrito (`FOLGA` em `aplicar_tab.py`), depois de descontado o desvio que o trecho inteiro tem (a mediana das notas a até 1 s: o baixo tocando adiantado ou atrasado continua valendo). Em Slow Ride o desvio-padrão do intervalo entre vizinhas caiu de 28 para 19 ms. Duas ideias foram testadas e descartadas: ficar só com o estalo ou só com o grave quando a mesma nota dá dois ataques a uns 40 ms um do outro (nenhuma das duas melhorou a medida). Só vale para o baixo que vem da tablatura; guitarra e baixo automático não mudaram.

**Baixo em outra faixa do som e trecho sem acento (20/12/2026).** Mais dois casos em que a tablatura era recusada e o trecho ficava vazio, os dois vistos em Slow Ride. (1) O separador pôs o slap do segundo verso (140 a 147 s) na faixa da guitarra e deixou a do baixo muda: agora, compasso com notas escritas, faixa do baixo quase muda (menos de 25% do volume forte) e grave de 40 a 300 Hz na faixa da guitarra ou na dos outros instrumentos vale pela tablatura, no momento escrito, desde que haja um compasso aceito a até 6 de distância. (2) Baixo corrido e sem acento (fim da música): com menos de 4 ataques fortes no trecho não há o que conferir no segundo sentido, e valem as notas escritas que acharam ataque; e os ataques de dentro de um compasso esticado não contam contra os vizinhos. Slow Ride: 237 → 247 de 263 compassos, 1492 → 1542 notas. Os vazios longos que sobraram nela (118 a 127 s, 192 a 200 s, 251 a 293 s) são pausas do baixo na própria tablatura.

**Guitarra: as mesmas regras do baixo (21/12/2026).** Três coisas que o baixo ganhou passaram a valer para a guitarra. (1) Os compassos em que a tablatura vale são os mesmos do baixo (`compassos_que_valem`, em `aplicar_tab.py`): antes a guitarra, a bateria e o teclado usavam só a conferência da altura, e a guitarra de Slow Ride valia em 166 de 263 compassos; agora vale em 232. (2) Ritmo regular: cada nota da guitarra encaixada no som fica a até 20 ms do ritmo escrito (`regular`); o desvio-padrão do intervalo entre notas vizinhas caiu, nas 35 músicas, de 19–56 ms para 17–33 ms. (3) Modelo para as músicas em que a guitarra não veio da tablatura (`ferramentas/guitarra_modelo.py`, gabarito em `musicas/guitarra_gabarito.npz`): o mesmo caminho do baixo, com mais uma medida, o que o detector do `preparar.py` (STRUM e espectro) achou naquele ponto. Avaliando cada música com o modelo treinado nas outras: 0,67 → 0,71 de média (F1 a 50 ms), melhor em 30 de 35 e pior em 4. O ganho é menor que o do baixo e vem de acertar mais (menos nota falsa), não de achar mais notas: nas 10 músicas em que foi aplicado a guitarra ficou com 7% a 30% menos notas. Fica de fora quem tem parte emprestada na guitarra (Do It Again, Kiss, Jorge & Mateus, Video Games), o chart feito à mão (Promises, Promises) e as músicas em que o modelo cortaria mais de 30% (Crank 2, Same Side). O `aplicar_tab_banda.py` guarda em `tablatura.guitarra_trechos`, no `notas.json`, os trechos em que a guitarra veio da tablatura; é o que o modelo usa de gabarito. A guitarra anterior fica em `notas.antes-guitarra-modelo.json`.

```
.venv/bin/python ferramentas/guitarra_modelo.py --medir
.venv/bin/python ferramentas/guitarra_modelo.py <pasta-da-musica>
.venv/bin/python ferramentas/guitarra_modelo.py --todas
.venv/bin/python ferramentas/guitarra_modelo.py --treinar
```

**Bateria: ritmo regular e peças juntas (21/12/2026).** Na bateria o momento de cada batida vem do som, e cada peça é achada na sua faixa: o bumbo e o chimbal do mesmo tempo saíam a 10, 20, 30 ms um do outro. Com tablatura de bateria (41 músicas, `aplicar_tab_banda.py --so bateria`): a batida que casa com a tablatura fica a até 20 ms do ritmo escrito e as peças escritas juntas saem no mesmo instante; antes, de 1% a 42% das batidas estavam fora desse limite e até 43% das peças escritas juntas estavam a mais de 30 ms uma da outra (Your Love 43%, Bang Bang 34%, Prowler 32%). Os compassos em que a tablatura vale são os mesmos do baixo. Sem tablatura de bateria (11 músicas, `ferramentas/bateria_juntas.py`): peças diferentes a até 35 ms são a mesma batida e passam para o instante do bumbo ou da caixa; os níveis são refeitos depois, e o chimbal que agora cai junto do bumbo ou da caixa sai do Fácil e do Médio (em You Can Do Magic o Fácil foi de 805 para 518 batidas). A bateria anterior fica em `notas.antes-bateria-juntas.json`. Tentado e deixado de lado: um modelo para corrigir a peça de cada batida, como os do baixo e da guitarra. Treinado nas 41 músicas e medido em cada uma com o modelo das outras, a peça certa foi de 89,5% para 89,3% (160 trocas consertaram, 251 estragaram): o erro de peça muda de música para música e não se aprende de uma para outra. O `notas.auto-tab.json` guarda em `drums_tab` o que a tablatura confirmou, para quem quiser medir de novo.

```
.venv/bin/python ferramentas/bateria_juntas.py <pasta-da-musica> [--medir]
.venv/bin/python ferramentas/bateria_juntas.py --todas
```

**Teclado: as notas escritas onde elas acham o som (21/12/2026).** No teclado de verdade a tablatura só dava a altura; as notas eram as do som. Agora, como na voz, na guitarra e no baixo, cada nota escrita para o teclado é levada ao ataque no som do teclado e fica a até 20 ms do ritmo escrito (`regular`), e a música passa a usar as notas escritas quando elas acham o som em metade dos compassos ou mais; duas notas escritas ou mais no mesmo tempo viram acorde. Medido nas 7 músicas com teclado e tablatura: só One of These Nights passa (75% das notas escritas acham o som, 111 de 130 compassos; 357 → 470 notas, 106 → 437 acordes, e o Fácil foi de 21 para 338 notas). Nas outras o teclado escrito não bate com a faixa separada (Journey 42%, Reelin' in the Years 61%, Green-Eyed Lady 34%, Footsteps in the Dark 64%) ou a tablatura não tem teclado (Brandy, Wrapped Around Your Finger), e fica como era. Onde a tablatura vale, o detector do teclado concorda pouco com ela (em One of These Nights, 46% das notas dele estão na tablatura e ele acha 45% das escritas). Não há modelo para o teclado sem tablatura: o gabarito seria uma música só. O `aplicar_tab_banda.py` guarda os trechos em `tablatura.teclado_trechos`; no estilo clássico, `--so teclado` agora refaz a pista em 3 e os acordes de 3.

**Baixo automático por modelo (20/12/2026).** Nas músicas sem tablatura, as notas do baixo são escolhidas por um modelo treinado nas músicas em que o baixo veio da tablatura (`ferramentas/baixo_modelo.py`; o gabarito fica em `musicas/baixo_gabarito.npz`, junto das músicas, só neste computador). Cada ataque ouvido na faixa do baixo vira um candidato com várias medidas: a força do grave e do estalo, o que a rede do Basic Pitch diz, a distância do bumbo e da caixa, onde cai na batida e, o que fez a diferença, o contexto (se o mesmo ponto tem ataque 2, 4, 8 e 16 batidas antes e depois, a força em relação aos vizinhos). Medido avaliando cada música com o modelo treinado só nas outras (começo da nota a até 50 ms, F1): o detector do `preparar.py` tem 0,80 de média e o modelo, 0,84, melhor em 15 de 18; sem o contexto o modelo não passava do detector. Depois das notas, as pistas e os níveis do baixo são refeitos pelo som (`pistas_som.py --so baixo`), o que deu a essas músicas o riff repetido com o mesmo desenho e o Fácil e o Médio em 4 pistas, que só as cinco de "Sem tablatura: pistas pelo som" tinham. Promises, Promises (chart feito à mão) fica de fora. O baixo anterior fica em `notas.antes-baixo-modelo.json`. O `preparar.py` ainda usa o detector antigo: numa música nova, rode a ferramenta depois do preparo.

```
.venv/bin/python ferramentas/baixo_modelo.py --medir
.venv/bin/python ferramentas/baixo_modelo.py <pasta-da-musica>
.venv/bin/python ferramentas/baixo_modelo.py --todas
.venv/bin/python ferramentas/baixo_modelo.py --treinar
```

Para refazer só as notas de uma música já separada (leva uns 5 minutos, sem separar de novo):

```
.venv/bin/python preparar.py --refazer-notas
```

Músicas baixadas do Apple Music ou do Spotify não funcionam, porque vêm protegidas.

**Pistas e níveis pela tablatura.** Onde a tablatura vale, a pista de cada nota de guitarra e baixo vem do que está escrito no compasso (`ferramentas/pistas_tab.py`), e não mais da frase do som:

- Cada altura tem um lugar ideal entre a primeira e a quinta pista, fixo na música inteira: grave à esquerda, agudo à direita.
- Dentro do compasso, nota mais aguda fica mais à direita e a mesma nota fica na mesma pista. Num solo com mais de cinco alturas, a pista acompanha a subida e a descida da melodia.
- Compassos iguais na tablatura têm sempre o mesmo desenho: o riff que volta é tocado do mesmo jeito.
- O desenho de cada compasso é escolhido para emendar com os vizinhos (a pista não anda para o lado contrário da altura na virada do compasso).
- Acorde de duas notas (o de quinta) ocupa duas pistas vizinhas; acorde cheio (três notas diferentes ou mais) ocupa duas pistas com uma de espaço.

O nível de cada nota vem da posição escrita no compasso e do andamento real daquele trecho: ela entra no nível em que a grade dela (semínima, colcheia, tercina, semicolcheia) respeita o espaço mínimo do jogo (0,36 s no Fácil, 0,18 s no Médio). A 120 bpm: tempos no Fácil, contratempos no Médio, semicolcheias no Difícil. Numa música lenta a colcheia já entra no Fácil. Vale também para a bateria, nas batidas que a tablatura confirma.

Três regras vieram dos guias de quem faz chart para Guitar Hero e Rock Band (o chart fácil é sempre uma redução do difícil, pensada para um iniciante):

- **Fácil e Médio em 4 pistas.** O desenho é refeito em 4 pistas pela mesma regra, em vez de só dobrar a 5ª pista em cima da 4ª (duas notas diferentes viravam a mesma tecla). A pista de 4 fica no 8º campo de cada nota do `notas.json`; nota sem esse campo continua dobrando.
- **Sem salto largo em nota rápida.** Entre os desenhos possíveis de um compasso, perde pontos o que pede um salto de 3 pistas ou mais entre duas notas a menos de 0,2 s.
- **Fácil com respiro.** Com o tempo abaixo de 0,5 s (mais de 120 bpm), o último tempo de cada compasso sai do Fácil; abaixo de 0,4 s (mais de 150 bpm) ficam só os tempos 1 e 3. O que sai continua no Médio. Não vale para a bateria. Os limites ficam em `AREJAR`, em `ferramentas/pistas_tab.py`.

**Dificuldade justa em cada momento.** Em todos os instrumentos e em todas as músicas, o jogo limita quantos toques por segundo cada nível pede em qualquer janela de 2 segundos (acorde e peças da bateria batidas juntas contam como um toque). O trecho abaixo do limite fica como a música é; o trecho acima (solo, virada, baixo correndo) perde as notas menos importantes até caber. Ficam primeiro as notas do nível mais baixo, as que caem na batida, a primeira depois de uma pausa, as acentuadas e as longas; a nota fantasma é a primeira a sair. O Expert não tem limite.

| Toques por segundo | Fácil | Médio | Difícil |
|---|---|---|---|
| Guitarra e baixo | 2 | 3 | 5 |
| Teclado, voz e sintetizador | 2 | 2,5 | 4 |
| Bateria | 2,5 | 4,5 | 6 |

Os valores ficam perto do que 9 em cada 10 trechos de cada instrumento já pediam, então só os picos são aparados. Para mudar, é a constante `DENS` no `index.html`.

**Sem eco de nota escrita.** Na guitarra e no baixo, o ataque forte ouvido no som só entra como nota a mais se estiver a mais de 0,15 s de uma nota escrita; mais perto que isso, é o bend, o slide ou o vibrato da própria nota. Os arquivos de antes ficam em `notas.antes-ecos.json` (guitarra) e `notas.antes-ecob.json` (baixo).

Quando a tablatura de um instrumento não bate nota a nota com o som (guitarra de I Was Made for Lovin' You e de Do It Again) as notas continuam as do som, mas cada uma pega a pista da nota escrita mais próxima. As ferramentas mostram, a cada música, o contorno (quanto a pista sobe e desce junto com a altura) e quantos riffs repetidos ficaram com o mesmo desenho, antes e agora. O estado anterior está em `notas.antes-pistas-tab.json`.

**Teclado.** Nas cinco músicas com teclado de verdade (Reelin' in the Years, One of These Nights, Promises, Promises, Jorge & Mateus e Video Games), o teclado inteiro segue as mesmas regras: pista pelo desenho (a altura é a da melodia, a nota mais aguda tocada junto), desenho refeito em 4 pistas para o Fácil e o Médio, nível pela grade e pelo andamento, e o respiro do Fácil. As notas continuam as do som. Em Reelin' e One of These Nights, onde a tablatura tem nota escrita a até 70 ms, vale a altura escrita e o compasso da tablatura; no resto, a altura ouvida. `aplicar_tab_banda.py <pasta> --so teclado` refaz o teclado das músicas com tablatura, e `pistas_som.py <pasta> --so teclado`, o das outras.

**Estilo clássico.** Nas músicas que aparecem em algum Guitar Hero (Slow Ride e Same Old Song and Dance, do GH3; Do It Again, Livin' on a Prayer e One of These Nights, do World Tour; I Was Made for Lovin' You, do GH5) e, a pedido, Green-Eyed Lady (Sugarloaf) e She's Not There (Santana), que não estão em nenhum Guitar Hero e, sem tablatura, não têm acorde de 3; nelas o sintetizador também segue o estilo, como guitarra e baixo (Fácil em 3 pistas, acordes, nota ligada, nota longa a partir de 0,3 s), depois de ganhar pistas e níveis pelo som (`pistas_som.py <pasta> --so sintetizador`), guitarra e baixo, em todas as dificuldades, seguem o jeito de fazer chart daqueles jogos, sem copiar chart nenhum: com base no Guitar Hero 3: Fácil com 3 pistas (pistas distribuídas pelo uso, para as mais usadas não caírem juntas) e acorde raro, de 2 notas vizinhas, só onde a música tem acorde, na nota do tempo, no máximo um a cada 4 s; Médio com acorde de 2 notas nas notas do tempo (no máximo um a cada 0,7 s), aberto (pista vazia no meio) quando o acorde escrito é largo; Difícil com 5 pistas e acordes de 3 nas notas do tempo e do contratempo (no máximo um a cada 0,6 s), como o GH3 passou a fazer; Expert com acordes de 3 notas (acorde cheio escrito na tablatura sempre; power chord com oitava só no tempo; no máximo um a cada 0,3 s; a 3ª pista é o 10º campo da nota, gravado por `aplicar_tab_banda.py <pasta> --so acordes3`, que não refaz nota nenhuma; nas notas emprestadas, o acorde com pista vazia no meio ganha a do meio; o teclado de verdade, que só One of These Nights tem entre essas músicas, também ganha acordes de 3 no Expert, pelo piano escrito, pelo mesmo comando; o baixo não, porque as tablaturas de baixo não têm acordes), nota ligada automática do Médio para cima (nota a menos de 1/3 de tempo da anterior, sozinha e em outra pista) e nota longa a partir de 0,3 s, nas notas emprestadas também. A lista mostra "Estilo clássico". `ferramentas/estilo_classico.py <pasta>` liga o estilo e grava a pista de 3 (9º campo da nota); `--tirar` desliga. Cópia de antes: `notas.antes-classico.json`. **Bateria no estilo clássico** (o GH3 não tinha bateria; a base é o World Tour, o jogo seguinte do mesmo estúdio, que trouxe a bateria): Fácil com a batida básica do rock (tempos 1 e 3 com qualquer peça, nos tempos 2 e 4 só a caixa, uma peça por vez); Médio com as batidas do tempo e o bumbo do contratempo, aceitando duas peças juntas (nunca três); Difícil em colcheias, sem as semicolcheias; Expert com tudo. Fica no `chartPrepared` do index.html, sem mudar o notas.json. Obs.: a duração da batida por tempo é `beatLenT(t)`; `beatLen(k)` recebe o número da batida. A regravação de guitarra, baixo ou notas emprestadas não escreve os dois campos do estilo clássico (o 9º, a pista do Fácil em 3 pistas, e o 10º, a 3ª nota do acorde): a limpeza de ecos apagou os dois assim, em 18/12/2026. Por isso `aplicar_tab.py`, `aplicar_tab_banda.py` e `emprestar_banda.py` chamam `ferramentas/depois_classico.py` no fim, que roda `estilo_classico.py` e depois `aplicar_tab_banda.py <pasta> --so acordes3` nas músicas desse estilo (conferido: o notas.json sai idêntico ao de antes). Outra ferramenta que regrave essas músicas precisa fazer o mesmo: `.venv/bin/python ferramentas/depois_classico.py <pasta>`.

**Voz no lugar do teclado.** Nas músicas sem teclado de verdade, o lugar do teclado vira **Voz**: o jogador toca a melodia cantada (a faixa `teclado.mp3` dessas músicas já é a voz separada). O jogo mostra o nome "Voz" e um microfone no lugar do teclado, e a voz tem nota longa (segurar), como a guitarra e o baixo. As regras são as mesmas do teclado: pista pelo desenho da melodia, 4 pistas refeitas no Fácil e no Médio, nível pela grade e respiro no Fácil. Onde a tablatura tem a voz principal escrita e ela bate com a gravação, as notas são as sílabas escritas, levadas ao ataque no som da voz, com o nível pela posição no compasso e a cauda pela duração escrita; no resto, as notas achadas no som. A lista marca essas músicas com `"voz": true`. Música sem teclado e sem voz separada (The Ides of March, cuja faixa é "other") continua com o lugar desativado. `--so teclado` nas duas ferramentas também refaz a voz.

**Parte emprestada na guitarra (como no Guitar Hero).** Quando a guitarra da música fica parada, quem toca guitarra pega a parte de outro instrumento da banda: o riff do piano, o solo de órgão, as cordas do sintetizador. É o que o Guitar Hero fazia (acrescentar uma parte nos trechos em que o riff some) em vez de deixar vazio. Só acontece quando ninguém está no lugar do teclado. O trecho aparece com a pista roxa e o nome da parte ("Agora: Piano").

```
.venv/bin/python ferramentas/emprestar_banda.py <pasta-da-musica> --medir
.venv/bin/python ferramentas/emprestar_banda.py <pasta-da-musica>
.venv/bin/python ferramentas/emprestar_banda.py <pasta-da-musica> --outros other.wav --vozes vocals.wav
```

A fonte, da melhor para a pior: (1) outro instrumento escrito na tablatura (só onde o baixo veio da tablatura); (2) nas músicas com piano de verdade, as notas do teclado que o jogo já tem; (3) com `--outros`, as notas achadas na faixa "outros" do Demucs, que o preparo não guarda (separe de novo a música original com o Demucs, modelo `htdemucs_6s`, e passe `other.wav`; `--vozes vocals.wav` diz onde há canto). Vale para vazio de 4 s ou mais, um instrumento só por vazio, com 0,6 s de respiro antes e depois da guitarra; frase com menos de 4 notas não entra. As notas seguem as mesmas regras de pista e nível da guitarra e ficam em `emprestadas`, no `notas.json`; apagar esse campo desliga. Se a guitarra for refeita, rode de novo. No erro, a faixa `teclado.mp3` corta; em trecho com canto ela só abaixa, porque a voz está na mesma faixa. O estado anterior de cada música fica em `notas.antes-emprestar.json`.

**Bateria: bumbo e caixa antes do chimbal.** No Fácil e no Médio o jogo não mostra duas peças juntas e ficava com a batida mais forte, muitas vezes o chimbal. Agora, em todas as músicas (menos nos compassos do chart feito à mão de Promises, Promises), quando o chimbal cai junto com o bumbo ou a caixa, ele passa para o Difícil, onde as peças juntas aparecem. A quantidade de notas de cada dificuldade não muda; muda qual peça fica. `aplicar_tab_banda.py` e `pistas_som.py` já fazem isso; para músicas já preparadas: `.venv/bin/python ferramentas/pistas_tab.py --chimbal [pasta ...]` (o anterior fica em `notas.antes-chimbal.json`).

**Sem tablatura: pistas pelo som.** Nas músicas em que nenhuma tablatura bate com a gravação (Aerosmith, The Ides of March, Jorge & Mateus, Lana Del Rey) e em Promises, Promises, as mesmas regras de pista valem a partir do som: a altura de cada nota vem do Basic Pitch na faixa do instrumento e o compasso vem das batidas. As notas e os momentos não mudam; guitarra, baixo e teclado (onde há teclado de verdade) ganham as pistas novas, o desenho de 4 pistas para o Fácil e o Médio e o respiro do Fácil. Em Promises, Promises os compassos que vieram do chart feito à mão ficam como estão. A altura ouvida erra mais que a escrita, então aqui o riff repetido nem sempre sai igual.

Na bateria dessas cinco, a pista continua sendo a peça; muda o nível de cada batida, pela grade em que ela cai (tempo, colcheia, tercina, semicolcheia) e pelo andamento, a mesma conta das músicas com tablatura. Com suingue (Aerosmith), o contratempo atrasado conta como colcheia e entra no Médio. Cada batida é medida com e sem o desvio da bateria em relação à batida, e vale a grade mais larga: em The Ides of March a sextina da caixa logo antes do tempo fica no Difícil, e a caixa no tempo, no Fácil. E, como nos guias de redução de bateria, quando o chimbal cai junto com o bumbo ou a caixa, no Fácil e no Médio fica o bumbo ou a caixa (o chimbal só aparece junto a partir do Difícil). Em Promises, Promises os compassos do chart feito à mão não mudam.

```
.venv/bin/python ferramentas/pistas_som.py <pasta-da-musica> --medir
.venv/bin/python ferramentas/pistas_som.py <pasta-da-musica>
.venv/bin/python ferramentas/pistas_som.py <pasta-da-musica> --so bateria
```

**Efeitos da tablatura.** Cada nota do `notas.json` pode ter um 7º campo com os efeitos somados: 1 fantasma, 2 acento, 4 slap, 8 pop, 16 ligada (hammer-on, pull-off, slide ligado: não leva palhetada), 32 slide, 64 bend, 128 vibrato, 256 abafada, 512 harmônico. O jogo mostra os oito primeiros (abafada e harmônico ficam guardados, sem desenho). Na bateria, a nota fantasma sai do nível fácil.

**Níveis com suingue ou fora da batida.** `preparar.niveis` agora reconhece música com suingue (contratempo em 2/3 do tempo) e instrumento que soa sempre um pouco antes ou depois da batida; antes, nesses casos, quase tudo caía só no Difícil. `ferramentas/refazer_niveis.py <pasta>` reaplica só os níveis numa música já preparada (guarda o anterior em `notas.antes-niveis.json`).

**Outra tablatura da mesma música.** Quando a primeira não bate com a gravação, dá para guardar outra em `partituras/<pasta>/alt-<id>.json` e aplicar com `ferramentas/aplicar_tab.py <pasta> --tab alt-<id>.json`. O arquivo usado fica anotado em `notas.json` (`tablatura.arquivo`) e `aplicar_tab_banda.py` usa o mesmo.

**Alinhamento pelas batidas.** Se o vídeo sincronizado da tablatura é de outra gravação (outro andamento, versão estendida), a ferramenta encaixa os compassos direto nas batidas da nossa gravação. Onde a tablatura marca "triplet feel" (suingue), a colcheia do contratempo é atrasada para 2/3 do tempo.

Ficaram com o baixo automático (nenhuma tablatura bateu): Aerosmith, The Ides of March, Jorge & Mateus e Lana Del Rey. Promises, Promises usa o chart feito à mão. O estado anterior a estas mudanças está em `notas.antes-grade.json` em cada pasta.

## Conferência do notas.json

Toda ferramenta que grava o `notas.json` (as de `ferramentas/` e o `preparar.py`) confere sozinha, quando termina, o arquivo de cada música mexida contra o que ele era quando a ferramenta começou, e mostra o que mudou: os campos de cima do arquivo, quantas notas cada instrumento tem e, campo a campo, quantas notas têm cada coisa (2ª pista do acorde, cauda, efeitos, pista em 4, pista em 3, 3ª pista do acorde). Quem faz é `ferramentas/conferir_notas.py`; a ferramenta só tem a linha `import conferir_notas`. Ela não muda arquivo nenhum.

O que aparece como **ATENÇÃO**: um campo de cima que sumiu (`estilo`, `tablatura`, `emprestadas`), um instrumento que ficou sem notas ou perdeu mais de 30% delas, e um campo das notas que 10 notas ou mais tinham e menos da metade passou a ter. O resto é informação, porque toda ferramenta muda alguma coisa de propósito. Se a ATENÇÃO não era para acontecer: `git m restore musicas/<pasta>/notas.json` volta o arquivo à última gravação (veja "Histórico (git)").

À mão, contra a última gravação do git ou contra uma cópia (sai com código 1 se houver ATENÇÃO):

```
.venv/bin/python ferramentas/conferir_notas.py
.venv/bin/python ferramentas/conferir_notas.py <pasta-da-musica>
.venv/bin/python ferramentas/conferir_notas.py <pasta-da-musica> --com notas.antes-tab.json
```

Ferramenta nova que grave o `notas.json` precisa da mesma linha, `import conferir_notas`, no começo. Quando uma ferramenta chama outra, só a de fora mostra o relatório, com o total.

**O que ela já achou (20/12/2026).** No primeiro teste, o `ferramentas/sustentar.py` apagou de Slow Ride os efeitos, a pista em 4, a pista em 3 e os acordes de 3 de guitarra, baixo e teclado: ele cortava cada nota nos 6 primeiros campos (era de antes de esses campos existirem) e, sem nome de pasta, faria isso em todas as músicas. O arquivo voltou pelo git, e a ferramenta agora só troca a cauda, não mexe em teclado e bateria e pula o instrumento que veio da tablatura. Testes: `baixador/testes/test_conferir_notas.py`.

## Histórico (git)

Desde 20/12/2026 a pasta tem dois repositórios git:

- **O do jogo** (`.git`), que também está no GitHub: o jogo, as ferramentas, o DOWNloader, os testes e a documentação.
- **O das músicas** (`.git-musicas`), só neste computador: as pastas `musicas/` (notas, `lista.json`, `nomes.json`) e `partituras/` (as tablaturas). Esse material é de terceiros (as músicas e as tablaturas têm autor), por isso não vai para o GitHub. O git do jogo ignora essas duas pastas.

Nenhum dos dois guarda o som (os MP3 e as faixas separadas), nem os programas instalados (`.venv*`) e a pasta `vendor`: a lista está no `.gitignore`. Para o som e para o `.git-musicas`, mantenha uma cópia à parte.

No git das músicas, os comandos são os mesmos com `git m` no lugar de `git`. O atalho `m` está na configuração local deste repositório; noutro computador, crie com `git config alias.m '!git --git-dir="$(git rev-parse --show-toplevel)/.git-musicas" --work-tree="$(git rev-parse --show-toplevel)"'`.

- Gravar o estado de agora: `git add -A` e depois `git commit -m "o que mudou"` (músicas: `git m add -A` e `git m commit -m "…"`).
- Ver o que mudou desde a última gravação: `git status` e `git diff` (ou `git m status`).
- Ver as gravações: `git log --oneline` (ou `git m log --oneline`).
- Voltar um arquivo ao que estava na última gravação: `git restore <arquivo>` (notas: `git m restore musicas/<pasta>/notas.json`).
- Ver um arquivo como era numa gravação antiga: `git show <gravação>:<arquivo>`.
- Mandar o jogo para o GitHub: `git push`. As músicas não vão.

As cópias antigas do jogo (`index.antes-*.html`, `jogar.antes-*.command` e `preparar.antes-*.py`) saíram da pasta em 20/12/2026 e estão na primeira gravação, `239c954`. Para ver quais são: `git show --stat --oneline 239c954 -- "*antes-*"`. Para trazer uma de volta: `git restore --source=239c954 index.antes-visual.html`. Daqui para a frente, grave antes de mexer no jogo em vez de copiar o arquivo. As `notas.antes-*.json` continuam na pasta das músicas, e as ferramentas ainda criam essas.

## Pastas

- `index.html`: o jogo
- `ferramentas/servidor_jogo.py`: o servidor do jogo, que pausa o preparo durante o show e guarda os recordes
- `recordes.json`: os recordes (aparece depois do primeiro show ou da primeira vez que o jogo abre com recordes no navegador)
- `musicas/lista.antes-melhorias.json`: a lista de músicas antes das melhorias de 13/12/2026 (as cópias antigas do jogo estão no git: veja "Histórico (git)")
- `docs/`: o desenho dessas melhorias
- `preparar.py`: o preparo das músicas
- `musicas/`: músicas já preparadas (faixas e notas)
- `.venv/`: programas do preparo (Demucs, Madmom, Basic Pitch e librosa)
- `.venv-strum/` e `vendor/strum*`: o STRUM e os modelos dele
- `ferramentas/`: medição de precisão. `gerar_teste.py` cria músicas de teste com gabarito em `teste/`; `avaliar.py` dá nota a cada ferramenta. Os resultados ficam em `teste/resultados.json`.
- `.venv-mt3/`, `vendor/yourmt3`, `vendor/ADTOF-pytorch`: ferramentas instaladas só para a medição (YourMT3+ e ADTOF). O preparo não usa.
