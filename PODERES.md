# Poderes

Durante a música, cada time junta energia tocando bem e ganha poderes para **ajudar o próprio time** ou, no Duelo, **atrapalhar o outro**. O poder é sorteado entre os do instrumento de quem completou a frase de energia, então escolher o instrumento é também escolher uma estratégia.

## Energia do time

- Mais ou menos a cada 14 segundos, cada instrumento ganha uma **frase de energia**: de 4 a 8 notas **em forma de estrela**. Acertar a frase inteira enche a **barra do time**. Errar uma nota da frase perde a frase (toque fora não conta).
- Quando a barra enche, sai um **poder sorteado** entre os do instrumento de quem completou a frase: as 2 ajudas e, no Duelo, os 2 ataques. Sair o mesmo poder duas vezes seguidas é mais raro.
- O poder entra na **fila do time**, que guarda até **3 poderes**. A fila aparece no canto do time, embaixo do nome, como ícones: azul é ajuda, vermelho é ataque, e o primeiro (maior) é o que sai no próximo toque. Embaixo dos ícones fica a barra até o próximo poder. Com a fila cheia, a barra espera cheia.
- O ganho é **dividido pelo tamanho do time**: um 1x1 e um 4x4 carregam no mesmo ritmo.
- **Dificuldade:** quem toca no Fácil enche a barra 30% mais rápido, e no Médio 15% (no Difícil e no Expert, normal). É a compensação de quem escolhe mais fácil, já que no Difícil cada erro pesa menos nos pontos (veja "Duelo de times" no [LEIAME.md](LEIAME.md)). Valores em `DIFF_ENERGIA`.
- **Para virar o jogo:** o time que está perdendo por mais de 15% carrega 30% mais rápido.

## O botão de poder

| Quem usa | Botão |
|---|---|
| A S J K L | Espaço |
| Q W E R T | 1 |
| Z X C V B | Shift esquerdo |
| Y U I O P | 0 |
| Controle | o botão de cima: △ no PlayStation, Y no Xbox, X no Switch |

O cartão de cada instrumento, no camarim, mostra o botão e os poderes.

- **Toque:** solta o **primeiro poder da fila**. Uma ajuda vale para o seu time; um ataque vai para o time rival. Qualquer pessoa do time pode soltar.
- **Segurar 1 segundo:** passa o primeiro poder para o **fim da fila**, para escolher qual sai. Uma barrinha azul na pista mostra o tempo e qual vem a seguir.
- Embaixo da pista de cada pessoa aparece o primeiro poder da fila (azul se for ajuda, vermelho se for ataque).

### Ajudas (seu time)

Cada instrumento sorteia entre estas:

| Instrumento | Ajuda 1 | Ajuda 2 |
|---|---|---|
| Guitarra | **Solo de palco**: pontos x1,5 por 12 s | **Afinação perfeita**: todo acerto vale Perfeito por 12 s |
| Baixo | **Groove firme**: janela de acerto 30% maior por 15 s | **Levada**: multiplicador +1 (até x4) por 12 s |
| Teclado | **Sustain**: quem estava mudo volta ao som, e os próximos 2 erros de cada pessoa são perdoados (não quebram a sequência) | **Harmonia**: por 12 s, cada acerto do time enche um pouco da barra (até 3/4 de um poder) |
| Bateria | **Contagem**: a Sintonia do time liga na hora por 12 s | **Virada**: cada pessoa do time ganha +10 na sequência na hora (o multiplicador sobe junto) |

**Salvar o colega (só na Banda):** qualquer ajuda, ao ser solta, também socorre os colegas que estão com o medidor no vermelho: o medidor volta à metade, o som liga e os próximos 2 erros são perdoados. Detalhes em "Salvar o colega" no [LEIAME.md](LEIAME.md).

### Ataques (time rival, só no Duelo)

| Instrumento | Ataque 1 | Ataque 2 |
|---|---|---|
| Guitarra | **Microfonia**: as pistas tremem e as notas piscam por 9 s | **Fuzz**: todas as notas ficam cinza por 9 s (sem a cor da pista para ajudar) |
| Baixo | **Grave pesado**: as notas descem 40% mais rápido por 9 s | **Palco apertado**: as pistas encolhem para os lados por 9 s |
| Teclado | **Acorde trocado**: as notas aparecem espelhadas por 8 s (a da esquerda vem na direita); aperte a tecla embaixo de onde a nota aparece | **Notas fantasma**: notas falsas descem junto com as de verdade por 9 s; apertar nelas conta como toque fora |
| Bateria | **Blecaute**: a parte de cima da pista apaga por 9 s, e as notas surgem em cima da hora | **Contratempo**: a janela de acerto fica 30% menor por 9 s |

### Sons

Cada poder tem o seu som, feito na hora pelo próprio jogo (sem arquivos de áudio):

