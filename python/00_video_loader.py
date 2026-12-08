"""00. Загрузка видео: как это работает.

Что делает скрипт:

1. Открывает `videos/No Tracking.mp4` и `videos/Tracking.mp4`.
2. Печатает FPS, число кадров, размер кадра и длительность.
3. Читает кадры потоково через `cv2.VideoCapture.read()`.
4. Сохраняет начало, середину и конец каждого клипа.
5. Строит цветовую развёртку «высота–время» по клипу.
6. Считает дрожание кадра через фазовую корреляцию.
7. Складывает результаты в `python/output/`.

Запуск:

    py -3.12 python/00_video_loader.py

Важно: это короткие демо-клипы по 5,53 с, а не полный 6-часовой опыт.
Полный количественный анализ идёт по 355 полосам в `data/pre/`.
"""

from pathlib import Path
import shutil
import tempfile

import cv2
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def find_root() -> Path:
    here = Path(__file__).resolve().parents[1]
    candidates = [
        here,
        Path.cwd(),
        Path.cwd().parent,
        Path("/content/hematite-sedimentation"),
    ]
    for candidate in candidates:
        if (candidate / "videos").exists():
            return candidate
    return here


ROOT = find_root()
VIDEOS = ROOT / "videos"
OUT = ROOT / "python" / "output"
OUT.mkdir(parents=True, exist_ok=True)


def open_capture(path: Path) -> cv2.VideoCapture:
    """Открывает видео; при проблеме с кириллицей копирует во временный путь."""
    cap = cv2.VideoCapture(str(path))
    if cap.isOpened():
        return cap
    cap.release()

    tmp_dir = Path(tempfile.gettempdir()) / "hematite_videos"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_path = tmp_dir / path.name
    if not tmp_path.exists():
        shutil.copy2(path, tmp_path)
    print("  путь с кириллицей не открылся, читаю копию:", tmp_path)
    return cv2.VideoCapture(str(tmp_path))


def read_video(path: Path):
    """Читает все кадры клипа и возвращает (frames, metadata)."""
    cap = open_capture(path)
    if not cap.isOpened():
        raise FileNotFoundError(f"Не открывается видео: {path}")

    fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
    count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)

    frames = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frames.append(frame)
    cap.release()

    meta = {
        "file": path.name,
        "fps": fps,
        "frames": len(frames),
        "width": width,
        "height": height,
        "duration": len(frames) / fps if fps else 0.0,
    }
    return frames, meta


def save_png(path: Path, image: np.ndarray) -> None:
    """Сохраняет PNG без проблем с кириллицей в пути."""
    ok, buffer = cv2.imencode(".png", image)
    if not ok:
        raise RuntimeError(f"Не удалось закодировать PNG: {path}")
    path.write_bytes(buffer.tobytes())


def row_color_over_time(frames):
    """(высота, ширина, 3) -> (высота, время, 3), среднее по ширине."""
    return np.stack([frame.astype(float).mean(axis=1) for frame in frames], axis=1)


def motion_energy(frames):
    """Сдвиг соседних кадров в пикселях через фазовую корреляцию."""
    prev = cv2.cvtColor(frames[0], cv2.COLOR_BGR2GRAY).astype(np.float32)
    values = []
    for frame in frames[1:]:
        cur = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype(np.float32)
        (dx, dy), _ = cv2.phaseCorrelate(prev, cur)
        values.append(float(np.hypot(dx, dy)))
        prev = cur
    return np.asarray(values)


def main() -> None:
    names = ("No Tracking.mp4", "Tracking.mp4")
    info_lines = []
    loaded = {}

    print("Загрузка видео через OpenCV")
    print("Корень проекта:", ROOT)
    print("Папка видео:", VIDEOS)

    for name in names:
        path = VIDEOS / name
        if not path.exists():
            raise FileNotFoundError(f"Нет файла: {path}")

        frames, meta = read_video(path)
        loaded[name] = frames
        info_lines.append(str(meta))

        print(f"\n{name}")
        print(f"  кадров: {meta['frames']}")
        print(f"  размер: {meta['width']}x{meta['height']}")
        print(f"  FPS: {meta['fps']:.1f}")
        print(f"  длительность: {meta['duration']:.2f} с")

        slug = name.lower().replace(" ", "_").replace(".mp4", "")
        indices = {
            "start": 0,
            "middle": len(frames) // 2,
            "end": len(frames) - 1,
        }
        for label, idx in indices.items():
            save_png(OUT / f"{slug}_{label}.png", frames[idx])

        arr = row_color_over_time(frames)
        rgb = arr[:, :, ::-1] / 255.0
        fig, ax = plt.subplots(figsize=(8, 4.5))
        ax.imshow(rgb, aspect="auto", origin="upper")
        ax.set_xlabel("время клипа, кадр")
        ax.set_ylabel("строка сверху вниз")
        ax.set_title(f"Цветовая развёртка: {name}")
        fig.tight_layout()
        fig.savefig(OUT / f"{slug}_kymogram.png", dpi=160, bbox_inches="tight")
        plt.close(fig)

    # Контактный лист: два клипа × три кадра.
    fig, axes = plt.subplots(2, 3, figsize=(9, 7))
    for row, name in enumerate(names):
        frames = loaded[name]
        for col, idx in enumerate((0, len(frames) // 2, len(frames) - 1)):
            ax = axes[row, col]
            ax.imshow(cv2.cvtColor(frames[idx], cv2.COLOR_BGR2RGB))
            ax.set_title(f"{name}, кадр {idx}")
            ax.axis("off")
    fig.tight_layout()
    fig.savefig(OUT / "contact_sheet.png", dpi=160, bbox_inches="tight")
    plt.close(fig)

    # Дрожание кадра.
    fig, ax = plt.subplots(figsize=(8, 3.8))
    for name in names:
        values = motion_energy(loaded[name])
        ax.plot(np.arange(1, len(loaded[name])), values, label=name, lw=1.3)
    ax.set_xlabel("номер кадра")
    ax.set_ylabel("сдвиг, пикселей")
    ax.set_title("Дрожание кадра: соседние кадры")
    ax.legend()
    ax.grid(alpha=0.25, ls=":")
    fig.tight_layout()
    fig.savefig(OUT / "motion.png", dpi=160, bbox_inches="tight")
    plt.close(fig)

    (OUT / "video_info.txt").write_text("\n".join(info_lines) + "\n", encoding="utf-8")

    print("\nГотово. Результаты:")
    print(" ", OUT)
    print("  contact_sheet.png, motion.png, *_kymogram.png, *_start/middle/end.png")
    print("\nПочему это работает: VideoCapture читает кадр за кадром, а не весь файл сразу.")
    print("Кадр — это numpy-массив (высота, ширина, 3) в порядке BGR.")
    print("Это короткие демо-клипы по 5,53 с, а не полный 6-часовой опыт.")
    print("Полный количественный анализ идёт по 355 полосам в data/pre/.")


if __name__ == "__main__":
    main()
