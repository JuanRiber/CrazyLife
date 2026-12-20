"""Pistas e níveis tirados da tablatura (guitarra, baixo e teclado), usados por aplicar_tab.py e
aplicar_tab_banda.py.

Pista. A regra antiga decidia a pista por frase do som: o mesmo riff podia cair em pistas diferentes cada
vez que voltava, porque a frase era cortada em outro ponto. Agora a pista depende só do que está escrito no
compasso da tablatura:
  - cada altura tem um lugar ideal entre a pista 0 e a 4, fixo na música inteira: grave à esquerda, agudo à
    direita (metade pela altura em si, metade por quanto a nota é tocada, para a música usar as cinco pistas);
  - dentro do compasso, nota mais aguda fica sempre mais à direita e a mesma nota fica sempre na mesma pista;
    com até 5 alturas diferentes cada uma tem a sua pista, com mais do que isso as vizinhas dividem;
  - salto grande (quinta ou mais) pula pelo menos uma pista quando cabe;
  - compassos iguais na tablatura dão pistas iguais: o riff que volta é o mesmo desenho.
Acorde: a pista é a da nota mais grave. Acorde de duas notas (o de quinta do rock) ocupa duas pistas vizinhas;
acorde cheio (três notas diferentes ou mais) ocupa duas pistas com uma de espaço.

Nível. Vem da posição escrita no compasso e do andamento real da gravação: a nota entra no nível em que a
grade dela (semínima, colcheia, tercina, semicolcheia) tem pelo menos o espaço mínimo do jogo entre duas
notas. A 120 bpm: tempo no Fácil, contratempo no Médio, semicolcheia no Difícil. Numa balada a 61 bpm a
colcheia já cabe no Fácil; a 164 bpm o Fácil fica só com os tempos.
"""
import conferir_notas  # noqa: F401 — confere o notas.json quando a ferramenta termina (veja conferir_notas.py)
from itertools import combinations

import numpy as np

PISTAS = 5
FACIL, MEDIO = 0.36, 0.18      # s: menor espaço entre notas no Fácil e no Médio (os mesmos do jogo)
EMENDA = (3.0, 2.0, 1.5)      # custo na passagem entre compassos: pista invertida, mesma nota em outra pista, notas diferentes juntas
CORRER = True      # em compasso com mais de 5 alturas, a pista acompanha a subida e a descida da melodia
PESO_USO = 0.7     # no lugar ideal de cada altura: quanto pesa o uso (quanto é tocada) contra a altura em si
AREJAR = (0.5, 0.4)      # s por tempo: abaixo do primeiro o Fácil perde o último tempo do compasso; abaixo do segundo, fica com os tempos 1 e 3
SALTO = 0.6        # custo de um salto de 3 pistas ou mais entre notas a menos de 0,2 s (de 4 pistas, o dobro)
FOLGA = 0.93       # o andamento oscila: a grade que fica até 7% abaixo do espaço mínimo ainda vale
GRADES = (1 / 4, 1 / 6, 1 / 8, 1 / 12, 1 / 16, 1 / 24, 1 / 32, 1 / 48)      # frações da semibreve


def marcar_compassos(tab):
    """Guarda em cada compasso a fórmula que vale nele (a tablatura só escreve onde muda). Tem de rodar antes
    de desdobrar as repetições."""
    for t in tab["tracks"]:
        sig = [4, 4]
        for m in t["measures"]:
            if m.get("sig"):
                sig = m["sig"]
            m["sg"] = sig


def guardar_posicoes(tab):
    """Guarda a posição escrita de cada nota (antes do suingue, que atrasa o contratempo)."""
    for t in tab["tracks"]:
        for m in t["measures"]:
            for b in m["beats"]:
                b.setdefault("p0", b["p"])


