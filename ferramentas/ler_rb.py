"""Lê um MIDI de notas no padrão Rock Band / Clone Hero (notes.mid) e devolve as notas em segundos.

Guitarra e baixo: 5 pistas (verde a laranja = pistas 0 a 4). Bateria: bumbo, caixa, amarelo, azul, verde.
Dificuldade do jogo: 0 se a nota também existe no Fácil do MIDI, 1 se existe no Médio, 2 se existe no Difícil, 3 se só no Expert.
Não lê o áudio do pacote; só as notas.

Uso:  .venv/bin/python ferramentas/ler_rb.py notas.mid saida.json
"""
import json
import sys

import mido
import pretty_midi

PARTES = {"PART GUITAR": "gtr", "PART BASS": "bass", "PART KEYS": "keys", "PART DRUMS": "drums"}


def ler(caminho):
    m = mido.MidiFile(caminho)
    pm = pretty_midi.PrettyMIDI(caminho)
    seg = pm.tick_to_time
    out = {"notas": {}, "batidas": [], "compassos": [float(x) for x in pm.get_downbeats()], "duracao": float(pm.get_end_time())}
    for tr in m.tracks:
        tick, ons, abertas = 0, [], {}
        for msg in tr:
            tick += msg.time
            if msg.type == "note_on" and msg.velocity > 0:
                abertas[msg.note] = tick
            elif msg.type in ("note_off", "note_on") and msg.note in abertas:
                ons.append((abertas.pop(msg.note), tick, msg.note))
        if tr.name == "BEAT":
            out["batidas"] = sorted(float(seg(a)) for a, _, _ in ons)
        if tr.name not in PARTES:
            continue
        facil = {a for a, _, p in ons if 60 <= p <= 64}
        medio = {a for a, _, p in ons if 72 <= p <= 76}
        dificil = {a for a, _, p in ons if 84 <= p <= 88}
        porTick = {}
        for a, b, p in ons:
            if 96 <= p <= 100:
                porTick.setdefault(a, []).append((p - 96, b))
        notas = []
        for a in sorted(porTick):
            pistas = sorted(porTick[a])
            fim = max(b for _, b in pistas)
            dur = float(seg(fim) - seg(a))
            nivel = 0 if a in facil else 1 if a in medio else 2 if a in dificil else 3
            if PARTES[tr.name] == "drums":
                for l, _ in pistas:
                    notas.append({"t": float(seg(a)), "l": l, "l2": -1, "n": nivel, "d": 0.0})
            else:
                notas.append({"t": float(seg(a)), "l": pistas[0][0], "l2": pistas[-1][0] if len(pistas) > 1 else -1,
                              "n": nivel, "d": dur if dur > 0.35 else 0.0})
        out["notas"][PARTES[tr.name]] = notas
    return out


if __name__ == "__main__":
    d = ler(sys.argv[1])
    json.dump(d, open(sys.argv[2], "w"))
    print({k: len(v) for k, v in d["notas"].items()}, "batidas", len(d["batidas"]), f"{d['duracao']:.0f}s")
