"""11. Скорости.

Три определения скорости: средняя, поток массы, изолинии.

Запуск:

    py -3.12 python/11_speeds.py
"""

from _boot import load, plots, show_path

data = load()
plots.plot_speeds(data)
show_path(plots.FIG_DIR / "11_скорости.png")
