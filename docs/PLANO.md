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

## Ponto de situação (9 dez 2026)

- **Henrique:** E1 e E6 feitas com 5 repetições (repetições 4 e 5 corridas a 12 dez num Mac M5); rascunho da Metodologia em `poster/metodologia.md`. Demonstração testada a 12 dez (4/4 íntegros).
- **Alexandre:** E2 e E3 fechadas com 5 repetições, mais a campanha `mn-backoff`; secção Mecanismos em `poster/mecanismos-fec-nack.md`.
- **Daniel:** E4 por correr no Mininet, com o *flush* lento por explicar. Faltam a Introdução, as Conclusões e as referências.
- **E5:** feita a partir de uma captura existente (`poster/mensagens.md`, `resultados/mensagens.png`).
- **Póster:** há rascunhos de três secções em `poster/`; falta montar o PDF.
- **Máquinas:** corre em Macs com Apple Silicon. Em Windows com o núcleo 5.15 do WSL2 o cenário B não corre (falta `netem`).

Resultados e gráficos: ver o [README](../README.md#resultados-até-agora).

## Abordagem

Implementação de referência do NRL (`norm`, RFC 5740), em dois cenários:

- **B — topologia (Mininet), o cenário principal:** três switches, um ramo bom e um ramo com perdas e atraso. O docente indicou Mininet ou GNS3 como boa opção; o GNS3 emula routers e não acrescenta nada a um protocolo de transporte.
- **A — rede única (Docker), de controlo:** 1 emissor e N receptores com perdas independentes; serve para confirmar os resultados num caso mais simples.

O nosso contributo é o cenário reprodutível, a automação das experiências, a extracção de
métricas e a análise. Cada experiência responde a uma pergunta sobre um mecanismo.

| # | Mecanismo | Pergunta | Como correr | Estado |
|---|---|---|---|---|
| E1 | Fiabilidade por NACK | O ficheiro chega íntegro com perdas? Quanto custa em tempo e pacotes? | `campanha.sh mn-perdas` (e `perdas`) | feito com 5 repetições no Mininet e 3 no cenário A |
| E2 | FEC (Reed-Solomon) | Enviar paridade à partida (`--auto`) reduz NACK e tempo? A que custo? | `campanha.sh mn-fec` | feito com 5 repetições |
| E3 | Supressão de NACK | Os NACK crescem com o n.º de receptores? Efeito do `--backoff`? | `campanha.sh mn-supressao` e `mn-backoff` | feito com 5 repetições |
| E4 | Controlo de congestionamento | A taxa adapta-se a um gargalo? | `campanha.sh mn-cc`, `mn-cc-fila` | feito com 5 repetições (fila longa) e 3 (fila curta); *flush* lento explicado |
| E5 | Mensagens | Identificar no Wireshark INFO, DATA, CMD(CC), CMD(FLUSH), NACK, ACK | `figura_mensagens.py` sobre um `cap.pcap` | feito |
| E6 | Receptores heterogéneos | Um ramo mau atrasa os receptores do ramo bom? Quem envia os NACK? | `campanha.sh mn-perdas` e `mn-atraso` | feito com 5 repetições |

Extensão, se houver tempo: comparar com receptores silenciosos (`-silentReceiver`, só FEC, sem NACK).

## Divisão de tarefas (proposta, enviada ao grupo a 25 nov)

**Henrique Laia — infra-estrutura, fiabilidade e topologia (E1, E6)**
- Manter o laboratório (Docker, Mininet, scripts) e o README de reprodução.
- E1 e E6 no Mininet (perda e atraso do ramo mau); subir de 3 para 5 repetições.
- Póster: *Metodologia* (os dois cenários) e resultados de E1/E6. Prepara a demonstração.

**Alexandre Santos — FEC e escalabilidade (E2, E3)**
- E2: variar `--auto` (e `--paridade`, `--bloco`) com perda fixa.
- E3: variar receptores e `--backoff`; comparar os NACK enviados com o que seria sem supressão.
- Póster: *Mecanismos* (FEC, temporizadores e supressão de NACK) e resultados de E2/E3.

**Daniel Basílio — congestionamento, mensagens e póster (E4, E5)**
- E4: evolução da taxa (`CMD(CC)` no `tx.log`) com gargalos diferentes; explicar o *flush* lento.
- E5: diagrama de sequência anotado a partir de uma captura no Wireshark.
- Coordenação do póster (modelo, grafismo, coerência) e das referências.
- Póster: *Introdução e objectivos*, *Mensagens*, *Conclusões e referências* e resultados de E4.

Todos: ler o RFC 5740 (secções 1–2 e 4–5 chegam para começar), correr o laboratório na
própria máquina e saber explicar qualquer parte na apresentação.

### Porque está dividido assim

- Cada um tem duas experiências e uma parte do póster ligada a elas, para ninguém escrever sobre o que não mediu.
- O Henrique fica com menos escrita porque já fez a infra-estrutura e fica com a sua manutenção.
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

Ao vivo, cenário B: `scripts/mininet.sh demo --perda-mau 10` (cerca de 30 s) e abrir a
captura no Wireshark. Plano B, se o portátil falhar: as evidências já guardadas em `resultados/`.

## Por decidir ou confirmar

- Com o docente: registo do tema. O formato do póster (científico) será indicado por ele mais tarde.
- Testar o laboratório num dos outros portáteis antes de 30 nov (até agora só correu num Mac com Apple Silicon).

## Fontes de partida

- RFC 5740 — NORM Transport Protocol; RFC 5401 — Multicast NACK Building Blocks; RFC 5510 — Reed-Solomon FEC
- Código e guia: https://github.com/USNavalResearchLaboratory/norm (`doc/` tem o *NORM User Guide* e o *Developer's Guide*)
- Página do NRL: https://www.nrl.navy.mil/Our-Work/Areas-of-Research/Information-Technology/NCS/NORM/
