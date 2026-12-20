"""Preenche os vazios da guitarra com a parte de outro instrumento da banda, como o Guitar Hero fazia.

Quando a guitarra da música se cala por VAZIO segundos ou mais, quem toca guitarra pega a parte de outro
instrumento. A fonte, da melhor para a pior:
  1. tablatura: o riff do piano, o solo de órgão, as cordas etc. escritos na tablatura (só nas músicas em que o
     baixo veio da tablatura, porque é ele que alinha a tablatura com a gravação). Cada vazio fica com um
     instrumento só (o que tem mais notas escritas nele, com preferência para o solo). As notas são levadas ao
     ataque no som e ganham pista e nível pelas mesmas regras da guitarra (pistas_tab.py).
  2. piano: nas músicas com piano de verdade, as notas do teclado que o jogo já tem (mesma pista e mesmo nível).
  3. outros instrumentos: com --outros <other.wav> (a faixa "outros" do Demucs, que o preparo não guarda), as
     notas achadas nela pelo Basic Pitch, com pista e nível pelas mesmas regras. --vozes <vocals.wav> diz onde há
     canto (sem ela, todo trecho conta como cantado). Frase cujas alturas não soam na faixa do jogo (menos de
     1,4 vez o acaso) fica de fora: é ruído, ou um instrumento que o jogador não ouviria.

O som: no jogo, a faixa teclado.mp3 abaixa quando o jogador erra. Nas músicas sem piano ela tem a voz e os outros
instrumentos juntos; por isso cada trecho diz se tem canto (aí o erro só abaixa um pouco, sem sumir com a voz).
O resultado fica em "emprestadas", no notas.json: trechos [início, fim, tem canto, nome] e notas no mesmo formato
das outras. As notas da guitarra não mudam. Rode de novo se a guitarra for refeita.

Uso:  .venv/bin/python ferramentas/emprestar_banda.py <pasta-da-musica> [--medir] [--outros other.wav [--vozes vocals.wav]]
"""
import conferir_notas  # noqa: F401 — confere o notas.json quando a ferramenta termina (veja conferir_notas.py)
import bisect
import json
import sys
import warnings

warnings.filterwarnings("ignore")
import aplicar_tab_banda as B
import pistas_som as PS
from aplicar_tab_banda import A, P, T, librosa, np

VAZIO, RESPIRO, MINIMO = 4.0, 0.6, 4      # s sem guitarra; s livres antes e depois dela; notas para valer o trecho
SILENCIO = 3.0      # s sem nota emprestada: o trecho acaba ali
TIPOS = ("piano", "organ", "keyboard", "clav", "rhodes", "synth", "sax", "horn", "string", "brass", "flute", "harmonica")
ROTULOS = (("organ", "Órgão"), ("piano", "Piano"), ("rhodes", "Piano"), ("sax", "Sax"), ("horn", "Metais"), ("brass", "Metais"), ("string", "Cordas"),
           ("flute", "Flauta"), ("harmonica", "Gaita"), ("clav", "Teclado"), ("key", "Teclado"), ("synth", "Sintetizador"))


def arg(nome):
    return sys.argv[sys.argv.index(nome) + 1] if nome in sys.argv else None


def achar_vazios(J):
    """Trechos de VAZIO segundos ou mais sem guitarra (com RESPIRO antes e depois dela)."""
    vazios, fim = [], 0.0
    for a, d in sorted((n[0], n[5] if len(n) > 5 else 0) for n in J["notas"][0]) + [(J["duracao"], 0)]:
        if a - fim >= VAZIO:
            vazios.append((fim + RESPIRO if fim else 0.0, a - RESPIRO))
        fim = max(fim, a + d)
    return vazios


def frases(ns, t=lambda n: n["t"]):
    """Corta em frases nos silêncios de SILENCIO segundos; frase com menos de MINIMO notas não entra."""
    out = [[ns[0]]] if ns else []
    for n in ns[1:]:
        if t(n) - t(out[-1][-1]) > SILENCIO:
            out.append([])
        out[-1].append(n)
    return [f for f in out if len(f) >= MINIMO]