| Poder | Som |
|---|---|
| Solo de palco | acorde de guitarra subindo |
| Afinação perfeita | diapasão |
| Groove firme | baixo deslizando para cima |
| Levada | linha de baixo de quatro notas |
| Sustain | acorde longo e suave |
| Harmonia | arpejo subindo |
| Contagem | quatro batidas de baqueta e um sino |
| Virada | virada nos tons com prato |
| Microfonia | apito agudo de microfonia |
| Fuzz | zumbido grave distorcido |
| Grave pesado | grave caindo |
| Palco apertado | som de aperto, subindo |
| Acorde trocado | duas notas se cruzando |
| Notas fantasma | duas notas desafinadas, de assombração |
| Blecaute | a luz caindo e um bumbo |
| Contratempo | baquetas fora do tempo |

O som de uma ajuda toca quando ela é usada. O de um ataque toca quando ele chega no rival. Na hora em que o ataque é mandado, tocam um "vupt" e um alarme de três toques: é a deixa para o time atacado abafar.

Outros sons: um brilho curto ao completar uma frase de energia, um arpejo quando sai um poder novo, uma pancada abafada ao abafar um ataque e um "bzz" baixo quando o poder não sai (fila vazia, "Agora não" ou rival já atacado). Volume geral dos sons: `SFX_VOL` no `index.html`; cada som fica em `SFX`.

### Música durante os poderes

Enquanto um poder dura, a música do show muda. Toda a música (faixas separadas, instrumentos do jogo e "Usar minha música") passa por uma cadeia de efeitos, e cada poder ativo mexe nela. As ajudas também ligam uma **camada de percussão no tempo da música**. Ela é só de percussão, sem notas, para não desafinar com nenhuma música.

| Poder | A música fica | Camada por cima |
|---|---|---|
| Solo de palco | mais brilhante (agudos +6 dB) | chocalho em semicolcheias e condução no tempo |
| Afinação perfeita | brilhante e com mais eco de sala | chocalho e condução |
| Groove firme | mais grave (+4 dB) | pulso grave no tempo |
| Levada | mais grave e um pouco mais brilhante | pulso grave no tempo |
| Harmonia | com bastante eco de sala | vassourinha em colcheias |
| Contagem | um pouco mais cheia | palmas no 2 e no 4 e pandeirola |
| Microfonia | fina, como num rádio (sem graves nem agudos, com um pico nos médios) | — |
| Fuzz | distorcida | — |
| Grave pesado | abafada e embolada nos graves | — |
| Palco apertado | fina, sem graves | — |
| Acorde trocado | ondulando, levemente desafinada (vibrato) | — |
| Notas fantasma | com eco repetindo no tempo | — |
| Blecaute | muito abafada, como atrás de uma porta | — |
| Contratempo | picotada em colcheias (tremolo) | — |

- A música é uma só para os dois times: no Duelo, o que estiver ativo em qualquer time muda o som do palco todo. Vários poderes ao mesmo tempo somam os efeitos.
- Os efeitos entram e saem aos poucos (cerca de 0,1 s) e o volume geral fica perto do normal. Os ataques deixam a música no máximo 30% mais baixa e as ajudas no máximo uns 40% mais alta.
- Sustain e Virada não mudam a música: o Sustain não tem tempo de duração e a Virada é instantânea.
- No código: `MUSFX` (o que cada poder faz na música), `LAYER` (qual camada cada ajuda liga), `musIn`, `updateMusicFx` e `scheduleLayers`.

### Efeitos na tela

Cada poder também tem um efeito visual nas pistas do time que ele atinge. As ajudas aparecem nas pistas do próprio time e os ataques nas do time atacado.

**Pista elétrica:** enquanto o time tem qualquer ajuda com duração ativa, as pistas dele ficam elétricas: tinta azul, raios correndo pelos trilhos (e às vezes um raio atravessando a pista), notas azuis e chamas azuis nos acertos. As notas cinza do Fuzz continuam cinza.

Cada ataque tinge a pista do time atacado com a sua cor e acende os trilhos. Por cima vem o desenho próprio de cada poder:

| Poder | Na pista |
|---|---|
| Solo de palco | trilhos dourados pulsando na batida e faíscas douradas subindo da linha de acerto |
| Afinação perfeita | anéis brancos saindo de cada alvo, como a vibração de um diapasão, e a linha de acerto mais clara |
| Groove firme | ondas azuis descendo pelo chão da pista |
| Levada | o chão perto dos alvos acende em verde-água a cada batida |
| Sustain | uma cúpula azul sobre os alvos de cada pessoa, com uma bolinha por erro que ainda será perdoado |
| Harmonia | notinhas violeta (♪ ♫) subindo dos alvos |
| Contagem | os trilhos acendem na cor do time a cada batida |
| Virada | um clarão laranja com três ondas saindo da linha de acerto |
| Microfonia | além do tremor e das notas piscando: linhas vermelhas tremidas no alto e bordas vermelhas |
| Fuzz | além das notas cinza: chiado de estática (grãos e faixas) sobre a pista |
| Grave pesado | riscos azuis de velocidade descendo rápido e a linha de acerto azulada |
| Palco apertado | além da pista encolhida: grampos escuros dos lados e setas apertando para dentro |
| Acorde trocado | uma linha de espelho brilhando no meio da pista e o símbolo ⇄ no alto |
| Notas fantasma | névoa clara passando devagar pela pista |
| Blecaute | uma lâmpada falhando, pendurada no escuro |
| Contratempo | um metrônomo balançando fora do tempo e a linha de acerto avermelhada e tremida |

