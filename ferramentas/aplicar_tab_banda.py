"""Guitarra e bateria pela tablatura, nas músicas em que o baixo já veio dela (ferramentas/aplicar_tab.py).

Usa o mesmo alinhamento do baixo (compasso por compasso) e leva cada nota ao ataque no som do instrumento.
  Guitarra: em cada compasso vale a faixa de guitarra da tablatura com mais notas (base ou solo). Nota da
            tablatura vai para o ataque mais próximo; ataque forte que a tablatura não explica continua.
  Bateria:  o momento das batidas continua vindo do som (STRUM). A tablatura corrige a peça (pista) e
            acrescenta a batida que o STRUM perdeu, só quando há ataque no som da bateria naquele ponto.
Onde a tablatura não bate com a gravação, fica o automático.

Uso:  .venv/bin/python ferramentas/aplicar_tab_banda.py <pasta-da-musica> [--medir] [--so guitarra|teclado|bateria]
As notas automáticas ficam guardadas em notas.auto-tab.json.
"""
import conferir_notas  # noqa: F401 — confere o notas.json quando a ferramenta termina (veja conferir_notas.py)
import bisect
import json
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
import aplicar_tab as A
import pistas_tab as T
import pistas_som as PS

# Bateria da tablatura (números do padrão General MIDI) -> pista do jogo
ECO = 0.15      # s: ataque ouvido mais perto que isso de uma nota escrita da guitarra é a mesma nota
PECA = {35: 0, 36: 0, 37: 1, 38: 1, 39: 1, 40: 1, 42: 2, 44: 2, 46: 2, 48: 2, 50: 2,
        51: 3, 53: 3, 59: 3, 45: 3, 47: 3, 49: 4, 52: 4, 55: 4, 57: 4, 41: 4, 43: 4}


def carregar(nome, arq="songsterr.json"):
    tab = json.loads((AQUI / "partituras" / nome / arq).read_text(encoding="utf-8"))
    tab = json.loads(tab) if isinstance(tab, str) else tab
    flags = A.sinais(tab, AQUI / "partituras" / "repeticoes.json")
    T.marcar_compassos(tab)
    T.guardar_posicoes(tab)
    if any("tripletFeel" in f for f in flags.values()):
        A.suingar(tab, flags)
    if any("repeat" in f for f in flags.values()):
        for t in tab["tracks"]:
            ordem = A.expandir(len(t["measures"]), flags)
            t["measures"] = [t["measures"][i] for i in ordem]
    return tab


def emprestar(auto, da_tab, vale, tol=0.15):
    """Quando as notas continuam as do detector automático (a tablatura daquele instrumento não bateu nota a
    nota com o som), a pista ainda pode vir da tablatura: cada nota automática pega a pista da nota escrita
    mais próxima no tempo (até tol). Se estiver colada nela (70 ms), pega também o nível.
    vale(t) diz se a tablatura vale naquele ponto da música. Devolve quantas notas mudaram de pista."""
    if not da_tab or not auto:
        return 0, 0
    T.pistas_tab(da_tab)
    T.pistas4(da_tab)
    tt = np.array([n["t"] for n in da_tab])
    ordem = np.argsort(tt)
    tt = tt[ordem]
    mudou = pegou = 0
    for n in auto:
        if not vale(n[0]):
            continue
        k = int(np.searchsorted(tt, n[0]))
        ks = [j for j in (k - 1, k) if 0 <= j < len(tt) and abs(tt[j] - n[0]) <= tol]
        if not ks:
            continue
        v = da_tab[int(ordem[min(ks, key=lambda j: abs(tt[j] - n[0]))])]
        l, l2 = v["l"], -1
        if len(n) > 4 and n[4] >= 0:      # a nota automática é acorde: usa a largura do acorde escrito, se houver
            l2 = v["l2"] if v["l2"] >= 0 else (l + 1 if l < T.PISTAS - 1 else l - 1)
        pegou += 1
        mudou += (n[1] != l)
        n[1] = l
        if len(n) > 4:
            n[4] = l2
        while len(n) < 7:      # [t, pista, nível, força, 2ª pista, duração, efeitos, pista no Fácil e no Médio]
            n.append(0.0 if len(n) == 5 else 0 if len(n) == 6 else -1)
        n[7:] = [v["l4"]]
        if abs(v["t"] - n[0]) <= 0.07:
            n[2] = T.nivel_tab(v["pos"], v["sg"], v["seg"], bool(v.get("fx", 0) & A.GHOST))
    return pegou, mudou


