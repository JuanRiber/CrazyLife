"""Marca as notas longas (segurar a tecla) de guitarra e baixo em músicas já preparadas.
Não muda nenhuma nota: só refaz a duração (6º campo) de cada uma. Não mexe em teclado, bateria, voz e sintetizador,
nem no instrumento que veio da tablatura.

Uso:  .venv/bin/python ferramentas/sustentar.py [pasta-da-musica ...]   (sem nome: todas)
"""
import conferir_notas  # noqa: F401 — confere o notas.json quando a ferramenta termina (veja conferir_notas.py)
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
        # Instrumento que veio da tablatura já tem a cauda pela duração escrita: não refaz (como o refazer_baixo.py).
        if J.get("tablatura", {}).get(faixa[:-4]):
            res.append(f"{faixa[:-4]} veio da tablatura: fica como está")
            continue
        _, ev = P.basic_pitch(pasta / faixa, grave)
        ns = [{"t": n[0]} for n in J["notas"][k]]
        P.duracoes(ns, ev)
        P.sustentar(ns)
        # Só a cauda (6º campo) muda: os campos seguintes (efeitos, pista em 4, pista em 3, 3ª pista do acorde) ficam.
        J["notas"][k] = [list(n[:5]) + [m["d"]] + list(n[6:]) for n, m in zip(J["notas"][k], ns)]
        longas = [m["d"] for m in ns if m["d"] > 0]
        res.append(f"{faixa[:-4]} {len(longas)} longas de {len(ns)}" + (f" (média {sum(longas)/len(longas):.1f} s)" if longas else ""))
    # Teclado e bateria ficam como estão. Até 20/12/2026 esta ferramenta cortava as notas deles em 5 campos e as de
    # guitarra e baixo em 6, o que apagava efeitos, pista em 4, pista em 3 e acordes de 3 (quem achou foi a conferência).
    (pasta / "notas.json").write_text(json.dumps(J, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(pasta.name[:40], "|", " | ".join(res), flush=True)
