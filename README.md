# TP2 de Redes — NORM (NACK-Oriented Reliable Multicast)

Unidade curricular: Arquiteturas Avançadas de Redes, Mestrado em Engenharia Informática (ramo de Virtualização e
Cibersegurança), Universidade da Beira Interior. Docente: Prof. Bruno M. C. Silva.

Investigação e demonstração experimental do protocolo **NORM** (RFC 5740).
Grupo: Henrique Laia, Alexandre Santos, Daniel Basílio.

- **Entrega:** 14 de dezembro de 2026 (póster em PDF + materiais + instruções + evidências)
- **Apresentação:** 16 de dezembro de 2026
- Enunciado: [`docs/Enunciado_TP2.pdf`](docs/Enunciado_TP2.pdf) · Plano e divisão de tarefas: [`docs/PLANO.md`](docs/PLANO.md)

## Estado (14 dez 2026)

Entrega: o póster é [`poster/latex/poster.pdf`](poster/latex/poster.pdf) (A2 vertical,
420 × 594 mm); os materiais, as instruções e as evidências são este repositório.
Versão em inglês: [`poster/latex/poster-en.pdf`](poster/latex/poster-en.pdf) (fonte em `poster-en.tex`
e `figuras-en.tex`; compila-se com `tectonic --outdir build poster-en.tex && tectonic --outdir build a2-en.tex`).

| Quem | Experiências e partes do póster |
|---|---|
| Henrique | Laboratório e scripts; fiabilidade com perdas (E1) e atraso no ramo mau (E6); Metodologia e Limitações; grafismo do póster |
| Alexandre | FEC proativa (E2) e supressão de NACK (E3); Arquitetura e mecanismos |
| Daniel | Controlo de congestionamento (E4) e mensagens no Wireshark (E5); Introdução, Mensagens, Conclusões e Referências |

No póster as experiências aparecem como 4.1 (E1 e E6), 4.2 (E3), 4.3 (E2) e 4.4 (E4).
Plano e calendário em [`docs/PLANO.md`](docs/PLANO.md).

## O que está aqui

| Pasta | Conteúdo |
|---|---|
| `docker/` | Imagem que compila a implementação de referência do NORM (NRL), num commit fixo |
| `docker-compose.yml` | Cenário A: 1 emissor + N recetores na mesma rede, em multicast (`224.1.2.3:6003`) |
| `mininet/` | Cenário B: topologia Mininet com três switches e dois ramos de qualidade diferente |
| `scripts/experiencia.sh` | Corre uma experiência no cenário A e guarda registos, captura e métricas |
| `scripts/mininet.sh` | Corre uma experiência no cenário B (Mininet dentro de um contentor) |
| `scripts/campanha.sh` | Séries de experiências (perdas, FEC, supressão de NACK, congestionamento) + gráficos |
| `scripts/analisar.py`, `graficos.py` | Extraem métricas dos registos e desenham os gráficos (correm dentro do contentor) |
| `scripts/figura_supressao.py` | Figura feita a partir das capturas (NACK por recetor) |
| `resultados/` | Evidências: por experiência, `tx.log`, `rxN.log`, `cap.pcap`, `resumo.json` |
| `scripts/fec_vs_retx.py`, `figura_fec_retx.py` | Por bloco, quantos segmentos custaria reparar reenviando originais e com paridade |
| `scripts/dados_poster.py` | Dados das figuras do póster (`poster/latex/dados/*.dat`), tirados de `resultados/`; só precisa de Python 3 |
| `scripts/figuras_poster.sh` | Figuras em PNG da primeira versão do póster, em `resultados/poster/` |
| `poster/` | Póster: `poster/latex/poster.tex` e `figuras.tex` (fonte), `poster.pdf`; rascunhos em Markdown de Mecanismos e Metodologia |
| `docs/GUIA-E2-E3.md` | Guia de estudo da FEC e da supressão de NACK |

## Como correr

