# Póster — Mecanismos (FEC e NACK) e resultados de E2/E3

*Versão curta, para o póster. Médias de 5 repetições por ponto; ficheiro íntegro (SHA-256) em 100 %
dos receptores. A explicação completa, com o modelo binomial e as perguntas prováveis, está em
[`docs/GUIA-E2-E3.md`](../docs/GUIA-E2-E3.md).*

---

## Mecanismos

**Reparação por FEC (Reed–Solomon).** O ficheiro é dividido em blocos de 64 segmentos e quaisquer
64 segmentos de um bloco, originais ou de paridade, reconstroem-no. Assim, um só segmento de paridade
repara perdas diferentes em receptores diferentes. O NORM responde aos NACK com paridade nova
(**reactivo**) e pode juntar *a* segmentos de paridade a cada bloco logo à partida (**proactivo**,
opção `auto`). Só reenvia originais quando a paridade do bloco não chega ou se perde um bloco
inteiro (RFC 5740, §5.4.2); nas nossas experiências nunca foi preciso reenviar originais.

**Supressão de NACK.** Ao detectar uma falta, o receptor espera um tempo aleatório (exponencial, até
**k · GRTT**, com k = 4 por omissão) antes de enviar o NACK em multicast. Quem ouve um NACK que já pede
o que lhe falta cancela o seu. Com N receptores a perder o mesmo pacote sai um NACK, não N.

![esquema](../resultados/supressao-esquema.png)

*Esquema ilustrativo (não são medições): os três perdem o mesmo segmento, rx9 sorteia a espera
mais curta e envia o NACK, rx10 e rx11 ouvem-no e cancelam o seu; 1 segmento de paridade repara os três.*

## E2 — FEC proactivo (10 % de perdas no ramo mau)

![E2](../resultados/mn-fec.png)

| Paridade proactiva por bloco (a) | 0 | 8 | **12** | 16 |
|---|---|---|---|---|
| NACK enviados | 7,6 | 5,6 | 1,0 | 0 |
| Tempo do ramo mau (s) | 13,4 | 11,3 | **9,9** | 10,4 |
| Tempo do ramo bom (s) | 8,9 | 9,3 | 9,8 | 10,3 |
| Pacotes enviados / mínimo | 1,11 | 1,14 | 1,19 | 1,25 |

- Com a = 12, o ramo mau termina **3,5 s mais cedo** e quase sem NACK.
- O custo é pago por todos: mais tráfego, e **o ramo bom, sem perdas, fica mais lento**.
- A partir de a = 12 só se paga paridade a mais.

## E3 — Supressão de NACK (5 % de perdas na ligação partilhada)

![captura](../resultados/supressao-captura-v2.png)

*Na captura: com k = 4 sai um NACK por ciclo, de um receptor diferente de cada vez; com k = 0
os 8 receptores enviam-no no mesmo milissegundo.*

| Receptores no ramo mau | 1 | 4 | 8 |
|---|---|---|---|
| NACK enviados | 5,8 | 6,2 | 7,0 |
| NACK suprimidos | 0 | 18,6 | 47,4 |

| Factor k (8 receptores) | 0 | 1 | **4** | 8 |
|---|---|---|---|---|
| NACK enviados | 187 | 14 | 6,4 | 4,4 |
| Tempo do ramo mau (s) | 9,5 | 9,8 | 11,1 | 14,6 |

- Com 8× mais receptores, os NACK enviados quase não mudam: **87 % são suprimidos**.
- Sem espera (k = 0) não há supressão: **29× mais NACK**.
- k maior poupa NACK mas atrasa a reparação; k = 4 fica no meio-termo.

## Em resumo

O FEC troca largura de banda por tempo e previsibilidade. A supressão troca tempo por menos
tráfego de retorno, e é o que deixa o NORM escalar para grupos grandes.
