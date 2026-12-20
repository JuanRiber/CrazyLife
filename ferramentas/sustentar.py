"""Marca as notas longas (segurar a tecla) de guitarra e baixo em músicas já preparadas.
Não muda nenhuma nota: só acrescenta a duração de cada uma. Teclado e bateria ficam sem notas longas.

Uso:  .venv/bin/python ferramentas/sustentar.py [pasta-da-musica ...]   (sem nome: todas)
"""
import json
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AQUI))
import preparar as P

pastas = [P.MUSICAS / a for a in sys.argv[1:]] or sorted(p for p in P.MUSICAS.iterdir() if (p / "notas.json").exists())
for pasta in pastas:
    J = json.loads((pasta / "notas.json").read_text(encoding="utf-8"))
    res = []
    for k, (faixa, grave) in enumerate((("guitarra.mp3", False), ("baixo.mp3", True))):
        _, ev = P.basic_pitch(pasta / faixa, grave)
        ns = [{"t": n[0]} for n in J["notas"][k]]
        P.duracoes(ns, ev)
        P.sustentar(ns)
        J["notas"][k] = [list(n[:5]) + [m["d"]] for n, m in zip(J["notas"][k], ns)]
        longas = [m["d"] for m in ns if m["d"] > 0]
        res.append(f"{faixa[:-4]} {len(longas)} longas de {len(ns)}" + (f" (média {sum(longas)/len(longas):.1f} s)" if longas else ""))
    for k in (2, 3):
        J["notas"][k] = [list(n[:5]) for n in J["notas"][k]]
    (pasta / "notas.json").write_text(json.dumps(J, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(pasta.name[:40], "|", " | ".join(res), flush=True)
