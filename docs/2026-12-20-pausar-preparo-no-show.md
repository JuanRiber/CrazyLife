# Pausar o preparo durante o show (desenho curto)

20/12/2026

## Para quê

O preparo de músicas (a fila do DOWNloader ou o `preparar.command`) usa até 4 ou 5 núcleos e foi a causa mais forte de engasgo medida no jogo. Hoje depende de a pessoa lembrar de não preparar enquanto joga. A meta é o jogo cuidar disso sozinho.

## O que não pode acontecer

- Perder trabalho do preparo: ele tem de continuar do ponto em que parou.
- Um preparo ficar congelado para sempre porque o navegador ou o jogo fechou.
- Mexer em processo que não seja o `preparar.py` deste jogo (e os filhos dele).
- Mudar som, pontuação ou o desenho do quadro.

## Caminhos pensados

1. **O servidor do jogo congela o preparo (escolhido).** A página avisa o servidor, e ele manda o preparo parar (SIGSTOP) e continuar (SIGCONT). Vale para a fila e para o preparo aberto à mão, e a fila não precisa mudar de comportamento.
2. **A fila só não começa a próxima música.** A música em preparo ainda pesaria por até 6 minutos de show.
3. **Preparo sempre em prioridade baixa.** Sem aviso nenhum, mas todo preparo fica mais lento e ninguém mediu se resolve.

## Como fica

- `jogar.command` abre `ferramentas/servidor_jogo.py` no lugar do `python3 -m http.server`: entrega os mesmos arquivos em `127.0.0.1:8765` e aceita `POST /show` (corpo `1` ou `0`).
- O jogo manda `1` quando o show começa e a cada 5 s enquanto ele dura (tocando, em pausa, no treino, no tutorial e nos intervalos do Modo Festa), e `0` quando acaba.
- Enquanto o último `1` tiver menos de 15 s, o servidor congela todo `preparar.py` deste jogo e os filhos dele, conferindo a cada 2 s para pegar um preparo que comece no meio.
- Com `0`, ou 15 s sem aviso (navegador fechado ou travado), o servidor solta tudo. Também solta ao fechar e ao abrir (para um preparo que tenha ficado congelado numa queda).
- Enquanto há show, existe o arquivo `.preparo-em-pausa` na pasta do jogo, renovado a cada volta. O `fila.py` e o DOWNloader leem esse arquivo para mostrar "Em pausa: tem show rodando".
- O preparo congelado continua na memória (1,6 a 2,5 GB). O que engasgava era o processador, então isso foi aceito.

## Cópias de antes

`index.antes-pausa-preparo.html` e `jogar.antes-pausa-preparo.command`. Saíram da pasta em 20/12/2026; estão no git, na gravação `8238b4c`.
