# TP2 de Redes — NORM (NACK-Oriented Reliable Multicast)

Investigação e demonstração experimental do protocolo **NORM** (RFC 5740).
Grupo: Henrique Laia, Alexandre Santos, Daniel Basílio.

- **Entrega:** 14 de dezembro de 2026 (póster em PDF + materiais + instruções + evidências)
- **Apresentação:** 16 de dezembro de 2026
- Enunciado: [`docs/Enunciado_TP2.pdf`](docs/Enunciado_TP2.pdf) · Plano e divisão de tarefas: [`docs/PLANO.md`](docs/PLANO.md)

## Estado

Laboratório a funcionar. Feitas com 5 repetições no Mininet: fiabilidade com perdas, receptores
em condições diferentes, FEC, supressão de NACK e factor de backoff. Feita a
análise das mensagens numa captura, comparação entre FEC e reenvio de originais, e controlo de
congestionamento (com filas longas e curtas). Póster A0 em LaTeX em [`poster/latex/`](poster/latex/).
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
| `scripts/figura_supressao.py`, `figura_mensagens.py` | Figuras feitas a partir das capturas (NACK por receptor; mensagens ao longo do tempo) |
| `resultados/` | Evidências: por experiência, `tx.log`, `rxN.log`, `cap.pcap`, `resumo.json` |
| `scripts/fec_vs_retx.py`, `figura_fec_retx.py` | Por bloco, quantos segmentos custaria reparar reenviando originais e com paridade |
| `scripts/figura_cc.py` | E4: taxa de envio com NORM-CC e duração da fase de *flush* |
| `scripts/figuras_poster.sh` | Gera as figuras com letra maior para o póster, em `resultados/poster/` |
| `poster/` | Póster científico: rascunhos das secções e o póster final em `poster/latex/` |
| `docs/GUIA-E2-E3.md` | Guia de estudo da FEC e da supressão de NACK |

## Como correr

Só é preciso **Docker** (Docker Desktop em macOS/Windows; em Windows correr os scripts no Git Bash ou no WSL).

```bash
docker compose build                           # ~2 min na primeira vez
scripts/mininet.sh teste --perda-mau 10        # uma experiência no Mininet
REP=5 scripts/campanha.sh mn-fec               # ou: mn-perdas | mn-supressao | mn-backoff | mn-atraso | mn-cc | mn-todas
scripts/experiencia.sh teste2 --perda 10       # uma experiência na rede única (Docker)
REP=3 scripts/campanha.sh perdas               # ou: fec | supressao | cc | todas
```

`scripts/experiencia.sh` sem argumentos e `scripts/mininet.sh x --help` mostram as opções.

**Windows.** As perdas, o atraso e a largura de banda são emulados com `tc` (`htb` e `netem`), que
têm de existir no núcleo Linux usado pelo Docker. O núcleo 5.15 do WSL2 não os tem: nesse caso o
`scripts/mininet.sh` pára com uma mensagem de erro, em vez de correr sem perdas. Testado em macOS
(Apple Silicon); em Windows os scripts arrancam, mas o cenário B precisa de um núcleo com `netem`.

### Gerar o póster

```bash
scripts/figuras_poster.sh        # figuras do póster (Docker), em resultados/poster/
poster/latex/construir.sh        # compila poster/latex/poster.pdf (precisa do tectonic)
```

O póster é A0 vertical (841 × 1189 mm), como o regulamento dos pósteres da UBI.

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

Em todas as experiências a reparação foi feita só com segmentos de paridade (FEC): a paridade disponível por bloco (32) chegou sempre, por isso não foi preciso reenviar originais. O NORM pode reenviá-los (RFC 5740, §5.4.2), mas só depois de esgotar a paridade ou quando se perde um bloco inteiro.

### Cenário B (Mininet)

**Fiabilidade com perdas** (`mn-perdas`, 2+2 receptores, 5 repetições por ponto)

![mn-perdas](resultados/mn-perdas.png)

