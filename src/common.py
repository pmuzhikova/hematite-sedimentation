"""Общие функции и константы проекта «Оседание гематита».

Все размеры и цвета приведены к тому же виду, что в исходных ноутбуках:
    * изображения читаются в BGR (OpenCV);
    * плотность ρ выражается в г/л;
    * вертикальная координата x отсчитывается от дна кюветы в мм.

Главное отличие от исходного common.py: коэффициенты калибровки не
зашиты в код, а загружаются из calibration.json, который создаёт
01_calibration.py. Это исключает рассинхронизацию между калибровкой
и анализом.
"""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np

# ---------------------------------------------------------------------------
# Геометрия установки
# ---------------------------------------------------------------------------
# 50 мм металлической линейки занимают 108 - 40 = 68 пикселей.
PX2MM_COEFF = 50.0 / (108.0 - 40.0)  # мм/пиксель
ROTATION_DEG = 2.0

# Границы рабочей области (ROI) в исходном кадре после поворота на 90°.
CROP_X = (430, 515)
CROP_Y = (510, 780)

# Объём суспензии в кювете, л. Используется только на этапе калибровки.
VOLUME_L = 2.0

# Плотность твёрдой фазы (гематит Fe2O3), кг/м³.
RHO_HEMATITE = 5200.0
# Плотность дисперсионной среды (вода при 20 °C), кг/м³.
RHO_WATER = 998.0
# Динамическая вязкость воды при 20 °C, Па·с.
ETA_WATER = 1.002e-3
# Температура опыта, К.
TEMPERATURE_K = 293.15


# ---------------------------------------------------------------------------
# Чтение файлов
# ---------------------------------------------------------------------------
def imread_unicode(path: str | Path, flags: int = cv2.IMREAD_COLOR) -> np.ndarray:
    """cv2.imread не работает с кириллическими путями в Windows.

    Поэтому читаем байты через numpy.fromfile и декодируем из памяти.
    """
    path = Path(path)
    data = np.fromfile(str(path), dtype=np.uint8)
    if data.size == 0:
        raise FileNotFoundError(f"Не удалось прочитать файл: {path}")
    image = cv2.imdecode(data, flags)
    if image is None:
        raise ValueError(f"OpenCV не смог декодировать изображение: {path}")
    return image


def imwrite_unicode(path: str | Path, image: np.ndarray) -> None:
    """Симметричная запись для путей с кириллицей."""
    path = Path(path)
    ok, buf = cv2.imencode(path.suffix or ".png", image)
    if not ok:
        raise ValueError(f"Не удалось закодировать изображение: {path}")
    buf.tofile(str(path))


# ---------------------------------------------------------------------------
# Геометрические преобразования
# ---------------------------------------------------------------------------
def rotate_image(image: np.ndarray, angle_deg: float = ROTATION_DEG) -> np.ndarray:
    """Поворот на 90° против часовой стрелки и точный доворот на 2°."""
    image = cv2.rotate(image, cv2.ROTATE_90_COUNTERCLOCKWISE)
    if abs(angle_deg) < 1e-9:
        return image
    h, w = image.shape[:2]
    center = (w / 2.0, h / 2.0)
    matrix = cv2.getRotationMatrix2D(center, angle_deg, 1.0)
    return cv2.warpAffine(
        image,
        matrix,
        (w, h),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_REPLICATE,
    )


def crop_image(image: np.ndarray) -> np.ndarray:
    """Вырезает рабочую область кюветы."""
    return image[CROP_Y[0]:CROP_Y[1], CROP_X[0]:CROP_X[1]].copy()


def prepare_frame(image: np.ndarray) -> np.ndarray:
    """Полный геометрический конвейер: поворот → доворот → ROI."""
    return crop_image(rotate_image(image))


def translate_image(image: np.ndarray, dx: float, dy: float) -> np.ndarray:
    """Сдвиг изображения на (dx, dy) пикселей."""
    matrix = np.float32([[1, 0, dx], [0, 1, dy]])
    h, w = image.shape[:2]
    return cv2.warpAffine(
        image,
        matrix,
        (w, h),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_REPLICATE,
    )


def row_to_mm(height_px: int) -> np.ndarray:
    """Координата x (мм от дна) для каждой строки ROI.

    Строка 0 — верх ROI, последняя строка — низ (дно) ROI.
    """
    rows = np.arange(height_px, dtype=float)
    return (height_px - 1 - rows) * PX2MM_COEFF


def mm_to_row(height_px: int, x_mm: float) -> int:
    """Обратное преобразование: координата в мм → индекс строки."""
    return int(round(height_px - 1 - x_mm / PX2MM_COEFF))


# ---------------------------------------------------------------------------
# Калибровка цвета
# ---------------------------------------------------------------------------
class ColorCalibration:
    """Линейная связь BGR → массовая концентрация ρ, г/л.

    ρ = k * (a · (BGR - r0)) + b,
    где a — единичная ось изменения цвета, найденная через SVD.
    """

    def __init__(self, a, r0, k, b):
        self.a = np.asarray(a, dtype=float)
        self.r0 = np.asarray(r0, dtype=float)
        self.k = float(k)
        self.b = float(b)

    @classmethod
    def from_json(cls, path: str | Path) -> "ColorCalibration":
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return cls(data["a"], data["r0"], data["k"], data["b"])

    def to_json(self, path: str | Path) -> None:
        payload = {
            "a": self.a.tolist(),
            "r0": self.r0.tolist(),
            "k": self.k,
            "b": self.b,
            "units": {
                "rho": "g/L",
                "bgr": "0..255",
                "comment": "ρ = k * dot(a, BGR - r0) + b",
            },
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

    def parameter(self, bgr: np.ndarray) -> np.ndarray:
        """Проекция цвета на калибровочную ось (без перевода в ρ)."""
        bgr = np.asarray(bgr, dtype=float)
        return np.dot(bgr - self.r0, self.a)

    def density(self, bgr: np.ndarray) -> np.ndarray:
        """BGR (…, 3) → ρ, г/л. Работает с изображениями и отдельными пикселями."""
        return self.k * self.parameter(bgr) + self.b

    def color_from_density(self, rho: float) -> np.ndarray:
        """Обратное преобразование: ρ → BGR (для проверки калибровки)."""
        t = (rho - self.b) / self.k
        return self.r0 + t * self.a


def load_calibration(project_root: str | Path | None = None) -> ColorCalibration:
    root = Path(project_root) if project_root else Path(__file__).resolve().parents[1]
    return ColorCalibration.from_json(root / "calibration.json")


# ---------------------------------------------------------------------------
# Служебное
# ---------------------------------------------------------------------------
def get_png_names(folder: str | Path) -> tuple[list[Path], list[int]]:
    """Возвращает PNG-файлы и числовые метки из имён (секунды)."""
    folder = Path(folder)
    paths = sorted(folder.glob("*.png"), key=lambda p: int(p.stem))
    metas = [int(p.stem) for p in paths]
    return paths, metas


def r2_score(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    ss_res = np.sum((y_true - y_pred) ** 2)
    ss_tot = np.sum((y_true - y_true.mean()) ** 2)
    return 1.0 - ss_res / ss_tot if ss_tot > 0 else float("nan")
