#!/usr/bin/env python3
"""E4: taxa de envio com controlo de congestionamento (NORM-CC) e duração da fase de flush.

uso (dentro do contentor): figura_cc.py <saída.png> <experiência> [<experiência> ...]
Cada experiência é uma pasta em /lab com tx.log, rx*.log e parametros.txt.
Painel 1: taxa de DATA enviada pelo emissor (janelas de 0,5 s), com a largura das ligações.
Painel 2: para cada experiência, quanto tempo durou o envio dos dados, a espera até o último
receptor completar e a fase de flush até o emissor terminar.
"""
import os, re, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HORA = re.compile(r"^trace>(\d\d):(\d\d):(\d\d\.\d+)")
LEN = re.compile(r"len>(\d+)")
FIM = re.compile(r"(\d\d):(\d\d):(\d\d\.\d+) completed rx object")
COR, COR2, TINTA, GRELHA, SUAVE = "#2a6fb0", "#d9730d", "#222222", "#dddddd", "#9db7d5"


def seg(h, m, s):
    return int(h) * 3600 + int(m) * 60 + float(s)


def ler(d):
    par = dict(l.strip().split("=", 1) for l in open(f"{d}/parametros.txt") if "=" in l)
    data, flush, ultimo = [], [], None
    for linha in open(f"{d}/tx.log", errors="replace"):
        m = HORA.match(linha)
        if not m:
            continue
        t = seg(*m.groups())
        ultimo = t
        if " dst>" in linha and " DATA " in linha:
            data.append((t, int(LEN.search(linha).group(1))))
        elif " dst>" in linha and "CMD(FLUSH)" in linha:
            flush.append(t)
    fins = []
    for f in os.listdir(d):
        if f.startswith("rx") and f.endswith(".log"):
            for linha in open(f"{d}/{f}", errors="replace"):
                if m := FIM.search(linha):
                    fins.append(seg(*m.groups()))
    t0 = data[0][0]
    return {"largura": float(par["largura"]), "t0": t0, "data": [(t - t0, b) for t, b in data],
            "fim_dados": data[-1][0] - t0, "fim_rx": max(fins) - t0, "fim_tx": ultimo - t0,
            "flush": [t - t0 for t in flush]}


def main():
    saida, pastas = sys.argv[1], sys.argv[2:]
    exps = sorted((ler(p) for p in pastas), key=lambda e: e["largura"])
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 3.8), dpi=200, gridspec_kw={"width_ratios": [1, 1.25]})
    cores = [COR2, COR, "#555555"]
    janela = 0.5
    for e, cor in zip(exps, cores):
        n = int(e["fim_dados"] / janela) + 2
        kbit = [0.0] * n
        for t, b in e["data"]:
            kbit[int(t / janela)] += b * 8 / 1000 / janela
        xs = [i * janela for i in range(n)]
        a1.step(xs, kbit, where="post", color=cor, linewidth=1.8, label=f"{e['largura']:g} Mbit/s".replace(".", ","))
        a1.axhline(e["largura"] * 1000, color=cor, linewidth=1, linestyle=":")
    a1.set_title("Taxa de DATA enviada pelo emissor (kbit/s)", loc="left", fontsize=10, color=TINTA)
    a1.set_xlabel("Tempo desde o primeiro DATA (s)")
    from matplotlib.lines import Line2D
    pegas, nomes = a1.get_legend_handles_labels()
    pegas.append(Line2D([], [], color="#666666", linewidth=1, linestyle=":"))
    nomes.append("capacidade da ligação")
    a1.legend(pegas, nomes, frameon=False, fontsize=8, loc="upper left")

    for i, e in enumerate(exps):
        y = i
        a2.barh(y, e["fim_dados"], color=COR, height=0.5)
        a2.barh(y, e["fim_rx"] - e["fim_dados"], left=e["fim_dados"], color=SUAVE, height=0.5)
        a2.barh(y, e["fim_tx"] - e["fim_rx"], left=e["fim_rx"], color=COR2, height=0.5, alpha=0.35)
        a2.plot(e["flush"], [y] * len(e["flush"]), "|", color=COR2, markersize=11, markeredgewidth=1.4)
        a2.text(e["fim_tx"] + 2, y, f"{e['fim_tx']:.0f} s", va="center", fontsize=8, color=TINTA)
    a2.set_yticks(range(len(exps)), [f"{e['largura']:g} Mbit/s".replace(".", ",") for e in exps])
    a2.set_title("Onde se gasta o tempo (s)", loc="left", fontsize=10, color=TINTA)
    a2.set_xlabel("Tempo desde o primeiro DATA (s)")
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    a2.legend(handles=[Patch(color=COR, label="emissor envia os dados"),
                       Patch(color=SUAVE, label="dados ainda na fila até ao último receptor"),
                       Patch(color=COR2, alpha=0.35, label="flush até o emissor terminar"),
                       Line2D([], [], marker="|", linestyle="", color=COR2, markersize=10, label="CMD(FLUSH)")],
              frameon=False, fontsize=7.5, loc="upper right")
    for ax in (a1, a2):
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="x" if ax is a2 else "y", color=GRELHA, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(labelsize=8, colors=TINTA)
        ax.xaxis.label.set_size(9)
    a2.set_xlim(0, max(e["fim_tx"] for e in exps) * 1.12)
    fig.tight_layout()
    fig.savefig(saida)
    for e in exps:
        print(f"{e['largura']:g} Mbit/s: dados {e['fim_dados']:.1f} s, último receptor {e['fim_rx']:.1f} s, "
              f"emissor termina {e['fim_tx']:.1f} s, {len(e['flush'])} FLUSH")
    print("->", saida)


if __name__ == "__main__":
    main()
