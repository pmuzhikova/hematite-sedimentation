"""08. Градиенты.

Производные ∂ρ/∂x и ∂ρ/∂t; слабый градиент — нет резкого фронта.

Запуск:

    py -3.12 python/08_gradients.py
"""

from _boot import load, plots, show_path

data = load()
plots.plot_gradients(data)
show_path(plots.FIG_DIR / "08_градиенты.png")
