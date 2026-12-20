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
  "$PONTE" >/dev/null 2>&1 &
  PID_PONTE=$!
  trap 'kill $PID_PONTE 2>/dev/null' EXIT
fi
(sleep 1; open "http://localhost:$PORTA/") &
echo "Quarteto Elétrico rodando em http://localhost:$PORTA"
echo "Feche esta janela para parar o jogo."
# O servidor do jogo entrega os arquivos e pausa o preparo de músicas enquanto há show (veja ferramentas/servidor_jogo.py).
/usr/bin/python3 ferramentas/servidor_jogo.py $PORTA 2>/dev/null
