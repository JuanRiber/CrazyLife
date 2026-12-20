# Lê o registro de uma rodada do teste (o que a página mandou e as amostras de memória) e resume.
# uso: .venv/bin/python ferramentas/teste_firefox/analisa.py <nome da rodada>   (a mesma pasta de resultados do rodar.sh)
import json, os, statistics as st, sys, tempfile
S = (os.environ.get('QE_TESTE_SAIDA') or os.path.join(os.environ.get('TMPDIR') or tempfile.gettempdir(), 'qe-teste-firefox')).rstrip('/') + '/'
nome = sys.argv[1]
T = None
for ln in open(S + nome + '.log'):
    ln = ln.strip()
    if ln:
        o = json.loads(ln)
        if o.get('fim'):
            T = o
if not T:
    print('a rodada', nome, 'não chegou ao fim; últimas linhas:')
    for ln in open(S + nome + '.log').read().strip().splitlines()[-3:]:
        print(ln[:600])
    sys.exit(1)
mem = [json.loads(l) for l in open(S + nome + '.mem') if l.strip()]
print(f"== {nome}: {T['musica']} | som: {T['modo']} | {T['ua'].split(') ')[-1]}")
if T.get('falha'):
    print('FALHA DO ROTEIRO:', T['falha'][:600])
print(f"carregar: {T.get('carga')} ms | faixas abertas inteiras: {T['abertas']['inteiras']}, em pedaços: {T['abertas']['pedacos']} | ajuste medido: {T.get('lag')} | taxa {T.get('taxa')} Hz | tela {T.get('tela')}")
print(f"show: {T.get('inst')} no nível {T.get('dif')} com {T.get('notas')} notas | chegou a {T.get('tempoFinal')} s de {T.get('dur')} s | estado final: {T.get('estadoFinal')} | terminou sozinho: {T.get('terminou')} | pausas que o teste precisou desfazer: {T.get('cont')}")
j = T.get('jog') or {}
print(f"jogador automático (aperta {round(T['dev']*1000)} ms depois de cada nota): {T.get('apert')} toques, {j.get('hits')} acertos, {j.get('miss')} perdidas, {j.get('over')} fora, {j.get('perf')} perfeitos, maior sequência {j.get('max')}, tempo médio medido pelo jogo {j.get('media')} ms")
for c in T.get('cartoes') or []:
    print('  cartão do fim:', c[:330])
print('  botões do fim:', [b for b in (T.get('botoes') or []) if b != 'Cancelar'])
print(f"  Corrigir o atraso: {T.get('fixoff')!r} -> depois do clique {T.get('fixoffDepois')!r}; atraso do som {T.get('offAntes')} -> {T.get('offDepois')} ms; guardado no navegador: {T.get('offGuardado')!r}")
print('erros e avisos da página:', T['err'] if T['err'] else 'nenhum')

# pedaços postos para tocar
stt = T['starts']
t0 = T.get('t0')
if T['abertas']['pedacos']:
    L = next(p['L'] for p in T['ped'] if p)
    nc = next(p['nc'] for p in T['ped'] if p)
    grupos = {}
    for s in stt:
        grupos.setdefault(round((s[0] - t0) / L), []).append(s)
    falt = [c for c in range(nc) if len(grupos.get(c, [])) != T['abertas']['pedacos']]
    desvio = max(abs(s[0] - (t0 + c * L)) for c, g in grupos.items() for s in g)
    folga = [s[0] - s[3] for c, g in grupos.items() if c > 0 for s in g]
    atras = [s[1] - 10 * 1152 / 44100 for c, g in grupos.items() if c > 0 for s in g]
    print(f"pedaços: {len(stt)} postos para tocar = {len(grupos)} de {nc} momentos x {T['abertas']['pedacos']} faixas; momentos incompletos: {falt if falt else 'nenhum'}")
    print(f"  cada pedaço começa onde o anterior acaba: maior desvio {desvio*1000:.3f} ms | ficou pronto com folga de {min(folga):.1f} a {max(folga):.1f} s antes de tocar (mediana {st.median(folga):.1f} s) | pedaços que chegaram atrasados: {sum(1 for a in atras if a > 1e-4)} (maior atraso {max(atras)*1000:.2f} ms)")
else:
    print(f"faixas inteiras postas para tocar: {len(stt)}; todas no começo da música: {all(abs(s[0]-t0) < 1e-4 and s[1] == 0 for s in stt)}")
dec = T['dec']
ini_show = min(s[5] for s in stt) if stt else 0
antes = [d for d in dec if d[0] < ini_show - 50]
dur = [d for d in dec if d[0] >= ini_show - 50]
def resumo(ds):
    return f"{len(ds)} aberturas, {sum(1 for d in ds if not d[3])} falhas, mediana {st.median([d[1] for d in ds]):.0f} ms, maior {max(d[1] for d in ds)} ms" if ds else 'nenhuma'
