"""Estilo clássico: as notas de guitarra e baixo no jeito de fazer chart dos primeiros jogos de guitarra de plástico
(meados dos anos 2000). Só para as músicas que estavam naqueles jogos; não copia chart nenhum, só o estilo.

O que muda (o jogo lê a marca "estilo": "classico" do notas.json):
- Fácil com 3 pistas, sem acorde. Este arquivo grava a pista de 3 (9º campo da nota, "l3"): em cada compasso, as
  pistas usadas viram 3 mantendo a ordem (grave à esquerda), então riff repetido continua com o mesmo desenho.
- No jogo: Médio com acordes de 2 notas, nota ligada automática (nota rápida, a menos de 1/3 de tempo da anterior,
  em outra pista) do Médio para cima, e nota longa a partir de 0,3 s (em vez de 0,45 s).

Uso: .venv/bin/python ferramentas/estilo_classico.py <pasta> [<pasta> ...] [--medir] [--tirar]
     --tirar devolve a música ao estilo normal (o campo l3 fica, mas o jogo deixa de usá-lo).
"""
import conferir_notas  # noqa: F401 — confere o notas.json quando a ferramenta termina (veja conferir_notas.py)
import bisect
import json
import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
MUSICAS = RAIZ / "musicas"


def compassos(J):
    bt, pos = J.get("batidas") or [], J.get("posicoes") or []
    return [b for b, p in zip(bt, pos) if p == 1]


def pistas3(ns, inicio):
    """Pista de 3 para cada nota: dentro do compasso, as pistas usadas (de 5) viram 3 pela ordem."""
    cp = lambda t: bisect.bisect_right(inicio, t) - 1
    grupos = {}
    for k, n in enumerate(ns):
        grupos.setdefault(cp(n[0]), []).append(k)
    # Onde cada pista de 5 fica em 3, pelo uso no Fácil desta parte: as pistas mais usadas ficam separadas (numa
    # música em que quase tudo está nas pistas 0 e 1, elas não podem cair juntas na mesma tecla).
    fac = [n[1] for n in ns if n[2] == 0] or [n[1] for n in ns]
    uso = [fac.count(l) / len(fac) for l in range(5)]
    base, acum = {}, 0.0
    for l in range(5):
        base[l] = min(2, int(3 * (acum + uso[l] / 2)))
        acum += uso[l]
    l3 = [0] * len(ns)
    for ks in grupos.values():
        # o desenho sai das notas do próprio Fácil; as dos outros níveis pegam a pista da usada mais perto
        usadas = sorted({ns[k][1] for k in ks if ns[k][2] == 0}) or sorted({ns[k][1] for k in ks})
        q = len(usadas)
        if q <= 3:
            # cabe: cada pista vai para o lugar de base dela, o que mantém o desenho
            # igual de um compasso para o outro; se duas caem juntas, a de cima sobe (ou a de baixo desce)
            v = [base[l] for l in usadas]
            for r in range(1, q):
                v[r] = max(v[r], v[r - 1] + 1)
            for r in range(q - 1, -1, -1):
                v[r] = min(v[r], 2 - (q - 1 - r))
                if r < q - 1:
                    v[r] = min(v[r], v[r + 1] - 1)
            mapa = dict(zip(usadas, v))
        else:
            mapa = {l: min(2, int(r * 3 / q)) for r, l in enumerate(usadas)}
        for k in ks:
            l = ns[k][1]
            l3[k] = mapa[l] if l in mapa else mapa[min(usadas, key=lambda u: (abs(u - l), u))]
    return l3


def contorno(ns, l3):
    """Entre notas seguidas do Fácil em pistas diferentes, quantas sobem/descem para o mesmo lado em 3 pistas."""
    f = [(n[1], c) for n, c in zip(ns, l3) if n[2] == 0]
    ok = tot = 0
    for (a, ca), (b, cb) in zip(f, f[1:]):
        if a != b:
            tot += 1
            ok += (cb - ca) * (b - a) > 0
    return ok, tot


def main():
    args = sys.argv[1:]
    medir, tirar = "--medir" in args, "--tirar" in args
    for nome in [a for a in args if not a.startswith("--")]:
        pasta = MUSICAS / nome
        arq = pasta / "notas.json"
        J = json.loads(arq.read_text(encoding="utf-8"))
        if tirar:
            J.pop("estilo", None)
            arq.write_text(json.dumps(J, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            print(f"{nome}: voltou ao estilo normal")
            continue
        inicio = compassos(J)
        print(f"{nome}: {len(inicio)} compassos")
        partes = [(J["notas"][0], "guitarra"), (J["notas"][1], "baixo")]
        if (J.get("emprestadas") or {}).get("notas"):      # trechos emprestados à guitarra (Do It Again)
            partes.append((J["emprestadas"]["notas"], "guitarra emprestada"))
        if len(J["notas"]) > 5 and J["notas"][5]:      # sintetizador: mesmas regras da guitarra e do baixo
            partes.append((J["notas"][5], "sintetizador"))
        for ns, parte in partes:
            l3 = pistas3(ns, inicio)
            ok, tot = contorno(ns, l3)
            uso = [sum(1 for n, c in zip(ns, l3) if n[2] == 0 and c == q) for q in range(3)]
            print(f"  {parte}: Fácil em 3 pistas, contorno {100 * ok / max(1, tot):.0f}% ({tot} mudanças), uso das pistas {uso}")
            for n, c in zip(ns, l3):
                while len(n) < 8:
                    n.append({4: -1, 5: 0.0, 6: 0, 7: min(3, n[1])}[len(n)])
                if len(n) == 8:
                    n.append(c)
                else:
                    n[8] = c
        # notas emprestadas: o acorde cheio (com uma pista vazia no meio) ganha a do meio no Expert (10º campo)
        for n in (J.get("emprestadas") or {}).get("notas") or []:
            while len(n) < 10:
                n.append(-1)
            n[9] = min(n[1], n[4]) + 1 if n[4] >= 0 and abs(n[4] - n[1]) == 2 else -1
        if medir:
            continue
        copia = pasta / "notas.antes-classico.json"
        if not copia.exists():
            shutil.copy(arq, copia)
        J["estilo"] = "classico"
        arq.write_text(json.dumps(J, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print("  gravado: estilo clássico")
    try:
        sys.path.insert(0, str(RAIZ / "ferramentas"))
        import nomes
        if not medir:
            nomes.atualizar()
    except Exception as e:
        print("  (lista.json não atualizada:", e, ")")


if __name__ == "__main__":
    main()
