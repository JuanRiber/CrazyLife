"""Bateria sem tablatura: peças batidas juntas saem no mesmo instante.

O detector acha cada peça na sua faixa do som, e o bumbo e o chimbal do mesmo tempo saem a 10, 20, 30 ms um do
outro. Nas músicas com tablatura de bateria isso já é resolvido pelo ritmo escrito (aplicar_tab_banda.py). Aqui
não há ritmo escrito, então vale só o som: peças diferentes a até JUNTO uma da outra são a mesma batida (ninguém
toca duas peças a 35 ms de propósito; a semifusa mais rápida das músicas fica acima de 40 ms) e passam para o
mesmo instante: o do bumbo ou da caixa, se houver, senão o da mais forte.

Uso:  .venv/bin/python ferramentas/bateria_juntas.py <pasta> [...] | --todas   [--medir]
A bateria anterior fica em notas.antes-bateria-juntas.json. Nenhuma batida entra, sai ou troca de peça. Depois
os níveis são refeitos (pistas_som.py --so bateria), porque o chimbal que agora cai junto do bumbo ou da caixa
sai do Fácil e do Médio. Ficam de fora a bateria que veio da tablatura e o chart feito à mão.

Tentado e deixado de lado (21/12/2026): um modelo para corrigir a peça de cada batida, treinado nas 41 músicas com
tablatura de bateria (55.669 batidas). Avaliando cada música com o modelo treinado nas outras, a peça certa foi de
89,5% para 89,3%: 160 trocas consertaram e 251 estragaram uma batida certa. O erro de peça do detector muda de
música para música (qual prato cada tablatura chama de condução, onde ficam os tons) e não se aprende de uma
para outra.
"""
import conferir_notas  # noqa: F401 — confere o notas.json quando a ferramenta termina (veja conferir_notas.py)
import json
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent.parent
MUSICAS = AQUI / "musicas"
JUNTO = 0.035


def juntar(ns):
    """ns: batidas [t, peça, nível, força, ...] em ordem de tempo. Muda t no lugar; devolve (grupos, mudadas)."""
    grupos = mud = 0
    i = 0
    while i < len(ns):
        j = i
        while j + 1 < len(ns) and ns[j + 1][0] - ns[i][0] <= JUNTO and ns[j + 1][1] not in {n[1] for n in ns[i:j + 1]}:
            j += 1
        if j > i:
            g = ns[i:j + 1]
            base = [n for n in g if n[1] in (0, 1)]
            t = min(n[0] for n in base) if base else max(g, key=lambda n: n[3])[0]
            if any(abs(n[0] - t) > 0.0015 for n in g):
                grupos += 1
            for n in g:
                mud += int(abs(n[0] - t) > 0.0015)
                n[0] = t
        i = j + 1
    ns.sort(key=lambda n: (n[0], n[1]))
    return grupos, mud


def refazer(nome, medir):
    pasta = MUSICAS / nome
    J = json.loads((pasta / "notas.json").read_text(encoding="utf-8"))
    if J.get("tablatura", {}).get("bateria") or J.get("chart"):
        print(f"{nome}: a bateria veio {'da tablatura' if not J.get('chart') else 'do chart feito à mão'}; não mexi.")
        return
    ns = J["notas"][3]
    antes = [list(n) for n in ns]
    grupos, mud = juntar(ns)
    print(f"{nome}: {grupos} batidas com peças juntas fora do mesmo instante; {mud} de {len(ns)} notas acertadas", flush=True)
    if medir or not mud:
        return
    assert len(ns) == len(antes) and sorted(n[1:] for n in ns) == sorted(n[1:] for n in antes)
    if not (pasta / "notas.antes-bateria-juntas.json").exists():
        shutil.copy(pasta / "notas.json", pasta / "notas.antes-bateria-juntas.json")
    (pasta / "notas.json").write_text(json.dumps(J, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    subprocess.run([sys.executable, str(AQUI / "ferramentas" / "pistas_som.py"), nome, "--so", "bateria"], check=True)


def main():
    medir = "--medir" in sys.argv
    nomes = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--todas" in sys.argv:
        nomes = [f.parent.name for f in sorted(MUSICAS.glob("*/notas.json"))]
    if not nomes:
        raise SystemExit(__doc__)
    for nome in nomes:
        refazer(nome, medir)


if __name__ == "__main__":
    main()
