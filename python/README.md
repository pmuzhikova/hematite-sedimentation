# Python-файлы проекта

В этой папке 15 отдельных запускаемых файлов. Каждый файл — отдельная
вкладка: его можно открыть, прочитать и запустить независимо.

## Таблица файлов

| Файл | Что делает |
|---|---|
| `00_video_loader.py` | читает два MP4, печатает FPS/кадры/размер, сохраняет кадры, развёртку и дрожание |
| `_boot.py` | ищет корень проекта и подключает `src/plots.py` |
| `01_calibration.py` | калибровка «цвет → плотность» |
| `02_calibration_3d.py` | облако BGR и главная ось SVD |
| `03_residuals.py` | остатки калибровки |
| `04_kymogram.py` | цветовая развёртка «высота–время» |
| `05_density_map.py` | карта ρ(x, t) |
| `06_profiles.py` | профили ρ(x) |
| `07_mean_mass.py` | средняя плотность и масса в ROI |
| `08_gradients.py` | градиенты ∂ρ/∂x и ∂ρ/∂t |
| `09_heights.py` | плотность на высотах 20/100/180 мм |
| `10_lpp.py` | линии постоянной плотности и их скорости |
| `11_speeds.py` | три определения скорости |
| `12_stokes.py` | эквивалентные диаметры по Стоксу |
| `99_all_graphs.py` | все 12 графиков подряд |

## Как запускать

Из корня проекта:

```powershell
py -3.12 python/00_video_loader.py
py -3.12 python/01_calibration.py
py -3.12 python/99_all_graphs.py
```

В Colab:

```python
!python python/00_video_loader.py
!python python/01_calibration.py
!python python/99_all_graphs.py
```

## Как работает загрузка видео

Видео не загружается в память целиком. OpenCV открывает файл и читает
кадры по одному:

```python
import cv2

cap = cv2.VideoCapture("videos/Tracking.mp4")
if not cap.isOpened():
    raise FileNotFoundError("видео не открылось")

fps = cap.get(cv2.CAP_PROP_FPS)
width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

while True:
    ok, frame = cap.read()
    if not ok:
        break
    # frame: numpy-массив (height, width, 3), каналы BGR
    process(frame)

cap.release()
```

По шагам:

1. `cv2.VideoCapture(path)` открывает MP4-контейнер и кодек через FFmpeg.
2. `isOpened()` проверяет, что файл и кодек доступны.
3. `CAP_PROP_FPS` даёт частоту кадров, `CAP_PROP_FRAME_COUNT` — число кадров.
4. `read()` возвращает `(ok, frame)`; `ok=False` — конец файла.
5. Кадр приходит в **BGR**, а matplotlib ждёт **RGB**:
   `cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)`.
6. После работы обязательно `cap.release()`.
7. Для длинного видео не храните все кадры: читайте потоково и сохраняйте
   только нужные кадры или полосы.
8. В Colab файл должен быть на диске: склонируйте репозиторий или загрузите
   ZIP/видео через `google.colab.files.upload()`.
9. На Windows OpenCV иногда не открывает путь с кириллицей; в
   `00_video_loader.py` есть копирование во временную папку с ASCII-путём.

## Что получится

* Графики — в `РИСУНКИ/ГРАФИКИ/`.
* Кадры и демо-развёртки — в `python/output/`.
* Все файлы вкладками — в `python/КОДЫ.html`.

## Ограничение

Два клипа по 5,53 с — это демо, а не полный 6-часовой опыт. Все
количественные результаты получены по 355 полосам в `data/pre/`.
