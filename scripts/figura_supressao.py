#!/usr/bin/env python3
"""Figura para o póster: a supressão de NACK vista na captura (cap.pcap).

uso: figura_supressao.py <exp_com_backoff> <exp_sem_backoff> <saida.png>
  ex.: figura_supressao.py /lab/mn-backoff-4-r1 /lab/mn-backoff-0-r1 /lab/supressao-captura.png

Para cada experiência lê da captura (feita num receptor do ramo mau) os NACK enviados, por
receptor e instante, e desenha-os lado a lado: com backoff (k = 4) cada ciclo de reparação tem
um só NACK, de um receptor diferente; sem backoff (k = 0) os 8 receptores enviam todos ao mesmo tempo.
Precisa do tshark (já está na imagem norm-lab).
"""
import os, subprocess, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def nacks(d):
    """[(t, n.º do receptor)] dos NACK na captura; rxN tem o IP 10.0.0.(N+1) no Mininet."""
    out = subprocess.run(["tshark", "-r", os.path.join(d, "cap.pcap"), "-d", "udp.port==6003,norm",
                          "-Y", "norm.type == 4", "-T", "fields", "-e", "frame.time_relative", "-e", "ip.src"],
                         capture_output=True, text=True, check=True).stdout
    r = []
    for linha in out.splitlines():
        t, ip = linha.split("\t")
        r.append((float(t), int(ip.rsplit(".", 1)[1]) - 1))
    return r


def k_de(d):
    par = dict(l.strip().split("=", 1) for l in open(os.path.join(d, "parametros.txt")) if "=" in l)
    return float(par["backoff"]), par


com, sem, saida = sys.argv[1:4]
COR, COR2, TINTA, GRELHA, CINZA = "#2a6fb0", "#d9730d", "#222222", "#dddddd", "#888888"
fig, eixos = plt.subplots(1, 2, figsize=(12, 4.1), dpi=200, sharey=True, sharex=True)
for ax, d, cor in ((eixos[0], com, COR), (eixos[1], sem, COR2)):
    k, par = k_de(d)
    ns = nacks(d)
    maus = [i + 1 for i, r in enumerate(par["ramos"].split(",")) if r == "mau"]
    ax.scatter([t for t, _ in ns], [rx for _, rx in ns], s=22, color=cor, zorder=3)
    titulo = (f"k = {k:g}: {len(ns)} NACK" + (" — um por ciclo, os outros suprimidos" if k > 0
              else " — todos os receptores pedem ao mesmo tempo"))
    titulo = ("Com supressão (k = 4)" if k > 0 else "Sem supressão (k = 0)")
    ax.set_title(titulo, fontsize=11, loc="left", color=TINTA, fontweight="bold")
    # número grande no canto: é a mensagem principal do painel
    ax.text(1.0, 1.02, f"{len(ns)} NACK", transform=ax.transAxes, ha="right", va="bottom",
            fontsize=20, fontweight="bold", color=cor,
            bbox=dict(facecolor="white", edgecolor="none", pad=2))
    if k > 0:
        t0, r0 = ns[0]
        ax.annotate("1 NACK por ciclo, de um receptor de cada vez;\nos outros 7 ouviram-no e calaram-se", (t0, r0), xytext=(t0 + 0.6, max(maus) + 0.9),
                    fontsize=8.5, color=TINTA, arrowprops=dict(arrowstyle="->", color=CINZA, lw=0.8))
    else:
        t0 = ns[0][0]
        ax.add_patch(plt.Rectangle((t0 - 0.12, min(maus) - 0.4), 0.24, max(maus) - min(maus) + 0.8,
                                   fill=False, edgecolor=TINTA, linewidth=1.2, zorder=4))
        ax.annotate("cada coluna = os 8 receptores a pedir no mesmo instante", (t0 + 0.05, max(maus) + 0.4),
                    xytext=(t0 + 0.5, max(maus) + 1.1), fontsize=8.5, color=TINTA,
                    bbox=dict(facecolor="white", edgecolor="none", pad=1),
                    arrowprops=dict(arrowstyle="->", color=TINTA, lw=0.8), zorder=5)
    ax.set_xlabel("Tempo desde o início da captura (s)", fontsize=9, color=TINTA)
    ax.set_yticks(maus)
    ax.set_yticklabels([f"rx{i}" for i in maus])
    ax.set_ylim(min(maus) - 0.7, max(maus) + 1.9)
    ax.grid(axis="y", color=GRELHA, linewidth=0.8); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    for s in ("left", "bottom"): ax.spines[s].set_color(GRELHA)
    ax.tick_params(colors=TINTA, labelsize=8, length=0)
eixos[0].set_ylabel("Receptor do ramo mau que enviou o NACK", fontsize=9, color=TINTA)
fig.text(0.01, 0.995, "Cada ponto é um NACK real, capturado no Wireshark durante a experiência (8 receptores no ramo mau, 5 % de perdas)", ha="left", va="top", fontsize=9, color="#555555")
fig.tight_layout(rect=(0, 0, 1, 0.95))
fig.savefig(saida)
print(f"   -> {saida}")
