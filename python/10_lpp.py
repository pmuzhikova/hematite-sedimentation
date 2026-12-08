"""10. ЛПП.

Линии постоянной плотности, их положение x(t) и скорости.

Запуск:

    py -3.12 python/10_lpp.py
"""

from _boot import load, plots, show_path

data = load()
plots.plot_lpp(data)
show_path(plots.FIG_DIR / "10_ЛПП.png")
