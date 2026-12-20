"""As regras de pista de ferramentas/pistas_tab.py nas músicas que não têm tablatura alinhada.

Sem tablatura não há compasso escrito, então o que entra no lugar é o som:
  - a altura de cada nota vem do Basic Pitch na faixa do instrumento (a mesma conta do preparo);
  - o compasso vem das batidas (cada batida marcada como tempo 1 começa um compasso).
Com isso valem as mesmas regras: grave à esquerda e agudo à direita, compasso com as mesmas notas ganha o
mesmo desenho, o desenho emenda com os compassos vizinhos, salto largo em nota rápida perde pontos, e o
Fácil e o Médio ganham o desenho refeito em 4 pistas. As notas e os momentos não mudam. No nível só muda o
respiro do Fácil nas músicas rápidas (o mesmo AREJAR da tablatura).
A altura ouvida erra mais que a escrita, então os riffs repetidos não ficam 100% iguais como na tablatura.

Em música com chart feito à mão (Promises, Promises), o compasso que veio do chart fica como está.

Na bateria a pista é a peça (bumbo, caixa, chimbal, condução/tons, prato) e não muda; muda o nível de cada
batida, pela grade em que ela cai e pelo andamento (veja bateria()).

Uso:  .venv/bin/python ferramentas/pistas_som.py <pasta-da-musica> [...] [--medir] [--so guitarra|baixo|teclado|bateria|sintetizador]
(--so teclado também refaz a voz, nas músicas sem teclado em que o lugar do teclado toca a voz)
O estado anterior fica em notas.antes-pistas-tab.json.
"""
import conferir_notas  # noqa: F401 — confere o notas.json quando a ferramenta termina (veja conferir_notas.py)
import bisect
import json
import shutil
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI / "ferramentas"))
import numpy as np
import preparar as P
import pistas_tab as T

PARTES = ((0, "guitarra", "guitarra.mp3", False, "frase"), (1, "baixo", "baixo.mp3", True, "salto"))


def altura_teclado(ev, mo, t):
    """No teclado a pista segue a melodia: a nota mais aguda entre as que começam junto."""
    ini = [n for n in ev if abs(n[0] - t) < 0.06]
    if ini:
        a = max(n[3] for n in ini)
        return float(max(n[2] for n in ini if n[3] >= 0.6 * a)), False
    return P.altura_em(ev, mo, t, False)


# Grades da batida, da mais larga para a mais fina: (posição dentro do tempo, espaço da grade em tempos)
GRADE_RETA = [((0.0,), 1.0), ((0.5,), 1 / 2), ((1 / 3, 2 / 3), 1 / 3), ((0.25, 0.75), 1 / 4),
              ((1 / 6, 5 / 6, 0.5), 1 / 6), ((0.125, 0.375, 0.625, 0.875), 1 / 8)]


def nivel_grade(fase, dur, meio):
    """Nível de uma batida pela grade em que ela cai e pelo andamento (a mesma conta de pistas_tab.nivel_tab).
    fase: posição dentro do tempo (0 a 1), já descontado o desvio do instrumento; dur: segundos do tempo;
    meio: 0.5, ou 0.667 em música com suingue (aí o contratempo atrasado vale como colcheia).
    Batida fora de qualquer grade fica no Difícil."""
    tol = min(0.10, 0.05 / dur)
    grades = GRADE_RETA if meio == 0.5 else [((0.0,), 1.0), ((meio,), 1 / 2)] + GRADE_RETA[2:]
    for posicoes, passo in grades:
        if any(min(abs(fase - p), 1 - abs(fase - p)) <= tol for p in posicoes):
            esp = passo * dur / T.FOLGA
            nivel_grade.fora = 0
            return 0 if esp >= T.FACIL else 1 if esp >= T.MEDIO else 2
    nivel_grade.fora = 1
    return 2