- **Clarão:** ao usar uma ajuda, ao chegar um ataque e ao abafar, as pistas do time dão um clarão rápido com a cor do poder e uma onda sai da linha de acerto. Ao abafar, o clarão é claro.
- **Aviso:** durante o 1,5 s de aviso de um ataque, a pista e os trilhos do time atacado piscam em vermelho.
- Com "reduzir movimento" ligado no sistema, os efeitos ficam parados e nada pisca. Só os clarões aparecem, sem as ondas.
- No código: `drawPowerFx` (todos os efeitos, chamado dentro de `drawHwy`), `FXC` (a cor de cada poder), `ELC` e `elOn` (a pista elétrica), `flames` (as chamas) e `TF[t].burst` (o clarão).
- Para deixar todos os efeitos mais fracos ou mais fortes, mude `FX_FORCA` (1 = como está; 0,6 deixa mais discreto). Para o tamanho dos desenhos, mude `FX_TAM`.

### A pista e as notas

O visual do jogo todo, mesmo sem poder ativo, segue os jogos de guitarra de rock (com desenho próprio):

- **Pista** escura, como um braço de instrumento, com veios finos, faixas alternadas e divisórias prateadas. Os trastes são barras prateadas, mais grossas no começo de cada compasso.
- **Trilhos** cromados nas laterais, com um fio da cor do instrumento.
- **Notas** em forma de botão: aro cromado, miolo colorido e um pino branco no centro.
- **Notas de energia** em forma de estrela, na cor da pista, com contorno branco, pulsando de leve.
- **Linha de acerto** cromada e **alvos** maiores, com aro cromado e um anel da cor da pista.
- **Chamas** sobem do alvo a cada acerto (azuis com a pista elétrica). Com "reduzir movimento" ligado, não há chamas.
- No código: `gemSprite` (notas), `starSprite` (estrelas), `hwyBase` (fundo da pista) e `drawHwy0` (trilhos, trastes, alvos e chamas).

## Defesa: abafar

- Todo ataque chega com **aviso de 1,5 s** ("Microfonia chegando!").
- Nesse tempo, **um toque** no poder de qualquer pessoa do time atacado gasta o **primeiro poder da fila** e **abafa** o ataque.
- Por isso vale pensar: guardar poderes para se defender, ou gastar para ajudar e atacar. Segurar o botão antes deixa na frente da fila o poder que dá menos pena de gastar.

## Regras de equilíbrio

- **Ataque nunca tira pontos.** Ele só deixa mais difícil acertar.
- **Um ataque por vez** em cada time. Mandar o mesmo ataque de novo só renova o tempo; outro ataque espera o atual acabar.
- **Nada de poderes** nos 10 primeiros nem nos 10 últimos segundos da música (o botão mostra "Agora não").
- No **modo Banda** só existem as ajudas.
- No fim do show, cada cartão mostra quantos poderes a pessoa usou.

## Onde está no código (`index.html`)

- Catálogo: `HELPS` e `ATKS` (nome, descrição e duração de cada poder) e `P_HELP`/`P_ATK` (quais são de cada instrumento). Regras: `markPhrases`, `gainEnergy`, `addEnergy` (sorteio e fila, até `QMAX`), `usePower` e `rotateQ` (segurar para trocar).
- Ajudas: `boost` (Solo de palco e Sintonia), `multOf` (Levada), `winK` (Groove firme), `fxOn(t,'afina')` e a Harmonia em `press`, `shield` em `miss`/`press` (Sustain), `fxOn(t,'sync')` em `update` (Contagem); a Virada é aplicada na hora em `usePower`.
- Ataques: `drawHwy` (Microfonia, Palco apertado e Blecaute), `speedK` (Grave pesado), `mirrored` (Acorde trocado), `fz` e `makeGhosts` em `drawHwy0` (Fuzz e Notas fantasma), `winK` (Contratempo).
- Tela: `enBar` (fila de poderes com ícones `PWI` e a barra), `drawPowers` (efeitos ativos e mensagens) e `drawPowerFx` (efeitos visuais nas pistas).

## Para ajustar depois

- O botão de cima do 8BitDo no Firefox (controle sem mapa padrão) foi colocado pela ordem comum dos botões, sem medir. Se ele não disparar o poder, é preciso medir e corrigir `RAW_MAPS`.
- As frases de energia são escolhidas pelo jogo, por tempo. Dá para trocar por trechos marcados no `preparar.py` (por exemplo, nos refrões).
