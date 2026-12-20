"""Cria a prévia de cada música: 20 segundos com todas as faixas juntas, em musicas/<pasta>/previa.mp3.

    .venv/bin/python ferramentas/previas.py            (só as que ainda não têm)
    .venv/bin/python ferramentas/previas.py --refazer  (todas de novo)

O jogo toca a prévia quando o mouse para em cima da música (ou quando ela é escolhida pelo controle). O trecho começa a 35% da música,
onde costuma estar o refrão. Precisa do ffmpeg. O preparar.py chama fazer() no fim de cada música.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

MUSICAS = Path(__file__).resolve().parent.parent / "musicas"
SEG = 20


def fazer(pasta, refazer=False):
    """Devolve True se a prévia existe no fim (criada agora ou antes)."""
    pasta = Path(pasta)
    saida = pasta / "previa.mp3"
    if saida.exists() and not refazer:
        return True
    ff = shutil.which("ffmpeg")
    arq = pasta / "notas.json"
    if not ff or not arq.exists():
        return False
    info = json.loads(arq.read_text(encoding="utf-8"))
    faixas = [pasta / f for f in info.get("faixas", []) if (pasta / f).exists()]
    if not faixas:
        return False
    ini = max(0.0, min(float(info.get("duracao", 60)) - SEG - 1, float(info.get("duracao", 60)) * 0.35))
    cmd = [ff, "-v", "error", "-y"]
    for f in faixas:
        cmd += ["-ss", f"{ini:.2f}", "-t", str(SEG), "-i", str(f)]
    filtro = f"amix=inputs={len(faixas)}:normalize=0,volume=0.8,afade=t=in:d=0.6,afade=t=out:st={SEG - 1.5}:d=1.5"
    cmd += ["-filter_complex", filtro, "-ac", "2", "-b:a", "128k", str(saida)]
    return subprocess.run(cmd).returncode == 0 and saida.exists()


if __name__ == "__main__":
    refazer = "--refazer" in sys.argv
    for pasta in sorted(p for p in MUSICAS.iterdir() if (p / "notas.json").exists()):
        print("ok   " if fazer(pasta, refazer) else "FALHOU", pasta.name)
