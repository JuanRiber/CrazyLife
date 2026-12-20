"""Depois de regravar a guitarra, o baixo ou as notas emprestadas de uma música do estilo clássico, refaz os dois
campos que só o estilo clássico usa e que a regravação não escreve:

- 9º campo da nota (l3): a pista no Fácil de 3 pistas, de ferramentas/estilo_classico.py;
- 10º campo (l2b): a 3ª pista do acorde de 3 notas, de ferramentas/aplicar_tab_banda.py --so acordes3.

Sem isso, o Fácil em 3 pistas e os acordes de 3 somem dessas músicas até alguém rodar as duas ferramentas à mão
(aconteceu em 18/12/2026, quando a limpeza de ecos regravou a guitarra de Slow Ride, Livin' on a Prayer e One of
These Nights). As ferramentas que regravam chamam refazer() sozinhas no fim: aplicar_tab.py, aplicar_tab_banda.py
e emprestar_banda.py. Em música fora do estilo clássico, não faz nada.

Uso à mão: .venv/bin/python ferramentas/depois_classico.py <pasta-da-musica> [<pasta> ...]
"""
import conferir_notas  # noqa: F401 — confere o notas.json quando a ferramenta termina (veja conferir_notas.py)
import json
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
MUSICAS = AQUI.parent / "musicas"


def refazer(nome):
    """Devolve True se a música é do estilo clássico (e os campos foram refeitos)."""
    J = json.loads((MUSICAS / nome / "notas.json").read_text(encoding="utf-8"))
    if J.get("estilo") != "classico":
        return False
    print("  estilo clássico: refazendo a pista em 3 (9º campo) e os acordes de 3 (10º campo)")
    subprocess.run([sys.executable, str(AQUI / "estilo_classico.py"), nome], check=True)
    if J.get("tablatura", {}).get("baixo"):      # o acorde de 3 vem das notas escritas na tablatura
        subprocess.run([sys.executable, str(AQUI / "aplicar_tab_banda.py"), nome, "--so", "acordes3"], check=True)
    return True


if __name__ == "__main__":
    for nome in sys.argv[1:]:
        if not refazer(nome):
            print(f"{nome}: não é do estilo clássico; nada a refazer.")
