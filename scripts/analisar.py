#!/usr/bin/env python3
"""Extrai as métricas de uma experiência a partir dos registos do `norm`.

Lê <dir>/parametros.txt, tx.log, rx*.log e integridade.txt; escreve <dir>/resumo.json
e imprime um resumo de uma linha. Só usa a biblioteca-padrão.
"""
import glob, json, math, os, re, sys
from collections import Counter

SEGMENTO = 1024  # bytes de dados por segmento (valor por omissão do `norm`)


def segundos(hms):
    h, m, s = hms.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


TRACE = re.compile(r"^trace>(\S+) node>\d+ (dst|src)>\S+ .*?\b(DATA|INFO|NACK|ACK\(\w+\)|ACK|CMD\(\w+\))")
SEG = re.compile(r"blk>(\d+) seg>(\d+)")
EVENTO = re.compile(r"(\d\d:\d\d:\d\d\.\d+) (start|completed) rx object")
# Relatório periódico do receptor: NACK que enviou e NACK que deixou de enviar porque ouviu
# um NACK igual de outro receptor (supressão). Conta o último relatório de cada receptor.
RELATORIO = re.compile(r"nacks>(\d+) suppressed>(\d+)")


def tamanho_bloco(blk, total, bloco):
    """Partição de um objecto em blocos de tamanho quase igual (RFC 5052, sec. 9.1)."""
    n = math.ceil(total / bloco)
    pequeno = total // n
    grandes = total - pequeno * n
    return pequeno + 1 if blk < grandes else pequeno


def analisar(d):
    par = dict(l.rstrip("\n").split("=", 1) for l in open(os.path.join(d, "parametros.txt")) if "=" in l)
    total = math.ceil(int(par["tamanho"]) / SEGMENTO)
    bloco = int(par["bloco"])

    enviados, recebidos = Counter(), Counter()
    t_ini = t_fim = None
    originais, paridade, vistos = 0, 0, set()
    for linha in open(os.path.join(d, "tx.log"), errors="replace"):
        m = TRACE.match(linha)
        if not m:
            continue
        t, sentido, tipo = segundos(m.group(1)), m.group(2), m.group(3)
        (enviados if sentido == "dst" else recebidos)[tipo] += 1
        if sentido == "dst" and tipo == "DATA":
            t_ini = t if t_ini is None else t_ini
            t_fim = t
            blk, seg = map(int, SEG.search(linha).groups())
            if seg >= tamanho_bloco(blk, total, bloco):
                paridade += 1
            else:
                originais += 1
                vistos.add((blk, seg))

    rx = []
    for f in sorted(glob.glob(os.path.join(d, "rx*.log")), key=lambda x: int(re.findall(r"rx(\d+)", x)[-1])):
        nacks, fim, suprimidos = 0, None, 0
        for linha in open(f, errors="replace"):
            rel = RELATORIO.search(linha)
            if rel:
                suprimidos = int(rel.group(2))
            m = TRACE.match(linha)
            if m and m.group(2) == "dst" and m.group(3) == "NACK":
                nacks += 1
            e = EVENTO.search(linha)
            if e and e.group(2) == "completed":
                fim = segundos(e.group(1))
        rx.append({"nome": os.path.basename(f)[:-4], "nacks": nacks, "nacks_suprimidos": suprimidos,
                   "duracao_s": round(fim - t_ini, 3) if fim and t_ini else None})

    integ = {}
    for linha in open(os.path.join(d, "integridade.txt")):
        c = linha.split()
        if c:
            integ[c[0]] = {"sha": c[1] if len(c) > 1 and len(c[1]) == 64 else None,
                           "descartados": int(c[-1]) if len(c) > 1 and c[-1].isdigit() and len(c[-1]) < 64 else 0}
    for r in rx:
        i = integ.get(r["nome"], {})
        r["integro"] = i.get("sha") == par["sha256"]
        r["descartados"] = i.get("descartados", 0)

    dur = [r["duracao_s"] for r in rx if r["duracao_s"] is not None]
    dados = enviados["DATA"]
    resumo = {
        "parametros": par,
        "segmentos_do_ficheiro": total,
        "data_enviados": dados,
        "data_originais": len(vistos),
        "data_retransmitidos": originais - len(vistos),
        "data_paridade": paridade,
        "sobrecarga": round(dados / total, 4) if total else None,   # 1.0 = nada a mais
        "nacks_enviados_total": sum(r["nacks"] for r in rx),
        "nacks_suprimidos_total": sum(r["nacks_suprimidos"] for r in rx),
        "nacks_recebidos_emissor": recebidos["NACK"],
        "duracao_media_s": round(sum(dur) / len(dur), 3) if dur else None,
        "duracao_max_s": max(dur) if dur else None,
        "receptores_integros": sum(r["integro"] for r in rx),
        "receptores": len(rx),
        "mensagens_enviadas_emissor": dict(enviados),
        "mensagens_recebidas_emissor": dict(recebidos),
        "por_receptor": rx,
    }
    json.dump(resumo, open(os.path.join(d, "resumo.json"), "w"), indent=2, ensure_ascii=False)
    print("   íntegros {receptores_integros}/{receptores} | duração máx {duracao_max_s}s | DATA {data_enviados} "
          "(orig {data_originais}, retx {data_retransmitidos}, paridade {data_paridade}) | "
          "sobrecarga {sobrecarga} | NACK {nacks_enviados_total} (suprimidos {nacks_suprimidos_total})".format(**resumo))
    return resumo


if __name__ == "__main__":
    for pasta in sys.argv[1:]:
        analisar(pasta)