def bateria(nome, pasta, J, medir):
    """Níveis da bateria pela grade e pelo andamento. As peças (pistas) e os momentos não mudam.
    Também do guia de redução de bateria: no Fácil e no Médio o jogo não põe duas peças juntas e ficava com a
    batida mais forte; agora, quando o chimbal cai junto com o bumbo ou a caixa, quem fica é o bumbo ou a
    caixa (o chimbal passa para o Difícil, onde as peças juntas aparecem)."""
    ns = J["notas"][3]
    bt = J["batidas"]
    if len(ns) < 20 or len(bt) < 8:
        print("  bateria: poucas batidas; não mexi.")
        return False
    # compassos do chart feito à mão ficam como estão
    do_chart = set()
    barras = [b for b, p in zip(bt, J["posicoes"]) if p == 1]
    compasso = lambda t: bisect.bisect_right(barras, t) - 1
    if J.get("chart") and (pasta / "notas.auto.json").exists():
        # a bateria foi levada ao ataque depois do chart (alinhar_bateria.py): compara com folga de 45 ms
        auto = json.loads((pasta / "notas.auto.json").read_text(encoding="utf-8"))["notas"][3]
        por_l = {}
        for n in auto:
            por_l.setdefault(n[1], []).append(n[0])
        por_l = {l: np.array(sorted(v)) for l, v in por_l.items()}
        def tem(t, l):
            v = por_l.get(l)
            return v is not None and len(v) and np.min(np.abs(v - t)) <= 0.045
        do_chart = {compasso(n[0]) for n in ns if not tem(n[0], n[1])}
    d = [{"t": n[0], "s": n[3], "l": n[1]} for n in ns]
    P.niveis(d, bt, chimbal=True)      # só para achar o suingue e o desvio da bateria em relação à batida
    meio, desvio = P.niveis.meio, P.niveis.desvio
    med = float(np.median([n[3] for n in ns]))
    antes = [sum(1 for n in ns if n[2] == q) for q in range(3)]
    novo, fora = [], 0
    for n in ns:
        if compasso(n[0]) in do_chart:
            novo.append(n[2])
            continue
        i = bisect.bisect_right(bt, n[0]) - 1
        if 0 <= i < len(bt) - 1:
            dur = bt[i + 1] - bt[i]
            # com e sem o desvio geral: numa música com antecipação rápida antes do tempo (a sextina da caixa
            # em The Ides of March) o desvio sai da conta das notas antecipadas e tirava do lugar a batida
            # que está exatamente no tempo. Fica a grade mais larga das duas.
            fase = (n[0] - bt[i]) / dur
            v = nivel_grade((fase - desvio) % 1, dur, meio)
            f1 = nivel_grade.fora
            if desvio:
                v = min(v, nivel_grade(fase % 1, dur, meio))
                f1 = min(f1, nivel_grade.fora)
            fora += f1
        else:
            v = 1
        if n[1] in (2, 3) and n[3] < 0.9 * med:      # chimbal e condução fracos: fora do Fácil
            v = max(v, 1)
        if len(n) > 6 and n[6] & 1:      # nota fantasma
            v = max(v, 1)
        novo.append(v)
    # chimbal junto com bumbo ou caixa: o chimbal vai para o Difícil
    juntos = T.chimbal_junto(ns, novo, lambda t: compasso(t) in do_chart)
    depois = [novo.count(q) for q in range(3)]
    print(f"  bateria: contratempo em {meio} do tempo, desvio {desvio:+.2f} do tempo; níveis (fácil/médio/difícil) {antes} -> {depois}; "
          f"{juntos} chimbais junto com bumbo ou caixa foram para o Difícil; {fora} batidas fora da grade" + (f"; {len(do_chart)} compassos do chart feito à mão ficaram como estavam" if do_chart else ""))
    if medir:
        return False
    for n, v in zip(ns, novo):
        n[2] = v
    J["chimbal_junto"] = True
    return True


def respiro(ns, bt, pos):
    """Respiro do Fácil nas músicas rápidas (o mesmo AREJAR de pistas_tab.nivel_tab): a nota do tempo que sai
    fica no Médio. ns: notas [t, pista, nível, ...], mudadas ali. Devolve quantas saíram do Fácil."""
    passo = float(np.median(np.diff(bt)))
    saiu = 0
    for n in ns:
        if n[2] != 0:
            continue
        j = bisect.bisect_left(bt, n[0])
        i = min((q for q in (j - 1, j) if 0 <= q < len(bt)), key=lambda q: abs(bt[q] - n[0]))
        if abs(bt[i] - n[0]) <= 0.25 * passo:
            dur = (bt[i + 1] - bt[i]) if i + 1 < len(bt) else passo
            ultimo = i + 1 >= len(pos) or pos[i + 1] == 1
            if (dur < T.AREJAR[1] and pos[i] % 2 == 0) or (T.AREJAR[1] <= dur < T.AREJAR[0] and ultimo and pos[i] >= 4):
                n[2] = 1
                saiu += 1
    return saiu


