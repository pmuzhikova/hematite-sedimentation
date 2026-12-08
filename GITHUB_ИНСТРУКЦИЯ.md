# GitHub: как загрузить проект

## Через сайт

1. Откройте <https://github.com/new>.
2. Имя репозитория: `hematite-sedimentation`.
3. Выберите `Public` или `Private`.
4. Не добавляйте README (он уже есть).
5. Нажмите `Create repository`.
6. На странице репозитория: `Add file → Upload files`.
7. Перетащите **содержимое** папки `hematite-sedimentation`
   (не саму папку, а файлы внутри).
8. Нажмите `Commit changes`.

## Через Git

```bash
cd hematite-sedimentation
git init
git add .
git commit -m "Hematite sedimentation project"
git branch -M main
git remote add origin https://github.com/ВАШ_ЛОГИН/hematite-sedimentation.git
git push -u origin main
```

## Проверка

После загрузки откройте вкладку `Actions` или просто убедитесь, что
`README.md` отображается, в `notebooks/` видны четыре `.ipynb`, а в
`python/` — отдельные `.py`-файлы и `КОДЫ.html`.

Ссылку на репозиторий можно сразу вставить в Colab:
`Файл → Открыть блокнот → GitHub`.
