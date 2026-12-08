"""Общая загрузка для Python-вкладок.

Файл ищет корень проекта, подключает `src/plots.py` и даёт две функции:

    load()       читает калибровку, JSON и все 355 полос;
    show_path()  печатает путь к готовому рисунку.

Запускать напрямую не нужно: его импортируют остальные файлы.
"""

from pathlib import Path
import sys


def _find_root(marker: str) -> Path:
    """Ищет папку проекта по маркеру: data/pre или videos."""
    here = Path(__file__).resolve().parents[1]
    candidates = [
        here,
        Path.cwd(),
        Path.cwd().parent,
        Path("/content/hematite-sedimentation"),
    ]
    for candidate in candidates:
        if (candidate / marker).exists():
            return candidate
    return here


ROOT = _find_root("data/pre")
if not (ROOT / "data" / "pre").exists():
    ROOT = _find_root("videos")

sys.path.insert(0, str(ROOT / "src"))
import plots  # noqa: E402


def load():
    """Читает все полосы и возвращает словарь с полем rho."""
    return plots.load_data()


def show_path(path: Path) -> Path:
    """Печатает, где лежит готовый файл, и проверяет его существование."""
    path = Path(path)
    print("Готово:", path)
    print("Файл существует:", path.exists())
    return path
