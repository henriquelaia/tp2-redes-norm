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
| `docker-compose.yml` | Cenário: 1 emissor + N receptores na mesma rede, em multicast (`224.1.2.3:6003`) |
| `scripts/experiencia.sh` | Corre uma experiência e guarda registos, captura e métricas |
| `scripts/campanha.sh` | Séries de experiências (perdas, FEC, supressão de NACK, congestionamento) + gráficos |
| `scripts/analisar.py`, `graficos.py` | Extraem métricas dos registos e desenham os gráficos (correm dentro do contentor) |
| `resultados/` | Evidências: por experiência, `tx.log`, `rxN.log`, `cap.pcap`, `resumo.json` |
| `poster/` | Póster científico |

## Como correr

Só é preciso **Docker** (Docker Desktop em macOS/Windows; em Windows correr os scripts no WSL ou Git Bash).

```bash
docker compose build                 # ~2 min na primeira vez
scripts/experiencia.sh teste --receptores 3 --perda 10
scripts/campanha.sh perdas           # ou: fec | supressao | cc | todas
docker compose down                  # no fim
```

`scripts/experiencia.sh` sem argumentos mostra todas as opções (perda independente por
receptor, perda comum no emissor, atraso, largura de banda, FEC, backoff, controlo de
congestionamento).

### Ver o tráfego no Wireshark

Abrir `resultados/<experiência>/cap.pcap` e fazer *Decode As…* → UDP porto 6003 → **NORM**.
Na linha de comandos: `tshark -r cap.pcap -d udp.port==6003,norm`.
A captura é feita no receptor 1 e guarda só os primeiros 128 bytes de cada pacote (cabeçalhos).

## Como funciona o cenário

- A perda **independente** por receptor é feita com `iptables` (módulo `statistic`) à entrada
  de cada receptor; a perda **comum**, o atraso e o limite de largura de banda com `tc netem`.
- O ficheiro enviado é aleatório e a recepção é validada por **SHA-256** em cada receptor.
- As métricas vêm do *trace* do próprio `norm` (cada mensagem enviada/recebida fica registada).

## Primeiro resultado (campanha `perdas`, 3 receptores, ficheiro de 2 MB a 2 Mbit/s)

![perdas](resultados/perdas.png)

| Perda por receptor | Íntegros | Tempo (s) | Pacotes DATA / mínimo | NACK (total) |
|---|---|---|---|---|
| 0 % | 3/3 | 8,3 | 1,00 | 0 |
| 2 % | 3/3 | 10,4 | 1,03 | 14 |
| 5 % | 3/3 | 11,5 | 1,07 | 17 |
| 10 % | 3/3 | 11,7 | 1,15 | 20 |
| 20 % | 3/3 | 14,7 | 1,33 | 25 |
| 30 % | 3/3 | 19,5 | 1,57 | 26 |

Uma execução por ponto — falta repetir para ter médias e desvios (ver `docs/PLANO.md`).

## Limitações conhecidas

- Uma rede *bridge* do Docker não tem encaminhamento multicast real (sem IGMP entre routers, sem PIM).
- Com `--cc on`, os dados chegam em poucos segundos mas o emissor demora ~1,5 min a terminar a
  fase de *flush* (a taxa cai para ~8 kbit/s). Ainda por explicar.
