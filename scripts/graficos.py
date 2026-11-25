#!/usr/bin/env python3
"""Junta os resumo.json de uma campanha num CSV e desenha os gráficos.

uso: graficos.py <campanha> <parametro_x> "<legenda do eixo x>"
Lê /lab/<campanha>-*/resumo.json; escreve /lab/<campanha>.csv e /lab/<campanha>.png
"""
import csv, glob, json, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

campanha, px, legenda = sys.argv[1:4]
linhas = []
for f in glob.glob(f"/lab/{campanha}-*/resumo.json"):
    r = json.load(open(f))
    tam_bits = int(r["parametros"]["tamanho"]) * 8
    linhas.append({
        px: float(r["parametros"][px]),
        "integros": f'{r["receptores_integros"]}/{r["receptores"]}',
        "duracao_max_s": r["duracao_max_s"],
        "debito_kbps": round(tam_bits / r["duracao_max_s"] / 1000, 1) if r["duracao_max_s"] else None,
        "sobrecarga": r["sobrecarga"],
        "data_paridade": r["data_paridade"],
        "data_retransmitidos": r["data_retransmitidos"],
        "nacks_total": r["nacks_enviados_total"],
        "nacks_por_receptor": round(r["nacks_enviados_total"] / r["receptores"], 2),
    })
linhas.sort(key=lambda l: l[px])
with open(f"/lab/{campanha}.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(linhas[0]))
    w.writeheader(); w.writerows(linhas)

# Três medidas com escalas diferentes -> três painéis lado a lado, nunca dois eixos y.
paineis = [("duracao_max_s", "Tempo até ao último receptor (s)"),
           ("sobrecarga", "Pacotes DATA enviados / mínimo necessário"),
           ("nacks_total", "NACK enviados (todos os receptores)")]
COR, TINTA, GRELHA = "#2a6fb0", "#222222", "#dddddd"
fig, eixos = plt.subplots(1, 3, figsize=(12, 3.6), dpi=200)
x = [l[px] for l in linhas]
for ax, (k, titulo) in zip(eixos, paineis):
    y = [l[k] for l in linhas]
    ax.plot(x, y, color=COR, linewidth=2, marker="o", markersize=6)
    for xi, yi in zip(x, y):
        ax.annotate(f"{yi:.3g}", (xi, yi), textcoords="offset points", xytext=(0, 7),
                    ha="center", fontsize=8, color=TINTA)
    ax.set_title(titulo, fontsize=10, loc="left", color=TINTA)
    ax.set_xlabel(legenda, fontsize=9, color=TINTA)
    ax.set_xticks(x)
    ax.set_ylim(0, max(y) * 1.2 if max(y) else 1)
    ax.grid(axis="y", color=GRELHA, linewidth=0.8); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    for s in ("left", "bottom"): ax.spines[s].set_color(GRELHA)
    ax.tick_params(colors=TINTA, labelsize=8, length=0)
fig.tight_layout()
fig.savefig(f"/lab/{campanha}.png")
print(f"   -> resultados/{campanha}.csv e resultados/{campanha}.png")
