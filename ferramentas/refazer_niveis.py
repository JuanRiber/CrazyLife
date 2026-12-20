"""Refaz só o nível (fácil/médio/difícil) de cada nota de uma música, com a regra atual de preparar.niveis.
Uso: python ferramentas/refazer_niveis.py <pasta> [--medir]. Só mexe no instrumento que tem suingue ou que soa
sempre fora da batida (nos outros a regra dá o mesmo de antes). Guarda o arquivo anterior em notas.antes-niveis.json."""
import conferir_notas  # noqa: F401 — confere o notas.json quando a ferramenta termina (veja conferir_notas.py)
import json, shutil, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import preparar as P

for nome in [a for a in sys.argv[1:] if not a.startswith("--")]:
    pasta = P.MUSICAS / nome
    J = json.loads((pasta / "notas.json").read_text(encoding="utf-8"))
    muda = []
    for k in range(len(J["notas"])):   # guitarra, baixo, teclado, bateria (e voz e sintetizador, se a música tiver)
        ns = J["notas"][k]
        if not ns:
            continue
        d = [{"t": n[0], "s": n[3], "l": n[1]} for n in ns]
        P.niveis(d, J["batidas"], chimbal=(k == 3))
        if P.niveis.meio == 0.5 and P.niveis.desvio == 0:      # sem suingue e sem desvio: a regra dá o mesmo de antes
            muda.append(0)
            continue
        novo = [max(x["n"], 1) if (len(n) > 6 and n[6] & 1 and k == 3) else x["n"] for x, n in zip(d, ns)]
        muda.append(sum(1 for n, v in zip(ns, novo) if n[2] != v))
        ant = [sum(1 for n in ns if n[2] == q) for q in range(3)]
        dep = [novo.count(q) for q in range(3)]
        print(f"{nome[:30]:30s} {'GBTDVS'[k]}: fácil/médio/difícil {ant} -> {dep}  (contratempo em {P.niveis.meio}, desvio {P.niveis.desvio:+.2f} do tempo)")
        if "--medir" not in sys.argv:
            for n, v in zip(ns, novo):
                n[2] = v
    if "--medir" not in sys.argv and sum(muda):
        if not (pasta / "notas.antes-niveis.json").exists():
            shutil.copy(pasta / "notas.json", pasta / "notas.antes-niveis.json")
        (pasta / "notas.json").write_text(json.dumps(J, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
