"""Baixo automático melhor, para as músicas sem tablatura: escolhe as notas com um modelo treinado nas músicas
em que o baixo veio da tablatura (o gabarito).

O detector do preparar.py decide nota por nota, só com a força do ataque. Aqui cada ataque ouvido na faixa do
baixo (grave até 1 kHz ou estalo de 1 a 5 kHz, com limiar baixo: 96% das notas do gabarito têm um) vira um
candidato com várias medidas, e um modelo (árvores, scikit-learn) diz quais são nota:

- força do grave e do estalo, e o que a rede do Basic Pitch diz naquele momento (começo de nota, nota soando);
- distância do bumbo e da caixa mais próximos (o bumbo vaza na faixa do baixo);
- onde cai na batida (semicolcheia, colcheia) e o volume da faixa ali;
- contexto: se há um ataque no mesmo ponto 2, 4, 8 e 16 batidas antes e depois (o riff que se repete), a força
  em relação aos vizinhos, o espaço até o ataque de antes e o de depois, quantos ataques há em volta.

Medido em 20/12/2026, cada música avaliada com o modelo treinado só nas outras (acerto do começo da nota a até
50 ms, F1): detector de hoje 0,80 de média, modelo 0,84; melhor em 15 das 18 músicas. Sem as medidas de
contexto o modelo não passava do detector de hoje (0,79).

Uso:
  .venv/bin/python ferramentas/baixo_modelo.py --treinar            refaz o gabarito (musicas/baixo_gabarito.npz); uns 20 min
  .venv/bin/python ferramentas/baixo_modelo.py --medir              a tabela acima, música por música
  .venv/bin/python ferramentas/baixo_modelo.py <pasta> [...]        refaz o baixo dessas músicas (só as sem tablatura)
  .venv/bin/python ferramentas/baixo_modelo.py --todas              todas as sem tablatura
O baixo anterior fica em notas.antes-baixo-modelo.json. Depois das notas, as pistas e os níveis são refeitos por
pistas_som.py --so baixo e, no estilo clássico, por depois_classico.py. Música com chart feito à mão fica de fora.
"""
import conferir_notas  # noqa: F401 — confere o notas.json quando a ferramenta termina (veja conferir_notas.py)
import bisect
import json
import shutil
import subprocess
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI / "ferramentas"))
import librosa
import numpy as np
import preparar as P

GABARITO = P.MUSICAS / "baixo_gabarito.npz"      # junto das músicas: vem das tablaturas, fica só neste computador
LIMIAR = 0.5       # probabilidade a partir da qual o candidato vira nota
ESPACO = 0.07      # s: dois candidatos mais perto que isso são a mesma nota (fica o mais provável)
MENOS = 0.7        # se o modelo fica com menos que esta parte das notas de antes, não grava
TOL = 0.05         # s: tolerância do acerto, na medida


