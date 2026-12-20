#!/usr/bin/env python3
"""Prepara músicas para o Quarteto Elétrico.

Separa a música em faixas com o Demucs (guitarra, baixo, piano, bateria, voz, resto)
e cria as notas de cada instrumento a partir da faixa dele.

Uso:
  .venv/bin/python preparar.py musica.mp3 [outra.mp3 ...]
  .venv/bin/python preparar.py            (prepara tudo que estiver em entrada/, MP3/ ou na pasta do jogo)
  .venv/bin/python preparar.py --refazer-notas [pasta]   (refaz só as notas das músicas já separadas)

Ferramentas: Demucs (separa), Madmom (batidas e compassos), Basic Pitch (altura das notas de
guitarra, baixo e teclado), STRUM (bateria e o momento das notas de guitarra), librosa (o momento
das notas de baixo e leitura de áudio).
"""
import bisect
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

# Confere o notas.json de cada música quando o programa termina e avisa se algo se perdeu (ferramentas/conferir_notas.py).
# Vale para o preparo e para toda ferramenta que usa este arquivo.
sys.path.append(str(Path(__file__).resolve().parent / "ferramentas"))
import conferir_notas  # noqa: E402,F401

import numpy as np
import librosa

AQUI = Path(__file__).resolve().parent
MUSICAS = AQUI / "musicas"
ENTRADA = AQUI / "entrada"
EXT = {".mp3", ".wav", ".m4a", ".flac", ".aac", ".ogg", ".aif", ".aiff"}
SR = 22050
HOP = 256
FPS = SR / HOP
# Quadros por segundo da saída da rede do Basic Pitch. Não é SR / HOP: a rede anda em janelas de 2 s que se
# sobrepõem, e na média dá 86,58 (model_frames_to_time do próprio Basic Pitch). Com 86,13 a leitura atrasava
# 0,5%: 1,5 s no fim de uma música de 5 minutos.
FPS_BP = 86.58
MODELO = "htdemucs_6s"
PISTAS = 5  # pistas por instrumento no jogo
# Os lugares da banda, na ordem das listas de notas do notas.json. Voz e sintetizador vêm depois dos quatro de sempre,
# então as ferramentas que usam as posições 0 a 3 continuam valendo. "instrumentos" no notas.json diz quais a música tem.
INSTRUMENTOS = ("gtr", "bass", "keys", "drums", "voz", "synth")
FAIXA = {"gtr": "guitarra.mp3", "bass": "baixo.mp3", "keys": "teclado.mp3", "drums": "bateria.mp3",
         "voz": "voz.mp3", "synth": "sintetizador.mp3"}
PRESENCA = 0.15  # um instrumento existe na música se a faixa dele tem pelo menos isso da energia da faixa mais forte
ENCAIXAR = False  # puxar as notas para a grade de semicolcheias e tercinas (desligado: desloca as notas)


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower() or "musica"


def fr(t):
    return int(round(t * FPS))


# ---------- separação ----------
def separar(arq, tmp):
    # O chip da Apple (MPS) não roda esse modelo do Demucs; vai direto no processador.
    devs = ["cpu"]
    env = dict(os.environ, PYTORCH_ENABLE_MPS_FALLBACK="1")
    for dev in devs:
        print(f"  Separando instrumentos ({'chip da Apple' if dev == 'mps' else 'processador'})… isso leva alguns minutos.")
        cmd = [sys.executable, "-m", "demucs", "-n", MODELO, "-d", dev, "-o", str(tmp),
               "--filename", "{stem}.{ext}", str(arq)]
        if subprocess.run(cmd, env=env).returncode == 0:
            return tmp / MODELO
        print("  Não deu certo assim, tentando de outro jeito…")
    raise SystemExit("Não consegui separar os instrumentos dessa música.")


def mp3(entradas, saida):
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for e in entradas:
        cmd += ["-i", str(e)]
    if len(entradas) > 1:
        cmd += ["-filter_complex", f"amix=inputs={len(entradas)}:normalize=0"]
    cmd += ["-b:a", "192k", str(saida)]
    subprocess.run(cmd, check=True)


# ---------- análise ----------
class Faixa:
    def __init__(self, y):
        self.y = y
        self.rms = librosa.feature.rms(y=y, hop_length=HOP)[0]
        v = self.rms[self.rms > 1e-5]
        self.ref = float(np.percentile(v, 95)) if len(v) else 0.0
        self.energia = float(np.sqrt(np.mean(y ** 2)))

    def viva_local(self, t, limite=0.08, janela=8.0, piso=0.15):
        """Como viva(), mas compara com o volume do trecho (±8 s), não com o da música toda: num trecho
        calmo, as notas ficam mais fracas e eram descartadas. O piso (15% do volume geral) evita ruído de silêncio."""
        f = fr(t)
        seg = self.rms[f:f + 8]
        if len(seg) == 0 or self.ref <= 0:
            return False
        w = int(janela * FPS)
        viz = self.rms[max(0, f - w):f + w]
        local = float(np.percentile(viz, 95)) if len(viz) else self.ref
        return seg.max() >= limite * max(min(local, self.ref), piso * self.ref)

    def viva(self, t, limite=0.1):
        f = fr(t)
        seg = self.rms[f:f + 8]
        return len(seg) > 0 and self.ref > 0 and seg.max() >= limite * self.ref


def picos(env, delta=0.07, espera=0.07):
    env = env / (np.percentile(env, 99.5) + 1e-9)
    f = librosa.onset.onset_detect(onset_envelope=env, sr=SR, hop_length=HOP, units="frames",
                                   delta=delta, wait=max(1, int(espera * FPS)), normalize=False)
    return librosa.frames_to_time(f, sr=SR, hop_length=HOP), env[f]


def melodico(fx, grave=False):
    env = librosa.onset.onset_strength(y=fx.y, sr=SR, hop_length=HOP)
    ts, ss = picos(env, 0.08 if grave else 0.07, 0.09 if grave else 0.07)
    C = np.abs(librosa.cqt(fx.y, sr=SR, hop_length=HOP, fmin=librosa.note_to_hz("E1"),
                           n_bins=72, bins_per_octave=12))
    notas = []
    for t, s in zip(ts, ss):
        if not fx.viva(t):
            continue
        f = fr(t)
        col = C[:, f + 1:f + 6].mean(axis=1) if f + 1 < C.shape[1] else None
        if col is None or col.max() <= 0:
            continue
        lim = col.max() * 0.55
        pk = [i for i in range(1, len(col) - 1) if col[i] >= lim and col[i] >= col[i - 1] and col[i] >= col[i + 1]]
        if not pk:
            pk = [int(col.argmax())]
        p = float(pk[0]) if grave else float(np.average(pk, weights=col[pk]))
        notas.append({"t": float(t), "s": float(s), "p": p, "acorde": len({k % 12 for k in pk}) >= 3})
    pistas(notas)
    return notas