| Perda no ramo mau | Íntegros | Tempo ramo bom (s) | Tempo ramo mau (s) | Pacotes DATA / mínimo | NACK (total) |
|---|---|---|---|---|---|
| 0 % | 20/20 | 8,3 | 8,3 | 1,00 | 0 |
| 2 % | 20/20 | 8,4 | 10,6 | 1,02 | 6,0 |
| 5 % | 20/20 | 8,6 | 11,7 | 1,05 | 6,4 |
| 10 % | 20/20 | 8,9 | 13,9 | 1,11 | 7,6 |
| 20 % | 20/20 | 9,7 | 16,8 | 1,27 | 10,0 |
| 30 % | 20/20 | 10,5 | 22,1 | 1,47 | 13,2 |

O ramo bom nunca perde pacotes, mas demora mais 2,2 s com 30 % de perdas no outro ramo.
A causa está nos `tx.log`: o emissor tem taxa fixa (2 Mbit/s) e intercala as reparações com os
dados novos, por isso o último segmento original sai aos 8,1 s sem perdas e muito mais tarde
com 30 %; o ramo bom termina cerca de 0,15 s depois disso (entre 10,1 e 10,9 s nas 5 repetições).

**Atraso do ramo mau** (`mn-atraso`, 10 % de perdas no ramo mau, 10 repetições por ponto)

![mn-atraso](resultados/mn-atraso.png)

| Atraso da ligação do ramo mau | Íntegros | Tempo ramo bom (s) | Tempo ramo mau (s) | Pacotes DATA / mínimo | NACK (total) |
|---|---|---|---|---|---|
| 10 ms | 40/40 | 8,9 | 13,0 | 1,11 | 7,6 |
| 50 ms | 40/40 | 8,9 | 13,2 | 1,12 | 7,4 |
| 100 ms | 40/40 | 8,9 | 13,4 | 1,11 | 6,8 |
| 200 ms | 40/40 | 8,6 | 19,5 | 1,11 | 5,1 |

O atraso só penaliza o ramo que o tem: o custo em pacotes mantém-se e o ramo bom não é afectado.

**FEC proactivo** (`mn-fec`, 10 % de perdas no ramo mau, 2+2 receptores, 5 repetições por ponto)

![mn-fec](resultados/mn-fec.png)

| Paridade proactiva por bloco | Tempo ramo bom (s) | Tempo ramo mau (s) | Pacotes DATA / mínimo | NACK (total) |
|---|---|---|---|---|
| 0 | 8,9 | 13,4 | 1,11 | 7,6 |
| 4 | 9,1 | 12,2 | 1,12 | 6,8 |
| 8 | 9,3 | 11,3 | 1,14 | 5,6 |
| 12 | 9,8 | 9,9 | 1,19 | 1,0 |
| 16 | 10,3 | 10,4 | 1,25 | 0 |

Mais paridade à partida dá menos NACK e um ramo mau mais rápido, mas todos pagam os pacotes a mais.

**Supressão de NACK** (`mn-supressao`, 5 % de perdas na ligação partilhada pelo ramo mau, 5 repetições por ponto)

![mn-supressao](resultados/mn-supressao.png)

| Receptores no ramo mau | 1 | 2 | 4 | 6 | 8 |
|---|---|---|---|---|---|
| NACK enviados | 5,8 | 6,0 | 6,2 | 7,4 | 7,0 |
| NACK suprimidos | 0 | 5,6 | 18,6 | 33,4 | 47,4 |

**Factor de backoff** (`mn-backoff`, 8+8 receptores, 5 % de perdas, 5 repetições por ponto)

![mn-backoff](resultados/mn-backoff.png)

| Factor de backoff | 0 | 1 | 2 | 4 | 8 |
|---|---|---|---|---|---|
| NACK enviados | 187,2 | 14,4 | 10,2 | 6,4 | 4,4 |
| Tempo ramo mau (s) | 9,5 | 9,8 | 10,2 | 11,1 | 14,6 |

Sem backoff não há supressão: todos os receptores pedem ao mesmo tempo
([figura feita a partir das capturas](resultados/supressao-captura.png)).
Análise completa em [`poster/mecanismos-fec-nack.md`](poster/mecanismos-fec-nack.md).

