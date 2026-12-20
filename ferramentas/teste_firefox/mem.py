# Anota, a cada ~3 s: a memória (a que o Monitor de Atividade mostra) e o processador de cada processo do Firefox do teste,
# e quanto a fila que prepara músicas (baixador/fila.py e os filhos dela) está usando naquele instante.
import json, re, subprocess, sys, time
raiz, out = int(sys.argv[1]), sys.argv[2]

def mb(s):
    m = re.match(r'([\d.]+)([BKMG])', s)
    return round(float(m.group(1)) * {'B': 1 / 1048576, 'K': 1 / 1024, 'M': 1, 'G': 1024}[m.group(2)], 1) if m else 0.0

def descendentes(pai, raizes):
    filhos = {}
    for p, q in pai.items():
        filhos.setdefault(q, []).append(p)
    todos, fila = set(), list(raizes)
    while fila:
        p = fila.pop()
        if p in todos:
            continue
        todos.add(p)
        fila += filhos.get(p, [])
    return todos

while True:
    linhas = [l.split(None, 2) for l in subprocess.run(['ps', '-axo', 'pid=,ppid=,args='], capture_output=True, text=True).stdout.splitlines()]
    linhas = [l for l in linhas if len(l) == 3]
    pai = {int(l[0]): int(l[1]) for l in linhas}
    if raiz not in pai:
        break
    args = {int(l[0]): l[2] for l in linhas}
    meus = descendentes(pai, [raiz])
    fila = descendentes(pai, [p for p, a in args.items() if 'fila.py --trabalhar' in a or 'preparar.py' in a or '-m demucs' in a]) - meus
    t = subprocess.run(['top', '-l', '2', '-s', '2', '-stats', 'pid,mem,cpu'], capture_output=True, text=True).stdout
    ult = t[t.rfind('PID'):].splitlines()[1:]
    reg, prep, outros = {}, [0.0, 0.0], []
    for l in ult:
        c = l.split()
        if len(c) < 3 or not c[0].isdigit():
            continue
        pid, m, cpu = int(c[0]), mb(c[1]), float(c[2])
        if pid in meus:
            reg[pid] = [m, cpu, args.get(pid, '?').split(' ')[0].rsplit('/', 1)[-1]]
        elif pid in fila:
            prep[0] += cpu
            prep[1] += m
        elif cpu >= 40:
            outros.append([args.get(pid, '?').split(' ')[0].rsplit('/', 1)[-1][:24], cpu])
    sistema = re.search(r'PhysMem: (.*)', t[t.rfind('Processes:'):])
    with open(out, 'a') as f:
        f.write(json.dumps({'t': round(time.time(), 1), 'p': reg, 'fila': [round(prep[0]), round(prep[1])], 'outros': outros,
                            'sis': sistema.group(1) if sistema else ''}) + '\n')
    time.sleep(1)
