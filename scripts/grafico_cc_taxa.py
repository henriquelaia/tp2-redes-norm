"""Fig. 4 do póster: taxa de envio com NORM-CC nos primeiros 30 s, a partir das capturas mn-cc.
Correr na raiz do repositório (precisa do matplotlib; a imagem norm-lab tem-no)."""
import struct, statistics
import matplotlib.pyplot as plt

def ler_pcap_udp(caminho):
    with open(caminho, "rb") as f:
        gh = f.read(24)
        magic = struct.unpack("<I", gh[:4])[0]
        endian = "<" if magic in (0xa1b2c3d4, 0xa1b23c4d) else ">"
        scale = 1e-9 if magic in (0xa1b23c4d, 0x4d3cb2a1) else 1e-6
        pkts = []
        while True:
            ph = f.read(16)
            if len(ph) < 16:
                break
            ts_s, ts_u, incl, orig = struct.unpack(endian + "IIII", ph)
            data = f.read(incl)
            # Ethernet IPv4 (0x0800) + UDP (proto 17)
            if len(data) >= 34 and data[12:14] == b"\x08\x00" and data[23] == 17:
                pkts.append((ts_s + ts_u * scale, orig))
    t0 = pkts[0][0]
    pkts = [(t - t0, tam) for t, tam in pkts]
    dados = [t for t, tam in pkts if tam > 300]
    dur_dados = dados[-1] - dados[0]
    dur_flush = pkts[-1][0] - dados[-1]
    return pkts, dur_dados, dur_flush

plt.figure(figsize=(7.4, 2.15))   # largura de uma coluna do póster: a letra sai a dobrar em A0
series = [("0.5", "0,5 Mbit/s", "#6B6B6B", "--"),
          ("1",   "1 Mbit/s",   "#D9730D", "-."),
          ("2",   "2 Mbit/s",   "#2A6FB0", "-")]

resumo = {}
for bw, label, cor, estilo in series:
    d_list, f_list = [], []
    for r in (1, 2, 3):
        pkts, dd, df = ler_pcap_udp(f"resultados/mn-cc-{bw}-r{r}/cap.pcap")
        d_list.append(dd)
        f_list.append(df)
        if r == 1:
            pkts_r1 = pkts
    resumo[bw] = (statistics.mean(d_list), statistics.mean(f_list))
    print(f"{label} (média 3 rep): dados = {resumo[bw][0]:.2f} s | flush = {resumo[bw][1]:.2f} s")

    dt = 0.5
    bins = int(pkts_r1[-1][0] / dt) + 1
    bits = [0] * bins
    for t, tam in pkts_r1:
        bits[int(t / dt)] += max(0, tam - 14) * 8  # IP + UDP + NORM
    ts = [(i + 0.5) * dt for i in range(bins)]
    mbps = [b / (dt * 1e6) for b in bits]
    plt.plot(ts, mbps, label=label, color=cor, linestyle=estilo, linewidth=2.6)

plt.xlabel("Tempo desde o início da captura (s)", fontsize=13)
plt.title("Taxa de envio (Mbit/s)", fontsize=14, fontweight="bold", loc="left", pad=10)
plt.xlim(0, 30)
plt.ylim(0, 2.3)
plt.tick_params(labelsize=13)
for lado in ("top", "right"):
    plt.gca().spines[lado].set_visible(False)
plt.grid(True, linestyle=":", alpha=0.55)
plt.legend(frameon=False, fontsize=13, ncol=3, loc="lower right", bbox_to_anchor=(1.0, 1.0), borderaxespad=0.1, columnspacing=1.2, handlelength=1.6)
plt.tight_layout()
plt.savefig("resultados/poster/mn-cc.png", dpi=300)

