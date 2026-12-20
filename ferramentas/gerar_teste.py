"""Gera músicas de teste originais com gabarito: sabemos o momento exato de cada nota.

Cada música tem bateria, baixo, guitarra, teclado e uma melodia (que faz o papel da voz).
As notas saem levemente fora do tempo, como gente tocando. O FluidSynth toca o MIDI
com o soundfont GeneralUser GS e grava a mistura e cada instrumento sozinho.

Uso:  .venv/bin/python ferramentas/gerar_teste.py   (grava em teste/)
"""
import json
import random
import subprocess
from pathlib import Path

import pretty_midi

AQUI = Path(__file__).resolve().parent.parent
SAIDA = AQUI / "teste"
SF2 = AQUI / "vendor" / "soundfont" / "GeneralUser-GS.sf2"

# estilo: passos por compasso, bateria (passos), ritmo do baixo, guitarra e teclado
ESTILOS = {
    "rock": dict(passos=16, kick=[0, 8, 10], snare=[4, 12], prato=list(range(0, 16, 2)),
                 baixo=list(range(0, 16, 2)), gtr_refrao=list(range(0, 16, 2)), gtr_verso=[0, 6, 8, 14],
                 teclado=[0, 6, 8, 14]),
    "funk": dict(passos=16, kick=[0, 3, 10], snare=[4, 12], fantasma=[7, 9, 15], prato=list(range(16)),
                 baixo=[0, 3, 6, 8, 10, 11, 14], gtr_refrao=[2, 6, 10, 14, 15], gtr_verso=[2, 6, 10, 14],
                 teclado=[0, 3, 8, 11]),
    "shuffle": dict(passos=12, kick=[0, 6, 8], snare=[3, 9], prato=[0, 2, 3, 5, 6, 8, 9, 11],
                    baixo=[0, 2, 3, 5, 6, 8, 9, 11], gtr_refrao=[0, 2, 3, 5, 6, 8, 9, 11], gtr_verso=[0, 3, 6, 9],
                    teclado=[0, 5, 6, 11]),
    "balada": dict(passos=16, kick=[0, 7, 8], snare=[4, 12], prato=list(range(0, 16, 2)),
                   baixo=[0, 6, 8], gtr_refrao=[0, 4, 8, 12], gtr_verso=[0, 8], teclado=[0, 4, 8, 12]),
}

MUSICAS = [
    dict(nome="teste1-rock", estilo="rock", bpm=124, tom=40, prog=[0, 7, 9, 5], seed=1,
         gtr=30, baixo=34, teclado=0, voz=65),
    dict(nome="teste2-funk", estilo="funk", bpm=104, tom=45, prog=[0, 0, 5, 7], seed=2,
         gtr=27, baixo=33, teclado=4, voz=53),
    dict(nome="teste3-shuffle", estilo="shuffle", bpm=138, tom=43, prog=[0, 5, 0, 7], seed=3,
         gtr=29, baixo=33, teclado=16, voz=66, acelera=1.05),
    dict(nome="teste4-balada", estilo="balada", bpm=78, tom=38, prog=[0, 9, 5, 7], seed=4,
         gtr=30, baixo=33, teclado=0, voz=73),
]

MAIOR = [0, 2, 4, 5, 7, 9, 11]


def triade(raiz):
    """Tríade da escala maior a partir do grau (em semitons acima da tônica)."""
    menor = raiz % 12 in (2, 4, 9)
    return [raiz, raiz + (3 if menor else 4), raiz + 7]


