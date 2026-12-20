"""Monte Carlo dos primeiros 12 meses de cada ideia de venda do Quarteto Elétrico.
Valores em R$, líquidos (depois de loja, retenção dos EUA, impostos do Simples e custos diretos),
antes do custo comum do repertório limpo e da empresa."""
import numpy as np

rng = np.random.default_rng(42)
N = 50_000
USD = 5.5          # R$ por US$ (suposição)
SIMPLES = 0.10     # imposto médio suposto no Simples

def lognorm(mediana, p90, n=N):
    s = np.log(p90 / mediana) / 1.2816
    return mediana * np.exp(rng.normal(0, s, n))

def steam(mult_w=None, extra_w=None):
    w = lognorm(2000, 8000)                     # desejos na lista ao lançar
    if mult_w is not None: w = w * mult_w
    if extra_w is not None: w = w + extra_w
    conv = rng.uniform(0.12, 0.30, N)           # vendas por desejo no 1º mês (Zukowski: 0,22)
    unid = w * conv * 1.67                      # 1º ano = 1,67x o 1º mês (GameDiscoverCo)
    preco = 12.99 * rng.uniform(0.55, 0.75, N)  # descontos + preço regional
    eua = rng.uniform(0.35, 0.50, N)            # parte das vendas nos EUA
    liq = unid * preco * 0.70 * (1 - 0.30 * eua) * USD * (1 - SIMPLES)
    return liq - 100 * USD, unid

r = {}
base, unid_base = steam()
r["Steam/itch (referência)"] = base

# 1. Celular como controle (estilo Jackbox): 65% de chance de a latência ficar boa
ok = rng.random(N) < 0.65
mult = np.where(ok, lognorm(1.8, 3.5), 1.0)
r["Celular como controle"] = steam(mult_w=mult)[0] - 50 * 12

# 2. Escolas de música: licença anual
esc = np.round(lognorm(6, 20)).clip(0)
r["Escolas de música"] = esc * rng.uniform(600, 1500, N) * (1 - SIMPLES)

# 3. Bares: mensalidade, com rotatividade
bares = np.round(lognorm(5, 15)).clip(0)
meses = rng.uniform(3, 8, N)
r["Bares (noite do duelo)"] = bares * meses * rng.uniform(200, 400, N) * (1 - SIMPLES) - bares * 800

# 4. Teambuilding corporativo
ev = rng.poisson(lognorm(6, 18))
preco_ev = rng.uniform(2500, 5500, N)
custo_ev = preco_ev * rng.uniform(0.25, 0.35, N) + rng.uniform(300, 800, N)
r["Teambuilding em empresas"] = ev * (preco_ev * (1 - SIMPLES) - custo_ev) - rng.uniform(4000, 7000, N)

# 5. Marca patrocinadora (pacote + ativação)
fecha = rng.random(N) < 0.15
r["Marca patrocinadora"] = np.where(fecha, rng.integers(1, 3, N) * rng.uniform(15000, 60000, N) * 0.70 * (1 - SIMPLES), 0) - 1500

# 6. Álbum jogável para bandas
bandas = np.round(lognorm(3, 10)).clip(0)
codigos = lognorm(40, 150)
r["Álbum jogável"] = bandas * (rng.uniform(1000, 3000, N) + codigos * 4) * (1 - SIMPLES)

# 7. Pré-venda no Catarse (adiantamento; ~metade seriam vendas futuras)
suc = rng.random(N) < 0.40
r["Pré-venda no Catarse"] = np.where(suc, lognorm(18000, 50000) * 0.72, 0)

# Alavancas sobre o Steam
pega = rng.random(N) < 0.25
r["Steam + modo streamer"] = steam(extra_w=np.where(pega, lognorm(3000, 10000), 0))[0]
entra = rng.random(N) < 0.70
r["Steam + batalha de bandas"] = steam(extra_w=np.where(entra, lognorm(800, 2500), 0))[0] - 5000

print(f"cópias no Steam (referência): p10 {np.percentile(unid_base,10):.0f}  p50 {np.percentile(unid_base,50):.0f}  p90 {np.percentile(unid_base,90):.0f}")
print(f"{'ideia':30s} {'p10':>9s} {'p50':>9s} {'p90':>9s} {'P(>20k)':>8s} {'P(<0)':>6s}")
for k, v in r.items():
    p10, p50, p90 = np.percentile(v, [10, 50, 90])
    print(f"{k:30s} {p10:9,.0f} {p50:9,.0f} {p90:9,.0f} {np.mean(v > 20000):8.0%} {np.mean(v < 0):6.0%}")

# Combinação sugerida: teambuilding + bares + álbum jogável + Steam com batalha de bandas
combo = r["Teambuilding em empresas"] + r["Bares (noite do duelo)"] + r["Álbum jogável"] + r["Steam + batalha de bandas"]
custo_comum = rng.uniform(8000, 30000, N) + 4000  # repertório limpo + empresa (contador, abertura)
tot = combo - custo_comum
p10, p50, p90 = np.percentile(tot, [10, 50, 90])
print(f"\ncombinação menos custos comuns: p10 {p10:,.0f}  p50 {p50:,.0f}  p90 {p90:,.0f}  P(>0) {np.mean(tot>0):.0%}  P(>60k) {np.mean(tot>60000):.0%}")
so_steam = r["Steam/itch (referência)"] - custo_comum
print(f"só Steam menos custos comuns: p10 {np.percentile(so_steam,10):,.0f}  p50 {np.percentile(so_steam,50):,.0f}  p90 {np.percentile(so_steam,90):,.0f}  P(>0) {np.mean(so_steam>0):.0%}")
