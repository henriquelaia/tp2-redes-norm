#!/usr/bin/env python3
"""E5: as mensagens do NORM vistas numa captura (cap.pcap), para o póster.

uso: figura_mensagens.py <experiencia> <saida.png>
  ex.: figura_mensagens.py /lab/mn-perdas-10-r1 /lab/mensagens.png

Lê a captura com o tshark (dissector NORM no porto 6003), classifica cada pacote e escreve:
  - <saida>.png : linha do tempo, uma faixa por tipo de mensagem;
  - <saida>.csv : por tipo, quem envia, quantos pacotes, bytes e primeiro/último instante.
A captura é feita num receptor do ramo mau: vê os dados que sobrevivem às perdas e tudo o
que os receptores enviam em multicast. Precisa do tshark (já está na imagem norm-lab).
"""
import csv, os, subprocess, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

exp, saida = sys.argv[1:3]
par = dict(l.strip().split("=", 1) for l in open(os.path.join(exp, "parametros.txt")) if "=" in l)
EMISSOR = "10.0.0.1"                    # no Mininet o emissor é 10.0.0.1 e rxN é 10.0.0.(N+1)

campos = ["frame.time_relative", "ip.src", "frame.len", "norm.type", "norm.flavor",
          "norm.flag.repair", "norm.grtt"]
cmd = ["tshark", "-r", os.path.join(exp, "cap.pcap"), "-d", "udp.port==6003,norm", "-T", "fields"]
for c in campos:
    cmd += ["-e", c]
out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout

# Tipos (RFC 5740, sec. 4): 1 INFO, 2 DATA, 3 CMD, 4 NACK, 5 ACK. Sabores de CMD: 1 FLUSH, 4 CC.
FAIXAS = ["CMD(CC)", "INFO", "DATA original", "DATA de reparação", "NACK", "ACK(CC)", "CMD(FLUSH)"]
SIGNIFICADO = {
    "CMD(CC)": "emissor anuncia a taxa e o GRTT e pede resposta para medir o RTT",
    "INFO": "nome do ficheiro e parâmetros da FEC (tamanho, segmento, bloco, paridade)",
    "DATA original": "segmentos do ficheiro, na primeira transmissão",
    "DATA de reparação": "segmentos de paridade Reed-Solomon enviados em resposta aos NACK",
    "NACK": "receptor pede os segmentos em falta (multicast, depois de um backoff aleatório)",
    "ACK(CC)": "receptor responde ao CMD(CC) com o RTT, a perda e a taxa que mede",
    "CMD(FLUSH)": "fim dos dados: aponta o último segmento, para se detectarem perdas na cauda",
}
pacotes, grtt = [], []
for linha in out.splitlines():
    t, src, tam, tipo, sabor, reparo, g = (linha.split("\t") + [""] * 7)[:7]
    if not tipo:
        continue
    t, tipo = float(t), int(tipo)
    if tipo == 1:
        nome = "INFO"
    elif tipo == 2:
        nome = "DATA de reparação" if reparo in ("1", "True") else "DATA original"
    elif tipo == 3:
        nome = {"1": "CMD(FLUSH)", "4": "CMD(CC)"}.get(sabor, f"CMD({sabor})")
    elif tipo == 4:
        nome = "NACK"
    elif tipo == 5:
        nome = "ACK(CC)"
    else:
        nome = f"tipo {tipo}"
    pacotes.append((t, src, int(tam), nome))
    if src == EMISSOR and g:
        grtt.append((t, float(g)))

with open(os.path.splitext(saida)[0] + ".csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["mensagem", "enviada_por", "pacotes", "bytes", "primeiro_s", "ultimo_s", "para_que_serve"])
    for f in FAIXAS:
        ps = [p for p in pacotes if p[3] == f]
        if ps:
            quem = "emissor" if all(p[1] == EMISSOR for p in ps) else "receptores"
            w.writerow([f, quem, len(ps), sum(p[2] for p in ps), f"{ps[0][0]:.3f}", f"{ps[-1][0]:.3f}",
                        SIGNIFICADO[f]])

COR, COR2, TINTA, GRELHA = "#2a6fb0", "#d9730d", "#222222", "#dddddd"
fig, ax = plt.subplots(figsize=(12, 4.2), dpi=200)
for i, f in enumerate(FAIXAS):
    ps = [p for p in pacotes if p[3] == f]
    y = len(FAIXAS) - 1 - i
    for cor, grupo in ((COR, [p for p in ps if p[1] == EMISSOR]), (COR2, [p for p in ps if p[1] != EMISSOR])):
        ax.scatter([p[0] for p in grupo], [y] * len(grupo), marker="|", s=260, linewidths=1.1, color=cor, zorder=3)
    ax.annotate(f"{len(ps)}", (1.005, y), xycoords=("axes fraction", "data"), va="center", fontsize=9, color=TINTA)
ax.annotate("pacotes", (1.005, len(FAIXAS) - 0.35), xycoords=("axes fraction", "data"), fontsize=8, color=TINTA)
ax.set_yticks(range(len(FAIXAS)))
ax.set_yticklabels(FAIXAS[::-1], fontsize=9, color=TINTA)
ax.set_ylim(-0.6, len(FAIXAS) - 0.4)
ax.set_xlim(0, max(p[0] for p in pacotes) * 1.01)
ax.set_xlabel("Tempo desde o início da captura (s)", fontsize=9, color=TINTA)
ax.set_title(f"Mensagens NORM numa transferência de {int(par['tamanho']) / 1e6:g} MB com "
             f"{float(par['perda_mau']):g} % de perdas no ramo mau (captura num receptor desse ramo)",
             fontsize=10, loc="left", color=TINTA)
ax.scatter([], [], marker="|", s=200, color=COR, label="enviado pelo emissor")
ax.scatter([], [], marker="|", s=200, color=COR2, label="enviado por receptores")
ax.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2, labelcolor=TINTA)
ax.grid(axis="y", color=GRELHA, linewidth=0.8); ax.set_axisbelow(True)
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color(GRELHA)
ax.tick_params(colors=TINTA, labelsize=8, length=0)
fig.tight_layout()
fig.savefig(saida)
print(f"   -> {saida} e {os.path.splitext(saida)[0]}.csv")
if grtt:
    print(f"   GRTT anunciado pelo emissor: {grtt[0][1]:.3f} s no início, {grtt[-1][1]:.3f} s no fim")
