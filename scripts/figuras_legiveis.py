#!/usr/bin/env python3
"""Figuras do póster com letra grande: têm de se ler mesmo que o póster seja impresso em A2.

uso (dentro do contentor norm-lab, com resultados/ montado em /lab):
    python3 figuras_legiveis.py            # escreve em /lab/poster/

Cada figura ocupa a largura de uma coluna do póster (378 mm em A0) e é desenhada com 7,4 polegadas
de largura, por isso a letra sai impressa com o dobro do tamanho em A0 (13 pt -> 26 pt) e com o
mesmo tamanho em A2 (13 pt). As figuras de meia coluna têm 3,6 polegadas pela mesma razão.
Os valores vêm dos resumo.json de cada execução (média, mínimo e máximo), como em graficos.py.
"""
import glob, json, os, re, subprocess
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

LAB, SAIDA = "/lab", "/lab/poster"
AZUL, LARANJA, TINTA, GRELHA, CINZA = "#2a6fb0", "#d9730d", "#222222", "#d5d5d5", "#6b6b6b"
LARGA, MEIA, LETRA = 7.4, 3.6, 13
plt.rcParams.update({"font.size": LETRA, "axes.titlesize": LETRA + 1, "axes.labelsize": LETRA,
                     "xtick.labelsize": LETRA, "ytick.labelsize": LETRA, "legend.fontsize": LETRA,
                     "text.color": TINTA, "axes.labelcolor": TINTA, "xtick.color": TINTA,
                     "ytick.color": TINTA, "axes.titleweight": "bold"})


def pt(v, casas=None):
    """Número com vírgula decimal (português)."""
    return (f"{v:.{casas}f}" if casas is not None else f"{v:.3g}").replace(".", ",")


def campanha(nome, px):
    """{x: {métrica: (média, mínimo, máximo)}} a partir dos resumo.json das execuções."""
    grupos = {}
    for f in glob.glob(f"{LAB}/{nome}-*/resumo.json"):
        r = json.load(open(f))
        ramos = r["parametros"].get("ramos", "").split(",")
        for ramo in ("bom", "mau"):   # tempo do pior recetor de cada ramo
            d = [x["duracao_s"] for x, rm in zip(r["por_receptor"], ramos) if rm == ramo and x["duracao_s"]]
            r[f"duracao_{ramo}_s"] = max(d) if d else None
        x = float(re.match(r"[\d.]+", str(r["parametros"][px])).group())
        grupos.setdefault(x, []).append(r)
    res = {}
    for x, rs in sorted(grupos.items()):
        res[x] = {}
        for k in ("duracao_bom_s", "duracao_mau_s", "sobrecarga", "nacks_enviados_total"):
            v = [r[k] for r in rs if r.get(k) is not None]
            res[x][k] = (sum(v) / len(v), min(v), max(v))
    return res


def arrumar(ax, titulo, eixo_x, xs, topo):
    ax.set_title(titulo, loc="left", pad=10)
    ax.set_xlabel(eixo_x)
    ax.set_xticks(xs)
    folga = (max(xs) - min(xs)) * 0.09   # espaço para os valores do primeiro e do último ponto
    ax.set_xlim(min(xs) - folga, max(xs) + folga)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: pt(v)))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: pt(v)))
    ax.set_ylim(0, topo)
    ax.grid(axis="y", color=GRELHA, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRELHA)
    ax.tick_params(length=0)


def serie(ax, dados, k, cor, marca, nome=None, valores=(), casas=1, acima=True, estilo="-"):
    xs = list(dados)
    ys = [dados[x][k][0] for x in xs]
    ax.plot(xs, ys, color=cor, linewidth=2.6, marker=marca, markersize=8, label=nome, linestyle=estilo, zorder=3)
    ax.vlines(xs, [dados[x][k][1] for x in xs], [dados[x][k][2] for x in xs], color=cor, linewidth=1.4, zorder=2)
    for x in valores:   # só os valores de que o texto fala: menos números, maiores
        ax.annotate(pt(dados[x][k][0], casas), (x, dados[x][k][0]), textcoords="offset points",
                    xytext=(0, 11 if acima else -11), ha="center", va="bottom" if acima else "top",
                    fontsize=LETRA, fontweight="bold", color=cor,
                    bbox=dict(facecolor="white", edgecolor="none", pad=0.8), zorder=4)


def tempo_por_ramo(ax, dados, eixo_x, valores_mau, valores_bom, topo, nome_mau, nome_bom):
    """As duas séries levam o nome escrito junto à linha (nome_* = posição x, y), sem caixa de legenda."""
    serie(ax, dados, "duracao_mau_s", LARANJA, "s", valores=valores_mau)
    serie(ax, dados, "duracao_bom_s", AZUL, "o", valores=valores_bom, acima=False)
    arrumar(ax, "Tempo de entrega (s)", eixo_x, list(dados), topo)
    ax.text(*nome_mau, "ramo mau", color=LARANJA, ha="center", va="center", fontweight="bold")
    ax.text(*nome_bom, "ramo bom", color=AZUL, ha="center", va="center", fontweight="bold")


def guardar(fig, nome):
    os.makedirs(SAIDA, exist_ok=True)
    fig.savefig(f"{SAIDA}/{nome}.png", dpi=300)
    plt.close(fig)
    print(f"   -> resultados/poster/{nome}.png")


