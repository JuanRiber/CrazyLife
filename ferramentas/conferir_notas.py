"""Confere o notas.json de cada música antes e depois de uma ferramenta mexer nele, e avisa se algo se perdeu.

Por quê: em 18/12/2026 a limpeza de ecos regravou a guitarra e apagou, sem ninguém ver, os campos do estilo
clássico (o 9º e o 10º de cada nota). A conferência da época olhava só tempo e pista. Esta olha tudo: os campos
de cima do arquivo, quantas notas cada instrumento tem e, campo a campo, quantas notas têm cada coisa.

Dois jeitos de usar:

1. Sozinha, no fim de cada ferramenta. A ferramenta só precisa de uma linha, `import conferir_notas`: na hora do
   import esta peça guarda como estão todos os notas.json e, quando a ferramenta termina, compara e mostra o que
   mudou em cada música mexida. Não muda nada nos arquivos e não muda o resultado da ferramenta.

2. À mão, contra a última gravação do git ou contra uma cópia:

       .venv/bin/python ferramentas/conferir_notas.py                      todas as músicas mexidas desde a última gravação
       .venv/bin/python ferramentas/conferir_notas.py <pasta> [<pasta>...]  só estas
       .venv/bin/python ferramentas/conferir_notas.py <pasta> --com notas.antes-tab.json

   Sai com código 1 se houver algum ponto de atenção.

O que vira "ATENÇÃO" (o resto é só informação, porque toda ferramenta muda alguma coisa de propósito):
- um campo de cima do arquivo sumiu ("estilo", "tablatura", "emprestadas"...);
- um instrumento ficou sem nenhuma nota, ou perdeu mais de PERDA das notas;
- um campo das notas (2ª pista do acorde, cauda, efeitos, pista em 4, pista em 3, 3ª pista do acorde) que
  MINIMO notas ou mais tinham passou a existir em menos da metade delas.

Cada nota é uma lista: [tempo, pista, nível, força, 2ª pista do acorde, cauda, efeitos, pista em 4 pistas,
pista em 3 pistas, 3ª pista do acorde]. Os campos do fim podem faltar.
"""
from __future__ import annotations

import atexit
import bisect
import json
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
MUSICAS = RAIZ / "musicas"
NOMES = ("guitarra", "baixo", "teclado", "bateria", "voz", "sintetizador")
PERDA = 0.30     # perder mais que isso das notas de um instrumento pede atenção
MINIMO = 10      # um campo só conta como "tinha" se pelo menos tantas notas tinham
PERTO = 0.002    # segundos: duas notas a menos que isso são a mesma nota, antes e depois

# (posição na nota, nome, a nota tem isso?)
_tem_pista = lambda v: v is not None and v != -1
_tem_valor = lambda v: bool(v) and v > 0
CAMPOS = (
    (4, "2ª pista do acorde (5º campo)", _tem_pista),
    (5, "cauda da nota longa (6º campo)", _tem_valor),
    (6, "efeitos (7º campo)", lambda v: bool(v)),
    (7, "pista em 4 pistas (8º campo)", _tem_pista),
    (8, "pista em 3 pistas do Fácil (9º campo)", _tem_pista),
    (9, "3ª pista do acorde (10º campo)", _tem_pista),
)
SIMPLES = ((1, "pista"), (2, "nível"), (3, "força"))   # campos que toda nota tem: só conta em quantas mudou


def _tem(nota, i, teste) -> bool:
    return len(nota) > i and teste(nota[i])


def _pares(antes: list, depois: list) -> list[tuple[list, list]]:
    """Casa cada nota de antes com a nota de depois no mesmo momento (e, se der, na mesma pista)."""
    tempos = [n[0] for n in depois]     # as notas vêm em ordem de tempo
    usados: set[int] = set()
    pares = []
    for a in antes:
        i = bisect.bisect_left(tempos, a[0] - PERTO)
        candidatos = []
        while i < len(depois) and depois[i][0] <= a[0] + PERTO:
            if i not in usados:
                candidatos.append(i)
            i += 1
        if candidatos:
            j = next((c for c in candidatos if depois[c][1] == a[1]), candidatos[0])
            usados.add(j)
            pares.append((a, depois[j]))
    return pares


