# DOWNloader

Cole o link de uma música e ela vira MP3 de alta qualidade e vai sozinha para o Quarteto Elétrico (CrazyLife): nome limpo, artista certo e preparo para o jogo, uma música depois da outra.

Funciona com YouTube, YouTube Music, SoundCloud, Bandcamp e [centenas de outros sites](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md). Baixe apenas músicas que você tem direito de baixar.

## Abrir

Dê dois cliques em **baixar.command**. Na primeira vez ele prepara o que precisa; depois abre a tela em `http://127.0.0.1:8790` no navegador. Para fechar, feche a janela do Terminal que abriu junto (a fila do preparo continua rodando).

Precisa do Python 3.10 ou mais novo e do ffmpeg:

```
brew install python@3.12 ffmpeg
```

A porta 8765 é do jogo; o DOWNloader usa a 8790, então os dois ficam abertos ao mesmo tempo.

## Usar

1. Cole um ou mais links na caixa (um por linha, ou um texto com vários links no meio). **Cmd + Enter** também baixa.
2. Cada link vira um cartão: buscando o vídeo, baixando, convertendo para MP3.
3. Com **Preparar para o jogo** marcado, a música entra na fila do preparo e o cartão mostra o caminho até o fim: *Na fila do preparo*, *Preparando…*, **No jogo**.

Baixa dois links de cada vez; os outros esperam a vez. **Playlist inteira** baixa todas as faixas quando o link é de uma playlist (sem marcar, baixa só o vídeo do link).

### Montar lista

Para ir juntando músicas antes de baixar, marque **Montar lista** (fica marcado para a próxima vez). Aí cada link colado na caixa entra numa lista logo abaixo, e a caixa fica livre para o próximo; nada baixa ainda. Em poucos segundos cada link mostra o nome que a música vai ter no jogo, e a que já está no jogo (ou esperando o preparo) ganha a marca "Já está no jogo" e fica de fora. O mesmo link colado duas vezes entra uma vez só, e o × tira um link da lista. **Baixar a lista** manda todas de uma vez, na ordem da lista, com a qualidade e as opções marcadas. A lista fica guardada no navegador: fechar a tela não perde nada. Desmarcando, volta o jeito de antes (colou, baixou).

### Nome da música

O arquivo fica como `Artista - Nome.mp3`, e o artista e o nome entram no `musicas/nomes.json` do jogo, que é o que aparece no cartão da música.

- Vídeos de YouTube Music e de canais "Topic" já trazem artista e faixa separados.
- Nos outros, o título "Artista - Nome" é dividido no traço.
- Sai o que é só embalagem do vídeo: "(Official Audio)", "[HD UPGRADE]", "(2012 Remaster)", "[Áudio Oficial]". Fica o que muda a música: "(Live)", "(Ao Vivo)", "(Extended Version)", "(12\" Mix)".
- Nome que alguém já escreveu à mão no `nomes.json` nunca é trocado sozinho.

Título sem letras latinas (russo, coreano…) ganha o código do vídeo no nome do arquivo, porque o preparo daria a mesma pasta a todos eles.

Se o `nomes.json` estiver com erro de formato (uma vírgula sobrando depois de editar à mão), o DOWNloader não mexe nele: a música é baixada, e o cartão avisa que o nome não foi guardado.

Se o nome sair errado, clique em **Corrigir nome** no cartão. A correção vai para o `nomes.json` e para a lista do jogo (se o preparo estiver rodando, entra assim que ele terminar).

### Música repetida

Antes de baixar, o DOWNloader confere se a música já está no jogo, pelo link do vídeo (guardado na tag de cada MP3 e no `baixados.json`) e pelo nome. Se estiver, o cartão avisa "Já está no jogo" e nada é baixado. Para baixar de novo, apague a música do jogo primeiro. O mesmo link colado duas vezes ao mesmo tempo também é baixado uma vez só.

### Qualidade

Ele pega a melhor faixa de áudio que o site oferece e converte para MP3 a 320 kbps (o máximo do formato), com a capa do vídeo embutida. A qualidade final não passa da qualidade da fonte.

## Fila do preparo

A fila roda o `preparar.py` do jogo, uma música por vez, até não sobrar música nova nas pastas `entrada` e `MP3`.