def pistas(notas):
    """Contorno: nota mais aguda vai pra direita, relativo às notas vizinhas (±3 s)."""
    if not notas:
        return
    ts = [n["t"] for n in notas]
    ps = np.array([n["p"] for n in notas])
    ant = None
    for n in notas:
        a, b = bisect.bisect_left(ts, n["t"] - 3), bisect.bisect_right(ts, n["t"] + 3)
        lo, hi = np.percentile(ps[a:b], 10), np.percentile(ps[a:b], 90)
        if hi - lo >= 1:
            l = int(np.clip((n["p"] - lo) / (hi - lo) * PISTAS, 0, PISTAS - 1))
        else:
            l = ant["l"] if ant else PISTAS // 2
        if ant is not None:
            d = n["p"] - ant["p"]
            if abs(d) < 0.5:
                l = ant["l"]
            elif d > 0 and l <= ant["l"]:
                l = min(PISTAS - 1, ant["l"] + 1)
            elif d < 0 and l >= ant["l"]:
                l = max(0, ant["l"] - 1)
        n["l"] = l
        n["l2"] = (l + 1 if l < PISTAS - 1 else l - 1) if n["acorde"] else -1
        ant = n


def frases(notas):
    """Frase = trecho sem pausa maior que 1 s (no máximo uns 6 s)."""
    out, ini = [], 0
    for i in range(1, len(notas) + 1):
        if i == len(notas):
            out.append((ini, i))
            break
        gap = notas[i]["t"] - notas[i - 1]["t"]
        dur = notas[i]["t"] - notas[ini]["t"]
        if gap > 1.0 or (dur > 6 and gap > 0.3) or dur > 10:
            out.append((ini, i))
            ini = i
    return out


def desfazer_oitavas(notas, modo):
    """A rede erra a oitava de parte das notas, e a pista pulava de um lado para o outro numa melodia que
    quase não se mexe. Medido nas músicas de teste (pista sobe/desce junto com a melodia; nota repetida
    fica na mesma pista):
      guitarra, modo "frase" (cada nota vai para a oitava mais perto do centro da frase): 68% -> 76% e 79% -> 90%
      baixo, modo "salto" (só o salto de oitava que vai e volta numa nota só): 69% -> 70% e 74% -> 79%
    No baixo o modo "frase" piora (65%): a oitava de verdade faz parte da linha."""
    if modo == "frase":
        for a, b in frases(notas):
            med = float(np.median([n["p"] for n in notas[a:b]]))
            for n in notas[a:b]:
                while n["p"] - med > 6:
                    n["p"] -= 12
                while med - n["p"] > 6:
                    n["p"] += 12
    elif modo == "salto":
        for i in range(1, len(notas) - 1):
            a, b, c = notas[i - 1]["p"], notas[i]["p"], notas[i + 1]["p"]
            if abs(b - a) >= 10 and abs(b - c) >= 10 and abs(a - c) <= 5:
                notas[i]["p"] = b - round((b - (a + c) / 2) / 12) * 12


def pistas_frase(notas, oitavas=None):
    """Pistas da guitarra, por frase: dentro de uma frase a mesma nota cai sempre na mesma pista e
    nota mais aguda fica mais à direita. Frase = trecho sem pausa maior que 1 s (no máximo uns 6 s).
    Com até 5 notas diferentes na frase, cada uma ganha a sua pista; a frase fica mais à esquerda ou
    à direita conforme é grave ou aguda em relação à música toda."""
    if not notas:
        return
    if oitavas:
        desfazer_oitavas(notas, oitavas)
    ps = np.array([round(n["p"]) for n in notas])
    glo, ghi = np.percentile(ps, 5), np.percentile(ps, 95)
    for a, b in frases(notas):
        D = sorted(set(ps[a:b].tolist()))
        if len(D) <= PISTAS:
            pos = float(np.clip((np.median(D) - glo) / (ghi - glo), 0, 1)) if ghi > glo else 0.5
            base = int(round(pos * (PISTAS - len(D))))
            mapa = {p: base + k for k, p in enumerate(D)}
        else:
            lo, hi = D[0], D[-1]
            mapa = {p: int(min(PISTAS - 1, (p - lo) / (hi - lo) * PISTAS)) for p in D}
        for n, p in zip(notas[a:b], ps[a:b].tolist()):
            l = mapa[p]
            n["l"] = l
            n["l2"] = (l + 1 if l < PISTAS - 1 else l - 1) if n["acorde"] else -1


def bateria(fx):
    S = librosa.feature.melspectrogram(y=fx.y, sr=SR, hop_length=HOP, n_mels=96, fmax=SR / 2)
    mf = librosa.mel_frequencies(n_mels=96, fmax=SR / 2)
    D = librosa.power_to_db(S, ref=np.max)

    def env(lo, hi):
        return librosa.onset.onset_strength(S=D[(mf >= lo) & (mf < hi)], sr=SR, hop_length=HOP)

    hits = []
    for lane, e, dl in ((0, env(30, 150), 0.08), (1, env(180, 2500), 0.08), (2, env(6000, SR / 2), 0.06)):
        ts, ss = picos(e, dl, 0.05)
        hits += [{"t": float(t), "s": float(s), "l": lane} for t, s in zip(ts, ss) if fx.viva(t, 0.06)]
    pH = S[mf >= 6000].sum(0)
    pBody = S[(mf >= 80) & (mf < 400)].sum(0)
    pNoise = S[(mf >= 2000) & (mf < 5000)].sum(0)
    # prato de ataque: agudo forte que continua soando
    for h in hits:
        if h["l"] == 2 and h["s"] > 0.45:
            f = fr(h["t"])
            a = pH[f:f + 3].max() if f < len(pH) else 0
            tarde = pH[f + fr(0.25):f + fr(0.5)]
            if a > 0 and len(tarde) and tarde.mean() / a > 0.3:
                h["l"] = 3
    # tons: ataque no meio sem o chiado da caixa
    cx = [h for h in hits if h["l"] == 1]
    if cx:
        r = np.array([pNoise[fr(h["t"]):fr(h["t"]) + 6].mean() / (pBody[fr(h["t"]):fr(h["t"]) + 6].mean() + 1e-9) for h in cx])
        corte = min(np.percentile(r, 15), np.median(r) * 0.5)
        for h, ri in zip(cx, r):
            if ri < corte:
                h["l"] = 3
    peso = {0: 1.0, 1: 1.0, 2: 0.6, 3: 1.05}
    for h in hits:
        h["s"] *= peso[h["l"]]
        h["l2"] = -1
        if h["l"] == 3:
            h["l"] = 4  # no jogo de cinco pistas, prato de ataque e tom ficam na última
    hits.sort(key=lambda h: h["t"])
    limpo = []
    for h in hits:  # tira repetição na mesma pista
        if any(o["l"] == h["l"] and abs(o["t"] - h["t"]) < 0.05 for o in limpo[-6:]):
            continue
        limpo.append(h)
    return limpo


