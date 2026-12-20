"""Converte o que a página de uma tablatura do Songsterr carrega (lido no navegador pelo Playwright) no formato
de partituras/<pasta>/songsterr.json, que aplicar_tab.py e aplicar_tab_banda.py leem.

    .venv/bin/python ferramentas/ler_songsterr.py <cru.json> <saida.json> [--vp <pontos.json>]

<cru.json> tem {current, url, parts, vp}: current é o meta.current do estado da página, parts são as faixas
(0.json, 1.json, ...) e vp os pontos de sincronia com os vídeos. <pontos.json>, se vier à parte, tem
{b64}: a resposta da lista de pontos, comprimida (zstd) como a página a recebe.
"""
import base64
import json
import subprocess
import sys
from fractions import Fraction

# campo da nota (ou do tempo) no Songsterr -> chave curta em fx
NOTA_FX = {"leftHandVibrato": "vb", "slide": "sl", "staccato": "st", "hp": "hp", "harmonic": "hm",
           "accentuated": "ac", "heavyAccentuated": "ac", "letRing": "lr", "tremoloBar": "tb", "trill": "tl"}
TEMPO_FX = {"velocity": "v", "palmMute": "pm", "popping": "pop", "slapping": "slap", "letRing": "lr",
            "tremolo": "tr", "accentuated": "ac", "tremoloBar": "tb"}


def fx_valor(k, v):
    if k == "bend":
        return [[p["position"], p["tone"]] for p in v.get("points", [])]
    if v is True or k == "harmonic":
        return 1
    return v


def duracao(b):
    num, den = b["duration"]
    return Fraction(num, den)          # já vem com ponto e quiáltera


def tempo_de(b, afin, perc):
    notas = [n for n in b.get("notes", []) if not n.get("rest")]
    if not notas or b.get("rest"):
        return None
    alt = []
    for n in notas:
        if "fret" not in n:
            alt.append(None)
        elif perc:
            alt.append(n["fret"])
        else:
            alt.append(afin[n["string"]] + n["fret"])
    fx = {}
    for k, c in TEMPO_FX.items():
        if k in b:
            fx[c] = fx_valor(k, b[k])
    for n in notas:
        for k, v in n.items():
            if k == "bend":
                fx.setdefault("bd", fx_valor(k, v))
            elif k in NOTA_FX:
                fx.setdefault(NOTA_FX[k], fx_valor(k, v))
    out = {"tie": int(all(n.get("tie") for n in notas)), "dead": int(all(n.get("dead") for n in notas)),
           "ghost": int(all(n.get("ghost") for n in notas)), "n": alt}
    if b.get("graceNote"):
        out["grace"] = b["graceNote"]
    return out, fx


def faixa(i, p, info):
    perc = bool(info.get("isDrums")) or p.get("instrumentId") == 1024
    afin = p.get("tuning")
    medidas, sig = [], None
    for m in p["measures"]:
        nova = m.get("signature")
        if nova:
            sig = nova
        mlen = Fraction(sig[0], sig[1]) if sig else Fraction(1)
        beats = []
        voz = m["voices"][0] if m.get("voices") else {"beats": []}
        pos = Fraction(0)
        for b in voz["beats"]:
            d = duracao(b)
            r = tempo_de(b, afin, perc)
            if b.get("graceNote"):         # nota de enfeite: não ocupa tempo no compasso
                continue
            if r:
                x, fx = r
                beats.append({"p": round(float(pos), 6), "d": round(float(d), 6), "n": x["n"], "tie": x["tie"], "dead": x["dead"],
                              "ghost": x["ghost"], "fx": fx})
            pos += d
        medidas.append({"len": float(mlen), "sig": nova, "marker": (m.get("marker") or {}).get("text"),
                        "beats": beats})
    return {"i": i, "name": p.get("name", info.get("name")), "instrument": p.get("instrument", info.get("instrument")),
            "perc": perc, "tuning": None if perc else afin, "tempo": (p.get("automations") or {}).get("tempo", []),
            "measures": medidas}


def bandeiras(parts):
    """Repetições e suingue, por compasso (como em partituras/repeticoes.json): vêm com o mesmo nome."""
    fl = {}
    p = next(x for x in parts if x)
    for i, m in enumerate(p["measures"]):
        f = {k: m[k] for k in ("repeatStart", "repeat", "alternateEnding", "tripletFeel") if k in m}
        if f:
            fl[str(i)] = f
    return fl


def pontos(vp_b64):
    raw = base64.b64decode(vp_b64)
    if not raw.startswith(b"\x28\xb5\x2f\xfd"):         # sem compressão
        return json.loads(raw) or []
    d = subprocess.run(["zstd", "-dcq"], input=raw, capture_output=True, check=True).stdout
    return json.loads(d) or []


def converter(cru, vp=None):
    c = cru["current"]
    parts = cru["parts"]
    tracks = [faixa(i, p, c["tracks"][i] if i < len(c["tracks"]) else {}) for i, p in enumerate(parts) if p]
    vids = vp if vp is not None else (cru.get("vp") or [])
    video = [{"id": v["id"], "videoId": v.get("videoId"), "feature": v.get("feature"), "status": v.get("status"),
              "points": v["points"]} for v in vids if v.get("points")]
    if vids and not video:
        video = []
    # o videoId não vem na lista de pontos: pega do meta, pelo id
    ids = {v["id"]: v for v in c.get("videos", [])}
    for v in video:
        m = ids.get(v["id"], {})
        v["videoId"] = v["videoId"] or m.get("videoId")
        v["feature"] = v["feature"] or m.get("feature")
        v["status"] = v["status"] or m.get("status")
    return {"fonte": f"https://www.songsterr.com/a/wsa/tab-s{c['songId']}", "songId": c["songId"],
            "revisionId": c["revisionId"], "titulo": c["title"], "artista": c["artist"],
            "restrito": bool(c.get("restriction")), "flags": bandeiras(parts), "tracks": tracks, "video": video}


if __name__ == "__main__":
    cru = json.load(open(sys.argv[1]))
    cru = json.loads(cru) if isinstance(cru, str) else cru
    vp = None
    if "--vp" in sys.argv:
        o = json.load(open(sys.argv[sys.argv.index("--vp") + 1]))
        o = json.loads(o) if isinstance(o, str) else o
        vp = pontos(o["b64"])
    out = converter(cru, vp)
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    print(out["artista"], "-", out["titulo"], f"rev {out['revisionId']}:", len(out["tracks"]), "faixas,",
          len(out["video"]), "vídeos sincronizados")