- Roda à parte: fechar a tela ou o Terminal não interrompe.
- Só existe uma fila por vez. Se o `preparar.command` estiver aberto, a fila espera ele terminar.
- Música que chega no meio do preparo, ou bem quando a fila está terminando, entra na mesma fila.
- Se uma música der problema, ela fica de lado e a fila segue com as outras. O cartão mostra "Preparo falhou" e o motivo fica no fim do **preparo.log** (nesta pasta). Na próxima vez que a fila rodar, ela tenta de novo.
- No fim, leva os nomes do `nomes.json` para a lista do jogo.
- Enquanto há um show rodando no jogo, o preparo fica em pausa (quem pausa é o servidor do jogo, para o jogo não engasgar) e continua sozinho quando o show acaba. A faixa da fila mostra "Em pausa: tem show rodando no jogo".

Uma por vez porque o `preparar.py` para tudo na primeira música que falha: rodando uma de cada vez, uma música com problema não segura as outras.

Com **Preparar para o jogo** desmarcado, a música fica esperando; o botão **Preparar agora**, na faixa da fila, começa o preparo quando quiser.

## Pela linha de comando

```
.venv/bin/python baixar_mp3.py "https://youtu.be/..." "https://youtu.be/..."
```

| Opção | O que faz |
|---|---|
| `-q 320` | bitrate: 320 (padrão), 256, 192 ou 128 kbps |
| `-o PASTA` | salva em outra pasta: não vai para o jogo, não confere o jogo e não mexe no `nomes.json` |
| `-p` | baixa a playlist inteira |
| `--sem-preparar` | não começa o preparo |

Para ver a fila: `.venv/bin/python fila.py`.

## Juntar no CrazyLife

O DOWNloader já está pronto para morar dentro do jogo, numa pasta `baixador`:

```
mv ~/Documents/DOWNloader ~/Documents/CrazyLife/baixador
```

Depois disso ele encontra o jogo sozinho (a pasta de cima) e continua igual: mesmo `baixar.command`, mesma porta, o histórico (`baixados.json`) e o log vão junto. Nada no jogo precisa mudar. O jogo é encontrado nesta ordem: a variável `CRAZYLIFE_DIR`, a pasta acima do DOWNloader, `~/Documents/CrazyLife`. Sem jogo, salva em `~/Downloads/MP3` e não prepara nada.

O que o DOWNloader escreve no jogo: os MP3 em `MP3/` (só prontos; os arquivos pela metade ficam em `temporarios/`, na pasta do DOWNloader) e as linhas novas do `musicas/nomes.json` (e, pelo `ferramentas/nomes.py` do próprio jogo, a lista `musicas/lista.json`). As travas, o log e o histórico ficam na pasta do DOWNloader.

Sugestão de texto para "Colocar suas músicas", no LEIAME do jogo:

> **Pelo link:** dê dois cliques em `baixador/baixar.command`, cole o link (YouTube e outros) e espere o cartão dizer "No jogo". O DOWNloader baixa, dá o nome certo e prepara sozinho.

## Testes

```
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest
```

Os testes não precisam de internet: usam um CrazyLife de mentira, com um preparo rápido, e um arquivo de áudio gerado pelo ffmpeg. Também conferem que o `slug` e as extensões continuam iguais aos do `preparar.py` de verdade. O teste que baixa do YouTube roda só com `TESTE_REDE=1`. Nenhum teste toca no jogo nem no histórico de verdade.

## Arquivos

- `baixar.command`: abre a tela (e mantém o yt-dlp atualizado)
- `app.py` e `static/index.html`: a tela
- `baixar_mp3.py`: o download, o nome e a checagem de repetidas; também a linha de comando
- `nomes_musica.py`: artista e nome limpos
- `fila.py`: a fila do preparo
- `jogo.py`: onde o jogo está, as músicas pendentes, o `nomes.json`
- `baixados.json`: link de cada vídeo baixado e a música que ele virou
- `preparo.log`: o que o preparo escreveu
- `falhas.json`: músicas que o preparo não conseguiu fazer, e por quê
- `temporarios/`: onde o download é montado antes de ir para o jogo
- `testes/`: os testes

## Se parar de funcionar

Os sites mudam com frequência. O `baixar.command` atualiza o yt-dlp a cada abertura; pela linha de comando:

```
.venv/bin/python -m pip install -U yt-dlp
```
