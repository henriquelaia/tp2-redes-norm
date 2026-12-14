#!/usr/bin/env python3
"""Dados das figuras do póster, em texto, para o pgfplots (poster/latex/dados/*.dat).

uso (na raiz do repositório, só com a biblioteca padrão do Python 3):
    python3 scripts/dados_poster.py

As figuras são desenhadas pelo próprio LaTeX (pgfplots) a partir destes ficheiros, por isso
usam a letra do póster. Cada ponto é a média das execuções, com o mínimo e o máximo; o tempo
de um ramo numa execução é o do seu recetor mais lento, como em graficos.py.
"""
import glob, json, os, re, struct

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
LAB = os.path.join(RAIZ, "resultados")
SAIDA = os.path.join(RAIZ, "poster", "latex", "dados")
PORTO_NORM, NORM_NACK = 6003, 4


def campanha(nome, px):
    """{x: {métrica: [valor de cada execução]}} a partir dos resumo.json."""
    grupos = {}
    for f in sorted(glob.glob(f"{LAB}/{nome}-*/resumo.json")):
        r = json.load(open(f))
        ramos = r["parametros"]["ramos"].split(",")
        for ramo in ("bom", "mau"):
            d = [x["duracao_s"] for x, rm in zip(r["por_receptor"], ramos) if rm == ramo and x["duracao_s"]]
            r[f"t_{ramo}"] = max(d) if d else None
        x = float(re.match(r"[\d.]+", str(r["parametros"][px])).group())
        g = grupos.setdefault(x, {"t_bom": [], "t_mau": [], "sobrecarga": [], "nack": [], "suprimidos": [], "n": 0})
        g["n"] += 1
        for k, origem in (("t_bom", "t_bom"), ("t_mau", "t_mau"), ("sobrecarga", "sobrecarga"),
                          ("nack", "nacks_enviados_total"), ("suprimidos", "nacks_suprimidos_total")):
            if r.get(origem) is not None:
                g[k].append(r[origem])
    return dict(sorted(grupos.items()))


def escrever(nome, cabecalho, linhas):
    os.makedirs(SAIDA, exist_ok=True)
    with open(f"{SAIDA}/{nome}.dat", "w") as f:
        f.write(" ".join(cabecalho) + "\n")
        for l in linhas:
            f.write(" ".join(f"{v:.4g}" if isinstance(v, float) else str(v) for v in l) + "\n")
    print(f"   -> poster/latex/dados/{nome}.dat ({len(linhas)} linhas)")


def tabela(nome, px, metricas):
    """Uma linha por valor de x: para cada métrica, média e distância ao mínimo e ao máximo."""
    d = campanha(nome, px)
    cab, linhas = ["x", "n"], []
    for m in metricas:
        cab += [m, f"{m}_menos", f"{m}_mais"]
    for x, g in d.items():
        l = [x, g["n"]]
        for m in metricas:
            v = g[m]
            media = sum(v) / len(v)
            l += [media, media - min(v), max(v) - media]
        linhas.append(l)
    escrever(nome, cab, linhas)


def pacotes_udp(caminho):
    """[(t desde o primeiro pacote, tamanho no fio, IP de origem, tipo NORM)] de uma captura."""
    out = []
    with open(caminho, "rb") as f:
        magia = struct.unpack("<I", f.read(24)[:4])[0]
        ordem = "<" if magia in (0xa1b2c3d4, 0xa1b23c4d) else ">"
        escala = 1e-9 if magia in (0xa1b23c4d, 0x4d3cb2a1) else 1e-6
        while True:
            ph = f.read(16)
            if len(ph) < 16:
                break
            s, fr, incl, orig = struct.unpack(ordem + "IIII", ph)
            p = f.read(incl)
            if len(p) < 43 or p[12:14] != b"\x08\x00" or p[23] != 17:   # Ethernet, IPv4, UDP
                continue
            ihl = (p[14] & 0x0f) * 4
            udp = 14 + ihl
            if struct.unpack(">H", p[udp + 2:udp + 4])[0] != PORTO_NORM:
                continue
            out.append((s + fr * escala, orig, p[29], p[udp + 8] & 0x0f))   # p[29]: último octeto do IP de origem
    t0 = out[0][0]
    return [(t - t0, tam, ip, tipo) for t, tam, ip, tipo in out]


