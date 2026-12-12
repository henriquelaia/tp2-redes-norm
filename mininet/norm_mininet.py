#!/usr/bin/env python3
"""Experiência NORM numa topologia Mininet com dois ramos de qualidade diferente.

                      +-- s2 --+-- rx1
    emissor --- s1 ---|        +-- rx2        ramo "bom"
                      +-- s3 --+-- rx3
                               +-- rx4        ramo "mau" (perdas/atraso na ligação s1-s3)

As perdas do ramo mau acontecem numa ligação PARTILHADA por rx3 e rx4: os dois perdem os
mesmos pacotes, que é o caso em que a supressão de NACK do NORM deve actuar.
Escreve os mesmos ficheiros que scripts/experiencia.sh, para se usar o mesmo analisar.py.
"""
import argparse, os, shutil, subprocess, sys, time
from mininet.net import Mininet
from mininet.nodelib import LinuxBridge
from mininet.link import TCLink
from mininet.log import setLogLevel

p = argparse.ArgumentParser()
p.add_argument("nome")
p.add_argument("--por-ramo", type=int, default=2, help="receptores em cada ramo")
p.add_argument("--perda-bom", type=float, default=0, help="%% de perda na ligação s1-s2")
p.add_argument("--perda-mau", type=float, default=10, help="%% de perda na ligação s1-s3")
p.add_argument("--atraso-bom", default="5ms")
p.add_argument("--atraso-mau", default="50ms")
p.add_argument("--largura", type=float, default=10, help="Mbit/s de cada ligação")
p.add_argument("--tamanho", type=int, default=2000000)
p.add_argument("--taxa", type=int, default=2000000)
p.add_argument("--cc", default="off")
p.add_argument("--bloco", type=int, default=64)
p.add_argument("--paridade", type=int, default=32)
p.add_argument("--auto", type=int, default=0)
p.add_argument("--backoff", type=float, default=4)
p.add_argument("--fila", type=int, default=None,
               help="pacotes na fila de cada ligação (omissão: a do netem, 1000)")
a = p.parse_args()

GRUPO = "224.1.2.3/6003"
LAB = f"/lab/{a.nome}"
shutil.rmtree(LAB, ignore_errors=True); os.makedirs(LAB)
setLogLevel("warning")

# Sem os módulos htb/netem no núcleo (caso do WSL2 antigo no Docker Desktop para Windows) as
# ligações ficariam sem perdas nem atraso e a experiência daria resultados errados sem avisar.
for qdisc in ("htb default 1", "netem delay 1ms"):
    if subprocess.run(f"tc qdisc add dev lo root {qdisc} && tc qdisc del dev lo root", shell=True,
                      capture_output=True).returncode:
        sys.exit(f"ERRO: o núcleo desta máquina não suporta 'tc {qdisc.split()[0]}', por isso não é "
                 "possível emular perdas, atraso ou largura de banda. Ver o README (Windows).")

net = Mininet(switch=LinuxBridge, controller=None, link=TCLink, autoSetMacs=True)
s1, s2, s3 = (net.addSwitch(n) for n in ("s1", "s2", "s3"))
emissor = net.addHost("emissor")
net.addLink(emissor, s1, bw=a.largura, delay="1ms", max_queue_size=a.fila)
net.addLink(s1, s2, bw=a.largura, delay=a.atraso_bom, loss=a.perda_bom, max_queue_size=a.fila)
net.addLink(s1, s3, bw=a.largura, delay=a.atraso_mau, loss=a.perda_mau, max_queue_size=a.fila)
rxs = []
for ramo, sw in (("bom", s2), ("mau", s3)):
    for _ in range(a.por_ramo):
        h = net.addHost(f"rx{len(rxs) + 1}")
        net.addLink(h, sw, bw=a.largura, delay="1ms", max_queue_size=a.fila)
        rxs.append((h, ramo))
net.start()

# As bridges inundam o multicast (sem IGMP snooping) e cada nó encaminha 224/4 pela sua interface.
for s in (s1, s2, s3):
    s.cmd(f"echo 0 > /sys/devices/virtual/net/{s.name}/bridge/multicast_snooping")
for h in [emissor] + [h for h, _ in rxs]:
    h.cmd(f"ip route add 224.0.0.0/4 dev {h.defaultIntf()}")

emissor.cmd(f"head -c {a.tamanho} /dev/urandom > /tmp/dados.bin")
sha = emissor.cmd("sha256sum /tmp/dados.bin").split()[0]

# No Mininet os nós partilham o hostname, de onde o `norm` tira o NormNodeId por omissão;
# com ids iguais cada nó ignora os pacotes dos outros. Daí o `id` explícito.
procs = []
for n, (h, _) in enumerate(rxs, start=1):
    h.cmd(f"rm -rf /tmp/{h.name} /tmp/{h.name}.log; mkdir -p /tmp/{h.name}")
    procs.append(h.popen(f"norm id {10 + n} addr {GRUPO} interface {h.defaultIntf()} rxcachedir /tmp/{h.name}/ "
                         f"backoff {a.backoff} debug 3 trace on log /tmp/{h.name}.log", shell=True))
# Captura num receptor do ramo mau: vê os dados depois das perdas e os NACK do grupo.
espia = rxs[-1][0]
cap = espia.popen(f"tcpdump -i {espia.defaultIntf()} -s 128 -w {LAB}/cap.pcap udp port 6003", shell=True,
                  stderr=subprocess.DEVNULL)
time.sleep(2)

print(f">> {a.nome}: {a.por_ramo}+{a.por_ramo} receptores | ramo bom {a.perda_bom}%/{a.atraso_bom} | "
      f"ramo mau {a.perda_mau}%/{a.atraso_mau} | auto={a.auto} cc={a.cc}", flush=True)
emissor.cmd(f"rm -f /tmp/tx.log; norm id 1 addr {GRUPO} interface {emissor.defaultIntf()} sendfile /tmp/dados.bin "
            f"rate {a.taxa} cc {a.cc} block {a.bloco} parity {a.paridade} auto {a.auto} backoff {a.backoff} "
            f"gsize {len(rxs)} oneshot debug 2 trace on log /tmp/tx.log >/dev/null 2>&1")
time.sleep(2)

for pr in procs + [cap]:
    pr.terminate()
time.sleep(0.5)
shutil.copy("/tmp/tx.log", LAB)
with open(f"{LAB}/integridade.txt", "w") as f:
    for h, _ in rxs:
        shutil.copy(f"/tmp/{h.name}.log", LAB)
        out = h.cmd(f"sha256sum /tmp/{h.name}/dados.bin 2>/dev/null").split()
        f.write(f"{h.name} {out[0] if out else '-'} 0\n")
with open(f"{LAB}/parametros.txt", "w") as f:
    f.write(f"nome={a.nome}\nambiente=mininet\nreceptores={len(rxs)}\n"
            f"ramos={','.join(r for _, r in rxs)}\nsha256={sha}\n")
    for k, v in vars(a).items():
        if k != "nome":
            f.write(f"{k}={v}\n")
net.stop()

sys.path.insert(0, "/scripts")
import analisar
r = analisar.analisar(LAB)
for x, (_, ramo) in zip(r["por_receptor"], rxs):
    print(f"   {x['nome']} ({ramo}): {x['nacks']} NACK, {x['duracao_s']} s, íntegro={x['integro']}")