def gerar(m):
    rnd = random.Random(m["seed"])
    E = ESTILOS[m["estilo"]]
    P = E["passos"]
    bpm0 = m["bpm"]
    # seções: intro 4, verso 8, refrão 8, verso 4, refrão 8 (compassos)
    secoes = [("intro", 4), ("verso", 8), ("refrao", 8), ("verso", 4), ("refrao", 8)]
    total = sum(n for _, n in secoes)
    # tempo do compasso k (aceleração suave opcional na segunda metade)
    acel = m.get("acelera", 1.0)

    def bpm_de(compasso):
        f = min(1.0, max(0.0, (compasso - total / 2) / 4))
        return bpm0 * (1 + (acel - 1) * f)

    inicio_compasso = [0.5]
    for k in range(total):
        inicio_compasso.append(inicio_compasso[-1] + 4 * 60 / bpm_de(k))

    def tempo(compasso, passo):
        dur = inicio_compasso[compasso + 1] - inicio_compasso[compasso]
        return inicio_compasso[compasso] + dur * passo / P

    def humano(t, dp):
        return max(0.0, t + rnd.gauss(0, dp))

    batidas = [tempo(k, b * P // 4) for k in range(total) for b in range(4)]
    tempos_fortes = [tempo(k, 0) for k in range(total)]

    pm = pretty_midi.PrettyMIDI(initial_tempo=bpm0)
    I = {
        "bateria": pretty_midi.Instrument(0, is_drum=True, name="bateria"),
        "baixo": pretty_midi.Instrument(m["baixo"], name="baixo"),
        "guitarra": pretty_midi.Instrument(m["gtr"], name="guitarra"),
        "teclado": pretty_midi.Instrument(m["teclado"], name="teclado"),
        "voz": pretty_midi.Instrument(m["voz"], name="voz"),
    }

    def nota(inst, t, dur, p, v):
        v = int(max(30, min(127, v + rnd.randint(-10, 10))))
        I[inst].notes.append(pretty_midi.Note(velocity=v, pitch=int(p), start=t, end=t + max(0.05, dur)))

    passo_s = lambda k: (inicio_compasso[k + 1] - inicio_compasso[k]) / P
    k = 0
    for sec, n in secoes:
        for j in range(n):
            grau = m["prog"][j % len(m["prog"])]
            raiz_b = m["tom"] + grau  # baixo
            fim_frase = (j % 4 == 3)
            ps = passo_s(k)
            # ---- bateria
            for s in range(P):
                t = tempo(k, s)
                virada = fim_frase and sec != "intro" and s >= P // 2 and (j % 8 == 7 or rnd.random() < 0.3)
                if virada:
                    if s % (P // 8) == 0:
                        tom = [50, 48, 47, 45, 43, 41][min(5, (s - P // 2) * 6 // (P // 2))]
                        nota("bateria", humano(t, 0.006), 0.1, tom, 100)
                    if s == P // 2:
                        nota("bateria", humano(t, 0.006), 0.1, 36, 100)
                    continue
                if s in E["kick"] or (sec == "refrao" and m["estilo"] == "rock" and s == 14):
                    nota("bateria", humano(t, 0.006), 0.1, 36, 105)
                if s in E["snare"] and sec != "intro":
                    nota("bateria", humano(t, 0.006), 0.1, 38, 110)
                if s in E.get("fantasma", []) and sec != "intro":
                    nota("bateria", humano(t, 0.006), 0.1, 38, 50)
                if s in E["prato"]:
                    if sec == "refrao" and m["estilo"] != "funk":
                        nota("bateria", humano(t, 0.006), 0.2, 51, 85)  # condução no ride
                    else:
                        aberto = m["estilo"] == "rock" and s == P - 2 and fim_frase
                        nota("bateria", humano(t, 0.006), 0.1, 46 if aberto else 42, 80 if s % 4 == 0 else 62)
            if j == 0:
                nota("bateria", humano(tempo(k, 0), 0.004), 1.0, 49, 115)
            # ---- baixo
            if sec != "intro" or j >= 2:
                for s in E["baixo"]:
                    oit = 12 if (m["estilo"] == "funk" and s in (6, 14)) else 0
                    prox = [x for x in E["baixo"] if x > s]
                    dur = ((prox[0] if prox else P) - s) * ps * 0.85
                    nota("baixo", humano(tempo(k, s), 0.009), dur, raiz_b + oit, 95)
            # ---- guitarra
            ritmo = E["gtr_refrao"] if sec == "refrao" else E["gtr_verso"]
            raiz_g = raiz_b + 12
            for idx, s in enumerate(ritmo):
                prox = ritmo[idx + 1] if idx + 1 < len(ritmo) else P
                dur = (prox - s) * ps * (0.9 if sec == "refrao" else 0.5)
                t = humano(tempo(k, s), 0.010)
                if m["estilo"] == "funk":
                    for p in triade(grau):  # acorde curto e alto
                        nota("guitarra", t + rnd.uniform(0, 0.006), ps * 0.8, m["tom"] + 24 + p, 90)
                elif sec == "verso" and m["estilo"] != "balada" and idx % 2 == 1:
                    riff = [0, 3, 5, 7, 10, 12][rnd.randrange(6)]  # nota solta do riff
                    nota("guitarra", t, dur, raiz_g + riff, 92)
                else:
                    for p in (0, 7, 12):  # power chord, com leve arpejo da palhetada
                        nota("guitarra", t + p / 12 * rnd.uniform(0.003, 0.012), dur, raiz_g + p, 100)
            # ---- teclado
            ac = [60 + ((m["tom"] + x) % 12) for x in triade(grau)]
            if sec == "verso" and m["estilo"] in ("rock", "balada"):
                arp = ac + [ac[0] + 12]
                passo_arp = P // 8
                for i2, s in enumerate(range(0, P, passo_arp)):
                    nota("teclado", humano(tempo(k, s), 0.010), passo_arp * ps * 0.95, arp[i2 % 4], 78)
            elif sec != "intro":
                for idx, s in enumerate(E["teclado"]):
                    t = humano(tempo(k, s), 0.010)
                    prox = E["teclado"][idx + 1] if idx + 1 < len(E["teclado"]) else P
                    for p in ac:
                        nota("teclado", t + rnd.uniform(0, 0.008), (prox - s) * ps * 0.8, p, 80)
            # ---- melodia (papel da voz)
            if sec in ("verso", "refrao"):
                escala = [m["tom"] + 36 + x for x in (0, 2, 4, 7, 9, 12, 14)]
                s = 0
                while s < P:
                    d = rnd.choice([P // 8, P // 4, P // 4, P // 2])
                    if rnd.random() < 0.7:
                        nota("voz", humano(tempo(k, s), 0.015), d * ps * 0.9, rnd.choice(escala), 85)
                    s += d
            k += 1

    for inst in I.values():
        pm.instruments.append(inst)
    fim = inicio_compasso[-1] + 1.5
    return pm, I, batidas, tempos_fortes, fim


def renderizar(pm_ou_inst, mid, wav):
    if isinstance(pm_ou_inst, pretty_midi.Instrument):
        pm = pretty_midi.PrettyMIDI(initial_tempo=120)
        pm.instruments.append(pm_ou_inst)
    else:
        pm = pm_ou_inst
    pm.write(str(mid))
    subprocess.run(["fluidsynth", "-ni", "-q", "-g", "0.5", "-r", "44100", "-F", str(wav), str(SF2), str(mid)],
                   check=True, stdout=subprocess.DEVNULL)


def main():
    SAIDA.mkdir(exist_ok=True)
    for m in MUSICAS:
        pasta = SAIDA / m["nome"]
        (pasta / "faixas").mkdir(parents=True, exist_ok=True)
        pm, I, batidas, fortes, fim = gerar(m)
        renderizar(pm, pasta / "musica.mid", pasta / "mix.wav")
        for nome, inst in I.items():
            renderizar(inst, pasta / "faixas" / f"{nome}.mid", pasta / "faixas" / f"{nome}.wav")
        gab = {
            "bpm": m["bpm"], "estilo": m["estilo"], "batidas": batidas, "compassos": fortes, "duracao": fim,
            "notas": {nome: sorted([n.start, n.end, n.pitch, n.velocity] for n in inst.notes) for nome, inst in I.items()},
        }
        (pasta / "gabarito.json").write_text(json.dumps(gab))
        print(m["nome"], f"{fim:.0f}s", {k: len(v) for k, v in gab["notas"].items()})


if __name__ == "__main__":
    main()