def bateria_strum(caminho, bpm):
    """Bateria pelo STRUM (ambiente .venv-strum). Nas músicas de teste acerta 95% a 100% das batidas,
    contra 80% a 90% do método acima. Devolve None se o STRUM não estiver instalado ou falhar."""
    py = AQUI / ".venv-strum" / "bin" / "python"
    if not py.exists():
        return None
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        try:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(caminho), "-ar", "44100", str(td / "bateria.wav")], check=True)
            subprocess.run([str(py), str(AQUI / "ferramentas" / "strum_notas.py"), str(td), f"{bpm:.2f}", str(td / "s.json")],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            hits = json.loads((td / "s.json").read_text()).get("bateria")
        except Exception as e:
            print(f"  (STRUM não funcionou: {e}. Usando o método antigo.)")
            return None
    return pistas_strum(hits) if hits else None


def pistas_strum(hits):
    """STRUM: 0 bumbo, 1 caixa, 2 amarelo, 3 azul, 4 verde; prato ou tom conforme a marca.
    Jogo: 0 bumbo, 1 caixa, 2 chimbal e tom agudo, 3 condução e tom médio, 4 prato de ataque e surdo."""
    peso = {0: 1.0, 1: 1.0, 2: 0.6, 3: 0.7, 4: 1.05}
    # Verde tocado sem parar (10 ou mais batidas seguidas por 4 s ou mais) é condução, não ataque nem virada.
    conducao = set()
    verdes = sorted(h[0] for h in hits if h[1] == 4)
    k = 0
    while k < len(verdes):
        m = k
        while m + 1 < len(verdes) and verdes[m + 1] - verdes[m] < 1.0:
            m += 1
        if m - k + 1 >= 10 and verdes[m] - verdes[k] >= 4.0:
            conducao.update(verdes[k:m + 1])
        k = m + 1
    out = []
    for h in hits:
        t, lane, prato = h[0], h[1], h[2]
        vel = h[3] if len(h) > 3 else 100
        l = 3 if lane == 4 and t in conducao else lane
        p = peso[l] if prato or l < 2 else 1.05  # tons valem como destaque
        out.append({"t": float(t), "s": vel / 127 * p, "l": l, "l2": -1, "prato": bool(prato)})
    if CONDUCAO_ESTAVEL:
        out = conducao_estavel(out)
    if COMPLETAR_CONDUCAO:
        out = completar_conducao(out)
    return out


CONDUCAO_ESTAVEL = True
COMPLETAR_CONDUCAO = True


def completar_conducao(notas):
    """O STRUM costuma perder o chimbal (ou a condução) quando ele cai junto do bumbo ou da caixa.
    Se quem marca o tempo vem num ritmo regular, falta exatamente uma batida e nesse ponto há bumbo ou caixa,
    a batida que falta é posta de volta, na mesma pista."""
    ks = [i for i, n in enumerate(notas) if n["l"] in (2, 3) and n.get("prato")]
    if len(ks) < 8:
        return notas
    ts = np.array([notas[i]["t"] for i in ks])
    ls = [notas[i]["l"] for i in ks]
    ss = [notas[i]["s"] for i in ks]
    base = sorted(n["t"] for n in notas if n["l"] in (0, 1))
    if not base:
        return notas
    base = np.array(base)
    d = np.diff(ts)
    novas = []
    for j in range(len(d)):
        if ls[j] != ls[j + 1]:
            continue
        viz = np.concatenate([d[max(0, j - 6):j], d[j + 1:j + 7]])
        viz = viz[viz < 1.0]
        if len(viz) < 4:
            continue
        passo = float(np.median(viz))
        if not (1.7 * passo <= d[j] <= 2.3 * passo) or np.mean(np.abs(viz - passo) < 0.25 * passo) < 0.6:
            continue
        meio = (ts[j] + ts[j + 1]) / 2
        k = int(np.argmin(np.abs(base - meio)))
        if abs(base[k] - meio) <= 0.05:
            novas.append({"t": float(base[k]), "s": 0.8 * min(ss[j], ss[j + 1]), "l": ls[j], "l2": -1, "prato": True})
    return sorted(notas + novas, key=lambda n: (n["t"], n["l"]))


def conducao_estavel(notas, janela=2.0, maioria=0.7):
    """Quem marca o tempo num trecho é uma peça só: chimbal (amarelo) ou condução (azul). O STRUM às vezes
    troca uma pela outra no meio do trecho. Cada batida de prato nessas duas pistas passa para a pista
    que tem pelo menos 70% das batidas vizinhas (2 s para cada lado)."""
    ks = [i for i, n in enumerate(notas) if n["l"] in (2, 3) and n.get("prato")]
    ts = np.array([notas[i]["t"] for i in ks])
    ls = np.array([notas[i]["l"] for i in ks])
    novo = ls.copy()
    for j in range(len(ks)):
        a, b = np.searchsorted(ts, ts[j] - janela), np.searchsorted(ts, ts[j] + janela)
        if b - a < 6:
            continue
        outra = 5 - ls[j]
        if np.mean(ls[a:b] == outra) >= maioria:
            novo[j] = outra
    for i, l in zip(ks, novo):
        notas[i]["l"] = int(l)
    return notas


# Testado e descartado: tirar da bateria as batidas "sem ataque no som" (energia subindo na faixa de frequência
# da peça). Nas músicas de teste, de 85% a 92% das batidas que esse filtro tirava eram de verdade (caixa fraca,
# chimbal leve) e o acerto caía de 0,95 para 0,91. A transcrição do STRUM fica como vem.


def niveis(notas, batidas, chimbal=False):
    if not notas:
        return
    med = float(np.median([n["s"] for n in notas]))
    # Música com suingue: o contratempo cai em 2/3 do tempo, não na metade. Sem isso ele virava nota de
    # nível difícil e o médio ficava quase igual ao fácil.
    fases = []
    for n in notas:
        i = bisect.bisect_right(batidas, n["t"]) - 1
        if 0 <= i < len(batidas) - 1:
            fases.append((n["t"] - batidas[i]) / (batidas[i + 1] - batidas[i]))
    fases = np.array(fases)
    # Instrumento que soa sempre um pouco antes ou depois da batida (baixo do Saxon: uns 90 ms depois): sem
    # descontar esse desvio, quase nenhuma nota cai "no tempo" e o fácil fica vazio.
    desvio = 0.0
    if len(fases) >= 40:
        def na_grade(d):      # notas no tempo ou no contratempo (reto ou com suingue, o que der mais)
            f = (fases - d) % 1
            return int((np.minimum(f, 1 - f) < 0.12).sum() + max((np.abs(f - 0.5) < 0.12).sum(), (np.abs(f - 0.667) < 0.12).sum()))
        cand = max(np.arange(-0.2, 0.201, 0.02), key=lambda d: (na_grade(d), -abs(d)))
        if na_grade(cand) > 1.15 * na_grade(0.0) + 5:
            desvio = float(cand)
        fases = (fases - desvio) % 1
    meio = 0.667 if len(fases) and ((fases > 0.60) & (fases < 0.74)).sum() > 1.5 * ((fases > 0.42) & (fases < 0.58)).sum() else 0.5
    niveis.meio, niveis.desvio = meio, desvio
    for n in notas:
        i = bisect.bisect_right(batidas, n["t"]) - 1
        if 0 <= i < len(batidas) - 1:
            ph = ((n["t"] - batidas[i]) / (batidas[i + 1] - batidas[i]) - desvio) % 1
            base = 0 if min(ph, 1 - ph) < 0.12 else 1 if abs(ph - meio) < 0.12 else 2
        else:
            base = 1
        if n["s"] < med * 0.6:
            base = min(2, base + 1)
        if chimbal and n["l"] in (2, 3) and n["s"] < 0.9 * med:
            base = max(base, 1)
        n["n"] = base


# ---------- Madmom: batidas e compassos ----------
def batidas_madmom(wav):
    try:
        from madmom.features.downbeats import RNNDownBeatProcessor, DBNDownBeatTrackingProcessor
        act = RNNDownBeatProcessor()(str(wav))
        bt = DBNDownBeatTrackingProcessor(beats_per_bar=[3, 4], fps=100)(act)
        if len(bt) > 8:
            return [float(x) for x in bt[:, 0]], [int(x) for x in bt[:, 1]]
    except Exception as e:
        print(f"  (Madmom não funcionou: {e}. Usando o librosa para as batidas.)")
    return None, None


# ---------- Basic Pitch: notas de verdade (altura e início) ----------
def basic_pitch(caminho, grave=False):
    """Notas do Basic Pitch [início, fim, altura MIDI, força] e a saída bruta da rede (para a altura)."""
    import contextlib
    import io
    import logging
    logging.getLogger().setLevel(logging.ERROR)
    with contextlib.redirect_stdout(io.StringIO()):
        from basic_pitch.inference import predict, ICASSP_2022_MODEL_PATH
        mo, _, ev = predict(str(caminho), ICASSP_2022_MODEL_PATH, onset_threshold=0.5, frame_threshold=0.3,
                            minimum_note_length=58, minimum_frequency=30 if grave else 70,
                            maximum_frequency=420 if grave else 2600)
    return mo, sorted(ev, key=lambda n: n[0])


def notas_basic_pitch(caminho, fx, grave=False, topo=False, ataque=0.18):
    _, ev = basic_pitch(caminho, grave)
    grupos = []  # notas que começam juntas (acorde) viram um evento só
    for n in ev:
        if grupos and n[0] - grupos[-1][0][0] < 0.035:
            grupos[-1].append(n)
        else:
            grupos.append([n])
    if not grupos:
        return []
    ref = float(np.percentile([max(n[3] for n in g) for g in grupos], 90))
    # Nota de verdade tem ataque no som. O Basic Pitch também marca harmônicos e ressonâncias no meio de uma
    # nota longa; essas não têm ataque. Nas músicas de teste o filtro levou a guitarra de 0,77 para 0,91.
    env = librosa.onset.onset_strength(y=fx.y, sr=SR, hop_length=HOP)
    env = env / (np.percentile(env, 98) + 1e-9)
    notas = []
    for g in grupos:
        a = max(n[3] for n in g)
        t = float(g[0][0])
        if a < 0.3 * ref or not fx.viva(t, 0.08):
            continue
        i = fr(t)
        e = float(env[max(0, i - 3):i + 5].max()) if i < len(env) else 1.0
        if e < ataque:
            continue
        fortes = [n for n in g if n[3] >= 0.6 * a]
        alturas = [n[2] for n in fortes]
        p = max(alturas) if topo else min(alturas)  # teclado segue a voz de cima; guitarra e baixo, a nota de baixo
        notas.append({"t": t, "s": float(a), "p": float(p), "e": e, "acorde": len({x % 12 for x in alturas}) >= 3})
    pistas(notas)
    return notas


# ---------- guitarra e baixo: primeiro o ataque, depois a altura ----------
# O Basic Pitch acerta a altura, mas junta notas iguais seguidas numa nota só (o baixo de rock em colcheias
# perdia metade das notas) e marca ressonâncias como notas novas. Aqui o momento de cada nota vem de um
# detector de ataques; a altura vem da nota do Basic Pitch que está soando naquele momento.
# Nas músicas de teste (faixas do Demucs, F1 a 50 ms): baixo 0,54 → 0,68; guitarra 0,62 → 0,76.
# O que falta no baixo é quase todo nota que o Demucs pôs em outra faixa (não se ouve na faixa do baixo).

def picos_curva(c, fps, lim, dist):
    """Máximos locais acima de lim, a pelo menos dist segundos um do outro (fica o mais alto).
    Devolve tempos (com interpolação entre quadros) e alturas dos picos."""
    d = max(1, int(round(dist * fps)))
    ks = []
    for i in range(1, len(c) - 1):
        if c[i] < lim or c[i] < c[i - 1] or c[i] < c[i + 1]:
            continue
        if ks and i - ks[-1] < d:
            if c[i] > c[ks[-1]]:
                ks[-1] = i
            continue
        ks.append(i)
    ts = []
    for i in ks:
        a, b, e = c[i - 1], c[i], c[i + 1]
        den = a - 2 * b + e
        ts.append((i + (0.5 * (a - e) / den if den < 0 else 0.0)) / fps)
    return ts, [float(c[i]) for i in ks]


def ataques_strum(caminho):
    """Ataques de guitarra pela rede do STRUM. None se ele não estiver instalado ou falhar."""
    py = AQUI / ".venv-strum" / "bin" / "python"
    if not py.exists():
        return None
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        try:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(caminho), "-ac", "1", "-ar", "22050",
                            str(td / "faixa.wav")], check=True)
            subprocess.run([str(py), str(AQUI / "ferramentas" / "strum_ataques.py"), str(td / "faixa.wav"),
                            str(td / "c.npz")], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            z = np.load(td / "c.npz")
            c, fps = z["p"], float(z["fps"])
        except Exception as e:
            print(f"  (STRUM não funcionou na guitarra: {e}. Usando o librosa.)")
            return None
    # 0,4 é o limite do próprio STRUM; nas músicas de teste foi o melhor entre 0,15 e 0,55.
    return picos_curva(c, fps, 0.4, 0.07)


def ataques_fluxo(fx, fmax=None, lim=0.3):
    """Ataques pelo aumento de energia do espectro (só abaixo de fmax). No baixo, até 1 kHz:
    pega cada nota repetida, que o Basic Pitch junta."""
    S = librosa.feature.melspectrogram(y=fx.y, sr=SR, hop_length=HOP, n_mels=128, fmax=fmax or SR / 2)
    env = librosa.onset.onset_strength(S=librosa.power_to_db(S, ref=np.max), sr=SR, hop_length=HOP, lag=2, max_size=3)
    env = env / (np.percentile(env, 99) + 1e-9)
    return picos_curva(env, FPS, lim, 0.07)


def estalos_baixo(fx, mo, ev, ts, ss, lim=0.3, confirma=0.3):
    """Notas de baixo que só se ouvem no estalo do dedo (1 a 5 kHz). No galope do metal (Iron Maiden) a mesma
    nota é tocada de novo em semicolcheias e o grave quase não muda: o detector até 1 kHz perdia a segunda
    nota do par. Entra o estalo que não tem nota a menos de 50 ms e que a rede do Basic Pitch confirma como
    começo de nota na altura que está soando (prato e caixa vazados na faixa do baixo não são confirmados).
    Medido: músicas de teste F1 0,677 -> 0,683 (sem o filtro do Basic Pitch caía para 0,59);
    Phantom of the Opera 1542 -> 1713 notas, o galope completo."""
    O = mo.get("onset") if mo is not None else None
    if O is None:
        return ts, ss
    S = librosa.feature.melspectrogram(y=fx.y, sr=SR, hop_length=HOP, n_mels=128, fmin=1000, fmax=5000)
    env = librosa.onset.onset_strength(S=librosa.power_to_db(S, ref=np.max), sr=SR, hop_length=HOP, lag=2, max_size=3)
    env = env / (np.percentile(env, 99) + 1e-9)
    th, _ = picos_curva(env, FPS, lim, 0.07)
    th = no_ataque(fx.y, th, 1000, 5000)
    base = np.array(ts)
    novos = []
    for t in th:
        if len(base) and np.min(np.abs(base - t)) <= 0.05:
            continue
        p, _ = altura_em(ev, mo, t, True)
        if p is None:
            continue
        i, k = int(round(t * FPS_BP)), int(p) - 21
        if float(O[max(0, i - 3):i + 4, max(0, k - 1):k + 2].max()) >= confirma:
            novos.append((t, 0.3))
    juntos = sorted(list(zip(ts, ss)) + novos)
    return [x[0] for x in juntos], [x[1] for x in juntos]


# Faixa de frequência do ataque de cada pista da bateria: bumbo, caixa, e chimbal/pratos/tons (agudos).
BANDA_BATERIA = {0: (30, 150), 1: (150, 5000), 2: (2000, 12000), 3: (2000, 12000), 4: (2000, 12000)}


def ataques_bateria(y, notas):
    """Leva cada batida ao começo do ataque, como já acontece na guitarra, no baixo e no teclado.
    O STRUM marca o pico do som: medido nas 23 músicas preparadas, a bateria ficava 20 a 30 ms atrasada
    em metade delas, e no Fácil e no Médio (com poucas notas) dava para ouvir a nota fora do tempo."""
    for l, (lo, hi) in BANDA_BATERIA.items():
        grupo = [n for n in notas if n["l"] == l]
        if grupo:
            for n, t in zip(grupo, no_ataque(y, [n["t"] for n in grupo], lo, hi, antes=0.05, depois=0.01)):
                n["t"] = t
    return sorted(notas, key=lambda n: n["t"])


def no_ataque(y, ts, fmin, fmax, antes=0.07, depois=0.01):
    """Leva cada nota ao começo do ataque: o ponto em que a energia (entre fmin e fmax) sobe mais rápido.
    Os detectores marcam o pico da energia, 20 a 40 ms depois do som começar; com isso o atraso médio
    nas músicas de teste caiu para menos de 10 ms, igual ao da bateria."""
    nfft, hop = 1024, 64
    fq = librosa.fft_frequencies(sr=SR, n_fft=nfft)
    banda = (fq >= fmin) & (fq < fmax)
    out = []
    for t in ts:
        a = max(0, int((t - antes - 0.03) * SR))
        b = min(len(y), int((t + depois + 0.03) * SR))
        seg = y[a:b]
        if len(seg) < nfft // 2:
            out.append(t)
            continue
        E = np.abs(librosa.stft(seg, n_fft=nfft, hop_length=hop))[banda].sum(0)
        L = 10 * np.log10(E ** 2 + 1e-10)
        d = np.convolve(np.diff(L, prepend=L[0]), np.ones(3) / 3, "same")
        tq = a / SR + np.arange(len(d)) * hop / SR
        janela = (tq >= t - antes) & (tq <= t + depois)
        out.append(float(tq[janela][np.argmax(d[janela])]) if janela.any() else t)
    return out


def altura_em(ev, mo, t, grave):
    """Altura da nota em t. Guitarra: as notas do Basic Pitch que começam junto (acorde) ou, se nenhuma
    começa, as que estão soando logo depois do ataque (nota repetida). Baixo: sempre a que está soando
    60 ms depois do ataque (acertou mais nas músicas de teste). Sem nenhuma, a nota mais forte da rede."""
    ini = [] if grave else [n for n in ev if abs(n[0] - t) < 0.06]
    soando = ini or [n for n in ev if n[0] - 0.05 <= t + 0.06 <= n[1]]
    if soando:
        a = max(n[3] for n in soando)
        alturas = [n[2] for n in soando if n[3] >= 0.6 * a]
        if grave:
            return float(min(alturas)), False
        # Guitarra: acorde = duas ou mais notas diferentes começando juntas (o acorde de quinta do rock
        # só tem duas). Nota que só está soando (repetida) herda o acorde se tiver três notas diferentes.
        classes = len({x % 12 for x in alturas})
        return float(min(alturas)), classes >= (2 if ini else 3)
    N = mo.get("note") if mo is not None else None
    if N is None:
        return None, False
    i0, i1 = int(round((t + 0.03) * FPS_BP)), int(round((t + 0.25) * FPS_BP))
    if i0 >= len(N):
        return None, False
    col = N[i0:max(i0 + 1, i1)].max(axis=0).copy()  # 88 alturas, do MIDI 21 ao 108
    lo, hi = (28, 67) if grave else (40, 96)
    col[:lo - 21] = 0
    col[hi - 20:] = 0
    if col.max() < 0.1:
        return None, False
    return float(np.where(col >= 0.7 * col.max())[0][0] + 21), False


def notas_cordas(caminho, fx, grave):
    """Guitarra (grave=False) ou baixo (grave=True): ataque primeiro, altura depois."""
    mo, ev = basic_pitch(caminho, grave)
    ats = None if grave else ataques_strum(caminho)
    if ats is None:
        ats = ataques_fluxo(fx, 1000 if grave else None, 0.3 if grave else 0.2)
    ts, ss = ats
    if not grave:
        # O STRUM deixa passar parte dos ataques que se ouvem (medido: de 10% a 43% dos ataques fortes da
        # faixa ficavam sem nota, e não eram vazamento da bateria). Entram os ataques fortes do espectro
        # que não têm ataque do STRUM a menos de 70 ms; com força menor, para ficarem atrás na escolha.
        tf, sf = ataques_fluxo(fx, None, 0.5)
        base = np.array(ts) if len(ts) else np.zeros(0)
        novos = [(t, 0.3 + 0.1 * min(1.0, v)) for t, v in zip(tf, sf) if len(base) == 0 or np.min(np.abs(base - t)) > 0.07]
        juntos = sorted(list(zip(ts, ss)) + novos)
        ts, ss = [x[0] for x in juntos], [x[1] for x in juntos]
    ts = no_ataque(fx.y, ts, 30 if grave else 80, 1000 if grave else 8000)
    if grave:
        ts, ss = estalos_baixo(fx, mo, ev, ts, ss)
    notas = []
    for t, s in zip(ts, ss):
        if not (fx.viva_local(t) if grave else fx.viva(t, 0.08)):
            continue
        p, acorde = altura_em(ev, mo, t, grave)
        if p is None:
            continue
        notas.append({"t": float(t), "s": float(s), "p": p, "acorde": acorde})
    if grave:
        # Música em que o baixo só entra no fim: no trecho sem baixo sobram notas soltas (vazamento de outro
        # instrumento). Baixo de verdade soa: a nota só fica se, nos 8 s de cada lado, a faixa passa de 10%
        # do volume geral em pelo menos 10% do tempo.
        w = int(8.0 * FPS)
        alto = fx.rms >= 0.1 * fx.ref
        notas = [n for n in notas if alto[max(0, fr(n["t"]) - w):fr(n["t"]) + w].mean() >= 0.1]
    pistas_frase(notas, "salto" if grave else "frase")  # guitarra e baixo: a mesma nota fica sempre na mesma pista dentro da frase
    duracoes(notas, ev)
    return notas


# ---------- teclado (ou a voz, quando a música não tem teclado) ----------
# Medido nas músicas reais com o método antigo (só o Basic Pitch): de 16% a 33% das notas ficavam longe de
# um ataque, até 35% vinham em rajadas de menos de 110 ms (a voz oscila e o Basic Pitch parte uma nota em
# várias) e, nas faixas de piano, só 15% a 25% dos ataques fortes tinham nota.
SUBIDA_TECLADO = 6.0   # dB: quanto o som precisa subir na altura de uma nota sem ataque (0 desliga)


def notas_teclado(caminho, fx):
    # A faixa do teclado pode ser a voz somada a outros instrumentos bem mais baixos (os trechos sem voz):
    # por isso o piso de volume aqui é menor (3%).
    mo, ev = basic_pitch(caminho, False)
    if not ev:
        return []
    ref = float(np.percentile([n[3] for n in ev], 90))
    ta, sa = ataques_fluxo(fx, None, 0.25)
    ta = np.array(no_ataque(fx.y, ta, 80, 8000)) if len(ta) else np.zeros(0)
    sa = np.array(sa)
    usados = np.zeros(len(ta), bool)
    # Nota sem ataque só fica se o som sobe na altura dela (nota ligada de verdade). Sem subida, é a
    # ressonância de uma nota que já estava soando, que o Basic Pitch marca como nota nova.
    hopc = 256
    CQ = np.abs(librosa.cqt(fx.y, sr=SR, hop_length=hopc, fmin=librosa.midi_to_hz(36), n_bins=72)) if SUBIDA_TECLADO else None

    def sobe(t, alturas):
        m = -99.0
        for p in alturas:
            b = int(round(p)) - 36
            f = int(t * SR / hopc)
            if 0 <= b < 72 and f + 2 < CQ.shape[1]:
                d = CQ[b, f + 2:f + 8].mean()
                a = CQ[b, max(0, f - 8):max(1, f - 2)].mean()
                m = max(m, 20 * np.log10((d + 1e-6) / (a + 1e-6)))
        return m
    grupos = []
    for n in ev:
        if grupos and n[0] - grupos[-1][0][0] < 0.035:
            grupos[-1].append(n)
        else:
            grupos.append([n])
    cand = []
    for g in grupos:
        a = max(n[3] for n in g)
        t = float(g[0][0])
        if a < 0.3 * ref or not fx.viva_local(t, piso=0.03):
            continue
        alturas = [n[2] for n in g if n[3] >= 0.6 * a]
        s = float(a)
        if len(ta):
            i = int(np.argmin(np.abs(ta - t)))
            if abs(ta[i] - t) <= 0.06:      # há um ataque no som: o momento da nota é o dele
                t, usados[i] = float(ta[i]), True
            elif not fx.viva_local(t):      # trecho muito baixo e sem ataque: é vazamento de outro instrumento
                continue
            elif SUBIDA_TECLADO and sobe(t, alturas) < SUBIDA_TECLADO:
                continue
            else:
                s *= 0.7                     # nota sem ataque nítido (voz ligada): fica, mas atrás na escolha
        cand.append({"t": t, "s": s, "p": float(max(alturas)), "acorde": len({x % 12 for x in alturas}) >= 3})
    # ataques fortes sem nota nova do Basic Pitch: acorde ou nota repetida. A altura é a da nota que está soando.
    tc = np.array([c["t"] for c in cand]) if cand else np.zeros(0)
    for i in np.where((~usados) & (sa >= 0.5))[0]:
        t = float(ta[i])
        if (len(tc) and np.min(np.abs(tc - t)) < 0.07) or not fx.viva_local(t, piso=0.03):
            continue
        soando = [n for n in ev if n[0] - 0.05 <= t + 0.06 <= n[1] and n[3] >= 0.3 * ref]
        if not soando:
            continue
        a = max(n[3] for n in soando)
        alturas = [n[2] for n in soando if n[3] >= 0.6 * a]
        cand.append({"t": t, "s": 0.6 * float(a), "p": float(max(alturas)), "acorde": len({x % 12 for x in alturas}) >= 3})
    cand.sort(key=lambda n: n["t"])
    # rajadas: mesma nota (até um semitom) em menos de 0,2 s é oscilação, fica a primeira;
    # notas diferentes a menos de 0,2 s, fica a mais forte (o teclado fica jogável: no máximo 5 notas por segundo).
    notas = []
    for n in cand:
        if notas:
            u = notas[-1]
            dt = n["t"] - u["t"]
            if dt < 0.2 and abs(n["p"] - u["p"]) <= 1:
                u["s"] = max(u["s"], n["s"])
                continue
            if dt < 0.2:
                if n["s"] > u["s"]:
                    notas[-1] = n
                continue
        notas.append(n)
    pistas_frase(notas)
    return notas


# ---------- notas longas (segurar a tecla): só guitarra e baixo ----------
SEGURAR_MIN = 0.45   # s: nota mais curta que isso é só um toque


def duracoes(notas, ev):
    """Quanto cada nota soa, pela nota do Basic Pitch que começa junto dela (ou que está soando logo depois)."""
    ini = [n[0] for n in ev]
    for n in notas:
        t = n["t"]
        a, b = bisect.bisect_left(ini, t - 0.08), bisect.bisect_right(ini, t + 0.08)
        c = [x for x in ev[a:b] if x[1] > t + 0.1]
        if not c:
            c = [x for x in ev[max(0, a - 40):a] if x[0] <= t + 0.06 <= x[1]]
        n["d"] = float(max(c, key=lambda x: x[3])[1] - t) if c else 0.0


def sustentar(notas):
    """Guarda quanto a nota soa, se for pelo menos SEGURAR_MIN. O jogo encurta a cauda para ela terminar
    antes da próxima nota da dificuldade escolhida (no fácil há menos notas, então sobram mais notas longas)."""
    for n in notas:
        d = min(n.get("d", 0.0), 6.0)
        n["d"] = round(d, 2) if d >= SEGURAR_MIN else 0.0


# ---------- grade do ritmo ----------
def grade(batidas):
    g = []
    for a, b in zip(batidas, batidas[1:]):
        d = b - a
        g += [a + d * k / 4 for k in range(4)] + [a + d / 3, a + 2 * d / 3]
    g.append(batidas[-1])
    return np.array(sorted(g))


def encaixar(notas, G, lim=0.04):
    """Puxa cada nota para a semicolcheia (ou tercina) mais próxima, se estiver a até 40 ms."""
    if G is None or len(G) == 0:
        return
    for n in notas:
        i = int(np.searchsorted(G, n["t"]))
        cands = [G[j] for j in (i - 1, i) if 0 <= j < len(G)]
        best = min(cands, key=lambda x: abs(x - n["t"]))
        if abs(best - n["t"]) <= lim:
            n["t"] = float(best)


def limpar(ns, bateria=False):
    out = []
    for n in sorted(ns, key=lambda n: (n["t"], -n["s"])):
        if any(abs(o["t"] - n["t"]) < 0.03 and (not bateria or o["l"] == n["l"]) for o in out[-4:]):
            continue
        out.append(n)
    return out


def analisar(arqs, mix_wav):
    """arqs: gtr/bass/keys/drums -> arquivo de áudio da faixa daquele instrumento."""
    print("  Achando as batidas e os compassos (Madmom)…")
    batidas, posicoes = batidas_madmom(mix_wav)
    if batidas is None:
        y = librosa.load(str(mix_wav), sr=SR, mono=True)[0]
        bt = librosa.beat.beat_track(y=y, sr=SR, hop_length=HOP, units="time")[1]
        batidas = [float(b) for b in bt]
        posicoes = [i % 4 + 1 for i in range(len(batidas))]
    bpm = 60 / float(np.median(np.diff(batidas))) if len(batidas) > 1 else 120.0
    G = grade(batidas) if len(batidas) > 1 else None
    F = {k: Faixa(librosa.load(str(p), sr=SR, mono=True)[0]) for k, p in arqs.items()}
    print("  Transcrevendo " + ", ".join(n for k, n in (("gtr", "guitarra"), ("bass", "baixo"), ("keys", "teclado"), ("voz", "voz"), ("synth", "sintetizador")) if k in arqs) + " (Basic Pitch)…")
    notas = {}
    for k, grave, topo in (("gtr", False, False), ("bass", True, False), ("keys", False, True), ("voz", False, True), ("synth", False, True)):
        if k not in arqs:
            continue
        try:
            if k in ("keys", "voz", "synth"):
                # teclado, voz e sintetizador têm ataque mais suave que corda palhetada: filtro mais frouxo
                notas[k] = notas_teclado(arqs[k], F[k])
                if k == "voz":
                    # a voz tem nota longa (segurar a tecla), como guitarra e baixo
                    duracoes(notas[k], basic_pitch(arqs[k], False)[1])
            else:
                notas[k] = notas_cordas(arqs[k], F[k], grave)
        except Exception as e:
            print(f"  (Basic Pitch não funcionou em {k}: {e}. Usando o librosa.)")
            notas[k] = melodico(F[k], grave)
    if "keys2" in arqs and "keys" in notas:
        # O teclado segue a voz; onde ninguém canta (2 s para cada lado), entram os outros instrumentos.
        try:
            extra = notas_teclado(arqs["keys2"], F["keys2"])
        except Exception:
            extra = []
        tv = np.array([n["t"] for n in notas["keys"]])
        extra = [n for n in extra if len(tv) == 0 or np.min(np.abs(tv - n["t"])) > 2.0]
        notas["keys"] = sorted(notas["keys"] + extra, key=lambda n: n["t"])
        pistas_frase(notas["keys"])
    for k in INSTRUMENTOS:
        notas.setdefault(k, [])   # instrumento que a música não tem: lista vazia
    print("  Transcrevendo a bateria (STRUM)…")
    notas["drums"] = bateria_strum(arqs["drums"], bpm) or bateria(F["drums"])
    notas["drums"] = ataques_bateria(F["drums"].y, notas["drums"])
    for k in notas:
        # Sem encaixe na grade: medido em música real, puxar as notas para a grade de batidas tirava
        # do lugar 4 em cada 10 notas de baixo e bateria (mais de 25 ms). O momento fica o do ataque no áudio.
        if ENCAIXAR:
            encaixar(notas[k], G)
        notas[k] = limpar(notas[k], k == "drums")
        if k in ("gtr", "bass", "voz"):
            sustentar(notas[k])
        niveis(notas[k], batidas, chimbal=(k == "drums"))
    return notas, batidas, posicoes, bpm


def salvar(pasta, nome, dur, bpm, batidas, posicoes, notas, fontes, instrumentos=None, faixas=None):
    info = {
        "titulo": nome, "duracao": round(dur, 2), "bpm": round(bpm, 1),
        "batidas": [round(b, 3) for b in batidas], "posicoes": posicoes,
        "faixas": faixas or ["guitarra.mp3", "baixo.mp3", "teclado.mp3", "bateria.mp3", "resto.mp3"],
        "fontes": fontes, "pistas": PISTAS, "bateria_no_ataque": True,
        "notas": [[[round(n["t"], 3), n["l"], n["n"], round(n["s"], 3), n["l2"], n.get("d", 0.0) if k in ("gtr", "bass", "voz") else 0.0] for n in notas.get(k, [])]
                  for k in (INSTRUMENTOS if instrumentos else INSTRUMENTOS[:4])],
    }
    if instrumentos:
        info["instrumentos"] = [k for k in INSTRUMENTOS if k in instrumentos]
    (pasta / "notas.json").write_text(json.dumps(info, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    lista_arq = MUSICAS / "lista.json"
    lista = json.loads(lista_arq.read_text(encoding="utf-8")) if lista_arq.exists() else []
    lista = [m for m in lista if m["pasta"] != pasta.name]
    # Sem faixa de piano, a música conta como sem teclado: o jogo desativa esse lugar (a faixa toca sozinha).
    item = {"pasta": pasta.name, "titulo": nome, "duracao": info["duracao"], "bpm": info["bpm"],
            "semTeclado": fontes.get("teclado") != "piano", "voz": fontes.get("teclado") == "vocals"}
    if instrumentos:
        item["inst"] = info["instrumentos"]
    lista.append(item)
    # Artista, nome limpo e origem das notas (ferramentas/nomes.py): o cartão da música no jogo mostra os três.
    try:
        sys.path.insert(0, str(AQUI / "ferramentas"))
        import nomes
        nomes.completar(lista[-1])
    except Exception as e:
        print(f"  Obs.: não consegui completar o nome da música na lista ({e}).")
    try:
        import previas
        previas.fazer(pasta, refazer=True)   # o trecho que o jogo toca ao passar o mouse na música
    except Exception as e:
        print(f"  Obs.: não consegui criar a prévia da música ({e}).")
    lista_arq.write_text(json.dumps(lista, ensure_ascii=False, indent=1), encoding="utf-8")
    cont = ", ".join(f"{r} {len(notas[k])}" for k, r in
                     (("gtr", "guitarra"), ("bass", "baixo"), ("keys", "teclado"), ("drums", "bateria"), ("voz", "voz"), ("synth", "sintetizador"))
                     if (k in instrumentos if instrumentos else k in ("gtr", "bass", "keys", "drums")))
    print(f"  Pronto! {round(bpm)} bpm, {int(dur // 60)}:{int(dur % 60):02d}, {posicoes.count(1)} compassos. Notas: {cont}.")
    if instrumentos:
        faltam = [r for k, r in (("gtr", "guitarra"), ("keys", "teclado"), ("voz", "voz"), ("synth", "sintetizador")) if k not in instrumentos]
        if faltam:
            um = len(faltam) == 1
            nomes = faltam[0] if um else ", ".join(faltam[:-1]) + " nem " + faltam[-1]
            print(f"  Obs.: a música quase não tem {nomes}; no jogo "
                  + ("esse lugar fica desativado (a faixa toca sozinha)." if um
                     else "esses lugares ficam desativados (as faixas tocam sozinhas)."))
    if fontes.get("guitarra") == "other":
        print("  Obs.: quase não achei guitarra; usei os outros instrumentos no lugar.")
    if fontes.get("teclado") == "vocals":
        print("  Obs.: a música não tem piano; no jogo o lugar do teclado fica desativado e a voz toca sozinha.")
    if fontes.get("teclado") == "other":
        print("  Obs.: quase não achei piano; no jogo o lugar do teclado fica desativado.")


def preparar(arq):
    arq = Path(arq).resolve()
    nome = arq.stem
    pasta = MUSICAS / slug(nome)
    print(f"\n♪ {nome}")
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        sep = separar(arq, td)
        E = {k: Faixa(librosa.load(str(sep / f"{k}.wav"), sr=SR, mono=True)[0]).energia for k in ("guitar", "piano", "other", "vocals")}
        top = max(E["guitar"], E["piano"], E["other"]) or 1e-9
        # Cada faixa do Demucs é um lugar na banda: guitarra, baixo, teclado (piano), bateria, voz e sintetizador
        # (o "other": synths e o que não é guitarra nem piano). Faixa fraca demais não vira lugar: toca sozinha.
        stem = {"gtr": "guitar", "bass": "bass", "keys": "piano", "drums": "drums", "voz": "vocals", "synth": "other"}
        instrumentos = [k for k in INSTRUMENTOS if k in ("bass", "drums") or E[stem[k]] >= PRESENCA * top]
        mix = td / "mix.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(arq), "-ac", "1", "-ar", "44100", str(mix)], check=True)
        arqs = {k: sep / f"{stem[k]}.wav" for k in instrumentos}
        notas, batidas, posicoes, bpm = analisar(arqs, mix)
        dur = librosa.get_duration(path=str(mix))
        print("  Gravando…")
        if pasta.exists():
            shutil.rmtree(pasta)
        pasta.mkdir(parents=True)
        for k in INSTRUMENTOS:
            mp3([sep / f"{stem[k]}.wav"], pasta / FAIXA[k])
    try:      # capa do cartão da música, tirada de dentro do MP3 (ferramentas/capas.py); sem capa, o cartão fica como antes
        import capas
        capas.tirar(arq, pasta)
    except Exception as e:
        print(f"  Obs.: não consegui tirar a capa ({e}).")
    fontes = {"guitarra": "guitar" if "gtr" in instrumentos else "nenhuma", "teclado": "piano" if "keys" in instrumentos else "nenhum"}
    try:      # altura da voz, para cantar no microfone (ferramentas/altura_voz.py); sem ela, o microfone vale só pelo ritmo
        if "voz" in instrumentos:
            import altura_voz
            altura_voz.fazer(pasta)
    except Exception as e:
        print(f"  Obs.: não consegui guardar a altura da voz ({e}).")
    salvar(pasta, nome, dur, bpm, batidas, posicoes, notas, fontes, instrumentos, [FAIXA[k] for k in INSTRUMENTOS])


def refazer_notas(pasta):
    """Refaz só as notas de uma música já separada (bem mais rápido, sem o Demucs)."""
    info = json.loads((pasta / "notas.json").read_text(encoding="utf-8"))
    print(f"\n♪ {info['titulo']} (refazendo só as notas)")
    with tempfile.TemporaryDirectory() as td:
        mix = Path(td) / "mix.wav"
        ent = [str(pasta / f) for f in info["faixas"]]
        cmd = ["ffmpeg", "-y", "-loglevel", "error"]
        for e in ent:
            cmd += ["-i", e]
        cmd += ["-filter_complex", f"amix=inputs={len(ent)}:normalize=0", "-ac", "1", "-ar", "44100", str(mix)]
        subprocess.run(cmd, check=True)
        inst = info.get("instrumentos")
        if inst:   # música com voz e sintetizador nos seus lugares: só os instrumentos que ela tem
            arqs = {k: pasta / FAIXA[k] for k in inst}
        else:
            arqs = {"gtr": pasta / "guitarra.mp3", "bass": pasta / "baixo.mp3", "keys": pasta / "teclado.mp3", "drums": pasta / "bateria.mp3"}
        notas, batidas, posicoes, bpm = analisar(arqs, mix)
    salvar(pasta, info["titulo"], info["duracao"], bpm, batidas, posicoes, notas, info.get("fontes", {}), inst, info["faixas"])


def main():
    MUSICAS.mkdir(exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "--refazer-notas":
        alvos = [MUSICAS / a for a in sys.argv[2:]] or sorted(p for p in MUSICAS.iterdir() if (p / "notas.json").exists())
        for p in alvos:
            refazer_notas(p)
        return
    if len(sys.argv) > 1:
        arqs = [Path(a) for a in sys.argv[1:]]
    else:
        ENTRADA.mkdir(exist_ok=True)
        feitos = {p.name for p in MUSICAS.iterdir() if p.is_dir()}
        arqs = [p for d in (ENTRADA, AQUI / "MP3", AQUI) if d.is_dir() for p in sorted(d.iterdir())
                if p.is_file() and p.suffix.lower() in EXT and slug(p.stem) not in feitos]
        if not arqs:
            print("Nenhuma música nova. Coloque arquivos MP3, WAV, M4A ou FLAC na pasta 'entrada'.")
            return
    for a in arqs:
        if not a.exists():
            print(f"Não achei o arquivo: {a}")
            continue
        preparar(a)
    print("\nTudo pronto. Abra o jogo com jogar.command.")


if __name__ == "__main__":
    main()
