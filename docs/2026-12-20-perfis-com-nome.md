# Perfis com nome (desenho curto)

20/12/2026

## Para quê

O recorde era "da casa", sem dono, e a tela final chamava cada pessoa pelo instrumento. A meta é cada pessoa ter o próprio histórico e a casa saber de quem é cada recorde ("Você passou o Juan!").

## O que não pode acontecer

- Perder ou mudar os recordes da casa que já existem.
- Obrigar alguém a ter nome para jogar: sem nome, a pessoa é Convidado.
- Duas pessoas com o mesmo nome no mesmo show.
- Mudar pontuação, janelas de acerto ou o desenho do quadro.

## Caminhos pensados

1. **Lista de nomes e troca no cartão do lugar (escolhido).** Os nomes são cadastrados uma vez em "Controles e ajustes"; no camarim, um clique (ou o clique do analógico) troca o nome do lugar, e o jogo lembra o último nome de cada controle e conjunto de teclas. Não exige digitar com o teclado dividido entre os jogadores.
2. **Perguntar o nome sempre que alguém entra num lugar.** Atrasa o começo e exige o teclado, que é também o instrumento.
3. **Só pôr nome no recorde da casa, sem recorde por pessoa.** Mais simples, mas ninguém teria o próprio histórico.

## Como ficou

- `PES` (nomes, até 12, 16 letras) e `RECP` (recordes de cada pessoa, mesmo formato do recorde da casa) no `index.html`; `p.quem` é o nome de cada lugar ocupado.
- O recorde da casa (`REC`) ganha `por`: o nome de quem fez o maior acerto. Convidado que passa o recorde tira o nome.
- O camarim guarda o último nome por controle e por conjunto de teclas em `qe-camarim` (`quem`).
- `recordes.json` passa à versão 2: `recordes` (casa) e `pessoas` (`nomes` e `recordes`). O jogo manda um envelope; renomear e tirar vão como pedidos (`renomear`, `tirar`). A lista de nomes que chega troca a do arquivo; os recordes sempre se juntam com o melhor de cada número.
- Turnê, foto, cor e senha ficaram de fora. Recordes antigos ficam sem nome.

## Deixado para quem mexer depois

- Com dois navegadores, um nome tirado num deles pode voltar se o outro ainda tiver recordes dele guardados (ficam no arquivo, sem aparecer na lista).
- A troca pelo analógico usa os botões 10 e 11 do mapa padrão; controle sem mapa padrão pode não ter esse botão.
