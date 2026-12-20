"""Marca os solos de uma música a partir da tablatura: grava em "solos", no notas.json, os trechos
[começo, fim, instrumento, nome], que o jogo põe em destaque (aviso antes, holofote na pista, acerto do solo).

De onde vem: as tablaturas marcam o compasso em que cada parte começa ("Guitar Solo", "Solo", "Bass Solo",
"Organ Solo"). O solo vai da marca até a marca seguinte. O tempo de cada compasso na nossa gravação vem do
mesmo alinhamento que as outras ferramentas de tablatura usam (o do baixo, de aplicar_tab.py). Por isso só
vale nas músicas em que o baixo veio da tablatura.

De quem é: "Bass Solo" é do baixo (lugar 1), "Drum Solo" da bateria (3), "Organ", "Piano" ou "Keyboard Solo"
do teclado (2), e o resto ("Solo", "Guitar Solo", "Sitar Solo") da guitarra (0). Marca que começa com "Pre"
("Pre-Solo") não é solo. No jogo, o solo de teclado vale também para a guitarra quando ela pega a parte
emprestada, e um solo só acontece se a pessoa tiver pelo menos 8 notas dele na dificuldade em que toca.

O que fica de fora: solo em compassos onde a tablatura não bate com a gravação, solo com menos de MINIMO
notas do instrumento e músicas sem tablatura (não há como saber onde é o solo sem ouvir errado).

Uso:  .venv/bin/python ferramentas/solos.py <pasta-da-musica> [<pasta> ...] [--medir]
      .venv/bin/python ferramentas/solos.py --todas [--medir]
  --medir   só mostra os trechos; não grava nada
Não muda nenhuma nota. Para tirar os solos de uma música, apague o campo "solos" do notas.json.
"""
import conferir_notas  # noqa: F401 — confere o notas.json quando a ferramenta termina (veja conferir_notas.py)
import json
import re
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI / "ferramentas"))

MINIMO = 8        # notas do instrumento (no Expert) para o trecho contar como solo
MAXIMO = 120.0    # segundos: marca sem marca seguinte não vira um solo sem fim
BOM = 0.5         # parte dos compassos do solo em que a tablatura tem de bater com a gravação
NOMES = {0: "Solo de guitarra", 1: "Solo de baixo", 2: "Solo de teclado", 3: "Solo de bateria"}


def instrumento(marca):
    """Lugar da banda de uma marca de solo, ou None se a marca não é um solo que o jogo toca."""
    m = marca.lower()
    if "solo" not in m or re.match(r"\s*(pre|post|after|before|end of)\b", m) or re.search(r"\b(sax|vocal|voice|harmonica|flute|trumpet|violin)", m):
        return None
    if "bass" in m:
        return 1
    if "drum" in m:
        return 3
    if re.search(r"organ|piano|keyboard|keys|synth", m):
        return 2
    return 0


def marcas(tab):
    """{compasso: texto} com as marcas de todas as faixas (a tablatura já vem com as repetições abertas)."""
    out = {}
    for t in tab["tracks"]:
        for i, m in enumerate(t["measures"]):
            mk = m.get("marker") if isinstance(m, dict) else None
            if mk and i not in out:
                out[i] = str(mk).strip()
    return out


def trechos(marcas_, n_ms):
    """[(compasso inicial, compasso final (fora), lugar, texto)] de cada solo: da marca até a marca seguinte."""
    idx = sorted(marcas_)
    out = []
    for k, i in enumerate(idx):
        ins = instrumento(marcas_[i])
        if ins is None:
            continue
        fim = idx[k + 1] if k + 1 < len(idx) else n_ms
        if out and out[-1][1] == i and out[-1][2] == ins:      # "Guitar Solo 1" seguido de "Guitar Solo 2": um solo só
            out[-1] = (out[-1][0], fim, ins, out[-1][3])
        else:
            out.append((i, fim, ins, marcas_[i]))
    return out


