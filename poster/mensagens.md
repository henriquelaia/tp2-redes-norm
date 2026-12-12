# Póster — Mensagens (E5)

*Rascunho. Fonte: `resultados/mn-perdas-10-r1/cap.pcap` (2 MB, 10 % de perdas no ramo mau, captura
em rx4), analisada com o dissector NORM do Wireshark. Tabela em `resultados/mensagens.csv`.*

---

## As mensagens do NORM numa transferência real

![mensagens](../resultados/mensagens.png)

| Mensagem | Quem envia | Pacotes | Para que serve |
|---|---|---|---|
| `CMD(CC)` | emissor | 5 | Anuncia a taxa e o GRTT; pede resposta para medir o RTT |
| `INFO` | emissor | 1 | Nome do ficheiro (`dados.bin`) e parâmetros da FEC |
| `DATA` original | emissor | 1744 | Segmentos do ficheiro (chegaram 1744 de 1954: 10,7 % perdidos) |
| `DATA` de reparação | emissor | 210 | Segmentos de paridade Reed–Solomon, pedidos por NACK |
| `NACK` | receptores | 8 | Pede os segmentos em falta, em multicast |
| `ACK(CC)` | receptores | 7 | Resposta ao `CMD(CC)`: RTT, perda e taxa medidos |
| `CMD(FLUSH)` | emissor | 24 | Fim dos dados; aponta o último segmento enviado |

Todas as mensagens vão em UDP para o grupo `224.1.2.3:6003`, incluindo as dos receptores.

## O que a captura mostra

1. **Arranque sem ligação.** Não há *handshake*: o emissor envia um `CMD(CC)`, um `INFO` e começa
   logo os `DATA`. Um receptor pode juntar-se a meio.
2. **Ciclo de reparação.** Os receptores só falam quando lhes falta algo. Cada ciclo é
   NACK → pausa nos dados originais → rajada de paridade → dados originais de novo. Os 8 NACK
   vieram alternadamente de rx3 e rx4: o outro foi suprimido.
3. **O emissor não responde logo.** O primeiro NACK chega ao emissor aos 1,12 s e a reparação só
   sai aos 2,36 s: o emissor espera cerca de (K + 1) · GRTT para juntar os pedidos de todos os
   receptores numa só resposta.
4. **Reparar é enviar paridade.** Os 210 `DATA` de reparação têm a *Repair Flag* activa e símbolos
   com índice ≥ 63, ou seja, paridade. Nesta transferência não foi reenviado nenhum original: o NORM só o faz quando a
   paridade do bloco não chega (RFC 5740, §5.4.2).
5. **O FLUSH detecta perdas na cauda.** Depois do último `DATA`, o emissor repete `CMD(FLUSH)` a
   cada 2 · GRTT (≈ 0,34 s). Dois NACK (aos 10,5 e 12,3 s) só existem porque o FLUSH revelou ao
   receptor que lhe faltava o fim do último bloco.
6. **O GRTT aprende-se.** O emissor anuncia 0,266 s no início e 0,168 s no fim, à medida que os
   `ACK(CC)` lhe dão o RTT real (≈ 0,11 s no ramo mau).

## Como ver no Wireshark

Abrir o `cap.pcap`, *Decode As…* → UDP porto 6003 → **NORM**. Filtros úteis:

| Filtro | Mostra |
|---|---|
| `norm.type == 4` | NACK |
| `norm.type == 2 && norm.flag.repair == 1` | DATA de reparação |
| `norm.type == 3 && norm.flavor == 1` | CMD(FLUSH) |
| `norm.type == 5` | ACK |

Figura e tabela: `python3 scripts/figura_mensagens.py <experiência> <saída.png>` (dentro do contentor).

## Limitações

- A captura guarda só os primeiros 128 bytes de cada pacote (cabeçalhos).
- O dissector do Wireshark não descodifica o identificador FEC do Reed–Solomon (bloco e símbolo):
  esses valores vêm do *trace* do `norm` (`tx.log`).
- Captura num só ponto (rx4): não vê os pacotes que se perderam antes de lá chegar.
