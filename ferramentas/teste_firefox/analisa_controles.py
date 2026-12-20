# Resumo de uma rodada do teste dos controles (teste_controles.js).
# uso: analisa_controles.py <nome da rodada> [mais nomes]     (lê de QE_TESTE_SAIDA ou da pasta temporária do sistema)
import json, os, sys, tempfile

O = os.environ.get('QE_TESTE_SAIDA') or os.path.join(os.environ.get('TMPDIR') or tempfile.gettempdir(), 'qe-teste-firefox')
curto = '--curto' in sys.argv
for nome in [a for a in sys.argv[1:] if not a.startswith('--')]:
    f = os.path.join(O, nome + '.log')
    L = [json.loads(l) for l in open(f) if l.strip()] if os.path.exists(f) else []
    R = next((l['controles'] for l in reversed(L) if 'controles' in l), None)
    if R is None:
        print(f'== {nome}: sem resultado (o teste não chegou ao fim)')
        continue
    ped = R.get('pedido', {})
    print(f"== {nome}: {ped.get('navegador', 0)} do navegador + ponte '{ped.get('ponte', '')}'"
          f"{' · Duelo' if R.get('duelo') else ' · Banda'} · {R.get('musica')} · lugares nesta música: {R.get('lugaresNestaMusica')}"
          f" → {'PASSOU' if R.get('ok') else 'FALHOU'}")
    if R.get('falha'):
        print('   parou em:', R['falha'][:300])
    if R.get('err'):
        print('   erros na página:', R['err'][:6])
    for p in R.get('passos', []):
        d = {k: v for k, v in p.items() if k not in ('nome', 'ok')}
        print('   ' + ('ok     ' if p['ok'] else 'FALHOU ') + p['nome'] + ('' if p['ok'] and curto else '  ' + json.dumps(d, ensure_ascii=False)[:420]))
    if curto:
        continue
    for e in R.get('entrada', []):
        print(f"   entrou: {e['controle']} → nº {e['numeroNoJogo']} → {e['lugar']} [{e['tipoNoJogo']}; id {e['id']}]"
              + (f" · aviso: {e['aviso'][:110]}" if e.get('aviso') else ''))
    for c in R.get('cartoes', []):
        print(f"   cartão: {c['nome']}: pistas {c['pistas']} · poder {c['poder']} · {c['estado']}")
    for x in R.get('tocando', []):
        print(f"   tocou: {x['controle']} em {x['lugar']}: {x['acertos']} acertos em {x['notas']} notas ({x['perdidas']} perdidas, {x['fora']} fora)")
