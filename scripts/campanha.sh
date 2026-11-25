#!/usr/bin/env bash
# Corre uma série de experiências que varia UM parâmetro e gera os gráficos.
#   scripts/campanha.sh perdas | fec | supressao | cc | todas
#   REP=5 scripts/campanha.sh perdas     -> 5 repetições por ponto (média e mín–máx no gráfico)
set -euo pipefail
cd "$(dirname "$0")/.."
REP=${REP:-1}
E() { local nome=$1; shift; for r in $(seq "$REP"); do scripts/experiencia.sh "$nome-r$r" "$@"; done; }
G() { docker compose exec -T emissor python3 /scripts/graficos.py "$@"; }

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
  perdas|fec|supressao|cc) "$1";;
  todas) perdas; fec; supressao; cc;;
  *) echo "uso: $0 perdas|fec|supressao|cc|todas"; exit 1;;
esac
