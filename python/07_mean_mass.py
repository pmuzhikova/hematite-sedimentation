"""07. Среднее и масса.

Средняя плотность и интегральная масса в рабочей области.

Запуск:

    py -3.12 python/07_mean_mass.py
"""

from _boot import load, plots, show_path

data = load()
plots.plot_mean_mass(data)
show_path(plots.FIG_DIR / "07_среднее_и_масса.png")
