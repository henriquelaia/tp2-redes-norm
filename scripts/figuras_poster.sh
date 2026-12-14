#!/usr/bin/env bash
# Gera as figuras da primeira versão do póster (PNG, letra maior) em resultados/poster/. Precisa do Docker.
set -euo pipefail
cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1
RAIZ=$(pwd -W 2>/dev/null || pwd)
P() { docker run --rm -e TITULOS=curtos -e ESCALA="${ESCALA:-1.35}" -e ALTURA="${ALTURA:-1.2}" -v "$RAIZ/resultados:/lab" \
        -v "$RAIZ/scripts:/scripts:ro" -w /lab norm-lab:latest python3 /scripts/figura_poster.py "$@"; }
ALTURA=1.0 P /scripts/graficos.py mn-perdas perda_mau "Perda no ramo mau (%)"
P /scripts/graficos.py mn-fec auto "Paridade proativa por bloco (segmentos)"
P /scripts/graficos.py mn-backoff backoff "Factor de backoff dos NACK (k)"
ALTURA=1.0 P /scripts/figura_fec_retx.py /lab/fec-vs-retx.csv /lab/fec-vs-retx.png
ALTURA=0.92 P /scripts/figura_supressao.py /lab/mn-backoff-4-r1 /lab/mn-backoff-0-r1 /lab/supressao-captura-v2.png
P /scripts/figura_esquema_supressao.py /lab/supressao-esquema.png
# As figuras do póster atual não passam por aqui: scripts/dados_poster.py escreve os dados e o LaTeX desenha-as.
ls -1 resultados/poster