def main():
    nome = [a for a in sys.argv[1:] if not a.startswith("--")][0]
    medir = "--medir" in sys.argv
    so = sys.argv[sys.argv.index("--so") + 1] if "--so" in sys.argv else None
    pasta = P.MUSICAS / nome
    J = json.loads((pasta / "notas.json").read_text(encoding="utf-8"))
    if not J.get("tablatura", {}).get("baixo"):
        print(f"{nome}: o baixo não veio da tablatura (ela não bate com esta gravação); não mexi.")
        return
    tab = carregar(nome, J["tablatura"].get("arquivo", "songsterr.json"))
    fb = next(t["i"] for t in tab["tracks"] if not t["perc"] and "bass" in (t["instrument"] + t["name"]).lower())
    ms_b = tab["tracks"][fb]["measures"]
    n_ms = len(ms_b)

    # ---- o mesmo alinhamento do baixo
    fx = P.Faixa(librosa.load(str(pasta / "baixo.mp3"), sr=P.SR, mono=True)[0])
    env, cand_t, cand_s = A.curva_ataques(fx)
    pc = A.mapa_alturas(pasta / "baixo.mp3")
    notas, S, parte, a1, b0, vid = A.alinhar(tab, fb, pc, env, J["batidas"])
    pts, desloca = A.alinhar.pts, A.alinhar.desloca
    Ds = A.ajuste_local(notas, env, pc, n_ms)
    achou = A.encaixar(notas, cand_t, cand_s)
    tsn = np.array([n[0] for n in notas])
    cln = np.array([int(n[1]) % 12 for n in notas])
    f = np.clip(np.round((tsn + 0.07) * P.FPS_BP).astype(int), 0, len(pc) - 1)
    soa = pc[f, cln]
    acaso = float(np.mean([pc[np.clip(f + int(k * P.FPS_BP), 0, len(pc) - 1), cln].mean() for k in (-7, -5, -3, 3, 5, 7)]))
    comp = np.array([n[3] for n in notas])
    _, S0 = A.notas_tab(tab, fb, pts)                       # começo de cada compasso, no tempo da tablatura
    Sal = [s + desloca(s) for s in S0]                      # no tempo do nosso arquivo
    # os mesmos compassos que valem para o baixo em aplicar_tab.py (altura, ritmo, baixo em outra faixa, esticado)
    ok_m, _, _ = A.compassos_que_valem(J, notas, achou, soa, acaso, Sal, n_ms, [m["len"] for m in ms_b], cand_t, cand_s, pasta, fx)

    seg = T.seg_semibreve(Sal, [m["len"] for m in ms_b])      # segundos por semibreve, compasso a compasso

    def tempo(i, frac):
        t = S0[i] + frac * (S0[i + 1] - S0[i])
        return t + desloca(t) + Ds[i]

    def compasso_de(t):
        return min(n_ms - 1, max(0, bisect.bisect_right(Sal, t) - 1))

    guardado = pasta / "notas.auto-tab.json"
    G = json.loads(guardado.read_text(encoding="utf-8")) if guardado.exists() else {}
    feito = J.setdefault("tablatura", {})
    print(f"{nome}: tablatura vale em {ok_m.sum()} de {n_ms} compassos")

    # ---------------- guitarra ----------------
    gts = [t for t in tab["tracks"] if not t["perc"] and "guit" in t["instrument"].lower() and "bass" not in (t["instrument"] + t["name"]).lower()]
    if gts and so in (None, "guitarra", "acordes3"):
        auto = G["gtr"] if feito.get("guitarra") and "gtr" in G else J["notas"][0]
        ng, ant, ant_t, escrita = [], None, None, []
        for i in range(n_ms):
            t = max(gts, key=lambda t: len(t["measures"][i]["beats"]) if i < len(t["measures"]) else 0)
            if i >= len(t["measures"]) or not t["measures"][i]["len"]:
                continue
            m = t["measures"][i]
            dur = Sal[i + 1] - Sal[i]
            if ant_t is not t:      # mudou de faixa de guitarra: a nota anterior não é da mesma mão
                ant, ant_t = None, t
            for b in m["beats"]:
                d = b["d"] / m["len"] * dur
                if b["tie"] and ng:
                    ng[-1][2] += d
                    ng[-1][5] |= A.efeito(b) & (A.BEND | A.VIBRATO | A.SLIDE)
                    ant = b
                    continue
                alturas = [x for x in b["n"] if x is not None]
                if b["dead"] or not alturas:
                    ant = b
                    continue
                ng.append([tempo(i, b["p"] / m["len"]), min(alturas), d, i, len({x % 12 for x in alturas}) >= 2, A.efeito(b, ant)])
                escrita.append((b.get("p0", b["p"]), m.get("sg"), tuple(alturas), seg[i]))
                ant = b
        escrita = [e for n, e in zip(ng, escrita) if 0 <= n[0] < J["duracao"]]
        ng = [n for n in ng if 0 <= n[0] < J["duracao"]]
        efs = [n.pop(5) for n in ng]
        acordes = [n.pop(4) for n in ng]
        fxg = P.Faixa(librosa.load(str(pasta / "guitarra.mp3"), sr=P.SR, mono=True)[0])
        tf, sf = P.ataques_fluxo(fxg, None, 0.1)
        tf = P.no_ataque(fxg.y, tf, 80, 8000)
        cand = sorted(list(zip(tf, sf)) + [(n[0], max(0.5, min(1.5, n[3]))) for n in auto])
        ct, cs = np.array([c[0] for c in cand]), np.array([c[1] for c in cand])
        ach = A.encaixar(ng, ct, cs)
        mudou_r, dp0, dp1 = A.regular(ng, ach)      # ritmo regular, como no baixo: cada nota a até FOLGA do escrito
        print(f"  guitarra, ritmo: {mudou_r} notas trazidas para até {A.FOLGA * 1000:.0f} ms do escrito; intervalo entre vizinhas (tocado - escrito) de {dp0:.0f} para {dp1:.0f} ms de desvio-padrão")
        cg = np.array([n[3] for n in ng])
        ok_g = np.zeros(n_ms, bool)
        for m in range(n_ms):
            j = (cg >= m - 4) & (cg <= m + 4)
            ok_g[m] = ok_m[m] and j.sum() >= 4 and ach[j].mean() >= A.BOM
        usa = ok_g[cg] if len(cg) else np.zeros(0, bool)
        at = np.array([n[0] for n in auto])
        tt = np.array([n[4] for n in ng])
        perto = lambda a, b, tol=A.SNAP: np.array([len(b) > 0 and np.min(np.abs(b - x)) <= tol for x in a], bool)
        # compasso em que a tablatura da guitarra não tem nada (nem nos vizinhos): se o som tem guitarra ali, vale o automático
        tem = np.bincount(cg, minlength=n_ms) if len(cg) else np.zeros(n_ms, int)
        cheio = np.array([tem[max(0, m - 1):m + 2].sum() > 0 for m in range(n_ms)])
        em = np.array([ok_g[compasso_de(x)] and cheio[compasso_de(x)] for x in at], bool)
        print(f"  guitarra: {len(ng)} notas na tablatura ({len(gts)} faixas), {100 * ach.mean():.0f}% com ataque no som; vale em {ok_g.sum()} compassos; "
              f"automático {len(auto)} notas, faltavam {int((~perto(tt[usa], at)).sum())} das {int(usa.sum())}, sobravam {int((~perto(at[em], tt)).sum())}")
        if so == "acordes3":
            # Só marca, nas notas de guitarra que já estão no notas.json, os acordes com 3 notas escritas ou mais
            # (power chord com oitava, acorde cheio): 10º campo da nota, a 3ª pista do acorde no Expert do estilo
            # clássico (-1: acorde de 2). Não refaz nota nenhuma.
            ns, feitos = J["notas"][0], 0
            for n in ns:
                while len(n) < 10:
                    n.append({4: -1, 5: 0.0, 6: 0, 7: min(3, n[1]), 8: min(2, n[1]), 9: -1}[len(n)])
                n[9] = -1
                if n[4] < 0 or not len(tt):
                    continue
                k = int(np.argmin(np.abs(tt - n[0])))
                alt = escrita[k][2]
                # acorde cheio (3 notas diferentes) sempre; power chord com oitava só no tempo, senão o Expert vira
                # uma parede de acordes de 3 (em Slow Ride seriam 2 de cada 3 acordes)
                if abs(tt[k] - n[0]) > 0.06 or not usa[k] or not (len({x % 12 for x in alt}) >= 3 or (len(set(alt)) >= 3 and n[2] == 0)):
                    continue
                lo, hi = min(n[1], n[4]), max(n[1], n[4])
                n[9] = lo + 1 if hi - lo == 2 else (hi + 1 if hi < 4 else lo - 1)
                feitos += 1
            print(f"  acordes de 3 notas no Expert: {feitos} de {sum(1 for n in ns if n[4] >= 0)} acordes")
        if so != "acordes3" and not medir and ok_g.mean() >= 0.5 and usa.sum() >= 0.3 * len(auto):
            novas = [{"t": n[4], "s": n[5], "p": float(n[1]), "acorde": bool(ac), "d": float(n[2]), "fx": ef,
                      "m": n[3], "pos": e[0], "sg": e[1], "alt": e[2], "seg": e[3]}
                     for n, u, ac, ef, e in zip(ng, usa, acordes, efs, escrita) if u]
            nt = np.array([n["t"] for n in novas])
            forte = float(np.median([n[3] for n in auto])) if auto else 0.0
            extras = 0
            for n, e in zip(auto, em):
                k = int(np.argmin(np.abs(nt - n[0])))
                # A até ECO de uma nota escrita, o ataque ouvido é a mesma nota (o bend, o slide, o vibrato e a
                # palhetada da nota ligada também fazem ataque no som). Com 0,07 s, num solo rápido esses ecos
                # entravam como notas novas coladas nas escritas (até 4 em cada 10 notas de um solo).
                if not e or n[3] < forte or abs(nt[k] - n[0]) < ECO:
                    continue
                novas.append({"t": n[0], "s": n[3], "p": novas[k]["p"], "acorde": n[4] >= 0, "d": 0.0})
                extras += 1
            novas.sort(key=lambda n: n["t"])
            velhas = [n for n, e in zip(auto, em) if not e]
            P.pistas_frase(novas)      # a regra antiga, por frase do som: só para comparar
            antes = T.medir(novas)
            T.pistas_tab(novas)
            print(T.texto_medida("da guitarra", antes, T.medir(novas)))
            dobra = T.medir([dict(n, l=min(3, n["l"])) for n in novas])["contorno"]
            T.pistas4(novas)
            print(f"  em 4 pistas (Fácil e Médio): contorno {100 * dobra:.0f}% só dobrando a 5ª pista, {100 * T.medir(novas, 'l4')['contorno']:.0f}% refazendo o desenho")
            novas = P.limpar(novas)
            P.niveis(novas, J["batidas"])
            ant_niv = [sum(1 for n in novas if n["n"] == q) for q in range(3)]
            for n in novas:
                if n.get("m") is not None:
                    n["n"] = T.nivel_tab(n["pos"], n["sg"], n["seg"], bool(n.get("fx", 0) & A.GHOST))
            print(f"  níveis da guitarra (fácil/médio/difícil): antes {ant_niv}, agora {[sum(1 for n in novas if n['n'] == q) for q in range(3)]}")
            P.sustentar(novas)
            saida = sorted([[round(n["t"], 3), n["l"], n["n"], round(n["s"], 3), n["l2"], n["d"], n.get("fx", 0), n["l4"]] for n in novas] + velhas, key=lambda n: n[0])
            limpa = []
            for n in saida:
                if limpa and n[0] - limpa[-1][0] < 0.04:
                    continue
                limpa.append(n)
            if "gtr" not in G:
                G["gtr"] = auto
            J["notas"][0] = limpa
            feito["guitarra"] = tab.get("fonte", "")
            # onde a guitarra veio mesmo da tablatura, em segundos (serve de gabarito a ferramentas/guitarra_modelo.py)
            tr = []
            for m in range(n_ms):
                if ok_g[m] and cheio[m]:
                    if tr and abs(tr[-1][1] - Sal[m]) < 1e-6:
                        tr[-1][1] = Sal[m + 1]
                    else:
                        tr.append([Sal[m], Sal[m + 1]])
            feito["guitarra_trechos"] = [[round(max(0.0, x), 2), round(y, 2)] for x, y in tr if y > 0]
            print(f"    gravado: guitarra {len(auto)} -> {len(limpa)} notas ({len(novas) - extras} da tablatura, {extras} ataques fortes a mais, "
                  f"{len(velhas)} do automático), acordes {sum(1 for n in limpa if n[4] >= 0)}, longas {sum(1 for n in limpa if n[5] > 0)}, com efeito {sum(1 for n in limpa if len(n) > 6 and n[6])}")
        elif so != "acordes3" and not medir:
            print("    NÃO gravado: a guitarra da tablatura não bate bem com esta gravação. As notas continuam as automáticas;")
            da_tab = [{"t": n[4], "p": float(n[1]), "acorde": bool(ac), "fx": ef, "m": n[3], "pos": e[0], "sg": e[1], "alt": e[2], "seg": e[3]}
                      for n, ac, ef, e in zip(ng, acordes, efs, escrita) if ok_m[n[3]]]
            if "gtr0" not in G:
                G["gtr0"] = [list(n) for n in auto]
            pegou, mudou = emprestar(auto, da_tab, lambda t: ok_m[compasso_de(t)])
            J["notas"][0] = auto
            feito["guitarra_pistas"] = tab.get("fonte", "")
            print(f"    só as pistas vieram da tablatura: {pegou} de {len(auto)} notas ({mudou} mudaram de pista).")

    # ---------------- teclado ----------------
    # Teclado de verdade: as notas continuam as do som; a altura vem do que está escrito para o teclado (a nota
    # mais aguda de cada tempo, que é a melodia da mão direita). Sem teclado, o lugar toca a voz: as notas vêm
    # da voz principal escrita, levadas ao ataque no som da voz, onde ela bate com a gravação.
    voz = J.get("fontes", {}).get("teclado") == "vocals"      # sem teclado: o lugar do teclado toca a voz
    if voz:      # a voz principal (a de apoio e a harmonia ficam de fora)
        kts = [t for t in tab["tracks"] if not t["perc"] and any(x in t["name"].lower() for x in ("vocal", "voice"))
               and not any(x in t["name"].lower() for x in ("backing", "harmony", "choir"))]
    else:
        kts = [t for t in tab["tracks"] if not t["perc"] and any(x in (t["instrument"] + " " + t["name"]).lower() for x in ("piano", "organ", "keyboard", "clav", "rhodes"))
               and not any(x in (t["instrument"] + " " + t["name"]).lower() for x in ("vocal", "voice", "guitar", "bass"))]
    if so == "acordes3":
        # O mesmo no teclado de verdade (não na voz): acorde do som com 3 notas escritas ou mais no piano vira
        # acorde de 3 no Expert do estilo clássico. Nenhuma nota é refeita.
        if not voz and kts and J.get("fontes", {}).get("teclado") == "piano":
            esc = []
            for i in range(n_ms):
                if not ok_m[i]:
                    continue
                for t in kts:
                    if i >= len(t["measures"]) or not t["measures"][i]["len"]:
                        continue
                    m = t["measures"][i]
                    for b in m["beats"]:
                        alt = [x for x in b["n"] if x is not None]
                        if not (b["tie"] or b["dead"] or not alt):
                            esc.append((tempo(i, b["p"] / m["len"]), tuple(alt)))
            et = np.array([e[0] for e in esc]) if esc else np.array([1e9])
            ns, feitos = J["notas"][2], 0
            for n in ns:
                while len(n) < 10:
                    n.append({4: -1, 5: 0.0, 6: 0, 7: min(3, n[1]), 8: min(2, n[1]), 9: -1}[len(n)])
                n[9] = -1
                if n[4] < 0:
                    continue
                perto = [e[1] for x, e in zip(et, esc) if abs(x - n[0]) <= 0.06]
                alt = sum(perto, ())
                if not perto or not (len({x % 12 for x in alt}) >= 3 or (len(set(alt)) >= 3 and n[2] == 0)):
                    continue
                lo, hi = min(n[1], n[4]), max(n[1], n[4])
                n[9] = lo + 1 if hi - lo == 2 else (hi + 1 if hi < 4 else lo - 1)
                feitos += 1
            print(f"  teclado: acordes de 3 notas no Expert: {feitos} de {sum(1 for n in ns if n[4] >= 0)} acordes")
        if not medir:
            (pasta / "notas.json").write_text(json.dumps(J, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            print("    gravado")
        return
    if so in (None, "teclado") and J.get("fontes", {}).get("teclado") in ("piano", "vocals"):
        auto = G["keys"] if (feito.get("teclado_pistas") or feito.get("voz_pistas")) and "keys" in G else J["notas"][2]
        da_tab = []
        for i in range(n_ms if kts else 0):
            if not ok_m[i]:
                continue
            t = max(kts, key=lambda t: len(t["measures"][i]["beats"]) if i < len(t["measures"]) else 0)
            if i >= len(t["measures"]) or not t["measures"][i]["len"]:
                continue
            m = t["measures"][i]
            for b in m["beats"]:
                alturas = [x for x in b["n"] if x is not None]
                d = b["d"] / m["len"] * (Sal[i + 1] - Sal[i])
                if b["tie"] and da_tab and da_tab[-1]["m"] >= i - 1:      # ligadura: a nota anterior continua
                    da_tab[-1]["d"] += d
                    continue
                if b["tie"] or b["dead"] or not alturas:
                    continue
                da_tab.append({"t": tempo(i, b["p"] / m["len"]), "p": float(max(alturas)), "acorde": False, "fx": 0, "m": i, "d": d,
                               "pos": b.get("p0", b["p"]), "sg": m.get("sg"), "alt": tuple(alturas), "seg": seg[i]})
        da_tab = [n for n in da_tab if 0 <= n["t"] < J["duracao"]]
        print(f"  {'voz' if voz else 'teclado'}: {len(da_tab)} notas na tablatura ({len(kts)} faixas: {', '.join(t['name'][:30] for t in kts) or 'nenhuma'}); automático {len(auto)} notas")
        if True:
            if "keys" not in G and not medir:
                G["keys"] = [list(n) for n in auto]
            # As notas continuam as do som; a altura vem da tablatura onde há nota escrita a até 70 ms (a mais
            # aguda do tempo, que é a melodia), e do som no resto. O compasso é o da tablatura.
            auto = [list(n) for n in auto]
            tt = np.array([d["t"] for d in da_tab]) if da_tab else np.array([1e9])
            alturas, nv_fixo, d_fixo = {}, {}, {}
            for k, n in enumerate(auto if da_tab else []):
                j = int(np.argmin(np.abs(tt - n[0])))
                if abs(tt[j] - n[0]) <= 0.07 and ok_m[compasso_de(n[0])]:
                    alturas[k] = da_tab[j]["p"]
            if da_tab:
                # Voz escrita: cada sílaba da tablatura vira nota, levada ao ataque no som da voz (como a guitarra
                # e o baixo). Só onde as notas escritas acham o som; no resto fica a voz achada pelo som.
                ng = [[d["t"], d["p"], d["d"], d["m"]] for d in da_tab]
                fxv = P.Faixa(librosa.load(str(pasta / "teclado.mp3"), sr=P.SR, mono=True)[0])
                tv, sv = P.ataques_fluxo(fxv, None, 0.1)
                tv = P.no_ataque(fxv.y, tv, 80, 8000)
                cand = sorted(list(zip(tv, sv)) + [(n[0], max(0.5, min(1.5, n[3]))) for n in auto])
                ach = A.encaixar(ng, np.array([c[0] for c in cand]), np.array([c[1] for c in cand]))
                mudou_r, dp0, dp1 = A.regular(ng, ach)      # ritmo regular, como no baixo e na guitarra
                print(f"    ritmo: {mudou_r} notas trazidas para até {A.FOLGA * 1000:.0f} ms do escrito; intervalo entre vizinhas (tocado - escrito) de {dp0:.0f} para {dp1:.0f} ms de desvio-padrão")
                cv = np.array([d["m"] for d in da_tab])
                ok_v = np.zeros(n_ms, bool)
                for m in range(n_ms):
                    j = (cv >= m - 4) & (cv <= m + 4)
                    ok_v[m] = ok_m[m] and j.sum() >= 4 and ach[j].mean() >= A.BOM
                tem = np.bincount(cv, minlength=n_ms)
                cheio = np.array([tem[max(0, m - 1):m + 2].sum() > 0 for m in range(n_ms)])
                usa = [ok_v[d["m"]] for d in da_tab]
                dentro = sum(1 for n in auto if ok_v[compasso_de(n[0])] and cheio[compasso_de(n[0])])
                # o automático contra a tablatura, só onde ela vale e achou o som (acerta: nota do automático que
                # a tablatura tem; acha: nota da tablatura que o automático tem), a 50 ms
                vt = np.array(sorted(n[4] for n, u, a_ in zip(ng, usa, ach) if u and a_))
                at_ = np.array(sorted(n[0] for n in auto if ok_v[compasso_de(n[0])] and cheio[compasso_de(n[0])]))
                casa = sum(1 for x in at_ if len(vt) and np.min(np.abs(vt - x)) <= 0.05)
                acha = sum(1 for x in vt if len(at_) and np.min(np.abs(at_ - x)) <= 0.05)
                print(f"    {'voz escrita' if voz else 'teclado escrito'}: {100 * ach.mean():.0f}% das notas acharam o som; vale em {ok_v.sum()} de {n_ms} compassos (pelo baixo {int(ok_m.sum())}); "
                      f"ali a tablatura tem {sum(usa)} notas e o automático {dentro} (acerta {100 * casa / max(1, len(at_)):.0f}%, acha {100 * acha / max(1, len(vt)):.0f}%)")
                if ok_v.mean() >= 0.5 and sum(usa) >= 0.3 * len(auto):
                    novas = []
                    for d, n, u in zip(da_tab, ng, usa):
                        if u:
                            # no teclado de verdade, duas notas escritas ou mais no mesmo tempo são acorde (a pista
                            # do acorde é escolhida depois, em pistas_som.teclado)
                            novas.append(([round(n[4], 3), 0, 1, round(n[5], 3), 0 if not voz and len(set(d["alt"])) >= 2 else -1, 0.0], d))
                    fica = [n for n in auto if not (ok_v[compasso_de(n[0])] and cheio[compasso_de(n[0])])]
                    todas = sorted([(list(n), None) for n in fica] + novas, key=lambda x: x[0][0])
                    limpa = []
                    for n, d in todas:      # nota dobrada (duas sílabas no mesmo ataque, emenda com o automático)
                        if limpa and n[0] - limpa[-1][0][0] < 0.06:
                            continue
                        limpa.append((n, d))
                    auto = [n for n, _ in limpa]
                    alturas = {k: d["p"] for k, (_, d) in enumerate(limpa) if d}
                    nv_fixo = {k: T.nivel_tab(d["pos"], d["sg"], d["seg"]) for k, (_, d) in enumerate(limpa) if d}
                    d_fixo = {k: d["d"] for k, (_, d) in enumerate(limpa) if d}
                    print(f"    {'voz' if voz else 'teclado'}: {len(novas)} notas da tablatura, {len(fica)} do automático (onde a tablatura não vale)")
                    feito["teclado_trechos"] = [[round(max(0.0, Sal[m]), 2), round(Sal[m + 1], 2)] for m in range(n_ms) if ok_v[m] and cheio[m]]
                else:
                    feito.pop("teclado_trechos", None)
                    print(f"    {'a voz escrita' if voz else 'o teclado escrito'} não bate bem com a gravação: ficam as notas achadas no som, com a altura escrita onde houver.")
            J["notas"][2] = auto
            if PS.teclado(pasta, J, medir, compasso=compasso_de, alturas=alturas, voz=voz, niveis=nv_fixo, caudas=d_fixo):
                feito["voz_pistas" if voz else "teclado_pistas"] = tab.get("fonte", "")
                print(f"    gravado: {'voz' if voz else 'teclado'} com pistas e níveis novos ({len(alturas)} notas com a altura da tablatura)")

    # ---------------- bateria ----------------
    dts = [t for t in tab["tracks"] if t["perc"]]
    if dts and so in (None, "bateria"):
        # a faixa de bateria é a que tem mais peças do kit (a de percussão auxiliar só tem pandeiro, palmas...)
        dt = max(dts, key=lambda t: sum(1 for m in t["measures"] for x in m["beats"] for v in x["n"] if v in PECA))
        auto = G["drums"] if feito.get("bateria") and "drums" in G else J["notas"][3]
        hits = []
        for i, m in enumerate(dt["measures"][:n_ms]):
            if not m["len"] or not ok_m[i]:
                continue
            for b in m["beats"]:
                f = b.get("fx") or {}
                g, ac = f.get("g") or [0] * len(b["n"]), f.get("a") or [0] * len(b["n"])
                for l in sorted({PECA[x] for x in b["n"] if x in PECA}):
                    t = tempo(i, b["p"] / m["len"])
                    ks = [k for k, x in enumerate(b["n"]) if PECA.get(x) == l]
                    # fantasma: todas as peças dessa pista tocadas bem fraco; acento: alguma tocada forte
                    ef = (A.GHOST if all(k < len(g) and g[k] for k in ks) else 0) | (A.ACENTO if any(k < len(ac) and ac[k] for k in ks) else 0)
                    if 0 <= t < J["duracao"]:
                        hits.append((t, l, ef, T.nivel_tab(b.get("p0", b["p"]), m.get("sg"), seg[i], bool(ef & A.GHOST), arejar=False)))
        fxd = P.Faixa(librosa.load(str(pasta / "bateria.mp3"), sr=P.SR, mono=True)[0])
        to, so_ = P.ataques_fluxo(fxd, None, 0.1)
        to = np.array(P.no_ataque(fxd.y, to, 30, 10000))
        saida = [(list(n) + [-1, 0.0])[:6] for n in auto]      # notas antigas da bateria tinham 5 campos
        efk, nvk = {}, {}
        at = np.array([n[0] for n in saida])
        usados = set()
        igual = troca = nova = sem = 0
        sem_l = {}
        novas = []
        pares = []      # (momento escrito, batida do automático que casou com ele)
        for t, l, ef, nv in hits:
            a, b = bisect.bisect_left(at, t - A.SNAP), bisect.bisect_right(at, t + A.SNAP)
            ks = [k for k in range(a, b) if k not in usados and saida[k][1] == l]
            if ks:
                k = min(ks, key=lambda k: abs(at[k] - t))
                usados.add(k)
                efk[k] = ef
                nvk[k] = nv
                pares.append((t, k))
                igual += 1
                continue
            a2, b2 = bisect.bisect_left(at, t - A.LONGE), bisect.bisect_right(at, t + A.LONGE)
            ks = [k for k in range(a2, b2) if k not in usados and saida[k][1] == l]
            if ks:      # a mesma peça um pouco mais longe: dentro do compasso o andamento oscila
                k = min(ks, key=lambda k: abs(at[k] - t))
                usados.add(k)
                efk[k] = ef
                nvk[k] = nv
                pares.append((t, k))
                igual += 1
                continue
            ks = [k for k in range(a, b) if k not in usados and abs(at[k] - t) <= 0.035
                  and not any(abs(h[0] - at[k]) <= A.SNAP and h[1] == saida[k][1]
                              for h in hits[bisect.bisect_left(hits, (at[k] - 0.06, -1)):bisect.bisect_right(hits, (at[k] + 0.06, 9))])]
            if ks:
                k = min(ks, key=lambda k: abs(at[k] - t))
                usados.add(k)
                saida[k][1] = l
                efk[k] = ef
                nvk[k] = nv
                pares.append((t, k))
                troca += 1
                continue
            if len(to) and np.min(np.abs(to - t)) <= 0.04:
                tn = float(to[int(np.argmin(np.abs(to - t)))])
                if not any(abs(n["t"] - tn) < 0.03 and n["l"] == l for n in novas[-6:]):
                    novas.append({"t": tn, "t0": tn, "te": t, "s": 0.6, "l": l, "fx": ef, "nt": nv})
                    nova += 1
                continue
            sem += 1
            sem_l[l] = sem_l.get(l, 0) + 1
        sobra = sum(1 for k, n in enumerate(saida) if k not in usados and ok_m[compasso_de(n[0])])
        confirmadas = [[round(float(at[k]), 3), saida[k][1]] for _, k in pares]      # antes de mexer no momento e na ordem
        # Ritmo regular, como no baixo e na guitarra: a batida que casou com a tablatura fica a até FOLGA do ritmo
        # escrito (descontado o desvio de quem está em volta, que é do alinhamento), e as peças escritas juntas
        # saem juntas. Em Slow Ride, 13% das batidas escritas juntas estavam a mais de 30 ms uma da outra no som.
        def espalhadas():
            g = {}
            for t, k in pares:
                g.setdefault(round(t, 4), []).append(saida[k][0])
            sp = np.array([max(v) - min(v) for v in g.values() if len(v) > 1])
            return 100 * float(np.mean(sp > 0.03)) if len(sp) else 0.0
        if pares:
            pt = np.array([t for t, _ in pares])
            dv = np.array([at[k] for _, k in pares]) - pt
            med = np.array([np.median(dv[max(0, bisect.bisect_left(pt, x - 1.0)):bisect.bisect_right(pt, x + 1.0)]) for x in pt])
            res = dv - med
            alvo = pt + med + np.clip(res, -A.FOLGA, A.FOLGA)
            antes_sp = espalhadas()
            grupo = {}
            for (t, k), x in zip(pares, alvo):
                grupo.setdefault(round(t, 4), []).append(x)
            mudou = 0
            for (t, k), x in zip(pares, alvo):
                novo = round(float(np.mean(grupo[round(t, 4)])), 3)
                mudou += int(abs(novo - saida[k][0]) > 0.0015)
                saida[k][0] = novo
            for n in novas:      # a batida nova que cai junto de uma escrita no mesmo instante sai com ela
                if round(n["te"], 4) in grupo:
                    n["t"] = round(float(np.mean(grupo[round(n["te"], 4)])), 3)
            print(f"  bateria, ritmo: {mudou} de {len(pares)} batidas acertadas; fora do ritmo escrito por mais de {A.FOLGA * 1000:.0f} ms: {100 * np.mean(np.abs(res) > A.FOLGA):.0f}% -> 0%; "
                  f"peças escritas juntas a mais de 30 ms uma da outra: {antes_sp:.0f}% -> {espalhadas():.0f}%")
        print(f"  bateria: {len(hits)} batidas na tablatura; {igual} iguais ao automático, {troca} com a peça corrigida, {nova} novas (com ataque no som), "
              f"{sem} sem ataque no som (ficaram de fora; por pista {dict(sorted(sem_l.items()))}); automático tem {sobra} batidas que a tablatura não tem (ficam)")
        if not medir and len(hits) and (igual + troca) >= 0.5 * len(hits):
            todos = [{"t": n[0], "s": n[3], "l": n[1]} for n in saida] + novas
            P.niveis(todos, J["batidas"], chimbal=True)
            # Nível pela tablatura (posição escrita no compasso e andamento real), nas batidas que ela confirma.
            # O chimbal e a condução fracos continuam fora do Fácil.
            med = float(np.median([n[3] for n in saida])) if saida else 0.0
            ant_niv = [sum(1 for n in saida if n[2] == q) for q in range(3)]
            for k, nv in nvk.items():
                saida[k][2] = max(nv, 1) if saida[k][1] in (2, 3) and saida[k][3] < 0.9 * med else nv
            for n in novas:
                n["n"] = n["nt"]
            print(f"  níveis da bateria (fácil/médio/difícil): antes {ant_niv}, agora {[sum(1 for n in saida if n[2] == q) for q in range(3)]}")
            for k, ef in efk.items():
                if ef:
                    saida[k].append(ef)
            saida += [[round(n["t"], 3), n["l"], n["n"], 0.6, -1, 0.0] + ([n["fx"]] if n["fx"] else []) for n in novas]
            for n in saida:
                if len(n) > 6 and n[6] & A.GHOST:
                    n[2] = max(n[2], 1)      # nota fantasma não entra no nível fácil
            saida.sort(key=lambda n: (n[0], n[1]))
            limpa = []
            for n in saida:
                if any(o[1] == n[1] and n[0] - o[0] < 0.03 for o in limpa[-5:]):
                    continue
                limpa.append(n)
            if "drums" not in G:
                G["drums"] = auto
            # o que a tablatura confirmou, no momento em que soa (antes do ritmo regular): gabarito de bateria_modelo.py
            G["drums_tab"] = sorted(confirmadas + [[round(n["t0"], 3), n["l"]] for n in novas])
            juntos = T.chimbal_junto(limpa)      # chimbal junto com bumbo ou caixa: no Fácil e no Médio ficam o bumbo ou a caixa
            J["chimbal_junto"] = True
            print(f"  {juntos} chimbais junto com bumbo ou caixa foram para o Difícil")
            J["notas"][3] = limpa
            feito["bateria"] = tab.get("fonte", "")
            # onde a tablatura da bateria valeu, em segundos (serve de gabarito a ferramentas/bateria_modelo.py)
            tr = []
            for m in range(n_ms):
                if ok_m[m] and m < len(dt["measures"]) and dt["measures"][m]["len"]:
                    if tr and abs(tr[-1][1] - Sal[m]) < 1e-6:
                        tr[-1][1] = Sal[m + 1]
                    else:
                        tr.append([Sal[m], Sal[m + 1]])
            feito["bateria_trechos"] = [[round(max(0.0, x), 2), round(y, 2)] for x, y in tr if y > 0]
            print(f"    gravado: bateria {len(auto)} -> {len(limpa)} batidas, fantasmas {sum(1 for n in limpa if len(n) > 6 and n[6] & 1)}, acentos {sum(1 for n in limpa if len(n) > 6 and n[6] & 2)}")
        elif not medir:
            print("    NÃO gravado: a bateria da tablatura não bate bem com esta gravação.")

    if not medir:
        guardado.write_text(json.dumps(G, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        (pasta / "notas.json").write_text(json.dumps(J, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        sys.path.insert(0, str(AQUI / "ferramentas"))
        import nomes
        nomes.atualizar()   # o selo de origem das notas, no lista.json
        if so in (None, "guitarra", "teclado"):      # guitarra e teclado regravados saem sem os campos do estilo clássico: refaz
            import depois_classico
            depois_classico.refazer(nome)


if __name__ == "__main__":
    main()
