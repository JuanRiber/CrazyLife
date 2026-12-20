# Solo em destaque (20/12/2026)

## Para quê
Dar um momento de holofote a quem toca o solo, como no Guitar Hero, sem mexer na pontuação.

## Caminhos pensados
- **Marcas da tablatura (escolhido):** a tablatura diz o compasso em que o solo começa. É certo onde existe, mas só cobre 12 das 53 músicas.
- **Adivinhar pelo som** (guitarra rápida, sem canto): cobriria todas, mas erraria bastante. Ficou de fora.
- **Bônus de pontos no solo:** descartado por decisão de 20/12 ("Sem bônus"), para os recordes continuarem comparáveis.

## Como funciona
- `ferramentas/solos.py` lê as marcas, usa o mesmo encaixe do baixo de `aplicar_tab.py` para achar o tempo de cada compasso e grava `"solos": [[começo, fim, lugar, nome], ...]` no `notas.json`. O solo vai da marca até a marca seguinte; começa na primeira nota e acaba na última. `nomes.py` põe a contagem em `lista.json` (selo "Solo").
- Ficam de fora: marca "Pre-Solo", solo de instrumento que o jogo não toca (sax, voz), trecho em que a tablatura bate em menos de metade dos compassos, solo com menos de 8 notas, solo com mais de 120 s (é cortado).
- No jogo (`index.html`): `soloSetup(p)` separa as notas de cada solo para a pessoa do instrumento (mínimo de 8 na dificuldade dela); a pista mostra a contagem, a faixa dourada, o acerto e o carimbo; `soloDe(p)` dá o acerto para a tela final e para a faixa "Rei do solo" (80% ou mais, sozinho na frente).
- Não há solo no treino, no tutorial nem para lugar no automático.

## O que não foi feito
- Solos nas 41 músicas sem marca.
- Phantom of the Opera: o segundo e o terceiro solo vêm colados na tablatura e aparecem no jogo como um solo só.
- Cortar os solos muito longos (Slow Ride, Fairies Wear Boots, How Many More Times).
