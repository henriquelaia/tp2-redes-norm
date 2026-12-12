# Póster — Introdução, Conclusões e Referências

*Rascunho. As conclusões sobre o controlo de congestionamento (E4) ficam por escrever até a
experiência correr. Os números de E1/E6 já são os de 5 repetições.*

---

## Título

**NORM — multicast fiável por NACK: FEC, supressão de feedback e receptores heterogéneos**

Henrique Laia · Alexandre Santos · Daniel Basílio — Redes, TP2, dezembro de 2026

## Introdução e objectivos do protocolo

**O problema.** Enviar o mesmo conteúdo a muitos receptores de uma só vez pede multicast, e o
multicast corre sobre UDP, que perde pacotes. A solução do TCP (cada receptor confirma tudo o
que recebe) não serve: com N receptores, o emissor recebe N confirmações por pacote, a
chamada **implosão de feedback**.

**A resposta do NORM** (*NACK-Oriented Reliable Multicast*, RFC 5740, IETF, 2009):

- **Silêncio por omissão.** Os receptores só falam quando lhes falta alguma coisa (NACK).
- **Reparação por FEC.** O emissor responde com segmentos de paridade Reed–Solomon: um mesmo
  pacote repara perdas diferentes em receptores diferentes.
- **Supressão de NACK.** Cada receptor espera um tempo aleatório antes de pedir; quem ouve um
  pedido igual ao seu cala-se.
- **Controlo de congestionamento** (NORM-CC), para conviver com o TCP na mesma rede.
- **Sem ligação.** Não há *handshake*; um receptor pode juntar-se a meio da transmissão.

**Onde se usa.** Distribuição de ficheiros e de fluxos de dados para grupos, ligações com perdas
elevadas e ligações por satélite ou com canal de retorno limitado. A
implementação de referência é do Naval Research Laboratory (EUA) e o ZeroMQ inclui um
transporte NORM.

**Objectivo deste trabalho.** Pôr a implementação de referência a correr numa topologia emulada
e medir cada mecanismo: o ficheiro chega íntegro com perdas? Quanto custa? O feedback cresce
com o número de receptores? Um receptor mau prejudica os bons?

*Figura sugerida:* à esquerda, N receptores a enviar ACK ao emissor (implosão); à direita, o
NORM, com um só NACK e uma reparação de paridade que serve a todos.

---

## Conclusões

1. **Fiável até 30 % de perdas.** O ficheiro chegou íntegro (SHA-256) a todos os receptores em
   todas as execuções. O custo cresce com a perda: 1,11× os pacotes mínimos com 10 % e 1,47×
   com 30 %.
2. **Reparar é enviar paridade.** Em nenhuma experiência foi preciso reenviar originais: a paridade
   disponível por bloco chegou sempre. O NORM só reenvia originais quando a esgota (RFC 5740, §5.4.2).
3. **A FEC proactiva troca largura de banda por tempo.** Com 12 segmentos de paridade por bloco
   os NACK caem de 7,6 para 1,0 e o ramo mau termina 3,5 s mais cedo, mas todos recebem 19 % de
   pacotes a mais, incluindo quem não perde nada.
4. **O feedback não cresce com o grupo.** De 1 para 8 receptores atrás da mesma ligação com
   perdas, os NACK enviados passam de 5,8 para 7,0; sem backoff seriam 187.
5. **O backoff tem um custo.** Mais espera dá menos NACK e mais atraso; o valor por omissão
   (4 × GRTT) fica com quase toda a supressão por pouco tempo a mais.
6. **Um ramo mau atrasa pouco o bom.** Com taxa fixa, as reparações ocupam tempo de emissão: o
   ramo sem perdas demora mais 2,2 s quando o outro tem 30 % de perdas. O atraso do ramo mau,
   esse, não afecta o bom.
7. **O GRTT manda nos tempos.** A espera dos NACK e a do emissor dependem do GRTT anunciado, que
   começa alto e só desce devagar; por isso entre 10 e 100 ms de atraso as diferenças ficam
   dentro do ruído, e só com 200 ms o ramo mau fica claramente mais lento.
8. **Controlo de congestionamento (E4):** *por escrever.*

**Limitações.** Multicast inundado ao nível 2, sem encaminhamento multicast; perdas independentes,
sem rajadas; grupos até 16 receptores; um só emissor a enviar um ficheiro.

**Trabalho futuro.** Perdas em rajada, receptores silenciosos (só FEC, sem NACK), envio de fluxos
em vez de ficheiros e grupos maiores.

---

## Referências

1. B. Adamson, C. Bormann, M. Handley, J. Macker. *NACK-Oriented Reliable Multicast (NORM)
   Transport Protocol.* RFC 5740, IETF, novembro de 2009.
2. B. Adamson, C. Bormann, M. Handley, J. Macker. *Multicast Negative-Acknowledgment (NACK)
   Building Blocks.* RFC 5401, IETF, novembro de 2008.
3. J. Lacan, V. Roca, J. Peltotalo, S. Peltotalo. *Reed-Solomon Forward Error Correction (FEC)
   Schemes.* RFC 5510, IETF, abril de 2009.
4. M. Watson, M. Luby, L. Vicisano. *Forward Error Correction (FEC) Building Block.* RFC 5052,
   IETF, agosto de 2007.
5. J. Widmer, M. Handley. *TCP-Friendly Multicast Congestion Control (TFMCC): Protocol
   Specification.* RFC 4654, IETF, agosto de 2006.
6. J. Nonnenmacher, E. W. Biersack. *Scalable Feedback for Large Groups.* IEEE/ACM Transactions
   on Networking, 7(3), 1999.
7. U.S. Naval Research Laboratory. *NORM: implementação de referência, User Guide e Developer's
   Guide.* https://github.com/USNavalResearchLaboratory/norm
8. B. Lantz, B. Heller, N. McKeown. *A Network in a Laptop: Rapid Prototyping for
   Software-Defined Networks.* ACM HotNets, 2010. (Mininet)

Ferramentas: Mininet, Docker, `tc netem`, `tcpdump`, Wireshark/`tshark`, Python e Matplotlib.