É preciso o **Docker** a correr (Docker Desktop em macOS/Windows; em Windows correr os scripts no
Git Bash ou no WSL), `bash` e, na primeira vez, acesso à Internet para compilar a imagem (o `norm`
é clonado do GitHub num *commit* fixo).

```bash
docker compose build                           # ~2 min na primeira vez
scripts/mininet.sh teste --perda-mau 10        # uma experiência no Mininet (~30 s)
scripts/experiencia.sh teste2 --perda 10       # uma experiência na rede única (Docker)
docker compose down                            # pára os contentores da rede única
```

Cada experiência escreve `resultados/<nome>/` e mostra um resumo como este:

```
>> teste: 2+2 receptores | ramo bom 0%/5ms | ramo mau 10.0%/50ms | auto=0 cc=off
   íntegros 4/4 | duração máx 13.2s | DATA 2175 (orig 1954, retx 0, paridade 221) | sobrecarga 1.113 | NACK 7 (suprimidos 6)
```

`íntegros` conta os recetores cujo ficheiro tem o SHA-256 do emissor; `sobrecarga` é a razão entre
os `DATA` enviados e os segmentos do ficheiro. Os mesmos valores ficam em `resumo.json`.
`scripts/experiencia.sh` sem argumentos e `scripts/mininet.sh x --help` mostram as opções.

As campanhas repetem uma experiência variando um parâmetro:

```bash
REP=5 scripts/campanha.sh mn-fec               # ou: mn-perdas | mn-supressao | mn-backoff | mn-atraso | mn-cc | mn-ccfila | mn-todas
REP=3 scripts/campanha.sh perdas               # rede única: perdas | fec | supressao | cc | todas
```

**Atenção:** uma experiência apaga a pasta `resultados/<nome>` com o mesmo nome, e as campanhas usam
os nomes das evidências entregues (`mn-fec-0-r1`, …). Para repor as originais depois de repetir uma
campanha: `git checkout -- resultados && git clean -fd resultados`.

**Windows.** As perdas, o atraso e a largura de banda são emulados com `tc` (`htb` e `netem`), que
têm de existir no núcleo Linux usado pelo Docker. O núcleo 5.15 do WSL2 não os tem: nesse caso o
`scripts/mininet.sh` pára com uma mensagem de erro, em vez de correr sem perdas. Testado em macOS
(Apple Silicon); em Windows os scripts arrancam, mas o cenário B precisa de um núcleo com `netem`.
Sem isso ficam as evidências guardadas em `resultados/`.

### Gerar o póster

```bash
poster/latex/construir.sh        # extrai os dados das figuras e compila poster/latex/poster.pdf
```

