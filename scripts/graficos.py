#!/usr/bin/env python3
"""Junta os resumo.json de uma campanha num CSV e desenha os gráficos.

uso: graficos.py <campanha> <parametro_x> "<legenda do eixo x>"
Lê /lab/<campanha>-*/resumo.json; escreve /lab/<campanha>.csv e /lab/<campanha>.png
"""
import csv, glob, json, os, re, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

def pt(v):
    """Número com vírgula decimal (português)."""
    return f"{v:.3g}".replace(".", ",")

def etiquetas(ax, x, y):
    """Escreve o valor por cima de cada ponto, saltando os que ficariam colados ao anterior."""
    passo = (max(x) - min(x)) * 0.09 if len(x) > 1 else 0
    ultimo = None
    for xi, yi in zip(x, y):
        if ultimo is not None and xi - ultimo < passo:
            continue
        ax.annotate(pt(yi), (xi, yi), textcoords="offset points", xytext=(0, 9),
                    ha="center", fontsize=8, color=TINTA,
                    bbox=dict(facecolor="white", edgecolor="none", pad=0.6))
        ultimo = xi

campanha, px, legenda = sys.argv[1:4]
grupos = {}
for f in glob.glob(f"/lab/{campanha}-*/resumo.json"):
    r = json.load(open(f))
    # No Mininet sabe-se o ramo de cada receptor: tempo do pior receptor de cada ramo.
    ramos = r["parametros"].get("ramos", "").split(",")
    for ramo in ("bom", "mau"):
        d = [x["duracao_s"] for x, rm in zip(r["por_receptor"], ramos) if rm == ramo and x["duracao_s"]]
        r[f"duracao_{ramo}_s"] = max(d) if d else None
    valor_x = float(re.match(r"[\d.]+", str(r["parametros"][px])).group())   # aceita "50ms"
    grupos.setdefault(valor_x, []).append(r)

METRICAS = ["duracao_max_s", "duracao_bom_s", "duracao_mau_s", "sobrecarga", "nacks_enviados_total", "nacks_suprimidos_total", "data_paridade", "data_retransmitidos"]
linhas, intervalo = [], {}
for x in sorted(grupos):
    rs = grupos[x]
    linha = {px: x, "repeticoes": len(rs),
             "integros": f'{sum(r["receptores_integros"] for r in rs)}/{sum(r["receptores"] for r in rs)}'}
    for k in METRICAS:
        v = [r[k] for r in rs if r.get(k) is not None]   # resumos antigos não têm nacks_suprimidos_total
        linha[k] = round(sum(v) / len(v), 4) if v else None
        intervalo[(x, k)] = (min(v), max(v)) if v else (0, 0)
    linhas.append(linha)
with open(f"/lab/{campanha}.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(linhas[0]))
    w.writeheader(); w.writerows(linhas)

# Três medidas com escalas diferentes -> três painéis lado a lado, nunca dois eixos y.
paineis = [("duracao_max_s", "Tempo até ao último recetor (s)"),
           ("sobrecarga", "Pacotes DATA enviados / mínimo necessário"),
           ("nacks_enviados_total", "NACK enviados (todos os recetores)")]
# TITULOS=curtos (póster): títulos que cabem num painel estreito
CURTO = os.environ.get("TITULOS") == "curtos"
if CURTO:
    paineis = [(k, t) for (k, _), t in zip(paineis, ["Tempo até ao último recetor (s)",
                                                    "DATA enviados / mínimo", "NACK enviados"])]
COR, COR2, TINTA, GRELHA = "#2a6fb0", "#d9730d", "#222222", "#dddddd"
fig, eixos = plt.subplots(1, 3, figsize=(12, 3.6), dpi=200)
x = [l[px] for l in linhas]
por_ramo = linhas[0]["duracao_bom_s"] is not None
for ax, (k, titulo) in zip(eixos, paineis):
    topo_extra = 0
    if k == "duracao_max_s" and por_ramo:
        # mesma medida para os dois ramos -> duas séries no mesmo eixo, com legenda
        titulo = "Tempo de entrega por ramo (s)" if CURTO else "Tempo até ao último recetor do ramo (s)"
        ax.plot(x, [l["duracao_bom_s"] for l in linhas], color=COR, linewidth=2, marker="o",
                markersize=6, label="ramo bom")
        k = "duracao_mau_s"
        y = [l[k] for l in linhas]
        ax.plot(x, y, color=COR2, linewidth=2, marker="s", markersize=6, label="ramo mau")
        ax.legend(frameon=False, fontsize=8, loc="lower right", labelcolor=TINTA)
        cor = COR2
    elif k == "nacks_enviados_total" and any(l["nacks_suprimidos_total"] for l in linhas):
        # E3: o que seria enviado sem supressão = enviados + suprimidos (cada receptor por si)
        sem = [l[k] + l["nacks_suprimidos_total"] for l in linhas]
        ax.plot(x, sem, color=COR2, linewidth=2, marker="s", markersize=6, linestyle="--",
                label="sem supressão" if CURTO else "sem supressão (enviados + suprimidos)")
        etiquetas(ax, x, sem)
        y = [l[k] for l in linhas]
        ax.plot(x, y, color=COR, linewidth=2, marker="o", markersize=6, label="enviados")
        ax.legend(frameon=False, fontsize=8, loc="upper left", labelcolor=TINTA)
        cor = COR
        topo_extra = max(sem)
    else:
        y = [l[k] for l in linhas]
        ax.plot(x, y, color=COR, linewidth=2, marker="o", markersize=6)
        cor = COR
    # barra vertical = mínimo e máximo observados nas repetições
    ax.vlines(x, [intervalo[(xi, k)][0] for xi in x], [intervalo[(xi, k)][1] for xi in x], color=cor, linewidth=1)
    etiquetas(ax, x, y)
    ax.set_title(titulo, fontsize=10, loc="left", color=TINTA)
    ax.set_xlabel(legenda, fontsize=9, color=TINTA)
    ax.set_xticks(x)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: pt(v)))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: pt(v)))
    ax.set_ylim(0, max(topo_extra, *(intervalo[(xi, k)][1] for xi in x)) * 1.25 or 1)
    ax.grid(axis="y", color=GRELHA, linewidth=0.8); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    for s in ("left", "bottom"): ax.spines[s].set_color(GRELHA)
    ax.tick_params(colors=TINTA, labelsize=8, length=0)
fig.tight_layout()
fig.savefig(f"/lab/{campanha}.png")
print(f"   -> resultados/{campanha}.csv e resultados/{campanha}.png")