def candidatos(pasta, J):
    """Devolve (t, X, extras): os momentos dos candidatos, a tabela de medidas e o que serve para montar as
    notas (força, faixa de som, saída do Basic Pitch)."""
    fx = P.Faixa(librosa.load(str(pasta / "baixo.mp3"), sr=P.SR, mono=True)[0])
    mo, ev = P.basic_pitch(pasta / "baixo.mp3", True)

    def fluxo(fmin, fmax):
        S = librosa.feature.melspectrogram(y=fx.y, sr=P.SR, hop_length=P.HOP, n_mels=128, fmin=fmin, fmax=fmax)
        e = librosa.onset.onset_strength(S=librosa.power_to_db(S, ref=np.max), sr=P.SR, hop_length=P.HOP, lag=2, max_size=3)
        return e / (np.percentile(e, 99) + 1e-9)
    tl, sl = P.picos_curva(fluxo(0, 1000), P.FPS, 0.1, 0.05)
    th, sh = P.picos_curva(fluxo(1000, 5000), P.FPS, 0.15, 0.05)
    tl, th = list(P.no_ataque(fx.y, tl, 30, 1000)), list(P.no_ataque(fx.y, th, 1000, 5000))
    # cada ataque do grave é um candidato; o estalo a até 25 ms entra como força dele; estalo sozinho também é candidato
    cand = [[t, s, 0.0] for t, s in zip(tl, sl)]
    ct = np.array(tl)
    for t, s in zip(th, sh):
        k = int(np.argmin(np.abs(ct - t))) if len(ct) else -1
        if k >= 0 and abs(ct[k] - t) <= 0.025:
            cand[k][2] = max(cand[k][2], s)
        else:
            cand.append([t, 0.0, s])
    cand.sort()
    if len(cand) < 8:
        return np.zeros(0), np.zeros((0, 22), np.float32), None
    O, N = mo["onset"], mo["note"]
    B = np.array(J["batidas"])
    bumbo = np.array(sorted(n[0] for n in J["notas"][3] if n[1] == 0))
    caixa = np.array(sorted(n[0] for n in J["notas"][3] if n[1] == 1))
    perto = lambda a, t: float(np.min(np.abs(a - t))) if len(a) else 1.0
    t = np.array([c[0] for c in cand])
    sm = np.array([max(c[1], c[2]) for c in cand])
    linhas, alturas = [], []
    for (x, a, b), s in zip(cand, sm):
        p, _ = P.altura_em(ev, mo, x, True)
        i = int(round(x * P.FPS_BP))
        if p is None:
            on, nt = 0.0, 0.0
        else:
            k = int(p) - 21
            on = float(O[max(0, i - 3):i + 4, max(0, k - 1):k + 2].max()) if i < len(O) else 0.0
            nt = float(N[min(len(N) - 1, int(round((x + 0.07) * P.FPS_BP))), max(0, k - 1):k + 2].max())
        onm = float(O[max(0, i - 3):i + 4, 7:47].max()) if i < len(O) else 0.0
        kb = max(0, min(len(B) - 2, bisect.bisect_right(B, x) - 1))
        d = B[kb + 1] - B[kb]
        f = (x - B[kb]) / d
        f16, f8 = min((f * 4) % 1, 1 - (f * 4) % 1) / 4 * d, min((f * 2) % 1, 1 - (f * 2) % 1) / 2 * d
        q = P.fr(x)
        rr = float(fx.rms[q:q + 8].max() / (fx.ref + 1e-9)) if q < len(fx.rms) else 0.0
        w = (t >= x - 2) & (t <= x + 2)
        linhas.append([a, b, on, onm, nt, min(perto(bumbo, x), 0.2), min(perto(caixa, x), 0.2), f16, f8, min(rr, 2.0),
                       float(fx.viva_local(x)), min(float(s / (np.median(sm[w]) + 1e-9)), 5.0), float(p is None)])
        alturas.append(p)
    # contexto
    pos = np.interp(t, B, np.arange(len(B)))      # posição em batidas

    def apoio(k):      # há candidato k batidas antes e depois, no mesmo ponto? (soma das forças, até 1,5 cada)
        out = np.zeros(len(t))
        for sinal in (-1, 1):
            alvo = np.interp(pos + sinal * k, np.arange(len(B)), B)
            i = np.clip(np.searchsorted(t, alvo), 1, len(t) - 1)
            j = np.where(np.abs(t[i] - alvo) < np.abs(t[i - 1] - alvo), i, i - 1)
            out += np.where(np.abs(t[j] - alvo) <= 0.04, np.minimum(sm[j], 1.5), 0)
        return out
    posto = np.argsort(np.argsort(sm)) / len(sm)
    antes, depois = np.diff(t, prepend=t[0] - 1), np.diff(t, append=t[-1] + 1)
    viz = np.array([sm[max(0, i - 3):i + 4].max() for i in range(len(sm))])
    dens = np.array([np.searchsorted(t, x + 1) - np.searchsorted(t, x - 1) for x in t])
    C = np.column_stack([apoio(4), apoio(8), apoio(2), apoio(16), posto, np.minimum(antes, 1), np.minimum(depois, 1), sm / (viz + 1e-9), dens])
    X = np.hstack([np.array(linhas), C]).astype(np.float32)
    return t, X, {"s": sm, "p": alturas, "fx": fx, "ev": ev}


def casar(a, b, tol=TOL):
    """Casa um a um, em ordem, os momentos de a com os de b (até tol). Devolve quais de a casaram e quantos."""
    a, b = np.sort(a), np.sort(b)
    i = j = n = 0
    ma = np.zeros(len(a), bool)
    while i < len(a) and j < len(b):
        d = a[i] - b[j]
        if abs(d) <= tol:
            ma[i] = True
            n += 1
            i += 1
            j += 1
        elif d < 0:
            i += 1
        else:
            j += 1
    return ma, n


