#!/usr/bin/env python3
"""Esquema (não são medições) da supressão de NACK e da reparação por paridade, para o póster.

uso: figura_esquema_supressao.py <saida.png>

Linhas horizontais = nós (emissor e três receptores do ramo mau atrás da mesma ligação com perdas); o tempo
corre da esquerda para a direita. Os três perdem o mesmo segmento, sorteiam cada um uma espera
aleatória até k·GRTT, rx9 acaba primeiro e envia o NACK em multicast, rx10 e rx11 ouvem-no e cancelam
o seu, e o emissor responde com um só segmento de paridade que serve aos três.
"""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch

AZUL, LARANJA, TINTA, CINZA, GRELHA = "#2a6fb0", "#d9730d", "#222222", "#888888", "#dddddd"
VERDE, VERMELHO = "#2e8540", "#c0392b"

y = {"Emissor": 4, "rx9": 2.6, "rx10": 1.6, "rx11": 0.6}
fig, ax = plt.subplots(figsize=(12, 4.6), dpi=200)
ax.set_xlim(-0.3, 10.6); ax.set_ylim(-0.25, 4.85); ax.axis("off")

for nome, yy in y.items():
    ax.plot([0.9, 10.4], [yy, yy], color=GRELHA, linewidth=1.2, zorder=1)
    ax.text(0.75, yy, nome, ha="right", va="center", fontsize=11, color=TINTA, fontweight="bold")
ax.annotate("", xy=(10.5, -0.12), xytext=(0.9, -0.12),
            arrowprops=dict(arrowstyle="->", color=CINZA, lw=1))
ax.text(10.5, -0.22, "tempo", ha="right", va="top", fontsize=8, color=CINZA)


def seta(x0, y0, x1, y1, cor, estilo="-|>", ls="-", lw=1.6):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle=estilo, mutation_scale=12,
                                 color=cor, linewidth=lw, linestyle=ls, zorder=3))


# 1. o segmento 5 perde-se na ligação partilhada
seta(1.2, y["Emissor"], 1.52, 3.3, CINZA, "-", ls=(0, (3, 2)), lw=1.3)
ax.plot(1.55, 3.25, marker="x", markersize=13, color=VERMELHO, mew=3, zorder=4)
ax.text(1.2, y["Emissor"] + 0.2, "DATA seg. 5", ha="center", va="bottom", fontsize=9, color=TINTA)
ax.text(1.72, 3.25, "perdido na ligação\npartilhada", ha="left", va="center", fontsize=8, color=VERMELHO)

# 2. cada receptor detecta a falta e sorteia uma espera aleatória (exponencial, até k·GRTT)
t_det = 3.0
esperas = {"rx9": 1.6, "rx10": 3.9, "rx11": 5.4}
fim_max = t_det + 6.0
for r, w in esperas.items():
    yy = y[r]
    ax.plot(t_det, yy, marker="o", markersize=6, color=TINTA, zorder=4)
    if r == "rx9":
        ax.add_patch(plt.Rectangle((t_det, yy - 0.13), w, 0.26, color=AZUL, alpha=0.85, zorder=2))
    else:
        corte = t_det + esperas["rx9"] + 0.25          # quando ouvem o NACK do rx9
        ax.add_patch(plt.Rectangle((t_det, yy - 0.13), corte - t_det, 0.26, color=CINZA, alpha=0.55, zorder=2))
        ax.add_patch(plt.Rectangle((corte, yy - 0.13), t_det + w - corte, 0.26, fill=False,
                                   edgecolor=CINZA, linestyle=(0, (2, 2)), linewidth=1, zorder=2))
        ax.plot(corte, yy, marker="x", markersize=11, color=VERMELHO, mew=2.5, zorder=5)
        ax.text(corte + 0.12, yy + 0.2, "NACK suprimido", ha="left", va="bottom", fontsize=8.5,
                color=VERMELHO, fontweight="bold")
ax.text(t_det, y["rx11"] - 0.33, "detecta a falta e sorteia\numa espera aleatória ≤ k·GRTT",
        ha="left", va="top", fontsize=8, color=TINTA)
ax.annotate("", xy=(fim_max, y["rx11"] - 0.22), xytext=(t_det, y["rx11"] - 0.22),
            arrowprops=dict(arrowstyle="<->", color=CINZA, lw=0.8))
ax.text(fim_max, y["rx11"] - 0.33, "k·GRTT (k = 4 por omissão)", ha="right", va="top", fontsize=8, color=CINZA)

# 3. rx9 acaba primeiro e envia o NACK em multicast: chega ao emissor e aos outros receptores
t_nack = t_det + esperas["rx9"]
seta(t_nack, y["rx9"], t_nack + 0.62, y["Emissor"], LARANJA, lw=2)
seta(t_nack, y["rx9"], t_nack + 0.25, y["rx10"] + 0.15, LARANJA, lw=2)
seta(t_nack, y["rx9"], t_nack + 0.25, y["rx11"] + 0.15, LARANJA, lw=2)
ax.text(t_nack - 0.1, y["rx9"] + 0.42, "NACK (multicast)", ha="right", va="center", fontsize=9,
        color=LARANJA, fontweight="bold")

# 4. o emissor responde com UM segmento de paridade, que repara os três
t_par = t_nack + 1.6
for r in ("rx9", "rx10", "rx11"):
    seta(t_par, y["Emissor"], t_par + 0.7, y[r] + 0.15, VERDE, lw=1.8)
    ax.text(t_par + 0.82, y[r] + 0.02, "✓", ha="left", va="center", fontsize=13, color=VERDE, fontweight="bold")
ax.text(t_par, y["Emissor"] + 0.2, "1 segmento de paridade serve aos três", ha="left", va="bottom",
        fontsize=9, color=VERDE, fontweight="bold")

ax.text(-0.3, 4.82, "Supressão de NACK: três receptores perdem o mesmo segmento, só um pede a reparação",
        ha="left", va="top", fontsize=11.5, color=TINTA)
fig.tight_layout()
fig.savefig(sys.argv[1])
print(f"   -> {sys.argv[1]}")
