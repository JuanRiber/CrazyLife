"""Leva cada nota da bateria ao começo do ataque, em músicas já preparadas (leva segundos, sem separar de novo).

Uso:  .venv/bin/python ferramentas/alinhar_bateria.py              (todas as músicas)
      .venv/bin/python ferramentas/alinhar_bateria.py <pasta> [...]
A bateria anterior fica guardada em notas.antes-alinhar.json. Rodar de novo na mesma música não muda nada:
as notas já estão no ataque, e a busca só olha 50 ms para trás.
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
import numpy as np
import librosa
import preparar as P

pastas = sys.argv[1:] or sorted(p.name for p in P.MUSICAS.iterdir() if (p / "notas.json").exists())
for nome in pastas:
    pasta = P.MUSICAS / nome
    J = json.loads((pasta / "notas.json").read_text(encoding="utf-8"))
    if len(J["notas"]) < 4 or not J["notas"][3] or not (pasta / "bateria.mp3").exists():
        print(f"{nome}: sem bateria; nada mudou.")
        continue
    if J.get("bateria_no_ataque"):
        print(f"{nome}: a bateria já está no ataque; nada mudou.")
        continue
    y = librosa.load(str(pasta / "bateria.mp3"), sr=P.SR, mono=True)[0]
    velhas = J["notas"][3]
    ns = [{"t": n[0], "t0": n[0], "l": n[1], "resto": n[2:]} for n in velhas]
    ns = P.ataques_bateria(y, ns)
    # duas batidas da mesma pista que caíram juntas viram uma (fica a de maior força, n[3])
    out = []
    for n in ns:
        ig = next((o for o in out[-6:] if o["l"] == n["l"] and abs(o["t"] - n["t"]) < 0.03), None)
        if ig:
            if n["resto"][1] > ig["resto"][1]:
                ig["resto"] = n["resto"]
            continue
        out.append(n)
    if not (pasta / "notas.antes-alinhar.json").exists():
        shutil.copy(pasta / "notas.json", pasta / "notas.antes-alinhar.json")
    J["notas"][3] = [[round(n["t"], 3), n["l"], *n["resto"]] for n in out]
    J["bateria_no_ataque"] = True
    (pasta / "notas.json").write_text(json.dumps(J, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    desl = float(np.median([n["t"] - n["t0"] for n in out])) * 1000
    print(f"{nome}: {len(velhas)} -> {len(out)} batidas, deslocamento mediano {desl:+.0f} ms", flush=True)
