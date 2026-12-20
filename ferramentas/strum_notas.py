"""Roda os transcritores do STRUM (bateria, guitarra, baixo) em faixas já separadas.

Não usa batch_pipeline.process_song: aquele caminho consulta MusicBrainz, iTunes
e yt-dlp com o nome da música. Aqui só os modelos locais rodam.

Uso (com .venv-strum):
  .venv-strum/bin/python ferramentas/strum_notas.py PASTA_COM_WAVS BPM SAIDA.json
A pasta deve ter bateria.wav, guitarra.wav e baixo.wav (os que existirem).
Saída: {"bateria":[[t,lane,cymbal,velocidade]...], "guitarra":[[t,fret,dur,pitch]...], "baixo":[...]}
"""
import os, sys, json, logging, warnings
from pathlib import Path

warnings.filterwarnings("ignore")
os.environ.setdefault("WANDB_MODE", "disabled")
STRUM = Path(__file__).resolve().parent.parent / "vendor" / "strum"
os.chdir(STRUM)
sys.path[:0] = [str(STRUM), str(STRUM / "scripts")]
logging.basicConfig(level=logging.INFO, format="%(message)s")

pasta, bpm, saida = Path(sys.argv[1]).resolve(), float(sys.argv[2]), Path(sys.argv[3]).resolve()
from batch_pipeline import BatchPipeline

bp = BatchPipeline(output_dir=pasta / "_strum", include_vocals=False, include_keys=False, device="cpu")
res = {}

def guitarra(chart):
    out = [[n.time_ms / 1000, n.fret, n.duration_ms / 1000, n.midi_pitch] for n in chart.notes]
    for c in chart.chords:
        for f in c.frets:
            out.append([c.time_ms / 1000, f, c.duration_ms / 1000, None])
    return sorted(out)

if (pasta / "bateria.wav").exists():
    ch = bp.transcribe_drums(pasta / "bateria.wav", bpm, song_folder=pasta / "_strum")
    if ch is not None:
        res["bateria"] = sorted([h.time_ms / 1000, h.lane, int(h.is_cymbal), int(h.velocity)] for h in ch.hits)
if (pasta / "guitarra.wav").exists():
    ch = bp.transcribe_guitar(pasta / "guitarra.wav", bpm)
    if ch is not None:
        res["guitarra"] = guitarra(ch)
if (pasta / "baixo.wav").exists():
    ch = bp.transcribe_bass(pasta / "baixo.wav", bpm)
    if ch is not None:
        res["baixo"] = guitarra(ch)

saida.write_text(json.dumps(res))
print("STRUM:", {k: len(v) for k, v in res.items()})
