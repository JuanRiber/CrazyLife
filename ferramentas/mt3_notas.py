"""Transcreve a mistura inteira com YourMT3+ (YPTF.MoE+Multi noPS), separando por instrumento.

Uso (com .venv-mt3):
  .venv-mt3/bin/python ferramentas/mt3_notas.py AUDIO SAIDA.json
Saída: {"notas":[[inicio, fim, altura, programa_gm, bateria(0/1)], ...]}
"""
import os, sys, json, warnings
from pathlib import Path

warnings.filterwarnings("ignore")
os.environ["WANDB_MODE"] = "disabled"
audio, saida = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
RAIZ = Path(__file__).resolve().parent.parent / "vendor" / "yourmt3"
os.chdir(RAIZ)
sys.path.insert(0, str(RAIZ / "amt" / "src"))
sys.path.insert(0, str(RAIZ))

import types
# YourMT3 importa wandb só para montar uma tabela de treino; um módulo vazio basta e nada vai para a internet.
_w = types.ModuleType("wandb"); _w.Table = lambda *a, **k: None; sys.modules["wandb"] = _w

import torch
torch.set_num_threads(os.cpu_count() or 4)
from model_helper import load_model_checkpoint, transcribe

ck = "mc13_256_g4_all_v7_mt3f_sqr_rms_moe_wf4_n8k2_silu_rope_rp_b36_nops@last.ckpt"
args = [ck, "-p", "2024", "-tk", "mc13_full_plus_256", "-dec", "multi-t5", "-nl", "26", "-enc", "perceiver-tf",
        "-sqr", "1", "-ff", "moe", "-wf", "4", "-nmoe", "8", "-kmoe", "2", "-act", "silu", "-epe", "rope",
        "-rp", "1", "-ac", "spec", "-hop", "300", "-atc", "1", "-pr", "32"]
model = load_model_checkpoint(args=args, device="cpu")
nome = "crazylife_tmp"
mid = transcribe(model, {"filepath": str(audio), "track_name": nome})

import pretty_midi
pm = pretty_midi.PrettyMIDI(mid)
out = [[float(n.start), float(n.end), int(n.pitch), int(ins.program), int(ins.is_drum)] for ins in pm.instruments for n in ins.notes]
saida.write_text(json.dumps({"notas": sorted(out)}))
os.remove(mid)
print("YourMT3+:", len(out), "notas,", len(pm.instruments), "instrumentos")
