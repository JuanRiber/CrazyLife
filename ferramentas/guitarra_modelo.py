"""Guitarra automática melhor, para as músicas em que ela não veio da tablatura: o mesmo caminho de
ferramentas/baixo_modelo.py. Cada ataque ouvido na faixa da guitarra vira um candidato com várias medidas, e um
modelo treinado nas músicas em que a guitarra veio da tablatura diz quais são nota.

O gabarito são as notas da guitarra dentro dos trechos em que a tablatura valeu (aplicar_tab_banda.py guarda esses
trechos em "tablatura" -> "guitarra_trechos", no notas.json). As medidas de cada candidato:

- força do ataque no espectro e o que o detector de hoje (STRUM + espectro, o do preparar.py) achou ali: se há
  nota dele a menos de 50 ms, com que força, e a que distância está a mais próxima;
- o que a rede do Basic Pitch diz (começo de nota em qualquer altura e na altura que está soando, nota soando,
  quantas notas começam juntas);
- distância do bumbo e da caixa, onde cai na batida, volume da faixa;
- contexto: ataque no mesmo ponto 2, 4, 8 e 16 batidas antes e depois (o riff que se repete), força em relação
  aos vizinhos, espaço até o ataque de antes e o de depois, quantos ataques há em volta.

Uso:
  .venv/bin/python ferramentas/guitarra_modelo.py --treinar          refaz o gabarito (musicas/guitarra_gabarito.npz)
  .venv/bin/python ferramentas/guitarra_modelo.py --medir            detector de hoje x modelo, música por música
  .venv/bin/python ferramentas/guitarra_modelo.py <pasta> [...]      refaz a guitarra dessas músicas
  .venv/bin/python ferramentas/guitarra_modelo.py --todas            todas as que não têm guitarra pela tablatura
A guitarra anterior fica em notas.antes-guitarra-modelo.json. Depois das notas, as pistas e os níveis são refeitos
(pistas_som.py --so guitarra, ou aplicar_tab_banda.py --so guitarra quando o baixo veio da tablatura) e, no estilo
clássico, depois_classico.py. Ficam de fora as músicas com parte emprestada na guitarra e com chart feito à mão.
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
import baixo_modelo as BM

GABARITO = P.MUSICAS / "guitarra_gabarito.npz"      # junto das músicas: vem das tablaturas, fica só neste computador
MENOS = 0.7        # se o modelo fica com menos que esta parte das notas de antes, não grava


def candidatos(pasta, J, auto):
    """auto: as notas do detector de hoje para a guitarra desta música. Devolve (t, X, extras)."""
    fx = P.Faixa(librosa.load(str(pasta / "guitarra.mp3"), sr=P.SR, mono=True)[0])
    mo, ev = P.basic_pitch(pasta / "guitarra.mp3", False)
    tf, sf = P.ataques_fluxo(fx, None, 0.1)
    tf = list(P.no_ataque(fx.y, tf, 80, 8000))
    at = np.array([n[0] for n in auto]) if auto else np.zeros(0)
    as_ = np.array([n[3] for n in auto]) if auto else np.zeros(0)
    cand = [[t, s] for t, s in zip(tf, sf)]
    ct = np.array(tf)
    for t in at:      # nota do detector de hoje sem ataque do espectro a até 25 ms também é candidato
        if not len(ct) or np.min(np.abs(ct - t)) > 0.025:
            cand.append([float(t), 0.0])
    cand.sort()
    if len(cand) < 8:
        return np.zeros(0), np.zeros((0, 25), np.float32), None
    O, N = mo["onset"], mo["note"]
    ini = np.array([n[0] for n in ev]) if len(ev) else np.zeros(0)
    B = np.array(J["batidas"])
    bumbo = np.array(sorted(n[0] for n in J["notas"][3] if n[1] == 0))
    caixa = np.array(sorted(n[0] for n in J["notas"][3] if n[1] == 1))
    perto = lambda a, t: float(np.min(np.abs(a - t))) if len(a) else 1.0
    t = np.array([c[0] for c in cand])
    sm = np.array([c[1] for c in cand])
    linhas, alturas, forcas = [], [], []
    for x, s in cand:
        p, acorde = P.altura_em(ev, mo, x, False)
        i = int(round(x * P.FPS_BP))
        if p is None:
            on, nt = 0.0, 0.0
        else:
            k = int(p) - 21
            on = float(O[max(0, i - 3):i + 4, max(0, k - 1):k + 2].max()) if i < len(O) else 0.0
            nt = float(N[min(len(N) - 1, int(round((x + 0.07) * P.FPS_BP))), max(0, k - 1):k + 2].max())
        onm = float(O[max(0, i - 3):i + 4, 19:76].max()) if i < len(O) else 0.0
        juntas = int(bisect.bisect_right(ini, x + 0.06) - bisect.bisect_left(ini, x - 0.06)) if len(ini) else 0
        if len(at):
            ka = int(np.argmin(np.abs(at - x)))
            da, sa = float(abs(at[ka] - x)), float(as_[ka]) if abs(at[ka] - x) <= 0.05 else 0.0
        else:
            da, sa = 1.0, 0.0
        kb = max(0, min(len(B) - 2, bisect.bisect_right(B, x) - 1))
        d = B[kb + 1] - B[kb]
        f = (x - B[kb]) / d
        f16, f8 = min((f * 4) % 1, 1 - (f * 4) % 1) / 4 * d, min((f * 2) % 1, 1 - (f * 2) % 1) / 2 * d
        q = P.fr(x)
        rr = float(fx.rms[q:q + 8].max() / (fx.ref + 1e-9)) if q < len(fx.rms) else 0.0
        w = (t >= x - 2) & (t <= x + 2)
        linhas.append([s, min(da, 0.2), min(sa, 3.0), on, onm, nt, min(juntas, 6), float(bool(acorde)), min(perto(bumbo, x), 0.2),
                       min(perto(caixa, x), 0.2), f16, f8, min(rr, 2.0), float(fx.viva(x, 0.08)),
                       min(float(s / (np.median(sm[w]) + 1e-9)), 5.0), float(p is None)])
        alturas.append((p, acorde))
        forcas.append(sa if sa > 0 else 0.3 + 0.1 * min(1.0, s))
    pos = np.interp(t, B, np.arange(len(B)))

    def apoio(k):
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
    return t, X, {"s": np.array(forcas), "p": alturas, "fx": fx, "ev": ev}


def dentro(t, trechos):
    t = np.asarray(t, float)
    ok = np.zeros(len(t), bool)
    for a, b in trechos:
        ok |= (t >= a) & (t < b)
    return ok


def auto_de(pasta, J):
    """As notas que o detector de hoje deu para a guitarra: as guardadas antes da tablatura ou antes deste modelo;
    sem cópia nenhuma, as que estão no notas.json."""
    for arq, chave in (("notas.auto-tab.json", "gtr"), ("notas.antes-guitarra-modelo.json", None)):
        if (pasta / arq).exists():
            G = json.loads((pasta / arq).read_text(encoding="utf-8"))
            if chave is None:
                return G["notas"][0]
            if chave in G:
                return G[chave]
    return J["notas"][0]


def treinar():
    Xs, ys, ms, guarda, k = [], [], [], {}, 0
    for f in sorted(P.MUSICAS.glob("*/notas.json")):
        J = json.loads(f.read_text(encoding="utf-8"))
        tb = J.get("tablatura", {})
        trechos = tb.get("guitarra_trechos")
        if not tb.get("guitarra") or not trechos or not (f.parent / "guitarra.mp3").exists():
            continue
        nome = f.parent.name
        auto = auto_de(f.parent, J)
        verd = np.array([n[0] for n in J["notas"][0]])
        verd = verd[dentro(verd, trechos)]
        if len(verd) < 100:
            print(f"{nome}: só {len(verd)} notas de guitarra pela tablatura; fica fora do gabarito", flush=True)
            continue
        t, X, ex = candidatos(f.parent, J, auto)
        if ex is None:
            continue
        d = dentro(t, trechos)
        t, X = t[d], X[d]
        y, _ = BM.casar(t, verd)
        h = np.array([n[0] for n in auto])
        h = h[dentro(h, trechos)]
        print(f"{nome}: {len(t)} candidatos, {len(verd)} notas no gabarito, {int(y.sum())} com candidato", flush=True)
        Xs.append(X); ys.append(y); ms.append(np.full(len(t), k))
        guarda[nome] = (k, h, verd, t)
        k += 1
    np.savez_compressed(GABARITO, X=np.vstack(Xs), y=np.concatenate(ys), m=np.concatenate(ms),
                        nomes=np.array(list(guarda)), ks=np.array([guarda[n][0] for n in guarda]),
                        **{f"hoje_{guarda[n][0]}": guarda[n][1] for n in guarda}, **{f"verd_{guarda[n][0]}": guarda[n][2] for n in guarda},
                        **{f"t_{guarda[n][0]}": guarda[n][3] for n in guarda})
    print(f"gravado: {GABARITO.name}, {sum(len(x) for x in Xs)} candidatos de {len(Xs)} músicas")


def medir():
    Z = np.load(GABARITO, allow_pickle=False)
    X, y, m = Z["X"], Z["y"], Z["m"]
    a, b = [], []
    print(f"{'música':40s} detector de hoje      modelo (treinado nas outras)")
    for nome, k in zip(Z["nomes"], Z["ks"]):
        mod = BM.modelo(X[m != k], y[m != k])
        pr = mod.predict_proba(X[m == k])[:, 1]
        t, verd = Z[f"t_{k}"], Z[f"verd_{k}"]
        h, g = BM.f1(Z[f"hoje_{k}"], verd), BM.f1(t[BM.escolher(t, pr)], verd)
        a.append(h[0]); b.append(g[0])
        print(f"{str(nome)[:40]:40s} {h[0]:.2f} (acerta {h[1]:.2f}, acha {h[2]:.2f})   {g[0]:.2f} (acerta {g[1]:.2f}, acha {g[2]:.2f})", flush=True)
    print(f"média: {np.mean(a):.3f} -> {np.mean(b):.3f}; melhor em {sum(y_ > x_ + 0.005 for x_, y_ in zip(a, b))} de {len(a)}, pior em {sum(y_ < x_ - 0.005 for x_, y_ in zip(a, b))}")


def refazer(nome, mod):
    pasta = P.MUSICAS / nome
    J = json.loads((pasta / "notas.json").read_text(encoding="utf-8"))
    tb = J.get("tablatura", {})
    if tb.get("guitarra"):
        print(f"{nome}: a guitarra veio de uma tablatura (ferramentas/aplicar_tab_banda.py); não mexi.")
        return
    if J.get("chart") or J.get("emprestadas"):
        print(f"{nome}: tem {'chart feito à mão' if J.get('chart') else 'parte emprestada na guitarra'}; não mexi.")
        return
    if J.get("fontes", {}).get("guitarra", "guitar") != "guitar" or not (pasta / "guitarra.mp3").exists() or not J["notas"][0]:
        print(f"{nome}: a faixa da guitarra não é guitarra (ou está vazia); não mexi.")
        return
    auto = auto_de(pasta, J)
    t, X, ex = candidatos(pasta, J, auto)
    if ex is None:
        print(f"{nome}: quase nenhum ataque na faixa da guitarra; não mexi.")
        return
    fica = BM.escolher(t, mod.predict_proba(X)[:, 1])
    notas = [{"t": float(t[i]), "s": float(min(ex["s"][i], 3.0)), "p": ex["p"][i][0], "acorde": bool(ex["p"][i][1])}
             for i in fica if ex["p"][i][0] is not None and ex["fx"].viva(float(t[i]), 0.08)]
    velho = np.array([n[0] for n in J["notas"][0]])
    if len(notas) < MENOS * len(velho) or len(notas) < 8:
        print(f"{nome}: o modelo ficaria com {len(notas)} das {len(velho)} notas; música diferente das do gabarito, não mexi.")
        return
    P.pistas_frase(notas, "frase")
    P.duracoes(notas, ex["ev"])
    notas = P.limpar(notas)
    P.niveis(notas, J["batidas"])
    P.sustentar(notas)
    saida = [[round(n["t"], 3), n["l"], n["n"], round(n["s"], 3), n["l2"], n["d"]] for n in notas]
    novo = np.array([n[0] for n in saida])
    ficou, _ = BM.casar(novo, velho)
    # lê de novo antes de gravar: outra ferramenta pode ter mexido no arquivo enquanto esta ouvia o som
    J = json.loads((pasta / "notas.json").read_text(encoding="utf-8"))
    if not (pasta / "notas.antes-guitarra-modelo.json").exists():
        shutil.copy(pasta / "notas.json", pasta / "notas.antes-guitarra-modelo.json")
    J["notas"][0] = saida
    (pasta / "notas.json").write_text(json.dumps(J, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{nome}: guitarra {len(velho)} -> {len(novo)} notas ({int(ficou.sum())} iguais às de antes, {int((~ficou).sum())} novas, "
          f"{len(velho) - int(ficou.sum())} saíram), acordes {sum(1 for n in saida if n[4] >= 0)}, longas {sum(1 for n in saida if n[5] > 0)}", flush=True)
    if J.get("tablatura", {}).get("baixo"):      # o baixo veio da tablatura: as pistas da guitarra vêm dela também
        subprocess.run([sys.executable, str(AQUI / "ferramentas" / "aplicar_tab_banda.py"), nome, "--so", "guitarra"], check=True)
    else:
        subprocess.run([sys.executable, str(AQUI / "ferramentas" / "pistas_som.py"), nome, "--so", "guitarra"], check=True)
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
                 if not json.loads(f.read_text(encoding="utf-8")).get("tablatura", {}).get("guitarra")]
    if not nomes:
        raise SystemExit(__doc__)
    Z = np.load(GABARITO, allow_pickle=False)
    mod = BM.modelo(Z["X"], Z["y"])
    for nome in nomes:
        refazer(nome, mod)
    import nomes as N
    N.atualizar()


if __name__ == "__main__":
    main()
