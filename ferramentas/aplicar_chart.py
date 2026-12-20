"""Aproveita um chart feito à mão (lido por ler_rb.py) numa música cuja gravação é outra versão.

Compasso por compasso e instrumento por instrumento: procura o compasso do chart cujas notas caem
em cima das notas automáticas (as que vieram do áudio de verdade). Se o encaixe for bom, o compasso
passa a usar as pistas e as dificuldades do chart; se não for, fica o automático.
O automático original fica guardado em notas.auto.json.

Uso:  .venv/bin/python ferramentas/aplicar_chart.py musicas/<pasta> partituras/<nome>/chart.json
"""
import conferir_notas  # noqa: F401 — confere o notas.json quando a ferramenta termina (veja conferir_notas.py)
import json
import shutil
import sys
from pathlib import Path

import numpy as np

ORDEM = ["gtr", "bass", "keys", "drums"]
TOL = 0.06      # s: nota do chart conta como certa se houver nota automática a até 60 ms
MINIMO = 0.7    # encaixe mínimo (F1) para trocar o compasso
PULO = 0.25     # preferência por seguir o chart em sequência


def compassos(ts, db):
    """Para cada compasso, posições das notas de 0 a 1."""
    out = []
    for a, b in zip(db[:-1], db[1:]):
        out.append([(i, (t - a) / (b - a)) for i, t in enumerate(ts) if a - 1e-6 <= t < b - 1e-6])
    return out


def f1(pa, pb, tol):
    if not pa or not pb:
        return 0.0
    a, b = np.array(pa), np.array(pb)
    D = np.abs(a[:, None] - b[None, :]) <= tol
    ac = D.any(1).sum(); bc = D.any(0).sum()
    p, r = ac / len(a), bc / len(b)
    return 2 * p * r / (p + r) if p + r else 0.0


def main():
    pasta, chart = Path(sys.argv[1]), json.load(open(sys.argv[2]))
    auto_arq = pasta / "notas.auto.json"
    if not auto_arq.exists():
        shutil.copy(pasta / "notas.json", auto_arq)
    J = json.load(open(auto_arq))
    dbM = [b for b, p in zip(J["batidas"], J["posicoes"]) if p == 1]
    dbC = [c for c in chart["compassos"] if c < chart["duracao"]]
    resumo = {}
    for k, inst in enumerate(ORDEM):
        if inst not in chart["notas"] or not chart["notas"][inst]:
            continue
        A = J["notas"][k]; C = chart["notas"][inst]
        chave = (lambda n: n[1] in (0, 1)) if inst == "drums" else (lambda n: True)
        chaveC = (lambda n: n["l"] in (0, 1)) if inst == "drums" else (lambda n: True)
        tA = [n[0] for n in A]; tC = [n["t"] for n in C]
        cA, cC = compassos(tA, dbM), compassos(tC, dbC)
        nM, nC = len(cA), len(cC)
        S = np.zeros((nM, nC))
        for i in range(nM):
            dur = dbM[i + 1] - dbM[i]
            pa = [p for q, p in cA[i] if chave(A[q])]
            for j in range(nC):
                S[i, j] = f1(pa, [p for q, p in cC[j] if chaveC(C[q])], TOL / dur)
        best = S[0].copy(); back = np.zeros((nM, nC), int)
        for i in range(1, nM):
            j0 = int(np.argmax(best)); novo = np.empty(nC)
            for j in range(nC):
                a = best[j - 1] if j else -1e9; b = best[j0] - PULO
                if a >= b: novo[j] = a + S[i, j]; back[i, j] = j - 1
                else: novo[j] = b + S[i, j]; back[i, j] = j0
            best = novo
        j = int(np.argmax(best)); cam = [j]
        for i in range(nM - 1, 0, -1):
            j = back[i, j]; cam.append(j)
        cam = cam[::-1]
        nova, usados = [n for n in A if n[0] < dbM[0] or n[0] >= dbM[-1]], 0
        for i in range(nM):
            a, b = dbM[i], dbM[i + 1]
            if S[i, cam[i]] < MINIMO:
                nova += [A[q] for q, _ in cA[i]]
                continue
            usados += 1
            autos = [(A[q][0], A[q]) for q, _ in cA[i]]
            for q, p in cC[cam[i]]:
                c = C[q]; t = a + p * (b - a)
                perto = [x for x in autos if abs(x[0] - t) <= TOL and (inst != "drums" or x[1][1] == c["l"])] or \
                        [x for x in autos if abs(x[0] - t) <= TOL]
                if perto:  # o momento vem do áudio de verdade
                    m = min(perto, key=lambda x: abs(x[0] - t)); t = m[0]; s = m[1][3]
                else:  # sem ataque no áudio nesse ponto: a nota do chart não entra
                    continue
                nova.append([round(t, 3), c["l"], c["n"], round(s, 3), c["l2"]])
        nova.sort(key=lambda n: (n[0], n[1]))
        limpa = []
        for n in nova:
            if any(abs(o[0] - n[0]) < 0.03 and (inst != "drums" or o[1] == n[1]) for o in limpa[-5:]):
                continue
            limpa.append(n)
        J["notas"][k] = limpa
        resumo[inst] = dict(compassos=nM, do_chart=usados, encaixe_medio=round(float(np.mean([S[i, cam[i]] for i in range(nM)])), 2),
                            notas_antes=len(A), notas_depois=len(limpa))
    J["chart"] = resumo
    json.dump(J, open(pasta / "notas.json", "w"), ensure_ascii=False, separators=(",", ":"))
    for k, v in resumo.items():
        print(k, v)


if __name__ == "__main__":
    main()