Precisa do Python 3 e do [tectonic](https://tectonic-typesetting.github.io). As figuras são
desenhadas pelo próprio LaTeX (`pgfplots`, em `poster/latex/figuras.tex`) a partir dos ficheiros de
texto que `scripts/dados_poster.py` tira de `resultados/`; cada ponto é a média das execuções e a
barra vai do mínimo ao máximo.

O póster é A2 vertical (420 × 594 mm): o texto corrido tem 20 pt, as legendas e os eixos
dos gráficos 15 pt e as referências 12,5 pt, para se ler a mais de um metro. O
`poster.tex` está desenhado à escala A0 e o `construir.sh` reduz o PDF para metade (`a2.tex`), por
isso também imprime em A0 sem perder qualidade (é vetorial).

### Ver o tráfego no Wireshark

Abrir `resultados/<experiência>/cap.pcap` e fazer *Decode As…* → UDP porto 6003 → **NORM**.
Na linha de comandos: `tshark -r cap.pcap -d udp.port==6003,norm`.
No Mininet a captura é feita no último recetor do ramo mau (vê os dados depois das perdas e os NACK
do grupo); na rede única, no recetor 1. Guarda só os primeiros 128 bytes de cada pacote (cabeçalhos).

## Os dois cenários

O cenário principal é o **B (Mininet)**; o A serve de controlo.

**A — rede única (Docker).** Todos os nós na mesma rede. Serve para variar um parâmetro de
cada vez: a perda **independente** por recetor é feita com `iptables` (módulo `statistic`)
à entrada de cada recetor; a perda **comum**, o atraso e a largura de banda com `tc netem`.

**B — topologia (Mininet).** Aproxima-se de uma rede real, com recetores em condições diferentes:

```
                  +-- s2 --+-- rx1
emissor --- s1 ---|        +-- rx2      ramo bom  (5 ms, sem perdas)
                  +-- s3 --+-- rx3
                           +-- rx4      ramo mau  (50 ms, perdas na ligação s1–s3)
```

Em ambos, o ficheiro enviado é aleatório e a receção é validada por **SHA-256** em cada
recetor. As métricas vêm do *trace* do próprio `norm` (cada mensagem enviada ou recebida).

## Resultados até agora

### Cenário A, campanha `perdas` — 3 recetores, 2 MB a 2 Mbit/s, 3 repetições por ponto

![perdas](resultados/perdas.png)

| Perda por recetor | Íntegros | Tempo médio (s) | Pacotes DATA / mínimo | NACK (total) |
|---|---|---|---|---|
| 0 % | 9/9 | 8,3 | 1,00 | 0 |
| 2 % | 9/9 | 10,7 | 1,04 | 14 |
| 5 % | 9/9 | 12,0 | 1,08 | 19 |
| 10 % | 9/9 | 12,6 | 1,15 | 18 |
| 20 % | 9/9 | 14,9 | 1,32 | 25 |
| 30 % | 9/9 | 17,6 | 1,57 | 29 |

Em todas as experiências a reparação foi feita só com segmentos de paridade (FEC): o emissor nunca reenviou originais. Com 30 % de perdas a paridade (32 por bloco) esgotou-se em cerca de metade dos blocos e o emissor repetiu segmentos de paridade já enviados. O NORM só reenvia originais depois de esgotar a paridade nova de um bloco (RFC 5740, §5.4.2) ou quando um recetor perde um bloco inteiro (§5.3).

### Cenário B (Mininet)

**Fiabilidade com perdas** (`mn-perdas`, 2+2 recetores, 5 repetições por ponto)

![mn-perdas](resultados/mn-perdas.png)

| Perda no ramo mau | Íntegros | Tempo ramo bom (s) | Tempo ramo mau (s) | Pacotes DATA / mínimo | NACK (total) |
|---|---|---|---|---|---|
| 0 % | 20/20 | 8,3 | 8,3 | 1,00 | 0 |
| 2 % | 20/20 | 8,4 | 10,6 | 1,02 | 6,0 |
| 5 % | 20/20 | 8,6 | 11,7 | 1,05 | 6,4 |
| 10 % | 20/20 | 8,9 | 13,9 | 1,11 | 7,6 |
| 20 % | 20/20 | 9,7 | 16,8 | 1,27 | 10,0 |
| 30 % | 20/20 | 10,5 | 22,1 | 1,47 | 13,2 |

O ramo bom nunca perde pacotes, mas demora mais 2,2 s com 30 % de perdas no outro ramo.
A causa está nos `tx.log`: o emissor tem taxa fixa (2 Mbit/s) e intercala as reparações com os
dados novos, por isso o último segmento original sai aos 8,25 s sem perdas e muito mais tarde
com 30 %; o ramo bom termina cerca de 0,01 s depois disso (entre 10,1 e 10,9 s nas 5 repetições).

**Atraso do ramo mau** (`mn-atraso`, 10 % de perdas no ramo mau, 10 repetições por ponto)

![mn-atraso](resultados/mn-atraso.png)

| Atraso da ligação do ramo mau | Íntegros | Tempo ramo bom (s) | Tempo ramo mau (s) | Pacotes DATA / mínimo | NACK (total) |
|---|---|---|---|---|---|
| 10 ms | 40/40 | 8,9 | 13,0 | 1,11 | 7,6 |
| 50 ms | 40/40 | 8,9 | 13,2 | 1,12 | 7,4 |
| 100 ms | 40/40 | 8,9 | 13,4 | 1,11 | 6,8 |
| 200 ms | 40/40 | 8,6 | 19,5 | 1,11 | 5,1 |

O atraso só penaliza o ramo que o tem: o custo em pacotes mantém-se e o ramo bom não é afetado.

**FEC proativo** (`mn-fec`, 10 % de perdas no ramo mau, 2+2 recetores, 5 repetições por ponto)

![mn-fec](resultados/mn-fec.png)

| Paridade proativa por bloco | Tempo ramo bom (s) | Tempo ramo mau (s) | Pacotes DATA / mínimo | NACK (total) |
|---|---|---|---|---|
| 0 | 8,9 | 13,4 | 1,11 | 7,6 |
| 4 | 9,1 | 12,2 | 1,12 | 6,8 |
| 8 | 9,3 | 11,3 | 1,14 | 5,6 |
| 12 | 9,8 | 9,9 | 1,19 | 1,0 |
| 16 | 10,3 | 10,4 | 1,25 | 0 |

Mais paridade à partida dá menos NACK e um ramo mau mais rápido, mas todos pagam os pacotes a mais.

**Supressão de NACK** (`mn-supressao`, 5 % de perdas na ligação partilhada pelo ramo mau, 5 repetições por ponto)

![mn-supressao](resultados/mn-supressao.png)

| Recetores no ramo mau | 1 | 2 | 4 | 6 | 8 |
|---|---|---|---|---|---|
| NACK enviados | 5,8 | 6,0 | 6,2 | 7,4 | 7,0 |
| NACK suprimidos | 0 | 5,6 | 18,6 | 33,4 | 47,4 |

**Fator de backoff** (`mn-backoff`, 8+8 recetores, 5 % de perdas, 5 repetições por ponto)

![mn-backoff](resultados/mn-backoff.png)

| Fator de backoff | 0 | 1 | 2 | 4 | 8 |
|---|---|---|---|---|---|
| NACK enviados | 187,2 | 14,4 | 10,2 | 6,4 | 4,4 |
| Tempo ramo mau (s) | 9,5 | 9,8 | 10,2 | 11,1 | 14,6 |

Sem backoff não há supressão: todos os recetores pedem ao mesmo tempo
([figura feita a partir das capturas](resultados/supressao-captura.png)).
Análise completa em [`poster/mecanismos-fec-nack.md`](poster/mecanismos-fec-nack.md).

**Paridade contra reenvio de originais** (`scripts/fec_vs_retx.py`, a partir das campanhas `perdas` e `mn-perdas`)

![fec-vs-retx](resultados/fec-vs-retx.png)

Para cada bloco conta-se, por recetor, quantos originais se perderam. Reenviar originais em
multicast custa a **união** dessas perdas; com paridade basta o **máximo** (qualquer segmento de
paridade substitui qualquer original). Com perdas independentes (cenário A) a paridade precisa de
quase metade: com 10 % de perdas, 260 segmentos contra 526. Com perdas partilhadas (cenário B) os
recetores perdem os mesmos pacotes e as duas estratégias custam o mesmo.

**Controlo de congestionamento** (E4, `scripts/campanha.sh mn-ccfila` e `mn-cc`, 3 repetições)

Com `cc on` o emissor arranca a 8 kbit/s e duplica a taxa enquanto ninguém reporta perdas (*slow
start*, RFC 5740 §5.5.2); depois da primeira perda passa a regular-se pelas perdas e pelo tempo de
ida e volta que os recetores reportam. Todas as ligações têm a mesma largura de banda.

| Ligações | Fila | Ficheiro | Entrega (s) | Taxa na 2.ª metade do envio | Pico (0,5 s) | Paridade | NACK | GRTT máx. (s) | 20 `CMD(FLUSH)` (s) |
|---|---|---|---|---|---|---|---|---|---|
| 0,5 Mbit/s | 50 pacotes | 2 MB | 39,4 | 0,49 Mbit/s | 0,98 | 48 | 1,7 | 1,06 | 39,8 |
| 1 Mbit/s | 50 pacotes | 2 MB | 22,9 | 0,97 Mbit/s | 1,93 | 56 | 2,3 | 1,06 | 36,3 |
| 2 Mbit/s | 50 pacotes | 2 MB | 13,1 | 1,88 Mbit/s | 3,32 | 57 | 1,7 | 1,06 | 35,7 |
| 0,5 Mbit/s | 1000 pacotes | 1 MB | 20,9 | 0,96 Mbit/s | 1,00 | 0 | 0 | 8,1 | 172,9 |
| 1 Mbit/s | 1000 pacotes | 1 MB | 12,2 | 1,86 Mbit/s | 1,95 | 0 | 0 | 3,7 | 82,1 |
| 2 Mbit/s | 1000 pacotes | 1 MB | 8,35 | 2,63 Mbit/s | 3,85 | 0 | 0 | 1,7 | 49,7 |

Com filas de 50 pacotes (`mn-ccfila`) o emissor ultrapassa a ligação, a fila enche, há perdas e a
taxa estabiliza a 94–98 % da largura de banda. Com a fila por omissão do `netem` (1000 pacotes,
`mn-cc`) o ficheiro de 1 MB (977 segmentos) cabe inteiro na fila: nunca há perdas, o emissor fica em
*slow start* a cerca do dobro da ligação e a fila faz subir o GRTT. Os «0 NACK» dessa campanha são
obra da fila e não do controlo de congestionamento; fica como contraste.

Depois dos dados o emissor repete `CMD(FLUSH)` 20 vezes, uma por 2·GRTT (RFC 5740 §4.2.3.1). Acabado
o envio a taxa volta a 8 kbit/s e o GRTT anunciado nunca fica abaixo do tempo de um segmento a essa
taxa (≈1 s), por isso o *flush* demora 35 a 40 s seja qual for a largura de banda (RFC 5740 §5.5.1); com a fila de 1000 pacotes o GRTT chega a 8 s
e o *flush* a 173 s. A taxa de envio tira-se do `tx.log` (`scripts/dados_poster.py`); a captura é
feita num recetor, depois das ligações limitadas, e só mostra o débito à chegada.

## Limitações conhecidas

- Nos dois cenários o multicast é inundado ao nível 2 (bridges); não há routers nem encaminhamento multicast (IGMP *snooping*, PIM).
- O Mininet corre dentro de um contentor privilegiado, com *Linux bridges* em vez de Open vSwitch.
- As perdas e o atraso de uma ligação aplicam-se nos dois sentidos: os NACK também se perdem.
- As perdas são independentes por pacote; não se testaram perdas em rajada.
- Na supressão de NACK (E3) os recetores do ramo mau perdem exatamente os mesmos pacotes e estão a poucos milissegundos uns dos outros: é o caso mais favorável. Os pontos K = 0 e K = 1 ficam fora do que a RFC 5740 recomenda para *multicast* (K = 4).
- Na E4 não há tráfego concorrente nem um gargalo num só ramo: mede-se o ajuste a um limite de banda, não a equidade com TCP.
- Ficheiros de 1–2 MB, um só formato de bloco FEC (64 + 32), 3 a 10 repetições por ponto. A mesma configuração (10 % de perdas, 50 ms, sem paridade proativa) deu 13,9, 13,4 e 13,2 s em três campanhas: juntas, 13,4 s com desvio-padrão 1,2 s (n = 20).
- A comparação «paridade contra reenvio de originais» é calculada a partir das perdas registadas, não é uma medição de duas configurações.
- Com 10 e 50 ms de atraso o GRTT anunciado pelo emissor fica em 0,17–0,23 s, acima do RTT real, e é
  ele que fixa a espera dos NACK (até K·GRTT): o tempo no ramo mau quase não muda (13,0 e 13,2 s,
  10 repetições; 11,0–17,6 s entre repetições). Com 100 ms o GRTT sobe pouco (≈0,23 s) e com 200 ms
  passa a ≈0,42 s: só aí o ramo mau fica claramente mais lento (19,5 s).
