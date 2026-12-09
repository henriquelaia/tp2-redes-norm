#!/usr/bin/env bash
# Corre uma experiência NORM em Mininet (dentro de um contentor privilegiado).
#   scripts/mininet.sh <nome> [opções]      -> ver: scripts/mininet.sh x --help
set -euo pipefail
cd "$(dirname "$0")/.."
# Git Bash (Windows): não converter os caminhos dos contentores; RAIZ fica no formato C:/...
export MSYS_NO_PATHCONV=1
RAIZ=$(pwd -W 2>/dev/null || pwd)
docker image inspect norm-lab:latest >/dev/null 2>&1 || docker compose build
docker image inspect norm-mininet:latest >/dev/null 2>&1 || docker build -q -t norm-mininet:latest mininet
docker run --rm --privileged -e SHELL=/bin/bash \
  -v "$RAIZ/resultados:/lab" -v "$RAIZ/scripts:/scripts:ro" -v "$RAIZ/mininet:/mininet:ro" \
  norm-mininet:latest python3 /mininet/norm_mininet.py "$@" 2>&1 | grep -v "bridge-nf-call\|resource limits"
