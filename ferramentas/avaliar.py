"""Mede a precisão de cada ferramenta nas músicas de teste (as que têm gabarito).

Para cada música em teste/ roda:
  atual        preparar.py de hoje (Demucs + Basic Pitch + librosa + Madmom)
  atual-limpo  o mesmo, mas com cada instrumento já isolado (mostra quanto a separação atrapalha)
  strum        STRUM nas faixas do Demucs
  adtof        ADTOF na bateria do Demucs
  mt3          YourMT3+ direto na mistura
  beat_this    batidas e compassos (comparado com o Madmom)

Nota de precisão: F1 dos inícios de nota, com tolerância de 50 ms e de 100 ms.
Acordes contam como um evento (notas que começam a menos de 35 ms uma da outra).

Uso:  .venv/bin/python ferramentas/avaliar.py [nome-da-musica ...] [--so-tabela]
Os resultados de cada ferramenta ficam guardados em teste/<música>/saidas/ e não são refeitos.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")
AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AQUI))
TESTE = AQUI / "teste"
INST = {"gtr": "guitarra", "bass": "baixo", "keys": "teclado", "drums": "bateria"}
CLASSES = {"bumbo": {35, 36}, "caixa": {37, 38, 40}, "chimbal": {42, 44, 46},
           "prato": {49, 51, 52, 53, 55, 57, 59}, "tom": {41, 43, 45, 47, 48, 50}}


def juntar(ts, janela=0.035):
    out = []
    for t in sorted(ts):
        if not out or t - out[-1] >= janela:
            out.append(float(t))
    return np.array(out)


def nota(ref, est):
    """F1 a 50 e 100 ms, precisão/revocação a 50 ms e o desvio médio (ms) das notas que casaram."""
    import mir_eval
    ref, est = juntar(ref), juntar(est)
    if len(ref) == 0 or len(est) == 0:
        return dict(f50=0.0, f100=0.0, p=0.0, r=0.0, desvio=0.0, n_ref=len(ref), n_est=len(est))
    f50, p, r = mir_eval.onset.f_measure(ref, est, window=0.05)
    f100 = mir_eval.onset.f_measure(ref, est, window=0.10)[0]
    pares = mir_eval.util.match_events(ref, est, 0.05)
    desvio = float(np.mean([est[j] - ref[i] for i, j in pares]) * 1000) if pares else 0.0
    return dict(f50=round(f50, 3), f100=round(f100, 3), p=round(p, 3), r=round(r, 3),
                desvio=round(desvio, 1), n_ref=len(ref), n_est=len(est))


def guardado(arq, fazer):
    if arq.exists():
        return json.loads(arq.read_text())
    dado = fazer()
    arq.write_text(json.dumps(dado))
    return dado


def rodar(pasta):
    import preparar as P
    gab = json.loads((pasta / "gabarito.json").read_text())
    S = pasta / "saidas"
    S.mkdir(exist_ok=True)
    mix = pasta / "mix.wav"
    R = {}

    # ---- Demucs
    dm = S / "demucs"
    if not (dm / "drums.wav").exists():
        with tempfile.TemporaryDirectory() as td:
            sep = P.separar(mix, Path(td))
            shutil.copytree(sep, dm, dirs_exist_ok=True)
    import librosa
    E = {k: P.Faixa(librosa.load(str(dm / f"{k}.wav"), sr=P.SR, mono=True)[0]).energia for k in ("guitar", "piano", "other")}
    top = max(E.values()) or 1e-9
    g_src = "guitar" if E["guitar"] >= 0.15 * top else "other"
    k_src = "piano" if E["piano"] >= 0.15 * top or g_src == "other" else "other"
    arqs = {"gtr": dm / f"{g_src}.wav", "bass": dm / "bass.wav", "keys": dm / f"{k_src}.wav", "drums": dm / "drums.wav"}

    def analise(a):
        notas, batidas, posicoes, bpm = P.analisar(a, mix)
        return {"notas": {k: [[n["t"], n["l"]] for n in v] for k, v in notas.items()},
                "batidas": [float(b) for b in batidas], "posicoes": [int(x) for x in posicoes], "bpm": float(bpm)}

    atual = guardado(S / "atual.json", lambda: analise(arqs))
    limpo = guardado(S / "atual_limpo.json", lambda: analise({k: pasta / "faixas" / f"{v}.wav" for k, v in INST.items()}))

    # ---- STRUM (ambiente próprio)
    def strum():
        ent = S / "strum_in"
        ent.mkdir(exist_ok=True)
        for de, para in ((arqs["drums"], "bateria.wav"), (arqs["gtr"], "guitarra.wav"), (arqs["bass"], "baixo.wav")):
            if not (ent / para).exists():
                os.symlink(de, ent / para)
        subprocess.run([str(AQUI / ".venv-strum/bin/python"), str(AQUI / "ferramentas/strum_notas.py"),
                        str(ent), f"{atual['bpm']:.2f}", str(S / "strum.tmp.json")], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        d = json.loads((S / "strum.tmp.json").read_text())
        (S / "strum.tmp.json").unlink()
        return d
    st = guardado(S / "strum.json", strum)

    # ---- ADTOF
    def adtof():
        import pretty_midi
        from adtof_pytorch import transcribe_to_midi
        transcribe_to_midi(str(arqs["drums"]), str(S / "adtof.mid"))
        pm = pretty_midi.PrettyMIDI(str(S / "adtof.mid"))
        return sorted([float(n.start), int(n.pitch)] for i in pm.instruments for n in i.notes)
    ad = guardado(S / "adtof.json", adtof)

    # ---- YourMT3+ (ambiente próprio)
    def mt3():
        subprocess.run([str(AQUI / ".venv-mt3/bin/python"), str(AQUI / "ferramentas/mt3_notas.py"),
                        str(mix), str(S / "mt3.tmp.json")], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        d = json.loads((S / "mt3.tmp.json").read_text())["notas"]
        (S / "mt3.tmp.json").unlink()
        return d
    mt = guardado(S / "mt3.json", mt3)

    # ---- Beat This!
    def beat_this():
        from beat_this.inference import File2Beats
        b, d = File2Beats(checkpoint_path="final0", device="cpu", dbn=False)(str(mix))
        return {"batidas": [float(x) for x in b], "compassos": [float(x) for x in d]}
    bt = guardado(S / "beat_this.json", beat_this)

    # ---- notas
    ref = {k: [n[0] for n in gab["notas"][v]] for k, v in INST.items()}
    mt_inst = {"gtr": lambda n: not n[4] and 24 <= n[3] <= 31, "bass": lambda n: not n[4] and 32 <= n[3] <= 39,
               "keys": lambda n: not n[4] and n[3] <= 23, "drums": lambda n: n[4]}
    for k in INST:
        R[k] = {
            "atual": nota(ref[k], [n[0] for n in atual["notas"][k]]),
            "atual-limpo": nota(ref[k], [n[0] for n in limpo["notas"][k]]),
            "mt3": nota(ref[k], [n[0] for n in mt if mt_inst[k](n)]),
        }
        if INST[k] in st:
            R[k]["strum"] = nota(ref[k], [n[0] for n in st[INST[k]]])
    R["drums"]["adtof"] = nota(ref["drums"], [n[0] for n in ad])

    # ---- bateria por peça (bumbo e caixa são o que mais se sente no jogo)
    pecas = {}
    for nome, gm in (("bumbo", CLASSES["bumbo"]), ("caixa", CLASSES["caixa"])):
        r = [n[0] for n in gab["notas"]["bateria"] if n[2] in gm]
        lane = 0 if nome == "bumbo" else 1
        pecas[nome] = {
            "atual": nota(r, [n[0] for n in atual["notas"]["drums"] if n[1] == lane]),
            "adtof": nota(r, [n[0] for n in ad if n[1] in gm]),
            "mt3": nota(r, [n[0] for n in mt if n[4] and n[2] in gm]),
        }
        if "bateria" in st:
            pecas[nome]["strum"] = nota(r, [n[0] for n in st["bateria"] if n[1] == lane and not n[2]])
    R["pecas"] = pecas

    # ---- batidas e compassos
    import mir_eval
    def bf(r, e):
        return round(float(mir_eval.beat.f_measure(np.array(r), np.array(e), 0.07)), 3) if len(e) else 0.0
    comp_mm = [b for b, p in zip(atual["batidas"], atual["posicoes"]) if p == 1]
    R["batidas"] = {"madmom": bf(gab["batidas"], atual["batidas"]), "beat_this": bf(gab["batidas"], bt["batidas"])}
    R["compassos"] = {"madmom": bf(gab["compassos"], comp_mm), "beat_this": bf(gab["compassos"], bt["compassos"])}
    R["bpm"] = {"certo": gab["bpm"], "madmom": round(atual["bpm"], 1),
                "beat_this": round(60 / float(np.median(np.diff(bt["batidas"]))), 1) if len(bt["batidas"]) > 1 else 0}
    R["fontes"] = {"guitarra": g_src, "teclado": k_src}
    return R


def tabela(T):
    nomes = {"gtr": "Guitarra", "bass": "Baixo", "keys": "Teclado", "drums": "Bateria"}
    ferr = ["atual", "atual-limpo", "strum", "adtof", "mt3"]
    print("\nF1 a 50 ms (média das músicas)  |  F1 a 100 ms  |  desvio médio em ms")
    print(f"{'':10s}" + "".join(f"{f:>22s}" for f in ferr))
    for k, nome in nomes.items():
        linha = f"{nome:10s}"
        for f in ferr:
            vals = [T[m][k][f] for m in T if f in T[m][k]]
            if not vals:
                linha += f"{'-':>22s}"
                continue
            linha += f"{np.mean([v['f50'] for v in vals]):9.2f} |{np.mean([v['f100'] for v in vals]):5.2f} |{np.mean([v['desvio'] for v in vals]):+5.0f}"
        print(linha)
    for p in ("bumbo", "caixa"):
        linha = f"{'  ' + p:10s}"
        for f in ferr:
            vals = [T[m]["pecas"][p][f] for m in T if f in T[m]["pecas"][p]]
            linha += f"{np.mean([v['f50'] for v in vals]):9.2f} |{np.mean([v['f100'] for v in vals]):5.2f} |{np.mean([v['desvio'] for v in vals]):+5.0f}" if vals else f"{'-':>22s}"
        print(linha)
    print("\nBatidas e compassos (F1 a 70 ms) e BPM")
    for m in T:
        print(f"  {m:16s} batidas: madmom {T[m]['batidas']['madmom']:.2f}  beat_this {T[m]['batidas']['beat_this']:.2f}"
              f"   compassos: madmom {T[m]['compassos']['madmom']:.2f}  beat_this {T[m]['compassos']['beat_this']:.2f}"
              f"   bpm certo {T[m]['bpm']['certo']}  madmom {T[m]['bpm']['madmom']}  beat_this {T[m]['bpm']['beat_this']}")
    print("\nPor música (F1 a 50 ms)")
    for m in T:
        print(f"  {m}  (guitarra veio de '{T[m]['fontes']['guitarra']}', teclado de '{T[m]['fontes']['teclado']}')")
        for k, nome in nomes.items():
            print(f"    {nome:9s}" + "  ".join(f"{f} {v['f50']:.2f} ({v['n_est']}/{v['n_ref']})" for f, v in T[m][k].items()))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    pastas = [TESTE / a for a in args] or sorted(p for p in TESTE.iterdir() if (p / "gabarito.json").exists())
    T = {}
    for p in pastas:
        print(f"\n=== {p.name}", flush=True)
        T[p.name] = rodar(p)
        (TESTE / "resultados.json").write_text(json.dumps(T, indent=1))
    tabela(T)


if __name__ == "__main__":
    main()
