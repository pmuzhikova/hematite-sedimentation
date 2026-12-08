"""01. Калибровка.

Шесть эталонов, проекция цвета t и прямая ρ = k·t + b.

Запуск:

    py -3.12 python/01_calibration.py
"""

from _boot import load, plots, show_path

data = load()
plots.plot_calibration(data)
show_path(plots.FIG_DIR / "01_калибровка.png")
