# TP2 de Redes — NORM (NACK-Oriented Reliable Multicast)

Investigação e demonstração experimental do protocolo **NORM** (RFC 5740).
Grupo: Henrique Laia, Alexandre Santos, Daniel Basílio.

- **Entrega:** 14 de dezembro de 2026 (póster em PDF + materiais + instruções + evidências)
- **Apresentação:** 16 de dezembro de 2026
- Enunciado: [`docs/Enunciado_TP2.pdf`](docs/Enunciado_TP2.pdf) · Plano e divisão de tarefas: [`docs/PLANO.md`](docs/PLANO.md)

## Estado

Laboratório a funcionar. Feitas com 3 repetições: fiabilidade com perdas e receptores em
condições diferentes. Com uma execução por ponto: FEC e supressão de NACK. Por fazer:
controlo de congestionamento no Mininet, análise das mensagens no Wireshark e o póster.
Detalhe e divisão de tarefas em [`docs/PLANO.md`](docs/PLANO.md).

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
docker compose build                           # ~2 min na primeira vez
scripts/mininet.sh teste --perda-mau 10        # uma experiência no Mininet
REP=3 scripts/campanha.sh mn-fec               # ou: mn-perdas | mn-supressao | mn-atraso | mn-cc | mn-todas
scripts/experiencia.sh teste2 --perda 10       # uma experiência na rede única (Docker)
REP=3 scripts/campanha.sh perdas               # ou: fec | supressao | cc | todas
```

`scripts/experiencia.sh` sem argumentos e `scripts/mininet.sh x --help` mostram as opções.

### Ver o tráfego no Wireshark

Abrir `resultados/<experiência>/cap.pcap` e fazer *Decode As…* → UDP porto 6003 → **NORM**.
Na linha de comandos: `tshark -r cap.pcap -d udp.port==6003,norm`.
A captura é feita no receptor 1 e guarda só os primeiros 128 bytes de cada pacote (cabeçalhos).

## Os dois cenários

O cenário principal é o **B (Mininet)**; o A serve de controlo.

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

### Cenário B (Mininet)

**Fiabilidade com perdas** (`mn-perdas`, 2+2 receptores, 3 repetições por ponto)

![mn-perdas](resultados/mn-perdas.png)

| Perda no ramo mau | Íntegros | Tempo ramo bom (s) | Tempo ramo mau (s) | Pacotes DATA / mínimo | NACK (total) |
|---|---|---|---|---|---|
| 0 % | 12/12 | 8,3 | 8,3 | 1,00 | 0 |
| 2 % | 12/12 | 8,4 | 10,6 | 1,02 | 6 |
| 5 % | 12/12 | 8,6 | 11,4 | 1,06 | 6 |
| 10 % | 12/12 | 8,9 | 14,5 | 1,12 | 8 |
| 20 % | 12/12 | 9,7 | 16,5 | 1,27 | 10 |
| 30 % | 12/12 | 10,5 | 23,8 | 1,48 | 14 |

O ramo bom nunca perde pacotes, mas demora mais 2,2 s com 30 % de perdas no outro ramo.
A causa está nos `tx.log`: o emissor tem taxa fixa (2 Mbit/s) e intercala as reparações com os
dados novos, por isso o último segmento original sai aos 8,1 s sem perdas e aos 10,1–10,6 s
com 30 %; o ramo bom termina cerca de 0,15 s depois disso.

**Atraso do ramo mau** (`mn-atraso`, 10 % de perdas no ramo mau, 3 repetições por ponto)

![mn-atraso](resultados/mn-atraso.png)

| Atraso da ligação do ramo mau | Íntegros | Tempo ramo bom (s) | Tempo ramo mau (s) | Pacotes DATA / mínimo | NACK (total) |
|---|---|---|---|---|---|
| 10 ms | 12/12 | 9,0 | 13,0 | 1,11 | 7,3 |
| 50 ms | 12/12 | 8,9 | 12,9 | 1,12 | 7,3 |
| 100 ms | 12/12 | 8,9 | 15,4 | 1,11 | 7,7 |
| 200 ms | 12/12 | 8,6 | 19,0 | 1,11 | 5,3 |

O atraso só penaliza o ramo que o tem: o custo em pacotes mantém-se e o ramo bom não é afectado.

As duas campanhas seguintes têm só uma execução por ponto; falta repetir.

**FEC proactivo** (`mn-fec`, 10 % de perdas no ramo mau, 2+2 receptores) — [gráfico](resultados/mn-fec.png)

| Paridade proactiva por bloco | Tempo do ramo mau (s) | Pacotes DATA / mínimo | NACK (total) |
|---|---|---|---|
| 0 | 10,7 | 1,10 | 6 |
| 4 | 10,2 | 1,11 | 5 |
| 8 | 14,9 | 1,14 | 8 |
| 12 | 9,9 | 1,19 | 0 |
| 16 | 10,4 | 1,25 | 0 |

**Supressão de NACK** (`mn-supressao`, 5 % de perdas na ligação partilhada pelo ramo mau) — [gráfico](resultados/mn-supressao.png)

| Receptores no ramo mau | 1 | 2 | 4 | 6 | 8 |
|---|---|---|---|---|---|
| NACK enviados (total) | 5 | 6 | 7 | 7 | 8 |

Os receptores do ramo bom nunca enviaram NACK e terminaram sempre em cerca de 8,6 s.

## Limitações conhecidas

- Nos dois cenários o multicast é inundado ao nível 2 (bridges); não há routers nem encaminhamento multicast (IGMP *snooping*, PIM).
- O Mininet corre dentro de um contentor privilegiado, com *Linux bridges* em vez de Open vSwitch.
- Com `--cc on`, os dados chegam em poucos segundos mas o emissor demora ~1,5 min a terminar a
  fase de *flush* (a taxa cai para ~8 kbit/s). Ainda por explicar.