def f1(pred, verd):
    _, n = casar(pred, verd)
    p, r = n / max(1, len(pred)), n / max(1, len(verd))
    return 2 * p * r / max(1e-9, p + r), p, r


def escolher(t, prob):
    """Índices dos candidatos que viram nota: prob >= LIMIAR e, entre dois a menos de ESPACO, o mais provável."""
    fica = []
    for i in np.flatnonzero(prob >= LIMIAR):
        if fica and t[i] - t[fica[-1]] < ESPACO:
            if prob[i] > prob[fica[-1]]:
                fica[-1] = i
            continue
        fica.append(i)
    return np.array(fica, int)


def modelo(X, y):
    from sklearn.ensemble import HistGradientBoostingClassifier
    return HistGradientBoostingClassifier(max_iter=250, max_depth=5, learning_rate=0.06, random_state=0).fit(X, y)


def com_tablatura():
    out = []
    for f in sorted(P.MUSICAS.glob("*/notas.json")):
        J = json.loads(f.read_text(encoding="utf-8"))
        if J.get("tablatura", {}).get("baixo"):
            out.append((f.parent.name, J))
    return out


def treinar():
    Xs, ys, ms, hoje = [], [], [], {}
    for k, (nome, J) in enumerate(com_tablatura()):
        verd = np.array([n[0] for n in J["notas"][1]])
        # só serve de gabarito a música em que quase todo o baixo veio mesmo da tablatura
        da_tab = np.mean([len(n) > 7 for n in J["notas"][1]]) if len(verd) else 0
        if da_tab < 0.8:
            print(f"{nome}: só {100 * da_tab:.0f}% do baixo veio da tablatura; fica fora do gabarito", flush=True)
            continue
        t, X, ex = candidatos(P.MUSICAS / nome, J)
        if ex is None:
            continue
        y, _ = casar(t, verd)
        h = np.array([n["t"] for n in P.limpar(P.notas_cordas(P.MUSICAS / nome / "baixo.mp3", ex["fx"], True))])
        print(f"{nome}: {len(t)} candidatos, {len(verd)} notas no gabarito, {int(y.sum())} com candidato", flush=True)
        Xs.append(X); ys.append(y); ms.append(np.full(len(t), k))
        hoje[nome] = (k, h, verd, t)
    np.savez_compressed(GABARITO, X=np.vstack(Xs), y=np.concatenate(ys), m=np.concatenate(ms),
                        nomes=np.array([n for n in hoje]), ks=np.array([hoje[n][0] for n in hoje]),
                        **{f"hoje_{hoje[n][0]}": hoje[n][1] for n in hoje}, **{f"verd_{hoje[n][0]}": hoje[n][2] for n in hoje},
                        **{f"t_{hoje[n][0]}": hoje[n][3] for n in hoje})
    print(f"gravado: {GABARITO.name}, {sum(len(x) for x in Xs)} candidatos de {len(Xs)} músicas")


def medir():
    Z = np.load(GABARITO, allow_pickle=False)
    X, y, m = Z["X"], Z["y"], Z["m"]
    a, b = [], []
    print(f"{'música':40s} detector de hoje      modelo (treinado nas outras)")
    for nome, k in zip(Z["nomes"], Z["ks"]):
        mod = modelo(X[m != k], y[m != k])
        pr = mod.predict_proba(X[m == k])[:, 1]
        t, verd = Z[f"t_{k}"], Z[f"verd_{k}"]
        h, g = f1(Z[f"hoje_{k}"], verd), f1(t[escolher(t, pr)], verd)
        a.append(h[0]); b.append(g[0])
        print(f"{str(nome)[:40]:40s} {h[0]:.2f} (acerta {h[1]:.2f}, acha {h[2]:.2f})   {g[0]:.2f} (acerta {g[1]:.2f}, acha {g[2]:.2f})")
    print(f"média: {np.mean(a):.3f} -> {np.mean(b):.3f}; melhor em {sum(y_ > x_ + 0.005 for x_, y_ in zip(a, b))} de {len(a)}")


