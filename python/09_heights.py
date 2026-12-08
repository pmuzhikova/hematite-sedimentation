"""09. Высоты.

Плотность на высотах 20, 100 и 180 мм от дна.

Запуск:

    py -3.12 python/09_heights.py
"""

from _boot import load, plots, show_path

data = load()
plots.plot_heights(data)
show_path(plots.FIG_DIR / "09_высоты.png")