def _notas(antes: list, depois: list) -> tuple[list[str], list[str]]:
    """(linhas de informação, linhas de atenção) de uma lista de notas."""
    info, atencao = [], []
    antes, depois = sorted(antes, key=lambda n: n[0]), sorted(depois, key=lambda n: n[0])
    if antes == depois:
        return info, atencao
    pares = _pares(antes, depois)
    sairam, entraram = len(antes) - len(pares), len(depois) - len(pares)
    if len(antes) != len(depois) or sairam or entraram:
        info.append(f"{len(antes)} notas → {len(depois)} (saíram {sairam}, entraram {entraram})")
    if antes and not depois:
        atencao.append(f"ficou sem nenhuma nota (tinha {len(antes)})")
    elif antes and sairam > PERDA * len(antes) and len(depois) < (1 - PERDA) * len(antes):
        atencao.append(f"perdeu {sairam} das {len(antes)} notas")
    mudou = [f"{nome} em {q}" for i, nome in SIMPLES
             if (q := sum(1 for a, d in pares if a[i] != d[i]))]
    for i, nome, teste in CAMPOS:
        tinham, tem = sum(_tem(n, i, teste) for n in antes), sum(_tem(n, i, teste) for n in depois)
        perdeu = sum(1 for a, d in pares if _tem(a, i, teste) and not _tem(d, i, teste))
        outro = sum(1 for a, d in pares if _tem(a, i, teste) and _tem(d, i, teste) and a[i] != d[i])
        if tinham >= MINIMO and tem < tinham / 2:
            atencao.append(f"{nome}: {tinham} notas tinham, agora {tem} têm"
                           + (f" ({perdeu} notas que ficaram perderam o campo)" if perdeu else ""))
        elif tinham != tem or perdeu or outro:
            partes = [f"{tinham} → {tem} notas com ele"] if tinham != tem else []
            if perdeu:
                partes.append(f"{perdeu} que ficaram perderam")
            if outro:
                partes.append(f"mudou em {outro}")
            info.append(f"{nome}: " + ", ".join(partes))
    if mudou:
        info.append("nas notas que ficaram, mudou: " + ", ".join(mudou))
    if not info and not atencao:
        info.append("mudou só o tempo ou a ordem das notas")
    return info, atencao


def comparar(antes: dict, depois: dict) -> tuple[list[str], list[str]]:
    """(linhas de informação, linhas de atenção) entre dois notas.json já lidos."""
    info, atencao = [], []
    for k in antes:
        if k not in depois:
            atencao.append(f'o campo "{k}" sumiu do arquivo')
    for k in depois:
        if k not in antes:
            info.append(f'campo novo no arquivo: "{k}"')
    for k in antes:
        if k in depois and k not in ("notas", "emprestadas") and antes[k] != depois[k]:
            a, d = antes[k], depois[k]
            if isinstance(a, list) and isinstance(d, list):
                info.append(f'"{k}" mudou ({len(a)} → {len(d)} itens)')
            elif isinstance(a, (dict, list)) or isinstance(d, (dict, list)):
                info.append(f'"{k}" mudou')
            else:
                info.append(f'"{k}": {a!r} → {d!r}')
    na, nd = antes.get("notas") or [], depois.get("notas") or []
    if len(nd) < len(na):
        atencao.append(f"o arquivo tinha {len(na)} instrumentos e agora tem {len(nd)}")
    for i in range(max(len(na), len(nd))):
        nome = NOMES[i] if i < len(NOMES) else f"instrumento {i + 1}"
        inf, at = _notas(na[i] if i < len(na) else [], nd[i] if i < len(nd) else [])
        info += [f"{nome}: {l}" for l in inf]
        atencao += [f"{nome}: {l}" for l in at]
    ea, ed = antes.get("emprestadas"), depois.get("emprestadas")
    if isinstance(ea, dict) and isinstance(ed, dict):
        inf, at = _notas(ea.get("notas") or [], ed.get("notas") or [])
        info += [f"notas emprestadas: {l}" for l in inf]
        atencao += [f"notas emprestadas: {l}" for l in at]
        if len(ea.get("trechos") or []) != len(ed.get("trechos") or []):
            info.append(f'trechos emprestados: {len(ea.get("trechos") or [])} → {len(ed.get("trechos") or [])}')
    return info, atencao


