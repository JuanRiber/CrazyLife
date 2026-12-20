"""Refaz só a bateria de músicas já preparadas (STRUM na faixa da bateria, sem encaixe na grade).

Uso:  .venv/bin/python ferramentas/refazer_bateria.py <pasta-da-musica> [...]
A bateria anterior fica guardada em notas.antes-bateria.json.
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
    J = json.loads((pasta / "notas.json").read_text(encoding="utf-8"))
    ns = P.bateria_strum(pasta / "bateria.mp3", J["bpm"])
    if not ns:
        print(f"{nome}: o STRUM não devolveu notas; nada mudou.")
        continue
    ns = P.ataques_bateria(librosa.load(str(pasta / "bateria.mp3"), sr=P.SR, mono=True)[0], ns)
    ns = P.limpar(ns, True)
    P.niveis(ns, J["batidas"], chimbal=True)
    if not (pasta / "notas.antes-bateria.json").exists():
        shutil.copy(pasta / "notas.json", pasta / "notas.antes-bateria.json")
    antes = len(J["notas"][3])
    J["notas"][3] = [[round(n["t"], 3), n["l"], n["n"], round(n["s"], 3), n["l2"]] for n in ns]
    J["bateria_no_ataque"] = True
    (pasta / "notas.json").write_text(json.dumps(J, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{nome}: bateria {antes} -> {len(ns)} notas", flush=True)
