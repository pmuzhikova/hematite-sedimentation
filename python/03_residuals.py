"""03. Остатки калибровки.

Насколько точки отклоняются от прямой; ошибка в мг/л и RMSE.

Запуск:

    py -3.12 python/03_residuals.py
"""

from _boot import load, plots, show_path

data = load()
plots.plot_calibration_residuals(data)
show_path(plots.FIG_DIR / "03_остатки_калибровки.png")
