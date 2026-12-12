#!/usr/bin/env bash
# Corre uma série de experiências que varia UM parâmetro e gera os gráficos.
#
# Cenário principal (Mininet, topologia com ramo bom e ramo mau):
#   scripts/campanha.sh mn-perdas | mn-fec | mn-supressao | mn-backoff | mn-atraso | mn-cc | mn-cc-fila | mn-todas
# Cenário de controlo (rede única em Docker):
#   scripts/campanha.sh perdas | fec | supressao | cc | todas
#
#   REP=5 scripts/campanha.sh mn-fec     -> 5 repetições por ponto (média e mín–máx no gráfico)
#   INI=4 REP=5 scripts/campanha.sh mn-perdas  -> só as repetições 4 e 5 (mantém as que já existem)
set -euo pipefail
cd "$(dirname "$0")/.."
# Git Bash (Windows): não converter os caminhos dos contentores; RAIZ fica no formato C:/...
export MSYS_NO_PATHCONV=1
RAIZ=$(pwd -W 2>/dev/null || pwd)
REP=${REP:-1}
INI=${INI:-1}
E() { local nome=$1; shift; for r in $(seq "$INI" "$REP"); do scripts/experiencia.sh "$nome-r$r" "$@"; done; }
M() { local nome=$1; shift; for r in $(seq "$INI" "$REP"); do scripts/mininet.sh "$nome-r$r" "$@"; done; }
G() { docker run --rm -v "$RAIZ/resultados:/lab" -v "$RAIZ/scripts:/scripts:ro" norm-lab:latest \
        python3 /scripts/graficos.py "$@"; }

# ---- Mininet ----------------------------------------------------------------
mn_perdas() {     # Fiabilidade: perdas crescentes na ligação do ramo mau
  for p in 0 2 5 10 20 30; do M mn-perdas-$p --perda-mau $p; done
  G mn-perdas perda_mau "Perda no ramo mau (%)"
}
mn_fec() {        # FEC proactivo com 10 % de perdas no ramo mau
  for a in 0 4 8 12 16; do M mn-fec-$a --perda-mau 10 --auto $a; done
  G mn-fec auto "Paridade proactiva por bloco (segmentos)"
}
mn_supressao() {  # Mais receptores atrás da mesma ligação com perdas -> mais NACK?
  for n in 1 2 4 6 8; do M mn-supressao-$n --perda-mau 5 --por-ramo $n; done
  G mn-supressao por_ramo "Receptores em cada ramo"
}
mn_backoff() {    # Supressão de NACK: efeito do factor de backoff, com 8 receptores atrás da ligação com perdas
  for k in 0 1 2 4 8; do M mn-backoff-$k --perda-mau 5 --por-ramo 8 --backoff $k; done
  G mn-backoff backoff "Factor de backoff dos NACK (k)"
}
mn_atraso() {     # Receptores heterogéneos: o atraso do ramo mau prejudica o ramo bom?
  for d in 10 50 100 200; do M mn-atraso-$d --perda-mau 10 --atraso-mau ${d}ms; done
  G mn-atraso atraso_mau "Atraso da ligação do ramo mau (ms)"
}
mn_cc() {         # Controlo de congestionamento com ligações de largura de banda diferente
  for l in 0.5 1 2; do M mn-cc-$l --perda-mau 0 --cc on --largura $l --tamanho 1000000; done
  G mn-cc largura "Largura de banda das ligações (Mbit/s)"
}
mn_cc_fila() {    # O mesmo com filas curtas (20 pacotes): o ficheiro já não cabe na fila e há perdas
  for l in 0.5 1 2; do M mn-ccfila-$l --perda-mau 0 --cc on --largura $l --tamanho 1000000 --fila 20; done
  G mn-ccfila largura "Largura de banda das ligações (Mbit/s)"
}

# ---- Docker, rede única -----------------------------------------------------

perdas() {     # Fiabilidade: o que custa recuperar de perdas independentes?
  for p in 0 2 5 10 20 30; do E perdas-$p --receptores 3 --perda $p; done
  G perdas perda "Perda por receptor (%)"
}
fec() {        # FEC proactivo: paridade enviada à partida troca largura de banda por NACKs
  for a in 0 4 8 12 16; do E fec-$a --receptores 3 --perda 10 --auto $a; done
  G fec auto "Paridade proactiva por bloco (segmentos)"
}
supressao() {  # Escalabilidade: os NACK crescem com o número de receptores?
  for n in 1 2 4 8 12; do E supressao-$n --receptores $n --perda-comum 5 --atraso 20; done
  G supressao receptores "Número de receptores"
}
cc() {         # Controlo de congestionamento: a taxa adapta-se ao gargalo?
  for l in 500 1000 2000; do E cc-$l --receptores 3 --cc on --largura $l --tamanho 1000000; done
  G cc largura "Largura de banda do gargalo (kbit/s)"
}

case "${1:-}" in
  mn-perdas|mn-fec|mn-supressao|mn-backoff|mn-atraso|mn-cc|mn-cc-fila) "${1//-/_}";;
  mn-todas) mn_perdas; mn_fec; mn_supressao; mn_backoff; mn_atraso; mn_cc;;
  perdas|fec|supressao|cc) "$1";;
  todas) perdas; fec; supressao; cc;;
  *) sed -n '2,10p' "$0"; exit 1;;
esac
