# Guia do E2 (FEC) e do E3 (supressão de NACK)

Este guia explica, do zero, tudo o que foi feito na parte do Alexandre. Serve para estudar antes da
apresentação de 16 dez: o que se queria saber, como se montou, como se correu, como ler cada
gráfico, o que os números querem dizer e o que o professor pode perguntar.

Ficheiros principais (ramo `e2-e3-fec-nack`):

| O quê | Onde |
|---|---|
| Texto para o póster | `poster/mecanismos-fec-nack.md` |
| Resultados (5 repetições por ponto) | `resultados/mn-fec-*`, `mn-supressao-*`, `mn-backoff-*` |
| Tabelas resumo | `resultados/mn-fec.csv`, `mn-supressao.csv`, `mn-backoff.csv` |
| Gráficos | `resultados/mn-fec.png`, `mn-supressao.png`, `mn-backoff.png`, `supressao-captura.png` |
| Scripts | `scripts/campanha.sh`, `mininet.sh`, `analisar.py`, `graficos.py`, `figura_supressao.py` |

---

## 1. O problema que o NORM resolve

Queremos enviar **o mesmo ficheiro a muitos receptores ao mesmo tempo**, por multicast (um pacote
enviado chega a todos). O multicast usa UDP, que **não é fiável**: pacotes perdem-se.

A solução "à TCP" (cada receptor confirma tudo com ACK) não escala: com 1000 receptores, o emissor
recebia 1000 ACK por pacote — a chamada **implosão de ACK**.

O NORM (RFC 5740) inverte a lógica: os receptores **ficam calados enquanto está tudo bem** e só
falam quando lhes falta alguma coisa, com um **NACK** ("não recebi isto"). Isto levanta dois problemas,
e cada experiência estuda um:

1. **Se cada perda gera um NACK e uma reparação, quanto custa?** → o NORM usa **FEC** (E2).
2. **Se 100 receptores perdem o mesmo pacote, vão todos enviar NACK?** → o NORM usa **supressão de
   NACK** (E3).

---

## 2. Os dois mecanismos, explicados

### 2.1 FEC — Forward Error Correction (Reed–Solomon, RFC 5510)

- O ficheiro (2 MB) é partido em **segmentos de 1024 bytes** (1954 segmentos) e os segmentos são
  agrupados em **blocos de k = 64** (31 blocos).
- Para cada bloco o emissor consegue calcular **segmentos de paridade** (até 32 por bloco).
- Propriedade-chave do Reed–Solomon: **quaisquer 64 segmentos do bloco** (originais ou de paridade,
  em qualquer mistura) chegam para reconstruir o bloco inteiro.

Porque é que isto é tão bom em multicast? Imagina que o rx3 perdeu o segmento 5 e o rx4 perdeu o 17.
Sem FEC, o emissor tinha de reenviar o 5 **e** o 17. Com FEC, envia **1 segmento de paridade** e serve
aos dois — cada um usa-o para tapar o seu buraco. É por isso que nas nossas medições
**`data_retransmitidos` é sempre 0**: nestas experiências a paridade de cada bloco (32) chegou sempre; o NORM só reenvia originais quando a esgota (RFC 5740, §5.4.2).

Há duas formas de usar a paridade:

- **Reactiva** (sempre ligada): o receptor envia NACK a dizer o que falta, o emissor responde com
  paridade. Só se gasta o que é preciso, mas **espera-se** pelo ciclo NACK → reparação.
- **Proactiva** (parâmetro `auto`, a que chamamos **a**): o emissor envia logo *a* segmentos de
  paridade junto com cada bloco, **antes** de alguém pedir. Se um receptor perder ≤ a segmentos
  desse bloco, já tem o que precisa e **nem envia NACK**. Custa largura de banda sempre, mesmo a quem
  não perdeu nada.

### 2.2 Supressão de NACK com temporizadores aleatórios (RFC 5401 e RFC 5740 §5.3)

Quando um receptor detecta uma falta, **não envia o NACK logo**:

