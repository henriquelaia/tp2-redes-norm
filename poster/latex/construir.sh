#!/usr/bin/env bash
# Gera poster/latex/poster.pdf: copia as figuras do póster e compila com o tectonic.
#   (as figuras vêm de scripts/figuras_poster.sh, que precisa do Docker)
set -euo pipefail
cd "$(dirname "$0")"
cp ../../resultados/poster/*.png img/
tectonic --keep-logs poster.tex
echo "-> poster/latex/poster.pdf"
