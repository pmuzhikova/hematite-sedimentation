"""06. Профили.

Профили ρ(x) в моменты 0, 1, 2, 4 и 6 ч; низ плотнее верха.

Запуск:

    py -3.12 python/06_profiles.py
"""

from _boot import load, plots, show_path

data = load()
plots.plot_profiles(data)
show_path(plots.FIG_DIR / "06_профили.png")
