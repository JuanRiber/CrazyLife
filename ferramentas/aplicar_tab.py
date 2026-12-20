"""Usa uma tablatura com ritmo (lida no navegador e guardada em partituras/<pasta>/songsterr.json) para
corrigir o baixo de uma música já preparada.

O som continua mandando no momento de cada nota: a tablatura diz QUAIS notas existem (compasso, posição e
altura); cada uma é levada ao ataque mais próximo no som do baixo (até 50 ms). Nota da tablatura sem ataque
no som fica no momento previsto pela tablatura. Com isso entram as notas que o detector não ouve (baixo
distorcido, galope) e saem as que eram bumbo vazado na faixa do baixo.

Os tempos de cada compasso vêm da sincronização da tablatura com a gravação; o programa acha sozinho o
deslocamento em relação ao nosso arquivo e corrige compasso por compasso. Onde a tablatura não bate com o
som (outra versão da música, trecho diferente), fica o baixo automático.

Uso:  .venv/bin/python ferramentas/aplicar_tab.py <pasta-da-musica> [--faixa N] [--medir]
  --faixa N   número da faixa do baixo na tablatura (sem isso, a primeira que for baixo)
  --medir     só mostra as medidas; não grava nada
O baixo anterior fica guardado em notas.antes-tab.json.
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
import librosa
import numpy as np
import preparar as P
import pistas_tab as T

SNAP = 0.05        # s: a nota da tablatura vai para o ataque do som que estiver a até isso
BOM = 0.55         # parte das notas de um trecho que precisa achar ataque no som para a tablatura valer
RITMO = 0.75       # sem a altura confirmada, o trecho vale se esta parte das notas acha ataque E dos ataques fortes tem nota
ECO = 0.15         # s: ataque forte a menos disso de uma nota escrita é eco dela (slide, vibrato), não nota nova
LONGE = 0.11       # s: segunda chance, só para ataque forte que ficou sem nota
PASSO = 0.005
FOLGA = 0.02       # s: o quanto a nota encaixada pode sair do ritmo escrito, depois de descontado o desvio do trecho


def expandir(n, flags):
    """Ordem em que os compassos são tocados, seguindo os sinais de repetição e as casas de 1ª e 2ª vez."""
    ordem, i, ini, vez, casa, dentro, guarda = [], 0, 0, 1, None, True, 0
    while i < n and guarda < 20 * n:
        guarda += 1
        f = flags.get(str(i), {})
        if (f.get("repeatStart") and (i != ini or not dentro)) or (not dentro and i == ini and "alternateEnding" not in f and f.get("repeat")):
            ini, vez, casa, dentro = i, 1, None, True
        if "alternateEnding" in f:
            casa = f["alternateEnding"]
        if not (dentro and casa is not None and vez not in casa):   # casa de outra vez: pula
            ordem.append(i)
        if f.get("repeat") and dentro:
            if vez < f["repeat"]:
                vez += 1
                casa = None
                i = ini
                continue
            dentro, casa = False, None      # acabou a repetição: o que vem depois (casa da última vez) toca direto
            ini = i + 1
        i += 1
    return ordem


def suingar(tab, flags):
    """Onde a tablatura marca "triplet feel", a colcheia do contratempo é tocada atrasada (2/3 do tempo em vez
    da metade). Sem isso a nota fica uns 70 ms antes do som e não acha o ataque."""
    feel, n = None, max(len(t["measures"]) for t in tab["tracks"])
    for i in range(n):
        f = flags.get(str(i), {})
        if "tripletFeel" in f:
            feel = f["tripletFeel"]
        u = {"8th": 0.25, "16th": 0.125}.get(feel)
        if not u:
            continue

        def sw(x):
            q, fr = divmod(x / u, 1.0)
            if abs(fr * 4 - round(fr * 4)) > 0.02:      # quiáltera escrita: já está no lugar
                return x
            return (q + (fr * 4 / 3 if fr <= 0.5 else 2 / 3 + (fr - 0.5) * 2 / 3)) * u

        for t in tab["tracks"]:
            if i < len(t["measures"]):
                for x in t["measures"][i]["beats"]:
                    ini, fim = sw(x["p"]), sw(x["p"] + x["d"])
                    x["p"], x["d"] = ini, max(fim - ini, 1e-4)


def sinais(tab, rep):
    """Sinais de repetição e de suingue da tablatura: vêm junto (alternativas) ou do arquivo de repetições."""
    if "flags" in tab:
        return tab["flags"]
    if rep.exists():
        R = json.loads(rep.read_text(encoding="utf-8"))
        R = json.loads(R) if isinstance(R, str) else R
        r = R.get(str(tab.get("songId")))
        if r and r.get("revisionId") == tab.get("revisionId"):
            return r["flags"]
    return {}


# Efeitos de cada nota, somados num número (7º campo da nota no notas.json; o jogo lê os bits)
GHOST, ACENTO, SLAP, POP, LIGADA, SLIDE, BEND, VIBRATO, ABAFADA, HARMONICO = 1, 2, 4, 8, 16, 32, 64, 128, 256, 512


def efeito(b, ant=None):
    """Efeitos de um tempo da tablatura. ant é o tempo anterior da mesma faixa: hammer-on, pull-off e slide
    ligado são marcados na nota de onde saem, e quem não leva palhetada é a nota seguinte."""
    f, a = b.get("fx") or {}, (ant or {}).get("fx") or {}
    m = 0
    if b.get("ghost"): m |= GHOST
    if f.get("ac"): m |= ACENTO
    if f.get("slap"): m |= SLAP
    if f.get("pop"): m |= POP
    if a.get("hp") or a.get("sl") == "legato": m |= LIGADA
    if f.get("sl"): m |= SLIDE
    if f.get("bd"): m |= BEND
    if f.get("vb") or f.get("tb") or f.get("tl"): m |= VIBRATO
    if f.get("pm") or b.get("dead"): m |= ABAFADA
    if f.get("hm"): m |= HARMONICO
    return m


class Nota(list):
    """[t, altura, duração, compasso] e, à parte, os efeitos (fx), a posição escrita no compasso (pos), a
    fórmula do compasso (sg) e as alturas tocadas juntas (alt)."""
    fx = 0
    pos = 0.0
    sg = None
    alt = ()


def notas_tab(tab, faixa, pontos):
    """Notas da faixa em segundos do vídeo sincronizado: [t, altura, duração, compasso]."""
    ms = tab["tracks"][faixa]["measures"]
    S = list(pontos[:len(ms) + 1])
    seg = (S[-1] - S[-2]) / ms[len(S) - 2]["len"] if len(S) >= 2 and ms[len(S) - 2]["len"] else 2.0
    while len(S) < len(ms) + 1:      # compassos depois do último ponto: mesmo andamento do último medido
        S.append(S[-1] + ms[len(S) - 1]["len"] * seg)
    out, ant = [], None
    for i, m in enumerate(ms):
        if not m["len"]:
            continue
        dur = S[i + 1] - S[i]
        for b in m["beats"]:
            d = b["d"] / m["len"] * dur
            if b["tie"] and out:
                out[-1][2] += d      # ligadura: a nota anterior continua soando
                out[-1].fx |= efeito(b) & (BEND | VIBRATO | SLIDE)
                ant = b
                continue
            alt = [x for x in b["n"] if x is not None]
            if not alt:          # abafada sem casa escrita (o "x" da tablatura): não tem altura, não vira nota
                ant = b
                continue
            n = Nota([S[i] + b["p"] / m["len"] * dur, min(alt), d, i])
            n.fx = efeito(b, ant)
            n.pos, n.sg, n.alt = b.get("p0", b["p"]), m.get("sg"), tuple(b["n"])
            out.append(n)
            ant = b
    return out, S


def curva_ataques(fx):
    """Curva de ataques do baixo (grave até 1 kHz e estalo de 1 a 5 kHz, o maior dos dois) e os ataques dela."""
    def fluxo(fmin, fmax):
        S = librosa.feature.melspectrogram(y=fx.y, sr=P.SR, hop_length=P.HOP, n_mels=128, fmin=fmin, fmax=fmax)
        e = librosa.onset.onset_strength(S=librosa.power_to_db(S, ref=np.max), sr=P.SR, hop_length=P.HOP, lag=2, max_size=3)
        return e / (np.percentile(e, 99) + 1e-9)
    lo, hi = fluxo(0, 1000), fluxo(1000, 5000)
    tl, sl = P.picos_curva(lo, P.FPS, 0.1, 0.05)
    th, sh = P.picos_curva(hi, P.FPS, 0.15, 0.05)
    tl = P.no_ataque(fx.y, tl, 30, 1000)
    th = P.no_ataque(fx.y, th, 1000, 5000)
    cand = sorted(zip(list(tl) + list(th), list(sl) + list(sh)))
    return np.maximum(lo, hi), np.array([c[0] for c in cand]), np.array([c[1] for c in cand])


def pontuar(env, ts, desloc):
    """Média da curva de ataques nos momentos das notas, para cada deslocamento."""
    out = []
    for d in desloc:
        f = np.round((ts + d + 0.02) * P.FPS).astype(int)      # a curva tem o pico uns 20 ms depois do ataque
        f = f[(f >= 1) & (f < len(env) - 1)]
        out.append(float(np.maximum(env[f - 1], np.maximum(env[f], env[f + 1])).mean()) if len(f) else 0.0)
    return np.array(out)


def mapa_alturas(caminho):
    """Por quadro, quanto cada uma das 12 notas (dó, dó#, ...) está soando no baixo, pela rede do Basic Pitch."""
    mo, _ = P.basic_pitch(caminho, True)
    N = mo["note"]
    pc = np.zeros((N.shape[0], 12), np.float32)
    for k in range(N.shape[1]):
        pc[:, (k + 21) % 12] = np.maximum(pc[:, (k + 21) % 12], N[:, k])
    return pc


def nota_altura(pc, ts, cl, desloc):
    """Para cada deslocamento: em média, quanto a nota da tablatura está soando no som 70 ms depois do ataque."""
    out = []
    for d in desloc:
        f = np.round((ts + d + 0.07) * P.FPS_BP).astype(int)
        ok = (f >= 0) & (f < len(pc))
        out.append(float(pc[f[ok], cl[ok]].mean()) if ok.any() else 0.0)
    return np.array(out)


BLOCO = 16     # compassos por trecho no alinhamento


def pontos_grade(tab, faixa, pc, batidas):
    """Começo de cada compasso no nosso arquivo, sem depender do vídeo sincronizado da tablatura: cada
    tempo (semínima) da tablatura cai numa batida nossa. Serve quando a tablatura foi sincronizada com outra
    gravação (outro andamento) ou quando a nossa tem trechos a mais (versão estendida): por trecho de
    compassos procura em que batida ele começa, e os trechos só podem andar para a frente."""
    ms = tab["tracks"][faixa]["measures"]
    n_ms = len(ms)
    ini = np.concatenate([[0.0], np.cumsum([m["len"] * 4 for m in ms])])     # em semínimas
    bt = np.asarray(batidas, float)
    if len(bt) < 16 or n_ms < 8:
        return None
    passo = float(np.median(np.diff(bt)))

    def tempo(i):      # batida (fracionária, pode passar das pontas) -> segundos
        i = np.asarray(i, float)
        return np.where(i < 0, bt[0] + i * passo, np.where(i > len(bt) - 1, bt[-1] + (i - len(bt) + 1) * passo,
                        np.interp(i, np.arange(len(bt)), bt)))

    pos, cl, comp = [], [], []
    for i, m in enumerate(ms):
        for x in m["beats"]:
            if not x["tie"] and x["n"] and min(x["n"]) is not None:
                pos.append(ini[i] + x["p"] * 4); cl.append(int(min(x["n"])) % 12); comp.append(i)
    pos, cl, comp = np.array(pos), np.array(cl), np.array(comp)
    PASSO_B = 8
    melhor = None
    for r in (1.0, 2.0, 0.5):      # a batida que o Madmom achou pode ser o dobro ou a metade da semínima da tablatura
        ks = np.arange(-int(ini[-1] * r) - 8, len(bt) + 8)
        blocos, pontos = [], []
        for a0 in range(0, n_ms, PASSO_B):
            j = (comp >= a0) & (comp < a0 + BLOCO)
            if j.sum() < 8:
                blocos.append(None); continue
            t = tempo(ks[:, None] + r * pos[j][None, :])
            f = np.round((t + 0.07) * P.FPS_BP).astype(int)
            ok = (f >= 0) & (f < len(pc))
            g = (pc[np.clip(f, 0, len(pc) - 1), cl[j][None, :]] * ok).sum(1) / j.sum()
            blocos.append(g - np.median(g))
        vivos = [g for g in blocos if g is not None]
        if len(vivos) < 2:
            continue
        # caminho: mesma batida de começo de um trecho para o outro, ou um salto para a frente (com multa)
        multa = 0.5 * float(np.mean([g.max() for g in vivos]))
        acum, volta = vivos[0].copy(), []
        for g in vivos[1:]:
            antes = np.maximum.accumulate(acum)
            de = np.zeros(len(ks), int)
            arg = np.zeros(len(ks), int)
            m_i = 0
            for i in range(len(ks)):
                if acum[i] > acum[m_i]:
                    m_i = i
                arg[i] = m_i
            fica = acum >= antes - multa
            de = np.where(fica, np.arange(len(ks)), arg)
            acum = g + np.where(fica, acum, antes - multa)
            volta.append(de)
        k = int(np.argmax(acum))
        total = float(acum[k])
        caminho = [k]
        for de in reversed(volta):
            k = int(de[k]); caminho.append(k)
        caminho = caminho[::-1]
        if melhor is None or total > melhor[0]:
            kb, v = [], 0
            for g in blocos:
                if g is None:
                    kb.append(None)
                else:
                    kb.append(int(ks[caminho[v]])); v += 1
            melhor = (total, r, kb)
    if melhor is None:
        return None
    _, r, kb = melhor
    ult = next(k for k in kb if k is not None)
    for i in range(len(kb)):      # trecho sem notas: segue o vizinho
        if kb[i] is None:
            kb[i] = ult
        ult = kb[i]
    pts = [float(tempo(kb[min(i // PASSO_B, len(kb) - 1)] + r * ini[i])) for i in range(n_ms + 1)]
    for i in range(1, len(pts)):      # no salto entre trechos o compasso não pode andar para trás
        pts[i] = max(pts[i], pts[i - 1] + 1e-3)
    return pts


def alinhar(tab, faixa, pc, env, batidas=None):
    """Acha o tempo de cada nota da tablatura no nosso arquivo.
    A tablatura vem sincronizada com uma gravação (às vezes várias). A nossa pode começar em outro ponto e
    até tocar noutra velocidade (remaster): medido no Phantom of the Opera, 0,7% mais lenta, 3 s de diferença
    no fim. Por isso: (1) em trechos de 16 compassos, acha o deslocamento em que as alturas da tablatura
    batem com o som; (2) passa uma reta por esses deslocamentos (trecho repetitivo engana e fica fora da
    reta); (3) refina cada trecho perto da reta, com alturas e ataques."""
    n_ms = len(tab["tracks"][faixa]["measures"])
    grosso = np.arange(-25, 25, 0.02)
    melhor = None
    vistos = set()
    videos = [v for v in tab["video"] if v.get("points")]
    grade = pontos_grade(tab, faixa, pc, batidas) if batidas is not None else None
    if grade:
        videos.append({"points": grade, "videoId": "grade"})      # tem de ser o último: só entra se os vídeos não servem
    for v in videos:
        pts = v["points"]
        if v.get("videoId") == "grade" and melhor is not None and melhor[0][0] >= 0.9:
            continue
        chave = tuple(round(x, 1) for x in pts[:40])
        if len(pts) < 8 or abs(len(pts) - n_ms) > 6 or chave in vistos:
            continue
        vistos.add(chave)
        notas, S = notas_tab(tab, faixa, pts)
        ts = np.array([n[0] for n in notas])
        cl = np.array([int(n[1]) % 12 for n in notas])
        comp = np.array([n[3] for n in notas])
        B = []
        for a in range(0, n_ms, BLOCO // 2):
            j = (comp >= a) & (comp < a + BLOCO)
            if j.sum() < 12:
                continue
            g = nota_altura(pc, ts[j], cl[j], grosso)
            k = int(np.argmax(g))
            B.append((float(ts[j].mean()), float(grosso[k]), float(g[k] - np.median(g)), a))
        if len(B) < 2:
            continue
        bt, bo, bc = (np.array([b[i] for b in B]) for i in range(3))
        reta = None
        for i in range(len(B)):
            for k in range(i + 1, len(B)):
                a1 = (bo[k] - bo[i]) / (bt[k] - bt[i])
                if abs(a1) > 0.06:      # mais de 6% de diferença de velocidade não é a mesma gravação
                    continue
                dentro = np.abs(bo - (bo[i] + a1 * (bt - bt[i]))) < 0.15
                nota = (int(dentro.sum()), float(bc[dentro].sum()))
                if reta is None or nota > reta[0]:
                    reta = (nota, a1, bo[i] - a1 * bt[i], dentro)
        if reta is None:
            continue
        (n_dentro, soma), a1, b0, dentro = reta
        a1, b0 = np.polyfit(bt[dentro], bo[dentro], 1) if n_dentro >= 2 else (a1, b0)
        nota = (n_dentro / len(B), soma)
        if melhor is None or nota > melhor[0]:
            melhor = (nota, a1, b0, notas, S, B, v.get("videoId"))
            alinhar.pts = pts
    if melhor is None:
        raise SystemExit("Não deu para alinhar a tablatura com o som.")
    (parte, _), a1, b0, notas, S, B, vid = melhor
    ts = np.array([n[0] for n in notas])
    cl = np.array([int(n[1]) % 12 for n in notas])
    comp = np.array([n[3] for n in notas])
    # Linha de baixo repetitiva: o melhor deslocamento de um trecho pode ser a reta mais um número inteiro de
    # compassos, e o trecho parece fora da reta sem estar. Conta também o trecho que, na reta, soa quase tão
    # bem quanto no melhor deslocamento dele.
    bons = 0
    for tb, _, _, a in B:
        j = (comp >= a) & (comp < a + BLOCO)
        g = nota_altura(pc, ts[j], cl[j], grosso)
        na_reta = nota_altura(pc, ts[j], cl[j], a1 * tb + b0 + np.arange(-0.1, 0.101, 0.02)).max()
        bons += (na_reta - np.median(g)) >= 0.8 * (g.max() - np.median(g))
    parte = max(parte, bons / len(B))
    # refino por trecho, perto da reta: alturas + ataques
    fino = np.arange(-0.3, 0.3 + 1e-9, 0.01)
    ct, co = [], []
    for tb, _, _, a in B:
        j = (comp >= a) & (comp < a + BLOCO)
        base = a1 * tb + b0
        g = nota_altura(pc, ts[j], cl[j], base + fino) + 0.5 * pontuar(env, ts[j], base + fino)
        ct.append(tb)
        co.append(base + fino[int(np.argmax(g))])
    co = np.array([np.median(co[max(0, i - 1):i + 2]) for i in range(len(co))])
    desloca = lambda t: float(np.interp(t, ct, co)) if ct[0] <= t <= ct[-1] else float(a1 * t + b0 + (co[0] - a1 * ct[0] - b0 if t < ct[0] else co[-1] - a1 * ct[-1] - b0))
    alinhar.desloca = desloca
    for n in notas:
        n[0] += desloca(n[0])
    S = [s + desloca(s) for s in S]
    return notas, S, parte, a1, b0, vid


def ajuste_local(notas, env, pc, n_ms, alcance=0.06):
    """Corrige o deslocamento compasso por compasso (a sincronização erra dezenas de ms, e o erro muda devagar).
    Usa os ataques e a altura juntos: só com os ataques, num trecho de colcheias iguais o compasso podia
    escorregar uma nota inteira para o lado."""
    por = {}
    for n in notas:
        por.setdefault(n[3], []).append((n[0], int(n[1]) % 12))
    desloc = np.arange(-alcance, alcance + 1e-9, PASSO)
    D = np.zeros(n_ms)
    for m in range(n_ms):
        viz = sum((por.get(k, []) for k in (m - 1, m, m + 1)), [])
        if len(viz) < 3:
            continue
        ts, cl = np.array([v[0] for v in viz]), np.array([v[1] for v in viz])
        s = pontuar(env, ts, desloc) + nota_altura(pc, ts, cl, desloc) - 0.5 * np.abs(desloc)   # leve preferência por não mexer
        D[m] = desloc[int(np.argmax(s))]
    Ds = np.array([np.median(D[max(0, m - 2):m + 3]) for m in range(n_ms)])
    for n in notas:
        n[0] += Ds[n[3]]
    return Ds


def encaixar(notas, cand_t, cand_s):
    """Leva cada nota ao ataque mais perto (até SNAP). Um ataque só serve a uma nota."""
    usados = set()
    achou = []
    for n in notas:
        a, b = bisect.bisect_left(cand_t, n[0] - SNAP), bisect.bisect_right(cand_t, n[0] + SNAP)
        ks = [k for k in range(a, b) if k not in usados]
        if ks:
            k = min(ks, key=lambda k: abs(cand_t[k] - n[0]) - 0.01 * min(1.0, cand_s[k]))
            usados.add(k)
            n.append(float(cand_t[k]))
            n.append(float(cand_s[k]))
            achou.append(True)
        else:
            n.append(n[0])
            n.append(0.3)
            achou.append(False)
    # Segunda passada: dentro do compasso o andamento oscila, e a nota prevista pode ficar a mais de 50 ms do
    # ataque dela. A nota que ficou sem ataque vai para um ataque forte ainda livre, a até 110 ms, desde que
    # continue entre a nota de antes e a de depois.
    for i, n in enumerate(notas):
        if achou[i]:
            continue
        antes = notas[i - 1][4] + 0.04 if i else -1.0
        depois = notas[i + 1][4] - 0.04 if i + 1 < len(notas) else 1e9
        a, b = bisect.bisect_left(cand_t, n[0] - LONGE), bisect.bisect_right(cand_t, n[0] + LONGE)
        ks = [k for k in range(a, b) if k not in usados and cand_s[k] >= 0.4 and antes <= cand_t[k] <= depois]
        if ks:
            k = min(ks, key=lambda k: abs(cand_t[k] - n[0]))
            usados.add(k)
            n[4], n[5] = float(cand_t[k]), float(cand_s[k])
            achou[i] = True
    return np.array(achou)


def baixo_noutra_faixa(pasta, fx, S, n_ms, comp, ok_m, estic, mudo=0.25, grave=0.3, perto=6):
    """Compassos recusados em que a tablatura tem notas, a faixa do baixo está quase muda e o grave (40 a 300 Hz)
    está na faixa da guitarra ou na dos outros instrumentos: o separador pôs o baixo lá (em Slow Ride, o slap do
    segundo verso, de 140 a 147 s, foi para a guitarra, e o trecho ficava sem nota nenhuma). Sem ataque na faixa
    do baixo para conferir, valem as notas escritas, no momento escrito. Só perto de um compasso aceito (até 6
    compassos), para o alinhamento estar garantido."""
    out = np.zeros(n_ms, bool)
    tem = np.bincount(comp, minlength=n_ms)[:n_ms] > 0
    cand = []
    for m in range(n_ms):
        if ok_m[m] or estic[m] or not tem[m] or not ok_m[max(0, m - perto):m + perto + 1].any():
            continue
        a, b = P.fr(max(0.0, S[m])), P.fr(max(0.0, S[m + 1]))
        if b > a and float(fx.rms[a:b].mean()) < mudo * fx.ref:
            cand.append((m, a, b))
    if not cand:
        return out
    import scipy.signal as sg
    sos = sg.butter(4, [40, 300], btype="band", fs=P.SR, output="sos")
    banda = lambda y: librosa.feature.rms(y=sg.sosfiltfilt(sos, y), hop_length=P.HOP)[0]
    ref = float(np.percentile(banda(fx.y), 95)) + 1e-9      # o grave do baixo quando ele toca forte
    soma = None
    for arq in ("guitarra.mp3", "resto.mp3"):
        if (pasta / arq).exists():
            e = banda(librosa.load(str(pasta / arq), sr=P.SR, mono=True)[0])
            soma = e if soma is None else soma[:min(len(soma), len(e))] + e[:min(len(soma), len(e))]
    if soma is None:
        return out
    for m, a, b in cand:
        if b <= len(soma) and float(soma[a:b].mean()) >= grave * ref:
            out[m] = True
    return out


def compassos_que_valem(J, notas, achou, soa, acaso, S, n_ms, lens, cand_t, cand_s, pasta, fx):
    """Em quais compassos a tablatura do baixo bate com o som (janela de 9 compassos). Serve ao baixo e, em
    aplicar_tab_banda.py, à guitarra, à bateria e ao teclado, que usam o mesmo alinhamento. Devolve os compassos,
    quantos entraram só pelo ritmo e quais entraram com o baixo em outra faixa do som."""
    comp = np.array([n[3] for n in notas])
    ok_m = np.zeros(n_ms, bool)
    # Slap, pop e nota muito curta: a rede não ouve a altura escrita e o trecho era recusado mesmo com o ritmo
    # todo batendo (verso de Slow Ride). Sem a altura, vale o ritmo conferido nos dois sentidos: as notas escritas
    # acham ataque e os ataques fortes do som (fora o bumbo vazado) têm nota escrita. Tablatura rala em cima de
    # um baixo cheio (improviso de How Many More Times) não passa no segundo, e ali continua o automático.
    kick = np.array([n[0] for n in J["notas"][3] if n[1] == 0])
    ft = [t for t, s_ in zip(cand_t, cand_s) if s_ >= max(0.5, float(np.median(cand_s))) and not (len(kick) and np.min(np.abs(kick - t)) <= 0.035)]
    ft = np.array([t for i, t in enumerate(ft) if i == 0 or t - ft[i - 1] > 0.06])      # estalo e grave da mesma nota: um ataque só
    enc_t = np.array([n[4] for n in notas])
    explicado = np.array([len(enc_t) > 0 and np.min(np.abs(enc_t - t)) <= ECO for t in ft], bool)
    # compasso esticado (a nossa gravação tem um trecho a mais ali, que a tablatura não tem): vale o automático
    dm = np.diff(np.array(S[:n_ms + 1])) / np.array([x or 1.0 for x in lens][:n_ms])   # segundos por semibreve
    # comparado com os compassos em volta: um trecho inteiro mais lento é da música, não é esticado
    estic = np.zeros(n_ms, bool)
    estic[:len(dm)] = ~np.array([dm[k] <= 1.6 * np.median(dm[max(0, k - 6):k + 7]) for k in range(len(dm))], bool)
    # os ataques de dentro de um compasso esticado não contam contra os vizinhos (fim de Slow Ride: um compasso
    # esticado derrubava a conferência do ritmo de seis compassos bons em volta)
    c_ft = np.clip(np.searchsorted(np.array(S[:n_ms + 1]), ft, side="right") - 1, 0, n_ms - 1) if len(ft) else np.zeros(0, int)
    fora_estic = ~estic[c_ft] if len(ft) else np.zeros(0, bool)
    pelo_ritmo = 0
    for m in range(n_ms):
        j = (comp >= m - 4) & (comp <= m + 4)
        if j.sum() < 4 or achou[j].mean() < BOM:
            continue
        ok_m[m] = soa[j].mean() >= max(1.3 * acaso, 0.2)
        if not ok_m[m] and achou[j].mean() >= RITMO:
            w = (ft >= S[max(0, m - 4)]) & (ft < S[min(n_ms, m + 5)]) & fora_estic
            # menos de 4 ataques fortes no trecho (baixo corrido e sem acento, fim de Slow Ride): não há o que
            # conferir no segundo sentido, e valem as notas escritas que acharam ataque
            ok_m[m] = w.sum() < 4 or explicado[w].mean() >= RITMO
            pelo_ritmo += int(ok_m[m])
    ok_m &= ~estic
    noutra = baixo_noutra_faixa(pasta, fx, S, n_ms, comp, ok_m, estic)
    ok_m |= noutra
    return ok_m, pelo_ritmo, noutra


def regular(notas, achou, folga=FOLGA, janela=1.0):
    """Tira o ritmo irregular do encaixe. O ataque achado no som fica até 50 ms (110 na segunda chance) do
    momento escrito, para um lado ou para o outro: em Slow Ride, 25% dos intervalos entre notas vizinhas saíam
    mais de 30 ms fora do escrito, e colcheias iguais apareciam desiguais na pista (o Perfeito tem 45 ms).
    Testado e descartado em 20/12/2026: a causa não é o estalo e o grave da mesma nota virarem dois ataques
    (ficar só com um ou só com o outro não melhora a medida). Aqui o desvio que o trecho inteiro tem em relação
    ao escrito continua valendo (mediana das notas a até 1 s: é o baixo tocando adiantado ou atrasado, ou o
    compasso mal alinhado), e cada nota só pode ficar a até FOLGA desse desvio. Devolve quantas mudaram e o
    desvio-padrão do intervalo entre vizinhas (tocado - escrito), antes e depois, em ms."""
    pre = np.array([n[0] for n in notas])
    enc = np.array([n[4] for n in notas])
    r = enc - pre
    ok = np.asarray(achou, bool)
    novo = enc.copy()
    for i in np.flatnonzero(ok):
        a, b = bisect.bisect_left(pre, pre[i] - janela), bisect.bisect_right(pre, pre[i] + janela)
        viz = r[a:b][ok[a:b]]
        base = float(np.median(viz))
        novo[i] = pre[i] + base + min(folga, max(-folga, r[i] - base))
    for i in range(1, len(novo)):      # nunca troca a ordem
        novo[i] = max(novo[i], novo[i - 1] + 0.001)
    perto = np.diff(pre) < 0.6
    dp = lambda t: float((np.diff(t) - np.diff(pre))[perto].std() * 1000) if perto.any() else 0.0
    antes, depois = dp(enc), dp(novo)
    for n, t in zip(notas, novo):
        n[4] = float(t)
    return int((np.abs(novo - enc) > 0.001).sum()), antes, depois


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    medir = "--medir" in sys.argv
    nome = args[0]
    pasta = P.MUSICAS / nome
    arq = sys.argv[sys.argv.index("--tab") + 1] if "--tab" in sys.argv else "songsterr.json"   # outra tablatura da mesma música
    args = [x for x in args if x != arq]
    tab = json.loads((AQUI / "partituras" / nome / arq).read_text(encoding="utf-8"))
    if isinstance(tab, str):      # o navegador grava o texto entre aspas
        tab = json.loads(tab)
    if "--faixa" in sys.argv:
        faixa = int(sys.argv[sys.argv.index("--faixa") + 1])
    else:
        faixa = next(t["i"] for t in tab["tracks"] if not t["perc"] and "bass" in (t["instrument"] + t["name"]).lower())
    flags = sinais(tab, AQUI / "partituras" / "repeticoes.json")
    T.marcar_compassos(tab)
    T.guardar_posicoes(tab)
    if any("tripletFeel" in f for f in flags.values()):
        suingar(tab, flags)
        print("  suingue da tablatura aplicado")
    if any("repeat" in f for f in flags.values()):
        ms = tab["tracks"][faixa]["measures"]
        tab["tracks"][faixa]["measures"] = [ms[i] for i in expandir(len(ms), flags)]
        print(f"  repetições da tablatura: {len(ms)} compassos escritos, {len(tab['tracks'][faixa]['measures'])} tocados")
    J = json.loads((pasta / "notas.json").read_text(encoding="utf-8"))
    if J.get("tablatura", {}).get("baixo") and (pasta / "notas.antes-tab.json").exists():
        # já foi aplicada: parte de novo do baixo automático, para comparar e para o que a tablatura não cobre
        J["notas"][1] = json.loads((pasta / "notas.antes-tab.json").read_text(encoding="utf-8"))["notas"][1]
    fx = P.Faixa(librosa.load(str(pasta / "baixo.mp3"), sr=P.SR, mono=True)[0])
    env, cand_t, cand_s = curva_ataques(fx)
    pc = mapa_alturas(pasta / "baixo.mp3")
    notas, S, parte, a1, b0, vid = alinhar(tab, faixa, pc, env, J["batidas"])
    if vid == "grade":
        print("  alinhada pelas batidas da nossa gravação (o vídeo sincronizado da tablatura não serve)")
    n_ms = len(tab["tracks"][faixa]["measures"])
    Ds = ajuste_local(notas, env, pc, n_ms)
    notas = [n for n in notas if 0 <= n[0] < J["duracao"]]
    achou = encaixar(notas, cand_t, cand_s)
    mudou, dp0, dp1 = regular(notas, achou)
    print(f"  ritmo: {mudou} notas trazidas para até {FOLGA * 1000:.0f} ms do escrito; intervalo entre vizinhas (tocado - escrito) de {dp0:.0f} para {dp1:.0f} ms de desvio-padrão")
    print(f"{nome}: faixa {faixa} ({tab['tracks'][faixa]['name']}), {len(notas)} notas na tablatura")
    print(f"  alinhamento: {100 * parte:.0f}% dos trechos na mesma reta; nosso áudio começa {b0:+.2f} s e anda "
          f"{100 * a1:+.2f}% em relação à gravação da tablatura; ajuste por compasso de {Ds.min() * 1000:+.0f} a {Ds.max() * 1000:+.0f} ms")
    print(f"  notas da tablatura com ataque no som: {100 * achou.mean():.0f}%")
    tsn = np.array([n[0] for n in notas])
    cln = np.array([int(n[1]) % 12 for n in notas])
    f = np.clip(np.round((tsn + 0.07) * P.FPS_BP).astype(int), 0, len(pc) - 1)
    soa = pc[f, cln]                                    # a nota da tablatura está soando no som?
    acaso = float(np.mean([pc[np.clip(f + int(k * P.FPS_BP), 0, len(pc) - 1), cln].mean() for k in (-7, -5, -3, 3, 5, 7)]))
    print(f"  altura da tablatura soando no som: {soa.mean():.2f} (ao acaso daria {acaso:.2f})")

    # trechos em que a tablatura bate com o som: janela de 9 compassos
    comp = np.array([n[3] for n in notas])
    ok_m, pelo_ritmo, noutra = compassos_que_valem(J, notas, achou, soa, acaso, S, n_ms, [m["len"] for m in tab["tracks"][faixa]["measures"]], cand_t, cand_s, pasta, fx)
    usa = ok_m[comp]
    ini = {m: s for m, s in enumerate(S)}
    auto = J["notas"][1]
    at = np.array([n[0] for n in auto])
    tt = np.array([n[4] for n in notas])
    perto = lambda a, b: np.array([len(b) > 0 and np.min(np.abs(b - x)) <= SNAP for x in a], bool)
    faltava = ~perto(tt[usa], at)
    sobrava = ~perto(at, tt)
    kick = np.array([n[0] for n in J["notas"][3] if n[1] == 0])
    # compasso em que a tablatura não tem nota (nem nos vizinhos): se o som tem baixo ali, vale o automático
    tem = np.bincount(comp, minlength=n_ms)
    cheio = np.array([tem[max(0, m - 1):m + 2].sum() > 0 for m in range(n_ms)])
    c_de = lambda x: min(n_ms - 1, max(0, bisect.bisect_right(S, x) - 1))
    em_tab = np.array([ok_m[c_de(x)] and cheio[c_de(x)] for x in at], bool)
    sob = at[sobrava & em_tab]
    print(f"  compassos em que a tablatura vale: {ok_m.sum()} de {n_ms} ({pelo_ritmo} deles pelo ritmo, sem a altura confirmada; "
          f"{int(noutra.sum())} com o baixo em outra faixa do som)")
    print(f"  baixo automático: {len(auto)} notas; faltavam {faltava.sum()} das {usa.sum()} da tablatura "
          f"({100 * faltava.mean():.0f}%); sobravam {len(sob)} que não estão na tablatura, "
          f"{int(perto(sob, kick).sum()) if len(sob) else 0} delas em cima de um bumbo")
    if medir:
        return
    if parte < 0.6 or ok_m.mean() < 0.6 or usa.sum() < 0.5 * len(auto):
        print("  NÃO gravado: a tablatura não bate bem com esta gravação (ou está incompleta). Fica o baixo automático.")
        return

    novas = []
    for n, u in zip(notas, usa):
        if u:
            novas.append({"t": n[4], "s": n[5], "p": float(n[1]), "acorde": False, "d": float(n[2]), "fx": n.fx,
                          "m": n[3], "pos": n.pos, "sg": n.sg, "alt": n.alt})
    # Ataque forte do baixo que a tablatura não explica (nota a mais na gravação, ou nota da tablatura fora
    # do lugar) continua valendo, menos o que cai em cima de um bumbo: esse é o vazamento da bateria na
    # faixa do baixo. A altura é a da nota da tablatura mais próxima.
    nt = np.array([n["t"] for n in novas])
    extras = 0
    if len(nt):
        forte = float(np.median([n[3] for n in auto])) if auto else 0.0
        for n, e in zip(auto, em_tab):
            k = int(np.argmin(np.abs(nt - n[0])))
            if not e or n[3] < max(forte, 0.5) or abs(nt[k] - n[0]) < ECO:      # mais perto que ECO é a mesma nota (como na guitarra)
                continue
            if len(kick) and np.min(np.abs(kick - n[0])) <= 0.035:
                continue
            novas.append({"t": n[0], "s": n[3], "p": novas[k]["p"], "acorde": False, "d": 0.0})
            extras += 1
        novas.sort(key=lambda n: n["t"])
    # onde a tablatura não vale, fica o automático (com a pista dele)
    velhas = [n for n, e in zip(auto, em_tab) if not e]
    seg = T.seg_semibreve(S, [m["len"] for m in tab["tracks"][faixa]["measures"]])
    for n in novas:
        if n.get("m") is not None and n["m"] < len(seg):
            n["seg"] = seg[n["m"]]
    # Pistas: pelo desenho da tablatura (compassos iguais, pistas iguais). A regra antiga, por frase do som,
    # roda antes só para comparar.
    P.pistas_frase(novas)
    antes = T.medir(novas)
    T.pistas_tab(novas)
    print(T.texto_medida("do baixo", antes, T.medir(novas)))
    dobra = T.medir([dict(n, l=min(3, n["l"])) for n in novas])["contorno"]
    T.pistas4(novas)
    print(f"  em 4 pistas (Fácil e Médio): contorno {100 * dobra:.0f}% só dobrando a 5ª pista, {100 * T.medir(novas, 'l4')['contorno']:.0f}% refazendo o desenho")
    novas = P.limpar(novas)
    # Níveis: o ataque do som que a tablatura não explica fica com o nível pela batida; a nota da tablatura,
    # com o da posição escrita no compasso e do andamento real daquele compasso.
    P.niveis(novas, J["batidas"])
    ant_niv = [sum(1 for n in novas if n["n"] == q) for q in range(3)]
    for n in novas:
        if n.get("m") is not None and n["m"] < len(seg):
            n["n"] = T.nivel_tab(n["pos"], n["sg"], seg[n["m"]], bool(n.get("fx", 0) & GHOST))
    print(f"  níveis do baixo (fácil/médio/difícil): antes {ant_niv}, agora {[sum(1 for n in novas if n['n'] == q) for q in range(3)]}")
    P.sustentar(novas)
    saida = [[round(n["t"], 3), n["l"], n["n"], round(n["s"], 3), n["l2"], n["d"], n.get("fx", 0), n["l4"]] for n in novas] + velhas
    saida.sort(key=lambda n: n[0])
    limpa = []
    for n in saida:      # na emenda entre tablatura e automático pode sobrar nota dobrada
        if limpa and n[0] - limpa[-1][0] < 0.04:
            continue
        limpa.append(n)
    saida = limpa
    if not (pasta / "notas.antes-tab.json").exists():
        shutil.copy(pasta / "notas.json", pasta / "notas.antes-tab.json")
    J["notas"][1] = saida
    J.setdefault("tablatura", {})["baixo"] = tab.get("fonte", "")
    J["tablatura"]["arquivo"] = arq
    (pasta / "notas.json").write_text(json.dumps(J, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    sys.path.insert(0, str(AQUI / "ferramentas"))
    import nomes
    nomes.atualizar()   # o selo de origem das notas, no lista.json
    print(f"  gravado: baixo {len(auto)} -> {len(saida)} notas ({len(novas) - extras} da tablatura, {extras} ataques fortes a mais, {len(velhas)} do automático), "
          f"longas {sum(1 for n in saida if n[5] > 0)}, com efeito {sum(1 for n in saida if len(n) > 6 and n[6])}")
    import depois_classico      # o baixo regravado sai sem a pista em 3 do estilo clássico: refaz
    depois_classico.refazer(nome)


if __name__ == "__main__":
    main()
