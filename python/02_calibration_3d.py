"""02. Калибровка в BGR.

Облако цветов эталонов и главная ось SVD; видно, что цвет почти одномерен.

Запуск:

    py -3.12 python/02_calibration_3d.py
"""

from _boot import load, plots, show_path

data = load()
plots.plot_calibration_3d(data)
show_path(plots.FIG_DIR / "02_калибровка_3d.png")
