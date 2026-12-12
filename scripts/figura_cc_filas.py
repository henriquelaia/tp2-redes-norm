#!/usr/bin/env python3
"""E4: NORM-CC com fila longa (1000 pacotes) e fila curta (20 pacotes).

uso (dentro do contentor): figura_cc_filas.py <saída.png> <exp_fila_longa> <exp_fila_curta> [pares longa/curta ...]
O primeiro par é o do painel da esquerda (taxa de envio ao longo do tempo); todos os pares entram
no painel da direita (quanto tempo leva cada fase).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from figura_cc import ler, COR, COR2, TINTA, GRELHA, SUAVE

saida, pastas = sys.argv[1], sys.argv[2:]
pares = [(ler(pastas[i]), ler(pastas[i + 1])) for i in range(0, len(pastas), 2)]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 3.9), dpi=200, gridspec_kw={"width_ratios": [1, 1.15]})

janela = 0.5
for e, cor, nome in [(pares[0][0], COR2, "fila de 1000 pacotes"), (pares[0][1], COR, "fila de 20 pacotes")]:
    n = int(e["fim_dados"] / janela) + 2
    kbit = [0.0] * n
    for t, b in e["data"]:
        kbit[int(t / janela)] += b * 8 / 1000 / janela
    a1.step([i * janela for i in range(n)], kbit, where="post", color=cor, linewidth=1.8, label=nome)
cap = pares[0][0]["largura"] * 1000
a1.axhline(cap, color="#555555", linewidth=1, linestyle=":")
a1.set_title(f"Taxa de DATA enviada, ligações de {pares[0][0]['largura']:g} Mbit/s (kbit/s)".replace(".", ","),
             loc="left", fontsize=10, color=TINTA)
a1.set_xlabel("Tempo desde o primeiro DATA (s)")
a1.set_ylim(0, cap * 2.3)
pegas, nomes = a1.get_legend_handles_labels()
a1.legend(pegas + [Line2D([], [], color="#555555", linewidth=1, linestyle=":")],
          nomes + ["capacidade da ligação"], frameon=False, fontsize=8, loc="upper right")

rotulos = []
y = 0
for longa, curta in reversed(pares):
    for e, nome in [(curta, "fila 20"), (longa, "fila 1000")]:
        a2.barh(y, e["fim_dados"], color=COR, height=0.6)
        a2.barh(y, e["fim_rx"] - e["fim_dados"], left=e["fim_dados"], color=SUAVE, height=0.6)
        a2.barh(y, e["fim_tx"] - e["fim_rx"], left=e["fim_rx"], color=COR2, height=0.6, alpha=0.35)
        a2.text(e["fim_tx"] + 2, y, f"{e['fim_tx']:.0f} s", va="center", fontsize=8, color=TINTA)
        rotulos.append(f"{e['largura']:g} Mbit/s, {nome}".replace(".", ","))
        y += 1
    y += 0.5
pos = [i + 0.5 * (i // 2) for i in range(len(rotulos))]
a2.set_yticks(pos, rotulos)
a2.set_title("Onde se gasta o tempo (s)", loc="left", fontsize=10, color=TINTA)
a2.set_xlabel("Tempo desde o primeiro DATA (s)")
a2.set_xlim(0, max(e["fim_tx"] for p in pares for e in p) * 1.13)
a2.legend(handles=[Patch(color=COR, label="emissor envia os dados"),
                   Patch(color=SUAVE, label="dados ainda na fila"),
                   Patch(color=COR2, alpha=0.35, label="20 CMD(FLUSH) até o emissor terminar")],
          frameon=False, fontsize=7.5, loc="lower right")
for ax in (a1, a2):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x" if ax is a2 else "y", color=GRELHA, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=8, colors=TINTA)
    ax.xaxis.label.set_size(9)
fig.tight_layout()
fig.savefig(saida)
print("->", saida)