1. Sorteia um tempo de espera aleatório entre 0 e **T_max = k × GRTT**.
   - **GRTT** = estimativa do tempo de ida e volta (RTT) do receptor mais lento do grupo; o emissor
     calcula-a e anuncia-a nos seus pacotes.
   - **k** = *backoff factor*; por omissão k = 4. É o parâmetro `--backoff` dos nossos scripts.
   - A distribuição é **exponencial** (não uniforme): faz com que, em média, um receptor dispare
     bem antes dos outros, mesmo com grupos muito grandes.
2. O NACK é enviado em **multicast**, por isso **todos os outros receptores o ouvem**.
3. Um receptor que ainda está à espera e ouve um NACK que já pede o que lhe falta **cancela o seu**
   — o NACK foi **suprimido**.

Resultado: com N receptores a perder o mesmo pacote, sai **1 NACK** (ou poucos) em vez de N.
O preço: cada reparação demora mais (a espera aleatória). **k é o botão que troca NACK por tempo.**
Com **k = 0** não há espera nenhuma, logo não há tempo para ouvir os outros: **a supressão fica
desligada** (confirmámos no código do `norm`: com k = 0 o tempo de espera é 0).

---

## 3. A montagem (cenário B, Mininet)

```
                  +-- s2 --+-- rx1 … rxN     ramo bom  (5 ms, sem perdas)
emissor --- s1 ---|
                  +-- s3 --+-- rxN+1 … rx2N  ramo mau  (50 ms, perdas na ligação s1–s3)
```

- **Mininet** cria uma rede virtual dentro de um contentor Docker: um emissor, três switches e N
  receptores por ramo. Cada nó corre o `norm`, a implementação de referência do NRL.
- As perdas e o atraso são criados com **`tc netem`** na ligação s1–s3. Essa ligação é
  **partilhada** por todos os receptores do ramo mau, por isso **perdem os mesmos pacotes** — é o
  caso em que a supressão deve brilhar.
- O ficheiro é aleatório; no fim compara-se o **SHA-256** em cada receptor (integridade).
- Taxa de envio fixa de 2 Mbit/s, sem controlo de congestionamento.
- Uma experiência demora cerca de 20 s; cada ponto foi repetido **5 vezes** (`REP=5`).

> Nota prática: na nuvem não dava para correr, porque o kernel de lá não tem o módulo `netem`
> (sem ele não há perdas nem atraso). Por isso as campanhas correram no Mac do Alexandre.

### De onde vêm os números

`scripts/analisar.py` lê, de cada experiência:

- `tx.log` (emissor): todos os pacotes DATA enviados → separa originais de paridade → **sobrecarga**
  = pacotes DATA enviados / 1954 (1,00 = nada a mais).
- `rxN.log` (cada receptor): os NACK enviados, o instante em que terminou (→ **tempo**), e o relatório
  final `nacks>… suppressed>…` → **NACK suprimidos** (métrica que acrescentámos para o E3).
- `integridade.txt`: SHA-256 de cada receptor.

`scripts/graficos.py` junta as 5 repetições de cada ponto: **média** (ponto) e **mínimo–máximo**
(barra vertical).

---

## 4. As três campanhas

| Campanha | Comando | O que varia | Fixo |
|---|---|---|---|
| E2 FEC | `REP=5 scripts/campanha.sh mn-fec` | a = 0, 4, 8, 12, 16 | 10 % de perdas, 2 + 2 receptores |
| E3a Supressão | `REP=5 scripts/campanha.sh mn-supressao` | 1, 2, 4, 6, 8 receptores por ramo | 5 % de perdas, k = 4 |
| E3b Backoff | `REP=5 scripts/campanha.sh mn-backoff` | k = 0, 1, 2, 4, 8 | 5 % de perdas, 8 + 8 receptores |

Todas as 75 execuções: **ficheiro íntegro em 100 % dos receptores**.

---

## 5. Como ler os gráficos

Os gráficos `mn-*.png` têm sempre **três painéis**, lidos da esquerda para a direita:

1. **Tempo até ao último receptor do ramo (s)** — linha azul = ramo bom, laranja = ramo mau.
   Quanto mais baixo, mais depressa todos têm o ficheiro.
