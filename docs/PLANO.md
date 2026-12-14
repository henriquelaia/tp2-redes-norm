# Plano de trabalho — TP2 (NORM)

## O que o enunciado pede

1. **Póster científico em PDF**: título e autores; introdução e objetivos; arquitetura,
   mecanismos e mensagens; metodologia; resultados e discussão; conclusões e referências.
   Mais esquemas, gráficos e capturas do que texto.
2. **Componente prática** (a que mais pesa na nota): cenário, testes, evidências
   (capturas, registos, medições) e **interpretação** dos resultados. Pode usar-se uma
   implementação existente, desde que se explique a configuração e o nosso contributo.
3. **Entrega (14 dez):** póster, materiais para reproduzir, instruções e evidências.
4. **Apresentação (16 dez):** póster + demonstração + perguntas a todos.

A confirmar com o docente: o NORM tem de estar registado em nosso nome na aula prática
(dois grupos não podem ter o mesmo) e não pode ter sido o nosso tema no TP1.

## Ponto de situação (13 dez 2026)

- **Henrique:** feito. E1 com 5 repetições e E6 com 10 (`mn-atraso`); laboratório e scripts; no
  póster, Metodologia, Limitações, resultados de E1 e E6, e o grafismo (A0, LaTeX, marca da UBI e do DI).
- **Alexandre:** feito. Campanhas E2 e E3 fechadas com 5 repetições, mais `mn-backoff`; no póster,
  Arquitetura e mecanismos e resultados de E2 e de E3 (juntos ao `main` a 13 dez). O texto dos
  mecanismos já diz que o emissor reenvia originais quando a paridade não chega ou se perde um
  bloco inteiro (RFC 5740, §5.4.2). A legenda da figura da captura (Fig. 6 no póster atual) distingue a
  execução capturada (6 e 184 NACK) da média de 5 repetições (6,4 e 187).
- **Daniel:** feito a 13 dez. E4 com 3 repetições (`mn-cc`), figura da taxa de envio e explicação
  do *flush* (20 `CMD(FLUSH)`, um por 2·GRTT); E5 (mensagens vistas no Wireshark em `mn-cc-2-r1` e
  `mn-perdas-10-r1`); no póster, a Introdução, as Mensagens, a E4, as Conclusões e as Referências.
- **Póster:** completo em `poster/latex/poster.tex`, numa página A0, sem caixas «Por fazer».
  Refeito a 13 dez para se ler impresso em A2 (o enunciado não fixa o tamanho e pede mais
  esquemas e gráficos do que texto): letra maior, menos texto, esquema do ciclo de reparação,
  figuras novas (hoje `scripts/dados_poster.py` e `poster/latex/figuras.tex`) e conclusões em números. Saíram do póster a linha
  do cenário de controlo (Docker) e a tabela dos NACK suprimidos por número de recetores; os
  dados continuam no README e em `resultados/`.
  A versão anterior é a do commit `ed394c0` (PR 6); para voltar a ela basta reverter o PR 7.

### Revisão final (14 dez)

- **E4 refeita.** Na campanha `mn-cc` a fila por omissão (1000 pacotes) era maior do que o ficheiro:
  não havia perdas, o emissor ficava em *slow start* ao dobro da ligação e os «0 NACK» eram obra da
  fila. A figura antiga media o débito à chegada a um recetor, não a taxa de envio. A campanha nova
  `mn-ccfila` usa filas de 50 pacotes e 2 MB; a figura vem do registo do emissor. Quem apresenta a
  E4 tem de saber explicar o *slow start*, a queda depois da primeira perda e porque o *flush* demora
  (20 × 2·GRTT, com GRTT ≥ 1 s à taxa mínima).
- **Póster.** Figuras redesenhadas no próprio LaTeX (`pgfplots`), conclusões em frases, secções 4.1–4.4
  em vez dos códigos E1–E6, letra a 20 pt em A2 (legendas e eixos a 15 pt), siglas definidas, referências citadas no texto e URL do NRL corrigido.
- **Por fazer até dia 16:** ensaiar; imprimir em A2 (o PDF já tem esse tamanho); tirar uma captura
  de ecrã do Wireshark (`resultados/mn-perdas-10-r1/cap.pcap`, trama 220: um NACK entre `DATA`) para
  mostrar na demonstração.
- **Máquinas:** corre em Macs com Apple Silicon. Em Windows com o núcleo 5.15 do WSL2 o cenário B
  não corre (falta `netem`).

### Apresentação (16 dez)

| Quem | Partes |
|---|---|
| Henrique | Laboratório, Metodologia, E1 e E6 |
| Alexandre | Mecanismos (FEC e NACK), E2 e E3 |
| Daniel | Introdução, Mensagens (E5) com a demonstração no Wireshark, E4 e Conclusões |

Todos têm de saber explicar o póster inteiro.

