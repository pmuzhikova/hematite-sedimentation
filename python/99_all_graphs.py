"""99. Все 12 графиков подряд.

Запуск:

    py -3.12 python/99_all_graphs.py

Скрипт использует уже готовые функции из `src/plots.py`, поэтому каждый
график можно запускать и отдельно — файлами 01…12.
"""

from _boot import load, plots

FUNCTIONS = [
    plots.plot_calibration,
    plots.plot_calibration_3d,
    plots.plot_calibration_residuals,
    plots.plot_kymogram,
    plots.plot_density_map,
    plots.plot_profiles,
    plots.plot_mean_mass,
    plots.plot_gradients,
    plots.plot_heights,
    plots.plot_lpp,
    plots.plot_speeds,
    plots.plot_stokes,
]

data = load()
for function in FUNCTIONS:
    print("Строю:", function.__name__)
    function(data)

print("Готово. Все графики:", plots.FIG_DIR)