2. **Pacotes DATA enviados / mínimo necessário** — a "factura" em largura de banda. 1,10 = 10 % a mais.
3. **NACK enviados (todos os receptores)** — quanto tráfego de retorno o emissor recebe.
   No E3 aparece também uma linha tracejada laranja: **enviados + suprimidos** = quantos NACK
   haveria se cada receptor falasse por si.

O ponto é a média das 5 repetições; a barra vertical vai do mínimo ao máximo. **Se as barras de dois
pontos se sobrepõem muito, a diferença pode ser só ruído.**

---

## 6. Resultados e o que significam

### 6.1 E2 — FEC proactivo (10 % de perdas)

| a (paridade proactiva por bloco) | 0 | 4 | 8 | 12 | 16 |
|---|---|---|---|---|---|
| NACK enviados | 7,6 | 6,8 | 5,6 | 1,0 | 0 |
| Tempo ramo mau (s) | 13,4 | 12,2 | 11,3 | **9,9** | 10,4 |
| Tempo ramo bom (s) | 8,9 | 9,1 | 9,3 | 9,8 | 10,3 |
| Sobrecarga | 1,11 | 1,12 | 1,14 | 1,19 | 1,25 |

**O que se vê:**

- Mais paridade → **menos NACK** (7,6 → 0) e o ramo mau acaba **3,5 s mais cedo** com a = 12.
  Ganha-se porque se salta o ciclo "esperar → NACK → esperar reparação" (≥ 1 RTT + backoff; o
  `norm` mediu um RTT de ≈ 53 ms para os receptores do ramo mau).
- A FEC torna a entrega **previsível**: sem paridade, o ramo mau varia entre 11,5 e 15,0 s nas 5
  repetições; com a = 12 fica entre 9,8 e 10,1 s.
- **Custo:** sobrecarga de 1,11 → 1,25, e — o ponto menos óbvio — **o ramo bom fica mais lento**
  (8,9 → 10,3 s). Porquê? A taxa é fixa (2 Mbit/s); cada segmento de paridade ocupa o lugar de um
  segmento de dados novo, e a paridade é enviada a **todos**, incluindo quem não perde nada.
- **Há um óptimo** (a ≈ 12): a partir daí só se paga paridade a mais (a = 16 é mais lento que a = 12).

**Porque é que o óptimo é perto de 12? (conta para mostrar que se percebe)**
Com 10 % de perdas, num bloco de 64 + a segmentos perdem-se em média 6,4 (+ 0,1·a), com desvio-padrão
≈ 2,4. Um bloco dispensa NACK se perder ≤ a segmentos (distribuição binomial):

| a | P(bloco sem NACK) | P(ficheiro inteiro, 31 blocos, sem NACK) |
|---|---|---|
| 4 | 0,18 | ≈ 0 |
| 8 | 0,71 | ≈ 0 |
| 12 | 0,96 | 0,30 |
| 16 | 0,998 | 0,94 |

a = 12 ≈ média + 2 desvios-padrão: cobre quase todos os blocos. O modelo bate certo com o medido
(média de 1,0 NACK com a = 12 e 0 com a = 16).

**Mensagem para o póster:** o FEC proactivo troca largura de banda (sempre gasta, por todos) por
latência e previsibilidade. Compensa com perdas conhecidas e RTT alto; com perdas raras, o FEC
reactivo do NORM já é eficiente (só 11 % a mais sem paridade proactiva).

### 6.2 E3a — Mais receptores atrás da mesma ligação com perdas

| Receptores no ramo mau | 1 | 2 | 4 | 6 | 8 |
|---|---|---|---|---|---|
| NACK enviados | 5,8 | 6,0 | 6,2 | 7,4 | 7,0 |
| NACK suprimidos | 0 | 5,6 | 18,6 | 33,4 | 47,4 |
| Enviados + suprimidos | 5,8 | 11,6 | 24,8 | 40,8 | 54,4 |
| Redução | — | 48 % | 75 % | 82 % | **87 %** |

**O que se vê:**

