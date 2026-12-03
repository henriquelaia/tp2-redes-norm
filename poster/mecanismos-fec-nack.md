# Póster — Mecanismos (FEC e NACK) e resultados de E2/E3

*Rascunho do Alexandre. Números: média de 5 repetições por ponto (campanhas de 2 dez, Mac M-series).
Integridade SHA-256 em 100 % dos receptores em todas as execuções.*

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

### E2 — FEC proactivo (10 % de perdas no ramo mau, 2 + 2 receptores, 5 repetições)

| Paridade proactiva por bloco (a) | 0 | 4 | 8 | 12 | 16 |
|---|---|---|---|---|---|
| NACK enviados | 7,6 | 6,8 | 5,6 | 1,0 | 0 |
| Tempo do ramo mau (s) | 13,4 | 12,2 | 11,3 | **9,9** | 10,4 |
| Tempo do ramo bom (s) | 8,9 | 9,1 | 9,3 | 9,8 | 10,3 |
| Pacotes DATA / mínimo | 1,11 | 1,12 | 1,14 | 1,19 | 1,25 |

![E2](../resultados/mn-fec.png)

- Mais paridade proactiva → **menos NACK** (7,6 → 0) e o ramo mau termina **3,5 s mais cedo**
  (13,4 → 9,9 s com a = 12), porque deixa de esperar pelo ciclo NACK → reparação (≥ 1 RTT + backoff).
- O custo é **fixo e pago por todos**: +25 % de pacotes com a = 16, e o **ramo bom, que não perde
  nada, fica mais lento** (8,9 → 10,3 s), porque a paridade ocupa a taxa fixa de 2 Mbit/s.
- A FEC também torna a entrega **previsível**: sem paridade proactiva as 5 repetições do ramo mau
  vão de 11,5 a 15,0 s; com a = 12 ficam entre 9,8 e 10,1 s.
- Óptimo perto de a = 12 (≈ p · k + 2σ): a partir daí o tempo volta a subir, só se paga paridade.
- **Modelo binomial:** com p = 10 %, um bloco de 64 + a segmentos dispensa NACK se perder ≤ a.
  P = 0,18 (a = 4); 0,71 (a = 8); 0,96 (a = 12); 0,998 (a = 16). Em 31 blocos, P(nenhum NACK no
  ficheiro) = 0,30 com a = 12 e 0,94 com a = 16 — de acordo com a média medida (1,0 e 0 NACK).
- **Leitura:** o FEC proactivo troca largura de banda (sempre gasta) por latência. Compensa com
  perdas previsíveis e RTT alto; com perdas raras, o FEC **reactivo** do NORM já basta
  (1,11× sem paridade proactiva, 0 retransmissões de originais).

### E3 — Supressão de NACK (5 % de perdas na ligação partilhada pelo ramo mau, 5 repetições)

**a) Mais receptores atrás da mesma ligação com perdas**

| Receptores no ramo mau | 1 | 2 | 4 | 6 | 8 |
|---|---|---|---|---|---|
| NACK enviados | 5,8 | 6,0 | 6,2 | 7,4 | 7,0 |
| NACK suprimidos | 0 | 5,6 | 18,6 | 33,4 | 47,4 |
| Ocasiões de NACK (enviados + suprimidos) | 5,8 | 11,6 | 24,8 | 40,8 | 54,4 |
| Redução | — | 48 % | 75 % | 82 % | **87 %** |

![E3](../resultados/mn-supressao.png)

- Os "suprimidos" vêm do relatório de cada receptor (`nacks>… suppressed>…`): NACK que o receptor
  ia enviar e cancelou por ter ouvido o de outro.
- Com 8× mais receptores os NACK enviados quase não mudam (5,8 → 7,0), enquanto as ocasiões de
  NACK crescem **linearmente**. É isto que deixa o NORM escalar para grupos grandes.
- Os receptores do ramo bom nunca enviaram NACK e terminaram sempre em ≈ 8,6 s.
- As durações do ramo mau (10,7–12,2 s) não mostram tendência: as diferenças estão dentro da
  variação entre repetições (≈ ±1,5 s). Aqui só os NACK são conclusivos.

**b) Factor de backoff k (8 + 8 receptores)** — `campanha.sh mn-backoff`

| k (T_max = k · GRTT) | 0 | 1 | 2 | 4 (omissão) | 8 |
|---|---|---|---|---|---|
| NACK enviados | **187,2** | 14,4 | 10,2 | 6,4 | 4,4 |
| NACK suprimidos | 0 | 88,4 | 69,8 | 43,2 | 30,8 |
| Tempo do ramo mau (s) | 9,5 | 9,8 | 10,2 | 11,1 | **14,6** |
| Pacotes DATA / mínimo | 1,04 | 1,06 | 1,05 | 1,05 | 1,05 |

![backoff](../resultados/mn-backoff.png)

**Evidência na captura** (`cap.pcap` num receptor do ramo mau, filtro Wireshark `norm.type == 4`):

![captura](../resultados/supressao-captura.png)

- Com k = 4 cada ciclo de reparação tem **um só NACK**, e de um receptor diferente de cada vez:
  quem sorteou o temporizador mais curto. Os outros 7 ouviram-no e calaram-se.
- Com k = 0 os 8 receptores enviam o NACK **no mesmo milissegundo**, 23 vezes cada (184 na captura).
- Gerada com `python3 scripts/figura_supressao.py <exp k=4> <exp k=0> <saida.png>` (usa o `tshark`).

- **k = 0 desliga a supressão** (o `norm` não sorteia espera): 187 NACK, **29× mais** que com
  k = 4. É a comparação directa "com vs. sem supressão". O número é maior do que as 54 ocasiões de
  (a) porque, sem espera, cada receptor volta a pedir antes de a reparação chegar.
- k maior → menos NACK, mas **mais tempo**: de k = 4 para k = 8 o ramo mau demora mais 3,5 s,
  só para poupar 2 NACK. De k = 0 para k = 4 poupa-se 97 % dos NACK por +1,6 s.
- O tráfego de dados quase não muda (1,04–1,06×): graças à paridade RS, NACK redundantes não geram
  reparações redundantes. O custo de não suprimir é sobretudo **tráfego de retorno e carga no
  emissor**, que com grupos grandes leva à *implosão* de NACK.
- O valor por omissão k = 4 está no "cotovelo" da curva: quase toda a supressão, pouca espera.

---

## Para a apresentação (perguntas prováveis)

- *Porque é que `data_retransmitidos` é sempre 0?* Não é um erro: o NORM repara com segmentos de
  paridade novos (contados em `data_paridade`), nunca reenvia os originais.

- *Porque nunca há retransmissões dos originais?* Porque a paridade RS serve a todos os
  receptores ao mesmo tempo, mesmo que tenham perdido segmentos diferentes.
- *Porque exponencial e não uniforme?* Com a exponencial, a probabilidade de vários
  receptores dispararem quase ao mesmo tempo é muito menor para o mesmo T_max
  (RFC 5401; Nonnenmacher & Biersack, *Scalable feedback for large groups*).
- *Limitação do cenário:* as perdas são numa ligação partilhada, por isso rx3…rxN perdem
  os mesmos pacotes — o melhor caso para a supressão. Com perdas independentes por
  receptor (cenário A, `campanha.sh supressao`) a supressão deverá ajudar menos (não medido no Mininet).
