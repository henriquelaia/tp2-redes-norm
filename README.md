# TP2 de Redes — NORM (NACK-Oriented Reliable Multicast)

Investigação e demonstração experimental do protocolo **NORM** (RFC 5740).
Grupo: Henrique Laia, Alexandre Santos, Daniel Basílio.

- **Entrega:** 14 de dezembro de 2026 (póster em PDF + materiais + instruções + evidências)
- **Apresentação:** 16 de dezembro de 2026
- Enunciado: [`docs/Enunciado_TP2.pdf`](docs/Enunciado_TP2.pdf) · Plano e divisão de tarefas: [`docs/PLANO.md`](docs/PLANO.md)

## O que está aqui

| Pasta | Conteúdo |
|---|---|
| `docker/` | Imagem que compila a implementação de referência do NORM (NRL), num commit fixo |
| `docker-compose.yml` | Cenário A: 1 emissor + N receptores na mesma rede, em multicast (`224.1.2.3:6003`) |
| `mininet/` | Cenário B: topologia Mininet com três switches e dois ramos de qualidade diferente |
| `scripts/experiencia.sh` | Corre uma experiência no cenário A e guarda registos, captura e métricas |
| `scripts/mininet.sh` | Corre uma experiência no cenário B (Mininet dentro de um contentor) |
| `scripts/campanha.sh` | Séries de experiências (perdas, FEC, supressão de NACK, congestionamento) + gráficos |
| `scripts/analisar.py`, `graficos.py` | Extraem métricas dos registos e desenham os gráficos (correm dentro do contentor) |
| `resultados/` | Evidências: por experiência, `tx.log`, `rxN.log`, `cap.pcap`, `resumo.json` |
| `poster/` | Póster científico |

## Como correr

Só é preciso **Docker** (Docker Desktop em macOS/Windows; em Windows correr os scripts no WSL ou Git Bash).

```bash
docker compose build                                    # ~2 min na primeira vez
scripts/experiencia.sh teste --receptores 3 --perda 10  # cenário A, uma experiência
REP=3 scripts/campanha.sh perdas                        # ou: fec | supressao | cc | todas
scripts/mininet.sh teste-mn --perda-mau 10              # cenário B (Mininet)
docker compose down                                     # no fim
```

`scripts/experiencia.sh` sem argumentos e `scripts/mininet.sh x --help` mostram as opções.

### Ver o tráfego no Wireshark

Abrir `resultados/<experiência>/cap.pcap` e fazer *Decode As…* → UDP porto 6003 → **NORM**.
Na linha de comandos: `tshark -r cap.pcap -d udp.port==6003,norm`.
A captura é feita no receptor 1 e guarda só os primeiros 128 bytes de cada pacote (cabeçalhos).

## Os dois cenários

**A — rede única (Docker).** Todos os nós na mesma rede. Serve para variar um parâmetro de
cada vez: a perda **independente** por receptor é feita com `iptables` (módulo `statistic`)
à entrada de cada receptor; a perda **comum**, o atraso e a largura de banda com `tc netem`.

**B — topologia (Mininet).** Aproxima-se de uma rede real, com receptores em condições diferentes:

```
                  +-- s2 --+-- rx1
emissor --- s1 ---|        +-- rx2      ramo bom  (5 ms, sem perdas)
                  +-- s3 --+-- rx3
                           +-- rx4      ramo mau  (50 ms, perdas na ligação s1–s3)
```

Em ambos, o ficheiro enviado é aleatório e a recepção é validada por **SHA-256** em cada
receptor. As métricas vêm do *trace* do próprio `norm` (cada mensagem enviada ou recebida).

## Resultados até agora

### Cenário A, campanha `perdas` — 3 receptores, 2 MB a 2 Mbit/s, 3 repetições por ponto

![perdas](resultados/perdas.png)

| Perda por receptor | Íntegros | Tempo médio (s) | Pacotes DATA / mínimo | NACK (total) |
|---|---|---|---|---|
| 0 % | 9/9 | 8,3 | 1,00 | 0 |
| 2 % | 9/9 | 10,7 | 1,04 | 14 |
| 5 % | 9/9 | 12,0 | 1,08 | 19 |
| 10 % | 9/9 | 12,6 | 1,15 | 18 |
| 20 % | 9/9 | 14,9 | 1,32 | 25 |
| 30 % | 9/9 | 17,6 | 1,57 | 29 |

Toda a reparação foi feita com segmentos de paridade (FEC), nunca reenviando os originais.

### Cenário B — 10 % de perdas no ramo mau, uma execução cada

| Experiência | rx1, rx2 (ramo bom) | rx3, rx4 (ramo mau) | NACK (total) |
|---|---|---|---|
| `mn-base` (FEC só a pedido) | 9,0 s, 0 NACK | 14,6 s | 8 |
| `mn-auto8` (8 de paridade proactiva por bloco) | 9,3 s, 0 NACK | 11,7 s | 5 |

## Limitações conhecidas

- Nos dois cenários o multicast é inundado ao nível 2 (bridges); não há routers nem encaminhamento multicast (IGMP *snooping*, PIM).
- O Mininet corre dentro de um contentor privilegiado, com *Linux bridges* em vez de Open vSwitch.
- Com `--cc on`, os dados chegam em poucos segundos mas o emissor demora ~1,5 min a terminar a
  fase de *flush* (a taxa cai para ~8 kbit/s). Ainda por explicar.
