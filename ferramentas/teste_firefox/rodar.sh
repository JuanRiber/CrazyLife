#!/bin/bash
# Teste automático do jogo no Firefox, sem janela e mudo. Não usa o Firefox do dia a dia: cada rodada abre um perfil novo.
# Um jogador automático escolhe a música, entra na guitarra, toca apertando 45 ms depois de cada nota e, no fim, a página
# manda para o registro o que mediu: pedaços de som, quadros da tela, erros, tela do fim. A memória é medida de fora, com
# o top (o mesmo número do Monitor de Atividade). O jogo de verdade não é alterado: o servidor do teste (porta 8791) põe
# os medidores só na cópia que ele serve.
#
# uso:  ferramentas/teste_firefox/rodar.sh <nome novo da rodada> <espera máxima em segundos> "<página e parâmetros>"
#   música inteira:           rodar.sh ped 460 "index.html?teste=1&musica=Not%20There"
#   só os primeiros 60 s:     acrescente &ate=60
#   jeito antigo (inteira):   acrescente &inteiro=1
#   caixa dos ajustes:        acrescente &chave=1
#   pausa, treino e volta:    acrescente &treino=1
#   trocar de música antes:   acrescente &depois=Prayer
#   outro atraso do jogador:  acrescente &dev=0.02   (em segundos; o padrão é 0.045)
#   calibração:               rodar.sh cal 200 "index.html?teste=1&calib=1"
#   vários controles ao mesmo tempo, cada um no seu lugar (simulados): rodar.sh ctl 150 "index.html?pads=4"
#       acrescente &duelo=1 para o Duelo; com os Joy-Con pela ponte (falsa, só no teste):
#       "index.html?pads=1&ponte=8792&cena=LRLR"   (cena: uma letra por controle da ponte: P par de Joy-Con,
#       L Joy-Con esquerdo sozinho, R direito sozinho, O Pro Controller)
#       resumo: .venv/bin/python ferramentas/teste_firefox/analisa_controles.py <nome>
#   emendas do som, fora do tempo real (pedaços contra o arquivo inteiro):
#                             rodar.sh emenda 300 "__emenda.html?pasta=santana-she-s-not-there"
#   no Chrome em vez do Firefox (sem janela também):  QE_TESTE_NAVEGADOR=chrome rodar.sh ...
#       (no Chrome, mais de 3 controles do navegador mostram o aviso de que 4 é o máximo, como deve ser)
# resumo de uma rodada do jogo:  .venv/bin/python ferramentas/teste_firefox/analisa.py <nome>
#
# Os resultados e o perfil do Firefox (uns 150 MB por rodada) ficam na pasta de QE_TESTE_SAIDA ou, sem ela, na pasta
# temporária do sistema (qe-teste-firefox). O roteiro não apaga nada: depois de ler o resumo, a pasta pode ser apagada.
# Para o resultado valer, não deixe a fila do baixador preparando músicas durante o teste (o resumo mostra se ela rodou).
S="$(cd "$(dirname "$0")" && pwd)" || exit 1; J="$(cd "$S/../.." && pwd)" || exit 1
PORTA="${QE_TESTE_PORTA:-8791}"      # outra porta: QE_TESTE_PORTA=8795 (para duas rodadas ao mesmo tempo não brigarem)
N="${1:?falta o nome da rodada}"; MAX="${2:?falta a espera máxima em segundos}"; URL="http://127.0.0.1:$PORTA/${3:?falta a página}"
O="${QE_TESTE_SAIDA:-${TMPDIR:-/tmp}/qe-teste-firefox}"; O="${O%/}"; mkdir -p "$O" || exit 1
PY="$J/.venv/bin/python"; [ -x "$PY" ] || PY=python3
FFX=/Applications/Firefox.app/Contents/MacOS/firefox; [ -x "$FFX" ] || { echo "não achei o Firefox em $FFX"; exit 1; }
cd "$J" || exit 1
if lsof -nP -iTCP:"$PORTA" -sTCP:LISTEN >/dev/null 2>&1; then echo "porta $PORTA ocupada (outra rodada do teste?). Espere ou use QE_TESTE_PORTA=8795"; exit 1; fi
if [ -e "$O/$N.log" ]; then echo "já existe uma rodada chamada $N em $O"; exit 1; fi
PERFIL=$(mktemp -d "$O/perfil-$N-XXXXXX") || exit 1
cp "$S/user.js" "$PERFIL/user.js"; : > "$O/$N.log"
# QE_TESTE_DPR=2: tela de alta densidade, como a do MacBook (junto com MOZ_HEADLESS_WIDTH=2880 MOZ_HEADLESS_HEIGHT=1620 dá 1440x810 @2)
[ -n "$QE_TESTE_DPR" ] && echo "user_pref(\"layout.css.devPixelsPerPx\", \"$QE_TESTE_DPR\");" >> "$PERFIL/user.js"
{ date "+%H:%M:%S"; uptime; memory_pressure 2>/dev/null | tail -1; sysctl -n vm.swapusage; ps aux | grep -i "preparar.py\|demucs\|basic_pitch\|ffmpeg" | grep -v grep | awk '{printf "ocupando: cpu %s%% mem %.0f MB %s %s\n",$3,$6/1024,$11,$12}' | cut -c1-200; } > "$O/$N.sis" 2>&1
"$PY" "$S/srv_teste.py" "$J" "$O/$N.log" "$PORTA" & SRV=$!
PF=""; if [[ "$3" =~ ponte=([0-9]+) ]]; then "$PY" "$S/ponte_falsa.py" "${BASH_REMATCH[1]}" & PF=$!; fi      # ponte falsa dos Joy-Con, para o teste dos controles
sleep 1
ps -p "$SRV" >/dev/null 2>&1 || { echo "o servidor do teste não subiu (a mensagem acima diz por quê)"; exit 1; }
if [ "$QE_TESTE_NAVEGADOR" = chrome ]; then
  CHR="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"; [ -x "$CHR" ] || { echo "não achei o Chrome em $CHR"; kill "$SRV" $PF 2>/dev/null; exit 1; }
  "$CHR" --headless=new --user-data-dir="$PERFIL" --no-first-run --no-default-browser-check --autoplay-policy=no-user-gesture-required \
    --window-size=1440,900 "$URL" > "$O/$N.ffout" 2>&1 & FF=$!
else
"$FFX" --headless --no-remote --profile "$PERFIL" "$URL" > "$O/$N.ffout" 2>&1 & FF=$!
fi
sleep 2
"$PY" "$S/mem.py" "$FF" "$O/$N.mem" & MEM=$!
T0=$(date +%s)
while [ $(( $(date +%s) - T0 )) -lt "$MAX" ]; do grep -q '"fim": *true' "$O/$N.log" 2>/dev/null && break; ps -p "$FF" >/dev/null 2>&1 || { echo "o navegador do teste fechou sozinho"; break; }; sleep 2; done
sleep 1; kill "$FF" 2>/dev/null; sleep 1; kill "$MEM" "$SRV" 2>/dev/null; [ -n "$PF" ] && kill "$PF" 2>/dev/null
{ echo "--- depois"; date "+%H:%M:%S"; uptime; memory_pressure 2>/dev/null | tail -1; } >> "$O/$N.sis" 2>&1
echo "terminou $N em $(( $(date +%s) - T0 )) s; linhas no registro: $(wc -l < "$O/$N.log" 2>/dev/null || echo 0)"
echo "resultados em $O (o perfil do Firefox desta rodada, $PERFIL, pode ser apagado)"
