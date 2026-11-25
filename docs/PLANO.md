# Plano de trabalho — TP2 (NORM)

## O que o enunciado pede

1. **Póster científico em PDF**: título e autores; introdução e objectivos; arquitectura,
   mecanismos e mensagens; metodologia; resultados e discussão; conclusões e referências.
   Mais esquemas, gráficos e capturas do que texto.
2. **Componente prática** (a que mais pesa na nota): cenário, testes, evidências
   (capturas, registos, medições) e **interpretação** dos resultados. Pode usar-se uma
   implementação existente, desde que se explique a configuração e o nosso contributo.
3. **Entrega (14 dez):** póster, materiais para reproduzir, instruções e evidências.
4. **Apresentação (16 dez):** póster + demonstração + perguntas a todos.

A confirmar com o docente: o NORM tem de estar registado em nosso nome na aula prática
(dois grupos não podem ter o mesmo) e não pode ter sido o nosso tema no TP1.

## Abordagem

Implementação de referência do NRL (`norm`, RFC 5740) em contentores Docker: 1 emissor e N
receptores em multicast, com perdas, atraso e largura de banda controlados. O nosso
contributo é o cenário reprodutível, a automação das experiências, a extracção de métricas
e a análise. Cada experiência responde a uma pergunta sobre um mecanismo do protocolo.

| # | Mecanismo | Pergunta | Campanha | Estado |
|---|---|---|---|---|
| E1 | Fiabilidade por NACK | O ficheiro chega íntegro com perdas? Quanto custa em tempo e pacotes? | `perdas` | 1.ª execução feita |
| E2 | FEC (Reed-Solomon) | Enviar paridade à partida (`auto`) reduz NACK e tempo? A que custo? | `fec` | script pronto |
| E3 | Supressão de NACK | Os NACK crescem com o n.º de receptores? Efeito do `backoff`? | `supressao` | script pronto |
| E4 | Controlo de congestionamento (NORM-CC) | A taxa adapta-se a um gargalo? | `cc` | script pronto, comportamento do *flush* por explicar |
| E5 | Mensagens | Identificar no Wireshark INFO, DATA, CMD(CC), CMD(FLUSH), NACK, ACK | qualquer `cap.pcap` | por fazer |

## Divisão de tarefas (proposta)

**Henrique Laia — infra-estrutura e fiabilidade (E1, E5)**
- Manter o laboratório (Docker, scripts) e o README de reprodução.
- Campanha `perdas` com repetições; análise da troca de mensagens no Wireshark (diagrama de sequência anotado).
- Póster: *Metodologia* e resultados de E1.

**Alexandre Santos — FEC e escalabilidade (E2, E3)**
- Campanha `fec`: variar `--auto` (e `--paridade`, `--bloco`) com perda fixa.
- Campanha `supressao`: variar receptores e `--backoff`; comparar NACK enviados com o que seria sem supressão (1 por receptor por perda).
- Póster: *Arquitectura e mecanismos* (FEC, temporizadores de NACK) e resultados de E2/E3.

**Daniel Basílio — congestionamento e póster (E4)**
- Campanha `cc`: evolução da taxa (`CMD(CC)` no `tx.log`) com gargalos diferentes; perceber o *flush* lento; se houver tempo, coexistência com um fluxo TCP (`iperf3`).
- Coordenação do póster (modelo, grafismo, coerência) e das referências.
- Póster: *Introdução e objectivos*, *Conclusões e referências* e resultados de E4.

Todos: ler o RFC 5740 (secções 1–2 e 4–5 chegam para começar), correr o laboratório na
própria máquina e saber explicar qualquer parte na apresentação.

## Calendário

| Datas | Marco |
|---|---|
| 25–30 nov | Todos com o laboratório a correr; leitura do RFC; primeira execução de cada campanha |
| 1–6 dez | Experiências finais com 5 repetições por ponto; capturas e gráficos fechados |
| 7–10 dez | Rascunho completo do póster |
| 11–13 dez | Revisão cruzada, ensaio da apresentação e da demonstração |
| **14 dez** | **Entrega** |
| **16 dez** | **Apresentação** |

## Fontes de partida

- RFC 5740 — NORM Transport Protocol; RFC 5401 — Multicast NACK Building Blocks; RFC 5510 — Reed-Solomon FEC
- Código e guia: https://github.com/USNavalResearchLaboratory/norm (`doc/` tem o *NORM User Guide* e o *Developer's Guide*)
- Página do NRL: https://www.nrl.navy.mil/Our-Work/Areas-of-Research/Information-Technology/NCS/NORM/