def refazer(nome, mod):
    pasta = P.MUSICAS / nome
    J = json.loads((pasta / "notas.json").read_text(encoding="utf-8"))
    if J.get("tablatura", {}).get("baixo"):
        print(f"{nome}: o baixo veio de uma tablatura (ferramentas/aplicar_tab.py); não mexi.")
        return
    if J.get("chart"):
        print(f"{nome}: tem chart feito à mão; não mexi.")
        return
    if not (pasta / "baixo.mp3").exists() or not J["notas"][1]:
        print(f"{nome}: sem baixo; não mexi.")
        return
    t, X, ex = candidatos(pasta, J)
    if ex is None:
        print(f"{nome}: quase nenhum ataque na faixa do baixo; não mexi.")
        return
    fica = escolher(t, mod.predict_proba(X)[:, 1])
    fx = ex["fx"]
    notas = [{"t": float(t[i]), "s": float(min(ex["s"][i], 3.0)), "p": ex["p"][i], "acorde": False} for i in fica if ex["p"][i] is not None]
    # como no preparar.py: no trecho sem baixo (ele só entra no fim) não sobra nota solta
    w = int(8.0 * P.FPS)
    alto = fx.rms >= 0.1 * fx.ref
    notas = [n for n in notas if alto[max(0, P.fr(n["t"]) - w):P.fr(n["t"]) + w].mean() >= 0.1]
    if len(notas) < 8:
        print(f"{nome}: o modelo quase não achou nota; não mexi.")
        return
    P.pistas_frase(notas, "salto")
    P.duracoes(notas, ex["ev"])
    notas = P.limpar(notas)
    P.niveis(notas, J["batidas"])
    P.sustentar(notas)
    saida = [[round(n["t"], 3), n["l"], n["n"], round(n["s"], 3), n["l2"], n["d"]] for n in notas]
    velho = np.array([n[0] for n in J["notas"][1]])
    novo = np.array([n[0] for n in saida])
    ficou, _ = casar(novo, velho)
    if len(novo) < MENOS * len(velho):
        # Baixo suave ou esparso (balada, baixo de sintetizador) é diferente das músicas do gabarito, todas de
        # rock: o modelo corta as notas fracas e sobram 20 a 30 por minuto. Aí fica o que o detector achou.
        print(f"{nome}: o modelo ficaria com {len(novo)} das {len(velho)} notas; música diferente das do gabarito, não mexi.")
        return
    # lê de novo antes de gravar: outra ferramenta pode ter mexido no arquivo enquanto esta ouvia o som
    J = json.loads((pasta / "notas.json").read_text(encoding="utf-8"))
    if not (pasta / "notas.antes-baixo-modelo.json").exists():
        shutil.copy(pasta / "notas.json", pasta / "notas.antes-baixo-modelo.json")
    J["notas"][1] = saida
    (pasta / "notas.json").write_text(json.dumps(J, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{nome}: baixo {len(velho)} -> {len(novo)} notas ({int(ficou.sum())} iguais às de antes, {int((~ficou).sum())} novas, "
          f"{len(velho) - int(ficou.sum())} saíram), longas {sum(1 for n in saida if n[5] > 0)}", flush=True)
    subprocess.run([sys.executable, str(AQUI / "ferramentas" / "pistas_som.py"), nome, "--so", "baixo"], check=True)
    import depois_classico
    depois_classico.refazer(nome)


def main():
    if "--treinar" in sys.argv:
        return treinar()
    if not GABARITO.exists():
        raise SystemExit("Falta o gabarito: rode primeiro com --treinar.")
    if "--medir" in sys.argv:
        return medir()
    nomes = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--todas" in sys.argv:
        nomes = [f.parent.name for f in sorted(P.MUSICAS.glob("*/notas.json"))
                 if not json.loads(f.read_text(encoding="utf-8")).get("tablatura", {}).get("baixo")]
    if not nomes:
        raise SystemExit(__doc__)
    Z = np.load(GABARITO, allow_pickle=False)
    mod = modelo(Z["X"], Z["y"])
    for nome in nomes:
        refazer(nome, mod)
    import nomes as N
    N.atualizar()


if __name__ == "__main__":
    main()
