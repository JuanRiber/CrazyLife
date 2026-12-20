"""Guarda a altura da voz de cada música em musicas/<pasta>/canto.json, para cantar no microfone.

O jogo compara a nota que a pessoa canta com a nota da música. Aqui a altura é lida da faixa da voz
(voz.mp3, já separada pelo preparo) e resumida em "barras": trechos em que o cantor segura mais ou menos
a mesma nota. Cada barra é [começo, fim, nota], com a nota em número MIDI (60 = dó central, 1 = um semitom).

Como: librosa.pyin acha a altura a cada 32 ms e diz onde há voz; passa um filtro de mediana para tirar
saltos; quadros vizinhos com até 0,8 semitom de diferença viram uma barra; barra com menos de 0,12 s some.

Não mexe no notas.json nem no som. Só vale para música que tem voz.mp3 (as que têm lugar de voz).

Uso:  .venv/bin/python ferramentas/altura_voz.py <pasta-da-musica> [<pasta> ...]
      .venv/bin/python ferramentas/altura_voz.py --todas     (as que ainda não têm canto.json)
      acrescente --refazer para fazer de novo as que já têm
"""
import json
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
AQUI = Path(__file__).resolve().parent.parent
MUSICAS = AQUI / "musicas"
SR = 16000
PASSO = 512              # 32 ms
JUNTA = 0.8              # semitons: quadro que foge mais do que isso da barra abre outra
MINIMO = 0.12            # segundos: barra mais curta some
BURACO = 0.10            # segundos sem voz que ainda contam como a mesma barra


def barras(tempos, midi, junta=JUNTA, minimo=MINIMO, buraco=BURACO):
    """Junta quadros (tempo, nota MIDI ou None) em barras [começo, fim, nota]."""
    out, cur = [], None      # cur = [t0, t1, [notas]]
    passo = float(tempos[1] - tempos[0]) if len(tempos) > 1 else 0.032
    for t, m in zip(tempos, midi):
        t = float(t)
        if m is None:
            continue
        if cur and t - cur[1] <= buraco + passo and abs(m - sorted(cur[2])[len(cur[2]) // 2]) <= junta:
            cur[1] = t
            cur[2].append(m)
        else:
            if cur:
                out.append(cur)
            cur = [t, t, [m]]
    if cur:
        out.append(cur)
    res = []
    for t0, t1, ms in out:
        t1 += passo
        if t1 - t0 >= minimo:
            res.append([round(t0, 2), round(t1, 2), round(sorted(ms)[len(ms) // 2], 1)])
    return res


def altura(arq):
    """(tempos, notas MIDI ou None) da faixa da voz."""
    import librosa
    import numpy as np
    from scipy.signal import medfilt
    y, _ = librosa.load(str(arq), sr=SR, mono=True)
    pico = float(np.abs(y).max()) or 1.0
    f0, voz, prob = librosa.pyin(y, fmin=75, fmax=1000, sr=SR, frame_length=2048, hop_length=PASSO)
    rms = librosa.feature.rms(y=y, frame_length=2048, hop_length=PASSO)[0]
    n = min(len(f0), len(rms))
    f0, voz, rms = f0[:n], voz[:n], rms[:n]
    ok = voz & np.isfinite(f0) & (rms > 0.02 * pico)        # vazamento baixinho de outro instrumento não é canto
    m = np.where(ok, librosa.hz_to_midi(np.where(ok, f0, 440.0)), 0.0)
    m = np.where(ok, medfilt(m, 5), 0.0)
    tempos = librosa.frames_to_time(np.arange(n), sr=SR, hop_length=PASSO)
    return tempos, [float(x) if o and x > 0 else None for x, o in zip(m, ok)]


def fazer(pasta):
    arq = pasta / "voz.mp3"
    if not arq.exists():
        print(f"{pasta.name}: não tem faixa de voz (voz.mp3).")
        return False
    tempos, midi = altura(arq)
    bs = barras(tempos, midi)
    if len(bs) < 8:
        print(f"{pasta.name}: quase não achei canto ({len(bs)} trechos); não gravei.")
        return False
    notas = sorted(b[2] for b in bs)
    info = {"versao": 1, "barras": bs, "min": notas[len(notas) // 20], "max": notas[-1 - len(notas) // 20]}
    (pasta / "canto.json").write_text(json.dumps(info, separators=(",", ":")), encoding="utf-8")
    print(f"{pasta.name}: {len(bs)} barras, {sum(b[1] - b[0] for b in bs):.0f} s de canto, notas de {info['min']:.0f} a {info['max']:.0f}")
    return True


def main():
    refazer = "--refazer" in sys.argv
    nomes = [a.rstrip("/").split("/")[-1] for a in sys.argv[1:] if not a.startswith("--")]
    if "--todas" in sys.argv:
        nomes = sorted(p.name for p in MUSICAS.iterdir() if (p / "voz.mp3").exists())
    if not nomes:
        print(__doc__)
        return
    mudou = False
    for nome in nomes:
        pasta = MUSICAS / nome
        if (pasta / "canto.json").exists() and not refazer and "--todas" in sys.argv:
            continue
        try:
            mudou = fazer(pasta) or mudou
        except Exception as e:  # noqa: BLE001 — uma música com problema não para as outras
            print(f"{nome}: não deu ({e})")
    if mudou:
        sys.path.insert(0, str(AQUI / "ferramentas"))
        import nomes as N
        N.atualizar()


if __name__ == "__main__":
    main()