# E1, E6, E2: tempo por ramo, pacotes e NACK
tabela("mn-perdas", "perda_mau", ("t_bom", "t_mau", "sobrecarga", "nack"))
tabela("mn-atraso", "atraso_mau", ("t_bom", "t_mau", "sobrecarga", "nack"))
tabela("mn-fec", "auto", ("t_bom", "t_mau", "sobrecarga", "nack"))
tabela("mn-backoff", "backoff", ("t_bom", "t_mau", "nack", "suprimidos"))
tabela("mn-supressao", "por_ramo", ("t_mau", "nack", "suprimidos"))

# E3: os NACK de uma execução com K = 4 e de outra com K = 0, tal como ficaram na captura
for k in (4, 0):
    pasta = f"{LAB}/mn-backoff-{k}-r1"
    ramos = json.load(open(f"{pasta}/resumo.json"))["parametros"]["ramos"].split(",")
    # no Mininet rxN tem o IP 10.0.0.(N+1); numeram-se de 1 a 8 os recetores do ramo mau
    maus = [i + 1 for i, r in enumerate(ramos) if r == "mau"]
    nacks = [(t, maus.index(ip - 1) + 1) for t, _, ip, tipo in pacotes_udp(f"{pasta}/cap.pcap") if tipo == NORM_NACK]
    escrever(f"nack-captura-k{k}", ["t", "rx"], nacks)

# E4: taxa de envio do emissor com NORM-CC, tirada do seu registo (tx.log): bits dos DATA enviados
# em cada intervalo de 0,5 s, na primeira execução de cada largura de banda. Duas campanhas:
# mn-ccfila (fila de 50 pacotes em cada ligação) e mn-cc (fila de 1000, maior do que o ficheiro).
DT = 0.5


def segundos(linha):
    h, m, sg = re.match(r"trace>(\d+):(\d+):([\d.]+)", linha).groups()
    return int(h) * 3600 + int(m) * 60 + float(sg)


def envio(pasta):
    """(instantes dos DATA desde o primeiro, tamanhos em bytes, n.º de CMD(FLUSH), GRTT máximo visto num recetor)."""
    ts, tam, flush = [], [], 0
    for l in open(f"{pasta}/tx.log", errors="replace"):
        if not l.startswith("trace>") or " dst>" not in l:
            continue
        if " DATA " in l:
            ts.append(segundos(l))
            tam.append(int(re.search(r"len>(\d+)", l).group(1)))
        elif "CMD(FLUSH)" in l:
            flush += 1
    return [t - ts[0] for t in ts], tam, flush


for camp in ("mn-ccfila", "mn-cc"):
    for bw in ("0.5", "1", "2"):
        ts, tam, _ = envio(f"{LAB}/{camp}-{bw}-r1")
        bits = [0] * (int(ts[-1] / DT) + 1)
        for t, n in zip(ts, tam):
            bits[int(t / DT)] += n * 8
        escrever(f"{camp}-taxa-{bw.replace('.', '')}", ["t", "mbps"],
                 [((i + 0.5) * DT, b / (DT * 1e6)) for i, b in enumerate(bits)] + [((len(bits) + 0.5) * DT, 0.0)])

# totais das evidências guardadas (execuções e receções com SHA-256 igual ao do emissor)
exe = rec = ok = 0
for f in glob.glob(f"{LAB}/*/resumo.json"):
    r = json.load(open(f))
    exe, rec, ok = exe + 1, rec + r["receptores"], ok + r["receptores_integros"]
assert rec == ok, f"{rec - ok} receções não íntegras"
with open(f"{SAIDA}/totais.tex", "w") as f:
    f.write(f"\\newcommand{{\\nexec}}{{{exe}}}\n\\newcommand{{\\nrec}}{{{rec}}}\n")
print(f"   -> poster/latex/dados/totais.tex ({exe} execuções, {rec} receções íntegras)")