def niveis_grade(ns, bt, pular=lambda t: False):
    """Nível pela grade e pelo andamento (nivel_grade), medido com e sem o desvio do instrumento; nota fraca
    (menos de 60% da força mediana, nota de passagem) sobe um nível. Devolve a lista de níveis."""
    d = [{"t": n[0], "s": n[3], "l": n[1]} for n in ns]
    P.niveis(d, bt)
    meio, desvio = P.niveis.meio, P.niveis.desvio
    med = float(np.median([n[3] for n in ns]))
    out = []
    for n in ns:
        if pular(n[0]):
            out.append(n[2])
            continue
        i = bisect.bisect_right(bt, n[0]) - 1
        if 0 <= i < len(bt) - 1:
            dur = bt[i + 1] - bt[i]
            fase = (n[0] - bt[i]) / dur
            v = nivel_grade((fase - desvio) % 1, dur, meio)
            if desvio:
                v = min(v, nivel_grade(fase % 1, dur, meio))
        else:
            v = 1
        if n[3] < 0.6 * med:
            v = min(2, v + 1)
        out.append(v)
    return out


def teclado(pasta, J, medir, compasso=None, alturas=None, pular=lambda t: False, voz=False, niveis=None, caudas=None, sint=False):
    """Teclado inteiro (só em música com teclado de verdade): pista pelo desenho (grave à esquerda, compasso
    com as mesmas notas = mesmo desenho), 4 pistas refeitas para o Fácil e o Médio, nível pela grade e pelo
    andamento, e o respiro do Fácil. A altura segue a melodia (a nota mais aguda tocada junto).
    compasso(t): número do compasso (sem isso, pelas batidas); alturas: {índice da nota: altura escrita na
    tablatura}, que vale mais que a ouvida; pular(t): trecho que não muda (compasso do chart feito à mão).
    niveis, caudas: {índice: valor} escritos na tablatura (posição no compasso, duração), que valem mais que
    os achados pelo som.
    voz: música sem teclado, em que o lugar do teclado toca a voz (a faixa teclado.mp3 é a voz separada).
    Aí as notas também ganham cauda (nota longa), porque a voz sustenta.
    sint: o sintetizador (6º instrumento, faixa sintetizador.mp3), com as mesmas regras do teclado; também
    ganha cauda, porque o sintetizador segura as notas.
    Devolve True se gravou em J."""
    ns = J["notas"][5] if sint else J["notas"][2]
    nome = "sintetizador" if sint else "voz" if voz else "teclado"
    if not ns or (not sint and J.get("fontes", {}).get("teclado") != ("vocals" if voz else "piano")):
        return False
    cauda = voz or sint
    bt, pos = J["batidas"], J["posicoes"]
    if compasso is None:
        barras = [b for b, p in zip(bt, pos) if p == 1]
        compasso = lambda t: bisect.bisect_right(barras, t) - 1
    alturas = alturas or {}
    mo, ev = P.basic_pitch(pasta / ("sintetizador.mp3" if sint else "teclado.mp3"), False)
    notas, donos, ouvidas = [], [], []
    for k, n in enumerate(ns):
        if pular(n[0]):
            continue
        escrita = k in alturas
        p = alturas[k] if escrita else altura_teclado(ev, mo, n[0])[0]
        acorde = len(n) > 4 and n[4] >= 0
        d = {"t": n[0], "p": p, "acorde": acorde, "l": n[1], "l2": n[4] if len(n) > 4 else -1, "s": n[3]}
        if p is not None:
            d["m"] = compasso(n[0])
            if acorde:
                d["alt"] = (p, p + 7)
            if not escrita:
                ouvidas.append(d)
        notas.append(d)
        donos.append(n)
    if sum(1 for d in notas if d.get("m") is not None) < 8:
        print(f"  {nome}: quase nenhuma nota com altura reconhecida; não mexi.")
        return False
    P.desfazer_oitavas(ouvidas, "frase")      # a rede erra a oitava; a altura escrita já está certa
    antes = T.medir(notas)
    dobra = T.medir([dict(d, l=min(3, d["l"])) for d in notas])["contorno"]
    T.pistas_tab(notas)
    agora = T.medir(notas)
    T.pistas4(notas)
    print(T.texto_medida(f"d{'a' if voz else 'o'} {nome}", antes, agora))
    print(f"  em 4 pistas (Fácil e Médio): contorno {100 * dobra:.0f}% só dobrando a 5ª pista, {100 * T.medir(notas, 'l4')['contorno']:.0f}% refazendo o desenho; "
          f"altura escrita em {len(alturas)} notas, ouvida em {len(ouvidas)}")
    nv_antes = [sum(1 for n in ns if n[2] == q) for q in range(3)]
    novos = niveis_grade(ns, bt, pular)
    for k, v in (niveis or {}).items():
        novos[k] = v
    copia = [[n[0], n[1], v] for n, v in zip(ns, novos)]
    saiu = respiro(copia, bt, pos)
    novos = [c[2] for c in copia]
    print(f"  níveis d{'a' if voz else 'o'} {nome} (fácil/médio/difícil): {nv_antes} -> {[novos.count(q) for q in range(3)]} ({saiu} saíram do Fácil pelo respiro)")
    if cauda:      # cauda: quanto a nota soa no som (o jogo encurta para acabar antes da próxima nota)
        dd = [{"t": n[0]} for n in ns]
        P.duracoes(dd, ev)
        for k, d in (caudas or {}).items():
            dd[k]["d"] = d
        P.sustentar(dd)
        caudas = [x["d"] for x in dd]
        print(f"  notas longas d{'a' if voz else 'o'} {nome}: {sum(1 for c in caudas if c > 0)} de {len(ns)}")
    if medir:
        return False
    for d, n in zip(notas, donos):
        n[1] = d["l"]
        while len(n) < 7:      # [t, pista, nível, força, 2ª pista, duração, efeitos, pista no Fácil e no Médio]
            n.append(-1 if len(n) == 4 else 0.0 if len(n) == 5 else 0)
        n[4] = d["l2"]
        n[7:] = [d["l4"]]
    for n, v in zip(ns, novos):
        n[2] = v
    if cauda:
        for n, c in zip(ns, caudas):
            n[5] = c
    return True