**Mensagens** (captura de `mn-perdas-10-r1`)

![mensagens](resultados/mensagens.png)

Cada ciclo de reparação vê-se na captura: NACK, pausa nos dados originais, rajada de paridade.
Análise em [`poster/mensagens.md`](poster/mensagens.md).

**Paridade contra reenvio de originais** (`scripts/fec_vs_retx.py`, a partir das campanhas `perdas` e `mn-perdas`)

![fec-vs-retx](resultados/fec-vs-retx.png)

Para cada bloco conta-se, por receptor, quantos originais se perderam. Reenviar originais em
multicast custa a **união** dessas perdas; com paridade basta o **máximo** (qualquer segmento de
paridade substitui qualquer original). Com perdas independentes (cenário A) a paridade precisa de
quase metade: com 10 % de perdas, 260 segmentos contra 526. Com perdas partilhadas (cenário B) os
receptores perdem os mesmos pacotes e as duas estratégias custam o mesmo.

**Controlo de congestionamento** (`mn-cc`, 5 repetições, e `mn-cc-fila`, 3 repetições; 1 MB, sem perdas configuradas)

![cc-filas](resultados/cc-filas.png)

| Ligações | Íntegros | Último receptor, fila 1000 (s) | Emissor termina, fila 1000 (s) | Último receptor, fila 20 (s) | Emissor termina, fila 20 (s) |
|---|---|---|---|---|---|
| 0,5 Mbit/s | 20/20 · 12/12 | 20,7 | 180–192 | 22,5 | 59–61 |
| 1 Mbit/s | 20/20 · 12/12 | 12,5 | 89–98 | 13,1 | 47–51 |
| 2 Mbit/s | 20/20 · 12/12 | 9,1 | 52–57 | 9,4 | 43–45 |

Com a fila de 1000 pacotes o ficheiro inteiro cabe na fila: não há perdas, os receptores anunciam
o dobro da taxa que recebem (arranque lento) e o emissor envia a cerca do dobro da capacidade.
Com 20 pacotes há perdas (≈0,2 %) e a taxa segue a capacidade da ligação.

## Limitações conhecidas

- Nos dois cenários o multicast é inundado ao nível 2 (bridges); não há routers nem encaminhamento multicast (IGMP *snooping*, PIM).
- O Mininet corre dentro de um contentor privilegiado, com *Linux bridges* em vez de Open vSwitch.
- As perdas e o atraso de uma ligação aplicam-se nos dois sentidos: os NACK também se perdem.
- As perdas são independentes por pacote; não se testaram perdas em rajada.
- Entre 10 e 100 ms de atraso as diferenças ficam dentro da variação entre repetições
  (11,0–17,6 s no ramo mau, 10 repetições), porque o GRTT anunciado pelo emissor (0,17–0,23 s) é maior do que
  o RTT real e é ele que fixa o backoff dos NACK. Só com 200 ms o ramo mau fica claramente mais lento.
- Com `--cc on` e filas de 1000 pacotes, o ficheiro de 1 MB (977 segmentos) cabe inteiro na fila:
  nunca há perdas, e o NORM-CC fica no arranque lento, em que cada receptor anuncia o dobro da taxa
  que recebe (RFC 5740, §5.5.2.3). O emissor envia a cerca do dobro da capacidade e o excesso espera
  na fila. Com filas de 20 pacotes (`mn-cc-fila`) já há perdas e a taxa segue a capacidade.
- Com `--cc on`, depois dos dados a taxa recebida cai para zero e o emissor desce ao mínimo
  (≈1,3 kbit/s; `rate>` no *trace* está em kbit/s). O GRTT anunciado passa a ser o tempo de enviar
  um pacote a essa taxa e os 20 `CMD(FLUSH)`, espaçados de 2·GRTT, demoram minutos: o emissor
  termina 180–192 s depois do primeiro DATA a 0,5 Mbit/s, 89–98 s a 1 Mbit/s e 52–57 s a 2 Mbit/s
  (5 repetições), quando os receptores já tinham o ficheiro aos 20, 13 e 9 s.
