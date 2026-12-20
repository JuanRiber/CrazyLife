# Cantar no microfone (21/12/2026)

## Para quê
A voz era tocada com botões. Cantar de verdade é a maior novidade que o jogo podia ganhar para festa.

## Caminhos pensados
- **Altura da nota, com o Fácil só pelo ritmo (escolhido):** tem a graça de acertar a nota e deixa uma porta para quem não canta afinado.
- **Só pelo ritmo em tudo:** mais simples e erra menos com a caixa de som perto, mas perde a graça. Ficou como o Fácil.
- **Letra na tela:** descartado; letra é de terceiros e o jogo não tem de onde tirar.

## Como funciona
- `ferramentas/altura_voz.py` lê `voz.mp3` com `librosa.pyin` e grava `canto.json`: barras `[começo, fim, nota MIDI]`, mais `min` e `max` para a pista. `nomes.py` marca `canto` no `lista.json`.
- No jogo (`index.html`, bloco "cantar no microfone"): `micLiga` pede o microfone (com cancelamento de eco) e liga um `AnalyserNode`; `tomDe` acha a nota pelo método YIN em metade da taxa (0,2 ms por leitura, medido); `micLe` guarda 2 s de leituras já com a hora da música descontado `MIC.lat`.
- Pontuação: as notas são as mesmas da pista da voz. `micPlay` olha cada nota 0,2 s depois da hora dela e chama o mesmo `acerto` de uma tecla se houve voz na janela de -0,12 a +0,2 s (Fácil) ou voz na nota certa, em qualquer oitava (`MIC_TOL` = 2,5 / 1,8 / 1,2 semitons). Dentro de 55% da folga é Perfeito; fora disso, Boa. Nota longa vale enquanto a voz continua (meio segundo calado solta).
- Desenho: `drawCanto` troca as notas por barras que descem na mesma pista, com a posição de lado dando a altura, e uma bolinha para a voz.
- `MIC.fake` (em `QETEST.mic`) troca o microfone por uma função, para teste.

## Conferido com voz artificial
Tom certo e uma oitava abaixo contam; 6 semitons fora e silêncio não contam no Médio; o Fácil aceita qualquer nota; `tomDe` acerta ondas de 82 a 880 Hz com erro de 0,02 semitom e devolve 0 para silêncio e ruído.

## O que não foi feito ou conferido
- Nenhum teste com microfone e voz de verdade: o atraso padrão (120 ms) e o efeito da caixa de som são palpites.
- Duas pessoas cantando; calibração automática do atraso; mostrar as frases de energia (estrelas) na pista de quem canta.
- Músicas em que a voz fica no lugar do teclado (as 22 preparadas antes da voz ter faixa própria).
