"""Tira a capa de cada música de dentro do MP3 original e guarda em musicas/<pasta>/capa.jpg,
para o cartão da música no jogo.

De onde vem: o DOWNloader já baixa o MP3 com a capa do vídeo embutida. Aqui ela é cortada em quadrado
(pelo meio), reduzida para 160 por 160 e gravada como JPEG (uns 8 KB). Nada é baixado da internet.
Música cujo MP3 original não está mais em MP3/, entrada/ ou na pasta do jogo, ou que não tem capa
embutida, fica sem capa: o cartão aparece como antes.

Uso:  .venv/bin/python ferramentas/capas.py            (todas as que ainda não têm capa)
      .venv/bin/python ferramentas/capas.py --refazer  (todas, de novo)
O preparar.py já faz isso sozinho para cada música nova.
"""
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent.parent
MUSICAS = AQUI / "musicas"
LADO = 160


def tirar(mp3, pasta, lado=LADO):
    """Grava pasta/capa.jpg a partir da capa embutida no arquivo. Devolve True se gravou."""
    destino = Path(pasta) / "capa.jpg"
    tmp = destino.with_suffix(".tmp.jpg")
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3), "-an", "-map", "0:v:0", "-frames:v", "1",
                        "-vf", f"crop='min(iw,ih)':'min(iw,ih)',scale={lado}:{lado}", "-q:v", "4", str(tmp)],
                       capture_output=True)
    if r.returncode != 0 or not tmp.exists() or tmp.stat().st_size < 200:
        tmp.unlink(missing_ok=True)
        return False
    tmp.replace(destino)
    return True


def main():
    sys.path.insert(0, str(AQUI / "baixador"))
    sys.path.insert(0, str(AQUI / "ferramentas"))
    import jogo as J
    refazer = "--refazer" in sys.argv
    originais = {J.slug(a.stem): a for a in J.arquivos_de_musica(AQUI)}
    feitas = sem_original = sem_capa = 0
    for pasta in sorted(p for p in MUSICAS.iterdir() if (p / "notas.json").exists()):
        if (pasta / "capa.jpg").exists() and not refazer:
            continue
        arq = originais.get(pasta.name)
        if not arq:
            sem_original += 1
            print(f"  sem o MP3 original: {pasta.name}")
        elif tirar(arq, pasta):
            feitas += 1
        else:
            sem_capa += 1
            print(f"  sem capa embutida: {pasta.name}")
    print(f"{feitas} capa(s) gravada(s); {sem_original} sem o MP3 original; {sem_capa} sem capa embutida.")
    import nomes
    nomes.atualizar()


if __name__ == "__main__":
    main()