def relatorio(mexidas: dict[str, tuple[dict, dict]], titulo: str, saida=None) -> int:
    """Escreve o relatório das músicas mexidas ({pasta: (antes, depois)}). Devolve quantos pontos de atenção."""
    saida = saida or sys.stdout
    total = 0
    print(f"\n── {titulo} ──", file=saida)
    for pasta, (antes, depois) in mexidas.items():
        info, atencao = comparar(antes, depois)
        total += len(atencao)
        print(pasta, file=saida)
        for l in atencao:
            print(f"  ATENÇÃO  {l}", file=saida)
        for l in info:
            print(f"  {l}", file=saida)
        if not info and not atencao:
            print("  mudou só a forma de escrever o arquivo; o conteúdo é o mesmo", file=saida)
    if not mexidas:
        print("Nenhum notas.json mudou.", file=saida)
    elif total:
        print(f"{total} ponto(s) de ATENÇÃO: veja se era para ser assim antes de gravar no git.\n"
              "Para voltar um arquivo à última gravação: git m restore musicas/<pasta>/notas.json", file=saida)
    else:
        print("Nada se perdeu.", file=saida)
    return total


# ---------------------------------------------------------------- sozinha, no fim da ferramenta

def _ler_todos(musicas: Path) -> dict[str, bytes]:
    todos = {}
    try:
        pastas = sorted(p for p in musicas.iterdir() if p.is_dir())
    except OSError:
        return todos
    for p in pastas:
        try:
            todos[p.name] = (p / "notas.json").read_bytes()
        except OSError:
            pass
    return todos


def _mexidas(antes: dict[str, bytes], depois: dict[str, bytes]) -> dict[str, tuple[dict, dict]]:
    mexidas = {}
    for pasta, a in antes.items():
        d = depois.get(pasta)
        if d is None or d == a:
            continue          # música nova não tem "antes"; arquivo apagado não é desta conferência
        try:
            mexidas[pasta] = (json.loads(a), json.loads(d))
        except ValueError as e:
            mexidas[pasta] = ({}, {})
            print(f"ATENÇÃO  {pasta}/notas.json não abre como JSON depois da ferramenta: {e}")
    return mexidas


def _no_fim(antes: dict[str, bytes], musicas: Path) -> None:
    try:
        mexidas = _mexidas(antes, _ler_todos(musicas))
        if mexidas:
            relatorio(mexidas, "Conferência do notas.json (antes e depois desta ferramenta)")
    except Exception as e:  # noqa: BLE001 — a conferência nunca pode derrubar a ferramenta
        print(f"(a conferência do notas.json não rodou: {e})")


def vigiar(musicas: Path = MUSICAS) -> None:
    """Guarda como estão os notas.json agora e confere quando o programa terminar."""
    atexit.register(_no_fim, _ler_todos(musicas), musicas)


# Só a ferramenta de fora confere: as que ela chama por dentro (depois_classico chama estilo_classico, por exemplo)
# herdam a marca e ficam quietas, e o relatório sai uma vez, com o total.
if __name__ != "__main__" and not os.environ.get("QE_CONFERINDO"):
    os.environ["QE_CONFERINDO"] = "1"
    vigiar()


# ---------------------------------------------------------------- à mão

def _do_git(pasta: str) -> bytes | None:
    # as músicas têm um git só delas (.git-musicas, fora do GitHub); sem ele, usa o git da pasta
    dados = RAIZ / ".git-musicas"
    git = ["git", f"--git-dir={dados}", f"--work-tree={RAIZ}"] if dados.is_dir() else ["git", "-C", str(RAIZ)]
    r = subprocess.run(git + ["show", f"HEAD:musicas/{pasta}/notas.json"], capture_output=True)
    return r.stdout if r.returncode == 0 else None


def main(argv: list[str]) -> int:
    com = None
    if "--com" in argv:
        i = argv.index("--com")
        com = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    agora = _ler_todos(MUSICAS)
    pastas = [a.rstrip("/").split("/")[-1] for a in argv] or sorted(agora)
    if com and len(pastas) != 1:
        print("Com --com, diga uma pasta só.")
        return 2
    antes: dict[str, bytes] = {}
    for p in pastas:
        if p not in agora:
            print(f"{p}: não achei musicas/{p}/notas.json")
            continue
        if com:
            arq = Path(com) if Path(com).is_file() else MUSICAS / p / com
            antes[p] = arq.read_bytes()
        else:
            a = _do_git(p)
            if a is not None:
                antes[p] = a
            elif argv:
                print(f"{p}: ainda não está na última gravação do git")
    titulo = f"Conferência contra {com}" if com else "Conferência contra a última gravação do git"
    return 1 if relatorio(_mexidas(antes, agora), titulo) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