Resultados e gráficos: ver o [README](../README.md#resultados-até-agora).

## Abordagem

Implementação de referência do NRL (`norm`, RFC 5740), em dois cenários:

- **B — topologia (Mininet), o cenário principal:** três switches, um ramo bom e um ramo com perdas e atraso. O docente indicou Mininet ou GNS3 como boa opção; o GNS3 emula routers e não acrescenta nada a um protocolo de transporte.
- **A — rede única (Docker), de controlo:** 1 emissor e N recetores com perdas independentes; serve para confirmar os resultados num caso mais simples.

O nosso contributo é o cenário reprodutível, a automação das experiências, a extração de
métricas e a análise. Cada experiência responde a uma pergunta sobre um mecanismo.

| # | Mecanismo | Pergunta | Como correr | Estado |
|---|---|---|---|---|
| E1 | Fiabilidade por NACK | O ficheiro chega íntegro com perdas? Quanto custa em tempo e pacotes? | `campanha.sh mn-perdas` (e `perdas`) | feito com 5 repetições no Mininet e 3 no cenário A |
| E2 | FEC (Reed-Solomon) | Enviar paridade à partida (`--auto`) reduz NACK e tempo? A que custo? | `campanha.sh mn-fec` | feito com 5 repetições |
| E3 | Supressão de NACK | Os NACK crescem com o n.º de recetores? Efeito do `--backoff`? | `campanha.sh mn-supressao` e `mn-backoff` | feito com 5 repetições |
| E4 | Controlo de congestionamento | A taxa adapta-se a um gargalo? | `campanha.sh mn-ccfila` (e `mn-cc`, fila grande) | feito com 3 repetições |
| E5 | Mensagens | Identificar no Wireshark INFO, DATA, CMD(CC), CMD(FLUSH), NACK, ACK | captura `cap.pcap` aberta no Wireshark | feito (`mn-cc-2-r1` e `mn-perdas-10-r1`) |
| E6 | Recetores heterogéneos | Um ramo mau atrasa os recetores do ramo bom? Quem envia os NACK? | `campanha.sh mn-perdas` e `mn-atraso` | feito com 5 repetições (`mn-atraso` com 10) |

Extensão, se houver tempo: comparar com recetores silenciosos (`-silentReceiver`, só FEC, sem NACK).

## Divisão de tarefas (proposta, enviada ao grupo a 25 nov)

**Henrique Laia — infraestrutura, fiabilidade e topologia (E1, E6)**
- Manter o laboratório (Docker, Mininet, scripts) e o README de reprodução.
- E1 e E6 no Mininet (perda e atraso do ramo mau); subir de 3 para 5 repetições.
- Póster: *Metodologia* (os dois cenários) e resultados de E1/E6. Prepara a demonstração.

**Alexandre Santos — FEC e escalabilidade (E2, E3)**
- E2: variar `--auto` (e `--paridade`, `--bloco`) com perda fixa.
- E3: variar recetores e `--backoff`; comparar os NACK enviados com o que seria sem supressão.
- Póster: *Mecanismos* (FEC, temporizadores e supressão de NACK) e resultados de E2/E3.

**Daniel Basílio — congestionamento, mensagens e póster (E4, E5)**
- E4: evolução da taxa (`CMD(CC)` no `tx.log`) com gargalos diferentes; explicar o *flush* lento.
- E5: diagrama de sequência anotado a partir de uma captura no Wireshark.
- Coordenação do póster (modelo, grafismo, coerência) e das referências.
- Póster: *Introdução e objetivos*, *Mensagens*, *Conclusões e referências* e resultados de E4.

Todos: ler o RFC 5740 (secções 1–2 e 4–5 chegam para começar), correr o laboratório na
própria máquina e saber explicar qualquer parte na apresentação.

### Porque está dividido assim

- Cada um tem duas experiências e uma parte do póster ligada a elas, para ninguém escrever sobre o que não mediu.
- O Henrique fica com menos escrita porque já fez a infraestrutura e fica com a sua manutenção.
- O risco maior é a E4 (comportamento por explicar); se até 3 dez não estiver esclarecida, fica no póster como limitação.

## Calendário

| Datas | Marco |
|---|---|
| 25–30 nov | Todos com o laboratório a correr; leitura do RFC; primeira execução de cada experiência |
| 1–6 dez | Experiências finais no Mininet com 5 repetições por ponto (`REP=5`); capturas e gráficos fechados |
| 7–10 dez | Rascunho completo do póster |
| 11–13 dez | Revisão cruzada; ensaio da apresentação e da demonstração |
| **14 dez** | **Entrega** |
| **16 dez** | **Apresentação** |

## Demonstração no dia 16

Ao vivo, cenário B (Daniel): `scripts/mininet.sh demo --perda-mau 10` (cerca de 30 s) e abrir a
captura no Wireshark. Plano B, se o portátil falhar: as evidências já guardadas em `resultados/`.

## Por decidir ou confirmar

- Com o docente: registo do tema e tamanho de impressão do póster (o enunciado só pede «póster
  científico em PDF»; o do TP1 foi impresso em A2).
- Testar o laboratório num dos outros portáteis antes de 30 nov (até agora só correu num Mac com Apple Silicon).

## Fontes de partida

- RFC 5740 — NORM Transport Protocol; RFC 5401 — Multicast NACK Building Blocks; RFC 5510 — Reed-Solomon FEC
- Código e guia: https://github.com/USNavalResearchLaboratory/norm (`doc/` tem o *NORM User Guide* e o *Developer's Guide*)
- Página do NRL: https://www.nrl.navy.mil/Our-Work/Areas-of-Research/Information-Technology/NCS/NORM/
