# Póster — Mecanismos (FEC e NACK) e resultados de E2/E3

*Rascunho do Alexandre. Números provisórios (1 execução por ponto); actualizar com `REP=5`.*

---

## Mecanismos: como o NORM recupera perdas sem sobrecarregar o emissor

O NORM (RFC 5740) é fiável **por NACK**: os receptores ficam calados enquanto recebem tudo e
só falam quando lhes falta alguma coisa. Dois mecanismos evitam que isto escale mal com o
número de receptores.

### 1. Reparação por FEC (Reed–Solomon, RFC 5510)

- O ficheiro é dividido em **blocos de k = 64 segmentos** (1024 B cada). Para cada bloco o
  emissor pode gerar até **32 segmentos de paridade** (código Reed–Solomon sobre GF(2⁸)).
- Qualquer conjunto de **k segmentos quaisquer** (originais ou paridade) reconstrói o bloco.
  Por isso **um segmento de paridade repara uma perda diferente em cada receptor**: se rx3
  perdeu o segmento 5 e rx4 o 17, basta enviar 1 de paridade para os dois.
- **Reactivo:** o receptor indica no NACK os segmentos em falta; o emissor responde com o
  mesmo número de segmentos de paridade ainda não enviados, em vez de reenviar os originais. (Em todas as nossas experiências:
  0 retransmissões de originais.)
- **Proactivo (`auto` = a):** o emissor junta logo *a* segmentos de paridade a cada bloco.
  Um receptor que perca ≤ a segmentos num bloco nem precisa de NACK. Troca largura de
  banda (sempre gasta) por menos NACK e menos espera.

### 2. Supressão de NACK por temporizadores aleatórios (RFC 5401, RFC 5740 §5.3)

- Quando detecta uma falta, o receptor **não envia logo**: espera um tempo aleatório
  com distribuição exponencial truncada em **T_max = k · GRTT**
  (k = *backoff factor*, por omissão 4; GRTT = estimativa do RTT do grupo mais lento,
  anunciada pelo emissor).
- O NACK é enviado em **multicast**: os outros receptores ouvem-no. Se um receptor ouve um
  NACK que já cobre o que lhe falta, **cancela o seu** — é suprimido. (Se os NACK forem
  unicast, o emissor anuncia-os com NORM_CMD(REPAIR_ADV) e o efeito é o mesmo.)
- A distribuição exponencial faz com que, em média, só um ou poucos receptores disparem
  antes dos outros, mesmo com grupos grandes.
- Custo: o atraso até à reparação cresce com k · GRTT. Com k = 0 não há espera e,
  portanto, quase não há supressão.

*Figura sugerida:* esquema temporal com 3 receptores atrás da mesma ligação: os três detectam
a falta, rx3 sorteia o tempo mais curto e envia NACK, rx4/rx5 ouvem-no e calam-se; o emissor
envia 1 segmento de paridade que serve aos três.

---

## Resultados

**Cenário:** Mininet, emissor → s1 → {ramo bom (5 ms, 0 %), ramo mau (50 ms, perdas na
ligação partilhada s1–s3)}; ficheiro de 2 MB a 2 Mbit/s; integridade por SHA-256.

### E2 — FEC proactivo (10 % de perdas no ramo mau, 2 + 2 receptores)

| Paridade proactiva por bloco (a) | 0 | 4 | 8 | 12 | 16 |
|---|---|---|---|---|---|
| NACK enviados | 6 | 5 | 8 | 0 | 0 |
| Tempo do ramo mau (s) | 10,7 | 10,2 | 14,9 | 9,9 | 10,4 |
| Pacotes DATA / mínimo | 1,10 | 1,11 | 1,14 | 1,19 | 1,25 |

- Com a ≥ 12 os NACK desaparecem, mas o tráfego extra passa a ser **fixo** e cresce
  linearmente com a (+25 % com a = 16), mesmo para o ramo bom, que não precisava dele.
- **Modelo simples:** com perda p = 10 % independente, um bloco de 64 + a segmentos dispensa
  NACK se perder ≤ a. P = 0,18 (a = 4); 0,71 (a = 8); 0,96 (a = 12); 0,998 (a = 16).
  Com 31 blocos, a probabilidade de *nenhum* NACK no ficheiro é 0,30 com a = 12 e 0,94 com
  a = 16 — os 0 NACK com a = 12 numa só execução foram em parte sorte (→ repetições).
- O ponto a = 8 (14,9 s, 8 NACK) é pior que sem FEC: com 1 execução não se distingue de
  variação aleatória. *A confirmar com 5 repetições.*
- **Leitura:** o FEC proactivo compensa quando há muitos receptores com perdas ou RTT alto
  (cada NACK custa ≥ 1 RTT + backoff); com perdas raras é largura de banda desperdiçada.
  O FEC reactivo do NORM já é eficiente: só 1,10× sem paridade proactiva.

### E3 — Supressão de NACK (5 % de perdas na ligação partilhada pelo ramo mau)

| Receptores no ramo mau | 1 | 2 | 4 | 6 | 8 |
|---|---|---|---|---|---|
| NACK enviados | 5 | 6 | 7 | 7 | 8 |
| NACK suprimidos | 0 | 6 | 17 | 35 | 48 |
| Sem supressão (enviados + suprimidos) | 5 | 12 | 24 | 42 | 56 |
| Redução | — | 50 % | 71 % | 83 % | 86 % |

![E3](../resultados/mn-supressao.png)

- Os números de "suprimidos" vêm do relatório de cada receptor (`nacks>… suppressed>…`).
  Com 8 receptores: cada um teve 7 ocasiões para enviar NACK (8 × 7 = 56); só 8 NACK
  saíram, os outros 48 foram cancelados por terem ouvido o NACK de outro.
- Os NACK enviados crescem de forma quase **constante** (5 → 8) com 8× mais receptores,
  enquanto sem supressão cresceriam **linearmente**. É isto que deixa o NORM escalar.
- Os receptores do ramo bom não enviaram nenhum NACK e terminaram sempre em ≈ 8,6 s.
- *Por correr:* `campanha.sh mn-backoff` (k = 0, 1, 2, 4, 8 com 8 + 8 receptores) para
  mostrar a troca: k pequeno → mais NACK mas reparação mais rápida; k grande → menos NACK,
  mais espera. Com k = 0 o `norm` não sorteia espera nenhuma (supressão praticamente
  desligada).

---

## Para a apresentação (perguntas prováveis)

- *Porque nunca há retransmissões dos originais?* Porque a paridade RS serve a todos os
  receptores ao mesmo tempo, mesmo que tenham perdido segmentos diferentes.
- *Porque exponencial e não uniforme?* Com a exponencial, a probabilidade de vários
  receptores dispararem quase ao mesmo tempo é muito menor para o mesmo T_max
  (RFC 5401; Nonnenmacher & Biersack, *Scalable feedback for large groups*).
- *Limitação do cenário:* as perdas são numa ligação partilhada, por isso rx3…rxN perdem
  os mesmos pacotes — o melhor caso para a supressão. Com perdas independentes por
  receptor (cenário A, `campanha.sh supressao`) a supressão ajuda menos.