class Tablatura:
    """As faixas de outros instrumentos da tablatura, já no tempo da gravação."""

    def __init__(self, nome, pasta, J):
        tab = B.carregar(nome, J["tablatura"].get("arquivo", "songsterr.json"))
        fb = next(t["i"] for t in tab["tracks"] if not t["perc"] and "bass" in (t["instrument"] + t["name"]).lower())
        ms_b = tab["tracks"][fb]["measures"]
        n_ms = len(ms_b)
        # o mesmo alinhamento do baixo (aplicar_tab_banda.py)
        fx = P.Faixa(librosa.load(str(pasta / "baixo.mp3"), sr=P.SR, mono=True)[0])
        env = A.curva_ataques(fx)[0]
        pc = A.mapa_alturas(pasta / "baixo.mp3")
        notas = A.alinhar(tab, fb, pc, env, J["batidas"])[0]
        pts, desloca = A.alinhar.pts, A.alinhar.desloca
        Ds = A.ajuste_local(notas, env, pc, n_ms)
        S0 = A.notas_tab(tab, fb, pts)[1]
        Sal = [s + desloca(s) for s in S0]
        seg = T.seg_semibreve(Sal, [m["len"] for m in ms_b])

        def tempo(i, frac):
            t = S0[i] + frac * (S0[i + 1] - S0[i])
            return t + desloca(t) + Ds[i]

        def ler(faixa):
            out = []
            for i, m in enumerate(faixa["measures"][:n_ms]):
                for b in m["beats"] if m["len"] else []:
                    alt = [x for x in b["n"] if x is not None]
                    d = b["d"] / m["len"] * (Sal[i + 1] - Sal[i])
                    if b["tie"] and out:
                        out[-1]["d"] += d
                    elif not b["tie"] and not b["dead"] and alt:
                        out.append({"t": tempo(i, b["p"] / m["len"]), "p": float(max(alt)), "acorde": len({x % 12 for x in alt}) >= 2,
                                    "fx": 0, "m": i, "d": d, "pos": b.get("p0", b["p"]), "sg": m.get("sg"), "alt": tuple(alt), "seg": seg[i]})
            return [n for n in out if 0.3 <= n["t"] < J["duracao"]]

        self.faixas = []
        for t in tab["tracks"]:
            tx = (t["instrument"] + " " + t["name"]).lower()
            if not t["perc"] and any(x in tx for x in TIPOS) and not any(x in tx for x in ("vocal", "voice", "guitar", "bass", "(lh)")):
                self.faixas.append((t["name"] or t["instrument"], t["instrument"], ler(t)))
        self.canto = [n["t"] for t in tab["tracks"] if any(x in t["name"].lower() for x in ("vocal", "voice")) for n in ler(t)]


def rotulo(*textos):
    tx = " ".join(textos).lower()
    return next((v for x, v in ROTULOS if x in tx), "Outro instrumento")


