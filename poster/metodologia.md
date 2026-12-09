# Póster — Metodologia e resultados de E1/E6

*Rascunho do Henrique. Os números de E1/E6 vêm de `resultados/mn-perdas.csv` e `mn-atraso.csv`.*

---

## Metodologia

**O que se testou.** A implementação de referência do NORM (`norm`, do Naval Research
Laboratory, RFC 5740), compilada a partir do código-fonte num commit fixo (`ddad2f1`).
Não se alterou o protocolo: o nosso contributo é o cenário reprodutível, a automação das
experiências, a extracção de métricas dos registos e a análise.

**Cenário principal (Mininet).** Um emissor envia um ficheiro em multicast (`224.1.2.3:6003`)
a receptores colocados em dois ramos de qualidade diferente:

```
                  +-- s2 --+-- rx1
emissor --- s1 ---|        +-- rx2      ramo bom  (5 ms, sem perdas)
                  +-- s3 --+-- rx3
                           +-- rx4      ramo mau  (50 ms, perdas na ligação s1–s3)
```

| Elemento | Valor |
|---|---|
| Ligações | 10 Mbit/s (`tc htb`), atraso e perda com `tc netem` |
| Perdas | aleatórias e independentes por pacote, na ligação s1–s3, **nos dois sentidos** |
| Ficheiro | 2 MB de conteúdo aleatório = 1954 segmentos de 1024 B |
| Emissor | taxa fixa de 2 Mbit/s (controlo de congestionamento desligado, excepto em E4) |
| FEC | Reed–Solomon, blocos de 64 segmentos + até 32 de paridade |
| NACK | multicast, factor de backoff 4 |
| Repetições | 5 por ponto; os gráficos mostram a média e o mínimo–máximo |

As perdas estão numa ligação **partilhada** por todos os receptores do ramo mau, que por isso
perdem os mesmos pacotes. Como o atraso e a perda se aplicam em cada sentido, o RTT do ramo
mau é de cerca de 100 ms e os NACK também se perdem no caminho para o emissor.

**Cenário de controlo (Docker).** Emissor e N receptores numa só rede, cada receptor com perdas
**independentes** (`iptables`, módulo `statistic`). Serve para confirmar os resultados quando
cada receptor perde pacotes diferentes.

**O que se mede e como.**

| Medida | Origem |
|---|---|
| Integridade | SHA-256 do ficheiro recebido em cada receptor, comparado com o do emissor |
| Tempo de entrega | do primeiro DATA enviado até `completed rx object` no registo do receptor |
| Custo em pacotes | DATA enviados ÷ segmentos do ficheiro (1,00 = nada a mais) |
| NACK enviados e suprimidos | *trace* e relatórios do próprio `norm` em cada receptor |
| Mensagens | captura `tcpdump` num receptor do ramo mau, analisada no Wireshark |

Todos os nós correm na mesma máquina e partilham o relógio, por isso os tempos do emissor e
dos receptores são directamente comparáveis.

**Reprodução.** Só é preciso o Docker: `scripts/campanha.sh mn-perdas` (ou `mn-fec`,
`mn-supressao`, `mn-backoff`, `mn-atraso`, `mn-cc`) corre a série e gera a tabela e o gráfico.
Cada execução guarda os registos, a captura e um resumo em `resultados/<experiência>/`.

**Limitações do cenário.**

- O multicast é inundado ao nível 2 (bridges); não há routers nem encaminhamento multicast (IGMP, PIM).
- As perdas são independentes por pacote; não se testaram perdas em rajada.
- Grupos pequenos (até 16 receptores) e um só emissor a enviar um ficheiro.
- Mininet num contentor, com *Linux bridges*: os tempos absolutos dependem da máquina.
