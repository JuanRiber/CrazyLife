#!/bin/bash
# Abre o Quarteto Elétrico no navegador. Feche esta janela para parar.
cd "$(dirname "$0")"
PORTA=8765
# Ponte dos controles do Mac: no Mac o Firefox não recebe Joy-Con nem Pro Controller por Bluetooth, e o Chrome não recebeu um
# 8BitDo Ultimate 2 por Bluetooth; a ponte lê todo controle que o macOS recebe (o jogo usa só os que o navegador não recebe). Lê esses
# controles pelo macOS e passa para o jogo (veja ferramentas/ponte_controles.swift). Compila na primeira vez.
PONTE=ferramentas/ponte_controles
if [ ! -x "$PONTE" ] || [ "$PONTE.swift" -nt "$PONTE" ]; then
  echo "Preparando a ponte dos controles do Mac (só na primeira vez)..."
  swiftc -O "$PONTE.swift" -o "$PONTE" 2>/dev/null || echo "Não deu para preparar a ponte (falta o Swift). Joy-Con e Pro Controller não vão funcionar no Firefox."
fi
if [ -x "$PONTE" ]; then
  pkill -f "$PONTE" 2>/dev/null
  # Uma ponte antiga que tenha ficado aberta com outro nome (de um teste, por exemplo) segura a porta 8770, e o jogo continuaria
  # falando com ela em vez da nova: fecha qualquer ponte que esteja nessa porta e espera a porta ficar livre.
  for p in $(lsof -nP -t -iTCP:8770 -sTCP:LISTEN 2>/dev/null); do
    case "$(ps -o comm= -p "$p" 2>/dev/null)" in *ponte*) kill "$p" 2>/dev/null;; esac
  done
  for i in 1 2 3 4 5 6 7 8 9 10; do lsof -nP -iTCP:8770 -sTCP:LISTEN >/dev/null 2>&1 || break; sleep 0.2; done
  lsof -nP -iTCP:8770 -sTCP:LISTEN >/dev/null 2>&1 && echo "A porta 8770 está ocupada por outro programa: Joy-Con e Pro Controller não vão funcionar no Firefox até ela ficar livre."
  # Se a ponte cair, ela é ligada de novo em 1 s. Em 20/12/2026 ela sumiu logo depois de aberta, uma vez, sem deixar rastro
  # (a saída ia para o lixo); agora o que ela diz fica em qe-ponte.log, na pasta temporária, para saber por quê.
  LOG_PONTE="${TMPDIR:-/tmp}/qe-ponte.log"
  echo "--- jogar.command em $(date '+%d/%m %H:%M:%S')" >> "$LOG_PONTE"
  # kill -0 $$: o laço acaba junto com esta janela, mesmo que ela seja fechada à força (senão ficaria religando uma ponte velha).
  ( while kill -0 $$ 2>/dev/null; do "$PONTE" >> "$LOG_PONTE" 2>&1; echo "ponte saiu (código $?) em $(date '+%H:%M:%S'); ligando de novo" >> "$LOG_PONTE"; sleep 1; done ) &
  PID_PONTE=$!
fi
# Ao fechar (a janela, Ctrl+C ou um kill neste script): primeiro o laço da ponte (para não religar), depois a ponte e o servidor.
# O servidor roda em segundo plano com "wait": em primeiro plano, um sinal só para este script deixava o servidor aberto sozinho,
# segurando a porta do jogo (visto em 20/12/2026).
fecha(){ [ -n "$PID_PONTE" ] && { kill "$PID_PONTE" 2>/dev/null; pkill -f "$PONTE" 2>/dev/null; }; [ -n "$PID_SRV" ] && kill "$PID_SRV" 2>/dev/null; }
trap fecha EXIT
trap 'exit 0' HUP INT TERM
(sleep 1; open "http://localhost:$PORTA/") &
echo "Quarteto Elétrico rodando em http://localhost:$PORTA"
echo "Feche esta janela para parar o jogo."
# O servidor do jogo entrega os arquivos e pausa o preparo de músicas enquanto há show (veja ferramentas/servidor_jogo.py).
/usr/bin/python3 ferramentas/servidor_jogo.py $PORTA 2>/dev/null &
PID_SRV=$!
wait "$PID_SRV"