- Os NACK que **saem** quase não mudam (5,8 → 7,0) com 8× mais receptores.
- As **ocasiões** de NACK (enviados + suprimidos) crescem **linearmente** com o n.º de receptores —
  é o que aconteceria sem supressão.
- A diferença entre as duas curvas é o trabalho da supressão: **87 % dos NACK cancelados** com 8.
- Os receptores do ramo bom **nunca** enviaram NACK e acabaram sempre em ≈ 8,6 s.
- **Cuidado:** os tempos do ramo mau (10,7–12,2 s) **não têm tendência** — variam ±1,5 s entre
  repetições. Aqui só os NACK são conclusivos. Não tirar conclusões dos tempos desta campanha.

### 6.3 E3b — O factor de backoff k (8 + 8 receptores)

| k | 0 | 1 | 2 | 4 (omissão) | 8 |
|---|---|---|---|---|---|
| NACK enviados | **187,2** | 14,4 | 10,2 | 6,4 | 4,4 |
| NACK suprimidos | 0 | 88,4 | 69,8 | 43,2 | 30,8 |
| Tempo ramo mau (s) | 9,5 | 9,8 | 10,2 | 11,1 | **14,6** |
| Tempo ramo bom (s) | 8,6 | 8,7 | 8,6 | 8,6 | 8,5 |
| Sobrecarga | 1,04 | 1,06 | 1,05 | 1,05 | 1,05 |

**O que se vê:**

- **k = 0 = supressão desligada → 187 NACK**, 29× mais que com k = 4. É a implosão de NACK a
  acontecer. É a comparação directa "com vs. sem supressão".
- Porque é que 187 é muito mais que as ~54 ocasiões do E3a? Sem espera, cada receptor **volta a
  pedir** antes de a reparação chegar, em vários ciclos.
- Mais k → menos NACK, **mas mais tempo** no ramo mau (9,5 → 14,6 s). O ramo bom não é afectado.
- De k = 0 para k = 4 poupa-se **97 %** dos NACK por **+1,6 s**. De k = 4 para k = 8 poupam-se só
  2 NACK e paga-se **+3,5 s**. O valor por omissão (k = 4) fica no "cotovelo" da curva; k = 1–2
  também é um bom equilíbrio neste cenário pequeno.
- **Curioso:** com k = 0 a sobrecarga de **dados** é a mais baixa (1,04). Os 187 NACK são
  redundantes (pedem o mesmo) e o emissor agrega-os; graças à paridade, NACK repetidos não geram
  reparações repetidas. O custo da implosão está no **canal de retorno e no processamento do
  emissor**, não nos dados — e com milhares de receptores esse custo seria o problema.

### 6.4 A figura da captura (`supressao-captura.png`)

É a "prova no Wireshark". Vem de `cap.pcap`, capturado num receptor do ramo mau, filtrando só os
NACK (`norm.type == 4` no Wireshark, depois de *Decode As… → UDP 6003 → NORM*).

- **Eixo x:** tempo desde o início da captura. **Eixo y:** os 8 receptores do ramo mau (rx9–rx16).
  **Cada ponto é um NACK** que esse receptor enviou.
- **Esquerda (k = 4):** 6 pontos, **um por ciclo de reparação**, e cada vez de um receptor diferente
  (quem sorteou o tempo mais curto). Os outros 7 ouviram-no e calaram-se.
- **Direita (k = 0):** colunas cheias — **os 8 receptores enviam no mesmo milissegundo**, 23 vezes
  cada (184 na captura).

Para regenerar: `python3 scripts/figura_supressao.py resultados/mn-backoff-4-r1 resultados/mn-backoff-0-r1 resultados/supressao-captura.png`
(precisa do `tshark`; dentro do contentor `norm-lab` já existe).

Para mostrar ao vivo no Wireshark: abrir `resultados/mn-backoff-0-r1/cap.pcap`, *Decode As* UDP 6003
→ NORM, filtro `norm.type == 4`, e comparar com `mn-backoff-4-r1/cap.pcap`.

---

## 7. Limitações (dizer antes que o professor diga)

