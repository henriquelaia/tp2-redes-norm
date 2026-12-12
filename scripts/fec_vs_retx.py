#!/usr/bin/env python3
"""Quanto custaria reparar com retransmissões em vez de paridade?

Para cada experiência lê, de cada receptor, que segmentos originais recebeu, e calcula por bloco:
  - perdidos(i): originais que o receptor i não recebeu;
  - retransmissão em multicast: reenviar cada original que falte a ALGUM receptor  -> |U perdidos(i)|
  - paridade (FEC):             basta o que falta ao receptor PIOR desse bloco      -> max |perdidos(i)|
Os dois são mínimos ideais (supõem que a reparação não se perde). Mostra também a paridade que o
emissor enviou de facto (inclui a que se perdeu e a proactiva).

Uso: python3 scripts/fec_vs_retx.py resultados perdas mn-perdas  [-> resultados/fec-vs-retx.csv]
"""
import collections, csv, glob, math, os, re, sys

SEG = re.compile(r"\bDATA obj>\d+ blk>(\d+) seg>(\d+)")
SEGMENTO = 1024


def tamanho_bloco(blk, total, bloco):
    """Partição de um objecto em blocos (RFC 5052, sec. 9.1), igual à de analisar.py."""
    n = math.ceil(total / bloco)
    grande, pequeno = math.ceil(total / n), math.floor(total / n)
    n_grandes = total - pequeno * n
    return grande if blk < n_grandes else pequeno


def ler_param(d):
    return dict(l.strip().split("=", 1) for l in open(os.path.join(d, "parametros.txt")) if "=" in l)


def analisar(d):
    par = ler_param(d)
    total = math.ceil(int(par["tamanho"]) / SEGMENTO)
    bloco = int(par["bloco"])
    nblocos = math.ceil(total / bloco)
    originais = {(b, s) for b in range(nblocos) for s in range(tamanho_bloco(b, total, bloco))}

    paridade_enviada = 0
    for linha in open(os.path.join(d, "tx.log"), errors="replace"):
        if " dst>" in linha and (m := SEG.search(linha)):
            b, s = map(int, m.groups())
            paridade_enviada += s >= tamanho_bloco(b, total, bloco)

    perdidos = []  # por receptor: dict bloco -> set(segmentos)
    for f in sorted(glob.glob(os.path.join(d, "rx*.log"))):
        rec = set()
        for linha in open(f, errors="replace"):
            if " src>" in linha and (m := SEG.search(linha)):
                rec.add(tuple(map(int, m.groups())))
        falta = collections.defaultdict(set)
        for b, s in originais - rec:
            falta[b].add(s)
        perdidos.append(falta)

    retx = sum(len(set().union(*(p[b] for p in perdidos))) for b in range(nblocos))
    fec = sum(max(len(p[b]) for p in perdidos) for b in range(nblocos))
    unicast = sum(len(p[b]) for p in perdidos for b in range(nblocos))
    return {"retx_multicast": retx, "fec_minimo": fec, "retx_unicast": unicast,
            "paridade_enviada": paridade_enviada}


def main():
    raiz, campanhas = sys.argv[1], sys.argv[2:]
    linhas = []
    for camp in campanhas:
        chave = "perda" if camp == "perdas" else "perda_mau"
        pontos = collections.defaultdict(list)
        for d in sorted(glob.glob(os.path.join(raiz, f"{camp}-*-r*"))):
            if not re.fullmatch(rf"{camp}-[\d.]+-r\d+", os.path.basename(d)):
                continue
            pontos[float(ler_param(d)[chave])].append(analisar(d))
        for x in sorted(pontos):
            rs = pontos[x]
            media = {k: round(sum(r[k] for r in rs) / len(rs), 1) for k in rs[0]}
            linhas.append({"campanha": camp, "perda": x, "repeticoes": len(rs), **media})
    out = os.path.join(raiz, "fec-vs-retx.csv")
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=linhas[0].keys())
        w.writeheader()
        w.writerows(linhas)
    for l in linhas:
        print(l)
    print("->", out)


if __name__ == "__main__":
    main()