def passo_grade(p0, sig):
    """Tamanho (em fração da semibreve) da grade mais larga em que a posição cai."""
    num, den = (sig or [4, 4])[:2]
    grades = GRADES
    if den == 8 and num % 3 == 0 and num > 3:      # compasso composto (6/8, 12/8): o tempo é a semínima pontuada
        grades = (3 / 8, 1 / 8, 1 / 16, 1 / 24, 1 / 32, 1 / 48)
    for g in grades:
        q = p0 / g
        if abs(q - round(q)) < 0.02:
            return g
    return 1 / 64


def nivel_tab(p0, sig, seg_semibreve, fantasma=False, arejar=True):
    """0 fácil, 1 médio, 2 difícil: pelo espaço, em segundos, da grade em que a nota cai.
    arejar: nas músicas rápidas o Fácil não fica com todos os tempos (os guias de quem faz chart para Guitar
    Hero e Rock Band pedem pausas no Fácil, não uma nota por tempo sem parar): com o tempo abaixo de 0,5 s
    (mais de 120 bpm) o último tempo do compasso vira respiro; abaixo de 0,4 s (mais de 150 bpm) ficam só os
    tempos 1 e 3. O que sai do Fácil continua no Médio."""
    g = passo_grade(p0, sig)
    esp = g * seg_semibreve / FOLGA
    n = 0 if esp >= FACIL else 1 if esp >= MEDIO else 2
    if arejar and n == 0:
        num, den = (sig or [4, 4])[:2]
        composto = den == 8 and num % 3 == 0 and num > 3
        tempo = 3 / 8 if composto else 1 / den
        q = p0 / tempo
        if abs(q - round(q)) < 0.02:
            k, tempos, dur = int(round(q)), (num // 3 if composto else num), tempo * seg_semibreve
            if dur < AREJAR[1]:
                n = 1 if k % 2 else 0
            elif dur < AREJAR[0] and tempos >= 4 and k == tempos - 1:
                n = 1
    return min(2, n + 1) if fantasma else n


def aliviar_solo(ns, minimo=8, cheio=1.25):
    """FORA DE USO desde 19/12/2026: o jogo agora limita os toques por segundo de cada nível em toda a música
    (limitar, no index.html), não só nos solos. Fica aqui para comparar.
    Médio mais leve nos solos (o Guitar Hero faz assim): num compasso de solo (pelo menos `minimo` notas,
    quase todas soltas) em que o Médio teria mais de `cheio` notas por tempo, a colcheia fora do tempo que vem
    logo depois de outra nota do Médio passa para o Difícil. Fica a nota de cada tempo e a colcheia que vem
    depois de uma pausa (a síncope continua). Fácil não muda. Ataques a mais (sem compasso) que caem dentro de
    um compasso aliviado também saem do Médio. Devolve quantas notas saíram do Médio."""
    por_m = {}
    for n in ns:
        if n.get("m") is not None:
            por_m.setdefault(n["m"], []).append(n)
    saiu, faixas = 0, []
    for m, g in por_m.items():
        if len(g) < minimo or np.mean([bool(n.get("acorde")) for n in g]) >= 0.25:
            continue
        num, den = (g[0].get("sg") or [4, 4])[:2]
        composto = den == 8 and num % 3 == 0 and num > 3
        tempo = 3 / 8 if composto else 1 / den
        tempos = num // 3 if composto else num
        med = sorted((n for n in g if n["n"] <= 1), key=lambda n: n["t"])
        if len(med) <= cheio * tempos:
            continue
        bat = tempo * g[0]["seg"]
        ant = None
        for n in med:
            q = n["pos"] / tempo
            if n["n"] == 1 and abs(q - round(q)) >= 0.02 and ant is not None and n["t"] - ant <= 0.5 * bat * 1.1:
                n["n"] = 2
                saiu += 1
                continue
            ant = n["t"]
        faixas.append((min(n["t"] for n in g) - 0.02, max(n["t"] for n in g) + 0.02))
    for n in ns:
        if n.get("m") is None and n["n"] == 1 and any(a <= n["t"] <= b for a, b in faixas):
            n["n"] = 2
            saiu += 1
    return saiu


def seg_semibreve(S, comprimentos):
    """Segundos por semibreve em cada compasso, pela mediana dos vizinhos: sem isso, numa música perto do
    limite, o mesmo riff mudava de nível de um compasso para o outro."""
    n = min(len(S) - 1, len(comprimentos))
    bruto = np.array([(S[i + 1] - S[i]) / (comprimentos[i] or 1.0) for i in range(n)])
    return [float(np.median(bruto[max(0, i - 4):i + 5])) for i in range(n)]


def lugar_ideal(alturas):
    """Para cada altura tocada, o lugar ideal (0 a 4, com fração) na música inteira."""
    ps = np.array([int(round(p)) for p in alturas])
    D, cont = np.unique(ps, return_counts=True)
    if len(D) == 1:
        return {int(D[0]): (PISTAS - 1) / 2}
    lo, hi = np.percentile(ps, 3), np.percentile(ps, 97)
    lin = np.clip((D - lo) / max(hi - lo, 1e-9), 0, 1)
    acum = (np.cumsum(cont) - cont / 2) / cont.sum()
    return {int(p): float((PISTAS - 1) * ((1 - PESO_USO) * a + PESO_USO * b)) for p, a, b in zip(D, lin, acum)}


def candidatos(D, peso, larg, ideal, rapidos=()):
    """Jeitos de pôr as alturas do compasso nas pistas, cada um com o seu custo (distância do lugar ideal,
    por nota). D em ordem crescente; peso = quantas vezes cada altura aparece; larg = quantas pistas a mais
    o acorde daquela altura ocupa (0 se é nota solta)."""
    D = list(D)
    alvo = [ideal[p] for p in D]
    tot = float(sum(peso))
    cabe = lambda c: all(l + g <= PISTAS - 1 for l, g in zip(c, larg))
    # salto largo em nota rápida: os guias de chart mandam evitar ir de uma ponta à outra sem tempo para a mão
    salto = lambda c: sum(v * SALTO * (abs(c[a] - c[b]) - 2) for a, b, v in rapidos if abs(c[a] - c[b]) >= 3)
    out = []
    if len(D) <= PISTAS:
        combos = list(combinations(range(PISTAS), len(D)))
        combos = [c for c in combos if cabe(c)] or combos
        for c in combos:
            custo = sum(w * (l - a) ** 2 for l, a, w in zip(c, alvo, peso))
            for k in range(1, len(D)):      # salto de quinta ou mais: pelo menos uma pista de espaço
                if D[k] - D[k - 1] >= 7 and c[k] - c[k - 1] < 2:
                    custo += 0.4 * min(peso[k], peso[k - 1])
            out.append(((custo + salto(c)) / tot, c))
        return sorted(out)
    # mais de 5 alturas: pistas que não descem; vizinhas dividem a pista, de preferência as menos tocadas
    def custo_de(c):
        return (sum(w * (l - a) ** 2 for l, a, w in zip(c, alvo, peso))
                + sum(0.6 * min(peso[k], peso[k - 1]) for k in range(1, len(D)) if c[k] == c[k - 1]) + salto(c)) / tot
    vistos = set()
    for desl in (0.0, -0.75, 0.75):
        INF = 1e18
        custo = [[INF] * PISTAS for _ in D]
        veio = [[0] * PISTAS for _ in D]
        for l in range(PISTAS):
            custo[0][l] = peso[0] * (l - alvo[0] - desl) ** 2
        for k in range(1, len(D)):
            for l in range(PISTAS):
                for a in range(l + 1):
                    c = custo[k - 1][a] + peso[k] * (l - alvo[k] - desl) ** 2 + (0.6 * min(peso[k], peso[k - 1]) if a == l else 0.0)
                    if c < custo[k][l]:
                        custo[k][l], veio[k][l] = c, a
        pistas = [min(range(PISTAS), key=lambda l: custo[-1][l])]
        for k in range(len(D) - 1, 0, -1):
            pistas.append(veio[k][pistas[-1]])
        vistos.add(tuple(pistas[::-1]))
    lo, hi = D[0], D[-1]      # e o jeito simples: a frase espalhada por igual nas cinco pistas
    vistos.add(tuple(int(min(PISTAS - 1, (p - lo) / (hi - lo + 1) * PISTAS)) for p in D))
    for c in vistos:
        # a frase aproveita a largura: a mais grave e a mais aguda a pelo menos 3 pistas uma da outra
        out.append((custo_de(c) + (0.0 if c[-1] - c[0] >= 3 else 1.0), c))
    return sorted(out)


def emenda(la, lb, a, b):
    """Custo da passagem de um compasso para o outro: a pista tem de andar junto com a altura."""
    dp, dl = (b > a) - (b < a), (lb > la) - (lb < la)
    if dp == dl:
        return 0.0
    return EMENDA[0] if dp * dl < 0 else EMENDA[1] if dp == 0 else EMENDA[2]


def pistas_tab(notas):
    """Dá pista (l) e segunda pista do acorde (l2) às notas que vieram da tablatura (têm "m", o compasso, e
    opcionalmente "alt", as alturas do acorde). As outras (ataque do som que a tablatura não explica) ficam
    com a pista da nota da tablatura mais próxima no tempo.
    Compassos com o mesmo conteúdo usam sempre o mesmo desenho. Entre os desenhos possíveis de cada conteúdo,
    fica o que está perto do lugar ideal das notas e emenda bem com os compassos vizinhos, somando todas as
    vezes em que aquele conteúdo aparece na música."""
    da_tab = [n for n in notas if n.get("m") is not None]
    if not da_tab:
        return False
    ideal = lugar_ideal([n["p"] for n in da_tab])

    def largura(n):
        classes = len({int(a) % 12 for a in (n.get("alt") or [])})
        return (2 if classes >= 3 else 1) if n.get("acorde") and classes >= 2 else 0

    por = {}
    for n in da_tab:
        por.setdefault(n["m"], []).append(n)
    segs = [n["seg"] for n in da_tab if n.get("seg")]
    seg_med = float(np.median(segs)) if segs else 0.0
    ordem = sorted(por, key=lambda m: por[m][0]["t"])
    chave_de, cands, vezes = {}, {}, {}
    for m in ordem:
        ns = por[m]
        ps = [int(round(n["p"])) for n in ns]
        D = sorted(set(ps))
        peso = tuple(ps.count(p) for p in D)
        larg = tuple(max(largura(n) for n, p in zip(ns, ps) if p == d) for d in D)
        rap = {}
        for a, b in zip(ns, ns[1:]):
            # pelo tempo escrito (com o andamento mediano da música), para compassos iguais darem a mesma conta
            if (((b["pos"] - a["pos"]) * seg_med) if seg_med and "pos" in a and "pos" in b else (b["t"] - a["t"])) < 0.2:
                par = tuple(sorted((D.index(int(round(a["p"]))), D.index(int(round(b["p"]))))))
                if par[0] != par[1]:
                    rap[par] = rap.get(par, 0) + 1
        rap = tuple(sorted((a, b, v) for (a, b), v in rap.items()))
        ch = (tuple(D), peso, larg, rap)
        chave_de[m] = ch
        vezes[ch] = vezes.get(ch, 0) + 1
        if ch not in cands:
            cands[ch] = candidatos(D, peso, larg, ideal, rap)
    # emendas: última nota de um compasso e primeira do seguinte, quando vêm coladas (menos de 1 s)
    emendas = {ch: [] for ch in cands}
    for m1, m2 in zip(ordem, ordem[1:]):
        a, b = por[m1][-1], por[m2][0]
        if b["t"] - a["t"] < 1.0:
            e = (chave_de[m1], int(round(a["p"])), chave_de[m2], int(round(b["p"])))
            emendas[e[0]].append(e)
            if e[2] != e[0]:
                emendas[e[2]].append(e)
    esc = {ch: 0 for ch in cands}
    pista = lambda ch, k, p: cands[ch][k][1][ch[0].index(p)]
    for _ in range(6):
        mudou = False
        for ch in sorted(cands, key=lambda c: -vezes[c]):
            def total(k):
                t = vezes[ch] * cands[ch][k][0]
                for c1, a, c2, b in emendas[ch]:
                    t += emenda(pista(c1, k if c1 == ch else esc[c1], a), pista(c2, k if c2 == ch else esc[c2], b), a, b)
                return t
            k = min(range(len(cands[ch])), key=lambda k: (total(k), k))
            if k != esc[ch]:
                esc[ch], mudou = k, True
        if not mudou:
            break
    for m in ordem:
        ch = chave_de[m]
        ant_p = ant_l = None
        for n in por[m]:
            p = int(round(n["p"]))
            l, larg = pista(ch, esc[ch], p), largura(n)
            # Compasso com mais de 5 alturas (solo, escala): as vizinhas dividem pista, e uma subida podia ficar
            # parada. Aqui a pista anda junto com a melodia: subiu, vai para a direita; desceu, para a esquerda.
            if CORRER and len(ch[0]) > PISTAS and ant_p is not None and not larg:
                if p > ant_p and l <= ant_l:
                    l = min(PISTAS - 1, ant_l + 1)
                elif p < ant_p and l >= ant_l:
                    l = max(0, ant_l - 1)
                elif p == ant_p:
                    l = ant_l
            ant_p, ant_l = p, l
            if larg:
                l = min(l, PISTAS - 1 - larg)
                n["l"], n["l2"] = l, l + larg
            else:
                n["l"], n["l2"] = l, -1
    tt = np.array([n["t"] for n in da_tab])
    for n in notas:
        if n.get("m") is None:
            v = da_tab[int(np.argmin(np.abs(tt - n["t"])))]
            n["l"] = v["l"]
            n["l2"] = (n["l"] + 1 if n["l"] < PISTAS - 1 else n["l"] - 1) if n.get("acorde") else -1
    return True


def pistas4(notas):
    """Pista de cada nota para o Fácil e o Médio, que têm 4 pistas (campo "l4"). Antes o jogo só dobrava a 5ª
    pista em cima da 4ª, e duas notas diferentes viravam a mesma tecla. Aqui o desenho é refeito em 4 pistas
    pela mesma regra (é o que os guias de chart chamam de refazer a frase em vez de cortar), sem acordes."""
    global PISTAS
    copia = [dict(n, acorde=False) for n in notas]
    PISTAS = 4
    try:
        ok = pistas_tab(copia)
    finally:
        PISTAS = 5
    for n, c in zip(notas, copia):
        n["l4"] = c["l"] if ok else min(3, n["l"])
    return ok


def chimbal_junto(ns, niveis=None, pular=lambda t: False):
    """Bateria ([t, peça, nível, ...] em ordem de tempo). No Fácil e no Médio o jogo não mostra duas peças
    juntas e ficava com a batida mais forte, muitas vezes o chimbal. Como pedem os guias de redução de bateria,
    quando o chimbal cai junto (20 ms) com o bumbo ou a caixa de nível igual ou mais fácil, ele passa para o
    Difícil (onde as peças juntas aparecem). niveis: lista de níveis a usar no lugar de n[2] (é mudada ali);
    pular(t): compasso que não deve mudar (o do chart feito à mão). Devolve quantos chimbais mudaram."""
    nv = niveis if niveis is not None else [n[2] for n in ns]
    ts = np.array([n[0] for n in ns])
    juntos = 0
    for k, n in enumerate(ns):
        if n[1] != 2 or nv[k] >= 2 or pular(n[0]):
            continue
        a, b = np.searchsorted(ts, n[0] - 0.02), np.searchsorted(ts, n[0] + 0.02, "right")
        if any(ns[j][1] in (0, 1) and nv[j] <= nv[k] for j in range(a, b) if j != k):
            nv[k] = 2
            juntos += 1
    if niveis is None:
        for n, v in zip(ns, nv):
            n[2] = v
    return juntos


def medir(notas, campo="l"):
    """Quanto as pistas seguem a tablatura (só nas notas que vieram dela):
    contorno = pares de notas seguidas em que a pista sobe, desce ou fica junto com a altura;
    riffs = compassos repetidos na tablatura (mesmas notas nas mesmas posições) com as mesmas pistas."""
    ns = [n for n in notas if n.get("m") is not None]
    certo = total = 0
    tipos = {"invertido": 0, "junto": 0, "separado": 0, "na_barra": 0}
    for a, b in zip(ns, ns[1:]):
        if b["t"] - a["t"] > 1.0:
            continue
        dp, dl = np.sign(round(b["p"]) - round(a["p"])), np.sign(b[campo] - a[campo])
        total += 1
        certo += dp == dl
        if dp != dl:
            tipos["invertido" if dp * dl < 0 else "junto" if dl == 0 else "separado"] += 1
            tipos["na_barra"] += a["m"] != b["m"]
    medir.tipos = tipos
    por = {}
    for n in ns:
        por.setdefault(n["m"], []).append(n)
    vistos, iguais, rep = {}, 0, 0
    for ms in por.values():
        if len(ms) < 2:
            continue
        chave = tuple((round(n.get("pos", 0), 3), int(round(n["p"]))) for n in ms)
        des = tuple((n["l"], n["l2"]) for n in ms)
        if chave in vistos:
            rep += 1
            iguais += des == vistos[chave]
        else:
            vistos[chave] = des
    uso = np.bincount([n["l"] for n in ns], minlength=PISTAS) / max(1, len(ns))
    return {"contorno": certo / max(1, total), "riffs": iguais / max(1, rep), "repetidos": rep,
            "uso": [round(float(u), 2) for u in uso]}


def texto_medida(nome, antes, depois):
    f = lambda m: f"contorno {100 * m['contorno']:.0f}%, riffs repetidos com o mesmo desenho {100 * m['riffs']:.0f}% (de {m['repetidos']}), uso das pistas {m['uso']}"
    return f"  pistas {nome}: antes {f(antes)}\n  pistas {nome}: agora {f(depois)} | erros de contorno {medir.tipos}"


if __name__ == "__main__":
    # Só a regra do chimbal junto com bumbo ou caixa, em músicas já preparadas (não precisa ler o som):
    #   .venv/bin/python ferramentas/pistas_tab.py --chimbal [pasta ...]   (sem pasta: todas)
    # Pula as músicas com chart feito à mão. Guarda o anterior em notas.antes-chimbal.json.
    import json, shutil, sys
    from pathlib import Path
    musicas = Path(__file__).resolve().parent.parent / "musicas"
    if "--chimbal" not in sys.argv:
        raise SystemExit(__doc__)
    nomes = [a for a in sys.argv[1:] if not a.startswith("--")] or sorted(p.name for p in musicas.iterdir() if (p / "notas.json").exists())
    for nome in nomes:
        pasta = musicas / nome
        J = json.loads((pasta / "notas.json").read_text(encoding="utf-8"))
        if J.get("chart") or J.get("chimbal_junto"):
            print(f"{nome[:45]:45s} pulei ({'chart feito à mão' if J.get('chart') else 'já aplicada'})")
            continue
        ns = J["notas"][3]
        antes = [sum(1 for n in ns if n[2] == q) for q in range(3)]
        k = chimbal_junto(ns)
        print(f"{nome[:45]:45s} {k} chimbais para o Difícil; níveis {antes} -> {[sum(1 for n in ns if n[2] == q) for q in range(3)]}")
        if "--medir" in sys.argv:
            continue
        if not (pasta / "notas.antes-chimbal.json").exists():
            shutil.copy(pasta / "notas.json", pasta / "notas.antes-chimbal.json")
        J["chimbal_junto"] = True
        (pasta / "notas.json").write_text(json.dumps(J, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

