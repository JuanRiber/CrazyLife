"""Refaz só o baixo de músicas já preparadas (as outras notas ficam como estão).

Uso:  .venv/bin/python ferramentas/refazer_baixo.py <pasta-da-musica> [...]
O baixo anterior fica guardada em notas.antes-baixo.json.
"""
import conferir_notas  # noqa: F401 — confere o notas.json quando a ferramenta termina (veja conferir_notas.py)
import json
import shutil
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AQUI))
import librosa
import preparar as P

for nome in sys.argv[1:]:
    pasta = P.MUSICAS / nome
    for arq in ("notas.auto.json", "notas.json"):
        if not (pasta / arq).exists():
            continue
        J = json.loads((pasta / arq).read_text(encoding="utf-8"))
        if arq == "notas.json" and J.get("tablatura", {}).get("baixo"):
            print(f"{nome}: o baixo veio de uma tablatura (ferramentas/aplicar_tab.py); não mexi.", flush=True)
            continue
        if arq == "notas.json" and not (pasta / "notas.antes-baixo.json").exists():
            shutil.copy(pasta / arq, pasta / "notas.antes-baixo.json")
        if "g" not in locals() or g[0] != nome:
            fx = P.Faixa(librosa.load(str(pasta / "baixo.mp3"), sr=P.SR, mono=True)[0])
            ns = P.limpar(P.notas_cordas(pasta / "baixo.mp3", fx, True))
            P.niveis(ns, J["batidas"])
            P.sustentar(ns)
            g = (nome, [[round(n["t"], 3), n["l"], n["n"], round(n["s"], 3), n["l2"], n["d"]] for n in ns])
        antes = len(J["notas"][1])
        J["notas"][1] = g[1]
        (pasta / arq).write_text(json.dumps(J, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"{nome} ({arq}): baixo {antes} -> {len(g[1])} notas, longas {sum(1 for n in g[1] if n[5] > 0)}", flush=True)