print(f"abrir MP3 antes do show: {resumo(antes)} | durante o show: {resumo(dur)}")

# quadros
h = T['hist']
tot = sum(h)
seg = [s for s in T['seg'] if s[0] >= 0]
print(f"quadros durante o show: {tot} (média {tot/max(1,len(T['seg'])):.1f} por segundo) | até 20 ms: {h[0]+h[1]} ({100*(h[0]+h[1])/tot:.1f}%) | 20-34: {h[2]} | 34-50: {h[3]} | 50-100: {h[4]} | 100 ms ou mais: {h[5]}")
lentos = T['lentos']
g50 = [l for l in lentos if l[1] >= 50]
def em_abertura(l):
    return any(d[0] <= l[2] and d[0] + d[1] >= l[2] - l[1] for d in dec)
if g50:
    print(f"  quadros de 50 ms ou mais: {len(g50)}; maior {max(l[1] for l in g50)} ms aos {max(g50, key=lambda l: l[1])[0]} s; durante a abertura de um pedaço: {sum(1 for l in g50 if em_abertura(l))}")
    print('  os 12 maiores (segundo da música, ms):', sorted(([l[0], l[1]] for l in g50), key=lambda x: -x[1])[:12])
tempo_dec = sum(d[1] for d in dur) / 1000
print(f"  tempo com algum pedaço sendo aberto: {tempo_dec:.1f} s de {T.get('tempoFinal')} s ({100*tempo_dec/max(1,T.get('tempoFinal') or 1):.1f}%)")

# relógio do som contra o relógio do computador
if seg:
    a = st.median([s[5] for s in seg[2:12]])
    b = st.median([s[5] for s in seg[-10:]])
    print(f"relógio do som contra o do computador: do começo ao fim andou {b-a:+.0f} ms; maior queda num segundo: {min(s[4]-s[5] for s in seg)} ms")

# memória e a fila de preparo
if mem:
    eps = [s[6] for s in T['seg']]
    durante = [m for m in mem if eps and eps[0] - 2 <= m['t'] <= eps[-1] + 2] or mem
    pid_jogo = max(durante[len(durante)//2]['p'], key=lambda k: durante[len(durante)//2]['p'][k][0] if durante[len(durante)//2]['p'][k][2] != 'firefox' else 0)
    mj = [m['p'][pid_jogo][0] for m in durante if pid_jogo in m['p']]
    cj = [m['p'][pid_jogo][1] for m in durante if pid_jogo in m['p']]
    soma = [sum(v[0] for v in m['p'].values()) for m in durante]
    todos = [m['p'][pid_jogo][0] for m in mem if pid_jogo in m['p']]
    print(f"memória do processo da página do jogo durante o show: média {st.mean(mj):.0f} MB, de {min(mj):.0f} a {max(mj):.0f} MB (maior da rodada inteira: {max(todos):.0f} MB) | processador dele: média {st.mean(cj):.0f}% | Firefox do teste inteiro: média {st.mean(soma):.0f} MB, maior {max(soma):.0f} MB | som aberto, contado pela página: maior {T['picoMB']:.0f} MB")
    fila = [m['fila'][0] for m in durante]
    print(f"fila de preparo durante o show: processador média {st.mean(fila):.0f}%, de {min(fila)} a {max(fila)}%; memória até {max(m['fila'][1] for m in durante)} MB | outros processos pesados vistos: {sorted({o[0] for m in durante for o in m['outros']})}")
    # quadros por segundo, separando os segundos em que a fila estava pesada
    def perto(e):
        m = min(mem, key=lambda m: abs(m['t'] - e))
        return m['fila'][0] if abs(m['t'] - e) <= 5 else None
    pes = [s for s in seg if (perto(s[6]) or 0) >= 250]
    lev = [s for s in seg if perto(s[6]) is not None and perto(s[6]) < 100]
    for rot, g in (('fila pesada (250% ou mais)', pes), ('fila leve (menos de 100%)', lev)):
        if g:
            print(f"  segundos com a {rot}: {len(g)}; quadros por segundo {st.mean(s[1] for s in g):.1f}; segundos com algum quadro de 50 ms ou mais: {sum(1 for s in g if s[2] >= 50)} ({100*sum(1 for s in g if s[2] >= 50)/len(g):.0f}%); pior quadro {max(s[2] for s in g)} ms")
print('sistema antes e depois:', ' | '.join(l.strip() for l in open(S + nome + '.sis').read().splitlines() if 'load' in l or 'free' in l)[:400])
