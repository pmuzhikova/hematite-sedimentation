"""05. Карта плотности.

Поле ρ(x, t) после калибровки каждого пикселя полосы.

Запуск:

    py -3.12 python/05_density_map.py
"""

from _boot import load, plots, show_path

data = load()
plots.plot_density_map(data)
show_path(plots.FIG_DIR / "05_карта_плотности.png")
