"""04. Развёртка.

Цветовая кимограмма «высота–время»: как столб светлеет сверху вниз.

Запуск:

    py -3.12 python/04_kymogram.py
"""

from _boot import load, plots, show_path

data = load()
plots.plot_kymogram(data)
show_path(plots.FIG_DIR / "04_развёртка.png")
