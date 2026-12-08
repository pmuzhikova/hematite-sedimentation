"""Все графики проекта: код, формулы и пояснения.

Запуск:
    cd КОД
    py -3.12 10_plots.py

Что читает:
    calibration_summary.json   — точки калибровки, a, r0, k, b, R²
    calibration.json           — рабочая калибровка для карты плотности
    analysis_results.json      — численные результаты и скорости изолиний
    data/pre/*.png             — 355 вертикальных полос (270 × 1 × 3)

Что создаёт:
    РИСУНКИ/ГРАФИКИ/01_калибровка.png
    РИСУНКИ/ГРАФИКИ/02_калибровка_3d.png
    РИСУНКИ/ГРАФИКИ/03_остатки_калибровки.png
    РИСУНКИ/ГРАФИКИ/04_развёртка.png
    РИСУНКИ/ГРАФИКИ/05_карта_плотности.png
    РИСУНКИ/ГРАФИКИ/06_профили.png
    РИСУНКИ/ГРАФИКИ/07_среднее_и_масса.png
    РИСУНКИ/ГРАФИКИ/08_градиенты.png
    РИСУНКИ/ГРАФИКИ/09_высоты.png
    РИСУНКИ/ГРАФИКИ/10_ЛПП.png
    РИСУНКИ/ГРАФИКИ/11_скорости.png
    РИСУНКИ/ГРАФИКИ/12_диаметры_Стокса.png

Каждая функция ниже — отдельный график. Внутри есть комментарии,
которые объясняют не только «что делать», но и «зачем».
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

# В обычном скрипте нужен Agg, чтобы рисовать без окна.
# В ноутбуке (Colab, Jupyter) backend не трогаем — иначе график
# не покажется прямо в ячейке.
if "ipykernel" not in sys.modules:
    matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import gaussian_filter1d, median_filter

from common import (
    ETA_WATER,
    RHO_HEMATITE,
    RHO_WATER,
    get_png_names,
    imread_unicode,
    load_calibration,
    row_to_mm,
    r2_score,
)

ROOT = Path(__file__).resolve().parents[1]
FIG_DIR = ROOT / "РИСУНКИ" / "ГРАФИКИ"
PRE_DIR = ROOT / "data" / "pre"

# Единая палитра проекта.
CREAM = "#FAF7F2"
HEMATITE = "#7B1E1E"
ACCENT = "#C17850"
INK = "#2B2724"
MUTED = "#6E645F"
GRID = "#D8C8B8"

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.titlesize": 13,
        "axes.labelsize": 11,
        "figure.dpi": 150,
        "savefig.dpi": 200,
        "figure.facecolor": CREAM,
        "axes.facecolor": CREAM,
        "savefig.facecolor": CREAM,
        "text.color": INK,
        "axes.labelcolor": INK,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
    }
)


# ---------------------------------------------------------------------------
# Загрузка данных
# ---------------------------------------------------------------------------
def load_data() -> dict:
    """Читает всё, что нужно для графиков, и возвращает один словарь.

    Здесь важно не перепутать ориентацию:
      * rho       — как в файлах: строка 0 сверху, последняя строка снизу;
      * rho_plot  — перевёрнутая: строка 0 снизу, последняя сверху;
      * x_plot    — высота от дна вверх, 0 … 198 мм.
    Все графики, где по оси Y высота, строятся по rho_plot и x_plot.
    """
    calib_summary = json.loads(
        (ROOT / "calibration_summary.json").read_text(encoding="utf-8")
    )
    results = json.loads(
        (ROOT / "analysis_results.json").read_text(encoding="utf-8")
    )
    calib = load_calibration(ROOT)

    paths, times = get_png_names(PRE_DIR)
    if not paths:
        raise SystemExit(f"Нет полос в {PRE_DIR}")

    strips = [imread_unicode(path) for path in paths]
    # Каждый файл — (270, 1, 3). Склеиваем по времени: (270, 355, 3).
    scan_bgr = np.concatenate(strips, axis=1)
    t_h = np.asarray(times, dtype=float) / 3600.0

    rho = calib.density(scan_bgr.astype(float))  # (270, 355), г/л
    rho_plot = rho[::-1]                         # низ внизу
    x_mm = row_to_mm(scan_bgr.shape[0])          # убывает: 198 … 0
    x_plot = x_mm[::-1]                          # возрастает: 0 … 198
    scan_rgb = scan_bgr[:, :, ::-1][::-1]        # BGR → RGB, низ внизу

    # Сглаживание нужно только для поиска изолиний: оно убирает узкий
    # блик на высоте ~85–105 мм, но сохраняет общий градиент.
    rho_front = median_filter(rho_plot, size=(31, 1), mode="nearest")
    rho_front = gaussian_filter1d(
        rho_front, sigma=2.0, axis=0, mode="nearest"
    )

    return {
        "calib_summary": calib_summary,
        "results": results,
        "calib": calib,
        "scan_bgr": scan_bgr,
        "scan_rgb": scan_rgb,
        "t_h": t_h,
        "rho": rho,
        "rho_plot": rho_plot,
        "rho_front": rho_front,
        "x_mm": x_mm,
        "x_plot": x_plot,
    }


# ---------------------------------------------------------------------------
# Вспомогательные функции оформления
# ---------------------------------------------------------------------------
def style_axis(ax, grid_axis: str = "both") -> None:
    """Убирает верхнюю и правую рамки, добавляет светлую сетку."""
    ax.grid(alpha=0.25, ls=":", color=GRID, axis=grid_axis)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.tick_params(colors=INK, labelsize=9)


def map_limits(values: np.ndarray, symmetric: bool = False) -> tuple[float, float]:
    """Границы цветовой шкалы по 2-му и 98-му процентилям.

    Процентили, а не min/max: один выброс не должен «съедать» весь
    динамический диапазон карты.
    """
    finite = values[np.isfinite(values)]
    if symmetric:
        lim = float(np.percentile(np.abs(finite), 98))
        return -lim, lim
    lo, hi = np.percentile(finite, [2, 98])
    return float(lo), float(hi)


def save(fig, name: str) -> None:
    """Сохраняет рисунок в РИСУНКИ/ГРАФИКИ и закрывает фигуру."""
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    path = FIG_DIR / name
    fig.savefig(path, bbox_inches="tight", facecolor=CREAM)
    plt.close(fig)
    print(f"  {path.name}")


# ---------------------------------------------------------------------------
# 1. Калибровка: цвет → плотность
# ---------------------------------------------------------------------------
def plot_calibration(data: dict) -> None:
    """Строит калибровочную прямую ρ = k·t + b.

    t — проекция среднего цвета эталона на главную ось SVD:
        t = a · (BGR − r0)
    Точки — шесть эталонов, линия — линейная аппроксимация.
    """
    cal = data["calib_summary"]
    t = np.asarray(cal["t"], dtype=float)
    rho = np.asarray(cal["rho_true_g_per_l"], dtype=float)
    weights = np.asarray(cal["weights_g"], dtype=float)
    k = float(cal["k"])
    b = float(cal["b"])
    r2 = float(cal["r2"])

    fig, ax = plt.subplots(figsize=(7.2, 5.0))
    ax.scatter(
        t, rho, s=90, color=HEMATITE, edgecolor="white",
        linewidth=1.2, zorder=3, label="эталонные снимки",
    )
    tt = np.linspace(t.min() - 12, t.max() + 12, 200)
    ax.plot(tt, k * tt + b, color=ACCENT, lw=2.2, label="линейная аппроксимация")
    for ti, ri, wi in zip(t, rho, weights):
        ax.annotate(
            f"{wi:.2f} г", (ti, ri), textcoords="offset points",
            xytext=(8, -12), fontsize=9, color=MUTED,
        )
    ax.set_xlabel("параметр цвета $t$ (безразмерный)")
    ax.set_ylabel(r"плотность взвеси $\rho$, г/л")
    ax.set_title("Калибровка: цвет → плотность взвеси")
    ax.text(
        0.42, 0.03, "1 г/л = $10^{-3}$ г/см$^3$",
        transform=ax.transAxes, fontsize=8, color=MUTED,
        ha="center", va="bottom",
    )
    ax.grid(alpha=0.25, ls=":")
    ax.legend(frameon=False, loc="upper left")
    ax.text(
        0.97, 0.05,
        f"$\\rho = {k:.6f}\\,t + {b:.4f}$\n$R^2 = {r2:.5f}$",
        transform=ax.transAxes, va="bottom", ha="right", fontsize=11,
        bbox=dict(boxstyle="round,pad=0.35", fc="#F5EFE7", ec=GRID),
    )
    fig.tight_layout()
    save(fig, "01_калибровка.png")


# ---------------------------------------------------------------------------
# 2. Калибровка в пространстве BGR
# ---------------------------------------------------------------------------
def plot_calibration_3d(data: dict) -> None:
    """Показывает, почему калибровка одномерна.

    Шесть точек в пространстве B, G, R лежат почти на одной прямой.
    Именно поэтому три координаты можно заменить одной t.
    """
    cal = data["calib_summary"]
    bgr = np.asarray(cal["bgr_mean"], dtype=float)
    rho = np.asarray(cal["rho_true_g_per_l"], dtype=float)
    axis = np.asarray(cal["a"], dtype=float)
    r0 = np.asarray(cal["r0"], dtype=float)
    t = np.asarray(cal["t"], dtype=float)

    fig = plt.figure(figsize=(7.6, 5.8))
    ax = fig.add_subplot(111, projection="3d")
    sc = ax.scatter(
        bgr[:, 2], bgr[:, 1], bgr[:, 0],
        c=rho, cmap="YlOrBr", s=90, edgecolor=INK,
        linewidth=0.5, depthshade=False, zorder=3,
    )
    line_t = np.linspace(t.min(), t.max(), 50)
    line_bgr = r0 + line_t[:, None] * axis
    ax.plot(
        line_bgr[:, 2], line_bgr[:, 1], line_bgr[:, 0],
        color=HEMATITE, lw=2.0, label="главная ось (SVD)",
    )
    # В 3D подписи точек накладываются друг на друга, поэтому не подписываем
    # каждую точку: цвет и цветовая шкала уже показывают плотность.
    ax.set_xlabel("R")
    ax.set_ylabel("G")
    ax.set_zlabel("B")
    ax.set_title("Облако цветов эталонов в пространстве BGR")
    ax.legend(frameon=False, loc="upper left")
    ax.view_init(elev=22, azim=35)
    cbar = fig.colorbar(sc, ax=ax, pad=0.08, shrink=0.7)
    cbar.set_label(r"$\rho$, г/л")
    ax.text2D(
        0.02, 0.93, "точки — эталоны;\nцвет — плотность",
        transform=ax.transAxes, fontsize=9, color=MUTED, va="top",
    )
    fig.tight_layout()
    save(fig, "02_калибровка_3d.png")


# ---------------------------------------------------------------------------
# 3. Остатки калибровки
# ---------------------------------------------------------------------------
def plot_calibration_residuals(data: dict) -> None:
    """Показывает качество калибровки в единицах плотности.

    Остаток = ρ_истинное − ρ_по_прямой. Если точки лежат близко к нулю,
    линейная модель адекватна. RMSE — средняя квадратичная ошибка.
    """
    cal = data["calib_summary"]
    t = np.asarray(cal["t"], dtype=float)
    rho = np.asarray(cal["rho_true_g_per_l"], dtype=float)
    weights = np.asarray(cal["weights_g"], dtype=float)
    k = float(cal["k"])
    b = float(cal["b"])

    residual_mg = (rho - (k * t + b)) * 1000.0  # г/л → мг/л
    rmse_mg = float(np.sqrt(np.mean(residual_mg**2)))

    fig, ax = plt.subplots(figsize=(7.4, 4.4))
    bars = ax.bar(
        np.arange(len(weights)), residual_mg,
        color=[HEMATITE if v >= 0 else ACCENT for v in residual_mg],
        width=0.62,
    )
    ax.axhline(0, color=INK, lw=0.9)
    for bar, value in zip(bars, residual_mg):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            value + (1.5 if value >= 0 else -1.5),
            f"{value:+.1f}", ha="center",
            va="bottom" if value >= 0 else "top",
            fontsize=9, color=INK,
        )
    ax.set_xticks(np.arange(len(weights)))
    ax.set_xticklabels([f"{w:.2f}" for w in weights])
    ax.set_xlabel("навеска гематита, г")
    ax.set_ylabel("остаток, мг/л")
    ax.set_title("Остатки калибровки: отклонение от прямой")
    ax.text(
        0.97, 0.95,
        f"RMSE = {rmse_mg:.1f} мг/л\n$R^2$ = {float(cal['r2']):.5f}",
        transform=ax.transAxes, ha="right", va="top", fontsize=10,
        bbox=dict(boxstyle="round,pad=0.3", fc="#F5EFE7", ec=GRID),
    )
    style_axis(ax, grid_axis="y")
    fig.tight_layout()
    save(fig, "03_остатки_калибровки.png")


# ---------------------------------------------------------------------------
# 4. Пространственно-временная развёртка
# ---------------------------------------------------------------------------
def plot_kymogram(data: dict) -> None:
    """Исходная цветовая развёртка «высота–время».

    По горизонтали время, по вертикали высота, цвет — исходный цвет взвеси.
    Тёмное — много частиц, светлое — мало. Это ещё не плотность, а сырой
    сигнал, из которого потом считается ρ.
    """
    scan_rgb = data["scan_rgb"]
    t_h = data["t_h"]
    x_plot = data["x_plot"]

    fig, ax = plt.subplots(figsize=(10.0, 5.0))
    ax.imshow(
        scan_rgb, aspect="auto", origin="lower",
        extent=[0, t_h[-1], 0, x_plot[-1]], interpolation="nearest",
    )
    ax.set_xlabel("время $t$, ч")
    ax.set_ylabel("высота $x$, мм")
    ax.set_title("Пространственно-временная развёртка: исходный цвет")
    for th in np.arange(1, 7):
        ax.axvline(th, color="white", lw=0.6, alpha=0.35)
    ax.set_xlim(0, t_h[-1])
    ax.set_ylim(0, x_plot[-1])
    ax.text(
        0.02, 0.96, "темнее → больше частиц",
        transform=ax.transAxes, va="top", color="white", fontsize=10,
        bbox=dict(boxstyle="round,pad=0.25", fc="black", alpha=0.45, ec="none"),
    )
    fig.tight_layout()
    save(fig, "04_развёртка.png")


# ---------------------------------------------------------------------------
# 5. Карта плотности
# ---------------------------------------------------------------------------
def plot_density_map(data: dict) -> None:
    """Карта ρ(x,t): главный результат обработки.

    Каждый пиксель полосы переведён в г/л по калибровке. Белые линии —
    изолинии 0,4…0,8 г/л. Плавное просветление всего столба означает
    широкое полидисперсное оседание, а не один резкий фронт.
    """
    rho_plot = data["rho_plot"]
    rho_front = data["rho_front"]
    t_h = data["t_h"]
    x_plot = data["x_plot"]

    vmin, vmax = map_limits(rho_plot)
    fig, ax = plt.subplots(figsize=(10.0, 5.2))
    mesh = ax.pcolormesh(
        t_h, x_plot, rho_plot, shading="auto",
        cmap="viridis_r", vmin=vmin, vmax=vmax, rasterized=True,
    )
    levels = [0.4, 0.5, 0.6, 0.7, 0.8]
    cs = ax.contour(
        t_h, x_plot, rho_front, levels=levels,
        colors="white", linewidths=0.9, alpha=0.85,
    )
    ax.clabel(cs, fmt="%.1f", fontsize=8, inline=True)
    cbar = fig.colorbar(mesh, ax=ax, pad=0.015)
    cbar.set_label(r"$\rho$, г/л")
    ax.set_xlabel("время $t$, ч")
    ax.set_ylabel("высота $x$, мм")
    ax.set_title(r"Карта плотности взвеси $\rho(x,t)$")
    ax.set_xlim(0, t_h[-1])
    ax.set_ylim(0, x_plot[-1])
    fig.tight_layout()
    save(fig, "05_карта_плотности.png")


# ---------------------------------------------------------------------------
# 6. Профили по высоте
# ---------------------------------------------------------------------------
def plot_profiles(data: dict) -> None:
    """Профили ρ(x) в моменты 0, 1, 2, 4 и 6 ч.

    Правильная ориентация: rho_plot[0] — дно, x_plot[0] = 0 мм.
    Поэтому внизу кривые правее (плотнее), вверху левее (светлее).
    """
    rho_plot = data["rho_plot"]
    t_h = data["t_h"]
    x_plot = data["x_plot"]

    target_hours = [0.0, 1.0, 2.0, 4.0, 6.0]
    colors = ["#4A0F0F", "#7B1E1E", "#A33A2A", "#C17850", "#E0B08A"]
    fig, ax = plt.subplots(figsize=(7.4, 5.4))
    for target, color in zip(target_hours, colors):
        idx = int(np.argmin(np.abs(t_h - target)))
        ax.plot(
            rho_plot[:, idx], x_plot, color=color, lw=2.0,
            label=f"$t$ = {t_h[idx]:.1f} ч",
        )
    ax.set_xlabel(r"$\rho$, г/л")
    ax.set_ylabel("высота $x$, мм")
    ax.set_title("Профили плотности взвеси по высоте")
    ax.set_xlim(0.2, 1.02)
    ax.set_ylim(0, x_plot[-1])
    style_axis(ax)
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    fig.tight_layout()
    save(fig, "06_профили.png")


# ---------------------------------------------------------------------------
# 7. Средняя плотность и интегральная масса
# ---------------------------------------------------------------------------
def plot_mean_mass(data: dict) -> None:
    """Средняя плотность и масса в рабочей области.

    ρ̄(t) = (1/H)∫ρ dx,   M(t) = ∫ρ dx.
    Масса падает не потому, что вещество исчезло, а потому что частицы
    уходят вниз, за нижнюю границу ROI.
    """
    rho_plot = data["rho_plot"]
    t_h = data["t_h"]
    x_plot = data["x_plot"]

    rho_mean = rho_plot.mean(axis=0)
    mass = np.trapezoid(rho_plot, x_plot, axis=0)
    mass_rel = mass / mass[0] * 100.0

    coef_quad = np.polyfit(t_h, rho_mean, 2)
    fit_quad = np.polyval(coef_quad, t_h)
    r2_quad = r2_score(rho_mean, fit_quad)

    mass_coef = np.polyfit(t_h, mass_rel, 2)
    mass_fit = np.polyval(mass_coef, t_h)

    fig, axes = plt.subplots(1, 2, figsize=(11.0, 4.4))
    ax = axes[0]
    ax.plot(t_h, rho_mean, "o", ms=3.0, color=HEMATITE, alpha=0.55, label="данные")
    ax.plot(t_h, fit_quad, color=ACCENT, lw=2.0, label="квадратичная аппроксимация")
    ax.set_xlabel("время $t$, ч")
    ax.set_ylabel(r"средняя $\rho$, г/л")
    ax.set_title("Средняя плотность взвеси")
    ax.text(
        0.97, 0.95,
        f"$\\rho_0$ = {rho_mean[0]:.3f} г/л\n$\\rho_k$ = {rho_mean[-1]:.3f} г/л\n"
        f"$R^2$ = {r2_quad:.4f}",
        transform=ax.transAxes, ha="right", va="top", fontsize=9,
        bbox=dict(boxstyle="round,pad=0.3", fc="#F5EFE7", ec=GRID),
    )
    style_axis(ax)
    ax.legend(frameon=False, loc="lower left", fontsize=8)

    ax = axes[1]
    ax.plot(t_h, mass_rel, "o", ms=3.0, color=HEMATITE, alpha=0.55, label="данные")
    ax.plot(t_h, mass_fit, color=ACCENT, lw=2.0, label="квадратичная аппроксимация")
    ax.set_xlabel("время $t$, ч")
    ax.set_ylabel("масса в ROI, % от начальной")
    ax.set_title("Интегральная масса в рабочей области")
    ax.text(
        0.97, 0.95,
        f"осталось {mass_rel[-1]:.1f}%\nпотеря {100 - mass_rel[-1]:.1f}%",
        transform=ax.transAxes, ha="right", va="top", fontsize=9,
        bbox=dict(boxstyle="round,pad=0.3", fc="#F5EFE7", ec=GRID),
    )
    style_axis(ax)
    ax.legend(frameon=False, loc="lower left", fontsize=8)
    fig.tight_layout()
    save(fig, "07_среднее_и_масса.png")


# ---------------------------------------------------------------------------
# 8. Градиенты
# ---------------------------------------------------------------------------
def plot_gradients(data: dict) -> None:
    """Производные ∂ρ/∂x и ∂ρ/∂t.

    Подсказывают, где профиль меняется быстрее всего. Слабый вертикальный
    градиент — ещё один аргумент против одиночного резкого фронта.
    """
    rho_plot = data["rho_plot"]
    t_h = data["t_h"]
    x_plot = data["x_plot"]

    drho_dx = gaussian_filter1d(
        np.gradient(rho_plot, x_plot, axis=0), sigma=1.0, axis=0
    )  # г/(л·мм), слегка сглажено для читаемости
    drho_dt = gaussian_filter1d(
        np.gradient(rho_plot, t_h, axis=1), sigma=1.0, axis=1
    )  # г/(л·ч)

    fig, axes = plt.subplots(1, 2, figsize=(11.4, 4.6))
    for ax, values, title, unit in [
        (axes[0], drho_dx, r"$\partial\rho/\partial x$", "г/(л·мм)"),
        (axes[1], drho_dt, r"$\partial\rho/\partial t$", "г/(л·ч)"),
    ]:
        lim = map_limits(values, symmetric=True)
        mesh = ax.pcolormesh(
            t_h, x_plot, values, shading="auto", cmap="RdBu_r",
            vmin=lim[0], vmax=lim[1], rasterized=True,
        )
        cbar = fig.colorbar(mesh, ax=ax, pad=0.015)
        cbar.set_label(unit)
        ax.set_xlabel("время $t$, ч")
        ax.set_ylabel("высота $x$, мм")
        ax.set_title(title)
        ax.set_xlim(0, t_h[-1])
        ax.set_ylim(0, x_plot[-1])
    fig.tight_layout()
    save(fig, "08_градиенты.png")


# ---------------------------------------------------------------------------
# 9. Плотность на трёх высотах
# ---------------------------------------------------------------------------
def plot_heights(data: dict) -> None:
    """Как плотность падает со временем внизу, в середине и вверху.

    Все три кривые убывают, но нижняя остаётся выше: частицы приходят
    сверху и уходят вниз. Это не фронт, а распределённое просветление.
    """
    rho_plot = data["rho_plot"]
    t_h = data["t_h"]
    x_plot = data["x_plot"]

    heights = [20.0, 100.0, 180.0]
    rows = [int(np.argmin(np.abs(x_plot - h))) for h in heights]
    fig, ax = plt.subplots(figsize=(7.8, 4.8))
    for h, row, color in zip(heights, rows, [HEMATITE, ACCENT, "#D9A066"]):
        ax.plot(t_h, rho_plot[row], color=color, lw=2.0, label=f"$x$ = {h:.0f} мм")
    ax.set_xlabel("время $t$, ч")
    ax.set_ylabel(r"$\rho$, г/л")
    ax.set_title("Плотность взвеси на трёх высотах")
    ax.set_xlim(0, t_h[-1])
    style_axis(ax)
    ax.legend(frameon=False, loc="upper right")
    fig.tight_layout()
    save(fig, "09_высоты.png")


# ---------------------------------------------------------------------------
# 10. ЛПП — линии постоянной плотности
# ---------------------------------------------------------------------------
def lpp_positions(
    rho_front: np.ndarray, x_plot: np.ndarray, level: float
) -> np.ndarray:
    """Положение изолинии заданного уровня в каждый момент времени.

    Идём сверху вниз и берём ПЕРВОЕ пересечение уровня. Это важно:
    случайные пересечения из-за блика на 85–105 мм не должны считаться
    фронтом. Поэтому позиции внутри этого интервала отбрасываются.
    """
    positions = np.full(rho_front.shape[1], np.nan)
    for j in range(rho_front.shape[1]):
        column = rho_front[:, j]
        for i in range(len(column) - 1, 0, -1):
            a, b = column[i], column[i - 1]
            if (a - level) * (b - level) <= 0 and abs(a - b) > 1e-9:
                frac = (level - a) / (b - a)
                pos = x_plot[i] + frac * (x_plot[i - 1] - x_plot[i])
                if not (75.0 <= pos <= 110.0):
                    positions[j] = pos
                break
    return positions


def plot_lpp(data: dict) -> None:
    """ЛПП: линии постоянной плотности и их скорость.

    Слева — карта ρ(x,t) с изолиниями. Справа — высота каждой изолинии
    от времени. Наклон прямой x(t) даёт скорость dφ/dt.

    Вывод: ρ(φ(t),t) = const, поэтому dφ/dt = u. Разные уровни дают
    разные скорости, потому что взвесь полидисперсна.
    """
    rho_plot = data["rho_plot"]
    rho_front = data["rho_front"]
    t_h = data["t_h"]
    x_plot = data["x_plot"]

    levels = [0.60, 0.65, 0.70, 0.75, 0.80]
    colors = ["#4A0F0F", "#7B1E1E", "#A33A2A", "#C17850", "#D9A066"]

    fig, axes = plt.subplots(
        1, 2, figsize=(13.0, 5.2),
        gridspec_kw={"width_ratios": [1.25, 1.0]},
    )

    ax = axes[0]
    vmin, vmax = map_limits(rho_plot)
    mesh = ax.pcolormesh(
        t_h, x_plot, rho_plot, shading="auto",
        cmap="viridis_r", vmin=vmin, vmax=vmax, rasterized=True,
    )
    cs = ax.contour(
        t_h, x_plot, rho_front, levels=levels,
        colors="white", linewidths=1.0, alpha=0.9,
    )
    ax.clabel(cs, fmt="%.2f", fontsize=8, inline=True)
    cbar = fig.colorbar(mesh, ax=ax, pad=0.015)
    cbar.set_label(r"$\rho$, г/л")
    ax.set_xlabel("время $t$, ч")
    ax.set_ylabel("высота $x$, мм")
    ax.set_title("ЛПП на карте плотности")
    ax.set_xlim(0, t_h[-1])
    ax.set_ylim(0, x_plot[-1])
    ax.text(
        0.02, 0.96,
        r"$\rho(\varphi(t),t)=const$" + "\n" + r"$d\varphi/dt=u$",
        transform=ax.transAxes, va="top", color="white", fontsize=10,
        bbox=dict(boxstyle="round,pad=0.3", fc="black", alpha=0.45, ec="none"),
    )

    ax = axes[1]
    for level, color in zip(levels, colors):
        positions = lpp_positions(rho_front, x_plot, level)
        valid = np.isfinite(positions)
        if valid.sum() < 3:
            continue
        coef = np.polyfit(t_h[valid], positions[valid], 1)
        speed = -coef[0]  # положительная скорость вниз, мм/ч
        fit = np.polyval(coef, t_h[valid])
        ax.plot(t_h[valid], positions[valid], "o", ms=2.5, color=color, alpha=0.5)
        ax.plot(
            t_h[valid], fit, color=color, lw=1.8,
            label=rf"$\rho$ = {level:.2f}: {speed:.0f} мм/ч",
        )
    ax.set_xlabel("время $t$, ч")
    ax.set_ylabel("высота изолинии $x$, мм")
    ax.set_title("ЛПП: высота изолинии от времени")
    ax.set_ylim(0, x_plot[-1])
    style_axis(ax)
    ax.legend(frameon=False, fontsize=8, loc="lower left")
    fig.tight_layout()
    save(fig, "10_ЛПП.png")


# ---------------------------------------------------------------------------
# 11. Сравнение скоростей
# ---------------------------------------------------------------------------
def plot_speeds(data: dict) -> None:
    """Три определения скорости: средняя, поток массы, изолинии.

    Они не обязаны совпадать. Для монодисперсной взвеси были бы близки;
    разброс 20–300 мм/ч — признак полидисперсности и агрегации.
    """
    results = data["results"]
    h_mm = float(results["height_mm"])
    mass_slope = abs(float(results["mass_slope_initial_percent_per_h"])) / 100.0
    v_flux = mass_slope * h_mm
    v_mean = float(results["effective_velocity_mm_per_h"])
    levels = results["front_levels"]

    labels = [
        "средняя плотность\n(характерное время)",
        "поток массы\nчерез низ ROI",
    ]
    values = [v_mean, v_flux]
    colors = [HEMATITE, "#A33A2A"]
    for item in levels:
        labels.append(f"изолиния {item['level_g_per_l']:.2f} г/л")
        values.append(float(item["speed_mm_per_h"]))
        colors.append(ACCENT if item["level_g_per_l"] < 0.8 else "#D9A066")

    order = np.argsort(values)
    labels = [labels[i] for i in order]
    values = [values[i] for i in order]
    colors = [colors[i] for i in order]

    fig, ax = plt.subplots(figsize=(8.6, 4.8))
    bars = ax.barh(labels, values, color=colors, height=0.62)
    ax.set_xscale("log")
    ax.set_xlim(10, 500)
    ax.set_xlabel("скорость, мм/ч (логарифмическая шкала)")
    ax.set_title("Одной скорости нет: разные определения дают 20–300 мм/ч")
    for bar, value in zip(bars, values):
        ax.text(
            value * 1.08, bar.get_y() + bar.get_height() / 2,
            f"{value:.0f}", va="center", fontsize=10, color=INK,
        )
    ax.grid(axis="x", alpha=0.25, ls=":")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    fig.tight_layout()
    save(fig, "11_скорости.png")


# ---------------------------------------------------------------------------
# 12. Эквивалентные диаметры по Стоксу
# ---------------------------------------------------------------------------
def plot_stokes(data: dict) -> None:
    """Связь скорости оседания и эквивалентного диаметра.

    Формула Стокса:
        v = (ρ_p − ρ_f)·g·d² / (18η)
    Отсюда:
        d = sqrt(18ηv / ((ρ_p − ρ_f)·g))
    Это диаметр сферы, которая оседала бы с той же скоростью. Реальные
    частицы могут быть несферическими или агрегатами.
    """
    speeds_mm_h = np.array([20.0, 35.0, 174.0, 224.0, 265.0, 268.0, 298.0])
    labels = ["средняя", "поток", "0,60", "0,65", "0,70", "0,75", "0,80"]
    delta_rho = RHO_HEMATITE - RHO_WATER
    g = 9.81
    speeds_m_s = speeds_mm_h / 3.6e6
    diameters_um = np.sqrt(
        18.0 * ETA_WATER * speeds_m_s / (delta_rho * g)
    ) * 1e6

    fig, ax = plt.subplots(figsize=(8.4, 4.8))
    ax.plot(speeds_mm_h, diameters_um, "o-", color=HEMATITE, lw=1.8, ms=7)
    # Подписи с ручными смещениями: в правой части точки стоят близко,
    # поэтому 0,70 и 0,75 подписаны одной общей подписью.
    annotations = [
        (0, "средняя\n1,6 мкм", (8, 12), "left"),
        (1, "поток\n2,1 мкм", (8, 12), "left"),
        (2, "0,60\n4,6 мкм", (8, -18), "left"),
        (3, "0,65\n5,2 мкм", (-8, 24), "right"),
        (4, "0,70–0,75\n5,7 мкм", (-30, -38), "right"),
        (6, "0,80\n6,0 мкм", (10, 18), "left"),
    ]
    for index, text, offset, align in annotations:
        ax.annotate(
            text, (speeds_mm_h[index], diameters_um[index]),
            textcoords="offset points", xytext=offset,
            ha=align, fontsize=8, color=INK,
            arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.6),
        )
    ax.set_xscale("log")
    ax.set_xlim(15, 420)
    ax.set_ylim(1.2, 6.6)
    ax.set_xlabel("скорость оседания, мм/ч (логарифмическая шкала)")
    ax.set_ylabel("эквивалентный диаметр $d$, мкм")
    ax.set_title("Диаметры Стокса для разных скоростей")
    ax.grid(alpha=0.25, ls=":")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.text(
        0.03, 0.95,
        "вода 20 °C\n$\\rho_p$ = 5,2 г/см$^3$",
        transform=ax.transAxes, va="top", fontsize=9, color=MUTED,
    )
    fig.tight_layout()
    save(fig, "12_диаметры_Стокса.png")


# ---------------------------------------------------------------------------
# Точка входа
# ---------------------------------------------------------------------------
def main() -> None:
    print("Читаю данные...")
    data = load_data()
    print(f"Полос: {data['rho'].shape[1]}, длительность: {data['t_h'][-1]:.3f} ч")
    print("Строю графики:")

    plot_calibration(data)
    plot_calibration_3d(data)
    plot_calibration_residuals(data)
    plot_kymogram(data)
    plot_density_map(data)
    plot_profiles(data)
    plot_mean_mass(data)
    plot_gradients(data)
    plot_heights(data)
    plot_lpp(data)
    plot_speeds(data)
    plot_stokes(data)

    print(f"Готово. Все рисунки в {FIG_DIR}")


if __name__ == "__main__":
    main()
