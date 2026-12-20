"""Mede, numa música preparada, o quanto as notas de cada instrumento batem com os ataques do som.

Uso:  .venv/bin/python ferramentas/medir.py <pasta-da-musica> [...]
  desvio   atraso mediano das notas em relação ao ataque mais próximo (ms)
  longe    notas a mais de 45 ms de qualquer ataque (não vale para a bateria: lá a medida engana)
  cobre    ataques fortes da faixa que têm nota
"""
import collections
import json
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
import librosa
import numpy as np

AQUI = Path(__file__).resolve().parent.parent
for nome in sys.argv[1:]:
    D = AQUI / "musicas" / nome
    J = json.loads((D / "notas.json").read_text(encoding="utf-8"))
    print(f"{nome}  {J['bpm']:.0f} bpm  {J['duracao']:.0f} s  fontes {J.get('fontes')}")
    for i, arq in enumerate(("guitarra", "baixo", "teclado", "bateria")):
        N = J["notas"][i]
        if not N:
            print(f"  {arq:9s} sem notas")
            continue
        y, sr = librosa.load(str(D / f"{arq}.mp3"), sr=22050, mono=True)
        o = librosa.onset.onset_strength(y=y, sr=sr, hop_length=128)
        pk = librosa.onset.onset_detect(onset_envelope=o, sr=sr, hop_length=128, units="time", delta=0.05, wait=8)
        st = o[librosa.time_to_frames(pk, sr=sr, hop_length=128)]
        forte = pk[st >= np.percentile(st, 60)]
        ts = np.array(sorted({n[0] for n in N}))
        d = np.array([pk[np.argmin(np.abs(pk - t))] - t for t in ts])
        med = float(np.median(d))
        L = collections.Counter(n[1] for n in N)
        print(f"  {arq:9s} {len(N):5d} notas  {len(ts) / J['duracao'] * 60:4.0f}/min  desvio {med * 1000:4.0f} ms  "
              f"longe {100 * np.mean(np.abs(d - med) > 0.045):3.0f}%  "
              f"cobre {100 * np.mean([np.min(np.abs(ts + med - t)) < 0.06 for t in forte]):3.0f}%  "
              f"<150ms {int((np.diff(ts) < 0.15).sum()):4d}  pistas {[L.get(k, 0) for k in range(5)]}  "
              f"acordes {sum(n[4] >= 0 for n in N)}  longas {sum(len(n) > 5 and n[5] > 0 for n in N)}")
