#!/usr/bin/env bash
# Corre UMA experiência NORM: 1 emissor envia um ficheiro em multicast a N receptores.
# Guarda registos, captura de tráfego e um resumo em resultados/<nome>/.
#
# Exemplo:  scripts/experiencia.sh perda10 --receptores 3 --perda 10
set -euo pipefail
cd "$(dirname "$0")/.."
# Git Bash (Windows): não converter os caminhos dos contentores; RAIZ fica no formato C:/...
export MSYS_NO_PATHCONV=1
RAIZ=$(pwd -W 2>/dev/null || pwd)

uso() { cat <<'U'
uso: scripts/experiencia.sh <nome> [opções]
  --receptores N     número de receptores                       (3)
  --tamanho BYTES    tamanho do ficheiro a enviar               (2000000)
  --taxa BPS         taxa de envio do emissor, bits/s           (2000000)
  --perda P          % de perda INDEPENDENTE em cada receptor   (0)   [iptables]
  --perda-comum P    % de perda à saída do emissor, igual p/ todos (0) [netem]
  --atraso MS        atraso em cada sentido, ms                 (0)   [netem]
  --largura KBIT     limite de largura de banda no emissor      (sem limite) [netem]
  --cc on|off        controlo de congestionamento NORM-CC       (off)
  --bloco N          segmentos de dados por bloco FEC           (64)
  --paridade N       segmentos de paridade calculados por bloco (32)
  --auto N           paridade enviada proactivamente por bloco  (0)
  --backoff K        factor de backoff dos NACK                 (4)
  --extra "..."      opções adicionais passadas ao emissor
U
exit 1; }

[ $# -ge 1 ] || uso
NOME=$1; shift
[[ $NOME =~ ^[A-Za-z0-9._-]+$ ]] || uso
N=3 TAM=2000000 TAXA=2000000 PERDA=0 PCOMUM=0 ATRASO=0 LARGURA="" CC=off
BLOCO=64 PARIDADE=32 AUTO=0 BACKOFF=4 EXTRA=""
while [ $# -gt 0 ]; do
  case $1 in
    --receptores) N=$2;; --tamanho) TAM=$2;; --taxa) TAXA=$2;; --perda) PERDA=$2;;
    --perda-comum) PCOMUM=$2;; --atraso) ATRASO=$2;; --largura) LARGURA=$2;; --cc) CC=$2;;
    --bloco) BLOCO=$2;; --paridade) PARIDADE=$2;; --auto) AUTO=$2;; --backoff) BACKOFF=$2;;
    --extra) EXTRA=$2;; *) uso;;
  esac; shift 2
done

GRUPO=224.1.2.3/6003
DIR=resultados/$NOME            # visto do anfitrião
LAB=/lab/$NOME                  # o mesmo, visto dos contentores
DC="docker compose"
rx() { local i=$1; shift; $DC exec -T --index "$i" receptor "$@"; }
tx() { $DC exec -T emissor "$@"; }

rm -rf "$DIR"; mkdir -p "$DIR"
$DC up -d --scale receptor="$N" >/dev/null 2>&1

# Ficheiro de teste (conteúdo aleatório, para a verificação por SHA-256 ter significado)
tx sh -c "rm -f /tmp/tx.log; head -c $TAM /dev/urandom > /tmp/dados.bin"
SHA=$(tx sha256sum /tmp/dados.bin | cut -d' ' -f1)

# --- Condições de rede -------------------------------------------------------
NETEM=""
[ "$ATRASO" != 0 ] && NETEM="$NETEM delay ${ATRASO}ms"
[ "$PCOMUM" != 0 ] && NETEM="$NETEM loss ${PCOMUM}%"
[ -n "$LARGURA" ]  && NETEM="$NETEM rate ${LARGURA}kbit"
tx sh -c "tc qdisc del dev eth0 root 2>/dev/null; [ -z '$NETEM' ] || tc qdisc add dev eth0 root netem $NETEM"
for i in $(seq "$N"); do
  rx "$i" sh -c "
    pkill -x norm 2>/dev/null; pkill tcpdump 2>/dev/null; rm -rf /tmp/rx /tmp/rx.log; mkdir -p /tmp/rx
    tc qdisc del dev eth0 root 2>/dev/null
    [ '$ATRASO' = 0 ] || tc qdisc add dev eth0 root netem delay ${ATRASO}ms
    iptables -F INPUT
    [ '$PERDA' = 0 ] || iptables -A INPUT -p udp --dport 6003 -m statistic --mode random \
        --probability \$(awk 'BEGIN{print $PERDA/100}') -j DROP"
done

# --- Receptores e captura ----------------------------------------------------
# Os registos vão para /tmp dentro do contentor (rápido) e só no fim são copiados.
for i in $(seq "$N"); do
  $DC exec -T -d --index "$i" receptor sh -c \
    "exec norm addr $GRUPO interface eth0 rxcachedir /tmp/rx/ backoff $BACKOFF debug 3 trace on log /tmp/rx.log"
done
# Captura no receptor 1: vê o que chega depois das perdas do emissor e os NACK de todos (multicast).
$DC exec -T -d --index 1 receptor sh -c "exec tcpdump -i eth0 -s 128 -w /tmp/cap.pcap udp port 6003 2>/dev/null"
sleep 2

# --- Emissor -----------------------------------------------------------------
echo ">> $NOME: $N receptores, perda=$PERDA% comum=$PCOMUM% atraso=${ATRASO}ms auto=$AUTO cc=$CC"
tx sh -c "norm addr $GRUPO interface eth0 sendfile /tmp/dados.bin rate $TAXA cc $CC \
  block $BLOCO parity $PARIDADE auto $AUTO backoff $BACKOFF gsize $N $EXTRA \
  oneshot debug 2 trace on log /tmp/tx.log" >/dev/null 2>&1 || true
sleep 2

# --- Recolha -----------------------------------------------------------------
tx sh -c "mkdir -p $LAB; cp /tmp/tx.log $LAB/"
rx 1 sh -c "pkill tcpdump; sleep 0.5; cp /tmp/cap.pcap $LAB/"
: > "$DIR/integridade.txt"
for i in $(seq "$N"); do
  rx "$i" sh -c "pkill -x norm; sleep 0.2; cp /tmp/rx.log $LAB/rx$i.log
    echo rx$i \$(sha256sum /tmp/rx/dados.bin 2>/dev/null | cut -d' ' -f1) \
         \$(iptables -L INPUT -v -n -x | awk '/DROP/{print \$1}')" >> "$DIR/integridade.txt"
done

cat > "$DIR/parametros.txt" <<P
nome=$NOME
receptores=$N
tamanho=$TAM
taxa=$TAXA
perda=$PERDA
perda_comum=$PCOMUM
atraso=$ATRASO
largura=$LARGURA
cc=$CC
bloco=$BLOCO
paridade=$PARIDADE
auto=$AUTO
backoff=$BACKOFF
extra=$EXTRA
sha256=$SHA
P

tx python3 /scripts/analisar.py "$LAB"