def compassos(nome, J):
    """(tablatura, começo de cada compasso na nossa gravação, compassos em que a tablatura bate com o som)."""
    import librosa
    import numpy as np
    import preparar as P
    import aplicar_tab as A
    import aplicar_tab_banda as B
    pasta = P.MUSICAS / nome
    tab = B.carregar(nome, J["tablatura"].get("arquivo", "songsterr.json"))
    fb = next(t["i"] for t in tab["tracks"] if not t["perc"] and "bass" in (t["instrument"] + t["name"]).lower())
    n_ms = len(tab["tracks"][fb]["measures"])
    fx = P.Faixa(librosa.load(str(pasta / "baixo.mp3"), sr=P.SR, mono=True)[0])
    env, cand_t, cand_s = A.curva_ataques(fx)
    pc = A.mapa_alturas(pasta / "baixo.mp3")
    notas, S, parte, a1, b0, vid = A.alinhar(tab, fb, pc, env, J["batidas"])
    pts, desloca = A.alinhar.pts, A.alinhar.desloca
    Ds = A.ajuste_local(notas, env, pc, n_ms)
    achou = A.encaixar(notas, cand_t, cand_s)
    comp = np.array([n[3] for n in notas])
    ok = np.zeros(n_ms, bool)
    for m in range(n_ms):
        j = (comp >= m - 4) & (comp <= m + 4)
        ok[m] = j.sum() >= 4 and achou[j].mean() >= A.BOM
    _, S0 = A.notas_tab(tab, fb, pts)
    Sal = [s + desloca(s) + (Ds[i] if i < len(Ds) else 0.0) for i, s in enumerate(S0)]
    return tab, Sal, ok


def solos_da_musica(nome, J):
    """(lista de solos para gravar, linhas para mostrar)."""
    linhas = []
    tab, Sal, ok = compassos(nome, J)
    n_ms = len(ok)
    dur = float(J.get("duracao", 0)) or Sal[-1]
    out = []
    for a, b, ins, texto in trechos(marcas(tab), n_ms):
        b = min(b, n_ms)
        t0, t1 = Sal[a], (Sal[b] if b < len(Sal) else dur)
        t1 = min(t1, t0 + MAXIMO, dur)
        bate = float(ok[a:b].mean()) if b > a else 0.0
        notas = [n for n in (J["notas"][ins] if ins < len(J["notas"]) else []) if t0 - 0.05 <= n[0] < t1 - 0.05]
        if ins == 2 and len(notas) < MINIMO:        # teclado sem notas próprias: a guitarra pega a parte emprestada
            notas = [n for n in (J.get("emprestadas") or {}).get("notas", []) if t0 - 0.05 <= n[0] < t1 - 0.05]
        rotulo = f'  "{texto}" compassos {a + 1} a {b}: {t0:.1f} s a {t1:.1f} s, {len(notas)} notas, tablatura bate em {bate:.0%}'
        if bate < BOM:
            linhas.append(rotulo + "  -> fora: a tablatura não bate com a gravação neste trecho")
            continue
        if len(notas) < MINIMO:
            linhas.append(rotulo + "  -> fora: poucas notas do instrumento")
            continue
        # o solo começa na primeira nota e acaba na última, não no risco do compasso
        ini, fim = notas[0][0], max(n[0] + (n[5] if len(n) > 5 and n[5] else 0.0) for n in notas)
        out.append([round(ini, 3), round(fim, 3), ins, NOMES[ins]])
        linhas.append(rotulo + f"  -> {NOMES[ins]}, {ini:.1f} s a {fim:.1f} s")
    return out, linhas


def main():
    import preparar as P
    medir = "--medir" in sys.argv
    nomes = [a.rstrip("/").split("/")[-1] for a in sys.argv[1:] if not a.startswith("--")]
    if "--todas" in sys.argv:
        nomes = sorted(p.name for p in P.MUSICAS.iterdir() if (p / "notas.json").exists())
    if not nomes:
        print(__doc__)
        return
    mudou = False
    for nome in nomes:
        arq = P.MUSICAS / nome / "notas.json"
        J = json.loads(arq.read_text(encoding="utf-8"))
        if not J.get("tablatura", {}).get("baixo"):
            if "--todas" not in sys.argv:
                print(f"{nome}: o baixo não veio da tablatura; não há como achar o solo.")
            continue
        try:
            solos, linhas = solos_da_musica(nome, J)
        except Exception as e:  # noqa: BLE001 — uma música com problema não para as outras
            print(f"{nome}: não deu para ler a tablatura ({e})")
            continue
        print(f"{nome}: {len(solos)} solo(s)")
        for l in linhas:
            print(l)
        if medir:
            continue
        if solos:
            # Lê de novo na hora de gravar: a conta leva quase um minuto, e outra ferramenta pode ter regravado o arquivo.
            J = json.loads(arq.read_text(encoding="utf-8"))
            if J.get("solos") != solos:
                J["solos"] = solos
                arq.write_text(json.dumps(J, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
                mudou = True
                print("    gravado")
        elif "solos" in J:
            print('    esta música tinha "solos" e agora nenhum trecho serve: não mexi (apague o campo à mão se for o caso)')
    if mudou:
        import nomes as N       # o selo "Solo" da lista do jogo
        N.atualizar()


if __name__ == "__main__":
    main()
