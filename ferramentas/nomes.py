"""Deixa o musicas/lista.json em dia com o artista, o nome limpo e a origem das notas de cada música.

    .venv/bin/python ferramentas/nomes.py

- Artista e nome vêm de musicas/nomes.json ({"<pasta>": ["Artista", "Nome"]}), conferido à mão.
  Música que não está lá continua aparecendo no jogo com o título do arquivo.
- A origem das notas sai do notas.json de cada música: "tab" (guitarra, baixo e bateria vieram da tablatura),
  "parte" (só alguns instrumentos; a lista fica em "daTab"), "chart" (chart feito à mão) ou "auto".
O preparar.py e as ferramentas de tablatura chamam atualizar() sozinhos; rodar à mão só é preciso depois de editar o nomes.json.
"""
import json
from pathlib import Path

MUSICAS = Path(__file__).resolve().parent.parent / "musicas"
INSTR = ("guitarra", "baixo", "bateria")   # o teclado nunca vem de tablatura


def origem(info):
    """(tipo, instrumentos que vieram da tablatura) a partir do conteúdo de um notas.json."""
    if info.get("chart"):
        return "chart", []
    tab = info.get("tablatura") or {}
    da_tab = [k for k in INSTR if tab.get(k)]
    if len(da_tab) == len(INSTR):
        return "tab", da_tab
    return ("parte", da_tab) if da_tab else ("auto", [])


def densidade(info):
    """Notas por segundo no Difícil, na média de guitarra, baixo e bateria: a turnê do jogo põe as músicas em ordem por este número."""
    dur = max(1.0, float(info.get("duracao", 1)))
    notas = info.get("notas") or []
    partes = [sum(1 for n in notas[i] if n[2] <= 2) / dur for i in (0, 1, 3) if i < len(notas) and notas[i]]
    return round(sum(partes) / len(partes), 2) if partes else 0.0


def completar(item, nomes=None):
    """Põe artista, nome e origem num item do lista.json (sem apagar o que já estava lá)."""
    if nomes is None:
        arq = MUSICAS / "nomes.json"
        nomes = json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}
    par = nomes.get(item["pasta"])
    if par:
        item["artista"], item["nome"] = par
    arq = MUSICAS / item["pasta"] / "notas.json"
    if arq.exists():
        info = json.loads(arq.read_text(encoding="utf-8"))
        tipo, da_tab = origem(info)
        item["origem"] = tipo
        item["daTab"] = da_tab
        item["dens"] = densidade(info)
        # sem teclado de verdade mas com voz: o lugar do teclado toca a voz (o jogo mostra "Voz" e o microfone)
        item["voz"] = (info.get("fontes") or {}).get("teclado") == "vocals"
        # músicas preparadas com voz e sintetizador nos seus próprios lugares: quais lugares da banda a música tem
        if info.get("instrumentos"):
            item["inst"] = info["instrumentos"]
        else:
            item.pop("inst", None)
        # estilo clássico (ferramentas/estilo_classico.py): a lista mostra o selo e o Fácil de guitarra e baixo tem 3 pistas
        if info.get("estilo"):
            item["estilo"] = info["estilo"]
        else:
            item.pop("estilo", None)
        # capa tirada do MP3 original (ferramentas/capas.py): o cartão da música mostra a imagem
        if (MUSICAS / item["pasta"] / "capa.jpg").exists():
            item["capa"] = True
        else:
            item.pop("capa", None)
        # altura da voz guardada (ferramentas/altura_voz.py): dá para cantar esta música no microfone
        if (MUSICAS / item["pasta"] / "canto.json").exists():
            item["canto"] = True
        else:
            item.pop("canto", None)
        # solos marcados pela tablatura (ferramentas/solos.py): a lista mostra "Solo"
        if info.get("solos"):
            item["solos"] = len(info["solos"])
        else:
            item.pop("solos", None)
    return item


def atualizar():
    arq = MUSICAS / "lista.json"
    if not arq.exists():
        return []
    lista = json.loads(arq.read_text(encoding="utf-8"))
    narq = MUSICAS / "nomes.json"
    nomes = json.loads(narq.read_text(encoding="utf-8")) if narq.exists() else {}
    for item in lista:
        completar(item, nomes)
    arq.write_text(json.dumps(lista, ensure_ascii=False, indent=1), encoding="utf-8")
    return lista


if __name__ == "__main__":
    for m in atualizar():
        print(f'{m.get("origem", "?"):6} {m.get("artista", "(sem artista)")} - {m.get("nome", m["titulo"])}')