def main():
    medir = "--medir" in sys.argv
    so = sys.argv[sys.argv.index("--so") + 1] if "--so" in sys.argv else None
    nomes = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--") and sys.argv[i - 1] != "--so"]
    for nome in nomes:
        pasta = P.MUSICAS / nome
        J = json.loads((pasta / "notas.json").read_text(encoding="utf-8"))
        if J.get("tablatura", {}).get("baixo"):
            print(f"{nome}: tem tablatura alinhada; use aplicar_tab.py e aplicar_tab_banda.py.")
            continue
        bt, pos = J["batidas"], J["posicoes"]
        barras = [b for b, p in zip(bt, pos) if p == 1]
        if len(barras) < 4:
            print(f"{nome}: sem compassos marcados; não mexi.")
            continue
        passo = float(np.median(np.diff(bt)))
        auto = json.loads((pasta / "notas.auto.json").read_text(encoding="utf-8"))["notas"] if J.get("chart") and (pasta / "notas.auto.json").exists() else None
        # Para achar os compassos do chart feito à mão compara o automático com as notas de ANTES destas
        # ferramentas (elas mudam as pistas, e aí todo compasso pareceria do chart).
        ref = J
        if auto is not None and (pasta / "notas.antes-pistas-tab.json").exists():
            ref = json.loads((pasta / "notas.antes-pistas-tab.json").read_text(encoding="utf-8"))
        feitas = []
        print(f"{nome}: {len(barras)} compassos pelas batidas, tempo de {passo:.2f} s ({60 / passo:.0f} bpm)")
        if so in (None, "bateria") and bateria(nome, pasta, J, medir):
            feitas.append("bateria")
        if so in (None, "teclado"):
            pula = lambda t: False
            if auto is not None and "keys" in J.get("chart", {}):      # compasso do chart feito à mão: fica como está
                b0 = [b for b, p in zip(bt, pos) if p == 1]
                cp = lambda t: bisect.bisect_right(b0, t) - 1
                iguais = {(round(n[0], 3), n[1]) for n in auto[2]}
                ch = {cp(n[0]) for n in ref["notas"][2] if (round(n[0], 3), n[1]) not in iguais}
                pula = lambda t: cp(t) in ch
            voz = J.get("fontes", {}).get("teclado") == "vocals"
            if teclado(pasta, J, medir, pular=pula, voz=voz):
                feitas.append("voz" if voz else "teclado")
        if so in (None, "sintetizador") and len(J["notas"]) > 5 and teclado(pasta, J, medir, sint=True):
            feitas.append("sintetizador")
        for k, parte, arq, grave, oitavas in PARTES:
            if so is not None and so != parte:
                continue
            ns = J["notas"][k]
            if not ns or (k == 2 and J.get("fontes", {}).get("teclado") != "piano"):
                continue
            compasso = lambda t: bisect.bisect_right(barras, t) - 1
            # compasso que veio do chart feito à mão: alguma nota dele não é igual à automática
            do_chart = set()
            if auto is not None:
                iguais = {(round(n[0], 3), n[1]) for n in auto[k]}
                do_chart = {compasso(n[0]) for n in ref["notas"][k] if (round(n[0], 3), n[1]) not in iguais}
            mo, ev = P.basic_pitch(pasta / arq, grave)
            notas, donos = [], []
            for n in ns:
                if compasso(n[0]) in do_chart:
                    continue
                p, _ = P.altura_em(ev, mo, n[0], grave)
                acorde = len(n) > 4 and n[4] >= 0
                d = {"t": n[0], "p": p, "acorde": acorde, "l": n[1], "l2": n[4] if len(n) > 4 else -1}
                if p is not None:
                    d["m"] = compasso(n[0])
                    if acorde:
                        d["alt"] = (p, p + 7)      # o acorde do detector é o de duas notas: duas pistas vizinhas
                notas.append(d)
                donos.append(n)
            com = [d for d in notas if d.get("m") is not None]
            if len(com) < 8:
                print(f"  {parte}: quase nenhuma nota com altura reconhecida; não mexi.")
                continue
            P.desfazer_oitavas(com, oitavas)      # a rede erra a oitava de parte das notas
            antes = T.medir(notas)
            dobra = T.medir([dict(d, l=min(3, d["l"])) for d in notas])["contorno"]
            T.pistas_tab(notas)
            agora = T.medir(notas)
            T.pistas4(notas)
            print(T.texto_medida(f"{'do' if k != 0 else 'da'} {parte}", antes, agora))
            print(f"  em 4 pistas (Fácil e Médio): contorno {100 * dobra:.0f}% só dobrando a 5ª pista, {100 * T.medir(notas, 'l4')['contorno']:.0f}% refazendo o desenho"
                  + (f"; {len(do_chart)} compassos do chart feito à mão ficaram como estavam" if do_chart else ""))
            # respiro do Fácil: a nota do tempo que sai fica no Médio
            saiu = respiro(donos, bt, pos)
            if saiu:
                print(f"  respiro do Fácil: {saiu} notas passaram para o Médio")
            if not medir:
                for d, n in zip(notas, donos):
                    n[1] = d["l"]
                    while len(n) < 7:      # [t, pista, nível, força, 2ª pista, duração, efeitos, pista no Fácil e no Médio]
                        n.append(-1 if len(n) == 4 else 0.0 if len(n) == 5 else 0)
                    n[4] = d["l2"]
                    n[7:] = [d["l4"]]
                feitas.append(parte)
        if not medir and feitas:
            if not (pasta / "notas.antes-pistas-tab.json").exists():
                shutil.copy(pasta / "notas.json", pasta / "notas.antes-pistas-tab.json")
            J["pistas_som"] = sorted(set(J.get("pistas_som", [])) | set(feitas))
            (pasta / "notas.json").write_text(json.dumps(J, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            print(f"  gravado: pistas pelo som em {', '.join(feitas)}")


if __name__ == "__main__":
    main()