# ---- E1: perdas no ramo mau ---------------------------------------------------------------
d = campanha("mn-perdas", "perda_mau")
fig, (a, b) = plt.subplots(1, 2, figsize=(LARGA, 2.3))
tempo_por_ramo(a, d, "Perda no ramo mau (%)", (10, 30), (30,), 29, (20.5, 24.5), (14, 3.4))
serie(b, d, "sobrecarga", AZUL, "o", valores=(0, 10, 30), casas=2)
arrumar(b, "Pacotes enviados ÷ mínimo", "Perda no ramo mau (%)", list(d), 1.85)
fig.tight_layout(w_pad=2.2)
guardar(fig, "e1-perdas")

# ---- E6: atraso no ramo mau (meia coluna) ---------------------------------------------------
d = campanha("mn-atraso", "atraso_mau")
fig, a = plt.subplots(figsize=(MEIA, 2.1))
tempo_por_ramo(a, d, "Atraso no ramo mau (ms)", (10, 200), (200,), 27, (80, 19.5), (90, 4.2))
fig.tight_layout()
guardar(fig, "e6-atraso")

# ---- E2: paridade proativa ------------------------------------------------------------------
d = campanha("mn-fec", "auto")
fig, (a, b) = plt.subplots(1, 2, figsize=(LARGA, 2.3))
tempo_por_ramo(a, d, "Paridade proativa $a$ (segmentos)", (0, 12), (0, 16), 18.5, (6, 15.3), (6, 5.2))
serie(b, d, "nacks_enviados_total", AZUL, "o", valores=(0, 8, 12, 16), casas=None)
arrumar(b, "NACK enviados", "Paridade proativa $a$ (segmentos)", list(d), 11.5)
fig.tight_layout(w_pad=2.2)
guardar(fig, "e2-fec")


# ---- E3: a supressão vista na captura -------------------------------------------------------
def nacks(pasta):
    """[(t, n.º do recetor)] dos NACK na captura; rxN tem o IP 10.0.0.(N+1) no Mininet."""
    out = subprocess.run(["tshark", "-r", f"{pasta}/cap.pcap", "-d", "udp.port==6003,norm", "-Y", "norm.type == 4",
                          "-T", "fields", "-e", "frame.time_relative", "-e", "ip.src"],
                         capture_output=True, text=True, check=True).stdout
    return [(float(t), int(ip.rsplit(".", 1)[1]) - 1) for t, ip in (l.split("\t") for l in out.splitlines())]


fig, eixos = plt.subplots(1, 2, figsize=(LARGA, 2.55), sharey=True, sharex=True)
for ax, pasta, cor, titulo in ((eixos[0], f"{LAB}/mn-backoff-4-r1", AZUL, "K = 4"),
                               (eixos[1], f"{LAB}/mn-backoff-0-r1", LARANJA, "K = 0")):
    par = dict(l.strip().split("=", 1) for l in open(f"{pasta}/parametros.txt") if "=" in l)
    maus = [i + 1 for i, r in enumerate(par["ramos"].split(",")) if r == "mau"]
    ns = nacks(pasta)
    ax.scatter([t for t, _ in ns], [rx for _, rx in ns], s=42, color=cor, zorder=3)
    # o número é a mensagem do painel: vai em grande, à esquerda; a condição, ao lado
    ax.text(0.0, 1.04, f"{len(ns)} NACK", transform=ax.transAxes, ha="left", va="bottom",
            fontsize=21, fontweight="bold", color=cor)
    ax.text(1.0, 1.06, titulo, transform=ax.transAxes, ha="right", va="bottom", fontsize=LETRA)
    ax.set_xticks(range(0, 11, 2))
    ax.set_xlim(-0.4, 10.4)
    ax.set_yticks(maus)
    ax.set_yticklabels([f"rx{i}" if i in (maus[0], maus[-1]) else "" for i in maus])
    ax.set_ylim(min(maus) - 0.7, max(maus) + 0.7)
    ax.grid(axis="y", color=GRELHA, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRELHA)
    ax.tick_params(length=0)
eixos[0].set_ylabel("8 recetores")
for ax in eixos:
    ax.set_xlabel("Tempo desde o início da captura (s)")
fig.tight_layout(w_pad=1.6)
guardar(fig, "e3-captura")

# ---- E3: NACK e tempo em função do fator de espera K (meia coluna) ----------------------------
d = campanha("mn-backoff", "backoff")
ks = list(d)
fig, a = plt.subplots(figsize=(MEIA, 2.15))
pos = range(len(ks))
vals = [d[k]["nacks_enviados_total"][0] for k in ks]
a.barh(pos, vals, color=[LARANJA if k == 0 else AZUL for k in ks], height=0.62, zorder=3)
for p, k, v in zip(pos, ks, vals):
    a.text(v + 9, p, f"{pt(v, 1)} NACK · {pt(d[k]['duracao_mau_s'][0], 1)} s", va="center", ha="left",
           fontsize=LETRA, fontweight="bold" if k in (0, 4) else "normal", color=TINTA)
a.set_yticks(list(pos))
a.set_yticklabels([f"K = {k:g}" for k in ks])
a.invert_yaxis()
a.set_xlim(0, 500)
a.set_xticks([])
a.set_title("NACK · tempo no ramo mau", loc="left", pad=10, x=-0.22)
for s in ("top", "right", "bottom"):
    a.spines[s].set_visible(False)
a.spines["left"].set_color(GRELHA)
a.tick_params(length=0)
fig.tight_layout()
guardar(fig, "e3-backoff")
