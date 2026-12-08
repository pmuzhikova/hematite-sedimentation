"""12. Диаметры Стокса.

Эквивалентный диаметр сферы, оседающей с той же скоростью.

Запуск:

    py -3.12 python/12_stokes.py
"""

from _boot import load, plots, show_path

data = load()
plots.plot_stokes(data)
show_path(plots.FIG_DIR / "12_диаметры_Стокса.png")