def main():
    nome = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--") and sys.argv[i - 1] not in ("--outros", "--vozes")][0]
    medir = "--medir" in sys.argv
    pasta = P.MUSICAS / nome
    J = json.loads((pasta / "notas.json").read_text(encoding="utf-8"))
    vazios = achar_vazios(J)
    tab = Tablatura(nome, pasta, J) if J.get("tablatura", {}).get("baixo") else None
    piano = J.get("fontes", {}).get("teclado") == "piano"
    outros = arg("--outros")
    # Onde há canto: pela voz escrita, pela faixa de voz separada, ou (sem nenhuma das duas) em todo lugar.
    voz_t = None
    if arg("--vozes"):
        y = librosa.load(arg("--vozes"), sr=P.SR, mono=True)[0]
        r = librosa.feature.rms(y=y, hop_length=P.HOP)[0]
        voz_t = np.arange(len(r))[r > 0.15 * np.percentile(r, 95)] * P.HOP / P.SR

    def cantado(a, b):
        if piano:
            return False      # com piano de verdade, a voz não está na faixa do teclado
        if tab and tab.canto:
            return sum(1 for c in tab.canto if a <= c <= b) >= 3
        if voz_t is not None:
            return np.mean((voz_t >= a) & (voz_t <= b)) * len(voz_t) * P.HOP / P.SR >= 0.25 * (b - a)
        return True

    pct = A.mapa_alturas(pasta / "teclado.mp3")
    q = P.Faixa(librosa.load(str(pasta / "teclado.mp3"), sr=P.SR, mono=True)[0])
    ta, fa = P.ataques_fluxo(q, None, 0.1)
    ta = np.array(P.no_ataque(q.y, ta, 80, 8000))

    def soa(ns):
        """Quanto as alturas soam na faixa do teclado, e quanto soariam por acaso (as mesmas, transpostas)."""
        k = np.clip(np.round((np.array([n["t"] for n in ns]) + 0.08) * P.FPS_BP).astype(int), 0, len(pct) - 1)
        alt = [n.get("alt") or (n["p"],) for n in ns]
        v = lambda d: float(np.mean([pct[i, [(int(a) + d) % 12 for a in al]].mean() for i, al in zip(k, alt)]))
        return v(0), float(np.mean([v(d) for d in (1, 4, 6, 8, 11)]))

    ouvidas = []
    if outros:
        print("  transcrevendo os outros instrumentos (Basic Pitch)…")
        ouvidas = P.notas_teclado(outros, P.Faixa(librosa.load(outros, sr=P.SR, mono=True)[0]))
        barras = [b for b, p in zip(J["batidas"], J["posicoes"]) if p == 1]
        for n in ouvidas:
            n["m"] = bisect.bisect_right(barras, n["t"]) - 1
            n["acorde"] = False

    grupos, prontas = [], []      # grupos: (nome, notas em dicionário) que ainda ganham pista e nível; prontas: notas do jogo
    trechos = []
    for a, b in vazios:
        escolha = None
        if tab:
            dentro = [(nm, ins, [n for n in ns if a <= n["t"] <= b]) for nm, ins, ns in tab.faixas]
            dentro = [x for x in dentro if len(x[2]) >= MINIMO]
            if dentro:
                # o solo (notas soltas) ganha do acompanhamento (acordes)
                nm, ins, ns = max(dentro, key=lambda x: len(x[2]) * (2 if np.mean([n["acorde"] for n in x[2]]) < 0.3 else 1))
                escolha = ("tablatura", nm, ins, ns)
        if not escolha and piano:
            ns = [n for n in J["notas"][2] if a <= n[0] <= b]
            if len(ns) >= MINIMO:
                escolha = ("piano", "Piano", "piano", ns)
        if not escolha and ouvidas:
            ns = [n for n in ouvidas if a <= n["t"] <= b]
            if len(ns) >= MINIMO:
                escolha = ("som", "Outro instrumento", "", ns)
        if not escolha:
            print(f"  {a:6.1f}-{b:5.1f}: nada para emprestar")
            continue
        fonte, nm, ins, ns = escolha
        for f in frases(ns, (lambda n: n[0]) if fonte == "piano" else (lambda n: n["t"])):
            if fonte == "piano":
                ini, fim_t = f[0][0], min(b, f[-1][0] + max(0.5, f[-1][5] if len(f[-1]) > 5 else 0))
                prontas += [list(n) for n in f]
                info = ""
            else:
                ng = [[n["t"], n["p"], n.get("d", 0.0), n["m"]] for n in f]
                ach = A.encaixar(ng, ta, np.array(fa))
                v, acaso = soa(f)
                if fonte == "som" and v < 1.4 * acaso:
                    print(f"  {f[0]['t']:6.1f}-{f[-1]['t']:5.1f}: as notas achadas não soam na faixa do jogo (altura {v:.2f}, acaso {acaso:.2f}); ficou de fora")
                    continue
                f = [dict(n, t=g[4], s=g[5] if fonte == "tablatura" else n["s"]) for n, g in zip(f, ng)]
                ini, fim_t = f[0]["t"], min(b, f[-1]["t"] + max(0.5, f[-1].get("d", 0)))
                grupos.append((nm, f))
                info = f"; altura no som {v:.2f} (acaso {acaso:.2f}); {100 * ach.mean():.0f}% com ataque"
            c = cantado(ini, fim_t)
            nome_t = rotulo(nm, ins) if fonte == "tablatura" else nm
            trechos.append([round(ini, 3), round(fim_t, 3), int(c), nome_t, nm])
            print(f"  {ini:6.1f}-{fim_t:5.1f}: {fonte:10s} {nm[:30]:30s} {len(f):3d} notas{info}{'; com canto' if c else ''}")
    if not trechos:
        print(f"{nome}: nenhum vazio tem o que emprestar.")
        return
    total = sum(t[1] - t[0] for t in trechos)
    if medir:
        print(f"{nome}: {len(trechos)} trechos, {total:.0f} s (só medindo; nada gravado)")
        return
    saida = prontas[:]
    # pistas por instrumento: cada um tem a sua extensão, e o riff repetido fica sempre igual
    for nm in dict.fromkeys(g[0] for g in grupos):
        ns = sorted((n for g in grupos if g[0] == nm for n in g[1]), key=lambda n: n["t"])
        T.pistas_tab(ns)
        T.pistas4(ns)
        if all("pos" in n for n in ns):
            nv = [T.nivel_tab(n["pos"], n["sg"], n["seg"]) for n in ns]
        else:
            nv = PS.niveis_grade([[n["t"], n["l"], 1, n["s"]] for n in ns], J["batidas"])
        for n, v in zip(ns, nv):
            n["n"] = v
        P.sustentar(ns)
        saida += [[round(n["t"], 3), n["l"], n["n"], round(n["s"], 3), n["l2"], round(n.get("d", 0.0), 3), 0, n["l4"]] for n in ns]
    saida.sort(key=lambda n: n[0])
    limpa = []
    for n in saida:
        if not limpa or n[0] - limpa[-1][0] >= 0.04:
            limpa.append(n)
    # solo: instrumento da tablatura com notas soltas e muitas notas
    for t in trechos:
        ns = [n for g in grupos if g[0] == t[4] for n in g[1]]
        if t[3] not in ("Outro instrumento", "Piano") and ns and np.mean([n["acorde"] for n in ns]) < 0.3 and len(ns) >= 20:
            t[3] = "Solo de " + t[3].lower()
    J["emprestadas"] = {"trechos": [t[:4] for t in trechos], "notas": limpa}
    J.pop("emprestar", None)
    (pasta / "notas.json").write_text(json.dumps(J, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{nome}: {len(limpa)} notas emprestadas em {len(trechos)} trechos, {total:.0f} s")
    import depois_classico      # as notas emprestadas saem sem os campos do estilo clássico: refaz
    depois_classico.refazer(nome)


if __name__ == "__main__":
    main()
