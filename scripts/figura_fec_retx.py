#!/usr/bin/env python3
"""FEC contra retransmissão, a partir de resultados/fec-vs-retx.csv (scripts/fec_vs_retx.py).

uso (dentro do contentor): figura_fec_retx.py /lab/fec-vs-retx.csv /lab/fec-vs-retx.png
Painel esquerdo: cenário A (perdas independentes por receptor).
Painel direito: cenário B (perdas na ligação partilhada pelo ramo mau).
"""
import csv, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

COR, COR2, TINTA, GRELHA = "#2a6fb0", "#d9730d", "#222222", "#dddddd"
linhas = list(csv.DictReader(open(sys.argv[1])))
fig, eixos = plt.subplots(1, 2, figsize=(12, 3.8), dpi=200, sharey=True)
paineis = [("perdas", "A: perdas independentes (3 receptores)"),
           ("mn-perdas", "B: perdas partilhadas (2 receptores no ramo mau)")]
for ax, (camp, titulo) in zip(eixos, paineis):
    ls = [l for l in linhas if l["campanha"] == camp]
    x = [float(l["perda"]) for l in ls]
    ax.plot(x, [float(l["retx_multicast"]) for l in ls], color=COR2, linewidth=2, marker="s",
            label="retransmitir originais (mínimo)")
    ax.plot(x, [float(l["fec_minimo"]) for l in ls], color=COR, linewidth=2, marker="o",
            label="paridade FEC (mínimo)")
    ax.plot(x, [float(l["paridade_enviada"]) for l in ls], color="#555555", linewidth=1.2,
            linestyle="--", marker="^", markersize=4, label="paridade enviada (medida)")
    l10 = next(l for l in ls if float(l["perda"]) == 10)
    r, f = float(l10["retx_multicast"]), float(l10["fec_minimo"])
    ax.annotate(f"10 %: {r:.0f} contra {f:.0f}", xy=(10, f), xytext=(12, f * 0.35 + 30),
                fontsize=8, color=TINTA, arrowprops=dict(arrowstyle="-", color="#888888", lw=0.8))
    ax.set_title(titulo, loc="left", fontsize=10, color=TINTA)
    ax.set_xlabel("Perda por receptor (%)" if camp == "perdas" else "Perda na ligação do ramo mau (%)")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color=GRELHA, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=8, colors=TINTA)
    ax.xaxis.label.set_size(9)
eixos[1].text(0.02, 0.97, "As duas curvas coincidem: os receptores do ramo mau\nperdem os mesmos pacotes, logo um original reenviado\nserve a ambos tanto quanto um segmento de paridade.",
              transform=eixos[1].transAxes, ha="left", va="top", fontsize=8, color=TINTA)
eixos[0].set_ylabel("Segmentos de reparação\n(ficheiro de 1954 segmentos)", fontsize=9)
eixos[0].legend(frameon=False, fontsize=8, loc="upper left")
fig.tight_layout()
fig.savefig(sys.argv[2])
print("->", sys.argv[2])
