#!/usr/bin/env bash
# Gera poster/latex/poster.pdf (A2 vertical): extrai os dados das figuras de resultados/ e compila com o tectonic.
#   As figuras são desenhadas pelo LaTeX (pgfplots, figuras.tex) a partir de dados/*.dat.
#   poster.tex está desenhado à escala A0; a2.tex reduz o resultado para A2 (mesma proporção, metade).
set -euo pipefail
cd "$(dirname "$0")"
python3 ../../scripts/dados_poster.py
mkdir -p build
tectonic --keep-logs --outdir build poster.tex
tectonic --outdir build a2.tex
cp build/a2.pdf poster.pdf
echo "-> poster/latex/poster.pdf (A2)"
