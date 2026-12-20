"""Curva de ataques de corda do STRUM (rede V2 treinada em ataques de guitarra).

Uso (com .venv-strum):
  .venv-strum/bin/python ferramentas/strum_ataques.py FAIXA.wav SAIDA.npz
Saída: p (probabilidade de ataque em cada quadro) e fps (quadros por segundo).
Sem o atraso de 25 ms que o STRUM soma: o preparar.py acha o começo de cada ataque no som.
"""
import os
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
os.environ.setdefault("WANDB_MODE", "disabled")
STRUM = Path(__file__).resolve().parent.parent / "vendor" / "strum"
entrada, saida = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
os.chdir(STRUM)
sys.path[:0] = [str(STRUM), str(STRUM / "scripts")]

import numpy as np
import librosa
import torch
from src.inference.guitar_hybrid_v2 import _get_hybrid_charter
import preprocess_guitar_windows as pgw

rede = _get_hybrid_charter(device="cpu").onset
a, _ = librosa.load(str(entrada), sr=pgw.SAMPLE_RATE, mono=True)
# Mesmo ajuste de volume do STRUM: faixas do Demucs variam muito de nível.
rms = float(np.sqrt(np.mean(a ** 2)))
if 1e-8 < rms < 0.05:
    a = a * min(0.05 / rms, 500.0)
    pico = float(np.abs(a).max())
    if pico > 1:
        a = a / pico
with torch.inference_mode():
    x = pgw.compute_log_mel(a.astype(np.float32)).unsqueeze(0).unsqueeze(0)
    p = torch.sigmoid(rede(x).squeeze(0)).numpy().astype(np.float32)
np.savez(saida, p=p, fps=np.array(pgw.SAMPLE_RATE / pgw.HOP_LENGTH))
print("STRUM ataques:", len(p), "quadros")
