"""Refaz só a guitarra de músicas já preparadas (as outras notas ficam como estão).

Uso:  .venv/bin/python ferramentas/refazer_guitarra.py <pasta-da-musica> [...]
A guitarra anterior fica guardada em notas.antes-guitarra.json.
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
        if arq == "notas.json" and not (pasta / "notas.antes-guitarra.json").exists():
            shutil.copy(pasta / arq, pasta / "notas.antes-guitarra.json")
        if "g" not in locals() or g[0] != nome:
            fx = P.Faixa(librosa.load(str(pasta / "guitarra.mp3"), sr=P.SR, mono=True)[0])
            ns = P.limpar(P.notas_cordas(pasta / "guitarra.mp3", fx, False))
            P.niveis(ns, J["batidas"])
            P.sustentar(ns)
            g = (nome, [[round(n["t"], 3), n["l"], n["n"], round(n["s"], 3), n["l2"], n["d"]] for n in ns])
        antes = len(J["notas"][0])
        J["notas"][0] = g[1]
        (pasta / arq).write_text(json.dumps(J, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"{nome} ({arq}): guitarra {antes} -> {len(g[1])} notas, acordes {sum(1 for n in g[1] if n[4] >= 0)}", flush=True)
