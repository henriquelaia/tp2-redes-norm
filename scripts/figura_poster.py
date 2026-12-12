#!/usr/bin/env python3
"""Corre um script de figura em "modo póster": letra maior em relação à figura.

uso (dentro do contentor): ESCALA=1.5 figura_poster.py <script.py> [argumentos do script...]
Reduz o tamanho da figura (polegadas) pelo factor ESCALA e aumenta o dpi na mesma proporção:
a imagem fica com os mesmos píxeis, mas o texto (em pontos) fica ESCALA vezes maior.
Grava em /lab/poster/<nome do ficheiro>, sem tocar nas figuras originais.
"""
import os, runpy, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.figure as mf

F = float(os.environ.get("ESCALA", "1.5"))
SAIDA = os.environ.get("SAIDA", "/lab/poster")
_init, _save = mf.Figure.__init__, mf.Figure.savefig


def init(self, figsize=None, dpi=None, *a, **k):
    if figsize is not None:
        figsize = (figsize[0] / F, figsize[1] / F * float(os.environ.get("ALTURA", "1.25")))
    if dpi is not None:
        dpi = dpi * F
    _init(self, figsize, dpi, *a, **k)


def save(self, fname, *a, **k):
    os.makedirs(SAIDA, exist_ok=True)
    return _save(self, os.path.join(SAIDA, os.path.basename(str(fname))), *a, **k)


mf.Figure.__init__, mf.Figure.savefig = init, save

# Os scripts também escrevem tabelas (.csv): vão para SAIDA, para não mexer nas originais.
import builtins
_open = builtins.open


def abrir(f, modo="r", *a, **k):
    if isinstance(f, str) and any(c in modo for c in "wa") and f.startswith("/lab/"):
        os.makedirs(SAIDA, exist_ok=True)
        f = os.path.join(SAIDA, os.path.basename(f))
    return _open(f, modo, *a, **k)


builtins.open = abrir
script = sys.argv[1]
sys.argv = sys.argv[1:]
runpy.run_path(script, run_name="__main__")
