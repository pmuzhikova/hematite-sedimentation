# Google Colab: пошагово

## Как это работает

Когда Colab открывает `.ipynb` с GitHub, он загружает **только сам файл
ноутбука** — папок `data/`, `src/` и `videos/` рядом нет. Поэтому в каждом
ноутбуке первая ячейка называется **«0. Подготовка в Google Colab»**: она
сама находит или скачивает проект.

## Вариант 1. Открыть ноутбук с GitHub (основной)

1. Загрузите проект на GitHub (см. `GITHUB_ИНСТРУКЦИЯ.md`), целиком — с
   папками `data/`, `src/`, `notebooks/`, `videos/`.
2. Откройте <https://colab.research.google.com/>.
3. `Файл → Открыть блокнот → GitHub`, вставьте URL репозитория и выберите
   нужный `.ipynb`.
4. Запустите первую ячейку **«0. Подготовка в Google Colab»**.
5. Когда она попросит — вставьте ссылку на репозиторий и нажмите Enter.
   Ссылка запомнится в `/content/hematite_repo_url.txt`, и в следующих
   ноутбуках её вводить уже не нужно.
6. Дождитесь `ROOT: /content/hematite-sedimentation` и надписи
   «Зависимости установлены».
7. Запускайте остальные ячейки сверху вниз.

Можно вставлять ссылку в любом виде:

* `https://github.com/ЛОГИН/hematite-sedimentation`;
* `https://github.com/ЛОГИН/hematite-sedimentation/tree/main`;
* `https://github.com/ЛОГИН/hematite-sedimentation/blob/main/notebooks/02_full_analysis.ipynb`;
* коротко `ЛОГИН/hematite-sedimentation`.

## Вариант 2. Загрузить ZIP

1. Скачайте `hematite-sedimentation.zip`.
2. Откройте любой ноутбук в Colab.
3. Запустите первую ячейку и нажмите **Enter без ссылки** — она предложит
   загрузить файл.
4. Выберите ZIP, дождитесь распаковки и надписи `ROOT:`.
5. Запускайте остальные ячейки.

## Если что-то пошло не так

Проверьте, где вы находитесь:

```python
from pathlib import Path
print(Path.cwd())
print([p.name for p in Path.cwd().iterdir()][:15])
```

Если проект лежит в `/content/hematite-sedimentation`, а вы в `/content`:

```python
%cd /content/hematite-sedimentation
```

Если `git clone` не сработал (нет доступа к репозиторию, он приватный или
не загружен), используйте вариант 2 с ZIP.

## Порядок ноутбуков

1. `01_demo_video.ipynb` — короткие клипы, качественная картина.
2. `02_full_analysis.ipynb` — основной расчёт по 355 полосам.
3. `03_calibration_lpp.ipynb` — калибровка и ЛПП.
4. `04_all_graphs.ipynb` — все 12 графиков с кодом.

Отдельные Python-файлы лежат в `python/`. Их можно запускать по одному:

```python
!python python/00_video_loader.py
!python python/01_calibration.py
!python python/99_all_graphs.py
```

Все 15 файлов в виде вкладок — в `python/КОДЫ.html`.

## Что честно сказать про данные

В проекте нет полного исходного видео. Есть 355 полос полного опыта и
два коротких демо-клипа. Это указано в README и в первом ноутбуке.