1. **Perdas numa ligação partilhada:** todos os receptores do ramo mau perdem os mesmos pacotes — o
   melhor caso para a supressão. Com perdas independentes por receptor, cada um precisa de reparações
   diferentes e a supressão deve ajudar menos (o FEC continua a ajudar, porque 1 paridade serve a
   todos). Não medido no Mininet.
2. **Grupos pequenos** (até 16 receptores). A supressão foi pensada para centenas ou milhares; aqui
   vemos a tendência, não o caso real.
3. **Rede emulada:** bridges Linux com multicast inundado, sem routers nem IGMP/PIM.
4. **Taxa fixa** (2 Mbit/s, sem controlo de congestionamento): é por isso que a paridade proactiva
   atrasa o ramo bom. Com controlo de congestionamento o efeito seria diferente (é o E4 do Daniel).
5. **5 repetições** chegam para as tendências fortes (NACK, FEC, backoff), mas não para diferenças
   finas de tempo (como no E3a).

---

## 8. Perguntas prováveis e respostas

**Porque é que o NORM usa NACK e não ACK?**
Com ACK, o emissor recebe uma confirmação de cada receptor para cada pacote → implosão com grupos
grandes. Com NACK só fala quem tem um problema, e a supressão reduz ainda isso a ~1 por perda.

**Porque é que `data_retransmitidos` é sempre 0? É um erro?**
Não. O NORM repara com segmentos de paridade novos (contados em `data_paridade`). Um segmento de
paridade tapa uma perda diferente em cada receptor, por isso é sempre melhor que reenviar o original.

**O que é o GRTT e porque entra no temporizador?**
É a estimativa do RTT do pior receptor, calculada pelo emissor e anunciada a todos. O temporizador
tem de ser da ordem do RTT para dar tempo a que o NACK de um receptor chegue aos outros antes de
estes dispararem.

**Porque exponencial e não uniforme?**
Com a exponencial é muito mais provável que um único receptor dispare bem antes dos restantes; com a
uniforme, num grupo grande, vários disparariam quase ao mesmo tempo (RFC 5401; Nonnenmacher &
Biersack, *Scalable feedback for large groups*).

**Então porque não usar k muito grande?**
Porque cada reparação passa a esperar até k·GRTT. Vimos: k = 8 poupa 2 NACK em relação a k = 4 e
custa +3,5 s.

**Quando é que vale a pena o FEC proactivo?**
Quando as perdas são previsíveis e o RTT é alto (cada ciclo de NACK é caro), ou quando há receptores
que não podem enviar NACK (receptores silenciosos). Com perdas raras é desperdício, e penaliza quem
está bem (o ramo bom ficou 1,4 s mais lento com a = 16).

**Como sabem que o ficheiro chegou bem?**
SHA-256 do ficheiro enviado comparado com o de cada receptor: 100 % iguais nas 75 execuções.

**Qual foi o vosso contributo, se usaram a implementação do NRL?**
O cenário reprodutível (Docker + Mininet), a automação das campanhas, a extracção de métricas dos
registos — incluindo os NACK suprimidos, que não aparecem na captura —, a figura a partir das
capturas, o modelo binomial e a interpretação.

---

## 9. Glossário rápido

| Termo | Significado |
|---|---|
| NACK | *Negative ACK*: "falta-me isto" |
| FEC | *Forward Error Correction*: dados redundantes que permitem recuperar perdas sem reenviar |
| Reed–Solomon | código FEC em que quaisquer k de n segmentos reconstroem o bloco |
| Bloco / k | grupo de 64 segmentos de dados protegidos em conjunto |
| a (`auto`) | segmentos de paridade enviados à partida por bloco |
| GRTT | *Group RTT*: RTT do receptor mais lento, anunciado pelo emissor |
| k (`backoff`) | factor do temporizador: espera máxima = k × GRTT |
| Supressão | cancelar o próprio NACK por ter ouvido um igual |
| Sobrecarga | pacotes DATA enviados ÷ mínimo necessário |
| Implosão de NACK/ACK | o emissor afogado em mensagens de retorno |
