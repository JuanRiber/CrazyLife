"""Lê teste/celular/resultados/ e resume o atraso do celular contra o teclado do Mac.

Janelas do jogo (index.html, WIN): Perfeito ±45 ms, Boa ±90 ms, Ok ±135 ms.
O atraso fixo (média) a calibração tira; o que importa é o espalhamento.
"""
import json, statistics as st
from pathlib import Path

RES = Path(__file__).parent / "resultados"
WIN = {"Perfeito": 45, "Boa": 90, "Ok": 135}


def pct(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, int(q * len(v)))]


def ultimo(quem, fase):
    arqs = sorted(RES.glob(f"*-{quem}-{fase}.json"))
    return json.loads(arqs[-1].read_text()) if arqs else None


def rede(r):
    rtt = [a["rtt"] for a in r["amostras"]]
    print(f"\nWi-Fi ({len(rtt)} medidas em ~{(r['amostras'][-1]['em'] - r['amostras'][0]['em']) / 1000:.0f} s)")
    print(f"  ida e volta: mínimo {min(rtt):.0f} · mediana {pct(rtt, .5):.0f} · 95% {pct(rtt, .95):.0f} · 99% {pct(rtt, .99):.0f} · pior {max(rtt):.0f} ms")
    print(f"  acima de 100 ms: {sum(x > 100 for x in rtt) / len(rtt):.1%}   acima de 250 ms: {sum(x > 250 for x in rtt) / len(rtt):.1%}")
    # se a TV julgasse o toque pela chegada: variação da ida (~ metade da variação da ida e volta)
    ida = [(x - min(rtt)) / 2 for x in rtt]
    print(f"  variação da ida (se a TV julgasse pela chegada): mediana {pct(ida, .5):.0f} · 95% {pct(ida, .95):.0f} · 99% {pct(ida, .99):.0f} ms")
    # estabilidade do relógio sincronizado: desvio pelas melhores amostras a cada 5 s
    am = r["amostras"]
    est = []
    for i in range(100, len(am), 100):
        jan = sorted(am[i - 100:i], key=lambda a: a["rtt"])[:10]
        est.append(st.median(a["des"] for a in jan))
    if len(est) > 2:
        deriva = (est[-1] - est[0])
        resid = [e - est[0] - deriva * j / (len(est) - 1) for j, e in enumerate(est)]
        print(f"  relógio sincronizado: erro típico {st.pstdev(resid):.1f} ms, pior {max(abs(x) for x in resid):.1f} ms (deriva {deriva:+.1f} ms no período)")


def toques(r, nome, chegada=None):
    e = [t["erro"] for t in r["toques"][2:]]  # os 2 primeiros são de aquecimento
    m = st.mean(e)
    c = [x - m for x in e]
    print(f"\n{nome} ({len(e)} toques)")
    print(f"  atraso fixo (a calibração tira): {m:+.0f} ms   espalhamento (desvio-padrão): {st.pstdev(e):.0f} ms")
    print("  depois de calibrar: " + " · ".join(f"{k} {sum(abs(x) <= v for x in c) / len(c):.0%}" for k, v in WIN.items()))
    if chegada:
        ec = [x - m for x in chegada]
        mc = st.mean(chegada)
        ec = [x - mc for x in chegada]
        print(f"  se a TV julgasse pela chegada: espalhamento {st.pstdev(chegada):.0f} ms · " +
              " · ".join(f"{k} {sum(abs(x) <= v for x in ec) / len(ec):.0%}" for k, v in WIN.items()))


r = ultimo("celular", "rede")
if r:
    print("Celular:", r["ua"][:110])
    rede(r)
mac = ultimo("mac", "toques")
if mac:
    toques(mac, "Teclado do Mac")
cel = ultimo("celular", "toques")
if cel:
    # chegada ao servidor de cada toque, contra a batida
    passo = 60000 / cel["bpm"]
    linhas = [json.loads(l) for l in (RES / "toques_chegada.jsonl").read_text().splitlines()] if (RES / "toques_chegada.jsonl").exists() else []
    por_n = {}
    for l in linhas:
        if l.get("quem") == "celular":
            por_n[l["n"]] = l  # fica o último de cada número
    chegada = [por_n[t["n"]]["chegou"] - (cel["inicio"] + t["k"] * passo) for t in cel["toques"][2:] if t["n"] in por_n]
    toques(cel, "Celular", chegada if len(chegada) > 10 else None)
if not (r or mac or cel):
    print("Sem resultados ainda.")
