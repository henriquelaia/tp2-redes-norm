# Evidências

Cada pasta é uma execução: `<campanha>-<valor>-r<repetição>`. Por exemplo, `mn-perdas-10-r3` é a
terceira repetição da campanha de perdas com 10 % de perda no ramo mau. São 181 execuções: 163 no
Mininet (prefixo `mn-`) e 18 na rede Docker única.

| Campanha | Parâmetro que varia | Valores | Repetições | No póster |
|---|---|---|---|---|
| `mn-perdas` | perda no ramo mau (%) | 0, 2, 5, 10, 20, 30 | 5 | 4.1, Fig. 3a e Fig. 7 |
| `mn-atraso` | atraso por sentido no ramo mau (ms) | 10, 50, 100, 200 | 10 | 4.1, Fig. 3b |
| `mn-supressao` | recetores no ramo mau | 1, 2, 4, 6, 8 | 5 | 4.2 |
| `mn-backoff` | fator de espera K | 0, 1, 2, 4, 8 | 5 | 4.2, Fig. 4 e Tabela 1 |
| `mn-fec` | paridade proativa por bloco | 0, 4, 8, 12, 16 | 5 | 4.3, Fig. 5 |
| `mn-ccfila` | largura de banda (Mbit/s), filas de 50 pacotes | 0,5, 1, 2 | 3 | 4.4, Fig. 6 |
| `mn-cc` | largura de banda (Mbit/s), fila de 1000 pacotes | 0,5, 1, 2 | 3 | 4.4 (texto) |
| `perdas` | perda (%), rede Docker única | 0, 2, 5, 10, 20, 30 | 3 | só nos totais |

## O que há em cada pasta

| Ficheiro | Conteúdo |
|---|---|
| `parametros.txt` | Os parâmetros com que a execução correu |
| `tx.log` | Registo do emissor (`norm`), com uma linha por mensagem enviada ou recebida |
| `rxN.log` | Registo do recetor N |
| `cap.pcap` | Captura `tcpdump` (primeiros 128 bytes de cada pacote). No Mininet é feita no último recetor do ramo mau |
| `integridade.txt` | SHA-256 do ficheiro no emissor e em cada recetor |
| `resumo.json` | Métricas extraídas por `scripts/analisar.py` |

Para ver uma captura no Wireshark: abrir o `cap.pcap`, *Decode As…* → UDP porto 6003 → **NORM**.

## Ficheiros soltos

- `<campanha>.csv` e `<campanha>.png`: tabela e gráfico de cada campanha, gerados por `scripts/campanha.sh`.
- `fec-vs-retx.*` e `supressao-*.png`: figuras de apoio usadas na primeira versão do póster.
- `poster/`: figuras em PNG da primeira versão do póster. As do póster atual são desenhadas pelo
  LaTeX a partir de `poster/latex/dados/`.
